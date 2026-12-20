from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.utils import timezone
from .models import Announcement
from accounts.models import User
from dalal_project.inputs import clean_choice, clean_datetime, first_error


@login_required
def announcements_list(request):
    """قائمة إعلانات ونشاطات المدرب"""
    if request.user.account_type != 'trainer':
        return redirect('coaches:dashboard')
    
    announcements = Announcement.objects.filter(trainer=request.user)
    active_announcements = announcements.filter(is_active=True)
    inactive_announcements = announcements.filter(is_active=False)
    
    context = {
        'announcements': announcements,
        'active_count': active_announcements.count(),
        'inactive_count': inactive_announcements.count(),
        'total_count': announcements.count(),
    }
    return render(request, 'coaches/announcements/list.html', context)


@login_required
def announcement_detail(request, announcement_id):
    """عرض تفاصيل إعلان معين"""
    if request.user.account_type != 'trainer':
        return redirect('coaches:dashboard')
    
    announcement = get_object_or_404(Announcement, id=announcement_id, trainer=request.user)
    
    context = {
        'announcement': announcement,
    }
    return render(request, 'coaches/announcements/detail.html', context)


@login_required
def add_announcement(request):
    """إضافة إعلان جديد"""
    if request.user.account_type != 'trainer':
        return redirect('coaches:dashboard')
    
    if request.method == 'POST':
        title = request.POST.get('title')
        content = request.POST.get('content')
        announcement_type = request.POST.get('announcement_type', 'announcement')
        start_date = request.POST.get('start_date')
        end_date = request.POST.get('end_date')
        image = request.FILES.get('image')
        
        chosen_type, type_error = clean_choice(
            announcement_type or 'announcement', Announcement.ANNOUNCEMENT_TYPE_CHOICES, 'نوع الإعلان')
        start, start_error = clean_datetime(start_date, 'تاريخ البدء', allow_empty=True)
        end, end_error = clean_datetime(end_date, 'تاريخ الانتهاء', allow_empty=True)
        error = first_error(
            'يرجى ملء العنوان والمحتوى' if not (title and content) else None,
            type_error, start_error, end_error)

        if error:
            messages.error(request, error)
        else:
            announcement = Announcement.objects.create(
                trainer=request.user,
                title=title,
                content=content,
                announcement_type=chosen_type,
                image=image,
                start_date=start,
                end_date=end,
            )
            messages.success(request, 'تم إضافة الإعلان بنجاح')
            return redirect('coaches:announcements_list')
    
    context = {
        'types': Announcement.ANNOUNCEMENT_TYPE_CHOICES,
    }
    return render(request, 'coaches/announcements/add.html', context)


@login_required
def edit_announcement(request, announcement_id):
    """تعديل إعلان"""
    if request.user.account_type != 'trainer':
        return redirect('coaches:dashboard')
    
    announcement = get_object_or_404(Announcement, id=announcement_id, trainer=request.user)
    
    if request.method == 'POST':
        title = request.POST.get('title')
        content = request.POST.get('content')
        announcement_type = request.POST.get('announcement_type')
        start_date = request.POST.get('start_date')
        end_date = request.POST.get('end_date')
        is_active = request.POST.get('is_active') == 'on'
        image = request.FILES.get('image')
        
        chosen_type, type_error = clean_choice(
            announcement_type, Announcement.ANNOUNCEMENT_TYPE_CHOICES, 'نوع الإعلان')
        start, start_error = clean_datetime(start_date, 'تاريخ البدء', allow_empty=True)
        end, end_error = clean_datetime(end_date, 'تاريخ الانتهاء', allow_empty=True)
        error = first_error(
            'يرجى ملء العنوان والمحتوى' if not (title and content) else None,
            type_error, start_error, end_error)

        if error:
            messages.error(request, error)
        else:
            announcement.title = title
            announcement.content = content
            announcement.announcement_type = chosen_type
            announcement.is_active = is_active

            if start is not None:
                announcement.start_date = start
            if end is not None:
                announcement.end_date = end
            if image:
                announcement.image = image

            announcement.save()
            messages.success(request, 'تم تحديث الإعلان بنجاح')
            return redirect('coaches:announcements_list')
    
    context = {
        'announcement': announcement,
        'types': Announcement.ANNOUNCEMENT_TYPE_CHOICES,
    }
    return render(request, 'coaches/announcements/edit.html', context)


@login_required
def delete_announcement(request, announcement_id):
    """حذف إعلان"""
    if request.user.account_type != 'trainer':
        return redirect('coaches:dashboard')
    
    announcement = get_object_or_404(Announcement, id=announcement_id, trainer=request.user)
    
    if request.method == 'POST':
        announcement.delete()
        messages.success(request, 'تم حذف الإعلان بنجاح')
        return redirect('coaches:announcements_list')
    
    context = {
        'announcement': announcement,
    }
    return render(request, 'coaches/announcements/delete.html', context)


@login_required
@require_POST
def toggle_announcement_status(request, announcement_id):
    """تفعيل/تعطيل إعلان"""
    if request.user.account_type != 'trainer':
        return redirect('coaches:dashboard')
    
    announcement = get_object_or_404(Announcement, id=announcement_id, trainer=request.user)
    announcement.is_active = not announcement.is_active
    announcement.save()
    
    status = 'مفعل' if announcement.is_active else 'معطل'
    messages.success(request, f'تم تغيير حالة الإعلان إلى {status}')
    return redirect('coaches:announcements_list')


@login_required
def preview_announcement_modal(request, announcement_id):
    """عرض معاينة الإعلان في نافذة منبثقة"""
    if request.user.account_type != 'trainer':
        return redirect('coaches:dashboard')
    
    announcement = get_object_or_404(Announcement, id=announcement_id, trainer=request.user)
    
    context = {
        'announcement': announcement,
    }
    return render(request, 'coaches/announcements/preview_modal.html', context)
