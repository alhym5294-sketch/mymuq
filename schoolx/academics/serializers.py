"""مسلسّلات البنية الأكاديمية."""
from rest_framework import serializers

from schoolx.academics.models import SchoolClass, Section, Subject, TeachingAssignment
from schoolx.common.serializers import ScopedFKMixin
from schoolx.schools.models import AcademicYear, Stage


class StageSerializer(ScopedFKMixin, serializers.ModelSerializer):
    class Meta:
        model = Stage
        fields = ('id', 'name', 'grade_from', 'grade_to')
        read_only_fields = ('id',)

    def validate(self, attrs):
        frm = attrs.get('grade_from') or getattr(self.instance, 'grade_from', None)
        to = attrs.get('grade_to') or getattr(self.instance, 'grade_to', None)
        if frm is not None and to is not None and to < frm:
            raise serializers.ValidationError({'grade_to': 'نهاية المرحلة قبل بدايتها.'})
        return attrs


class SubjectSerializer(ScopedFKMixin, serializers.ModelSerializer):
    class Meta:
        model = Subject
        fields = ('id', 'code', 'name', 'stage', 'weekly_hours', 'is_archived')
        read_only_fields = ('id',)

    def validate_code(self, value):
        qs = Subject.objects.filter(code=value, school=self.context['request'].school)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError('رمز المادة مستخدم في هذه المدرسة.')
        return value


class SectionSerializer(ScopedFKMixin, serializers.ModelSerializer):
    class_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Section
        fields = ('id', 'name', 'capacity', 'class_count', 'is_archived')
        read_only_fields = ('id', 'class_count')

    def validate_name(self, value):
        qs = Section.objects.filter(name=value, school=self.context['request'].school)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError('الشعبة موجودة في هذه المدرسة.')
        return value


class SchoolClassSerializer(ScopedFKMixin, serializers.ModelSerializer):
    section_name = serializers.CharField(source='section.name', read_only=True)
    enrolled_count = serializers.SerializerMethodField()
    students_capacity_left = serializers.SerializerMethodField()

    class Meta:
        model = SchoolClass
        fields = ('id', 'label', 'grade_number', 'stage', 'section', 'section_name', 'room',
                  'capacity', 'enrolled_count', 'students_capacity_left', 'is_archived')
        read_only_fields = ('id', 'section_name', 'enrolled_count')

    def get_enrolled_count(self, school_class):
        """السجلات القادمة من قائمة الصفوف تحمل تجميع `enrolled_count` من الاستعلام نفسه.

        السطر المُنشأ للتوّ لا يأتي من ذلك الاستعلام، فيُحسب عدده مباشرة — مرة واحدة
        لا مرة لكل سطر.
        """
        total = getattr(school_class, 'enrolled_count', None)
        return school_class.count_active_enrollments() if total is None else total

    def get_students_capacity_left(self, school_class):
        return max(0, school_class.capacity - self.get_enrolled_count(school_class))

    def validate(self, attrs):
        school = self.context['request'].school
        grade = attrs.get('grade_number') or getattr(self.instance, 'grade_number', None)
        section = attrs.get('section') or getattr(self.instance, 'section', None)
        stage = attrs.get('stage') or getattr(self.instance, 'stage', None)
        label = attrs.get('label') or getattr(self.instance, 'label', None)

        for fk, name in ((section, 'الشعبة'), (stage, 'المرحلة')):
            if fk and fk.school_id != school.pk:
                raise serializers.ValidationError({fk._meta.model_name: f'{name} لا تتبع المدرسة الحالية.'})

        if grade and stage and not (stage.grade_from <= int(grade) <= stage.grade_to):
            raise serializers.ValidationError(
                {'grade_number': f'الصف خارج المرحلة ({stage.grade_from}–{stage.grade_to}).'})

        dup = SchoolClass.objects.filter(school=school, grade_number=grade, section=section)
        if self.instance:
            dup = dup.exclude(pk=self.instance.pk)
        if dup.exists():
            raise serializers.ValidationError({'section': ' لهذا الصف شعبة مماثلة في هذه المدرسة.'})

        dup_label = SchoolClass.objects.filter(school=school, label=label)
        if self.instance:
            dup_label = dup_label.exclude(pk=self.instance.pk)
        if dup_label.exists():
            raise serializers.ValidationError({'label': 'هذه التسمية مستخدمة في هذه المدرسة.'})
        return attrs


class TeachingAssignmentSerializer(ScopedFKMixin, serializers.ModelSerializer):
    teacher_name = serializers.CharField(source='teacher.full_name', read_only=True)
    subject_name = serializers.CharField(source='subject.name', read_only=True)
    class_label = serializers.CharField(source='school_class.label', read_only=True)

    class Meta:
        model = TeachingAssignment
        fields = ('id', 'teacher', 'teacher_name', 'subject', 'subject_name',
                  'school_class', 'class_label', 'academic_year')
        read_only_fields = ('id', 'teacher_name', 'subject_name', 'class_label')

    def validate(self, attrs):
        school = self.context['request'].school
        for field in ('teacher', 'subject', 'school_class', 'academic_year'):
            value = attrs.get(field) or getattr(self.instance, field, None)
            if value is None:
                continue
            if getattr(value, 'school_id', None) != school.pk:
                raise serializers.ValidationError({field: 'العنصر لا يتبع المدرسة الحالية.'})

        year = attrs.get('academic_year') or getattr(self.instance, 'academic_year', None)
        if year and year.status != AcademicYear.Status.ACTIVE and not self.instance:
            raise serializers.ValidationError({'academic_year': 'لا تُفتح تكليفات في سنة مغلقة.'})

        dup = TeachingAssignment.objects.filter(
            school=school,
            teacher=attrs.get('teacher') or getattr(self.instance, 'teacher', None),
            subject=attrs.get('subject') or getattr(self.instance, 'subject', None),
            school_class=attrs.get('school_class') or getattr(self.instance, 'school_class', None),
            academic_year=year)
        if self.instance:
            dup = dup.exclude(pk=self.instance.pk)
        if dup.exists():
            raise serializers.ValidationError({'detail': 'التكليف مسجّل مسبقاً لنفس السنة والصف.'})
        return attrs
