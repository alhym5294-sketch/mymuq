"""
Django project package for Dalal - Iraqi Real Estate Platform
"""
from .celery import app as celery_app

__all__ = ('celery_app',)
