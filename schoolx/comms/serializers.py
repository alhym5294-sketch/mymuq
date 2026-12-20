"""مسلسّلات الإعلانات والمراسلات والإشعارات والاجتماعات والفعاليات والاستبيانات."""
from django.utils import timezone
from rest_framework import serializers

from schoolx.common.permissions import has_school_access
from schoolx.common.serializers import ScopedFKMixin
from schoolx.comms.models import (Announcement, InternalMessage, Meeting, Notification,
                               SchoolEvent, Survey, SurveyAnswer, SurveyQuestion,
                               SurveyResponse, NotificationTemplate, NotificationRule,
                               ScheduledNotification, NotificationDelivery)


class _SchoolCreateSerializer(ScopedFKMixin, serializers.ModelSerializer):
    """أصل مشترك: المدرسة تُملأ من الجلسة لا من جسم الطلب."""

    def create(self, validated_data):
        validated_data['school'] = self.context['request'].school
        return super().create(validated_data)


class AnnouncementSerializer(_SchoolCreateSerializer):
    audience_label = serializers.CharField(source='get_audience_display', read_only=True)
    status_label = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = Announcement
        fields = ('id', 'title', 'body', 'audience', 'audience_label', 'status',
                  'status_label', 'publish_on', 'expire_on', 'is_archived', 'created_at')
        read_only_fields = ('id', 'audience_label', 'status_label', 'is_archived', 'created_at')

    def validate(self, attrs):
        publish = attrs.get('publish_on') or getattr(self.instance, 'publish_on', None)
        expire = attrs.get('expire_on') or getattr(self.instance, 'expire_on', None)
        if publish and expire and expire < publish:
            raise serializers.ValidationError({'expire_on': 'انتهاء الصلاحية قبل تاريخ النشر.'})
        return attrs


class InternalMessageSerializer(_SchoolCreateSerializer):
    sender_name = serializers.CharField(source='sender.full_name', read_only=True)
    recipient_name = serializers.CharField(source='recipient.full_name', read_only=True)
    is_read = serializers.SerializerMethodField()

    class Meta:
        model = InternalMessage
        fields = ('id', 'sender', 'sender_name', 'recipient', 'recipient_name',
                  'subject', 'body', 'thread', 'read_at', 'is_read', 'created_at')
        read_only_fields = ('id', 'sender', 'sender_name', 'recipient_name',
                            'read_at', 'is_read', 'created_at')

    def get_is_read(self, message):
        return message.read_at is not None

    def validate_recipient(self, value):
        user = self.context['request'].user
        if value.pk == user.pk:
            raise serializers.ValidationError('لا تُرسَل الرسالة إلى نفسك.')
        if not has_school_access(value, self.context['request'].school):
            raise serializers.ValidationError('المستلِم لا انتساب نشط له في هذه المدرسة.')
        return value

    def create(self, validated_data):
        validated_data['sender'] = self.context['request'].user
        return super().create(validated_data)


class NotificationSerializer(_SchoolCreateSerializer):
    recipient_name = serializers.CharField(source='recipient.full_name', read_only=True)
    category_label = serializers.CharField(source='get_category_display', read_only=True)
    is_read = serializers.SerializerMethodField()

    class Meta:
        model = Notification
        fields = ('id', 'recipient', 'recipient_name', 'title', 'body', 'category',
                  'category_label', 'read_at', 'is_read', 'created_at')
        read_only_fields = ('id', 'recipient_name', 'category_label', 'read_at',
                            'is_read', 'created_at')

    def get_is_read(self, notification):
        return notification.read_at is not None

    def validate_recipient(self, value):
        if not has_school_access(value, self.context['request'].school):
            raise serializers.ValidationError('المستلِم لا انتساب نشط له في هذه المدرسة.')
        return value


class MeetingSerializer(_SchoolCreateSerializer):
    status_label = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = Meeting
        fields = ('id', 'title', 'starts_at', 'ends_at', 'location', 'agenda', 'minutes',
                  'status', 'status_label', 'attendees', 'is_archived', 'created_at')
        read_only_fields = ('id', 'status_label', 'is_archived', 'created_at')

    def validate(self, attrs):
        starts = attrs.get('starts_at') or getattr(self.instance, 'starts_at', None)
        ends = attrs.get('ends_at') or getattr(self.instance, 'ends_at', None)
        if starts and ends and ends <= starts:
            raise serializers.ValidationError({'ends_at': 'النهاية يجب أن تكون بعد البداية.'})
        school = self.context['request'].school
        for attendee in attrs.get('attendees') or []:
            if not has_school_access(attendee, school):
                raise serializers.ValidationError(
                    {'attendees': 'أحد الحضور لا انتساب نشط له في هذه المدرسة.'})
        return attrs


class SchoolEventSerializer(_SchoolCreateSerializer):
    status_label = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = SchoolEvent
        fields = ('id', 'title', 'description', 'date', 'location', 'status',
                  'status_label', 'is_archived', 'created_at')
        read_only_fields = ('id', 'status_label', 'is_archived', 'created_at')


class SurveyQuestionSerializer(_SchoolCreateSerializer):
    kind_label = serializers.CharField(source='get_kind_display', read_only=True)

    class Meta:
        model = SurveyQuestion
        fields = ('id', 'survey', 'prompt', 'kind', 'kind_label', 'choices', 'order')
        read_only_fields = ('id', 'kind_label')

    def validate(self, attrs):
        survey = attrs.get('survey') or getattr(self.instance, 'survey', None)
        order = attrs.get('order', getattr(self.instance, 'order', 1))
        dup = SurveyQuestion.objects.filter(survey=survey, order=order)
        if self.instance:
            dup = dup.exclude(pk=self.instance.pk)
        if dup.exists():
            raise serializers.ValidationError({'order': 'هذا الترتيب مستخدم في الاستبيان.'})
        return attrs


class SurveyAnswerSerializer(serializers.ModelSerializer):
    class Meta:
        model = SurveyAnswer
        fields = ('id', 'question', 'value')


class SurveyResponseSerializer(_SchoolCreateSerializer):
    answers = SurveyAnswerSerializer(many=True, required=False)
    respondent_name = serializers.CharField(source='respondent.full_name', read_only=True)

    class Meta:
        model = SurveyResponse
        fields = ('id', 'survey', 'respondent', 'respondent_name', 'answered_at', 'answers')
        read_only_fields = ('id', 'respondent', 'respondent_name', 'answered_at')

    def validate(self, attrs):
        survey = attrs.get('survey') or getattr(self.instance, 'survey', None)
        if survey and survey.status != Survey.Status.ACTIVE:
            raise serializers.ValidationError({'survey': 'الاستبيان لا يستقبل ردوداً الآن.'})
        # أسئلة من استبيان/مدرسة أخرى تُحقن بـPK خام: كل سؤال يجب أن يكون ابن هذا الاستبيان
        for item in attrs.get('answers') or []:
            question = item.get('question')
            if question is not None and (survey is None or question.survey_id != survey.pk):
                raise serializers.ValidationError(
                    {'answers': ' أحد الأسئلة لا ينتمي إلى هذا الاستبيان.'})
        user = self.context['request'].user
        # التعديل قد يكون من مدير على ردّ منتسب آخر: المالك يبقى صاحبه، لا يُنسَب للمعدِّل
        respondent = user if self.instance is None else self.instance.respondent
        dup = SurveyResponse.objects.filter(survey=survey, respondent=respondent)
        if self.instance:
            dup = dup.exclude(pk=self.instance.pk)
        if survey and dup.exists():
            raise serializers.ValidationError({'survey': 'لقد شارك في هذا الاستبيان بالفعل.'})
        attrs['respondent'] = respondent
        return attrs

    def _write_answers(self, response, answers_data):
        response.answers.all().delete()
        for item in answers_data:
            SurveyAnswer.objects.create(response=response, **item)

    def create(self, validated_data):
        answers_data = validated_data.pop('answers', [])
        response = super().create(validated_data)
        self._write_answers(response, answers_data)
        return response

    def update(self, instance, validated_data):
        answers_data = validated_data.pop('answers', None)
        response = super().update(instance, validated_data)
        if answers_data is not None:
            self._write_answers(response, answers_data)
        return response


class SurveySerializer(_SchoolCreateSerializer):
    questions = SurveyQuestionSerializer(many=True, read_only=True)
    status_label = serializers.CharField(source='get_status_display', read_only=True)
    response_count = serializers.SerializerMethodField()

    class Meta:
        model = Survey
        fields = ('id', 'title', 'description', 'status', 'status_label', 'due_on',
                  'questions', 'response_count', 'is_archived', 'created_at')
        read_only_fields = ('id', 'status_label', 'questions', 'response_count',
                            'is_archived', 'created_at')

    def get_response_count(self, survey):
        return survey.responses.count()


class NotificationTemplateSerializer(_SchoolCreateSerializer):
    class Meta:
        model = NotificationTemplate
        fields = ('id', 'name', 'title_template', 'body_template', 'channels',
                  'variables', 'is_archived', 'created_at')
        read_only_fields = ('id', 'is_archived', 'created_at')


class NotificationRuleSerializer(_SchoolCreateSerializer):
    trigger_type_label = serializers.CharField(source='get_trigger_type_display', read_only=True)
    priority_label = serializers.CharField(source='get_priority_display', read_only=True)
    template_name = serializers.CharField(source='template.name', read_only=True)

    class Meta:
        model = NotificationRule
        fields = ('id', 'name', 'trigger_type', 'trigger_type_label', 'template',
                  'template_name', 'priority', 'priority_label', 'conditions',
                  'recipients', 'is_active', 'is_archived', 'created_at')
        read_only_fields = ('id', 'trigger_type_label', 'priority_label', 'template_name',
                            'is_archived', 'created_at')


class ScheduledNotificationSerializer(_SchoolCreateSerializer):
    template_name = serializers.CharField(source='template.name', read_only=True)
    status_label = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = ScheduledNotification
        fields = ('id', 'template', 'template_name', 'scheduled_for', 'variables',
                  'recipients', 'status', 'status_label', 'sent_at', 'error_message',
                  'retry_count', 'is_archived', 'created_at')
        read_only_fields = ('id', 'template_name', 'status_label', 'sent_at',
                            'error_message', 'retry_count', 'is_archived', 'created_at')


class NotificationDeliverySerializer(serializers.ModelSerializer):
    channel_label = serializers.CharField(source='get_channel_display', read_only=True)
    status_label = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = NotificationDelivery
        fields = ('id', 'channel', 'channel_label', 'status', 'status_label',
                  'delivered_at', 'opened_at', 'error_message', 'metadata', 'created_at')
        read_only_fields = ('id', 'channel_label', 'status_label', 'delivered_at',
                            'opened_at', 'error_message', 'created_at')
