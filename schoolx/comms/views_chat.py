"""نقاط نهاية نظام الدردشة المباشرة."""
from django.db.models import Q
from django.utils import timezone
from rest_framework.decorators import action
from rest_framework.response import Response

from schoolx.common.queryparams import int_param
from schoolx.common.views import SchoolScopedModelViewSet
from schoolx.comms.models_chat import (
    ChatRoom, ChatParticipant, ChatMessage, MessageRead, TypingIndicator
)
from schoolx.comms.serializers_chat import (
    ChatRoomSerializer, ChatParticipantSerializer, ChatMessageSerializer,
    MessageReadSerializer, TypingIndicatorSerializer
)


class ChatRoomViewSet(SchoolScopedModelViewSet):
    """غرف الدردشة."""

    queryset = ChatRoom.objects.all()
    serializer_class = ChatRoomSerializer
    read_permission = 'sx_comms.view'
    write_permission = 'sx_comms.manage'

    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        # المستخدم يرى فقط الغرف التي هو مشارك فيها
        return queryset.filter(participants__user=user).distinct()

    def filter_queryset(self, queryset):
        params = self.request.query_params
        room_type = params.get('room_type')
        if room_type:
            queryset = queryset.filter(room_type=room_type)
        status = params.get('status')
        if status:
            queryset = queryset.filter(status=status)
        return queryset

    def perform_create(self, serializer):
        room = serializer.save(created_by=self.request.user)
        # إضافة المنشئ كمشرف
        ChatParticipant.objects.create(
            room=room,
            user=self.request.user,
            role=ChatParticipant.Role.ADMIN
        )
        return room

    @action(detail=True, methods=['post'])
    def join(self, request, pk=None):
        """انضمام إلى غرفة الدردشة."""
        room = self.get_object()
        participant, created = ChatParticipant.objects.get_or_create(
            room=room,
            user=request.user,
            defaults={'role': ChatParticipant.Role.MEMBER}
        )
        return Response(ChatParticipantSerializer(participant).data)

    @action(detail=True, methods=['post'])
    def leave(self, request, pk=None):
        """مغادرة غرفة الدردشة."""
        room = self.get_object()
        ChatParticipant.objects.filter(room=room, user=request.user).delete()
        return Response({'message': 'Left room successfully'})

    @action(detail=True, methods=['post'])
    def mark_read(self, request, pk=None):
        """تعليم الرسائل كمقروءة."""
        room = self.get_object()
        participant = ChatParticipant.objects.get(room=room, user=request.user)
        participant.last_read_at = timezone.now()
        participant.save(update_fields=['last_read_at'])
        return Response(ChatParticipantSerializer(participant).data)


class ChatParticipantViewSet(SchoolScopedModelViewSet):
    """مشاركو الدردشة."""

    queryset = ChatParticipant.objects.select_related('user', 'room')
    serializer_class = ChatParticipantSerializer
    read_permission = 'sx_comms.view'
    write_permission = 'sx_comms.manage'

    def filter_queryset(self, queryset):
        room = int_param(self.request.query_params, 'room')
        if room is not None:
            queryset = queryset.filter(room_id=room)
        return queryset

    @action(detail=True, methods=['post'])
    def mute(self, request, pk=None):
        """كتم المستخدم."""
        participant = self.get_object()
        mute_duration = request.data.get('duration_hours', 24)
        participant.is_muted = True
        participant.mute_until = timezone.now() + timezone.timedelta(hours=mute_duration)
        participant.save(update_fields=['is_muted', 'mute_until'])
        return Response(ChatParticipantSerializer(participant).data)

    @action(detail=True, methods=['post'])
    def unmute(self, request, pk=None):
        """إلغاء كتم المستخدم."""
        participant = self.get_object()
        participant.is_muted = False
        participant.mute_until = None
        participant.save(update_fields=['is_muted', 'mute_until'])
        return Response(ChatParticipantSerializer(participant).data)


class ChatMessageViewSet(SchoolScopedModelViewSet):
    """رسائل الدردشة."""

    queryset = ChatMessage.objects.select_related('sender', 'reply_to')
    serializer_class = ChatMessageSerializer
    read_permission = 'sx_comms.view'
    write_permission = 'sx_comms.view'

    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        # المستخدم يرى فقط رسائل الغرف التي هو مشارك فيها
        return queryset.filter(room__participants__user=user).distinct()

    def filter_queryset(self, queryset):
        room = int_param(self.request.query_params, 'room')
        if room is not None:
            queryset = queryset.filter(room_id=room)
        if self.request.query_params.get('deleted') not in ('1', 'true'):
            queryset = queryset.filter(is_deleted=False)
        return queryset

    def perform_create(self, serializer):
        # التحقق من أن المستخدم مشارك في الغرفة
        room = serializer.validated_data['room']
        if not ChatParticipant.objects.filter(room=room, user=self.request.user).exists():
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied('You are not a participant in this room')
        serializer.save(sender=self.request.user)

    @action(detail=True, methods=['post'])
    def edit(self, request, pk=None):
        """تعديل الرسالة."""
        message = self.get_object()
        if message.sender != request.user:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied('You can only edit your own messages')
        if message.is_deleted:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied('Cannot edit deleted messages')

        message.content = request.data.get('content', message.content)
        message.is_edited = True
        message.edited_at = timezone.now()
        message.save(update_fields=['content', 'is_edited', 'edited_at'])
        return Response(ChatMessageSerializer(message).data)

    @action(detail=True, methods=['post'])
    def delete(self, request, pk=None):
        """حذف الرسالة (ناعم)."""
        message = self.get_object()
        if message.sender != request.user:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied('You can only delete your own messages')

        message.is_deleted = True
        message.deleted_at = timezone.now()
        message.save(update_fields=['is_deleted', 'deleted_at'])
        return Response(ChatMessageSerializer(message).data)

    @action(detail=True, methods=['post'])
    def mark_read(self, request, pk=None):
        """تعليم الرسالة كمقروءة."""
        message = self.get_object()
        read, created = MessageRead.objects.get_or_create(
            message=message,
            user=request.user
        )
        return Response(MessageReadSerializer(read).data)

    @action(detail=True, methods=['post'])
    def add_reaction(self, request, pk=None):
        """إضافة تفاعل."""
        message = self.get_object()
        emoji = request.data.get('emoji')
        if not emoji:
            return Response({'error': 'emoji required'}, status=400)

        reactions = message.reactions or {}
        user_id = str(request.user.id)

        if user_id in reactions:
            if reactions[user_id] == emoji:
                # إزالة التفاعل إذا كان نفس التفاعل
                del reactions[user_id]
            else:
                # تغيير التفاعل
                reactions[user_id] = emoji
        else:
            reactions[user_id] = emoji

        message.reactions = reactions
        message.save(update_fields=['reactions'])
        return Response(ChatMessageSerializer(message).data)


class MessageReadViewSet(SchoolScopedModelViewSet):
    """سجلات قراءة الرسائل."""

    queryset = MessageRead.objects.select_related('user', 'message')
    serializer_class = MessageReadSerializer
    read_permission = 'sx_comms.view'
    write_permission = None  # قراءة فقط

    def filter_queryset(self, queryset):
        message = int_param(self.request.query_params, 'message')
        if message is not None:
            queryset = queryset.filter(message_id=message)
        return queryset


class TypingIndicatorViewSet(SchoolScopedModelViewSet):
    """مؤشرات الكتابة."""

    queryset = TypingIndicator.objects.select_related('user')
    serializer_class = TypingIndicatorSerializer
    read_permission = 'sx_comms.view'
    write_permission = 'sx_comms.view'

    def filter_queryset(self, queryset):
        room = int_param(self.request.query_params, 'room')
        if room is not None:
            queryset = queryset.filter(room_id=room)
        return queryset

    @action(detail=False, methods=['post'])
    def start_typing(self, request):
        """بدء الكتابة."""
        room_id = request.data.get('room_id')
        if not room_id:
            return Response({'error': 'room_id required'}, status=400)

        from schoolx.comms.models_chat import ChatRoom
        try:
            room = ChatRoom.objects.get(id=room_id, school=request.school)
        except ChatRoom.DoesNotExist:
            return Response({'error': 'Room not found'}, status=404)

        indicator, created = TypingIndicator.objects.get_or_create(
            room=room,
            user=request.user
        )
        return Response(TypingIndicatorSerializer(indicator).data)

    @action(detail=False, methods=['post'])
    def stop_typing(self, request):
        """إيقاف الكتابة."""
        room_id = request.data.get('room_id')
        if room_id:
            TypingIndicator.objects.filter(
                room_id=room_id,
                user=request.user
            ).delete()
        return Response({'message': 'Stopped typing'})
