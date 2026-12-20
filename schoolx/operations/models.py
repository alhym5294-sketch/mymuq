"""النقل والمكتبة والمخزون والمرافق والمقاصف والأرشيف."""
from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models, transaction
from django.utils import timezone

from schoolx.common.models import (AuditFieldsModel, SchoolScopedManager, SchoolScopedModel,
                                TimeStampedModel)
from schoolx.students.models import iraq_phone_validator

plate_validator = RegexValidator(
    regex=r'^[A-Za-z0-9٠-٩\s-]{4,16}$',
    message='لوحة مركبة غير صالحة — حروف وأرقام قصيرة.',
)

ARCHIVE_UPLOAD_DIR = 'archive/'


class Bus(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """حافلة المدرسة — الصيانة القادمة حالة تُحسب من اليوم لا نص ثابت."""

    class Status(models.TextChoices):
        ACTIVE = 'active', 'عاملة'
        MAINTENANCE = 'maintenance', 'قيد الصيانة'
        INACTIVE = 'inactive', 'متوقفة'

    class Fuel(models.TextChoices):
        GASOLINE = 'gasoline', 'بنزين'
        DIESEL = 'diesel', 'ديزل'

    code = models.CharField('رمز الحافلة', max_length=24)
    plate_number = models.CharField('رقم اللوحة', max_length=16, validators=[plate_validator])
    model_name = models.CharField('الطراز', max_length=60, blank=True)
    year = models.PositiveSmallIntegerField('سنة الصنع', null=True, blank=True,
                                            validators=[MinValueValidator(1950),
                                                        MaxValueValidator(2100)])
    capacity = models.PositiveSmallIntegerField('السعة', default=30,
                                                validators=[MinValueValidator(1),
                                                            MaxValueValidator(120)])
    status = models.CharField('الحالة', max_length=16, choices=Status.choices,
                              default=Status.ACTIVE)
    gps_enabled = models.BooleanField('تتبع GPS', default=False)
    fuel_type = models.CharField('نوع الوقود', max_length=12, choices=Fuel.choices, blank=True)
    last_service_on = models.DateField('آخر صيانة', null=True, blank=True)
    service_due_on = models.DateField('الصيانة القادمة', null=True, blank=True)

    class Meta:
        verbose_name = 'حافلة'
        verbose_name_plural = 'الحافلات'
        db_table = 'operations_bus'
        ordering = ['code']
        constraints = [
            models.UniqueConstraint(fields=['school', 'code'], name='uniq_bus_code_per_school'),
        ]

    def __str__(self):
        return f'{self.code} ({self.plate_number})'

    @property
    def service_overdue(self):
        return bool(self.service_due_on) and self.service_due_on < timezone.localdate()


class Driver(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """سائق — رخصة منتهية تُمنع من إسناد خط لها على الخادم."""

    class Status(models.TextChoices):
        ACTIVE = 'active', 'على رأس العمل'
        ON_LEAVE = 'on_leave', 'في إجازة'
        INACTIVE = 'inactive', 'غير نشط'

    full_name = models.CharField('اسم السائق', max_length=180)
    phone = models.CharField('الهاتف', max_length=11, blank=True,
                             validators=[iraq_phone_validator])
    license_number = models.CharField('رقم الرخصة', max_length=32)
    license_expiry = models.DateField('انتهاء الرخصة')
    staff = models.ForeignKey('sx_hr.StaffProfile', null=True, blank=True,
                              on_delete=models.SET_NULL, related_name='driving_assignments',
                              verbose_name='الملف الوظيفي')
    status = models.CharField('الحالة', max_length=16, choices=Status.choices,
                              default=Status.ACTIVE)
    experience_years = models.PositiveSmallIntegerField('سنوات الخبرة', default=0)

    class Meta:
        verbose_name = 'سائق'
        verbose_name_plural = 'السائقون'
        db_table = 'operations_driver'
        ordering = ['full_name']
        indexes = [models.Index(fields=['school', 'status'], name='idx_driver_school_status')]

    def __str__(self):
        return self.full_name

    @property
    def license_expired(self):
        return bool(self.license_expiry) and self.license_expiry < timezone.localdate()


class Route(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """خط نقل: حافلة + سائق + وقتا ذهاب وإياب."""

    class Status(models.TextChoices):
        ACTIVE = 'active', 'نشط'
        INACTIVE = 'inactive', 'متوقف'

    name = models.CharField('اسم الخط', max_length=120)
    bus = models.ForeignKey(Bus, null=True, blank=True, on_delete=models.SET_NULL,
                            related_name='routes', verbose_name='الحافلة')
    driver = models.ForeignKey(Driver, null=True, blank=True, on_delete=models.SET_NULL,
                               related_name='routes', verbose_name='السائق')
    start_time = models.TimeField('انطلاق الذهاب')
    end_time = models.TimeField('عودة الإياب')
    morning_direction = models.CharField('اتجاه الذهاب', max_length=120, blank=True)
    evening_direction = models.CharField('اتجاه الإياب', max_length=120, blank=True)
    distance_km = models.DecimalField('المسافة (كم)', max_digits=6, decimal_places=2,
                                      null=True, blank=True, validators=[MinValueValidator(0)])
    status = models.CharField('الحالة', max_length=16, choices=Status.choices,
                              default=Status.ACTIVE)

    class Meta:
        verbose_name = 'خط نقل'
        verbose_name_plural = 'خطوط النقل'
        db_table = 'operations_route'
        ordering = ['name']
        constraints = [
            models.UniqueConstraint(fields=['school', 'name'], name='uniq_route_name_per_school'),
        ]

    def __str__(self):
        return self.name

    @property
    def total_seats(self):
        return self.bus.capacity if self.bus else 0

    def stop_count(self):
        return self.stops.count()

    def rider_count(self):
        return self.student_routes.filter(is_active=True).count()


class Stop(TimeStampedModel):
    """موقف على خط النقل بترتيب تسلسلي لا يتكرر داخل الخط."""

    route = models.ForeignKey(Route, on_delete=models.CASCADE, related_name='stops',
                              verbose_name='الخط')
    name = models.CharField('اسم الموقف', max_length=120)
    sequence = models.PositiveSmallIntegerField('الترتيب', validators=[MinValueValidator(1)])
    arrival_time = models.TimeField('وقت الوصول', null=True, blank=True)
    latitude = models.DecimalField('خط العرض', max_digits=9, decimal_places=6,
                                   null=True, blank=True)
    longitude = models.DecimalField('خط الطول', max_digits=9, decimal_places=6,
                                    null=True, blank=True)

    class Meta:
        verbose_name = 'موقف'
        verbose_name_plural = 'المواقف'
        db_table = 'operations_stop'
        ordering = ['route', 'sequence']
        constraints = [
            models.UniqueConstraint(fields=['route', 'sequence'], name='uniq_stop_sequence'),
        ]

    def __str__(self):
        return f'{self.route} — {self.sequence}. {self.name}'


class TransportAlert(SchoolScopedModel, TimeStampedModel):
    """تنبيه وصول أو مغادرة — وقت الإرسال يُكتب من الخادم لا من المتصفح."""

    class Kind(models.TextChoices):
        ARRIVAL = 'arrival', 'وصول'
        DEPARTURE = 'departure', 'مغادرة'
        DELAY = 'delay', 'تأخير'

    class Status(models.TextChoices):
        PENDING = 'pending', 'بانتظار الإرسال'
        SENT = 'sent', 'مُرسل'

    bus = models.ForeignKey(Bus, on_delete=models.CASCADE, related_name='alerts',
                            verbose_name='الحافلة')
    route = models.ForeignKey(Route, null=True, blank=True, on_delete=models.SET_NULL,
                              related_name='alerts', verbose_name='الخط')
    stop = models.ForeignKey(Stop, null=True, blank=True, on_delete=models.SET_NULL,
                             related_name='alerts', verbose_name='الموقف')
    kind = models.CharField('النوع', max_length=16, choices=Kind.choices)
    message = models.CharField('الرسالة', max_length=255, blank=True)
    scheduled_at = models.DateTimeField('موعده', null=True, blank=True)
    sent_at = models.DateTimeField('وقت الإرسال', null=True, blank=True, editable=False)
    status = models.CharField('الحالة', max_length=12, choices=Status.choices,
                              default=Status.PENDING)

    class Meta:
        verbose_name = 'تنبيه نقل'
        verbose_name_plural = 'تنبيهات النقل'
        db_table = 'operations_transport_alert'
        ordering = ['-created_at']
        indexes = [models.Index(fields=['school', 'status'], name='idx_talert_school_status')]

    def __str__(self):
        return f'{self.get_kind_display()} — {self.bus}'


class StudentRoute(SchoolScopedModel, TimeStampedModel):
    """انتساب طالب إلى خط وموقف — خط واحد لكل طالب."""

    student = models.ForeignKey('sx_students.Student', on_delete=models.CASCADE,
                                related_name='transport_routes', verbose_name='الطالب')
    route = models.ForeignKey(Route, on_delete=models.CASCADE, related_name='student_routes',
                              verbose_name='الخط')
    stop = models.ForeignKey(Stop, null=True, blank=True, on_delete=models.SET_NULL,
                             related_name='student_routes', verbose_name='الموقف')
    is_active = models.BooleanField('نشط', default=True)

    class Meta:
        verbose_name = 'خط طالب'
        verbose_name_plural = 'خطوط الطلاب'
        db_table = 'operations_student_route'
        ordering = ['route', 'student__full_name']
        constraints = [
            models.UniqueConstraint(fields=['student', 'route'], name='uniq_student_route'),
        ]

    def __str__(self):
        return f'{self.student} — {self.route}'


class Book(SchoolScopedModel, TimeStampedModel):
    """عنوان في المكتبة — عدد النسخ يُجمَّع من BookCopy لا من حقل ثابت."""

    class Format(models.TextChoices):
        PAPER = 'paper', 'ورقي'
        DIGITAL = 'digital', 'رقمي'

    title = models.CharField('العنوان', max_length=200)
    author = models.CharField('المؤلف', max_length=160, blank=True)
    isbn = models.CharField('ISBN', max_length=20, blank=True)
    category = models.CharField('التصنيف', max_length=60, blank=True)
    language = models.CharField('اللغة', max_length=30, default='العربية')
    publisher = models.CharField('الناشر', max_length=120, blank=True)
    year = models.PositiveSmallIntegerField('سنة النشر', null=True, blank=True)
    shelf = models.CharField('الرف', max_length=40, blank=True)
    format = models.CharField('الشكل', max_length=12, choices=Format.choices,
                              default=Format.PAPER)
    description = models.TextField('وصف', blank=True)

    class Meta:
        verbose_name = 'كتاب'
        verbose_name_plural = 'المكتبة'
        db_table = 'operations_book'
        ordering = ['title']
        constraints = [
            models.UniqueConstraint(fields=['school', 'title', 'author'],
                                    name='uniq_book_per_school'),
            models.UniqueConstraint(fields=['school', 'isbn'], condition=~models.Q(isbn=''),
                                    name='uniq_book_isbn_per_school'),
        ]

    def __str__(self):
        return self.title


class BookCopy(SchoolScopedModel, TimeStampedModel):
    """نسخة مادية واحدة تحمل باركود — حالتها تحدد إمكانية إعارتها."""

    class Condition(models.TextChoices):
        NEW = 'new', 'جديدة'
        GOOD = 'good', 'جيدة'
        FAIR = 'fair', 'مقبولة'
        DAMAGED = 'damaged', 'تالفة'

    class Status(models.TextChoices):
        AVAILABLE = 'available', 'متاحة'
        BORROWED = 'borrowed', 'معارَة'
        LOST = 'lost', 'مفقودة'
        UNDER_REPAIR = 'under_repair', 'قيد الترميم'

    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='copies',
                             verbose_name='الكتاب')
    barcode = models.CharField('الباركود', max_length=40)
    condition = models.CharField('الحالة المادية', max_length=12, choices=Condition.choices,
                                 default=Condition.GOOD)
    status = models.CharField('حالة الإعارة', max_length=16, choices=Status.choices,
                              default=Status.AVAILABLE)
    acquisition_date = models.DateField('تاريخ الاقتناء', null=True, blank=True)
    price = models.DecimalField('الثمن', max_digits=12, decimal_places=2, default=0,
                                 validators=[MinValueValidator(0)])

    class Meta:
        verbose_name = 'نسخة كتاب'
        verbose_name_plural = 'نسخ الكتب'
        db_table = 'operations_book_copy'
        ordering = ['book', 'barcode']
        constraints = [
            models.UniqueConstraint(fields=['school', 'barcode'],
                                    name='uniq_copy_barcode_per_school'),
        ]

    def __str__(self):
        return f'{self.book.title} — {self.barcode}'


class Loan(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """إعارة نسخة إلى طالب أو موظف — التسليم يُغلقها بتاريخ من الخادم."""

    class BorrowerType(models.TextChoices):
        STUDENT = 'student', 'طالب'
        STAFF = 'staff', 'موظف'

    copy = models.ForeignKey(BookCopy, on_delete=models.PROTECT, related_name='loans',
                             verbose_name='النسخة')
    enrollment = models.ForeignKey('sx_academics.Enrollment', null=True, blank=True,
                                   on_delete=models.PROTECT, related_name='loans',
                                   verbose_name='انتساب الطالب')
    staff = models.ForeignKey('sx_hr.StaffProfile', null=True, blank=True,
                              on_delete=models.PROTECT, related_name='loans',
                              verbose_name='الموظف المقترض')
    borrower_type = models.CharField('نوع المقترض', max_length=12,
                                     choices=BorrowerType.choices,
                                     default=BorrowerType.STUDENT)
    borrowed_on = models.DateField('تاريخ الإعارة')
    due_date = models.DateField('تاريخ الاستحقاق')
    returned_on = models.DateField('تاريخ التسليم', null=True, blank=True, editable=False)
    fine = models.DecimalField('الغرامة', max_digits=12, decimal_places=2, default=0,
                               validators=[MinValueValidator(0)])
    note = models.CharField('ملاحظة', max_length=255, blank=True)

    class Meta:
        verbose_name = 'إعارة'
        verbose_name_plural = 'الإعارات'
        db_table = 'operations_loan'
        ordering = ['-borrowed_on', '-id']
        indexes = [models.Index(fields=['school', 'returned_on'], name='idx_loan_school_return')]

    def __str__(self):
        return f'{self.copy} — {self.borrowed_on}'

    @property
    def is_open(self):
        return self.returned_on is None

    @property
    def is_overdue(self):
        return self.is_open and self.due_date < timezone.localdate()


class InventoryItem(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """صنف مخزون — الكمية الحالية هي الحقيقة، والمحجوز لا يتجاوزها."""

    class Category(models.TextChoices):
        SUPPLIES = 'supplies', 'لوازم'
        TOOLS = 'tools', 'عدد'
        EQUIPMENT = 'equipment', 'معدات'
        BOOKS = 'books', 'كتب'
        SPORTS = 'sports', 'رياضة'
        CLEANING = 'cleaning', 'تنظيف'

    name = models.CharField('اسم الصنف', max_length=160)
    sku = models.CharField('رمز الصنف', max_length=40)
    category = models.CharField('التصنيف', max_length=16, choices=Category.choices,
                                default=Category.SUPPLIES)
    unit = models.CharField('الوحدة', max_length=20, default='حبة')
    quantity = models.PositiveIntegerField('الكمية الحالية', default=0)
    reserved_quantity = models.PositiveIntegerField('المحجوز', default=0)
    reorder_point = models.PositiveIntegerField('حد الطلب', default=0)
    unit_cost = models.DecimalField('ثمن الوحدة', max_digits=12, decimal_places=2, default=0,
                                    validators=[MinValueValidator(0)])
    location = models.CharField('المكان', max_length=80, blank=True)
    supplier = models.CharField('المورّد', max_length=120, blank=True)
    last_restocked_on = models.DateField('آخر تزويد', null=True, blank=True)

    class Meta:
        verbose_name = 'صنف مخزون'
        verbose_name_plural = 'المخزون'
        db_table = 'operations_inventory_item'
        ordering = ['name']
        constraints = [
            models.UniqueConstraint(fields=['school', 'sku'],
                                    name='uniq_inventory_sku_per_school'),
            models.CheckConstraint(condition=models.Q(reserved_quantity__lte=models.F('quantity')),
                                   name='ck_reserved_lte_quantity'),
        ]
        indexes = [models.Index(fields=['school', 'category'], name='idx_item_school_category')]

    def __str__(self):
        return self.name

    @property
    def available_quantity(self):
        return self.quantity - self.reserved_quantity

    @property
    def stock_status(self):
        if self.quantity == 0:
            return 'out'
        if self.quantity <= self.reorder_point:
            return 'low'
        return 'normal'


class StockMovement(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """حركة مخزون — الكميات تتغير بها لا بتحرير الحقل مباشرة."""

    class Kind(models.TextChoices):
        IN = 'in', 'وارد'
        OUT = 'out', 'صادر'
        ADJUST = 'adjust', 'تسوية'

    item = models.ForeignKey(InventoryItem, on_delete=models.PROTECT, related_name='movements',
                             verbose_name='الصنف')
    kind = models.CharField('نوع الحركة', max_length=8, choices=Kind.choices)
    quantity = models.PositiveIntegerField('الكمية', validators=[MinValueValidator(1)])
    reason = models.CharField('السبب', max_length=160, blank=True)
    moved_on = models.DateField('التاريخ', default=timezone.localdate)
    document_ref = models.CharField('الوثيقة', max_length=60, blank=True)

    class Meta:
        verbose_name = 'حركة مخزون'
        verbose_name_plural = 'حركات المخزون'
        db_table = 'operations_stock_movement'
        ordering = ['-moved_on', '-id']
        indexes = [models.Index(fields=['school', 'item', 'kind'], name='idx_move_school_item')]

    def __str__(self):
        return f'{self.item} — {self.get_kind_display()} {self.quantity}'

    @transaction.atomic
    def apply_to_item(self):
        """تطبق الحركة على الرصيد بعد قفل الصنف — حركتان متزامنتان لا تضيّع إحداهما الأخرى."""
        item = InventoryItem.objects.select_for_update().get(pk=self.item_id)
        if self.kind == self.Kind.IN:
            item.quantity += self.quantity
            item.last_restocked_on = self.moved_on
        elif self.kind == self.Kind.OUT:
            if self.quantity > item.quantity:
                raise ValueError('الصادر أكبر من الرصيد الحالي.')
            item.quantity -= self.quantity
        else:
            item.quantity = self.quantity
        item.save(update_fields=['quantity', 'last_restocked_on', 'updated_at'])


class Facility(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """مرفق مدرسي: قاعة، مختبر، ملعب — المعدّات سطر لكل قطعة."""

    class Kind(models.TextChoices):
        CLASSROOM = 'classroom', 'قاعة صف'
        LAB = 'lab', 'مختبر'
        HALL = 'hall', 'قاعة'
        SPORTS = 'sports', 'ملعب'
        WORKSHOP = 'workshop', 'ورشة'
        LIBRARY = 'library', 'مكتبة'

    class Status(models.TextChoices):
        AVAILABLE = 'available', 'متاح'
        MAINTENANCE = 'maintenance', 'قيد الصيانة'
        CLOSED = 'closed', 'مغلق'

    name = models.CharField('اسم المرفق', max_length=120)
    kind = models.CharField('النوع', max_length=16, choices=Kind.choices)
    location = models.CharField('المكان', max_length=120, blank=True)
    capacity = models.PositiveSmallIntegerField('السعة', default=30,
                                                validators=[MinValueValidator(1),
                                                            MaxValueValidator(2000)])
    status = models.CharField('الحالة', max_length=16, choices=Status.choices,
                              default=Status.AVAILABLE)
    supervisor = models.ForeignKey('sx_hr.StaffProfile', null=True, blank=True,
                                   on_delete=models.SET_NULL,
                                   related_name='supervised_facilities', verbose_name='المشرف')
    equipment = models.TextField('المعدات', blank=True, help_text='سطر لكل معدة')
    last_maintenance_on = models.DateField('آخر صيانة', null=True, blank=True)
    next_maintenance_on = models.DateField('الصيانة القادمة', null=True, blank=True)

    class Meta:
        verbose_name = 'مرفق'
        verbose_name_plural = 'المرافق'
        db_table = 'operations_facility'
        ordering = ['name']
        constraints = [
            models.UniqueConstraint(fields=['school', 'name'],
                                    name='uniq_facility_name_per_school'),
        ]

    def __str__(self):
        return self.name

    @property
    def equipment_list(self):
        return [line.strip() for line in self.equipment.splitlines() if line.strip()]


class FacilityBooking(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """حجز مرفق — التعارض الزمني يُرفض على الخادم قبل الحفظ."""

    class Status(models.TextChoices):
        PENDING = 'pending', 'بانتظار التأكيد'
        CONFIRMED = 'confirmed', 'مؤكد'
        CANCELLED = 'cancelled', 'ملغى'

    facility = models.ForeignKey(Facility, on_delete=models.PROTECT, related_name='bookings',
                                 verbose_name='المرفق')
    title = models.CharField('الغرض', max_length=160)
    date = models.DateField('التاريخ')
    start_time = models.TimeField('البداية')
    end_time = models.TimeField('النهاية')
    booked_by = models.ForeignKey('sx_accounts.User', null=True, blank=True,
                                  on_delete=models.SET_NULL, related_name='facility_bookings',
                                  verbose_name='الحاجز')
    attendee_count = models.PositiveSmallIntegerField('عدد الحاضرين', default=0)
    status = models.CharField('الحالة', max_length=16, choices=Status.choices,
                              default=Status.PENDING)
    note = models.CharField('ملاحظة', max_length=255, blank=True)

    class Meta:
        verbose_name = 'حجز مرفق'
        verbose_name_plural = 'حجوزات المرافق'
        db_table = 'operations_facility_booking'
        ordering = ['-date', 'start_time']
        indexes = [models.Index(fields=['facility', 'date'], name='idx_booking_facility_date')]

    def __str__(self):
        return f'{self.facility} — {self.date} {self.start_time}'


class Meal(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """وجبة في قائمة المقصف — القيم الغذائية والأليرجينات تُقرأ من نفس السطر."""

    class Category(models.TextChoices):
        BREAKFAST = 'breakfast', 'فطور'
        LUNCH = 'lunch', 'غداء'
        SNACK = 'snack', 'وجبة خفيفة'
        DRINK = 'drink', 'مشروب'

    class Diet(models.TextChoices):
        HALAL = 'halal', 'حلال'
        VEGETARIAN = 'vegetarian', 'نباتي'
        VEGAN = 'vegan', 'نباتي صرف'
        GLUTEN_FREE = 'gluten_free', 'خالٍ من الغلوتين'

    name = models.CharField('اسم الوجبة', max_length=120)
    category = models.CharField('التصنيف', max_length=16, choices=Category.choices)
    price = models.DecimalField('الثمن', max_digits=10, decimal_places=2,
                                validators=[MinValueValidator(0)])
    calories = models.PositiveSmallIntegerField('السعرات', null=True, blank=True)
    protein_g = models.DecimalField('بروتين (غ)', max_digits=6, decimal_places=1,
                                    null=True, blank=True)
    carbs_g = models.DecimalField('كربوهيدرات (غ)', max_digits=6, decimal_places=1,
                                  null=True, blank=True)
    fat_g = models.DecimalField('دهون (غ)', max_digits=6, decimal_places=1, null=True, blank=True)
    allergens = models.TextField('الأليرجينات', blank=True, help_text='سطر لكل مادة')
    special_diet = models.CharField('النظام الخاص', max_length=16, choices=Diet.choices,
                                    blank=True)
    is_active = models.BooleanField('مطبوعة', default=True)

    class Meta:
        verbose_name = 'وجبة'
        verbose_name_plural = 'وجبات المقصف'
        db_table = 'operations_meal'
        ordering = ['category', 'name']
        constraints = [
            models.UniqueConstraint(fields=['school', 'name', 'category'],
                                    name='uniq_meal_per_school'),
        ]

    def __str__(self):
        return self.name

    @property
    def allergen_list(self):
        return [line.strip() for line in self.allergens.splitlines() if line.strip()]


class CafeteriaSale(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """بيع وجبة — الثمن يُنسخ من الوجبة وقت البيع حتى لا يتغير التقرير لاحقاً."""

    meal = models.ForeignKey(Meal, on_delete=models.PROTECT, related_name='sales',
                             verbose_name='الوجبة')
    student = models.ForeignKey('sx_students.Student', on_delete=models.PROTECT,
                                related_name='cafeteria_sales', verbose_name='الطالب')
    sold_on = models.DateField('التاريخ', default=timezone.localdate)
    quantity = models.PositiveSmallIntegerField('العدد', default=1,
                                                validators=[MinValueValidator(1)])
    unit_price = models.DecimalField('ثمن الوحدة', max_digits=10, decimal_places=2)
    total = models.DecimalField('المجموع', max_digits=12, decimal_places=2)
    paid = models.BooleanField('مدفوع', default=True)

    class Meta:
        verbose_name = 'بيع مقصف'
        verbose_name_plural = 'مبيعات المقصف'
        db_table = 'operations_cafeteria_sale'
        ordering = ['-sold_on', '-id']

    def __str__(self):
        return f'{self.meal} × {self.quantity}'


class ArchiveDocument(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """وثيقة أو صورة أو مقطع — يُؤرشف بلا حذف صامت، والمرفق أو الرابط أحدٌ منهما."""

    class Category(models.TextChoices):
        DOCUMENTS = 'documents', 'وثائق'
        EMPLOYMENT = 'employment', 'ملفات موظفين'
        ACADEMIC = 'academic', 'ملفات أكاديمية'
        FINANCIAL = 'financial', 'ملفات مالية'
        MEDIA = 'media', 'صور ومقاطع'
        OTHER = 'other', 'أخرى'

    title = models.CharField('العنوان', max_length=200)
    category = models.CharField('التصنيف', max_length=16, choices=Category.choices,
                                default=Category.DOCUMENTS)
    year = models.PositiveSmallIntegerField('السنة')
    description = models.TextField('الوصف', blank=True)
    file = models.FileField('الملف', upload_to=ARCHIVE_UPLOAD_DIR, null=True, blank=True,
                            max_length=255)
    external_url = models.URLField('رابط خارجي', max_length=255, blank=True)
    file_name = models.CharField('اسم الملف', max_length=200, blank=True)
    mime_type = models.CharField('النوع', max_length=100, blank=True)
    file_size = models.PositiveBigIntegerField('الحجم (بايت)', default=0)
    archived_on = models.DateField('تاريخ الأرشفة', default=timezone.localdate)

    class Meta:
        verbose_name = 'وثيقة مؤرشفة'
        verbose_name_plural = 'الأرشيف'
        db_table = 'operations_archive_document'
        ordering = ['-year', '-archived_on']

    def __str__(self):
        return self.title


class StoreProduct(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """منتج المتجر المدرسي - الكتب والزي والمستلزمات."""

    class Category(models.TextChoices):
        BOOKS = 'books', 'الكتب المدرسية'
        UNIFORM = 'uniform', 'الزي المدرسي'
        SUPPLIES = 'supplies', 'المستلزمات'
        ELECTRONICS = 'electronics', 'الإلكترونيات'
        STATIONERY = 'stationery', 'الأدوات المكتبية'

    name = models.CharField('اسم المنتج', max_length=120)
    category = models.CharField('الفئة', max_length=16, choices=Category.choices)
    cost_price = models.DecimalField('سعر التكلفة', max_digits=10, decimal_places=2,
                                   validators=[MinValueValidator(0)])
    selling_price = models.DecimalField('سعر البيع', max_digits=10, decimal_places=2,
                                     validators=[MinValueValidator(0)])
    quantity = models.PositiveIntegerField('الكمية', default=0)
    reorder_point = models.PositiveIntegerField('حد الطلب', default=10)
    description = models.TextField('الوصف', blank=True)
    image_url = models.URLField('رابط الصورة', blank=True)
    is_active = models.BooleanField('نشط', default=True)

    class Meta:
        verbose_name = 'منتج متجر'
        verbose_name_plural = 'منتجات المتجر'
        db_table = 'operations_store_product'
        ordering = ['name']
        constraints = [
            models.UniqueConstraint(fields=['school', 'name'],
                                    name='uniq_store_product_name_per_school'),
        ]
        indexes = [models.Index(fields=['school', 'category'], name='idx_store_product_category')]

    def __str__(self):
        return self.name

    @property
    def profit(self):
        return self.selling_price - self.cost_price

    @property
    def stock_status(self):
        if self.quantity == 0:
            return 'out'
        if self.quantity <= self.reorder_point:
            return 'low'
        return 'available'


class StoreSale(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """عملية بيع في المتجر - المتضمنة مع حساب الربح."""

    class PaymentMethod(models.TextChoices):
        CASH = 'cash', 'نقداً'
        CARD = 'card', 'بطاقة'
        CREDIT = 'credit', 'دائن'

    class Status(models.TextChoices):
        COMPLETED = 'completed', 'مكتمل'
        CANCELLED = 'cancelled', 'ملغي'

    customer_name = models.CharField('اسم العميل', max_length=120, blank=True)
    total_amount = models.DecimalField('المبلغ الإجمالي', max_digits=12, decimal_places=2,
                                 validators=[MinValueValidator(0)])
    payment_method = models.CharField('طريقة الدفع', max_length=12, choices=PaymentMethod.choices,
                                  default=PaymentMethod.CASH)
    status = models.CharField('الحالة', max_length=16, choices=Status.choices,
                              default=Status.COMPLETED)
    notes = models.TextField('ملاحظات', blank=True)

    class Meta:
        verbose_name = 'عملية بيع'
        verbose_name_plural = 'عمليات البيع'
        db_table = 'operations_store_sale'
        ordering = ['-created_at']
        indexes = [models.Index(fields=['school', 'created_at'], name='idx_store_sale_date')]

    def __str__(self):
        return f'بيع #{self.id} - {self.total_amount}'


class SaleItem(SchoolScopedModel, TimeStampedModel):
    """عنصر في عملية بيع - المنتج والكمية والسعر وقت البيع."""

    sale = models.ForeignKey(StoreSale, on_delete=models.CASCADE, related_name='items',
                             verbose_name='عملية البيع')
    product = models.ForeignKey(StoreProduct, on_delete=models.PROTECT, related_name='sale_items',
                               verbose_name='المنتج')
    quantity = models.PositiveIntegerField('الكمية', validators=[MinValueValidator(1)])
    unit_price = models.DecimalField('سعر الوحدة', max_digits=10, decimal_places=2,
                                   validators=[MinValueValidator(0)])
    subtotal = models.DecimalField('المجموع الفرعي', max_digits=12, decimal_places=2)

    class Meta:
        verbose_name = 'عنصر بيع'
        verbose_name_plural = 'عناصر البيع'
        db_table = 'operations_sale_item'
        ordering = ['sale', 'product']

    def __str__(self):
        return f'{self.product} x{self.quantity}'


class Resource(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """مورد مدرسي شامل - غرف، مختبرات، أجهزة، مرافق رياضية، مكتبة."""

    class ResourceType(models.TextChoices):
        MEETING_ROOM = 'meeting_room', 'غرفة اجتماعات'
        LAB = 'lab', 'مختبر'
        COMPUTER = 'computer', 'جهاز حاسوب'
        SPORTS = 'sports', 'مرافق رياضية'
        LIBRARY = 'library', 'مكتبة'
        CLASSROOM = 'classroom', 'فصل دراسي'

    class Status(models.TextChoices):
        AVAILABLE = 'available', 'متاح'
        BOOKED = 'booked', 'محجوز'
        MAINTENANCE = 'maintenance', 'قيد الصيانة'

    name = models.CharField('اسم المورد', max_length=120)
    resource_type = models.CharField('نوع المورد', max_length=16, choices=ResourceType.choices)
    capacity = models.PositiveSmallIntegerField('السعة', default=30,
                                                validators=[MinValueValidator(1),
                                                            MaxValueValidator(2000)])
    status = models.CharField('الحالة', max_length=16, choices=Status.choices,
                              default=Status.AVAILABLE)
    location = models.CharField('الموقع', max_length=120, blank=True)
    description = models.TextField('الوصف', blank=True)
    amenities = models.TextField('المميزات', blank=True, help_text='سطر لكل ميزة')
    specs = models.JSONField('المواصفات', default=dict, blank=True)

    class Meta:
        verbose_name = 'مورد'
        verbose_name_plural = 'الموارد'
        db_table = 'operations_resource'
        ordering = ['name']
        constraints = [
            models.UniqueConstraint(fields=['school', 'name'],
                                    name='uniq_resource_name_per_school'),
        ]
        indexes = [models.Index(fields=['school', 'resource_type', 'status'],
                                name='idx_resource_type_status')]

    def __str__(self):
        return self.name

    @property
    def amenities_list(self):
        return [line.strip() for line in self.amenities.splitlines() if line.strip()]


class ResourceBooking(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """حجز مورد شامل - مع التكرار والتذكيرات."""

    class Status(models.TextChoices):
        PENDING = 'pending', 'قيد الانتظار'
        CONFIRMED = 'confirmed', 'مؤكد'
        COMPLETED = 'completed', 'مكتمل'
        CANCELLED = 'cancelled', 'ملغي'

    class Recurrence(models.TextChoices):
        NONE = 'none', 'بدون تكرار'
        DAILY = 'daily', 'يومي'
        WEEKLY = 'weekly', 'أسبوعي'
        MONTHLY = 'monthly', 'شهري'

    class Reminder(models.TextChoices):
        NONE = 'none', 'بدون تذكير'
        MIN_15 = '15min', 'قبل 15 دقيقة'
        MIN_30 = '30min', 'قبل 30 دقيقة'
        HOUR_1 = '1hour', 'قبل ساعة'
        DAY_1 = '1day', 'قبل يوم'

    resource = models.ForeignKey(Resource, on_delete=models.PROTECT, related_name='bookings',
                                 verbose_name='المورد')
    booker = models.ForeignKey('sx_accounts.User', null=True, blank=True,
                               on_delete=models.SET_NULL, related_name='resource_bookings',
                               verbose_name='الحاجز')
    purpose = models.CharField('الغرض', max_length=200)
    date = models.DateField('التاريخ')
    start_time = models.TimeField('وقت البداية')
    end_time = models.TimeField('وقت النهاية')
    duration = models.PositiveSmallIntegerField('المدة (ساعات)', default=1)
    participants_count = models.PositiveSmallIntegerField('عدد المشاركين', default=0)
    status = models.CharField('الحالة', max_length=16, choices=Status.choices,
                              default=Status.PENDING)
    notes = models.TextField('ملاحظات', blank=True)
    reminder = models.CharField('التذكير', max_length=16, choices=Reminder.choices,
                               default=Reminder.NONE)
    recurrence = models.CharField('التكرار', max_length=16, choices=Recurrence.choices,
                                 default=Recurrence.NONE)
    recurrence_end_date = models.DateField('نهاية التكرار', null=True, blank=True)

    class Meta:
        verbose_name = 'حجز مورد'
        verbose_name_plural = 'حجوزات الموارد'
        db_table = 'operations_resource_booking'
        ordering = ['-date', 'start_time']
        indexes = [
            models.Index(fields=['resource', 'date'], name='idx_resbooking_resource_date'),
            models.Index(fields=['date', 'status'], name='idx_resbooking_date_status'),
        ]

    def __str__(self):
        return f'{self.resource} — {self.date} {self.start_time}'

    @property
    def is_confirmed(self):
        return self.status == self.Status.CONFIRMED

    @property
    def is_active(self):
        return self.status in [self.Status.PENDING, self.Status.CONFIRMED]


class SchoolTrip(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """رحلة مدرسية - تعليمية، ترفيهية، رياضية، ثقافية."""

    class Category(models.TextChoices):
        EDUCATIONAL = 'educational', 'تعليمية'
        RECREATIONAL = 'recreational', 'ترفيهية'
        SPORTS = 'sports', 'رياضية'
        CULTURAL = 'cultural', 'ثقافية'

    class Status(models.TextChoices):
        PLANNED = 'planned', 'مخطط'
        OPEN = 'open', 'مفتوح للتسجيل'
        CLOSED = 'closed', 'مغلق'
        COMPLETED = 'completed', 'مكتمل'
        CANCELLED = 'cancelled', 'ملغي'

    name = models.CharField('اسم الرحلة', max_length=120)
    category = models.CharField('الفئة', max_length=16, choices=Category.choices)
    destination = models.CharField('الوجهة', max_length=200)
    date = models.DateField('التاريخ')
    departure_time = models.TimeField('وقت المغادرة')
    return_time = models.TimeField('وقت العودة')
    price = models.DecimalField('السعر', max_digits=10, decimal_places=2,
                                validators=[MinValueValidator(0)])
    max_participants = models.PositiveIntegerField('الحد الأقصى للمشاركين',
                                                   validators=[MinValueValidator(1)])
    min_participants = models.PositiveIntegerField('الحد الأدنى للمشاركين',
                                                   null=True, blank=True,
                                                   validators=[MinValueValidator(1)])
    current_participants = models.PositiveIntegerField('المسجلين حالياً', default=0)
    description = models.TextField('الوصف', blank=True)
    vehicle = models.ForeignKey('Vehicle', null=True, blank=True,
                               on_delete=models.SET_NULL, related_name='trips',
                               verbose_name='المركبة')
    supervisors = models.TextField('المشرفون', blank=True,
                                  help_text='أسماء المشرفين مفصولة بفاصلة')
    notes = models.TextField('ملاحظات', blank=True)
    status = models.CharField('الحالة', max_length=16, choices=Status.choices,
                              default=Status.PLANNED)

    class Meta:
        verbose_name = 'رحلة مدرسية'
        verbose_name_plural = 'الرحلات المدرسية'
        db_table = 'operations_school_trip'
        ordering = ['-date']
        indexes = [
            models.Index(fields=['school', 'status', 'date'],
                        name='idx_trip_status_date'),
            models.Index(fields=['school', 'category'], name='idx_trip_category'),
        ]

    def __str__(self):
        return f'{self.name} — {self.date}'


class TripEnrollment(SchoolScopedModel, TimeStampedModel):
    """تسجيل طالب في رحلة."""

    class PaymentStatus(models.TextChoices):
        PENDING = 'pending', 'معلق'
        PAID = 'paid', 'مدفوع'
        CANCELLED = 'cancelled', 'ملغي'

    class Status(models.TextChoices):
        PENDING = 'pending', 'معلق'
        CONFIRMED = 'confirmed', 'مؤكد'
        CANCELLED = 'cancelled', 'ملغي'

    trip = models.ForeignKey(SchoolTrip, on_delete=models.CASCADE,
                           related_name='enrollments', verbose_name='الرحلة')
    student = models.ForeignKey('sx_students.Student', on_delete=models.CASCADE,
                              related_name='trip_enrollments', verbose_name='الطالب')
    payment_status = models.CharField('حالة الدفع', max_length=16,
                                     choices=PaymentStatus.choices,
                                     default=PaymentStatus.PENDING)
    status = models.CharField('الحالة', max_length=16, choices=Status.choices,
                              default=Status.PENDING)
    notes = models.TextField('ملاحظات', blank=True)

    class Meta:
        verbose_name = 'تسجيل رحلة'
        verbose_name_plural = 'تسجيلات الرحلات'
        db_table = 'operations_trip_enrollment'
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(fields=['trip', 'student'],
                                    name='uniq_student_trip_enrollment'),
        ]
        indexes = [
            models.Index(fields=['trip', 'status'], name='idx_enrollment_trip_status'),
            models.Index(fields=['student', 'status'], name='idx_enrollment_student_status'),
        ]

    def __str__(self):
        return f'{self.student} — {self.trip}'


class Vehicle(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """مركبة للرحلات المدرسية."""

    class VehicleType(models.TextChoices):
        BUS = 'bus', 'حافلة'
        MINIBUS = 'minibus', 'ميني باص'
        VAN = 'van', 'شاحنة صغيرة'
        CAR = 'car', 'سيارة'

    class Status(models.TextChoices):
        AVAILABLE = 'available', 'متاحة'
        BUSY = 'busy', 'مشغولة'
        MAINTENANCE = 'maintenance', 'صيانة'
        UNAVAILABLE = 'unavailable', 'غير متاحة'

    plate_number = models.CharField('رقم اللوحة', max_length=20, unique=True)
    vehicle_type = models.CharField('النوع', max_length=16, choices=VehicleType.choices)
    capacity = models.PositiveIntegerField('السعة', validators=[MinValueValidator(1)])
    model = models.CharField('الموديل', max_length=100, blank=True)
    driver_name = models.CharField('اسم السائق', max_length=120, blank=True)
    driver_phone = models.CharField('رقم السائق', max_length=20, blank=True)
    status = models.CharField('الحالة', max_length=16, choices=Status.choices,
                              default=Status.AVAILABLE)

    class Meta:
        verbose_name = 'مركبة'
        verbose_name_plural = 'المركبات'
        db_table = 'operations_vehicle'
        ordering = ['plate_number']
        indexes = [
            models.Index(fields=['school', 'status'], name='idx_vehicle_status'),
        ]

    def __str__(self):
        return f'{self.plate_number} — {self.get_vehicle_type_display()}'
