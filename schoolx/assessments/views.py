"""نقاط نهاية الامتحانات والدرجات والشهادات."""
from decimal import Decimal

from django.db import transaction
from django.db.models import Avg, Count, F, Q
from django.db.models.deletion import ProtectedError
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.decorators import action
from rest_framework.permissions import SAFE_METHODS
from rest_framework.response import Response

from schoolx.assessments.models import (Certificate, Exam, ExamAnswer, ExamAttempt,
                                     ExamQuestion, Grade)
from schoolx.assessments.serializers import (CertificateSerializer, ExamAttemptSerializer,
                                          ExamQuestionSerializer,
                                          ExamQuestionTakerSerializer, ExamSerializer,
                                          ExamSubmitSerializer, GradeSerializer,
                                          normalize_short_answer)
from schoolx.common.exceptions import DataConflict
from schoolx.common.queryparams import int_param
from schoolx.common.views import SchoolScopedModelViewSet


class ExamViewSet(SchoolScopedModelViewSet):
    """الامتحانات — القراءة لـgrades.view والتعديل لـgrades.manage."""

    queryset = Exam.objects.select_related('subject', 'school_class', 'academic_year')
    serializer_class = ExamSerializer
    read_permission = 'grades.view'
    write_permission = 'grades.manage'

    def filter_queryset(self, queryset):
        params = self.request.query_params
        for field in ('status', 'kind'):
            value = params.get(field)
            if value:
                queryset = queryset.filter(**{field: value})
        for field in ('subject', 'school_class', 'academic_year'):
            value = int_param(params, field)
            if value is not None:
                queryset = queryset.filter(**{f'{field}_id': value})
        return queryset


class ExamQuestionViewSet(SchoolScopedModelViewSet):
    """أسئلة الامتحان الإلكتروني — سؤال لكل ترتيب داخل امتحانه."""

    queryset = ExamQuestion.objects.select_related('exam')
    serializer_class = ExamQuestionSerializer
    read_permission = 'grades.view'
    write_permission = 'grades.manage'
    scope_field = 'exam__school'

    def get_serializer_class(self):
        """قارئ بلا grades.manage (شاشة الأداء) لا يرى الإجابة الصحيحة في الرد أبداً.

        الفرض على الخادم بحذف الحقل من التسلسل، لا بإخفاء الزر — فالمخاطِب
        يستطيع قراءة correct_answer من استجابة JSON لو تُركت.
        """
        if self.request.method in SAFE_METHODS:
            school = getattr(self.request, 'school', None)
            if not self.request.user.can(school, 'grades.manage'):
                return ExamQuestionTakerSerializer
        return ExamQuestionSerializer

    def perform_create(self, serializer):
        # school ليست حقلاً هنا — النطاق يُفرض عبر exam في المسلسل وget_queryset
        serializer.save()

    def perform_update(self, serializer):
        serializer.save()

    def filter_queryset(self, queryset):
        exam = int_param(self.request.query_params, 'exam')
        return queryset.filter(exam_id=exam) if exam is not None else queryset

    @action(detail=False, methods=['post'], url_path='bulk')
    def bulk(self, request):
        """استبدال أسئلة امتحان كامل دفعة واحدة — كل الأسئلة أو لا شيء."""
        exam_id = int_param(request.data, 'exam')
        questions = request.data.get('questions', [])
        exam = Exam.objects.filter(pk=exam_id, school=request.school).first() if exam_id else None
        if exam is None:
            raise serializers.ValidationError({'exam': 'الامتحان غير موجود في هذه المدرسة.'})
        if exam.status in (Exam.Status.ACTIVE, Exam.Status.COMPLETED):
            # حذف الأسئلة يسحب إجابات المحاولات بالجذر (CASCADE)، فذلك يمحو
            # تاريخ محاولة جارية أو مصححة — الجدولة والمسودة فقط قابلة للاستبدال
            raise serializers.ValidationError({'exam': 'لا تُعدَّل أسئلة امتحان نشط أو مكتمل.'})

        serializer_rows = []
        for index, row in enumerate(questions, start=1):
            payload = {**row, 'exam': exam.pk, 'order': row.get('order', index)}
            serializer = ExamQuestionSerializer(data=payload, context={'request': request})
            serializer.is_valid(raise_exception=True)
            serializer_rows.append(serializer.validated_data)

        with transaction.atomic():
            try:
                ExamQuestion.objects.filter(exam=exam).delete()
            except ProtectedError as exc:
                # محاولة مصحَّحة أبقَت إجابات على سؤال من هذه الأسئلة — المحو كان
                # يُسكِت تاريخ أداء قائم، فالرفض 409 أصدق من استثناء 500
                raise DataConflict('لا تُمحى أسئلة لها إجابات في محاولات قائمة.') from exc
            for data in serializer_rows:
                ExamQuestion.objects.create(**data)
        return Response({
            'replaced': len(serializer_rows),
            'results': ExamQuestionSerializer(
                ExamQuestion.objects.filter(exam=exam), many=True,
                context={'request': request}).data,
        }, status=status.HTTP_200_OK)


class ExamAttemptViewSet(SchoolScopedModelViewSet):
    """محاولات الأداء — الطالب لا يكتب الدرجة، الخادم يصحّحها."""

    queryset = ExamAttempt.objects.select_related('exam', 'enrollment__student',
                                                  'enrollment__school_class')
    serializer_class = ExamAttemptSerializer
    read_permission = 'grades.view'
    write_permission = 'grades.manage'
    filterset_fields = None

    def filter_queryset(self, queryset):
        params = self.request.query_params
        status_ = params.get('status')
        if status_:
            queryset = queryset.filter(status=status_)
        for field in ('exam', 'enrollment'):
            value = int_param(params, field)
            if value is not None:
                queryset = queryset.filter(**{f'{field}_id': value})
        return queryset

    @action(detail=False, methods=['post'], url_path='start')
    def start(self, request):
        """فتح محاولة جديدة لطالب في امتحان — تُرفض بعد استنفاد المحاولات."""
        serializer = ExamAttemptSerializer(
            data={'exam': request.data.get('exam'), 'enrollment': request.data.get('enrollment')},
            context={'request': request})
        serializer.is_valid(raise_exception=True)
        serializer.save(school=request.school)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def submit(self, request, pk=None):
        """إرسال إجابات محاولة وتصحيحها على الخادم — الأسئلة الموضوعية فقط."""
        attempt = self.get_object()
        if attempt.status != ExamAttempt.Status.IN_PROGRESS:
            raise DataConflict('هذه المحاولة أُرسلت سابقاً.')

        body = ExamSubmitSerializer(data=request.data)
        body.is_valid(raise_exception=True)

        questions = list(ExamQuestion.objects.filter(exam=attempt.exam))
        if not questions:
            raise serializers.ValidationError({'answers': 'لا أسئلة لهذا الامتحان — لا يمكن التصحيح.'})

        by_id = {q.pk: q for q in questions}
        answers = body.validated_data['answers']
        unknown = [a['question'] for a in answers if a['question'] not in by_id]
        if unknown:
            raise serializers.ValidationError({'answers': f'أسئلة لا تنتمي لهذا الامتحان: {unknown}.'})
        missing = [q.pk for q in questions if q.pk not in {a['question'] for a in answers}]
        if missing:
            raise serializers.ValidationError({'answers': f'إجابات مفقودة لأسئلة: {missing}.'})

        auto_score = Decimal('0')
        with transaction.atomic():
            # إعادة الفحص تحت قفل الصف: إرسالان متزامنان كانا يمرّان معاً
            # بالفحص الخارجي ثم يُصحّح كلٌ منهما المحاولة مرتين
            attempt = ExamAttempt.objects.select_for_update().get(pk=attempt.pk)
            if attempt.status != ExamAttempt.Status.IN_PROGRESS:
                raise DataConflict('هذه المحاولة أُرسلت سابقاً.')
            for row in answers:
                question = by_id[row['question']]
                correct = self._is_correct(question, row.get('answer', ''))
                marks = question.marks if correct else Decimal('0')
                auto_score += marks
                ExamAnswer.objects.update_or_create(
                    attempt=attempt, question=question,
                    defaults={'answer': row.get('answer', ''), 'is_correct': correct,
                              'marks_awarded': marks})
            if attempt.exam.total_marks is not None:
                # مجموع علامات الأسئلة قد يخالف إعداد الامتحان — السقف درجة الامتحان
                auto_score = min(auto_score, attempt.exam.total_marks)
            attempt.auto_score = auto_score
            attempt.status = ExamAttempt.Status.GRADED
            attempt.submitted_at = timezone.now()
            attempt.save(update_fields=['auto_score', 'status', 'submitted_at', 'updated_at'])

        return Response(ExamAttemptSerializer(attempt, context={'request': request}).data)

    @staticmethod
    def _is_correct(question, answer):
        if question.type == ExamQuestion.Type.SHORT_ANSWER:
            return normalize_short_answer(answer) == normalize_short_answer(question.correct_answer)
        return (answer or '').strip().upper() == (question.correct_answer or '').strip().upper()

    @action(detail=True, methods=['get'])
    def answers(self, request, pk=None):
        """مراجعة إجابات محاولة بعد التصحيح."""
        attempt = self.get_object()
        rows = (ExamAnswer.objects.filter(attempt=attempt)
                .select_related('question').order_by('question__order'))
        return Response({
            'score': attempt.auto_score,
            'status': attempt.status,
            'answers': [{
                'question': row.question_id,
                'order': row.question.order,
                'answer': row.answer,
                'isCorrect': row.is_correct,
                'marks': row.marks_awarded,
            } for row in rows],
        })


class GradeViewSet(SchoolScopedModelViewSet):
    """رصد الدرجات — قيد فريد لكل مادة وفصل يمنع ازدواج الرصد."""

    queryset = Grade.objects.select_related('enrollment__student', 'enrollment__school_class',
                                            'subject', 'academic_year')
    serializer_class = GradeSerializer
    read_permission = 'grades.view'
    write_permission = 'grades.manage'

    def filter_queryset(self, queryset):
        params = self.request.query_params
        term = params.get('term')
        if term:
            queryset = queryset.filter(term=term)
        for field in ('subject', 'academic_year', 'enrollment'):
            value = int_param(params, field)
            if value is not None:
                queryset = queryset.filter(**{f'{field}_id': value})
        school_class = int_param(params, 'class')
        if school_class is not None:
            queryset = queryset.filter(enrollment__school_class_id=school_class)
        student = int_param(params, 'student')
        if student is not None:
            queryset = queryset.filter(enrollment__student_id=student)
        return queryset

    @action(detail=False, methods=['get'], url_path='summary')
    def summary(self, request):
        """معدّل الصف لكل مادة — يُحسب على الخادم لا في المتصفح."""
        queryset = self.get_queryset()
        params = request.query_params
        term = params.get('term')
        if term:
            queryset = queryset.filter(term=term)
        for field in ('academic_year',):
            value = int_param(params, field)
            if value is not None:
                queryset = queryset.filter(**{f'{field}_id': value})
        school_class = int_param(params, 'class')
        if school_class is not None:
            queryset = queryset.filter(enrollment__school_class_id=school_class)

        # الناجح من بلغ نصف الدرجة الكلية للدرجة نفسها — عتبة 50 الثابتة كانت
        # تُخطئ في مادة من 25 أو 75 درجة
        rows = (queryset.values('subject_id', 'subject__name')
                .annotate(count=Count('id'), average=Avg('score'),
                          passes=Count('id', filter=Q(score__gte=F('max_score') / 2)))
                .order_by('subject__name'))
        subjects = [{
            'subject': row['subject__name'],
            'count': row['count'],
            'average': round(row['average'], 1) if row['average'] is not None else None,
            'passRate': round(row['passes'] / row['count'] * 100, 1) if row['count'] else 0,
        } for row in rows]
        overall = queryset.aggregate(average=Avg('score'), total=Count('id'))
        return Response({
            'totalRecords': overall['total'],
            'overallAverage': (round(overall['average'], 1)
                               if overall['average'] is not None else None),
            'bySubject': subjects,
        })


class CertificateViewSet(SchoolScopedModelViewSet):
    """الشهادات — الرمز يُسلسَل على الخادم والإصدار يتوقف على صلاحية grades.manage."""

    queryset = Certificate.objects.select_related('student', 'academic_year')
    serializer_class = CertificateSerializer
    read_permission = 'grades.view'
    write_permission = 'grades.manage'

    def filter_queryset(self, queryset):
        params = self.request.query_params
        for field in ('type', 'status'):
            value = params.get(field)
            if value:
                queryset = queryset.filter(**{field: value})
        for field in ('student', 'academic_year'):
            value = int_param(params, field)
            if value is not None:
                queryset = queryset.filter(**{f'{field}_id': value})
        return queryset
