"""
إعدادات الاختبار فقط.

تعطّل الهجرات لأن تاريخ هذا المشروع يضم ~277 هجرة، وبناؤها كاملاً في بيئة
التطوير المحلية يستغرق أكثر من 7 دقائق (تم قياسه). المخطط يُنشأ مباشرة من
النماذج، وهو ما يجعل اختبارات السلوك سريعة.

لا تُستخدم هذه الإعدادات في الإنتاج، ولا تُغني عن التحقق من ملفات الهجرات
بانفصال (makemigrations --check / sqlmigrate).

شغّل الاختبارات بـ `-v 1` (الافتراضي) لا `-v 2`: عند تعطيل الهجرات يكون مخطط
التنفيذ فارغاً، فيُشغّل أمر migrate على مستوى تفصيل 1+ مفتّش التغيرات التلقائي
`MigrationAutodetector` لمقارنة ~300 نموذج بحالة فارغة، وهو يستغرق أكثر من عشر
دقائق من CPU قبل تنفيذ أي اختبار.
"""

import os
import tempfile

from .settings import *  # noqa: F401,F403

DEBUG = True
ALLOWED_HOSTS = ['testserver', 'localhost']

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': os.path.join(tempfile.gettempdir(), 'dalal_dev_unused.sqlite3'),
        # sqlite في Django يتجاهل --keepdb إذا لم يُحدَّد اسم اختبار ملفياً،
        # فيعيد بناء ~300 جدول من الصفر في كل تشغيل. الملف يجعل الإعادة سريعة.
        'TEST': {
            'NAME': os.environ.get(
                'DALAL_TEST_DB',
                os.path.join(tempfile.gettempdir(), 'dalal_test.sqlite3'),
            ),
        },
    }
}

# تعطيل الهجرات لبناء المخطط من النماذج مباشرة
class _DisableMigrations:
    def __contains__(self, item):
        return True

    def __getitem__(self, item):
        return None


MIGRATION_MODULES = _DisableMigrations()

PASSWORD_HASHERS = ['django.contrib.auth.hashers.MD5PasswordHasher']

CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
        'LOCATION': 'dalal-tests',
    }
}

# تعطيل حدّ المعدل في الاختبارات: عدّادات LocMem المشتركة بين 271 اختباراً
# تُنتج 429 وهمية على /login/ (الحد 10/دقيقة) دون أي ضغط حقيقي.
RATE_LIMIT_ENABLED = False
API_RATE_LIMIT_ENABLED = False

EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'

TEST_RUNNER = 'dalal_project.test_runner.NoTemplateInstrumentationRunner'
