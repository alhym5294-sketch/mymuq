"""
Super Admin Dashboard Views
This module contains all views for the Super Admin Control Center.
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponse
from django.utils import timezone
from django.db.models import Count, Sum, Avg, Q, F
from django.core.paginator import Paginator
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
import json

from .models import (
    Broker, Office, BrokerChannel, User, Property,
    SuperAdminSession, DashboardStats, SuperAdminAuditLog, Role, UserRole
)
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