"""Office work inbox (صندوق وارد المكتب).

Office-scoped task queue built on the existing Task model:
- office-level isolation, mirroring the CRM lead pipeline in crm_api.py
- assignment / self-claim of tasks to office members
- status transitions through the model helpers (start/complete/cancel)
- inbox tabs (all / mine / unassigned / overdue) with counts
- creating a task straight from a messenger conversation

JSON endpoints under /api/office/inbox/ and /api/office/tasks/ ;
UI at /dashboard/office/inbox/.
"""
import json
from datetime import datetime, time

from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db.models import Case, F, IntegerField, Prefetch, Q, Value, When
from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone
from django.utils.dateparse import parse_date, parse_datetime
from django.views.decorators.http import require_GET, require_http_methods

from .chat_views import _get_conversation_or_404
from .models import Broker, Subtask, Task

PRIORITY_WEIGHT = Case(
    When(priority=Task.PRIORITY_URGENT, then=Value(0)),
    When(priority=Task.PRIORITY_HIGH, then=Value(1)),
    When(priority=Task.PRIORITY_MEDIUM, then=Value(2)),
    When(priority=Task.PRIORITY_LOW, then=Value(3)),
    default=Value(4),
    output_field=IntegerField(),
)


def _error(msg, status=400):
    return JsonResponse({'success': False, 'error': msg}, status=status)


def _json_body(request):
    if request.content_type == 'application/json':
        try:
            return json.loads(request.body or '{}')
        except json.JSONDecodeError:
            return None
    return request.POST.dict()


def _broker_of(user):
    return Broker.objects.filter(user=user).select_related('office').first()


def _office_scope(user):
    """Return (office, is_manager, tasks_qs) or None when the user has no office."""
    if user.is_superuser:
        return None, True, Task.objects.all()
    broker = _broker_of(user)
    if not broker or not broker.office_id:
        return None
    is_manager = broker.role in (Broker.ROLE_ADMIN, Broker.ROLE_MAIN)
    qs = Task.objects.filter(office_id=broker.office_id)
    if not is_manager:
        # sub-brokers see only the tasks assigned to or created by them
        qs = qs.filter(Q(assigned_to=user) | Q(created_by=user))
    return broker.office, is_manager, qs


def _office_members(office):
    """Assignable users: the active brokers of this office plus its owner."""
    if office is None:
        return []
    ids = list(Broker.objects.filter(office=office, is_active=True)
               .values_list('user_id', flat=True))
    if office.owner_id and office.owner_id not in ids:
        ids.append(office.owner_id)
    return list(User.objects.filter(id__in=ids, is_active=True).order_by('username'))


def _user_name(user):
    if user is None:
        return ''
    return user.first_name or user.username


def _task_for_user(user, task_id):
    """Fetch a task honouring office isolation. Returns (task, error)."""
    scope = _office_scope(user)
    if scope is None:
        return None, _error('حسابك غير مرتبط بمكتب', 403)
    _office, _is_manager, qs = scope
    task = qs.filter(pk=task_id).first()
    if task is None:
        # 404 rather than 403: another office's task must not be confirmed to exist
        return None, _error('غير موجود', 404)
    return task, None


def _prefetched(qs):
    return (qs.select_related('office', 'assigned_to', 'created_by', 'assigned_by',
                              'origin_conversation')
            .annotate(_priority_weight=PRIORITY_WEIGHT)
            .order_by('_priority_weight', F('due_date').asc(nulls_last=True), '-created_at')
            .prefetch_related(Prefetch(
                'subtasks',
                queryset=Subtask.objects.only('id', 'status', 'order', 'title'),
                to_attr='inbox_subtasks')))


def _parse_due(value):
    """Parse ISO datetime, 'YYYY-MM-DD HH:MM' or a plain date into an aware datetime."""
    if not value:
        return None
    raw = str(value).strip()
    parsed = parse_datetime(raw.replace(' ', 'T'))
    if parsed is None:
        day = parse_date(raw)
        if day is None:
            raise ValueError('unparseable due date')
        parsed = datetime.combine(day, time(23, 59))
    if timezone.is_naive(parsed):
        parsed = timezone.make_aware(parsed, timezone.get_current_timezone())
    return parsed


def _subtask_counts(task):
    """Prefer the prefetched list so the inbox feed costs one query, not three per row."""
    subs = getattr(task, 'inbox_subtasks', None)
    if subs is None:
        return task.subtasks.count(), task.subtasks.filter(status=Subtask.STATUS_COMPLETED).count()
    return len(subs), sum(1 for s in subs if s.status == Subtask.STATUS_COMPLETED)


def _serialize_task(task, for_user, is_manager):
    total, done = _subtask_counts(task)
    can_edit = bool(is_manager) or task.created_by_id == for_user.pk or task.assigned_to_id == for_user.pk
    return {
        'id': task.pk,
        'title': task.title,
        'description': task.description or '',
        'status': task.status,
        'status_display': task.get_status_display(),
        'priority': task.priority,
        'priority_display': task.get_priority_display(),
        'category': task.category,
        'category_display': task.get_category_display(),
        'office_id': task.office_id,
        'office_name': task.office.name if task.office_id and task.office else '',
        'assigned_to': task.assigned_to_id,
        'assigned_to_name': _user_name(task.assigned_to),
        'assigned_by': task.assigned_by_id,
        'assigned_by_name': _user_name(task.assigned_by),
        'created_by': task.created_by_id,
        'created_by_name': _user_name(task.created_by),
        'due_date': task.due_date.isoformat() if task.due_date else None,
        'due_date_display': (timezone.localtime(task.due_date).strftime('%d/%m/%Y %H:%M')
                             if task.due_date else ''),
        'is_overdue': task.is_overdue(),
        'days_until_due': task.get_days_until_due(),
        'progress': int((done / total) * 100) if total else (100 if task.status == Task.STATUS_COMPLETED else 0),
        'subtasks_total': total,
        'subtasks_done': done,
        'origin_conversation': (str(task.origin_conversation.conversation_id)
                                if task.origin_conversation_id and task.origin_conversation else None),
        'created_at': task.created_at.isoformat(),
        'updated_at': task.updated_at.isoformat(),
        'can_edit': can_edit,
        'can_assign': bool(is_manager),
    }


def _apply_filters(qs, params, user):
    view = params.get('view', 'all')
    if view == 'mine':
        qs = qs.filter(assigned_to=user)
    elif view == 'unassigned':
        qs = qs.filter(assigned_to__isnull=True)
    elif view == 'overdue':
        qs = qs.filter(due_date__lt=timezone.now()).exclude(status=Task.STATUS_COMPLETED)

    for field, key in (('status', 'status'), ('priority', 'priority'), ('category', 'category')):
        value = params.get(key)
        if value:
            qs = qs.filter(**{field: value})
    q = (params.get('q') or '').strip()
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(description__icontains=q))
    return qs


@login_required
@require_GET
def office_inbox_api(request):
    scope = _office_scope(request.user)
    if scope is None:
        return _error('حسابك غير مرتبط بمكتب', 403)
    office, is_manager, qs = scope
    now = timezone.now()
    open_qs = qs.exclude(status=Task.STATUS_COMPLETED)

    tasks = _prefetched(_apply_filters(qs, request.GET, request.user))[:200]
    return JsonResponse({
        'success': True,
        'office': {'id': office.pk, 'name': office.name} if office else None,
        'is_manager': is_manager,
        'counts': {
            'all': qs.count(),
            'mine': open_qs.filter(assigned_to=request.user).count(),
            'unassigned': open_qs.filter(assigned_to__isnull=True).count(),
            'overdue': open_qs.filter(due_date__lt=now).count(),
            'completed_today': qs.filter(status=Task.STATUS_COMPLETED,
                                         completed_at__date=now.date()).count(),
        },
        'members': [{'id': m.pk, 'name': _user_name(m), 'username': m.username}
                    for m in _office_members(office)],
        'tasks': [_serialize_task(t, request.user, is_manager) for t in tasks],
        'statuses': [{'value': v, 'label': l} for v, l in Task.STATUS_CHOICES],
        'priorities': [{'value': v, 'label': l} for v, l in Task.PRIORITY_CHOICES],
        'categories': [{'value': v, 'label': l} for v, l in Task.CATEGORY_CHOICES],
    })


@login_required
@require_http_methods(['POST'])
def office_task_create_api(request):
    scope = _office_scope(request.user)
    if scope is None:
        return _error('حسابك غير مرتبط بمكتب', 403)
    body = _json_body(request)
    if body is None:
        return _error('ملف الطلب غير صالح')

    title = (body.get('title') or '').strip()
    if not title:
        return _error('عنوان المهمة مطلوب')

    office, is_manager, _ = scope
    assignee = None
    raw_assignee = body.get('assigned_to')
    if raw_assignee not in (None, '', 'null', 0, '0'):
        assignee = User.objects.filter(pk=raw_assignee, is_active=True).first()
        if assignee is None:
            return _error('المستخدم غير موجود', 404)
        if not is_manager and assignee.pk != request.user.pk:
            return _error('يمكنك إسناد المهمة لنفسك فقط', 403)
        if office is not None and assignee.pk not in {m.pk for m in _office_members(office)}:
            return _error('المستخدم لا ينتمي إلى هذا المكتب', 403)

    conversation = None
    if body.get('conversation_id'):
        conversation = _get_conversation_or_404(body['conversation_id'], request.user)
        if conversation is None:
            return _error('المحادثة غير موجودة أو لست مشاراً فيها', 404)

    try:
        due_date = _parse_due(body.get('due_date'))
    except ValueError:
        return _error('تاريخ الاستحقاق غير صالح')

    if office is None and assignee is not None:
        broker = _broker_of(assignee)
        office = broker.office if broker else None

    task = Task.objects.create(
        title=title[:200],
        description=(body.get('description') or '').strip(),
        status=Task.STATUS_PENDING,
        priority=body.get('priority') if body.get('priority') in dict(Task.PRIORITY_CHOICES) else Task.PRIORITY_MEDIUM,
        category=body.get('category') if body.get('category') in dict(Task.CATEGORY_CHOICES) else Task.CATEGORY_GENERAL,
        assigned_to=assignee,
        assigned_by=request.user if assignee is not None else None,
        created_by=request.user,
        office=office,
        due_date=due_date,
        origin_conversation=conversation,
    )
    return JsonResponse({'success': True,
                         'task': _serialize_task(task, request.user, is_manager)}, status=201)


@login_required
@require_http_methods(['POST'])
def office_task_assign_api(request, task_id):
    task, err = _task_for_user(request.user, task_id)
    if err:
        return err
    office, is_manager, _ = _office_scope(request.user)
    body = _json_body(request) or {}
    raw = body.get('assigned_to')

    if raw in (None, '', 'null', 0, '0'):
        if not is_manager:
            return _error('إلغاء الإسناد متاح لمدير المكتب فقط', 403)
        task.assigned_to = None
    else:
        target = User.objects.filter(pk=raw, is_active=True).first()
        if target is None:
            return _error('المستخدم غير موجود', 404)
        if not is_manager and target.pk != request.user.pk:
            return _error('يمكنك إسناد المهمة لنفسك فقط', 403)
        if office is not None and target.pk not in {m.pk for m in _office_members(office)}:
            return _error('المستخدم لا ينتمي إلى هذا المكتب', 403)
        task.assigned_to = target

    task.assigned_by = request.user
    task.save(update_fields=['assigned_to', 'assigned_by', 'updated_at'])
    return JsonResponse({'success': True, 'task': _serialize_task(task, request.user, is_manager)})


@login_required
@require_http_methods(['POST'])
def office_task_status_api(request, task_id):
    task, err = _task_for_user(request.user, task_id)
    if err:
        return err
    body = _json_body(request) or {}
    new_status = body.get('status')
    if new_status not in dict(Task.STATUS_CHOICES):
        return _error('حالة غير معروفة')

    office, is_manager, _ = _office_scope(request.user)
    data = _serialize_task(task, request.user, is_manager)
    if not data['can_edit']:
        return _error('لا يمكنك تحديث هذه المهمة', 403)
    if new_status == task.status:
        return JsonResponse({'success': True, 'task': data})

    if new_status == Task.STATUS_IN_PROGRESS:
        task.start()
        if task.status != Task.STATUS_IN_PROGRESS:
            # start() only moves pending tasks; honour an explicit move from on_hold/cancelled
            task.status = Task.STATUS_IN_PROGRESS
            if task.started_at is None:
                task.started_at = timezone.now()
            task.save(update_fields=['status', 'started_at', 'updated_at'])
    elif new_status == Task.STATUS_COMPLETED:
        task.complete()
    elif new_status == Task.STATUS_CANCELLED:
        task.cancel()
    else:
        task.status = new_status
        task.save(update_fields=['status', 'updated_at'])

    task.refresh_from_db()
    return JsonResponse({'success': True,
                         'task': _serialize_task(task, request.user, is_manager)})


@login_required
@require_http_methods(['GET'])
def office_task_detail_api(request, task_id):
    task, err = _task_for_user(request.user, task_id)
    if err:
        return err
    office, is_manager, _ = _office_scope(request.user)
    data = _serialize_task(task, request.user, is_manager)
    data['subtasks'] = [{'id': s.pk, 'title': s.title, 'status': s.status, 'order': s.order,
                         'due_date': s.due_date.isoformat() if s.due_date else None}
                        for s in task.subtasks.order_by('order', 'id')]
    return JsonResponse({'success': True, 'task': data})


@login_required
@require_GET
def office_inbox_members_api(request):
    scope = _office_scope(request.user)
    if scope is None:
        return _error('حسابك غير مرتبط بمكتب', 403)
    office, is_manager, _ = scope
    return JsonResponse({
        'success': True,
        'is_manager': is_manager,
        'members': [{'id': m.pk, 'name': _user_name(m), 'username': m.username}
                    for m in _office_members(office)],
    })


@login_required
@require_GET
def office_inbox_page(request):
    """Office inbox screen; the list itself is loaded from /api/office/inbox/."""
    scope = _office_scope(request.user)
    if scope is None:
        return render(request, 'properties/office_inbox.html',
                      {'no_office': True, 'active_menu': 'office_inbox'})
    office, is_manager, _ = scope
    return render(request, 'properties/office_inbox.html', {
        'office_name': office.name if office else '',
        'is_manager': is_manager,
        'active_menu': 'office_inbox',
    })
