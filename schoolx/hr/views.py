"""نقاط نهاية الموارد البشرية."""
from django.db.models import Q

from schoolx.common.exceptions import DataConflict
from schoolx.common.queryparams import date_param, int_param
from schoolx.common.views import SchoolScopedModelViewSet
from schoolx.hr.models import AttendanceLog, LeaveRequest, PayrollEntry, PayrollRun, StaffProfile
from schoolx.hr.serializers import (AttendanceLogSerializer, LeaveRequestSerializer,
                                PayrollEntrySerializer, PayrollRunSerializer,
                                StaffProfileSerializer)


class StaffProfileViewSet(SchoolScopedModelViewSet):
    """الملفات الوظيفية — المعلمون منهم تحديداً kind=teacher."""

    queryset = StaffProfile.objects.select_related('subject')
    serializer_class = StaffProfileSerializer
    read_permission = 'sx_hr.view'
    write_permission = 'sx_hr.manage'

    def filter_queryset(self, queryset):
        params = self.request.query_params
        search = params.get('search')
        if search:
            queryset = queryset.filter(Q(full_name__icontains=search)
                                       | Q(code__icontains=search)
                                       | Q(email__icontains=search))
        for field in ('kind', 'status'):
            value = params.get(field)
            if value:
                queryset = queryset.filter(**{field: value})
        subject = int_param(params, 'subject')
        if subject is not None:
            queryset = queryset.filter(subject_id=subject)
        return queryset


class LeaveRequestViewSet(SchoolScopedModelViewSet):
    queryset = LeaveRequest.objects.select_related('staff', 'decided_by')
    serializer_class = LeaveRequestSerializer
    read_permission = 'sx_hr.view'
    write_permission = 'sx_hr.manage'

    def filter_queryset(self, queryset):
        params = self.request.query_params
        for field in ('decision', 'kind'):
            value = params.get(field)
            if value:
                queryset = queryset.filter(**{field: value})
        staff = int_param(params, 'staff')
        if staff is not None:
            queryset = queryset.filter(staff_id=staff)
        return queryset

    def extra_update_fields(self, serializer):
        """قرار الإجازة يُنسَب لمن اتّخذه على الخادم، لا لما أرسلته الواجهة."""
        if 'decision' in self.request.data:
            return {'decided_by': self.request.user}
        return {}


class PayrollRunViewSet(SchoolScopedModelViewSet):
    queryset = PayrollRun.objects.prefetch_related('entries__staff')
    serializer_class = PayrollRunSerializer
    read_permission = 'sx_finance.view'
    write_permission = 'sx_finance.manage'

    def filter_queryset(self, queryset):
        params = self.request.query_params
        period = date_param(params, 'period')
        if period is not None:
            queryset = queryset.filter(period=period)
        status_ = params.get('status')
        if status_:
            queryset = queryset.filter(status=status_)
        return queryset


class PayrollEntryViewSet(SchoolScopedModelViewSet):
    queryset = PayrollEntry.objects.select_related('staff', 'payroll')
    serializer_class = PayrollEntrySerializer
    read_permission = 'sx_finance.view'
    write_permission = 'sx_finance.manage'

    def filter_queryset(self, queryset):
        params = self.request.query_params
        for field, lookup in (('payroll', 'payroll_id'), ('staff', 'staff_id')):
            value = int_param(params, field)
            if value is not None:
                queryset = queryset.filter(**{lookup: value})
        return queryset

    def perform_destroy(self, instance):
        """سطر من مسير مدفوع لا يُمحى — الحذف بعد الصرف يُسكِت أثراً مالياً قائماً."""
        if instance.payroll.status == PayrollRun.Status.PAID:
            raise DataConflict('لا تُمحى أسطر مسير مدفوع؛ ألغِ المسير وأنشئ تصحيحياً.')
        super().perform_destroy(instance)


class AttendanceLogViewSet(SchoolScopedModelViewSet):
    queryset = AttendanceLog.objects.select_related('staff')
    serializer_class = AttendanceLogSerializer
    read_permission = 'sx_hr.view'
    write_permission = 'sx_hr.manage'

    def filter_queryset(self, queryset):
        params = self.request.query_params
        status_ = params.get('status')
        if status_:
            queryset = queryset.filter(status=status_)
        staff = int_param(params, 'staff')
        if staff is not None:
            queryset = queryset.filter(staff_id=staff)
        date_from, date_to = date_param(params, 'from'), date_param(params, 'to')
        if date_from is not None:
            queryset = queryset.filter(date__gte=date_from)
        if date_to is not None:
            queryset = queryset.filter(date__lte=date_to)
        return queryset
