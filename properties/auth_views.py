# -*- coding: utf-8 -*-
"""مصادقة منصة MUQANO — معزولة عن views.py حتى لا تضيع عند استعادته."""

from django.contrib import messages
from django.contrib.auth import authenticate, login
from django.shortcuts import redirect, render


def _account_type(user):
    try:
        from accounts.views import _account_type as _at
        return _at(user)
    except Exception:
        return ''


def dalal_login_view(request):
    """صفحة دخول دلال — GET يعرض dalal/login.html وPOST يصادق ويوجّه حسب نوع الحساب."""
    if request.user.is_authenticated:
        if request.user.is_superuser or request.user.is_staff:
            return redirect('/admin-panel/')
        return redirect('users:dashboard')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        if not username or not password:
            messages.error(request, 'جميع الحقول مطلوبة')
            return render(request, 'dalal/login.html', {'error': 'جميع الحقول مطلوبة'})
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            messages.success(request, f'مرحباً بك {user.username}!')
            if user.is_superuser or user.is_staff:
                return redirect('/admin-panel/')
            at = _account_type(user)
            if at == 'trainer':
                return redirect('coaches:dashboard')
            if at == 'gym_manager':
                return redirect('admin_panel:gym_dashboard')
            if at == 'store_owner':
                return redirect('/products/owner-dashboard/')
            return redirect('users:dashboard')
        messages.error(request, 'اسم المستخدم أو كلمة المرور غير صحيحة')
        return render(request, 'dalal/login.html',
                      {'error': 'اسم المستخدم أو كلمة المرور غير صحيحة',
                       'username': username})

    return render(request, 'dalal/login.html')
