"""نقاط نهاية الإعلانات والمراسلات والإشعارات والاجتماعات والفعاليات والاستبيانات.

الكتابة الإدارية تتطلب comms.manage؛ أما صناديق المستخدمين الخاصة (محوّل
الرسائل والإشعارات ورصد الرد على الاستبيان) فيكفي فيها comms.view مع حصر
الوصول إلى سجلّات صاحبها نفسه — فالمنتسب العادي يرى رسائله ولا يغيّر رسائله أحداً.
"""
from django.db.models import Q
from django.utils import timezone
from rest_framework.decorators import action
from rest_framework.exceptions import AuthenticationFailed, PermissionDenied
from rest_framework.permissions import BasePermission
from rest_framework.response import Response

from schoolx.common.permissions import has_school_access
from schoolx.common.queryparams import date_param, int_param
from schoolx.common.views import SchoolScopedModelViewSet
from schoolx.comms.models import (Announcement, InternalMessage, Meeting, Notification,
                               SchoolEvent, Survey, SurveyQuestion, SurveyResponse,
                               NotificationTemplate, NotificationRule, ScheduledNotification,
                               NotificationDelivery)
from schoolx.comms.serializers import (AnnouncementSerializer, InternalMessageSerializer,
                                    MeetingSerializer, NotificationSerializer,
                                    SchoolEventSerializer, SurveyQuestionSerializer,
                                    SurveyResponseSerializer, SurveySerializer,
                                    NotificationTemplateSerializer, NotificationRuleSerializer,
                                    ScheduledNotificationSerializer, NotificationDeliverySerializer)


class CommsViewPermission(BasePermission):
    """فحوص HasScopedPermission نفسها، لكن Write يُقبل برمز comms.view وحده.

    تُستخدم لأفعال الصندوق الشخصي (تعليم كمقروء/الرد على استبيان): هذه ليست
    إدارة محتوى، ومن حق أي منتسب اطلاع على الرسائل أن يعلّم رسائله مقروءة.
    """

    message = 'لا تملك صلاحية الاطلاع على الاتصالات في المدرسة الحالية.'

    def has_permission(self, request, view):
        user = request.user
        if not (user and user.is_authenticated):
            raise AuthenticationFailed('يجب تسجيل الدخول أولاً.')
        school = getattr(request, 'school', None)
        if school is None:
            raise PermissionDenied('لم تُحدَّد مدرسة نشطة لهذا المستخدم.')
        if not has_school_access(user, school):
            raise PermissionDenied('لا انتساب نشط لك في هذه المدرسة.')
        return user.can(school, 'sx_comms.view')


class AnnouncementViewSet(SchoolScopedModelViewSet):
    """الإعلانات — المسودة لا تُنشر إلا بمنهج publish برمز manage."""

    queryset = Announcement.objects.all()
    serializer_class = AnnouncementSerializer
    read_permission = 'sx_comms.view'
    write_permission = 'sx_comms.manage'

    def filter_queryset(self, queryset):
        params = self.request.query_params
        for field in ('status', 'audience'):
            value = params.get(field)
            if value:
                queryset = queryset.filter(**{field: value})
        return queryset

    @action(detail=True, methods=['post'])
    def publish(self, request, pk=None):
        announcement = self.get_object()
        announcement.status = Announcement.Status.PUBLISHED
        if announcement.publish_on is None:
            announcement.publish_on = timezone.localdate()
        announcement.updated_by = request.user
        announcement.save(update_fields=['status', 'publish_on', 'updated_by', 'updated_at'])
        return Response(AnnouncementSerializer(announcement, context={'request': request}).data)


class InternalMessageViewSet(SchoolScopedModelViewSet):
    """الرسائل الداخلية — المرسل لا يُقرأ من الجسم أبداً بل من الجلسة."""

    queryset = InternalMessage.objects.select_related('sender', 'recipient', 'thread')
    serializer_class = InternalMessageSerializer
    read_permission = 'sx_comms.view'
    write_permission = 'sx_comms.manage'

    def get_queryset(self):
        """عزل الصندوق الشخصي: المدير يرى الكل، والمنتسب رسائله فقط (كمرسِل أو مستلِم).

        بلا هذا الحصر يقرأ أي_holder برمز comms.view خصوصيات زملائه عبر
        GET /api/messages/ — وهو ما تعد به وثيقة الوحدة لكن لم يُنفَّذ قط.
        """
        queryset = super().get_queryset()
        if self.request.user.can(self.request.school, 'sx_comms.manage'):
            return queryset
        user = self.request.user
        return queryset.filter(Q(sender=user) | Q(recipient=user))

    def filter_queryset(self, queryset):
        params = self.request.query_params
        for field in ('sender', 'recipient', 'thread'):
            value = int_param(params, field)
            if value is not None:
                queryset = queryset.filter(**{f'{field}_id': value})
        if params.get('unread') in ('1', 'true'):
            queryset = queryset.filter(read_at__isnull=True)
        return queryset

    @action(detail=True, methods=['post'], url_path='read',
            permission_classes=[CommsViewPermission])
    def mark_read(self, request, pk=None):
        message = self.get_object()
        if message.recipient_id != request.user.pk:
            raise PermissionDenied('لا تُعلّم رسالة غير موجهة إليك.')
        if message.read_at is None:
            message.read_at = timezone.now()
            message.save(update_fields=['read_at', 'updated_at'])
        return Response(InternalMessageSerializer(message, context={'request': request}).data)


class NotificationViewSet(SchoolScopedModelViewSet):
    """الإشعارات — لكل منتسب صندوقه، والتعليم مقروء خاص بصاحبه."""

    queryset = Notification.objects.select_related('recipient')
    serializer_class = NotificationSerializer
    read_permission = 'sx_comms.view'
    write_permission = 'sx_comms.manage'

    def get_queryset(self):
        """صندوق الإشعارات شخصي: من لا يملك comms.manage يرى إشعاراته وحدها."""
        queryset = super().get_queryset()
        if self.request.user.can(self.request.school, 'sx_comms.manage'):
            return queryset
        return queryset.filter(recipient=self.request.user)

    def filter_queryset(self, queryset):
        params = self.request.query_params
        category = params.get('category')
        if category:
            queryset = queryset.filter(category=category)
        recipient = int_param(params, 'recipient')
        if recipient is not None:
            queryset = queryset.filter(recipient_id=recipient)
        if params.get('unread') in ('1', 'true'):
            queryset = queryset.filter(read_at__isnull=True)
        return queryset

    @action(detail=True, methods=['post'], url_path='read',
            permission_classes=[CommsViewPermission])
    def mark_read(self, request, pk=None):
        notification = self.get_object()
        if notification.recipient_id != request.user.pk:
            raise PermissionDenied('لا تُعلّم إشعاراً غير موجه إليك.')
        if notification.read_at is None:
            notification.read_at = timezone.now()
            notification.save(update_fields=['read_at', 'updated_at'])
        return Response(NotificationSerializer(notification,
                                               context={'request': request}).data)

    @action(detail=False, methods=['post'], url_path='read-all',
            permission_classes=[CommsViewPermission])
    def mark_all_read(self, request):
        updated = Notification.objects.filter(
            school=request.school, recipient=request.user,
            read_at__isnull=True).update(read_at=timezone.now())
        return Response({'updated': updated})

    @action(detail=False, methods=['get'], url_path='grouped',
            permission_classes=[CommsViewPermission])
    def grouped(self, request):
        """إرجاع الإشعارات المجمعة حسب الفئة مع عداد لكل فئة."""
        user = request.user
        school = request.school
        
        # الحصول على إشعارات المستخدم
        queryset = Notification.objects.filter(school=school, recipient=user)
        
        # تجميع حسب الفئة
        categories = {}
        for category_choice in Notification.Category.choices:
            category_value = category_choice[0]
            category_label = category_choice[1]
            
            category_notifications = queryset.filter(category=category_value)
            unread_count = category_notifications.filter(read_at__isnull=True).count()
            total_count = category_notifications.count()
            
            # آخر 5 إشعارات من هذه الفئة
            recent = category_notifications.order_by('-created_at')[:5]
            recent_data = NotificationSerializer(recent, many=True, context={'request': request}).data
            
            categories[category_value] = {
                'label': category_label,
                'unread_count': unread_count,
                'total_count': total_count,
                'recent': recent_data
            }
        
        # إحصائيات عامة
        total_unread = queryset.filter(read_at__isnull=True).count()
        total_count = queryset.count()
        
        return Response({
            'summary': {
                'total_unread': total_unread,
                'total_count': total_count
            },
            'categories': categories
        })



class MeetingViewSet(SchoolScopedModelViewSet):
    """الاجتماعات — الحاضرون m2m من مستخدمى المدرسة."""

    queryset = Meeting.objects.prefetch_related('attendees')
    serializer_class = MeetingSerializer
    read_permission = 'sx_comms.view'
    write_permission = 'sx_comms.manage'

    def filter_queryset(self, queryset):
        params = self.request.query_params
        status_value = params.get('status')
        if status_value:
            queryset = queryset.filter(status=status_value)
        attendee = int_param(params, 'attendee')
        if attendee is not None:
            queryset = queryset.filter(attendees__pk=attendee).distinct()
        return queryset


class SchoolEventViewSet(SchoolScopedModelViewSet):
    """الفعاليات المدرسية — من تاريخ إلى تاريخ للحالات المجدولة."""

    queryset = SchoolEvent.objects.all()
    serializer_class = SchoolEventSerializer
    read_permission = 'sx_comms.view'
    write_permission = 'sx_comms.manage'

    def filter_queryset(self, queryset):
        params = self.request.query_params
        status_value = params.get('status')
        if status_value:
            queryset = queryset.filter(status=status_value)
        date_from, date_to = date_param(params, 'from'), date_param(params, 'to')
        if date_from is not None:
            queryset = queryset.filter(date__gte=date_from)
        if date_to is not None:
            queryset = queryset.filter(date__lte=date_to)
        return queryset


class SurveyViewSet(SchoolScopedModelViewSet):
    """الاستبيانات — الأسئلة تعشّش داخل الاستبيان، والإغلاق لا يحذف الردود."""

    queryset = Survey.objects.prefetch_related('questions')
    serializer_class = SurveySerializer
    read_permission = 'sx_comms.view'
    write_permission = 'sx_comms.manage'

    def filter_queryset(self, queryset):
        status_value = self.request.query_params.get('status')
        return queryset.filter(status=status_value) if status_value else queryset

    @action(detail=True, methods=['post'])
    def close(self, request, pk=None):
        survey = self.get_object()
        survey.status = Survey.Status.CLOSED
        survey.updated_by = request.user
        survey.save(update_fields=['status', 'updated_by', 'updated_at'])
        return Response(SurveySerializer(survey, context={'request': request}).data)


class SurveyQuestionViewSet(SchoolScopedModelViewSet):
    """أسئلة الاستبيان — ترتيب فريد داخل كل استبيان (يضمنه القيد في القاعدة)."""

    queryset = SurveyQuestion.objects.select_related('survey')
    serializer_class = SurveyQuestionSerializer
    read_permission = 'sx_comms.view'
    write_permission = 'sx_comms.manage'

    def filter_queryset(self, queryset):
        survey = int_param(self.request.query_params, 'survey')
        return queryset.filter(survey_id=survey) if survey is not None else queryset


class SurveyResponseViewSet(SchoolScopedModelViewSet):
    """الردود — المدير يرى كل الردود، والمنتسب العادي صناديقه فقط."""

    queryset = SurveyResponse.objects.select_related('survey', 'respondent') \
        .prefetch_related('answers__question')
    serializer_class = SurveyResponseSerializer
    read_permission = 'sx_comms.view'
    write_permission = 'sx_comms.view'

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.request.user.can(self.request.school, 'sx_comms.manage'):
            return queryset
        return queryset.filter(respondent=self.request.user)

    def filter_queryset(self, queryset):
        survey = int_param(self.request.query_params, 'survey')
        return queryset.filter(survey_id=survey) if survey is not None else queryset


class NotificationTemplateViewSet(SchoolScopedModelViewSet):
    """قوالب الإشعارات — قوالب قابلة لإعادة الاستخدام."""

    queryset = NotificationTemplate.objects.all()
    serializer_class = NotificationTemplateSerializer
    read_permission = 'sx_comms.view'
    write_permission = 'sx_comms.manage'


class NotificationRuleViewSet(SchoolScopedModelViewSet):
    """قواعد الإشعارات الآلية — تُشغّل تلقائياً عند أحداث معينة."""

    queryset = NotificationRule.objects.select_related('template')
    serializer_class = NotificationRuleSerializer
    read_permission = 'sx_comms.view'
    write_permission = 'sx_comms.manage'

    def filter_queryset(self, queryset):
        params = self.request.query_params
        trigger_type = params.get('trigger_type')
        if trigger_type:
            queryset = queryset.filter(trigger_type=trigger_type)
        if params.get('active') in ('1', 'true'):
            queryset = queryset.filter(is_active=True)
        return queryset

    @action(detail=True, methods=['post'])
    def toggle(self, request, pk=None):
        """تفعيل/تعطيل القاعدة."""
        rule = self.get_object()
        rule.is_active = not rule.is_active
        rule.updated_by = request.user
        rule.save(update_fields=['is_active', 'updated_by', 'updated_at'])
        return Response(NotificationRuleSerializer(rule, context={'request': request}).data)


class ScheduledNotificationViewSet(SchoolScopedModelViewSet):
    """الإشعارات المجدولة — تُرسل في وقت محدد."""

    queryset = ScheduledNotification.objects.select_related('template')
    serializer_class = ScheduledNotificationSerializer
    read_permission = 'sx_comms.view'
    write_permission = 'sx_comms.manage'

    def filter_queryset(self, queryset):
        params = self.request.query_params
        status_value = params.get('status')
        if status_value:
            queryset = queryset.filter(status=status_value)
        return queryset

    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """إلغاء إشعار مجدول."""
        scheduled = self.get_object()
        if scheduled.status != ScheduledNotification.Status.PENDING:
            raise PermissionDenied('لا يمكن إلغاء إشعار تم إرساله بالفعل.')
        scheduled.status = ScheduledNotification.Status.CANCELED
        scheduled.updated_by = request.user
        scheduled.save(update_fields=['status', 'updated_by', 'updated_at'])
        return Response(ScheduledNotificationSerializer(scheduled, context={'request': request}).data)


class NotificationDeliveryViewSet(SchoolScopedModelViewSet):
    """سجلات توصيل الإشعارات — تتبع حالة الإرسال عبر القنوات."""

    queryset = NotificationDelivery.objects.select_related('notification')
    serializer_class = NotificationDeliverySerializer
    read_permission = 'sx_comms.view'
    write_permission = 'sx_comms.manage'

    def filter_queryset(self, queryset):
        params = self.request.query_params
        notification = int_param(params, 'notification')
        if notification is not None:
            queryset = queryset.filter(notification_id=notification)
        channel = params.get('channel')
        if channel:
            queryset = queryset.filter(channel=channel)
        status_value = params.get('status')
        if status_value:
            queryset = queryset.filter(status=status_value)
        return queryset
