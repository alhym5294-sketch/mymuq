"""
Views لنظام المحادثة بين المدرب والمتدرب
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.contrib.auth import get_user_model
from .models import ChatRoom, ChatMessage

User = get_user_model()


@login_required
def chat_list(request):
    """قائمة المحادثات"""
    if request.user.account_type == 'trainer':
        # المدرب يرى محادثاته مع المتدربين
        rooms = ChatRoom.objects.filter(
            trainer=request.user,
            is_active=True
        ).select_related('trainee').order_by('-last_message_at')
    else:
        # المتدرب يرى محادثاته مع المدربين
        rooms = ChatRoom.objects.filter(
            trainee=request.user,
            is_active=True
        ).select_related('trainer').order_by('-last_message_at')

    context = {
        'rooms': rooms,
    }
    return render(request, 'users/chat_list.html', context)


@login_required
def chat_room(request, room_name):
    """غرفة المحادثة"""
    room = get_object_or_404(ChatRoom, room_name=room_name)

    # التحقق من الصلاحية
    if room.trainer != request.user and room.trainee != request.user:
        return redirect('chat_list')

    # جلب الرسائل
    messages = ChatMessage.objects.filter(
        room=room
    ).select_related('sender').order_by('timestamp')

    # تعليم الرسائل غير المقروءة كمقروءة
    if request.user == room.trainee:
        ChatMessage.objects.filter(
            room=room,
            is_read=False
        ).exclude(sender=request.user).update(is_read=True)

    context = {
        'room': room,
        'messages': messages,
        'other_user': room.trainer if request.user == room.trainee else room.trainee
    }
    return render(request, 'users/chat_room.html', context)


@login_required
def start_chat(request, user_id):
    """بدء محادثة جديدة"""
    other_user = get_object_or_404(User, id=user_id)

    # التحقق من أن المستخدمين مختلفين
    if other_user == request.user:
        return redirect('chat_list')

    # تحديد المدرب والمتدرب
    if request.user.account_type == 'trainer' and other_user.account_type == 'trainee':
        trainer, trainee = request.user, other_user
    elif request.user.account_type == 'trainee' and other_user.account_type == 'trainer':
        trainer, trainee = other_user, request.user
    else:
        return redirect('chat_list')

    # الحصول على أو إنشاء الغرفة
    room = ChatRoom.get_or_create_room(trainer, trainee)

    return redirect('chat_room', room_name=room.room_name)


@login_required
@require_POST
def send_message(request):
    """إرسال رسالة"""
    room_name = request.POST.get('room_name')
    message = request.POST.get('message')

    if not message or not room_name:
        return JsonResponse({'success': False, 'error': 'البيانات غير مكتملة'})

    try:
        room = ChatRoom.objects.get(room_name=room_name)

        # التحقق من الصلاحية
        if room.trainer != request.user and room.trainee != request.user:
            return JsonResponse({'success': False, 'error': 'غير مصرح'})

        # إنشاء الرسالة
        chat_message = ChatMessage.objects.create(
            room=room,
            sender=request.user,
            message=message
        )

        # تحديث وقت آخر رسالة
        room.last_message_at = chat_message.timestamp
        room.save()

        return JsonResponse({
            'success': True,
            'message': {
                'id': chat_message.id,
                'message': chat_message.message,
                'sender': chat_message.sender.username,
                'timestamp': chat_message.timestamp.isoformat()
            }
        })
    except ChatRoom.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'الغرفة غير موجودة'})


@login_required
def get_unread_count(request):
    """عدد الرسائل غير المقروءة"""
    if request.user.account_type == 'trainer':
        count = ChatMessage.objects.filter(
            room__trainer=request.user,
            is_read=False
        ).exclude(sender=request.user).count()
    else:
        count = ChatMessage.objects.filter(
            room__trainee=request.user,
            is_read=False
        ).exclude(sender=request.user).count()

    return JsonResponse({'count': count})
