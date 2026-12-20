"""مسلسّلات الصحة والسلوك — الحساسيات تُحصَّن بفحوص الخادم."""
from django.utils import timezone
from rest_framework import serializers

from schoolx.common.serializers import ScopedFKMixin
from schoolx.wellness.models import (Achievement, BehaviorCertificate, BehaviorIncident,
                                  BehaviorProfile, GuardianNotification, HealthRecord,
                                  HealthVisit, MedicationOrder, Reward, RewardRedemption,
                                  Vaccination, behavior_level)


class HealthRecordSerializer(ScopedFKMixin, serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.full_name', read_only=True)
    code = serializers.CharField(source='student.code', read_only=True)
    has_alerts = serializers.BooleanField(read_only=True)
    bmi = serializers.FloatField(read_only=True)

    class Meta:
        model = HealthRecord
        fields = ('id', 'student', 'student_name', 'code', 'blood_type', 'allergies',
                  'chronic_conditions', 'emergency_contact', 'emergency_phone', 'height_cm',
                  'weight_kg', 'bmi', 'vision', 'hearing', 'dental', 'family_doctor',
                  'doctor_phone', 'insurance_provider', 'insurance_policy', 'last_checkup',
                  'has_alerts', 'is_archived')
        read_only_fields = ('id', 'student_name', 'code')

    def validate_student(self, value):
        qs = HealthRecord.objects.filter(student=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError('لهذا الطالب ملف صحي قائم.')
        return value


class HealthVisitSerializer(ScopedFKMixin, serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.full_name', read_only=True)
    staff_name = serializers.CharField(source='staff.full_name', read_only=True)
    kind_label = serializers.CharField(source='get_kind_display', read_only=True)

    class Meta:
        model = HealthVisit
        fields = ('id', 'student', 'student_name', 'kind', 'kind_label', 'symptoms',
                  'diagnosis', 'treatment', 'visit_date', 'follow_up_date', 'staff',
                  'staff_name', 'notes')
        read_only_fields = ('id', 'student_name', 'staff_name', 'kind_label')

    def validate(self, attrs):
        visit = attrs.get('visit_date') or getattr(self.instance, 'visit_date', None)
        follow = attrs.get('follow_up_date', getattr(self.instance, 'follow_up_date', None))
        if visit and follow and follow < visit:
            raise serializers.ValidationError({'follow_up_date': 'المتابعة لا تسبق الزيارة.'})
        return attrs


class VaccinationSerializer(ScopedFKMixin, serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.full_name', read_only=True)

    class Meta:
        model = Vaccination
        fields = ('id', 'student', 'student_name', 'vaccine', 'dose', 'administered_date',
                  'next_dose', 'status')
        read_only_fields = ('id', 'student_name')

    def validate(self, attrs):
        given = attrs.get('administered_date') or getattr(self.instance, 'administered_date', None)
        nxt = attrs.get('next_dose', getattr(self.instance, 'next_dose', None))
        if given and nxt and nxt < given:
            raise serializers.ValidationError({'next_dose': 'الجرعة القادمة لا تسبق السابقة.'})
        return attrs


class MedicationOrderSerializer(ScopedFKMixin, serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.full_name', read_only=True)

    class Meta:
        model = MedicationOrder
        fields = ('id', 'student', 'student_name', 'medication', 'dosage', 'frequency',
                  'start_date', 'end_date', 'prescribed_by', 'notes')
        read_only_fields = ('id', 'student_name')

    def validate(self, attrs):
        start = attrs.get('start_date') or getattr(self.instance, 'start_date', None)
        end = attrs.get('end_date', getattr(self.instance, 'end_date', None))
        if start and end and end < start:
            raise serializers.ValidationError({'end_date': 'النهاية قبل البداية.'})
        return attrs


class BehaviorIncidentSerializer(ScopedFKMixin, serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.full_name', read_only=True)
    type_label = serializers.CharField(source='get_type_display', read_only=True)

    class Meta:
        model = BehaviorIncident
        fields = ('id', 'student', 'student_name', 'type', 'type_label', 'category',
                  'points', 'date', 'status', 'description', 'action_taken', 'reported_by')
        read_only_fields = ('id', 'student_name', 'type_label')

    def validate(self, attrs):
        incident_type = attrs.get('type') or getattr(self.instance, 'type', None)
        points = attrs.get('points', getattr(self.instance, 'points', None))
        if incident_type and points is not None:
            if points == 0:
                raise serializers.ValidationError({'points': 'النقاط لا تكون صفراً.'})
            if incident_type == BehaviorIncident.Type.POSITIVE and points < 0:
                raise serializers.ValidationError(
                    {'points': 'الحادث الإيجابي نقاطه موجبة.'})
            if incident_type == BehaviorIncident.Type.NEGATIVE and points > 0:
                raise serializers.ValidationError(
                    {'points': 'الحادث السلبي نقاطه سالبة.'})
        return attrs


class BehaviorProfileSerializer(ScopedFKMixin, serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.full_name', read_only=True)
    positive_points = serializers.SerializerMethodField()
    negative_points = serializers.SerializerMethodField()
    total_points = serializers.SerializerMethodField()
    level = serializers.SerializerMethodField()
    level_label = serializers.SerializerMethodField()

    class Meta:
        model = BehaviorProfile
        fields = ('id', 'student', 'student_name', 'badges', 'trend',
                  'positive_points', 'negative_points', 'total_points', 'level', 'level_label')
        read_only_fields = ('id', 'student_name')

    def _totals(self, profile):
        # كل حقول التجميع تقرأ من نفس القائمة — الاستعلام مرة واحدة لكل سطر
        if not hasattr(profile, '_points_cache'):
            profile._points_cache = list(
                profile.student.behavior_incidents.values_list('points', flat=True))
        return profile._points_cache

    def get_positive_points(self, profile):
        return sum(p for p in self._totals(profile) if p > 0)

    def get_negative_points(self, profile):
        return sum(p for p in self._totals(profile) if p < 0)

    def get_total_points(self, profile):
        return sum(self._totals(profile))

    def get_level(self, profile):
        return behavior_level(self.get_total_points(profile))[0]

    def get_level_label(self, profile):
        return behavior_level(self.get_total_points(profile))[1]


class BehaviorCertificateSerializer(ScopedFKMixin, serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.full_name', read_only=True)
    issued_by_name = serializers.CharField(source='issued_by.full_name', read_only=True)
    # المُصدِر من الجلسة: قبوله من الجسم المرسل يسمح ينتحال اسم أي مستخدم
    issued_by = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = BehaviorCertificate
        fields = ('id', 'student', 'student_name', 'type', 'issue_date', 'status',
                  'issued_by', 'issued_by_name')
        read_only_fields = ('id', 'student_name', 'issued_by', 'issued_by_name')


class GuardianNotificationSerializer(ScopedFKMixin, serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.full_name', read_only=True)
    guardian_name = serializers.CharField(source='guardian.full_name', read_only=True)
    # تاريخ الإرسال يُختم من الخادم ساعة التسجيل
    sent_date = serializers.DateField(read_only=True)

    class Meta:
        model = GuardianNotification
        fields = ('id', 'student', 'student_name', 'guardian', 'guardian_name', 'type',
                  'message', 'method', 'sent_date')
        read_only_fields = ('id', 'student_name', 'guardian_name')

    def create(self, validated_data):
        # تاريخ بغداد لا تاريخ الوعاء — اليوم قد يختلف قرب منتصف الليل
        validated_data['sent_date'] = timezone.localdate()
        return super().create(validated_data)


class AchievementSerializer(ScopedFKMixin, serializers.ModelSerializer):
    """مسلسل الإنجازات."""
    student_name = serializers.CharField(source='student.full_name', read_only=True)
    recorded_by_name = serializers.CharField(source='recorded_by.full_name', read_only=True)
    category_label = serializers.CharField(source='get_category_display', read_only=True)
    reward_type_label = serializers.CharField(source='get_reward_type_display', read_only=True)

    class Meta:
        model = Achievement
        fields = ('id', 'student', 'student_name', 'category', 'category_label',
                  'description', 'date', 'points', 'reward_type', 'reward_type_label',
                  'notes', 'recorded_by', 'recorded_by_name')
        read_only_fields = ('id', 'student_name', 'recorded_by_name', 'category_label',
                            'reward_type_label')

    def validate_points(self, value):
        if value <= 0:
            raise serializers.ValidationError('النقاط يجب أن تكون موجبة.')
        return value


class RewardSerializer(ScopedFKMixin, serializers.ModelSerializer):
    """مسلسل المكافآت."""
    reward_type_label = serializers.CharField(source='get_reward_type_display', read_only=True)

    class Meta:
        model = Reward
        fields = ('id', 'name', 'description', 'points_required', 'reward_type',
                  'reward_type_label', 'image_url', 'is_active')
        read_only_fields = ('id', 'reward_type_label')

    def validate_points_required(self, value):
        if value < 10:
            raise serializers.ValidationError('النقاط المطلوبة لا تقل عن 10.')
        return value


class RewardRedemptionSerializer(ScopedFKMixin, serializers.ModelSerializer):
    """مسلسل استبدالات المكافآت."""
    student_name = serializers.CharField(source='student.full_name', read_only=True)
    reward_name = serializers.CharField(source='reward.name', read_only=True)
    approved_by_name = serializers.CharField(source='approved_by.full_name', read_only=True)
    status_label = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = RewardRedemption
        fields = ('id', 'student', 'student_name', 'reward', 'reward_name',
                  'points_used', 'status', 'status_label', 'approved_by',
                  'approved_by_name', 'notes')
        read_only_fields = ('id', 'student_name', 'reward_name', 'status_label',
                            'approved_by_name')

    def validate(self, attrs):
        reward = attrs.get('reward') or getattr(self.instance, 'reward', None)
        points = attrs.get('points_used') or getattr(self.instance, 'points_used', None)
        if reward and points and points < reward.points_required:
            raise serializers.ValidationError(
                {'points_used': 'النقاط المستخدمة أقل من المطلوبة.'})
        return attrs
