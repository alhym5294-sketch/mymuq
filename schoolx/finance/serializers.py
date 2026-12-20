"""مسلسّلات المالية: الرسوم والأقساط والدفعات والمصروفات.

الحالات (paid/partial/unpaid/overdue) والرصيد لا تُقرأ من جسم الطلب أبداً، بل تُشتق
من مجاميع الدفعات غير الملغاة وتاريخ الاستحقاق؛ فلا يُكتب «مدفوع» بجانب رصيد قائم.
"""
from decimal import Decimal

from django.db import transaction
from django.utils import timezone
from rest_framework import serializers

from schoolx.common.serializers import ScopedFKMixin
from schoolx.finance.models import Expense, Installment, Payment, StudentFee

STATUS_LABELS = {'paid': 'مدفوع', 'partial': 'جزئي', 'unpaid': 'غير مدفوع',
                 'overdue': 'متأخر', 'pending': 'معلّق'}


def money(value):
    """نقود بنقطتين عشريين — Decimal لا float، فالفرق بالدينارات لا يُخفى بالتقريب."""
    if value in (None, ''):
        value = Decimal('0')
    elif not isinstance(value, Decimal):
        value = Decimal(str(value))
    return value.quantize(Decimal('0.01'))


def fee_status(payable, paid, has_overdue):
    if paid >= payable:
        return 'paid'
    if has_overdue:
        return 'overdue'
    return 'partial' if paid > 0 else 'unpaid'


def installment_status(amount, paid, due_date):
    if paid >= amount:
        return 'paid'
    if due_date and due_date < timezone.localdate():
        return 'overdue'
    return 'partial' if paid > 0 else 'pending'


def _derived(instance, annotation, fallback):
    """يقرأ تجميع queryset؛ ولو غاب (كائن مُنشأ حديثاً) يُحسب من القاعدة."""
    value = getattr(instance, annotation, None)
    return money(value if value is not None else fallback())


class StudentFeeSerializer(ScopedFKMixin, serializers.ModelSerializer):
    student_name = serializers.CharField(source='enrollment.student.full_name', read_only=True)
    student_code = serializers.CharField(source='enrollment.student.code', read_only=True)
    class_label = serializers.CharField(source='enrollment.school_class.label', read_only=True)
    payable = serializers.SerializerMethodField()
    paid = serializers.SerializerMethodField()
    balance = serializers.SerializerMethodField()
    status = serializers.SerializerMethodField()
    status_label = serializers.SerializerMethodField()

    class Meta:
        model = StudentFee
        fields = ('id', 'enrollment', 'student_name', 'student_code', 'class_label',
                  'total_amount', 'discount', 'payable', 'paid', 'balance', 'status',
                  'status_label', 'note', 'is_archived')
        read_only_fields = ('id', 'student_name', 'student_code', 'class_label', 'is_archived')

    def _parts(self, fee):
        payable = money(fee.payable)
        paid = _derived(fee, 'paid_total', fee.collected)
        overdue = getattr(fee, 'has_overdue', None)
        if overdue is None:
            overdue = fee.has_overdue_installment()
        return payable, paid, bool(overdue)

    def get_payable(self, fee):
        return str(self._parts(fee)[0])

    def get_paid(self, fee):
        return str(self._parts(fee)[1])

    def get_balance(self, fee):
        payable, paid, _ = self._parts(fee)
        return str(max(payable - paid, Decimal('0')))

    def get_status(self, fee):
        payable, paid, overdue = self._parts(fee)
        return fee_status(payable, paid, overdue)

    def get_status_label(self, fee):
        return STATUS_LABELS[self.get_status(fee)]

    def validate(self, attrs):
        enrollment = attrs.get('enrollment') or getattr(self.instance, 'enrollment', None)
        if enrollment:
            qs = StudentFee.objects.filter(enrollment=enrollment)
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError({'enrollment': 'لهذا الانتساب رسوم قائمة.'})

        total = money(attrs['total_amount']) if 'total_amount' in attrs else money(
            getattr(self.instance, 'total_amount', 0))
        discount = money(attrs['discount']) if 'discount' in attrs else money(
            getattr(self.instance, 'discount', 0))
        if discount > total:
            raise serializers.ValidationError({'discount': 'الخصم أكبر من المبلغ الإجمالي.'})
        if total <= 0:
            raise serializers.ValidationError({'total_amount': 'المبلغ الإجمالي يجب أن يكون أكبر من صفر.'})
        return attrs

    def create(self, validated_data):
        validated_data['school'] = self.context['request'].school
        return super().create(validated_data)


class InstallmentSerializer(ScopedFKMixin, serializers.ModelSerializer):
    student_name = serializers.CharField(source='fee.enrollment.student.full_name',
                                         read_only=True)
    student_code = serializers.CharField(source='fee.enrollment.student.code', read_only=True)
    paid = serializers.SerializerMethodField()
    balance = serializers.SerializerMethodField()
    status = serializers.SerializerMethodField()
    status_label = serializers.SerializerMethodField()

    class Meta:
        model = Installment
        fields = ('id', 'fee', 'student_name', 'student_code', 'sequence', 'due_date',
                  'amount', 'paid', 'balance', 'status', 'status_label', 'note')
        read_only_fields = ('id', 'student_name', 'student_code')

    def get_paid(self, installment):
        return str(_derived(installment, 'paid_total', installment.paid))

    def get_balance(self, installment):
        return str(max(money(installment.amount) - _derived(installment, 'paid_total',
                                                            installment.paid), Decimal('0')))

    def get_status(self, installment):
        return installment_status(money(installment.amount),
                                  _derived(installment, 'paid_total', installment.paid),
                                  installment.due_date)

    def get_status_label(self, installment):
        return STATUS_LABELS[self.get_status(installment)]

    def validate(self, attrs):
        fee = attrs.get('fee') or getattr(self.instance, 'fee', None)
        if fee is None:
            return attrs
        amount = money(attrs['amount']) if 'amount' in attrs else money(
            getattr(self.instance, 'amount', 0))
        if amount <= 0:
            raise serializers.ValidationError({'amount': 'قيمة القسط يجب أن تكون أكبر من صفر.'})

        others = Installment.objects.filter(fee=fee, is_archived=False)
        if self.instance:
            others = others.exclude(pk=self.instance.pk)
        committed = money(sum((row['amount'] for row in
                               others.values('amount')), Decimal('0')))
        remaining = fee.payable - committed
        if amount > remaining:
            raise serializers.ValidationError({
                'amount': f'مجموع الأقساط يتجاوز المستحق — المتاح {money(remaining)}.'})

        sequence = attrs.get('sequence') or getattr(self.instance, 'sequence', None)
        if sequence:
            dup = Installment.objects.filter(fee=fee, sequence=sequence, is_archived=False)
            if self.instance:
                dup = dup.exclude(pk=self.instance.pk)
            if dup.exists():
                raise serializers.ValidationError({'sequence': 'هذا الترتيب مستخدم في هذه الرسوم.'})
        return attrs

    def create(self, validated_data):
        validated_data['school'] = self.context['request'].school
        return super().create(validated_data)


class PaymentSerializer(ScopedFKMixin, serializers.ModelSerializer):
    student_name = serializers.CharField(source='installment.fee.enrollment.student.full_name',
                                         read_only=True)
    student_code = serializers.CharField(source='installment.fee.enrollment.student.code',
                                         read_only=True)
    installment_amount = serializers.SerializerMethodField()
    method_label = serializers.CharField(source='get_method_display', read_only=True)

    class Meta:
        model = Payment
        fields = ('id', 'installment', 'student_name', 'student_code', 'installment_amount',
                  'amount', 'method', 'method_label', 'paid_on', 'receipt_no', 'is_voided',
                  'void_reason')
        read_only_fields = ('id', 'student_name', 'student_code', 'installment_amount',
                            'method_label', 'is_voided', 'void_reason')
        # يُلغى مولّد UniqueTogetherValidator: رسالة validate() بالعربية على الحقل الصحيح
        validators = []

    def get_installment_amount(self, payment):
        return str(money(payment.installment.amount))

    def validate(self, attrs):
        school = self.context['request'].school
        installment = attrs.get('installment') or getattr(self.instance, 'installment', None)
        if installment is None:
            return attrs

        if self.instance is not None:
            raise serializers.ValidationError(
                {'detail': 'الدفعَة لا تُعدَّل — ألغِها وسجّل دفعَة جديدة مكانها.'})

        amount = money(attrs['amount'])
        paid_on = attrs.get('paid_on')
        if paid_on and paid_on > timezone.localdate():
            raise serializers.ValidationError({'paid_on': 'لا يُسجَّل دفع في تاريخ مستقبلي.'})

        receipt = attrs.get('receipt_no')
        if receipt and Payment.objects.filter(school=school, receipt_no=receipt).exists():
            raise serializers.ValidationError({'receipt_no': 'رقم الإيصال مستخدم في هذه المدرسة.'})

        # الفحص النهائي تحت قفل الصف في create: الدفعان المتزامنان كانا يقرآن
        # نفس "already" قبل الكتابة فيمرّان معاً ويتجاوزان المستحق
        return attrs

    def create(self, validated_data):
        validated_data['school'] = self.context['request'].school
        installment = validated_data['installment']
        amount = money(validated_data['amount'])
        with transaction.atomic():
            locked = Installment.objects.select_for_update().get(pk=installment.pk)
            already = money(locked.paid())
            if already + amount > money(locked.amount):
                raise serializers.ValidationError({
                    'amount': f'الدفع يتجاوز رصيد القسط — المتبقّي {money(locked.amount - already)}.'})
            return super().create(validated_data)


class PaymentVoidSerializer(serializers.Serializer):
    """سبب الإلغاء إلزامي — سجل المال لا يُمحى بلا أثر يُذكر."""

    reason = serializers.CharField(max_length=255, error_messages={
        'blank': 'سبب الإلغاء مطلوب لحذف الدفعة من الحساب.'})


class ExpenseSerializer(ScopedFKMixin, serializers.ModelSerializer):
    class Meta:
        model = Expense
        fields = ('id', 'category', 'amount', 'spent_on', 'note', 'is_archived')
        read_only_fields = ('id', 'is_archived')

    def validate_amount(self, value):
        if money(value) <= 0:
            raise serializers.ValidationError('قيمة المصروف يجب أن تكون أكبر من صفر.')
        return value

    def validate_spent_on(self, value):
        if value and value > timezone.localdate():
            raise serializers.ValidationError('لا يُسجَّل مصروف بتاريخ مستقبلي.')
        return value

    def create(self, validated_data):
        validated_data['school'] = self.context['request'].school
        return super().create(validated_data)


class FeeBulkGenerateSerializer(serializers.Serializer):
    """دفعة توليد رسوم لفصل كامل — المبلغ والتقسيم يُفحصان مرة واحدة لا طالبة طالبة."""

    total_amount = serializers.DecimalField(max_digits=13, decimal_places=2)
    discount = serializers.DecimalField(max_digits=13, decimal_places=2,
                                        required=False, default=Decimal('0'))
    school_class = serializers.IntegerField(required=False, allow_null=True)
    academic_year = serializers.IntegerField(required=False, allow_null=True)
    installment_count = serializers.IntegerField(required=False, default=1,
                                                 min_value=1, max_value=12)
    interval_days = serializers.IntegerField(required=False, default=30,
                                             min_value=1, max_value=120)

    def validate_total_amount(self, value):
        if money(value) <= 0:
            raise serializers.ValidationError('المبلغ الإجمالي يجب أن يكون أكبر من صفر.')
        return value

    def validate(self, attrs):
        school = self.context['request'].school
        total = money(attrs['total_amount'])
        discount = money(attrs.get('discount', 0))
        if discount > total:
            raise serializers.ValidationError({'discount': 'الخصم أكبر من المبلغ الإجمالي.'})
        payable = total - discount
        count = attrs.get('installment_count') or 1
        if payable < Decimal('0.01') * count:
            raise serializers.ValidationError({
                'installment_count': f'المستحق {payable} لا يتقسّم إلى {count} أقساط موجبة.'})

        if attrs.get('school_class'):
            from schoolx.academics.models import SchoolClass
            if not SchoolClass.objects.filter(pk=attrs['school_class'], school=school,
                                              is_archived=False).exists():
                raise serializers.ValidationError(
                    {'school_class': 'الصف لا يتبع المدرسة الحالية أو هو مؤرشف.'})

        from schoolx.schools.models import AcademicYear
        if attrs.get('academic_year'):
            year = AcademicYear.objects.filter(pk=attrs['academic_year'],
                                               school=school).first()
            if year is None:
                raise serializers.ValidationError(
                    {'academic_year': 'السنة لا تتبع المدرسة الحالية.'})
        else:
            year = (AcademicYear.objects.filter(school=school,
                                                status=AcademicYear.Status.ACTIVE)
                    .order_by('-start_date').first())
            if year is None:
                raise serializers.ValidationError(
                    {'academic_year': 'لا سنة جارية للمدرسة — حدّد سنة صراحة.'})
        attrs['year'] = year
        attrs['payable'] = payable
        return attrs
