"""لوحة الهوية المركزية — حسابي، مشاريعي، طلبات الانضمام + لوحة المدير."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .decorators import super_admin_required
from .models import IdAuditLog, JoinRequest, LoginEvent, Membership, Project
from .services import audit, is_project_admin, is_project_member, user_projects


@login_required
def dashboard(request):
    """لوحة المستخدم: ملفه، مشاريعه، طلبات الانضمام."""
    memberships = (Membership.objects
                   .filter(user=request.user, status=Membership.STATUS_ACTIVE)
                   .select_related('project'))
    projects = Project.objects.filter(is_active=True)
    my_project_ids = memberships.values_list('project_id', flat=True)
    pending = JoinRequest.objects.filter(
        user=request.user, status=JoinRequest.STATUS_PENDING)
    rejected = JoinRequest.objects.filter(
        user=request.user, status=JoinRequest.STATUS_REJECTED).order_by('-created_at')[:5]
    # مشاريع يمكن الانضمام لها (لا عضوية حالية ولا طلب pending)
    pending_ids = pending.values_list('project_id', flat=True)
    joinable = projects.exclude(
        Q(id__in=my_project_ids) | Q(id__in=pending_ids))
    return render(request, 'dalal_id/dashboard.html', {
        'memberships': memberships,
        'projects': projects,
        'joinable_projects': joinable,
        'pending_requests': pending,
        'rejected_requests': rejected,
        'is_platform_admin': request.user.is_superuser,
    })


@login_required
@require_POST
def join_project(request, code):
    project = get_object_or_404(Project, code=code, is_active=True)
    if is_project_member(request.user, project):
        messages.info(request, 'أنت عضو في هذا المشروع مسبقاً.')
        return redirect('dalal_id:dashboard')
    if JoinRequest.objects.filter(
            user=request.user, project=project,
            status=JoinRequest.STATUS_PENDING).exists():
        messages.info(request, 'طلبك قيد المراجعة بالفعل.')
        return redirect('dalal_id:dashboard')
    JoinRequest.objects.create(
        user=request.user, project=project,
        message=request.POST.get('message', '')[:1000])
    audit(request.user, 'join_request.created', project,
          {'project': project.code}, request)
    messages.success(request, f'تم إرسال طلب الانضمام إلى {project.name}.'
                     if not project.requires_membership
                     else f'تم إرسال طلب الانضمام إلى {project.name} — بانتظار موافقة مدير المشروع.')
    return redirect('dalal_id:dashboard')


@login_required
def cancel_join_request(request, pk):
    jr = get_object_or_404(JoinRequest, pk=pk, user=request.user,
                           status=JoinRequest.STATUS_PENDING)
    jr.status = JoinRequest.STATUS_REJECTED
    jr.reviewed_at = timezone.now()
    jr.save(update_fields=['status', 'reviewed_at'])
    messages.info(request, 'تم سحب طلب الانضمام.')
    return redirect('dalal_id:dashboard')


@login_required
def my_sessions(request):
    """جلساتي النشطة — معلومات الجلسة الحالية."""
    return render(request, 'dalal_id/sessions.html', {
        'session_key': request.session.session_key,
        'expire_date': request.session.get_expiry_date(),
    })


# ---------- لوحة مدير المنصة ----------

@super_admin_required
def admin_dashboard(request):
    stats = {
        'users': Membership.objects.values('user').distinct().count(),
        'projects': Project.objects.filter(is_active=True).count(),
        'memberships': Membership.objects.filter(status='active').count(),
        'pending_joins': JoinRequest.objects.filter(status='pending').count(),
        'logins_24h': LoginEvent.objects.filter(
            created_at__gte=timezone.now() - timezone.timedelta(hours=24)).count(),
        'failed_24h': LoginEvent.objects.filter(
            success=False,
            created_at__gte=timezone.now() - timezone.timedelta(hours=24)).count(),
    }
    latest_audit = IdAuditLog.objects.select_related('actor')[:20]
    pending = JoinRequest.objects.filter(status='pending').select_related(
        'user', 'project')[:20]
    return render(request, 'dalal_id/admin/dashboard.html', {
        'stats': stats, 'latest_audit': latest_audit, 'pending': pending})


@super_admin_required
def admin_projects(request):
    if request.method == 'POST':
        form_action = request.POST.get('action')
        if form_action == 'create':
            Project.objects.create(
                code=request.POST.get('code', '').strip(),
                name=request.POST.get('name', '').strip(),
                name_en=request.POST.get('name_en', '').strip(),
                url_prefix=request.POST.get('url_prefix', '').strip(),
                icon=request.POST.get('icon', '').strip(),
                auth_backend=request.POST.get('auth_backend', 'django'),
                requires_membership=bool(request.POST.get('requires_membership')),
            )
            audit(request.user, 'project.created', details={'code': request.POST.get('code')},
                  request=request)
            messages.success(request, 'تم إنشاء المشروع.')
        elif form_action == 'toggle':
            p = get_object_or_404(Project, pk=request.POST.get('project_id'))
            p.is_active = not p.is_active
            p.save(update_fields=['is_active'])
            audit(request.user, 'project.toggled', p, {'is_active': p.is_active}, request)
            messages.success(request, f'{"تفعيل" if p.is_active else "تعطيل"} {p.name}.')
        return redirect('dalal_id:admin_projects')
    return render(request, 'dalal_id/admin/projects.html', {
        'projects': Project.objects.annotate(members=Count('memberships'))})


@super_admin_required
def admin_users(request):
    from django.contrib.auth import get_user_model
    User = get_user_model()
    q = request.GET.get('q', '').strip()
    users = User.objects.all().order_by('-date_joined')[:200]
    if q:
        users = users.filter(Q(username__icontains=q) | Q(email__icontains=q))
    rows = []
    for u in users:
        rows.append({
            'user': u,
            'memberships': list(Membership.objects.filter(
                user=u, status='active').select_related('project')),
            'join_requests': JoinRequest.objects.filter(
                user=u, status='pending').count(),
        })
    return render(request, 'dalal_id/admin/users.html', {'rows': rows, 'q': q})


@super_admin_required
def admin_memberships(request):
    if request.method == 'POST':
        action = request.POST.get('action')
        m = get_object_or_404(Membership, pk=request.POST.get('membership_id'))
        if action == 'suspend':
            m.status = Membership.STATUS_SUSPENDED
        elif action == 'activate':
            m.status = Membership.STATUS_ACTIVE
        elif action == 'role':
            m.role = request.POST.get('role', Membership.ROLE_MEMBER)
        m.save()
        audit(request.user, f'membership.{action}', m,
              {'user': m.user.username, 'project': m.project.code}, request)
        messages.success(request, 'تم تحديث العضوية.')
        return redirect('dalal_id:admin_memberships')
    memberships = (Membership.objects.select_related('user', 'project')
                   .order_by('-joined_at')[:300])
    return render(request, 'dalal_id/admin/memberships.html',
                  {'memberships': memberships})


@super_admin_required
def admin_join_requests(request):
    if request.method == 'POST':
        action = request.POST.get('action')
        jr = get_object_or_404(JoinRequest, pk=request.POST.get('request_id'))
        if action == 'approve' and jr.status == JoinRequest.STATUS_PENDING:
            jr.status = JoinRequest.STATUS_APPROVED
            jr.reviewed_by = request.user
            jr.reviewed_at = timezone.now()
            jr.save(update_fields=['status', 'reviewed_by', 'reviewed_at'])
            Membership.objects.get_or_create(
                user=jr.user, project=jr.project,
                defaults={'role': Membership.ROLE_MEMBER})
            audit(request.user, 'join.approved', jr.project,
                  {'user': jr.user.username}, request)
            messages.success(request, 'تمت الموافقة على الطلب.')
        elif action == 'reject' and jr.status == JoinRequest.STATUS_PENDING:
            jr.status = JoinRequest.STATUS_REJECTED
            jr.reviewed_by = request.user
            jr.reviewed_at = timezone.now()
            jr.save(update_fields=['status', 'reviewed_by', 'reviewed_at'])
            audit(request.user, 'join.rejected', jr.project,
                  {'user': jr.user.username}, request)
            messages.info(request, 'تم رفض الطلب.')
        return redirect('dalal_id:admin_join_requests')
    pending = JoinRequest.objects.filter(status='pending').select_related(
        'user', 'project')
    decided = JoinRequest.objects.exclude(status='pending').select_related(
        'user', 'project')[:100]
    return render(request, 'dalal_id/admin/join_requests.html',
                  {'pending': pending, 'decided': decided})


@super_admin_required
def admin_audit(request):
    logs = IdAuditLog.objects.select_related('actor')[:300]
    return render(request, 'dalal_id/admin/audit.html', {'logs': logs})


@super_admin_required
def admin_logins(request):
    events = LoginEvent.objects.select_related('user')[:300]
    return render(request, 'dalal_id/admin/logins.html', {'events': events})


# ---------- واجهات API خفيفة للمشاريع ----------

@login_required
def api_my_projects(request):
    """GET /id/api/my-projects/ — عضويات المستخدم الحالية (للمشاريع)."""
    return JsonResponse({
        'projects': [
            {'code': p.code, 'name': p.name, 'name_en': p.name_en,
             'url_prefix': p.url_prefix, 'icon': p.icon}
            for p in user_projects(request.user)
        ],
        'is_platform_admin': request.user.is_superuser,
    })


def api_project_access(request, code):
    """GET /id/api/access/<code>/ — هل للمستخدم وصول للمشروع؟"""
    project = get_object_or_404(Project, code=code, is_active=True)
    user = request.user
    return JsonResponse({
        'project': project.code,
        'authenticated': bool(user.is_authenticated),
        'is_member': is_project_member(user, project) if user.is_authenticated else False,
        'is_project_admin': (user.is_superuser or
                             is_project_admin(user, project)) if user.is_authenticated else False,
        'requires_membership': project.requires_membership,
    })
