"""
Office mini-CRM API (Phase 3).

Extends CRMContact with a lead pipeline scoped per office:
- office-level data isolation (a lead is visible only inside its office)
- lead statuses, employee assignment/reassignment, interest score
- internal staff-only notes (never exposed to the conversation)
- action timeline (CRMLeadActivity)
- office dashboard stats + overdue follow-ups

JSON endpoints under /api/office/crm/ ; UI at /dashboard/office/crm/.
"""
import json
import logging

from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_http_methods

from .models import (
    Broker, Conversation, CRMContact, CRMLeadActivity, CRMInternalNote, Office,
)

logger = logging.getLogger(__name__)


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
    return Broker.objects.filter(user=user).first()


def _office_scope(user):
    """Return (office, is_office_manager, qs_base) or None if no access."""
    if user.is_superuser:
        return None, True, CRMContact.objects.all()
    broker = _broker_of(user)
    if not broker or not broker.office_id:
        return None
    is_manager = broker.role in (Broker.ROLE_ADMIN, Broker.ROLE_MAIN)
    qs = CRMContact.objects.filter(office_id=broker.office_id)
    if not is_manager:
        # sub-brokers see only leads assigned to or created by them
        qs = qs.filter(assigned_to=user) | qs.filter(created_by=user)
        qs = qs.distinct()
    return broker.office, is_manager, qs


def _contact_for_user(user, contact_id):
    """Fetch a contact honoring office isolation. Returns (contact, error)."""
    scope = _office_scope(user)
    if scope is None:
        return None, _error('حسابك غير مرتبط بمكتب', 403)
    office, is_manager, qs = scope
    contact = qs.filter(pk=contact_id).first()
    if contact is None:
        # 404 rather than 403: another office's lead must not be confirmed to exist
        return None, _error('غير موجود', 404)
    return contact, None


def _serialize_contact(c, with_details=False):
    data = {
        'id': c.pk,
        'name': c.name,
        'phone': c.phone or '',
        'email': c.email or '',
        'lead_status': c.lead_status,
        'lead_status_display': c.get_lead_status_display(),
        'stage': c.stage,
        'priority': c.priority,
        'source': c.source or '',
        'interest_score': c.interest_score,
        'assigned_to': c.assigned_to_id,
        'assigned_to_name': c.assigned_to.username if c.assigned_to else '',
        # the chat UI links by Conversation's UUID, not by the integer FK value
        'conversation_id': (str(c.conversation.conversation_id)
                            if c.conversation_id and c.conversation else None),
        'user_id': c.user_id,
        'next_followup': c.next_followup.isoformat() if c.next_followup else None,
        'created_at': c.created_at.isoformat(),
        'updated_at': c.updated_at.isoformat(),
    }
    if with_details:
        data['notes'] = c.notes or ''
        data['value'] = str(c.value)
        data['properties_interested'] = list(c.properties_interested.values_list('id', flat=True))
    return data


@login_required
@require_http_methods(['GET', 'POST'])
def crm_leads(request):
    scope = _office_scope(request.user)
    if scope is None:
        return _error('حسابك غير مرتبط بمكتب', 403)
    office, is_manager, qs = scope

    if request.method == 'GET':
        status_f = request.GET.get('lead_status')
        assigned_f = request.GET.get('assigned_to')
        q = (request.GET.get('q') or '').strip()
        if status_f:
            qs = qs.filter(lead_status=status_f)
        if assigned_f:
            qs = qs.filter(assigned_to_id=assigned_f)
        if q:
            qs = qs.filter(name__icontains=q)
        contacts = qs.select_related('assigned_to', 'conversation').order_by('-updated_at')[:200]
        return JsonResponse({
            'success': True,
            'office': {'id': office.pk, 'name': office.name} if office else None,
            'is_manager': is_manager,
            'results': [_serialize_contact(c) for c in contacts],
        })

    data = _json_body(request)
    if data is None:
        return _error('JSON غير صالح')
    name = (data.get('name') or '').strip()
    if not name:
        return _error('الاسم مطلوب')

    assigned_to = None
    if data.get('assigned_to'):
        target = User.objects.filter(pk=data['assigned_to']).first()
        if not target:
            return _error('الموظف غير موجود')
        if office and not is_manager and target != request.user:
            return _error('لا يمكنك إسناد lead لموظف آخر')
        if office and target.pk != request.user.pk:
            tb = Broker.objects.filter(user=target, office=office).first()
            if tb is None and not target.is_superuser:
                return _error('الموظف غير تابع للمكتب', 400)
        assigned_to = target

    conversation = None
    # CRMContact.conversation is an integer FK; clients identify conversations by UUID.
    if data.get('conversation_id'):
        conversation = Conversation.objects.filter(
            conversation_id=data['conversation_id']).first()
        if conversation is None:
            return _error('المحادثة غير موجودة')

    contact = CRMContact.objects.create(
        name=name,
        email=(data.get('email') or '').strip() or f'lead-{timezone.now():%Y%m%d%H%M%S%f}@local.invalid',
        phone=(data.get('phone') or '').strip(),
        office=office,
        lead_status=data.get('lead_status') if data.get('lead_status') in dict(CRMContact.LEAD_STATUSES) else 'new',
        source=data.get('source') or None,
        priority=data.get('priority') if data.get('priority') in dict(CRMContact.PRIORITIES) else 'warm',
        interest_score=int(data.get('interest_score') or 0),
        assigned_to=assigned_to or (None if is_manager else request.user),
        created_by=request.user,
        user=User.objects.filter(pk=data.get('user_id')).first() if data.get('user_id') else None,
        conversation=conversation,
    )
    CRMLeadActivity.objects.create(
        contact=contact, action='created', actor=request.user,
        description='تم إنشاء الـ lead')
    return JsonResponse({'success': True, 'contact': _serialize_contact(contact)}, status=201)


@login_required
@require_http_methods(['GET', 'PATCH'])
def crm_lead_detail(request, contact_id):
    contact, err = _contact_for_user(request.user, contact_id)
    if err:
        return err

    if request.method == 'GET':
        return JsonResponse({'success': True,
                             'contact': _serialize_contact(contact, with_details=True)})

    data = _json_body(request)
    if data is None:
        return _error('JSON غير صالح')
    office = contact.office
    scope = _office_scope(request.user)
    is_manager = office is None or (scope is not None and scope[1])

    changed = []
    if 'lead_status' in data and data['lead_status'] != contact.lead_status:
        if data['lead_status'] not in dict(CRMContact.LEAD_STATUSES):
            return _error('حالة غير صالحة')
        old = contact.lead_status
        contact.lead_status = data['lead_status']
        if data['lead_status'] == 'won':
            contact.is_converted = True
            contact.conversion_date = timezone.now()
        contact.save(update_fields=['lead_status', 'is_converted', 'conversion_date', 'updated_at'])
        CRMLeadActivity.objects.create(
            contact=contact, action='status_change', actor=request.user,
            description=f'تغيّرت الحالة من {old} إلى {data["lead_status"]}',
            metadata={'old': old, 'new': data['lead_status']})
        changed.append('lead_status')

    if 'assigned_to' in data:
        target = User.objects.filter(pk=data['assigned_to']).first() if data['assigned_to'] else None
        if data['assigned_to'] and target is None:
            return _error('الموظف غير موجود')
        if not is_manager:
            return _error('إعادة الإسناد متاحة لمديري المكتب فقط', 403)
        if office and target and target.pk != request.user.pk:
            tb = Broker.objects.filter(user=target, office=office).first()
            if tb is None and not target.is_superuser:
                return _error('الموظف غير تابع للمكتب', 400)
        old_assignee = contact.assigned_to
        contact.assigned_to = target
        contact.save(update_fields=['assigned_to', 'updated_at'])
        CRMLeadActivity.objects.create(
            contact=contact, action='assignment', actor=request.user,
            description=f'تم إسناد الـ lead إلى {target.username if target else "(بدون مسؤول)"}',
            metadata={'old': old_assignee.username if old_assignee else None,
                      'new': target.username if target else None})
        changed.append('assigned_to')

    for field, clean in (
            ('interest_score', lambda v: max(0, min(100, int(v)))),
            ('priority', lambda v: v if v in dict(CRMContact.PRIORITIES) else None),
            ('source', lambda v: v if v in dict(CRMContact.SOURCES) else None),
            ('name', lambda v: (v or '').strip() or None),
            ('phone', lambda v: (v or '').strip()),
    ):
        if field in data:
            val = clean(data[field])
            if val is None and field in ('priority', 'source', 'name'):
                return _error(f'قيمة غير صالحة: {field}')
            setattr(contact, field, val)
            changed.append(field)

    if 'next_followup' in data:
        contact.next_followup = None
        if data['next_followup']:
            try:
                contact.next_followup = timezone.parse(data['next_followup'])
            except (ValueError, TypeError):
                return _error('تاريخ المتابعة غير صالح')
            contact.followup_reminded_at = None
        changed.append('next_followup')

    if changed:
        contact.save()
        if 'interest_score' in changed or 'next_followup' in changed:
            CRMLeadActivity.objects.create(
                contact=contact, action='followup' if 'next_followup' in changed else 'other',
                actor=request.user,
                description='تحديث: ' + ', '.join(changed))
    return JsonResponse({'success': True, 'contact': _serialize_contact(contact, with_details=True)})


@login_required
@require_http_methods(['GET', 'POST'])
def crm_lead_notes(request, contact_id):
    contact, err = _contact_for_user(request.user, contact_id)
    if err:
        return err
    if request.method == 'GET':
        notes = contact.internal_notes.select_related('author').all()[:100]
        return JsonResponse({'success': True, 'results': [
            {'id': n.pk, 'text': n.text,
             'author': n.author.username if n.author else '',
             'created_at': n.created_at.isoformat()} for n in notes]})
    data = _json_body(request)
    text = (data.get('text') or '').strip() if data is not None else ''
    if not text:
        return _error('نص الملاحظة مطلوب')
    note = CRMInternalNote.objects.create(contact=contact, author=request.user, text=text)
    CRMLeadActivity.objects.create(
        contact=contact, action='note', actor=request.user,
        description='أُضيفت ملاحظة داخلية')
    return JsonResponse({'success': True, 'note': {
        'id': note.pk, 'text': note.text,
        'author': request.user.username,
        'created_at': note.created_at.isoformat()}}, status=201)


@login_required
@require_GET
def crm_lead_activity(request, contact_id):
    contact, err = _contact_for_user(request.user, contact_id)
    if err:
        return err
    events = contact.activities.select_related('actor').all()[:200]
    return JsonResponse({'success': True, 'results': [
        {'id': a.pk, 'action': a.action, 'action_display': a.get_action_display(),
         'description': a.description,
         'actor': a.actor.username if a.actor else '',
         'created_at': a.created_at.isoformat()} for a in events]})


@login_required
@require_GET
def crm_office_leads_summary(request):
    """Office dashboard: counts per status, per-employee load, overdue leads."""
    scope = _office_scope(request.user)
    if scope is None:
        return _error('حسابك غير مرتبط بمكتب', 403)
    office, is_manager, qs = scope

    statuses = []
    for key, label in CRMContact.LEAD_STATUSES:
        statuses.append({'status': key, 'label': label, 'count': qs.filter(lead_status=key).count()})

    total = qs.count()
    won = qs.filter(lead_status='won').count()
    now = timezone.now()
    overdue = qs.filter(next_followup__lt=now).count()

    employees = []
    if office:
        from django.db.models import Count
        rows = (qs.exclude(assigned_to__isnull=True)
                .values('assigned_to__id', 'assigned_to__username')
                .annotate(cnt=Count('id'))
                .order_by('-cnt')[:20])
        employees = [{'user_id': r['assigned_to__id'],
                      'username': r['assigned_to__username'],
                      'leads': r['cnt']} for r in rows]

    return JsonResponse({
        'success': True,
        'office': {'id': office.pk, 'name': office.name} if office else None,
        'summary': {'total': total, 'won': won,
                    'conversion_rate': round(100.0 * won / total, 1) if total else 0,
                    'overdue_followups': overdue},
        'statuses': statuses,
        'employees': employees,
    })


@login_required
@require_GET
def crm_office_messaging_stats(request):
    """Office messaging stats (Phase 4): first response, answered %, late, employees."""
    scope = _office_scope(request.user)
    if scope is None:
        return _error('حسابك غير مرتبط بمكتب', 403)
    office, is_manager, _qs = scope
    if not is_manager:
        return _error('الإحصائيات متاحة لمديري المكتب فقط', 403)

    from . import messaging_stats
    conv_ids = messaging_stats.office_conversation_ids(office) if office else None
    since = None
    if request.GET.get('since'):
        try:
            since = timezone.parse(request.GET['since'])
        except (ValueError, TypeError):
            return _error('تاريخ since غير صالح')

    stats = messaging_stats.compute_conversation_stats(conversation_ids=conv_ids, since=since)
    employees = messaging_stats.employee_performance(conversation_ids=conv_ids, since=since)
    names = User.objects.filter(pk__in=[e['user_id'] for e in employees]) \
        .values_list('pk', 'username')
    name_map = dict(names)
    for e in employees:
        e['username'] = name_map.get(e['user_id'], '')

    return JsonResponse({
        'success': True,
        'office': {'id': office.pk, 'name': office.name} if office else None,
        'summary': stats['summary'],
        'employees': employees,
    })


@login_required
@require_GET
def crm_office_dashboard_page(request):
    return render(request, 'properties/crm_office.html', {
        'lead_statuses': [{'key': k, 'label': v} for k, v in CRMContact.LEAD_STATUSES],
    })
