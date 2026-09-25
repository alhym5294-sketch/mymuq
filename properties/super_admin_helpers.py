"""
Super Admin System - Permissions and Helper Functions
This module provides permission checks, decorators, and helper functions for the Super Admin system.
"""

from django.contrib.auth.decorators import login_required, user_passes_test
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from django.contrib import messages
from functools import wraps
from django.utils import timezone
from .models import Role, UserRole, SuperAdminAuditLog


def is_super_admin(user):
    """Check if user has super_admin role"""
    if not user or not user.is_authenticated:
        return False
    
    # Check for Django superuser
    if user.is_superuser:
        return True
    
    # Check for super_admin role
    try:
        user_role = UserRole.objects.filter(
            user=user,
            role__name='super_admin',
            role__is_active=True
        ).select_related('role').first()
        
        if user_role:
            # Check if role has expired
            if user_role.expires_at and user_role.expires_at < timezone.now():
                return False
            return True
    except Exception:
        pass
    
    return False


def is_platform_admin(user):
    """Check if user has admin role (platform admin, not super admin)"""
    if not user or not user.is_authenticated:
        return False
    
    if user.is_staff:
        return True
    
    try:
        user_role = UserRole.objects.filter(
            user=user,
            role__name='admin',
            role__is_active=True
        ).select_related('role').first()
        
        if user_role:
            if user_role.expires_at and user_role.expires_at < timezone.now():
                return False
            return True
    except Exception:
        pass
    
    return False


def super_admin_required(view_func):
    """
    Decorator to require super admin access.
    Raises PermissionDenied if user is not a super admin.
    """
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not is_super_admin(request.user):
            raise PermissionDenied("You don't have permission to access this page.")
        return view_func(request, *args, **kwargs)
    return _wrapped_view


def super_admin_login_required(view_func):
    """
    Decorator to require login AND super admin access.
    Redirects to login if not authenticated, raises PermissionDenied if not super admin.
    """
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        
        if not is_super_admin(request.user):
            messages.error(request, "You don't have super admin permissions.")
            raise PermissionDenied("You don't have permission to access this page.")
        
        return view_func(request, *args, **kwargs)
    return _wrapped_view


def get_user_role(user):
    """Get the primary role for a user"""
    if not user or not user.is_authenticated:
        return None
    
    try:
        # Priority: super_admin > admin > main_broker > other roles
        role_priority = ['super_admin', 'admin', 'main_broker', 'sub_broker', 'verified_broker', 'regular_broker', 'premium_user', 'regular_user']
        
        for role_name in role_priority:
            user_role = UserRole.objects.filter(
                user=user,
                role__name=role_name,
                role__is_active=True
            ).select_related('role').first()
            
            if user_role:
                if user_role.expires_at and user_role.expires_at < timezone.now():
                    continue
                return user_role.role
        
        return None
    except Exception:
        return None


def has_dashboard_permission(user, dashboard_type, dashboard_id, permission_name):
    """
    Check if user has specific permission for a dashboard.
    This is used for dashboard-level permissions.
    """
    if not user or not user.is_authenticated:
        return False
    
    # Super admins have all permissions
    if is_super_admin(user):
        return True
    
    # Platform admins have most permissions
    if is_platform_admin(user):
        return True
    
    # Check role permissions
    role = get_user_role(user)
    if role:
        # Check if role has the specific permission
        if hasattr(role, permission_name):
            return getattr(role, permission_name)
    
    # Check if user is the owner of the dashboard
    try:
        if dashboard_type == 'broker':
            from .models import Broker
            broker = Broker.objects.filter(id=dashboard_id, user=user).first()
            return broker is not None
        elif dashboard_type == 'office':
            from .models import Office
            office = Office.objects.filter(id=dashboard_id, owner=user).first()
            return office is not None
        elif dashboard_type == 'channel':
            from .models import BrokerChannel
            channel = BrokerChannel.objects.filter(id=dashboard_id, broker__user=user).first()
            return channel is not None
    except Exception:
        pass
    
    return False


def get_dashboard_context(user):
    """
    Get dashboard context for the current user.
    Returns information about which dashboards the user can access.
    """
    if not user or not user.is_authenticated:
        return {}
    
    context = {
        'is_super_admin': is_super_admin(user),
        'is_platform_admin': is_platform_admin(user),
        'role': get_user_role(user),
    }
    
    # Get dashboards the user owns or has access to
    try:
        from .models import Broker, Office, BrokerChannel
        
        if context['is_super_admin']:
            # Super admins can see all dashboards
            context['accessible_dashboards'] = {
                'brokers': Broker.objects.all().count(),
                'offices': Office.objects.all().count(),
                'channels': BrokerChannel.objects.all().count(),
            }
        else:
            # Regular users see only their dashboards
            context['user_dashboards'] = {
                'brokers': Broker.objects.filter(user=user),
                'offices': Office.objects.filter(owner=user),
                'channels': BrokerChannel.objects.filter(broker__user=user),
            }
    except Exception:
        context['accessible_dashboards'] = {}
    
    return context


def log_super_admin_action(request, action, target_type, target_id=None, target_name='',
                          dashboard_type=None, dashboard_id=None, description='', 
                          changes=None, success=True, error_message='', metadata=None):
    """
    Log a Super Admin action to the audit log.
    This should be called for all Super Admin actions.
    """
    if not is_super_admin(request.user):
        return None
    
    try:
        # Get IP address and user agent
        ip_address = request.META.get('REMOTE_ADDR', None)
        user_agent = request.META.get('HTTP_USER_AGENT', '')
        session_id = request.session.session_key if hasattr(request, 'session') else ''
        
        return SuperAdminAuditLog.log_action(
            super_admin=request.user,
            action=action,
            target_type=target_type,
            target_id=target_id,
            target_name=target_name,
            dashboard_type=dashboard_type,
            dashboard_id=dashboard_id,
            description=description,
            changes=changes,
            success=success,
            error_message=error_message,
            ip_address=ip_address,
            user_agent=user_agent,
            session_id=session_id,
            metadata=metadata
        )
    except Exception as e:
        # Log the error but don't break the main flow
        import logging
        logger = logging.getLogger('properties')
        logger.error(f"Failed to log Super Admin action: {e}")
        return None


def can_impersonate_user(super_admin, target_user):
    """
    Check if a super admin can impersonate a specific user.
    This includes safety checks.
    """
    if not is_super_admin(super_admin):
        return False
    
    if not target_user or not target_user.is_authenticated:
        return False
    
    # Cannot impersonate other super admins
    if is_super_admin(target_user):
        return False
    
    # Cannot impersonate yourself
    if super_admin == target_user:
        return False
    
    return True


def get_active_super_admin_session(user):
    """
    Get the active Super Admin session for a user (if they are in view-only/impersonation mode).
    """
    if not user or not user.is_authenticated:
        return None
    
    try:
        from .models import SuperAdminSession
        return SuperAdminSession.objects.filter(
            super_admin=user,
            is_active=True
        ).first()
    except Exception:
        return None


def is_in_view_only_mode(user):
    """
    Check if the current user is in view-only mode (being impersonated by a super admin).
    """
    # This would be set in the session when a super admin starts view-only mode
    if hasattr(user, 'session') and 'super_admin_view_only' in user.session:
        return user.session['super_admin_view_only']
    return False


def require_not_in_view_only_mode(view_func):
    """
    Decorator to prevent certain actions during view-only mode.
    """
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if is_in_view_only_mode(request.user):
            messages.error(request, "This action is not allowed in view-only mode.")
            return redirect(request.META.get('HTTP_REFERER', '/'))
        return view_func(request, *args, **kwargs)
    return _wrapped_view


def get_dashboard_stats(dashboard_type, dashboard_id):
    """
    Get statistics for a specific dashboard.
    Used by Super Admin to monitor dashboard health.
    """
    try:
        from .models import DashboardStats
        return DashboardStats.objects.get(
            dashboard_type=dashboard_type,
            dashboard_id=dashboard_id
        )
    except DashboardStats.DoesNotExist:
        # Create stats if they don't exist
        return DashboardStats.get_or_create_stats(dashboard_type, dashboard_id)
    except Exception:
        return None


def get_all_dashboard_stats():
    """
    Get statistics for all dashboards.
    Used by Super Admin for overview.
    """
    try:
        from .models import DashboardStats
        return DashboardStats.objects.all().select_related('owner')
    except Exception:
        return []


def calculate_system_health():
    """
    Calculate overall system health based on all dashboard stats.
    Returns a dictionary with health metrics.
    """
    try:
        from .models import DashboardStats
        from django.db.models import Avg, Count, Sum
        
        stats = DashboardStats.objects.all()
        
        if not stats.exists():
            return {
                'overall_health': 100,
                'total_dashboards': 0,
                'active_dashboards': 0,
                'average_health_score': 100,
                'total_errors': 0,
                'total_users': 0,
            }
        
        return {
            'overall_health': stats.aggregate(Avg('health_score'))['health_score__avg'] or 100,
            'total_dashboards': stats.count(),
            'active_dashboards': stats.filter(status='active').count(),
            'suspended_dashboards': stats.filter(status='suspended').count(),
            'average_health_score': stats.aggregate(Avg('health_score'))['health_score__avg'] or 100,
            'total_errors': stats.aggregate(Sum('error_count'))['error_count__sum'] or 0,
            'total_users': stats.aggregate(Sum('total_users'))['total_users__sum'] or 0,
            'active_users': stats.aggregate(Sum('active_users'))['active_users__sum'] or 0,
        }
    except Exception:
        return {
            'overall_health': 100,
            'total_dashboards': 0,
            'active_dashboards': 0,
            'average_health_score': 100,
            'total_errors': 0,
            'total_users': 0,
        }