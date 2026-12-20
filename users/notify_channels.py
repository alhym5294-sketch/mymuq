"""
قنوات الإشعارات الخارجية (واتساب / تليقرام) — آمنة الفشل:
أي خطأ في قناة خارجية يُسجَّل فقط ولا يعطّل مسار الإشعار الداخلي.
القناة معطلة تلقائياً إذا لم تُضبط مفاتيحها في الإعدادات.
"""
import json
import logging
import urllib.error
import urllib.request

from django.conf import settings

logger = logging.getLogger(__name__)

# الأنواع التي تستحق镜像 إلى القنوات الخارجية
OUTBOUND_TYPES = (
    'subscription_expired',
    'subscription_expiring',
    'payment_reminder',
    'attendance_marked',
)


def _post_json(url, payload, headers=None, timeout=6):
    data = json.dumps(payload).encode('utf-8')
    request_headers = {'Content-Type': 'application/json'}
    if headers:
        request_headers.update(headers)
    req = urllib.request.Request(url, data=data, headers=request_headers, method='POST')
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.status


def send_whatsapp(phone, text):
    """إرسال رسالة واتساب عبر بوابة HTTP خارجية (WHATSAPP_API_URL).

    العقد المتوقع من البوابة: POST JSON {to, message} مع اختياري
    Authorization: Bearer WHATSAPP_API_KEY.
    """
    api_url = getattr(settings, 'WHATSAPP_API_URL', '')
    if not api_url or not phone:
        return False
    headers = {}
    api_key = getattr(settings, 'WHATSAPP_API_KEY', '')
    if api_key:
        headers['Authorization'] = f'Bearer {api_key}'
    try:
        _post_json(api_url, {'to': str(phone), 'message': text}, headers=headers)
        return True
    except (urllib.error.URLError, urllib.error.HTTPError, OSError, ValueError) as e:
        logger.error(f'WhatsApp send failed for {phone}: {e}')
        return False


def send_telegram(chat_id, text):
    """إرسال رسالة عبر بوت تليقرام (TELEGRAM_BOT_TOKEN)."""
    token = getattr(settings, 'TELEGRAM_BOT_TOKEN', '')
    if not token or not chat_id:
        return False
    url = f'https://api.telegram.org/bot{token}/sendMessage'
    try:
        _post_json(url, {'chat_id': str(chat_id), 'text': text})
        return True
    except (urllib.error.URLError, urllib.error.HTTPError, OSError, ValueError) as e:
        logger.error(f'Telegram send failed for chat {chat_id}: {e}')
        return False


def dispatch(user, title, message, notification_type):
    """نسخة خارجية من الإشعار الداخلي — تُستدعى بعد الإنشاء بنجاح فقط."""
    if notification_type not in OUTBOUND_TYPES:
        return
    text = f'IRAQ GYM — {title}\n{message}'
    send_whatsapp(getattr(user, 'phone', '') or '', text)
    admin_chat = getattr(settings, 'TELEGRAM_ADMIN_CHAT_ID', '')
    if admin_chat:
        send_telegram(admin_chat, f'[إشعار لـ {getattr(user, "username", "?")}]\n{text}')
