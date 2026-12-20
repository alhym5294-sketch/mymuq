"""
 views_arduino.py - نظام الحضور باستخدام Arduino + Barcode Scanner
 ربط جهاز Arduino عبر USB مع Barcode Scanner لتسجيل الحضور
"""

from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth.hashers import check_password
from django.utils import timezone
from django.utils.crypto import constant_time_compare
from django.db import transaction
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST, require_http_methods
from django.conf import settings
from .models import Attendance, Subscription, DigitalMembershipCard, SystemLog
from .models_gate import ElectronicGate, GateLog
from accounts.models import User


@csrf_exempt
@require_POST
def arduino_barcode_attendance(request):
    """
    تسجيل الحضور عبر Arduino + Barcode Scanner
    
    JSON Input:
    {
        "barcode": "IRAQ123456",
        "scanner_id": "ARDUINO_001",
        "api_key": "your_secret_key"
    }
    
    JSON Output:
    {
        "success": true/false,
        "message": "رسالة للجهاز",
        "status": "success/error/warning",
        "trainee_name": "اسم المتدرب",
        "subscription_status": "active/expired/none",
        "entry_allowed": true/false,
        "lcd_line1": "السطر الأول للشاشة",
        "lcd_line2": "السطر الثاني للشاشة",
        "buzzer_pattern": "success/error/warning",
        "led_color": "green/red/yellow",
        "gate_control": {
            "open_gate": true/false,
            "gate_delay": 5,
            "close_after": 5
        }
    }
    """
    try:
        import json
        data = json.loads(request.body)
        
        barcode = data.get('barcode', '').strip().upper()
        scanner_id = data.get('scanner_id', 'UNKNOWN')
        api_key = data.get('api_key', '')
        
        # التحقق من API Key (للأمان)
        expected_api_key = settings.ARDUINO_API_KEY
        if not constant_time_compare(api_key, expected_api_key):
            return JsonResponse({
                'success': False,
                'status': 'error',
                'message': 'Unauthorized',
                'entry_allowed': False,
                'lcd_line1': 'خطأ في',
                'lcd_line2': 'المصادقة',
                'buzzer_pattern': 'error',
                'led_color': 'red'
            }, status=401)
        
        today = timezone.now().date()
        current_time = timezone.now().time()
        
        # البحث عن المتدرب عبر الباركود (رقم البطاقة)
        try:
            # البحث في البطاقات الرقمية
            card = DigitalMembershipCard.objects.get(
                card_number=barcode,
                is_active=True
            )
            trainee = card.trainee
            card.mark_usage()
        except DigitalMembershipCard.DoesNotExist:
            # محاولة البحث برقم العضوية مباشرة
            try:
                trainee = User.objects.get(
                    account_type='trainee',
                    is_active=True,
                    membership_number=barcode
                )
            except User.DoesNotExist:
                # تسجيل محاولة دخول فاشلة
                SystemLog.objects.create(
                    action='error',
                    description=f'Barcode: {barcode}, Scanner: {scanner_id}',
                    ip_address=request.META.get('REMOTE_ADDR', '0.0.0.0')
                )
                return JsonResponse({
                    'success': False,
                    'status': 'error',
                    'message': 'Card not found',
                    'entry_allowed': False,
                    'lcd_line1': 'البطاقة غير',
                    'lcd_line2': 'موجودة',
                    'buzzer_pattern': 'error',
                    'led_color': 'red'
                })
        
        # التحقق من وجود اشتراك نشط
        active_subscription = Subscription.objects.filter(
            trainee=trainee,
            is_active=True,
            end_date__gte=today
        ).order_by('-start_date').first()
        
        if not active_subscription:
            # لا يوجد اشتراك نشط
            subscription_status = 'none'
            entry_allowed = False
            lcd_line1 = 'لا يوجد اشتراك'
            lcd_line2 = 'Entry DENIED'
            buzzer_pattern = 'error'
            led_color = 'red'
            message = 'No active subscription'
        elif active_subscription.end_date < today:
            # الاشتراك منتهي الصلاحية
            subscription_status = 'expired'
            entry_allowed = False
            days_overdue = (today - active_subscription.end_date).days
            lcd_line1 = f'انتهى من {days_overdue} يوم'
            lcd_line2 = 'Entry DENIED'
            buzzer_pattern = 'error'
            led_color = 'red'
            message = f'Subscription expired {days_overdue} days ago'
        elif active_subscription.start_date > today:
            # الاشتراك لم يبدأ بعد
            subscription_status = 'not_started'
            entry_allowed = False
            lcd_line1 = 'الاشتراك لم'
            lcd_line2 = 'يبدأ بعد'
            buzzer_pattern = 'warning'
            led_color = 'yellow'
            message = 'Subscription not started yet'
        else:
            # الاشتراك نشط وصالح
            subscription_status = 'active'
            days_remaining = (active_subscription.end_date - today).days
            
            # التحقق من عدم تسجيل الحضور مسبقاً
            existing_attendance = Attendance.objects.filter(
                trainee=trainee,
                date=today
            ).first()
            
            if existing_attendance and existing_attendance.status == 'present':
                # تم تسجيل الحضور مسبقاً
                entry_allowed = True
                lcd_line1 = f'مرحباً {trainee.first_name[:8]}'
                lcd_line2 = 'تم الدخول مسبقاً'
                buzzer_pattern = 'success'
                led_color = 'green'
                message = 'Already checked in today'
            else:
                # تسجيل الحضور الجديد
                with transaction.atomic():
                    if existing_attendance:
                        existing_attendance.status = 'present'
                        existing_attendance.check_in_time = current_time
                        existing_attendance.check_in_method = 'barcode_scanner'
                        existing_attendance.notes = f'Arduino: {scanner_id}'
                        existing_attendance.save()
                    else:
                        Attendance.objects.create(
                            trainee=trainee,
                            date=today,
                            status='present',
                            check_in_time=current_time,
                            check_in_method='barcode_scanner',
                            notes=f'Arduino: {scanner_id}, Card: {barcode}'
                        )
                    
                    # إنشاء إشعار للمتدرب
                    from .models import Notification
                    Notification.objects.create(
                        trainee=trainee,
                        title='تم تسجيل حضورك',
                        message=f'تم تسجيل دخولك بنجاح في {current_time.strftime("%H:%M")}',
                        notification_type='attendance_marked'
                    )
                
                # فتح البوابة الإلكترونية
                gate_opened = False
                gate_delay = 5
                try:
                    # البحث عن بوابة نشطة
                    gate = ElectronicGate.objects.filter(
                        is_active=True,
                        status='online'
                    ).first()
                    
                    if gate:
                        gate_log = gate.open_gate(
                            trainee=trainee,
                            triggered_by='barcode'
                        )
                        gate_opened = True
                        gate_delay = gate.auto_close_delay
                except:
                    pass
                
                entry_allowed = True
                lcd_line1 = f'مرحباً {trainee.first_name[:8]}'
                lcd_line2 = f'{days_remaining} يوم متبقي'
                buzzer_pattern = 'success'
                led_color = 'green'
                message = f'Welcome! {days_remaining} days remaining'
        
        # تسجيل الحدث في سجل النظام
        SystemLog.objects.create(
            user=trainee if 'trainee' in locals() else None,
            action='attendance',
            description=f'Status: {subscription_status}, Entry: {entry_allowed}, Scanner: {scanner_id}',
            ip_address=request.META.get('REMOTE_ADDR', '0.0.0.0')
        )
        
        # تحكم بالبوابة
        gate_control = {
            'open_gate': entry_allowed and (gate_opened if 'gate_opened' in locals() else False),
            'gate_delay': gate_delay if 'gate_delay' in locals() else 5,
            'close_after': gate_delay if 'gate_delay' in locals() else 5,
            'servo_angle': 90 if entry_allowed else 0  # 90 درجة = مفتوح، 0 = مغلق
        }
        
        return JsonResponse({
            'success': entry_allowed,
            'status': 'success' if entry_allowed else 'error',
            'message': message,
            'trainee_name': trainee.get_full_name() if 'trainee' in locals() else None,
            'subscription_status': subscription_status,
            'entry_allowed': entry_allowed,
            'lcd_line1': lcd_line1,
            'lcd_line2': lcd_line2,
            'buzzer_pattern': buzzer_pattern,
            'led_color': led_color,
            'gate_control': gate_control,
            'timestamp': timezone.now().isoformat()
        })
        
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'status': 'error',
            'message': 'Invalid JSON',
            'entry_allowed': False,
            'lcd_line1': 'خطأ في',
            'lcd_line2': 'البيانات',
            'buzzer_pattern': 'error',
            'led_color': 'red'
        }, status=400)
    except Exception as e:
        return JsonResponse({
            'success': False,
            'status': 'error',
            'message': str(e),
            'entry_allowed': False,
            'lcd_line1': 'خطأ في',
            'lcd_line2': 'النظام',
            'buzzer_pattern': 'error',
            'led_color': 'red'
        }, status=500)


@login_required
def arduino_dashboard(request):
    """
    لوحة تحكم أجهزة Arduino - إحصائيات ومراقبة
    """
    if request.user.account_type != 'trainer' and not request.user.is_staff:
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    
    today = timezone.now().date()
    
    # إحصائيات اليوم
    today_barcode_attendance = Attendance.objects.filter(
        date=today,
        check_in_method='barcode_scanner'
    ).count()
    
    # آخر عمليات المسح
    recent_scans = Attendance.objects.filter(
        check_in_method='barcode_scanner'
    ).select_related('trainee').order_by('-check_in_time')[:20]
    
    # الأخطاء والمحاولات الفاشلة: تسجيلات SystemLog بفعل 'error' ووصف يحتوي الباركود
    failed_attempts = SystemLog.objects.filter(
        action='error',
        description__icontains='barcode',
        created_at__date=today
    ).count()
    
    context = {
        'today_barcode_attendance': today_barcode_attendance,
        'recent_scans': recent_scans,
        'failed_attempts': failed_attempts,
    }
    
    return render(request, 'users/arduino_dashboard.html', context)


@csrf_exempt
@require_POST
def arduino_ping(request):
    """
    endpoint للتحقق من حالة الاتصال مع Arduino
    """
    try:
        import json
        data = json.loads(request.body)
        scanner_id = data.get('scanner_id', 'UNKNOWN')
        
        return JsonResponse({
            'status': 'online',
            'scanner_id': scanner_id,
            'server_time': timezone.now().isoformat(),
            'message': 'System ready'
        })
    except:
        return JsonResponse({
            'status': 'online',
            'server_time': timezone.now().isoformat()
        })
