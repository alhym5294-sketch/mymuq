"""منطق أرباح المدربين: توليد العمولات من المدفوعات وحساب الرصيد القابل للسحب"""
from decimal import Decimal

from django.db.models import Sum

from coaches.models import TraineeLink
from .models import TrainerEarning
from .models_earnings import EarningWithdrawal, TrainerCommission

COMMISSION_TYPE = 'subscription'


def active_trainer_for(trainee):
    """أحدث مدرب مرتبط بالمتدرب وعلاقته نشطة، أو None"""
    link = (
        TraineeLink.objects.filter(trainee=trainee, is_active=True)
        .select_related('trainer')
        .order_by('-linked_at')
        .first()
    )
    return link.trainer if link else None


def create_commission_for_payment(payment):
    """يمنح مدرب المتدرب عمولته عن الدفعة وفق نسبة نوع الاشتراك.
    يعيد None عندما لا توجد دفعة مرتبطة باشتراك، أو لا مدرب نشط،
    أو لم يجهّز المالك نسبة لهذا النوع، أو سُجّلت العمولة مسبقاً."""
    subscription = payment.subscription
    if subscription is None:
        return None
    if TrainerEarning.objects.filter(payment=payment).exists():
        return None

    trainer = active_trainer_for(subscription.trainee)
    if trainer is None:
        return None

    rate = TrainerCommission.active_rate_for(subscription.plan_type)
    if rate is None:
        return None

    amount = (Decimal(payment.amount) * Decimal(rate) / Decimal(100)).quantize(Decimal('0.01'))
    if amount <= 0:
        return None

    return TrainerEarning.objects.create(
        trainer=trainer,
        subscription=subscription,
        payment=payment,
        amount=amount,
        earning_type=COMMISSION_TYPE,
    )


def available_for_withdrawal(trainer):
    """إجمالي ما قُبض للمدرب ناقص الطلبات المقبولة أو المكتملة"""
    paid = (
        TrainerEarning.objects.filter(trainer=trainer, is_paid=True)
        .aggregate(total=Sum('amount'))['total'] or 0
    )
    withdrawn = (
        EarningWithdrawal.objects.filter(trainer=trainer, status__in=['approved', 'completed'])
        .aggregate(total=Sum('amount'))['total'] or 0
    )
    return paid - withdrawn
