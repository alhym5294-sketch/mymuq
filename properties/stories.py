"""قصص القنوات — إنشاء وتتبّع ومحاضرة "المشاهدون" فوق ChannelContent/StoryView.

المسارات: /api/stories/… (JSON) وصفحة اللوحة /dashboard/stories/.
القصة هي ChannelContent بنوع ``story`` وحالة ``published``، وتنتهي بعد
``expires_at`` (افتراضياً 24 ساعة من النشر، قابلة للتمديد حتى 7 أيام).
"""

import json
import logging
from datetime import timedelta

from django.db.models import F
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from .models import BrokerChannel, ChannelContent, StoryView

logger = logging.getLogger('properties')

DEFAULT_DURATION_HOURS = 24
MAX_DURATION_HOURS = 168
MAX_FEED_ITEMS = 200


def _error(message, status=400, code='story_error'):
    return JsonResponse({'success': False, 'error': message, 'error_code': code},
                        status=status)


def _json_body(request):
    if request.content_type and 'multipart' in request.content_type:
        return request.POST.dict()
    if request.content_type and 'json' in request.content_type:
        try:
            return json.loads(request.body.decode('utf-8') or '{}')
        except (ValueError, UnicodeDecodeError):
            return None
    return None


def _user_channel(user):
    if not user.is_authenticated:
        return None
    return BrokerChannel.objects.filter(broker__user=user).first()


def _is_owner(user, story):
    return (user.is_authenticated
            and story.channel.broker.user_id == user.id)


def _fallback_deadline(story):
    anchor = story.published_at or story.created_at
    if anchor is None:
        return None
    return anchor + timedelta(hours=DEFAULT_DURATION_HOURS)


def _deadline(story):
    return story.expires_at or _fallback_deadline(story)


def _is_active(story, now=None):
    deadline = _deadline(story)
    if deadline is None:
        return False
    return deadline > (now or timezone.now())


def _remaining_seconds(story, now=None):
    deadline = _deadline(story)
    if deadline is None:
        return 0
    return max(0, int((deadline - (now or timezone.now())).total_seconds()))


def _media_url(field):
    try:
        return field.url if field else None
    except ValueError:
        return None


def _story_payload(story, viewed=False):
    prop = getattr(story, 'property', None)
    return {
        'id': story.id,
        'title': story.title,
        'content': story.content,
        'status': story.status,
        'image_url': _media_url(story.image),
        'video_url': _media_url(story.video),
        'property': {'id': prop.id, 'title': prop.title, 'slug': prop.slug} if prop else None,
        'created_at': story.created_at.isoformat(),
        'published_at': story.published_at.isoformat() if story.published_at else None,
        'expires_at': story.expires_at.isoformat() if story.expires_at else None,
        'remaining_seconds': _remaining_seconds(story),
        'views_count': story.views_count,
        'viewed': viewed,
    }


def _channel_payload(channel):
    return {
        'id': channel.id,
        'name': channel.name,
        'slug': channel.slug,
        'logo_url': _media_url(channel.logo),
    }


def _viewed_ids(story_ids, user):
    if not (user and user.is_authenticated):
        return set()
    return set(StoryView.objects.filter(user=user, story_id__in=story_ids)
               .values_list('story_id', flat=True))


@require_GET
def stories_feed_api(request):
    """آخر القصص النشطة مجمّعة حسب القناة، مع تعليمات "شوهدت" للمستخدم."""
    now = timezone.now()
    stories = (ChannelContent.objects
               .filter(content_type='story', status='published')
               .select_related('channel', 'channel__broker', 'property')
               .order_by('channel_id', 'created_at')[:MAX_FEED_ITEMS * 2])

    active = [s for s in stories if _is_active(s, now)]
    if len(active) > MAX_FEED_ITEMS:
        active = active[:MAX_FEED_ITEMS]

    viewed = _viewed_ids([s.id for s in active], request.user)
    channels = {}
    for s in active:
        group = channels.setdefault(s.channel_id, {
            'channel': _channel_payload(s.channel),
            'stories': [],
            'has_unseen': False,
        })
        payload = _story_payload(s, viewed=(s.id in viewed))
        if not payload['viewed']:
            group['has_unseen'] = True
        group['stories'].append(payload)

    groups = sorted(channels.values(),
                    key=lambda g: g['stories'][-1]['created_at'], reverse=True)
    return JsonResponse({'success': True, 'results': groups,
                         'server_time': now.isoformat()})


@require_POST
def story_create_api(request):
    """إنشاء قصة لقناة المستخدم (JSON أو multipart مع حقل image)."""
    channel = _user_channel(request.user)
    if channel is None:
        return _error('يجب أن تملك قناة لنشر القصص', status=403, code='no_channel')

    body = _json_body(request)
    if body is None:
        return _error('جسم الطلب غير صالح (JSON أو multipart)', code='invalid_body')

    title = (body.get('title') or '').strip()
    if not title or len(title) > 200:
        return _error('العنوان مطلوب (حتى 200 حرف)', code='title_required')

    try:
        hours = int(body.get('duration_hours') or DEFAULT_DURATION_HOURS)
    except (TypeError, ValueError):
        return _error('duration_hours يجب أن يكون رقماً', code='invalid_duration')
    if not 1 <= hours <= MAX_DURATION_HOURS:
        return _error(f'Mدة القصة بين 1 و{MAX_DURATION_HOURS} ساعة', code='invalid_duration')

    property_obj = None
    raw_property = body.get('property_id')
    if raw_property not in (None, ''):
        from .models import Property
        property_obj = Property.objects.filter(pk=raw_property).first()
        if property_obj is None:
            return _error('العقار غير موجود', status=404, code='property_not_found')

    story = ChannelContent.objects.create(
        channel=channel,
        content_type='story',
        status='published',
        title=title,
        content=(body.get('content') or '').strip(),
        image=request.FILES.get('image'),
        published_at=timezone.now(),
        expires_at=timezone.now() + timedelta(hours=hours),
        property=property_obj,
    )
    logger.info('story %s created in channel %s by user %s',
                story.id, channel.id, request.user.username)
    return JsonResponse({'success': True, 'story': _story_payload(story)}, status=201)


@require_GET
def story_detail_api(request, story_id):
    story = get_object_or_404(
        ChannelContent.objects.select_related('channel__broker', 'property'),
        pk=story_id, content_type='story')
    if not _is_active(story):
        return _error('انتهت هذه القصة', status=410, code='story_expired')
    viewed = story.id in _viewed_ids([story.id], request.user)
    return JsonResponse({'success': True, 'story': _story_payload(story, viewed),
                         'channel': _channel_payload(story.channel)})


@require_POST
def story_view_mark_api(request, story_id):
    """تسجيل مشاهدة القصة لمرة واحدة لكل مستخدم (idempotent)."""
    if not request.user.is_authenticated:
        return _error('تحتاج تسجيل الدخول', status=401, code='login_required')
    story = get_object_or_404(
        ChannelContent.objects.select_related('channel__broker'),
        pk=story_id, content_type='story')
    if not _is_active(story):
        return _error('انتهت هذه القصة', status=410, code='story_expired')

    obj, created = StoryView.objects.get_or_create(story=story, user=request.user)
    if created:
        ChannelContent.objects.filter(pk=story.pk).update(views_count=F('views_count') + 1)
        story.refresh_from_db(fields=['views_count'])
    return JsonResponse({'success': True, 'viewed': True,
                         'views_count': story.views_count, 'new': created})


@require_GET
def story_viewers_api(request, story_id):
    """قائمة من شاهدوا قصة — لصاحب القناة فقط."""
    story = get_object_or_404(
        ChannelContent.objects.select_related('channel__broker'),
        pk=story_id, content_type='story')
    if not (_is_owner(request.user, story) or request.user.is_staff):
        return _error('غير مسموح', status=403, code='forbidden')
    views = (story.story_views
             .select_related('user')
             .order_by('-viewed_at')[:500])
    return JsonResponse({
        'success': True,
        'viewers': [{
            'username': v.user.username,
            'viewed_at': v.viewed_at.isoformat(),
        } for v in views],
        'total': story.views_count,
    })


@require_POST
def story_delete_api(request, story_id):
    """حذف قصة — لصاحب القناة أو الموظفين. تُقبَل POST بدلاً من DELETE لتجنّب CSRF المعقّد."""
    story = get_object_or_404(ChannelContent.objects.select_related('channel__broker'),
                              pk=story_id, content_type='story')
    if not (_is_owner(request.user, story) or request.user.is_staff):
        return _error('غير مسموح', status=403, code='forbidden')
    story.delete()
    return JsonResponse({'success': True, 'deleted_id': story_id})


@require_GET
def stories_page(request):
    """لوحة القصص: حلقة القنوات + مشغّل القصة + نموذج الإنشاء للدلال."""
    if not request.user.is_authenticated:
        return render(request, 'properties/stories.html', {
            'channel': None, 'need_login': True,
        })
    return render(request, 'properties/stories.html', {
        'channel': _user_channel(request.user),
        'need_login': False,
    })
