"""Temporary settings for an isolated browser check of the messenger offer cards.

Uses a throwaway copy of the local dev database so the real db.sqlite3 and any
shared data stay untouched. Delete this module when the check is done.
"""

import os
import tempfile

from .settings import *  # noqa: F401,F403

DEBUG = True
ALLOWED_HOSTS = ['localhost', '127.0.0.1', 'testserver']

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                             '_uicheck.sqlite3'),
    }
}

CACHES = {
    'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'},
}

SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False
EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'
