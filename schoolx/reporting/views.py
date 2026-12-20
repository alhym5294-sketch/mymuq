"""تقارير قراءة فقط — التجميعات تُحسب على الخادم تحت رمز reports.view.

كل نقطة نهاية APIView بـGET فقط؛ لا كتابة هنا إطلاقاً لأن الأرقام تُشتق من
جداول النطاقات الأخرى. النطاق المدرسي مفروض في كل استعلام عبر request.school.
"""
import csv
import io
import json
from datetime import timedelta
from decimal import Decimal

from django.db.models import Avg, Count, F, Q, Sum
from django.http import HttpResponse
from django.db.models.functions import TruncMonth
from django.utils import timezone
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound
from rest_framework.response import Response
from rest_framework.views import APIView

from schoolx.academics.models import Enrollment, SchoolClass
from schoolx.assessments.models import Grade
from schoolx.attendance.models import AttendanceEntry
from schoolx.common.permissions import HasScopedPermission
from schoolx.common.queryparams import int_param
from schoolx.common.views import SchoolScopedModelViewSet
from schoolx.finance.models import Expense, Installment, Payment, StudentFee
from schoolx.students.models import Student
from schoolx.reporting.models import (
    CustomReport, Dashboard, DashboardWidget, SavedAnalysis,
    TimeSeriesData, AIInsight, ReportExecution, PerformancePrediction,
    PatternAnalysis, SmartAlert
)
from schoolx.reporting.serializers import (
    CustomReportSerializer, DashboardSerializer, DashboardWidgetSerializer,
    SavedAnalysisSerializer, TimeSeriesDataSerializer, AIInsightSerializer,
    ReportExecutionSerializer, PerformancePredictionSerializer,
    PatternAnalysisSerializer, SmartAlertSerializer
)
from schoolx.reporting.services import (
    PerformancePredictor, PatternAnalyzer, SmartAlertGenerator,
    WidgetDataResolver, ReportGenerator,
)


class ReportView(APIView):
    """أصل التقارير: قراءة فقط برمز reports.view داخل مدرسة الجلسة."""

    permission_classes = [HasScopedPermission]
    read_permission = 'reports.view'
    write_permission = None

    def get(self, request):
        raise NotFound('هذا المسار يقبل GET فقط.')

    @staticmethod
    def money(value):
        return str((value or Decimal('0')).quantize(Decimal('0.01')))

    @staticmethod
    def positive(value):
        return max(value, Decimal('0'))


class OverviewReportView(ReportView):
    """لوحة الأرقام الأولى: طلاب، حضور اليوم، تحصيل مالي، أقساط متأخرة."""

    def get(self, request):
        school = request.school
        today = timezone.localdate()

        students = Student.objects.filter(school=school, status='active',
                                          is_archived=False).count()
        classes = SchoolClass.objects.filter(school=school, is_archived=False).count()
        enrollments = Enrollment.objects.filter(school=school, status='active',
                                                is_archived=False).count()

        attendance = (AttendanceEntry.objects
                      .filter(school=school, is_archived=False, date=today)
                      .aggregate(total=Count('id'),
                                 present=Count('id', filter=Q(status='present'))))
        total_today = attendance['total'] or 0
        attendance_rate = round(attendance['present'] / total_today * 100, 1) if total_today else None

        fees = StudentFee.objects.filter(school=school, is_archived=False).aggregate(
            total=Sum('total_amount'), discount=Sum('discount'))
        payable = self.positive((fees['total'] or Decimal('0')) - (fees['discount'] or Decimal('0')))
        collected = Payment.objects.filter(school=school, is_voided=False, is_archived=False,
                                           installment__is_archived=False,
                                           installment__fee__is_archived=False
                                           ).aggregate(total=Sum('amount'))['total'] or Decimal('0')
        expenses_month = Expense.objects.filter(school=school, is_archived=False,
                                                spent_on__year=today.year,
                                                spent_on__month=today.month
                                                ).aggregate(total=Sum('amount'))['total'] or Decimal('0')

        overdue = self._overdue(school, today)

        return Response({
            'students': students,
            'classes': classes,
            'activeEnrollments': enrollments,
            'attendanceToday': {'recorded': total_today, 'present': attendance['present'],
                                'rate': attendance_rate},
            'finance': {
                'payable': self.money(payable),
                'collected': self.money(collected),
                'outstanding': self.money(self.positive(payable - collected)),
                'collectionRate': round(collected / payable * 100, 1) if payable else None,
                'expensesThisMonth': self.money(expenses_month),
                'overdueInstallments': overdue,
            },
        })

    @staticmethod
    def _overdue(school, today):
        """أقساط تجاوزت استحقاقها وبقي عليها رصيد — التجميع تحت الدفعة غير الملغاة."""
        return (Installment.objects.filter(school=school, is_archived=False,
                                           due_date__lt=today, fee__is_archived=False)
                .annotate(paid_total=Sum('payments__amount',
                                         filter=Q(payments__is_voided=False,
                                                  payments__is_archived=False)))
                .filter(Q(paid_total__isnull=True) | Q(paid_total__lt=F('amount')))
                .count())


class AttendanceDailyReportView(ReportView):
    """حضور آخر N يوم — نسبة الحضور اليومية ونواقص الغياب."""

    def get(self, request):
        days = self._days(request, default=14, maximum=90)
        start = timezone.localdate() - timedelta(days=days - 1)
        rows = (AttendanceEntry.objects
                .filter(school=request.school, is_archived=False,
                        date__gte=start)
                .values('date')
                .annotate(total=Count('id'),
                          present=Count('id', filter=Q(status='present')),
                          absent=Count('id', filter=Q(status='absent')),
                          late=Count('id', filter=Q(status='late')),
                          excused=Count('id', filter=Q(status='excused')))
                .order_by('date'))
        return Response({'days': days, 'rows': [{
            'date': row['date'].isoformat(),
            'total': row['total'],
            'present': row['present'],
            'absent': row['absent'],
            'late': row['late'],
            'excused': row['excused'],
            'rate': round(row['present'] / row['total'] * 100, 1) if row['total'] else None,
        } for row in rows]})

    @staticmethod
    def _days(request, default, maximum):
        raw = request.query_params.get('days')
        if raw is None or not raw.isdigit():
            return default
        return min(max(int(raw), 1), maximum)


class GradesBySubjectReportView(ReportView):
    """متوسط الدرجات ونسب النجاح لكل مادة — قابل للتصفية بالسنة والفصل."""

    def get(self, request):
        queryset = Grade.objects.filter(school=request.school)
        params = request.query_params
        term = params.get('term')
        if term:
            queryset = queryset.filter(term=term)
        academic_year = int_param(params, 'academic_year')
        if academic_year is not None:
            queryset = queryset.filter(academic_year_id=academic_year)
        school_class = int_param(params, 'class')
        if school_class is not None:
            queryset = queryset.filter(enrollment__school_class_id=school_class)

        rows = (queryset.values('subject__name')
                .annotate(count=Count('id'), average=Avg('score'),
                          passes=Count('id', filter=Q(score__gte=F('max_score') / 2)))
                .order_by('subject__name'))
        overall = queryset.aggregate(average=Avg('score'), total=Count('id'))
        return Response({
            'totalRecords': overall['total'],
            'overallAverage': (round(overall['average'], 1)
                               if overall['average'] is not None else None),
            'bySubject': [{
                'subject': row['subject__name'],
                'count': row['count'],
                'average': round(row['average'], 1) if row['average'] is not None else None,
                'passRate': round(row['passes'] / row['count'] * 100, 1) if row['count'] else 0,
            } for row in rows],
        })


class FinanceMonthlyReportView(ReportView):
    """تحصيل مقابل مصروف لكل شهر — الدفعات الملغاة خارج الحساب."""

    def get(self, request):
        months = AttendanceDailyReportView._days(request, 6, 24)
        start = timezone.localdate().replace(day=1)
        for _ in range(months - 1):
            start = (start - timedelta(days=1)).replace(day=1)

        collected = (Payment.objects.filter(school=request.school, is_voided=False,
                                             is_archived=False,
                                             installment__is_archived=False,
                                             installment__fee__is_archived=False,
                                             paid_on__gte=start)
                     .annotate(month=TruncMonth('paid_on'))
                     .values('month').annotate(total=Sum('amount')).order_by('month'))
        expenses = (Expense.objects.filter(school=request.school, is_archived=False,
                                           spent_on__gte=start)
                    .annotate(month=TruncMonth('spent_on'))
                    .values('month').annotate(total=Sum('amount')).order_by('month'))
        collected_map = {row['month']: row['total'] for row in collected if row['month']}
        expense_map = {row['month']: row['total'] for row in expenses if row['month']}
        keys = sorted(set(collected_map) | set(expense_map))
        return Response({'months': [{
            'month': key.strftime('%Y-%m'),
            'collected': self.money(collected_map.get(key, Decimal('0'))),
            'expenses': self.money(expense_map.get(key, Decimal('0'))),
        } for key in keys]})


class ExecutiveSummaryReportView(ReportView):
    """ملخص تنفيذي واحد: كل مؤشرات اللوحة في استجابة موحّدة للإدارة."""

    def get(self, request):
        school = request.school
        today = timezone.localdate()
        month_start = today.replace(day=1)

        # الطلاب والانتسابات
        students_active = Student.objects.filter(
            school=school, status='active', is_archived=False).count()
        students_new_month = Student.objects.filter(
            school=school, is_archived=False,
            created_at__gte=month_start).count()
        enrollments_active = Enrollment.objects.filter(
            school=school, status='active', is_archived=False).count()

        # الحضور: اليوم + آخر 7 أيام
        attendance_today = (AttendanceEntry.objects
                            .filter(school=school, is_archived=False,
                                    date=today)
                            .aggregate(total=Count('id'),
                                      present=Count('id', filter=Q(status='present')),
                                      absent=Count('id', filter=Q(status='absent'))))
        week_start = today - timedelta(days=6)
        attendance_week = (AttendanceEntry.objects
                           .filter(school=school, is_archived=False,
                                   date__gte=week_start)
                           .aggregate(total=Count('id'),
                                     present=Count('id', filter=Q(status='present'))))

        # الدرجات: متوسط عام هذا الفصل
        grades_avg = Grade.objects.filter(school=school,
                                           is_archived=False).aggregate(
            average=Avg('score'), total=Count('id'))

        # المالية: محصّل هذا الشهر مقابل مستحق
        collected_month = Payment.objects.filter(
            school=school, is_voided=False, is_archived=False,
            installment__is_archived=False, installment__fee__is_archived=False,
            paid_on__gte=month_start).aggregate(total=Sum('amount'))['total'] or Decimal('0')
        fees = StudentFee.objects.filter(school=school, is_archived=False).aggregate(
            total=Sum('total_amount'), discount=Sum('discount'))
        payable = self.positive((fees['total'] or Decimal('0')) - (fees['discount'] or Decimal('0')))
        overdue_count = OverviewReportView._overdue(school, today)

        # التنبيهات الذكية غير المحلولة
        open_alerts = SmartAlert.objects.filter(
            school=school, is_resolved=False, is_archived=False
        ).values('severity').annotate(count=Count('id'))
        alerts_by_severity = {row['severity']: row['count'] for row in open_alerts}

        # أعلى 5 طلاب انتشاراً للغياب هذا الشهر
        top_absent = list(
            AttendanceEntry.objects.filter(
                school=school, is_archived=False, status='absent',
                date__gte=month_start)
            .values('enrollment__student__full_name')
            .annotate(absent=Count('id'))
            .order_by('-absent')[:5])

        return Response({
            'asOf': today.isoformat(),
            'students': {
                'active': students_active,
                'newThisMonth': students_new_month,
                'activeEnrollments': enrollments_active,
            },
            'attendance': {
                'today': {
                    'recorded': attendance_today['total'] or 0,
                    'present': attendance_today['present'] or 0,
                    'absent': attendance_today['absent'] or 0,
                    'rate': round(attendance_today['present'] / attendance_today['total'] * 100, 1)
                            if attendance_today['total'] else None,
                },
                'last7Days': {
                    'recorded': attendance_week['total'] or 0,
                    'rate': round(attendance_week['present'] / attendance_week['total'] * 100, 1)
                            if attendance_week['total'] else None,
                },
            },
            'academics': {
                'gradeRecords': grades_avg['total'] or 0,
                'gradeAverage': round(grades_avg['average'], 1)
                                if grades_avg['average'] is not None else None,
            },
            'finance': {
                'collectedThisMonth': self.money(collected_month),
                'totalPayable': self.money(payable),
                'overdueInstallments': overdue_count,
            },
            'alerts': {
                'open': sum(alerts_by_severity.values()),
                'bySeverity': alerts_by_severity,
            },
            'topAbsentStudents': [{
                'student': row['enrollment__student__full_name'],
                'absentDays': row['absent'],
            } for row in top_absent],
        })


class DailyAnalysisView(APIView):
    """تشغيل دورة التحليل اليومية: لقطات + رؤى + تنبيهات — POST فقط."""

    permission_classes = [HasScopedPermission]
    read_permission = 'reports.view'
    write_permission = 'reports.manage'

    def post(self, request):
        from schoolx.reporting.services import run_daily_analysis
        return Response(run_daily_analysis(request.school))


class EnrollmentByClassReportView(ReportView):
    """توزيع الطلاب على الصفوف — الانتسابات النشطة غير المؤرشفة."""

    def get(self, request):
        rows = (Enrollment.objects
                .filter(school=request.school, status='active', is_archived=False)
                .values('school_class__label', 'school_class__grade_number')
                .annotate(count=Count('id'))
                .order_by('school_class__grade_number', 'school_class__label'))
        return Response({'classes': [{
            'label': row['school_class__label'],
            'grade': row['school_class__grade_number'],
            'students': row['count'],
        } for row in rows]})


class CustomReportViewSet(SchoolScopedModelViewSet):
    """التقارير المخصصة التي يُنشئها المستخدمون."""

    queryset = CustomReport.objects.all()
    serializer_class = CustomReportSerializer
    read_permission = 'reports.view'
    write_permission = 'reports.manage'

    def filter_queryset(self, queryset):
        params = self.request.query_params
        report_type = params.get('report_type')
        if report_type:
            queryset = queryset.filter(report_type=report_type)
        if params.get('favorite') in ('1', 'true'):
            queryset = queryset.filter(is_favorite=True)
        return queryset

    @action(detail=True, methods=['post'])
    def execute(self, request, pk=None):
        """تنفيذ التقرير وتوليد البيانات."""
        report = self.get_object()
        generator = ReportGenerator(request.school)
        result = generator.generate_report(report, request.user)

        return Response(result)

    @action(detail=True, methods=['post'])
    def toggle_favorite(self, request, pk=None):
        """تبديل حالة المفضلة."""
        report = self.get_object()
        report.is_favorite = not report.is_favorite
        report.updated_by = request.user
        report.save(update_fields=['is_favorite', 'updated_by', 'updated_at'])
        return Response(CustomReportSerializer(report, context={'request': request}).data)

    @action(detail=True, methods=['post'])
    def duplicate(self, request, pk=None):
        """نسخ تقرير مخصص بكل إعداداته."""
        report = self.get_object()
        clone = CustomReport.objects.create(
            school=report.school,
            name=f'{report.name} (نسخة)'[:160],
            description=report.description,
            report_type=report.report_type,
            filters=report.filters,
            columns=report.columns,
            group_by=report.group_by,
            aggregations=report.aggregations,
            sort_by=report.sort_by,
            export_format=report.export_format,
            is_favorite=False,
            created_by=request.user,
        )
        return Response(CustomReportSerializer(clone, context={'request': request}).data,
                        status=201)

    @action(detail=True, methods=['get'])
    def export(self, request, pk=None):
        """تصدير التقرير CSV — ?format=csv أو تنسيق التقرير المخزّن.

        التنفيذ يُسجَّل كـReportExecution كالمعتاد، والملف يحمل BOM
        ليظهر العربي سليماً عند فتحه في Excel.
        """
        report = self.get_object()
        fmt = (request.query_params.get('format')
               or report.export_format or 'csv').lower()
        if fmt != 'csv':
            return Response(
                {'error': f'صيغة التصدير {fmt} غير مدعومة — المتاح حالياً CSV.'},
                status=400)

        generator = ReportGenerator(request.school)
        execution = generator.generate_report(report, request.user)
        result_data = execution.get('result_data') or {}
        if execution.get('status') == 'failed':
            return Response({'error': execution.get('error_message')
                             or 'فشل تنفيذ التقرير.'}, status=400)

        rows = result_data.get('rows') or []
        fieldnames = []
        for row in rows:
            for key in row:
                if key not in fieldnames:
                    fieldnames.append(key)

        response = HttpResponse(content_type='text/csv; charset=utf-8-sig')
        response['Content-Disposition'] = (
            f'attachment; filename="report-{report.id}.csv"')
        writer = csv.DictWriter(response, fieldnames=fieldnames,
                                extrasaction='ignore')
        writer.writeheader()
        for row in rows:
            writer.writerow({k: ReportGenerator._jsonable(v)
                             for k, v in row.items()})
        return response


class ReportExecutionViewSet(SchoolScopedModelViewSet):
    """سجلات تنفيذ التقارير."""

    queryset = ReportExecution.objects.select_related('report', 'executed_by')
    serializer_class = ReportExecutionSerializer
    read_permission = 'reports.view'
    write_permission = None  # قراءة فقط

    def filter_queryset(self, queryset):
        report = int_param(self.request.query_params, 'report')
        if report is not None:
            queryset = queryset.filter(report_id=report)
        return queryset


class PerformancePredictionViewSet(SchoolScopedModelViewSet):
    """تنبؤات أداء الطلاب."""

    queryset = PerformancePrediction.objects.select_related('student')
    serializer_class = PerformancePredictionSerializer
    read_permission = 'reports.view'
    write_permission = 'reports.manage'

    def filter_queryset(self, queryset):
        params = self.request.query_params
        student = int_param(params, 'student')
        if student is not None:
            queryset = queryset.filter(student_id=student)
        prediction_type = params.get('prediction_type')
        if prediction_type:
            queryset = queryset.filter(prediction_type=prediction_type)
        return queryset

    @action(detail=False, methods=['post'])
    def predict_grades(self, request):
        """تنبؤ الدرجات لطالب معين."""
        student_id = request.data.get('student_id')
        if not student_id:
            return Response({'error': 'student_id required'}, status=400)

        from schoolx.students.models import Student
        try:
            student = Student.objects.get(id=student_id, school=request.school)
        except Student.DoesNotExist:
            return Response({'error': 'Student not found'}, status=404)

        subject_id = request.data.get('subject_id')
        if subject_id in (None, ''):
            subject_id = None
        else:
            try:
                subject_id = int(subject_id)
            except (TypeError, ValueError):
                return Response({'error': 'subject_id يجب أن يكون رقماً'},
                                status=400)

        predictor = PerformancePredictor(request.school)
        prediction = predictor.predict_grades(student, subject=subject_id)

        if prediction:
            return Response(PerformancePredictionSerializer(prediction).data)
        return Response({'error': 'Insufficient data for prediction'}, status=400)

    @action(detail=False, methods=['post'])
    def predict_attendance(self, request):
        """تنبؤ الحضور لطالب معين."""
        student_id = request.data.get('student_id')
        if not student_id:
            return Response({'error': 'student_id required'}, status=400)

        from schoolx.students.models import Student
        try:
            student = Student.objects.get(id=student_id, school=request.school)
        except Student.DoesNotExist:
            return Response({'error': 'Student not found'}, status=404)

        predictor = PerformancePredictor(request.school)
        prediction = predictor.predict_attendance(student)

        if prediction:
            return Response(PerformancePredictionSerializer(prediction).data)
        return Response({'error': 'Insufficient data for prediction'}, status=400)

    @action(detail=False, methods=['post'])
    def predict_dropout_risk(self, request):
        """تنبؤ خطر الانسحاب لطالب معين."""
        student_id = request.data.get('student_id')
        if not student_id:
            return Response({'error': 'student_id required'}, status=400)

        from schoolx.students.models import Student
        try:
            student = Student.objects.get(id=student_id, school=request.school)
        except Student.DoesNotExist:
            return Response({'error': 'Student not found'}, status=404)

        predictor = PerformancePredictor(request.school)
        prediction = predictor.predict_dropout_risk(student)

        if prediction:
            return Response(PerformancePredictionSerializer(prediction).data)
        return Response({'error': 'Insufficient data for prediction'}, status=400)

    @action(detail=False, methods=['post'])
    def predict_all(self, request):
        """يشغّل التنبؤات الثلاثة للطالب ويعيد الناجح منها."""
        student_id = request.data.get('student_id')
        if not student_id:
            return Response({'error': 'student_id required'}, status=400)

        from schoolx.students.models import Student
        try:
            student = Student.objects.get(id=student_id, school=request.school)
        except Student.DoesNotExist:
            return Response({'error': 'Student not found'}, status=404)

        predictor = PerformancePredictor(request.school)
        results = predictor.predict_all(student)
        if not results:
            return Response({'error': 'Insufficient data for prediction'},
                            status=400)
        return Response({'student': student_id, 'predictions': results})


class PatternAnalysisViewSet(SchoolScopedModelViewSet):
    """تحليلات الأنماط."""

    queryset = PatternAnalysis.objects.all()
    serializer_class = PatternAnalysisSerializer
    read_permission = 'reports.view'
    write_permission = 'reports.manage'

    def filter_queryset(self, queryset):
        params = self.request.query_params
        pattern_type = params.get('pattern_type')
        if pattern_type:
            queryset = queryset.filter(pattern_type=pattern_type)
        entity_type = params.get('entity_type')
        if entity_type:
            queryset = queryset.filter(entity_type=entity_type)
        entity_id = int_param(params, 'entity_id')
        if entity_id is not None:
            queryset = queryset.filter(entity_id=entity_id)
        return queryset

    @action(detail=False, methods=['post'])
    def analyze_attendance(self, request):
        """تحليل نمط الحضور لطالب معين."""
        student_id = request.data.get('student_id')
        if not student_id:
            return Response({'error': 'student_id required'}, status=400)

        from schoolx.students.models import Student
        try:
            student = Student.objects.get(id=student_id, school=request.school)
        except Student.DoesNotExist:
            return Response({'error': 'Student not found'}, status=404)

        analyzer = PatternAnalyzer(request.school)
        analysis = analyzer.analyze_attendance_pattern(student)

        if analysis:
            return Response(PatternAnalysisSerializer(analysis).data)
        return Response({'error': 'Insufficient data for analysis'}, status=400)

    @action(detail=False, methods=['post'])
    def analyze_grade_trend(self, request):
        """تحليل اتجاه الدرجات لطالب معين."""
        student_id = request.data.get('student_id')
        if not student_id:
            return Response({'error': 'student_id required'}, status=400)

        from schoolx.students.models import Student
        try:
            student = Student.objects.get(id=student_id, school=request.school)
        except Student.DoesNotExist:
            return Response({'error': 'Student not found'}, status=404)

        analyzer = PatternAnalyzer(request.school)
        analysis = analyzer.analyze_grade_trend(student)

        if analysis:
            return Response(PatternAnalysisSerializer(analysis).data)
        return Response({'error': 'Insufficient data for analysis'}, status=400)

    @action(detail=False, methods=['post'])
    def analyze_class(self, request):
        """تحليل أداء صف كامل — متوسط كل مادة وأضعف المواضيع."""
        class_id = request.data.get('class_id')
        if not class_id:
            return Response({'error': 'class_id required'}, status=400)

        school_class = SchoolClass.objects.filter(
            id=class_id, school=request.school, is_archived=False).first()
        if not school_class:
            return Response({'error': 'Class not found'}, status=404)

        analyzer = PatternAnalyzer(request.school)
        analysis = analyzer.analyze_class_performance(school_class)

        if analysis:
            return Response(PatternAnalysisSerializer(analysis).data)
        return Response({'error': 'Insufficient data for analysis'}, status=400)

    @action(detail=False, methods=['post'])
    def analyze_subject(self, request):
        """تحليل أداء مادة عبر الصفوف — يكشف أضعف الصفوف."""
        subject_id = request.data.get('subject_id')
        if not subject_id:
            return Response({'error': 'subject_id required'}, status=400)

        from schoolx.academics.models import Subject
        subject = Subject.objects.filter(
            id=subject_id, school=request.school,
            is_archived=False).first()
        if not subject:
            return Response({'error': 'Subject not found'}, status=404)

        analyzer = PatternAnalyzer(request.school)
        analysis = analyzer.analyze_subject_schoolwide(subject)

        if analysis:
            return Response(PatternAnalysisSerializer(analysis).data)
        return Response({'error': 'Insufficient data for analysis'}, status=400)

    @action(detail=False, methods=['post'])
    def detect_anomalies(self, request):
        """كشف الدرجات الشاذة إحصائياً لطالب معين."""
        student_id = request.data.get('student_id')
        if not student_id:
            return Response({'error': 'student_id required'}, status=400)

        from schoolx.students.models import Student
        try:
            student = Student.objects.get(id=student_id, school=request.school)
        except Student.DoesNotExist:
            return Response({'error': 'Student not found'}, status=404)

        analyzer = PatternAnalyzer(request.school)
        analysis = analyzer.detect_grade_anomalies(student)

        if analysis:
            return Response(PatternAnalysisSerializer(analysis).data)
        return Response({'error': 'No anomalies detected or insufficient data'},
                        status=400)


class SmartAlertViewSet(SchoolScopedModelViewSet):
    """التنبيهات الذكية."""

    queryset = SmartAlert.objects.prefetch_related('related_users')
    serializer_class = SmartAlertSerializer
    read_permission = 'reports.view'
    write_permission = 'reports.manage'

    def filter_queryset(self, queryset):
        params = self.request.query_params
        alert_type = params.get('alert_type')
        if alert_type:
            queryset = queryset.filter(alert_type=alert_type)
        severity = params.get('severity')
        if severity:
            queryset = queryset.filter(severity=severity)
        if params.get('resolved') in ('1', 'true'):
            queryset = queryset.filter(is_resolved=True)
        elif params.get('resolved') in ('0', 'false'):
            queryset = queryset.filter(is_resolved=False)
        return queryset

    @action(detail=True, methods=['post'])
    def resolve(self, request, pk=None):
        """حل التنبيه."""
        alert = self.get_object()
        alert.is_resolved = True
        alert.resolved_at = timezone.now()
        alert.action_taken = request.data.get('action_taken', '')
        alert.updated_by = request.user
        alert.save(update_fields=['is_resolved', 'resolved_at', 'action_taken',
                                  'updated_by', 'updated_at'])
        return Response(SmartAlertSerializer(alert, context={'request': request}).data)

    ALERT_GENERATORS = {
        'low_performance': 'generate_low_performance_alerts',
        'attendance': 'generate_attendance_alerts',
        'attendance_issue': 'generate_attendance_alerts',
        'dropout_risk': 'generate_dropout_risk_alerts',
        'behavior': 'generate_behavior_alerts',
        'behavior_issue': 'generate_behavior_alerts',
        'finance': 'generate_finance_alerts',
        'positive_trend': 'generate_positive_trend_alerts',
    }

    @action(detail=False, methods=['post'])
    def generate_alerts(self, request):
        """توليد تنبيهات ذكية جديدة — alert_type اختياري يشغّل مولّداً واحداً."""
        generator = SmartAlertGenerator(request.school, user=request.user)
        alert_type = request.data.get('alert_type')

        method_name = self.ALERT_GENERATORS.get(alert_type)
        if method_name:
            result = {alert_type: getattr(generator, method_name)()}
        else:
            result = generator.generate_all()

        return Response({'message': 'Alerts generated successfully', 'created': result})

    @action(detail=False, methods=['post'])
    def run_daily(self, request):
        """يشغّل الدورة التحليلية اليومية كاملة: لقطات + رؤى + تنبيهات."""
        from schoolx.reporting.services import run_daily_analysis
        return Response(run_daily_analysis(request.school))


class DashboardViewSet(SchoolScopedModelViewSet):
    """لوحات التحكم التفاعلية."""

    queryset = Dashboard.objects.select_related('created_by')
    serializer_class = DashboardSerializer
    read_permission = 'reports.view'
    write_permission = 'reports.manage'

    def filter_queryset(self, queryset):
        if self.request.query_params.get('default') in ('1', 'true'):
            queryset = queryset.filter(is_default=True)
        return queryset

    @action(detail=True, methods=['post'])
    def set_default(self, request, pk=None):
        """تعيين اللوحة كافتراضية."""
        dashboard = self.get_object()
        Dashboard.objects.filter(school=request.school, is_default=True).update(is_default=False)
        dashboard.is_default = True
        dashboard.updated_by = request.user
        dashboard.save(update_fields=['is_default', 'updated_by', 'updated_at'])
        return Response(DashboardSerializer(dashboard, context={'request': request}).data)


class DashboardWidgetViewSet(SchoolScopedModelViewSet):
    """عناصر لوحة التحكم."""

    queryset = DashboardWidget.objects.select_related('dashboard')
    serializer_class = DashboardWidgetSerializer
    read_permission = 'reports.view'
    write_permission = 'reports.manage'

    def filter_queryset(self, queryset):
        dashboard = int_param(self.request.query_params, 'dashboard')
        if dashboard is not None:
            queryset = queryset.filter(dashboard_id=dashboard)
        return queryset

    @action(detail=True, methods=['get'])
    def data(self, request, pk=None):
        """يحلّ data_source للعنصر إلى بيانات حية من قاعدة البيانات."""
        widget = self.get_object()
        from schoolx.reporting.services import WidgetDataResolver
        return Response(WidgetDataResolver(request.school).resolve(widget))


class SavedAnalysisViewSet(SchoolScopedModelViewSet):
    """التحليلات المحفوظة."""

    queryset = SavedAnalysis.objects.select_related('created_by')
    serializer_class = SavedAnalysisSerializer
    read_permission = 'reports.view'
    write_permission = 'reports.manage'

    def filter_queryset(self, queryset):
        params = self.request.query_params
        analysis_type = params.get('analysis_type')
        if analysis_type:
            queryset = queryset.filter(analysis_type=analysis_type)
        if params.get('shared') in ('1', 'true'):
            queryset = queryset.filter(is_shared=True)
        return queryset


class TimeSeriesDataViewSet(SchoolScopedModelViewSet):
    """بيانات التسلسل الزمني."""

    queryset = TimeSeriesData.objects.all()
    serializer_class = TimeSeriesDataSerializer
    read_permission = 'reports.view'
    write_permission = 'reports.manage'

    def filter_queryset(self, queryset):
        params = self.request.query_params
        metric_type = params.get('metric_type')
        if metric_type:
            queryset = queryset.filter(metric_type=metric_type)
        return queryset

    @action(detail=False, methods=['post'])
    def snapshot(self, request):
        """يلتقط لقطات مقاييس اليوم في TimeSeriesData — idempotent."""
        from schoolx.reporting.services import capture_metrics_snapshot
        created = capture_metrics_snapshot(request.school)
        return Response({'created': created})


class AIInsightViewSet(SchoolScopedModelViewSet):
    """الرؤى الذكية من الذكاء الاصطناعي."""

    queryset = AIInsight.objects.all()
    serializer_class = AIInsightSerializer
    read_permission = 'reports.view'
    write_permission = 'reports.manage'

    def filter_queryset(self, queryset):
        params = self.request.query_params
        insight_type = params.get('insight_type')
        if insight_type:
            queryset = queryset.filter(insight_type=insight_type)
        priority = params.get('priority')
        if priority:
            queryset = queryset.filter(priority=priority)
        if params.get('acknowledged') in ('1', 'true'):
            queryset = queryset.filter(acknowledged=True)
        elif params.get('acknowledged') in ('0', 'false'):
            queryset = queryset.filter(acknowledged=False)
        return queryset

    @action(detail=True, methods=['post'])
    def acknowledge(self, request, pk=None):
        """الاعتراف بالرؤية."""
        insight = self.get_object()
        insight.acknowledged = True
        insight.acknowledged_by = request.user
        insight.acknowledged_at = timezone.now()
        insight.save(update_fields=['acknowledged', 'acknowledged_by', 'acknowledged_at'])
        return Response(AIInsightSerializer(insight, context={'request': request}).data)

    @action(detail=False, methods=['post'])
    def generate(self, request):
        """يشتق رؤى ذكية جديدة من مؤشرات المدرسة الحالية."""
        from schoolx.reporting.services import InsightGenerator
        created = InsightGenerator(request.school).generate_all()
        return Response({'created': created})
