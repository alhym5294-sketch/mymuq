from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.db.models import Count
from .models import Salon, Service, Booking


@login_required
def super_admin(request):
    """صفحة سوبر أدمن الصالونات"""
    if not request.user.is_superuser:
        messages.error(request, 'ليس لديك صلاحية للوصول إلى هذه الصفحة')
        return redirect('/login/')
    
    # إحصائيات
    total_salons = Salon.objects.count()
    active_salons = Salon.objects.filter(status='APPROVED').count()
    pending_salons = Salon.objects.filter(status='PENDING').count()
    rejected_salons = Salon.objects.filter(status='REJECTED').count()
    suspended_salons = Salon.objects.filter(status='SUSPENDED').count()
    total_bookings = Booking.objects.count()
    total_services = Service.objects.count()
    
    # الصالونات الأخيرة
    recent_salons = Salon.objects.all()[:10]
    
    # الصالونات المعلقة للموافقة
    pending_salons_list = Salon.objects.filter(status='PENDING')[:5]
    
    # الصالونات الأكثر تقييماً
    top_rated_salons = Salon.objects.filter(status='APPROVED').order_by('-rating')[:5]
    
    # الحجوزات الأخيرة
    recent_bookings = Booking.objects.all()[:10]
    
    context = {
        'total_salons': total_salons,
        'active_salons': active_salons,
        'pending_salons': pending_salons,
        'rejected_salons': rejected_salons,
        'suspended_salons': suspended_salons,
        'total_bookings': total_bookings,
        'total_services': total_services,
        'recent_salons': recent_salons,
        'pending_salons_list': pending_salons_list,
        'top_rated_salons': top_rated_salons,
        'recent_bookings': recent_bookings,
    }
    return render(request, 'salons/super_admin.html', context)


@login_required
def create_salon(request):
    """إنشاء صالون جديد"""
    if not request.user.is_superuser:
        messages.error(request, 'ليس لديك صلاحية للوصول')
        return redirect('/salons/super-admin/')
    
    if request.method == 'POST':
        name = request.POST.get('name')
        owner_username = request.POST.get('owner_username')
        salon_type = request.POST.get('salon_type', 'UNISEX')
        address = request.POST.get('address')
        city = request.POST.get('city')
        phone = request.POST.get('phone')
        whatsapp = request.POST.get('whatsapp', '')
        description = request.POST.get('description', '')
        
        try:
            from accounts.models import User
            owner = User.objects.get(username=owner_username)
            
            salon = Salon.objects.create(
                name=name,
                owner=owner,
                salon_type=salon_type,
                address=address,
                city=city,
                phone=phone,
                whatsapp=whatsapp,
                description=description,
                status='APPROVED'
            )
            
            messages.success(request, f'تم إنشاء الصالون "{name}" بنجاح')
            return redirect('/salons/super-admin/')
        except User.DoesNotExist:
            messages.error(request, 'المستخدم غير موجود')
        except Exception as e:
            messages.error(request, f'حدث خطأ: {str(e)}')
    
    return render(request, 'salons/create_salon.html')


@login_required
def create_salon_account(request):
    """إنشاء حساب صالون"""
    if not request.user.is_superuser:
        messages.error(request, 'ليس لديك صلاحية للوصول')
        return redirect('/salons/super-admin/')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        email = request.POST.get('email')
        full_name = request.POST.get('full_name')
        phone = request.POST.get('phone')
        salon_name = request.POST.get('salon_name')
        
        try:
            from accounts.models import User
            
            # إنشاء المستخدم
            user = User.objects.create_user(
                username=username,
                password=password,
                email=email,
                full_name=full_name,
                phone=phone,
                account_type='salon_owner'
            )
            user.is_staff = True
            user.save()
            
            # إنشاء الصالون
            salon = Salon.objects.create(
                name=salon_name,
                owner=user,
                address='سيتم تحديث العنوان',
                city='بغداد',
                phone=phone,
                status='APPROVED'
            )
            
            messages.success(request, f'تم إنشاء حساب الصالون "{salon_name}" بنجاح')
            return redirect('/salons/super-admin/')
        except Exception as e:
            messages.error(request, f'حدث خطأ: {str(e)}')
    
    return render(request, 'salons/create_salon_account.html')


@login_required
def approve_salon(request, salon_id):
    """موافقة على صالون"""
    if not request.user.is_superuser:
        messages.error(request, 'ليس لديك صلاحية للوصول')
        return redirect('/salons/super-admin/')
    
    try:
        salon = Salon.objects.get(id=salon_id)
        salon.status = 'APPROVED'
        salon.save()
        messages.success(request, f'تمت الموافقة على الصالون "{salon.name}"')
    except Salon.DoesNotExist:
        messages.error(request, 'الصالون غير موجود')
    
    return redirect('/salons/super-admin/')


@login_required
def reject_salon(request, salon_id):
    """رفض صالون"""
    if not request.user.is_superuser:
        messages.error(request, 'ليس لديك صلاحية للوصول')
        return redirect('/salons/super-admin/')
    
    try:
        salon = Salon.objects.get(id=salon_id)
        salon.status = 'REJECTED'
        salon.save()
        messages.success(request, f'تم رفض الصالون "{salon.name}"')
    except Salon.DoesNotExist:
        messages.error(request, 'الصالون غير موجود')
    
    return redirect('/salons/super-admin/')


@login_required
def suspend_salon(request, salon_id):
    """إيقاف صالون"""
    if not request.user.is_superuser:
        messages.error(request, 'ليس لديك صلاحية للوصول')
        return redirect('/salons/super-admin/')
    
    try:
        salon = Salon.objects.get(id=salon_id)
        salon.status = 'SUSPENDED'
        salon.save()
        messages.success(request, f'تم إيقاف الصالون "{salon.name}"')
    except Salon.DoesNotExist:
        messages.error(request, 'الصالون غير موجود')
    
    return redirect('/salons/super-admin/')


@login_required
def activate_salon(request, salon_id):
    """تفعيل صالون"""
    if not request.user.is_superuser:
        messages.error(request, 'ليس لديك صلاحية للوصول')
        return redirect('/salons/super-admin/')
    
    try:
        salon = Salon.objects.get(id=salon_id)
        salon.status = 'APPROVED'
        salon.save()
        messages.success(request, f'تم تفعيل الصالون "{salon.name}"')
    except Salon.DoesNotExist:
        messages.error(request, 'الصالون غير موجود')
    
    return redirect('/salons/super-admin/')


def salon_home(request):
    """الصفحة الرئيسية لنظام الصالونات"""
    featured_salons = Salon.objects.filter(status='APPROVED', is_featured=True)[:6]
    all_salons = Salon.objects.filter(status='APPROVED')[:12]
    
    context = {
        'featured_salons': featured_salons,
        'all_salons': all_salons,
    }
    return render(request, 'salons/home.html', context)


def salon_list(request):
    """قائمة الصالونات"""
    salons = Salon.objects.filter(status='APPROVED')
    
    # البحث
    search_query = request.GET.get('search')
    if search_query:
        salons = salons.filter(
            name__icontains=search_query
        ) | salons.filter(
            city__icontains=search_query
        ) | salons.filter(
            description__icontains=search_query
        )
    
    # الفلترة حسب النوع
    salon_type = request.GET.get('type')
    if salon_type:
        salons = salons.filter(salon_type=salon_type)
    
    # الفلترة حسب المدينة
    city = request.GET.get('city')
    if city:
        salons = salons.filter(city__icontains=city)
    
    # الترتيب
    sort_by = request.GET.get('sort')
    if sort_by == 'rating':
        salons = salons.order_by('-rating', '-review_count')
    elif sort_by == 'newest':
        salons = salons.order_by('-created_at')
    elif sort_by == 'reviews':
        salons = salons.order_by('-review_count', '-rating')
    else:
        salons = salons.order_by('-is_featured', '-rating', '-created_at')
    
    context = {
        'salons': salons,
        'selected_type': salon_type,
        'selected_city': city,
    }
    return render(request, 'salons/list.html', context)


def salon_detail(request, salon_id):
    """تفاصيل الصالون"""
    salon = Salon.objects.get(id=salon_id, status='APPROVED')
    services = salon.services.filter(is_active=True)
    
    context = {
        'salon': salon,
        'services': services,
        'today': timezone.now().date().isoformat(),
    }
    return render(request, 'salons/detail.html', context)


@login_required
def booking_create(request, salon_id):
    """إنشاء حجز جديد"""
    salon = get_object_or_404(Salon, id=salon_id, status='APPROVED')
    services = salon.services.filter(is_active=True)
    
    if request.method == 'POST':
        service_id = request.POST.get('service')
        date = request.POST.get('date')
        time = request.POST.get('time')
        notes = request.POST.get('notes', '')
        is_whatsapp_booking = request.POST.get('is_whatsapp_booking') == 'on'
        
        service = get_object_or_404(Service, id=service_id, salon=salon)
        
        booking = Booking.objects.create(
            salon=salon,
            customer=request.user,
            service=service,
            date=date,
            time=time,
            notes=notes,
            is_whatsapp_booking=is_whatsapp_booking,
            status='PENDING'
        )
        
        messages.success(request, f'تم إنشاء الحجز بنجاح! سيتم التواصل معك قريباً.')
        return redirect('salons:booking_list')
    
    context = {
        'salon': salon,
        'services': services,
        'today': timezone.now().date().isoformat(),
    }
    return render(request, 'salons/booking/create.html', context)


@login_required
def booking_list(request):
    """قائمة حجوزات المستخدم"""
    bookings = Booking.objects.filter(customer=request.user)
    
    # تصفية حسب الحالة
    status_filter = request.GET.get('status')
    if status_filter and status_filter != 'all':
        bookings = bookings.filter(status=status_filter)
    
    bookings = bookings.order_by('-date', '-time')
    
    context = {
        'bookings': bookings,
    }
    return render(request, 'salons/booking/list.html', context)


@login_required
def booking_confirm(request, booking_id):
    """تأكيد الحجز"""
    booking = get_object_or_404(Booking, id=booking_id, customer=request.user)
    if booking.status == 'PENDING':
        booking.status = 'CONFIRMED'
        booking.save()
        messages.success(request, 'تم تأكيد الحجز بنجاح!')
    return redirect('salons:booking_list')


@login_required
def booking_cancel(request, booking_id):
    """إلغاء الحجز"""
    booking = get_object_or_404(Booking, id=booking_id, customer=request.user)
    if booking.status in ['PENDING', 'CONFIRMED']:
        booking.status = 'CANCELLED'
        booking.save()
        messages.success(request, 'تم إلغاء الحجز بنجاح!')
    return redirect('salons:booking_list')


@login_required
def booking_reschedule(request, booking_id):
    """إعادة جدولة الحجز"""
    booking = get_object_or_404(Booking, id=booking_id, customer=request.user)
    
    if booking.status not in ['PENDING', 'CONFIRMED']:
        messages.error(request, 'لا يمكن إعادة جدولة هذا الحجز')
        return redirect('salons:booking_list')
    
    if request.method == 'POST':
        new_date = request.POST.get('date')
        new_time = request.POST.get('time')
        
        if new_date and new_time:
            booking.date = new_date
            booking.time = new_time
            booking.save()
            messages.success(request, 'تم إعادة جدولة الحجز بنجاح!')
            return redirect('salons:booking_list')
    
    context = {
        'booking': booking,
        'today': timezone.now().date().isoformat(),
    }
    return render(request, 'salons/booking/reschedule.html', context)


@login_required
def booking_statistics(request):
    """إحصائيات الحجوزات"""
    bookings = Booking.objects.filter(customer=request.user)
    
    stats = {
        'total': bookings.count(),
        'pending': bookings.filter(status='PENDING').count(),
        'confirmed': bookings.filter(status='CONFIRMED').count(),
        'completed': bookings.filter(status='COMPLETED').count(),
        'cancelled': bookings.filter(status='CANCELLED').count(),
        'total_spent': sum([b.service.price for b in bookings if b.status == 'COMPLETED']),
    }
    
    context = {
        'stats': stats,
    }
    return render(request, 'salons/booking/statistics.html', context)
