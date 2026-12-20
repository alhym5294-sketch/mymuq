"""اختبارات الاتصالات: عزل الصناديق الشخصية ومنع حقن كائنات من مدرسة أخرى."""
from django.test import TestCase
from rest_framework.test import APIClient

from schoolx.common import factories as f
from schoolx.comms.models import (InternalMessage, Meeting, Notification, Survey,
                               SurveyAnswer, SurveyQuestion, SurveyResponse)

PASSWORD = 'Str0ng-Pass-2026'


def login(client, email, *codes, school=None):
    user = f.make_user(email=email, school=school)
    f.grant(user, school, *codes)
    response = client.post('/api/auth/login/', {'email': email, 'password': PASSWORD},
                           format='json')
    assert response.status_code == 200, response.content
    return user


class InboxIsolationTests(TestCase):
    """المصدر الأمني: من بلا comms.manage لا يقرأ غير صناديقه الخاصة."""

    def setUp(self):
        self.school = f.make_school()
        self.admin_client = APIClient()
        self.admin = login(self.admin_client, 'comms-admin@school.iq',
                           'sx_comms.view', 'sx_comms.manage', school=self.school)
        self.member_client = APIClient()
        self.member = login(self.member_client, 'comms-member@school.iq',
                            'sx_comms.view', school=self.school)
        self.colleague = f.make_user(email='colleague@school.iq', school=self.school)

    def message(self, sender, recipient, subject):
        return InternalMessage.objects.create(school=self.school, sender=sender,
                                              recipient=recipient, subject=subject,
                                              body='نص')

    def test_member_list_shows_only_own_messages(self):
        mine = self.message(self.member, self.admin, 'لي')
        theirs = self.message(self.admin, self.colleague, 'ليس لي')
        rows = self.member_client.get('/api/messages/').data['results']
        self.assertEqual([m['id'] for m in rows], [mine.pk])
        self.assertEqual(self.member_client.get(
            f'/api/messages/{theirs.pk}/').status_code, 404)

    def test_member_as_sender_also_sees_the_message(self):
        sent = self.message(self.member, self.colleague, 'من عندي')
        rows = self.member_client.get('/api/messages/').data['results']
        self.assertEqual([m['id'] for m in rows], [sent.pk])

    def test_manager_sees_every_message_in_school(self):
        self.message(self.member, self.colleague, 'س1')
        self.message(self.admin, self.colleague, 'س2')
        self.assertEqual(self.admin_client.get('/api/messages/').data['count'], 2)

    def test_member_cannot_read_others_notifications(self):
        mine = Notification.objects.create(school=self.school, recipient=self.member,
                                           title='إشعاري')
        theirs = Notification.objects.create(school=self.school, recipient=self.colleague,
                                             title='إشعار غيري')
        rows = self.member_client.get('/api/notifications/').data['results']
        self.assertEqual([n['id'] for n in rows], [mine.pk])
        self.assertEqual(self.member_client.get(
            f'/api/notifications/{theirs.pk}/').status_code, 404)

    def test_mark_all_read_touches_only_own_box(self):
        Notification.objects.create(school=self.school, recipient=self.member, title='أ')
        other = Notification.objects.create(school=self.school, recipient=self.colleague,
                                            title='ب')
        response = self.member_client.post('/api/notifications/read-all/')
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.data['updated'], 1)
        other.refresh_from_db()
        self.assertIsNone(other.read_at)


class CommsCrossSchoolTests(TestCase):
    """لا تُربط السجلات بمستخدمين أو أسئلة من خارج مدرسة الجلسة."""

    def setUp(self):
        self.school = f.make_school()
        self.other = f.make_school(code='COMOTH', name='مدرسة ثانية')
        self.client = APIClient()
        self.admin = login(self.client, 'x-admin@school.iq',
                           'sx_comms.view', 'sx_comms.manage', school=self.school)
        self.foreign_user = f.make_user(email='foreign@other.iq', school=self.other)

    def test_message_to_foreign_user_rejected(self):
        response = self.client.post('/api/messages/',
                                    {'recipient': self.foreign_user.pk,
                                     'subject': 'اختراق', 'body': 'نص'}, format='json')
        self.assertEqual(response.status_code, 400, response.content)
        self.assertIn('recipient', response.data)

    def test_notification_for_foreign_user_rejected(self):
        response = self.client.post('/api/notifications/',
                                    {'recipient': self.foreign_user.pk, 'title': 'اختراق'},
                                    format='json')
        self.assertEqual(response.status_code, 400, response.content)
        self.assertIn('recipient', response.data)

    def test_meeting_with_foreign_attendee_rejected(self):
        response = self.client.post('/api/meetings/',
                                    {'title': 'اجتماع', 'starts_at': '2026-10-21T09:00:00Z',
                                     'ends_at': '2026-10-21T10:00:00Z',
                                     'attendees': [self.foreign_user.pk]}, format='json')
        self.assertEqual(response.status_code, 400, response.content)
        self.assertIn('attendees', response.data)


class SurveyIntegrityTests(TestCase):
    """جواب الاستبيان لا يقبل سؤالاً من استبيان/مدرسة أخرى، والتعديل لا يسرق الملكية."""

    def setUp(self):
        self.school = f.make_school()
        self.other = f.make_school(code='SVOTH', name='مدرسة الاستبيانات')
        self.member_client = APIClient()
        self.member = login(self.member_client, 'voter@school.iq', 'sx_comms.view',
                            school=self.school)
        self.admin_client = APIClient()
        self.admin = login(self.admin_client, 'boss@school.iq',
                           'sx_comms.view', 'sx_comms.manage', school=self.school)
        self.survey = Survey.objects.create(school=self.school, title='استبيان',
                                            status=Survey.Status.ACTIVE)
        self.question = SurveyQuestion.objects.create(
            school=self.school, survey=self.survey, prompt='س1', order=1)
        foreign_survey = Survey.objects.create(school=self.other, title='أجنبي',
                                               status=Survey.Status.ACTIVE)
        self.foreign_question = SurveyQuestion.objects.create(
            school=self.other, survey=foreign_survey, prompt='س أجنبي', order=1)

    def test_valid_own_question_accepted(self):
        response = self.member_client.post('/api/survey-responses/',
                                           {'survey': self.survey.pk,
                                            'answers': [{'question': self.question.pk,
                                                         'value': 'جيد'}]}, format='json')
        self.assertEqual(response.status_code, 201, response.content)
        answer = SurveyAnswer.objects.get(response_id=response.data['id'])
        self.assertEqual(answer.question_id, self.question.pk)

    def test_foreign_question_rejected(self):
        response = self.member_client.post('/api/survey-responses/',
                                           {'survey': self.survey.pk,
                                            'answers': [{'question': self.foreign_question.pk,
                                                         'value': 'حقن'}]}, format='json')
        self.assertEqual(response.status_code, 400, response.content)
        self.assertIn('answers', response.data)
        self.assertEqual(SurveyResponse.objects.count(), 0)

    def test_question_from_other_survey_of_same_school_rejected(self):
        other_survey = Survey.objects.create(school=self.school, title='ثانٍ',
                                             status=Survey.Status.ACTIVE)
        alien = SurveyQuestion.objects.create(school=self.school, survey=other_survey,
                                              prompt='س من استبيان آخر', order=1)
        response = self.member_client.post('/api/survey-responses/',
                                           {'survey': self.survey.pk,
                                            'answers': [{'question': alien.pk,
                                                         'value': 'x'}]}, format='json')
        self.assertEqual(response.status_code, 400, response.content)

    def test_manager_edit_keeps_original_respondent(self):
        response = self.member_client.post('/api/survey-responses/',
                                           {'survey': self.survey.pk,
                                            'answers': [{'question': self.question.pk,
                                                         'value': 'أ'}]}, format='json')
        self.assertEqual(response.status_code, 201, response.content)
        patched = self.admin_client.patch(
            f"/api/survey-responses/{response.data['id']}/",
            {'answers': [{'question': self.question.pk, 'value': 'ب'}]}, format='json')
        self.assertEqual(patched.status_code, 200, patched.content)
        self.assertEqual(SurveyResponse.objects.get(pk=response.data['id']).respondent_id,
                         self.member.pk)
