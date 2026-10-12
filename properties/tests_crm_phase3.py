"""Phase 3 office mini-CRM tests: isolation, pipeline, notes, timeline, reminders."""
import json
import uuid
from datetime import timedelta

from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from .models import (
    Office, Broker, CRMContact, CRMLeadActivity, CRMInternalNote, ChatMessage)


class CrmPhase3Tests(TestCase):
    def setUp(self):
        cache.clear()
        self.owner_a = User.objects.create_user('owner_a', password='x')
        self.manager_a = User.objects.create_user('mgr_a', password='x')
        self.sub_a = User.objects.create_user('sub_a', password='x')
        self.manager_b = User.objects.create_user('mgr_b', password='x')
        for u in (self.owner_a, self.manager_a, self.sub_a, self.manager_b):
            u.set_password('x')
        self.office_a = Office.objects.create(
            name='مكتب A', owner=self.owner_a,
            short_link=f'off-a-{uuid.uuid4().hex[:6]}',
            search_number=f'A{uuid.uuid4().int % 10**8:08d}')
        self.office_b = Office.objects.create(
            name='مكتب B', owner=self.manager_b,
            short_link=f'off-b-{uuid.uuid4().hex[:6]}',
            search_number=f'B{uuid.uuid4().int % 10**8:08d}')
        self.b_mgr_a = Broker.objects.create(user=self.manager_a, office=self.office_a, role='main', office_name='م', phone='1001')
        self.b_sub_a = Broker.objects.create(user=self.sub_a, office=self.office_a, role='sub', office_name='س', phone='1002')
        self.b_mgr_b = Broker.objects.create(user=self.manager_b, office=self.office_b, role='main', office_name='مب', phone='1003')
        self.lead_a = CRMContact.objects.create(
            name='عميل A1', email='a1@x', office=self.office_a, assigned_to=self.sub_a)
        self.lead_b = CRMContact.objects.create(
            name='عميل B1', email='b1@x', office=self.office_b)

    def login(self, username):
        self.assertTrue(self.client.login(username=username, password='x'))

    # ---- office isolation ----

    def test_other_office_lead_is_not_accessible(self):
        self.login('mgr_b')
        resp = self.client.get(f'/api/office/crm/leads/{self.lead_a.pk}/')
        self.assertEqual(resp.status_code, 404)

    def test_manager_sees_all_office_leads_sub_sees_own(self):
        self.login('mgr_a')
        data = json.loads(self.client.get('/api/office/crm/leads/').content)
        names = {c['name'] for c in data['results']}
        self.assertIn('عميل A1', names)

        other = CRMContact.objects.create(
            name='A2 بدون إسناد', email='a2@x', office=self.office_a)
        self.login('sub_a')
        data = json.loads(self.client.get('/api/office/crm/leads/').content)
        names = {c['name'] for c in data['results']}
        self.assertEqual(names, {'عميل A1'})
        resp = self.client.get(f'/api/office/crm/leads/{other.pk}/')
        self.assertEqual(resp.status_code, 404)

    def test_user_without_office_is_rejected(self):
        plain = User.objects.create_user('plain', password='x')
        self.login('plain')
        resp = self.client.get('/api/office/crm/leads/')
        self.assertEqual(resp.status_code, 403)

    # ---- pipeline flow ----

    def test_create_lead_binds_office_and_timeline(self):
        self.login('mgr_a')
        resp = self.client.post('/api/office/crm/leads/',
                                data=json.dumps({'name': 'lead جديد', 'phone': '123'}),
                                content_type='application/json')
        self.assertEqual(resp.status_code, 201)
        contact = CRMContact.objects.get(name='lead جديد')
        self.assertEqual(contact.office_id, self.office_a.pk)
        self.assertEqual(contact.lead_status, 'new')
        self.assertTrue(CRMLeadActivity.objects.filter(contact=contact, action='created').exists())

    def test_status_change_logged_and_won_converts(self):
        self.login('mgr_a')
        resp = self.client.patch(f'/api/office/crm/leads/{self.lead_a.pk}/',
                                 data=json.dumps({'lead_status': 'negotiating'}),
                                 content_type='application/json')
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(CRMLeadActivity.objects.filter(
            contact=self.lead_a, action='status_change').exists())
        self.client.patch(f'/api/office/crm/leads/{self.lead_a.pk}/',
                          data=json.dumps({'lead_status': 'won'}),
                          content_type='application/json')
        self.lead_a.refresh_from_db()
        self.assertTrue(self.lead_a.is_converted)

    def test_reassignment_by_manager_ok_by_sub_forbidden(self):
        self.login('mgr_a')
        resp = self.client.patch(f'/api/office/crm/leads/{self.lead_a.pk}/',
                                 data=json.dumps({'assigned_to': self.manager_a.pk}),
                                 content_type='application/json')
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(CRMLeadActivity.objects.filter(
            contact=self.lead_a, action='assignment').exists())

        # a lead still visible to sub_a (lead_a was reassigned above)
        own = CRMContact.objects.create(
            name='عميل A3', email='a3@x', office=self.office_a,
            assigned_to=self.sub_a, created_by=self.sub_a)
        self.login('sub_a')
        resp = self.client.patch(f'/api/office/crm/leads/{own.pk}/',
                                 data=json.dumps({'assigned_to': self.owner_a.pk}),
                                 content_type='application/json')
        self.assertEqual(resp.status_code, 403)

    def test_assign_to_foreign_office_user_rejected(self):
        self.login('mgr_a')
        resp = self.client.patch(f'/api/office/crm/leads/{self.lead_a.pk}/',
                                 data=json.dumps({'assigned_to': self.manager_b.pk}),
                                 content_type='application/json')
        self.assertEqual(resp.status_code, 400)

    # ---- internal notes invisibility ----

    def test_internal_note_saved_and_never_becomes_chat_message(self):
        self.login('sub_a')
        resp = self.client.post(f'/api/office/crm/leads/{self.lead_a.pk}/notes/',
                                data=json.dumps({'text': 'سر داخلي للموظفين 7412'}),
                                content_type='application/json')
        self.assertEqual(resp.status_code, 201)
        self.assertTrue(CRMInternalNote.objects.filter(contact=self.lead_a).exists())
        self.assertFalse(
            ChatMessage.objects.filter(content__contains='7412').exists())

    # ---- follow-up reminders ----

    def test_followup_reminder_command_is_idempotent(self):
        self.lead_a.next_followup = timezone.now() - timedelta(hours=1)
        self.lead_a.save()
        call_command('crm_followup_reminders', verbosity=0)
        self.lead_a.refresh_from_db()
        self.assertIsNotNone(self.lead_a.followup_reminded_at)
        stamp = self.lead_a.followup_reminded_at
        call_command('crm_followup_reminders', verbosity=0)
        self.lead_a.refresh_from_db()
        self.assertEqual(self.lead_a.followup_reminded_at, stamp)

    def test_summary_counts(self):
        self.login('mgr_a')
        data = json.loads(self.client.get('/api/office/crm/summary/').content)
        self.assertTrue(data['success'])
        self.assertEqual(data['office']['id'], self.office_a.pk)
        self.assertEqual(data['summary']['total'], 1)
