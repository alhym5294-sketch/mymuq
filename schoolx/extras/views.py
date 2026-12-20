"""نقاط نهاية الأنظمة الإضافية: التنقيط والمعدات واستطلاعات الرأي والشكاوى."""
from schoolx.common.queryparams import int_param
from schoolx.common.views import SchoolScopedModelViewSet
from schoolx.extras.models import (Badge, Challenge, Complaint, Equipment,
                                EquipmentRental, Feedback, FeedbackQuestion,
                                FeedbackSurvey, GamificationPoint,
                                GamificationReward, PointsTransaction, StudentBadge)
from schoolx.extras.serializers import (BadgeSerializer, ChallengeSerializer,
                                     ComplaintSerializer, EquipmentRentalSerializer,
                                     EquipmentSerializer, FeedbackQuestionSerializer,
                                     FeedbackSerializer, FeedbackSurveySerializer,
                                     GamificationPointSerializer,
                                     PointsTransactionSerializer, RewardSerializer,
                                     StudentBadgeSerializer)


class ExtrasViewSet(SchoolScopedModelViewSet):
    """مرشّحات مشتركة: student/survey/status."""

    def filter_queryset(self, queryset):
        queryset = super().filter_queryset(queryset)
        params = self.request.query_params
        for field in ('student', 'survey', 'badge', 'equipment'):
            value = int_param(params, field)
            if value is not None:
                queryset = queryset.filter(**{f'{field}_id': value})
        status = params.get('status')
        if status:
            queryset = queryset.filter(status=status)
        return queryset


class GamificationPointsViewSet(ExtrasViewSet):
    """أرصدة تنقيط الطلاب."""

    queryset = GamificationPoint.objects.select_related('student')
    serializer_class = GamificationPointSerializer
    read_permission = 'sx_students.view'
    write_permission = 'sx_students.manage'


class PointsTransactionViewSet(ExtrasViewSet):
    """سجل معاملات النقاط."""

    queryset = PointsTransaction.objects.select_related('student')
    serializer_class = PointsTransactionSerializer
    read_permission = 'sx_students.view'
    write_permission = 'sx_students.manage'

    def filter_queryset(self, queryset):
        queryset = super().filter_queryset(queryset)
        kind = self.request.query_params.get('transaction_type')
        if kind:
            queryset = queryset.filter(transaction_type=kind)
        return queryset


class BadgeViewSet(ExtrasViewSet):
    """الشارات المتاحة."""

    queryset = Badge.objects.all()
    serializer_class = BadgeSerializer
    read_permission = 'sx_students.view'
    write_permission = 'sx_students.manage'


class StudentBadgeViewSet(ExtrasViewSet):
    """شارات الطلاب."""

    queryset = StudentBadge.objects.select_related('student', 'badge')
    serializer_class = StudentBadgeSerializer
    read_permission = 'sx_students.view'
    write_permission = 'sx_students.manage'


class ChallengeViewSet(ExtrasViewSet):
    """التحديات."""

    queryset = Challenge.objects.all()
    serializer_class = ChallengeSerializer
    read_permission = 'sx_students.view'
    write_permission = 'sx_students.manage'


class RewardViewSet(ExtrasViewSet):
    """مكافآت التنقيط."""

    queryset = GamificationReward.objects.all()
    serializer_class = RewardSerializer
    read_permission = 'sx_students.view'
    write_permission = 'sx_students.manage'


class EquipmentViewSet(ExtrasViewSet):
    """المعدات والأجهزة."""

    queryset = Equipment.objects.all()
    serializer_class = EquipmentSerializer
    read_permission = 'inventory.view'
    write_permission = 'inventory.manage'


class EquipmentRentalViewSet(ExtrasViewSet):
    """إعارات المعدات."""

    queryset = EquipmentRental.objects.select_related('equipment', 'student')
    serializer_class = EquipmentRentalSerializer
    read_permission = 'inventory.view'
    write_permission = 'inventory.manage'


class FeedbackSurveyViewSet(ExtrasViewSet):
    """استطلاعات الرأي والتقييم."""

    queryset = FeedbackSurvey.objects.all()
    serializer_class = FeedbackSurveySerializer
    read_permission = 'sx_comms.view'
    write_permission = 'sx_comms.manage'


class SurveyViewSet(FeedbackSurveyViewSet):
    """اسم بديل مسجّل في urls باسم feedback-surveys."""


class FeedbackQuestionViewSet(ExtrasViewSet):
    """أسئلة الاستطلاعات."""

    queryset = FeedbackQuestion.objects.select_related('survey')
    serializer_class = FeedbackQuestionSerializer
    read_permission = 'sx_comms.view'
    write_permission = 'sx_comms.manage'


class SurveyQuestionViewSet(FeedbackQuestionViewSet):
    """اسم بديل مسجّل في urls باسم feedback-questions."""


class FeedbackViewSet(ExtrasViewSet):
    """ملاحظات التقييم المُدخلة."""

    queryset = Feedback.objects.select_related('survey', 'student')
    serializer_class = FeedbackSerializer
    read_permission = 'sx_comms.view'
    write_permission = 'sx_comms.manage'


class ComplaintViewSet(ExtrasViewSet):
    """الشكاوى والمقترحات."""

    queryset = Complaint.objects.select_related('student', 'reported_by')
    serializer_class = ComplaintSerializer
    read_permission = 'sx_comms.view'
    write_permission = 'sx_comms.manage'

    def filter_queryset(self, queryset):
        queryset = super().filter_queryset(queryset)
        priority = self.request.query_params.get('priority')
        if priority:
            queryset = queryset.filter(priority=priority)
        category = self.request.query_params.get('category')
        if category:
            queryset = queryset.filter(category=category)
        return queryset
