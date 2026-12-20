"""قصص المستخدمين الشخصية — مثل Instagram Stories"""

import json
import logging
from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.db.models import F, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from .models import (User, UserCloseFriend, UserStory, UserStoryPollVote,
                     UserStoryReaction, UserStoryView, MutedUser)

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


def _story_payload(story, viewed=False):
    return {
        'id': story.id,
        'user': {
            'id': story.user.id,
            'username': story.user.username,
            'display_name': story.user.get_full_name() or story.user.username,
            'avatar_url': _get_avatar_url(story.user),
        },
        'content': story.content,
        'image_url': story.image.url if story.image else None,
        'video_url': story.video.url if story.video else None,
        'created_at': story.created_at.isoformat(),
        'expires_at': story.expires_at.isoformat(),
        'remaining_seconds': _remaining_seconds(story),
        'views_count': story.views_count,
        'viewed': viewed,
        'is_mine': False,  # Set properly by callers with request context
        'poll': _story_poll_payload(story),
        'shared_post': _shared_post_payload(story.shared_post) if story.shared_post_id else None,
        'reactions': _story_reactions_payload(story),
        'is_close_friends': story.is_close_friends,
        'scheduled_at': story.scheduled_at.isoformat() if story.scheduled_at else None,
        'scheduled': bool(story.scheduled_at and story.scheduled_at > timezone.now()),
    }


def _story_reactions_payload(story):
    """ملخص تفاعلات الإيموجي على القصة"""
    summary = {}
    total = 0
    for emoji in story.reactions.values_list('emoji', flat=True):
        summary[emoji] = summary.get(emoji, 0) + 1
        total += 1
    return {'summary': summary, 'total': total}


def _shared_post_payload(post):
    """بطاقة منشور مشارك داخل قصة"""
    author = post.user
    return {
        'id': post.id,
        'content': (post.content or '')[:200],
        'image_url': post.image.url if post.image else None,
        'author_name': author.get_full_name() or author.username,
        'author_username': author.username,
        'profile_url': f'/profile/{author.username}/',
        'post_url': f'/post/{post.id}/',
        'created_at': post.created_at.isoformat(),
    }


def _story_poll_payload(story, request_user=None):
    """بيانات استطلاع القصة إن وجدت"""
    if not story.poll_question or not story.poll_options:
        return None
    options = story.poll_options if isinstance(story.poll_options, list) else []
    counts = [0] * len(options)
    for v in story.poll_votes.all():
        if 0 <= v.option_index < len(counts):
            counts[v.option_index] += 1
    my_vote = None
    if request_user and request_user.is_authenticated:
        mv = story.poll_votes.filter(user=request_user).first()
        if mv:
            my_vote = mv.option_index
    return {
        'question': story.poll_question,
        'options': options,
        'choices': [{'text': options[i], 'count': counts[i]}
                    for i in range(len(options))],
        'total': sum(counts),
        'my_vote': my_vote,
    }


def _get_avatar_url(user):
    """Get user avatar URL if available"""
    try:
        profile = getattr(user, 'user_profile', None)
        if profile and profile.profile_image:
            return profile.profile_image.url
        broker = getattr(user, 'broker_profile', None)
        if broker and broker.profile_image:
            return broker.profile_image.url
    except Exception:
        pass
    return None


def _remaining_seconds(story):
    now = timezone.now()
    remaining = story.expires_at - now
    return max(0, int(remaining.total_seconds()))


def _is_active(story, now=None):
    now = now or timezone.now()
    if story.expires_at <= now:
        return False
    if story.scheduled_at and story.scheduled_at > now:
        return False
    return True


def _viewed_ids(story_ids, user):
    if not (user and user.is_authenticated):
        return set()
    return set(UserStoryView.objects.filter(viewer=user, story_id__in=story_ids)
               .values_list('story_id', flat=True))


@require_GET
def user_stories_feed_api(request):
    """آخر قصص المستخدمين النشطة مجمّعة حسب المستخدم"""
    now = timezone.now()
    stories = (UserStory.objects
               .filter(expires_at__gt=now)
               .filter(Q(scheduled_at__isnull=True)
                       | Q(scheduled_at__lte=now))
               .select_related('user', 'shared_post__user')
               .prefetch_related('reactions', 'poll_votes')
               .order_by('user_id', 'created_at')[:MAX_FEED_ITEMS * 2])

    # قصص "للمقربين فقط" — تظهر لصاحبها ولمقربيه فقط
    # كتم المستخدمين — لا تظهر قصص المكتومين
    muted_ids = set()
    if request.user.is_authenticated:
        muted_ids = set(MutedUser.objects.filter(muter=request.user)
                       .values_list('muted_id', flat=True))
    if request.user.is_authenticated:
        allowed_owner_ids = set(
            UserCloseFriend.objects.filter(friend=request.user)
            .values_list('owner_id', flat=True))
        allowed_owner_ids.add(request.user.id)
        stories = [s for s in stories
                   if not s.is_close_friends or s.user_id in allowed_owner_ids]
        stories = [s for s in stories if s.user_id not in muted_ids]
    else:
        stories = [s for s in stories if not s.is_close_friends]

    active = [s for s in stories if _is_active(s, now)]
    if len(active) > MAX_FEED_ITEMS:
        active = active[:MAX_FEED_ITEMS]

    viewed = _viewed_ids([s.id for s in active], request.user)
    my_rx = {}
    if request.user.is_authenticated:
        for sid, emoji in (UserStoryReaction.objects
                           .filter(story_id__in=[s.id for s in active],
                                   user=request.user)
                           .values_list('story_id', 'emoji')):
            my_rx[sid] = emoji
    users = {}
    for s in active:
        group = users.setdefault(s.user_id, {
            'user': _story_payload(s)['user'],
            'stories': [],
            'has_unseen': False,
        })
        payload = _story_payload(s, viewed=(s.id in viewed))
        payload['is_mine'] = (request.user.is_authenticated and s.user_id == request.user.id)
        payload['my_reaction'] = my_rx.get(s.id)
        if not payload['viewed']:
            group['has_unseen'] = True
        group['stories'].append(payload)

    groups = sorted(users.values(),
                    key=lambda g: g['stories'][-1]['created_at'], reverse=True)
    return JsonResponse({'success': True, 'results': groups,
                         'server_time': now.isoformat()})


@login_required
@require_POST
def user_story_create_api(request):
    """إنشاء قصة شخصية (JSON أو multipart)"""
    body = _json_body(request)
    if body is None:
        return _error('جسم الطلب غير صالح (JSON أو multipart)', code='invalid_body')

    content = (body.get('content') or '').strip()
    image = request.FILES.get('image')
    video = request.FILES.get('video')

    # Must have at least content, image, or video
    if not content and not image and not video:
        return _error('يجب إضافة نص أو صورة أو فيديو', code='empty_story')

    try:
        hours = int(body.get('duration_hours') or DEFAULT_DURATION_HOURS)
    except (TypeError, ValueError):
        return _error('duration_hours يجب أن يكون رقماً', code='invalid_duration')
    if not 1 <= hours <= MAX_DURATION_HOURS:
        return _error(f'مدة القصة بين 1 و{MAX_DURATION_HOURS} ساعة', code='invalid_duration')

    now = timezone.now()
    # استطلاع اختياري
    poll_question = (body.get('poll_question') or '').strip()[:300]
    poll_options = []
    poll_raw = body.get('poll_options')
    if poll_raw:
        try:
            poll_options = json.loads(poll_raw) if isinstance(poll_raw, str) else poll_raw
            if isinstance(poll_options, list):
                poll_options = [str(o).strip()[:120] for o in poll_options if str(o).strip()][:4]
            else:
                poll_options = []
        except Exception:
            poll_options = []
    if not (2 <= len(poll_options) <= 4):
        poll_question, poll_options = '', None
    close_friends = str(body.get('is_close_friends') or '').lower() in ('1', 'true', 'on')
    # جدولة اختيارية — datetime-local أو ISO
    scheduled_at = None
    sched_raw = (body.get('scheduled_at') or '').strip()
    if sched_raw:
        from django.utils.dateparse import parse_datetime
        scheduled_at = parse_datetime(sched_raw.replace(' ', 'T'))
        if scheduled_at and timezone.is_naive(scheduled_at):
            from django.utils import timezone as _tz
            scheduled_at = _tz.make_aware(scheduled_at)
        if scheduled_at and scheduled_at <= now + timedelta(minutes=2):
            scheduled_at = None  # وقت قريب جداً = انشر الآن
    publish_at = scheduled_at or now
    story = UserStory.objects.create(
        user=request.user,
        content=content[:2000],  # Limit content length
        image=image,
        video=video,
        created_at=now,
        expires_at=publish_at + timedelta(hours=hours),
        scheduled_at=scheduled_at,
        poll_question=poll_question,
        poll_options=poll_options,
        is_close_friends=close_friends,
    )
    logger.info('user story %s created by user %s', story.id, request.user.username)
    payload = _story_payload(story)
    payload['is_mine'] = True
    return JsonResponse({'success': True, 'story': payload}, status=201)


@require_GET
def user_story_detail_api(request, story_id):
    story = get_object_or_404(
        UserStory.objects.select_related('user'),
        pk=story_id)
    if not _is_active(story):
        return _error('انتهت هذه القصة', status=410, code='story_expired')
    viewed = story.id in _viewed_ids([story.id], request.user)
    payload = _story_payload(story, viewed)
    payload['is_mine'] = (request.user.is_authenticated and story.user_id == request.user.id)
    return JsonResponse({'success': True, 'story': payload})


@login_required
@require_POST
def user_story_view_mark_api(request, story_id):
    """تسجيل مشاهدة القصة لمرة واحدة لكل مستخدم"""
    story = get_object_or_404(UserStory, pk=story_id)
    if not _is_active(story):
        return _error('انتهت هذه القصة', status=410, code='story_expired')

    obj, created = UserStoryView.objects.get_or_create(story=story, viewer=request.user)
    if created:
        UserStory.objects.filter(pk=story.pk).update(views_count=F('views_count') + 1)
        story.refresh_from_db(fields=['views_count'])
        if story.user_id != request.user.id:
            try:
                from .utils import create_notification
                create_notification(
                    story.user,
                    'story_view',
                    'مشاهدة قصة',
                    f'{request.user.get_full_name() or request.user.username} شاهد قصتك',
                    link=f'/profile/{request.user.username}/',
                    metadata={'story_id': story.id, 'viewer_id': request.user.id},
                )
            except Exception:
                pass
    return JsonResponse({'success': True, 'viewed': True,
                         'views_count': story.views_count, 'new': created})


@login_required
@require_GET
def user_story_viewers_api(request, story_id):
    """قائمة من شاهدوا القصة — لصاحب القصة فقط"""
    story = get_object_or_404(UserStory, pk=story_id)
    if not (story.user_id == request.user.id or request.user.is_staff):
        return _error('غير مسموح', status=403, code='forbidden')
    views = (story.views
             .select_related('viewer')
             .order_by('-viewed_at')[:500])
    return JsonResponse({
        'success': True,
        'viewers': [{
            'username': v.viewer.username,
            'display_name': v.viewer.get_full_name() or v.viewer.username,
            'viewed_at': v.viewed_at.isoformat(),
        } for v in views],
        'total': story.views_count,
    })


@login_required
@require_POST
def user_story_poll_vote_api(request, story_id):
    """التصويت على استطلاع قصة"""
    story = get_object_or_404(UserStory.objects.prefetch_related('poll_votes'), pk=story_id)
    if not _is_active(story):
        return _error('انتهت هذه القصة', status=410, code='story_expired')
    if not story.poll_question or not story.poll_options:
        return _error('لا يوجد استطلاع', code='no_poll')
    body = _json_body(request) or {}
    try:
        idx = int(body.get('option', -1))
    except (TypeError, ValueError):
        idx = -1
    if idx < 0 or idx >= len(story.poll_options):
        return _error('خيار غير صالح', code='invalid_option')
    UserStoryPollVote.objects.update_or_create(
        story=story, user=request.user, defaults={'option_index': idx})
    return JsonResponse({'success': True,
                         'poll': _story_poll_payload(story, request.user)})


@login_required
@require_POST
def user_story_delete_api(request, story_id):
    """حذف قصة — لصاحب القصة أو الموظفين"""
    story = get_object_or_404(UserStory, pk=story_id)
    if not (story.user_id == request.user.id or request.user.is_staff):
        return _error('غير مسموح', status=403, code='forbidden')
    story.delete()
    return JsonResponse({'success': True, 'deleted_id': story_id})


@login_required
@require_POST
def user_story_reply_api(request, story_id):
    """الرد على قصة — يرسل رسالة مباشرة لصاحبها"""
    from .models import UserBlock, UserDM
    story = get_object_or_404(UserStory, pk=story_id)
    if not _is_active(story):
        return _error('انتهت هذه القصة', status=410, code='story_expired')
    if story.user_id == request.user.id:
        return _error('لا يمكنك الرد على قصتك', code='self_reply')
    owner = story.user
    if UserBlock.objects.filter(blocker=request.user, blocked=owner).exists() or \
       UserBlock.objects.filter(blocker=owner, blocked=request.user).exists():
        return _error('لا يمكن إرسال الرسالة', status=403, code='blocked')
    body = _json_body(request) or request.POST
    text = (body.get('content') or body.get('reply') or '').strip()[:1000]
    if not text:
        return _error('الرد فارغ', code='empty')
    content = f'📖 رد على قصتك:\n{text}'
    dm = UserDM.objects.create(sender=request.user, receiver=owner,
                               content=content,
                               card_type='story_reply',
                               card_data={'story_id': story.id})
    try:
        from .utils import create_notification
        create_notification(
            owner, 'message', 'رد على قصتك',
            f'{request.user.get_full_name() or request.user.username} رد على قصتك',
            link=f'/chat/{request.user.id}/',
            metadata={'story_id': story.id})
    except Exception:
        pass
    logger.info('story reply %s -> user %s', story.id, owner.username)
    return JsonResponse({'success': True, 'message_id': dm.id}, status=201)
