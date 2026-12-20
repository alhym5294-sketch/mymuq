# -*- coding: utf-8 -*-
"""
Auth token helpers — session-independent email tokens.

Replaces the previous session-stored tokens which broke whenever the
user opened the emailed link on a different device/browser/session.
"""

from django.contrib.auth.tokens import default_token_generator


def make_email_token(user):
    """Signed, expiring token bound to the user's credentials."""
    return default_token_generator.make_token(user)


def check_email_token(user, token):
    """True when token is valid for this user and not expired."""
    return default_token_generator.check_token(user, token)
