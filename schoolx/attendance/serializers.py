"""مسلسّلات حضور الطلاب."""
from rest_framework import serializers

from schoolx.academics.models import Enrollment
from schoolx.attendance.models import AttendanceEntry, AttendancePeriod
from schoolx.common.serializers import ScopedFKMixin
from schoolx.schools.models import AcademicYear


class AttendancePeriodSerializer(ScopedFKMixin, serializers.ModelSerializer):
    class Meta:
        model = AttendancePeriod
        fields = ('id', 'number', 'label', 'start_time', 'end_time', 'is_break')
        read_only_fields = ('id',)

    def validate(self, attrs):
        start = attrs.get('start_time') or getattr(self.instance, 'start_time', None)
        end = attrs.get('end_time') or getattr(self.instance, 'end_time', None)
        if start and end and end <= start:
            raise serializers.ValidationError({'end_time': 'نهاية الحصة قبل بدايتها.'})
        number = attrs.get('number') or getattr(self.instance, 'number', None)
        qs = AttendancePeriod.objects.filter(number=number,
                                             school=self.context['request'].school)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError('رقم الحصة مستخدم في هذه المدرسة.')
        return attrs


class AttendanceEntrySerializer(ScopedFKMixin, serializers.ModelSerializer):
    student_name = serializers.CharField(source='enrollment.student.full_name', read_only=True)
    student_code = serializers.CharField(source='enrollment.student.code', read_only=True)
    class_label = serializers.CharField(source='enrollment.school_class.label', read_only=True)

    class Meta:
        model = AttendanceEntry
        fields = ('id', 'academic_year', 'enrollment', 'student_name', 'student_code',
                  'class_label', 'date', 'period', 'status', 'note')
        read_only_fields = ('id', 'student_name', 'student_code', 'class_label')

    def validate(self, attrs):
        school = self.context['request'].school
        enrollment = attrs.get('enrollment') or getattr(self.instance, 'enrollment', None)
        year = attrs.get('academic_year') or getattr(self.instance, 'academic_year', None)
        period = attrs.get('period') or getattr(self.instance, 'period', None)
        date = attrs.get('date') or getattr(self.instance, 'date', None)

        for obj, label in ((enrollment, 'الانتساب'), (year, 'السنة الدراسية'),
                           (period, 'الحصة')):
            if obj is None:
                continue
            obj_school_id = obj.school_id if hasattr(obj, 'school_id') else obj.school.pk
            if obj_school_id != school.pk:
                raise serializers.ValidationError({label: 'لا يتبع المدرسة الحالية.'})

        if enrollment and year and enrollment.academic_year_id != year.pk:
            raise serializers.ValidationError({'academic_year': 'الانتساب ليس في هذه السنة.'})

        if date and date > _today():
            raise serializers.ValidationError({'date': 'لا يُسجَّل حضور في تاريخ مستقبلي.'})

        if enrollment and date:
            dup = AttendanceEntry.objects.filter(enrollment=enrollment, date=date,
                                                 period=period)
            if self.instance:
                dup = dup.exclude(pk=self.instance.pk)
            if dup.exists():
                raise serializers.ValidationError({'date': 'حضور هذا الطالب مسجّل لهذه الحصة.'})
        return attrs

    def create(self, validated_data):
        validated_data['school'] = self.context['request'].school
        return super().create(validated_data)


def _today():
    from django.utils import timezone
    return timezone.localdate()


class AttendanceBulkSerializer(serializers.Serializer):
    """إثبات حضور مجموعة طلاب دفعة واحدة — يُتحقق من كل سجل قبل الحفظ."""

    academic_year = serializers.PrimaryKeyRelatedField(queryset=AcademicYear.objects.all())
    date = serializers.DateField()
    period = serializers.PrimaryKeyRelatedField(queryset=AttendancePeriod.objects.all(),
                                                required=False, allow_null=True)
    entries = serializers.ListField(child=serializers.DictField(allow_null=False), min_length=1)

    def validate_entries(self, value):
        codes = [row.get('enrollment') for row in value]
        if len(set(codes)) != len(codes):
            raise serializers.ValidationError('تكرار في الانتسابات المرسلة.')
        return value

    def validate(self, attrs):
        school = self.context['request'].school
        year = attrs['academic_year']
        if year.school_id != school.pk:
            raise serializers.ValidationError({'academic_year': 'السنة لا تتبع المدرسة الحالية.'})
        if attrs.get('period') and attrs['period'].school_id != school.pk:
            raise serializers.ValidationError({'period': 'الحصة لا تتبع المدرسة الحالية.'})
        if attrs['date'] > _today():
            raise serializers.ValidationError({'date': 'لا يُسجَّل حضور مستقبلي.'})

        enrollment_ids = [row.get('enrollment') for row in attrs['entries']]
        valid = set(Enrollment.objects.filter(
            pk__in=enrollment_ids, school=school, academic_year=year,
            status='active').values_list('pk', flat=True))
        missing = [i for i in enrollment_ids if i not in valid]
        if missing:
            raise serializers.ValidationError(
                {'entries': f'انتسابات غير صالحة أو خارج السنة: {missing}.'})

        statuses = {row.get('status') for row in attrs['entries']}
        allowed = {choice[0] for choice in AttendanceEntry.Status.choices}
        if not statuses <= allowed:
            raise serializers.ValidationError({'entries': 'حالة حضور غير معروفة.'})
        return attrs
