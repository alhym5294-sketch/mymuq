"""برنامج الإحالة — رموز دعوة شخصية، ربط المدعو بالداعي، وتتبّع العمولات.

المسارات تُسجَّل تحت /api/referrals/ وكلها تتطلب تسجيل دخول، عدا تسجيل
العمولة فالمقتصر على موظفي المنصة (staff).

الواجهة: /dashboard/referrals/ (لوحة المستخدم) و /r/<code>/ (رابط المشاركة).
"""

import logging

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.db import IntegrityError, transaction
from django.db.models import Count, Q, Sum
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET
from rest_framework import permissions, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from .models import Referral, ReferralCode, SiteSettings

logger = logging.getLogger('properties')

CLAIM_LIMIT_PER_HOUR = 10
MAX_PAGE_SIZE = 100


def _error(message, code='referral_error', http_status=status.HTTP_400_BAD_REQUEST):
    return Response({'success': False, 'error': message, 'error_code': code},
                    status=http_status)


def _normalize_code(raw):
    if raw in (None, ''):
        return ''
    return str(raw).strip().upper().replace(' ', '')


def _program_enabled():
    """مفعّل افتراضياً إن لم توجد إعدادات محفوظة؛ وإلا يُحترم مفتاح enable_referral_program."""
    settings_obj = SiteSettings.objects.first()
    if settings_obj is None:
        return True
    return bool(settings_obj.enable_referral_program)


def _claim(user, raw_code):
    """ربط المستخدم برمز إحالة. يعيد (referral|None, error|None).

    error معجم {message, code, http} بنفس العقد الذي تستخدمه واجهة API.
    """
    if not _program_enabled():
        return None, {'message': 'برنامج الإحالة غير مفعّل حالياً',
                      'code': 'program_disabled', 'http': status.HTTP_400_BAD_REQUEST}

    cache_key = f'referral_claim:{user.id}:{timezone.now():%Y%m%d%H}'
    if cache.add(cache_key, 1, 3600):
        attempts = 1
    else:
        try:
            attempts = cache.incr(cache_key)
        except ValueError:
            cache.add(cache_key, 1, 3600)
            attempts = 1
    if attempts > CLAIM_LIMIT_PER_HOUR:
        return None, {'message': 'عدد المحاولات كثير، أعد المحاولة لاحقاً',
                      'code': 'too_many_attempts', 'http': status.HTTP_429_TOO_MANY_REQUESTS}

    code_obj = ReferralCode.objects.filter(code=raw_code, is_active=True).select_related('user').first()
    if code_obj is None:
        return None, {'message': 'رمز الإحالة غير صالح',
                      'code': 'invalid_code', 'http': status.HTTP_404_NOT_FOUND}
    if code_obj.user_id == user.id:
        return None, {'message': 'لا يمكن استخدام رمزك الخاص',
                      'code': 'self_referral', 'http': status.HTTP_400_BAD_REQUEST}
    if Referral.objects.filter(referred_user=user).exists():
        return None, {'message': 'تم ربط حسابك بإحالة سابقاً',
                      'code': 'already_referred', 'http': status.HTTP_409_CONFLICT}

    try:
        with transaction.atomic():
            referral = Referral.objects.create(
                referrer=code_obj.user,
                referred_user=user,
                code_snapshot=code_obj.code,
                status=Referral.STATUS_SIGNED_UP,
            )
    except IntegrityError:
        return None, {'message': 'تم ربط حسابك بإحالة سابقاً',
                      'code': 'already_referred', 'http': status.HTTP_409_CONFLICT}

    cache.delete(cache_key)
    return referral, None


def _stats(referrer):
    agg = Referral.objects.filter(referrer=referrer).aggregate(
        total=Count('id'),
        signed_up=Count('id', filter=Q(status__in=[Referral.STATUS_SIGNED_UP,
                                                   Referral.STATUS_CONVERTED])),
        converted=Count('id', filter=Q(status=Referral.STATUS_CONVERTED)),
        commission_total=Sum('commission', filter=Q(status=Referral.STATUS_CONVERTED)),
    )
    agg['commission_total'] = '{:.2f}'.format(agg['commission_total'] or 0)
    return agg


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def referral_me_api(request):
    """رمز إحالة المستخدم الحالي مع إحصاءات مختصرة (يُنشأ الرمز عند أول طلب)."""
    code_obj = ReferralCode.get_or_create_for_user(request.user)
    return Response({
        'success': True,
        'code': code_obj.code,
        'is_active': code_obj.is_active,
        'stats': _stats(request.user),
    })


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def referral_claim_api(request):
    """يربط المستخدم الحالي بصاحب رمز الإحالة."""
    raw_code = _normalize_code(request.data.get('code'))
    if not raw_code:
        return _error('حقل code مطلوب', 'code_required')

    referral, err = _claim(request.user, raw_code)
    if err is not None:
        return _error(err['message'], err['code'], err['http'])
    return Response({
        'success': True,
        'referral': {
            'id': referral.id,
            'referrer_username': referral.referrer.username,
            'status': referral.status,
            'created_at': referral.created_at.isoformat(),
        },
    }, status=status.HTTP_201_CREATED)


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def referral_list_api(request):
    """قائمة إحالات المستخدم الحالي مع حالتهن."""
    try:
        limit = min(max(int(request.query_params.get('limit', 20)), 1), MAX_PAGE_SIZE)
    except (TypeError, ValueError):
        limit = 20

    referrals = (Referral.objects
                 .filter(referrer=request.user)
                 .select_related('referred_user')[:limit])
    results = [{
        'id': r.id,
        'referred_username': r.referred_user.username,
        'status': r.status,
        'commission': str(r.commission) if r.commission is not None else None,
        'created_at': r.created_at.isoformat(),
        'converted_at': r.converted_at.isoformat() if r.converted_at else None,
    } for r in referrals]
    return Response({
        'success': True,
        'results': results,
        'stats': _stats(request.user),
    })


@api_view(['POST'])
@permission_classes([permissions.IsAdminUser])
def referral_commission_api(request, referral_id):
    """تسجيل عمولة على إحالة وتحويلها إلى converted (للموظفين فقط)."""
    referral = Referral.objects.filter(pk=referral_id).first()
    if referral is None:
        return _error('الإحالة غير موجودة', 'not_found', status.HTTP_404_NOT_FOUND)

    from decimal import Decimal, InvalidOperation
    raw = request.data.get('commission')
    if raw in (None, ''):
        return _error('حقل commission مطلوب', 'commission_required')
    try:
        commission = Decimal(str(raw).replace(',', ''))
    except (InvalidOperation, ValueError):
        return _error('commission يجب أن يكون رقماً', 'invalid_commission')
    if commission < 0:
        return _error('العمولة لا يمكن أن تكون سالبة', 'invalid_commission')

    referral.commission = commission
    referral.status = Referral.STATUS_CONVERTED
    referral.converted_at = timezone.now()
    referral.save(update_fields=['commission', 'status', 'converted_at', 'updated_at'])
    logger.info('referral %s converted by staff user %s', referral.id, request.user.username)
    return Response({
        'success': True,
        'referral': {
            'id': referral.id,
            'referrer_username': referral.referrer.username,
            'referred_username': referral.referred_user.username,
            'status': referral.status,
            'commission': str(referral.commission),
            'converted_at': referral.converted_at.isoformat(),
        },
    })


def attach_referral_on_signup(user, raw_code):
    """يربط حساباً حديث التسجيل بصاحب الرمز (تُستهلك قيمة الجلسة في register_view).

    صامتة عند الفشل: الربط لا يجب أن يعطّل التسجيل أبداً.
    """
    raw_code = _normalize_code(raw_code)
    if not raw_code:
        return None
    referral, err = _claim(user, raw_code)
    if err is not None:
        logger.info('signup referral attach skipped for %s: %s',
                    user.username, err['code'])
        return None
    return referral


@require_GET
def referral_landing(request, code):
    """رابط المشاركة /r/<code>/ — يربط الزائر المسجّل فوراً أو يخزّن الرمز للتسجيل."""
    raw_code = _normalize_code(code)
    if request.user.is_authenticated:
        referral, err = _claim(request.user, raw_code)
        if err is not None:
            messages.warning(request, err['message'])
        else:
            messages.success(request,
                             f'تم ربط حسابك بالداعي {referral.referrer.username}')
        return redirect('referrals_dashboard')

    valid = ReferralCode.objects.filter(code=raw_code, is_active=True).exists()
    if not valid:
        messages.error(request, 'رمز الإحالة غير صالح')
        return redirect('home')
    request.session['referral_code'] = raw_code
    messages.info(request, 'سيُربط حسابك بصاحب الرمز تلقائياً بعد التسجيل')
    return redirect('register')


@login_required
@require_GET
def referrals_page(request):
    """لوحة الإحالة: رمزي، رابط المشاركة، الإحصاءات، وقائمة المدعوين."""
    code_obj = ReferralCode.get_or_create_for_user(request.user)
    referrals = (Referral.objects
                 .filter(referrer=request.user)
                 .select_related('referred_user')[:50])
    labels = dict(Referral.STATUS_CHOICES)
    referral_rows = [{
        'username': r.referred_user.username,
        'status': r.status,
        'status_label': labels.get(r.status, r.status),
        'commission': r.commission,
        'created_at': r.created_at,
    } for r in referrals]
    received = Referral.objects.filter(referred_user=request.user).first()
    return render(request, 'properties/referrals.html', {
        'code': code_obj.code,
        'share_link': request.build_absolute_uri(f'/r/{code_obj.code}/'),
        'stats': _stats(request.user),
        'referrals': referral_rows,
        'received_from': received.referrer if received else None,
        'program_enabled': _program_enabled(),
    })
