"""مسلسّلات الطلاب وأولياء الأمور والانتساب والقبول."""
from rest_framework import serializers

from schoolx.academics.models import Enrollment, SchoolClass
from schoolx.common.serializers import ScopedFKMixin
from schoolx.common.validators import validate_not_future
from schoolx.schools.models import AcademicYear
from schoolx.students.models import Admission, Guardian, Student, StudentGuardian


class CurrentClassSerializer(ScopedFKMixin, serializers.ModelSerializer):
    section_name = serializers.CharField(source='section.name', read_only=True)

    class Meta:
        model = SchoolClass
        fields = ('id', 'label', 'grade_number', 'section_name', 'room')
        read_only_fields = fields


class GuardianSerializer(ScopedFKMixin, serializers.ModelSerializer):
    class Meta:
        model = Guardian
        fields = ('id', 'full_name', 'relation', 'phone', 'alt_phone', 'email',
                  'occupation', 'address', 'is_primary_contact')

    def validate_phone(self, value):
        if self._dup_query(value, 'phone').exists():
            raise serializers.ValidationError('وله أمر بهاتف مسجّل مسبقاً في هذه المدرسة.')
        return value

    def _dup_query(self, value, field):
        school = self.context['request'].school
        qs = Guardian.objects.filter(**{field: value, 'school': school}, is_archived=False)
        if self.instance is not None:
            qs = qs.exclude(pk=self.instance.pk)
        return qs


class StudentSerializer(ScopedFKMixin, serializers.ModelSerializer):
    """بيانات الطالب — الصف/الشعبة يُقرآن من الانتساب الجاري وتُكتبان عبر current_class."""

    birth_date = serializers.DateField(validators=[validate_not_future])
    code = serializers.CharField(max_length=24, required=False, allow_blank=True)
    current_class = serializers.PrimaryKeyRelatedField(
        queryset=SchoolClass.objects.all(), required=False, allow_null=True, write_only=True)
    class_info = CurrentClassSerializer(source='active_enrollment.school_class', read_only=True)
    academic_year = serializers.PrimaryKeyRelatedField(
        queryset=AcademicYear.objects.all(), required=False, allow_null=True, write_only=True)
    guardian_phones = serializers.SerializerMethodField()
    guardian_name = serializers.SerializerMethodField()
    enrolled_on = serializers.SerializerMethodField()

    class Meta:
        model = Student
        fields = ('id', 'code', 'full_name', 'gender', 'birth_date', 'blood_group',
                  'nationality', 'national_id', 'governorate', 'address', 'primary_phone',
                  'email', 'status', 'stage', 'notes', 'current_class', 'class_info',
                  'academic_year', 'guardian_phones', 'guardian_name', 'enrolled_on',
                  'created_at', 'updated_at')
        read_only_fields = ('id', 'created_at', 'updated_at', 'class_info',
                            'guardian_phones', 'guardian_name', 'enrolled_on')

    def validate_code(self, value):
        if not value:
            return value
        if self._dup(value, 'code').exists():
            raise serializers.ValidationError('هذا الرمز مستخدم لطالب آخر في هذه المدرسة.')
        return value

    def validate_national_id(self, value):
        if value and self._dup(value, 'national_id').exists():
            raise serializers.ValidationError('رقم الجنسية مسجّل لطالب آخر في هذه المدرسة.')
        return value

    def validate(self, attrs):
        school_class = attrs.get('current_class')
        if school_class is not None and school_class.school_id != self.context['request'].school.pk:
            raise serializers.ValidationError({'current_class': 'هذا الصف لا يتبع المدرسة الحالية.'})
        return attrs

    def _dup(self, value, field):
        qs = Student.objects.filter(**{field: value, 'school': self.context['request'].school},
                                    is_archived=False)
        if self.instance is not None:
            qs = qs.exclude(pk=self.instance.pk)
        return qs

    def create(self, validated_data):
        school_class = validated_data.pop('current_class', None)
        year = validated_data.pop('academic_year', None)
        validated_data['school'] = self.context['request'].school
        if not validated_data.get('code'):
            validated_data['code'] = self._next_code(validated_data['school'])
        student = super().create(validated_data)
        if school_class:
            self._enroll(student, school_class, year)
        return student

    def _next_code(self, school):
        """رمز متسلسل داخل المدرسة — القيد الفريد يرفض أي تزاحم بالـ409 لا بصمت."""
        from django.utils import timezone

        prefix = f'ST-{timezone.localdate().year}-'
        tails = []
        for code in Student.objects.filter(school=school,
                                           code__startswith=prefix).values_list('code', flat=True):
            tail = code[len(prefix):].split('-')[0]
            if tail.isdigit():
                tails.append(int(tail))
        return f'{prefix}{(max(tails) + 1 if tails else 1):04d}'


    def update(self, instance, validated_data):
        school_class = validated_data.pop('current_class', None)
        year = validated_data.pop('academic_year', None)
        student = super().update(instance, validated_data)
        if school_class:
            self._enroll(student, school_class, year)
        return student

    def _enroll(self, student, school_class, year):
        from django.utils import timezone

        year = year or AcademicYear.objects.filter(school=student.school,
                                                   status='active').first()
        if year is None:
            raise serializers.ValidationError(
                {'current_class': 'لا سنة دراسية نشطة للمدرسة — أنشئها قبل الانتساب.'})
        enrollment, _ = Enrollment.objects.update_or_create(
            student=student, academic_year=year,
            defaults={'school': student.school, 'school_class': school_class,
                      'status': Enrollment.Status.ACTIVE, 'is_archived': False,
                      'enrolled_on': (student.active_enrollment.enrolled_on
                                      if student.active_enrollment and
                                      student.active_enrollment.academic_year_id == year.pk
                                      else timezone.localdate())},
        )
        if student.stage_id != school_class.stage_id:
            student.stage = school_class.stage
            student.save(update_fields=['stage'])
        return enrollment

    def get_guardian_phones(self, student):
        # من قائمة الأولياء المحمّلة مسبقاً — values_list كانت تكلّف استعلاماً لكل طالب
        return [link.guardian.phone for link in student.guardians.all()]

    def get_guardian_name(self, student):
        links = list(student.guardians.all())
        if not links:
            return ''
        primary = next((link for link in links if link.is_primary), links[0])
        return primary.guardian.full_name

    def get_enrolled_on(self, student):
        enrollment = student.active_enrollment
        return enrollment.enrolled_on if enrollment else None


class StudentGuardianSerializer(ScopedFKMixin, serializers.ModelSerializer):
    """`guardian` معرّف إلزامي للكتابة؛ الأسماء تُقرأ عبر حقول منفصلة."""

    guardian_name = serializers.CharField(source='guardian.full_name', read_only=True)
    student_name = serializers.CharField(source='student.full_name', read_only=True)

    class Meta:
        model = StudentGuardian
        fields = ('id', 'student', 'student_name', 'guardian', 'guardian_name',
                  'is_primary', 'pickup_allowed')
        read_only_fields = ('id', 'guardian_name', 'student_name')

    def validate_student(self, value):
        return self._same_school(value, 'الطالب')

    def validate_guardian(self, value):
        return self._same_school(value, 'وليّ الأمر')

    def _same_school(self, value, label):
        if value.school_id != self.context['request'].school.pk:
            raise serializers.ValidationError(f'{label} لا يتبع المدرسة الحالية.')
        return value

    def validate(self, attrs):
        student = attrs.get('student') or getattr(self.instance, 'student', None)
        guardian = attrs.get('guardian') or getattr(self.instance, 'guardian', None)
        if student and guardian:
            duplicate = StudentGuardian.objects.filter(student=student, guardian=guardian)
            if self.instance:
                duplicate = duplicate.exclude(pk=self.instance.pk)
            if duplicate.exists():
                raise serializers.ValidationError({'guardian': 'هذا الوليّ مرتبط بالطالب مسبقاً.'})
        return attrs


    def _demote_other_primaries(self, student_id, keep_pk=None):
        """وليّ أساسي واحد لكل طالب — وإلا صار الاسم المعروض قرآن بين أساسيَّين."""
        StudentGuardian.objects.filter(student_id=student_id, is_primary=True).exclude(
            pk=keep_pk).update(is_primary=False)

    def create(self, validated_data):
        validated_data['school'] = self.context['request'].school
        if validated_data.get('is_primary'):
            self._demote_other_primaries(validated_data['student'].pk)
        return super().create(validated_data)

    def update(self, instance, validated_data):
        if validated_data.get('is_primary'):
            self._demote_other_primaries(instance.student_id, keep_pk=instance.pk)
        return super().update(instance, validated_data)


class EnrollmentSerializer(ScopedFKMixin, serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.full_name', read_only=True)
    class_label = serializers.CharField(source='school_class.label', read_only=True)

    class Meta:
        model = Enrollment
        fields = ('id', 'student', 'student_name', 'school_class', 'class_label',
                  'academic_year', 'status', 'enrolled_on', 'left_on')
        read_only_fields = ('id', 'student_name', 'class_label')

    def validate_student(self, value):
        return self._same_school(value, 'الطالب')

    def validate_school_class(self, value):
        return self._same_school(value, 'الصف')

    def validate_academic_year(self, value):
        return self._same_school(value, 'السنة الدراسية')

    def _same_school(self, value, label):
        if value.school_id != self.context['request'].school.pk:
            raise serializers.ValidationError(f'{label} لا يتبع المدرسة الحالية.')
        return value

    def validate(self, attrs):
        student = attrs.get('student') or getattr(self.instance, 'student', None)
        year = attrs.get('academic_year') or getattr(self.instance, 'academic_year', None)
        duplicate = Enrollment.objects.filter(student=student, academic_year=year,
                                              status=Enrollment.Status.ACTIVE,
                                              is_archived=False)
        if self.instance:
            duplicate = duplicate.exclude(pk=self.instance.pk)
        if duplicate.exists():
            raise serializers.ValidationError({'academic_year': 'للطالب انتساب قائم في هذه السنة.'})
        return attrs


class AdmissionSerializer(ScopedFKMixin, serializers.ModelSerializer):
    birth_date = serializers.DateField(validators=[validate_not_future])

    class Meta:
        model = Admission
        fields = ('id', 'reference', 'applicant_name', 'gender', 'birth_date',
                  'requested_grade', 'stage', 'applied_on', 'guardian_name',
                  'guardian_phone', 'student')
        read_only_fields = ('id',)

    def validate_reference(self, value):
        qs = Admission.objects.filter(reference=value, school=self.context['request'].school)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError('رقم الطلب مستخدم في هذه المدرسة.')
        return value

    def validate(self, attrs):
        grade = attrs.get('requested_grade') or getattr(self.instance, 'requested_grade', None)
        if grade is not None and not (1 <= int(grade) <= 12):
            raise serializers.ValidationError({'requested_grade': 'الصف بين 1 و12.'})
        return attrs
