"""خدمات الهوية المركزية — عضويات، تدقيق، وأحداث دخول."""
from django.contrib.auth import get_user_model
from django.utils import timezone

from .models import IdAuditLog, LoginEvent, Membership, Project

User = get_user_model()


def get_or_create_membership(user, project, role=Membership.ROLE_MEMBER):
    """يضمن وجود عضوية نشطة؛ ينشئها بدور member عند أول استخدام للمشروع."""
    membership, created = Membership.objects.get_or_create(
        user=user, project=project,
        defaults={'role': role, 'status': Membership.STATUS_ACTIVE})
    if not created and membership.status != Membership.STATUS_ACTIVE:
        membership.status = Membership.STATUS_ACTIVE
        membership.save(update_fields=['status'])
    return membership, created


def user_projects(user):
    """المشاريع التي يملك المستخدم عضوية نشطة فيها."""
    return Project.objects.filter(
        memberships__user=user,
        memberships__status=Membership.STATUS_ACTIVE,
        is_active=True,
    ).distinct()


def is_project_member(user, project):
    if not user or not user.is_authenticated:
        return False
    return Membership.objects.filter(
        user=user, project=project, status=Membership.STATUS_ACTIVE).exists()


def is_project_admin(user, project):
    if not user or not user.is_authenticated:
        return False
    return Membership.objects.filter(
        user=user, project=project, status=Membership.STATUS_ACTIVE,
        role=Membership.ROLE_PROJECT_ADMIN).exists()


def record_login_event(user, username_attempted, success, request=None):
    LoginEvent.objects.create(
        user=user if success else None,
        username_attempted=(username_attempted or '')[:150],
        success=success,
        ip_address=_client_ip(request),
        user_agent=(request.META.get('HTTP_USER_AGENT', '')[:300] if request else ''),
    )


def audit(actor, action, target=None, details=None, request=None):
    IdAuditLog.objects.create(
        actor=actor if getattr(actor, 'is_authenticated', False) else None,
        action=action,
        target_type=target.__class__.__name__ if target is not None else '',
        target_id=str(getattr(target, 'pk', '') or ''),
        details=details or {},
        ip_address=_client_ip(request),
    )


def _client_ip(request):
    if request is None:
        return None
    forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
    if forwarded:
        return forwarded.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR')
