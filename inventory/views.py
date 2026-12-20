from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.utils import timezone
from django.db.models import Count, DecimalField, F, Q, Sum
from decimal import Decimal
from .models import InventoryItem, Device, StockAlert, PurchaseRequest, InventoryTransaction
from accounts.models import User
from dalal_project.inputs import clean_choice, clean_date, clean_int, clean_money, first_error


def staff_required(view_func):
    """أنظمة داخلية للإدارة فقط: سوبر أدمن أو موظف (is_staff)"""
    decorated = user_passes_test(lambda u: u.is_superuser or u.is_staff)(view_func)
    return login_required(decorated)


def _paginate(queryset, request, per_page=25):
    return Paginator(queryset, per_page).get_page(request.GET.get('page'))


@staff_required
def inventory_dashboard(request):
    """لوحة نظام المخزون والمواد"""
    from datetime import date
    totals = InventoryItem.objects.aggregate(
        total_items=Count('id'),
        low_stock=Count('id', filter=Q(status='low_stock')),
        out_of_stock=Count('id', filter=Q(status='out_of_stock')),
        inventory_value=Sum(
            F('quantity') * F('unit_price'),
            output_field=DecimalField(max_digits=14, decimal_places=2),
        ),
    )
    today = date.today()
    context = {
        'total_items': totals['total_items'],
        'total_devices': Device.objects.count(),
        'low_stock_items': totals['low_stock'],
        'out_of_stock_items': totals['out_of_stock'],
        'pending_requests': PurchaseRequest.objects.filter(status='pending').count(),
        'active_alerts': StockAlert.objects.filter(status__in=['pending', 'acknowledged']).count(),
        'inventory_value': totals['inventory_value'] or Decimal('0'),
        'maintenance_due_devices': Device.objects.exclude(status='retired').filter(
            next_maintenance__isnull=False, next_maintenance__lte=today).count(),
        'recent_transactions': InventoryTransaction.objects.select_related('item', 'performed_by').all()[:5],
    }
    return render(request, 'inventory/dashboard.html', context)


@staff_required
def inventory_items_list(request):
    """قائمة عناصر المخزون مع فلاتر"""
    qs = InventoryItem.objects.all()
    q = request.GET.get('q', '').strip()
    category = request.GET.get('category', '')
    status = request.GET.get('status', '')
    if q:
        qs = qs.filter(name__icontains=q) | qs.filter(code__icontains=q)
    if category:
        qs = qs.filter(category=category)
    if status:
        qs = qs.filter(status=status)
    items = _paginate(qs, request)
    return render(request, 'inventory/inventory_items_list.html', {
        'items': items, 'q': q, 'category': category, 'status': status,
        'categories': InventoryItem.CATEGORY_CHOICES, 'statuses': InventoryItem.STATUS_CHOICES,
    })


@staff_required
def inventory_item_detail(request, item_id):
    """تفاصيل عنصر مخزون"""
    item = get_object_or_404(InventoryItem, id=item_id)
    transactions = item.transactions.all()[:10]
    return render(request, 'inventory/inventory_item_detail.html', {'item': item, 'transactions': transactions})


@staff_required
def devices_list(request):
    """قائمة الأجهزة والمعدات مع فلاتر"""
    qs = Device.objects.select_related('assigned_to').all()
    q = request.GET.get('q', '').strip()
    status = request.GET.get('status', '')
    if q:
        qs = qs.filter(name__icontains=q) | qs.filter(serial_number__icontains=q)
    if status:
        qs = qs.filter(status=status)
    devices = _paginate(qs, request)
    return render(request, 'inventory/devices_list.html', {
        'devices': devices, 'q': q, 'status': status, 'statuses': Device.STATUS_CHOICES,
    })


@staff_required
def device_detail(request, device_id):
    """تفاصيل جهاز"""
    device = get_object_or_404(Device, id=device_id)
    return render(request, 'inventory/device_detail.html', {'device': device})


@staff_required
def stock_alerts_list(request):
    """قائمة تنبيهات المخزون مع فلاتر"""
    qs = StockAlert.objects.select_related('item', 'acknowledged_by', 'resolved_by').all()
    status = request.GET.get('status', '')
    if status:
        qs = qs.filter(status=status)
    alerts = _paginate(qs, request)
    return render(request, 'inventory/stock_alerts_list.html', {
        'alerts': alerts, 'status': status, 'statuses': StockAlert.STATUS_CHOICES,
    })


@staff_required
def stock_alert_detail(request, alert_id):
    """تفاصيل تنبيه مخزون"""
    alert = get_object_or_404(StockAlert, id=alert_id)
    return render(request, 'inventory/stock_alert_detail.html', {'alert': alert})


@staff_required
def purchase_requests_list(request):
    """قائمة طلبات الشراء مع فلاتر"""
    purchase_requests = PurchaseRequest.objects.select_related('item', 'requested_by', 'approved_by').all()
    status = request.GET.get('status', '')
    priority = request.GET.get('priority', '')
    if status:
        purchase_requests = purchase_requests.filter(status=status)
    if priority:
        purchase_requests = purchase_requests.filter(priority=priority)
    return render(request, 'inventory/purchase_requests_list.html', {
        'requests': purchase_requests, 'status': status, 'priority': priority,
        'statuses': PurchaseRequest.STATUS_CHOICES, 'priorities': PurchaseRequest.PRIORITY_CHOICES,
    })


@staff_required
def purchase_request_detail(request, request_id):
    """تفاصيل طلب شراء"""
    purchase_request = get_object_or_404(PurchaseRequest, id=request_id)
    return render(request, 'inventory/purchase_request_detail.html', {'purchase_request': purchase_request})


@staff_required
def inventory_transactions_list(request):
    """قائمة حركات المخزون مع فلاتر"""
    transactions = InventoryTransaction.objects.select_related('item', 'performed_by').all()
    item_id = request.GET.get('item', '')
    txn_type = request.GET.get('type', '')
    if item_id.isdigit():
        transactions = transactions.filter(item_id=int(item_id))
    if txn_type:
        transactions = transactions.filter(transaction_type=txn_type)
    return render(request, 'inventory/inventory_transactions_list.html', {
        'transactions': transactions[:100], 'item_id': item_id, 'txn_type': txn_type,
        'txn_types': InventoryTransaction.TRANSACTION_TYPE_CHOICES,
        'all_items': InventoryItem.objects.all(),
    })


def _apply_stock_change(item, txn_type, new_quantity, reason, user, notes=''):
    """تسجيل حركة مخزون وتحديث الكمية — التنبيهات تُدار تلقائياً في InventoryItem.save()"""
    previous = item.quantity
    item.quantity = new_quantity
    item.save()
    InventoryTransaction.objects.create(
        item=item,
        transaction_type=txn_type,
        quantity=abs(new_quantity - previous),
        previous_quantity=previous,
        new_quantity=new_quantity,
        reason=reason,
        performed_by=user,
        notes=notes,
    )


@staff_required
@require_POST
def stock_movement(request, item_id):
    """تسجيل حركة إدخال/إخراج/تعديل لكمية عنصر"""
    item = get_object_or_404(InventoryItem, id=item_id)
    txn_type = request.POST.get('transaction_type', '')
    reason = request.POST.get('reason', '').strip()
    notes = request.POST.get('notes', '').strip()

    quantity, quantity_error = clean_int(request.POST.get('quantity'), 'الكمية', minimum=0)

    error = first_error(
        'نوع الحركة غير صحيح' if txn_type not in ('in', 'out', 'adjustment') else None,
        quantity_error,
        'السبب مطلوب' if not reason else None,
    )
    if error is None and txn_type == 'out' and quantity > item.quantity:
        error = f'لا يمكن إخراج {quantity} — الكمية المتوفرة {item.quantity} فقط'

    if error:
        messages.error(request, error)
    else:
        if txn_type == 'adjustment':
            new_quantity = quantity
        elif txn_type == 'in':
            new_quantity = item.quantity + quantity
        else:
            new_quantity = item.quantity - quantity
        _apply_stock_change(item, txn_type, new_quantity, reason, request.user, notes)
        messages.success(request, f'تم تسجيل الحركة بنجاح للعنصر {item.name}')
    return redirect('inventory:inventory_item_detail', item_id=item.id)


@staff_required
def inventory_item_form(request, item_id=None):
    """إنشاء أو تعديل عنصر مخزون"""
    item = get_object_or_404(InventoryItem, id=item_id) if item_id else None
    values = {
        'name': item.name if item else '',
        'code': item.code if item else '',
        'category': item.category if item else '',
        'description': (item.description or '') if item else '',
        'minimum_quantity': item.minimum_quantity if item else 10,
        'unit_price': item.unit_price if item else '',
        'location': (item.location or '') if item else '',
    }
    if request.method == 'POST':
        for k in values:
            raw = request.POST.get(k)
            if raw is not None:
                values[k] = raw.strip() if isinstance(raw, str) else raw

        name, code = values['name'], values['code']
        description, location = values['description'], values['location']

        _, category_error = clean_choice(values['category'], InventoryItem.CATEGORY_CHOICES, 'الفئة')
        min_qty, min_error = clean_int(values['minimum_quantity'] or 10, 'الحد الأدنى', minimum=0)
        price, price_error = clean_money(values['unit_price'], 'سعر الوحدة', minimum=Decimal('0'))

        duplicate = InventoryItem.objects.filter(code=code)
        if item:
            duplicate = duplicate.exclude(id=item.id)

        error = first_error(
            'يرجى ملء الحقول المطلوبة (الاسم، الكود، الفئة، سعر الوحدة)'
            if not all([name, code, values['category'], values['unit_price']]) else None,
            category_error,
            min_error,
            price_error,
            f'الكود "{code}" مستخدم بالفعل لعنصر آخر' if duplicate.exists() else None,
        )

        if error:
            messages.error(request, error)
        else:
            category = values['category']
            if item:
                item.name, item.code, item.category = name, code, category
                item.description, item.minimum_quantity = description, min_qty
                item.unit_price, item.location = price, location
                item.save()
                messages.success(request, f'تم تحديث العنصر {item.name}')
            else:
                item = InventoryItem.objects.create(
                    name=name, code=code, category=category, description=description,
                    quantity=0, minimum_quantity=min_qty, unit_price=price, location=location,
                )
                messages.success(request, f'تم إنشاء العنصر {item.name}')
            return redirect('inventory:inventory_item_detail', item_id=item.id)

    return render(request, 'inventory/item_form.html', {
        'item': item,
        'categories': InventoryItem.CATEGORY_CHOICES,
        'values': values,
    })


@staff_required
@require_POST
def acknowledge_alert(request, alert_id):
    """الاعتراف بتنبيه مخزون"""
    alert = get_object_or_404(StockAlert, id=alert_id)
    if alert.status != 'pending':
        messages.error(request, 'هذا التنبيه ليس قيد الانتظار')
    else:
        alert.status = 'acknowledged'
        alert.acknowledged_at = timezone.now()
        alert.acknowledged_by = request.user
        alert.save()
        messages.success(request, 'تم الاعتراف بالتنبيه')
    return redirect('inventory:stock_alert_detail', alert_id=alert.id)


@staff_required
@require_POST
def resolve_alert(request, alert_id):
    """حل تنبيه مخزون"""
    alert = get_object_or_404(StockAlert, id=alert_id)
    if alert.status == 'resolved':
        messages.error(request, 'هذا التنبيه محلول بالفعل')
    else:
        alert.status = 'resolved'
        alert.resolved_at = timezone.now()
        alert.resolved_by = request.user
        alert.save()
        messages.success(request, 'تم حل التنبيه')
    return redirect('inventory:stock_alert_detail', alert_id=alert.id)


@staff_required
def purchase_request_form(request):
    """إنشاء طلب شراء جديد"""
    if request.method == 'POST':
        item_id = request.POST.get('item', '')
        quantity = request.POST.get('requested_quantity', '')
        cost = request.POST.get('estimated_cost', '')
        reason = request.POST.get('reason', '').strip()
        priority = request.POST.get('priority', 'medium')

        item = InventoryItem.objects.filter(id=item_id).first() if str(item_id).isdigit() else None
        qty, qty_error = clean_int(quantity, 'الكمية المطلوبة', minimum=1)
        estimated_cost, cost_error = clean_money(cost, 'التكلفة المقدرة', allow_empty=True, minimum=Decimal('0'))
        chosen_priority, _ = clean_choice(priority, PurchaseRequest.PRIORITY_CHOICES, 'الأولوية', allow_empty=True)

        error = first_error(
            'يرجى اختيار عنصر صحيح' if not item else None,
            qty_error,
            cost_error,
            'السبب مطلوب' if not reason else None,
        )
        priority = chosen_priority or 'medium'

        if error:
            messages.error(request, error)
        else:
            pr = PurchaseRequest.objects.create(
                item=item, requested_quantity=qty, estimated_cost=estimated_cost,
                reason=reason, priority=priority, requested_by=request.user,
            )
            messages.success(request, f'تم إنشاء طلب الشراء #{pr.id}')
            return redirect('inventory:purchase_request_detail', request_id=pr.id)

    values = {}
    if request.method == 'POST':
        values = {k: request.POST.get(k, '') for k in
                  ('requested_quantity', 'estimated_cost', 'reason', 'priority', 'item')}
    return render(request, 'inventory/purchase_request_form.html', {
        'items': InventoryItem.objects.all(),
        'priorities': PurchaseRequest.PRIORITY_CHOICES,
        'values': values,
    })


@staff_required
@require_POST
def review_purchase_request(request, request_id):
    """الموافقة على طلب شراء أو رفضه"""
    purchase_request = get_object_or_404(PurchaseRequest, id=request_id)
    action = request.POST.get('action', '')
    note = request.POST.get('note', '').strip()
    back = redirect('inventory:purchase_request_detail', request_id=purchase_request.id)

    if action in ('approve', 'reject') and purchase_request.status != 'pending':
        messages.error(request, 'يمكن الموافقة أو رفض الطلبات المعلقة فقط')
        return back
    if action == 'approve':
        purchase_request.status = 'approved'
        purchase_request.approved_by = request.user
        purchase_request.approved_at = timezone.now()
        if note:
            purchase_request.notes = note
        purchase_request.save()
        messages.success(request, f'تمت الموافقة على الطلب #{purchase_request.id}')
    elif action == 'reject':
        if not note:
            messages.error(request, 'سبب الرفض مطلوب')
            return back
        purchase_request.status = 'rejected'
        purchase_request.notes = note
        purchase_request.save()
        messages.success(request, f'تم رفض الطلب #{purchase_request.id}')
    elif action == 'cancel':
        if purchase_request.status in ('received', 'cancelled', 'rejected'):
            messages.error(request, 'لا يمكن إلغاء طلب منجز أو مرفوض أو ملغى')
        else:
            purchase_request.status = 'cancelled'
            if note:
                purchase_request.notes = note
            purchase_request.save()
            messages.success(request, f'تم إلغاء الطلب #{purchase_request.id}')
    elif action == 'mark_ordered':
        if purchase_request.status != 'approved':
            messages.error(request, 'لا يمكن تحويل الطلب إلى "تم الطلب" قبل الموافقة عليه')
        else:
            purchase_request.status = 'ordered'
            purchase_request.save()
            messages.success(request, f'تم تعليم الطلب #{purchase_request.id} كتم الطلب')
    else:
        messages.error(request, 'إجراء غير معروف')
    return back


@staff_required
@require_POST
def receive_purchase_request(request, request_id):
    """استلام طلب شراء: إضافة الكمية إلى المخزون وتسجيل الحركة"""
    purchase_request = get_object_or_404(PurchaseRequest, id=request_id)
    if purchase_request.status not in ('approved', 'ordered'):
        messages.error(request, 'يمكن استلام الطلبات الموافَق عليها أو المطلوب شراؤها فقط')
        return redirect('inventory:purchase_request_detail', request_id=purchase_request.id)

    item = purchase_request.item
    new_quantity = item.quantity + purchase_request.requested_quantity
    _apply_stock_change(
        item, 'in', new_quantity,
        f'استلام طلب شراء #{purchase_request.id}', request.user,
        purchase_request.notes or '',
    )
    purchase_request.status = 'received'
    purchase_request.save()
    messages.success(request, f'تم استلام {purchase_request.requested_quantity} من {item.name} وتحديث المخزون')
    return redirect('inventory:purchase_request_detail', request_id=purchase_request.id)


@staff_required
def device_form(request, device_id=None):
    """إنشاء أو تعديل جهاز"""
    device = get_object_or_404(Device, id=device_id) if device_id else None
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        serial = request.POST.get('serial_number', '').strip()
        device_type = request.POST.get('device_type', '').strip()
        brand = request.POST.get('brand', '').strip()
        model = request.POST.get('model', '').strip()
        location = request.POST.get('location', '').strip()
        notes = request.POST.get('notes', '').strip()

        condition, condition_error = clean_choice(
            request.POST.get('condition'), Device.CONDITION_CHOICES, 'حالة الجهاز', allow_empty=True)
        status, status_error = clean_choice(
            request.POST.get('status'), Device.STATUS_CHOICES, 'وضع الجهاز', allow_empty=True)
        assigned_id, assigned_error = clean_int(
            request.POST.get('assigned_to'), 'المستخدم المعين', allow_empty=True, minimum=1)
        last_maintenance_date, last_error = clean_date(
            request.POST.get('last_maintenance'), 'تاريخ آخر صيانة', allow_empty=True)
        next_maintenance_date, next_error = clean_date(
            request.POST.get('next_maintenance'), 'تاريخ الصيانة القادمة', allow_empty=True)

        duplicate = Device.objects.filter(serial_number=serial)
        if device:
            duplicate = duplicate.exclude(id=device.id)

        error = first_error(
            'يرجى ملء الحقول المطلوبة (الاسم، الرقم التسلسلي، النوع)' if not all([name, serial, device_type]) else None,
            f'الرقم التسلسلي "{serial}" مستخدم لجهاز آخر' if duplicate.exists() else None,
            condition_error,
            status_error,
            assigned_error,
            last_error,
            next_error,
        )
        condition = condition or 'new'
        status = status or 'available'

        assigned_user = None
        if not error and assigned_id:
            assigned_user = User.objects.filter(id=assigned_id, is_active=True).first()
            if not assigned_user:
                error = 'المستخدم المعين غير موجود أو غير مفعّل'

        if error:
            messages.error(request, error)
        else:
            fields = dict(
                name=name, serial_number=serial, device_type=device_type,
                brand=brand or None, model=model or None, condition=condition,
                status=status, location=location or None, notes=notes or None,
            )
            if device:
                for k, v in fields.items():
                    setattr(device, k, v)
                device.assigned_to = assigned_user
                device.last_maintenance = last_maintenance_date
                device.next_maintenance = next_maintenance_date
                if assigned_user and not device.assigned_date:
                    device.assigned_date = timezone.now().date()
                device.save()
                messages.success(request, f'تم تحديث الجهاز {device.name}')
            else:
                device = Device.objects.create(
                    purchase_date=None, purchase_price=None,
                    last_maintenance=last_maintenance_date,
                    next_maintenance=next_maintenance_date,
                    assigned_to=assigned_user,
                    assigned_date=timezone.now().date() if assigned_user else None,
                    **fields,
                )
                messages.success(request, f'تم إنشاء الجهاز {device.name}')
            return redirect('inventory:device_detail', device_id=device.id)

    def _default(k):
        if device:
            if k == 'assigned_to':
                return device.assigned_to_id or ''
            val = getattr(device, k, '')
            return '' if val is None else val
        return ''

    values = {}
    for k in ('name', 'serial_number', 'device_type', 'brand', 'model', 'condition',
              'status', 'location', 'assigned_to', 'last_maintenance', 'next_maintenance', 'notes'):
        if request.method == 'POST':
            values[k] = request.POST.get(k, _default(k))
        else:
            values[k] = _default(k)
            if isinstance(values[k], str) is False and values[k] != '':
                values[k] = str(values[k])
        if values[k] == '':
            values[k] = {'condition': 'new', 'status': 'available'}.get(k, '')

    return render(request, 'inventory/device_form.html', {
        'device': device,
        'conditions': Device.CONDITION_CHOICES,
        'statuses': Device.STATUS_CHOICES,
        'assignable_users': User.objects.filter(is_active=True).filter(account_type='trainer'),
        'values': values,
    })
