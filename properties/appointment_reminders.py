"""تذكيرات المواعيد — تفعيل الحقول الموجودة فعلاً بلا مُرسِل.

نفس حقول ``reminder_sent`` / ``reminder_minutes_before`` كانت موجودة على
Appointment و BrokerAppointment و ServiceBooking دون أي كود يقرأها.
هنا منطق إرسال واحد مشترك: مطالبة ذرّية (atomic claim) قبل الإرسال حتى لا
يرسل عاملان مكرراً، ثم إشعار عبر ``notification_system.notify_user``
(المالك: جلسة إصلاح الإشعارات — نبني فوقه ولا نعيد تنفيذه).

JSON API تحت /api/appointments/ والمهمة الدورية:
    python manage.py process_appointment_reminders
"""

import logging
from datetime import timedelta

from django.conf import settings
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_GET, require_http_methods

from .models import Appointment, BrokerAppointment, ServiceBooking

logger = logging.getLogger('properties')

ACTIVE_STATUSES = ('pending', 'confirmed')
MIN_REMINDER_MINUTES = 5
MAX_REMINDER_MINUTES = 3 * 24 * 60
# لا نتتبّع مواعيد أبعد من هذه النافذة في كل دورة (خصم فهارس التاريخ)
LOOKAHEAD_DAYS = 7
# بعد بدء الموعد بهذه المدة يتحوّل التذكير إلى بلا معنى
CATCHUP_GRACE = timedelta(minutes=30)


def _start_dt(date_obj, time_obj):
    naive = timezone.datetime.combine(date_obj, time_obj)
    return timezone.make_aware(naive, timezone.get_current_timezone())


def appointment_start(instance):
    if isinstance(instance, ServiceBooking):
        return _start_dt(instance.booking_date, instance.booking_time)
    return _start_dt(instance.appointment_date, instance.appointment_time)


def reminder_due_at(instance):
    if isinstance(instance, ServiceBooking):
        minutes = getattr(settings, 'SERVICE_BOOKING_REMINDER_MINUTES', 60)
    else:
        minutes = instance.reminder_minutes_before or 60
    minutes = max(MIN_REMINDER_MINUTES, min(int(minutes), MAX_REMINDER_MINUTES))
    return appointment_start(instance) - timedelta(minutes=minutes)


def _claim(model_cls, pk):
    """Atomic pending->claimed flip. True only for the winning worker."""
    return model_cls.objects.filter(pk=pk, reminder_sent=False).update(
        reminder_sent=True) > 0


def _release(model_cls, pk, persisted_checks=()):
    """Un-claim on dispatch failure so the next run retries.

    ``persisted_checks`` is a list of (user_id, event, meta_key, meta_id); if a
    recipient row already exists for any of them the reminder DID land and the
    claim must stay — un-claiming there would duplicate the reminder next run.
    """
    if persisted_checks:
        from .models import Notification
        for user_id, event, meta_key, meta_id in persisted_checks:
            if Notification.objects.filter(
                    recipients__user_id=user_id,
                    metadata__event=event,
                    **{f'metadata__{meta_key}': meta_id}).exists():
                return
    model_cls.objects.filter(pk=pk, reminder_sent=True).update(reminder_sent=False)


def _notify(user, event_kind, title, body, link, dedupe_key, metadata):
    from .notification_system import notify_user
    return notify_user(user, event_kind, title, body, link=link,
                       metadata=metadata, dedupe_key=dedupe_key)


def _send_appointment_reminder(appointment):
    body = (f'موعدك "{appointment.get_appointment_type_display()}" '
            f'يوم {appointment.appointment_date} الساعة '
            f'{appointment.appointment_time.strftime("%H:%M")}'
            + (f' — {appointment.location}' if appointment.location else ''))
    _notify(
        appointment.user, 'appointment', 'تذكير بموعد قادم', body,
        link='/dashboard/appointments/',
        dedupe_key=f'notif:dedup:appt:{appointment.pk}:remind',
        metadata={'appointment_id': appointment.pk, 'event': 'appointment_reminder'},
    )


def process_appointment_reminders(limit=50):
    """Send due reminders for Appointment rows. Returns count claimed."""
    today = timezone.now().date()
    due_count = 0
    qs = Appointment.objects.filter(
        status__in=ACTIVE_STATUSES,
        reminder_sent=False,
        appointment_date__gte=today,
        appointment_date__lte=today + timedelta(days=LOOKAHEAD_DAYS),
    ).select_related('user')[:limit]

    for appointment in qs:
        now = timezone.now()
        if now < reminder_due_at(appointment):
            continue
        if now > appointment_start(appointment) + CATCHUP_GRACE:
            continue
        if not _claim(Appointment, appointment.pk):
            continue
        try:
            _send_appointment_reminder(appointment)
            due_count += 1
        except Exception as exc:
            logger.error('Appointment reminder %s failed: %s', appointment.pk, exc)
            _release(Appointment, appointment.pk,
                     [(appointment.user_id, 'appointment_reminder',
                       'appointment_id', appointment.pk)])
    return due_count


def _send_broker_appointment_reminder(ba):
    title = 'تذكير بموعد قادم'
    when = (f'يوم {ba.appointment_date} الساعة '
            f'{ba.appointment_time.strftime("%H:%M")}')
    type_name = ba.get_appointment_type_display()
    broker_user = ba.broker.user if ba.broker_id else None
    results = []
    if ba.user_id:
        results.append(_notify(
            ba.user, 'appointment', title,
            f'موعدك مع الدلال "{type_name}" {when}',
            link='/dashboard/appointments/',
            dedupe_key=f'notif:dedup:brokerappt:{ba.pk}:client',
            metadata={'broker_appointment_id': ba.pk, 'event': 'appointment_reminder'},
        ))
    if broker_user:
        results.append(_notify(
            broker_user, 'appointment', title,
            f'موعدك مع العميل {ba.user.username if ba.user_id else ""} '
            f'({type_name}) {when}',
            link='/dashboard/appointments/',
            dedupe_key=f'notif:dedup:brokerappt:{ba.pk}:broker',
            metadata={'broker_appointment_id': ba.pk, 'event': 'appointment_reminder'},
        ))
    return any(bool(r) for r in results)


def process_broker_appointment_reminders(limit=50):
    today = timezone.now().date()
    sent = 0
    qs = BrokerAppointment.objects.filter(
        status__in=ACTIVE_STATUSES,
        reminder_sent=False,
        appointment_date__gte=today,
        appointment_date__lte=today + timedelta(days=LOOKAHEAD_DAYS),
    ).select_related('user', 'broker', 'broker__user')[:limit]

    for ba in qs:
        now = timezone.now()
        if now < reminder_due_at(ba) or now > appointment_start(ba) + CATCHUP_GRACE:
            continue
        if not _claim(BrokerAppointment, ba.pk):
            continue
        try:
            _send_broker_appointment_reminder(ba)
            sent += 1
        except Exception as exc:
            logger.error('BrokerAppointment reminder %s failed: %s', ba.pk, exc)
            checks = []
            if ba.user_id:
                checks.append((ba.user_id, 'appointment_reminder',
                               'broker_appointment_id', ba.pk))
            if ba.broker_id and ba.broker.user_id:
                checks.append((ba.broker.user_id, 'appointment_reminder',
                               'broker_appointment_id', ba.pk))
            _release(BrokerAppointment, ba.pk, checks)
    return sent


def _send_service_booking_reminder(booking):
    when = (f'يوم {booking.booking_date} الساعة '
            f'{booking.booking_time.strftime("%H:%M")}')
    body = f'حجزك لخدمة "{booking.service.name}" {when}'
    ok_client = _notify(
        booking.customer, 'appointment', 'تذكير بحجز خدمة', body,
        link='/dashboard/appointments/',
        dedupe_key=f'notif:dedup:svcbooking:{booking.pk}:customer',
        metadata={'service_booking_id': booking.pk, 'event': 'service_booking_reminder'},
    )
    provider_user = booking.provider_page.user_id and booking.provider_page.user
    if provider_user:
        _notify(
            provider_user, 'appointment', 'تذكير بحجز قادم',
            f'حجز خدمة "{booking.service.name}" للعميل {booking.customer_name} {when}',
            link='/dashboard/appointments/',
            dedupe_key=f'notif:dedup:svcbooking:{booking.pk}:provider',
            metadata={'service_booking_id': booking.pk,
                      'event': 'service_booking_reminder'},
        )
    return bool(ok_client)


def process_service_booking_reminders(limit=50):
    today = timezone.now().date()
    sent = 0
    qs = ServiceBooking.objects.filter(
        status__in=ACTIVE_STATUSES,
        reminder_sent=False,
        booking_date__gte=today,
        booking_date__lte=today + timedelta(days=LOOKAHEAD_DAYS),
    ).select_related('customer', 'service', 'provider_page', 'provider_page__user')[:limit]

    for booking in qs:
        now = timezone.now()
        if now < reminder_due_at(booking) or now > appointment_start(booking) + CATCHUP_GRACE:
            continue
        if not _claim(ServiceBooking, booking.pk):
            continue
        try:
            _send_service_booking_reminder(booking)
            sent += 1
        except Exception as exc:
            logger.error('ServiceBooking reminder %s failed: %s', booking.pk, exc)
            _release(ServiceBooking, booking.pk,
                     [(booking.customer_id, 'service_booking_reminder',
                       'service_booking_id', booking.pk)])
    return sent


def process_all_appointment_reminders(limit=50):
    """Combined hook for the management command / cron."""
    return {
        'appointments': process_appointment_reminders(limit),
        'broker_appointments': process_broker_appointment_reminders(limit),
        'service_bookings': process_service_booking_reminders(limit),
    }


# ---------------------------------------------------------------------------
# API
# ---------------------------------------------------------------------------

def _serialize_appt(obj, kind):
    start = appointment_start(obj)
    return {
        'id': obj.pk,
        'kind': kind,
        'type': obj.get_appointment_type_display(),
        'date': str(start),
        'status': obj.status,
        'location': getattr(obj, 'location', '') or '',
        'reminder_minutes_before': getattr(obj, 'reminder_minutes_before', None),
        'reminder_sent': obj.reminder_sent,
        'reminder_due_at': str(reminder_due_at(obj)),
    }


@require_GET
def api_upcoming_appointments(request):
    """قائمة مواعيد المستخدم القادمة مع حالة التذكير لكل موعد."""
    if not request.user.is_authenticated:
        return JsonResponse({'success': False, 'error': 'يجب تسجيل الدخول'}, status=401)
    now = timezone.now()
    today = now.date()
    appointments = list(
        Appointment.objects.filter(
            user=request.user, status__in=ACTIVE_STATUSES,
            appointment_date__gte=today).order_by('appointment_date', 'appointment_time')[:10])
    broker_appts = list(
        BrokerAppointment.objects.filter(
            user=request.user, status__in=ACTIVE_STATUSES,
            appointment_date__gte=today).order_by('appointment_date', 'appointment_time')[:10])
    items = ([_serialize_appt(a, 'appointment') for a in appointments]
             + [_serialize_appt(b, 'broker_appointment') for b in broker_appts])
    items.sort(key=lambda item: item['date'])
    return JsonResponse({'success': True, 'appointments': items[:10],
                         'server_time': str(now)})


@require_http_methods(['POST'])
def api_appointment_reminder_update(request, appointment_id):
    """ضبط دقائق التذكير أو إعادة تفعيله. للمالك والموعد المستقبلي النشط فقط."""
    if not request.user.is_authenticated:
        return JsonResponse({'success': False, 'error': 'يجب تسجيل الدخول'}, status=401)

    appointment = Appointment.objects.filter(pk=appointment_id, user=request.user).first()
    if appointment is None:
        return JsonResponse({'success': False, 'error': 'الموعد غير موجود أو ليس مملوكتك'},
                            status=404)
    if appointment.status not in ACTIVE_STATUSES:
        return JsonResponse({'success': False, 'error': 'الموعد غير قابل للتعديل'}, status=400)
    if appointment_start(appointment) <= timezone.now():
        return JsonResponse({'success': False, 'error': 'الموعد قد مضى'}, status=400)

    minutes = request.POST.get('reminder_minutes_before') if request.content_type != 'application/json' else None
    rearm = None
    if minutes is None:
        import json
        try:
            data = json.loads(request.body or '{}')
        except json.JSONDecodeError:
            data = {}
        minutes = data.get('reminder_minutes_before')
        rearm = data.get('rearm')

    fields = []
    if minutes is not None:
        try:
            minutes = int(minutes)
        except (TypeError, ValueError):
            return JsonResponse({'success': False,
                                 'error': 'reminder_minutes_before يجب أن يكون رقماً'},
                                status=400)
        if not (MIN_REMINDER_MINUTES <= minutes <= MAX_REMINDER_MINUTES):
            return JsonResponse({'success': False,
                                 'error': f'القيمة يجب أن تكون بين {MIN_REMINDER_MINUTES} '
                                          f'و{MAX_REMINDER_MINUTES} دقيقة'}, status=400)
        appointment.reminder_minutes_before = minutes
        fields.append('reminder_minutes_before')

    if rearm:
        appointment.reminder_sent = False
        fields.append('reminder_sent')

    if fields:
        appointment.save(update_fields=fields + ['updated_at'])
    else:
        return JsonResponse({'success': False,
                             'error': 'لا توجد تغييرات (reminder_minutes_before أو rearm)'},
                            status=400)

    appointment.refresh_from_db()
    return JsonResponse({'success': True, 'appointment':
                         _serialize_appt(appointment, 'appointment')})
