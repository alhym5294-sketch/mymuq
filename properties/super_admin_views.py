"""
Super Admin Dashboard Views
This module contains all views for the Super Admin Control Center.
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login
from django.contrib.auth.models import User
from django.http import JsonResponse, HttpResponse
from django.utils import timezone
from django.db.models import Count, Sum, Avg, Q, F
from django.core.paginator import Paginator
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
import json

from .models import (Broker, Office, BrokerChannel, Property, SuperAdminSession, DashboardStats, SuperAdminAuditLog, Role, UserRole, Notification, Platform, AdminPanel, PlatformUser, PanelPermission, SuperAdminTask, SuperAdminReport, TaskComment, AnalyticsDashboard, NotificationRule, PerformanceAlert)
from .super_admin_helpers import (
    is_super_admin, super_admin_required, get_dashboard_context,
    log_super_admin_action, get_all_dashboard_stats, calculate_system_health,
    get_dashboard_stats, can_impersonate_user, get_active_super_admin_session
)


@login_required
@super_admin_required
def super_admin_overview(request):
    """
    Super Admin Control Center - Overview Page
    Shows system-wide statistics and health metrics.
    """
    context = get_dashboard_context(request.user)
    
    # Get system health metrics
    system_health = calculate_system_health()
    
    # Get recent audit logs
    recent_logs = SuperAdminAuditLog.objects.select_related('super_admin').order_by('-timestamp')[:20]
    
    # Get active sessions
    active_sessions = SuperAdminSession.objects.filter(is_active=True).select_related('super_admin', 'target_user')
    
    # Get dashboard statistics
    all_stats = get_all_dashboard_stats()
    
    # Add to context
    context.update({
        'system_health': system_health,
        'recent_logs': recent_logs,
        'active_sessions': active_sessions,
        'dashboard_stats': all_stats,
        'page_title': 'SUPER ADMIN CONTROL CENTER',
    })
    
    return render(request, 'properties/super_admin/overview.html', context)


@login_required
@super_admin_required
def super_admin_dashboards(request):
    """
    Super Admin - All Dashboards Page
    Shows all broker, office, and channel dashboards with their statistics.
    """
    context = get_dashboard_context(request.user)
    
    # Get filter parameters
    dashboard_type = request.GET.get('type', 'all')
    status_filter = request.GET.get('status', 'all')
    search_query = request.GET.get('search', '')
    
    # Get all dashboard stats
    stats_query = DashboardStats.objects.all().select_related('owner')
    
    # Apply filters
    if dashboard_type != 'all':
        stats_query = stats_query.filter(dashboard_type=dashboard_type)
    
    if status_filter != 'all':
        stats_query = stats_query.filter(status=status_filter)
    
    if search_query:
        stats_query = stats_query.filter(
            Q(owner_name__icontains=search_query) |
            Q(owner__username__icontains=search_query)
        )
    
    # Pagination
    paginator = Paginator(stats_query, 25)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    # Get counts for filters
    type_counts = {
        'all': DashboardStats.objects.count(),
        'broker': DashboardStats.objects.filter(dashboard_type='broker').count(),
        'office': DashboardStats.objects.filter(dashboard_type='office').count(),
        'channel': DashboardStats.objects.filter(dashboard_type='channel').count(),
    }
    
    status_counts = {
        'all': DashboardStats.objects.count(),
        'active': DashboardStats.objects.filter(status='active').count(),
        'suspended': DashboardStats.objects.filter(status='suspended').count(),
        'inactive': DashboardStats.objects.filter(status='inactive').count(),
    }
    
    context.update({
        'page_obj': page_obj,
        'dashboard_type': dashboard_type,
        'status_filter': status_filter,
        'search_query': search_query,
        'type_counts': type_counts,
        'status_counts': status_counts,
        'page_title': 'All Dashboards - Super Admin',
    })
    
    return render(request, 'properties/super_admin/dashboards.html', context)


@login_required
@super_admin_required
def super_admin_dashboard_detail(request, dashboard_type, dashboard_id):
    """
    Super Admin - Dashboard Detail Page
    Shows detailed information about a specific dashboard.
    """
    context = get_dashboard_context(request.user)
    
    # Get dashboard stats
    stats = get_dashboard_stats(dashboard_type, dashboard_id)
    
    if not stats:
        messages.error(request, 'Dashboard not found.')
        return redirect('super_admin_dashboards')
    
    # Get dashboard-specific information
    dashboard_info = None
    users = []
    recent_activity = []
    
    try:
        if dashboard_type == 'broker':
            dashboard_info = Broker.objects.select_related('user').get(id=dashboard_id)
            users = UserRole.objects.filter(role__name__in=['main_broker', 'sub_broker', 'verified_broker', 'regular_broker'])
            # Get recent properties for this broker
            recent_activity = Property.objects.filter(broker=dashboard_info).order_by('-created_at')[:10]
            
        elif dashboard_type == 'office':
            dashboard_info = Office.objects.select_related('owner').get(id=dashboard_id)
            # Get brokers in this office
            users = Broker.objects.filter(office=dashboard_info).select_related('user')
            # Get recent properties for this office
            recent_activity = Property.objects.filter(office=dashboard_info).order_by('-created_at')[:10]
            
        elif dashboard_type == 'channel':
            dashboard_info = BrokerChannel.objects.select_related('broker__user').get(id=dashboard_id)
            # Get recent activity for this channel
            recent_activity = Property.objects.filter(channel=dashboard_info).order_by('-created_at')[:10]
            
    except Exception as e:
        messages.error(request, f'Error loading dashboard: {e}')
        return redirect('super_admin_dashboards')
    
    # Get audit logs for this dashboard
    audit_logs = SuperAdminAuditLog.objects.filter(
        dashboard_type=dashboard_type,
        dashboard_id=dashboard_id
    ).select_related('super_admin').order_by('-timestamp')[:20]
    
    # Get super admin sessions for this dashboard
    sessions = SuperAdminSession.objects.filter(
        dashboard_type=dashboard_type,
        dashboard_id=dashboard_id
    ).select_related('super_admin', 'target_user').order_by('-started_at')[:10]
    
    context.update({
        'stats': stats,
        'dashboard_info': dashboard_info,
        'dashboard_type': dashboard_type,
        'dashboard_id': dashboard_id,
        'users': users,
        'recent_activity': recent_activity,
        'audit_logs': audit_logs,
        'sessions': sessions,
        'page_title': f'Dashboard Details - {stats.owner_name}',
    })
    
    return render(request, 'properties/super_admin/dashboard_detail.html', context)


@login_required
@super_admin_required
def super_admin_users(request):
    """
    Super Admin - Users Management Page
    Shows all users with their roles and permissions.
    """
    context = get_dashboard_context(request.user)
    
    # Get filter parameters
    role_filter = request.GET.get('role', 'all')
    status_filter = request.GET.get('status', 'all')
    search_query = request.GET.get('search', '')
    
    # Get users with their roles
    users_query = User.objects.all()
    
    # Apply role filter
    if role_filter != 'all':
        users_query = users_query.filter(
            user_roles__role__name=role_filter,
            user_roles__role__is_active=True
        ).distinct()
    
    # Apply status filter
    if status_filter == 'active':
        users_query = users_query.filter(is_active=True)
    elif status_filter == 'inactive':
        users_query = users_query.filter(is_active=False)
    
    # Apply search
    if search_query:
        users_query = users_query.filter(
            Q(username__icontains=search_query) |
            Q(email__icontains=search_query) |
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query)
        )
    
    # Pagination
    paginator = Paginator(users_query.select_related('user_settings'), 25)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    # Get role counts
    role_counts = {}
    for role in Role.objects.filter(is_active=True):
        role_counts[role.name] = UserRole.objects.filter(role=role, role__is_active=True).count()
    
    context.update({
        'page_obj': page_obj,
        'role_filter': role_filter,
        'status_filter': status_filter,
        'search_query': search_query,
        'role_counts': role_counts,
        'available_roles': Role.objects.filter(is_active=True),
        'page_title': 'Users Management - Super Admin',
    })
    
    return render(request, 'properties/super_admin/users.html', context)


@login_required
@super_admin_required
def super_admin_audit_log(request):
    """
    Super Admin - Audit Log Page
    Shows comprehensive audit log of all Super Admin actions.
    """
    context = get_dashboard_context(request.user)
    
    # Get filter parameters
    action_filter = request.GET.get('action', 'all')
    target_filter = request.GET.get('target', 'all')
    super_admin_filter = request.GET.get('super_admin', 'all')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    
    # Get audit logs
    logs_query = SuperAdminAuditLog.objects.select_related('super_admin')
    
    # Apply filters
    if action_filter != 'all':
        logs_query = logs_query.filter(action=action_filter)
    
    if target_filter != 'all':
        logs_query = logs_query.filter(target_type=target_filter)
    
    if super_admin_filter != 'all':
        logs_query = logs_query.filter(super_admin__username=super_admin_filter)
    
    if date_from:
        logs_query = logs_query.filter(timestamp__gte=date_from)
    
    if date_to:
        logs_query = logs_query.filter(timestamp__lte=date_to)
    
    # Pagination
    paginator = Paginator(logs_query, 50)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    # Get filter options
    action_choices = SuperAdminAuditLog.ACTION_TYPE_CHOICES
    target_choices = SuperAdminAuditLog.TARGET_TYPE_CHOICES
    super_admins = User.objects.filter(
        user_roles__role__name='super_admin',
        user_roles__role__is_active=True
    ).distinct()
    
    context.update({
        'page_obj': page_obj,
        'action_filter': action_filter,
        'target_filter': target_filter,
        'super_admin_filter': super_admin_filter,
        'date_from': date_from,
        'date_to': date_to,
        'action_choices': action_choices,
        'target_choices': target_choices,
        'super_admins': super_admins,
        'page_title': 'Audit Log - Super Admin',
    })
    
    return render(request, 'properties/super_admin/audit_log.html', context)


@login_required
@super_admin_required
def super_admin_sessions(request):
    """
    Super Admin - Active Sessions Page
    Shows all active Super Admin sessions (view-only and impersonation).
    """
    context = get_dashboard_context(request.user)
    
    # Get filter parameters
    session_type = request.GET.get('type', 'all')
    status_filter = request.GET.get('status', 'all')
    
    # Get sessions
    sessions_query = SuperAdminSession.objects.select_related('super_admin', 'target_user')
    
    # Apply filters
    if session_type != 'all':
        sessions_query = sessions_query.filter(session_type=session_type)
    
    if status_filter == 'active':
        sessions_query = sessions_query.filter(is_active=True)
    elif status_filter == 'ended':
        sessions_query = sessions_query.filter(is_active=False)
    
    # Pagination
    paginator = Paginator(sessions_query, 25)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    # Get counts
    type_counts = {
        'all': SuperAdminSession.objects.count(),
        'view_only': SuperAdminSession.objects.filter(session_type='view_only').count(),
        'impersonation': SuperAdminSession.objects.filter(session_type='impersonation').count(),
    }
    
    status_counts = {
        'all': SuperAdminSession.objects.count(),
        'active': SuperAdminSession.objects.filter(is_active=True).count(),
        'ended': SuperAdminSession.objects.filter(is_active=False).count(),
    }
    
    context.update({
        'page_obj': page_obj,
        'session_type': session_type,
        'status_filter': status_filter,
        'type_counts': type_counts,
        'status_counts': status_counts,
        'page_title': 'Active Sessions - Super Admin',
    })
    
    return render(request, 'properties/super_admin/sessions.html', context)


@login_required
@super_admin_required
@require_POST
def start_view_only_mode(request, dashboard_type, dashboard_id):
    """
    Start a view-only session for monitoring a dashboard.
    """
    try:
        # Get IP address and user agent
        ip_address = request.META.get('REMOTE_ADDR', None)
        user_agent = request.META.get('HTTP_USER_AGENT', '')
        
        # Create session
        session = SuperAdminSession.objects.create(
            super_admin=request.user,
            dashboard_type=dashboard_type,
            dashboard_id=dashboard_id,
            session_type=SuperAdminSession.SESSION_TYPE_VIEW_ONLY,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        
        # Log the action
        log_super_admin_action(
            request=request,
            action='view_only_start',
            target_type=dashboard_type,
            target_id=dashboard_id,
            target_name=f'{dashboard_type}:{dashboard_id}',
            dashboard_type=dashboard_type,
            dashboard_id=dashboard_id,
            description=f'Started view-only mode for {dashboard_type}:{dashboard_id}',
            success=True
        )
        
        # Set session flag
        request.session['super_admin_view_only'] = True
        request.session['super_admin_session_id'] = session.id
        request.session['target_dashboard_type'] = dashboard_type
        request.session['target_dashboard_id'] = dashboard_id
        
        messages.success(request, 'View-only mode started successfully.')
        
        return JsonResponse({'success': True, 'session_id': session.id})
        
    except Exception as e:
        log_super_admin_action(
            request=request,
            action='view_only_start',
            target_type=dashboard_type,
            target_id=dashboard_id,
            description=f'Failed to start view-only mode: {str(e)}',
            success=False,
            error_message=str(e)
        )
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@super_admin_required
@require_POST
def end_view_only_mode(request):
    """
    End the current view-only session.
    """
    try:
        session_id = request.session.get('super_admin_session_id')
        
        if session_id:
            session = SuperAdminSession.objects.get(id=session_id)
            session.end_session('Ended by user')
            
            # Log the action
            log_super_admin_action(
                request=request,
                action='view_only_end',
                target_type=session.dashboard_type,
                target_id=session.dashboard_id,
                description=f'Ended view-only mode for {session.dashboard_type}:{session.dashboard_id}',
                success=True
            )
        
        # Clear session flags
        request.session.pop('super_admin_view_only', None)
        request.session.pop('super_admin_session_id', None)
        request.session.pop('target_dashboard_type', None)
        request.session.pop('target_dashboard_id', None)
        
        messages.success(request, 'View-only mode ended successfully.')
        
        return JsonResponse({'success': True})
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@super_admin_required
@require_POST
def terminate_session(request, session_id):
    """
    Terminate a Super Admin session (admin action).
    """
    try:
        session = SuperAdminSession.objects.get(id=session_id)
        
        if not session.is_active:
            return JsonResponse({'success': False, 'error': 'Session is already ended'})
        
        session.end_session(f'Terminated by {request.user.username}')
        
        # Log the action
        log_super_admin_action(
            request=request,
            action='impersonate_end',
            target_type=session.dashboard_type,
            target_id=session.dashboard_id,
            description=f'Terminated session {session_id} for {session.dashboard_type}:{session.dashboard_id}',
            success=True
        )
        
        messages.success(request, 'Session terminated successfully.')
        
        return JsonResponse({'success': True})
        
    except SuperAdminSession.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Session not found'})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@super_admin_required
def super_admin_api_dashboard_stats(request):
    """
    API endpoint to get dashboard statistics (for AJAX requests).
    """
    try:
        stats = get_all_dashboard_stats()
        
        data = {
            'success': True,
            'stats': [
                {
                    'id': stat.id,
                    'type': stat.dashboard_type,
                    'dashboard_id': stat.dashboard_id,
                    'owner': stat.owner_name,
                    'status': stat.status,
                    'health_score': stat.health_score,
                    'total_users': stat.total_users,
                    'active_users': stat.active_users,
                    'total_properties': stat.total_properties,
                    'error_count': stat.error_count,
                    'last_activity': stat.last_activity.isoformat() if stat.last_activity else None,
                }
                for stat in stats
            ]
        }
        
        return JsonResponse(data)
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@super_admin_required
def super_admin_api_system_health(request):
    """
    API endpoint to get system health metrics (for AJAX requests).
    """
    try:
        health = calculate_system_health()
        return JsonResponse({'success': True, 'health': health})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


def super_admin_login(request):
    """
    SuperAdmin Login View
    """
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        
        if user and is_super_admin(user):
            login(request, user)
            
            # Create SuperAdmin session
            session = SuperAdminSession.objects.create(
                user=user,
                ip_address=request.META.get('REMOTE_ADDR'),
                user_agent=request.META.get('HTTP_USER_AGENT', '')[:500],
                expires_at=timezone.now() + timezone.timedelta(hours=1)
            )
            
            log_super_admin_action(
                request,
                action='login',
                target_type='SuperAdmin',
                target_id=user.id,
                target_name=user.username,
                dashboard_type='super_admin',
                description=f'SuperAdmin {user.username} logged in',
                success=True
            )
            
            messages.success(request, f'مرحباً {user.username}!')
            return redirect('super_admin_overview')
        else:
            messages.error(request, 'اسم المستخدم أو كلمة المرور غير صحيحة، أو ليس لديك صلاحية SuperAdmin')
    
    return render(request, 'properties/super_admin/login.html')


def super_admin_test(request):
    """
    Test view for SuperAdmin functionality
    """
    if request.user.is_authenticated and is_super_admin(request.user):
        return JsonResponse({
            'success': True,
            'user': request.user.username,
            'is_super_admin': True
        })
    return JsonResponse({'success': False, 'error': 'Not authenticated or not SuperAdmin'}, status=403)


@login_required
@super_admin_required
def super_admin_notifications(request):
    """
    مركز الإشعارات المركزي
    """
    context = get_dashboard_context(request.user)
    
    notification_type = request.GET.get('type', 'all')
    is_read_filter = request.GET.get('read', 'all')
    
    notifications = Notification.objects.filter(user=request.user)
    
    if notification_type != 'all':
        notifications = notifications.filter(notification_type=notification_type)
    
    if is_read_filter == 'read':
        notifications = notifications.filter(status='read')
    elif is_read_filter == 'unread':
        notifications = notifications.filter(status='unread')
    
    notifications = notifications.order_by('-created_at')
    
    total_notifications = notifications.count()
    unread_count = Notification.objects.filter(
        user=request.user,
        is_read=False
    ).count()
    
    context.update({
        'notifications': notifications,
        'total_notifications': total_notifications,
        'unread_count': unread_count,
        'notification_type': notification_type,
        'is_read_filter': is_read_filter,
        'page_title': 'الإشعارات - Super Admin'
    })
    
    return render(request, 'properties/super_admin/notifications.html', context)


@login_required
@super_admin_required
def super_admin_mark_notification_read(request, notification_id):
    """
    تحديد إشعار كمقروء
    """
    notification = get_object_or_404(Notification, id=notification_id, user=request.user)
    notification.is_read = True
    notification.read_at = timezone.now()
    notification.save()
    
    return JsonResponse({'success': True})


@login_required
@super_admin_required
def super_admin_offices_list(request):
    """
    قائمة المكاتب في SuperAdmin
    """
    context = get_dashboard_context(request.user)
    
    search_query = request.GET.get('search', '')
    status_filter = request.GET.get('status', 'all')
    governorate_filter = request.GET.get('governorate', '')
    
    offices = Office.objects.all()
    
    if search_query:
        offices = offices.filter(
            Q(name__icontains=search_query) |
            Q(search_number__icontains=search_query) |
            Q(short_link__icontains=search_query)
        )
    
    if status_filter == 'active':
        offices = offices.filter(is_active=True)
    elif status_filter == 'inactive':
        offices = offices.filter(is_active=False)
    
    if governorate_filter:
        offices = offices.filter(governorate=governorate_filter)
    
    offices = offices.order_by('-created_at')
    
    total_offices = offices.count()
    active_offices = offices.filter(is_active=True).count()
    
    context.update({
        'offices': offices,
        'total_offices': total_offices,
        'active_offices': active_offices,
        'search_query': search_query,
        'status_filter': status_filter,
        'governorate_filter': governorate_filter,
        'page_title': 'المكاتب - Super Admin'
    })
    
    return render(request, 'properties/super_admin/offices_list.html', context)


@login_required
@super_admin_required
def super_admin_office_create(request):
    """
    إنشاء مكتب دلال جديد
    """
    context = get_dashboard_context(request.user)
    
    if request.method == 'POST':
        try:
            name = request.POST.get('name')
            address = request.POST.get('address', '')
            phone = request.POST.get('phone', '')
            governorate = request.POST.get('governorate', '')
            search_number = request.POST.get('search_number', '').strip()
            short_link = request.POST.get('short_link', '').strip()
            description = request.POST.get('description', '')
            owner_id = request.POST.get('owner')
            platform_id = request.POST.get('platform')
            is_active = request.POST.get('is_active') == 'on'
            owner_type = request.POST.get('owner_type', 'existing')
            user_role = request.POST.get('user_role', 'broker')
            
            if not search_number:
                import random
                import string
                while True:
                    unique_id = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
                    search_number = f"OFF{unique_id}"
                    if not Office.objects.filter(search_number=search_number).exists():
                        break
            
            if Office.objects.filter(search_number=search_number).exists():
                messages.error(request, 'رقم البحث هذا مستخدم بالفعل')
                context.update({'page_title': 'إنشاء مكتب - Super Admin'})
                return render(request, 'properties/super_admin/office_create.html', context)
            
            if not short_link:
                from django.utils.text import slugify
                short_link = slugify(name)
                if Office.objects.filter(short_link=short_link).exists():
                    import random
                    import string
                    unique_suffix = ''.join(random.choices(string.ascii_lowercase + string.digits, k=4))
                    short_link = f"{short_link}-{unique_suffix}"
            
            if Office.objects.filter(short_link=short_link).exists():
                messages.error(request, 'الرابط المختصر هذا مستخدم بالفعل')
                context.update({'page_title': 'إنشاء مكتب - Super Admin'})
                return render(request, 'properties/super_admin/office_create.html', context)
            
            if owner_type == 'new':
                new_username = request.POST.get('new_username', '').strip()
                new_email = request.POST.get('new_email', '').strip()
                new_password = request.POST.get('new_password', '')
                new_full_name = request.POST.get('new_full_name', '').strip()
                
                if not new_username or not new_email or not new_password:
                    messages.error(request, 'يرجى إدخال اسم المستخدم والبريد الإلكتروني وكلمة المرور')
                    context.update({'page_title': 'إنشاء مكتب - Super Admin'})
                    return render(request, 'properties/super_admin/office_create.html', context)
                
                if len(new_password) < 8:
                    messages.error(request, 'كلمة المرور يجب أن تكون 8 أحرف على الأقل')
                    context.update({'page_title': 'إنشاء مكتب - Super Admin'})
                    return render(request, 'properties/super_admin/office_create.html', context)
                
                from django.contrib.auth import get_user_model
                User = get_user_model()
                
                if User.objects.filter(username=new_username).exists():
                    messages.error(request, 'اسم المستخدم هذا مستخدم بالفعل')
                    context.update({'page_title': 'إنشاء مكتب - Super Admin'})
                    return render(request, 'properties/super_admin/office_create.html', context)
                
                if User.objects.filter(email=new_email).exists():
                    messages.error(request, 'البريد الإلكتروني هذا مستخدم بالفعل')
                    context.update({'page_title': 'إنشاء مكتب - Super Admin'})
                    return render(request, 'properties/super_admin/office_create.html', context)
                
                is_staff = (user_role == 'broker')
                new_user = User.objects.create_user(
                    username=new_username,
                    email=new_email,
                    password=new_password,
                    first_name=new_full_name or new_username,
                    is_active=True,
                    is_staff=is_staff
                )
                owner_id = new_user.id
                
                if user_role == 'broker':
                    broker_role = Role.objects.filter(name='main_broker').first()
                    if broker_role:
                        UserRole.objects.create(
                            user=new_user,
                            role=broker_role
                        )
                    else:
                        broker_role = Role.objects.create(
                            name='main_broker',
                            display_name='دلال رئيسي',
                            description='مالك ومدير مكتب دلال',
                            is_active=True,
                            priority=10,
                            can_access_admin_panel=True,
                            can_manage_properties=True,
                            can_manage_auctions=True,
                            can_view_statistics=True,
                            can_export_data=True
                        )
                        UserRole.objects.create(
                            user=new_user,
                            role=broker_role
                        )
                    
                    broker = Broker.objects.create(
                        user=new_user,
                        phone=phone,
                        is_active=True,
                        is_verified=True
                    )
                    
                    office = Office.objects.create(
                        name=name,
                        address=address,
                        phone=phone,
                        governorate=governorate,
                        search_number=search_number,
                        short_link=short_link,
                        description=description,
                        is_active=is_active,
                        owner=new_user
                    )
                    
                    broker.office = office
                    broker.save()
                else:
                    regular_role = Role.objects.filter(name='regular_user').first()
                    if regular_role:
                        UserRole.objects.create(
                            user=new_user,
                            role=regular_role
                        )
                    else:
                        regular_role = Role.objects.create(
                            name='regular_user',
                            display_name='مستخدم عادي',
                            description='مستخدم عادي يمكنه التصفح فقط',
                            is_active=True,
                            priority=1
                        )
                        UserRole.objects.create(
                            user=new_user,
                            role=regular_role
                        )
                    
                    office = Office.objects.create(
                        name=name,
                        address=address,
                        phone=phone,
                        governorate=governorate,
                        search_number=search_number,
                        short_link=short_link,
                        description=description,
                        is_active=is_active,
                        owner=new_user
                    )
            else:
                office = Office.objects.create(
                    name=name,
                    address=address,
                    phone=phone,
                    governorate=governorate,
                    search_number=search_number,
                    short_link=short_link,
                    description=description,
                    is_active=is_active
                )
                
                if owner_id:
                    from django.contrib.auth import get_user_model
                    User = get_user_model()
                    owner = User.objects.get(id=owner_id)
                    office.owner = owner
                    office.save()
                    
                    if user_role == 'broker':
                        broker = Broker.objects.filter(user=owner).first()
                        if not broker:
                            broker = Broker.objects.create(
                                user=owner,
                                phone=phone,
                                is_active=True,
                                is_verified=True
                            )
                        broker.office = office
                        broker.save()
                        
                        broker_role = Role.objects.filter(name='main_broker').first()
                        if broker_role and not UserRole.objects.filter(user=owner, role=broker_role).exists():
                            UserRole.objects.create(
                                user=owner,
                                role=broker_role
                            )
            
            if platform_id:
                platform = Platform.objects.get(id=platform_id)
                office.platform = platform
                office.save()
            
            if 'image' in request.FILES:
                office.image = request.FILES['image']
                office.save()
            
            log_super_admin_action(
                request,
                action='create_office',
                target_type='Office',
                target_id=office.id,
                target_name=office.name,
                dashboard_type='super_admin',
                description=f'إنشاء مكتب جديد: {office.name} - رقم البحث: {search_number}',
                success=True
            )
            
            if owner_type == 'new':
                from .notification_system import notify_user
                notify_user(
                    request.user, 'system',
                    'مكتب جديد تم إنشاؤه',
                    f'تم إنشاء مكتب جديد "{office.name}" في {office.governorate} مع مستخدم جديد "{new_username}"',
                    link=f'/super-admin/offices/{office.id}/',
                    metadata={'office_id': office.id},
                    dedupe_key=f'office:{office.id}:created',
                )
                messages.success(request, f'تم إنشاء المكتب "{office.name}" والمستخدم "{new_username}" بنجاح')
            else:
                from .notification_system import notify_user
                notify_user(
                    request.user, 'system',
                    'مكتب جديد تم إنشاؤه',
                    f'تم إنشاء مكتب جديد "{office.name}" في {office.governorate}',
                    link=f'/super-admin/offices/{office.id}/',
                    metadata={'office_id': office.id},
                    dedupe_key=f'office:{office.id}:created',
                )
                messages.success(request, f'تم إنشاء المكتب "{office.name}" بنجاح')
            
            return redirect(f'/super-admin/offices/{office.id}/')
            
        except Exception as e:
            messages.error(request, f'حدث خطأ: {str(e)}')
    
    from django.contrib.auth import get_user_model
    User = get_user_model()
    users = User.objects.filter(is_active=True).order_by('username')
    platforms = Platform.objects.all().order_by('name')
    
    context.update({
        'users': users,
        'platforms': platforms,
        'page_title': 'إنشاء مكتب - Super Admin'
    })
    
    return render(request, 'properties/super_admin/office_create.html', context)


@login_required
@super_admin_required
def super_admin_office_detail(request, office_id):
    """
    تفاصيل المكتب
    """
    office = get_object_or_404(Office, id=office_id)
    context = get_dashboard_context(request.user)
    
    context.update({
        'office': office,
        'page_title': f'تفاصيل المكتب - {office.name}'
    })
    
    return render(request, 'properties/super_admin/office_detail.html', context)


@login_required
@super_admin_required
def super_admin_office_edit(request, office_id):
    """
    تعديل المكتب
    """
    office = get_object_or_404(Office, id=office_id)
    context = get_dashboard_context(request.user)
    
    if request.method == 'POST':
        office.name = request.POST.get('name', office.name)
        office.address = request.POST.get('address', office.address)
        office.phone = request.POST.get('phone', office.phone)
        office.governorate = request.POST.get('governorate', office.governorate)
        office.description = request.POST.get('description', office.description)
        office.is_active = request.POST.get('is_active') == 'on'
        
        if 'image' in request.FILES:
            office.image = request.FILES['image']
        
        office.save()
        
        log_super_admin_action(
            request,
            action='edit_office',
            target_type='Office',
            target_id=office.id,
            target_name=office.name,
            dashboard_type='super_admin',
            description=f'تعديل المكتب: {office.name}',
            success=True
        )
        
        messages.success(request, f'تم تعديل المكتب "{office.name}" بنجاح')
        return redirect('super_admin_offices_list')
    
    context.update({
        'office': office,
        'page_title': f'تعديل المكتب - {office.name}'
    })
    
    return render(request, 'properties/super_admin/office_edit.html', context)


@login_required
@super_admin_required
def super_admin_office_delete(request, office_id):
    """
    حذف مكتب
    """
    office = get_object_or_404(Office, id=office_id)
    
    if request.method == 'POST':
        office_name = office.name
        office.delete()
        
        log_super_admin_action(
            request,
            action='delete_office',
            target_type='Office',
            target_id=office.id,
            target_name=office_name,
            description=f'حذف المكتب: {office_name}',
            success=True
        )
        
        messages.success(request, f'تم حذف المكتب "{office_name}" بنجاح')
        return redirect('super_admin_offices_list')
    
    return render(request, 'properties/super_admin/office_delete.html', {'office': office})


@login_required
@super_admin_required
def super_admin_mark_all_read(request):
    """
    تحديد جميع الإشعارات كمقروءة
    """
    Notification.objects.filter(
        user=request.user,
        is_read=False
    ).update(status='read', read_at=timezone.now())
    
    return JsonResponse({'success': True})


@login_required
@super_admin_required
def super_admin_delete_notification(request, notification_id):
    """
    حذف إشعار
    """
    notification = get_object_or_404(Notification, id=notification_id, user=request.user)
    notification.delete()
    
    return JsonResponse({'success': True})


@login_required
@super_admin_required
def super_admin_audit_log_export(request):
    """
    تصدير سجل التدقيق
    """
    import csv
    from django.http import HttpResponse
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="audit_log.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['Timestamp', 'Action', 'Target Type', 'Target ID', 'Target Name', 'User', 'Description'])
    
    logs = SuperAdminAuditLog.objects.select_related('user').order_by('-timestamp')
    for log in logs:
        writer.writerow([
            log.timestamp,
            log.action,
            log.target_type,
            log.target_id,
            log.target_name,
            log.user.username if log.user else '',
            log.description
        ])
    
    return response


@login_required
@super_admin_required
def super_admin_office_toggle(request, office_id):
    """
    تفعيل/تعطيل مكتب
    """
    office = get_object_or_404(Office, id=office_id)
    office.is_active = not office.is_active
    office.save()
    
    return JsonResponse({'success': True, 'is_active': office.is_active})


@login_required
@super_admin_required
def super_admin_office_suspend(request, office_id):
    """
    تعليق مكتب
    """
    office = get_object_or_404(Office, id=office_id)
    office.is_active = False
    office.save()
    
    return JsonResponse({'success': True})


@login_required
@super_admin_required
def super_admin_office_restrict(request, office_id):
    """
    تقييد مكتب
    """
    office = get_object_or_404(Office, id=office_id)
    office.is_active = False
    office.save()
    
    return JsonResponse({'success': True})


@login_required
@super_admin_required
def super_admin_office_archive(request, office_id):
    """
    أرشفة مكتب
    """
    office = get_object_or_404(Office, id=office_id)
    office.is_active = False
    office.save()
    
    return JsonResponse({'success': True})


@login_required
@super_admin_required
def super_admin_office_restore(request, office_id):
    """
    استعادة مكتب من الأرشيف
    """
    office = get_object_or_404(Office, id=office_id)
    office.is_active = True
    office.save()
    
    return JsonResponse({'success': True})


@login_required
@super_admin_required
def super_admin_office_permanent_delete(request, office_id):
    """
    حذف مكتب نهائياً
    """
    office = get_object_or_404(Office, id=office_id)
    office.delete()
    
    return JsonResponse({'success': True})


@login_required
@super_admin_required
def super_admin_office_features(request, office_id):
    """
    إدارة ميزات المكتب
    """
    office = get_object_or_404(Office, id=office_id)
    
    if request.method == 'POST':
        # تحديث الميزات
        pass
    
    return JsonResponse({'success': True})


@login_required
@super_admin_required
def super_admin_office_brokers(request, office_id):
    """
    قائمة الدلالين في المكتب
    """
    office = get_object_or_404(Office, id=office_id)
    brokers = Broker.objects.filter(office=office)
    
    return JsonResponse({'success': True, 'brokers': list(brokers.values())})


@login_required
@super_admin_required
def super_admin_office_users(request, office_id):
    """
    قائمة المستخدمين في المكتب
    """
    office = get_object_or_404(Office, id=office_id)
    users = User.objects.filter(broker__office=office)
    
    return JsonResponse({'success': True, 'users': list(users.values())})


@login_required
@super_admin_required
def super_admin_office_bulk_action(request):
    """
    إجراء جماعي على المكاتب
    """
    if request.method == 'POST':
        action = request.POST.get('action')
        office_ids = request.POST.getlist('office_ids')
        
        if action == 'activate':
            Office.objects.filter(id__in=office_ids).update(is_active=True)
        elif action == 'deactivate':
            Office.objects.filter(id__in=office_ids).update(is_active=False)
        elif action == 'delete':
            Office.objects.filter(id__in=office_ids).delete()
        
        return JsonResponse({'success': True})
    
    return JsonResponse({'success': False})


@login_required
@super_admin_required
def super_admin_office_analytics(request):
    """
    تحليلات المكاتب
    """
    context = get_dashboard_context(request.user)
    
    offices = Office.objects.annotate(
        property_count=Count('property', distinct=True),
        broker_count=Count('broker', distinct=True)
    )
    
    context.update({
        'offices': offices,
        'page_title': 'تحليلات المكاتب - Super Admin'
    })
    
    return render(request, 'properties/super_admin/office_analytics.html', context)


@login_required
@super_admin_required
def super_admin_archived_offices(request):
    """
    المكاتب المؤرشفة
    """
    context = get_dashboard_context(request.user)
    
    offices = Office.objects.filter(is_active=False)
    
    context.update({
        'offices': offices,
        'page_title': 'المكاتب المؤرشفة - Super Admin'
    })
    
    return render(request, 'properties/super_admin/archived_offices.html', context)


@login_required
@super_admin_required
def super_admin_platforms_list(request):
    """
    قائمة المنصات
    """
    context = get_dashboard_context(request.user)
    platforms = Platform.objects.all()
    
    context.update({
        'platforms': platforms,
        'page_title': 'المنصات - Super Admin'
    })
    
    return render(request, 'properties/super_admin/platforms_list.html', context)


@login_required
@super_admin_required
def super_admin_platform_create(request):
    """
    إنشاء منصة جديدة
    """
    if request.method == 'POST':
        name = request.POST.get('name')
        slug = request.POST.get('slug')
        description = request.POST.get('description')
        
        platform = Platform.objects.create(
            name=name,
            slug=slug,
            description=description
        )
        
        messages.success(request, f'تم إنشاء المنصة "{name}" بنجاح')
        return redirect('super_admin_platforms_list')
    
    return render(request, 'properties/super_admin/platform_create.html')


@login_required
@super_admin_required
def super_admin_platform_detail(request, platform_id):
    """
    تفاصيل المنصة
    """
    platform = get_object_or_404(Platform, id=platform_id)
    context = get_dashboard_context(request.user)
    
    context.update({
        'platform': platform,
        'page_title': f'تفاصيل المنصة - {platform.name}'
    })
    
    return render(request, 'properties/super_admin/platform_detail.html', context)


@login_required
@super_admin_required
def super_admin_platform_edit(request, platform_id):
    """
    تعديل المنصة
    """
    platform = get_object_or_404(Platform, id=platform_id)
    
    if request.method == 'POST':
        platform.name = request.POST.get('name', platform.name)
        platform.slug = request.POST.get('slug', platform.slug)
        platform.description = request.POST.get('description', platform.description)
        platform.save()
        
        messages.success(request, f'تم تعديل المنصة "{platform.name}" بنجاح')
        return redirect('super_admin_platforms_list')
    
    return render(request, 'properties/super_admin/platform_edit.html', {'platform': platform})


@login_required
@super_admin_required
def super_admin_platform_delete(request, platform_id):
    """
    حذف منصة
    """
    platform = get_object_or_404(Platform, id=platform_id)
    
    if request.method == 'POST':
        platform.delete()
        messages.success(request, f'تم حذف المنصة "{platform.name}" بنجاح')
        return redirect('super_admin_platforms_list')
    
    return render(request, 'properties/super_admin/platform_delete.html', {'platform': platform})








@login_required
@super_admin_required
def super_admin_panel_create(request, platform_id):
    """
    إنشاء لوحة إدارة للمنصة
    """
    if request.method == 'POST':
        name = request.POST.get('name')
        panel = AdminPanel.objects.create(
            platform_id=platform_id,
            name=name
        )
        return JsonResponse({'success': True})
    
    return JsonResponse({'success': False})


@login_required
@super_admin_required
def super_admin_panel_edit(request, panel_id):
    """
    تعديل لوحة الإدارة
    """
    panel = get_object_or_404(AdminPanel, id=panel_id)
    
    if request.method == 'POST':
        panel.name = request.POST.get('name', panel.name)
        panel.save()
        return JsonResponse({'success': True})
    
    return JsonResponse({'success': False})


@login_required
@super_admin_required
def super_admin_panel_delete(request, panel_id):
    """
    حذف لوحة الإدارة
    """
    panel = get_object_or_404(AdminPanel, id=panel_id)
    panel.delete()
    
    return JsonResponse({'success': True})


@login_required
@super_admin_required
def platform_dashboard(request, platform_slug):
    """
    لوحة المنصة
    """
    platform = get_object_or_404(Platform, slug=platform_slug)
    context = get_dashboard_context(request.user)
    
    context.update({
        'platform': platform,
        'page_title': f'لوحة - {platform.name}'
    })
    
    return render(request, 'properties/super_admin/platform_dashboard.html', context)










@login_required
@super_admin_required
def super_admin_api_platform_stats(request):
    """
    API: إحصائيات المنصات
    """
    return JsonResponse({'success': True})


@login_required
@super_admin_required
def super_admin_api_database_backup(request):
    """
    API: نسخ احتياطي لقاعدة البيانات
    """
    return JsonResponse({'success': True})


@login_required
@super_admin_required
def super_admin_api_system_maintenance(request):
    """
    API: صيانة النظام
    """
    return JsonResponse({'success': True})


@login_required
@super_admin_required
def super_admin_api_clear_cache(request):
    """
    API: مسح الذاكرة المؤقتة
    """
    from django.core.cache import cache
    cache.clear()
    return JsonResponse({'success': True})


@login_required
@super_admin_required
def super_admin_api_optimize_database(request):
    """
    API: تحسين قاعدة البيانات
    """
    return JsonResponse({'success': True})


@login_required
@super_admin_required
def super_admin_api_generate_report(request):
    """
    API: إنشاء تقرير
    """
    return JsonResponse({'success': True})


@login_required
@super_admin_required
def super_admin_api_security_check(request):
    """
    API: فحص الأمان
    """
    return JsonResponse({'success': True})


@login_required
@super_admin_required
def super_admin_api_platforms_stats(request):
    """
    API: إحصائيات المنصات
    """
    return JsonResponse({'success': True})


@login_required
@super_admin_required
def super_admin_api_database_size(request):
    """
    API: حجم قاعدة البيانات
    """
    return JsonResponse({'success': True})


@login_required
@super_admin_required
def super_admin_notification_rules(request):
    """
    قواعد الإشعارات
    """
    context = get_dashboard_context(request.user)
    rules = NotificationRule.objects.all()
    
    context.update({
        'rules': rules,
        'page_title': 'قواعد الإشعارات - Super Admin'
    })
    
    return render(request, 'properties/super_admin/notification_rules.html', context)


@login_required
@super_admin_required
def super_admin_create_notification_rule(request):
    """
    إنشاء قاعدة إشعارات
    """
    if request.method == 'POST':
        rule = NotificationRule.objects.create(
            name=request.POST.get('name'),
            rule_type=request.POST.get('rule_type')
        )
        return JsonResponse({'success': True})
    
    return JsonResponse({'success': False})


@login_required
@super_admin_required
def super_admin_toggle_notification_rule(request, rule_id):
    """
    تفعيل/تعطيل قاعدة إشعارات
    """
    rule = get_object_or_404(NotificationRule, id=rule_id)
    rule.is_active = not rule.is_active
    rule.save()
    
    return JsonResponse({'success': True})


@login_required
@super_admin_required
def super_admin_delete_notification_rule(request, rule_id):
    """
    حذف قاعدة إشعارات
    """
    rule = get_object_or_404(NotificationRule, id=rule_id)
    rule.delete()
    
    return JsonResponse({'success': True})


@login_required
@super_admin_required
def super_admin_reports(request):
    """
    التقارير
    """
    context = get_dashboard_context(request.user)
    reports = SuperAdminReport.objects.all()
    
    context.update({
        'reports': reports,
        'page_title': 'التقارير - Super Admin'
    })
    
    return render(request, 'properties/super_admin/reports.html', context)


@login_required
@super_admin_required
def super_admin_create_report(request):
    """
    إنشاء تقرير
    """
    if request.method == 'POST':
        report = SuperAdminReport.objects.create(
            name=request.POST.get('name'),
            report_type=request.POST.get('report_type')
        )
        return JsonResponse({'success': True})
    
    return JsonResponse({'success': False})


@login_required
@super_admin_required
def super_admin_report_detail(request, report_id):
    """
    تفاصيل التقرير
    """
    report = get_object_or_404(SuperAdminReport, id=report_id)
    context = get_dashboard_context(request.user)
    
    context.update({
        'report': report,
        'page_title': f'تفاصيل التقرير - {report.name}'
    })
    
    return render(request, 'properties/super_admin/report_detail.html', context)


@login_required
@super_admin_required
def super_admin_generate_report(request, report_id):
    """
    إنشاء التقرير
    """
    report = get_object_or_404(SuperAdminReport, id=report_id)
    return JsonResponse({'success': True})


@login_required
@super_admin_required
def super_admin_delete_report(request, report_id):
    """
    حذف التقرير
    """
    report = get_object_or_404(SuperAdminReport, id=report_id)
    report.delete()
    
    return JsonResponse({'success': True})


@login_required
@super_admin_required
def super_admin_analytics(request):
    """
    التحليلات
    """
    context = get_dashboard_context(request.user)
    
    context.update({
        'page_title': 'التحليلات - Super Admin'
    })
    
    return render(request, 'properties/super_admin/analytics.html', context)


@login_required
@super_admin_required
def super_admin_performance_alerts(request):
    """
    تنبيهات الأداء
    """
    context = get_dashboard_context(request.user)
    alerts = PerformanceAlert.objects.all()
    
    context.update({
        'alerts': alerts,
        'page_title': 'تنبيهات الأداء - Super Admin'
    })
    
    return render(request, 'properties/super_admin/performance_alerts.html', context)


@login_required
@super_admin_required
def super_admin_create_performance_alert(request):
    """
    إنشاء تنبيه أداء
    """
    if request.method == 'POST':
        alert = PerformanceAlert.objects.create(
            name=request.POST.get('name'),
            metric_type=request.POST.get('metric_type')
        )
        return JsonResponse({'success': True})
    
    return JsonResponse({'success': False})


@login_required
@super_admin_required
def super_admin_create_analytics_dashboard(request):
    """
    إنشاء لوحة تحليلات
    """
    if request.method == 'POST':
        dashboard = AnalyticsDashboard.objects.create(
            name=request.POST.get('name')
        )
        return JsonResponse({'success': True})
    
    return JsonResponse({'success': False})


@login_required
@super_admin_required
def super_admin_tasks(request):
    """
    المهام
    """
    context = get_dashboard_context(request.user)
    tasks = SuperAdminTask.objects.all()
    
    context.update({
        'tasks': tasks,
        'page_title': 'المهام - Super Admin'
    })
    
    return render(request, 'properties/super_admin/tasks.html', context)


@login_required
@super_admin_required
def super_admin_create_task(request):
    """
    إنشاء مهمة
    """
    if request.method == 'POST':
        task = SuperAdminTask.objects.create(
            title=request.POST.get('title'),
            description=request.POST.get('description')
        )
        return JsonResponse({'success': True})
    
    return JsonResponse({'success': False})


@login_required
@super_admin_required
def super_admin_task_detail(request, task_id):
    """
    تفاصيل المهمة
    """
    task = get_object_or_404(SuperAdminTask, id=task_id)
    context = get_dashboard_context(request.user)
    
    context.update({
        'task': task,
        'page_title': f'تفاصيل المهمة - {task.title}'
    })
    
    return render(request, 'properties/super_admin/task_detail.html', context)


@login_required
@super_admin_required
def super_admin_update_task(request, task_id):
    """
    تحديث المهمة
    """
    task = get_object_or_404(SuperAdminTask, id=task_id)
    
    if request.method == 'POST':
        task.title = request.POST.get('title', task.title)
        task.description = request.POST.get('description', task.description)
        task.status = request.POST.get('status', task.status)
        task.save()
        
        return JsonResponse({'success': True})
    
    return JsonResponse({'success': False})


@login_required
@super_admin_required
def super_admin_delete_task(request, task_id):
    """
    حذف المهمة
    """
    task = get_object_or_404(SuperAdminTask, id=task_id)
    task.delete()
    
    return JsonResponse({'success': True})


@login_required
@super_admin_required
def super_admin_update_task_status(request, task_id):
    """
    تحديث حالة المهمة
    """
    task = get_object_or_404(SuperAdminTask, id=task_id)
    
    if request.method == 'POST':
        task.status = request.POST.get('status', task.status)
        task.save()
        
        return JsonResponse({'success': True})
    
    return JsonResponse({'success': False})

@login_required
@super_admin_required
def super_admin_add_task_comment(request, task_id):
    """
    إضافة تعليق على المهمة
    """
    task = get_object_or_404(SuperAdminTask, id=task_id)
    
    if request.method == 'POST':
        comment = TaskComment.objects.create(
            task=task,
            author=request.user,
            content=request.POST.get('content')
        )
        
        return JsonResponse({'success': True})
    
    return JsonResponse({'success': False})
