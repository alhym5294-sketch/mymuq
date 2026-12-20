"""
Views لنظام نقاط الولاء
"""
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.contrib import messages
from .models import LoyaltyPoints, PointsTransaction


@login_required
def loyalty_dashboard(request):
    """لوحة نقاط الولاء"""
    try:
        loyalty = LoyaltyPoints.objects.get(user=request.user)
    except LoyaltyPoints.DoesNotExist:
        # إنشاء سجل نقاط ولاء إذا لم يكن موجوداً
        loyalty = LoyaltyPoints.objects.create(user=request.user)

    transactions = PointsTransaction.objects.filter(
        user=request.user
    ).order_by('-created_at')[:20]

    context = {
        'loyalty': loyalty,
        'transactions': transactions,
        'tier_progress': {
            'bronze': loyalty.total_earned,
            'silver': max(0, loyalty.total_earned - 2000),
            'gold': max(0, loyalty.total_earned - 5000),
            'platinum': max(0, loyalty.total_earned - 10000),
        }
    }
    return render(request, 'users/loyalty_dashboard.html', context)


@login_required
def redeem_points(request):
    """استخدام نقاط الولاء"""
    if request.method == 'POST':
        points = int(request.POST.get('points', 0))
        reason = request.POST.get('reason', 'استخدام نقاط')

        try:
            loyalty = LoyaltyPoints.objects.get(user=request.user)
            if loyalty.redeem_points(points, reason):
                messages.success(request, f'تم استخدام {points} نقطة بنجاح')
            else:
                messages.error(request, 'رصيد النقاط غير كافٍ')
        except LoyaltyPoints.DoesNotExist:
            messages.error(request, 'لا يوجد رصيد نقاط')

    return redirect('loyalty_dashboard')


@login_required
def loyalty_rewards(request):
    """قائمة المكافآت المتاحة"""
    try:
        loyalty = LoyaltyPoints.objects.get(user=request.user)
    except LoyaltyPoints.DoesNotExist:
        loyalty = LoyaltyPoints.objects.create(user=request.user)

    rewards = [
        {
            'name': 'خصم 10% على اشتراك شهري',
            'points': 500,
            'description': 'احصل على خصم 10% على اشتراكك الشهري القادم'
        },
        {
            'name': 'تدريب مجاني مع مدرب',
            'points': 1000,
            'description': 'جلسة تدريبية مجانية مع أي مدرب'
        },
        {
            'name': 'اشتراك مجاني لمدة أسبوع',
            'points': 2000,
            'description': 'اشتراك مجالي لمدة أسبوع كامل'
        },
        {
            'name': 'تدريب شخصي لمدة شهر',
            'points': 5000,
            'description': 'تدريب شخصي مع مدرب خاص لمدة شهر'
        },
        {
            'name': 'اشتراك سنوي مجاني',
            'points': 10000,
            'description': 'اشتراك سنوي كامل مجاناً'
        },
    ]

    context = {
        'loyalty': loyalty,
        'rewards': rewards
    }
    return render(request, 'users/loyalty_rewards.html', context)


@login_required
@require_POST
def claim_reward(request):
    """استبدال المكافأة"""
    reward_points = int(request.POST.get('points', 0))
    reward_name = request.POST.get('name', '')

    try:
        loyalty = LoyaltyPoints.objects.get(user=request.user)
        if loyalty.redeem_points(reward_points, f'استبدال: {reward_name}'):
            return JsonResponse({'success': True, 'message': f'تم استبدال {reward_name} بنجاح'})
        else:
            return JsonResponse({'success': False, 'error': 'رصيد النقاط غير كافٍ'})
    except LoyaltyPoints.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'لا يوجد رصيد نقاط'})


def add_loyalty_points(user, points, reason):
    """
    إضافة نقاط ولاء للمستخدم
    """
    try:
        loyalty = LoyaltyPoints.objects.get(user=user)
    except LoyaltyPoints.DoesNotExist:
        loyalty = LoyaltyPoints.objects.create(user=user)

    loyalty.add_points(points, reason)
    return loyalty
