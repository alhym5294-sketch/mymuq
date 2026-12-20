"""خدمات التحليلات والتنبؤات والتقارير المخصصة."""
import logging
import re
from datetime import timedelta
from decimal import Decimal

import numpy as np
import pandas as pd
from django.db.models import Avg, Count, Max, Min, Sum
from django.utils import timezone
from django.utils.dateparse import parse_date
from sklearn.linear_model import LinearRegression
from sklearn.metrics import r2_score

logger = logging.getLogger(__name__)

MAX_REPORT_ROWS = 5000


def student_attendance_entries(school, student, days=30):
    """أحدث `days` يوماً من سجلات حضور الطالب — من الأحدث للأقدم.

    السجل قد يوجد لكل حصة في اليوم؛ نأخذ التواريخ الحديثة ثم كل سجلاتها
    حتى لا ينكمش النافذ الزمني إلى أيام قليلة بسبب تعدد الحصص.
    """
    from schoolx.attendance.models import AttendanceEntry
    queryset = AttendanceEntry.objects.filter(
        school=school,
        is_archived=False,
        enrollment__student=student,
    )
    dates = list(queryset.order_by('-date')
                 .values_list('date', flat=True).distinct()[:days])
    if not dates:
        return []
    return list(queryset.filter(date__in=dates).order_by('-date', '-id'))


class ReportGenerator:
    """خدمة توليد التقارير المخصصة.

    محرك واحد مدفوع بالكيانات: كل report_type معروف يُترجم إلى كيان بيانات،
    والتقرير المخصص يمرّر `entity` صراحة داخل الفلاتر. الفلاتر والتجميع
    والأعمدة والترتيب والحد الأقصى تُفسَّر كلها هنا لا في الواجهة.
    """

    REPORT_ENTITIES = {
        'academic': 'grades',
        'attendance': 'attendance',
        'finance': 'payments',
        'behavior': 'incidents',
        'general': 'overview',
    }

    # مفاتيح التحكم داخل filters لا تُعامل كفلاتر حقول
    CONTROL_KEYS = {'entity', 'limit'}

    # (lookup, نوع التحويل) — 'raw' يمرّر القيمة كما هي ليفسّرها Django
    ENTITY_FILTERS = {
        'grades': {
            'subject': ('subject_id', 'int'),
            'class': ('enrollment__school_class_id', 'int'),
            'student': ('enrollment__student_id', 'int'),
            'academic_year': ('academic_year_id', 'int'),
            'term': ('term', 'raw'),
            'min_score': ('score__gte', 'decimal'),
            'max_score': ('score__lte', 'decimal'),
            'date_from': ('created_at__date__gte', 'date'),
            'date_to': ('created_at__date__lte', 'date'),
        },
        'attendance': {
            'student': ('enrollment__student_id', 'int'),
            'class': ('enrollment__school_class_id', 'int'),
            'academic_year': ('academic_year_id', 'int'),
            'period': ('period_id', 'int'),
            'status': ('status', 'raw'),
            'date_from': ('date__gte', 'date'),
            'date_to': ('date__lte', 'date'),
        },
        'payments': {
            'student': ('installment__fee__enrollment__student_id', 'int'),
            'class': ('installment__fee__enrollment__school_class_id', 'int'),
            'date_from': ('paid_on__gte', 'date'),
            'date_to': ('paid_on__lte', 'date'),
            'min_amount': ('amount__gte', 'decimal'),
            'max_amount': ('amount__lte', 'decimal'),
        },
        'incidents': {
            'student': ('student_id', 'int'),
            'type': ('type', 'raw'),
            'category': ('category', 'raw'),
            'status': ('status', 'raw'),
            'action': ('action_taken', 'raw'),
            'date_from': ('date__gte', 'date'),
            'date_to': ('date__lte', 'date'),
        },
        'enrollments': {
            'student': ('student_id', 'int'),
            'class': ('school_class_id', 'int'),
            'academic_year': ('academic_year_id', 'int'),
            'status': ('status', 'raw'),
            'date_from': ('enrolled_on__gte', 'date'),
            'date_to': ('enrolled_on__lte', 'date'),
        },
        'students': {
            'status': ('status', 'raw'),
            'gender': ('gender', 'raw'),
            'class': ('enrollments__school_class_id', 'int'),
            'academic_year': ('enrollments__academic_year_id', 'int'),
        },
        'expenses': {
            'category': ('category', 'raw'),
            'date_from': ('spent_on__gte', 'date'),
            'date_to': ('spent_on__lte', 'date'),
            'min_amount': ('amount__gte', 'decimal'),
            'max_amount': ('amount__lte', 'decimal'),
        },
        'subjects': {
            'name': ('name__icontains', 'raw'),
            'code': ('code', 'raw'),
            'stage': ('stage_id', 'int'),
        },
        'classes': {
            'label': ('label__icontains', 'raw'),
            'grade_number': ('grade_number', 'int'),
            'stage': ('stage_id', 'int'),
            'section': ('section_id', 'int'),
        },
        'installments': {
            'student': ('fee__enrollment__student_id', 'int'),
            'class': ('fee__enrollment__school_class_id', 'int'),
            'fee': ('fee_id', 'int'),
            'date_from': ('due_date__gte', 'date'),
            'date_to': ('due_date__lte', 'date'),
            'min_amount': ('amount__gte', 'decimal'),
            'max_amount': ('amount__lte', 'decimal'),
        },
        'fees': {
            'student': ('enrollment__student_id', 'int'),
            'class': ('enrollment__school_class_id', 'int'),
            'academic_year': ('enrollment__academic_year_id', 'int'),
            'enrollment': ('enrollment_id', 'int'),
            'min_amount': ('total_amount__gte', 'decimal'),
            'max_amount': ('total_amount__lte', 'decimal'),
        },
        'exams': {
            'subject': ('subject_id', 'int'),
            'class': ('school_class_id', 'int'),
            'academic_year': ('academic_year_id', 'int'),
            'status': ('status', 'raw'),
            'kind': ('kind', 'raw'),
            'date_from': ('date__gte', 'date'),
            'date_to': ('date__lte', 'date'),
        },
    }

    ENTITY_DEFAULT_COLUMNS = {
        'grades': ['enrollment__student__full_name', 'subject__name',
                   'academic_year__name', 'term', 'score', 'max_score'],
        'attendance': ['date', 'enrollment__student__full_name', 'status', 'note'],
        'payments': ['paid_on', 'amount',
                     'installment__fee__enrollment__student__full_name'],
        'incidents': ['date', 'student__full_name', 'type', 'category',
                      'points', 'status'],
        'enrollments': ['student__full_name', 'school_class__label',
                        'academic_year__name', 'status', 'enrolled_on'],
        'students': ['code', 'full_name', 'gender', 'status', 'birth_date'],
        'expenses': ['spent_on', 'category', 'amount', 'note'],
        'subjects': ['code', 'name', 'stage__name'],
        'classes': ['label', 'grade_number', 'section__name', 'capacity'],
        'installments': ['fee__enrollment__student__full_name', 'sequence',
                         'amount', 'due_date'],
        'fees': ['enrollment__student__full_name', 'total_amount',
                 'discount', 'created_at'],
        'exams': ['name', 'subject__name', 'school_class__label', 'date',
                  'total_marks', 'status'],
    }

    ENTITY_DEFAULT_AGGREGATIONS = {
        'grades': {'count': 'count:id', 'avg_score': 'avg:score',
                   'highest_score': 'max:score', 'lowest_score': 'min:score'},
        'attendance': {'count': 'count:id'},
        'payments': {'count': 'count:id', 'total': 'sum:amount',
                     'avg_amount': 'avg:amount'},
        'incidents': {'count': 'count:id', 'points': 'sum:points'},
        'enrollments': {'count': 'count:id'},
        'students': {'count': 'count:id'},
        'expenses': {'count': 'count:id', 'total': 'sum:amount'},
        'subjects': {'count': 'count:id'},
        'classes': {'count': 'count:id'},
        'installments': {'count': 'count:id', 'total': 'sum:amount'},
        'fees': {'count': 'count:id', 'total': 'sum:total_amount',
                 'discount_total': 'sum:discount'},
        'exams': {'count': 'count:id'},
    }

    AGGREGATE_FUNCS = {'sum': Sum, 'avg': Avg, 'count': Count,
                       'min': Min, 'max': Max}

    def __init__(self, school):
        self.school = school

    def generate_report(self, report, user):
        """توليد تقرير بناءً على التكوين المخزّن في التقرير نفسه."""
        import time
        start_time = time.time()

        filters = report.filters or {}
        query_config = {
            'report_type': report.report_type,
            'entity': filters.get('entity'),
            'filters': filters,
            'group_by': report.group_by or [],
            'columns': report.columns or [],
            'aggregations': report.aggregations or {},
            'sort_by': report.sort_by or [],
            'limit': filters.get('limit'),
        }

        try:
            data = self._execute_query(query_config)

            from schoolx.reporting.models import ReportExecution
            from schoolx.reporting.serializers import ReportExecutionSerializer
            execution = ReportExecution.objects.create(
                school=self.school,
                report=report,
                executed_by=user,
                parameters=query_config,
                result_data=data,
                row_count=data.get('total', len(data.get('rows', []))),
                execution_time=time.time() - start_time,
                status='completed',
                created_by=user,
                updated_by=user,
            )
            return ReportExecutionSerializer(execution).data

        except Exception as e:
            logger.error(f"Error generating report {report.id}: {e}")
            from schoolx.reporting.models import ReportExecution
            from schoolx.reporting.serializers import ReportExecutionSerializer
            execution = ReportExecution.objects.create(
                school=self.school,
                report=report,
                executed_by=user,
                parameters=query_config,
                result_data={},
                row_count=0,
                execution_time=time.time() - start_time,
                status='failed',
                error_message=str(e),
                created_by=user,
                updated_by=user,
            )
            return ReportExecutionSerializer(execution).data

    def _execute_query(self, config):
        """ينفّذ الاستعلام بناءً على التكوين — report_type أو entity صريح."""
        report_type = config.get('report_type', 'custom')
        filters = config.get('filters') or {}

        if report_type == 'general':
            return self._general_query()

        entity = config.get('entity') or filters.get('entity') \
            or self.REPORT_ENTITIES.get(report_type)
        if not entity:
            raise ValueError(f'نوع تقرير غير مدعوم ولا كيان محدد: {report_type}')
        if entity == 'overview':
            return self._general_query()
        return self._entity_query(entity, config)

    # ------------------------------------------------------------------
    # محرك الاستعلامات المعتمد على الكيانات
    # ------------------------------------------------------------------

    @staticmethod
    def _entity_model(entity):
        if entity == 'grades':
            from schoolx.assessments.models import Grade
            return Grade
        if entity == 'attendance':
            from schoolx.attendance.models import AttendanceEntry
            return AttendanceEntry
        if entity == 'payments':
            from schoolx.finance.models import Payment
            return Payment
        if entity == 'incidents':
            from schoolx.wellness.models import BehaviorIncident
            return BehaviorIncident
        if entity == 'enrollments':
            from schoolx.academics.models import Enrollment
            return Enrollment
        if entity == 'students':
            from schoolx.students.models import Student
            return Student
        if entity == 'expenses':
            from schoolx.finance.models import Expense
            return Expense
        if entity == 'subjects':
            from schoolx.academics.models import Subject
            return Subject
        if entity == 'classes':
            from schoolx.academics.models import SchoolClass
            return SchoolClass
        if entity == 'installments':
            from schoolx.finance.models import Installment
            return Installment
        if entity == 'fees':
            from schoolx.finance.models import StudentFee
            return StudentFee
        if entity == 'exams':
            from schoolx.assessments.models import Exam
            return Exam
        raise ValueError(f'كيان غير معروف: {entity}')

    def _entity_queryset(self, entity):
        """الاستعلام الأساسي لكل كيان — يستبعد المؤرشف والملغى دائماً."""
        school = self.school
        if entity == 'grades':
            return self._entity_model(entity).objects.filter(school=school,
                                                             is_archived=False)
        if entity == 'attendance':
            return self._entity_model(entity).objects.filter(school=school,
                                                             is_archived=False)
        if entity == 'payments':
            return self._entity_model(entity).objects.filter(
                school=school, is_voided=False, is_archived=False,
                installment__is_archived=False,
                installment__fee__is_archived=False)
        if entity == 'incidents':
            return self._entity_model(entity).objects.filter(school=school,
                                                             is_archived=False)
        if entity == 'enrollments':
            return self._entity_model(entity).objects.filter(school=school,
                                                             is_archived=False)
        if entity == 'students':
            # فلاتر مثل class تعبر علاقة متعددة — distinct يمنع تكرار الطالب
            return (self._entity_model(entity).objects
                    .filter(school=school, is_archived=False).distinct())
        if entity == 'expenses':
            return self._entity_model(entity).objects.filter(school=school,
                                                             is_archived=False)
        if entity == 'subjects':
            return self._entity_model(entity).objects.filter(school=school,
                                                             is_archived=False)
        if entity == 'classes':
            return self._entity_model(entity).objects.filter(school=school,
                                                             is_archived=False)
        if entity == 'installments':
            return (self._entity_model(entity).objects
                    .filter(school=school, is_archived=False,
                            fee__is_archived=False,
                            fee__enrollment__is_archived=False))
        if entity == 'fees':
            return (self._entity_model(entity).objects
                    .filter(school=school, is_archived=False,
                            enrollment__is_archived=False))
        if entity == 'exams':
            return self._entity_model(entity).objects.filter(school=school,
                                                             is_archived=False)
        raise ValueError(f'كيان غير معروف: {entity}')

    def _entity_query(self, entity, config):
        filters = config.get('filters') or {}
        queryset = self._entity_queryset(entity)
        queryset = self._apply_filters(queryset, entity, filters)

        group_by = [g for g in (config.get('group_by') or []) if g]
        sort_by = self._normalize_sort(config.get('sort_by'))
        limit = self._normalize_limit(config.get('limit', filters.get('limit')))

        if group_by:
            aggregations = {
                **self.ENTITY_DEFAULT_AGGREGATIONS.get(entity, {'count': 'count:id'}),
                **(config.get('aggregations') or {}),
            }
            return self._grouped_rows(queryset, entity, group_by,
                                      aggregations, sort_by, limit)
        columns = self._normalize_columns(entity, config.get('columns'))
        return self._detail_rows(queryset, entity, columns, sort_by, limit)

    def _apply_filters(self, queryset, entity, filters):
        specs = self.ENTITY_FILTERS.get(entity, {})
        for key, raw in (filters or {}).items():
            if key in self.CONTROL_KEYS:
                continue
            spec = specs.get(key)
            if spec is None:
                raise ValueError(f'فلتر غير مدعوم لكيان {entity}: {key}')
            lookup, kind = spec if isinstance(spec, tuple) else (spec, 'raw')
            value = self._convert_filter(kind, raw, key)
            if value is not None:
                queryset = queryset.filter(**{lookup: value})
        return queryset

    @staticmethod
    def _convert_filter(kind, value, key):
        if value in (None, ''):
            return None
        try:
            if kind == 'int':
                return int(value)
            if kind == 'decimal':
                return Decimal(str(value))
            if kind == 'float':
                return float(value)
            if kind == 'date':
                parsed = parse_date(str(value))
                if parsed is None:
                    raise ValueError
                return parsed
        except (TypeError, ValueError, ArithmeticError):
            raise ValueError(f'قيمة فلتر غير صالحة: {key}') from None
        return value

    def _grouped_rows(self, queryset, entity, group_by, aggregations,
                      sort_by, limit):
        model = queryset.model
        bad = [g for g in group_by if not self._field_path_exists(model, g)]
        if bad:
            raise ValueError(f'حقول تجميع غير موجودة: {", ".join(bad)}')

        annot = {}
        for alias, spec in aggregations.items():
            func_name, field = self._parse_aggregation(spec, alias)
            if not self._field_path_exists(model, field):
                raise ValueError(f'حقل تجميع غير موجود في {alias}: {field}')
            annot[str(alias)] = self.AGGREGATE_FUNCS[func_name](field)

        grouped = queryset.values(*group_by).annotate(**annot)
        total = grouped.count()

        safe_sort = [s for s in sort_by
                     if s.lstrip('-') in annot
                     or self._field_path_exists(model, s.lstrip('-'))]
        # بلا ترتيب صريح نرتّب بأول حقل تجميع حتى يكون limit حتمياً
        grouped = grouped.order_by(*(safe_sort or group_by[:1]))
        if limit:
            grouped = grouped[:limit]

        return {'rows': [self._jsonable(row) for row in grouped],
                'total': total}

    def _detail_rows(self, queryset, entity, columns, sort_by, limit):
        model = queryset.model
        bad_sort = [s for s in sort_by
                    if not self._field_path_exists(model, s.lstrip('-'))]
        if bad_sort:
            raise ValueError(f'حقول ترتيب غير موجودة: {", ".join(bad_sort)}')

        total = queryset.count()
        # بلا ترتيب صريح نعتمد على الأحدث (-id) حتى تكون النتائج حتمية
        rows = queryset.values(*columns).order_by(*(sort_by or ['-id']))
        if limit:
            rows = rows[:limit]
        return {'rows': [self._jsonable(row) for row in rows], 'total': total}

    def _normalize_columns(self, entity, columns):
        cols = [c for c in (columns or []) if c]
        if not cols:
            return self.ENTITY_DEFAULT_COLUMNS.get(
                entity, self.ENTITY_DEFAULT_COLUMNS['grades'])
        model = self._entity_model(entity)
        bad = [c for c in cols if not self._field_path_exists(model, c)]
        if bad:
            raise ValueError(f'أعمدة غير موجودة: {", ".join(bad)}')
        return cols

    @staticmethod
    def _normalize_sort(sort_by):
        """يقبل ['-date', 'name'] أو [{'field': 'date', 'order': 'desc'}]."""
        fields = []
        for item in sort_by or []:
            if isinstance(item, dict):
                name = item.get('field') or item.get('key')
                direction = str(item.get('order', item.get('dir', 'asc'))).lower()
                desc = direction in ('desc', '-1', 'down', 'descending')
            else:
                text = str(item)
                name, desc = text.lstrip('-+'), text.startswith('-')
            if name:
                fields.append(('-' if desc else '') + name)
        return fields

    @staticmethod
    def _normalize_limit(value):
        if value in (None, ''):
            return None
        try:
            return min(max(int(value), 1), MAX_REPORT_ROWS)
        except (TypeError, ValueError):
            raise ValueError('قيمة limit يجب أن تكون رقماً.') from None

    @staticmethod
    def _parse_aggregation(spec, alias):
        """يقبل 'avg:score' أو {'func': 'avg', 'field': 'score'} أو 'score'."""
        if not re.match(r'^[A-Za-z_][A-Za-z0-9_]*$', str(alias)):
            raise ValueError(f'اسم تجميع غير صالح: {alias}')
        if isinstance(spec, dict):
            func_name = str(spec.get('func', 'count')).strip().lower()
            field = spec.get('field') or 'id'
        else:
            text = str(spec).strip()
            func_name, sep, field = text.partition(':')
            if sep:
                func_name = func_name.strip().lower()
            else:
                func_name, field = 'count', text
        if func_name not in ReportGenerator.AGGREGATE_FUNCS:
            raise ValueError(f'دالة تجميع غير مدعومة في {alias}: {func_name}')
        return func_name, str(field)

    @staticmethod
    def _field_path_exists(model, path):
        """يتحقق أن path مسار حقول حقيقي على الموديل — علاقات أمامية فقط."""
        current = model
        parts = str(path).split('__')
        for index, part in enumerate(parts):
            try:
                field = current._meta.get_field(part)
            except Exception:
                return False
            if index < len(parts) - 1:
                if not (field.is_relation and field.related_model):
                    return False
                current = field.related_model
        return True

    @staticmethod
    def _jsonable(value):
        """يحوّل ناتج ORM إلى أنواع JSON آمنة — Decimal وnumpy لا يُخزَّنان خام."""
        if isinstance(value, dict):
            return {str(k): ReportGenerator._jsonable(v)
                    for k, v in value.items()}
        if isinstance(value, (list, tuple)):
            return [ReportGenerator._jsonable(v) for v in value]
        if isinstance(value, Decimal):
            return float(value)
        if isinstance(value, np.bool_):
            return bool(value)
        if isinstance(value, np.integer):
            return int(value)
        if isinstance(value, np.floating):
            return float(value)
        if hasattr(value, 'isoformat'):
            return value.isoformat()
        return value

    def _general_query(self):
        """ملخص عام: طلاب نشطون، حضور اليوم، وأحدث الانتسابات."""
        from schoolx.students.models import Student
        from schoolx.attendance.models import AttendanceEntry
        from schoolx.academics.models import Enrollment

        today = timezone.localdate()
        students = Student.objects.filter(school=self.school, status='active',
                                          is_archived=False).count()
        attendance_today = AttendanceEntry.objects.filter(school=self.school,
                                                          is_archived=False,
                                                          date=today).count()
        recent_enrollments = list(Enrollment.objects.filter(
            school=self.school, is_archived=False
        ).order_by('-enrolled_on')
         .values('student__full_name', 'school_class__label', 'enrolled_on')[:20])

        rows = [{
            'student': row['student__full_name'],
            'class': row['school_class__label'],
            'enrolled_on': row['enrolled_on'].isoformat() if row['enrolled_on'] else None,
        } for row in recent_enrollments]

        return {
            'rows': rows,
            'total': len(rows),
            'summary': {
                'activeStudents': students,
                'attendanceRecordsToday': attendance_today,
            },
        }


class PerformancePredictor:
    """خدمة التنبؤ بأداء الطلاب."""

    def __init__(self, school):
        self.school = school

    def predict_grades(self, student, subject=None):
        """التنبؤ بدرجة الطالب القادمة — النسبة المئوية مع حد أقصى 100."""
        from schoolx.assessments.models import Grade
        from schoolx.reporting.models import PerformancePrediction

        # الدرجة مرتبطة بالانتساب لا بالطالب مباشرة — السجل غير المؤرشف فقط
        queryset = Grade.objects.filter(
            school=self.school,
            is_archived=False,
            enrollment__student=student,
        ).select_related('subject', 'academic_year')
        if subject:
            queryset = queryset.filter(subject_id=subject)
        historical_grades = list(queryset.order_by('academic_year__start_date',
                                                   'term', 'created_at'))

        if len(historical_grades) < 3:
            logger.warning(f"Insufficient data for student {student.id}")
            return None

        # التطبيع على 100 يزيل اختلاف max_score بين المواد
        today = timezone.localdate()
        data = []
        for grade in historical_grades:
            max_score = float(grade.max_score) or 100.0
            pct = float(grade.score) / max_score * 100 if max_score else 0.0
            data.append({
                'pct': pct,
                'date': grade.created_at.date(),
                'subject_id': grade.subject_id,
            })

        df = pd.DataFrame(data)
        df['date'] = pd.to_datetime(df['date'])
        df['days_ago'] = (pd.Timestamp(today) - df['date']).dt.days
        df['avg_score'] = df['pct'].rolling(window=3, min_periods=1).mean()
        df['volatility'] = (df['pct'].rolling(window=5, min_periods=2).std()
                            .fillna(0.0))

        X = df[['days_ago', 'avg_score', 'volatility']].values
        y = df['pct'].values

        model = LinearRegression()
        model.fit(X, y)

        # التنبؤ بالدرجة القادمة: قربان + متوسط متحرك + تقلب آخر نقطة
        last = df.iloc[-1]
        prediction_pct = float(model.predict(
            [[0, last['avg_score'], last['volatility']]])[0])
        prediction_pct = float(np.clip(prediction_pct, 0.0, 100.0))

        # الثقة من جودة الملاءمة على البيانات نفسها — مقصورة لواقعية
        r2 = r2_score(y, model.predict(X)) if len(y) > 3 else 0.0
        confidence = float(np.clip(0.4 + 0.5 * max(r2, 0.0), 0.4, 0.95))

        prediction_obj = PerformancePrediction.objects.create(
            school=self.school,
            student=student,
            prediction_type=PerformancePrediction.PredictionType.GRADE,
            predicted_value=round(prediction_pct, 2),
            confidence=round(confidence, 2),
            features_used={
                'model': 'linear_regression',
                'unit': 'percent',
                'features': ['days_ago', 'avg_score', 'volatility'],
                'r2': round(float(r2), 3),
                'sample_size': len(df),
            },
            prediction_date=timezone.now().date(),
        )

        return prediction_obj

    def predict_attendance(self, student):
        """التنبؤ بنسبة حضور الطالب — ترجيح للأيام الأخيرة مع عامل الاتجاه."""
        from schoolx.reporting.models import PerformancePrediction

        attendances = student_attendance_entries(self.school, student, days=30)

        if len(attendances) < 10:
            logger.warning(f"Insufficient attendance data for student {student.id}")
            return None

        # الحضور الفعلي: متأخر = نصف، بعذر لا تدخل في المقام
        weights = []
        for entry in attendances:
            weight = {'present': 1.0, 'late': 0.5, 'absent': 0.0}.get(entry.status)
            if weight is not None:
                weights.append(weight)
        if not weights:
            return None

        overall_rate = float(np.mean(weights))
        recent_rate = float(np.mean(weights[:10]))
        past_rate = float(np.mean(weights[-10:])) if len(weights) > 10 else recent_rate
        trend = recent_rate - past_rate

        # الأساس: الأحدث أثقل وزناً، والاتجاه يضيف/يخصم بحد أقصى ±15%
        base = 0.6 * recent_rate + 0.4 * overall_rate
        adjustment = float(np.clip(trend * 0.5, -0.15, 0.15))
        predicted_rate = float(np.clip(base + adjustment, 0.0, 1.0))

        confidence = float(min(0.55 + len(weights) * 0.01, 0.9))

        prediction_obj = PerformancePrediction.objects.create(
            school=self.school,
            student=student,
            prediction_type=PerformancePrediction.PredictionType.ATTENDANCE,
            predicted_value=round(predicted_rate * 100, 2),
            confidence=round(confidence, 2),
            features_used={
                'attendance_rate': round(overall_rate, 4),
                'recent_rate': round(recent_rate, 4),
                'past_rate': round(past_rate, 4),
                'trend': round(trend, 4),
                'method': 'recency_weighted',
                'sample_size': len(weights),
            },
            prediction_date=timezone.now().date(),
        )

        return prediction_obj

    def predict_dropout_risk(self, student):
        """التنبؤ بخطر انسحاب الطالب — حضور + درجات + سلوك + التزامات مالية."""
        from django.db.models import F, Q
        from schoolx.assessments.models import Grade
        from schoolx.finance.models import Installment
        from schoolx.wellness.models import BehaviorIncident
        from schoolx.reporting.models import PerformancePrediction

        today = timezone.localdate()

        attendances = student_attendance_entries(self.school, student, days=30)

        grades = Grade.objects.filter(
            school=self.school,
            is_archived=False,
            enrollment__student=student,
        ).select_related('subject')

        risk_score = 0
        signals = {}

        # مؤشر الحضور — متأخر يحتسب جزئياً وبعذر يُستبعد
        attendance_rate = 0.0
        absence_streak = 0
        if attendances:
            weights = []
            for entry in attendances:
                weight = {'present': 1.0, 'late': 0.5, 'absent': 0.0}.get(entry.status)
                if weight is not None:
                    weights.append(weight)
            if weights:
                attendance_rate = float(np.mean(weights))
            # أطول سلسلة غياب متتالية من الأحدث للأقدم
            streak = 0
            for entry in attendances:
                if entry.status == 'absent':
                    streak += 1
                    absence_streak = max(absence_streak, streak)
                else:
                    break
            signals['absence_streak'] = absence_streak

            if attendance_rate < 0.5:
                risk_score += 35
            elif attendance_rate < 0.65:
                risk_score += 25
            elif attendance_rate < 0.8:
                risk_score += 10
            if absence_streak >= 5:
                risk_score += 15
            elif absence_streak >= 3:
                risk_score += 8

        # مؤشر الدرجات — يُطبَّع على 100 لمقارنة عادلة بين المواد
        avg_grade = 0.0
        grade_count = 0
        if grades.exists():
            pcts = []
            for grade in grades.only('score', 'max_score'):
                max_score = float(grade.max_score) or 100.0
                if max_score:
                    pcts.append(float(grade.score) / max_score * 100)
            if pcts:
                avg_grade = float(np.mean(pcts))
                grade_count = len(pcts)
            if avg_grade < 50:
                risk_score += 25
            elif avg_grade < 60:
                risk_score += 15
            elif avg_grade < 70:
                risk_score += 8

        late_count = sum(1 for a in attendances if a.status == 'late')
        if late_count > 8:
            risk_score += 10
        elif late_count > 4:
            risk_score += 5

        # مؤشر الالتزامات المالية — أقساط متأخرة غير مسددة على انتسابات نشطة
        overdue_installments = (Installment.objects.filter(
            school=self.school,
            is_archived=False,
            due_date__lt=today,
            fee__is_archived=False,
            fee__enrollment__student=student,
            fee__enrollment__status='active',
            fee__enrollment__is_archived=False,
        ).annotate(paid_total=Sum('payments__amount',
                                 filter=Q(payments__is_voided=False,
                                          payments__is_archived=False)))
            .filter(Q(paid_total__isnull=True) | Q(paid_total__lt=F('amount')))
            .count())
        signals['overdue_installments'] = overdue_installments
        if overdue_installments > 3:
            risk_score += 20
        elif overdue_installments > 0:
            risk_score += 12

        # مؤشر السلوك السلبي — مجموع النقاط السالبة خلال آخر 90 يوم
        negative_points = BehaviorIncident.objects.filter(
            school=self.school,
            is_archived=False,
            student=student,
            type='negative',
            date__gte=today - timedelta(days=90),
        ).aggregate(total=Sum('points'))['total'] or 0
        signals['negative_behavior_points'] = int(negative_points)
        if negative_points <= -20:
            risk_score += 15
        elif negative_points <= -10:
            risk_score += 8

        dropout_risk = min(risk_score, 100)

        prediction_obj = PerformancePrediction.objects.create(
            school=self.school,
            student=student,
            prediction_type=PerformancePrediction.PredictionType.DROPOUT_RISK,
            predicted_value=dropout_risk,
            confidence=0.8,
            features_used={
                'attendance_rate': round(attendance_rate, 4),
                'avg_grade_pct': round(avg_grade, 2),
                'grade_count': grade_count,
                'late_count': late_count,
                **signals,
            },
            prediction_date=timezone.now().date(),
        )

        return prediction_obj

    def predict_all(self, student):
        """يشغّل التنبؤات الثلاثة ويعيد ما نجح منها — للعرض في ملف الطالب."""
        from schoolx.reporting.serializers import PerformancePredictionSerializer

        results = {}
        for name, method in (('grade', self.predict_grades),
                             ('attendance', self.predict_attendance),
                             ('dropout_risk', self.predict_dropout_risk)):
            try:
                prediction = method(student)
            except Exception as e:
                logger.error(
                    f"Prediction {name} failed for student {student.id}: {e}")
                prediction = None
            if prediction is not None:
                results[name] = PerformancePredictionSerializer(prediction).data
        return results


class PatternAnalyzer:
    """خدمة تحليل الأنماط."""

    def __init__(self, school):
        self.school = school

    @staticmethod
    def _grade_pct(grade):
        max_score = float(grade.max_score) or 100.0
        return float(grade.score) / max_score * 100 if max_score else 0.0

    def analyze_attendance_pattern(self, student):
        """تحليل نمط حضور الطالب — أحدث 60 سجلاً مرتبة زمنياً."""
        from schoolx.attendance.models import AttendanceEntry
        from schoolx.reporting.models import PatternAnalysis

        # الأحدث أولاً ثم نعكسها لتصبح زمنية تصاعدية — التحليل على الحديثة
        attendances = list(AttendanceEntry.objects.filter(
            school=self.school,
            is_archived=False,
            enrollment__student=student,
        ).order_by('-date')[:60])

        if len(attendances) < 10:
            return None
        attendances.reverse()

        df = pd.DataFrame([{'date': a.date, 'status': a.status}
                           for a in attendances])
        df['day_of_week'] = pd.to_datetime(df['date']).dt.dayofweek
        df['present'] = (df['status'] == 'present').astype(float)

        day_stats = (df.groupby('day_of_week')['present'].mean()
                     .to_dict())

        weak_days = [day for day, rate in day_stats.items() if rate < 0.7]

        # أطول سلسلة غياب متتالية — مؤشر خطورة مستقل عن المعدل العام
        max_streak = streak = 0
        for status in df['status']:
            if status == 'absent':
                streak += 1
                max_streak = max(max_streak, streak)
            else:
                streak = 0

        DAY_NAMES = {0: 'الاثنين', 1: 'الثلاثاء', 2: 'الأربعاء',
                     3: 'الخميس', 4: 'الجمعة', 5: 'السبت', 6: 'الأحد'}
        weak_names = '، '.join(DAY_NAMES.get(int(d), str(d))
                               for d in weak_days)

        pattern_data = {
            'day_stats': {int(day): float(rate) for day, rate in day_stats.items()},
            'weak_days': [int(day) for day in weak_days],
            'overall_rate': float(df['present'].mean()),
            'max_absence_streak': int(max_streak),
            'sample_size': len(df),
        }

        insights = f"معدل الحضور الكلي: {pattern_data['overall_rate']:.1%}"
        if weak_days:
            insights += f". أيام ضعيفة: {weak_names}"
        if max_streak >= 3:
            insights += f". أطول غياب متتالٍ: {max_streak} أيام"

        recommendations = ("ركز على تحسين الحضور في الأيام المحددة."
                           if weak_days else
                           "الحضور منتظم نسبياً — استمر في المتابعة.")

        analysis = PatternAnalysis.objects.create(
            school=self.school,
            pattern_type=PatternAnalysis.PatternType.ATTENDANCE_PATTERN,
            entity_type='student',
            entity_id=student.id,
            pattern_data=pattern_data,
            confidence=0.8,
            is_significant=len(weak_days) > 0 or max_streak >= 3,
            insights=insights,
            recommendations=recommendations,
        )

        return analysis

    def analyze_grade_trend(self, student):
        """تحليل اتجاه درجات الطالب — أحدث 20 درجة مرتبة زمنياً."""
        from schoolx.assessments.models import Grade
        from schoolx.reporting.models import PatternAnalysis

        # الأحدث أولاً ثم نعكسها — التحليل يجب أن يغطي الفصل الحالي لا الأقدم
        grades = list(Grade.objects.filter(
            school=self.school,
            is_archived=False,
            enrollment__student=student,
        ).select_related('subject')
            .order_by('-academic_year__start_date', 'term', '-created_at')[:20])

        if len(grades) < 5:
            return None
        grades.reverse()

        scores = [self._grade_pct(g) for g in grades]

        if len(scores) >= 2:
            recent_avg = float(np.mean(scores[-5:]))
            earlier_avg = float(np.mean(scores[:5]))
            trend = recent_avg - earlier_avg
        else:
            recent_avg = earlier_avg = trend = 0.0

        pattern_data = {
            'scores': [round(s, 2) for s in scores],
            'trend': round(float(trend), 2),
            'recent_avg': round(float(recent_avg), 2),
            'earlier_avg': round(float(earlier_avg), 2),
            'volatility': round(float(np.std(scores)), 2),
            'sample_size': len(scores),
        }

        if trend > 5:
            insights = "اتجاه إيجابي: تحسن ملحوظ في الأداء"
            is_significant = True
        elif trend < -5:
            insights = "اتجاه سلبي: انخفاض في الأداء"
            is_significant = True
        else:
            insights = "اتجاه مستقر: لا تغير ملحوظ"
            is_significant = False

        recommendations = "تابع الأداء باستمرار وقدم الدعم اللازم."

        analysis = PatternAnalysis.objects.create(
            school=self.school,
            pattern_type=PatternAnalysis.PatternType.GRADE_TREND,
            entity_type='student',
            entity_id=student.id,
            pattern_data=pattern_data,
            confidence=0.75,
            is_significant=is_significant,
            insights=insights,
            recommendations=recommendations,
        )

        return analysis

    def analyze_class_performance(self, school_class):
        """تحليل أداء صف كامل — متوسط كل مادة أضعف المواضيع."""
        from schoolx.assessments.models import Grade
        from schoolx.reporting.models import PatternAnalysis

        grades = (Grade.objects
                  .filter(school=self.school, is_archived=False,
                          enrollment__school_class=school_class,
                          enrollment__is_archived=False)
                  .select_related('subject'))

        if not grades.exists():
            return None

        # التطبيع: الدرجات الخام غير عادلة عند اختلاف max_score —
        # المتوسط يُحسب على النسبة المئوية لكل درجة
        pct_rows = []
        for grade in grades:
            pct_rows.append({'subject': grade.subject.name,
                             'pct': self._grade_pct(grade)})
        if not pct_rows:
            return None
        by_subject = {}
        for row in pct_rows:
            by_subject.setdefault(row['subject'], []).append(row['pct'])

        subject_stats = [{
            'subject': name,
            'average': round(float(np.mean(vals)), 2),
            'count': len(vals),
        } for name, vals in by_subject.items()]
        subject_stats.sort(key=lambda r: r['average'], reverse=True)

        overall = float(np.mean([r['pct'] for r in pct_rows]))
        weak_subjects = [r['subject'] for r in subject_stats
                         if r['average'] < 60]

        pattern_data = {
            'class': school_class.label,
            'overall_average': round(overall, 2),
            'subjects': subject_stats,
            'weak_subjects': weak_subjects,
            'grade_count': len(pct_rows),
        }

        if weak_subjects:
            insights = (f"متوسط الصف العام: {overall:.1f}%. "
                        f"مواد دون 60%: {'، '.join(weak_subjects)}")
            is_significant = True
        else:
            insights = f"متوسط الصف العام: {overall:.1f}%. لا مواد دون مستوى 60%."
            is_significant = False

        analysis = PatternAnalysis.objects.create(
            school=self.school,
            pattern_type=PatternAnalysis.PatternType.CLASS_PERFORMANCE,
            entity_type='class',
            entity_id=school_class.id,
            pattern_data=pattern_data,
            confidence=0.85,
            is_significant=is_significant,
            insights=insights,
            recommendations=("ركّز الخطط العلاجية على المواد الضعيفة."
                             if weak_subjects else
                             "أداء الصف متوازن — استمر بالمتابعة الدورية."),
        )

        return analysis

    def detect_grade_anomalies(self, student):
        """يكشف الدرجات الشاذة إحصائياً (|z| > 2) ضمن درجات الطالب."""
        from schoolx.assessments.models import Grade
        from schoolx.reporting.models import PatternAnalysis

        grades = list(Grade.objects.filter(
            school=self.school,
            is_archived=False,
            enrollment__student=student,
        ).select_related('subject')
            .order_by('-academic_year__start_date', 'term', '-created_at')[:30])

        if len(grades) < 6:
            return None
        grades.reverse()

        scored = [(g, self._grade_pct(g)) for g in grades]
        values = np.array([pct for _, pct in scored])
        mean, std = float(values.mean()), float(values.std())
        if std == 0:
            return None

        anomalies = []
        for grade, pct in scored:
            z = (pct - mean) / std
            if abs(z) > 2:
                anomalies.append({
                    'subject': grade.subject.name,
                    'term': grade.term,
                    'score_pct': round(pct, 2),
                    'z_score': round(float(z), 2),
                    'direction': 'high' if z > 0 else 'low',
                })

        if not anomalies:
            return None

        pattern_data = {
            'mean': round(mean, 2),
            'std': round(std, 2),
            'anomalies': anomalies,
            'sample_size': len(scored),
        }
        low_count = sum(1 for a in anomalies if a['direction'] == 'low')
        insights = (f"رُصد {len(anomalies)} درجة شاذة إحصائياً "
                    f"({low_count} منخفضة) ضمن {len(scored)} درجة.")

        analysis = PatternAnalysis.objects.create(
            school=self.school,
            pattern_type=PatternAnalysis.PatternType.GRADE_ANOMALY,
            entity_type='student',
            entity_id=student.id,
            pattern_data=pattern_data,
            confidence=0.7,
            is_significant=low_count > 0,
            insights=insights,
            recommendations="راجع الدرجات الشاذة المنخفضة — قد تكون خطأ رصد أو ضعف حقيقي.",
        )

        return analysis

    def analyze_subject_performance(self, student):
        """أداء الطالب لكل مادة — متوسط النسبة المئوية وعدد الدرجات،
        مع تمييز المواد الضعيفة والقوية."""
        from schoolx.assessments.models import Grade
        from schoolx.reporting.models import PatternAnalysis

        grades = list(Grade.objects.filter(
            school=self.school,
            is_archived=False,
            enrollment__student=student,
        ).select_related('subject'))

        if len(grades) < 5:
            return None

        by_subject = {}
        for grade in grades:
            bucket = by_subject.setdefault(grade.subject.name, [])
            bucket.append(self._grade_pct(grade))

        subjects = [{
            'subject': name,
            'average': round(float(np.mean(vals)), 2),
            'count': len(vals),
        } for name, vals in by_subject.items()]
        subjects.sort(key=lambda r: r['average'])

        overall = float(np.mean([self._grade_pct(g) for g in grades]))
        weak = [s['subject'] for s in subjects if s['average'] < 60]
        strong = [s['subject'] for s in subjects if s['average'] >= 85]

        pattern_data = {
            'overall_average': round(overall, 2),
            'subjects': subjects,
            'weak_subjects': weak,
            'strong_subjects': strong,
            'grade_count': len(grades),
        }

        if weak:
            insights = (f"متوسط الطالب العام: {overall:.1f}%. "
                        f"مواد دون 60%: {'، '.join(weak)}")
            is_significant = True
        else:
            insights = (f"متوسط الطالب العام: {overall:.1f}%. "
                        "لا مواد دون مستوى 60%.")
            is_significant = False

        analysis = PatternAnalysis.objects.create(
            school=self.school,
            pattern_type=PatternAnalysis.PatternType.SUBJECT_PERFORMANCE,
            entity_type='student',
            entity_id=student.id,
            pattern_data=pattern_data,
            confidence=0.85,
            is_significant=is_significant,
            insights=insights,
            recommendations=("وجّه جهد الدعم على المواد الأضعف أولاً."
                             if weak else
                             "أداء متوازن على المواد — حافظ على الوتيرة."),
        )

        return analysis


class SmartAlertGenerator:
    """مولد التنبيهات الذكية."""

    DEDUPE_DAYS = 7

    def __init__(self, school, user=None):
        self.school = school
        self.user = user

    def _students_map(self, student_ids):
        from schoolx.students.models import Student
        # النشطون فقط — المنسحب/المتخرج لا يستحق تنبيهاً جديداً
        return {s.id: s for s in Student.objects.filter(
            school=self.school, status='active', is_archived=False,
            id__in=student_ids)}

    def _alerted_entity_ids(self, alert_type, entity_ids):
        """معرّفات الطلاب الذين لديهم تنبيه من نفس النوع خلال فترة التكرار."""
        from schoolx.reporting.models import SmartAlert
        if not entity_ids:
            return set()
        since = timezone.now() - timedelta(days=self.DEDUPE_DAYS)
        return set(SmartAlert.objects.filter(
            school=self.school,
            alert_type=alert_type,
            entity_type='student',
            entity_id__in=entity_ids,
            created_at__gte=since,
        ).values_list('entity_id', flat=True))

    def _create_alert(self, alert_type, severity, title, description,
                      entity_id, action_required=True):
        from schoolx.reporting.models import SmartAlert
        return SmartAlert.objects.create(
            school=self.school,
            alert_type=alert_type,
            severity=severity,
            title=title,
            description=description,
            entity_type='student',
            entity_id=entity_id,
            action_required=action_required,
            created_by=self.user,
        )

    def generate_low_performance_alerts(self):
        """تنبيهات الأداء المنخفض — النسبة المئوية لا الدرجة الخام،
        ويقتصر على الدرجات المسجلة حديثاً. يعيد عدد التنبيهات الجديدة."""
        from django.db.models import ExpressionWrapper, F, FloatField
        from schoolx.assessments.models import Grade
        from schoolx.reporting.models import SmartAlert

        # الدرجات القديمة لا تُنذر — نافذة 200 يوم تقريبية تغطي فصلاً دراسياً
        recent_cutoff = timezone.now() - timedelta(days=200)
        low_performance = (Grade.objects
                           .filter(school=self.school, is_archived=False,
                                   max_score__gt=0,
                                   created_at__gte=recent_cutoff)
                           .annotate(percent=ExpressionWrapper(
                               F('score') * 100 / F('max_score'),
                               output_field=FloatField()))
                           .values('enrollment__student')
                           .annotate(avg_score=Avg('percent'), count=Count('id'))
                           .filter(count__gte=3, avg_score__lt=50))

        student_ids = [item['enrollment__student'] for item in low_performance]
        students = self._students_map(student_ids)
        alerted = self._alerted_entity_ids(
            SmartAlert.AlertType.LOW_PERFORMANCE, student_ids)

        created = 0
        for item in low_performance:
            student = students.get(item['enrollment__student'])
            if not student or student.id in alerted:
                continue
            self._create_alert(
                SmartAlert.AlertType.LOW_PERFORMANCE,
                SmartAlert.Severity.WARNING,
                f'أداء منخفض للطالب {student.full_name}',
                f'متوسط الدرجات الحديثة: {float(item["avg_score"]):.1f}%. يُنصح بالتدخل.',
                student.id,
            )
            created += 1
        return created

    def generate_attendance_alerts(self):
        """تنبيهات الغياب المتكرر خلال آخر 30 يوم — استعلامات مجمّعة."""
        from schoolx.attendance.models import AttendanceEntry
        from schoolx.reporting.models import SmartAlert

        cutoff = timezone.now().date() - timedelta(days=30)
        frequent_absences = (AttendanceEntry.objects
                             .filter(school=self.school, is_archived=False,
                                     date__gte=cutoff, status='absent')
                             .values('enrollment__student')
                             .annotate(absent_count=Count('id'))
                             .filter(absent_count__gte=5))

        student_ids = [item['enrollment__student'] for item in frequent_absences]
        students = self._students_map(student_ids)
        alerted = self._alerted_entity_ids(
            SmartAlert.AlertType.ATTENDANCE_ISSUE, student_ids)

        created = 0
        for item in frequent_absences:
            student = students.get(item['enrollment__student'])
            if not student or student.id in alerted:
                continue
            self._create_alert(
                SmartAlert.AlertType.ATTENDANCE_ISSUE,
                SmartAlert.Severity.CRITICAL,
                f'غياب متكرر للطالب {student.full_name}',
                f'غياب {item["absent_count"]} يوماً في آخر 30 يوم.',
                student.id,
            )
            created += 1
        return created

    def generate_dropout_risk_alerts(self):
        """تنبيهات لطلاب لديهم آخر تنبؤ خطر انسحاب مرتفع (آخر 7 أيام)."""
        from schoolx.reporting.models import PerformancePrediction, SmartAlert

        cutoff = timezone.localdate() - timedelta(days=7)
        predictions = (PerformancePrediction.objects
                       .filter(school=self.school, is_archived=False,
                               prediction_type=PerformancePrediction
                               .PredictionType.DROPOUT_RISK,
                               prediction_date__gte=cutoff,
                               predicted_value__gte=60)
                       .order_by('student_id', '-prediction_date', '-created_at'))

        # أحدث تنبؤ لكل طالب — الاستعلام مرتّب فيُؤخذ أول ورود لكل معرّف
        latest = {}
        for prediction in predictions:
            latest.setdefault(prediction.student_id, prediction)

        students = self._students_map(list(latest))
        alerted = self._alerted_entity_ids(
            SmartAlert.AlertType.DROPOUT_RISK, list(latest))

        created = 0
        for student_id, prediction in latest.items():
            student = students.get(student_id)
            if not student or student.id in alerted:
                continue
            risk = float(prediction.predicted_value)
            severity = (SmartAlert.Severity.CRITICAL if risk >= 80
                        else SmartAlert.Severity.WARNING)
            self._create_alert(
                SmartAlert.AlertType.DROPOUT_RISK,
                severity,
                f'خطر انسحاب مرتفع — {student.full_name}',
                f'مؤشر الخطر {risk:.0f}/100 بتاريخ {prediction.prediction_date}.',
                student.id,
            )
            created += 1
        return created

    def generate_behavior_alerts(self):
        """تنبيهات لتراكم النقاط السلوكية السالبة خلال آخر 30 يوم."""
        from schoolx.wellness.models import BehaviorIncident
        from schoolx.reporting.models import SmartAlert

        cutoff = timezone.now().date() - timedelta(days=30)
        rows = (BehaviorIncident.objects
                .filter(school=self.school, is_archived=False,
                        type='negative', date__gte=cutoff)
                .values('student_id')
                .annotate(points=Sum('points'), count=Count('id'))
                .filter(points__lte=-15))

        student_ids = [row['student_id'] for row in rows]
        students = self._students_map(student_ids)
        alerted = self._alerted_entity_ids(
            SmartAlert.AlertType.BEHAVIOR_ISSUE, student_ids)

        created = 0
        for row in rows:
            student = students.get(row['student_id'])
            if not student or student.id in alerted:
                continue
            self._create_alert(
                SmartAlert.AlertType.BEHAVIOR_ISSUE,
                SmartAlert.Severity.WARNING,
                f'تراكم مخالفات سلوكية — {student.full_name}',
                f'مجموع النقاط السالبة {row["points"]} خلال 30 يوم '
                f'({row["count"]} حادثة).',
                student.id,
            )
            created += 1
        return created

    def generate_finance_alerts(self):
        """تنبيهات الأقساط المتأخرة — تجميع لكل طالب على انتسابات نشطة."""
        from django.db.models import F, Q
        from schoolx.finance.models import Installment
        from schoolx.reporting.models import SmartAlert

        today = timezone.localdate()
        overdue_rows = (Installment.objects
                        .filter(school=self.school, is_archived=False,
                                due_date__lt=today, fee__is_archived=False,
                                fee__enrollment__is_archived=False,
                                fee__enrollment__status='active')
                        .annotate(paid_total=Sum('payments__amount',
                                                 filter=Q(payments__is_voided=False,
                                                          payments__is_archived=False)))
                        .filter(Q(paid_total__isnull=True)
                                | Q(paid_total__lt=F('amount')))
                        .values('fee__enrollment__student', 'amount',
                                'paid_total'))

        # الرصيد المتبقي لكل طالب — المبلغ الإجمالي ومدفوعات الأقساط
        # الفرعية لا يجتمعان في تعبير تجميع واحد، لذا يُحسب الفارق هنا
        per_student = {}
        for row in overdue_rows:
            student_id = row['fee__enrollment__student']
            remaining = (row['amount'] or Decimal('0')) \
                - (row['paid_total'] or Decimal('0'))
            bucket = per_student.setdefault(student_id, {'count': 0,
                                                         'remaining': Decimal('0')})
            bucket['count'] += 1
            bucket['remaining'] += remaining

        student_ids = list(per_student)
        students = self._students_map(student_ids)
        alerted = self._alerted_entity_ids(
            SmartAlert.AlertType.FINANCE_ISSUE, student_ids)

        created = 0
        for student_id, stats in per_student.items():
            # تنبيه عند قسمين متأخرين أو رصيد كبير — يتجنب إغراق الحسابات
            if stats['count'] < 2 and stats['remaining'] < Decimal('1000'):
                continue
            student = students.get(student_id)
            if not student or student.id in alerted:
                continue
            severity = (SmartAlert.Severity.CRITICAL
                        if stats['count'] >= 5
                        or stats['remaining'] >= Decimal('5000')
                        else SmartAlert.Severity.WARNING)
            self._create_alert(
                SmartAlert.AlertType.FINANCE_ISSUE,
                severity,
                f'التزامات مالية متأخرة — {student.full_name}',
                f'{stats["count"]} قسط متأخر برصيد متبقٍ '
                f'{float(stats["remaining"]):,.0f}.',
                student.id,
            )
            created += 1
        return created

    def generate_positive_trend_alerts(self):
        """تنبيهات للاتجاهات الإيجابية — أسماء الطلاب تُجلب دفعة واحدة."""
        from schoolx.reporting.models import PatternAnalysis, SmartAlert

        positive_patterns = PatternAnalysis.objects.filter(
            school=self.school,
            is_archived=False,
            is_significant=True,
            insights__contains='إيجابي'
        )

        student_ids = [p.entity_id for p in positive_patterns
                       if p.entity_type == 'student']
        students = self._students_map(student_ids)
        alerted = self._alerted_entity_ids(
            SmartAlert.AlertType.POSITIVE_TREND, student_ids)

        created = 0
        for pattern in positive_patterns:
            if pattern.entity_type != 'student':
                continue
            if pattern.entity_id in alerted:
                continue
            student = students.get(pattern.entity_id)
            name = student.full_name if student else f'#{pattern.entity_id}'
            self._create_alert(
                SmartAlert.AlertType.POSITIVE_TREND,
                SmartAlert.Severity.SUCCESS,
                f'تحسن ملحوظ — {name}',
                pattern.insights,
                pattern.entity_id,
                action_required=False,
            )
            created += 1
        return created

    def generate_pattern_alerts(self):
        """يحوّل التحليلات significant السلبية إلى تنبيهات — بلا تكرار خلال نافذة التهدئة."""
        from schoolx.reporting.models import PatternAnalysis, SmartAlert

        cutoff = timezone.now() - timedelta(days=30)
        patterns = PatternAnalysis.objects.filter(
            school=self.school,
            is_archived=False,
            entity_type='student',
            is_significant=True,
            created_at__gte=cutoff,
        ).order_by('-created_at')

        # أحدث تحليل فقط لكل (نوع، كيان) — لا نكرر نفس النمط القديم
        latest = {}
        for pattern in patterns:
            latest.setdefault((pattern.pattern_type, pattern.entity_id), pattern)

        low_perf, weak_attendance = [], []
        for (pattern_type, entity_id), pattern in latest.items():
            insights = pattern.insights or ''
            if pattern_type == PatternAnalysis.PatternType.GRADE_TREND \
                    and 'سلبي' in insights:
                low_perf.append((entity_id, pattern))
            elif pattern_type == PatternAnalysis.PatternType.GRADE_ANOMALY \
                    and 'منخفضة' in insights:
                low_perf.append((entity_id, pattern))
            elif pattern_type == PatternAnalysis.PatternType.ATTENDANCE_PATTERN:
                data = pattern.pattern_data or {}
                if (data.get('overall_rate', 1) < 0.7
                        or data.get('max_absence_streak', 0) >= 3):
                    weak_attendance.append((entity_id, pattern))

        entity_ids = [pid for pid, _ in low_perf + weak_attendance]
        students = self._students_map(entity_ids)
        alerted_low = self._alerted_entity_ids(
            SmartAlert.AlertType.LOW_PERFORMANCE,
            [pid for pid, _ in low_perf])
        alerted_att = self._alerted_entity_ids(
            SmartAlert.AlertType.ATTENDANCE_ISSUE,
            [pid for pid, _ in weak_attendance])

        created = 0
        for entity_id, pattern in low_perf:
            student = students.get(entity_id)
            if not student or entity_id in alerted_low:
                continue
            self._create_alert(
                SmartAlert.AlertType.LOW_PERFORMANCE,
                SmartAlert.Severity.WARNING,
                f'نمط أكاديمي سلبي — {student.full_name}',
                pattern.insights,
                student.id,
            )
            created += 1
        for entity_id, pattern in weak_attendance:
            student = students.get(entity_id)
            if not student or entity_id in alerted_att:
                continue
            self._create_alert(
                SmartAlert.AlertType.ATTENDANCE_ISSUE,
                SmartAlert.Severity.WARNING,
                f'نمط حضور ضعيف — {student.full_name}',
                pattern.insights,
                student.id,
            )
            created += 1
        return created

    def generate_all(self):
        """يشغّل كل المولّدات دفعة واحدة — يعيد عدداً لكل نوع تنبيه."""
        return {
            'low_performance': self.generate_low_performance_alerts(),
            'attendance': self.generate_attendance_alerts(),
            'dropout_risk': self.generate_dropout_risk_alerts(),
            'behavior': self.generate_behavior_alerts(),
            'finance': self.generate_finance_alerts(),
            'patterns': self.generate_pattern_alerts(),
            'positive_trend': self.generate_positive_trend_alerts(),
        }

    generate_all_alerts = generate_all


class WidgetDataResolver:
    """يحلّ data_source لعنصر لوحة تحكم إلى بيانات حية من قاعدة البيانات."""

    def __init__(self, school):
        self.school = school

    def resolve(self, widget):
        """يعيد {type, value|rows} حسب نوع العنصر ومصدر البيانات."""
        source = widget.data_source or {}
        metric = source.get('metric') or source.get('key') or ''
        days = self._days(source.get('days'), default=14, maximum=90)

        series_resolver = {
            'sx_attendance.daily': lambda: self._attendance_daily(days),
            'sx_finance.monthly': lambda: self._finance_monthly(
                self._days(source.get('months'), default=6, maximum=24)),
            'grades.by_subject': self._grades_by_subject,
            'enrollments.by_class': self._enrollments_by_class,
            'sx_students.by_gender': self._students_by_gender,
        }
        if metric in series_resolver:
            return {'type': 'series', 'metric': metric,
                    'rows': series_resolver[metric]()}

        value_resolvers = {
            'sx_students.active': self._active_students,
            'sx_students.new_month': self._new_students_month,
            'sx_students.new_week': self._new_students_week,
            'enrollments.active': self._active_enrollments,
            'classes.active': self._active_classes,
            'sx_attendance.today_rate': self._attendance_today_rate,
            'sx_attendance.today_records': self._attendance_today_records,
            'sx_attendance.absent_today': self._absent_today,
            'sx_attendance.week_rate': self._attendance_week_rate,
            'grades.average': self._grades_average,
            'grades.pass_rate': self._grades_pass_rate,
            'sx_finance.collected_month': self._collected_month,
            'sx_finance.collected_today': self._collected_today,
            'sx_finance.payable': self._total_payable,
            'sx_finance.outstanding': self._total_outstanding,
            'sx_finance.overdue_installments': self._overdue_installments,
            'sx_finance.expenses_month': self._expenses_month,
            'sx_finance.net_month': self._finance_net_month,
            'sx_students.by_gender': self._students_by_gender,
            'alerts.open': self._open_alerts,
            'alerts.critical': self._critical_alerts,
            'alerts.by_severity': self._alerts_by_severity,
        }
        if metric in value_resolvers:
            return {'type': 'value', 'metric': metric,
                    'value': value_resolvers[metric]()}

        return {'type': 'unknown', 'metric': metric}

    # --------------------------------------------------------------
    # مقاييس القيمة المفردة
    # --------------------------------------------------------------

    def _active_students(self):
        from schoolx.students.models import Student
        return Student.objects.filter(school=self.school, status='active',
                                      is_archived=False).count()

    def _new_students_month(self):
        from schoolx.students.models import Student
        month_start = timezone.localdate().replace(day=1)
        return Student.objects.filter(school=self.school, is_archived=False,
                                      created_at__gte=month_start).count()

    def _new_students_week(self):
        from schoolx.students.models import Student
        week_start = timezone.localdate() - timedelta(days=6)
        return Student.objects.filter(school=self.school, is_archived=False,
                                      created_at__date__gte=week_start).count()

    def _active_enrollments(self):
        from schoolx.academics.models import Enrollment
        return Enrollment.objects.filter(school=self.school, status='active',
                                         is_archived=False).count()

    def _active_classes(self):
        from schoolx.academics.models import SchoolClass
        return SchoolClass.objects.filter(school=self.school,
                                          is_archived=False).count()

    def _attendance_agg(self, start):
        from django.db.models import Q
        from schoolx.attendance.models import AttendanceEntry
        return (AttendanceEntry.objects
                .filter(school=self.school, is_archived=False, date__gte=start)
                .aggregate(total=Count('id'),
                          present=Count('id', filter=Q(status='present'))))

    @staticmethod
    def _rate(agg):
        total = agg['total'] or 0
        return round(agg['present'] / total * 100, 1) if total else None

    def _attendance_today_rate(self):
        return self._rate(self._attendance_agg(timezone.localdate()))

    def _attendance_today_records(self):
        return self._attendance_agg(timezone.localdate())['total'] or 0

    def _attendance_week_rate(self):
        start = timezone.localdate() - timedelta(days=6)
        return self._rate(self._attendance_agg(start))

    def _grades_average(self):
        from schoolx.assessments.models import Grade
        agg = Grade.objects.filter(school=self.school,
                                   is_archived=False).aggregate(
            average=Avg('score'), total=Count('id'))
        return {'average': round(agg['average'], 1)
                if agg['average'] is not None else None,
                'records': agg['total'] or 0}

    def _collected_month(self):
        from schoolx.finance.models import Payment
        month_start = timezone.localdate().replace(day=1)
        return float((Payment.objects.filter(
            school=self.school, is_voided=False, is_archived=False,
            installment__is_archived=False, installment__fee__is_archived=False,
            paid_on__gte=month_start).aggregate(total=Sum('amount'))['total']
            or Decimal('0')))

    def _collected_today(self):
        from schoolx.finance.models import Payment
        return float((Payment.objects.filter(
            school=self.school, is_voided=False, is_archived=False,
            installment__is_archived=False, installment__fee__is_archived=False,
            paid_on=timezone.localdate()).aggregate(total=Sum('amount'))['total']
            or Decimal('0')))

    def _total_payable(self):
        from schoolx.finance.models import StudentFee
        agg = StudentFee.objects.filter(school=self.school,
                                        is_archived=False).aggregate(
            total=Sum('total_amount'), discount=Sum('discount'))
        payable = (agg['total'] or Decimal('0')) - (agg['discount'] or Decimal('0'))
        return float(max(payable, Decimal('0')))

    def _total_outstanding(self):
        return round(self._total_payable() - self._collected_all(), 2)

    def _collected_all(self):
        from schoolx.finance.models import Payment
        return float(Payment.objects.filter(
            school=self.school, is_voided=False, is_archived=False,
            installment__is_archived=False,
            installment__fee__is_archived=False).aggregate(
            total=Sum('amount'))['total'] or Decimal('0'))

    def _overdue_installments(self):
        from django.db.models import F, Q
        from schoolx.finance.models import Installment
        return (Installment.objects.filter(
            school=self.school, is_archived=False,
            due_date__lt=timezone.localdate(), fee__is_archived=False)
            .annotate(paid_total=Sum('payments__amount',
                                     filter=Q(payments__is_voided=False,
                                              payments__is_archived=False)))
            .filter(Q(paid_total__isnull=True) | Q(paid_total__lt=F('amount')))
            .count())

    def _expenses_month(self):
        from schoolx.finance.models import Expense
        today = timezone.localdate()
        return float((Expense.objects.filter(
            school=self.school, is_archived=False,
            spent_on__year=today.year,
            spent_on__month=today.month).aggregate(total=Sum('amount'))['total']
            or Decimal('0')))

    def _open_alerts(self):
        from schoolx.reporting.models import SmartAlert
        return SmartAlert.objects.filter(school=self.school, is_resolved=False,
                                         is_archived=False).count()

    def _critical_alerts(self):
        from schoolx.reporting.models import SmartAlert
        return SmartAlert.objects.filter(
            school=self.school, is_resolved=False, is_archived=False,
            severity=SmartAlert.Severity.CRITICAL).count()

    # --------------------------------------------------------------
    # سلاسل القيم للرسوم البيانية
    # --------------------------------------------------------------

    @staticmethod
    def _days(value, default, maximum):
        try:
            return min(max(int(value), 1), maximum)
        except (TypeError, ValueError):
            return default

    def _attendance_daily(self, days):
        from django.db.models import Q
        from schoolx.attendance.models import AttendanceEntry
        start = timezone.localdate() - timedelta(days=days - 1)
        rows = (AttendanceEntry.objects
                .filter(school=self.school, is_archived=False, date__gte=start)
                .values('date')
                .annotate(total=Count('id'),
                          present=Count('id', filter=Q(status='present')),
                          absent=Count('id', filter=Q(status='absent')),
                          late=Count('id', filter=Q(status='late')),
                          excused=Count('id', filter=Q(status='excused')))
                .order_by('date'))
        return [{
            'date': row['date'].isoformat(),
            'total': row['total'],
            'present': row['present'],
            'absent': row['absent'],
            'late': row['late'],
            'excused': row['excused'],
            'rate': round(row['present'] / row['total'] * 100, 1)
                    if row['total'] else None,
        } for row in rows]

    def _finance_monthly(self, months):
        from django.db.models.functions import TruncMonth
        from schoolx.finance.models import Expense, Payment
        start = timezone.localdate().replace(day=1)
        for _ in range(months - 1):
            start = (start - timedelta(days=1)).replace(day=1)

        collected = (Payment.objects.filter(
            school=self.school, is_voided=False, is_archived=False,
            installment__is_archived=False,
            installment__fee__is_archived=False, paid_on__gte=start)
            .annotate(month=TruncMonth('paid_on'))
            .values('month').annotate(total=Sum('amount')).order_by('month'))
        expenses = (Expense.objects.filter(school=self.school,
                                           is_archived=False,
                                           spent_on__gte=start)
                    .annotate(month=TruncMonth('spent_on'))
                    .values('month').annotate(total=Sum('amount'))
                    .order_by('month'))
        collected_map = {r['month']: r['total'] for r in collected if r['month']}
        expense_map = {r['month']: r['total'] for r in expenses if r['month']}
        return [{
            'month': key.strftime('%Y-%m'),
            'collected': float(collected_map.get(key, Decimal('0'))),
            'expenses': float(expense_map.get(key, Decimal('0'))),
        } for key in sorted(set(collected_map) | set(expense_map))]

    def _grades_by_subject(self):
        from schoolx.assessments.models import Grade
        rows = (Grade.objects.filter(school=self.school, is_archived=False)
                .values('subject__name')
                .annotate(average=Avg('score'), count=Count('id'))
                .order_by('subject__name'))
        return [{
            'subject': row['subject__name'],
            'average': round(row['average'], 1)
                       if row['average'] is not None else None,
            'count': row['count'],
        } for row in rows]

    def _enrollments_by_class(self):
        from schoolx.academics.models import Enrollment
        rows = (Enrollment.objects
                .filter(school=self.school, status='active', is_archived=False)
                .values('school_class__label', 'school_class__grade_number')
                .annotate(count=Count('id'))
                .order_by('school_class__grade_number',
                          'school_class__label'))
        return [{
            'class': row['school_class__label'],
            'grade': row['school_class__grade_number'],
            'students': row['count'],
        } for row in rows]


class InsightGenerator:
    """يشتق سجلات AIInsight من مؤشرات WidgetDataResolver —
    كل بصمة (نوع+عنوان) تُنشأ مرة واحدة خلال فترة التهدئة."""

    TTL_DAYS = 7

    def __init__(self, school):
        self.school = school
        self.resolver = WidgetDataResolver(school)

    def generate_all(self):
        """يشغّل كل المولّدات ويعيد عدد الرؤى الجديدة."""
        return (self._attendance_insight()
                + self._finance_insight()
                + self._academics_insight())

    def _create_once(self, insight_type, priority, title, description,
                     data_source=None, action_required=False,
                     action_suggestion=''):
        from schoolx.reporting.models import AIInsight
        cutoff = timezone.now() - timedelta(days=self.TTL_DAYS)
        exists = AIInsight.objects.filter(
            school=self.school,
            insight_type=insight_type,
            title=title,
            created_at__gte=cutoff,
        ).exists()
        if exists:
            return 0
        AIInsight.objects.create(
            school=self.school,
            insight_type=insight_type,
            priority=priority,
            title=title,
            description=description,
            data_source=data_source or {},
            confidence=0.8,
            action_required=action_required,
            action_suggestion=action_suggestion,
        )
        return 1

    def _attendance_insight(self):
        """مقارنة معدل حضور اليوم بمتوسط الأسبوع — هبوط >=10 نقاط يستحق رؤية."""
        from schoolx.reporting.models import AIInsight

        today_rate = self.resolver._attendance_today_rate()
        week_rate = self.resolver._attendance_week_rate()
        if today_rate is None or week_rate is None:
            return 0
        drop = week_rate - today_rate
        if drop < 10:
            return 0

        return self._create_once(
            AIInsight.InsightType.TREND,
            AIInsight.Priority.HIGH if drop >= 25 else AIInsight.Priority.MEDIUM,
            title='تدهور مفاجئ في معدل الحضور اليومي',
            description=(f'معدل حضور اليوم {today_rate}% مقابل '
                         f'{week_rate}% وسط آخر 7 أيام (هبوط {drop:.1f} نقطة).'),
            data_source={'today_rate': today_rate, 'week_rate': week_rate},
            action_required=True,
            action_suggestion='تحقق من سجل الغياب اليومي وواصل مع أولياء الأمور.',
        )

    def _finance_insight(self):
        """أقساط متأخرة قائمة — المبلغ والأولوية تتدرجان مع الحجم."""
        from schoolx.reporting.models import AIInsight

        overdue = self.resolver._overdue_installments()
        if not overdue:
            return 0
        outstanding = self.resolver._total_outstanding()

        return self._create_once(
            AIInsight.InsightType.ALERT,
            AIInsight.Priority.HIGH if overdue >= 20 else AIInsight.Priority.MEDIUM,
            title=f'{overdue} قسطاً متأخراً السداد',
            description=(f'مستحق متأخر بنحو {outstanding:,.0f} على '
                         f'{overdue} قسطاً تجاوز استحقاقها.'),
            data_source={'overdue_installments': overdue,
                         'outstanding': outstanding},
            action_required=True,
            action_suggestion='راجع قائمة المتأخرين وفعّل تذكيرات الدفع.',
        )

    def _academics_insight(self):
        """متوسط الدرجات العام — انخفاضه تحت 60% يستوجب توصية تدخل."""
        from schoolx.reporting.models import AIInsight

        stats = self.resolver._grades_average() or {}
        average = stats.get('average')
        if average is None or average >= 60:
            return 0

        return self._create_once(
            AIInsight.InsightType.RECOMMENDATION,
            AIInsight.Priority.HIGH if average < 50 else AIInsight.Priority.MEDIUM,
            title=f'متوسط الدرجات العام منخفض: {average}%',
            description=(f'المتوسط العام للدرجات {average}% عبر '
                         f'{stats.get("records", 0)} سجل درجة.'),
            data_source={'grade_average': average,
                         'grade_records': stats.get('records', 0)},
            action_required=True,
            action_suggestion='حلل نقاط الضعف حسب الصف والمادة وفعّل خطط الدعم.',
        )


def run_daily_analysis(school):
    """دورة التحليل اليومية للمدرسة: لقطات + رؤى + تنبيهات.

    تُستدعى من مهمة مجدولة أو نقطة نهاية — تعيد ملخصاً بما أُنشئ.
    """
    snapshots = capture_metrics_snapshot(school)
    insights = InsightGenerator(school).generate_all()
    alerts = SmartAlertGenerator(school).generate_all()
    return {
        'time_series_created': snapshots,
        'insights_created': insights,
        'alerts_created': sum(alerts.values()),
        'alerts_by_type': alerts,
    }


def capture_metrics_snapshot(school):
    """يلتقط مقاييس اليوم في TimeSeriesData — idempotent داخل نفس اليوم."""
    from schoolx.reporting.models import TimeSeriesData

    resolver = WidgetDataResolver(school)
    today = timezone.localdate()
    now = timezone.now()

    snapshot_metrics = [
        ('attendance', 'attendance_rate_today', '%',
         resolver._attendance_today_rate()),
        ('attendance', 'attendance_records_today', 'record',
         resolver._attendance_today_records()),
        ('enrollment', 'active_students', 'student',
         resolver._active_students()),
        ('enrollment', 'active_enrollments', 'enrollment',
         resolver._active_enrollments()),
        ('grades', 'grade_average', '%',
         (resolver._grades_average() or {}).get('average')),
        ('finance', 'collected_month', 'currency',
         resolver._collected_month()),
        ('finance', 'overdue_installments', 'installment',
         resolver._overdue_installments()),
        ('behavior', 'open_alerts', 'alert',
         resolver._open_alerts()),
    ]

    existing = set(TimeSeriesData.objects.filter(
        school=school,
        recorded_at__date=today,
        metadata__source='snapshot',
    ).values_list('metric_name', flat=True))

    created = 0
    for metric_type, name, unit, value in snapshot_metrics:
        if name in existing or value is None:
            continue
        TimeSeriesData.objects.create(
            school=school,
            metric_type=metric_type,
            metric_name=name,
            value=Decimal(str(round(float(value), 2))),
            unit=unit,
            recorded_at=now,
            dimensions={},
            metadata={'source': 'snapshot', 'date': today.isoformat()},
        )
        created += 1
    return created
