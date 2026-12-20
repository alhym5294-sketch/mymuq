"""نقاط نهاية النقل والمكتبة والمخزون والمرافق والمقاصف والأرشيف.

كل نقطة تنطبق عليها SchoolScopedModelViewSet: نطاق request.school مفروض
استعلاماً وفحصاً، والكتابة ترمز صلاحية unit.manage على الخادم.
"""
from django.db import transaction
from django.db.models import Count, F, Q
from django.utils import timezone
from rest_framework.decorators import action
from rest_framework.response import Response

from schoolx.common.exceptions import DataConflict
from schoolx.common.queryparams import date_param, int_param
from schoolx.common.views import SchoolScopedModelViewSet
from schoolx.operations import models
from schoolx.operations.serializers import (ArchiveDocumentSerializer, BookCopySerializer,
                                         BookSerializer, BusSerializer,
                                         CafeteriaSaleSerializer, DriverSerializer,
                                         FacilityBookingSerializer, FacilitySerializer,
                                         InventoryItemSerializer, LoanSerializer,
                                         MealSerializer, ResourceBookingSerializer,
                                         ResourceSerializer, RouteSerializer,
                                         SaleItemSerializer, SchoolTripSerializer,
                                         StoreProductSerializer, StoreSaleSerializer,
                                         StockMovementSerializer, StopSerializer,
                                         StudentRouteSerializer, TransportAlertSerializer,
                                         TripEnrollmentSerializer, VehicleSerializer)


class OpsViewSetMixin:
    """فلترة ?field= المشتركة ونطاق تاريخ ?from/?to عبر date_field لكل نقطة."""

    date_field = 'created_at'

    def _filter_fields(self, queryset, params, *fields):
        for field in fields:
            value = params.get(field)
            if not value:
                continue
            # تمرير نص لحقل رقمي أو علاقة يولّد 500 على PostgreSQL — الفحص هنا centrally
            dbfield = _meta_field(queryset.model, field)
            if dbfield is not None:
                if dbfield.is_relation or dbfield.get_internal_type() in NUMERIC_FIELD_TYPES:
                    value = int_param(params, field)
                    if value is None:
                        continue
            queryset = queryset.filter(**{field: value})
        return queryset

    def _date_range(self, queryset, params):
        date_from, date_to = date_param(params, 'from'), date_param(params, 'to')
        if date_from is not None:
            queryset = queryset.filter(**{self.date_field + '__gte': date_from})
        if date_to is not None:
            queryset = queryset.filter(**{self.date_field + '__lte': date_to})
        return queryset


NUMERIC_FIELD_TYPES = frozenset({
    'AutoField', 'BigAutoField', 'SmallAutoField', 'IntegerField', 'BigIntegerField',
    'SmallIntegerField', 'PositiveIntegerField', 'PositiveSmallIntegerField',
    'PositiveBigIntegerField', 'DecimalField', 'FloatField',
})


def _meta_field(model, name):
    from django.core.exceptions import FieldDoesNotExist
    try:
        return model._meta.get_field(name)
    except FieldDoesNotExist:
        return None


class BusViewSet(OpsViewSetMixin, SchoolScopedModelViewSet):
    queryset = models.Bus.objects.all()
    serializer_class = BusSerializer
    read_permission = 'transport.view'
    write_permission = 'transport.manage'
    date_field = 'service_due_on'

    def filter_queryset(self, queryset):
        params = self.request.query_params
        queryset = self._filter_fields(queryset, params, 'status', 'fuel_type')
        if params.get('service_overdue') == 'true':
            queryset = queryset.filter(service_due_on__lt=timezone.localdate())
        return queryset


class DriverViewSet(OpsViewSetMixin, SchoolScopedModelViewSet):
    queryset = models.Driver.objects.select_related('staff')
    serializer_class = DriverSerializer
    read_permission = 'transport.view'
    write_permission = 'transport.manage'

    def filter_queryset(self, queryset):
        params = self.request.query_params
        queryset = self._filter_fields(queryset, params, 'status')
        if params.get('license_expired') == 'true':
            queryset = queryset.filter(license_expiry__lt=timezone.localdate())
        return queryset


class RouteViewSet(OpsViewSetMixin, SchoolScopedModelViewSet):
    """خطوط النقل — العدّادات في المسلسل تُقرأ من دوال النموذج، بلا جمع إضافي."""

    queryset = models.Route.objects.select_related('bus', 'driver')
    serializer_class = RouteSerializer
    read_permission = 'transport.view'
    write_permission = 'transport.manage'

    def filter_queryset(self, queryset):
        return self._filter_fields(queryset, self.request.query_params, 'status', 'bus', 'driver')


class StopViewSet(OpsViewSetMixin, SchoolScopedModelViewSet):
    """المواقف — لا حقل school فيها، النطاق عبر خطها (route__school)."""

    queryset = models.Stop.objects.select_related('route')
    serializer_class = StopSerializer
    read_permission = 'transport.view'
    write_permission = 'transport.manage'
    scope_field = 'route__school'

    def perform_create(self, serializer):
        # school ليست حقلاً هنا — النطاق يُفرض عبر route في المسلسل وget_queryset
        serializer.save()

    def perform_update(self, serializer):
        serializer.save()

    def filter_queryset(self, queryset):
        return self._filter_fields(queryset, self.request.query_params, 'route')


class TransportAlertViewSet(OpsViewSetMixin, SchoolScopedModelViewSet):
    queryset = models.TransportAlert.objects.select_related('bus', 'route', 'stop')
    serializer_class = TransportAlertSerializer
    read_permission = 'transport.view'
    write_permission = 'transport.manage'

    def filter_queryset(self, queryset):
        return self._filter_fields(queryset, self.request.query_params,
                                   'status', 'kind', 'bus', 'route')

    @action(detail=True, methods=['post'])
    def send(self, request, pk=None):
        """إرسال التنبيه — الوقت من الخادم، والحالة الانتقالية لا تُعاد مرتين."""
        alert = self.get_object()
        with transaction.atomic():
            alert = models.TransportAlert.objects.select_for_update().get(pk=alert.pk)
            if alert.status != models.TransportAlert.Status.PENDING:
                raise DataConflict('هذا التنبيه مُرسل سابقاً.')
            alert.status = models.TransportAlert.Status.SENT
            alert.sent_at = timezone.now()
            alert.save(update_fields=['status', 'sent_at', 'updated_at'])
        return Response(self.get_serializer(alert).data)


class StudentRouteViewSet(OpsViewSetMixin, SchoolScopedModelViewSet):
    queryset = models.StudentRoute.objects.select_related('student', 'route', 'stop')
    serializer_class = StudentRouteSerializer
    read_permission = 'transport.view'
    write_permission = 'transport.manage'

    def filter_queryset(self, queryset):
        return self._filter_fields(queryset, self.request.query_params,
                                   'route', 'stop', 'student')


class BookViewSet(OpsViewSetMixin, SchoolScopedModelViewSet):
    """عناوين المكتبة — النسخ تُجمَّع متاحة/إجمالاً في استعلام واحد لكل صفحة."""

    queryset = models.Book.objects.all()
    serializer_class = BookSerializer
    read_permission = 'library.view'
    write_permission = 'library.manage'

    def get_queryset(self):
        return (super().get_queryset()
                .annotate(total_copies=Count('copies'),
                          available_copies=Count('copies', filter=Q(
                              copies__status=models.BookCopy.Status.AVAILABLE))))

    def filter_queryset(self, queryset):
        params = self.request.query_params
        queryset = self._filter_fields(queryset, params, 'category', 'language', 'format', 'shelf')
        if params.get('search'):
            s = params['search']
            queryset = queryset.filter(Q(title__icontains=s) | Q(author__icontains=s)
                                       | Q(isbn__icontains=s))
        return queryset


class BookCopyViewSet(OpsViewSetMixin, SchoolScopedModelViewSet):
    queryset = models.BookCopy.objects.select_related('book')
    serializer_class = BookCopySerializer
    read_permission = 'library.view'
    write_permission = 'library.manage'

    def filter_queryset(self, queryset):
        return self._filter_fields(queryset, self.request.query_params,
                                   'book', 'status', 'condition')


class LoanViewSet(OpsViewSetMixin, SchoolScopedModelViewSet):
    """الإعارات — الافتتاح عبر المسلسل، والتسليم يُغلق بتاريخ من الخادم."""

    queryset = models.Loan.objects.select_related('copy__book', 'enrollment__student', 'staff')
    serializer_class = LoanSerializer
    read_permission = 'library.view'
    write_permission = 'library.manage'

    def filter_queryset(self, queryset):
        params = self.request.query_params
        queryset = self._filter_fields(queryset, params,
                                       'borrower_type', 'copy', 'enrollment', 'staff')
        state = params.get('state')
        if state == 'open':
            queryset = queryset.filter(returned_on__isnull=True)
        elif state == 'closed':
            queryset = queryset.filter(returned_on__isnull=False)
        elif state == 'overdue':
            queryset = queryset.filter(returned_on__isnull=True, due_date__lt=timezone.localdate())
        return queryset

    @action(detail=True, methods=['post'])
    def close(self, request, pk=None):
        """تسليم النسخة — قفل الصف يمنع تسليمين متزامنين يحرّران النسخة مرتين."""
        loan = self.get_object()
        if not loan.is_open:
            raise DataConflict('هذه الإعارة مُغلقة سابقاً.')
        with transaction.atomic():
            loan = models.Loan.objects.select_for_update().get(pk=loan.pk)
            if not loan.is_open:
                raise DataConflict('هذه الإعارة مُغلقة سابقاً.')
            copy = models.BookCopy.objects.select_for_update().get(pk=loan.copy_id)
            loan.returned_on = timezone.localdate()
            loan.save(update_fields=['returned_on', 'updated_at'])
            # مفقودة/قيد الترميم تبقى على حالتها — التسليم يعيد المتاحة فقط
            if copy.status == models.BookCopy.Status.BORROWED:
                copy.status = models.BookCopy.Status.AVAILABLE
                copy.save(update_fields=['status', 'updated_at'])
        return Response(self.get_serializer(loan).data)


class InventoryItemViewSet(OpsViewSetMixin, SchoolScopedModelViewSet):
    """الأصناف — الكمية لا تتحرر يدوياً؛ الحركات (StockMovement) هي المصدر."""

    queryset = models.InventoryItem.objects.all()
    serializer_class = InventoryItemSerializer
    read_permission = 'inventory.view'
    write_permission = 'inventory.manage'

    def filter_queryset(self, queryset):
        params = self.request.query_params
        queryset = self._filter_fields(queryset, params, 'category')
        if params.get('search'):
            s = params['search']
            queryset = queryset.filter(Q(name__icontains=s) | Q(sku__icontains=s)
                                       | Q(supplier__icontains=s))
        # الحالة مشتقة من حقلين، فلا تُفلتر إلا استعلاماً — التصفية بعد الترقيم تُظهر أرقاماً كاذبة
        stock = params.get('stock')
        if stock == 'out':
            queryset = queryset.filter(quantity=0)
        elif stock == 'low':
            queryset = queryset.filter(quantity__gt=0, quantity__lte=F('reorder_point'))
        elif stock == 'normal':
            queryset = queryset.filter(quantity__gt=F('reorder_point'))
        return queryset


class StockMovementViewSet(OpsViewSetMixin, SchoolScopedModelViewSet):
    queryset = models.StockMovement.objects.select_related('item')
    serializer_class = StockMovementSerializer
    read_permission = 'inventory.view'
    write_permission = 'inventory.manage'
    date_field = 'moved_on'
    # الحركة سجل مالي/مخزني لا يُعدَّل ولا يُمحى — الوارد والصادر والتصحيح فقط
    http_method_names = ['get', 'post', 'head', 'options']

    def filter_queryset(self, queryset):
        params = self.request.query_params
        queryset = self._filter_fields(queryset, params, 'item', 'kind')
        return self._date_range(queryset, params)


class FacilityViewSet(OpsViewSetMixin, SchoolScopedModelViewSet):
    queryset = models.Facility.objects.select_related('supervisor')
    serializer_class = FacilitySerializer
    read_permission = 'facilities.view'
    write_permission = 'facilities.manage'

    def filter_queryset(self, queryset):
        return self._filter_fields(queryset, self.request.query_params, 'kind', 'status')


class FacilityBookingViewSet(OpsViewSetMixin, SchoolScopedModelViewSet):
    queryset = models.FacilityBooking.objects.select_related('facility', 'booked_by')
    serializer_class = FacilityBookingSerializer
    read_permission = 'facilities.view'
    write_permission = 'facilities.manage'
    date_field = 'date'

    def filter_queryset(self, queryset):
        params = self.request.query_params
        queryset = self._filter_fields(queryset, params, 'facility', 'status')
        return self._date_range(queryset, params)


class MealViewSet(OpsViewSetMixin, SchoolScopedModelViewSet):
    queryset = models.Meal.objects.all()
    serializer_class = MealSerializer
    read_permission = 'cafeteria.view'
    write_permission = 'cafeteria.manage'

    def filter_queryset(self, queryset):
        return self._filter_fields(queryset, self.request.query_params,
                                   'category', 'special_diet', 'is_active')


class CafeteriaSaleViewSet(OpsViewSetMixin, SchoolScopedModelViewSet):
    queryset = models.CafeteriaSale.objects.select_related('meal', 'student')
    serializer_class = CafeteriaSaleSerializer
    read_permission = 'cafeteria.view'
    write_permission = 'cafeteria.manage'
    date_field = 'sold_on'

    def filter_queryset(self, queryset):
        params = self.request.query_params
        queryset = self._filter_fields(queryset, params, 'meal', 'student')
        return self._date_range(queryset, params)


class ArchiveDocumentViewSet(OpsViewSetMixin, SchoolScopedModelViewSet):
    queryset = models.ArchiveDocument.objects.all()
    serializer_class = ArchiveDocumentSerializer
    read_permission = 'sx_comms.view'
    write_permission = 'sx_comms.manage'
    date_field = 'archived_on'

    def filter_queryset(self, queryset):
        params = self.request.query_params
        queryset = self._filter_fields(queryset, params, 'category', 'year')
        return self._date_range(queryset, params)


class ResourceViewSet(OpsViewSetMixin, SchoolScopedModelViewSet):
    """ViewSet للموارد المدرسية الشاملة."""
    queryset = models.Resource.objects.all()
    serializer_class = ResourceSerializer
    read_permission = 'facilities.view'
    write_permission = 'facilities.manage'

    def filter_queryset(self, queryset):
        params = self.request.query_params
        queryset = self._filter_fields(queryset, params, 'resource_type', 'status')
        if params.get('search'):
            s = params['search']
            queryset = queryset.filter(Q(name__icontains=s) | Q(description__icontains=s))
        return queryset


class ResourceBookingViewSet(OpsViewSetMixin, SchoolScopedModelViewSet):
    """ViewSet لحجوزات الموارد مع التكرار والتذكيرات."""
    queryset = models.ResourceBooking.objects.select_related('resource', 'booker')
    serializer_class = ResourceBookingSerializer
    read_permission = 'facilities.view'
    write_permission = 'facilities.manage'
    date_field = 'date'

    def filter_queryset(self, queryset):
        params = self.request.query_params
        queryset = self._filter_fields(queryset, params, 'resource', 'status', 'recurrence')
        if params.get('search'):
            s = params['search']
            queryset = queryset.filter(Q(purpose__icontains=s))
        return self._date_range(queryset, params)

    @action(detail=True, methods=['post'])
    def confirm(self, request, pk=None):
        """تأكيد الحجز."""
        booking = self.get_object()
        if booking.status != models.ResourceBooking.Status.PENDING:
            raise DataConflict('الحجز ليس في حالة انتظار.')
        booking.status = models.ResourceBooking.Status.CONFIRMED
        booking.save(update_fields=['status', 'updated_at'])
        return Response(self.get_serializer(booking).data)

    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """إلغاء الحجز."""
        booking = self.get_object()
        if booking.status == models.ResourceBooking.Status.CANCELLED:
            raise DataConflict('الحجز ملغي بالفعل.')
        if booking.status == models.ResourceBooking.Status.COMPLETED:
            raise DataConflict('لا يمكن إلغاء حجز مكتمل.')
        booking.status = models.ResourceBooking.Status.CANCELLED
        booking.save(update_fields=['status', 'updated_at'])
        return Response(self.get_serializer(booking).data)


class StoreProductViewSet(OpsViewSetMixin, SchoolScopedModelViewSet):
    queryset = models.StoreProduct.objects.all()
    serializer_class = StoreProductSerializer
    read_permission = 'inventory.view'
    write_permission = 'inventory.manage'

    def filter_queryset(self, queryset):
        params = self.request.query_params
        queryset = self._filter_fields(queryset, params, 'category')
        if params.get('active') == 'true':
            queryset = queryset.filter(is_active=True)
        return queryset


class StoreSaleViewSet(OpsViewSetMixin, SchoolScopedModelViewSet):
    queryset = models.StoreSale.objects.all()
    serializer_class = StoreSaleSerializer
    read_permission = 'inventory.view'
    write_permission = 'inventory.manage'
    date_field = 'created_at'

    def filter_queryset(self, queryset):
        params = self.request.query_params
        queryset = self._filter_fields(queryset, params, 'status', 'payment_method')
        return self._date_range(queryset, params)


class SchoolTripViewSet(OpsViewSetMixin, SchoolScopedModelViewSet):
    queryset = models.SchoolTrip.objects.all()
    serializer_class = SchoolTripSerializer
    read_permission = 'sx_operations.view'
    write_permission = 'sx_operations.manage'
    date_field = 'date'

    def filter_queryset(self, queryset):
        params = self.request.query_params
        queryset = self._filter_fields(queryset, params, 'category', 'status')
        return self._date_range(queryset, params)


class TripEnrollmentViewSet(OpsViewSetMixin, SchoolScopedModelViewSet):
    queryset = models.TripEnrollment.objects.all()
    serializer_class = TripEnrollmentSerializer
    read_permission = 'sx_operations.view'
    write_permission = 'sx_operations.manage'
    date_field = 'created_at'

    def filter_queryset(self, queryset):
        params = self.request.query_params
        queryset = self._filter_fields(queryset, params, 'status', 'payment_status')
        return self._date_range(queryset, params)


class VehicleViewSet(OpsViewSetMixin, SchoolScopedModelViewSet):
    queryset = models.Vehicle.objects.all()
    serializer_class = VehicleSerializer
    read_permission = 'sx_operations.view'
    write_permission = 'sx_operations.manage'

    def filter_queryset(self, queryset):
        params = self.request.query_params
        queryset = self._filter_fields(queryset, params, 'vehicle_type', 'status')
        return super().filter_queryset(queryset)
