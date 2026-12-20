"""امتدادات APIs اجتماعية — إعجابات، مشاهدات قصص، استكشاف، غرف مباشرة"""

from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.db.models import F, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

import re

from .models import (LiveRoom, LiveRoomMessage, MutedUser,
                     PropertyPriceAlert, User,
                     UserBlock, UserCloseFriend, UserCollection, UserCommentLike,
                     UserDM,
                     UserFavorite, UserFollowRequest, UserFollowedTag, UserNote,
                     UserPost, UserPostComment, UserPostDraft, UserPostLike,
                     UserProfile, UserQuickReply, UserSavedPost, UserStory,
                     UserStoryReaction)
from .user_social import (_error, _likes_count_for, _parse_scheduled_at,
                          _poll_payload, _post_images, _repost_info,
                          _user_payload)
from .utils import create_notification


# ==================== الإعجابات والمشاهدات ====================

@login_required
@require_GET
def post_likers_api(request, post_id):
    """قائمة من أعجبوا بمنشور"""
    post = get_object_or_404(UserPost, pk=post_id)
    likes = post.likes.select_related('user').order_by('-created_at')[:200]
    return JsonResponse({
        'success': True,
        'likes_count': _likes_count_for(post),
        'likers': [_user_payload(l.user, request.user) for l in likes],
    })


# ==================== مشاركة منشور كقصة ====================

@login_required
@require_POST
def post_share_to_story_api(request, post_id):
    """مشاركة منشور كقصة — بطاقة رابط للمنشور"""
    from datetime import timedelta
    post = get_object_or_404(UserPost.objects.select_related('user'), pk=post_id)
    story = UserStory.objects.create(
        user=request.user,
        content=(request.POST.get('note') or '').strip()[:500],
        shared_post=post,
        expires_at=timezone.now() + timedelta(hours=24),
    )
    return JsonResponse({
        'success': True,
        'story_id': story.id,
    }, status=201)


# ==================== الاستكشاف والهاشتاقات ====================

def _explore_post_payload(post, request_user, liked_ids, saved_ids):
    now = timezone.now()
    return {
        'id': post.id,
        'content': post.content,
        'image_url': post.image.url if post.image else None,
        'images': _post_images(post),
        'created_at': post.created_at.isoformat(),
        'likes_count': _likes_count_for(post),
        'comments_count': post.comments.count(),
        'reposts_count': post.reposts.count(),
        'views_count': post.post_views.count(),
        'liked': post.id in liked_ids,
        'saved': post.id in saved_ids,
        'is_mine': post.user_id == request_user.id,
        'can_delete': (post.user_id == request_user.id
                       or request_user.is_staff),
        'repost': _repost_info(post),
        'repost_comment': post.repost_comment if post.repost_of_id else '',
        'is_pinned': post.is_pinned,
        'scheduled_at': post.scheduled_at.isoformat() if post.scheduled_at else None,
        'scheduled': bool(post.scheduled_at and post.scheduled_at > now),
        'hashtags': post.hashtags or [],
        'mood': post.mood,
        'is_edited': post.is_edited,
        'comments_enabled': post.comments_enabled,
        'reposts_enabled': post.reposts_enabled,
        'comments_audience': getattr(post, 'comments_audience', 'everyone'),
        'poll': (_poll_payload(post.poll, request_user)
                 if hasattr(post, 'poll') else None),
        'user': _user_payload(post.user, request_user),
    }


def _visible_posts_qs(request_user):
    """منشورات ظاهرة — بدون المحظورين والمكتومين والحسابات الخاصة وبدون المجدولة"""
    now = timezone.now()
    hidden = hidden_user_ids(request_user)
    hidden |= private_hidden_ids(request_user)
    return (UserPost.objects
            .exclude(user_id__in=hidden)
            .exclude(is_archived=True)
            .exclude(hidden_by__user=request_user)
            .filter(Q(scheduled_at__isnull=True)
                    | Q(scheduled_at__lte=now)
                    | Q(user=request_user))
            .select_related('user')
            .prefetch_related('likes', 'comments', 'extra_images',
                              'reposts', 'post_views', 'poll', 'poll__votes'))


@login_required
@require_GET
def explore_api(request):
    """الاستكشاف — الرائج هذا الأسبوع + أكثر الهاشتاقات + منشورات جديدة"""
    now = timezone.now()
    week_ago = now - timezone.timedelta(days=7)

    def _score(p):
        age_hours = max((now - p.created_at).total_seconds() / 3600.0, 0.1)
        engagement = (p.likes.count() * 3 + p.comments.count() * 2
                      + p.reposts.count() * 2 + p.post_views.count() * 0.2)
        return engagement + 10.0 / (1.0 + age_hours / 24.0)

    # استبعاد المنشورات الحاملة لوسوم أو كلمات مكتومة (ما عدا منشوراتي)
    from .models import UserMutedTag, UserMutedWord
    muted_tags = {t.lower() for t in UserMutedTag.objects
                  .filter(user=request.user).values_list('tag', flat=True)}
    muted_words = [w.lower() for w in UserMutedWord.objects
                   .filter(user=request.user).values_list('word', flat=True)]

    def _not_muted(p):
        if p.user_id == request.user.id:
            return True
        if any((h or '').lower() in muted_tags for h in (p.hashtags or [])):
            return False
        content = (p.content or '').lower()
        return not any(w and w in content for w in muted_words)

    trending = sorted(
        [p for p in _visible_posts_qs(request.user)
         .filter(created_at__gte=week_ago)
         .order_by('-created_at')[:200] if _not_muted(p)],
        key=_score, reverse=True)[:20]
    latest = [p for p in _visible_posts_qs(request.user)
              .order_by('-created_at')[:20] if _not_muted(p)]

    tag_counts = {}
    for p in [x for x in _visible_posts_qs(request.user)
              .order_by('-created_at')[:300] if _not_muted(x)]:
        for t in (p.hashtags or []):
            key = t.lower()
            tag_counts[key] = tag_counts.get(key, 0) + 1
    top_tags = sorted(tag_counts.items(), key=lambda x: -x[1])[:20]

    posts = trending + [p for p in latest if p not in trending]
    liked_ids = set(UserPostLike.objects
                    .filter(user=request.user, post__in=posts)
                    .values_list('post_id', flat=True))
    saved_ids = set(UserSavedPost.objects
                    .filter(user=request.user, post__in=posts)
                    .values_list('post_id', flat=True))

    return JsonResponse({
        'success': True,
        'trending': [_explore_post_payload(p, request.user, liked_ids, saved_ids)
                     for p in trending],
        'latest': [_explore_post_payload(p, request.user, liked_ids, saved_ids)
                   for p in latest],
        'tags': [{'tag': t, 'count': c} for t, c in top_tags],
    })


@login_required
@require_GET
def explore_tag_api(request, tag):
    """منشورات هاشتاق معين"""
    tag = (tag or '').strip().lstrip('#')[:50]
    if not tag:
        return _error('هاشتاق فارغ', code='empty')
    posts = list(_visible_posts_qs(request.user)
                 .filter(hashtags__contains=[tag])
                 .order_by('-created_at')[:60])
    liked_ids = set(UserPostLike.objects
                    .filter(user=request.user, post__in=posts)
                    .values_list('post_id', flat=True))
    saved_ids = set(UserSavedPost.objects
                    .filter(user=request.user, post__in=posts)
                    .values_list('post_id', flat=True))
    return JsonResponse({
        'success': True,
        'tag': tag,
        'posts': [_explore_post_payload(p, request.user, liked_ids, saved_ids)
                  for p in posts],
    })


# ==================== الغرف المباشرة ====================

def _room_payload(room, request_user):
    return {
        'id': room.id,
        'title': room.title,
        'description': room.description,
        'cover_url': room.cover.url if room.cover else None,
        'status': room.status,
        'status_label': dict(LiveRoom.STATUS_CHOICES).get(room.status, room.status),
        'scheduled_at': room.scheduled_at.isoformat() if room.scheduled_at else None,
        'started_at': room.started_at.isoformat() if room.started_at else None,
        'ended_at': room.ended_at.isoformat() if room.ended_at else None,
        'listeners_count': room.listeners_count,
        'created_at': room.created_at.isoformat(),
        'is_mine': room.host_id == request_user.id,
        'host': _user_payload(room.host, request_user),
        'url': f'/rooms/{room.id}/',
    }


@login_required
@require_GET
def rooms_list_api(request):
    """قائمة الغرف — المباشرة أولاً ثم المجدولة"""
    rooms = list(LiveRoom.objects.select_related('host')
                 .order_by('-created_at')[:100])
    order = {LiveRoom.STATUS_LIVE: 0, LiveRoom.STATUS_SCHEDULED: 1,
             LiveRoom.STATUS_ENDED: 2}
    rooms = sorted(rooms, key=lambda r: (order.get(r.status, 3),
                                         -r.created_at.timestamp()))[:50]
    return JsonResponse({
        'success': True,
        'rooms': [_room_payload(r, request.user) for r in rooms],
    })


@login_required
@require_POST
def room_create_api(request):
    """إنشاء غرفة مباشرة"""
    title = (request.POST.get('title') or '').strip()[:150]
    description = (request.POST.get('description') or '').strip()[:1000]
    cover = request.FILES.get('cover')
    go_live = (request.POST.get('go_live') or '') in ('1', 'true', 'on')
    if len(title) < 3:
        return _error('عنوان الغرفة قصير', code='title_short')
    if cover and cover.size > 5 * 1024 * 1024:
        return _error('الصورة كبيرة جداً', code='file_too_large')
    now = timezone.now()
    room = LiveRoom.objects.create(
        host=request.user,
        title=title,
        description=description,
        cover=cover,
        status=LiveRoom.STATUS_LIVE if go_live else LiveRoom.STATUS_SCHEDULED,
        scheduled_at=None if go_live else _parse_scheduled_at(
            request.POST.get('scheduled_at')),
        started_at=now if go_live else None,
    )
    try:
        create_notification(
            request.user, 'system', 'غرفتك جاهزة',
            f'تم إنشاء غرفة "{title}"',
            link=f'/rooms/{room.id}/',
            metadata={'room_id': room.id},
        )
    except Exception:
        pass
    return JsonResponse({
        'success': True,
        'room': _room_payload(room, request.user),
    }, status=201)


@login_required
@require_GET
def room_detail_api(request, room_id):
    """تفاصيل غرفة + آخر الرسائل"""
    room = get_object_or_404(LiveRoom.objects.select_related('host'), pk=room_id)
    messages = (room.messages.select_related('user')
                .order_by('-created_at')[:100])
    return JsonResponse({
        'success': True,
        'room': _room_payload(room, request.user),
        'messages': [{
            'id': m.id,
            'content': m.content,
            'created_at': m.created_at.isoformat(),
            'is_mine': m.user_id == request.user.id,
            'user': _user_payload(m.user, request.user),
        } for m in reversed(list(messages))],
    })


@login_required
@require_POST
def room_message_api(request, room_id):
    """إرسال رسالة لغرفة"""
    room = get_object_or_404(LiveRoom, pk=room_id)
    if room.status == LiveRoom.STATUS_ENDED:
        return _error('الغرفة انتهت', code='room_ended')
    content = (request.POST.get('content') or '').strip()
    if not content:
        return _error('الرسالة فارغة', code='empty')
    if len(content) > 500:
        return _error('الرسالة طويلة', code='too_long')
    msg = LiveRoomMessage.objects.create(room=room, user=request.user,
                                         content=content)
    return JsonResponse({
        'success': True,
        'message': {
            'id': msg.id,
            'content': msg.content,
            'created_at': msg.created_at.isoformat(),
            'is_mine': True,
            'user': _user_payload(request.user, request.user),
        },
    }, status=201)


@login_required
@require_POST
def room_control_api(request, room_id):
    """تحكم المضيف — بدء/إنهاء الغرفة"""
    room = get_object_or_404(LiveRoom, pk=room_id)
    if room.host_id != request.user.id and not request.user.is_staff:
        return _error('غير مسموح', status=403, code='forbidden')
    action = (request.POST.get('action') or '').strip()
    now = timezone.now()
    if action == 'start':
        room.status = LiveRoom.STATUS_LIVE
        room.started_at = now
        room.scheduled_at = None
    elif action == 'end':
        room.status = LiveRoom.STATUS_ENDED
        room.ended_at = now
    else:
        return _error('إجراء غير معروف', code='bad_action')
    room.save()
    return JsonResponse({'success': True, 'room': _room_payload(room, request.user)})


@login_required
@require_POST
def room_heartbeat_api(request, room_id):
    """نبضة حضور — تحديث عداد المستمعين"""
    room = get_object_or_404(LiveRoom, pk=room_id)
    key = f'room_view_{room_id}_{request.user.id}'
    fresh = cache.add(key, 1, timeout=120)
    if fresh:
        LiveRoom.objects.filter(pk=room_id).update(
            listeners_count=F('listeners_count') + 1)
    return JsonResponse({'success': True,
                         'listeners_count': LiveRoom.objects.get(pk=room_id).listeners_count})


# ==================== المفضلة ====================

def _fav_payload(fav, request_user):
    if fav.target_type == UserFavorite.TYPE_POST and fav.post_id:
        p = fav.post
        return {
            'id': fav.id,
            'type': 'post',
            'post_id': p.id,
            'content': (p.content or '')[:140],
            'image_url': p.image.url if p.image else None,
            'author': _user_payload(p.user, request_user),
            'post_url': f'/post/{p.id}/',
            'created_at': fav.created_at.isoformat(),
        }
    if fav.target_type == UserFavorite.TYPE_USER and fav.target_user_id:
        u = fav.target_user
        return {
            'id': fav.id,
            'type': 'user',
            'user': _user_payload(u, request_user),
            'created_at': fav.created_at.isoformat(),
        }
    return None


@login_required
@require_POST
def favorite_toggle_api(request):
    """إضافة/إزالة مفضلة — type=post&target_id= أو type=user&target_id="""
    target_type = (request.POST.get('type') or '').strip()
    try:
        target_id = int(request.POST.get('target_id') or 0)
    except (TypeError, ValueError):
        target_id = 0
    if target_type == UserFavorite.TYPE_POST:
        post = get_object_or_404(UserPost, pk=target_id)
        defaults = {'user': request.user, 'target_type': target_type,
                    'post': post, 'target_user': None}
        existing = UserFavorite.objects.filter(
            user=request.user, target_type=target_type, post=post).first()
    elif target_type == UserFavorite.TYPE_USER:
        # target_id هو user_id
        from django.contrib.auth import get_user_model
        target = get_user_model().objects.filter(pk=target_id).first()
        if not target:
            return _error('المستخدم غير موجود', code='not_found')
        existing = UserFavorite.objects.filter(
            user=request.user, target_type=target_type, target_user=target).first()
        defaults = {'user': request.user, 'target_type': target_type,
                    'post': None, 'target_user': target}
    else:
        return _error('نوع غير صالح', code='bad_type')
    if existing:
        existing.delete()
        return JsonResponse({'success': True, 'favorited': False})
    UserFavorite.objects.create(**defaults)
    return JsonResponse({'success': True, 'favorited': True})


@login_required
@require_GET
def my_favorites_api(request):
    """قائمة مفضلتي"""
    favs = (UserFavorite.objects
            .filter(user=request.user)
            .select_related('post__user', 'target_user')
            .order_by('-created_at')[:100])
    items = [p for p in (_fav_payload(f, request.user) for f in favs) if p]
    return JsonResponse({'success': True, 'items': items})


@login_required
@require_GET
def favorite_status_api(request, target_type, target_id):
    """حالة المفضلة لعنصر معين"""
    q = UserFavorite.objects.filter(user=request.user, target_type=target_type)
    if target_type == UserFavorite.TYPE_POST:
        fav = q.filter(post_id=target_id).exists()
    else:
        fav = q.filter(target_user_id=target_id).exists()
    return JsonResponse({'success': True, 'favorited': fav})


# ==================== تفاعلات القصص ====================

ALLOWED_REACTIONS = {'❤️', '😂', '😮', '😢', '👏', '🔥'}


@login_required
@require_POST
def story_react_api(request, story_id):
    """تفاعل إيموجي على قصة — toggle"""
    story = get_object_or_404(UserStory, pk=story_id)
    emoji = (request.POST.get('emoji') or '').strip()
    if emoji not in ALLOWED_REACTIONS:
        return _error('إيموجي غير مدعوم', code='bad_emoji')
    existing = UserStoryReaction.objects.filter(story=story, user=request.user).first()
    if existing:
        if existing.emoji == emoji:
            existing.delete()
        else:
            existing.emoji = emoji
            existing.save(update_fields=['emoji'])
    else:
        UserStoryReaction.objects.create(story=story, user=request.user, emoji=emoji)
        if story.user_id != request.user.id:
            try:
                create_notification(
                    story.user,
                    'story_reaction',
                    'تفاعل مع قصتك',
                    f'{request.user.get_full_name() or request.user.username} تفاعل {emoji} مع قصتك',
                    link=f'/stories/',
                    metadata={'story_id': story.id, 'user_id': request.user.id},
                )
            except Exception:
                pass
    # ملخص التفاعلات
    summary = {}
    for r in story.reactions.values_list('emoji', flat=True):
        summary[r] = summary.get(r, 0) + 1
    return JsonResponse({
        'success': True,
        'reactions': summary,
        'my_reaction': UserStoryReaction.objects.filter(
            story=story, user=request.user).values_list('emoji', flat=True).first(),
    })


# ==================== الملاحظات والتذكيرات ====================

@login_required
@require_GET
def notes_list_api(request):
    """قائمة ملاحظاتي — مع إطلاق التذكيرات المستحقة"""
    now = timezone.now()
    # إطلاق التذكيرات المستحقة (مرة واحدة لكل تذكير)
    due = UserNote.objects.filter(
        user=request.user, is_done=False, reminder_sent=False,
        remind_at__isnull=False, remind_at__lte=now)[:20]
    for n in due:
        try:
            create_notification(
                request.user, 'system', '⏰ تذكير',
                f'تذكيرك: {n.title}' + (f' — {n.content[:80]}' if n.content else ''),
                link='/notes/',
                metadata={'note_id': n.id},
            )
        except Exception:
            pass
        n.reminder_sent = True
        n.save(update_fields=['reminder_sent'])
    notes = (UserNote.objects.filter(user=request.user)
             .order_by('is_done', '-created_at')[:200])
    return JsonResponse({
        'success': True,
        'notes': [{
            'id': n.id,
            'title': n.title,
            'content': n.content,
            'remind_at': n.remind_at.isoformat() if n.remind_at else None,
            'is_done': n.is_done,
            'overdue': bool(n.remind_at and n.remind_at <= now and not n.is_done),
            'created_at': n.created_at.isoformat(),
        } for n in notes],
    })


@login_required
@require_POST
def note_create_api(request):
    """إنشاء ملاحظة"""
    title = (request.POST.get('title') or '').strip()[:150]
    content = (request.POST.get('content') or '').strip()[:2000]
    if not title:
        return _error('العنوان مطلوب', code='empty')
    remind_at = _parse_scheduled_at(request.POST.get('remind_at'))
    note = UserNote.objects.create(user=request.user, title=title,
                                   content=content, remind_at=remind_at)
    return JsonResponse({
        'success': True,
        'note': {'id': note.id, 'title': note.title, 'content': note.content,
                 'remind_at': note.remind_at.isoformat() if note.remind_at else None,
                 'is_done': False, 'created_at': note.created_at.isoformat()},
    }, status=201)


@login_required
@require_POST
def note_update_api(request, note_id):
    """تحديث/إنهاء ملاحظة"""
    note = get_object_or_404(UserNote, pk=note_id, user=request.user)
    if 'is_done' in request.POST:
        note.is_done = request.POST.get('is_done') in ('1', 'true', 'on')
    if 'title' in request.POST:
        t = (request.POST.get('title') or '').strip()[:150]
        if t:
            note.title = t
    if 'content' in request.POST:
        note.content = (request.POST.get('content') or '').strip()[:2000]
    if 'remind_at' in request.POST:
        note.remind_at = _parse_scheduled_at(request.POST.get('remind_at'))
        note.reminder_sent = False  # تذكير جديد — أعد تسليحه
    note.save()
    return JsonResponse({'success': True, 'note': {'id': note.id, 'is_done': note.is_done}})


@login_required
@require_POST
def note_delete_api(request, note_id):
    """حذف ملاحظة"""
    note = get_object_or_404(UserNote, pk=note_id, user=request.user)
    note.delete()
    return JsonResponse({'success': True})


# ==================== تنبيهات أسعار العقارات ====================

@login_required
@require_GET
def price_alerts_list_api(request):
    """تنبيهات أسعاري على العقارات"""
    alerts = (PropertyPriceAlert.objects.filter(user=request.user)
              .select_related('property')
              .order_by('-created_at')[:100])
    return JsonResponse({
        'success': True,
        'alerts': [{
            'id': a.id,
            'property_id': a.property_id,
            'property_title': (a.property.title or '')[:80],
            'property_url': f'/property/{a.property.slug}/' if getattr(a.property, 'slug', None) else f'/property/id/{a.property_id}/',
            'direction': a.direction,
            'direction_label': dict(PropertyPriceAlert.DIRECTION_CHOICES).get(a.direction, a.direction),
            'target_price': a.target_price,
            'current_price': a.property.price,
            'is_active': a.is_active,
            'triggered': a.triggered,
            'created_at': a.created_at.isoformat(),
        } for a in alerts],
    })


@login_required
@require_POST
def price_alert_create_api(request):
    """إنشاء تنبيه سعر لعقار"""
    from .models import Property
    try:
        prop_id = int(request.POST.get('property_id') or 0)
    except (TypeError, ValueError):
        prop_id = 0
    prop = get_object_or_404(Property, pk=prop_id)
    direction = (request.POST.get('direction') or PropertyPriceAlert.DIRECTION_BELOW).strip()
    if direction not in (PropertyPriceAlert.DIRECTION_BELOW, PropertyPriceAlert.DIRECTION_ABOVE):
        direction = PropertyPriceAlert.DIRECTION_BELOW
    try:
        target = int(request.POST.get('target_price') or 0)
    except (TypeError, ValueError):
        target = 0
    if target <= 0:
        return _error('السعر المستهدف غير صالح', code='bad_price')
    alert, created = PropertyPriceAlert.objects.update_or_create(
        user=request.user, property=prop, target_price=target,
        defaults={'direction': direction, 'is_active': True, 'triggered': False})
    return JsonResponse({'success': True, 'alert_id': alert.id, 'created': created},
                        status=201 if created else 200)


@login_required
@require_POST
def price_alert_delete_api(request, alert_id):
    """حذف تنبيه سعر"""
    alert = get_object_or_404(PropertyPriceAlert, pk=alert_id, user=request.user)
    alert.delete()
    return JsonResponse({'success': True})


def check_price_alerts(property_obj):
    """تُستدعى عند عرض العقار — تفحص التنبيهات النشطة وتُشعر عند التحقق"""
    try:
        price = property_obj.price
        if price is None:
            return
        alerts = PropertyPriceAlert.objects.filter(
            property=property_obj, is_active=True, triggered=False)
        for a in alerts:
            hit = ((a.direction == PropertyPriceAlert.DIRECTION_BELOW and price <= a.target_price)
                   or (a.direction == PropertyPriceAlert.DIRECTION_ABOVE and price >= a.target_price))
            if hit:
                a.triggered = True
                a.is_active = False
                a.save(update_fields=['triggered', 'is_active'])
                try:
                    create_notification(
                        a.user, 'price_alert', 'تنبيه سعر تحقق',
                        f'سعر "{(property_obj.title or "العقار")[:60]}" الآن {price:,} د.ع — بلغ حدك {a.target_price:,}',
                        link=f'/property/{property_obj.slug}/' if getattr(property_obj, 'slug', None) else f'/property/id/{property_obj.id}/',
                        metadata={'property_id': property_obj.id, 'alert_id': a.id},
                    )
                except Exception:
                    pass
    except Exception:
        pass


# ==================== كتم المستخدمين ====================

@login_required
@require_POST
def mute_toggle_api(request, user_id):
    """كتم/إلغاء كتم مستخدم — يخفي منشوراته من الفيد"""
    user = get_object_or_404(User, pk=user_id)
    if user.id == request.user.id:
        return _error('لا يمكنك كتم نفسك', code='self_mute')
    mute = MutedUser.objects.filter(muter=request.user, muted=user).first()
    if mute:
        mute.delete()
        muted = False
    else:
        MutedUser.objects.get_or_create(muter=request.user, muted=user)
        muted = True
    return JsonResponse({'success': True, 'muted': muted})


@login_required
@require_GET
def mute_status_api(request, user_id):
    """حالة الكتم لمستخدم معين"""
    muted = MutedUser.objects.filter(muter=request.user, muted_id=user_id).exists()
    return JsonResponse({'success': True, 'muted': muted})


@login_required
@require_GET
def my_mutes_api(request):
    """قائمة من كتمتهم"""
    mutes = (MutedUser.objects.filter(muter=request.user)
             .select_related('muted')
             .order_by('-muted_at')[:200])
    return JsonResponse({
        'success': True,
        'users': [_user_payload(m.muted, request.user) for m in mutes],
        'total': MutedUser.objects.filter(muter=request.user).count(),
    })


# ==================== طلبات المتابعة (الحسابات الخاصة) ====================

@login_required
@require_GET
def follow_requests_api(request):
    """طلبات المتابعة الواردة لي — للحسابات الخاصة"""
    reqs = (UserFollowRequest.objects
            .filter(target=request.user, status=UserFollowRequest.STATUS_PENDING)
            .select_related('requester')
            .order_by('-created_at')[:100])
    return JsonResponse({
        'success': True,
        'requests': [{
            'id': r.id,
            'user': _user_payload(r.requester, request.user),
            'created_at': r.created_at.isoformat(),
        } for r in reqs],
        'total': UserFollowRequest.objects.filter(
            target=request.user, status=UserFollowRequest.STATUS_PENDING).count(),
    })


@login_required
@require_POST
def follow_request_respond_api(request, request_id):
    """قبول/رفض طلب متابعة"""
    req = get_object_or_404(UserFollowRequest, pk=request_id, target=request.user)
    action = (request.POST.get('action') or '').strip()
    if req.status != UserFollowRequest.STATUS_PENDING:
        return _error('الطلب لم يعد معلقاً', code='not_pending')
    if action == 'approve':
        req.status = UserFollowRequest.STATUS_APPROVED
        req.save(update_fields=['status', 'updated_at'])
        from .models import UserFollow
        UserFollow.objects.get_or_create(follower=req.requester, following=req.target)
        try:
            create_notification(
                req.requester, 'follow', 'تم قبول طلب المتابعة',
                f'{request.user.get_full_name() or request.user.username} قبل طلب متابعتك',
                link=f'/profile/{request.user.username}/',
                metadata={'follower_id': request.user.id},
            )
        except Exception:
            pass
    elif action == 'decline':
        req.status = UserFollowRequest.STATUS_DECLINED
        req.save(update_fields=['status', 'updated_at'])
    else:
        return _error('إجراء غير معروف', code='bad_action')
    return JsonResponse({'success': True, 'status': req.status})


@login_required
@require_POST
def follow_request_cancel_api(request, user_id):
    """إلغاء طلب متابعة أرسلته"""
    target = get_object_or_404(User, pk=user_id)
    req = UserFollowRequest.objects.filter(
        requester=request.user, target=target,
        status=UserFollowRequest.STATUS_PENDING).first()
    if req:
        req.delete()
    return JsonResponse({'success': True})


# ==================== مسودات المنشورات ====================

def _draft_payload(d):
    return {
        'id': d.id,
        'content': d.content,
        'scheduled_at': d.scheduled_at.isoformat() if d.scheduled_at else None,
        'created_at': d.created_at.isoformat(),
        'updated_at': d.updated_at.isoformat(),
    }


@login_required
@require_GET
def drafts_list_api(request):
    """قائمة مسوداتي"""
    drafts = (UserPostDraft.objects.filter(user=request.user)
              .order_by('-updated_at')[:50])
    return JsonResponse({
        'success': True,
        'drafts': [_draft_payload(d) for d in drafts],
        'total': UserPostDraft.objects.filter(user=request.user).count(),
    })


@login_required
@require_POST
def draft_save_api(request):
    """حفظ مسودة — أو تحديث مسودة موجودة بـ draft_id"""
    content = (request.POST.get('content') or '').strip()[:5000]
    if not content:
        return _error('المسودة فارغة', code='empty')
    scheduled_at = _parse_scheduled_at(request.POST.get('scheduled_at'))
    draft_id = request.POST.get('draft_id')
    if draft_id:
        draft = get_object_or_404(UserPostDraft, pk=draft_id, user=request.user)
        draft.content = content
        draft.scheduled_at = scheduled_at
        draft.save()
        return JsonResponse({'success': True, 'draft': _draft_payload(draft)})
    draft = UserPostDraft.objects.create(
        user=request.user, content=content, scheduled_at=scheduled_at)
    return JsonResponse({'success': True, 'draft': _draft_payload(draft)},
                        status=201)


@login_required
@require_POST
def draft_delete_api(request, draft_id):
    """حذف مسودة"""
    draft = get_object_or_404(UserPostDraft, pk=draft_id, user=request.user)
    draft.delete()
    return JsonResponse({'success': True})


# ==================== إعجاب وتعديل التعليقات ====================

@login_required
@require_POST
def comment_like_api(request, comment_id):
    """إعجاب/إلغاء إعجاب على تعليق"""
    comment = get_object_or_404(UserPostComment.objects.select_related('post'),
                                pk=comment_id)
    like = UserCommentLike.objects.filter(comment=comment, user=request.user).first()
    if like:
        like.delete()
        liked = False
    else:
        UserCommentLike.objects.get_or_create(comment=comment, user=request.user)
        liked = True
        if comment.user_id != request.user.id:
            try:
                create_notification(
                    comment.user, 'post', 'إعجاب بتعليقك',
                    f'{request.user.get_full_name() or request.user.username} أعجب بتعليقك',
                    link=f'/post/{comment.post_id}/',
                    metadata={'post_id': comment.post_id,
                              'comment_id': comment.id},
                )
            except Exception:
                pass
    return JsonResponse({
        'success': True,
        'liked': liked,
        'likes_count': comment.likes.count(),
    })


@login_required
@require_POST
def comment_edit_api(request, comment_id):
    """تعديل تعليق — لصاحب التعليق فقط"""
    comment = get_object_or_404(UserPostComment, pk=comment_id)
    if comment.user_id != request.user.id and not request.user.is_staff:
        return _error('غير مسموح', status=403, code='forbidden')
    content = (request.POST.get('content') or '').strip()[:1000]
    if not content:
        return _error('التعليق فارغ', code='empty')
    comment.content = content
    comment.is_edited = True
    comment.save(update_fields=['content', 'is_edited'])
    return JsonResponse({'success': True, 'content': comment.content})


# ==================== المقربون (قصص مخصصة) ====================

@login_required
@require_POST
def close_friend_toggle_api(request, user_id):
    """إضافة/إزالة من قائمة المقربين"""
    user = get_object_or_404(User, pk=user_id)
    if user.id == request.user.id:
        return _error('لا يمكنك إضافتك لنفسك', code='self_add')
    cf = UserCloseFriend.objects.filter(owner=request.user, friend=user).first()
    if cf:
        cf.delete()
        added = False
    else:
        UserCloseFriend.objects.get_or_create(owner=request.user, friend=user)
        added = True
    return JsonResponse({'success': True, 'is_close_friend': added})


@login_required
@require_GET
def close_friends_list_api(request):
    """قائمة مقربيني"""
    cfs = (UserCloseFriend.objects.filter(owner=request.user)
           .select_related('friend')
           .order_by('-created_at')[:200])
    return JsonResponse({
        'success': True,
        'users': [_user_payload(c.friend, request.user) for c in cfs],
        'total': UserCloseFriend.objects.filter(owner=request.user).count(),
    })


# ==================== مجموعات المفضلة ====================

def _collection_payload(col, request_user):
    return {
        'id': col.id,
        'name': col.name,
        'posts_count': col.posts.count(),
        'created_at': col.created_at.isoformat(),
        'posts': [{
            'post_id': p.id,
            'content': (p.content or '')[:140],
            'image_url': p.image.url if p.image else None,
            'author': _user_payload(p.user, request_user),
            'post_url': f'/post/{p.id}/',
        } for p in col.posts.select_related('user')[:20]],
    }


@login_required
@require_GET
def collections_list_api(request):
    """قائمة مجموعاتي + مفضلتي العامة"""
    cols = (UserCollection.objects.filter(user=request.user)
            .prefetch_related('posts__user')
            .order_by('-created_at')[:50])
    return JsonResponse({
        'success': True,
        'collections': [_collection_payload(c, request.user) for c in cols],
    })


@login_required
@require_POST
def collection_create_api(request):
    """إنشاء مجموعة مفضلة"""
    name = (request.POST.get('name') or '').strip()[:80]
    if not name:
        return _error('اسم المجموعة مطلوب', code='empty')
    col, created = UserCollection.objects.get_or_create(
        user=request.user, name=name)
    return JsonResponse({
        'success': True,
        'created': created,
        'collection': _collection_payload(col, request.user),
    }, status=201 if created else 200)


@login_required
@require_POST
def collection_delete_api(request, collection_id):
    """حذف مجموعة مفضلة"""
    col = get_object_or_404(UserCollection, pk=collection_id, user=request.user)
    col.delete()
    return JsonResponse({'success': True})


@login_required
@require_POST
def collection_post_api(request, collection_id):
    """إضافة/إزالة منشور من مجموعة"""
    col = get_object_or_404(UserCollection, pk=collection_id, user=request.user)
    try:
        post_id = int(request.POST.get('post_id') or 0)
    except (TypeError, ValueError):
        post_id = 0
    post = get_object_or_404(UserPost, pk=post_id)
    if col.posts.filter(pk=post.id).exists():
        col.posts.remove(post)
        added = False
    else:
        col.posts.add(post)
        added = True
    return JsonResponse({
        'success': True,
        'added': added,
        'posts_count': col.posts.count(),
    })


# ==================== الردود السريعة ====================

@login_required
@require_GET
def quick_replies_list_api(request):
    """قائمة ردودي السريعة"""
    reps = (UserQuickReply.objects.filter(user=request.user)
            .order_by('-created_at')[:50])
    return JsonResponse({
        'success': True,
        'replies': [{'id': r.id, 'text': r.text,
                     'created_at': r.created_at.isoformat()} for r in reps],
    })


@login_required
@require_POST
def quick_reply_save_api(request):
    """حفظ رد سريع"""
    text = (request.POST.get('text') or '').strip()[:500]
    if not text:
        return _error('النص فارغ', code='empty')
    if UserQuickReply.objects.filter(user=request.user, text=text).exists():
        return JsonResponse({'success': True, 'exists': True})
    if UserQuickReply.objects.filter(user=request.user).count() >= 30:
        return _error('وصلت للحد الأقصى (30 رد)', code='limit')
    rep = UserQuickReply.objects.create(user=request.user, text=text)
    return JsonResponse({'success': True, 'id': rep.id}, status=201)


@login_required
@require_POST
def quick_reply_delete_api(request, reply_id):
    """حذف رد سريع"""
    rep = get_object_or_404(UserQuickReply, pk=reply_id, user=request.user)
    rep.delete()
    return JsonResponse({'success': True})


# ==================== مساعدات الخصوصية والفيد ====================

def hidden_user_ids(request_user):
    """معرّفات المستخدمين المخفيين: المحظورون + المكتومون"""
    if not (request_user and request_user.is_authenticated):
        return set()
    hidden = set(UserBlock.objects.filter(blocker=request_user)
                 .values_list('blocked_id', flat=True))
    hidden |= set(UserBlock.objects.filter(blocked=request_user)
                  .values_list('blocker_id', flat=True))
    hidden |= set(MutedUser.objects.filter(muter=request_user)
                  .values_list('muted_id', flat=True))
    return hidden


def private_hidden_ids(request_user):
    """حسابات خاصة لا يتابعها المستخدم — تُخفى منشوراتها"""
    if not (request_user and request_user.is_authenticated):
        return set()
    from .models import UserFollow, UserProfile
    followed = set(UserFollow.objects.filter(follower=request_user)
                   .values_list('following_id', flat=True))
    followed.add(request_user.id)
    private_ids = set(UserProfile.objects.filter(is_private=True)
                      .exclude(user_id=request_user.id)
                      .values_list('user_id', flat=True))
    return private_ids - followed


# ==================== تصدير البيانات ====================

@login_required
@require_GET
def me_export_api(request):
    """تصدير بيانات المستخدم بصيغة JSON — منشوراته وتعليقاته وملاحظاته ورسائله"""
    from .models import UserDM, UserPostImage
    u = request.user
    posts = UserPost.objects.filter(user=u).order_by('-created_at')[:500]
    comments = UserPostComment.objects.filter(user=u).order_by('-created_at')[:500]
    notes = UserNote.objects.filter(user=u).order_by('-created_at')[:200]
    dms = (UserDM.objects
           .filter(Q(sender=u) | Q(receiver=u))
           .order_by('-created_at')[:500])
    profile = getattr(u, 'user_profile', None)
    data = {
        'exported_at': timezone.now().isoformat(),
        'user': {
            'id': u.id,
            'username': u.username,
            'email': u.email,
            'full_name': u.get_full_name(),
            'date_joined': u.date_joined.isoformat() if u.date_joined else None,
            'is_private': profile.is_private if profile else False,
            'phone': profile.phone if profile and profile.phone else '',
        },
        'posts': [{
            'id': p.id,
            'content': p.content,
            'mood': p.mood,
            'hashtags': p.hashtags,
            'created_at': p.created_at.isoformat(),
            'likes': p.likes.count(),
            'comments': p.comments.count(),
            'images': [p.image.url] if p.image else [] + [
                e.image.url for e in p.extra_images.all() if e.image],
        } for p in posts],
        'comments': [{
            'id': c.id,
            'post_id': c.post_id,
            'content': c.content,
            'created_at': c.created_at.isoformat(),
        } for c in comments],
        'notes': [{
            'id': n.id,
            'title': n.title,
            'content': n.content,
            'remind_at': n.remind_at.isoformat() if n.remind_at else None,
            'is_done': n.is_done,
            'created_at': n.created_at.isoformat(),
        } for n in notes],
        'messages': [{
            'id': m.id,
            'direction': 'sent' if m.sender_id == u.id else 'received',
            'partner_id': m.receiver_id if m.sender_id == u.id else m.sender_id,
            'content': m.content if not m.is_deleted else '[محذوفة]',
            'created_at': m.created_at.isoformat(),
            'is_read': m.is_read,
        } for m in dms],
    }
    resp = JsonResponse(data)
    resp['Content-Disposition'] = f'attachment; filename="dalal-export-{u.id}.json"'
    return resp


# ==================== اسم المستخدم ====================

_USERNAME_RE = re.compile(r'^[A-Za-z0-9_.]{3,30}$')
_USERNAME_RESERVED = {
    'admin', 'administrator', 'api', 'app', 'blog', 'dalal', 'dallal',
    'help', 'login', 'logout', 'mail', 'moderator', 'official', 'profile',
    'register', 'root', 'settings', 'signup', 'staff', 'support', 'system',
    'www', 'null', 'none', 'undefined',
}


def _username_check(username):
    """يعيد (صالح, رسالة خطأ)"""
    import re as _re
    u = (username or '').strip()
    if not _re.match(r'^[A-Za-z0-9_.]{3,30}$', u):
        return False, 'يجب أن يكون 3-30 حرفاً (إنجليزي/أرقام/_. )'
    if u.lower() in _USERNAME_RESERVED:
        return False, 'هذا الاسم محجوز'
    if User.objects.filter(username__iexact=u).exists():
        return False, 'اسم المستخدم مستخدم بالفعل'
    return True, ''


@login_required
@require_GET
def username_availability_api(request):
    """فحص توفر اسم مستخدم — ?u=name"""
    u = (request.GET.get('u') or '').strip()
    if request.user.username.lower() == u.lower():
        return JsonResponse({'success': True, 'available': True, 'current': True})
    ok, err = _username_check(u)
    return JsonResponse({'success': True, 'available': ok, 'error': err or None})


@login_required
@require_POST
def me_username_api(request):
    """تغيير اسم المستخدم — مرة كل 7 أيام"""
    new_name = (request.POST.get('username') or '').strip()
    ok, err = _username_check(new_name)
    if not ok:
        return _error(err, code='invalid_username')
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    last = getattr(profile, 'username_changed_at', None)
    if last and (timezone.now() - last).days < 7:
        return _error('يمكنك تغيير اسم المستخدم مرة كل 7 أيام', code='cooldown')
    request.user.username = new_name
    request.user.save(update_fields=['username'])
    profile.username_changed_at = timezone.now()
    profile.save(update_fields=['username_changed_at'])
    return JsonResponse({'success': True, 'username': new_name})


# ==================== تفضيلات الإشعارات ====================

NOTIF_PREF_GROUPS = {
    'message': 'الرسائل',
    'post': 'الإعجابات والتعليقات',
    'follow': 'المتابعات وطلبات المتابعة',
    'rating': 'التقييمات',
    'story': 'القصص',
    'poll': 'الاستطلاعات',
    'group': 'المجموعات',
    'price_alert': 'تنبيهات الأسعار',
    'system': 'إشعارات النظام',
}
_NOTIF_TYPE_MAP = {
    'message': {'message'},
    'post': {'post', 'mention'},
    'follow': {'follow'},
    'rating': {'rating'},
    'story': {'story_view', 'story_react'},
    'poll': {'poll'},
    'group': {'group'},
    'price_alert': {'price_alert'},
    'system': {'system', 'appointment'},
}


@login_required
@require_GET
def notification_prefs_api(request):
    """أنواع الإشعارات المتاحة + المكتومة حالياً"""
    profile = getattr(request.user, 'user_profile', None)
    muted = set((profile.muted_notif_types if profile else []) or [])
    groups = [{'key': k, 'label': v,
               'muted': k in muted,
               'types': sorted(_NOTIF_TYPE_MAP.get(k, set()))}
              for k, v in NOTIF_PREF_GROUPS.items()]
    return JsonResponse({'success': True, 'groups': groups})


@login_required
@require_POST
def notification_prefs_save_api(request):
    """حفظ أنواع الإشعارات المكتومة — muted[]=group_key"""
    muted = set(request.POST.getlist('muted'))
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    profile.muted_notif_types = sorted(muted & set(NOTIF_PREF_GROUPS.keys()))
    profile.save(update_fields=['muted_notif_types'])
    return JsonResponse({'success': True})


# ==================== الإبلاغ ====================

@login_required
@require_POST
def report_create_api(request):
    """الإبلاغ عن منشور/مستخدم/تعليق/قصة"""
    from .models import UserReport
    target_type = (request.POST.get('target_type') or '').strip()
    reason = (request.POST.get('reason') or 'other').strip()
    details = (request.POST.get('details') or '').strip()[:1000]
    try:
        target_id = int(request.POST.get('target_id') or 0)
    except (TypeError, ValueError):
        target_id = 0
    if target_type not in ('post', 'user', 'comment', 'story'):
        return _error('نوع غير صالح', code='bad_type')
    if reason not in ('spam', 'harassment', 'fake', 'inappropriate', 'other'):
        reason = 'other'
    # تحقق أن الهدف موجود
    exists = False
    if target_type == 'post':
        exists = UserPost.objects.filter(pk=target_id).exists()
    elif target_type == 'comment':
        exists = UserPostComment.objects.filter(pk=target_id).exists()
    elif target_type == 'story':
        exists = UserStory.objects.filter(pk=target_id).exists()
    elif target_type == 'user':
        exists = User.objects.filter(pk=target_id).exists()
    if not exists or not target_id:
        return _error('الهدف غير موجود', code='not_found', status=404)
    # لا بلاغ على النفس
    if target_type == 'user' and target_id == request.user.id:
        return _error('لا يمكنك الإبلاغ عن نفسك', code='self_report')
    rep, created = UserReport.objects.get_or_create(
        reporter=request.user, target_type=target_type, target_id=target_id,
        defaults={'reason': reason, 'details': details})
    if not created:
        rep.reason = reason
        rep.details = details
        rep.is_resolved = False
        rep.save(update_fields=['reason', 'details', 'is_resolved'])
    return JsonResponse({'success': True, 'already': not created},
                        status=201 if created else 200)


@login_required
@require_GET
def my_reports_api(request):
    """بلاغاتي"""
    from .models import UserReport
    reps = UserReport.objects.filter(reporter=request.user)[:50]
    return JsonResponse({'success': True, 'reports': [{
        'id': r.id, 'target_type': r.target_type, 'target_id': r.target_id,
        'reason': r.reason, 'is_resolved': r.is_resolved,
        'created_at': r.created_at.isoformat(),
    } for r in reps]})


# ==================== الهاشتاقات المتابَعة ====================

# ==================== تعطيل الحساب ====================

@login_required
@require_POST
def deactivate_account_api(request):
    """تعطيل الحساب — يتطلب تأكيد كلمة المرور"""
    from django.contrib.auth import logout
    password = (request.POST.get('password') or '')
    if not request.user.check_password(password):
        return _error('كلمة المرور غير صحيحة', code='bad_password', status=403)
    try:
        profile = request.user.user_profile
        profile.is_active = False
        profile.save(update_fields=['is_active'])
    except Exception:
        pass
    logout(request)
    resp = JsonResponse({'success': True,
                         'message': 'تم تعطيل حسابك — يمكنك إعادة تفعيله بتسجيل الدخول'})
    return resp


@login_required
@require_GET
def followed_tags_api(request):
    """قائمة الهاشتاقات المتابَعة"""
    tags = (UserFollowedTag.objects.filter(user=request.user)
            .values_list('tag', flat=True))
    return JsonResponse({'success': True, 'tags': list(tags)})


@login_required
@require_POST
def tag_follow_api(request, tag):
    """متابعة/إلغاء متابعة هاشتاق"""
    tag = (tag or '').strip().lstrip('#')[:100]
    if not tag:
        return _error('وسم فارغ', code='empty')
    obj, created = UserFollowedTag.objects.get_or_create(
        user=request.user, tag=tag)
    if not created:
        obj.delete()
        return JsonResponse({'success': True, 'following': False, 'tag': tag})
    return JsonResponse({'success': True, 'following': True, 'tag': tag})


@login_required
@require_GET
def tag_follow_status_api(request, tag):
    """هل أتابع هذا الوسم؟"""
    tag = (tag or '').strip().lstrip('#')[:100]
    following = UserFollowedTag.objects.filter(
        user=request.user, tag=tag).exists()
    return JsonResponse({'success': True, 'following': following, 'tag': tag})


# ==================== إرسال ملاحظة كرسالة ====================

@login_required
@require_POST
def note_send_api(request, note_id):
    """مشاركة ملاحظة كرسالة مباشرة — بطاقة note"""
    from .user_social import _dm_payload
    note = get_object_or_404(UserNote, pk=note_id, user=request.user)
    try:
        other_id = int(request.POST.get('user_id') or 0)
    except (TypeError, ValueError):
        other_id = 0
    other = get_object_or_404(User, pk=other_id)
    if other.id == request.user.id:
        return _error('لا يمكنك مراسلة نفسك', code='self')
    if UserBlock.objects.filter(blocker=request.user, blocked=other).exists() \
            or UserBlock.objects.filter(blocker=other, blocked=request.user).exists():
        return _error('لا يمكن الإرسال — حساب محظور', code='blocked', status=403)
    dm = UserDM.objects.create(
        sender=request.user, receiver=other,
        content='', card_type='note',
        card_data={
            'note_id': note.id,
            'title': note.title,
            'content': (note.content or '')[:300],
            'remind_at': note.remind_at.isoformat() if note.remind_at else None,
        })
    try:
        create_notification(
            other, 'dm', 'ملاحظة لك',
            f'{request.user.get_full_name() or request.user.username} أرسل لك ملاحظة: {note.title}',
            link=f'/chat/{request.user.id}/',
            metadata={'dm_id': dm.id},
        )
    except Exception:
        pass
    return JsonResponse({'success': True, 'message_id': dm.id,
                         'chat_url': f'/chat/{request.user.id}/'}, status=201)


# ==================== حذف الحساب نهائياً ====================

@login_required
@require_POST
def delete_account_api(request):
    """حذف الحساب نهائياً — يتطلب تأكيد كلمة المرور"""
    from django.contrib.auth import logout
    password = (request.POST.get('password') or '')
    if not request.user.check_password(password):
        return _error('كلمة المرور غير صحيحة', code='bad_password', status=403)
    try:
        request.user.delete()
    except Exception:
        # بعض العلاقات قد تمنع الحذف — نعطّل الحساب بدلاً منه
        try:
            profile = request.user.user_profile
            profile.is_active = False
            profile.save(update_fields=['is_active'])
        except Exception:
            pass
        logout(request)
        return JsonResponse({'success': True, 'deactivated': True,
                             'message': 'تعذّر الحذف الكامل — تم تعطيل حسابك'})
    logout(request)
    return JsonResponse({'success': True, 'deleted': True,
                         'message': 'تم حذف حسابك نهائياً'})
