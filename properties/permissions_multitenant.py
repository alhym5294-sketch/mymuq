"""
Multi-Platform Permission System
نظام الصلاحيات متعدد المنصات
"""

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from functools import wraps
from django.shortcuts import get_object_or_404
from .models import Platform, AdminPanel, PlatformUser, PanelPermission


def platform_required(platform_slug=None):
    """
    تأكد من أن المستخدم لديه صلاحية الوصول إلى المنصة المحددة
    """
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def _wrapped_view(request, *args, **kwargs):
            # إذا تم تحديد slug منصة محددة
            if platform_slug:
                platform = get_object_or_404(Platform, slug=platform_slug)
                platform_user = PlatformUser.objects.filter(
                    user=request.user,
                    platform=platform,
                    is_active=True
                ).first()
                
                if not platform_user:
                    raise PermissionDenied("ليس لديك صلاحية الوصول إلى هذه المنصة")
                
                # إضافة معلومات المنصة للمستخدم
                request.platform = platform
                request.platform_user = platform_user
            
            return view_func(request, *args, **kwargs)
        return _wrapped_view
    return decorator


def panel_permission_required(panel_slug=None, permission='can_view'):
    """
    تأكد من أن المستخدم لديه صلاحية الوصول إلى لوحة إدارة محددة
    """
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def _wrapped_view(request, *args, **kwargs):
            if panel_slug:
                # التحقق من وجود صلاحية اللوحة
                try:
                    admin_panel = AdminPanel.objects.get(slug=panel_slug)
                    platform_user = PlatformUser.objects.filter(
                        user=request.user,
                        platform=admin_panel.platform,
                        is_active=True
                    ).first()
                    
                    if not platform_user:
                        raise PermissionDenied("ليس لديك صلاحية الوصول إلى هذه المنصة")
                    
                    panel_permission = PanelPermission.objects.filter(
                        admin_panel=admin_panel,
                        platform_user=platform_user
                    ).first()
                    
                    if not panel_permission:
                        raise PermissionDenied("ليس لديك صلاحية الوصول إلى هذه اللوحة")
                    
                    # التحقق من الصلاحية المحددة
                    if permission == 'can_view' and not panel_permission.can_view:
                        raise PermissionDenied("ليس لديك صلاحية العرض")
                    elif permission == 'can_create' and not panel_permission.can_create:
                        raise PermissionDenied("ليس لديك صلاحية الإنشاء")
                    elif permission == 'can_edit' and not panel_permission.can_edit:
                        raise PermissionDenied("ليس لديك صلاحية التعديل")
                    elif permission == 'can_delete' and not panel_permission.can_delete:
                        raise PermissionDenied("ليس لديك صلاحية الحذف")
                    
                    # إضافة معلومات اللوحة للمستخدم
                    request.admin_panel = admin_panel
                    request.panel_permission = panel_permission
                    
                except AdminPanel.DoesNotExist:
                    raise PermissionDenied("اللوحة غير موجودة")
            
            return view_func(request, *args, **kwargs)
        return _wrapped_view
    return decorator


def platform_role_required(role):
    """
    تأكد من أن المستخدم لديه دور محدد في المنصة
    """
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def _wrapped_view(request, *args, **kwargs):
            platform_slug = kwargs.get('platform_slug')
            
            if platform_slug:
                platform = get_object_or_404(Platform, slug=platform_slug)
                platform_user = PlatformUser.objects.filter(
                    user=request.user,
                    platform=platform,
                    role=role,
                    is_active=True
                ).first()
                
                if not platform_user:
                    raise PermissionDenied(f"ليس لديك صلاحية الدور {role}")
                
                request.platform_user = platform_user
            
            return view_func(request, *args, **kwargs)
        return _wrapped_view
    return decorator


def check_platform_permission(user, platform_slug, permission):
    """
    تحقق من صلاحية محددة لمستخدم في منصة محددة
    """
    try:
        platform = Platform.objects.get(slug=platform_slug)
        platform_user = PlatformUser.objects.get(
            user=user,
            platform=platform,
            is_active=True
        )
        
        # التحقق من الصلاحية بناءً على الدور
        if platform_user.role == 'owner':
            return True  # المالك لديه جميع الصلاحيات
        elif platform_user.role == 'admin':
            return True  # المدير لديه معظم الصلاحيات
        
        # للدور الأخرى، التحقق من الصلاحيات التفصيلية
        permission_map = {
            'can_create_properties': platform_user.can_create_properties,
            'can_edit_properties': platform_user.can_edit_properties,
            'can_delete_properties': platform_user.can_delete_properties,
            'can_view_analytics': platform_user.can_view_analytics,
            'can_manage_users': platform_user.can_manage_users,
            'can_approve_content': platform_user.can_approve_content,
        }
        
        return permission_map.get(permission, False)
        
    except (Platform.DoesNotExist, PlatformUser.DoesNotExist):
        return False


def check_panel_permission(user, panel_slug, permission):
    """
    تحقق من صلاحية محددة لمستخدم في لوحة إدارة محددة
    """
    try:
        admin_panel = AdminPanel.objects.get(slug=panel_slug)
        platform_user = PlatformUser.objects.get(
            user=user,
            platform=admin_panel.platform,
            is_active=True
        )
        
        panel_permission = PanelPermission.objects.get(
            admin_panel=admin_panel,
            platform_user=platform_user
        )
        
        permission_map = {
            'can_view': panel_permission.can_view,
            'can_create': panel_permission.can_create,
            'can_edit': panel_permission.can_edit,
            'can_delete': panel_permission.can_delete,
            'can_export': panel_permission.can_export,
            'can_import': panel_permission.can_import,
        }
        
        return permission_map.get(permission, False)
        
    except (AdminPanel.DoesNotExist, PlatformUser.DoesNotExist, PanelPermission.DoesNotExist):
        return False


def get_user_platforms(user):
    """
    الحصول على جميع المنصات التي يمكن للمستخدم الوصول إليها
    """
    return Platform.objects.filter(
        platform_users__user=user,
        platform_users__is_active=True
    ).distinct()


def get_user_panels(user, platform_slug):
    """
    الحصول على جميع لوحات الإدارة التي يمكن للمستخدم الوصول إليها في منصة محددة
    """
    try:
        platform = Platform.objects.get(slug=platform_slug)
        platform_user = PlatformUser.objects.get(
            user=user,
            platform=platform,
            is_active=True
        )
        
        return AdminPanel.objects.filter(
            permissions__platform_user=platform_user
        ).distinct()
        
    except (Platform.DoesNotExist, PlatformUser.DoesNotExist):
        return AdminPanel.objects.none()


def grant_platform_permission(user, platform_slug, role='user'):
    """
    منح صلاحية منصة لمستخدم
    """
    try:
        platform = Platform.objects.get(slug=platform_slug)
        platform_user, created = PlatformUser.objects.get_or_create(
            user=user,
            platform=platform,
            defaults={
                'role': role,
                'is_active': True
            }
        )
        
        if not created:
            platform_user.role = role
            platform_user.is_active = True
            platform_user.save()
        
        return platform_user
        
    except Platform.DoesNotExist:
        return None


def grant_panel_permission(user, panel_slug, permissions=None):
    """
    منح صلاحيات لوحة إدارة لمستخدم
    """
    try:
        admin_panel = AdminPanel.objects.get(slug=panel_slug)
        platform_user = PlatformUser.objects.get(
            user=user,
            platform=admin_panel.platform,
            is_active=True
        )
        
        panel_permission, created = PanelPermission.objects.get_or_create(
            admin_panel=admin_panel,
            platform_user=platform_user,
            defaults=permissions or {}
        )
        
        if not created and permissions:
            for key, value in permissions.items():
                setattr(panel_permission, key, value)
            panel_permission.save()
        
        return panel_permission
        
    except (AdminPanel.DoesNotExist, PlatformUser.DoesNotExist):
        return None


def revoke_platform_permission(user, platform_slug):
    """
    سحب صلاحية منصة من مستخدم
    """
    try:
        platform = Platform.objects.get(slug=platform_slug)
        platform_user = PlatformUser.objects.get(
            user=user,
            platform=platform
        )
        platform_user.delete()
        return True
        
    except (Platform.DoesNotExist, PlatformUser.DoesNotExist):
        return False


def revoke_panel_permission(user, panel_slug):
    """
    سحب صلاحية لوحة إدارة من مستخدم
    """
    try:
        admin_panel = AdminPanel.objects.get(slug=panel_slug)
        platform_user = PlatformUser.objects.get(
            user=user,
            platform=admin_panel.platform
        )
        panel_permission = PanelPermission.objects.get(
            admin_panel=admin_panel,
            platform_user=platform_user
        )
        panel_permission.delete()
        return True
        
    except (AdminPanel.DoesNotExist, PlatformUser.DoesNotExist, PanelPermission.DoesNotExist):
        return False