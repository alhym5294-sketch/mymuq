"""
Tests for appointment_reminders: engine windowing, atomic-claim idempotency,
broker two-sided notify, and the upcoming/reminder JSON APIs.
"""
from datetime import timedelta
from decimal import Decimal
from unittest import mock
from uuid import uuid4

from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone

from .models import Appointment, Broker, BrokerAppointment, ServiceBooking, \
    ServiceProviderPage, ServiceProviderService


NOTIFY = 'properties.notification_system.notify_user'


class ApptMixin:
    def make_user(self, tag):
        return User.objects.create_user(
            username=f'arm_{tag}_{uuid4().hex[:8]}',
            email=f'{tag}@example.com', password='testpass123')

    def setUp(self):
        cache.clear()
        super().setUp()

    def local_offset(self, minutes=0, days=0):
        return timezone.localtime() + timedelta(days=days, minutes=minutes)


def make_appointment(user, minutes_ahead=30, lead=60, status='pending', **kw):
    dt = timezone.localtime() + timedelta(minutes=minutes_ahead)
    defaults = dict(
        user=user, appointment_type='meeting',
        target_type='user', target_id=user.id,
        appointment_date=dt.date(), appointment_time=dt.time(),
        status=status, reminder_minutes_before=lead,
    )
    defaults.update(kw)
    return Appointment.objects.create(**defaults)


class EngineWindowTest(ApptMixin, TestCase):
    @mock.patch(NOTIFY)
    def test_due_reminder_sent_once(self, m_notify):
        u = self.make_user('due')
        a = make_appointment(u, minutes_ahead=30, lead=60)
        from .appointment_reminders import process_appointment_reminders
        self.assertEqual(process_appointment_reminders(), 1)
        a.refresh_from_db()
        self.assertTrue(a.reminder_sent)
        m_notify.assert_called_once()
        # second run: claimed flag stops resends
        self.assertEqual(process_appointment_reminders(), 0)
        m_notify.assert_called_once()

    @mock.patch(NOTIFY)
    def test_not_due_before_lead(self, m_notify):
        from .appointment_reminders import process_appointment_reminders
        a = make_appointment(self.make_user('nd'), minutes_ahead=240, lead=60)
        self.assertEqual(process_appointment_reminders(), 0)
        a.refresh_from_db()
        self.assertFalse(a.reminder_sent)
        m_notify.assert_not_called()

    @mock.patch(NOTIFY)
    def test_cancelled_never_sent(self, m_notify):
        from .appointment_reminders import process_appointment_reminders
        make_appointment(self.make_user('cx'), minutes_ahead=10, lead=60,
                         status='cancelled')
        self.assertEqual(process_appointment_reminders(), 0)
        m_notify.assert_not_called()

    @mock.patch(NOTIFY)
    def test_past_beyond_grace_skipped(self, m_notify):
        from .appointment_reminders import process_appointment_reminders
        dt = self.local_offset(minutes=-120)
        a = make_appointment(self.make_user('past'), minutes_ahead=0)
        a.appointment_date, a.appointment_time = dt.date(), dt.time()
        a.save(update_fields=['appointment_date', 'appointment_time'])
        self.assertEqual(process_appointment_reminders(), 0)
        a.refresh_from_db()
        self.assertFalse(a.reminder_sent)

    @mock.patch(NOTIFY)
    def test_beyond_lookahead_not_picked(self, m_notify):
        from .appointment_reminders import process_appointment_reminders
        make_appointment(self.make_user('far'), minutes_ahead=0,
                         appointment_date=(self.local_offset(days=40)).date())
        self.assertEqual(process_appointment_reminders(), 0)


class BrokerAndServiceTest(ApptMixin, TestCase):
    def make_broker_appt(self, customer, broker, minutes_ahead=30, lead=60):
        dt = timezone.localtime() + timedelta(minutes=minutes_ahead)
        return BrokerAppointment.objects.create(
            broker=broker, user=customer, appointment_type='office_visit',
            appointment_date=dt.date(), appointment_time=dt.time(),
            status='confirmed', reminder_minutes_before=lead)

    @mock.patch(NOTIFY)
    def test_broker_appt_notifies_both_sides(self, m_notify):
        from .appointment_reminders import process_broker_appointment_reminders
        cust, brk_u = self.make_user('bc'), self.make_user('bb')
        broker = Broker.objects.create(user=brk_u, phone='07000000001',
                                       office_name='مكتب')
        ba = self.make_broker_appt(cust, broker)
        self.assertEqual(process_broker_appointment_reminders(), 1)
        ba.refresh_from_db()
        self.assertTrue(ba.reminder_sent)
        notified_ids = {c.args[0].id for c in m_notify.call_args_list}
        self.assertEqual(notified_ids, {cust.id, brk_u.id})

    @mock.patch(NOTIFY)
    def test_service_booking_due(self, m_notify):
        from .appointment_reminders import process_service_booking_reminders
        provider, customer = self.make_user('sp'), self.make_user('sc')
        page = ServiceProviderPage.objects.create(
            name='صفحة خدمات', slug=f'p{uuid4().hex[:8]}',
            description='وصف', user=provider, governorate='بغداد')
        service = ServiceProviderService.objects.create(
            page=page, name='خدمة', price=Decimal('50000'))
        dt = timezone.localtime() + timedelta(minutes=45)
        booking = ServiceBooking.objects.create(
            service=service, provider_page=page, customer=customer,
            customer_name='عميل', customer_phone='07001111111',
            booking_date=dt.date(), booking_time=dt.time(),
            total_price=Decimal('50000'), status='confirmed')
        self.assertEqual(process_service_booking_reminders(), 1)
        booking.refresh_from_db()
        self.assertTrue(booking.reminder_sent)
        notified_ids = {c.args[0].id for c in m_notify.call_args_list}
        self.assertIn(customer.id, notified_ids)


class ReminderApiTest(ApptMixin, TestCase):
    def test_upcoming_requires_auth(self):
        resp = self.client.get('/api/appointments/upcoming/')
        self.assertIn(resp.status_code, (401, 302))

    def test_upcoming_lists_only_own_active(self):
        u = self.make_user('up')
        other = self.make_user('up2')
        make_appointment(u, minutes_ahead=60)
        make_appointment(u, minutes_ahead=120, status='cancelled')
        make_appointment(other, minutes_ahead=60)
        self.client.force_login(u)
        resp = self.client.get('/api/appointments/upcoming/')
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data['success'])
        self.assertEqual(len(data['appointments']), 1)
        item = data['appointments'][0]
        self.assertIn('reminder_due_at', item)
        self.assertFalse(item['reminder_sent'])

    def test_reminder_update_owner_and_validation(self):
        u = self.make_user('ru')
        a = make_appointment(u, minutes_ahead=120, lead=60)
        self.client.force_login(u)
        url = f'/api/appointments/{a.pk}/reminder/'
        resp = self.client.post(url, {'reminder_minutes_before': 3},
                                content_type='application/json')
        self.assertEqual(resp.status_code, 400)
        resp = self.client.post(url, {'reminder_minutes_before': 120},
                                content_type='application/json')
        self.assertEqual(resp.status_code, 200)
        a.refresh_from_db()
        self.assertEqual(a.reminder_minutes_before, 120)

    def test_reminder_update_non_owner_404(self):
        a = make_appointment(self.make_user('o1'), minutes_ahead=120)
        self.client.force_login(self.make_user('o2'))
        resp = self.client.post(f'/api/appointments/{a.pk}/reminder/',
                                {'rearm': True}, content_type='application/json')
        self.assertEqual(resp.status_code, 404)

    def test_rearm_resets_sent_flag(self):
        u = self.make_user('rr')
        a = make_appointment(u, minutes_ahead=120)
        a.reminder_sent = True
        a.save(update_fields=['reminder_sent'])
        self.client.force_login(u)
        resp = self.client.post(f'/api/appointments/{a.pk}/reminder/',
                                {'rearm': True}, content_type='application/json')
        self.assertEqual(resp.status_code, 200)
        a.refresh_from_db()
        self.assertFalse(a.reminder_sent)

    def test_past_appointment_rejected(self):
        u = self.make_user('pp')
        a = make_appointment(u, minutes_ahead=120)
        dt = self.local_offset(minutes=-60)
        a.appointment_date, a.appointment_time = dt.date(), dt.time()
        a.save()
        self.client.force_login(u)
        resp = self.client.post(f'/api/appointments/{a.pk}/reminder/',
                                {'reminder_minutes_before': 30},
                                content_type='application/json')
        self.assertEqual(resp.status_code, 400)


class DashboardSmokeTest(ApptMixin, TestCase):
    def test_appointments_page_renders_with_reminder_ui(self):
        u = self.make_user('dash')
        make_appointment(u, minutes_ahead=60)
        self.client.force_login(u)
        resp = self.client.get('/dashboard/appointments/')
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'saveAppointmentReminder')


class AppointmentApiOwnershipTest(ApptMixin, TestCase):
    """IDOR fix: appointment APIs only for owner / target side / staff."""

    def test_non_owner_cannot_mutate(self):
        owner = self.make_user('own')
        intruder = self.make_user('intr')
        a = make_appointment(owner, minutes_ahead=120)
        self.client.force_login(intruder)
        for action in ('confirm', 'cancel', 'delete'):
            resp = self.client.post(f'/api/appointments/{a.pk}/{action}/')
            self.assertEqual(resp.status_code, 404, action)
        a.refresh_from_db()
        self.assertEqual(a.status, 'pending')
        resp = self.client.get(f'/api/appointments/{a.pk}/')
        self.assertEqual(resp.status_code, 404)

    def test_owner_can_confirm(self):
        owner = self.make_user('own2')
        a = make_appointment(owner, minutes_ahead=120)
        self.client.force_login(owner)
        resp = self.client.post(f'/api/appointments/{a.pk}/confirm/')
        self.assertEqual(resp.status_code, 200)
        a.refresh_from_db()
        self.assertEqual(a.status, 'confirmed')

    def test_target_user_side_can_access(self):
        owner = self.make_user('own3')
        target = self.make_user('tgt')
        a = make_appointment(owner, minutes_ahead=120,
                             target_type='user', target_id=target.id)
        self.client.force_login(target)
        resp = self.client.get(f'/api/appointments/{a.pk}/')
        self.assertEqual(resp.status_code, 200)

    def test_create_forces_request_user_for_non_staff(self):
        victim = self.make_user('vic')
        attacker = self.make_user('atk')
        self.client.force_login(attacker)
        dt = timezone.localtime() + timedelta(days=1)
        resp = self.client.post('/api/appointments/create/', {
            'appointment_type': 'meeting', 'user': victim.id,
            'appointment_date': dt.date().isoformat(),
            'appointment_time': '10:00',
        })
        self.assertEqual(resp.status_code, 200)
        created = Appointment.objects.get(pk=resp.json()['appointment_id'])
        self.assertEqual(created.user_id, attacker.id)
