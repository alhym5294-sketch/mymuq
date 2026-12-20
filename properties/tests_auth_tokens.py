# -*- coding: utf-8 -*-
"""Tests for session-independent email tokens (verify + password reset)."""

from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.core import mail
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from .auth_tokens import make_email_token


@override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
class PasswordResetTokenTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='resetuser', email='reset@example.com',
            password='old-password-123', is_active=True)

    def _extract_link(self, body):
        for line in body.splitlines():
            line = line.strip()
            if '/password-reset-confirm/' in line:
                return line
        self.fail('reset link not found in email body')

    def test_reset_flow_works_across_sessions(self):
        """The emailed link must work in a different browser session."""
        c1 = Client(HTTP_HOST='testserver')
        resp = c1.post(reverse('password_reset'),
                       {'email': 'reset@example.com'})
        self.assertEqual(len(mail.outbox), 1)
        link = self._extract_link(mail.outbox[0].body)

        # Fresh client = different session (simulates opening mail elsewhere)
        c2 = Client(HTTP_HOST='testserver')
        resp = c2.get(link)
        self.assertEqual(resp.status_code, 200)

        resp = c2.post(link, {
            'new_password': 'new-password-456',
            'confirm_password': 'new-password-456',
        })
        self.user.refresh_from_db()
        self.assertTrue(
            self.user.check_password('new-password-456'),
            'password was not updated')

    def test_reset_rejects_bad_token(self):
        c = Client(HTTP_HOST='testserver')
        resp = c.get(reverse('password_reset_confirm') +
                     f'?user_id={self.user.id}&token=bogus')
        self.assertEqual(resp.status_code, 302)  # redirected to login

    def test_reset_unknown_email_does_not_leak(self):
        c = Client(HTTP_HOST='testserver')
        c.post(reverse('password_reset'), {'email': 'nobody@example.com'})
        self.assertEqual(len(mail.outbox), 0)


@override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
class EmailVerificationTokenTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='verifyuser', email='verify@example.com',
            password='pass-12345', is_active=False)

    def test_verify_activates_user_across_sessions(self):
        token = make_email_token(self.user)
        # Fresh session — the token must not depend on request.session
        c = Client(HTTP_HOST='testserver')
        resp = c.get(reverse('verify_email') +
                     f'?user_id={self.user.id}&token={token}')
        self.user.refresh_from_db()
        self.assertTrue(self.user.is_active)
        self.assertEqual(resp.status_code, 302)

    def test_verify_rejects_tampered_token(self):
        token = make_email_token(self.user) + 'x'
        c = Client(HTTP_HOST='testserver')
        c.get(reverse('verify_email') +
              f'?user_id={self.user.id}&token={token}')
        self.user.refresh_from_db()
        self.assertFalse(self.user.is_active)

    def test_resend_verification_generic_response(self):
        c = Client(HTTP_HOST='testserver')
        resp = c.post(reverse('resend_verification'),
                      {'email': 'verify@example.com'})
        self.assertEqual(resp.status_code, 302)
        # Same generic message for unknown emails (no enumeration)
        resp2 = c.post(reverse('resend_verification'),
                       {'email': 'ghost@example.com'})
        self.assertEqual(resp2.status_code, 302)

    def test_resend_does_not_email_active_user(self):
        self.user.is_active = True
        self.user.save()
        c = Client(HTTP_HOST='testserver')
        c.post(reverse('resend_verification'),
               {'email': 'verify@example.com'})
        self.assertEqual(len(mail.outbox), 0)
