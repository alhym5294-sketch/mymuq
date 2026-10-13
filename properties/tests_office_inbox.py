"""Office work inbox tests: office isolation, assignment rights, status flow, tabs."""
import json
import uuid
from datetime import timedelta

from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone

from .models import Broker, Conversation, Office, Subtask, Task


class InboxMixin:
    PASSWORD = 'inbox-pass'

    def make_user(self, username, first_name=''):
        user = User.objects.create_user(username, password=self.PASSWORD)
        user.first_name = first_name or username
        user.save(update_fields=['first_name'])
        return user

    def make_broker(self, user, office, role):
        return Broker.objects.create(user=user, office=office, role=role,
                                     office_name=office.name,
                                     phone=str(uuid.uuid4().int % 10**9))

    def make_task(self, office, **kwargs):
        kwargs.setdefault('title', f'مهمة {uuid.uuid4().hex[:6]}')
        kwargs.setdefault('created_by', self.manager_a)
        return Task.objects.create(office=office, **kwargs)

    def login(self, user):
        self.assertTrue(self.client.login(username=user.username, password=self.PASSWORD))

    def post_json(self, url, payload):
        return self.client.post(url, data=json.dumps(payload), content_type='application/json')


class OfficeInboxTests(InboxMixin, TestCase):
    def setUp(self):
        cache.clear()
        self.owner_a = self.make_user('inb_owner_a')
        self.manager_a = self.make_user('inb_mgr_a', 'مدير A')
        self.sub_a = self.make_user('inb_sub_a', 'دلال A')
        self.sub_a2 = self.make_user('inb_sub_a2', 'دلال A2')
        self.manager_b = self.make_user('inb_mgr_b', 'مدير B')

        self.office_a = Office.objects.create(
            name='مكتب A', owner=self.owner_a,
            short_link=f'ia-{uuid.uuid4().hex[:8]}',
            search_number=f'A{uuid.uuid4().int % 10**8:08d}')
        self.office_b = Office.objects.create(
            name='مكتب B', owner=self.manager_b,
            short_link=f'ib-{uuid.uuid4().hex[:8]}',
            search_number=f'B{uuid.uuid4().int % 10**8:08d}')

        self.make_broker(self.manager_a, self.office_a, 'main')
        self.make_broker(self.sub_a, self.office_a, 'sub')
        self.make_broker(self.sub_a2, self.office_a, 'sub')
        self.make_broker(self.manager_b, self.office_b, 'main')

        self.t_open = self.make_task(self.office_a)                                # unassigned
        self.t_assigned = self.make_task(self.office_a, assigned_to=self.sub_a,
                                        priority='urgent')
        self.t_created = self.make_task(self.office_a, created_by=self.sub_a)      # unassigned
        self.t_overdue = self.make_task(self.office_a, assigned_to=self.sub_a,
                                        due_date=timezone.now() - timedelta(days=2))
        self.t_done = self.make_task(self.office_a, assigned_to=self.sub_a,
                                     status='completed', completed_at=timezone.now())
        self.t_other = self.make_task(self.office_b, created_by=self.manager_b,
                                      assigned_to=self.manager_b)

    # ---- access & office isolation ----

    def test_user_without_office_gets_403(self):
        self.login(self.make_user('inb_none'))
        self.assertEqual(self.client.get('/api/office/inbox/').status_code, 403)

    def test_manager_sees_whole_office_and_nothing_else(self):
        self.login(self.manager_a)
        ids = {t['id'] for t in self.client.get('/api/office/inbox/').json()['tasks']}
        self.assertEqual(ids, {self.t_open.pk, self.t_assigned.pk, self.t_created.pk,
                               self.t_overdue.pk, self.t_done.pk})
        self.assertNotIn(self.t_other.pk, ids)

    def test_sub_sees_own_tasks_only(self):
        self.login(self.sub_a)
        ids = {t['id'] for t in self.client.get('/api/office/inbox/').json()['tasks']}
        self.assertEqual(ids, {self.t_assigned.pk, self.t_created.pk,
                               self.t_overdue.pk, self.t_done.pk})

    def test_cross_office_task_is_404_not_403(self):
        self.login(self.manager_a)
        self.assertEqual(self.client.get(f'/api/office/tasks/{self.t_other.pk}/').status_code, 404)
        self.assertEqual(self.post_json(f'/api/office/tasks/{self.t_other.pk}/assign/',
                                       {'assigned_to': self.manager_a.pk}).status_code, 404)
        self.assertEqual(self.post_json(f'/api/office/tasks/{self.t_other.pk}/status/',
                                        {'status': 'completed'}).status_code, 404)

    # ---- inbox payload ----

    def test_counts_members_and_flags(self):
        self.login(self.manager_a)
        data = self.client.get('/api/office/inbox/').json()
        self.assertTrue(data['is_manager'])
        self.assertEqual(data['office']['id'], self.office_a.pk)
        self.assertEqual(data['counts']['all'], 5)
        self.assertEqual(data['counts']['mine'], 0)
        self.assertEqual(data['counts']['unassigned'], 2)
        self.assertEqual(data['counts']['overdue'], 1)
        self.assertEqual(data['counts']['completed_today'], 1)
        self.assertEqual({m['id'] for m in data['members']},
                         {self.owner_a.pk, self.manager_a.pk, self.sub_a.pk, self.sub_a2.pk})

    def test_manager_mine_count_after_self_assignment(self):
        self.login(self.manager_a)
        self.post_json(f'/api/office/tasks/{self.t_open.pk}/assign/',
                       {'assigned_to': self.manager_a.pk})
        data = self.client.get('/api/office/inbox/').json()
        self.assertEqual(data['counts']['mine'], 1)
        self.assertEqual(data['counts']['unassigned'], 1)

    def test_view_overdue_tab_excludes_completed(self):
        self.login(self.manager_a)
        ids = {t['id'] for t in self.client.get('/api/office/inbox/', {'view': 'overdue'}).json()['tasks']}
        self.assertEqual(ids, {self.t_overdue.pk})

    def test_view_unassigned_tab(self):
        self.login(self.manager_a)
        ids = {t['id'] for t in self.client.get('/api/office/inbox/', {'view': 'unassigned'}).json()['tasks']}
        self.assertEqual(ids, {self.t_open.pk, self.t_created.pk})

    def test_urgent_first_and_low_last(self):
        self.login(self.manager_a)
        self.make_task(self.office_a, priority='low')
        priorities = [t['priority'] for t in self.client.get('/api/office/inbox/').json()['tasks']]
        self.assertEqual(priorities[0], 'urgent')
        self.assertEqual(priorities[-1], 'low')

    def test_search_and_status_filters(self):
        self.login(self.manager_a)
        ids = {t['id'] for t in self.client.get('/api/office/inbox/',
                                                {'q': self.t_assigned.title}).json()['tasks']}
        self.assertEqual(ids, {self.t_assigned.pk})
        done = {t['id'] for t in self.client.get('/api/office/inbox/',
                                                 {'status': 'completed'}).json()['tasks']}
        self.assertEqual(done, {self.t_done.pk})

    # ---- creation ----

    def test_create_requires_title(self):
        self.login(self.manager_a)
        self.assertEqual(self.post_json('/api/office/tasks/', {'title': '   '}).status_code, 400)

    def test_manager_creates_task_assigned_to_member(self):
        self.login(self.manager_a)
        response = self.post_json('/api/office/tasks/', {
            'title': 'متابعة عرض سعر', 'assigned_to': self.sub_a.pk, 'priority': 'high',
            'due_date': (timezone.now() + timedelta(days=3)).isoformat()})
        self.assertEqual(response.status_code, 201)
        task = response.json()['task']
        self.assertEqual(task['office_id'], self.office_a.pk)
        self.assertEqual(task['assigned_to'], self.sub_a.pk)
        self.assertEqual(task['assigned_by'], self.manager_a.pk)
        self.assertEqual(task['created_by'], self.manager_a.pk)
        self.assertFalse(task['is_overdue'])
        self.assertIsNotNone(task['due_date'])

    def test_created_task_defaults_are_safe(self):
        self.login(self.sub_a)
        task = self.post_json('/api/office/tasks/', {'title': 'مهمة بسيطة'}).json()['task']
        self.assertEqual(task['status'], 'pending')
        self.assertEqual(task['priority'], 'medium')
        self.assertEqual(task['category'], 'general')
        self.assertIsNone(task['assigned_to'])
        self.assertEqual(task['office_id'], self.office_a.pk)

    def test_sub_cannot_assign_another_member(self):
        self.login(self.sub_a)
        response = self.post_json('/api/office/tasks/',
                                 {'title': 'إسناد غير مسموح', 'assigned_to': self.sub_a2.pk})
        self.assertEqual(response.status_code, 403)
        self.assertFalse(Task.objects.filter(title='إسناد غير مسموح').exists())

    def test_sub_can_self_assign_on_create(self):
        self.login(self.sub_a)
        response = self.post_json('/api/office/tasks/',
                                 {'title': 'مهمة لي', 'assigned_to': self.sub_a.pk})
        self.assertEqual(response.status_code, 201)
        task = response.json()['task']
        self.assertEqual(task['assigned_to'], self.sub_a.pk)
        self.assertEqual(task['office_id'], self.office_a.pk)

    def test_assignee_from_another_office_is_rejected(self):
        self.login(self.manager_a)
        self.assertEqual(self.post_json('/api/office/tasks/',
                                       {'title': 'من مكتب آخر', 'assigned_to': self.manager_b.pk}).status_code, 403)

    def test_invalid_due_date_is_400(self):
        self.login(self.manager_a)
        self.assertEqual(self.post_json('/api/office/tasks/',
                                       {'title': 'تاريخ فاسد', 'due_date': 'أمس'} ).status_code, 400)

    def test_plain_date_due_is_accepted(self):
        self.login(self.manager_a)
        response = self.post_json('/api/office/tasks/', {'title': 'بتاريخ بسيط',
                                                        'due_date': '2026-12-30'})
        self.assertEqual(response.status_code, 201)
        self.assertTrue(response.json()['task']['due_date'].startswith('2026-12-30'))

    # ---- conversation link ----

    def test_task_can_link_a_participated_conversation(self):
        conv = Conversation.objects.create(conversation_type='private')
        conv.participants.set([self.sub_a, self.manager_a])
        self.login(self.manager_a)
        response = self.post_json('/api/office/tasks/',
                                 {'title': 'من المحادثة', 'conversation_id': str(conv.conversation_id)})
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()['task']['origin_conversation'], str(conv.conversation_id))

    def test_conversation_of_others_is_404(self):
        conv = Conversation.objects.create(conversation_type='private')
        conv.participants.set([self.manager_b])
        self.login(self.manager_a)
        self.assertEqual(self.post_json('/api/office/tasks/',
                                       {'title': 'لا يصل', 'conversation_id': str(conv.conversation_id)}).status_code, 404)

    def test_bad_conversation_id_is_404(self):
        self.login(self.manager_a)
        self.assertEqual(self.post_json('/api/office/tasks/',
                                       {'title': 'محادثة وهمية', 'conversation_id': 'not-a-uuid'}).status_code, 404)

    # ---- assignment ----

    def test_manager_reassigns_to_another_member(self):
        self.login(self.manager_a)
        response = self.post_json(f'/api/office/tasks/{self.t_assigned.pk}/assign/',
                                 {'assigned_to': self.sub_a2.pk})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['task']['assigned_to'], self.sub_a2.pk)

    def test_manager_can_unassign(self):
        self.login(self.manager_a)
        response = self.post_json(f'/api/office/tasks/{self.t_assigned.pk}/assign/',
                                 {'assigned_to': None})
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.json()['task']['assigned_to'])

    def test_sub_cannot_unassign(self):
        self.login(self.sub_a)
        self.assertEqual(self.post_json(f'/api/office/tasks/{self.t_assigned.pk}/assign/',
                                       {'assigned_to': None}).status_code, 403)

    def test_sub_cannot_assign_another_member(self):
        self.login(self.sub_a)
        self.assertEqual(self.post_json(f'/api/office/tasks/{self.t_assigned.pk}/assign/',
                                       {'assigned_to': self.sub_a2.pk}).status_code, 403)

    def test_task_outside_sub_scope_is_not_visible_for_assignment(self):
        self.login(self.sub_a2)
        self.assertEqual(self.post_json(f'/api/office/tasks/{self.t_open.pk}/assign/',
                                       {'assigned_to': self.sub_a2.pk}).status_code, 404)

    def test_unknown_assignee_is_404(self):
        self.login(self.manager_a)
        self.assertEqual(self.post_json(f'/api/office/tasks/{self.t_assigned.pk}/assign/',
                                       {'assigned_to': 999999}).status_code, 404)

    # ---- status flow ----

    def test_assignee_completes_task(self):
        self.login(self.sub_a)
        response = self.post_json(f'/api/office/tasks/{self.t_assigned.pk}/status/',
                                 {'status': 'completed'})
        self.assertEqual(response.status_code, 200)
        task = response.json()['task']
        self.assertEqual(task['status'], 'completed')
        self.assertEqual(task['progress'], 100)
        self.t_assigned.refresh_from_db()
        self.assertIsNotNone(self.t_assigned.completed_at)

    def test_start_sets_started_at(self):
        self.login(self.sub_a)
        self.assertEqual(self.post_json(f'/api/office/tasks/{self.t_assigned.pk}/status/',
                                       {'status': 'in_progress'}).status_code, 200)
        self.t_assigned.refresh_from_db()
        self.assertEqual(self.t_assigned.status, 'in_progress')
        self.assertIsNotNone(self.t_assigned.started_at)

    def test_same_status_is_idempotent(self):
        self.login(self.sub_a)
        response = self.post_json(f'/api/office/tasks/{self.t_assigned.pk}/status/',
                                 {'status': 'pending'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['task']['status'], 'pending')

    def test_unknown_status_is_400(self):
        self.login(self.sub_a)
        self.assertEqual(self.post_json(f'/api/office/tasks/{self.t_assigned.pk}/status/',
                                       {'status': 'done'}).status_code, 400)

    def test_sub_a2_cannot_update_task_of_colleague(self):
        # t_assigned is outside sub_a2's scope entirely -> 404, not a permission leak
        self.login(self.sub_a2)
        self.assertEqual(self.post_json(f'/api/office/tasks/{self.t_assigned.pk}/status/',
                                       {'status': 'completed'}).status_code, 404)

    def test_manager_can_complete_any_office_task(self):
        self.login(self.manager_a)
        response = self.post_json(f'/api/office/tasks/{self.t_overdue.pk}/status/',
                                 {'status': 'completed'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['task']['is_overdue'], False)

    # ---- detail & subtasks ----

    def test_detail_lists_subtasks_and_progress(self):
        Subtask.objects.create(task=self.t_assigned, title='فرعية 1', order=1)
        done = Subtask.objects.create(task=self.t_assigned, title='فرعية 2', order=2)
        done.complete()
        self.login(self.sub_a)
        task = self.client.get(f'/api/office/tasks/{self.t_assigned.pk}/').json()['task']
        self.assertEqual(len(task['subtasks']), 2)
        self.assertEqual(task['subtasks_total'], 2)
        self.assertEqual(task['subtasks_done'], 1)
        self.assertEqual(task['progress'], 50)

    def test_inbox_list_uses_prefetched_subtask_counts(self):
        Subtask.objects.create(task=self.t_assigned, title='فرعية', order=1)
        self.login(self.manager_a)
        rows = {t['id']: t for t in self.client.get('/api/office/inbox/').json()['tasks']}
        self.assertEqual(rows[self.t_assigned.pk]['subtasks_total'], 1)
        self.assertEqual(rows[self.t_assigned.pk]['progress'], 0)

    # ---- page ----

    def test_page_renders_for_office_member(self):
        self.login(self.sub_a)
        response = self.client.get('/dashboard/office/inbox/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'صندوق وارد المكتب')

    def test_page_renders_notice_without_office(self):
        self.login(self.make_user('inb_none2'))
        response = self.client.get('/dashboard/office/inbox/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'غير مرتبط بأي مكتب')
