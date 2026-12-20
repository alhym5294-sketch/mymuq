"""التفاعل الاجتماعي بين المستخدمين — متابعة + حجز مواعيد"""

import json
import logging
import re
from datetime import datetime, timedelta

from django.contrib.auth.decorators import login_required
from django.db.models import Avg, Count, F, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from .models import (Appointment, LiveRoom, LiveRoomMessage,
                     NotificationRecipient, User, UserDM,
                     UserFollow, UserBlock, UserFollowRequest, UserGroup,
                     UserGroupMember, UserGroupPost, UserPoll, UserPollVote,
                     UserPost, UserPostComment, UserPostImage, UserPostLike,
                     UserPostView, UserProfile, UserRating, UserSavedPost,
                     UserGroupPostLike,
                     UserFavorite, UserCommentLike, MutedUser,
                     UserStory, UserStoryHighlight, UserStoryView,
                     UserProfileView)
from .utils import create_notification

logger = logging.getLogger('properties')


def _error(message, status=400, code='error'):
    return JsonResponse({'success': False, 'error': message, 'error_code': code},
                        status=status)


def _user_payload(user, request_user=None):
    avatar = None
    try:
        profile = getattr(user, 'user_profile', None)
        if profile and profile.profile_image:
            avatar = profile.profile_image.url
        else:
            broker = getattr(user, 'broker_profile', None)
            if broker and broker.profile_image:
                avatar = broker.profile_image.url
    except Exception:
        pass
    is_following = False
    is_online = False
    last_seen = None
    if request_user and request_user.is_authenticated and request_user.id != user.id:
        is_following = UserFollow.objects.filter(
            follower=request_user, following=user).exists()
    try:
        profile = getattr(user, 'user_profile', None)
        if profile and profile.last_seen \
                and not getattr(profile, 'hide_online_status', False):
            last_seen = profile.last_seen
            is_online = (timezone.now() - profile.last_seen).total_seconds() < 300
    except Exception:
        pass
    return {
        'id': user.id,
        'username': user.username,
        'display_name': user.get_full_name() or user.username,
        'avatar_url': avatar,
        'is_following': is_following,
        'is_online': is_online,
        'last_seen': last_seen.isoformat() if last_seen else None,
        'profile_url': f'/profile/{user.username}/',
    }


def _likes_count_for(post):
    """عدد إعجابات المنشور — None إذا أخفى المالك العدادات"""
    try:
        prof = getattr(post.user, 'user_profile', None)
        if prof and getattr(prof, 'hide_like_counts', False):
            return None
    except Exception:
        pass
    return post.likes.count()


@require_GET
def user_follow_status_api(request, user_id):
    """حالة المتابعة + العدادات"""
    user = get_object_or_404(User, pk=user_id)
    followers_count = UserFollow.objects.filter(following=user).count()
    following_count = UserFollow.objects.filter(follower=user).count()
    is_private = False
    try:
        profile = getattr(user, 'user_profile', None)
        is_private = bool(profile and profile.is_private)
    except Exception:
        pass
    request_pending = False
    if request.user.is_authenticated and user.id != request.user.id:
        request_pending = UserFollowRequest.objects.filter(
            requester=request.user, target=user,
            status=UserFollowRequest.STATUS_PENDING).exists()
    return JsonResponse({
        'success': True,
        'is_following': (request.user.is_authenticated
                         and user.id != request.user.id
                         and UserFollow.objects.filter(
                             follower=request.user, following=user).exists()),
        'is_self': request.user.is_authenticated and user.id == request.user.id,
        'is_private': is_private,
        'request_pending': request_pending,
        'followers_count': followers_count,
        'following_count': following_count,
    })


@login_required
@require_POST
def user_follow_toggle_api(request, user_id):
    """متابعة / إلغاء متابعة"""
    user = get_object_or_404(User, pk=user_id)
    if user.id == request.user.id:
        return _error('لا يمكنك متابعة نفسك', code='self_follow')

    # حساب خاص؟ أنشئ طلب متابعة بدل المتابعة المباشرة
    try:
        target_profile = getattr(user, 'user_profile', None)
        is_private = bool(target_profile and target_profile.is_private)
    except Exception:
        is_private = False
    if is_private and not UserFollow.objects.filter(
            follower=request.user, following=user).exists():
        pending = UserFollowRequest.objects.filter(
            requester=request.user, target=user,
            status=UserFollowRequest.STATUS_PENDING).exists()
        if not pending:
            UserFollowRequest.objects.update_or_create(
                requester=request.user, target=user,
                defaults={'status': UserFollowRequest.STATUS_PENDING})
            try:
                create_notification(
                    user,
                    'follow',
                    'طلب متابعة جديد',
                    f'{request.user.get_full_name() or request.user.username} يطلب متابعتك',
                    link=f'/profile/{request.user.username}/',
                    metadata={'requester_id': request.user.id,
                              'follow_request': True},
                )
            except Exception:
                pass
        return JsonResponse({
            'success': True,
            'action': 'requested',
            'is_following': False,
            'request_pending': True,
        })

    follow, created = UserFollow.objects.get_or_create(
        follower=request.user, following=user)
    if not created:
        follow.delete()
        action = 'unfollowed'
        # إلغاء أي طلب معلق عند إلغاء المتابعة
        UserFollowRequest.objects.filter(
            requester=request.user, target=user,
            status=UserFollowRequest.STATUS_PENDING).delete()
    else:
        action = 'followed'
        # رفض أي طلب معلق سابق عند المتابعة المباشرة
        UserFollowRequest.objects.filter(
            requester=request.user, target=user,
            status=UserFollowRequest.STATUS_PENDING).update(
            status=UserFollowRequest.STATUS_APPROVED)
        try:
            create_notification(
                user,
                'follow',
                'متابع جديد',
                f'{request.user.get_full_name() or request.user.username} بدأ بمتابعتك',
                link=f'/profile/{request.user.username}/',
                metadata={'follower_id': request.user.id},
            )
        except Exception:
            pass

    return JsonResponse({
        'success': True,
        'action': action,
        'is_following': created,
        'followers_count': UserFollow.objects.filter(following=user).count(),
    })


@require_GET
def user_followers_api(request, user_id):
    """قائمة المتابِعين"""
    user = get_object_or_404(User, pk=user_id)
    qs = (UserFollow.objects.filter(following=user)
          .select_related('follower')
          .order_by('-created_at')[:200])
    return JsonResponse({
        'success': True,
        'users': [_user_payload(f.follower, request.user) for f in qs],
        'total': UserFollow.objects.filter(following=user).count(),
    })


@require_GET
def user_following_api(request, user_id):
    """قائمة من يتابعهم المستخدم"""
    user = get_object_or_404(User, pk=user_id)
    qs = (UserFollow.objects.filter(follower=user)
          .select_related('following')
          .order_by('-created_at')[:200])
    return JsonResponse({
        'success': True,
        'users': [_user_payload(f.following, request.user) for f in qs],
        'total': UserFollow.objects.filter(follower=user).count(),
    })


@login_required
@require_POST
def user_appointment_create_api(request, user_id):
    """حجز موعد مع أي مستخدم"""
    host = get_object_or_404(User, pk=user_id)
    if host.id == request.user.id:
        return _error('لا يمكنك حجز موعد مع نفسك', code='self_booking')

    body = request.POST.dict() if request.content_type and 'multipart' in request.content_type else None
    if body is None:
        try:
            body = json.loads(request.body.decode('utf-8') or '{}')
        except (ValueError, UnicodeDecodeError):
            return _error('جسم الطلب غير صالح', code='invalid_body')

    appointment_date = (body.get('appointment_date') or '').strip()
    appointment_time = (body.get('appointment_time') or '').strip()
    if not appointment_date or not appointment_time:
        return _error('التاريخ والوقت مطلوبان', code='missing_fields')

    try:
        appt_date = datetime.strptime(appointment_date, '%Y-%m-%d').date()
        appt_time = datetime.strptime(appointment_time, '%H:%M').time()
    except ValueError:
        return _error('صيغة التاريخ/الوقت غير صحيحة', code='invalid_datetime')

    try:
        duration = int(body.get('duration') or 30)
    except (TypeError, ValueError):
        duration = 30
    duration = max(15, min(duration, 480))

    appointment_type = body.get('appointment_type') or Appointment.APPOINTMENT_TYPE_MEETING
    valid_types = {c[0] for c in Appointment.APPOINTMENT_TYPE_CHOICES}
    if appointment_type not in valid_types:
        appointment_type = Appointment.APPOINTMENT_TYPE_MEETING

    appointment = Appointment.objects.create(
        user=request.user,               # الحاجز
        target_type='user',
        target_id=host.id,               # المستقبِل
        appointment_type=appointment_type,
        appointment_date=appt_date,
        appointment_time=appt_time,
        duration=duration,
        location=(body.get('location') or '').strip()[:200],
        address=(body.get('address') or '').strip()[:2000],
        notes=(body.get('notes') or '').strip()[:2000],
        status=Appointment.STATUS_PENDING,
        priority=Appointment.PRIORITY_MEDIUM,
    )
    logger.info('user appointment %s: %s -> %s', appointment.id,
                request.user.username, host.username)
    try:
        create_notification(
            host,
            'appointment',
            'طلب موعد جديد',
            f'{request.user.get_full_name() or request.user.username} طلب موعداً معك '
            f'({appt_date} {appointment_time.strftime("%H:%M")})',
            link='/dashboard/appointments/',
            metadata={'appointment_id': appointment.id, 'booker_id': request.user.id},
        )
    except Exception:
        pass
    return JsonResponse({
        'success': True,
        'appointment_id': appointment.id,
        'status': appointment.status,
    }, status=201)


@login_required
@require_GET
def user_appointments_api(request):
    """مواعيدي: التي حجزتها + التي حُجزت معي"""
    booked = (Appointment.objects
              .filter(user=request.user)
              .select_related('user')
              .order_by('-appointment_date', '-appointment_time')[:100])
    received = (Appointment.objects
                .filter(target_type='user', target_id=request.user.id)
                .select_related('user')
                .order_by('-appointment_date', '-appointment_time')[:100])

    def payload(a, role):
        other = a.target_id if role == 'booked' else a.user_id
        try:
            other_user = User.objects.get(pk=other)
            other_name = other_user.get_full_name() or other_user.username
            other_username = other_user.username
        except User.DoesNotExist:
            other_name = other_username = ''
        return {
            'id': a.id,
            'role': role,
            'other_name': other_name,
            'other_username': other_username,
            'type': a.get_appointment_type_display(),
            'date': a.appointment_date.strftime('%Y-%m-%d'),
            'time': a.appointment_time.strftime('%H:%M'),
            'duration': a.duration,
            'location': a.location,
            'notes': a.notes,
            'status': a.status,
            'status_display': a.get_status_display(),
        }

    return JsonResponse({
        'success': True,
        'booked': [payload(a, 'booked') for a in booked],
        'received': [payload(a, 'received') for a in received],
    })


# ==================== منشورات المستخدم ====================

@login_required
@require_POST
def _post_images(post):
    """كل صور المنشور — الرئيسية + الإضافية مرتبة"""
    urls = []
    if post.image:
        try:
            urls.append(post.image.url)
        except Exception:
            pass
    for extra in post.extra_images.all():
        try:
            urls.append(extra.image.url)
        except Exception:
            pass
    return urls


def _extract_hashtags(text):
    """استخراج الهاشتاقات من نص — #tag (أحرف/أرقام/عربي/شرطة سفلية)"""
    if not text:
        return []
    tags = re.findall(r'#([\w\u0600-\u06FF_]{2,50})', text)
    seen, out = set(), []
    for t in tags:
        tl = t.lower()
        if tl not in seen:
            seen.add(tl)
            out.append(t)
    return out[:10]


def _parse_scheduled_at(raw):
    """تحليل موعد النشر المجدول — ISO أو datetime-local"""
    if not raw:
        return None
    try:
        dt = datetime.fromisoformat(str(raw).replace('Z', '+00:00'))
        if timezone.is_naive(dt):
            dt = timezone.make_aware(dt)
        if dt <= timezone.now():
            return None
        return dt
    except Exception:
        return None


def user_post_create_api(request):
    """إنشاء منشور شخصي (نص و/أو صور متعددة) — multipart"""
    content = (request.POST.get('content') or '').strip()
    image = request.FILES.get('image')
    extra_files = request.FILES.getlist('images')
    if not content and not image and not extra_files:
        return _error('يجب إضافة نص أو صورة', code='empty_post')
    all_files = ([image] if image else []) + list(extra_files)
    if len(all_files) > 6:
        return _error('الحد الأقصى 6 صور', code='too_many_images')
    for f in all_files:
        if f.size > 8 * 1024 * 1024:
            return _error('الصورة كبيرة جداً (الحد 8MB)', code='file_too_large')
    scheduled_at = _parse_scheduled_at(request.POST.get('scheduled_at'))
    mood = (request.POST.get('mood') or '').strip()[:50]
    post = UserPost.objects.create(
        user=request.user,
        content=content[:5000],
        image=image,
        scheduled_at=scheduled_at,
        hashtags=_extract_hashtags(content),
        mood=mood,
    )
    for i, f in enumerate(extra_files[:5]):
        UserPostImage.objects.create(post=post, image=f, order=i)
    # استطلاع اختياري
    poll_question = (request.POST.get('poll_question') or '').strip()[:300]
    poll_opts_raw = (request.POST.get('poll_options') or '').strip()
    if poll_question and poll_opts_raw:
        try:
            opts = json.loads(poll_opts_raw)
            if isinstance(opts, list):
                opts = [str(o).strip()[:120] for o in opts if str(o).strip()][:6]
            else:
                opts = []
        except Exception:
            opts = []
        if 2 <= len(opts) <= 6:
            UserPoll.objects.create(post=post, question=poll_question,
                                    options=opts)
    _notify_mentions(post.content,
                     request.user,
                     f'/post/{post.id}/')
    return JsonResponse({
        'success': True,
        'post': {
            'id': post.id,
            'content': post.content,
            'image_url': post.image.url if post.image else None,
            'images': _post_images(post),
            'created_at': post.created_at.isoformat(),
            'likes_count': 0,
            'scheduled_at': post.scheduled_at.isoformat() if post.scheduled_at else None,
            'hashtags': post.hashtags,
            'mood': post.mood,
        },
    }, status=201)


@login_required
@require_POST
def user_post_like_api(request, post_id):
    """إعجاب / إلغاء إعجاب بمنشور"""
    post = get_object_or_404(UserPost.objects.select_related('user'), pk=post_id)
    like, created = UserPostLike.objects.get_or_create(post=post, user=request.user)
    if not created:
        like.delete()
        liked = False
    else:
        liked = True
        if post.user_id != request.user.id:
            try:
                create_notification(
                    post.user,
                    'post',
                    'إعجاب بمنشورك',
                    f'{request.user.get_full_name() or request.user.username} أعجب بمنشورك',
                    link=f'/profile/{request.user.username}/',
                    metadata={'post_id': post.id, 'liker_id': request.user.id},
                )
            except Exception:
                pass
    return JsonResponse({
        'success': True,
        'liked': liked,
        'likes_count': _likes_count_for(post),
    })


@login_required
@require_POST
def user_post_delete_api(request, post_id):
    """حذف منشور — لصاحب المنشور فقط"""
    post = get_object_or_404(UserPost, pk=post_id)
    if post.user_id != request.user.id and not request.user.is_staff:
        return _error('غير مسموح', status=403, code='forbidden')
    post.delete()
    return JsonResponse({'success': True, 'deleted_id': post_id})


# ==================== تعليقات المنشورات ====================

def _comment_payload(comment, request_user):
    liked = False
    if request_user and request_user.is_authenticated:
        liked = UserCommentLike.objects.filter(
            comment=comment, user=request_user).exists()
    return {
        'id': comment.id,
        'post_id': comment.post_id,
        'content': comment.content,
        'parent_id': comment.parent_id,
        'reply_to': (comment.parent.user.username
                     if comment.parent_id and comment.parent else None),
        'created_at': comment.created_at.isoformat(),
        'is_mine': (request_user and request_user.is_authenticated
                    and comment.user_id == request_user.id),
        'can_delete': (request_user and request_user.is_authenticated
                       and (comment.user_id == request_user.id
                            or comment.post.user_id == request_user.id
                            or request_user.is_staff)),
        'can_edit': (request_user and request_user.is_authenticated
                     and (comment.user_id == request_user.id
                          or request_user.is_staff)),
        'likes_count': comment.likes.count(),
        'liked': liked,
        'edited': comment.is_edited,
        'is_pinned': comment.is_pinned,
        'can_pin': (request_user and request_user.is_authenticated
                    and comment.post.user_id == request_user.id),
        'user': _user_payload(comment.user, request_user),
    }


@require_GET
def user_post_comments_api(request, post_id):
    """قائمة تعليقات منشور — رئيسية أولاً ثم ردودها"""
    post = get_object_or_404(UserPost, pk=post_id)
    comments = (post.comments.select_related('user', 'parent__user')
                .all()[:300])
    top_level = [c for c in comments if c.parent_id is None]
    replies_map = {}
    for c in comments:
        if c.parent_id:
            replies_map.setdefault(c.parent_id, []).append(c)
    # ترتيب: top=إعجابات، newest=الأحدث، oldest=الأقدم — المثبت أولاً دائماً
    sort_mode = (request.GET.get('sort') or 'newest').strip()
    pinned = [c for c in top_level if c.is_pinned]
    rest = [c for c in top_level if not c.is_pinned]
    if sort_mode == 'top':
        rest.sort(key=lambda c: (-c.likes.count(), c.created_at))
    elif sort_mode == 'oldest':
        rest.sort(key=lambda c: c.created_at)
    else:
        rest.sort(key=lambda c: c.created_at, reverse=True)
    ordered = []
    for c in pinned + rest:
        ordered.append(c)
        ordered.extend(sorted(replies_map.get(c.id, []),
                              key=lambda r: r.created_at))
    return JsonResponse({
        'success': True,
        'comments': [_comment_payload(c, request.user) for c in ordered],
    })


@login_required
@require_POST
def user_post_comment_create_api(request, post_id):
    """إضافة تعليق على منشور"""
    post = get_object_or_404(UserPost, pk=post_id)
    if not post.comments_enabled:
        return _error('التعليقات مغلقة على هذا المنشور', code='comments_disabled', status=403)
    # جمهور التعليقات: متابِعون فقط أو مقربون فقط
    aud = getattr(post, 'comments_audience', 'everyone')
    if aud == 'followers' and request.user.is_authenticated:
        if not UserFollow.objects.filter(
                follower=request.user, following=post.user).exists() \
           and post.user_id != request.user.id:
            return _error('التعليق للمتابِعين فقط', code='followers_only', status=403)
    elif aud == 'close_friends':
        from .models import UserCloseFriend
        if not UserCloseFriend.objects.filter(
                owner=post.user, friend=request.user).exists() \
           and post.user_id != request.user.id:
            return _error('التعليق للمقربين فقط', code='close_friends_only', status=403)
    try:
        data = json.loads(request.body or '{}')
    except Exception:
        data = request.POST
    content = (data.get('content') or '').strip()
    if not content:
        return _error('التعليق فارغ', code='empty')
    if len(content) > 1000:
        return _error('التعليق طويل جداً', code='too_long')
    parent = None
    parent_id = data.get('parent_id')
    if parent_id:
        parent = UserPostComment.objects.filter(
            pk=parent_id, post=post, parent__isnull=True).first()
        if not parent:
            return _error('التعليق الأصلي غير موجود', code='bad_parent')
    comment = UserPostComment.objects.create(
        post=post, user=request.user, content=content, parent=parent)
    _notify_mentions(comment.content,
                     request.user,
                     f'/post/{post.id}/')
    # إشعار صاحب التعليق الأصلي عند الرد عليه
    if parent and parent.user_id != request.user.id:
        try:
            create_notification(
                parent.user,
                'post',
                'رد على تعليقك',
                f'{request.user.get_full_name() or request.user.username} رد على تعليقك',
                link=f'/post/{post.id}/',
                metadata={'post_id': post.id, 'comment_id': comment.id},
            )
        except Exception:
            pass
    if post.user_id != request.user.id:
        try:
            create_notification(
                post.user,
                'post',
                'تعليق على منشورك',
                f'{request.user.get_full_name() or request.user.username} علّق على منشورك',
                link=f'/profile/{request.user.username}/',
                metadata={'post_id': post.id, 'comment_id': comment.id},
            )
        except Exception:
            pass
    return JsonResponse({
        'success': True,
        'comment': _comment_payload(comment, request.user),
        'comments_count': post.comments.count(),
    })


@login_required
@require_POST
def user_post_comment_delete_api(request, comment_id):
    """حذف تعليق — صاحب التعليق أو صاحب المنشور"""
    comment = get_object_or_404(UserPostComment, pk=comment_id)
    if (comment.user_id != request.user.id
            and comment.post.user_id != request.user.id
            and not request.user.is_staff):
        return _error('غير مسموح', status=403, code='forbidden')
    post_id = comment.post_id
    comment.delete()
    return JsonResponse({'success': True, 'deleted_id': comment_id,
                         'post_id': post_id,
                         'comments_count': UserPostComment.objects.filter(post_id=post_id).count()})


@login_required
@require_POST
def comment_pin_api(request, comment_id):
    """تثبيت/إلغاء تثبيت تعليق — لصاحب المنشور فقط"""
    comment = get_object_or_404(
        UserPostComment.objects.select_related('post'), pk=comment_id)
    if comment.post.user_id != request.user.id and not request.user.is_staff:
        return _error('غير مسموح', status=403, code='forbidden')
    if comment.parent_id:
        return _error('لا يمكن تثبيت رد — ثبّت التعليق الأصلي', code='is_reply')
    comment.is_pinned = not comment.is_pinned
    comment.save(update_fields=['is_pinned'])
    return JsonResponse({'success': True, 'is_pinned': comment.is_pinned})


# ==================== حفظ المنشورات ====================

@login_required
@require_POST
def user_post_save_api(request, post_id):
    """حفظ/إلغاء حفظ منشور"""
    post = get_object_or_404(UserPost, pk=post_id)
    saved = UserSavedPost.objects.filter(user=request.user, post=post).first()
    if saved:
        saved.delete()
        is_saved = False
    else:
        UserSavedPost.objects.get_or_create(user=request.user, post=post)
        is_saved = True
    return JsonResponse({
        'success': True,
        'saved': is_saved,
        'saves_count': post.saves.count(),
    })


@login_required
@require_GET
def my_saved_posts_api(request):
    """قائمة المنشورات المحفوظة"""
    saves = (UserSavedPost.objects
             .filter(user=request.user)
             .select_related('post__user')
             .order_by('-created_at')[:100])
    liked_ids = set(UserPostLike.objects
                    .filter(user=request.user, post__in=[s.post for s in saves])
                    .values_list('post_id', flat=True))
    results = [{
        'id': s.post.id,
        'content': s.post.content,
        'image_url': s.post.image.url if s.post.image else None,
        'created_at': s.post.created_at.isoformat(),
        'saved_at': s.created_at.isoformat(),
        'likes_count': _likes_count_for(s.post),
        'comments_count': s.post.comments.count(),
        'liked': s.post.id in liked_ids,
        'is_mine': s.post.user_id == request.user.id,
        'can_delete': (s.post.user_id == request.user.id
                       or request.user.is_staff),
        'saved': True,
        'user': _user_payload(s.post.user, request.user),
    } for s in saves]
    return JsonResponse({'success': True, 'posts': results})


# ==================== أبرز اللحظات (Highlights) ====================

def _highlight_payload(highlight, request_user):
    stories = list(highlight.stories.all().order_by('created_at'))[:30]
    return {
        'id': highlight.id,
        'title': highlight.title,
        'cover_url': (highlight.cover_image.url if highlight.cover_image
                      else (stories[-1].image.url if stories and stories[-1].image else None)),
        'stories_count': len(stories),
        'created_at': highlight.created_at.isoformat(),
        'is_mine': highlight.user_id == request_user.id,
        'stories': [{
            'id': s.id,
            'image_url': s.image.url if s.image else None,
            'video_url': s.video.url if s.video else None,
            'content': s.content,
            'remaining_seconds': 0,
            'views_count': s.views_count,
            'viewed': False,
            'is_mine': s.user_id == request_user.id,
        } for s in stories],
    }


@login_required
@require_POST
def story_highlight_create_api(request):
    """إنشاء highlight من قصص محددة"""
    try:
        data = json.loads(request.body or '{}')
    except Exception:
        data = request.POST
    title = (data.get('title') or '').strip()[:80]
    story_ids = data.get('story_ids') or []
    if not title:
        return _error('أدخل عنواناً', code='empty_title')
    stories = list(UserStory.objects.filter(
        pk__in=story_ids, user=request.user)[:30])
    if not stories:
        return _error('اختر قصة واحدة على الأقل', code='no_stories')
    hl = UserStoryHighlight.objects.create(user=request.user, title=title)
    hl.stories.set(stories)
    if stories[-1].image:
        hl.cover_image = stories[-1].image
        hl.save(update_fields=['cover_image'])
    return JsonResponse({'success': True, 'highlight': _highlight_payload(hl, request.user)})


@login_required
@require_POST
def story_highlight_add_story_api(request, highlight_id):
    """إضافة قصة لـ highlight موجود"""
    hl = get_object_or_404(UserStoryHighlight, pk=highlight_id, user=request.user)
    try:
        data = json.loads(request.body or '{}')
    except Exception:
        data = request.POST
    story = get_object_or_404(UserStory, pk=data.get('story_id'), user=request.user)
    hl.stories.add(story)
    if not hl.cover_image and story.image:
        hl.cover_image = story.image
        hl.save(update_fields=['cover_image'])
    return JsonResponse({'success': True, 'highlight': _highlight_payload(hl, request.user)})


@login_required
@require_POST
def story_highlight_delete_api(request, highlight_id):
    """حذف highlight — للمالك فقط"""
    hl = get_object_or_404(UserStoryHighlight, pk=highlight_id, user=request.user)
    hl.delete()
    return JsonResponse({'success': True, 'deleted_id': highlight_id})


# ==================== إعادة النشر + المشاهدات ====================

def _repost_info(post):
    """بيانات المنشور الأصلي إذا كان هذا المنشور إعادة نشر"""
    orig = post.repost_of
    if not orig:
        return None
    return {
        'id': orig.id,
        'content': orig.content,
        'image_url': orig.image.url if orig.image else None,
        'author_name': orig.user.get_full_name() or orig.user.username,
        'author_username': orig.user.username,
        'profile_url': f'/profile/{orig.user.username}/',
        'created_at': orig.created_at.isoformat(),
    }


@login_required
@require_POST
def user_post_repost_api(request, post_id):
    """إعادة نشر منشور — مع تعليق اختياري"""
    orig = get_object_or_404(UserPost, pk=post_id)
    if not orig.reposts_enabled:
        return _error('إعادة النشر غير مسموحة على هذا المنشور', code='reposts_disabled', status=403)
    try:
        data = json.loads(request.body or '{}')
    except Exception:
        data = request.POST
    comment = (data.get('comment') or '').strip()[:500]
    # لا يمكن إعادة نشر إعادة نشر — أعد نشر الأصل
    target = orig.repost_of or orig
    if target.user_id == request.user.id:
        return _error('لا يمكنك إعادة نشر منشورك', code='self_repost')
    repost = UserPost.objects.create(
        user=request.user,
        repost_of=target,
        repost_comment=comment,
    )
    try:
        create_notification(
            target.user,
            'post',
            'إعادة نشر لمنشورك',
            f'{request.user.get_full_name() or request.user.username} أعاد نشر منشورك',
            link=f'/post/{target.id}/',
            metadata={'post_id': target.id, 'repost_id': repost.id},
        )
    except Exception:
        pass
    return JsonResponse({'success': True, 'repost_id': repost.id,
                         'reposts_count': target.reposts.count()})


@login_required
@require_POST
def user_post_view_api(request, post_id):
    """تسجيل مشاهدة منشور (idempotent)"""
    post = get_object_or_404(UserPost, pk=post_id)
    UserPostView.objects.get_or_create(post=post, user=request.user)
    return JsonResponse({'success': True, 'views_count': post.post_views.count()})


@login_required
@require_GET
def user_post_viewers_api(request, post_id):
    """قائمة من شاهد المنشور — للمالك فقط"""
    post = get_object_or_404(UserPost, pk=post_id)
    if post.user_id != request.user.id and not request.user.is_staff:
        return _error('غير مسموح', status=403, code='forbidden')
    views = (post.post_views.select_related('user')
             .order_by('-created_at')[:100])
    return JsonResponse({
        'success': True,
        'views_count': post.post_views.count(),
        'viewers': [_user_payload(v.user, request.user) for v in views],
    })


# ==================== حظر المستخدمين ====================

@login_required
@require_POST
def user_block_toggle_api(request, user_id):
    """حظر/إلغاء حظر مستخدم"""
    target = get_object_or_404(User, pk=user_id)
    if target.id == request.user.id:
        return _error('لا يمكنك حظر نفسك', code='self_block')
    block = UserBlock.objects.filter(blocker=request.user, blocked=target).first()
    if block:
        block.delete()
        blocked = False
    else:
        UserBlock.objects.get_or_create(blocker=request.user, blocked=target)
        blocked = True
    return JsonResponse({'success': True, 'blocked': blocked})


@require_GET
def user_block_status_api(request, user_id):
    """هل المستخدم محظور من طرفي أو حاظر لي؟"""
    target = get_object_or_404(User, pk=user_id)
    i_blocked = (request.user.is_authenticated
                 and UserBlock.objects.filter(
                     blocker=request.user, blocked=target).exists())
    blocked_me = (request.user.is_authenticated and request.user.id != target.id
                  and UserBlock.objects.filter(
                      blocker=target, blocked=request.user).exists())
    return JsonResponse({
        'success': True,
        'i_blocked': i_blocked,
        'blocked_me': blocked_me,
    })


@login_required
@require_GET
def my_blocks_api(request):
    """قائمة من حظرتهم"""
    blocks = (UserBlock.objects.filter(blocker=request.user)
              .select_related('blocked')
              .order_by('-created_at')[:200])
    return JsonResponse({
        'success': True,
        'users': [_user_payload(b.blocked, request.user) for b in blocks],
    })


# ==================== اقتراحات المتابعة ====================

@login_required
@require_GET
def user_suggestions_api(request):
    """مستخدمون مقترح متابعتهم — أصدقاء أصدقائك + نشطون مؤخراً"""
    from django.db.models import Count
    # من يتابعهم من أتابعهم (درجة ثانية)
    my_following = set(UserFollow.objects.filter(follower=request.user)
                       .values_list('following_id', flat=True))
    second_degree = (UserFollow.objects
                     .filter(following_id__in=my_following)
                     .exclude(follower_id__in=my_following | {request.user.id})
                     .exclude(follower=request.user)
                     .values('follower_id')
                     .annotate(score=Count('follower'))
                     .order_by('-score')[:15])
    candidate_ids = [r['follower_id'] for r in second_degree]
    # أضف نشطين (last_seen حديث) إن نقص العدد
    if len(candidate_ids) < 10:
        active_ids = list(
            UserProfile.objects
            .filter(last_seen__isnull=False, hide_online_status=False)
            .exclude(user_id__in=my_following | {request.user.id} | set(candidate_ids))
            .order_by('-last_seen')
            .values_list('user_id', flat=True)[:10 - len(candidate_ids)])
        candidate_ids += active_ids
    # استبعد المحظورين
    blocked_ids = set(UserBlock.objects.filter(blocker=request.user)
                      .values_list('blocked_id', flat=True))
    blocked_me_ids = set(UserBlock.objects.filter(blocked=request.user)
                         .values_list('blocker_id', flat=True))
    exclude = set(candidate_ids) & (blocked_ids | blocked_me_ids)
    candidate_ids = [i for i in candidate_ids if i not in exclude]
    users = User.objects.filter(id__in=candidate_ids).select_related('user_profile')[:15]
    order = {uid: i for i, uid in enumerate(candidate_ids)}
    users = sorted(users, key=lambda u: order.get(u.id, 999))
    return JsonResponse({
        'success': True,
        'users': [_user_payload(u, request.user) for u in users],
    })


# ==================== نشاط الحساب ====================

@login_required
@require_GET
def my_activity_api(request):
    """آخر التفاعلات على محتواي — من الإشعارات"""
    items = (NotificationRecipient.objects
             .filter(user=request.user, is_archived=False)
             .select_related('notification')
             .order_by('-created_at')[:50])
    return JsonResponse({
        'success': True,
        'activity': [{
            'id': r.id,
            'title': r.title,
            'message': r.message or '',
            'link': r.link,
            'created_at': r.created_at.isoformat(),
        } for r in items],
    })


# ==================== الرد التلقائي ====================

@login_required
def my_auto_reply_api(request):
    """GET/POST إعدادات الرد التلقائي"""
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    if request.method == 'POST':
        try:
            data = json.loads(request.body or '{}')
        except Exception:
            data = request.POST
        profile.auto_reply_enabled = bool(data.get('enabled', False))
        profile.auto_reply_text = (data.get('text') or '').strip()[:500]
        profile.save(update_fields=['auto_reply_enabled', 'auto_reply_text'])
    return JsonResponse({
        'success': True,
        'enabled': profile.auto_reply_enabled,
        'text': profile.auto_reply_text,
    })


# ==================== المنشن (@username) ====================

_MENTION_RE = re.compile(r'@([A-Za-z0-9_.]{2,30})')


def _notify_mentions(text, actor, link):
    """إشعار المستخدمين المذكورين بـ @username"""
    if not text:
        return
    usernames = set(_MENTION_RE.findall(text))
    if not usernames:
        return
    mentioned = User.objects.filter(username__in=usernames)
    for u in mentioned:
        if u.id == actor.id:
            continue
        try:
            create_notification(
                u,
                'mention',
                'منشن في منشور',
                f'{actor.get_full_name() or actor.username} ذكرك في منشور',
                link=link,
                metadata={'actor_id': actor.id},
            )
        except Exception:
            pass


# ==================== بحث المستخدمين ====================

@require_GET
def user_search_api(request):
    """بحث سريع عن المستخدمين بالاسم أو اليوزرنيم"""
    q = (request.GET.get('q') or '').strip()
    if len(q) < 2:
        return JsonResponse({'success': True, 'users': []})
    users = (User.objects
             .filter(Q(username__icontains=q)
                     | Q(first_name__icontains=q)
                     | Q(last_name__icontains=q))
             .exclude(is_active=False)[:8])
    return JsonResponse({
        'success': True,
        'users': [_user_payload(u, request.user) for u in users],
    })


# ==================== تقييم المستخدمين ====================

def _rating_payload(r, request_user):
    return {
        'id': r.id,
        'rating': r.rating,
        'review': r.review,
        'created_at': r.created_at.isoformat(),
        'is_mine': r.rater_id == request_user.id,
        'rater': _user_payload(r.rater, request_user),
    }


@require_GET
def user_ratings_api(request, user_id):
    """تقييمات مستخدم + الإحصائيات"""
    user = get_object_or_404(User, pk=user_id)
    ratings = user.ratings_received.select_related('rater').all()[:100]
    stats = user.ratings_received.aggregate(avg=Avg('rating'), count=Count('id'))
    my_rating = None
    if request.user.is_authenticated:
        mine = user.ratings_received.filter(rater=request.user).first()
        if mine:
            my_rating = _rating_payload(mine, request.user)
    return JsonResponse({
        'success': True,
        'average': round(stats['avg'] or 0, 1),
        'count': stats['count'] or 0,
        'my_rating': my_rating,
        'ratings': [_rating_payload(r, request.user) for r in ratings],
    })


@login_required
@require_POST
def user_rating_create_api(request, user_id):
    """تقييم/تحديث تقييم مستخدم"""
    rated = get_object_or_404(User, pk=user_id)
    if rated.id == request.user.id:
        return _error('لا يمكنك تقييم نفسك', code='self_rating')
    try:
        data = json.loads(request.body or '{}')
    except Exception:
        data = request.POST
    try:
        stars = int(data.get('rating', 0))
    except (TypeError, ValueError):
        stars = 0
    if stars < 1 or stars > 5:
        return _error('التقييم يجب أن يكون بين 1 و 5', code='invalid_rating')
    review = (data.get('review') or '').strip()[:1000]
    rating, created = UserRating.objects.update_or_create(
        rater=request.user, rated=rated,
        defaults={'rating': stars, 'review': review})
    if not created:
        try:
            create_notification(
                rated,
                'rating',
                'تم تحديث تقييمك',
                f'{request.user.get_full_name() or request.user.username} حدّث تقييمه لك',
                link=f'/profile/{request.user.username}/',
                metadata={'rating_id': rating.id},
            )
        except Exception:
            pass
    elif rated.id != request.user.id:
        try:
            create_notification(
                rated,
                'rating',
                'تقييم جديد',
                f'{request.user.get_full_name() or request.user.username} قيّمك بـ {stars} نجوم',
                link=f'/profile/{request.user.username}/',
                metadata={'rating_id': rating.id},
            )
        except Exception:
            pass
    stats = rated.ratings_received.aggregate(avg=Avg('rating'), count=Count('id'))
    return JsonResponse({
        'success': True,
        'rating': _rating_payload(rating, request.user),
        'average': round(stats['avg'] or 0, 1),
        'count': stats['count'] or 0,
    })


# ==================== استطلاعات الرأي ====================

def _poll_payload(poll, request_user):
    counts = [0] * len(poll.options)
    for v in poll.votes.all():
        if 0 <= v.option_index < len(counts):
            counts[v.option_index] += 1
    my_vote = None
    if request_user and request_user.is_authenticated:
        mv = poll.votes.filter(user=request_user).first()
        if mv:
            my_vote = mv.option_index
    total = sum(counts)
    return {
        'id': poll.id,
        'question': poll.question,
        'options': poll.options,
        'choices': [{'text': poll.options[i], 'count': counts[i]}
                    for i in range(len(poll.options))],
        'counts': counts,
        'total': total,
        'my_vote': my_vote,
        'ended': poll.is_ended,
    }


@login_required
@require_POST
def poll_vote_api(request, poll_id):
    """تصويت على استطلاع — صوت واحد قابل للتغيير"""
    poll = get_object_or_404(UserPoll.objects.select_related('post__user'), pk=poll_id)
    if poll.is_ended:
        return _error('انتهى الاستطلاع', code='poll_ended')
    try:
        data = json.loads(request.body or '{}')
    except Exception:
        data = request.POST
    try:
        idx = int(data.get('option', -1))
    except (TypeError, ValueError):
        idx = -1
    if idx < 0 or idx >= len(poll.options):
        return _error('خيار غير صالح', code='invalid_option')
    vote, _ = UserPollVote.objects.update_or_create(
        poll=poll, user=request.user, defaults={'option_index': idx})
    if poll.post.user_id != request.user.id:
        try:
            create_notification(
                poll.post.user,
                'poll',
                'صوت على استطلاعك',
                f'{request.user.get_full_name() or request.user.username} صوّت على "{poll.question[:60]}"',
                link=f'/post/{poll.post_id}/',
                metadata={'poll_id': poll.id},
            )
        except Exception:
            pass
    return JsonResponse({'success': True, 'poll': _poll_payload(poll, request.user)})


@login_required
@require_GET
def poll_results_api(request, poll_id):
    """نتائج الاستطلاع"""
    poll = get_object_or_404(UserPoll, pk=poll_id)
    return JsonResponse({'success': True, 'poll': _poll_payload(poll, request.user)})


# ==================== تثبيت المنشورات ====================

@login_required
@require_POST
def user_post_pin_api(request, post_id):
    """تثبيت / إلغاء تثبيت منشور — للمالك فقط"""
    post = get_object_or_404(UserPost, pk=post_id)
    if post.user_id != request.user.id:
        return _error('فقط المالك يمكنه التثبيت', code='forbidden', status=403)
    post.is_pinned = not post.is_pinned
    post.save(update_fields=['is_pinned'])
    return JsonResponse({'success': True, 'is_pinned': post.is_pinned})


@login_required
@require_POST
def user_post_settings_api(request, post_id):
    """تبديل السماح بالتعليقات / إعادة النشر — للمالك فقط"""
    post = get_object_or_404(UserPost, pk=post_id)
    if post.user_id != request.user.id:
        return _error('يمكنك إدارة منشوراتك فقط', code='forbidden', status=403)
    try:
        data = json.loads(request.body or '{}')
    except Exception:
        data = request.POST
    changed = []
    if 'comments_enabled' in data:
        post.comments_enabled = bool(data.get('comments_enabled'))
        changed.append('comments_enabled')
    if 'reposts_enabled' in data:
        post.reposts_enabled = bool(data.get('reposts_enabled'))
        changed.append('reposts_enabled')
    if 'comments_audience' in data:
        aud = str(data.get('comments_audience') or 'everyone')
        if aud in ('everyone', 'followers', 'close_friends'):
            post.comments_audience = aud
            changed.append('comments_audience')
    if 'is_archived' in data:
        post.is_archived = bool(data.get('is_archived'))
        changed.append('is_archived')
    if changed:
        post.save(update_fields=changed)
    return JsonResponse({
        'success': True,
        'comments_enabled': post.comments_enabled,
        'reposts_enabled': post.reposts_enabled,
        'comments_audience': post.comments_audience,
        'is_archived': post.is_archived,
    })


@login_required
@require_POST
def user_post_edit_api(request, post_id):
    """تعديل نص المنشور — للمالك فقط"""
    post = get_object_or_404(UserPost, pk=post_id)
    if post.user_id != request.user.id:
        return _error('يمكنك تعديل منشوراتك فقط', code='forbidden', status=403)
    if post.image or post.extra_images.exists() or getattr(post, 'poll', None):
        return _error('يمكن تعديل المنشورات النصية فقط', code='not_text')
    content = (request.POST.get('content') or request.POST.get('text') or '').strip()[:5000]
    if not content:
        return _error('النص فارغ', code='empty')
    post.content = content
    post.is_edited = True
    post.hashtags = _extract_hashtags(content)
    post.save(update_fields=['content', 'is_edited', 'hashtags'])
    return JsonResponse({'success': True, 'content': post.content})


# ==================== حالة الاتصال ====================

@login_required
@require_POST
def presence_ping_api(request):
    """نبضةPresence — تحديث آخر ظهور للمستخدم"""
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    profile.last_seen = timezone.now()
    profile.save(update_fields=['last_seen'])
    return JsonResponse({'success': True, 'last_seen': profile.last_seen.isoformat()})


# ==================== إشعارات سريعة (جرس الـ navbar) ====================

# خريطة مجموعات تفضيلات الإشعارات → أنواع الإشعار الفعلية
_NOTIF_MUTE_MAP = {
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


def _muted_notif_types(user):
    """أنواع الإشعارات التي كتمها المستخدم"""
    try:
        profile = getattr(user, 'user_profile', None)
        muted_groups = set((profile.muted_notif_types if profile else []) or [])
    except Exception:
        muted_groups = set()
    out = set()
    for g in muted_groups:
        out |= _NOTIF_MUTE_MAP.get(g, set())
    return out


@login_required
@require_GET
def notifications_recent_api(request):
    """آخر الإشعارات للـ dropdown — بدون أرشيف"""
    muted_types = _muted_notif_types(request.user)
    qs = NotificationRecipient.objects.filter(
        user=request.user, is_archived=False)
    if muted_types:
        qs = qs.exclude(notification__notification_type__in=muted_types)
    recipients = (qs.select_related('notification')
                  .order_by('-created_at')[:8])
    items = [{
        'id': r.id,
        'title': r.title,
        'message': (r.message or '')[:120],
        'link': r.link,
        'is_read': r.is_read,
        'created_at': r.created_at.isoformat(),
    } for r in recipients]
    unread_qs = NotificationRecipient.objects.filter(
        user=request.user, is_read=False, is_archived=False)
    if muted_types:
        unread_qs = unread_qs.exclude(notification__notification_type__in=muted_types)
    unread = unread_qs.count()
    return JsonResponse({'success': True, 'notifications': items, 'unread_count': unread})


@login_required
@require_POST
def notifications_mark_all_read_api(request):
    """تعليم كل الإشعارات كمقروءة"""
    updated = NotificationRecipient.objects.filter(
        user=request.user, is_read=False, is_archived=False
    ).update(is_read=True)
    return JsonResponse({'success': True, 'updated': updated})


@login_required
@require_POST
def notification_mark_read_api(request, recipient_id):
    """تعليم إشعار واحد كمقروء"""
    NotificationRecipient.objects.filter(
        pk=recipient_id, user=request.user).update(is_read=True)
    return JsonResponse({'success': True})


@login_required
@require_POST
def notification_delete_api(request, recipient_id):
    """حذف إشعار (أرشفة)"""
    NotificationRecipient.objects.filter(
        pk=recipient_id, user=request.user).update(is_archived=True)
    return JsonResponse({'success': True})


# ==================== رسائل مباشرة بين المستخدمين ====================

def _dm_payload(dm, request_user):
    if dm.is_deleted:
        return {
            'id': dm.id,
            'deleted': True,
            'is_mine': dm.sender_id == request_user.id,
            'created_at': dm.created_at.isoformat(),
        }
    other = dm.receiver if dm.sender_id == request_user.id else dm.sender
    reply_preview = None
    if dm.reply_to_id:
        rt = dm.reply_to
        if rt and not rt.is_deleted:
            reply_preview = {
                'id': rt.id,
                'content': (rt.content or '')[:120],
                'sender_name': rt.sender.get_full_name() or rt.sender.username,
                'is_mine': rt.sender_id == request_user.id,
            }
        else:
            reply_preview = {'id': dm.reply_to_id, 'deleted': True}
    return {
        'id': dm.id,
        'content': dm.content,
        'image_url': dm.image.url if dm.image else None,
        'audio_url': dm.audio.url if dm.audio else None,
        'is_mine': dm.sender_id == request_user.id,
        'is_read': dm.is_read,
        'is_edited': dm.is_edited,
        'is_starred': dm.is_starred,
        'is_pinned': dm.is_pinned,
        'reaction': dm.reaction,
        'card_type': dm.card_type,
        'card_data': dm.card_data,
        'reply_to': reply_preview,
        'created_at': dm.created_at.isoformat(),
        'sender': _user_payload(dm.sender, request_user),
        'partner': _user_payload(other, request_user),
    }


@login_required
@require_POST
def user_dm_react_api(request, message_id):
    """إضافة/تغيير/إزالة تفاعل على رسالة"""
    dm = get_object_or_404(UserDM, pk=message_id)
    if dm.sender_id != request.user.id and dm.receiver_id != request.user.id:
        return _error('ليست رسالتك', code='forbidden', status=403)
    try:
        data = json.loads(request.body or '{}')
    except Exception:
        data = request.POST
    emoji = (data.get('emoji') or '').strip()[:8]
    dm.reaction = '' if dm.reaction == emoji else emoji
    dm.save(update_fields=['reaction'])
    return JsonResponse({'success': True, 'reaction': dm.reaction})


@login_required
@require_POST
def user_dm_delete_api(request, message_id):
    """حذف رسالة — للمرسل فقط"""
    dm = get_object_or_404(UserDM, pk=message_id)
    if dm.sender_id != request.user.id:
        return _error('يمكن حذف رسائلك فقط', code='forbidden', status=403)
    dm.is_deleted = True
    dm.content = ''
    dm.image = None
    dm.audio = None
    dm.card_data = None
    dm.card_type = ''
    dm.save(update_fields=['is_deleted', 'content', 'image', 'audio',
                           'card_data', 'card_type'])
    return JsonResponse({'success': True})


@login_required
@require_POST
def user_dm_edit_api(request, message_id):
    """تعديل رسالة نصية — للمرسل فقط"""
    dm = get_object_or_404(UserDM, pk=message_id)
    if dm.sender_id != request.user.id:
        return _error('يمكن تعديل رسائلك فقط', code='forbidden', status=403)
    if dm.is_deleted or dm.image or dm.audio or dm.card_type:
        return _error('يمكن تعديل الرسائل النصية فقط', code='not_text')
    content = (request.POST.get('content') or '').strip()[:4000]
    if not content:
        return _error('الرسالة فارغة', code='empty')
    dm.content = content
    dm.is_edited = True
    dm.save(update_fields=['content', 'is_edited'])
    return JsonResponse({'success': True, 'content': dm.content})


@login_required
@require_POST
def user_dm_star_api(request, message_id):
    """تمييز/إلغاء تمييز رسالة — للطرفين"""
    dm = get_object_or_404(UserDM, pk=message_id)
    if dm.sender_id != request.user.id and dm.receiver_id != request.user.id:
        return _error('ليست رسالتك', code='forbidden', status=403)
    dm.is_starred = not dm.is_starred
    dm.save(update_fields=['is_starred'])
    return JsonResponse({'success': True, 'is_starred': dm.is_starred})


@login_required
@require_POST
def user_dm_pin_api(request, message_id):
    """تثبيت/إلغاء تثبيت رسالة — للطرفين"""
    dm = get_object_or_404(UserDM, pk=message_id)
    if dm.sender_id != request.user.id and dm.receiver_id != request.user.id:
        return _error('ليست رسالتك', code='forbidden', status=403)
    if dm.is_deleted:
        return _error('لا يمكن تثبيت رسالة محذوفة', code='deleted')
    dm.is_pinned = not dm.is_pinned
    dm.save(update_fields=['is_pinned'])
    return JsonResponse({'success': True, 'is_pinned': dm.is_pinned})


@login_required
@require_GET
def user_dm_pinned_api(request, user_id):
    """الرسائل المثبتة في محادثة"""
    other = get_object_or_404(User, pk=user_id)
    msgs = (UserDM.objects
            .filter(Q(sender=request.user, receiver=other)
                    | Q(sender=other, receiver=request.user),
                    is_pinned=True, is_deleted=False)
            .select_related('sender', 'receiver')
            .order_by('-created_at')[:20])
    return JsonResponse({'success': True,
                         'messages': [_dm_payload(m, request.user) for m in msgs]})


@login_required
@require_GET
def user_dm_starred_api(request):
    """الرسائل المميزة في كل محادثاتي"""
    msgs = (UserDM.objects
            .filter(Q(sender=request.user) | Q(receiver=request.user),
                    is_starred=True, is_deleted=False)
            .select_related('sender', 'receiver')
            .order_by('-created_at')[:100])
    items = []
    for m in msgs:
        other = m.receiver if m.sender_id == request.user.id else m.sender
        items.append({
            'id': m.id,
            'content': (m.content or '')[:140],
            'image_url': m.image.url if m.image else None,
            'audio_url': m.audio.url if m.audio else None,
            'is_mine': m.sender_id == request.user.id,
            'created_at': m.created_at.isoformat(),
            'partner': _user_payload(other, request.user),
            'chat_url': f'/chat/{other.id}/',
        })
    return JsonResponse({'success': True, 'messages': items,
                         'total': UserDM.objects.filter(
                             Q(sender=request.user) | Q(receiver=request.user),
                             is_starred=True, is_deleted=False).count()})


@login_required
@require_POST
def user_dm_forward_api(request, message_id):
    """توجيه رسالة لشخص آخر"""
    dm = get_object_or_404(UserDM, pk=message_id)
    if dm.sender_id != request.user.id and dm.receiver_id != request.user.id:
        return _error('ليست رسالتك', code='forbidden', status=403)
    if dm.is_deleted:
        return _error('لا يمكن توجيه رسالة محذوفة', code='deleted')
    try:
        target_id = int(request.POST.get('target_id') or 0)
    except (TypeError, ValueError):
        target_id = 0
    target = get_object_or_404(User, pk=target_id)
    if target.id == request.user.id:
        return _error('لا يمكنك التوجيه لنفسك', code='self_forward')
    if UserBlock.objects.filter(blocker=request.user, blocked=target).exists() or \
       UserBlock.objects.filter(blocker=target, blocked=request.user).exists():
        return _error('لا يمكن إرسال الرسالة', code='blocked', status=403)
    new_dm = UserDM.objects.create(
        sender=request.user, receiver=target,
        content=dm.content[:4000], image=dm.image, audio=dm.audio,
        card_type=dm.card_type, card_data=dm.card_data)
    try:
        create_notification(
            target, 'message', 'رسالة مُوجّهة',
            f'{request.user.get_full_name() or request.user.username} وجّه لك رسالة',
            link=f'/chat/{request.user.id}/',
            metadata={'dm_id': new_dm.id, 'sender_id': request.user.id},
        )
    except Exception:
        pass
    return JsonResponse({'success': True, 'message_id': new_dm.id,
                         'target': _user_payload(target, request.user)},
                        status=201)


@login_required
@require_POST
def user_dm_typing_api(request, user_id):
    """مؤشر "يكتب الآن..." — يُخزَّن مؤقتاً 5 ثوانٍ"""
    from django.core.cache import cache
    cache.set(f'dm_typing_{request.user.id}_{user_id}', True, 5)
    return JsonResponse({'success': True})


@login_required
@require_GET
def user_dm_list_api(request, user_id):
    """محادثة مع مستخدم — آخر 100 رسالة + معلومات الطرف الآخر"""
    _process_due_scheduled(request.user)
    other = get_object_or_404(User, pk=user_id)
    if UserBlock.objects.filter(blocker=request.user, blocked=other).exists() or \
       UserBlock.objects.filter(blocker=other, blocked=request.user).exists():
        return _error('لا يمكن إجراء المحادثة', code='blocked', status=403)
    # الرسائل المختفية — حذف كسول للرسائل الأقدم من المهلة
    from .models import UserChatSetting
    a_id, b_id = UserChatSetting.pair(request.user.id, other.id)
    setting = UserChatSetting.objects.filter(user_a=a_id, user_b=b_id).first()
    disappear_hours = setting.disappear_hours if setting else 0
    if disappear_hours > 0:
        cutoff = timezone.now() - timezone.timedelta(hours=disappear_hours)
        UserDM.objects.filter(
            Q(sender=request.user, receiver=other)
            | Q(sender=other, receiver=request.user),
            created_at__lt=cutoff).delete()
    query = (request.GET.get('q') or '').strip()
    qs = (UserDM.objects
          .filter(Q(sender=request.user, receiver=other)
                  | Q(sender=other, receiver=request.user))
          .select_related('sender', 'receiver', 'reply_to__sender')
          .order_by('-created_at'))
    if query:
        qs = qs.filter(content__icontains=query)
    messages = list(reversed(list(qs[:100])))
    # تعليم الواردة كمقروءة
    UserDM.objects.filter(sender=other, receiver=request.user,
                          is_read=False).update(is_read=True)
    unread = UserDM.objects.filter(sender=other, receiver=request.user,
                                   is_read=False).count()
    from django.core.cache import cache
    partner_typing = bool(cache.get(f'dm_typing_{other.id}_{request.user.id}'))
    return JsonResponse({
        'success': True,
        'partner': _user_payload(other, request.user),
        'partner_typing': partner_typing,
        'disappear_hours': disappear_hours,
        'messages': [_dm_payload(m, request.user) for m in messages],
        'unread_count': unread,
    })


@login_required
@require_POST
def user_dm_send_api(request, user_id):
    """إرسال رسالة مباشرة (نص/صورة/موقع/عقار)"""
    other = get_object_or_404(User, pk=user_id)
    if other.id == request.user.id:
        return _error('لا يمكنك مراسلة نفسك', code='self_dm')
    if UserBlock.objects.filter(blocker=request.user, blocked=other).exists() or \
       UserBlock.objects.filter(blocker=other, blocked=request.user).exists():
        return _error('لا يمكن إرسال الرسالة', code='blocked', status=403)
    content = (request.POST.get('content') or '').strip()
    image = request.FILES.get('image')
    audio = request.FILES.get('audio')
    card_type = (request.POST.get('card_type') or '').strip()[:20]
    card_raw = (request.POST.get('card_data') or '').strip()
    card_data = None
    if card_type and card_raw:
        try:
            card_data = json.loads(card_raw)
        except Exception:
            card_data = None
    if card_type == 'location' and isinstance(card_data, dict):
        try:
            lat, lng = float(card_data.get('lat')), float(card_data.get('lng'))
            card_data = {'lat': lat, 'lng': lng,
                         'label': str(card_data.get('label') or '')[:120]}
        except (TypeError, ValueError):
            card_type, card_data = '', None
    elif card_type == 'property' and isinstance(card_data, dict):
        card_data = {
            'id': int(card_data.get('id') or 0),
            'title': str(card_data.get('title') or '')[:200],
            'image': str(card_data.get('image') or '')[:500],
            'url': str(card_data.get('url') or '')[:500],
            'price': str(card_data.get('price') or '')[:80],
        }
        if not card_data['id']:
            card_type, card_data = '', None
    elif card_type == 'post' and isinstance(card_data, dict):
        try:
            pid = int(card_data.get('id') or 0)
        except (TypeError, ValueError):
            pid = 0
        src = UserPost.objects.filter(pk=pid).select_related('user').first()
        if not src:
            card_type, card_data = '', None
        else:
            img_url = ''
            if src.image:
                try:
                    img_url = src.image.url
                except Exception:
                    img_url = ''
            card_data = {
                'id': src.id,
                'title': (src.content or '')[:140] or 'منشور',
                'author': src.user.get_full_name() or src.user.username,
                'username': src.user.username,
                'image': img_url,
                'url': f'/post/{src.id}/',
                'likes': src.likes.count(),
                'comments': src.comments.count(),
            }
    elif card_type == 'story' and isinstance(card_data, dict):
        try:
            sid = int(card_data.get('id') or 0)
        except (TypeError, ValueError):
            sid = 0
        src = UserStory.objects.filter(pk=sid).select_related('user').first()
        if not src or src.expires_at <= timezone.now():
            card_type, card_data = '', None
        else:
            img_url = ''
            if src.image:
                try:
                    img_url = src.image.url
                except Exception:
                    img_url = ''
            card_data = {
                'id': src.id,
                'title': (src.content or '')[:140] or 'قصة',
                'author': src.user.get_full_name() or src.user.username,
                'username': src.user.username,
                'image': img_url,
                'url': f'/profile/{src.user.username}/',
            }
    else:
        card_type, card_data = '', None
    if not content and not image and not audio and not card_data:
        return _error('الرسالة فارغة', code='empty')
    if image and image.size > 8 * 1024 * 1024:
        return _error('الصورة كبيرة جداً', code='file_too_large')
    if audio and audio.size > 10 * 1024 * 1024:
        return _error('الرسالة الصوتية كبيرة', code='file_too_large')
    # رد على رسالة سابقة في نفس المحادثة
    reply_to = None
    reply_to_id = request.POST.get('reply_to_id')
    if reply_to_id:
        try:
            rid = int(reply_to_id)
            reply_to = UserDM.objects.filter(
                Q(pk=rid)
                & (Q(sender=request.user, receiver=other)
                   | Q(sender=other, receiver=request.user))).first()
        except (TypeError, ValueError):
            reply_to = None
    dm = UserDM.objects.create(
        sender=request.user, receiver=other,
        content=content[:4000], image=image, audio=audio,
        card_type=card_type, card_data=card_data,
        reply_to=reply_to)
    preview = content or ('🎤 رسالة صوتية' if audio else
                          '📍 موقع' if card_type == 'location'
                          else '🏠 عقار' if card_type == 'property'
                          else '📝 منشور' if card_type == 'post'
                          else '📖 قصة' if card_type == 'story'
                          else '📷 صورة')
    try:
        create_notification(
            other,
            'message',
            'رسالة جديدة',
            f'{request.user.get_full_name() or request.user.username}: {preview[:80]}',
            link=f'/chat/{request.user.id}/',
            metadata={'dm_id': dm.id, 'sender_id': request.user.id},
        )
    except Exception:
        pass
    return JsonResponse({
        'success': True,
        'message': _dm_payload(dm, request.user),
    }, status=201)


@login_required
@require_GET
def user_dm_inbox_api(request):
    """آخر المحادثات — قائمة المستخدمين الذين راسلتهم أو راسلوك"""
    _process_due_scheduled(request.user)
    latest = {}
    qs = (UserDM.objects
          .filter(Q(sender=request.user) | Q(receiver=request.user))
          .select_related('sender', 'receiver')
          .order_by('-created_at')[:300])
    for dm in qs:
        other_id = dm.receiver_id if dm.sender_id == request.user.id else dm.sender_id
        if other_id in latest:
            continue
        other = dm.receiver if dm.sender_id == request.user.id else dm.sender
        unread = UserDM.objects.filter(
            sender=other, receiver=request.user, is_read=False).count()
        last_txt = dm.content or ('🎤 رسالة صوتية' if dm.audio else
                                  '📍 موقع' if dm.card_type == 'location'
                                  else '🏠 عقار' if dm.card_type == 'property'
                                  else '📝 منشور' if dm.card_type == 'post'
                                  else '📖 قصة' if dm.card_type == 'story'
                                  else '📝 ملاحظة' if dm.card_type == 'note'
                                  else '🗑️ رسالة محذوفة' if dm.is_deleted
                                  else '📷 صورة')
        latest[other_id] = {
            'partner': _user_payload(other, request.user),
            'last_message': last_txt[:80],
            'last_at': dm.created_at.isoformat(),
            'unread_count': unread,
            'is_mine': dm.sender_id == request.user.id,
        }
    # إعدادات المحادثات (تثبيت/أرشفة/اختفاء)
    from .models import UserChatSetting
    uid = request.user.id
    settings_map = {}
    for st in UserChatSetting.objects.filter(
            Q(user_a=uid) | Q(user_b=uid)):
        other_id = st.user_b if st.user_a == uid else st.user_a
        settings_map[other_id] = st
    # المحادثات المكتومة إشعاراتياً — لا تُحسب غير المقروءة ولا تُنبّه
    muted_partner_ids = {oid for oid, st in settings_map.items()
                         if st.notify_muted}
    want_archived = request.GET.get('archived') in ('1', 'true', 'yes')
    convos = []
    for other_id, c in latest.items():
        st = settings_map.get(other_id)
        c['is_pinned'] = bool(st and st.is_pinned)
        c['is_archived'] = bool(st and st.is_archived)
        c['notify_muted'] = bool(st and st.notify_muted)
        if other_id in muted_partner_ids:
            c['unread_count'] = 0
        convos.append(c)
    convos = [c for c in convos if c['is_archived'] == want_archived]
    # المثبتة أولاً ثم الأحدث
    pinned = [c for c in convos if c['is_pinned']]
    rest = sorted([c for c in convos if not c['is_pinned']],
                  key=lambda x: x['last_at'], reverse=True)
    return JsonResponse({'success': True,
                         'conversations': (pinned + rest)[:30]})


@login_required
def user_chat_disappear_api(request, user_id):
    """ضبط رسائل تختفي — GET يقرأ، POST يضبط (hours: 0/1/24/168)"""
    other = get_object_or_404(User, pk=user_id)
    from .models import UserChatSetting
    a_id, b_id = UserChatSetting.pair(request.user.id, other.id)
    if request.method == 'GET':
        st = UserChatSetting.objects.filter(user_a=a_id, user_b=b_id).first()
        return JsonResponse({'success': True,
                             'disappear_hours': st.disappear_hours if st else 0})
    try:
        hours = int(request.POST.get('hours') or 0)
    except (TypeError, ValueError):
        hours = 0
    if hours not in (0, 1, 24, 168):
        return _error('قيمة غير صالحة', code='bad_hours')
    if hours == 0:
        UserChatSetting.objects.filter(user_a=a_id, user_b=b_id).delete()
    else:
        UserChatSetting.objects.update_or_create(
            user_a=a_id, user_b=b_id, defaults={'disappear_hours': hours})
        # حذف فوري للرسائل الأقدم من المهلة الجديدة
        cutoff = timezone.now() - timezone.timedelta(hours=hours)
        UserDM.objects.filter(
            Q(sender=request.user, receiver=other)
            | Q(sender=other, receiver=request.user),
            created_at__lt=cutoff).delete()
    return JsonResponse({'success': True, 'disappear_hours': hours})


@login_required
def user_chat_flag_api(request, user_id, flag):
    """تثبيت/أرشفة محادثة — POST {value: true/false}"""
    other = get_object_or_404(User, pk=user_id)
    from .models import UserChatSetting
    a_id, b_id = UserChatSetting.pair(request.user.id, other.id)
    st, _ = UserChatSetting.objects.get_or_create(
        user_a=a_id, user_b=b_id, defaults={'disappear_hours': 0})
    try:
        data = json.loads(request.body or '{}')
    except Exception:
        data = request.POST
    val = data.get('value', True)
    if isinstance(val, str):
        val = val.lower() in ('1', 'true', 'yes', 'on')
    if flag == 'pin':
        st.is_pinned = bool(val)
        st.save(update_fields=['is_pinned'])
        return JsonResponse({'success': True, 'is_pinned': st.is_pinned})
    if flag == 'archive':
        st.is_archived = bool(val)
        st.save(update_fields=['is_archived'])
        return JsonResponse({'success': True, 'is_archived': st.is_archived})
    return _error('علم غير معروف', code='bad_flag')


@login_required
@require_POST
def user_dm_notify_mute_api(request, user_id):
    """كتم/إلغاء كتم إشعارات محادثة — POST يبدّل الحالة"""
    other = get_object_or_404(User, pk=user_id)
    from .models import UserChatSetting
    a_id, b_id = UserChatSetting.pair(request.user.id, other.id)
    st, _ = UserChatSetting.objects.get_or_create(
        user_a=a_id, user_b=b_id, defaults={'disappear_hours': 0})
    st.notify_muted = not st.notify_muted
    st.save(update_fields=['notify_muted'])
    return JsonResponse({'success': True, 'notify_muted': st.notify_muted})


# ==================== الرسائل المجدولة ====================

def _process_due_scheduled(user):
    """إرسال الرسائل المجدولة المستحقة — يُستدعى عند فتح المحادثات"""
    from .models import UserDMScheduled
    due = (UserDMScheduled.objects
           .filter(sender=user, sent=False, scheduled_at__lte=timezone.now())
           .select_related('receiver')[:20])
    for s in due:
        try:
            if UserBlock.objects.filter(
                    blocker=user, blocked=s.receiver).exists() or \
               UserBlock.objects.filter(
                    blocker=s.receiver, blocked=user).exists():
                s.sent = True
                s.save(update_fields=['sent'])
                continue
            dm = UserDM.objects.create(
                sender=user, receiver=s.receiver,
                content=s.content[:4000])
            s.sent = True
            s.save(update_fields=['sent'])
            try:
                create_notification(
                    s.receiver, 'message', 'رسالة مجدولة',
                    f'{user.get_full_name() or user.username}: {s.content[:80]}',
                    link=f'/chat/{user.id}/',
                    metadata={'dm_id': dm.id, 'sender_id': user.id},
                )
            except Exception:
                pass
        except Exception:
            continue


@login_required
@require_POST
def user_dm_schedule_api(request, user_id):
    """جدولة رسالة لإرسالها لاحقاً"""
    other = get_object_or_404(User, pk=user_id)
    if other.id == request.user.id:
        return _error('لا يمكنك مراسلة نفسك', code='self_dm')
    if UserBlock.objects.filter(blocker=request.user, blocked=other).exists() or \
       UserBlock.objects.filter(blocker=other, blocked=request.user).exists():
        return _error('لا يمكن إرسال الرسالة', code='blocked', status=403)
    content = (request.POST.get('content') or '').strip()[:4000]
    if not content:
        return _error('الرسالة فارغة', code='empty')
    scheduled_at = _parse_scheduled_at(request.POST.get('scheduled_at'))
    if not scheduled_at:
        return _error('حدد موعداً مستقبلياً صحيحاً', code='bad_time')
    from .models import UserDMScheduled
    s = UserDMScheduled.objects.create(
        sender=request.user, receiver=other,
        content=content, scheduled_at=scheduled_at)
    return JsonResponse({
        'success': True,
        'scheduled': {'id': s.id, 'content': s.content,
                      'scheduled_at': s.scheduled_at.isoformat(),
                      'partner': _user_payload(other, request.user)},
    }, status=201)


@login_required
@require_GET
def user_dm_scheduled_api(request):
    """رسائلي المجدولة القادمة"""
    _process_due_scheduled(request.user)
    from .models import UserDMScheduled
    items = (UserDMScheduled.objects
             .filter(sender=request.user, sent=False,
                     scheduled_at__gt=timezone.now())
             .select_related('receiver')[:50])
    return JsonResponse({'success': True, 'scheduled': [{
        'id': s.id,
        'content': s.content[:140],
        'scheduled_at': s.scheduled_at.isoformat(),
        'partner': _user_payload(s.receiver, request.user),
    } for s in items]})


@login_required
@require_POST
def user_dm_scheduled_cancel_api(request, schedule_id):
    """إلغاء رسالة مجدولة — للمرسل فقط"""
    from .models import UserDMScheduled
    s = get_object_or_404(UserDMScheduled, pk=schedule_id,
                          sender=request.user, sent=False)
    s.delete()
    return JsonResponse({'success': True})


# ==================== المجموعات ====================

def _group_payload(group, request_user):
    members_count = group.members.count()
    my_role = None
    if request_user and request_user.is_authenticated:
        m = group.members.filter(user=request_user).first()
        my_role = m.role if m else None
    return {
        'id': group.id,
        'name': group.name,
        'description': group.description,
        'cover_url': group.cover.url if group.cover else None,
        'members_count': members_count,
        'posts_count': group.posts.count(),
        'my_role': my_role,
        'is_member': my_role is not None,
        'is_owner': group.owner_id == (request_user.id if request_user else None),
        'owner': _user_payload(group.owner, request_user),
        'created_at': group.created_at.isoformat(),
    }


@login_required
@require_GET
def groups_list_api(request):
    """كل المجموعات + عضوياتي — مع بحث ?q="""
    groups = (UserGroup.objects
              .select_related('owner')
              .prefetch_related('members', 'posts'))
    q = (request.GET.get('q') or '').strip()
    if q:
        groups = groups.filter(Q(name__icontains=q) | Q(description__icontains=q))
    groups = list(groups.order_by('-created_at')[:100])
    # مجموعاتي أولاً ثم الباقي
    groups.sort(key=lambda g: 0 if _group_payload(g, request.user)['is_member'] else 1)
    return JsonResponse({
        'success': True,
        'groups': [_group_payload(g, request.user) for g in groups],
    })


@login_required
@require_POST
def group_create_api(request):
    """إنشاء مجموعة"""
    name = (request.POST.get('name') or '').strip()[:100]
    description = (request.POST.get('description') or '').strip()[:1000]
    cover = request.FILES.get('cover')
    if len(name) < 3:
        return _error('اسم المجموعة قصير جداً', code='name_too_short')
    if UserGroup.objects.filter(name__iexact=name).exists():
        return _error('اسم المجموعة مستخدم', code='name_taken')
    if cover and cover.size > 5 * 1024 * 1024:
        return _error('الصورة كبيرة جداً', code='file_too_large')
    group = UserGroup.objects.create(
        owner=request.user, name=name, description=description, cover=cover)
    UserGroupMember.objects.create(group=group, user=request.user, role='owner')
    return JsonResponse({'success': True, 'group': _group_payload(group, request.user)}, status=201)


@login_required
@require_GET
def group_detail_api(request, group_id):
    """تفاصيل مجموعة + منشوراتها"""
    group = get_object_or_404(UserGroup.objects.select_related('owner'), pk=group_id)
    posts = (group.posts.select_related('user')
             .prefetch_related('likes')
             .order_by('-is_pinned', '-created_at')[:50])
    payload = _group_payload(group, request.user)
    liked_ids = set(UserGroupPostLike.objects
                    .filter(user=request.user,
                            post__in=[p.id for p in posts])
                    .values_list('post_id', flat=True))
    members = (group.members.select_related('user')
               .order_by('joined_at')[:12])
    payload['members'] = [_user_payload(m.user, request.user)
                          for m in members]
    payload['posts'] = [{
        'id': p.id,
        'content': p.content,
        'image_url': p.image.url if p.image else None,
        'created_at': p.created_at.isoformat(),
        'is_mine': p.user_id == request.user.id,
        'can_delete': (p.user_id == request.user.id
                       or group.owner_id == request.user.id
                       or request.user.is_staff),
        'likes_count': p.likes.count(),
        'liked': p.id in liked_ids,
        'is_pinned': p.is_pinned,
        'can_pin': (group.owner_id == request.user.id
                    or request.user.is_staff),
        'author': _user_payload(p.user, request.user),
    } for p in posts]
    return JsonResponse({'success': True, 'group': payload})


@login_required
@require_POST
def group_post_like_api(request, post_id):
    """إعجاب / إلغاء إعجاب بمنشور مجموعة"""
    post = get_object_or_404(UserGroupPost.objects.select_related('group'), pk=post_id)
    # فقط أعضاء المجموعة
    if not post.group.members.filter(user=request.user).exists() \
            and post.group.owner_id != request.user.id:
        return _error('يجب أن تكون عضواً', code='not_member', status=403)
    like = UserGroupPostLike.objects.filter(post=post, user=request.user).first()
    if like:
        like.delete()
        liked = False
    else:
        UserGroupPostLike.objects.create(post=post, user=request.user)
        liked = True
        if post.user_id != request.user.id:
            try:
                create_notification(
                    post.user,
                    'group',
                    f'إعجاب بمنشورك في {post.group.name}',
                    f'{request.user.get_full_name() or request.user.username} أعجب بمنشورك',
                    link=f'/groups/{post.group_id}/',
                    metadata={'group_id': post.group_id, 'post_id': post.id})
            except Exception:
                pass
    return JsonResponse({'success': True, 'liked': liked,
                         'likes_count': post.likes.count()})


@login_required
@require_POST
def group_join_api(request, group_id):
    """انضمام / مغادرة مجموعة"""
    group = get_object_or_404(UserGroup, pk=group_id)
    if group.owner_id == request.user.id:
        return _error('لا يمكنك مغادرة مجموعتك', code='is_owner')
    member = UserGroupMember.objects.filter(group=group, user=request.user).first()
    if member:
        member.delete()
        joined = False
    else:
        UserGroupMember.objects.create(group=group, user=request.user, role='member')
        joined = True
        try:
            create_notification(
                group.owner,
                'group',
                'عضو جديد في مجموعتك',
                f'{request.user.get_full_name() or request.user.username} انضم إلى "{group.name}"',
                link=f'/groups/{group.id}/',
                metadata={'group_id': group.id},
            )
        except Exception:
            pass
    return JsonResponse({
        'success': True,
        'joined': joined,
        'members_count': group.members.count(),
    })


@login_required
@require_POST
def group_post_create_api(request, group_id):
    """نشر في مجموعة — للأعضاء فقط"""
    group = get_object_or_404(UserGroup, pk=group_id)
    if not group.members.filter(user=request.user).exists():
        return _error('يجب أن تكون عضواً أولاً', code='not_member', status=403)
    content = (request.POST.get('content') or '').strip()
    image = request.FILES.get('image')
    if not content and not image:
        return _error('أضف نصاً أو صورة', code='empty')
    if image and image.size > 8 * 1024 * 1024:
        return _error('الصورة كبيرة جداً', code='file_too_large')
    post = UserGroupPost.objects.create(
        group=group, user=request.user, content=content[:5000], image=image)
    # إشعار الأعضاء الآخرين بالمنشور الجديد
    try:
        member_ids = (group.members.exclude(user=request.user)
                      .values_list('user_id', flat=True))
        from django.contrib.auth import get_user_model
        for uid in member_ids[:200]:
            try:
                create_notification(
                    get_user_model().objects.get(pk=uid),
                    'group',
                    f'منشور جديد في {group.name}',
                    f'{request.user.get_full_name() or request.user.username} نشر في مجموعة {group.name}',
                    link=f'/groups/{group.id}/',
                    metadata={'group_id': group.id, 'post_id': post.id})
            except Exception:
                pass
    except Exception:
        pass
    return JsonResponse({
        'success': True,
        'post': {
            'id': post.id,
            'content': post.content,
            'image_url': post.image.url if post.image else None,
            'created_at': post.created_at.isoformat(),
            'is_mine': True,
            'can_delete': True,
            'author': _user_payload(request.user, request.user),
        },
    }, status=201)


@login_required
@require_POST
def group_post_delete_api(request, post_id):
    """حذف منشور مجموعة — الكاتب أو مالك المجموعة"""
    post = get_object_or_404(UserGroupPost.objects.select_related('group'), pk=post_id)
    if not (post.user_id == request.user.id
            or post.group.owner_id == request.user.id
            or request.user.is_staff):
        return _error('غير مسموح', code='forbidden', status=403)
    post.delete()
    return JsonResponse({'success': True})


@login_required
@require_GET
def my_history_api(request):
    """سجل المشاهدة — آخر المنشورات التي شاهدتها"""
    views = (UserPostView.objects
             .filter(user=request.user)
             .select_related('post__user')
             .order_by('-created_at')[:30])
    items = []
    for v in views:
        p = v.post
        items.append({
            'post_id': p.id,
            'content': (p.content or '')[:140],
            'image_url': p.image.url if p.image else None,
            'post_url': f'/post/{p.id}/',
            'author': _user_payload(p.user, request.user),
            'viewed_at': v.created_at.isoformat(),
        })
    return JsonResponse({'success': True, 'items': items})


# ==================== الفيد ====================

@login_required
def user_feed_api(request):
    """منشورات من يتابعهم المستخدم + منشوراته — مع فلاتر وبحث"""
    feed_filter = (request.GET.get('filter') or 'all').strip()
    query = (request.GET.get('q') or '').strip()
    feed_sort = (request.GET.get('sort') or 'score').strip()
    # أنواع المنشورات المكتومة من إعدادات الخصوصية
    muted_types = set()
    try:
        prof = getattr(request.user, 'user_profile', None)
        muted_types = set(prof.muted_post_types or []) if prof else set()
    except Exception:
        muted_types = set()
    following_ids = list(UserFollow.objects.filter(follower=request.user)
                         .values_list('following_id', flat=True))
    author_ids = set(following_ids) | {request.user.id}
    # استبعاد المحظورين والذين حظروني والمكتومين
    hidden_ids = set(UserBlock.objects.filter(blocker=request.user)
                     .values_list('blocked_id', flat=True))
    hidden_ids |= set(UserBlock.objects.filter(blocked=request.user)
                      .values_list('blocker_id', flat=True))
    hidden_ids |= set(MutedUser.objects.filter(muter=request.user)
                      .values_list('muted_id', flat=True))
    # الحسابات الخاصة لا تظهر إلا للمتابِعين
    private_ids = set(UserProfile.objects.filter(is_private=True)
                      .exclude(user_id=request.user.id)
                      .values_list('user_id', flat=True))
    hidden_ids |= private_ids - set(following_ids)
    author_ids -= hidden_ids
    # الهاشتاقات والكلمات المكتومة — تُخفي منشوراتها من الخلاصة (ما عدا منشوراتي)
    from .models import UserMutedTag, UserMutedWord
    muted_tags = {t.lower() for t in UserMutedTag.objects
                  .filter(user=request.user).values_list('tag', flat=True)}
    muted_words = [w.lower() for w in UserMutedWord.objects
                   .filter(user=request.user).values_list('word', flat=True)]
    if muted_tags or muted_words:
        def _has_muted(p):
            if p.user_id == request.user.id:
                return False
            if any((h or '').lower() in muted_tags
                   for h in (p.hashtags or [])):
                return True
            content = (p.content or '').lower()
            return any(w and w in content for w in muted_words)
    # استبعاد أنواع المنشورات المكتومة (ما عدا منشوراتي)
    if muted_types:
        _prev_has_muted = _has_muted
        def _has_muted(p):
            if _prev_has_muted(p):
                return True
            if p.user_id == request.user.id:
                return False
            is_poll = hasattr(p, 'poll')
            has_media = bool(p.image) or p.extra_images.exists()
            if 'polls' in muted_types and is_poll:
                return True
            if 'media' in muted_types and has_media and not is_poll:
                return True
            if 'text' in muted_types and not has_media and not is_poll:
                return True
            return False
    else:
        def _has_muted(p):
            return False
    # ترتيب ذكي: أحدث 150 منشور تُرتَّب حسب درجة التفاعل + الحداثة
    # المنشورات المجدولة لا تظهر إلا بعد موعدها (ما عدا منشوراتك)
    now = timezone.now()
    candidates = list(
        UserPost.objects
        .filter(user_id__in=author_ids)
        .filter(Q(scheduled_at__isnull=True)
                | Q(scheduled_at__lte=now)
                | Q(user=request.user))
        .exclude(is_archived=True)
        .exclude(hidden_by__user=request.user)
        .select_related('user')
        .prefetch_related('likes', 'comments', 'extra_images',
                          'reposts', 'post_views', 'poll', 'poll__votes')
        .order_by('-created_at')[:300])
    # فلاتر: media=لها صور، polls=فيها استطلاع، text=نص فقط
    if feed_filter == 'media':
        candidates = [p for p in candidates
                      if p.image or p.extra_images.exists()]
    elif feed_filter == 'polls':
        candidates = [p for p in candidates if hasattr(p, 'poll')]
    elif feed_filter == 'text':
        candidates = [p for p in candidates
                      if not p.image and not p.extra_images.exists()]
    if query:
        ql = query.lower()
        candidates = [p for p in candidates
                      if ql in (p.content or '').lower()
                      or any(ql in (h or '').lower() for h in (p.hashtags or []))]
    candidates = [p for p in candidates if not _has_muted(p)]
    if feed_filter == 'tags':
        from .models import UserFollowedTag
        my_tags = {t.lower() for t in UserFollowedTag.objects
                   .filter(user=request.user).values_list('tag', flat=True)}
        if my_tags:
            candidates = [p for p in candidates
                          if any((h or '').lower() in my_tags
                                 for h in (p.hashtags or []))]
        else:
            candidates = []
    candidates = candidates[:150]
    now = timezone.now()
    if feed_sort == 'latest':
        # الأحدث فقط — بدون ترتيب التفاعل
        posts = candidates[:50]
    else:
        def _score(p):
            age_hours = max((now - p.created_at).total_seconds() / 3600.0, 0.1)
            engagement = (p.likes.count() * 3 + p.comments.count() * 2
                          + p.reposts.count() * 2 + p.post_views.count() * 0.2)
            # دفعة حداثة: المنشورات الجديدة لها أفضلية، وتذبل مع الوقت
            recency = 10.0 / (1.0 + age_hours / 24.0)
            return engagement + recency
        posts = sorted(candidates, key=_score, reverse=True)[:50]
    liked_ids = set(UserPostLike.objects
                    .filter(user=request.user, post__in=posts)
                    .values_list('post_id', flat=True))
    saved_ids = set(UserSavedPost.objects
                    .filter(user=request.user, post__in=posts)
                    .values_list('post_id', flat=True))
    fav_ids = set(UserFavorite.objects
                  .filter(user=request.user, target_type='post',
                          post__in=posts)
                  .values_list('post_id', flat=True))
    results = []
    for post in posts:
        results.append({
            'id': post.id,
            'content': post.content,
            'image_url': post.image.url if post.image else None,
            'images': _post_images(post),
            'created_at': post.created_at.isoformat(),
            'likes_count': _likes_count_for(post),
            'comments_count': post.comments.count(),
            'liked': post.id in liked_ids,
            'saved': post.id in saved_ids,
            'favorited': post.id in fav_ids,
            'reposts_count': post.reposts.count(),
            'views_count': post.post_views.count(),
            'repost': _repost_info(post),
            'repost_comment': post.repost_comment if post.repost_of_id else '',
            'is_mine': post.user_id == request.user.id,
            'is_pinned': post.is_pinned,
            'scheduled_at': post.scheduled_at.isoformat() if post.scheduled_at else None,
            'scheduled': bool(post.scheduled_at and post.scheduled_at > now),
            'hashtags': post.hashtags or [],
            'mood': post.mood,
            'is_edited': post.is_edited,
            'comments_enabled': post.comments_enabled,
            'reposts_enabled': post.reposts_enabled,
            'comments_audience': getattr(post, 'comments_audience', 'everyone'),
            'can_delete': (post.user_id == request.user.id
                           or request.user.is_staff),
            'poll': (_poll_payload(post.poll, request.user)
                     if hasattr(post, 'poll') else None),
            'user': _user_payload(post.user, request.user),
        })
    return JsonResponse({'success': True, 'posts': results})


# ==================== تصدير المحادثة ====================

@login_required
@require_GET
def user_dm_export_api(request, user_id):
    """تصدير محادثة كاملة كـ JSON"""
    other = get_object_or_404(User, pk=user_id)
    msgs = (UserDM.objects
            .filter(Q(sender=request.user, receiver=other)
                    | Q(sender=other, receiver=request.user))
            .select_related('sender', 'receiver')
            .order_by('created_at')[:2000])
    data = {
        'exported_at': timezone.now().isoformat(),
        'partner': other.username,
        'messages': [{
            'id': m.id,
            'from': m.sender.username,
            'to': m.receiver.username,
            'content': '' if m.is_deleted else (m.content or ''),
            'deleted': m.is_deleted,
            'has_image': bool(m.image),
            'has_audio': bool(getattr(m, 'audio', None)),
            'card_type': m.card_type or '',
            'is_read': m.is_read,
            'is_edited': getattr(m, 'is_edited', False),
            'created_at': m.created_at.isoformat(),
        } for m in msgs],
    }
    resp = JsonResponse(data, json_dumps_params={'ensure_ascii': False})
    resp['Content-Disposition'] = (
        f'attachment; filename="chat_{other.username}.json"')
    return resp


# ==================== البحث في المحادثات ====================

@login_required
@require_GET
def user_dm_search_api(request):
    """بحث في كل المحادثات — يرجع المحادثات التي تحوي النص"""
    q = (request.GET.get('q') or '').strip()
    if len(q) < 2:
        return _error('أدخل حرفين على الأقل', code='too_short')
    hits = (UserDM.objects
            .filter(Q(sender=request.user) | Q(receiver=request.user),
                    content__icontains=q, is_deleted=False)
            .select_related('sender', 'receiver')
            .order_by('-created_at')[:200])
    # رتّب حسب أحدث مطابقة واجمع لكل محادثة
    convs = {}
    for m in hits:
        partner = m.receiver if m.sender_id == request.user.id else m.sender
        key = partner.id
        if key in convs:
            convs[key]['match_count'] += 1
            if convs[key]['last_at'] < m.created_at.isoformat():
                convs[key]['last_at'] = m.created_at.isoformat()
                convs[key]['snippet'] = (m.content or '')[:120]
        else:
            convs[key] = {
                'partner': _user_payload(partner, request.user),
                'match_count': 1,
                'last_at': m.created_at.isoformat(),
                'snippet': (m.content or '')[:120],
            }
    ordered = sorted(convs.values(), key=lambda c: c['last_at'],
                     reverse=True)[:30]
    return JsonResponse({'success': True, 'conversations': ordered,
                         'query': q})


# ==================== إحصائياتي ====================

@login_required
@require_GET
def my_stats_api(request):
    """إحصائيات نشاطي — للمالك فقط"""
    from .models import (UserNote, UserPostView as _UPV,
                         UserProfileView, UserCommentLike)
    my_post_ids = UserPost.objects.filter(user=request.user).values_list('id', flat=True)
    my_comment_ids = UserPostComment.objects.filter(
        user=request.user).values_list('id', flat=True)
    return JsonResponse({
        'success': True,
        'stats': {
            'posts': UserPost.objects.filter(user=request.user).count(),
            'comments_made': UserPostComment.objects.filter(user=request.user).count(),
            'comments_received': UserPostComment.objects.filter(
                post__user=request.user).count(),
            'likes_received': UserPostLike.objects.filter(
                post_id__in=my_post_ids).count(),
            'likes_given': UserPostLike.objects.filter(
                user=request.user).count(),
            'comment_likes_received': UserCommentLike.objects.filter(
                comment_id__in=UserPostComment.objects.filter(
                    post__user=request.user).values_list('id', flat=True)).count(),
            'followers': UserFollow.objects.filter(following=request.user).count(),
            'following': UserFollow.objects.filter(follower=request.user).count(),
            'profile_views': UserProfileView.objects.filter(owner=request.user).count(),
            'post_views': _UPV.objects.filter(post_id__in=my_post_ids).count(),
            'favorites': UserFavorite.objects.filter(user=request.user).count(),
            'notes': UserNote.objects.filter(user=request.user).count(),
            'dms_sent': UserDM.objects.filter(sender=request.user).count(),
            'stories': UserStory.objects.filter(user=request.user).count(),
        },
    })


# ==================== قراءة جماعية + عداد غير المقروء ====================

@login_required
@require_POST
def user_dm_read_all_api(request):
    """تعليم كل الرسائل الواردة كمقروءة"""
    updated = UserDM.objects.filter(
        receiver=request.user, is_read=False, is_deleted=False
    ).update(is_read=True)
    return JsonResponse({'success': True, 'marked': updated})


@login_required
@require_GET
def user_dm_unread_count_api(request):
    """عدد الرسائل غير المقروءة الواردة — باستثناء المحادثات المكتومة"""
    from .models import UserChatSetting
    uid = request.user.id
    muted_ids = set()
    for st in UserChatSetting.objects.filter(
            Q(user_a=uid) | Q(user_b=uid), notify_muted=True):
        muted_ids.add(st.user_b if st.user_a == uid else st.user_a)
    base = UserDM.objects.filter(
        receiver=request.user, is_read=False, is_deleted=False)
    if muted_ids:
        base = base.exclude(sender_id__in=muted_ids)
    count = base.count()
    convs = base.values('sender_id').distinct().count()
    # عدم الإزعاج العام — أخفِ الشارة مؤقتاً (الرسائل تبقى غير مقروءة)
    dnd = False
    try:
        prof = request.user.user_profile
        dnd = bool(prof.dnd_until and prof.dnd_until > timezone.now())
    except Exception:
        pass
    return JsonResponse({'success': True, 'count': count,
                         'conversations': convs, 'dnd': dnd})


# ==================== من تفاعل معي مؤخراً ====================

@login_required
@require_GET
def my_activity_feed_api(request):
    """آخر التفاعلات على محتواي — إعجابات + تعليقات + متابعات (خارج الإشعارات)"""
    items = []
    # إعجابات على منشوراتي
    likes = (UserPostLike.objects
             .filter(post__user=request.user)
             .exclude(user=request.user)
             .select_related('user', 'post')
             .order_by('-created_at')[:30])
    for l in likes:
        items.append({
            'type': 'like',
            'user': _user_payload(l.user, request.user),
            'post_id': l.post_id,
            'post_preview': (l.post.content or '')[:100],
            'post_image': l.post.image.url if l.post.image else None,
            'at': l.created_at.isoformat(),
        })
    # تعليقات على منشوراتي
    comments = (UserPostComment.objects
                .filter(post__user=request.user)
                .exclude(user=request.user)
                .select_related('user', 'post')
                .order_by('-created_at')[:30])
    for c in comments:
        items.append({
            'type': 'comment',
            'user': _user_payload(c.user, request.user),
            'post_id': c.post_id,
            'post_preview': (c.post.content or '')[:100],
            'post_image': c.post.image.url if c.post.image else None,
            'comment': (c.content or '')[:140],
            'at': c.created_at.isoformat(),
        })
    # متابعون جدد
    follows = (UserFollow.objects
               .filter(following=request.user)
               .exclude(follower=request.user)
               .select_related('follower')
               .order_by('-created_at')[:30])
    for f in follows:
        items.append({
            'type': 'follow',
            'user': _user_payload(f.follower, request.user),
            'post_id': None,
            'at': f.created_at.isoformat(),
        })
    items.sort(key=lambda i: i['at'], reverse=True)
    return JsonResponse({'success': True, 'items': items[:60]})


# ==================== أفضل منشوراتي ====================

@login_required
@require_GET
def my_top_posts_api(request):
    """أكثر منشوراتي تفاعلاً — حسب الإعجابات + التعليقات"""
    posts = (UserPost.objects
             .filter(user=request.user)
             .annotate(_likes=Count('likes'), _comments=Count('comments'))
             .order_by(F('_likes') + F('_comments') * 2, '-created_at')[:5])
    liked_ids = set(UserPostLike.objects.filter(
        user=request.user, post__in=posts).values_list('post_id', flat=True))
    saved_ids = set(UserSavedPost.objects.filter(
        user=request.user, post__in=posts).values_list('post_id', flat=True))
    return JsonResponse({'success': True, 'posts': [{
        'id': p.id,
        'content': (p.content or '')[:160],
        'image_url': p.image.url if p.image else None,
        'created_at': p.created_at.isoformat(),
        'likes_count': _likes_count_for(p),
        'comments_count': p._comments,
        'reposts_count': p.reposts.count(),
        'liked': p.id in liked_ids,
        'saved': p.id in saved_ids,
        'post_url': f'/post/{p.id}/',
    } for p in posts]})


# ==================== المتصلون الآن ====================

@login_required
@require_GET
def online_users_api(request):
    """أشخاص من متابعيّ/متابَعايّ متصلون الآن (آخر ظهور < 10 دقائق)"""
    cutoff = timezone.now() - timedelta(minutes=10)
    my_ids = set(UserFollow.objects.filter(follower=request.user)
                 .values_list('following_id', flat=True))
    my_ids |= set(UserFollow.objects.filter(following=request.user)
                  .values_list('follower_id', flat=True))
    my_ids.discard(request.user.id)
    online = (UserProfile.objects
              .filter(user_id__in=my_ids, last_seen__gte=cutoff,
                      hide_online_status=False)
              .select_related('user')
              .order_by('-last_seen')[:24])
    return JsonResponse({'success': True, 'users': [
        _user_payload(p.user, request.user) for p in online]})


# ==================== وضع غير مقروء ====================

@login_required
@require_POST
def user_dm_mark_unread_api(request, user_id):
    """إعادة المحادثة لوضع غير مقروء — آخر رسالة واردة"""
    other = get_object_or_404(User, pk=user_id)
    last = (UserDM.objects
            .filter(sender=other, receiver=request.user, is_deleted=False)
            .order_by('-created_at').first())
    if last:
        last.is_read = False
        last.save(update_fields=['is_read'])
    return JsonResponse({'success': True, 'marked': bool(last)})




# ==================== الهاشتاقات المكتومة ====================

@login_required
@require_GET
def muted_tags_api(request):
    """قائمة الهاشتاقات المكتومة"""
    from .models import UserMutedTag
    tags = (UserMutedTag.objects.filter(user=request.user)
            .values_list('tag', flat=True))
    return JsonResponse({'success': True, 'tags': list(tags)})


@login_required
@require_POST
def tag_mute_api(request, tag):
    """كتم/إلغاء كتم هاشتاق — يخفي منشوراته من الخلاصة"""
    from .models import UserMutedTag
    tag = (tag or '').strip().lstrip('#')[:100]
    if not tag:
        return _error('وسم فارغ', code='empty')
    obj, created = UserMutedTag.objects.get_or_create(
        user=request.user, tag=tag)
    if not created:
        obj.delete()
        return JsonResponse({'success': True, 'muted': False, 'tag': tag})
    return JsonResponse({'success': True, 'muted': True, 'tag': tag})


@login_required
@require_GET
def tag_mute_status_api(request, tag):
    """هل الوسم مكتوم؟"""
    from .models import UserMutedTag
    tag = (tag or '').strip().lstrip('#')[:100]
    muted = UserMutedTag.objects.filter(user=request.user, tag=tag).exists()
    return JsonResponse({'success': True, 'muted': muted, 'tag': tag})


# ==================== الملخص الأسبوعي ====================

@login_required
@require_GET
def weekly_digest_api(request):
    """ملخص آخر 7 أيام — منشورات + تفاعلات + متابعون + مشاهدات"""
    since = timezone.now() - timedelta(days=7)
    posts = UserPost.objects.filter(user=request.user, created_at__gte=since)
    my_post_ids = posts.values_list('id', flat=True)
    stats = {
        'posts': posts.count(),
        'likes_received': UserPostLike.objects.filter(
            post_id__in=my_post_ids).count(),
        'comments_received': UserPostComment.objects.filter(
            post_id__in=my_post_ids).exclude(user=request.user).count(),
        'new_followers': UserFollow.objects.filter(
            following=request.user, created_at__gte=since).count(),
        'views': UserPostView.objects.filter(
            post_id__in=my_post_ids).count(),
        'profile_views': UserProfileView.objects.filter(
            owner=request.user, created_at__gte=since).count(),
        'messages_sent': UserDM.objects.filter(
            sender=request.user, created_at__gte=since,
            is_deleted=False).count(),
        'stories': UserStory.objects.filter(
            user=request.user, created_at__gte=since).count(),
    }
    top = (posts.annotate(_eng=Count('likes') + Count('comments') * 2)
           .order_by('-_eng', '-created_at').first())
    stats['top_post'] = ({
        'id': top.id,
        'preview': (top.content or '')[:120],
        'image_url': top.image.url if top.image else None,
    } if top and (top.likes.count() or top.comments.count()) else None)
    return JsonResponse({'success': True, 'stats': stats})


# ==================== أفضل أوقات النشر ====================

@login_required
@require_GET
def best_post_times_api(request):
    """أفضل ساعات اليوم لنشر منشورك — حسب تفاعل منشوراتك السابقة"""
    since = timezone.now() - timedelta(days=30)
    posts = list(UserPost.objects.filter(
        user=request.user, created_at__gte=since,
        scheduled_at__isnull=True).only('id', 'created_at'))
    if not posts:
        return JsonResponse({'success': True, 'hours': [], 'posts': 0})
    post_ids = [p.id for p in posts]
    hour_map = {p.id: p.created_at.hour for p in posts}
    scores = {}
    likes = (UserPostLike.objects.filter(post_id__in=post_ids)
             .values('post_id').annotate(n=Count('id')))
    comments = (UserPostComment.objects.filter(post_id__in=post_ids)
                .values('post_id').annotate(n=Count('id')))
    views = (UserPostView.objects.filter(post_id__in=post_ids)
             .values('post_id').annotate(n=Count('id')))
    like_map = {r['post_id']: r['n'] for r in likes}
    com_map = {r['post_id']: r['n'] for r in comments}
    view_map = {r['post_id']: r['n'] for r in views}
    for pid in post_ids:
        h = hour_map[pid]
        scores[h] = scores.get(h, 0) + like_map.get(pid, 0) * 3 \
            + com_map.get(pid, 0) * 4 + view_map.get(pid, 0) * 0.3
    ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)[:3]
    return JsonResponse({'success': True, 'posts': len(posts), 'hours': [
        {'hour': h, 'score': round(s, 1),
         'label': f'{h:02d}:00'} for h, s in ranked]})


# ==================== الكلمات المفتاحية المكتومة ====================

@login_required
@require_GET
def muted_words_api(request):
    """قائمة الكلمات المكتومة"""
    from .models import UserMutedWord
    words = (UserMutedWord.objects.filter(user=request.user)
             .values_list('word', flat=True))
    return JsonResponse({'success': True, 'words': list(words)})


@login_required
@require_POST
def word_mute_api(request, word):
    """كتم/إلغاء كتم كلمة مفتاحية"""
    from .models import UserMutedWord
    word = (word or '').strip()[:80]
    if not word:
        return _error('كلمة فارغة', code='empty')
    obj, created = UserMutedWord.objects.get_or_create(
        user=request.user, word=word.lower())
    if not created:
        obj.delete()
        return JsonResponse({'success': True, 'muted': False, 'word': word})
    return JsonResponse({'success': True, 'muted': True, 'word': word})


@login_required
@require_GET
def word_mute_status_api(request, word):
    """هل الكلمة مكتومة؟"""
    from .models import UserMutedWord
    word = (word or '').strip()[:80].lower()
    muted = UserMutedWord.objects.filter(
        user=request.user, word=word).exists()
    return JsonResponse({'success': True, 'muted': muted, 'word': word})


# ==================== نمو المتابعين ====================

@login_required
@require_GET
def follower_growth_api(request):
    """متابعون جدد لكل يوم — آخر 14 يوماً (لرسم بياني بسيط)"""
    since = (timezone.now() - timedelta(days=13)).date()
    rows = (UserFollow.objects
            .filter(following=request.user, created_at__date__gte=since)
            .values_list('created_at', flat=True))
    counts = {}
    for ts in rows:
        d = ts.date().isoformat()
        counts[d] = counts.get(d, 0) + 1
    days = []
    total = 0
    for i in range(14):
        d = since + timedelta(days=i)
        key = d.isoformat()
        n = counts.get(key, 0)
        total += n
        days.append({'date': key, 'count': n,
                     'label': d.strftime('%d/%m')})
    return JsonResponse({'success': True, 'days': days,
                         'total': total})


# ==================== أكثر معجبيك ====================

@login_required
@require_GET
def top_engagers_api(request):
    """أكثر الأشخاص تفاعلاً مع محتواي — آخر 30 يوماً"""
    since = timezone.now() - timedelta(days=30)
    my_post_ids = UserPost.objects.filter(user=request.user) \
        .values_list('id', flat=True)
    scores = {}
    likes = (UserPostLike.objects
             .filter(post_id__in=my_post_ids, created_at__gte=since)
             .exclude(user=request.user)
             .values('user_id').annotate(n=Count('id')))
    comments = (UserPostComment.objects
                .filter(post_id__in=my_post_ids, created_at__gte=since)
                .exclude(user=request.user)
                .values('user_id').annotate(n=Count('id')))
    for r in likes:
        scores[r['user_id']] = scores.get(r['user_id'], 0) + r['n'] * 3
    for r in comments:
        scores[r['user_id']] = scores.get(r['user_id'], 0) + r['n'] * 4
    if not scores:
        return JsonResponse({'success': True, 'engagers': []})
    top_ids = sorted(scores.items(), key=lambda kv: -kv[1])[:10]
    users = {u.id: u for u in User.objects.filter(
        id__in=[i for i, _ in top_ids]).select_related('user_profile')}
    engagers = [{
        'user': _user_payload(users[uid], request.user),
        'score': s,
        'likes': UserPostLike.objects.filter(
            post_id__in=my_post_ids, user_id=uid,
            created_at__gte=since).count(),
        'comments': UserPostComment.objects.filter(
            post_id__in=my_post_ids, user_id=uid,
            created_at__gte=since).count(),
    } for uid, s in top_ids if uid in users]
    return JsonResponse({'success': True, 'engagers': engagers})


# ==================== عدم الإزعاج العام ====================

@login_required
@require_GET
def dnd_status_api(request):
    """حالة عدم الإزعاج — GET يقرأ"""
    try:
        prof = request.user.user_profile
        until = prof.dnd_until
    except Exception:
        until = None
    active = bool(until and until > timezone.now())
    return JsonResponse({'success': True, 'active': active,
                         'until': until.isoformat() if until else None})


@login_required
@require_POST
def dnd_set_api(request):
    """تفعيل/إلغاء عدم الإزعاج — POST {hours: 1/4/8} أو {off: true}"""
    try:
        prof = request.user.user_profile
    except Exception:
        prof = UserProfile.objects.create(user=request.user)
    off = str(request.POST.get('off') or '').lower() in ('1', 'true', 'yes')
    if off:
        prof.dnd_until = None
        prof.save(update_fields=['dnd_until'])
        return JsonResponse({'success': True, 'active': False})
    try:
        hours = int(request.POST.get('hours') or 0)
    except (TypeError, ValueError):
        hours = 0
    if hours not in (1, 4, 8):
        return _error('مدة غير صالحة', code='bad_hours')
    prof.dnd_until = timezone.now() + timedelta(hours=hours)
    prof.save(update_fields=['dnd_until'])
    return JsonResponse({'success': True, 'active': True,
                         'until': prof.dnd_until.isoformat()})


# ==================== أنواع المنشورات المكتومة ====================

@login_required
@require_GET
def muted_post_types_api(request):
    """أنواع المنشورات المكتومة من الخلاصة"""
    try:
        types = request.user.user_profile.muted_post_types or []
    except Exception:
        types = []
    return JsonResponse({'success': True, 'types': types,
                         'choices': ['media', 'text', 'polls']})


@login_required
@require_POST
def muted_post_types_set_api(request):
    """حفظ أنواع المنشورات المكتومة — POST {types: 'media,text'} أو types[]"""
    raw = request.POST.getlist('types')
    if not raw:
        raw = (request.POST.get('types') or '').split(',')
    allowed = {'media', 'text', 'polls'}
    types = [t.strip() for t in raw if t.strip() in allowed]
    try:
        prof = request.user.user_profile
    except Exception:
        prof = UserProfile.objects.create(user=request.user)
    prof.muted_post_types = types
    prof.save(update_fields=['muted_post_types'])
    return JsonResponse({'success': True, 'types': types})


# ==================== قوالب نصوص النشر ====================

@login_required
@require_GET
def post_templates_api(request):
    """قوالب نصوص منشوراتي"""
    from .models import UserPostTemplate
    tpls = UserPostTemplate.objects.filter(user=request.user)[:50]
    return JsonResponse({'success': True, 'templates': [{
        'id': t.id, 'name': t.name, 'body': t.body,
        'created_at': t.created_at.isoformat()} for t in tpls]})


@login_required
@require_POST
def post_template_save_api(request):
    """حفظ قالب نص — name + body"""
    from .models import UserPostTemplate
    name = (request.POST.get('name') or '').strip()[:80]
    body = (request.POST.get('body') or '').strip()[:2000]
    if not name or not body:
        return _error('الاسم والنص مطلوبان', code='empty')
    tpl = UserPostTemplate.objects.create(user=request.user, name=name, body=body)
    return JsonResponse({'success': True, 'id': tpl.id}, status=201)


@login_required
@require_POST
def post_template_delete_api(request, template_id):
    """حذف قالب"""
    from .models import UserPostTemplate
    UserPostTemplate.objects.filter(pk=template_id, user=request.user).delete()
    return JsonResponse({'success': True})


# ==================== ملخص المحادثة ====================

@login_required
@require_GET
def user_dm_summary_api(request, user_id):
    """ملخص محادثة — إحصائيات + آخر الرسائل + الروابط"""
    other = get_object_or_404(User, pk=user_id)
    msgs = (UserDM.objects
            .filter(Q(sender=request.user, receiver=other)
                    | Q(sender=other, receiver=request.user),
                    is_deleted=False)
            .select_related('sender')
            .order_by('-created_at')[:500])
    total = msgs.count()
    mine = sum(1 for m in msgs if m.sender_id == request.user.id)
    media = sum(1 for m in msgs if m.image or m.audio or m.card_type)
    links = []
    for m in msgs:
        if m.content:
            for u in re.findall(r'https?://\S+', m.content):
                if u not in links:
                    links.append(u)
                if len(links) >= 10:
                    break
        if len(links) >= 10:
            break
    first = msgs.last()
    last = msgs.first()
    return JsonResponse({'success': True, 'summary': {
        'total': total,
        'mine': mine,
        'theirs': total - mine,
        'media': media,
        'links': links,
        'first_at': first.created_at.isoformat() if first else None,
        'last_at': last.created_at.isoformat() if last else None,
        'last_messages': [{
            'from_me': m.sender_id == request.user.id,
            'text': (m.content or ('🖼️ صورة' if m.image else
                    '🎤 صوتية' if m.audio else '📦 بطاقة'))[:100],
            'at': m.created_at.isoformat(),
        } for m in list(msgs)[:5]],
    }})


# ==================== إخفاء المنشورات "ليس يهمني" ====================

@login_required
@require_POST
def post_hide_api(request, post_id):
    """إخفاء منشور من الخلاصة — "ليس يهمني" (لا يمكن إخفاء منشورك)"""
    from .models import UserHiddenPost
    post = get_object_or_404(UserPost, pk=post_id)
    if post.user_id == request.user.id:
        return _error('لا يمكنك إخفاء منشورك', code='own_post', status=400)
    UserHiddenPost.objects.get_or_create(user=request.user, post=post)
    return JsonResponse({'success': True, 'hidden': True})


@login_required
@require_GET
def my_hidden_posts_api(request):
    """قائمة المنشورات المخفية — لإلغاء الإخفاء"""
    from .models import UserHiddenPost
    rows = (UserHiddenPost.objects
            .filter(user=request.user)
            .select_related('post', 'post__user')[:100])
    return JsonResponse({'success': True, 'posts': [{
        'id': h.post_id,
        'content': (h.post.content or '')[:120],
        'has_media': bool(h.post.image) or h.post.extra_images.exists(),
        'author': _user_payload(h.post.user, request.user),
        'created_at': h.post.created_at.isoformat(),
        'hidden_at': h.created_at.isoformat(),
    } for h in rows]})


@login_required
@require_POST
def hidden_post_unhide_api(request, post_id):
    """إلغاء إخفاء منشور"""
    from .models import UserHiddenPost
    UserHiddenPost.objects.filter(user=request.user, post_id=post_id).delete()
    return JsonResponse({'success': True})


# ==================== المنشورات المجدولة ====================

@login_required
@require_GET
def my_scheduled_posts_api(request):
    """منشوراتي المجدولة القادمة"""
    posts = (UserPost.objects
             .filter(user=request.user, scheduled_at__gt=timezone.now())
             .order_by('scheduled_at')[:50])
    return JsonResponse({'success': True, 'posts': [{
        'id': p.id,
        'content': (p.content or '')[:140],
        'has_media': bool(p.image) or p.extra_images.exists(),
        'scheduled_at': p.scheduled_at.isoformat(),
        'created_at': p.created_at.isoformat(),
    } for p in posts]})


@login_required
@require_POST
def post_unschedule_api(request, post_id):
    """نشر فوري لمنشور مجدول — للمالك فقط"""
    post = get_object_or_404(UserPost, pk=post_id, user=request.user)
    if not post.scheduled_at:
        return _error('المنشور غير مجدول', code='not_scheduled')
    post.scheduled_at = None
    post.save(update_fields=['scheduled_at'])
    return JsonResponse({'success': True})


# ==================== بحث شامل بالمنشورات ====================

@login_required
@require_GET
def posts_search_api(request):
    """بحث في كل المنشورات الظاهرة — يحترم الحظر والكتم والخصوصية"""
    q = (request.GET.get('q') or '').strip()[:100]
    if len(q) < 2:
        return _error('أدخل حرفين على الأقل', code='short')
    from .user_social_ext import hidden_user_ids, private_hidden_ids
    now = timezone.now()
    hidden = hidden_user_ids(request.user) | private_hidden_ids(request.user)
    qs = (UserPost.objects
          .exclude(user_id__in=hidden)
          .exclude(is_archived=True)
          .exclude(hidden_by__user=request.user)
          .filter(Q(scheduled_at__isnull=True)
                  | Q(scheduled_at__lte=now)
                  | Q(user=request.user))
          .filter(Q(content__icontains=q)
                  | Q(hashtags__contains=[q.lower()])
                  | Q(hashtags__contains=[q]))
          .select_related('user')
          .prefetch_related('likes', 'comments', 'extra_images',
                            'reposts', 'post_views', 'poll', 'poll__votes')
          .order_by('-created_at')[:40])
    posts = list(qs)
    return JsonResponse({
        'success': True, 'q': q,
        'posts': [{
            'id': p.id,
            'content': (p.content or '')[:200],
            'image_url': p.image.url if p.image else None,
            'likes_count': p.likes.count(),
            'comments_count': p.comments.count(),
            'created_at': p.created_at.isoformat(),
            'url': f'/post/{p.id}/',
            'author': _user_payload(p.user, request.user),
        } for p in posts],
    })


# ==================== من أعاد نشر منشوري ====================

@login_required
@require_GET
def post_reposts_api(request, post_id):
    """قائمة من أعادوا نشر المنشور — للمالك فقط"""
    post = get_object_or_404(UserPost, pk=post_id)
    if post.user_id != request.user.id and not request.user.is_staff:
        return _error('للمالك فقط', code='forbidden', status=403)
    reposts = (UserPost.objects
               .filter(repost_of=post, is_archived=False)
               .select_related('user')
               .order_by('-created_at')[:200])
    return JsonResponse({'success': True, 'count': reposts.count(), 'reposts': [{
        'id': r.id,
        'comment': r.repost_comment,
        'created_at': r.created_at.isoformat(),
        'user': _user_payload(r.user, request.user),
    } for r in reposts]})


# ==================== إعادة جدولة منشور مجدول ====================

@login_required
@require_POST
def post_reschedule_api(request, post_id):
    """تعديل موعد منشور مجدول — minutes من الآن أو scheduled_at ISO — للمالك فقط"""
    post = get_object_or_404(UserPost, pk=post_id, user=request.user)
    if not post.scheduled_at:
        return _error('المنشور غير مجدول', code='not_scheduled')
    raw = (request.POST.get('scheduled_at') or '').strip()
    if raw:
        new_at = _parse_scheduled_at(raw)
    else:
        try:
            minutes = int(request.POST.get('minutes') or 0)
        except (TypeError, ValueError):
            minutes = 0
        if minutes < 5 or minutes > 10080:
            return _error('المدة بين 5 دقائق وأسبوع', code='bad_minutes')
        new_at = timezone.now() + timedelta(minutes=minutes)
    if not new_at:
        return _error('موعد غير صالح', code='bad_date')
    post.scheduled_at = new_at
    post.save(update_fields=['scheduled_at'])
    return JsonResponse({'success': True, 'scheduled_at': new_at.isoformat()})


# ==================== المنشورات المؤرشفة ====================

@login_required
@require_GET
def my_archived_posts_api(request):
    """منشوراتي المؤرشفة — لاسترجاعها"""
    posts = (UserPost.objects
             .filter(user=request.user, is_archived=True)
             .order_by('-created_at')[:100])
    return JsonResponse({'success': True, 'posts': [{
        'id': p.id,
        'content': (p.content or '')[:140],
        'has_media': bool(p.image) or p.extra_images.exists(),
        'likes_count': p.likes.count(),
        'comments_count': p.comments.count(),
        'created_at': p.created_at.isoformat(),
    } for p in posts]})


# ==================== خريطة النشاط اليومي ====================

@login_required
@require_GET
def activity_heatmap_api(request):
    """نشاطي خلال آخر 30 يوماً — منشورات + إعجابات + تعليقات + متابعات"""
    from .models import UserPostComment
    today = timezone.now().date()
    start = today - timedelta(days=29)
    days = {start + timedelta(days=i): 0 for i in range(30)}

    def _bump(qs, dt_field='created_at', weight=1):
        for row in qs.values(dt_field).annotate(c=Count('id')):
            d = row[dt_field].date() if hasattr(row[dt_field], 'date') else row[dt_field]
            if d in days:
                days[d] += row['c'] * weight

    _bump(UserPost.objects.filter(user=request.user), weight=2)
    _bump(UserPostLike.objects.filter(user=request.user))
    _bump(UserPostComment.objects.filter(user=request.user), weight=2)
    try:
        from .models import UserFollow
        _bump(UserFollow.objects.filter(follower=request.user), weight=1)
    except Exception:
        pass

    max_v = max(days.values()) or 1
    return JsonResponse({'success': True, 'days': [{
        'date': d.isoformat(), 'count': c,
        'level': 0 if c == 0 else min(4, 1 + int(c * 4 / max_v)),
    } for d, c in sorted(days.items())], 'total': sum(days.values())})


# ==================== نشاطي حسب الساعة ====================

@login_required
@require_GET
def activity_hours_api(request):
    """نشاطي مجمّعاً حسب ساعة اليوم — آخر 30 يوماً"""
    from django.db.models.functions import ExtractHour
    from .models import UserPostComment
    since = timezone.now() - timedelta(days=30)
    hours = [0] * 24

    def _collect(qs, weight=1):
        for row in (qs.filter(created_at__gte=since)
                    .annotate(h=ExtractHour('created_at'))
                    .values('h').annotate(c=Count('id'))):
            h = row.get('h')
            if isinstance(h, int) and 0 <= h < 24:
                hours[h] += row['c'] * weight

    _collect(UserPost.objects.filter(user=request.user), weight=2)
    _collect(UserPostLike.objects.filter(user=request.user))
    _collect(UserPostComment.objects.filter(user=request.user), weight=2)
    try:
        _collect(UserFollow.objects.filter(follower=request.user))
    except Exception:
        pass

    max_v = max(hours) or 1
    return JsonResponse({'success': True, 'hours': [{
        'hour': h, 'count': c,
        'label': f'{h:02d}:00',
        'pct': round(c / max_v * 100),
    } for h, c in enumerate(hours)], 'total': sum(hours)})


# ==================== الهاشتاقات الأكثر استخداماً ====================

@login_required
@require_GET
def my_top_hashtags_api(request):
    """الهاشتاقات التي استخدمتها في منشوراتي — آخر 90 يوماً"""
    since = timezone.now() - timedelta(days=90)
    counts = {}
    for tags in (UserPost.objects
                 .filter(user=request.user, created_at__gte=since)
                 .values_list('hashtags', flat=True)):
        for t in (tags or []):
            t = (t or '').strip().lstrip('#')
            if t:
                counts[t] = counts.get(t, 0) + 1
    top = sorted(counts.items(), key=lambda x: -x[1])[:10]
    return JsonResponse({'success': True, 'tags': [
        {'tag': t, 'count': c} for t, c in top]})


# ==================== حذف كل المنشورات المؤرشفة ====================

@login_required
@require_POST
def archived_posts_delete_all_api(request):
    """حذف نهائي لكل منشوراتي المؤرشفة — بتأكيد مزدوج"""
    confirm = (request.POST.get('confirm') or '').strip()
    if confirm != 'DELETE_ALL':
        return _error('مطلوب تأكيد', code='need_confirm')
    deleted, _ = (UserPost.objects
                  .filter(user=request.user, is_archived=True)
                  .delete())
    return JsonResponse({'success': True, 'deleted': deleted})


# ==================== إدارة المجموعات ====================

@login_required
@require_POST
def group_update_api(request, group_id):
    """تعديل اسم/وصف مجموعة — للمالك فقط"""
    group = get_object_or_404(UserGroup, pk=group_id)
    if group.owner_id != request.user.id and not request.user.is_staff:
        return _error('للمالك فقط', code='forbidden', status=403)
    name = (request.POST.get('name') or group.name).strip()[:100]
    description = (request.POST.get('description') or '').strip()[:1000]
    if len(name) < 3:
        return _error('اسم المجموعة قصير جداً', code='name_too_short')
    dup = (UserGroup.objects.filter(name__iexact=name)
           .exclude(pk=group.pk).exists())
    if dup:
        return _error('اسم المجموعة مستخدم', code='name_taken')
    group.name = name
    group.description = description
    cover = request.FILES.get('cover')
    if cover:
        if cover.size > 5 * 1024 * 1024:
            return _error('الصورة كبيرة جداً', code='file_too_large')
        group.cover = cover
    group.save()
    return JsonResponse({'success': True, 'group': _group_payload(group, request.user)})


@login_required
@require_POST
def group_delete_api(request, group_id):
    """حذف مجموعة — للمالك فقط بتأكيد"""
    group = get_object_or_404(UserGroup, pk=group_id)
    if group.owner_id != request.user.id and not request.user.is_staff:
        return _error('للمالك فقط', code='forbidden', status=403)
    if (request.POST.get('confirm') or '').strip() != 'DELETE':
        return _error('مطلوب تأكيد', code='need_confirm')
    name = group.name
    group.delete()
    return JsonResponse({'success': True, 'deleted': name})


@login_required
@require_POST
def group_member_remove_api(request, group_id, user_id):
    """طرد عضو من المجموعة — للمالك فقط"""
    group = get_object_or_404(UserGroup, pk=group_id)
    if group.owner_id != request.user.id and not request.user.is_staff:
        return _error('للمالك فقط', code='forbidden', status=403)
    member = get_object_or_404(UserGroupMember, group=group, user_id=user_id)
    if member.role == 'owner':
        return _error('لا يمكن طرد المالك', code='is_owner')
    member.delete()
    return JsonResponse({'success': True,
                         'members_count': group.members.count()})


@login_required
@require_POST
def group_post_pin_api(request, post_id):
    """تثبيت / إلغاء تثبيت منشور مجموعة — للمالك فقط"""
    post = get_object_or_404(UserGroupPost.objects.select_related('group'), pk=post_id)
    group = post.group
    if group.owner_id != request.user.id and not request.user.is_staff:
        return _error('للمالك فقط', code='forbidden', status=403)
    post.is_pinned = not post.is_pinned
    post.save(update_fields=['is_pinned'])
    return JsonResponse({'success': True, 'is_pinned': post.is_pinned})

# ==================== دفعة 23: أعياد الميلاد والذكريات والزيارات ====================

def _next_birthday(bday, today):
    """أقرب تاريخ ميلاد قادم (معالجة 29 فبراير)"""
    from datetime import date as _date
    try:
        nxt = _date(today.year, bday.month, bday.day)
    except ValueError:
        nxt = _date(today.year, 2, 28)
    if nxt < today:
        try:
            nxt = _date(today.year + 1, bday.month, bday.day)
        except ValueError:
            nxt = _date(today.year + 1, 2, 28)
    return nxt


@login_required
@require_GET
def me_upcoming_birthdays_api(request):
    """أعياد ميلاد من تتابعهم خلال الأيام العشرة القادمة"""
    today = timezone.localdate()
    following_ids = UserFollow.objects.filter(
        follower=request.user).values_list('following_id', flat=True)
    profiles = (UserProfile.objects
                .filter(user_id__in=list(following_ids), birthday__isnull=False)
                .select_related('user'))
    out = []
    for p in profiles:
        nxt = _next_birthday(p.birthday, today)
        delta = (nxt - today).days
        if 0 <= delta <= 10:
            out.append({
                'user': _user_payload(p.user, request.user),
                'birthday': p.birthday.isoformat(),
                'days_left': delta,
                'is_today': delta == 0,
            })
    out.sort(key=lambda x: x['days_left'])
    return JsonResponse({'success': True, 'birthdays': out[:12]})


@login_required
@require_GET
def me_on_this_day_api(request):
    """ذكريات — منشوراتي من نفس اليوم في سنوات سابقة"""
    today = timezone.localdate()
    now = timezone.now()
    posts = (UserPost.objects
             .filter(user=request.user,
                     created_at__month=today.month,
                     created_at__day=today.day)
             .exclude(is_archived=True)
             .filter(Q(scheduled_at__isnull=True) | Q(scheduled_at__lte=now))
             .exclude(created_at__year=today.year)
             .order_by('-created_at')[:5])
    items = []
    for p in posts:
        items.append({
            'id': p.id,
            'content': (p.content or '')[:200],
            'image_url': p.image.url if p.image else None,
            'post_url': f'/post/{p.id}/',
            'year': p.created_at.year,
            'created_at': p.created_at.isoformat(),
            'likes_count': p.likes.count(),
        })
    return JsonResponse({'success': True, 'items': items})


@login_required
@require_GET
def me_profile_visitors_api(request):
    """آخر زوار ملفي + الإجماليات"""
    qs = (UserProfileView.objects
          .filter(owner=request.user)
          .select_related('viewer')
          .order_by('-created_at')[:60])
    seen = {}
    for v in qs:
        seen.setdefault(v.viewer_id, v)
    visitors = list(seen.values())[:15]
    today = timezone.localdate()
    total = UserProfileView.objects.filter(owner=request.user).count()
    today_count = UserProfileView.objects.filter(
        owner=request.user, created_at__date=today).count()
    return JsonResponse({
        'success': True,
        'total': total,
        'today': today_count,
        'visitors': [{
            'user': _user_payload(v.viewer, request.user),
            'visited_at': v.created_at.isoformat(),
        } for v in visitors],
    })


@login_required
@require_GET
def me_liked_posts_api(request):
    """المنشورات التي أعجبتني"""
    now = timezone.now()
    likes = (UserPostLike.objects
             .filter(user=request.user)
             .select_related('post__user')
             .order_by('-created_at')[:40])
    hidden_ids = set(UserBlock.objects.filter(blocker=request.user)
                     .values_list('blocked_id', flat=True))
    hidden_ids |= set(UserBlock.objects.filter(blocked=request.user)
                      .values_list('blocker_id', flat=True))
    hidden_ids |= set(MutedUser.objects.filter(muter=request.user)
                      .values_list('muted_id', flat=True))
    items = []
    for lk in likes:
        p = lk.post
        if p.user_id in hidden_ids or p.is_archived:
            continue
        if p.scheduled_at and p.scheduled_at > now and p.user_id != request.user.id:
            continue
        items.append({
            'post_id': p.id,
            'content': (p.content or '')[:200],
            'image_url': p.image.url if p.image else None,
            'post_url': f'/post/{p.id}/',
            'author': _user_payload(p.user, request.user),
            'liked_at': lk.created_at.isoformat(),
            'likes_count': p.likes.count(),
            'comments_count': p.comments.count(),
        })
        if len(items) >= 30:
            break
    return JsonResponse({'success': True, 'items': items})


@login_required
def me_birthday_api(request):
    """حفظ/مسح تاريخ الميلاد — GET يقرأ، POST birthday=YYYY-MM-DD أو فارغ"""
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    if request.method == 'GET':
        return JsonResponse({'success': True,
                             'birthday': profile.birthday.isoformat()
                             if profile.birthday else None})
    raw = (request.POST.get('birthday') or '').strip()
    if not raw:
        profile.birthday = None
        profile.save(update_fields=['birthday'])
        return JsonResponse({'success': True, 'birthday': None})
    try:
        from datetime import datetime as _dt
        bday = _dt.strptime(raw[:10], '%Y-%m-%d').date()
    except (ValueError, TypeError):
        return _error('تاريخ غير صالح', code='bad_date')
    if bday > timezone.localdate():
        return _error('تاريخ الميلاد لا يمكن أن يكون في المستقبل', code='future_date')
    profile.birthday = bday
    profile.save(update_fields=['birthday'])
    return JsonResponse({'success': True, 'birthday': bday.isoformat()})


@login_required
def user_dm_accent_api(request, user_id):
    """لون مخصص للمحادثة — GET يقرأ، POST يضبط color=#RRGGBB أو فارغ"""
    from .models import UserChatSetting
    other = get_object_or_404(User, pk=user_id)
    a_id, b_id = UserChatSetting.pair(request.user.id, other.id)
    if request.method == 'GET':
        st = UserChatSetting.objects.filter(user_a=a_id, user_b=b_id).first()
        return JsonResponse({'success': True,
                             'accent_color': (st.accent_color if st else '') or ''})
    color = (request.POST.get('color') or '').strip().lower()
    if color and not re.fullmatch(r'#[0-9a-f]{6}', color):
        return _error('لون غير صالح', code='bad_color')
    st, _ = UserChatSetting.objects.get_or_create(
        user_a=a_id, user_b=b_id, defaults={'disappear_hours': 0})
    st.accent_color = color
    st.save(update_fields=['accent_color'])
    return JsonResponse({'success': True, 'accent_color': color})

# ==================== دفعة 24: تذكيرات + سلسلة + DND مجدول ====================

def _dnd_active_now(profile):
    """عدم الإزعاج فعّال — يدوي (dnd_until) أو مجدول (أيام+ساعات)"""
    if not profile:
        return False
    if profile.dnd_until and profile.dnd_until > timezone.now():
        return True
    days = profile.dnd_days or []
    if not days or not profile.dnd_from or not profile.dnd_to:
        return False
    now_dt = timezone.localtime()
    if now_dt.weekday() not in days:
        return False
    t = now_dt.time()
    frm, to = profile.dnd_from, profile.dnd_to
    if frm <= to:
        return frm <= t <= to
    return t >= frm or t <= to


def _process_due_reminders(user):
    """تحويل التذكيرات المستحقة إلى إشعارات — يُستدعى عند فتح الفيد"""
    from .models import UserPostReminder
    due = (UserPostReminder.objects
           .filter(user=user, notified=False, remind_at__lte=timezone.now())
           .select_related('post')[:20])
    for r in due:
        r.notified = True
        r.save(update_fields=['notified'])
        try:
            prev = (r.post.content or '')[:80] or '(منشور بصور)'
            create_notification(
                user, 'system', 'تذكير بمنشور',
                f'حان وقت تذكيرك: {prev}',
                link=f'/post/{r.post_id}/',
                metadata={'post_id': r.post_id})
        except Exception:
            pass


@login_required
@require_POST
def post_remind_api(request, post_id):
    """تذكير بمنشور — POST minutes (حتى أسبوع) أو at=ISO"""
    from .models import UserPostReminder
    post = get_object_or_404(UserPost, pk=post_id)
    now = timezone.now()
    remind_at = None
    minutes = request.POST.get('minutes')
    at = (request.POST.get('at') or '').strip()
    if minutes:
        try:
            mins = int(minutes)
        except (TypeError, ValueError):
            return _error('قيمة غير صالحة', code='bad_minutes')
        if mins < 5 or mins > 10080:
            return _error('الموعد يجب أن يكون بين 5 دقائق وأسبوع', code='bad_minutes')
        remind_at = now + timedelta(minutes=mins)
    elif at:
        try:
            remind_at = datetime.fromisoformat(at)
            if timezone.is_naive(remind_at):
                remind_at = timezone.make_aware(remind_at)
        except (ValueError, TypeError):
            return _error('موعد غير صالح', code='bad_date')
    else:
        return _error('حدد الموعد', code='empty')
    if remind_at <= now:
        return _error('الموعد يجب أن يكون في المستقبل', code='past_date')
    UserPostReminder.objects.filter(
        user=request.user, post=post, notified=False).delete()
    r = UserPostReminder.objects.create(
        user=request.user, post=post, remind_at=remind_at)
    return JsonResponse({'success': True, 'id': r.id,
                         'remind_at': remind_at.isoformat()})


@login_required
@require_GET
def my_reminders_api(request):
    """تذكيراتي القادمة — ويعالج المستحقة منها"""
    from .models import UserPostReminder
    _process_due_reminders(request.user)
    qs = (UserPostReminder.objects
          .filter(user=request.user, notified=False, remind_at__gt=timezone.now())
          .select_related('post__user')
          .order_by('remind_at')[:20])
    items = []
    for r in qs:
        p = r.post
        items.append({
            'id': r.id,
            'remind_at': r.remind_at.isoformat(),
            'post_id': p.id,
            'content': (p.content or '')[:140],
            'image_url': p.image.url if p.image else None,
            'post_url': f'/post/{p.id}/',
            'author': _user_payload(p.user, request.user),
        })
    return JsonResponse({'success': True, 'items': items})


@login_required
@require_POST
def reminder_cancel_api(request, reminder_id):
    """إلغاء تذكير — للمالك فقط"""
    from .models import UserPostReminder
    r = get_object_or_404(UserPostReminder, pk=reminder_id, user=request.user)
    r.delete()
    return JsonResponse({'success': True})


@login_required
@require_GET
def me_streak_api(request):
    """سلسلة النشر — أيام متتالية نشرت فيها + الأفضل تاريخياً"""
    from datetime import date as _date
    today = timezone.localdate()
    days = set()
    for dt in (UserPost.objects
               .filter(user=request.user)
               .exclude(is_archived=True)
               .values_list('created_at', flat=True)[:2000]):
        days.add(dt.date())
    def _run(start):
        n = 0
        d = start
        while d in days:
            n += 1
            d -= timedelta(days=1)
        return n
    cur = _run(today) or _run(today - timedelta(days=1))
    # أفضل سلسلة — أمسح الأيام مرتبة
    best = 0
    if days:
        ds = sorted(days)
        run = 1
        for i in range(1, len(ds)):
            if (ds[i] - ds[i - 1]).days == 1:
                run += 1
                best = max(best, run)
            else:
                run = 1
        best = max(best, run)
    return JsonResponse({'success': True, 'current': cur, 'best': best})


@login_required
def me_dnd_schedule_api(request):
    """عدم الإزعاج المجدول — GET يقرأ، POST {days:[0-6], from:'HH:MM', to:'HH:MM'}"""
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    if request.method == 'GET':
        return JsonResponse({'success': True,
                             'days': profile.dnd_days or [],
                             'from': profile.dnd_from.strftime('%H:%M') if profile.dnd_from else '',
                             'to': profile.dnd_to.strftime('%H:%M') if profile.dnd_to else '',
                             'active': _dnd_active_now(profile)})
    try:
        data = json.loads(request.body or '{}') if request.body else request.POST
    except Exception:
        data = request.POST
    days = data.get('days') or []
    try:
        days = sorted({int(d) for d in days if 0 <= int(d) <= 6})
    except (TypeError, ValueError):
        return _error('أيام غير صالحة', code='bad_days')
    frm_raw = (data.get('from') or '').strip()
    to_raw = (data.get('to') or '').strip()
    frm = to = None
    for raw, setter in ((frm_raw, 'f'), (to_raw, 't')):
        if not raw:
            continue
        try:
            hh, mm = raw.split(':')[:2]
            val = timezone.datetime.strptime(f'{int(hh):02d}:{int(mm):02d}', '%H:%M').time()
        except (ValueError, TypeError):
            return _error('وقت غير صالح — الصيغة HH:MM', code='bad_time')
        if setter == 'f':
            frm = val
        else:
            to = val
    if days and (not frm or not to):
        return _error('حدد الأيام ومن/إلى', code='incomplete')
    if not days:
        frm = to = None
    profile.dnd_days = days
    profile.dnd_from = frm
    profile.dnd_to = to
    profile.save(update_fields=['dnd_days', 'dnd_from', 'dnd_to'])
    return JsonResponse({'success': True, 'days': days,
                         'from': frm_raw if frm else '',
                         'to': to_raw if to else '',
                         'active': _dnd_active_now(profile)})

# ==================== دفعة 24: تذكيرات + سلسلة + DND مجدول ====================

def _dnd_active_now(profile):
    """عدم الإزعاج فعّال — يدوي (dnd_until) أو مجدول (أيام+ساعات)"""
    if not profile:
        return False
    if profile.dnd_until and profile.dnd_until > timezone.now():
        return True
    days = profile.dnd_days or []
    if not days or not profile.dnd_from or not profile.dnd_to:
        return False
    now_dt = timezone.localtime()
    if now_dt.weekday() not in days:
        return False
    t = now_dt.time()
    frm, to = profile.dnd_from, profile.dnd_to
    if frm <= to:
        return frm <= t <= to
    return t >= frm or t <= to


def _process_due_reminders(user):
    """تحويل التذكيرات المستحقة إلى إشعارات — يُستدعى عند فتح الفيد"""
    from .models import UserPostReminder
    due = (UserPostReminder.objects
           .filter(user=user, notified=False, remind_at__lte=timezone.now())
           .select_related('post')[:20])
    for r in due:
        r.notified = True
        r.save(update_fields=['notified'])
        try:
            prev = (r.post.content or '')[:80] or '(منشور بصور)'
            create_notification(
                user, 'system', 'تذكير بمنشور',
                f'حان وقت تذكيرك: {prev}',
                link=f'/post/{r.post_id}/',
                metadata={'post_id': r.post_id})
        except Exception:
            pass


@login_required
@require_POST
def post_remind_api(request, post_id):
    """تذكير بمنشور — POST minutes (حتى أسبوع) أو at=ISO"""
    from .models import UserPostReminder
    post = get_object_or_404(UserPost, pk=post_id)
    now = timezone.now()
    remind_at = None
    minutes = request.POST.get('minutes')
    at = (request.POST.get('at') or '').strip()
    if minutes:
        try:
            mins = int(minutes)
        except (TypeError, ValueError):
            return _error('قيمة غير صالحة', code='bad_minutes')
        if mins < 5 or mins > 10080:
            return _error('الموعد يجب أن يكون بين 5 دقائق وأسبوع', code='bad_minutes')
        remind_at = now + timedelta(minutes=mins)
    elif at:
        try:
            remind_at = datetime.fromisoformat(at)
            if timezone.is_naive(remind_at):
                remind_at = timezone.make_aware(remind_at)
        except (ValueError, TypeError):
            return _error('موعد غير صالح', code='bad_date')
    else:
        return _error('حدد الموعد', code='empty')
    if remind_at <= now:
        return _error('الموعد يجب أن يكون في المستقبل', code='past_date')
    UserPostReminder.objects.filter(
        user=request.user, post=post, notified=False).delete()
    r = UserPostReminder.objects.create(
        user=request.user, post=post, remind_at=remind_at)
    return JsonResponse({'success': True, 'id': r.id,
                         'remind_at': remind_at.isoformat()})


@login_required
@require_GET
def my_reminders_api(request):
    """تذكيراتي القادمة — ويعالج المستحقة منها"""
    from .models import UserPostReminder
    _process_due_reminders(request.user)
    qs = (UserPostReminder.objects
          .filter(user=request.user, notified=False, remind_at__gt=timezone.now())
          .select_related('post__user')
          .order_by('remind_at')[:20])
    items = []
    for r in qs:
        p = r.post
        items.append({
            'id': r.id,
            'remind_at': r.remind_at.isoformat(),
            'post_id': p.id,
            'content': (p.content or '')[:140],
            'image_url': p.image.url if p.image else None,
            'post_url': f'/post/{p.id}/',
            'author': _user_payload(p.user, request.user),
        })
    return JsonResponse({'success': True, 'items': items})


@login_required
@require_POST
def reminder_cancel_api(request, reminder_id):
    """إلغاء تذكير — للمالك فقط"""
    from .models import UserPostReminder
    r = get_object_or_404(UserPostReminder, pk=reminder_id, user=request.user)
    r.delete()
    return JsonResponse({'success': True})


@login_required
@require_GET
def me_streak_api(request):
    """سلسلة النشر — أيام متتالية نشرت فيها + الأفضل تاريخياً"""
    from datetime import date as _date
    today = timezone.localdate()
    days = set()
    for dt in (UserPost.objects
               .filter(user=request.user)
               .exclude(is_archived=True)
               .values_list('created_at', flat=True)[:2000]):
        days.add(dt.date())
    def _run(start):
        n = 0
        d = start
        while d in days:
            n += 1
            d -= timedelta(days=1)
        return n
    cur = _run(today) or _run(today - timedelta(days=1))
    # أفضل سلسلة — أمسح الأيام مرتبة
    best = 0
    if days:
        ds = sorted(days)
        run = 1
        for i in range(1, len(ds)):
            if (ds[i] - ds[i - 1]).days == 1:
                run += 1
                best = max(best, run)
            else:
                run = 1
        best = max(best, run)
    return JsonResponse({'success': True, 'current': cur, 'best': best})


@login_required
def me_dnd_schedule_api(request):
    """عدم الإزعاج المجدول — GET يقرأ، POST {days:[0-6], from:'HH:MM', to:'HH:MM'}"""
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    if request.method == 'GET':
        return JsonResponse({'success': True,
                             'days': profile.dnd_days or [],
                             'from': profile.dnd_from.strftime('%H:%M') if profile.dnd_from else '',
                             'to': profile.dnd_to.strftime('%H:%M') if profile.dnd_to else '',
                             'active': _dnd_active_now(profile)})
    try:
        data = json.loads(request.body or '{}') if request.body else request.POST
    except Exception:
        data = request.POST
    days = data.get('days') or []
    try:
        days = sorted({int(d) for d in days if 0 <= int(d) <= 6})
    except (TypeError, ValueError):
        return _error('أيام غير صالحة', code='bad_days')
    frm_raw = (data.get('from') or '').strip()
    to_raw = (data.get('to') or '').strip()
    frm = to = None
    for raw, setter in ((frm_raw, 'f'), (to_raw, 't')):
        if not raw:
            continue
        try:
            hh, mm = raw.split(':')[:2]
            val = timezone.datetime.strptime(f'{int(hh):02d}:{int(mm):02d}', '%H:%M').time()
        except (ValueError, TypeError):
            return _error('وقت غير صالح — الصيغة HH:MM', code='bad_time')
        if setter == 'f':
            frm = val
        else:
            to = val
    if days and (not frm or not to):
        return _error('حدد الأيام ومن/إلى', code='incomplete')
    if not days:
        frm = to = None
    profile.dnd_days = days
    profile.dnd_from = frm
    profile.dnd_to = to
    profile.save(update_fields=['dnd_days', 'dnd_from', 'dnd_to'])
    return JsonResponse({'success': True, 'days': days,
                         'from': frm_raw if frm else '',
                         'to': to_raw if to else '',
                         'active': _dnd_active_now(profile)})

# ==================== دفعة 25: بحث التعليقات + منشورات مرتبطة ====================

@login_required
@require_GET
def post_comments_search_api(request, post_id):
    """بحث في تعليقات منشور — GET q=النص"""
    post = get_object_or_404(UserPost, pk=post_id)
    q = (request.GET.get('q') or '').strip()
    if len(q) < 2:
        return JsonResponse({'success': True, 'comments': []})
    qs = (UserPostComment.objects
          .filter(post=post, content__icontains=q)
          .select_related('user')
          .order_by('-created_at')[:50])
    from .models import UserCommentLike
    user_liked = set(UserCommentLike.objects.filter(
        comment__in=qs, user=request.user).values_list('comment_id', flat=True))
    items = []
    for c in qs:
        items.append({
            'id': c.id,
            'content': c.content,
            'created_at': c.created_at.isoformat(),
            'user': _user_payload(c.user, request.user),
            'liked': c.id in user_liked,
            'likes_count': c.likes.count(),
        })
    return JsonResponse({'success': True, 'comments': items})


@login_required
@require_GET
def post_related_api(request, post_id):
    """منشورات مرتبطة — بناءً على الهاشتاقات نفسها"""
    post = get_object_or_404(UserPost, pk=post_id)
    now = timezone.now()
    tags = post.hashtags or []
    if not tags:
        return JsonResponse({'success': True, 'posts': []})
    now = timezone.now()
    qs = (UserPost.objects
          .exclude(id=post.id)
          .filter(hashtags__overlap=tags)
          .filter(Q(scheduled_at__isnull=True) | Q(scheduled_at__lte=now))
          .exclude(is_archived=True)
          .select_related('user')
          .order_by('-created_at')[:12])
    hidden_ids = set(UserBlock.objects.filter(blocker=request.user)
                     .values_list('blocked_id', flat=True))
    hidden_ids |= set(UserBlock.objects.filter(blocked=request.user)
                      .values_list('blocker_id', flat=True))
    items = []
    for p in qs:
        if p.user_id in hidden_ids:
            continue
        items.append({
            'id': p.id,
            'content': (p.content or '')[:200],
            'image_url': p.image.url if p.image else None,
            'post_url': f'/post/{p.id}/',
            'author': _user_payload(p.user, request.user),
            'created_at': p.created_at.isoformat(),
            'likes_count': p.likes.count(),
        })
    return JsonResponse({'success': True, 'posts': items})

