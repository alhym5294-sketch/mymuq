"""زخارف صلاحيات المشاريع — تُفرض على الخادم لا في الواجهة."""
from functools import wraps

from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.shortcuts import redirect

from .models import Project
from .services import is_project_admin, is_project_member


def project_required(project_code):
    """يتطلب عضوية نشطة في المشروع؛ يعيد توجيه لبوابة الطلب/اللوحة.

    للاستخدام على views المشاريع._PROJECT_LOOKUP يقبل كود المشروع أو
    كائن Project.
    """
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def wrapper(request, *args, **kwargs):
            project = _resolve(project_code)
            if project and not is_project_member(request.user, project):
                return redirect('dalal_id:dashboard')
            request.dalal_project = project
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator


def project_admin_required(project_code):
    """يتطلب دور project_admin (أو superuser) داخل المشروع."""
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def wrapper(request, *args, **kwargs):
            project = _resolve(project_code)
            if not (request.user.is_superuser or
                    (project and is_project_admin(request.user, project))):
                return HttpResponseForbidden('لا تملك صلاحية إدارة هذا المشروع.')
            request.dalal_project = project
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator


def super_admin_required(view_func):
    """لوحة الهوية المركزية — للـ superuser فقط."""
    @wraps(view_func)
    @login_required
    def wrapper(request, *args, **kwargs):
        if not request.user.is_superuser:
            return HttpResponseForbidden('هذه اللوحة لمدير المنصة فقط.')
        return view_func(request, *args, **kwargs)
    return wrapper


def _resolve(project_code):
    if isinstance(project_code, Project):
        return project_code
    return Project.objects.filter(code=project_code, is_active=True).first()
