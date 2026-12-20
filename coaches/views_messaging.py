"""نظام المراسلة بين المدرب والمتدرب"""
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
from django.core.paginator import Paginator
from django.db.models import Q, Count
from django.utils import timezone
from django.core.files.storage import default_storage

from accounts.models import User
from .models import Message, MessageThread, MessageAttachment
from coaches.models import TraineeLink
from users.utils import create_notification


@login_required
def inbox_view(request):
    """عرض صندوق الوارد للرسائل"""
    if request.user.account_type != 'trainer':
        return redirect('coaches:dashboard')
    
    # الحصول على المتدربين المرتبطين بالمدرب
    trainee_links = TraineeLink.objects.filter(trainer=request.user, is_active=True)
    trainees = [link.trainee for link in trainee_links]
    
    # الحصول على الرسائل المستلمة
    received_messages = Message.objects.filter(
        receiver=request.user,
        is_deleted_by_receiver=False
    ).select_related('sender').order_by('-created_at')
    
    # ترقيم الصفحات
    paginator = Paginator(received_messages, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # عدد الرسائل غير المقروءة
    unread_count = received_messages.filter(is_read=False).count()
    
    context = {
        'messages': page_obj,
        'unread_count': unread_count,
        'trainees': trainees,
    }
    return render(request, 'coaches/messaging/inbox.html', context)


@login_required
def sent_messages_view(request):
    """عرض الرسائل المرسلة"""
    if request.user.account_type != 'trainer':
        return redirect('coaches:dashboard')
    
    # الحصول على الرسائل المرسلة
    sent_messages = Message.objects.filter(
        sender=request.user,
        is_deleted_by_sender=False
    ).select_related('receiver').order_by('-created_at')
    
    # ترقيم الصفحات
    paginator = Paginator(sent_messages, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'messages': page_obj,
    }
    return render(request, 'coaches/messaging/sent.html', context)


@login_required
def compose_message_view(request):
    """صفحة كتابة رسالة جديدة"""
    if request.user.account_type != 'trainer':
        return redirect('coaches:dashboard')
    
    # الحصول على المتدربين المرتبطين بالمدرب
    trainee_links = TraineeLink.objects.filter(trainer=request.user, is_active=True)
    trainees = [link.trainee for link in trainee_links]
    
    if request.method == 'POST':
        receiver_id = request.POST.get('receiver')
        subject = request.POST.get('subject')
        content = request.POST.get('content')
        
        if receiver_id and subject and content:
            receiver = get_object_or_404(User, id=receiver_id)
            
            # إنشاء الرسالة
            message = Message.objects.create(
                sender=request.user,
                receiver=receiver,
                subject=subject,
                content=content
            )
            
            # معالجة المرفقات
            if request.FILES.get('attachment'):
                attachment_file = request.FILES['attachment']
                message.attachment = attachment_file
                message.save()
            
            create_notification(
                receiver,
                'رسالة جديدة من المدرب',
                f'وصلتك رسالة جديدة بعنوان: {subject}',
                'trainer_message',
                dedupe_minutes=None,
            )
            
            messages.success(request, 'تم إرسال الرسالة بنجاح')
            return redirect('coaches:sent_messages')
        else:
            messages.error(request, 'يرجى ملء جميع الحقول المطلوبة')
    
    context = {
        'trainees': trainees,
    }
    return render(request, 'coaches/messaging/compose.html', context)


@login_required
def message_detail_view(request, message_id):
    """عرض تفاصيل الرسالة"""
    if request.user.account_type != 'trainer':
        return redirect('coaches:dashboard')
    
    message = get_object_or_404(
        Message,
        Q(id=message_id) & (Q(sender=request.user) | Q(receiver=request.user))
    )
    
    # التحقق من أن الرسالة ليست محذوفة
    if (message.sender == request.user and message.is_deleted_by_sender) or \
       (message.receiver == request.user and message.is_deleted_by_receiver):
        messages.error(request, 'الرسالة غير موجودة')
        return redirect('coaches:inbox')
    
    # تعليم الرسالة كمقروءة إذا كان المستقبل هو المستخدم الحالي
    if message.receiver == request.user and not message.is_read:
        message.mark_as_read()
    
    context = {
        'message': message,
        'is_sent': message.sender == request.user,
    }
    return render(request, 'coaches/messaging/message_detail.html', context)


@login_required
@require_POST
def delete_message_view(request, message_id):
    """حذف رسالة"""
    if request.user.account_type != 'trainer':
        return JsonResponse({'success': False, 'message': 'غير مصرح'})
    
    message = get_object_or_404(
        Message,
        Q(id=message_id) & (Q(sender=request.user) | Q(receiver=request.user))
    )
    
    try:
        if message.sender == request.user:
            message.is_deleted_by_sender = True
        elif message.receiver == request.user:
            message.is_deleted_by_receiver = True
        
        message.save()
        
        # حذف الرسالة نهائياً إذا كان محذوفة من الطرفين
        if message.is_deleted_by_sender and message.is_deleted_by_receiver:
            message.delete()
        
        return JsonResponse({'success': True, 'message': 'تم حذف الرسالة'})
    
    except Exception as e:
        return JsonResponse({'success': False, 'message': f'حدث خطأ: {str(e)}'})


@login_required
def threads_view(request):
    """عرض المحادثات"""
    if request.user.account_type != 'trainer':
        return redirect('coaches:dashboard')
    
    # الحصول على المحادثات التي يشارك فيها المستخدم
    threads = MessageThread.objects.filter(
        participants=request.user,
        is_active=True
    ).prefetch_related('participants', 'last_message').order_by('-updated_at')
    
    context = {
        'threads': threads,
    }
    return render(request, 'coaches/messaging/threads.html', context)


@login_required
def thread_detail_view(request, thread_id):
    """عرض تفاصيل المحادثة"""
    if request.user.account_type != 'trainer':
        return redirect('coaches:dashboard')
    
    thread = get_object_or_404(
        MessageThread,
        id=thread_id,
        participants=request.user,
        is_active=True
    )
    
    # الحصول على رسائل المحادثة
    messages = Message.objects.filter(
        thread=thread
    ).filter(
        Q(sender=request.user, is_deleted_by_sender=False) |
        Q(receiver=request.user, is_deleted_by_receiver=False)
    ).order_by('created_at')
    
    # تعليم الرسائل كمقروءة
    messages.filter(receiver=request.user, is_read=False).update(
        is_read=True,
        read_at=timezone.now()
    )
    
    context = {
        'thread': thread,
        'messages': messages,
        'other_participant': thread.get_other_participant(request.user),
    }
    return render(request, 'coaches/messaging/thread_detail.html', context)


@login_required
@require_POST
def send_thread_message_view(request, thread_id):
    """إرسال رسالة في محادثة"""
    if request.user.account_type != 'trainer':
        return JsonResponse({'success': False, 'message': 'غير مصرح'})
    
    thread = get_object_or_404(
        MessageThread,
        id=thread_id,
        participants=request.user,
        is_active=True
    )
    
    content = request.POST.get('content')
    if not content:
        return JsonResponse({'success': False, 'message': 'محتوى الرسالة مطلوب'})
    
    try:
        # الحصول على المشارك الآخر
        other_participant = thread.get_other_participant(request.user)
        
        # إنشاء رسالة جديدة
        message = Message.objects.create(
            sender=request.user,
            receiver=other_participant,
            subject=thread.subject,
            content=content
        )
        
        # تحديث آخر رسالة في المحادثة
        thread.update_last_message(message)
        
        create_notification(
            other_participant,
            'رسالة جديدة في محادثة',
            f'ردّ عليك {request.user.username} في: {thread.subject}',
            'trainer_message',
            dedupe_minutes=None,
        )
        
        return JsonResponse({
            'success': True,
            'message': 'تم إرسال الرسالة',
            'message_id': message.id,
            'created_at': message.created_at.strftime('%Y-%m-%d %H:%M:%S')
        })
    
    except Exception as e:
        return JsonResponse({'success': False, 'message': f'حدث خطأ: {str(e)}'})


@login_required
def get_unread_count_view(request):
    """الحصول على عدد الرسائل غير المقروءة"""
    if request.user.account_type != 'trainer':
        return JsonResponse({'count': 0})
    
    unread_count = Message.objects.filter(
        receiver=request.user,
        is_read=False,
        is_deleted_by_receiver=False
    ).count()
    
    return JsonResponse({'count': unread_count})


@login_required
def search_messages_view(request):
    """البحث في الرسائل"""
    if request.user.account_type != 'trainer':
        return redirect('coaches:dashboard')
    
    query = request.GET.get('q', '')
    message_type = request.GET.get('type', 'all')  # all, sent, received
    
    messages = Message.objects.none()
    
    if query:
        if message_type in ['all', 'received']:
            received = Message.objects.filter(
                receiver=request.user,
                is_deleted_by_receiver=False,
                subject__icontains=query
            ).select_related('sender')
            messages = messages | received
        
        if message_type in ['all', 'sent']:
            sent = Message.objects.filter(
                sender=request.user,
                is_deleted_by_sender=False,
                subject__icontains=query
            ).select_related('receiver')
            messages = messages | sent
    
    # ترقيم الصفحات
    paginator = Paginator(messages.order_by('-created_at'), 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'messages': page_obj,
        'query': query,
        'message_type': message_type,
    }
    return render(request, 'coaches/messaging/search_results.html', context)
