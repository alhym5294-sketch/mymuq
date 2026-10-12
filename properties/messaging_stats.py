"""
Messaging statistics (Phase 4), computed from real ChatMessage events.

Excludes system/deleted/recalled messages and never counts a sender replying
to themselves. Timezone-aware; optionally working-hours aware: messages that
arrive outside working hours are measured from the next working moment.

Metrics:
- first response time per conversation (avg over answered ones)
- answered percentage (conversations that received a reply from another sender)
- late conversations (last inbound message still unanswered after the threshold)
- per-employee performance (who answered, how fast)
"""
from collections import defaultdict
from datetime import timedelta

from django.utils import timezone

from .models import ChatMessage, Conversation


def _non_system_messages(conversation_pks):
    """Messages for the given Conversation int PKs, oldest first.

    System, deleted and recalled rows carry no response-time meaning, so they are
    excluded before any grouping.
    """
    return (ChatMessage.objects
            .filter(conversation_id__in=list(conversation_pks),
                    is_deleted=False, is_recalled=False)
            .exclude(message_type='system')
            .order_by('conversation_id', 'created_at'))


def _next_working_moment(dt, work_start, work_end):
    """Clamp a datetime forward to the next working hour if it is outside."""
    if dt is None or work_start is None or work_end is None:
        return dt
    local = timezone.localtime(dt)
    if work_start <= local.hour < work_end:
        return dt
    if local.hour >= work_end:
        local = local + timedelta(days=1)
    # local is still aware here; make_aware would raise, so drop tzinfo first.
    naive = local.replace(hour=work_start, minute=0, second=0, microsecond=0,
                          tzinfo=None)
    return timezone.make_aware(naive, timezone.get_current_timezone())


def compute_conversation_stats(conversation_ids=None, since=None,
                               late_threshold_hours=24,
                               working_hours=None):
    """Return list of per-conversation dicts + aggregate summary.

    `conversation_ids` are Conversation.conversation_id UUIDs, but ChatMessage
    joins on the integer FK, so the UUIDs are resolved to PKs before querying.
    """
    qs = Conversation.objects.all()
    if conversation_ids is not None:
        qs = qs.filter(conversation_id__in=[str(c) for c in conversation_ids])
    if since:
        qs = qs.filter(created_at__gte=since)
    convs = [(c.pk, c.conversation_id) for c in qs]
    conv_pks = [pk for pk, _ in convs]

    work_start = work_end = None
    if working_hours:
        work_start, work_end = working_hours  # e.g. (8, 20)

    grouped = defaultdict(list)
    for m in _non_system_messages(conv_pks):
        grouped[m.conversation_id].append(m)

    results = []
    for pk, conv_id in convs:
        msgs = grouped.get(pk, [])
        if not msgs:
            continue
        first = msgs[0]
        effective_first = _next_working_moment(first.created_at, work_start, work_end)
        answer = next((m for m in msgs[1:] if m.sender_id != first.sender_id), None)

        first_response_seconds = None
        answered = answer is not None
        if answered:
            delta = answer.created_at - effective_first
            first_response_seconds = max(0, delta.total_seconds())

        last = msgs[-1]
        # "late" = the other party spoke last and nobody answered for > threshold
        unanswered_age = None
        is_late = False
        if last.sender_id == first.sender_id and len(msgs) >= 1 and answer is None:
            unanswered_age = (timezone.now() - last.created_at).total_seconds()
            is_late = unanswered_age > late_threshold_hours * 3600

        results.append({
            'conversation_id': conv_id,
            'first_message_at': first.created_at,
            'first_sender_id': first.sender_id,
            'answered': answered,
            'first_response_seconds': first_response_seconds,
            'first_responder_id': answer.sender_id if answered else None,
            'message_count': len(msgs),
            'is_late': is_late,
            'unanswered_age_seconds': unanswered_age,
        })

    answered_rows = [r for r in results if r['answered']]
    summary = {
        'conversations': len(results),
        'answered': len(answered_rows),
        'answered_percentage': round(
            100.0 * len(answered_rows) / len(results), 1) if results else 0.0,
        'avg_first_response_seconds': round(
            sum(r['first_response_seconds'] for r in answered_rows)
            / len(answered_rows)) if answered_rows else None,
        'late_conversations': sum(1 for r in results if r['is_late']),
    }
    return {'results': results, 'summary': summary}


def employee_performance(conversation_ids=None, since=None, working_hours=None):
    """Per first-responder: answered count and average first response time."""
    stats = compute_conversation_stats(
        conversation_ids=conversation_ids, since=since,
        working_hours=working_hours)
    by_emp = defaultdict(lambda: {'answered': 0, 'total_seconds': 0})
    for r in stats['results']:
        if r['answered'] and r['first_responder_id']:
            e = by_emp[r['first_responder_id']]
            e['answered'] += 1
            e['total_seconds'] += int(r['first_response_seconds'])

    rows = []
    for user_id, e in by_emp.items():
        rows.append({
            'user_id': user_id,
            'answered_conversations': e['answered'],
            'avg_first_response_seconds': round(e['total_seconds'] / e['answered']),
        })
    rows.sort(key=lambda x: x['avg_first_response_seconds'])
    return rows


def office_conversation_ids(office):
    """Conversations where any participant belongs to the given office."""
    if office is None:
        return None
    broker_user_ids = list(office.brokers.values_list('user_id', flat=True))
    if not broker_user_ids:
        return []
    return list(
        Conversation.objects
        .filter(participants__id__in=broker_user_ids)
        .values_list('conversation_id', flat=True)
        .distinct())
