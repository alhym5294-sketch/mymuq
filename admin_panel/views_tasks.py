"""
views_tasks.py - نقطة تشغيل المهام الدورية من خارج السيرفر
تُستخدم مع Railway Cron أو أي مجدول HTTP يضرب المسار كل فترة.
"""
import io
import logging

from django.conf import settings
from django.core.management import call_command
from django.http import JsonResponse
from django.utils.crypto import constant_time_compare
from django.views.decorators.http import require_POST

logger = logging.getLogger(__name__)

TICK_COMMANDS = (
    'check_expired_subscriptions',
    'send_subscription_reminders',
)


@require_POST
def scheduled_tasks_tick(request):
    """تنفيذ أوامر الإدارة الدورية - يحميه مفتاح في هيدر X-Tick-Token"""
    token = request.headers.get('X-Tick-Token', '')
    if not settings.SCHEDULED_TICK_TOKEN or not constant_time_compare(token, settings.SCHEDULED_TICK_TOKEN):
        return JsonResponse({'ok': False, 'error': 'unauthorized'}, status=403)

    results = {}
    failed = []
    for command in TICK_COMMANDS:
        buffer = io.StringIO()
        try:
            call_command(command, stdout=buffer, stderr=buffer, no_color=True)
            results[command] = buffer.getvalue().strip().splitlines()
        except Exception as e:
            logger.exception('Scheduled task %s failed', command)
            results[command] = buffer.getvalue().strip().splitlines()
            failed.append(f'{command}: {e.__class__.__name__}')

    return JsonResponse({'ok': not failed, 'failed': failed, 'output': results},
                        status=500 if failed else 200)
