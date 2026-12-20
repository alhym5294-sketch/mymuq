"""مسلسّلات الامتحانات والدرجات والشهادات."""
from decimal import Decimal

from rest_framework import serializers

from schoolx.assessments.models import (Certificate, Exam, ExamAnswer, ExamAttempt,
                                     ExamQuestion, Grade)
from schoolx.common.serializers import ScopedFKMixin

# حرف الخيار كما في الواجهة: A، B، C … يقابله عنصر في مصفوفة options
OPTION_LETTERS = 'ABCDEFGH'


def next_certificate_code(school):
    """TRN-<سنة>-<تسلسل> داخل المدرسة — أول رقم حر، لا اعتماد على عدّ قد يتزامن."""
    from django.utils import timezone

    from schoolx.assessments.models import Certificate

    prefix = f'TRN-{timezone.localdate().year}'
    taken = set(Certificate.objects.filter(school=school, code__startswith=prefix)
                .values_list('code', flat=True))
    counter = 1
    while f'{prefix}-{counter:03d}' in taken:
        counter += 1
    return f'{prefix}-{counter:03d}'


def normalize_short_answer(value):
    """توحيد نص الإجابة القصيرة: تجاهل حالة الأحرف والمسافات الزائدة."""
    return ' '.join((value or '').split()).casefold()


class ExamSerializer(ScopedFKMixin, serializers.ModelSerializer):
    subject_name = serializers.CharField(source='subject.name', read_only=True)
    class_label = serializers.CharField(source='school_class.label', read_only=True)
    questions_count = serializers.IntegerField(source='questions.count', read_only=True)

    class Meta:
        model = Exam
        fields = ('id', 'name', 'kind', 'status', 'subject', 'subject_name',
                  'school_class', 'class_label', 'academic_year', 'date',
                  'duration_minutes', 'total_marks', 'passing_marks', 'instructions',
                  'allow_retake', 'max_attempts', 'questions_count')
        read_only_fields = ('id', 'subject_name', 'class_label', 'questions_count')

    def validate(self, attrs):
        exam = self.instance
        total = attrs.get('total_marks', getattr(exam, 'total_marks', None))
        passing = attrs.get('passing_marks', getattr(exam, 'passing_marks', None))
        if total is not None and passing is not None and passing > total:
            raise serializers.ValidationError({'passing_marks': 'درجة النجاح أعلى من الدرجة الكلية.'})

        kind = attrs.get('kind', getattr(exam, 'kind', Exam.Kind.ONLINE))
        status = attrs.get('status', getattr(exam, 'status', Exam.Status.SCHEDULED))
        if kind == Exam.Kind.WRITTEN and status == Exam.Status.ACTIVE:
            raise serializers.ValidationError({'status': 'الامتحان الورقي لا يُداء إلكترونياً.'})

        allow_retake = attrs.get('allow_retake', getattr(exam, 'allow_retake', False))
        max_attempts = attrs.get('max_attempts', getattr(exam, 'max_attempts', 1))
        if not allow_retake and max_attempts > 1:
            raise serializers.ValidationError(
                {'max_attempts': 'الإعادة غير مسموحة؛ اجعل أقصى المحاولات ١ أو فعّل الإعادة.'})

        school = self.context['request'].school
        for field in ('subject', 'school_class', 'academic_year'):
            obj = attrs.get(field) or getattr(exam, field, None)
            if obj is None:
                continue
            owner = getattr(obj, 'school', None)
            if owner and owner.pk != school.pk:
                raise serializers.ValidationError({field: 'لا يتبع المدرسة الحالية.'})

        # الانتقال من حالة إلى حالة لا يُقبل إلا عبر مسار منطقي واحد
        if exam and attrs.get('status') and attrs['status'] != exam.status:
            allowed = {
                Exam.Status.DRAFT: {Exam.Status.SCHEDULED, Exam.Status.CANCELLED},
                Exam.Status.SCHEDULED: {Exam.Status.ACTIVE, Exam.Status.COMPLETED,
                                        Exam.Status.CANCELLED},
                Exam.Status.ACTIVE: {Exam.Status.COMPLETED, Exam.Status.CANCELLED},
                Exam.Status.COMPLETED: set(),
                Exam.Status.CANCELLED: set(),
            }
            if attrs['status'] not in allowed.get(exam.status, set()):
                raise serializers.ValidationError(
                    {'status': f'لا يمكن الانتقال من {exam.get_status_display()} '
                               f'إلى {self.fields["status"].get_display_value(attrs["status"])}.'})
        return attrs


class ExamQuestionTakerSerializer(serializers.ModelSerializer):
    """عرض الأسئلة بلا الإجابة الصحيحة — شاشة الأداء (take-exam) تكتفي بالسؤال وخياراته.

    ExamQuestionSerializer يُنتج correct_answer لكل من يملك grades.view، وهو بالضبط
    رمز صفحة الأداء؛ فالمخاطِب يستطيع استخراج مفتاح التصحيح من الرد قبل الإرسال.
    """

    class Meta:
        model = ExamQuestion
        fields = ('id', 'exam', 'type', 'text', 'options', 'marks', 'order')


class ExamQuestionSerializer(ScopedFKMixin, serializers.ModelSerializer):
    class Meta:
        model = ExamQuestion
        fields = ('id', 'exam', 'type', 'text', 'options', 'correct_answer', 'marks', 'order')
        read_only_fields = ('id',)

    def validate(self, attrs):
        exam = attrs.get('exam') or getattr(self.instance, 'exam', None)
        qtype = attrs.get('type', getattr(self.instance, 'type', ExamQuestion.Type.MULTIPLE_CHOICE))
        options = attrs.get('options', getattr(self.instance, 'options', []))
        answer = attrs.get('correct_answer', getattr(self.instance, 'correct_answer', ''))

        if qtype in (ExamQuestion.Type.MULTIPLE_CHOICE, ExamQuestion.Type.TRUE_FALSE):
            if not isinstance(options, list) or len(options) < 2:
                raise serializers.ValidationError({'options': 'اختيار من متعدد يحتاج خيارين فأكثر.'})
            if len(options) > len(OPTION_LETTERS):
                raise serializers.ValidationError({'options': 'عدد الخيارات يتجاوز ما تُمثّله الأحرف.'})
            if answer not in OPTION_LETTERS[:len(options)]:
                raise serializers.ValidationError({'correct_answer': 'الإجابة الصحيحة حرف خارج الخيارات.'})
        else:
            if not (answer or '').strip():
                raise serializers.ValidationError({'correct_answer': 'الإجابة القصيرة تحتاج نصاً صحيحاً.'})

        order = attrs.get('order', getattr(self.instance, 'order', 1))
        if exam is not None:
            dup = ExamQuestion.objects.filter(exam=exam, order=order)
            if self.instance:
                dup = dup.exclude(pk=self.instance.pk)
            if dup.exists():
                raise serializers.ValidationError({'order': 'لهذا الامتحان سؤال بالترتيب نفسه.'})
        return attrs


class ExamAttemptSerializer(ScopedFKMixin, serializers.ModelSerializer):
    student_name = serializers.CharField(source='enrollment.student.full_name', read_only=True)
    student_code = serializers.CharField(source='enrollment.student.code', read_only=True)
    exam_name = serializers.CharField(source='exam.name', read_only=True)
    passed = serializers.SerializerMethodField()

    class Meta:
        model = ExamAttempt
        fields = ('id', 'exam', 'exam_name', 'enrollment', 'student_name', 'student_code',
                  'status', 'started_at', 'submitted_at', 'auto_score', 'passed')
        read_only_fields = ('id', 'exam_name', 'student_name', 'student_code',
                            'started_at', 'submitted_at', 'auto_score', 'status')

    def get_passed(self, obj):
        return obj.is_passed() if obj.status == ExamAttempt.Status.GRADED else None

    def validate(self, attrs):
        exam = attrs.get('exam') or getattr(self.instance, 'exam', None)
        enrollment = attrs.get('enrollment') or getattr(self.instance, 'enrollment', None)
        if exam is None or enrollment is None:
            return attrs

        if exam.kind != Exam.Kind.ONLINE:
            raise serializers.ValidationError({'exam': 'الإداء الإلكتروني للامتحانات الإلكترونية فقط.'})
        if exam.status not in (Exam.Status.SCHEDULED, Exam.Status.ACTIVE):
            raise serializers.ValidationError({'exam': 'الامتحان غير مفتوح للأداء.'})
        if enrollment.school_class_id != exam.school_class_id:
            raise serializers.ValidationError({'enrollment': 'الطالب ليس في صف هذا الامتحان.'})

        attempts = ExamAttempt.objects.filter(exam=exam, enrollment=enrollment)
        if self.instance:
            attempts = attempts.exclude(pk=self.instance.pk)
        count = attempts.count()
        if count >= exam.max_attempts:
            raise serializers.ValidationError({'enrollment': 'استُنفدت محاولات هذا الامتحان.'})
        if attempts.filter(status__in=(ExamAttempt.Status.IN_PROGRESS,
                                       ExamAttempt.Status.SUBMITTED)).exists() and not exam.allow_retake:
            raise serializers.ValidationError({'enrollment': 'للطالب محاولة قائمة غير منتهية.'})
        return attrs


class ExamSubmitAnswerSerializer(serializers.Serializer):
    question = serializers.IntegerField()
    answer = serializers.CharField(max_length=255, allow_blank=True, required=False, default='')


class ExamSubmitSerializer(serializers.Serializer):
    """جسم طلب الإرسال — كل الأسئلة يجب أن تُرسل مرة واحدة."""

    answers = serializers.ListField(child=ExamSubmitAnswerSerializer(), min_length=1)

    def validate(self, attrs):
        question_ids = [row['question'] for row in attrs['answers']]
        if len(set(question_ids)) != len(question_ids):
            raise serializers.ValidationError({'answers': 'سؤال مكرر في الإرسال.'})
        return attrs


class GradeSerializer(ScopedFKMixin, serializers.ModelSerializer):
    student_name = serializers.CharField(source='enrollment.student.full_name', read_only=True)
    student_code = serializers.CharField(source='enrollment.student.code', read_only=True)
    class_label = serializers.CharField(source='enrollment.school_class.label', read_only=True)
    subject_name = serializers.CharField(source='subject.name', read_only=True)

    class Meta:
        model = Grade
        fields = ('id', 'enrollment', 'student_name', 'student_code', 'class_label',
                  'subject', 'subject_name', 'academic_year', 'term', 'score',
                  'max_score', 'note')
        read_only_fields = ('id', 'student_name', 'student_code', 'class_label', 'subject_name')

    def validate(self, attrs):
        grade = self.instance
        enrollment = attrs.get('enrollment') or getattr(grade, 'enrollment', None)
        subject = attrs.get('subject') or getattr(grade, 'subject', None)
        year = attrs.get('academic_year') or getattr(grade, 'academic_year', None)
        score = attrs.get('score', getattr(grade, 'score', None))
        max_score = attrs.get('max_score', getattr(grade, 'max_score', Decimal(100)))

        if score is not None and max_score is not None and (score < 0 or score > max_score):
            raise serializers.ValidationError({'score': 'الدرجة خارج المدى المسموح.'})
        if enrollment and year and enrollment.academic_year_id != year.pk:
            raise serializers.ValidationError({'academic_year': 'الانتساب ليس في هذه السنة.'})
        if enrollment and subject and year:
            term = attrs.get('term', getattr(grade, 'term', None))
            dup = Grade.objects.filter(enrollment=enrollment, subject=subject, term=term)
            if self.instance:
                dup = dup.exclude(pk=self.instance.pk)
            if dup.exists():
                raise serializers.ValidationError({'term': 'لهذه المادة وفصلٍ درجة مسجّلة.'})
        return attrs


class CertificateSerializer(ScopedFKMixin, serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.full_name', read_only=True)
    code = serializers.CharField(max_length=32, required=False, allow_blank=True)

    class Meta:
        model = Certificate
        fields = ('id', 'code', 'student', 'student_name', 'academic_year',
                  'type', 'status', 'issued_on')
        read_only_fields = ('id', 'student_name')

    def create(self, validated_data):
        if not validated_data.get('code'):
            validated_data['code'] = next_certificate_code(validated_data['school'])
        return super().create(validated_data)

    def validate(self, attrs):
        cert = self.instance
        status = attrs.get('status', getattr(cert, 'status', Certificate.Status.PENDING))
        issued_on = attrs.get('issued_on', getattr(cert, 'issued_on', None))
        if status == Certificate.Status.ISSUED and not issued_on:
            raise serializers.ValidationError({'issued_on': 'الشهادة الممنوحة تحتاج تاريخ إصدار.'})
        if status == Certificate.Status.PENDING and cert and cert.status == Certificate.Status.ISSUED:
            raise serializers.ValidationError({'status': 'لا تُعاد شهادة ممنوحة إلى الانتظار؛ اسحبها إن لزم.'})
        return attrs
