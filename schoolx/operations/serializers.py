"""مسلسّلات النقل والمكتبة والمخزون والمرافق والمقاصف والأرشيف."""
import os

from django.db import transaction
from django.utils import timezone
from rest_framework import serializers

from schoolx.common.serializers import ScopedFKMixin
from schoolx.operations import models
from schoolx.students.models import iraq_phone_validator

KIND_PERMISSIONS = {
    'transport': 'transport',
    'library': 'library',
    'inventory': 'inventory',
    'facilities': 'facilities',
    'cafeteria': 'cafeteria',
    'archive': 'comms',
}


def _school(serializer):
    return serializer.context['request'].school


def _unique(serializer, model, field, value, label):
    """فردية الحقل داخل المدرسة — تُفحص على الخادم لرد 400 لا 500 عند التزاحم."""
    if value is None:
        return value
    qs = model.objects.filter(**{field: value, 'school': _school(serializer)},
                              is_archived=False)
    if serializer.instance is not None:
        qs = qs.exclude(pk=serializer.instance.pk)
    if qs.exists():
        raise serializers.ValidationError({field: f'{value} {label}.'})
    return value


class BusSerializer(ScopedFKMixin, serializers.ModelSerializer):
    service_overdue = serializers.BooleanField(read_only=True)

    class Meta:
        model = models.Bus
        fields = ('id', 'code', 'plate_number', 'model_name', 'year', 'capacity', 'status',
                  'gps_enabled', 'fuel_type', 'last_service_on', 'service_due_on',
                  'service_overdue')
        read_only_fields = ('id', 'service_overdue')

    def validate_code(self, value):
        return _unique(self, models.Bus, 'code', value, 'رمز حافلة مستخدم')

    def validate_capacity(self, value):
        if value and value > 120:
            raise serializers.ValidationError('سعة الحافلة لا تتجاوز 120 مقعداً.')
        return value


class DriverSerializer(ScopedFKMixin, serializers.ModelSerializer):
    license_expired = serializers.BooleanField(read_only=True)

    class Meta:
        model = models.Driver
        fields = ('id', 'full_name', 'phone', 'license_number', 'license_expiry', 'staff',
                  'status', 'experience_years', 'license_expired')
        read_only_fields = ('id', 'license_expired')

    def validate_phone(self, value):
        if value:
            iraq_phone_validator(value)
        return value


class StopSerializer(ScopedFKMixin, serializers.ModelSerializer):
    class Meta:
        model = models.Stop
        fields = ('id', 'route', 'name', 'sequence', 'arrival_time', 'latitude', 'longitude')
        read_only_fields = ('id',)

    def validate(self, attrs):
        route = attrs.get('route') or getattr(self.instance, 'route', None)
        sequence = attrs.get('sequence') or getattr(self.instance, 'sequence', None)
        if route and sequence:
            qs = models.Stop.objects.filter(route=route, sequence=sequence)
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError({'sequence': 'هذا الترتيب مستخدم في الخط.'})
        return attrs


class RouteSerializer(ScopedFKMixin, serializers.ModelSerializer):
    stop_count = serializers.IntegerField(read_only=True)
    rider_count = serializers.IntegerField(read_only=True)
    total_seats = serializers.IntegerField(read_only=True)
    stops = StopSerializer(many=True, read_only=True)

    class Meta:
        model = models.Route
        fields = ('id', 'name', 'bus', 'driver', 'start_time', 'end_time',
                  'morning_direction', 'evening_direction', 'distance_km', 'status',
                  'stop_count', 'rider_count', 'total_seats', 'stops')
        read_only_fields = ('id', 'stop_count', 'rider_count', 'total_seats', 'stops')

    def validate_name(self, value):
        return _unique(self, models.Route, 'name', value, 'اسم خط مستخدم')

    def validate(self, attrs):
        bus = attrs.get('bus') or getattr(self.instance, 'bus', None)
        driver = attrs.get('driver') or getattr(self.instance, 'driver', None)
        start = attrs.get('start_time') or getattr(self.instance, 'start_time', None)
        end = attrs.get('end_time') or getattr(self.instance, 'end_time', None)

        if bus and bus.status != models.Bus.Status.ACTIVE:
            raise serializers.ValidationError({'bus': 'الحافلة غير عاملة.'})
        if driver and driver.license_expired:
            raise serializers.ValidationError({'driver': 'رخصة السائق منتهية.'})
        if start and end and end <= start:
            raise serializers.ValidationError({'end_time': 'وقت العودة قبل الانطلاق.'})
        return attrs


class TransportAlertSerializer(ScopedFKMixin, serializers.ModelSerializer):
    class Meta:
        model = models.TransportAlert
        fields = ('id', 'bus', 'route', 'stop', 'kind', 'message', 'scheduled_at', 'status',
                  'sent_at', 'created_at')
        read_only_fields = ('id', 'sent_at', 'created_at')

    def validate(self, attrs):
        bus = attrs.get('bus') or getattr(self.instance, 'bus', None)
        route = attrs.get('route') or getattr(self.instance, 'route', None)
        stop = attrs.get('stop') or getattr(self.instance, 'stop', None)
        if route and bus and route.bus_id != bus.pk:
            raise serializers.ValidationError({'route': 'الخط لا يستخدم هذه الحافلة.'})
        if stop and route and stop.route_id != route.pk:
            raise serializers.ValidationError({'stop': 'الموقف ليس على هذا الخط.'})
        return attrs


class StudentRouteSerializer(ScopedFKMixin, serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.full_name', read_only=True)
    student_code = serializers.CharField(source='student.code', read_only=True)
    route_name = serializers.CharField(source='route.name', read_only=True)
    stop_name = serializers.CharField(source='stop.name', read_only=True)

    class Meta:
        model = models.StudentRoute
        fields = ('id', 'student', 'student_name', 'student_code', 'route', 'route_name',
                  'stop', 'stop_name', 'is_active')
        read_only_fields = ('id', 'student_name', 'student_code', 'route_name', 'stop_name')

    def validate(self, attrs):
        student = attrs.get('student') or getattr(self.instance, 'student', None)
        route = attrs.get('route') or getattr(self.instance, 'route', None)
        stop = attrs.get('stop') or getattr(self.instance, 'stop', None)
        if route and stop and stop.route_id != route.pk:
            raise serializers.ValidationError({'stop': 'الموقف ليس على هذا الخط.'})
        if student and route:
            qs = models.StudentRoute.objects.filter(student=student, route=route)
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError({'route': 'هذا الطالب مسند إلى الخط.'})
        return attrs


class BookSerializer(ScopedFKMixin, serializers.ModelSerializer):
    """النسخ مُجمَّعة في استعلام واحد — عَدّ لكل عنوان كان يجعل القائمة استعلاماً لكل سطر."""

    total_copies = serializers.IntegerField(read_only=True)
    available_copies = serializers.IntegerField(read_only=True)

    class Meta:
        model = models.Book
        fields = ('id', 'title', 'author', 'isbn', 'category', 'language', 'publisher', 'year',
                  'shelf', 'format', 'description', 'total_copies', 'available_copies')
        read_only_fields = ('id', 'total_copies', 'available_copies')

    def validate(self, attrs):
        title = attrs.get('title') or getattr(self.instance, 'title', None)
        author = attrs.get('author') or getattr(self.instance, 'author', '')
        isbn = attrs.get('isbn') or getattr(self.instance, 'isbn', '')
        qs = models.Book.objects.filter(school=_school(self), title=title, author=author,
                                        is_archived=False)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError({'title': 'هذا العنوان بهذا المؤلف مسجّل.'})
        if isbn:
            qs = models.Book.objects.filter(school=_school(self), isbn=isbn, is_archived=False)
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError({'isbn': 'هذا الرقم مستخدم لعنوان آخر.'})
        return attrs


class BookCopySerializer(ScopedFKMixin, serializers.ModelSerializer):
    book_title = serializers.CharField(source='book.title', read_only=True)

    class Meta:
        model = models.BookCopy
        fields = ('id', 'book', 'book_title', 'barcode', 'condition', 'status',
                  'acquisition_date', 'price')
        read_only_fields = ('id', 'book_title')

    def validate_barcode(self, value):
        return _unique(self, models.BookCopy, 'barcode', value, 'باركود مستخدم')

    def validate(self, attrs):
        status = attrs.get('status')
        instance = self.instance
        if instance and instance.status == models.BookCopy.Status.BORROWED:
            if status and status != models.BookCopy.Status.BORROWED:
                raise serializers.ValidationError(
                    {'status': 'النسخة معارة — أغلق الإعارة أولاً.'})
            for writable in ('barcode', 'book'):
                if writable in attrs:
                    raise serializers.ValidationError({writable: 'لا يُعدَّل والنسخة معارة.'})
        return attrs


class LoanSerializer(ScopedFKMixin, serializers.ModelSerializer):
    book_title = serializers.CharField(source='copy.book.title', read_only=True)
    copy_barcode = serializers.CharField(source='copy.barcode', read_only=True)
    student_name = serializers.CharField(source='enrollment.student.full_name', read_only=True)
    staff_name = serializers.CharField(source='staff.full_name', read_only=True)
    is_overdue = serializers.BooleanField(read_only=True)

    class Meta:
        model = models.Loan
        fields = ('id', 'copy', 'book_title', 'copy_barcode', 'enrollment', 'student_name',
                  'staff', 'staff_name', 'borrower_type', 'borrowed_on', 'due_date',
                  'returned_on', 'fine', 'is_overdue', 'note')
        read_only_fields = ('id', 'book_title', 'copy_barcode', 'student_name', 'staff_name',
                            'returned_on', 'is_overdue')

    def validate(self, attrs):
        borrowed_on = attrs.get('borrowed_on') or getattr(self.instance, 'borrowed_on', None)
        due_date = attrs.get('due_date') or getattr(self.instance, 'due_date', None)
        copy = attrs.get('copy') or getattr(self.instance, 'copy', None)
        borrower_type = (attrs.get('borrower_type')
                         or getattr(self.instance, 'borrower_type', models.Loan.BorrowerType.STUDENT))
        enrollment = attrs.get('enrollment', getattr(self.instance, 'enrollment', None))
        staff = attrs.get('staff', getattr(self.instance, 'staff', None))

        if borrowed_on and due_date and due_date < borrowed_on:
            raise serializers.ValidationError({'due_date': 'الاستحقاق قبل تاريخ الإعارة.'})
        if borrowed_on and borrowed_on > timezone.localdate():
            raise serializers.ValidationError({'borrowed_on': 'لا إعارة بتاريخ مستقبلي.'})
        if borrower_type == models.Loan.BorrowerType.STUDENT:
            if enrollment is None:
                raise serializers.ValidationError({'enrollment': 'إعارة الطالب تتطلب انتساباً.'})
            if staff is not None:
                raise serializers.ValidationError({'staff': 'لا تُجمع إعارة على طالب وموظف.'})
        else:
            if staff is None:
                raise serializers.ValidationError({'staff': 'إعارة الموظف تتطلب ملفاً وظيفياً.'})
        if copy is not None and self.instance is None:
            if copy.status != models.BookCopy.Status.AVAILABLE:
                raise serializers.ValidationError({'copy': 'النسخة غير متاحة للإعارة.'})
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        validated_data['school'] = _school(self)
        loan = super().create(validated_data)
        models.BookCopy.objects.filter(pk=loan.copy_id).update(
            status=models.BookCopy.Status.BORROWED)
        loan.copy.status = models.BookCopy.Status.BORROWED
        return loan


class InventoryItemSerializer(ScopedFKMixin, serializers.ModelSerializer):
    available_quantity = serializers.IntegerField(read_only=True)
    stock_status = serializers.CharField(read_only=True)

    class Meta:
        model = models.InventoryItem
        fields = ('id', 'name', 'sku', 'category', 'unit', 'quantity', 'reserved_quantity',
                  'available_quantity', 'reorder_point', 'stock_status', 'unit_cost',
                  'location', 'supplier', 'last_restocked_on')
        read_only_fields = ('id', 'available_quantity', 'stock_status')

    def validate_sku(self, value):
        return _unique(self, models.InventoryItem, 'sku', value, 'رمز صنف مستخدم')

    def validate(self, attrs):
        quantity = attrs.get('quantity', getattr(self.instance, 'quantity', 0))
        reserved = attrs.get('reserved_quantity', getattr(self.instance, 'reserved_quantity', 0))
        if reserved > quantity:
            raise serializers.ValidationError({'reserved_quantity': 'المحجوز أكبر من المتوفر.'})
        if 'quantity' in attrs:
            raise serializers.ValidationError(
                {'quantity': 'الكمية تتغير بحركة مخزون لا بتحرير الحقل.'})
        return attrs


class StockMovementSerializer(ScopedFKMixin, serializers.ModelSerializer):
    item_name = serializers.CharField(source='item.name', read_only=True)

    class Meta:
        model = models.StockMovement
        fields = ('id', 'item', 'item_name', 'kind', 'quantity', 'reason', 'moved_on',
                  'document_ref')
        read_only_fields = ('id', 'item_name')

    def validate(self, attrs):
        item = attrs.get('item') or getattr(self.instance, 'item', None)
        kind = attrs.get('kind') or getattr(self.instance, 'kind', None)
        quantity = attrs.get('quantity') or 0
        if item and kind == models.StockMovement.Kind.OUT and quantity > item.quantity:
            raise serializers.ValidationError({'quantity': 'الصادر أكبر من الرصيد الحالي.'})
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        validated_data['school'] = _school(self)
        movement = super().create(validated_data)
        movement.apply_to_item()
        return movement


class FacilitySerializer(ScopedFKMixin, serializers.ModelSerializer):
    equipment_list = serializers.ListField(read_only=True, child=serializers.CharField())

    class Meta:
        model = models.Facility
        fields = ('id', 'name', 'kind', 'location', 'capacity', 'status', 'supervisor',
                  'equipment', 'equipment_list', 'last_maintenance_on', 'next_maintenance_on')
        read_only_fields = ('id', 'equipment_list')

    def validate_name(self, value):
        return _unique(self, models.Facility, 'name', value, 'اسم مرفق مستخدم')


class FacilityBookingSerializer(ScopedFKMixin, serializers.ModelSerializer):
    facility_name = serializers.CharField(source='facility.name', read_only=True)

    class Meta:
        model = models.FacilityBooking
        fields = ('id', 'facility', 'facility_name', 'title', 'date', 'start_time', 'end_time',
                  'booked_by', 'attendee_count', 'status', 'note')
        read_only_fields = ('id', 'facility_name', 'booked_by')

    def validate(self, attrs):
        facility = attrs.get('facility') or getattr(self.instance, 'facility', None)
        date = attrs.get('date') or getattr(self.instance, 'date', None)
        start = attrs.get('start_time') or getattr(self.instance, 'start_time', None)
        end = attrs.get('end_time') or getattr(self.instance, 'end_time', None)
        status = attrs.get('status', getattr(self.instance, 'status',
                                             models.FacilityBooking.Status.PENDING))

        if start and end and end <= start:
            raise serializers.ValidationError({'end_time': 'النهاية قبل البداية.'})
        if date and date < timezone.localdate():
            raise serializers.ValidationError({'date': 'لا حجز بتاريخ ماضٍ.'})
        if facility and facility.status != models.Facility.Status.AVAILABLE:
            raise serializers.ValidationError({'facility': 'المرفق غير متاح.'})
        if date and start and end:
            conflict = models.FacilityBooking.objects.filter(
                facility=facility, date=date, status__in=(
                    models.FacilityBooking.Status.PENDING,
                    models.FacilityBooking.Status.CONFIRMED),
                start_time__lt=end, end_time__gt=start)
            if self.instance:
                conflict = conflict.exclude(pk=self.instance.pk)
            if status == models.FacilityBooking.Status.CANCELLED:
                return attrs
            if conflict.exists():
                raise serializers.ValidationError({'date': 'المرفق محجوز في هذه الفترة.'})
        return attrs

    def create(self, validated_data):
        """اسم الحاجز يُؤخذ من الجلسة، فلا ينسب أحدٌ حجزاً لغيره."""
        validated_data['school'] = _school(self)
        validated_data.setdefault('booked_by', self.context['request'].user)
        return super().create(validated_data)


class MealSerializer(ScopedFKMixin, serializers.ModelSerializer):
    allergen_list = serializers.ListField(read_only=True, child=serializers.CharField())

    class Meta:
        model = models.Meal
        fields = ('id', 'name', 'category', 'price', 'calories', 'protein_g', 'carbs_g',
                  'fat_g', 'allergens', 'allergen_list', 'special_diet', 'is_active')
        read_only_fields = ('id', 'allergen_list')

    def validate(self, attrs):
        name = attrs.get('name') or getattr(self.instance, 'name', None)
        category = attrs.get('category') or getattr(self.instance, 'category', None)
        qs = models.Meal.objects.filter(school=_school(self), name=name, category=category,
                                        is_archived=False)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError({'name': 'هذه الوجبة مسجّلة في نفس التصنيف.'})
        return attrs


class CafeteriaSaleSerializer(ScopedFKMixin, serializers.ModelSerializer):
    meal_name = serializers.CharField(source='meal.name', read_only=True)
    student_name = serializers.CharField(source='student.full_name', read_only=True)

    class Meta:
        model = models.CafeteriaSale
        fields = ('id', 'meal', 'meal_name', 'student', 'student_name', 'sold_on', 'quantity',
                  'unit_price', 'total', 'paid')
        read_only_fields = ('id', 'meal_name', 'student_name', 'unit_price', 'total')

    def validate(self, attrs):
        meal = attrs.get('meal') or getattr(self.instance, 'meal', None)
        quantity = attrs.get('quantity') or getattr(self.instance, 'quantity', 1)
        if meal and not meal.is_active:
            raise serializers.ValidationError({'meal': 'الوجبة غير مطبوعة حالياً.'})
        if meal:
            attrs['unit_price'] = meal.price
            attrs['total'] = meal.price * quantity
        return attrs


ARCHIVE_ALLOWED_EXTENSIONS = {
    '.pdf', '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx', '.txt', '.csv',
    '.png', '.jpg', '.jpeg', '.gif', '.webp', '.mp3', '.mp4',
}
ARCHIVE_MAX_UPLOAD_BYTES = 25 * 1024 * 1024


class ArchiveDocumentSerializer(ScopedFKMixin, serializers.ModelSerializer):
    file_url = serializers.SerializerMethodField()

    class Meta:
        model = models.ArchiveDocument
        fields = ('id', 'title', 'category', 'year', 'description', 'file', 'file_url',
                  'external_url', 'file_name', 'mime_type', 'file_size', 'archived_on',
                  'created_at')
        read_only_fields = ('id', 'file_url', 'file_name', 'mime_type', 'file_size',
                            'created_at')

    def get_file_url(self, obj):
        request = self.context.get('request')
        if not obj.file:
            return ''
        url = obj.file.url
        return request.build_absolute_uri(url) if request else url

    def to_internal_value(self, data):
        """الحجم والاسم والنوع تُقرأ من الملف نفسه على الخادم، لا مما ترسله الواجهة."""
        validated = super().to_internal_value(data)
        uploaded = validated.get('file')
        if uploaded is not None and hasattr(uploaded, 'size'):
            validated['file_size'] = uploaded.size
            validated['file_name'] = getattr(uploaded, 'name', '')
            validated['mime_type'] = getattr(uploaded, 'content_type', '')
        return validated

    def validate_file(self, value):
        """حجز الامتدادات وحجم أقصى — قبل الحفظ، فملف مرفوض لا يلمس القرص."""
        name = getattr(value, 'name', '') or ''
        extension = os.path.splitext(name)[1].lower()
        if extension not in ARCHIVE_ALLOWED_EXTENSIONS:
            raise serializers.ValidationError(
                'امتداد غير مسموح — المسموح: مستندات وصور وصوتيات وفيديو شائعة.')
        size = getattr(value, 'size', 0)
        if size > ARCHIVE_MAX_UPLOAD_BYTES:
            raise serializers.ValidationError('حجم الملف يتجاوز الحد المسموح.')
        return value

    def validate(self, attrs):
        if 'file' in attrs:
            has_file = attrs['file'] is not None
        else:
            has_file = bool(getattr(self.instance, 'file', None))
        url = attrs.get('external_url', getattr(self.instance, 'external_url', ''))
        if not has_file and not url:
            raise serializers.ValidationError({'file': 'أرفق ملفاً أو أرسل رابطاً.'})
        year = attrs.get('year') or getattr(self.instance, 'year', None)
        if year and year > timezone.localdate().year + 1:
            raise serializers.ValidationError({'year': 'سنة أرشفة غير معقولة.'})
        return attrs


class ResourceSerializer(ScopedFKMixin, serializers.ModelSerializer):
    """مسلسل الموارد المدرسية الشاملة."""
    amenities_list = serializers.ListField(read_only=True, child=serializers.CharField())

    class Meta:
        model = models.Resource
        fields = ('id', 'name', 'resource_type', 'capacity', 'status', 'location',
                  'description', 'amenities', 'amenities_list', 'specs')
        read_only_fields = ('id', 'amenities_list')

    def validate_name(self, value):
        return _unique(self, models.Resource, 'name', value, 'اسم مورد مستخدم')

    def validate_capacity(self, value):
        if value and value > 2000:
            raise serializers.ValidationError('السعة لا تتجاوز 2000 شخص.')
        return value


class ResourceBookingSerializer(ScopedFKMixin, serializers.ModelSerializer):
    """مسلسل حجوزات الموارد مع التكرار والتذكيرات."""
    resource_name = serializers.CharField(source='resource.name', read_only=True)
    booker_name = serializers.CharField(source='booker.full_name', read_only=True)
    is_confirmed = serializers.BooleanField(read_only=True)
    is_active = serializers.BooleanField(read_only=True)

    class Meta:
        model = models.ResourceBooking
        fields = ('id', 'resource', 'resource_name', 'booker', 'booker_name', 'purpose',
                  'date', 'start_time', 'end_time', 'duration', 'participants_count',
                  'status', 'notes', 'reminder', 'recurrence', 'recurrence_end_date',
                  'is_confirmed', 'is_active', 'created_at')
        read_only_fields = ('id', 'resource_name', 'booker_name', 'is_confirmed',
                            'is_active', 'created_at')

    def validate(self, attrs):
        resource = attrs.get('resource') or getattr(self.instance, 'resource', None)
        date = attrs.get('date') or getattr(self.instance, 'date', None)
        start = attrs.get('start_time') or getattr(self.instance, 'start_time', None)
        end = attrs.get('end_time') or getattr(self.instance, 'end_time', None)
        recurrence = attrs.get('recurrence') or getattr(self.instance, 'recurrence',
                                                        models.ResourceBooking.Recurrence.NONE)
        recurrence_end = attrs.get('recurrence_end_date') or getattr(
            self.instance, 'recurrence_end_date', None)

        if start and end and end <= start:
            raise serializers.ValidationError({'end_time': 'النهاية قبل البداية.'})
        if date and date < timezone.localdate():
            raise serializers.ValidationError({'date': 'لا حجز بتاريخ ماضٍ.'})
        if resource and resource.status != models.Resource.Status.AVAILABLE:
            raise serializers.ValidationError({'resource': 'المورد غير متاح.'})
        if recurrence != models.ResourceBooking.Recurrence.NONE and not recurrence_end:
            raise serializers.ValidationError({'recurrence_end_date': 'التكرار يتطلب تاريخ نهاية.'})
        if recurrence_end and recurrence_end <= date:
            raise serializers.ValidationError({'recurrence_end_date': 'نهاية التكرار بعد تاريخ الحجز.'})

        # فحص التعارض الزمني
        if date and start and end and resource:
            conflict = models.ResourceBooking.objects.filter(
                resource=resource, date=date, status__in=(
                    models.ResourceBooking.Status.PENDING,
                    models.ResourceBooking.Status.CONFIRMED),
                start_time__lt=end, end_time__gt=start)
            if self.instance:
                conflict = conflict.exclude(pk=self.instance.pk)
            if conflict.exists():
                raise serializers.ValidationError({'date': 'المورد محجوز في هذه الفترة.'})
        return attrs

    def create(self, validated_data):
        """إنشاء الحجز باسم المستخدم الحالي."""
        validated_data['school'] = _school(self)
        validated_data.setdefault('booker', self.context['request'].user)
        return super().create(validated_data)


class StoreProductSerializer(ScopedFKMixin, serializers.ModelSerializer):
    category_label = serializers.CharField(source='get_category_display', read_only=True)
    profit = serializers.DecimalField(read_only=True, max_digits=10, decimal_places=2)
    stock_status = serializers.CharField(read_only=True)

    class Meta:
        model = models.StoreProduct
        fields = ('id', 'name', 'category', 'category_label', 'cost_price', 'selling_price',
                  'quantity', 'reorder_point', 'description', 'image_url', 'is_active',
                  'profit', 'stock_status')
        read_only_fields = ('id', 'category_label', 'profit', 'stock_status')

    def validate_name(self, value):
        return _unique(self, models.StoreProduct, 'name', value, 'اسم منتج مستخدم')


class StoreSaleSerializer(ScopedFKMixin, serializers.ModelSerializer):
    payment_method_label = serializers.CharField(source='get_payment_method_display', read_only=True)
    status_label = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = models.StoreSale
        fields = ('id', 'customer_name', 'total_amount', 'payment_method', 'payment_method_label',
                  'status', 'status_label', 'notes', 'created_at')
        read_only_fields = ('id', 'payment_method_label', 'status_label', 'created_at')


class SaleItemSerializer(ScopedFKMixin, serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)

    class Meta:
        model = models.SaleItem
        fields = ('id', 'sale', 'product', 'product_name', 'quantity', 'unit_price', 'subtotal')
        read_only_fields = ('id', 'product_name')


class SchoolTripSerializer(ScopedFKMixin, serializers.ModelSerializer):
    category_label = serializers.CharField(source='get_category_display', read_only=True)
    status_label = serializers.CharField(source='get_status_display', read_only=True)
    vehicle_info = serializers.SerializerMethodField()
    spots_available = serializers.IntegerField(read_only=True)

    class Meta:
        model = models.SchoolTrip
        fields = ('id', 'name', 'category', 'category_label', 'destination', 'date',
                  'departure_time', 'return_time', 'price', 'max_participants',
                  'min_participants', 'current_participants', 'spots_available',
                  'description', 'vehicle', 'vehicle_info', 'supervisors', 'notes',
                  'status', 'status_label')
        read_only_fields = ('id', 'category_label', 'status_label', 'vehicle_info',
                           'spots_available')

    def get_vehicle_info(self, obj):
        if obj.vehicle:
            return {
                'id': obj.vehicle.id,
                'plate_number': obj.vehicle.plate_number,
                'vehicle_type': obj.vehicle.get_vehicle_type_display(),
                'capacity': obj.vehicle.capacity
            }
        return None

    def validate(self, attrs):
        departure = attrs.get('departure_time')
        return_time = attrs.get('return_time')
        if departure and return_time and return_time <= departure:
            raise serializers.ValidationError({'return_time': 'وقت العودة بعد وقت المغادرة.'})
        date = attrs.get('date')
        if date and date < timezone.localdate():
            raise serializers.ValidationError({'date': 'لا رحلة بتاريخ ماضٍ.'})
        return attrs


class TripEnrollmentSerializer(ScopedFKMixin, serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.full_name', read_only=True)
    trip_name = serializers.CharField(source='trip.name', read_only=True)
    payment_status_label = serializers.CharField(source='get_payment_status_display', read_only=True)
    status_label = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = models.TripEnrollment
        fields = ('id', 'trip', 'trip_name', 'student', 'student_name',
                  'payment_status', 'payment_status_label', 'status', 'status_label',
                  'notes', 'created_at')
        read_only_fields = ('id', 'trip_name', 'student_name', 'payment_status_label',
                           'status_label', 'created_at')

    def validate(self, attrs):
        trip = attrs.get('trip') or getattr(self.instance, 'trip', None)
        student = attrs.get('student') or getattr(self.instance, 'student', None)
        if trip and student:
            if trip.current_participants >= trip.max_participants:
                raise serializers.ValidationError({'trip': 'الرحلة ممتلئة.'})
            existing = models.TripEnrollment.objects.filter(trip=trip, student=student).exclude(
                pk=self.instance.pk if self.instance else None)
            if existing.exists():
                raise serializers.ValidationError({'student': 'الطالب مسجل بالفعل.'})
        return attrs

    def create(self, validated_data):
        validated_data['school'] = _school(self)
        enrollment = super().create(validated_data)
        if enrollment.trip:
            enrollment.trip.current_participants += 1
            enrollment.trip.save(update_fields=['current_participants'])
        return enrollment


class VehicleSerializer(ScopedFKMixin, serializers.ModelSerializer):
    vehicle_type_label = serializers.CharField(source='get_vehicle_type_display', read_only=True)
    status_label = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = models.Vehicle
        fields = ('id', 'plate_number', 'vehicle_type', 'vehicle_type_label',
                  'capacity', 'model', 'driver_name', 'driver_phone',
                  'status', 'status_label')
        read_only_fields = ('id', 'vehicle_type_label', 'status_label')

    def validate_plate_number(self, value):
        return _unique(self, models.Vehicle, 'plate_number', value, 'رقم لوحة مستخدم')
