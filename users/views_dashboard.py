"""
IRAQ GYM - Dashboard Views
Views for trainee dashboard with charts and analytics
"""
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.utils import timezone
from datetime import timedelta
from .models import (
    Attendance, 
    Progress, 
    Subscription, 
    TraineeProfile,
    Notification
)
import json


@login_required
def trainee_dashboard(request):
    """لوحة تحكم المتدرب مع الرسوم البيانية والإحصائيات"""
    user = request.user
    
    # Get trainee profile
    try:
        profile = user.trainee_profile
    except TraineeProfile.DoesNotExist:
        profile = None
    
    # Attendance statistics
    attendance_count = Attendance.objects.filter(
        trainee=user,
        status='present'
    ).count()
    
    # Days remaining in subscription
    current_subscription = Subscription.objects.filter(
        trainee=user,
        is_active=True
    ).first()
    
    days_remaining = 0
    if current_subscription and current_subscription.end_date:
        days_remaining = current_subscription.get_days_remaining()
    
    # Current progress data
    current_weight = None
    body_fat = None
    muscle_mass = None
    
    latest_progress = Progress.objects.filter(trainee=user).order_by('-date').first()
    if latest_progress:
        current_weight = latest_progress.weight
        body_fat = latest_progress.body_fat
        muscle_mass = latest_progress.muscle_mass
    
    # Progress history for charts (last 30 days)
    thirty_days_ago = timezone.now().date() - timedelta(days=30)
    progress_records = Progress.objects.filter(
        trainee=user,
        date__gte=thirty_days_ago
    ).order_by('date')
    
    progress_dates = [p.date.strftime('%Y-%m-%d') for p in progress_records]
    progress_weights = [float(p.weight) if p.weight else 0 for p in progress_records]
    progress_body_fat = [float(p.body_fat) if p.body_fat else 0 for p in progress_records]
    progress_muscle_mass = [float(p.muscle_mass) if p.muscle_mass else 0 for p in progress_records]
    
    # Attendance history for charts (last 30 days)
    attendance_records = Attendance.objects.filter(
        trainee=user,
        date__gte=thirty_days_ago,
        status='present'
    ).order_by('date')
    
    attendance_dates = list(set([a.date.strftime('%Y-%m-%d') for a in attendance_records]))
    attendance_dates.sort()
    attendance_count_by_date = [
        attendance_records.filter(date=date).count()
        for date in attendance_dates
    ]
    
    # Performance metrics (placeholder - calculate based on actual data)
    performance_current = [70, 65, 80, 75, 70, 85]  # Current performance
    performance_target = [85, 80, 90, 85, 80, 95]  # Target performance
    
    # Recent activities
    recent_activities = []
    
    # Add attendance activities
    recent_attendance = Attendance.objects.filter(
        trainee=user
    ).order_by('-date', '-time')[:3]
    
    for attendance in recent_attendance:
        recent_activities.append({
            'icon': 'fa-calendar-check',
            'title': 'تم تسجيل الحضور',
            'description': f'الحالة: {attendance.get_status_display()}',
            'date': attendance.date.strftime('%Y-%m-%d')
        })
    
    # Add progress activities
    recent_progress = Progress.objects.filter(
        trainee=user
    ).order_by('-date')[:3]
    
    for progress in recent_progress:
        recent_activities.append({
            'icon': 'fa-chart-line',
            'title': 'تم تحديث التقدم',
            'description': f'الوزن: {progress.weight} كجم' if progress.weight else 'تم تحديث البيانات',
            'date': progress.date.strftime('%Y-%m-%d')
        })
    
    # Sort activities by date
    recent_activities.sort(key=lambda x: x['date'], reverse=True)
    recent_activities = recent_activities[:5]
    
    # Unread notifications count
    unread_notifications = Notification.objects.filter(
        trainee=user,
        is_read=False
    ).count()
    
    context = {
        'user': user,
        'profile': profile,
        'attendance_count': attendance_count,
        'days_remaining': days_remaining,
        'current_weight': current_weight,
        'body_fat': body_fat,
        'muscle_mass': muscle_mass,
        'progress_dates': json.dumps(progress_dates),
        'progress_weights': json.dumps(progress_weights),
        'progress_body_fat': json.dumps(progress_body_fat),
        'progress_muscle_mass': json.dumps(progress_muscle_mass),
        'attendance_dates': json.dumps(attendance_dates),
        'attendance_count': json.dumps(attendance_count_by_date),
        'performance_current': json.dumps(performance_current),
        'performance_target': json.dumps(performance_target),
        'recent_activities': recent_activities,
        'unread_notifications': unread_notifications,
    }
    
    return render(request, 'accounts/trainee_dashboard.html', context)
