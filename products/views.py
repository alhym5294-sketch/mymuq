from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Count
from accounts.models import User
from .models import Store, Product, Category


@login_required
def super_admin(request):
    """صفحة سوبر أدمن المتاجر"""
    if not request.user.is_superuser:
        return redirect('/login/')
    
    # البحث والتصفية
    search_query = request.GET.get('search', '')
    status_filter = request.GET.get('status', '')
    
    # إحصائيات
    total_stores = Store.objects.count()
    active_stores = Store.objects.filter(status='APPROVED').count()
    pending_stores = Store.objects.filter(status='PENDING').count()
    rejected_stores = Store.objects.filter(status='REJECTED').count()
    suspended_stores = Store.objects.filter(status='SUSPENDED').count()
    total_products = Product.objects.count()
    
    # المتاجر الأخيرة مع التصفية
    stores_query = Store.objects.all()
    if search_query:
        stores_query = stores_query.filter(name__icontains=search_query)
    if status_filter:
        stores_query = stores_query.filter(status=status_filter)
    
    recent_stores = stores_query[:10]
    
    # المتاجر المعلقة للموافقة
    pending_stores_list = Store.objects.filter(status='PENDING')[:5]
    
    # المتاجر الأكثر تقييماً
    top_rated_stores = Store.objects.filter(status='APPROVED').order_by('-rating')[:5]
    
    # عدد المنتجات لكل متجر
    stores_with_products = []
    for store in recent_stores:
        product_count = Product.objects.filter(store=store).count()
        stores_with_products.append({
            'store': store,
            'product_count': product_count
        })
    
    # أصحاب المتاجر
    store_owners_query = User.objects.filter(account_type='store_owner')
    
    # البحث والتصفية لأصحاب المتاجر
    owner_search = request.GET.get('owner_search', '')
    owner_status = request.GET.get('owner_status', '')
    owner_sort = request.GET.get('owner_sort', 'username')
    
    if owner_search:
        store_owners_query = store_owners_query.filter(
            username__icontains=owner_search
        ) | store_owners_query.filter(
            full_name__icontains=owner_search
        ) | store_owners_query.filter(
            email__icontains=owner_search
        )
    
    if owner_status == 'active':
        store_owners_query = store_owners_query.filter(is_active=True)
    elif owner_status == 'inactive':
        store_owners_query = store_owners_query.filter(is_active=False)
    
    # الترتيب
    if owner_sort == 'stores_count':
        store_owners_query = store_owners_query.annotate(store_count=Count('owned_stores')).order_by('-store_count')
    elif owner_sort == 'username':
        store_owners_query = store_owners_query.order_by('username')
    elif owner_sort == 'recent':
        store_owners_query = store_owners_query.order_by('-date_joined')
    
    store_owners = store_owners_query[:10]
    
    # حساب عدد المتاجر لكل صاحب
    for owner in store_owners:
        owner.store_count = Store.objects.filter(owner=owner).count()
        owner.active_stores = Store.objects.filter(owner=owner, status='APPROVED').count()
        owner.pending_stores = Store.objects.filter(owner=owner, status='PENDING').count()
        owner.suspended_stores = Store.objects.filter(owner=owner, status='SUSPENDED').count()
        owner.rejected_stores = Store.objects.filter(owner=owner, status='REJECTED').count()
        # جلب المتجر الرئيسي لكل صاحب
        owner.main_store = Store.objects.filter(owner=owner).first()
    
    # إحصائيات أصحاب المتاجر
    total_owners = User.objects.filter(account_type='store_owner').count()
    active_owners = User.objects.filter(account_type='store_owner', is_active=True).count()
    inactive_owners = User.objects.filter(account_type='store_owner', is_active=False).count()
    owners_with_stores = User.objects.filter(account_type='store_owner', owned_stores__isnull=False).distinct().count()
    owners_without_stores = total_owners - owners_with_stores
    
    # النشاطات الأخيرة
    recent_activities = []
    for store in Store.objects.all()[:5]:
        recent_activities.append({
            'action': 'متجر جديد',
            'description': f'تم إنشاء المتجر {store.name}',
            'time': store.created_at,
            'icon': '🏪'
        })
    
    # إحصائيات المنتجات حسب النوع
    retail_stores = Store.objects.filter(store_type='RETAIL').count()
    wholesale_stores = Store.objects.filter(store_type='WHOLESALE').count()
    both_stores = Store.objects.filter(store_type='BOTH').count()
    
    # المتاجر المميزة
    featured_stores = Store.objects.filter(is_featured=True).count()
    
    # توزيع المتاجر حسب المحافظة
    governorate_stats = {}
    for store in Store.objects.all():
        governorate_stats[store.city] = governorate_stats.get(store.city, 0) + 1
    
    # توزيع المتاجر حسب النوع للرسم البياني
    type_distribution = {
        'تجزئة': retail_stores,
        'جملة': wholesale_stores,
        'مختلطة': both_stores
    }
    
    # توزيع الحالة للرسم البياني
    status_distribution = {
        'نشط': active_stores,
        'معلق': pending_stores,
        'مرفوض': rejected_stores,
        'موقوف': suspended_stores
    }
    
    # حساب النسب المئوية
    retail_percent = (retail_stores / total_stores * 100) if total_stores > 0 else 0
    wholesale_percent = (wholesale_stores / total_stores * 100) if total_stores > 0 else 0
    both_percent = (both_stores / total_stores * 100) if total_stores > 0 else 0
    
    active_percent = (active_stores / total_stores * 100) if total_stores > 0 else 0
    pending_percent = (pending_stores / total_stores * 100) if total_stores > 0 else 0
    rejected_percent = (rejected_stores / total_stores * 100) if total_stores > 0 else 0
    suspended_percent = (suspended_stores / total_stores * 100) if total_stores > 0 else 0
    
    context = {
        'total_stores': total_stores,
        'active_stores': active_stores,
        'pending_stores': pending_stores,
        'rejected_stores': rejected_stores,
        'suspended_stores': suspended_stores,
        'total_products': total_products,
        'recent_stores': recent_stores,
        'pending_stores_list': pending_stores_list,
        'top_rated_stores': top_rated_stores,
        'stores_with_products': stores_with_products,
        'store_owners': store_owners,
        'total_owners': total_owners,
        'active_owners': active_owners,
        'inactive_owners': inactive_owners,
        'owners_with_stores': owners_with_stores,
        'owners_without_stores': owners_without_stores,
        'recent_activities': recent_activities,
        'search_query': search_query,
        'status_filter': status_filter,
        'owner_search': owner_search,
        'owner_status': owner_status,
        'owner_sort': owner_sort,
        'retail_stores': retail_stores,
        'wholesale_stores': wholesale_stores,
        'both_stores': both_stores,
        'featured_stores': featured_stores,
        'governorate_stats': governorate_stats,
        'type_distribution': type_distribution,
        'status_distribution': status_distribution,
        'retail_percent': retail_percent,
        'wholesale_percent': wholesale_percent,
        'both_percent': both_percent,
        'active_percent': active_percent,
        'pending_percent': pending_percent,
        'rejected_percent': rejected_percent,
        'suspended_percent': suspended_percent,
    }
    return render(request, 'products/super_admin.html', context)


@login_required
def export_stores(request):
    """تصدير بيانات المتاجر"""
    if not request.user.is_superuser:
        messages.error(request, 'ليس لديك صلاحية للوصول')
        return redirect('/products/super-admin/')
    
    import csv
    from django.http import HttpResponse
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="stores_export.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['اسم المتجر', 'المالك', 'النوع', 'المحافظة', 'الحالة', 'التقييم', 'عدد المنتجات', 'تاريخ الإنشاء'])
    
    for store in Store.objects.all():
        product_count = Product.objects.filter(store=store).count()
        writer.writerow([
            store.name,
            store.owner.username,
            store.get_store_type_display(),
            store.city,
            store.get_status_display(),
            store.rating,
            product_count,
            store.created_at.strftime('%Y-%m-%d %H:%M')
        ])
    
    return response


@login_required
def approve_store(request, store_id):
    """موافقة على متجر"""
    if not request.user.is_superuser:
        messages.error(request, 'ليس لديك صلاحية للوصول')
        return redirect('/products/super-admin/')
    
    try:
        store = Store.objects.get(id=store_id)
        store.status = 'APPROVED'
        store.save()
        messages.success(request, f'تمت الموافقة على المتجر "{store.name}"')
    except Store.DoesNotExist:
        messages.error(request, 'المتجر غير موجود')
    
    return redirect('/products/super-admin/')


@login_required
def reject_store(request, store_id):
    """رفض متجر"""
    if not request.user.is_superuser:
        messages.error(request, 'ليس لديك صلاحية للوصول')
        return redirect('/products/super-admin/')
    
    try:
        store = Store.objects.get(id=store_id)
        store.status = 'REJECTED'
        store.save()
        messages.success(request, f'تم رفض المتجر "{store.name}"')
    except Store.DoesNotExist:
        messages.error(request, 'المتجر غير موجود')
    
    return redirect('/products/super-admin/')


@login_required
def suspend_store(request, store_id):
    """إيقاف متجر"""
    if not request.user.is_superuser:
        messages.error(request, 'ليس لديك صلاحية للوصول')
        return redirect('/products/super-admin/')
    
    try:
        store = Store.objects.get(id=store_id)
        store.status = 'SUSPENDED'
        store.save()
        messages.success(request, f'تم إيقاف المتجر "{store.name}"')
    except Store.DoesNotExist:
        messages.error(request, 'المتجر غير موجود')
    
    return redirect('/products/super-admin/')


@login_required
def activate_store(request, store_id):
    """تفعيل متجر"""
    if not request.user.is_superuser:
        messages.error(request, 'ليس لديك صلاحية للوصول')
        return redirect('/products/super-admin/')
    
    try:
        store = Store.objects.get(id=store_id)
        store.status = 'APPROVED'
        store.save()
        messages.success(request, f'تم تفعيل المتجر "{store.name}"')
    except Store.DoesNotExist:
        messages.error(request, 'المتجر غير موجود')
    
    return redirect('/products/super-admin/')


@login_required
def edit_store_owner(request, owner_id):
    """تعديل معلومات صاحب المتجر"""
    if not request.user.is_superuser:
        messages.error(request, 'ليس لديك صلاحية للوصول')
        return redirect('/products/super-admin/')
    
    owner = get_object_or_404(User, id=owner_id, account_type='store_owner')
    
    if request.method == 'POST':
        owner.full_name = request.POST.get('full_name', owner.full_name)
        owner.email = request.POST.get('email', owner.email)
        owner.phone = request.POST.get('phone', owner.phone)
        owner.is_active = request.POST.get('is_active') == 'on'
        
        # تحديث كلمة المرور إذا تم إدخالها
        new_password = request.POST.get('new_password')
        if new_password:
            owner.set_password(new_password)
        
        owner.save()
        
        messages.success(request, 'تم تحديث معلومات صاحب المتجر بنجاح')
        return redirect('/products/super-admin/')
    
    return render(request, 'products/edit_store_owner.html', {'owner': owner})


@login_required
def delete_store_owner(request, owner_id):
    """حذف صاحب المتجر"""
    if not request.user.is_superuser:
        messages.error(request, 'ليس لديك صلاحية للوصول')
        return redirect('/products/super-admin/')
    
    owner = get_object_or_404(User, id=owner_id, account_type='store_owner')
    
    if request.method == 'POST':
        # حذف المتاجر المرتبطة أولاً
        Store.objects.filter(owner=owner).delete()
        
        # حذف صاحب المتجر
        owner.delete()
        
        messages.success(request, 'تم حذف صاحب المتجر بنجاح')
        return redirect('/products/super-admin/')
    
    return render(request, 'products/delete_store_owner.html', {'owner': owner})


@login_required
def create_store_account(request):
    """إنشاء حساب متجر جديد"""
    if not request.user.is_superuser:
        messages.error(request, 'ليس لديك صلاحية للوصول')
        return redirect('/products/super-admin/')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        email = request.POST.get('email')
        full_name = request.POST.get('full_name')
        phone = request.POST.get('phone')
        store_name = request.POST.get('store_name')
        store_type = request.POST.get('store_type', 'RETAIL')
        address = request.POST.get('address')
        city = request.POST.get('city')
        
        try:
            # التحقق من وجود اسم المستخدم
            if User.objects.filter(username=username).exists():
                messages.error(request, f'اسم المستخدم "{username}" موجود بالفعل، الرجاء اختيار اسم آخر')
                return render(request, 'products/create_store_account.html')
            
            # إنشاء المستخدم
            user = User.objects.create(
                username=username,
                email=email,
                full_name=full_name,
                phone=phone,
                account_type='store_owner',
                is_staff=True
            )
            user.set_password(password)
            user.save()
            
            # إنشاء المتجر
            store = Store.objects.create(
                name=store_name,
                owner=user,
                store_type=store_type,
                address=address,
                city=city,
                phone=phone,
                status='APPROVED'
            )
            
            messages.success(request, f'تم إنشاء حساب المتجر "{store_name}" بنجاح')
            return redirect('/products/super-admin/')
        except Exception as e:
            messages.error(request, f'حدث خطأ: {str(e)}')
    
    return render(request, 'products/create_store_account.html')


@login_required
def create_store_for_owner(request, owner_id):
    """إنشاء متجر لمستخدم موجود"""
    if not request.user.is_superuser:
        messages.error(request, 'ليس لديك صلاحية للوصول')
        return redirect('/products/super-admin/')
    
    owner = get_object_or_404(User, id=owner_id, account_type='store_owner')
    
    if request.method == 'POST':
        store_name = request.POST.get('store_name')
        store_type = request.POST.get('store_type', 'RETAIL')
        address = request.POST.get('address')
        city = request.POST.get('city')
        whatsapp = request.POST.get('whatsapp', '')
        description = request.POST.get('description', '')
        
        try:
            # إنشاء المتجر
            store = Store.objects.create(
                name=store_name,
                owner=owner,
                store_type=store_type,
                address=address,
                city=city,
                phone=owner.phone,
                whatsapp=whatsapp,
                description=description,
                status='APPROVED'
            )
            
            messages.success(request, f'تم إنشاء المتجر "{store_name}" لـ {owner.username} بنجاح')
            return redirect('/products/super-admin/')
        except Exception as e:
            messages.error(request, f'حدث خطأ: {str(e)}')
    
    return render(request, 'products/create_store_for_owner.html', {'owner': owner})


@login_required
def store_owner_dashboard(request):
    """لوحة تحكم صاحب المتجر"""
    # التحقق من أن المستخدم هو صاحب متجر
    if request.user.account_type != 'store_owner':
        messages.error(request, 'ليس لديك صلاحية للوصول إلى هذه الصفحة')
        return redirect('/login/')
    
    # التحقق من أن المستخدم يملك متجر
    try:
        store = Store.objects.get(owner=request.user)
    except Store.DoesNotExist:
        messages.error(request, 'ليس لديك متجر')
        return redirect('/products/')
    
    # إحصائيات المتجر
    total_products = Product.objects.filter(store=store).count()
    active_products = Product.objects.filter(store=store, status='ACTIVE').count()
    recent_products = Product.objects.filter(store=store)[:6]
    
    context = {
        'store': store,
        'total_products': total_products,
        'active_products': active_products,
        'recent_products': recent_products,
    }
    return render(request, 'products/store_owner_dashboard.html', context)


def products_home(request):
    """الصفحة الرئيسية للمنتجات"""
    featured_products = Product.objects.filter(
        status='ACTIVE',
        is_featured=True
    ).select_related('store', 'category')[:12]
    
    featured_stores = Store.objects.filter(
        status='APPROVED',
        is_featured=True
    )[:6]
    
    categories = Category.objects.filter(parent=None)[:10]
    
    context = {
        'featured_products': featured_products,
        'featured_stores': featured_stores,
        'categories': categories,
    }
    return render(request, 'products/home.html', context)


def products_list(request):
    """قائمة المنتجات"""
    products = Product.objects.filter(status='ACTIVE').select_related('store', 'category')
    
    # الفلترة حسب التصنيف
    category_id = request.GET.get('category')
    if category_id:
        products = products.filter(category_id=category_id)
    
    # الفلترة حسب المتجر
    store_id = request.GET.get('store')
    if store_id:
        products = products.filter(store_id=store_id)
    
    # البحث
    search = request.GET.get('search')
    if search:
        products = products.filter(name__icontains=search)
    
    # الترتيب
    sort = request.GET.get('sort', 'default')
    if sort == 'price_low':
        products = products.order_by('price')
    elif sort == 'price_high':
        products = products.order_by('-price')
    elif sort == 'newest':
        products = products.order_by('-created_at')
    elif sort == 'popular':
        products = products.order_by('-views_count')
    
    context = {
        'products': products,
        'categories': Category.objects.filter(parent=None),
    }
    return render(request, 'products/list.html', context)


def product_detail(request, product_id):
    """تفاصيل المنتج"""
    product = get_object_or_404(Product, id=product_id, status='ACTIVE')
    
    # زيادة عدد المشاهدات
    product.views_count += 1
    product.save(update_fields=['views_count'])
    
    related_products = Product.objects.filter(
        category=product.category,
        status='ACTIVE'
    ).exclude(id=product.id)[:6]
    
    context = {
        'product': product,
        'related_products': related_products,
    }
    return render(request, 'products/detail.html', context)


def stores_list(request):
    """قائمة المتاجر"""
    stores = Store.objects.filter(status='APPROVED')
    
    # الفلترة حسب المدينة
    city = request.GET.get('city')
    if city:
        stores = stores.filter(city__icontains=city)
    
    context = {
        'stores': stores,
    }
    return render(request, 'products/stores.html', context)


def store_detail(request, store_id):
    """تفاصيل المتجر"""
    store = get_object_or_404(Store, id=store_id)
    products = Product.objects.filter(store=store)[:12]
    
    context = {
        'store': store,
        'products': products,
    }
    return render(request, 'products/store_detail.html', context)


@login_required
def store_dashboard(request):
    """لوحة تحكم المتجر"""
    if request.user.account_type != 'store_owner':
        messages.error(request, 'ليس لديك صلاحية للوصول إلى هذه الصفحة')
        return redirect('/login/')
    
    if not hasattr(request.user, 'owned_stores'):
        messages.error(request, 'ليس لديك متجر')
        return redirect('/products/')
    
    store = request.user.owned_stores.first()
    if not store:
        messages.error(request, 'ليس لديك متجر')
        return redirect('/products/')
    
    return redirect('/products/owner-dashboard/')
    
    try:
        store = request.user.owned_stores.first()
        products = store.products.all()[:10]
        recent_orders = []  # TODO: Add orders model
        
        context = {
            'store': store,
            'products': products,
            'recent_orders': recent_orders,
        }
        return render(request, 'products/dashboard.html', context)
    except:
        return render(request, 'products/no_store.html')
