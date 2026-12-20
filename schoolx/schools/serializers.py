"""مسلسّلات المدارس والسنون الدراسية."""
from rest_framework import serializers

from schoolx.common.serializers import ScopedFKMixin
from schoolx.schools.models import AcademicYear, School, Stage


class SchoolSerializer(ScopedFKMixin, serializers.ModelSerializer):
    active_years = serializers.SerializerMethodField()

    class Meta:
        model = School
        fields = ('id', 'code', 'name', 'address', 'governorate', 'phone', 'email',
                  'principal_name', 'status', 'active_years', 'created_at')
        read_only_fields = ('id', 'created_at')

    def get_active_years(self, school):
        rows = getattr(school, 'active_years_qs', None)
        if rows is not None:
            return [year.name for year in rows]
        return list(school.academic_years.filter(status='active').values_list('name', flat=True))

    def validate_code(self, value):
        qs = School.objects.filter(code=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError('رمز المدرسة مستخدم.')
        return value


class AcademicYearSerializer(ScopedFKMixin, serializers.ModelSerializer):
    school_code = serializers.CharField(source='school.code', read_only=True)

    class Meta:
        model = AcademicYear
        fields = ('id', 'school', 'school_code', 'code', 'name', 'start_date', 'end_date',
                  'status')
        read_only_fields = ('id', 'school_code')

    def validate_school(self, value):
        request_school = self.context['request'].school
        if value.pk != request_school.pk:
            raise serializers.ValidationError('لا يمكن إنشاء سنة لمدرسة أخرى.')
        return value

    def validate_code(self, value):
        qs = AcademicYear.objects.filter(code=value, school=self.context['request'].school)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError('رمز السنة مستخدم في هذه المدرسة.')
        return value

    def validate(self, attrs):
        start = attrs.get('start_date') or getattr(self.instance, 'start_date', None)
        end = attrs.get('end_date') or getattr(self.instance, 'end_date', None)
        if start and end and end <= start:
            raise serializers.ValidationError({'end_date': 'نهاية السنة يجب أن بعد بدايتها.'})
        if attrs.get('school') and self.instance and attrs['school'] != self.instance.school:
            raise serializers.ValidationError({'school': 'لا يمكن نقل سنة إلى مدرسة أخرى.'})
        status_ = attrs.get('status') or getattr(self.instance, 'status',
                                                 AcademicYear.Status.ACTIVE)
        if status_ == AcademicYear.Status.ACTIVE:
            # كان الفحص يغطي الإنشاء فقط: تفعيل سنة قديمة كان يتجاوز «جارية واحدة»
            school = (attrs.get('school') or getattr(self.instance, 'school', None)
                      or self.context['request'].school)
            others = AcademicYear.objects.filter(school=school,
                                                 status=AcademicYear.Status.ACTIVE)
            if self.instance:
                others = others.exclude(pk=self.instance.pk)
            if others.exists():
                raise serializers.ValidationError(
                    {'status': 'للمدرسة سنة جارية بالفعل — أغلقها أولاً.'})
        return attrs
