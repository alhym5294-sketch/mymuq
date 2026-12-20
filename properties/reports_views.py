# -*- coding: utf-8 -*-
"""تقارير وتصدير بيانات لوحة التحكم — معزولة عن views.py."""

import csv
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import redirect
from django.utils import timezone


def _staff_required(view_func):
    def wrapper(request, *args, **kwargs):
        if not (request.user.is_authenticated
                and (request.user.is_staff or request.user.is_superuser)):
            messages.error(request, 'ليس لديك صلاحية الوصول')
            return redirect('home')
        return view_func(request, *args, **kwargs)
    wrapper.__name__ = view_func.__name__
    return wrapper


def _csv_response(filename, header, rows):
    response = HttpResponse(content_type='text/csv; charset=utf-8-sig')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    response.write('\ufeff')
    writer = csv.writer(response)
    writer.writerow(header)
    writer.writerows(rows)
    return response


@_staff_required
def admin_export_users_csv(request):
    from django.contrib.auth import get_user_model
    User = get_user_model()
    rows = User.objects.order_by('-date_joined').values_list(
        'id', 'username', 'email', 'first_name', 'last_name',
        'is_active', 'is_staff', 'date_joined')
    return _csv_response(
        f"users_{timezone.now():%Y%m%d}.csv",
        ['ID', 'اسم المستخدم', 'البريد', 'الاسم', 'اللقب',
         'نشط', 'موظف', 'تاريخ الانضمام'],
        rows)


@_staff_required
def admin_export_properties_csv(request):
    from properties.models import Property
    rows = (Property.objects
            .select_related('owner', 'category')
            .order_by('-created_at')
            .values_list('id', 'title', 'type', 'status',
                         'price', 'city', 'governorate', 'created_at'))
    return _csv_response(
        f"properties_{timezone.now():%Y%m%d}.csv",
        ['ID', 'العنوان', 'النوع', 'الحالة', 'السعر',
         'المدينة', 'المحافظة', 'تاريخ الإنشاء'],
        rows)


@_staff_required
def admin_export_jobs_csv(request):
    from properties.models import Job
    rows = (Job.objects
            .order_by('-created_at')
            .values_list('id', 'title', 'company_name', 'job_type',
                         'status', 'city', 'governorate', 'salary_min',
                         'salary_max', 'is_urgent', 'created_at'))
    return _csv_response(
        f"jobs_{timezone.now():%Y%m%d}.csv",
        ['ID', 'المسمى', 'الشركة', 'نوع الدوام', 'الحالة',
         'المدينة', 'المحافظة', 'الحد الأدنى للراتب', 'الحد الأعلى',
         'مستعجل', 'تاريخ النشر'],
        rows)


@_staff_required
def admin_export_stores_csv(request):
    from products.models import Store, Product
    store_rows = (Store.objects
                  .order_by('-created_at')
                  .values_list('id', 'name', 'store_type', 'status',
                               'city', 'phone', 'rating',
                               'review_count', 'created_at'))
    response = _csv_response(
        f"stores_{timezone.now():%Y%m%d}.csv",
        ['ID', 'اسم المتجر', 'النوع', 'الحالة', 'المدينة',
         'الهاتف', 'التقييم', 'عدد التقييمات', 'تاريخ الإنشاء'],
        store_rows)
    return response


@_staff_required
def admin_export_orders_csv(request):
    from products.models import Order
    rows = (Order.objects
            .select_related('store', 'user')
            .order_by('-created_at')
            .values_list('id', 'store__name', 'user__username',
                         'status', 'total_amount', 'created_at'))
    return _csv_response(
        f"orders_{timezone.now():%Y%m%d}.csv",
        ['ID', 'المتجر', 'العميل', 'الحالة', 'الإجمالي', 'تاريخ الطلب'],
        rows)
