from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from .models import TrainerInstruction
from accounts.models import User


@login_required
def instructions_list(request):
    """قائمة تعليمات المدرب"""
    if request.user.account_type != 'trainer':
        return redirect('coaches:dashboard')
    
    instructions = TrainerInstruction.objects.filter(trainer=request.user, is_active=True)
    general_instructions = instructions.filter(instruction_type='general')
    sports_instructions = instructions.filter(instruction_type='sports')
    
    context = {
        'general_instructions': general_instructions,
        'sports_instructions': sports_instructions,
        'general_count': general_instructions.count(),
        'sports_count': sports_instructions.count(),
    }
    return render(request, 'coaches/instructions/list.html', context)


@login_required
def instruction_detail(request, instruction_id):
    """عرض تفاصيل تعليمة معينة"""
    if request.user.account_type != 'trainer':
        return redirect('coaches:dashboard')
    
    instruction = get_object_or_404(TrainerInstruction, id=instruction_id, trainer=request.user)
    
    context = {
        'instruction': instruction,
    }
    return render(request, 'coaches/instructions/detail.html', context)


@login_required
def add_instruction(request):
    """إضافة تعليمة جديدة"""
    if request.user.account_type != 'trainer':
        return redirect('coaches:dashboard')
    
    if request.method == 'POST':
        title = request.POST.get('title')
        content = request.POST.get('content')
        instruction_type = request.POST.get('instruction_type', 'general')
        
        if title and content:
            TrainerInstruction.objects.create(
                trainer=request.user,
                title=title,
                content=content,
                instruction_type=instruction_type
            )
            messages.success(request, 'تم إضافة التعليمة بنجاح')
            return redirect('coaches:instructions_list')
        else:
            messages.error(request, 'يرجى ملء جميع الحقول المطلوبة')
    
    context = {
        'types': TrainerInstruction.INSTRUCTION_TYPE_CHOICES,
    }
    return render(request, 'coaches/instructions/add.html', context)


@login_required
def edit_instruction(request, instruction_id):
    """تعديل تعليمة"""
    if request.user.account_type != 'trainer':
        return redirect('coaches:dashboard')
    
    instruction = get_object_or_404(TrainerInstruction, id=instruction_id, trainer=request.user)
    
    if request.method == 'POST':
        title = request.POST.get('title')
        content = request.POST.get('content')
        instruction_type = request.POST.get('instruction_type')
        is_active = request.POST.get('is_active') == 'on'
        
        if title and content:
            instruction.title = title
            instruction.content = content
            instruction.instruction_type = instruction_type
            instruction.is_active = is_active
            instruction.save()
            messages.success(request, 'تم تحديث التعليمة بنجاح')
            return redirect('coaches:instructions_list')
        else:
            messages.error(request, 'يرجى ملء جميع الحقول المطلوبة')
    
    context = {
        'instruction': instruction,
        'types': TrainerInstruction.INSTRUCTION_TYPE_CHOICES,
    }
    return render(request, 'coaches/instructions/edit.html', context)


@login_required
def delete_instruction(request, instruction_id):
    """حذف تعليمة"""
    if request.user.account_type != 'trainer':
        return redirect('coaches:dashboard')
    
    instruction = get_object_or_404(TrainerInstruction, id=instruction_id, trainer=request.user)
    
    if request.method == 'POST':
        instruction.delete()
        messages.success(request, 'تم حذف التعليمة بنجاح')
        return redirect('coaches:instructions_list')
    
    context = {
        'instruction': instruction,
    }
    return render(request, 'coaches/instructions/delete.html', context)


@login_required
@require_POST
def toggle_instruction_status(request, instruction_id):
    """تفعيل/تعطيل تعليمة"""
    if request.user.account_type != 'trainer':
        return redirect('coaches:dashboard')
    
    instruction = get_object_or_404(TrainerInstruction, id=instruction_id, trainer=request.user)
    instruction.is_active = not instruction.is_active
    instruction.save()
    
    status = 'مفعلة' if instruction.is_active else 'معطلة'
    messages.success(request, f'تم تغيير حالة التعليمة إلى {status}')
    return redirect('coaches:instructions_list')
