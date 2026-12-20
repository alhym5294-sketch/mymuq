"""مسلسّلات الموارد البشرية: الملفات الوظيفية والإجازات والرواتب والحضور الوظيفي."""
from rest_framework import serializers

from schoolx.common.serializers import ScopedFKMixin
from schoolx.hr.models import (AttendanceLog, LeaveRequest, PayrollEntry, PayrollRun,
                            StaffProfile)


class StaffProfileSerializer(ScopedFKMixin, serializers.ModelSerializer):
    subject_name = serializers.CharField(source='subject.name', read_only=True)
    kind_label = serializers.CharField(source='get_kind_display', read_only=True)
    status_label = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = StaffProfile
        fields = ('id', 'code', 'full_name', 'kind', 'kind_label', 'subject', 'subject_name',
                  'phone', 'email', 'status', 'status_label', 'hired_on', 'base_salary',
                  'max_weekly_periods', 'is_archived')
        read_only_fields = ('id', 'kind_label', 'status_label', 'subject_name')

    def validate_code(self, value):
        qs = StaffProfile.objects.filter(code=value, school=self.context['request'].school)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError('الرقم الوظيفي مستخدم في هذه المدرسة.')
        return value

    def validate_email(self, value):
        if not value:
            return value
        qs = StaffProfile.objects.filter(email=value, school=self.context['request'].school)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError('البريد مسجّل لموظف آخر في هذه المدرسة.')
        return value

    def validate_subject(self, value):
        if value and value.school_id != self.context['request'].school.pk:
            raise serializers.ValidationError('المادة لا تتبع المدرسة الحالية.')
        return value


class LeaveRequestSerializer(ScopedFKMixin, serializers.ModelSerializer):
    staff_name = serializers.CharField(source='staff.full_name', read_only=True)

    class Meta:
        model = LeaveRequest
        fields = ('id', 'staff', 'staff_name', 'kind', 'start_date', 'end_date', 'days',
                  'reason', 'decision', 'decided_by')
        read_only_fields = ('id', 'staff_name', 'decided_by')

    def validate(self, attrs):
        staff = attrs.get('staff') or getattr(self.instance, 'staff', None)
        if staff and staff.school_id != self.context['request'].school.pk:
            raise serializers.ValidationError({'staff': 'الموظف لا يتبع المدرسة الحالية.'})

        start = attrs.get('start_date') or getattr(self.instance, 'start_date', None)
        end = attrs.get('end_date') or getattr(self.instance, 'end_date', None)
        days = attrs.get('days') or getattr(self.instance, 'days', None)
        if start and end and end < start:
            raise serializers.ValidationError({'end_date': 'النهاية قبل البداية.'})
        if start and end and days:
            from datetime import date
            expected = (end - start).days + 1
            if days != expected:
                raise serializers.ValidationError({'days': f'عدد الأيام يجب أن يكون {expected}.'})

        decision = attrs.get('decision') or getattr(self.instance, 'decision',
                                                    LeaveRequest.Decision.PENDING)
        if staff and start and end and decision == LeaveRequest.Decision.APPROVED:
            # موظف واحد لا يجوز أن يجمع إجازتين معتمدتين متداخلتين — التداخل يُكتشف عند الاعتماد
            overlap = LeaveRequest.objects.filter(
                staff=staff, decision=LeaveRequest.Decision.APPROVED, is_archived=False,
                start_date__lte=end, end_date__gte=start)
            if self.instance:
                overlap = overlap.exclude(pk=self.instance.pk)
            if overlap.exists():
                raise serializers.ValidationError(
                    {'start_date': 'تتداخل مع إجازة معتمدة قائمة لنفس الموظف.'})
        return attrs

    def create(self, validated_data):
        # قرار آتٍ مع الإنشاء يُنسب لصاحبه على الخادم، لا يبقى decided_by فارغاً
        if validated_data.get('decision') in (LeaveRequest.Decision.APPROVED,
                                              LeaveRequest.Decision.REJECTED):
            validated_data['decided_by'] = self.context['request'].user
        return super().create(validated_data)


class PayrollEntrySerializer(ScopedFKMixin, serializers.ModelSerializer):
    staff_name = serializers.CharField(source='staff.full_name', read_only=True)
    # الصافي يُحسب على الخادم دائماً: قبوله من جسم الطلب يعني راتباً وهمياً بمبلغ يختاره العميل
    net_salary = serializers.DecimalField(max_digits=12, decimal_places=2, required=False,
                                          read_only=True)

    class Meta:
        model = PayrollEntry
        fields = ('id', 'payroll', 'staff', 'staff_name', 'basic_salary', 'allowances',
                  'deductions', 'net_salary')
        read_only_fields = ('id', 'staff_name')

    def validate(self, attrs):
        # attrs.get مع قيمة افتراضية، لا `or`: تمرير 0 للبدلات كان يسقط
        # على القيمة القديمة فيستحيل تصفير بدل أو خصم
        basic = attrs.get('basic_salary', getattr(self.instance, 'basic_salary', 0) or 0)
        allow = attrs.get('allowances', getattr(self.instance, 'allowances', 0) or 0)
        deduct = attrs.get('deductions', getattr(self.instance, 'deductions', 0) or 0)
        if basic < 0 or allow < 0 or deduct < 0:
            raise serializers.ValidationError('الأساسي والبدلات والخصومات لا تكون سالبة.')
        net = basic + allow - deduct
        if net < 0:
            raise serializers.ValidationError({'net_salary': 'الصافي لا يكون سالباً.'})
        attrs['net_salary'] = net

        staff = attrs.get('staff') or getattr(self.instance, 'staff', None)
        payroll = attrs.get('payroll') or getattr(self.instance, 'payroll', None)
        school = self.context['request'].school
        for obj, label in ((staff, 'الموظف'), (payroll, 'المسير')):
            if obj and obj.school_id != school.pk:
                raise serializers.ValidationError({label: 'لا يتبع المدرسة الحالية.'})
        if staff is not None and basic > (staff.base_salary or 0):
            raise serializers.ValidationError(
                {'basic_salary': f'الأساسي أعلى من الراتب الوظيفي المسجل ({staff.base_salary}).'})
        if payroll is not None and payroll.status == PayrollRun.Status.PAID:
            raise serializers.ValidationError(
                {'payroll': 'المسير مدفوع — لا تُعدَّل أسطره بعد الصرف؛ ألغِه وأنشئ مسيراً تصحيحياً.'})
        return attrs


class PayrollRunSerializer(ScopedFKMixin, serializers.ModelSerializer):
    entries = PayrollEntrySerializer(many=True, read_only=True)
    total_net = serializers.SerializerMethodField()

    class Meta:
        model = PayrollRun
        fields = ('id', 'period', 'status', 'processed_on', 'entries', 'total_net')
        read_only_fields = ('id', 'processed_on', 'entries', 'total_net')

    def get_total_net(self, payroll):
        # الأسطر المؤرشفة (الحذف soft) لا تُحسب — كانت تُضخّم إجمالي المسير
        return sum(entry.net_salary for entry in payroll.entries.filter(is_archived=False))

    def validate_period(self, value):
        qs = PayrollRun.objects.filter(period=value, school=self.context['request'].school)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError('لهذه الشهر مسير قائم في هذه المدرسة.')
        return value


class AttendanceLogSerializer(ScopedFKMixin, serializers.ModelSerializer):
    staff_name = serializers.CharField(source='staff.full_name', read_only=True)

    class Meta:
        model = AttendanceLog
        fields = ('id', 'staff', 'staff_name', 'date', 'status', 'note')
        read_only_fields = ('id', 'staff_name')
        # يُلغى مولّد UniqueTogetherValidator التلقائي: رسالة validate() تُصيب حقل التاريخ
        # بالعربية، أما رسالة Django العامة فتظهر تحت non_field_errors ولا تفيد المستخدم.
        validators = []

    def validate(self, attrs):
        staff = attrs.get('staff') or getattr(self.instance, 'staff', None)
        date = attrs.get('date') or getattr(self.instance, 'date', None)
        if staff and staff.school_id != self.context['request'].school.pk:
            raise serializers.ValidationError({'staff': 'الموظف لا يتبع المدرسة الحالية.'})
        if staff and date:
            qs = AttendanceLog.objects.filter(staff=staff, date=date)
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError({'date': 'حضور هذا الموظف مسجّل لهذا اليوم.'})
        return attrs
