"""مسلسّلات نظام الدردشة المباشرة."""
from rest_framework import serializers
from django.db import models

from schoolx.common.serializers import ScopedFKMixin
from schoolx.comms.models_chat import (
    ChatRoom, ChatParticipant, ChatMessage, MessageRead, TypingIndicator
)


class _SchoolCreateSerializer(ScopedFKMixin, serializers.ModelSerializer):
    """أصل مشترك: المدرسة تُملأ من الجلسة لا من جسم الطلب."""

    def create(self, validated_data):
        validated_data['school'] = self.context['request'].school
        return super().create(validated_data)


class ChatRoomSerializer(_SchoolCreateSerializer):
    room_type_label = serializers.CharField(source='get_room_type_display', read_only=True)
    status_label = serializers.CharField(source='get_status_display', read_only=True)
    participant_count = serializers.SerializerMethodField()
    unread_count = serializers.SerializerMethodField()
    last_message = serializers.SerializerMethodField()

    class Meta:
        model = ChatRoom
        fields = ('id', 'name', 'room_type', 'room_type_label', 'status', 'status_label',
                  'description', 'avatar', 'participant_count', 'unread_count',
                  'last_message', 'is_archived', 'created_at')
        read_only_fields = ('id', 'room_type_label', 'status_label', 'participant_count',
                            'unread_count', 'last_message', 'is_archived', 'created_at')

    def get_participant_count(self, room):
        return room.participants.count()

    def get_unread_count(self, room):
        user = self.context['request'].user
        return room.messages.filter(
            ~models.Q(sender=user),
            created_at__gt=models.F('room__participants__last_read_at')
        ).count()

    def get_last_message(self, room):
        last = room.messages.filter(is_deleted=False).order_by('-created_at').first()
        if last:
            return {
                'id': last.id,
                'content': last.content[:100],
                'sender': last.sender.full_name if last.sender else None,
                'created_at': last.created_at,
            }
        return None


class ChatParticipantSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source='user.full_name', read_only=True)
    user_email = serializers.CharField(source='user.email', read_only=True)
    role_label = serializers.CharField(source='get_role_display', read_only=True)

    class Meta:
        model = ChatParticipant
        fields = ('id', 'room', 'user', 'user_name', 'user_email', 'role', 'role_label',
                  'last_read_at', 'is_muted', 'mute_until')
        read_only_fields = ('id', 'user_name', 'user_email', 'role_label')


class ChatMessageSerializer(serializers.ModelSerializer):
    sender_name = serializers.CharField(source='sender.full_name', read_only=True)
    sender_avatar = serializers.ImageField(source='sender.avatar', read_only=True)
    message_type_label = serializers.CharField(source='get_message_type_display', read_only=True)
    is_read = serializers.SerializerMethodField()
    reply_to_content = serializers.CharField(source='reply_to.content', read_only=True)

    class Meta:
        model = ChatMessage
        fields = ('id', 'room', 'sender', 'sender_name', 'sender_avatar', 'message_type',
                  'message_type_label', 'content', 'file', 'reply_to', 'reply_to_content',
                  'is_edited', 'edited_at', 'is_deleted', 'deleted_at', 'reactions',
                  'is_read', 'created_at')
        read_only_fields = ('id', 'sender_name', 'sender_avatar', 'message_type_label',
                            'reply_to_content', 'is_edited', 'edited_at', 'deleted_at',
                            'is_read', 'created_at')

    def get_is_read(self, message):
        return message.read_receipts.exists()


class MessageReadSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source='user.full_name', read_only=True)

    class Meta:
        model = MessageRead
        fields = ('id', 'message', 'user', 'user_name', 'read_at')
        read_only_fields = ('id', 'user_name', 'read_at')


class TypingIndicatorSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source='user.full_name', read_only=True)

    class Meta:
        model = TypingIndicator
        fields = ('id', 'room', 'user', 'user_name', 'updated_at')
        read_only_fields = ('id', 'user_name', 'updated_at')
