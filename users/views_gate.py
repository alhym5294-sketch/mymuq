"""
 views_gate.py - نظام إدارة البوابات الإلكترونية
 التحكم والمراقبة للأبواب والبوابات الإلكترونية
"""

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.utils.crypto import constant_time_compare
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.conf import settings
from .models_gate import ElectronicGate, GateLog, GateAccessRule, GateEmergencyMode
from accounts.models import User


@login_required
def gate_list(request):
    """
    قائمة البوابات الإلكترونية
    """
    if request.user.account_type != 'trainer' and not request.user.is_staff:
        messages.error(request, 'غير مصرح لك بالوصول')
        return redirect('users:dashboard')
    
    gates = ElectronicGate.objects.all().order_by('-created_at')
    
    # إحصائيات
    total_gates = gates.count()
    online_gates = gates.filter(status='online').count()
    offline_gates = gates.filter(status='offline').count()
    maintenance_gates = gates.filter(status='maintenance').count()
    
    context = {
        'gates': gates,
        'total_gates': total_gates,
        'online_gates': online_gates,
        'offline_gates': offline_gates,
        'maintenance_gates': maintenance_gates,
    }
    
    return render(request, 'users/gate_list.html', context)


@login_required
def gate_detail(request, gate_id):
    """
    تفاصيل البوابة وسجل العمليات
    """
    if request.user.account_type != 'trainer' and not request.user.is_staff:
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    
    gate = get_object_or_404(ElectronicGate, gate_id=gate_id)
    
    # آخر 50 عملية
    logs = GateLog.objects.filter(gate=gate).select_related('trainee').order_by('-created_at')[:50]
    
    # إحصائيات اليوم
    today = timezone.now().date()
    today_logs = GateLog.objects.filter(
        gate=gate,
        created_at__date=today
    ).count()
    
    context = {
        'gate': gate,
        'logs': logs,
        'today_logs': today_logs,
    }
    
    return render(request, 'users/gate_detail.html', context)


@login_required
@require_POST
def gate_control(request, gate_id):
    """
    التحكم اليدوي في البوابة (فتح/إغلاق)
    """
    if request.user.account_type != 'trainer' and not request.user.is_staff:
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    
    gate = get_object_or_404(ElectronicGate, gate_id=gate_id)
    action = request.POST.get('action', 'open')
    
    try:
        if action == 'open':
            gate.open_gate(triggered_by='manual')
            messages.success(request, f'تم فتح البوابة {gate.name} بنجاح')
        elif action == 'close':
            gate.close_gate(triggered_by='manual')
            messages.success(request, f'تم إغلاق البوابة {gate.name} بنجاح')
        
        return JsonResponse({
            'success': True,
            'message': f'Gate {action}ed successfully',
            'gate_status': gate.status
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)


@login_required
def gate_logs(request):
    """
    سجل جميع عمليات البوابات
    """
    if request.user.account_type != 'trainer' and not request.user.is_staff:
        messages.error(request, 'غير مصرح لك بالوصول')
        return redirect('users:dashboard')
    
    logs = GateLog.objects.select_related('gate', 'trainee').all()
    
    # تصفية حسب البوابة
    gate_filter = request.GET.get('gate')
    if gate_filter:
        logs = logs.filter(gate__gate_id=gate_filter)
    
    # تصفية حسب الحالة
    status_filter = request.GET.get('status')
    if status_filter:
        logs = logs.filter(status=status_filter)
    
    logs = logs.order_by('-created_at')[:100]
    
    gates = ElectronicGate.objects.filter(is_active=True)
    
    context = {
        'logs': logs,
        'gates': gates,
        'selected_gate': gate_filter,
        'selected_status': status_filter,
    }
    
    return render(request, 'users/gate_logs.html', context)


@csrf_exempt
@require_POST
def gate_api_status(request, gate_id):
    """
    API للتحقق من حالة البوابة (من Arduino)
    """
    try:
        import json
        data = json.loads(request.body)
        
        api_key = data.get('api_key', '')
        expected_api_key = settings.ARDUINO_API_KEY
        
        if not constant_time_compare(api_key, expected_api_key):
            return JsonResponse({
                'success': False,
                'message': 'Unauthorized'
            }, status=401)
        
        gate = get_object_or_404(ElectronicGate, gate_id=gate_id)
        gate.check_status()
        
        return JsonResponse({
            'success': True,
            'gate_id': gate.gate_id,
            'status': gate.status,
            'auto_close_delay': gate.auto_close_delay,
            'last_opened': gate.last_opened_at.isoformat() if gate.last_opened_at else None,
            'timestamp': timezone.now().isoformat()
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)


@csrf_exempt
@require_POST
def gate_api_log(request, gate_id):
    """
    API لتسجيل عملية البوابة (من Arduino)
    """
    try:
        import json
        data = json.loads(request.body)
        
        api_key = data.get('api_key', '')
        expected_api_key = settings.ARDUINO_API_KEY
        
        if not constant_time_compare(api_key, expected_api_key):
            return JsonResponse({
                'success': False,
                'message': 'Unauthorized'
            }, status=401)
        
        gate = get_object_or_404(ElectronicGate, gate_id=gate_id)
        
        action = data.get('action', 'open')
        barcode = data.get('barcode', '')
        
        # البحث عن المتدرب
        trainee = None
        if barcode:
            try:
                from .models import DigitalMembershipCard
                card = DigitalMembershipCard.objects.get(card_number=barcode)
                trainee = card.trainee
            except DigitalMembershipCard.DoesNotExist:
                trainee = None
        
        # تسجيل العملية
        log = GateLog.objects.create(
            gate=gate,
            trainee=trainee,
            action=action,
            triggered_by='barcode',
            barcode_data=barcode,
            status='success',
            ip_address=request.META.get('REMOTE_ADDR', '0.0.0.0')
        )
        
        return JsonResponse({
            'success': True,
            'log_id': log.id,
            'timestamp': log.created_at.isoformat()
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)


@login_required
def emergency_mode(request):
    """
    تفعيل/إلغاء وضع الطوارئ
    """
    if request.user.account_type != 'trainer' and not request.user.is_staff:
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    
    if request.method == 'POST':
        emergency_type = request.POST.get('emergency_type', 'lockdown')
        action = request.POST.get('action', 'lock_all')
        
        gates = ElectronicGate.objects.filter(is_active=True)
        
        for gate in gates:
            GateEmergencyMode.objects.create(
                gate=gate,
                emergency_type=emergency_type,
                action=action,
                is_active=True,
                activated_by=request.user,
                notes=f'Emergency activated by {request.user.get_full_name()}'
            )
        
        messages.success(request, f'تم تفعيل وضع الطوارئ: {emergency_type}')
        return redirect('users:gate_list')
    
    # عرض النماذج النشطة
    active_emergencies = GateEmergencyMode.objects.filter(
        is_active=True
    ).select_related('gate', 'activated_by')
    
    context = {
        'active_emergencies': active_emergencies,
        'emergency_types': GateEmergencyMode.EMERGENCY_TYPES,
    }
    
    return render(request, 'users/emergency_mode.html', context)


@login_required
@require_POST
def resolve_emergency(request, emergency_id):
    """
    إلغاء وضع الطوارئ
    """
    if request.user.account_type != 'trainer' and not request.user.is_staff:
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    
    emergency = get_object_or_404(GateEmergencyMode, id=emergency_id)
    emergency.resolve(resolved_by=request.user)
    
    messages.success(request, f'تم إلغاء وضع الطوارئ للبوابة {emergency.gate.name}')
    return redirect('users:emergency_mode')
