"""محادثة الضيف: تواصل مع الدلال حول عقار بدون تسجيل دخول.

الزائر لا يملك صف User، لذلك تُخزَّن رسائله في ChatMessage بمرسل فارغ
(guest_session) بينما يبقى الدلال هو المشارك الوحيد في المحادثة ويردّ من
الماسنجر العادي. الوصول للجلسة هو الرمز العشوائي نفسه (capability token).
"""

import hashlib
import logging
import re
import uuid
from datetime import timedelta

from django import forms
from django.conf import settings
from django.contrib import messages
from django.core.cache import cache
from django.http import Http404, HttpResponse, HttpResponseRedirect, JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from .message_service import MessageService, MessageServiceError, serialize_chat_message
from .models import (
    Broker, ChatMessage, Conversation, GuestChatSession, Property)

logger = logging.getLogger('properties')

MAX_GUEST_NAME = 80
MAX_CONTENT_LENGTH = 2000
SESSION_TTL_DAYS = 30
GUEST_MESSAGES_PAGE_SIZE = 100

START_LIMIT_PER_HOUR = 5
SEND_LIMIT_PER_MINUTE = 6
SEND_LIMIT_PER_HOUR = 60

PHONE_RE = re.compile(r'^[0-9+\-\s()]{6,30}$')
SOURCE_VALUES = {GuestChatSession.SOURCE_PAGE, GuestChatSession.SOURCE_QR,
                 GuestChatSession.SOURCE_LINK}


class GuestStartForm(forms.Form):
    """نموذج بدء محادثة ضيف. حقل website مصيدة صامتة للروبوتات."""

    guest_name = forms.CharField(max_length=MAX_GUEST_NAME, min_length=2)
    guest_phone = forms.CharField(max_length=30, required=False)
    website = forms.CharField(max_length=200, required=False, widget=forms.HiddenInput)

    def clean_guest_phone(self):
        phone = (self.cleaned_data.get('guest_phone') or '').strip()
        if phone and not PHONE_RE.match(phone):
            raise forms.ValidationError('رقم الهاتف غير صحيح')
        return phone

    def clean_website(self):
        value = (self.cleaned_data.get('website') or '').strip()
        if value:
            raise forms.ValidationError('spam')
        return value


def _client_ip(request):
    forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
    if forwarded:
        return forwarded.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR', 'unknown')


def _ip_hash(ip):
    salt = getattr(settings, 'SECRET_KEY', '')[:16]
    return hashlib.sha256(f'{salt}:{ip}'.encode('utf-8')).hexdigest()[:64]


def _throttle(key, limit, window):
    """Return True when the caller exceeded `limit` calls within `window` seconds.

    cache.incr raises ValueError on a missing key (LocMemCache) and returns None on
    some Redis configs, so both cases start a fresh window instead of failing open.
    """
    cache_key = f'guest_rl:{key}'
    try:
        count = cache.incr(cache_key)
    except ValueError:
        cache.add(cache_key, 1, window)
        return False
    except Exception:
        logger.warning('Guest rate limit unavailable for %s', key)
        return False
    if count is None:
        cache.set(cache_key, 1, window)
        return False
    return count > limit


def resolve_property_broker(prop):
    """المستخدم الذي يستقبل محادثات الضيوف لهذا العقار."""
    broker = getattr(prop, 'broker', None)
    if broker is not None and broker.user_id and broker.user.is_active:
        return broker.user
    owner = getattr(prop, 'owner', None)
    if owner is not None and owner.is_active:
        return owner
    return None


def _get_session_or_none(token):
    try:
        uuid.UUID(str(token))
    except (ValueError, TypeError, AttributeError):
        return None
    return GuestChatSession.objects.filter(
        token=token).select_related('conversation', 'property', 'broker').first()


def _guest_messages(conversation, since_id=None):
    # الترتيب بالمفتاح التلقائي: created_at يتساوى بين الرسائل المتتابعة،
    # أما pk فيتقدّم دائماً فلا تفقد الاستطلاعات رسالة.
    qs = conversation.chat_messages.filter(is_deleted=False).select_related(
        'sender', 'guest_session', 'property', 'offer').prefetch_related(
        'attachments').order_by('id')
    if since_id:
        since_pk = ChatMessage.objects.filter(
            message_id=since_id).values_list('pk', flat=True).first()
        if since_pk:
            qs = qs.filter(pk__gt=since_pk)
    return qs[:GUEST_MESSAGES_PAGE_SIZE]


@require_POST
def guest_chat_start(request, slug):
    """إنشاء جلسة ضيف حول عقار ثم تحويل الزائر إلى صفحته."""
    prop = Property.objects.filter(slug=slug).first()
    if prop is None:
        return redirect('/')

    back_url = reverse('property_detail', kwargs={'slug': prop.slug})
    form = GuestStartForm(request.POST)
    if not form.is_valid():
        messages.error(request, 'تعذر بدء المحادثة. تحقق من الاسم ورقم الهاتف.')
        return HttpResponseRedirect(back_url)

    if _throttle(f'start:{_ip_hash(_client_ip(request))}:{prop.pk}',
                 START_LIMIT_PER_HOUR, 3600):
        messages.error(request, 'عدد المحاولات كبير جداً، حاول لاحقاً.')
        return HttpResponseRedirect(back_url)

    broker = resolve_property_broker(prop)
    if broker is None:
        messages.error(request, 'هذا العقار غير مرتبط بدلال يمكن مراسلته.')
        return HttpResponseRedirect(back_url)

    data = form.cleaned_data
    source = request.POST.get('source') or GuestChatSession.SOURCE_PAGE
    conversation = Conversation.objects.create(
        conversation_type=Conversation.TYPE_GUEST,
        name=f'زائر: {data["guest_name"]}',
        created_by=broker,
        is_active=True,
    )
    conversation.participants.add(broker)

    session = GuestChatSession.objects.create(
        property=prop,
        broker=broker,
        conversation=conversation,
        guest_name=data['guest_name'],
        guest_phone=data.get('guest_phone', ''),
        source=source if source in SOURCE_VALUES else GuestChatSession.SOURCE_PAGE,
        ip_hash=_ip_hash(_client_ip(request)),
        user_agent=(request.META.get('HTTP_USER_AGENT', '') or '')[:200],
        expires_at=timezone.now() + timedelta(days=SESSION_TTL_DAYS),
    )

    ChatMessage.objects.create(
        conversation=conversation, sender=None, guest_session=session,
        message_type=ChatMessage.TYPE_SYSTEM,
        content=f'{data["guest_name"]} بدأ محادثة حول {prop.display_title}')
    ChatMessage.objects.create(
        conversation=conversation, sender=None, guest_session=session,
        message_type=ChatMessage.TYPE_PROPERTY, property=prop)

    conversation.last_message_at = timezone.now()
    conversation.save(update_fields=['last_message_at', 'updated_at'])

    return HttpResponseRedirect(session.get_absolute_url())


def guest_chat_page(request, token):
    """صفحة محادثة الزائر (بدون تسجيل)."""
    session = _get_session_or_none(token)
    if session is None:
        return render(request, 'properties/guest_chat.html', {'invalid': True},
                      status=404)

    rows = [serialize_chat_message(m) for m in _guest_messages(session.conversation)]
    return render(request, 'properties/guest_chat.html', {
        'session': session,
        'property': session.property,
        'broker': session.broker,
        'chat_messages': rows,
        'can_send': session.is_active,
    })


@require_GET
def guest_chat_messages(request, token):
    """JSON للتحديث الدوري: ردود الدلال تظهر للزائر بدون إعادة تحميل الصفحة."""
    session = _get_session_or_none(token)
    if session is None:
        return JsonResponse({'success': False, 'error': 'غير موجود'}, status=404)

    since = (request.GET.get('since') or '').strip()
    try:
        since_id = uuid.UUID(since) if since else None
    except (ValueError, TypeError):
        since_id = None

    rows = [serialize_chat_message(m)
            for m in _guest_messages(session.conversation, since_id)]
    last_id = rows[-1]['message_id'] if rows else since
    return JsonResponse({
        'success': True,
        'messages': rows,
        'last_id': last_id,
        'can_send': session.is_active,
    })


@require_POST
def guest_chat_send(request, token):
    """إرسال رسالة من الزائر (نص فقط، بدون مرفقات)."""
    session = _get_session_or_none(token)
    if session is None:
        return render(request, 'properties/guest_chat.html', {'invalid': True},
                      status=404)

    page_url = session.get_absolute_url()
    if not session.is_active:
        messages.error(request, 'هذه المحادثة لم تعد متاحة.')
        return HttpResponseRedirect(page_url)

    content = (request.POST.get('content') or '').strip()
    if not content:
        messages.error(request, 'اكتب رسالة أولاً.')
        return HttpResponseRedirect(page_url)
    if len(content) > MAX_CONTENT_LENGTH:
        messages.error(request, 'الرسالة طويلة جداً.')
        return HttpResponseRedirect(page_url)

    client_id = f'{session.pk}:{_ip_hash(_client_ip(request))}'
    if (_throttle(f'send:{client_id}', SEND_LIMIT_PER_MINUTE, 60)
            or _throttle(f'send_hour:{client_id}', SEND_LIMIT_PER_HOUR, 3600)):
        messages.error(request, 'ترسل رسائل كثيرة، انتظر قليلاً.')
        return HttpResponseRedirect(page_url)

    try:
        MessageService.send_guest_message(session, content)
    except MessageServiceError as exc:
        messages.error(request, str(exc))
        return HttpResponseRedirect(page_url)

    return HttpResponseRedirect(page_url)


@require_POST
def guest_chat_close(request, token):
    """إغلاق الزائر لمحادثته."""
    session = _get_session_or_none(token)
    if session is None:
        return render(request, 'properties/guest_chat.html', {'invalid': True},
                      status=404)
    session.close()
    messages.info(request, 'تم إغلاق المحادثة.')
    return HttpResponseRedirect(session.get_absolute_url())


def _can_manage_property(user, prop):
    if user.is_superuser:
        return True
    if prop.owner_id == user.id:
        return True
    broker = getattr(prop, 'broker', None)
    if broker is not None and broker.user_id == user.id:
        return True
    office = getattr(prop, 'office', None) or getattr(broker, 'office', None)
    return bool(office) and Broker.objects.filter(user=user, office=office).exists()


@require_GET
def property_qr(request, slug):
    """رمز PNG لرابط صفحة العقار العام، لصاحب الإعلان والدلال وأعضاء مكتبه."""
    if not request.user.is_authenticated:
        return HttpResponseRedirect(
            f"{reverse('login')}?next={reverse('property_qr', kwargs={'slug': slug})}")

    prop = Property.objects.filter(slug=slug).first()
    if prop is None or not _can_manage_property(request.user, prop):
        raise Http404('لا يمكن عرض رمز QR لهذا العقار')

    import qrcode

    scheme = 'https' if request.is_secure() else 'http'
    url = (f"{scheme}://{request.get_host()}"
           f"{reverse('property_detail', kwargs={'slug': prop.slug})}")

    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M,
                       box_size=8, border=2)
    qr.add_data(url)
    qr.make(fit=True)

    response = HttpResponse(content_type='image/png')
    qr.make_image(fill_color='#111111', back_color='white').save(response, 'PNG')
    response['Cache-Control'] = 'private, max-age=3600'
    return response
