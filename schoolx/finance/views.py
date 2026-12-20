"""نقاط نهاية المالية: الرسوم والأقساط والدفعات والمصروفات.

المال يُحسب على الخادم: الرصيد والحالة مشتقّان من مجاميع الدفعات الحيّة، ولا يُقبل
أي «status» أو «paid» يرسله المتصفح. الدفعات لا تُعدَّل ولا تُحذف — تُلغى بسبب مُثبَت.
"""
from datetime import date, timedelta
from decimal import Decimal, ROUND_DOWN

from django.db import transaction
from django.db.models import DecimalField, Exists, OuterRef, Q, Subquery, Sum, Value
from django.db.models.functions import Coalesce
from django.utils import timezone
from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from schoolx.common.queryparams import date_param, int_param
from schoolx.common.views import SchoolScopedModelViewSet, SchoolScopedViewSetMixin
from schoolx.finance.models import Expense, Installment, Payment, StudentFee
from schoolx.finance.serializers import (ExpenseSerializer, FeeBulkGenerateSerializer,
                                      InstallmentSerializer,
                                      PaymentSerializer, PaymentVoidSerializer,
                                      StudentFeeSerializer)

DEC = DecimalField(max_digits=14, decimal_places=2)
ZERO = Value(Decimal('0'), output_field=DEC)


def _live_paid_subquery():
    """مجموع الدفعات الحيّة للقسط المُشار إليه — استعلام فرعي في WHERE بلا HAVING."""
    return (Payment.objects.filter(installment=OuterRef('pk'), is_voided=False,
                                   is_archived=False)
            .values('installment').annotate(total=Sum('amount')).values('total'))


def _paid_expression():
    return Coalesce(Subquery(_live_paid_subquery(), output_field=DEC), ZERO, output_field=DEC)


def _sum_total(field):
    return Coalesce(Sum(field, output_field=DEC), ZERO, output_field=DEC)


def _sum_live_payments(path, extra_filter=None):
    """مجموع الدفعات الحيّة (غير الملغاة/المؤرشفة) — صفر لا NULL حين لا دفعات."""
    live = Q(**{f'{path}__is_voided': False, f'{path}__is_archived': False})
    if extra_filter is not None:
        live &= extra_filter
    return Coalesce(Sum(f'{path}__amount', filter=live, output_field=DEC),
                    ZERO, output_field=DEC)


def overdue_installments(school):
    """أقساط تجاوزت استحقاقها وبقي عليها رصيد — تعريف واحد لكل نقاط النهاية."""
    return Installment.objects.filter(school=school, is_archived=False,
                                      due_date__lt=timezone.localdate(),
                                      amount__gt=_paid_expression())


class StudentFeeViewSet(SchoolScopedModelViewSet):
    queryset = (StudentFee.objects
                .select_related('enrollment__student', 'enrollment__school_class')
                .annotate(paid_total=_sum_live_payments(
                    'installments__payments', extra_filter=Q(installments__is_archived=False)),
                          has_overdue=Exists(
                              Installment.objects.filter(
                                  fee=OuterRef('pk'),
                                  is_archived=False,
                                  due_date__lt=timezone.localdate(),
                                  amount__gt=_paid_expression()))))
    serializer_class = StudentFeeSerializer
    read_permission = 'sx_finance.view'
    write_permission = 'sx_finance.manage'

    def filter_queryset(self, queryset):
        params = self.request.query_params
        enrollment = int_param(params, 'enrollment')
        if enrollment is not None:
            queryset = queryset.filter(enrollment_id=enrollment)
        student = int_param(params, 'student')
        if student is not None:
            queryset = queryset.filter(enrollment__student_id=student)
        school_class = int_param(params, 'class')
        if school_class is not None:
            queryset = queryset.filter(enrollment__school_class_id=school_class)
        if params.get('outstanding') == '1':
            queryset = queryset.filter(has_overdue=True)
        return queryset

    @action(detail=False, methods=['get'], url_path='summary')
    def summary(self, request):
        """مؤشرات التحصيل للمدرسة الحالية — تُحسب على الخادم لا في المتصفح."""
        school = request.school
        today = timezone.localdate()
        month_start = date(today.year, today.month, 1)

        sums = self.get_queryset().aggregate(total=_sum_total('total_amount'),
                                            discount=_sum_total('discount'))
        receivable = sums['total'] - sums['discount']
        live = Q(school=school, is_voided=False, is_archived=False,
                 installment__is_archived=False, installment__fee__is_archived=False)

        collected = Payment.objects.filter(live).aggregate(t=_sum_total('amount'))['t']
        this_month = Payment.objects.filter(live, paid_on__gte=month_start
                                            ).aggregate(t=_sum_total('amount'))['t']
        expenses_month = (Expense.objects.filter(school=school, is_archived=False,
                                                 spent_on__gte=month_start)
                          .aggregate(t=_sum_total('amount'))['t'])
        overdue_ids = overdue_installments(school).values('fee_id').distinct()

        return Response({
            'feesCount': self.get_queryset().count(),
            'receivable': str(receivable),
            'collected': str(collected),
            'outstanding': str(max(receivable - collected, Decimal('0'))),
            'overdueFees': StudentFee.objects.filter(id__in=overdue_ids, school=school,
                                                     is_archived=False).count(),
            'collectedThisMonth': str(this_month),
            'expensesThisMonth': str(expenses_month),
        })

    @action(detail=False, methods=['post'], url_path='bulk-generate')
    def bulk_generate(self, request):
        """توليد رسوم وأقساط لكل انتساب نشط بلا رسوم — كل شيء أو لا شيء تحت معاملة."""
        from schoolx.academics.models import Enrollment

        serializer = FeeBulkGenerateSerializer(data=request.data,
                                               context={'request': request})
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        school = request.school
        total = data['total_amount']
        discount = data.get('discount') or Decimal('0')
        payable = data['payable']
        count = data.get('installment_count') or 1
        interval = data.get('interval_days') or 30
        first_due = timezone.localdate() + timedelta(days=7)

        enrollments = (Enrollment.objects
                       .filter(school=school, status='active', is_archived=False,
                               academic_year=data['year'])
                       .exclude(fees__isnull=False))
        if data.get('school_class'):
            enrollments = enrollments.filter(school_class_id=data['school_class'])
        enrollments = list(enrollments.select_related('student'))

        created = 0
        base = (payable / count).quantize(Decimal('0.01'), rounding=ROUND_DOWN)
        with transaction.atomic():
            for enrollment in enrollments:
                fee = StudentFee.objects.create(school=school, enrollment=enrollment,
                                                total_amount=total, discount=discount,
                                                created_by=request.user)
                due = first_due
                allocated = Decimal('0')
                for sequence in range(1, count + 1):
                    # الباقي من القسمة يُضاف للأخير: مجموع الأقساط = المستحق بالدينار
                    amount = payable - allocated if sequence == count else base
                    allocated += amount
                    Installment.objects.create(school=school, fee=fee, sequence=sequence,
                                               due_date=due, amount=amount,
                                               created_by=request.user)
                    due += timedelta(days=interval)
                created += 1
        return Response({'created': created, 'candidates': len(enrollments)},
                        status=201)


class InstallmentViewSet(SchoolScopedModelViewSet):
    queryset = (Installment.objects
                .select_related('fee__enrollment__student')
                .annotate(paid_total=_sum_live_payments('payments')))
    serializer_class = InstallmentSerializer
    read_permission = 'sx_finance.view'
    write_permission = 'sx_finance.manage'

    def filter_queryset(self, queryset):
        params = self.request.query_params
        fee = int_param(params, 'fee')
        if fee is not None:
            queryset = queryset.filter(fee_id=fee)
        student = int_param(params, 'student')
        if student is not None:
            queryset = queryset.filter(fee__enrollment__student_id=student)
        due_from, due_to = date_param(params, 'from'), date_param(params, 'to')
        if due_from is not None:
            queryset = queryset.filter(due_date__gte=due_from)
        if due_to is not None:
            queryset = queryset.filter(due_date__lte=due_to)
        if params.get('overdue') == '1':
            queryset = queryset.filter(id__in=overdue_installments(
                self.request.school).values('id'))
        return queryset


class PaymentViewSet(SchoolScopedViewSetMixin, mixins.ListModelMixin,
                     mixins.RetrieveModelMixin, mixins.CreateModelMixin,
                     viewsets.GenericViewSet):
    """الدفعات: تُنشأ وتُلغى فقط — لا تعديل ولا حذف، فسجل المال لا يُمحى بطلب من الواجهة."""

    queryset = Payment.objects.select_related('installment__fee__enrollment__student')
    serializer_class = PaymentSerializer
    read_permission = 'sx_finance.view'
    write_permission = 'sx_finance.manage'

    def filter_queryset(self, queryset):
        params = self.request.query_params
        installment = int_param(params, 'installment')
        if installment is not None:
            queryset = queryset.filter(installment_id=installment)
        student = int_param(params, 'student')
        if student is not None:
            queryset = queryset.filter(installment__fee__enrollment__student_id=student)
        method = params.get('method')
        if method:
            queryset = queryset.filter(method=method)
        date_from, date_to = date_param(params, 'from'), date_param(params, 'to')
        if date_from is not None:
            queryset = queryset.filter(paid_on__gte=date_from)
        if date_to is not None:
            queryset = queryset.filter(paid_on__lte=date_to)
        if params.get('voided') in ('0', '1'):
            queryset = queryset.filter(is_voided=params['voided'] == '1')
        return queryset

    @action(detail=True, methods=['post'], url_path='void')
    def void(self, request, pk=None):
        payment = self.get_object()
        serializer = PaymentVoidSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if payment.is_voided:
            return Response({'detail': 'الدفعَة ملغاة مسبقاً.'}, status=400)
        payment.is_voided = True
        payment.void_reason = serializer.validated_data['reason']
        payment.updated_by = request.user
        payment.save(update_fields=['is_voided', 'void_reason', 'updated_by', 'updated_at'])
        return Response(PaymentSerializer(payment, context={'request': request}).data)


class ExpenseViewSet(SchoolScopedModelViewSet):
    queryset = Expense.objects.all()
    serializer_class = ExpenseSerializer
    read_permission = 'sx_finance.view'
    write_permission = 'sx_finance.manage'

    def _in_range(self, queryset):
        params = self.request.query_params
        spent_from, spent_to = date_param(params, 'from'), date_param(params, 'to')
        if spent_from is not None:
            queryset = queryset.filter(spent_on__gte=spent_from)
        if spent_to is not None:
            queryset = queryset.filter(spent_on__lte=spent_to)
        return queryset

    def filter_queryset(self, queryset):
        category = self.request.query_params.get('category')
        if category:
            queryset = queryset.filter(category=category)
        return self._in_range(queryset)

    @action(detail=False, methods=['get'], url_path='totals-by-category')
    def totals_by_category(self, request):
        """مجموع المصروفات لكل فئة داخل مدى تاريخي اختياري."""
        rows = (self._in_range(self.get_queryset()).values('category')
                .annotate(total=_sum_total('amount')).order_by('-total'))
        return Response({'results': [{'category': row['category'], 'total': str(row['total'])}
                                     for row in rows]})
