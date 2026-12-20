"""نقاط نهاية الصحة والسلوك — بوابتا health.* وbehavior.* منفصلتان."""
from django.db.models import Q

from schoolx.common.queryparams import date_param, int_param
from schoolx.common.views import SchoolScopedModelViewSet
from schoolx.wellness.models import (Achievement, BehaviorCertificate, BehaviorIncident,
                                  BehaviorProfile, GuardianNotification, HealthRecord,
                                  HealthVisit, MedicationOrder, Reward, RewardRedemption,
                                  Vaccination)
from schoolx.wellness.serializers import (AchievementSerializer, BehaviorCertificateSerializer,
                                        BehaviorIncidentSerializer, BehaviorProfileSerializer,
                                        GuardianNotificationSerializer, HealthRecordSerializer,
                                        HealthVisitSerializer, MedicationOrderSerializer,
                                        RewardRedemptionSerializer, RewardSerializer,
                                        VaccinationSerializer)


class WellnessViewSet(SchoolScopedModelViewSet):
    """مرشّحات مشتركة: student وفترتا from/to على تاريخ السجل."""

    date_field = 'date'

    def filter_queryset(self, queryset):
        queryset = super().filter_queryset(queryset)
        params = self.request.query_params
        student = int_param(params, 'student')
        if student is not None:
            queryset = queryset.filter(student_id=student)
        date_from, date_to = date_param(params, 'from'), date_param(params, 'to')
        if date_from is not None:
            queryset = queryset.filter(**{f'{self.date_field}__gte': date_from})
        if date_to is not None:
            queryset = queryset.filter(**{f'{self.date_field}__lte': date_to})
        return queryset


def _field_present(name):
    """حقل نصي فيه قيمة فعلية — لا فارغ ولا «none» ولا «لا شيء»."""
    return (~Q(**{f'{name}': ''}) & ~Q(**{f'{name}__iexact': 'none'})
            & ~Q(**{name: 'لا شيء'}))


class HealthRecordViewSet(WellnessViewSet):
    queryset = HealthRecord.objects.select_related('student')
    serializer_class = HealthRecordSerializer
    read_permission = 'health.view'
    write_permission = 'health.manage'
    date_field = 'last_checkup'

    def filter_queryset(self, queryset):
        params = self.request.query_params
        if params.get('alerts'):
            # التصفية في القاعدة: الحلقة بـ has_alerts كانت تقرأ كل الملفات في الذاكرة
            queryset = queryset.filter(_field_present('allergies')
                                       | _field_present('chronic_conditions'))
        return super().filter_queryset(queryset)


class HealthVisitViewSet(WellnessViewSet):
    queryset = HealthVisit.objects.select_related('student', 'staff')
    serializer_class = HealthVisitSerializer
    read_permission = 'health.view'
    write_permission = 'health.manage'
    date_field = 'visit_date'

    def filter_queryset(self, queryset):
        kind = self.request.query_params.get('kind')
        if kind:
            queryset = queryset.filter(kind=kind)
        return super().filter_queryset(queryset)


class VaccinationViewSet(WellnessViewSet):
    queryset = Vaccination.objects.select_related('student')
    serializer_class = VaccinationSerializer
    read_permission = 'health.view'
    write_permission = 'health.manage'
    date_field = 'administered_date'

    def filter_queryset(self, queryset):
        status_ = self.request.query_params.get('status')
        if status_:
            queryset = queryset.filter(status=status_)
        return super().filter_queryset(queryset)


class MedicationOrderViewSet(WellnessViewSet):
    queryset = MedicationOrder.objects.select_related('student')
    serializer_class = MedicationOrderSerializer
    read_permission = 'health.view'
    write_permission = 'health.manage'
    date_field = 'start_date'


class BehaviorIncidentViewSet(WellnessViewSet):
    queryset = BehaviorIncident.objects.select_related('student', 'reported_by')
    serializer_class = BehaviorIncidentSerializer
    read_permission = 'behavior.view'
    write_permission = 'behavior.manage'
    date_field = 'date'

    def filter_queryset(self, queryset):
        params = self.request.query_params
        for field in ('type', 'status'):
            value = params.get(field)
            if value:
                queryset = queryset.filter(**{field: value})
        return super().filter_queryset(queryset)


class BehaviorProfileViewSet(SchoolScopedModelViewSet):
    queryset = BehaviorProfile.objects.select_related('student')
    serializer_class = BehaviorProfileSerializer
    read_permission = 'behavior.view'
    write_permission = 'behavior.manage'

    def filter_queryset(self, queryset):
        student = int_param(self.request.query_params, 'student')
        if student is not None:
            queryset = queryset.filter(student_id=student)
        return queryset


class BehaviorCertificateViewSet(WellnessViewSet):
    queryset = BehaviorCertificate.objects.select_related('student', 'issued_by')
    serializer_class = BehaviorCertificateSerializer
    read_permission = 'behavior.view'
    write_permission = 'behavior.manage'
    date_field = 'issue_date'

    def perform_create(self, serializer):
        """مُصدِر الشهادة من الجلسة — الجسم المرسل لا يحدد هوية التوقيع."""
        self.save_with_integrity_guard(serializer, school=self.request.school,
                                       issued_by=self.request.user)


class GuardianNotificationViewSet(WellnessViewSet):
    queryset = GuardianNotification.objects.select_related('student', 'guardian')
    serializer_class = GuardianNotificationSerializer
    read_permission = 'behavior.view'
    write_permission = 'behavior.manage'
    date_field = 'sent_date'

    def filter_queryset(self, queryset):
        params = self.request.query_params
        for field in ('type', 'method'):
            value = params.get(field)
            if value:
                queryset = queryset.filter(**{field: value})
        return super().filter_queryset(queryset)


class AchievementViewSet(WellnessViewSet):
    """ViewSet للإنجازات."""
    queryset = Achievement.objects.select_related('student', 'recorded_by')
    serializer_class = AchievementSerializer
    read_permission = 'behavior.view'
    write_permission = 'behavior.manage'
    date_field = 'date'

    def filter_queryset(self, queryset):
        params = self.request.query_params
        category = params.get('category')
        if category:
            queryset = queryset.filter(category=category)
        return super().filter_queryset(queryset)


class RewardViewSet(SchoolScopedModelViewSet):
    """ViewSet للمكافآت."""
    queryset = Reward.objects.all()
    serializer_class = RewardSerializer
    read_permission = 'behavior.view'
    write_permission = 'behavior.manage'

    def filter_queryset(self, queryset):
        params = self.request.query_params
        reward_type = params.get('reward_type')
        if reward_type:
            queryset = queryset.filter(reward_type=reward_type)
        if params.get('active') == 'true':
            queryset = queryset.filter(is_active=True)
        return queryset


class RewardRedemptionViewSet(WellnessViewSet):
    """ViewSet لاستبدالات المكافآت."""
    queryset = RewardRedemption.objects.select_related('student', 'reward', 'approved_by')
    serializer_class = RewardRedemptionSerializer
    read_permission = 'behavior.view'
    write_permission = 'behavior.manage'
    date_field = 'created_at'

    def filter_queryset(self, queryset):
        params = self.request.query_params
        status = params.get('status')
        if status:
            queryset = queryset.filter(status=status)
        return super().filter_queryset(queryset)
