from django.db import models
from django.utils import timezone
from accounts.models import User


class TrainerProfile(models.Model):
    """ملف المدرب الشخصي مع المعلومات الإضافية"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='trainer_profile', verbose_name='المستخدم')
    bio = models.TextField(blank=True, null=True, verbose_name='نبذة')
    specialty = models.CharField(max_length=100, blank=True, null=True, verbose_name='التخصص')
    experience_years = models.PositiveIntegerField(default=0, verbose_name='سنوات الخبرة')
    certifications = models.TextField(blank=True, null=True, verbose_name='الشهادات')
    phone = models.CharField(max_length=20, blank=True, null=True, verbose_name='رقم الهاتف')
    email = models.EmailField(blank=True, null=True, verbose_name='البريد الإلكتروني')
    address = models.TextField(blank=True, null=True, verbose_name='العنوان')
    hourly_rate = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True, verbose_name='السعر بالساعة (د.ع)')
    rating = models.DecimalField(max_digits=3, decimal_places=2, default=0.0, verbose_name='التقييم')
    total_reviews = models.PositiveIntegerField(default=0, verbose_name='إجمالي التقييمات')
    is_available = models.BooleanField(default=True, verbose_name='متاح للتدريب')
    max_trainees = models.PositiveIntegerField(default=50, verbose_name='الحد الأقصى للمتدربين')
    profile_image = models.URLField(blank=True, null=True, verbose_name='صورة الملف الشخصي')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'ملف المدرب'
        verbose_name_plural = 'ملفات المدربين'

    def __str__(self):
        return f'مدرب: {self.user.username}'

    def get_current_trainees_count(self):
        """عدد المتدربين الحاليين"""
        return TraineeLink.objects.filter(trainer=self.user, is_active=True).count()

    def get_average_rating(self):
        """الحصول على متوسط التقييم"""
        reviews = Review.objects.filter(rated_user=self.user)
        if reviews.exists():
            return reviews.aggregate(models.Avg('rating'))['rating__avg'] or 0.0
        return 0.0

    def update_rating(self):
        """تحديث تقييم المدرب"""
        reviews = Review.objects.filter(rated_user=self.user)
        self.rating = self.get_average_rating()
        self.total_reviews = reviews.count()
        self.save(update_fields=['rating', 'total_reviews'])


class TraineeLink(models.Model):
    """ربط المدرب بالمتدرب"""
    trainer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='linked_trainees', verbose_name='المدرب')
    trainee = models.ForeignKey(User, on_delete=models.CASCADE, related_name='linked_trainers', verbose_name='المتدرب')
    linked_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الربط')
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    start_date = models.DateField(verbose_name='تاريخ البدء', blank=True, null=True)
    end_date = models.DateField(verbose_name='تاريخ الانتهاء', blank=True, null=True)
    notes = models.TextField(blank=True, null=True, verbose_name='ملاحظات')
    
    class Meta:
        verbose_name = 'ربط مدرب-متدرب'
        verbose_name_plural = 'روابط المدربين-المتدربين'
        unique_together = ['trainer', 'trainee']
    
    def __str__(self):
        return f'{self.trainer.username} -> {self.trainee.username}'
    
    def is_expired(self):
        """التحقق من انتهاء العلاقة"""
        if self.end_date:
            return timezone.now().date() > self.end_date
        return False


class TrainingProgram(models.Model):
    """البرامج التدريبية"""
    PROGRAM_TYPES = [
        ('muscle_gain', 'تضخيم العضلات'),
        ('weight_loss', 'نزول الوزن'),
        ('fitness', 'لياقة عامة'),
        ('strength', 'قوة'),
        ('endurance', 'تحمل'),
        ('custom', 'مخصص'),
    ]
    
    DIFFICULTY_LEVELS = [
        ('beginner', 'مبتدئ'),
        ('intermediate', 'متوسط'),
        ('advanced', 'متقدم'),
    ]
    
    trainer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='programs', verbose_name='المدرب')
    name = models.CharField(max_length=100, verbose_name='اسم البرنامج')
    program_type = models.CharField(max_length=20, choices=PROGRAM_TYPES, verbose_name='نوع البرنامج')
    difficulty_level = models.CharField(max_length=20, choices=DIFFICULTY_LEVELS, default='beginner', verbose_name='مستوى الصعوبة')
    description = models.TextField(blank=True, null=True, verbose_name='الوصف')
    duration_weeks = models.PositiveIntegerField(default=8, verbose_name='المدة (أسابيع)')
    sessions_per_week = models.PositiveIntegerField(default=3, verbose_name='جلسات في الأسبوع')
    estimated_calories = models.PositiveIntegerField(default=300, verbose_name='السعرات المحروقة (لكل جلسة)')
    cover_image = models.URLField(blank=True, null=True, verbose_name='صورة الغلاف')
    is_public = models.BooleanField(default=False, verbose_name='عام')
    price = models.DecimalField(max_digits=10, decimal_places=2, default=25000, verbose_name='السعر (د.ع)')
    rating = models.DecimalField(max_digits=3, decimal_places=2, default=0.0, verbose_name='التقييم')
    total_reviews = models.PositiveIntegerField(default=0, verbose_name='إجمالي التقييمات')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')
    
    class Meta:
        verbose_name = 'برنامج تدريبي'
        verbose_name_plural = 'البرامج التدريبية'
    
    def __str__(self):
        return self.name
    
    def get_average_rating(self):
        """الحصول على متوسط التقييم"""
        reviews = ProgramReview.objects.filter(program=self)
        if reviews.exists():
            return reviews.aggregate(models.Avg('rating'))['rating__avg'] or 0.0
        return 0.0
    
    def update_rating(self):
        """تحديث تقييم البرنامج"""
        reviews = ProgramReview.objects.filter(program=self)
        self.rating = self.get_average_rating()
        self.total_reviews = reviews.count()
        self.save(update_fields=['rating', 'total_reviews'])


class Exercise(models.Model):
    """التمارين"""
    MUSCLE_GROUPS = [
        ('chest', 'الصدر'),
        ('back', 'الظهر'),
        ('shoulders', 'الأكتاف'),
        ('arms', 'الذراعين'),
        ('legs', 'الساقين'),
        ('core', 'الجذع'),
        ('full_body', 'الجسم بالكامل'),
    ]
    
    program = models.ForeignKey(TrainingProgram, on_delete=models.CASCADE, related_name='exercises', verbose_name='البرنامج')
    name = models.CharField(max_length=100, verbose_name='اسم التمرين')
    muscle_group = models.CharField(max_length=20, choices=MUSCLE_GROUPS, default='chest', verbose_name='مجموعة العضلات')
    sets = models.PositiveIntegerField(default=3, verbose_name='المجموعات')
    reps = models.CharField(max_length=50, default='10-12', verbose_name='التكرارات')
    weight = models.CharField(max_length=50, blank=True, null=True, verbose_name='الوزن')
    rest_time = models.CharField(max_length=20, default='60 ثانية', verbose_name='وقت الراحة')
    notes = models.TextField(blank=True, null=True, verbose_name='ملاحظات')
    video_url = models.URLField(blank=True, null=True, verbose_name='رابط الفيديو')
    order = models.PositiveIntegerField(default=0, verbose_name='الترتيب')
    is_warmup = models.BooleanField(default=False, verbose_name='تمرين إحماء')
    is_cooldown = models.BooleanField(default=False, verbose_name='تمرين تهدئة')
    
    class Meta:
        verbose_name = 'تمرين'
        verbose_name_plural = 'التمارين'
        ordering = ['order']
    
    def __str__(self):
        return self.name


class DietPlan(models.Model):
    """الخطط الغذائية"""
    MEAL_TYPES = [
        ('breakfast', 'فطور'),
        ('lunch', 'غداء'),
        ('dinner', 'عشاء'),
        ('snack', 'وجبة خفيفة'),
    ]
    
    trainer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='diet_plans', verbose_name='المدرب')
    trainee = models.ForeignKey(User, on_delete=models.CASCADE, related_name='assigned_diet_plans', verbose_name='المتدرب', blank=True, null=True)
    name = models.CharField(max_length=100, verbose_name='اسم الخطة')
    daily_calories = models.PositiveIntegerField(default=2000, verbose_name='السعرات اليومية')
    protein_grams = models.PositiveIntegerField(default=150, verbose_name='البروتين (جرام)')
    carbs_grams = models.PositiveIntegerField(default=200, verbose_name='الكربوهيدرات (جرام)')
    fat_grams = models.PositiveIntegerField(default=60, verbose_name='الدهون (جرام)')
    water_liters = models.PositiveIntegerField(default=3, verbose_name='الماء (لتر)')
    notes = models.TextField(blank=True, null=True, verbose_name='ملاحظات')
    is_public = models.BooleanField(default=False, verbose_name='عام')
    price = models.DecimalField(max_digits=10, decimal_places=2, default=25000, verbose_name='السعر (د.ع)')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')
    
    class Meta:
        verbose_name = 'خطة غذائية'
        verbose_name_plural = 'الخطط الغذائية'
    
    def __str__(self):
        return self.name


class Meal(models.Model):
    """الوجبات الغذائية"""
    diet_plan = models.ForeignKey(DietPlan, on_delete=models.CASCADE, related_name='diet_meals', verbose_name='الخطة الغذائية')
    meal_type = models.CharField(max_length=20, choices=DietPlan.MEAL_TYPES, verbose_name='نوع الوجبة')
    name = models.CharField(max_length=100, verbose_name='اسم الوجبة')
    description = models.TextField(verbose_name='وصف الوجبة')
    calories = models.PositiveIntegerField(verbose_name='السعرات')
    protein_grams = models.DecimalField(max_digits=5, decimal_places=2, verbose_name='البروتين (جرام)')
    carbs_grams = models.DecimalField(max_digits=5, decimal_places=2, verbose_name='الكربوهيدرات (جرام)')
    fat_grams = models.DecimalField(max_digits=5, decimal_places=2, verbose_name='الدهون (جرام)')
    preparation_time = models.PositiveIntegerField(verbose_name='وقت التحضير (دقائق)')
    image_url = models.URLField(blank=True, null=True, verbose_name='صورة الوجبة')
    order = models.PositiveIntegerField(default=0, verbose_name='الترتيب')
    
    class Meta:
        verbose_name = 'وجبة'
        verbose_name_plural = 'الوجبات'
        ordering = ['meal_type', 'order']
    
    def __str__(self):
        return f'{self.diet_plan.name} - {self.get_meal_type_display()}'


class TrainerSchedule(models.Model):
    """جدول المدرب"""
    trainer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='trainer_schedules', verbose_name='المدرب')
    day_of_week = models.PositiveIntegerField(
        choices=[(i, day) for i, day in enumerate(['الإثنين', 'الثلاثاء', 'الأربعاء', 'الخميس', 'الجمعة', 'السبت', 'الأحد'])],
        verbose_name='اليوم'
    )
    start_time = models.TimeField(verbose_name='وقت البدء')
    end_time = models.TimeField(verbose_name='وقت الانتهاء')
    is_available = models.BooleanField(default=True, verbose_name='متاح')
    notes = models.TextField(blank=True, null=True, verbose_name='ملاحظات')
    
    class Meta:
        verbose_name = 'جدول مدرب'
        verbose_name_plural = 'جداول المدربين'
        unique_together = ['trainer', 'day_of_week', 'start_time', 'end_time']
    
    def __str__(self):
        return f'{self.trainer.username} - {self.get_day_of_week_display()}'


class TrainerReview(models.Model):
    """تقييمات المدرب"""
    trainer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='trainer_reviews', verbose_name='المدرب')
    trainee = models.ForeignKey(User, on_delete=models.CASCADE, related_name='trainee_reviews', verbose_name='المتدرب')
    rating = models.PositiveIntegerField(
        choices=[(i, f'{i}/5') for i in range(1, 6)],
        verbose_name='التقييم'
    )
    comment = models.TextField(verbose_name='التعليق')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ التقييم')

    class Meta:
        verbose_name = 'تقييم مدرب'
        verbose_name_plural = 'تقييمات المدربين'
        unique_together = ['trainer', 'trainee']

    def __str__(self):
        return f'{self.trainee.username} - {self.trainer.username} ({self.rating}/5)'

    def save(self, *args, **kwargs):
        """حفظ التقييم وتحديث تقييم المدرب"""
        super().save(*args, **kwargs)
        # تحديث تقييم المدرب
        trainer_profile = self.trainer.trainer_profile
        trainer_profile.update_rating()


class ProgramReview(models.Model):
    """تقييمات البرامج"""
    program = models.ForeignKey(TrainingProgram, on_delete=models.CASCADE, related_name='reviews', verbose_name='البرنامج')
    trainee = models.ForeignKey(User, on_delete=models.CASCADE, related_name='program_reviews', verbose_name='المتدرب')
    rating = models.PositiveIntegerField(
        choices=[(i, f'{i}/5') for i in range(1, 6)],
        verbose_name='التقييم'
    )
    comment = models.TextField(verbose_name='التعليق')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ التقييم')
    
    class Meta:
        verbose_name = 'تقييم برنامج'
        verbose_name_plural = 'تقييمات البرامج'
        unique_together = ['program', 'trainee']
    
    def __str__(self):
        return f'{self.trainee.username} - {self.program.name} ({self.rating}/5)'
    
    def save(self, *args, **kwargs):
        """حفظ التقييم وتحديث تقييم البرنامج"""
        super().save(*args, **kwargs)
        # تحديث تقييم البرنامج
        self.program.update_rating()


class TrainerIncome(models.Model):
    """إيرادات المدرب"""
    trainer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='income_records', verbose_name='المدرب')
    source = models.CharField(
        max_length=20,
        choices=[
            ('training', 'تدريب'),
            ('program', 'برنامج'),
            ('diet_plan', 'خطة غذائية'),
            ('other', 'أخرى'),
        ],
        verbose_name='المصدر'
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='المبلغ (د.ع)')
    date = models.DateField(verbose_name='التاريخ')
    description = models.TextField(blank=True, null=True, verbose_name='الوصف')
    is_confirmed = models.BooleanField(default=False, verbose_name='مؤكد')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    
    class Meta:
        verbose_name = 'إيراد مدرب'
        verbose_name_plural = 'إيرادات المدربين'
        ordering = ['-date']
    
    def __str__(self):
        return f'{self.trainer.username} - {self.amount} د.ع'


class DietMeal(models.Model):
    """الوجبات في الخطة الغذائية"""
    MEAL_TYPES = [
        ('breakfast', 'فطور'),
        ('snack1', 'وجبة خفيفة 1'),
        ('lunch', 'غداء'),
        ('snack2', 'وجبة خفيفة 2'),
        ('dinner', 'عشاء'),
    ]
    
    diet_plan = models.ForeignKey(DietPlan, on_delete=models.CASCADE, related_name='meals', verbose_name='الخطة الغذائية')
    meal_type = models.CharField(max_length=10, choices=MEAL_TYPES, verbose_name='نوع الوجبة')
    food_items = models.TextField(verbose_name='المكونات')
    calories = models.PositiveIntegerField(default=0, verbose_name='السعرات')
    
    class Meta:
        verbose_name = 'وجبة'
        verbose_name_plural = 'الوجبات'
    
    def __str__(self):
        return f'{self.get_meal_type_display()} - {self.diet_plan.name}'


class Schedule(models.Model):
    """جدول التدريب"""
    DAY_CHOICES = [
        ('saturday', 'السبت'),
        ('sunday', 'الأحد'),
        ('monday', 'الإثنين'),
        ('tuesday', 'الثلاثاء'),
        ('wednesday', 'الأربعاء'),
        ('thursday', 'الخميس'),
        ('friday', 'الجمعة'),
    ]
    
    trainer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='schedules', verbose_name='المدرب')
    day = models.CharField(max_length=10, choices=DAY_CHOICES, verbose_name='اليوم')
    start_time = models.TimeField(verbose_name='وقت البدء')
    end_time = models.TimeField(verbose_name='وقت الانتهاء')
    activity = models.CharField(max_length=200, verbose_name='النشاط')
    is_available = models.BooleanField(default=True, verbose_name='متاح')
    
    class Meta:
        verbose_name = 'موعد'
        verbose_name_plural = 'المواعيد'
        ordering = ['day', 'start_time']
    
    def __str__(self):
        return f'{self.get_day_display()} - {self.start_time.strftime("%H:%M")}'


class TraineeArchive(models.Model):
    """أرشيف المتدرب - حفظ كامل معلومات المتدرب"""
    ARCHIVE_STATUS = [
        ('active', 'نشط'),
        ('inactive', 'غير نشط'),
        ('completed', 'مكتمل'),
        ('suspended', 'موقوف'),
    ]
    
    trainee = models.ForeignKey(User, on_delete=models.CASCADE, related_name='archive_records', verbose_name='المتدرب')
    trainer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='archived_trainees', verbose_name='المدرب')
    archive_date = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الأرشفة')
    status = models.CharField(max_length=20, choices=ARCHIVE_STATUS, default='active', verbose_name='الحالة')
    notes = models.TextField(blank=True, null=True, verbose_name='ملاحظات')
    
    # معلومات المتدرب الأساسية
    trainee_name = models.CharField(max_length=200, verbose_name='اسم المتدرب')
    trainee_username = models.CharField(max_length=150, verbose_name='اسم المستخدم')
    trainee_email = models.EmailField(blank=True, null=True, verbose_name='البريد الإلكتروني')
    trainee_phone = models.CharField(max_length=20, blank=True, null=True, verbose_name='رقم الهاتف')
    trainee_age = models.PositiveIntegerField(blank=True, null=True, verbose_name='العمر')
    trainee_height = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True, verbose_name='الطول (سم)')
    trainee_weight = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True, verbose_name='الوزن (كجم)')
    trainee_goal = models.CharField(max_length=200, blank=True, null=True, verbose_name='الهدف')
    
    # معلومات الاشتراكات
    total_subscriptions = models.PositiveIntegerField(default=0, verbose_name='إجمالي الاشتراكات')
    total_paid = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='إجمالي المدفوعات')
    last_subscription_date = models.DateTimeField(blank=True, null=True, verbose_name='تاريخ آخر اشتراك')
    
    # معلومات الحضور والتقدم
    total_attendance = models.PositiveIntegerField(default=0, verbose_name='إجمالي الحضور')
    last_attendance_date = models.DateTimeField(blank=True, null=True, verbose_name='تاريخ آخر حضور')
    total_progress_records = models.PositiveIntegerField(default=0, verbose_name='إجمالي سجلات التقدم')
    
    # معلومات البرامج والخطط
    total_programs = models.PositiveIntegerField(default=0, verbose_name='إجمالي البرامج')
    total_diet_plans = models.PositiveIntegerField(default=0, verbose_name='إجمالي الخطط الغذائية')
    
    class Meta:
        verbose_name = 'أرشيف متدرب'
        verbose_name_plural = 'أرشيف المتدربين'
        ordering = ['-archive_date']
    
    def __str__(self):
        return f'{self.trainee_name} - {self.archive_date.strftime("%Y-%m-%d")}'


class ArchivedSubscription(models.Model):
    """أرشيف الاشتراكات"""
    archive = models.ForeignKey(TraineeArchive, on_delete=models.CASCADE, related_name='archived_subscriptions', verbose_name='الأرشيف')
    original_subscription_id = models.PositiveIntegerField(blank=True, null=True, verbose_name='معرف الاشتراك الأصلي')
    
    plan_type = models.CharField(max_length=20, verbose_name='نوع الاشتراك')
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='السعر')
    paid_amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='المبلغ المدفوع')
    trainer_commission = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='عمولة المدرب')
    
    start_date = models.DateField(verbose_name='تاريخ البدء')
    end_date = models.DateField(blank=True, null=True, verbose_name='تاريخ الانتهاء')
    is_paid = models.BooleanField(default=False, verbose_name='مدفوع بالكامل')
    is_active = models.BooleanField(default=False, verbose_name='نشط')
    
    created_at = models.DateTimeField(verbose_name='تاريخ الإنشاء')
    archived_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الأرشفة')
    
    class Meta:
        verbose_name = 'اشتراك مؤرشف'
        verbose_name_plural = 'الاشتراكات المؤرشفة'
        ordering = ['-archived_at']


class ArchivedAttendance(models.Model):
    """أرشيف الحضور"""
    archive = models.ForeignKey(TraineeArchive, on_delete=models.CASCADE, related_name='archived_attendance', verbose_name='الأرشيف')
    original_attendance_id = models.PositiveIntegerField(blank=True, null=True, verbose_name='معرف الحضور الأصلي')
    
    date = models.DateField(verbose_name='التاريخ')
    time = models.TimeField(verbose_name='الوقت')
    is_present = models.BooleanField(default=True, verbose_name='حاضر')
    notes = models.TextField(blank=True, null=True, verbose_name='ملاحظات')
    
    created_at = models.DateTimeField(verbose_name='تاريخ التسجيل')
    archived_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الأرشفة')
    
    class Meta:
        verbose_name = 'سجل حضور مؤرشف'
        verbose_name_plural = 'سجلات الحضور المؤرشفة'
        ordering = ['-date', '-time']


class ArchivedProgress(models.Model):
    """أرشيف التقدم"""
    archive = models.ForeignKey(TraineeArchive, on_delete=models.CASCADE, related_name='archived_progress', verbose_name='الأرشيف')
    original_progress_id = models.PositiveIntegerField(blank=True, null=True, verbose_name='معرف التقدم الأصلي')
    
    date = models.DateField(verbose_name='التاريخ')
    weight = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True, verbose_name='الوزن (كجم)')
    muscle_percentage = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True, verbose_name='نسبة العضلات (%)')
    fat_percentage = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True, verbose_name='نسبة الدهون (%)')
    notes = models.TextField(blank=True, null=True, verbose_name='ملاحظات')
    
    created_at = models.DateTimeField(verbose_name='تاريخ التسجيل')
    archived_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الأرشفة')
    
    class Meta:
        verbose_name = 'سجل تقدم مؤرشف'
        verbose_name_plural = 'سجلات التقدم المؤرشفة'
        ordering = ['-date']


class ArchivedProgram(models.Model):
    """أرشيف البرامج التدريبية"""
    archive = models.ForeignKey(TraineeArchive, on_delete=models.CASCADE, related_name='archived_programs', verbose_name='الأرشيف')
    original_program_id = models.PositiveIntegerField(blank=True, null=True, verbose_name='معرف البرنامج الأصلي')
    
    program_name = models.CharField(max_length=200, verbose_name='اسم البرنامج')
    program_type = models.CharField(max_length=20, verbose_name='نوع البرنامج')
    difficulty_level = models.CharField(max_length=20, verbose_name='مستوى الصعوبة')
    description = models.TextField(blank=True, null=True, verbose_name='الوصف')
    duration_weeks = models.PositiveIntegerField(verbose_name='المدة (أسابيع)')
    sessions_per_week = models.PositiveIntegerField(verbose_name='جلسات في الأسبوع')
    
    assigned_at = models.DateTimeField(verbose_name='تاريخ التخصيص')
    completed_at = models.DateTimeField(blank=True, null=True, verbose_name='تاريخ الإكمال')
    progress_percentage = models.PositiveIntegerField(default=0, verbose_name='نسبة الإنجاز')
    
    created_at = models.DateTimeField(verbose_name='تاريخ الإنشاء')
    archived_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الأرشفة')
    
    class Meta:
        verbose_name = 'برنامج تدريبي مؤرشف'
        verbose_name_plural = 'البرامج التدريبية المؤرشفة'
        ordering = ['-archived_at']


class ArchivedDietPlan(models.Model):
    """أرشيف الخطط الغذائية"""
    archive = models.ForeignKey(TraineeArchive, on_delete=models.CASCADE, related_name='archived_diet_plans', verbose_name='الأرشيف')
    original_diet_plan_id = models.PositiveIntegerField(blank=True, null=True, verbose_name='معرف الخطة الأصلي')
    
    plan_name = models.CharField(max_length=200, verbose_name='اسم الخطة')
    daily_calories = models.PositiveIntegerField(verbose_name='السعرات اليومية')
    protein_grams = models.PositiveIntegerField(verbose_name='البروتين (جرام)')
    carbs_grams = models.PositiveIntegerField(verbose_name='الكربوهيدرات (جرام)')
    fat_grams = models.PositiveIntegerField(verbose_name='الدهون (جرام)')
    water_liters = models.PositiveIntegerField(verbose_name='الماء (لتر)')
    notes = models.TextField(blank=True, null=True, verbose_name='ملاحظات')
    
    assigned_at = models.DateTimeField(verbose_name='تاريخ التخصيص')
    completed_at = models.DateTimeField(blank=True, null=True, verbose_name='تاريخ الإكمال')
    
    created_at = models.DateTimeField(verbose_name='تاريخ الإنشاء')
    archived_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الأرشفة')
    
    class Meta:
        verbose_name = 'خطة غذائية مؤرشفة'
        verbose_name_plural = 'الخطط الغذائية المؤرشفة'
        ordering = ['-archived_at']


# نظام المراسلة بين المدرب والمتدرب
class Message(models.Model):
    """نموذج الرسائل بين المدرب والمتدرب"""
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages', verbose_name='المرسل')
    receiver = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_messages', verbose_name='المستقبل')
    subject = models.CharField(max_length=200, verbose_name='الموضوع')
    content = models.TextField(verbose_name='المحتوى')
    is_read = models.BooleanField(default=False, verbose_name='تم القراءة')
    is_deleted_by_sender = models.BooleanField(default=False, verbose_name='محذوف من المرسل')
    is_deleted_by_receiver = models.BooleanField(default=False, verbose_name='محذوف من المستقبل')
    attachment = models.FileField(upload_to='message_attachments/', blank=True, null=True, verbose_name='مرفق')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإرسال')
    read_at = models.DateTimeField(blank=True, null=True, verbose_name='تاريخ القراءة')
    
    class Meta:
        verbose_name = 'رسالة'
        verbose_name_plural = 'الرسائل'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['sender', 'receiver']),
            models.Index(fields=['created_at']),
            models.Index(fields=['is_read']),
        ]
    
    def __str__(self):
        return f'رسالة من {self.sender.username} إلى {self.receiver.username}: {self.subject}'
    
    def mark_as_read(self):
        """تعليم الرسالة كمقروءة"""
        if not self.is_read:
            self.is_read = True
            self.read_at = timezone.now()
            self.save(update_fields=['is_read', 'read_at'])
    
    def get_unread_count(self, user):
        """عدد الرسائل غير المقروءة للمستخدم"""
        return Message.objects.filter(receiver=user, is_read=False, is_deleted_by_receiver=False).count()


class MessageThread(models.Model):
    """نموذج المحادثات المرتبطة"""
    participants = models.ManyToManyField(User, related_name='message_threads', verbose_name='المشاركون')
    last_message = models.ForeignKey(Message, on_delete=models.SET_NULL, null=True, blank=True, related_name='thread', verbose_name='آخر رسالة')
    subject = models.CharField(max_length=200, verbose_name='موضوع المحادثة')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')
    is_active = models.BooleanField(default=True, verbose_name='نشطة')
    
    class Meta:
        verbose_name = 'محادثة'
        verbose_name_plural = 'المحادثات'
        ordering = ['-updated_at']
    
    def __str__(self):
        return f'محادثة: {self.subject}'
    
    def get_other_participant(self, user):
        """الحصول على المشارك الآخر في المحادثة"""
        return self.participants.exclude(id=user.id).first()
    
    def get_unread_count(self, user):
        """عدد الرسائل غير المقروءة في المحادثة"""
        return Message.objects.filter(
            thread=self,
            receiver=user,
            is_read=False,
            is_deleted_by_receiver=False
        ).count()
    
    def update_last_message(self, message):
        """تحديث آخر رسالة في المحادثة"""
        self.last_message = message
        self.save(update_fields=['last_message', 'updated_at'])


class MessageAttachment(models.Model):
    """نموذج مرفقات الرسائل"""
    message = models.ForeignKey(Message, on_delete=models.CASCADE, related_name='attachments', verbose_name='الرسالة')
    file = models.FileField(upload_to='message_attachments/', verbose_name='الملف')
    filename = models.CharField(max_length=255, verbose_name='اسم الملف')
    file_size = models.PositiveIntegerField(verbose_name='حجم الملف (بايت)')
    file_type = models.CharField(max_length=100, verbose_name='نوع الملف')
    uploaded_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الرفع')

    class Meta:
        verbose_name = 'مرفق رسالة'
        verbose_name_plural = 'مرفقات الرسائل'
        ordering = ['-uploaded_at']
        abstract = True  # Make abstract to avoid duplicate registration

    def __str__(self):
        return f'مرفق: {self.filename}'

    def get_file_size_display(self):
        """عرض حجم الملف بشكل مقروء"""
        if self.file_size < 1024:
            return f'{self.file_size} B'
        elif self.file_size < 1024 * 1024:
            return f'{self.file_size / 1024:.1f} KB'
        else:
            return f'{self.file_size / (1024 * 1024):.1f} MB'


class TrainerInstruction(models.Model):
    """تعليمات المدرب - عامة ورياضية"""
    INSTRUCTION_TYPE_CHOICES = [
        ('general', 'تعليمات عامة'),
        ('sports', 'تعليمات رياضية'),
    ]
    
    trainer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='instructions', verbose_name='المدرب')
    title = models.CharField(max_length=200, verbose_name='عنوان التعليمة')
    content = models.TextField(verbose_name='محتوى التعليمة')
    instruction_type = models.CharField(max_length=20, choices=INSTRUCTION_TYPE_CHOICES, default='general', verbose_name='نوع التعليمة')
    is_active = models.BooleanField(default=True, verbose_name='نشطة')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')
    
    class Meta:
        verbose_name = 'تعليمة المدرب'
        verbose_name_plural = 'تعليمات المدرب'
        ordering = ['-created_at']
    
    def __str__(self):
        return f'{self.get_instruction_type_display()}: {self.title}'


class Announcement(models.Model):
    """إعلانات ونشاطات المدرب"""
    ANNOUNCEMENT_TYPE_CHOICES = [
        ('announcement', 'إعلان'),
        ('activity', 'نشاط'),
        ('event', 'حدث'),
        ('offer', 'عرض'),
    ]
    
    trainer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='announcements', verbose_name='المدرب')
    title = models.CharField(max_length=200, verbose_name='العنوان')
    content = models.TextField(verbose_name='المحتوى')
    announcement_type = models.CharField(max_length=20, choices=ANNOUNCEMENT_TYPE_CHOICES, default='announcement', verbose_name='نوع الإعلان')
    image = models.ImageField(upload_to='announcements/', blank=True, null=True, verbose_name='صورة')
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    start_date = models.DateTimeField(blank=True, null=True, verbose_name='تاريخ البدء')
    end_date = models.DateTimeField(blank=True, null=True, verbose_name='تاريخ الانتهاء')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')
    
    class Meta:
        verbose_name = 'إعلان'
        verbose_name_plural = 'إعلانات ونشاطات'
        ordering = ['-created_at']
    
    def __str__(self):
        return f'{self.get_announcement_type_display()}: {self.title}'
    
    def is_currently_active(self):
        """التحقق من أن الإعلان نشط حالياً"""
        from django.utils import timezone
        now = timezone.now()
        
        if not self.is_active:
            return False
        
        if self.start_date and now < self.start_date:
            return False
        
        if self.end_date and now > self.end_date:
            return False
        
        return True


class NotificationPreference(models.Model):
    """تفضيلات الإشعارات للمستخدمين"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='notification_prefs')
    
    # إشعارات البريد الإلكتروني
    email_new_trainee = models.BooleanField(default=True, verbose_name='متدرب جديد')
    email_subscription_expiring = models.BooleanField(default=True, verbose_name='اشتراك ينتهي')
    email_payment_received = models.BooleanField(default=True, verbose_name='استلام دفعة')
    email_new_message = models.BooleanField(default=False, verbose_name='رسالة جديدة')
    email_daily_summary = models.BooleanField(default=False, verbose_name='ملخص يومي')
    
    # إشعارات داخل التطبيق
    app_new_trainee = models.BooleanField(default=True, verbose_name='متدرب جديد (تطبيق)')
    app_subscription_expiring = models.BooleanField(default=True, verbose_name='اشتراك ينتهي (تطبيق)')
    app_payment_received = models.BooleanField(default=True, verbose_name='استلام دفعة (تطبيق)')
    app_new_message = models.BooleanField(default=True, verbose_name='رسالة جديدة (تطبيق)')
    app_attendance_marked = models.BooleanField(default=True, verbose_name='تسجيل حضور (تطبيق)')
    
    # إشعارات SMS (للمدربين فقط)
    sms_urgent_only = models.BooleanField(default=False, verbose_name='SMS للعاجل فقط')
    sms_phone = models.CharField(max_length=20, blank=True, null=True, verbose_name='رقم الهاتف للSMS')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'تفضيلات الإشعارات'
        verbose_name_plural = 'تفضيلات الإشعارات'
    
    def __str__(self):
        return f'تفضيلات: {self.user.username}'


class GymSettings(models.Model):
    """إعدادات النظام العامة"""
    gym_name = models.CharField(max_length=100, default='IRAQ GYM', verbose_name='اسم النادي')
    gym_logo = models.ImageField(upload_to='gym/', blank=True, null=True, verbose_name='الشعار')
    gym_phone = models.CharField(max_length=20, blank=True, null=True, verbose_name='هاتف النادي')
    gym_address = models.TextField(blank=True, null=True, verbose_name='عنوان النادي')
    gym_email = models.EmailField(blank=True, null=True, verbose_name='بريد النادي')
    
    # إعدادات الاشتراكات
    default_subscription_days = models.PositiveIntegerField(default=30, verbose_name='أيام الاشتراك الافتراضية')
    enable_auto_renewal = models.BooleanField(default=False, verbose_name='تفعيل التجديد التلقائي')
    renewal_reminder_days = models.PositiveIntegerField(default=3, verbose_name='أيام تذكير التجديد')
    
    # إعدادات الحضور
    max_absence_days = models.PositiveIntegerField(default=7, verbose_name='أقصى أيام الغياب')
    auto_mark_absent = models.BooleanField(default=False, verbose_name='تعليم غياب تلقائي')
    
    # إعدادات المدفوعات
    payment_grace_period = models.PositiveIntegerField(default=3, verbose_name='فترة سماح الدفع (أيام)')
    late_payment_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='غرامة التأخير')
    
    # إعدادات الأمان
    require_approval_for_registration = models.BooleanField(default=False, verbose_name='موافقة على التسجيل')
    enable_captcha = models.BooleanField(default=False, verbose_name='تفعيل CAPTCHA')
    max_login_attempts = models.PositiveIntegerField(default=5, verbose_name='محاولات تسجيل الدخول')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'إعدادات النادي'
        verbose_name_plural = 'إعدادات النادي'
    
    def __str__(self):
        return self.gym_name
    
    @classmethod
    def get_settings(cls):
        """الحصول على الإعدادات أو إنشاء افتراضية"""
        settings, created = cls.objects.get_or_create(pk=1)
        return settings


# ==================== نماذج GYM الجديدة ====================

class PersonalTrainingProgram(models.Model):
    """برامج التدريب الشخصية"""
    DIFFICULTY_CHOICES = [
        ('beginner', 'مبتدئ'),
        ('intermediate', 'متوسط'),
        ('advanced', 'متقدم'),
    ]

    title = models.CharField(max_length=200, verbose_name='عنوان البرنامج')
    description = models.TextField(verbose_name='وصف البرنامج')
    difficulty = models.CharField(
        max_length=20,
        choices=DIFFICULTY_CHOICES,
        default='beginner',
        verbose_name='مستوى الصعوبة'
    )
    duration_weeks = models.PositiveIntegerField(verbose_name='المدة بالأسابيع')
    sessions_per_week = models.PositiveIntegerField(verbose_name='جلسات في الأسبوع')
    trainer = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='personal_training_programs',
        limit_choices_to={'account_type': 'trainer'},
        verbose_name='المدرب'
    )
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'برنامج تدريب شخصي'
        verbose_name_plural = 'برامج التدريب الشخصية'
        ordering = ['-created_at']

    def __str__(self):
        return self.title


class PersonalWorkoutSession(models.Model):
    """جلسة تدريب شخصية"""
    program = models.ForeignKey(
        PersonalTrainingProgram,
        on_delete=models.CASCADE,
        related_name='personal_sessions',
        verbose_name='البرنامج'
    )
    name = models.CharField(max_length=200, verbose_name='اسم الجلسة')
    description = models.TextField(blank=True, verbose_name='وصف الجلسة')
    day_of_week = models.CharField(max_length=20, verbose_name='يوم الأسبوع')
    order = models.PositiveIntegerField(verbose_name='الترتيب')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'جلسة تدريب شخصية'
        verbose_name_plural = 'جلسات التدريب الشخصية'
        ordering = ['order']

    def __str__(self):
        return f"{self.program.title} - {self.name}"


class PersonalExercise(models.Model):
    """تمرين شخصي"""
    session = models.ForeignKey(
        PersonalWorkoutSession,
        on_delete=models.CASCADE,
        related_name='personal_exercises',
        verbose_name='الجلسة'
    )
    name = models.CharField(max_length=200, verbose_name='اسم التمرين')
    description = models.TextField(blank=True, verbose_name='وصف التمرين')
    sets = models.PositiveIntegerField(verbose_name='المجموعات')
    reps = models.CharField(max_length=50, verbose_name='التكرارات')
    rest_time = models.CharField(max_length=20, blank=True, verbose_name='وقت الراحة')
    video_url = models.URLField(blank=True, verbose_name='رابط الفيديو')
    order = models.PositiveIntegerField(verbose_name='الترتيب')

    class Meta:
        verbose_name = 'تمرين شخصي'
        verbose_name_plural = 'التمارين الشخصية'
        ordering = ['order']

    def __str__(self):
        return self.name


class GymBooking(models.Model):
    """الحجز والمواعيد"""
    STATUS_CHOICES = [
        ('pending', 'معلق'),
        ('confirmed', 'مؤكد'),
        ('completed', 'مكتمل'),
        ('cancelled', 'ملغي'),
    ]

    trainee = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='gym_bookings',
        limit_choices_to={'account_type': 'trainee'},
        verbose_name='المتدرب'
    )
    trainer = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='gym_trainer_bookings',
        limit_choices_to={'account_type': 'trainer'},
        verbose_name='المدرب'
    )
    date = models.DateField(verbose_name='التاريخ')
    time = models.TimeField(verbose_name='الوقت')
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        verbose_name='الحالة'
    )
    notes = models.TextField(blank=True, verbose_name='ملاحظات')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'حجز نادي'
        verbose_name_plural = 'حجوزات النادي'
        ordering = ['-date', '-time']

    def __str__(self):
        return f"{self.trainee.username} - {self.trainer.username} - {self.date}"


class BodyMeasurement(models.Model):
    """قياسات الجسم"""
    trainee = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='body_measurements',
        limit_choices_to={'account_type': 'trainee'},
        verbose_name='المتدرب'
    )
    date = models.DateField(verbose_name='التاريخ')
    weight = models.DecimalField(max_digits=5, decimal_places=2, verbose_name='الوزن (كغم)')
    height = models.DecimalField(max_digits=5, decimal_places=2, verbose_name='الطول (سم)')
    chest = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True, verbose_name='الصدر (سم)')
    waist = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True, verbose_name='الخصر (سم)')
    hips = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True, verbose_name='الوركين (سم)')
    arms = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True, verbose_name='الذراعين (سم)')
    legs = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True, verbose_name='الساقين (سم)')
    body_fat_percentage = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True, verbose_name='نسبة الدهون (%)')
    muscle_mass = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True, verbose_name='كتلة العضلات (كغم)')
    before_photo = models.ImageField(upload_to='body_measurements/before/', blank=True, null=True, verbose_name='صورة قبل')
    after_photo = models.ImageField(upload_to='body_measurements/after/', blank=True, null=True, verbose_name='صورة بعد')
    notes = models.TextField(blank=True, verbose_name='ملاحظات')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'قياس جسم'
        verbose_name_plural = 'قياسات الجسم'
        ordering = ['-date']

    def __str__(self):
        return f"{self.trainee.username} - {self.date}"


class Challenge(models.Model):
    """التحديات والمسابقات"""
    STATUS_CHOICES = [
        ('upcoming', 'قادم'),
        ('active', 'نشط'),
        ('completed', 'مكتمل'),
    ]

    title = models.CharField(max_length=200, verbose_name='عنوان التحدي')
    description = models.TextField(verbose_name='وصف التحدي')
    start_date = models.DateField(verbose_name='تاريخ البدء')
    end_date = models.DateField(verbose_name='تاريخ الانتهاء')
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='upcoming',
        verbose_name='الحالة'
    )
    prize = models.CharField(max_length=200, blank=True, verbose_name='الجائزة')
    max_participants = models.PositiveIntegerField(blank=True, null=True, verbose_name='أقصى عدد المشاركين')
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_challenges',
        verbose_name='أنشأ بواسطة'
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'تحدي'
        verbose_name_plural = 'التحديات'
        ordering = ['-start_date']

    def __str__(self):
        return self.title


class ChallengeParticipation(models.Model):
    """مشاركة في التحدي"""
    challenge = models.ForeignKey(
        Challenge,
        on_delete=models.CASCADE,
        related_name='participants',
        verbose_name='التحدي'
    )
    trainee = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='challenge_participations',
        limit_choices_to={'account_type': 'trainee'},
        verbose_name='المتدرب'
    )
    points = models.PositiveIntegerField(default=0, verbose_name='النقاط')
    progress = models.DecimalField(max_digits=5, decimal_places=2, default=0, verbose_name='التقدم (%)')
    joined_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الانضمام')

    class Meta:
        verbose_name = 'مشاركة تحدي'
        verbose_name_plural = 'مشاركات التحدي'
        unique_together = ['challenge', 'trainee']
        ordering = ['-points']

    def __str__(self):
        return f"{self.trainee.username} - {self.challenge.title}"


# ==================== نماذج GYM الإضافية ====================

class PerformanceEvaluation(models.Model):
    """تقييمات الأداء"""
    RATING_CHOICES = [(i, str(i)) for i in range(1, 6)]
    
    trainee = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='performance_evaluations',
        limit_choices_to={'account_type': 'trainee'},
        verbose_name='المتدرب'
    )
    trainer = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='trainer_evaluations',
        limit_choices_to={'account_type': 'trainer'},
        verbose_name='المدرب'
    )
    date = models.DateField(verbose_name='التاريخ')
    discipline = models.PositiveIntegerField(choices=RATING_CHOICES, verbose_name='الانضباط')
    technique = models.PositiveIntegerField(choices=RATING_CHOICES, verbose_name='التقنية')
    progress = models.PositiveIntegerField(choices=RATING_CHOICES, verbose_name='التقدم')
    overall_score = models.DecimalField(max_digits=3, decimal_places=2, verbose_name='النتيجة الإجمالية')
    comments = models.TextField(blank=True, verbose_name='ملاحظات')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'تقييم أداء'
        verbose_name_plural = 'تقييمات الأداء'
        ordering = ['-date']

    def __str__(self):
        return f"{self.trainee.username} - {self.date}"


class GymLoyaltyPoints(models.Model):
    """نظام الولاء والنقاط للنادي"""
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='gym_loyalty_points',
        verbose_name='المستخدم'
    )
    points = models.PositiveIntegerField(default=0, verbose_name='النقاط')
    reason = models.CharField(max_length=200, verbose_name='السبب')
    earned_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الكسب')

    class Meta:
        verbose_name = 'نقاط ولاء نادي'
        verbose_name_plural = 'نقاط ولاء النادي'
        ordering = ['-earned_at']

    def __str__(self):
        return f"{self.user.username} - {self.points} نقطة"


class GymReward(models.Model):
    """المكافآت للنادي"""
    title = models.CharField(max_length=200, verbose_name='عنوان المكافأة')
    description = models.TextField(verbose_name='وصف المكافأة')
    points_required = models.PositiveIntegerField(verbose_name='النقاط المطلوبة')
    gym = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='gym_rewards',
        limit_choices_to={'account_type': 'gym'},
        verbose_name='النادي'
    )
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'مكافأة نادي'
        verbose_name_plural = 'مكافآت النادي'
        ordering = ['points_required']

    def __str__(self):
        return self.title


class GymUserReward(models.Model):
    """المكافآت التي حصل عليها المستخدمين"""
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='gym_user_rewards',
        verbose_name='المستخدم'
    )
    reward = models.ForeignKey(
        GymReward,
        on_delete=models.CASCADE,
        verbose_name='المكافأة'
    )
    redeemed_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الاستلام')

    class Meta:
        verbose_name = 'مكافأة مستخدم نادي'
        verbose_name_plural = 'مكافآت المستخدمين للنادي'
        unique_together = ['user', 'reward']

    def __str__(self):
        return f"{self.user.username} - {self.reward.title}"


class GymMealPlan(models.Model):
    """خطط الوجبات الغذائية للنادي"""
    name = models.CharField(max_length=200, verbose_name='اسم الخطة')
    description = models.TextField(verbose_name='وصف الخطة')
    daily_calories = models.PositiveIntegerField(verbose_name='السعرات اليومية')
    protein = models.DecimalField(max_digits=5, decimal_places=2, verbose_name='البروتين (غ)')
    carbs = models.DecimalField(max_digits=5, decimal_places=2, verbose_name='الكربوهيدرات (غ)')
    fats = models.DecimalField(max_digits=5, decimal_places=2, verbose_name='الدهون (غ)')
    trainer = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='gym_meal_plans',
        limit_choices_to={'account_type': 'trainer'},
        verbose_name='المدرب'
    )
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'خطة وجبات نادي'
        verbose_name_plural = 'خطط الوجبات للنادي'
        ordering = ['-created_at']

    def __str__(self):
        return self.name


class GymMeal(models.Model):
    """وجبة للنادي"""
    MEAL_TYPE_CHOICES = [
        ('breakfast', 'إفطار'),
        ('lunch', 'غداء'),
        ('dinner', 'عشاء'),
        ('snack', 'وجبة خفيفة'),
    ]
    
    meal_plan = models.ForeignKey(
        GymMealPlan,
        on_delete=models.CASCADE,
        related_name='gym_meals',
        verbose_name='خطة الوجبات'
    )
    meal_type = models.CharField(max_length=20, choices=MEAL_TYPE_CHOICES, verbose_name='نوع الوجبة')
    name = models.CharField(max_length=200, verbose_name='اسم الوجبة')
    calories = models.PositiveIntegerField(verbose_name='السعرات')
    protein = models.DecimalField(max_digits=5, decimal_places=2, verbose_name='البروتين (غ)')
    carbs = models.DecimalField(max_digits=5, decimal_places=2, verbose_name='الكربوهيدرات (غ)')
    fats = models.DecimalField(max_digits=5, decimal_places=2, verbose_name='الدهون (غ)')
    ingredients = models.TextField(verbose_name='المكونات')
    instructions = models.TextField(blank=True, verbose_name='تعليمات التحضير')

    class Meta:
        verbose_name = 'وجبة نادي'
        verbose_name_plural = 'الوجبات للنادي'
        ordering = ['meal_type']

    def __str__(self):
        return f"{self.name} - {self.get_meal_type_display()}"


class TrainerStatistics(models.Model):
    """إحصائيات المدرب - يتم تحديثها يومياً"""
    trainer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='statistics')
    date = models.DateField(verbose_name='التاريخ')

    # إحصائيات المتدربين
    total_trainees = models.PositiveIntegerField(default=0, verbose_name='إجمالي المتدربين')
    active_trainees = models.PositiveIntegerField(default=0, verbose_name='المتدربين النشطين')
    new_trainees_today = models.PositiveIntegerField(default=0, verbose_name='متدربين جدد اليوم')

    # إحصائيات الاشتراكات
    subscriptions_today = models.PositiveIntegerField(default=0, verbose_name='اشتراكات اليوم')
    renewals_today = models.PositiveIntegerField(default=0, verbose_name='تجديدات اليوم')
    expired_today = models.PositiveIntegerField(default=0, verbose_name='منتهية اليوم')

    # إحصائيات الحضور
    attendance_today = models.PositiveIntegerField(default=0, verbose_name='حضور اليوم')
    absence_today = models.PositiveIntegerField(default=0, verbose_name='غياب اليوم')
    attendance_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0, verbose_name='نسبة الحضور %')

    # إحصائيات المالية
    revenue_today = models.DecimalField(max_digits=12, decimal_places=2, default=0, verbose_name='إيرادات اليوم')
    pending_payments = models.DecimalField(max_digits=12, decimal_places=2, default=0, verbose_name='مدفوعات معلقة')

    # إحصائيات البرامج
    programs_created = models.PositiveIntegerField(default=0, verbose_name='برامج منشأة')
    programs_assigned = models.PositiveIntegerField(default=0, verbose_name='برامج معينة')

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'إحصائيات المدرب'
        verbose_name_plural = 'إحصائيات المدربين'
        unique_together = ['trainer', 'date']


# نظام الاستشارات والدعم
class Consultation(models.Model):
    """استشارات مع المدربين"""
    STATUS_CHOICES = [
        ('pending', 'معلق'),
        ('confirmed', 'مؤكد'),
        ('in_progress', 'جاري'),
        ('completed', 'مكتمل'),
        ('cancelled', 'ملغي'),
    ]

    TYPE_CHOICES = [
        ('fitness', 'لياقة بدنية'),
        ('nutrition', 'تغذية'),
        ('injury', 'إصابة'),
        ('general', 'عام'),
    ]

    trainee = models.ForeignKey(User, on_delete=models.CASCADE, related_name='consultations', verbose_name='المتدرب')
    trainer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='given_consultations', verbose_name='المدرب')
    consultation_type = models.CharField(max_length=20, choices=TYPE_CHOICES, verbose_name='نوع الاستشارة')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name='الحالة')
    scheduled_date = models.DateTimeField(verbose_name='موعد الاستشارة')
    duration_minutes = models.PositiveIntegerField(default=30, verbose_name='المدة (دقيقة)')
    topic = models.CharField(max_length=200, verbose_name='الموضوع')
    description = models.TextField(verbose_name='الوصف')
    notes = models.TextField(blank=True, verbose_name='ملاحظات المدرب')
    rating = models.PositiveIntegerField(null=True, blank=True, verbose_name='التقييم')
    fee = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='الرسوم')
    is_paid = models.BooleanField(default=False, verbose_name='مدفوع')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'استشارة'
        verbose_name_plural = 'الاستشارات'
        ordering = ['-scheduled_date']

    def __str__(self):
        return f'استشارة: {self.trainee.username} مع {self.trainer.username}'


class SupportTicket(models.Model):
    """تذاكر الدعم الفني"""
    PRIORITY_CHOICES = [
        ('low', 'منخفض'),
        ('medium', 'متوسط'),
        ('high', 'عالي'),
        ('urgent', 'عاجل'),
    ]

    STATUS_CHOICES = [
        ('open', 'مفتوح'),
        ('in_progress', 'قيد المعالجة'),
        ('resolved', 'محلول'),
        ('closed', 'مغلق'),
    ]

    CATEGORY_CHOICES = [
        ('technical', 'فني'),
        ('billing', 'فوترة'),
        ('account', 'حساب'),
        ('feature', 'ميزة'),
        ('bug', 'خطأ'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='support_tickets', verbose_name='المستخدم')
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, verbose_name='الفئة')
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default='medium', verbose_name='الأولوية')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='open', verbose_name='الحالة')
    subject = models.CharField(max_length=200, verbose_name='الموضوع')
    description = models.TextField(verbose_name='الوصف')
    assigned_to = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_tickets', verbose_name='المسؤول')
    resolution = models.TextField(blank=True, verbose_name='الحل')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')
    resolved_at = models.DateTimeField(null=True, blank=True, verbose_name='تاريخ الحل')

    class Meta:
        verbose_name = 'تذكرة دعم'
        verbose_name_plural = 'تذاكر الدعم'
        ordering = ['-created_at']

    def __str__(self):
        return f'تذكرة: {self.subject}'


class TicketComment(models.Model):
    """تعليقات على تذاكر الدعم"""
    ticket = models.ForeignKey(SupportTicket, on_delete=models.CASCADE, related_name='comments', verbose_name='التذكرة')
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='المستخدم')
    comment = models.TextField(verbose_name='التعليق')
    is_internal = models.BooleanField(default=False, verbose_name='داخلي')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'تعليق تذكرة'
        verbose_name_plural = 'تعليقات التذاكر'
        ordering = ['created_at']
        abstract = True  # Make abstract to avoid duplicate registration

    def __str__(self):
        return f'تعليق على {self.ticket.subject}'


# نظام التحليلات الذكية
class GymAnalytics(models.Model):
    """تحليلات النادي الذكية"""
    gym = models.ForeignKey(User, on_delete=models.CASCADE, related_name='analytics', verbose_name='النادي')
    date = models.DateField(verbose_name='التاريخ')

    # تحليلات الحضور
    peak_hours = models.JSONField(default=dict, verbose_name='ساعات الذروة')
    attendance_trend = models.JSONField(default=list, verbose_name='اتجاه الحضور')
    no_show_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0, verbose_name='نسبة عدم الحضور %')

    # تحليلات المالية
    revenue_trend = models.JSONField(default=list, verbose_name='اتجاه الإيرادات')
    average_revenue_per_member = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='متوسط الإيرادات لكل عضو')
    churn_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0, verbose_name='معدل التسرب %')

    # تحليلات الأداء
    member_satisfaction = models.DecimalField(max_digits=5, decimal_places=2, default=0, verbose_name='رضا الأعضاء')
    trainer_utilization = models.DecimalField(max_digits=5, decimal_places=2, default=0, verbose_name='استغلال المدربين %')
    equipment_usage = models.JSONField(default=dict, verbose_name='استخدام المعدات')

    # التوقعات
    predicted_growth = models.DecimalField(max_digits=5, decimal_places=2, default=0, verbose_name='النمو المتوقع %')
    risk_factors = models.JSONField(default=list, verbose_name='عوامل الخطر')

    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'تحليلات النادي'
        verbose_name_plural = 'تحليلات النوادي'
        unique_together = ['gym', 'date']
        ordering = ['-date']

    def __str__(self):
        return f'تحليلات {self.gym.username} - {self.date}'


class Prediction(models.Model):
    """توقعات الذكاء الاصطناعي"""
    PREDICTION_TYPE_CHOICES = [
        ('membership', 'اشتراكات'),
        ('revenue', 'إيرادات'),
        ('attendance', 'حضور'),
        ('equipment', 'معدات'),
    ]

    gym = models.ForeignKey(User, on_delete=models.CASCADE, related_name='predictions', verbose_name='النادي')
    prediction_type = models.CharField(max_length=20, choices=PREDICTION_TYPE_CHOICES, verbose_name='نوع التوقع')
    prediction_date = models.DateField(verbose_name='تاريخ التوقع')
    predicted_value = models.DecimalField(max_digits=12, decimal_places=2, verbose_name='القيمة المتوقعة')
    confidence = models.DecimalField(max_digits=5, decimal_places=2, verbose_name='الثقة %')
    factors = models.JSONField(default=list, verbose_name='العوامل')
    actual_value = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True, verbose_name='القيمة الفعلية')
    accuracy = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, verbose_name='الدقة %')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'توقع'
        verbose_name_plural = 'التوقعات'
        ordering = ['-prediction_date']

    def __str__(self):
        return f'توقع {self.get_prediction_type_display()} - {self.prediction_date}'


# نظام المعدات والمخزون
class Equipment(models.Model):
    """معدات النادي"""
    CONDITION_CHOICES = [
        ('excellent', 'ممتاز'),
        ('good', 'جيد'),
        ('fair', 'متوسط'),
        ('poor', 'سيء'),
        ('broken', 'معطل'),
    ]

    STATUS_CHOICES = [
        ('available', 'متاح'),
        ('in_use', 'قيد الاستخدام'),
        ('maintenance', 'صيانة'),
        ('retired', 'متقاعد'),
    ]

    gym = models.ForeignKey(User, on_delete=models.CASCADE, related_name='equipment', verbose_name='النادي')
    name = models.CharField(max_length=200, verbose_name='اسم المعدة')
    category = models.CharField(max_length=100, verbose_name='الفئة')
    brand = models.CharField(max_length=100, blank=True, verbose_name='العلامة التجارية')
    model = models.CharField(max_length=100, blank=True, verbose_name='الموديل')
    serial_number = models.CharField(max_length=100, unique=True, blank=True, verbose_name='الرقم التسلسلي')
    purchase_date = models.DateField(null=True, blank=True, verbose_name='تاريخ الشراء')
    purchase_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, verbose_name='سعر الشراء')
    current_value = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, verbose_name='القيمة الحالية')
    condition = models.CharField(max_length=20, choices=CONDITION_CHOICES, default='good', verbose_name='الحالة')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='available', verbose_name='الحالة')
    location = models.CharField(max_length=200, blank=True, verbose_name='الموقع')
    warranty_expiry = models.DateField(null=True, blank=True, verbose_name='انتهاء الضمان')
    last_maintenance = models.DateField(null=True, blank=True, verbose_name='آخر صيانة')
    next_maintenance = models.DateField(null=True, blank=True, verbose_name='الصيانة القادمة')
    notes = models.TextField(blank=True, verbose_name='ملاحظات')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'معدة'
        verbose_name_plural = 'المعدات'
        ordering = ['category', 'name']

    def __str__(self):
        return f'{self.name} - {self.gym.username}'


class MaintenanceRecord(models.Model):
    """سجلات الصيانة"""
    MAINTENANCE_TYPE_CHOICES = [
        ('routine', 'روتينية'),
        ('preventive', 'وقائية'),
        ('corrective', 'تصحيحية'),
        ('emergency', 'طوارئ'),
    ]

    equipment = models.ForeignKey(Equipment, on_delete=models.CASCADE, related_name='maintenance_records', verbose_name='المعدة')
    maintenance_type = models.CharField(max_length=20, choices=MAINTENANCE_TYPE_CHOICES, verbose_name='نوع الصيانة')
    description = models.TextField(verbose_name='الوصف')
    cost = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='التكلفة')
    performed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='performed_maintenance', verbose_name='أجرى الصيانة')
    maintenance_date = models.DateField(verbose_name='تاريخ الصيانة')
    next_maintenance_date = models.DateField(null=True, blank=True, verbose_name='تاريخ الصيانة القادمة')
    notes = models.TextField(blank=True, verbose_name='ملاحظات')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'سجل صيانة'
        verbose_name_plural = 'سجلات الصيانة'
        ordering = ['-maintenance_date']

    def __str__(self):
        return f'صيانة {self.equipment.name} - {self.maintenance_date}'


class InventoryItem(models.Model):
    """عناصر المخزون"""
    UNIT_CHOICES = [
        ('piece', 'قطعة'),
        ('kg', 'كيلوغرام'),
        ('liter', 'لتر'),
        ('box', 'صندوق'),
        ('pack', 'حزمة'),
    ]

    gym = models.ForeignKey(User, on_delete=models.CASCADE, related_name='inventory', verbose_name='النادي')
    name = models.CharField(max_length=200, verbose_name='اسم العنصر')
    category = models.CharField(max_length=100, verbose_name='الفئة')
    sku = models.CharField(max_length=100, unique=True, blank=True, verbose_name='رمز المخزون')
    unit = models.CharField(max_length=20, choices=UNIT_CHOICES, verbose_name='الوحدة')
    quantity = models.PositiveIntegerField(default=0, verbose_name='الكمية')
    min_quantity = models.PositiveIntegerField(default=10, verbose_name='الحد الأدنى')
    max_quantity = models.PositiveIntegerField(default=100, verbose_name='الحد الأقصى')
    unit_price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='سعر الوحدة')
    supplier = models.CharField(max_length=200, blank=True, verbose_name='المورد')
    location = models.CharField(max_length=200, blank=True, verbose_name='الموقع')
    last_restocked = models.DateField(null=True, blank=True, verbose_name='آخر تعبئة')
    notes = models.TextField(blank=True, verbose_name='ملاحظات')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'عنصر مخزون'
        verbose_name_plural = 'عناصر المخزون'
        ordering = ['category', 'name']

    def __str__(self):
        return f'{self.name} - {self.quantity} {self.get_unit_display()}'

    def is_low_stock(self):
        """هل الكمية منخفضة؟"""
        return self.quantity <= self.min_quantity


# نظام الدفع والاشتراكات
class GymSubscription(models.Model):
    """اشتراكات النادي"""
    STATUS_CHOICES = [
        ('active', 'نشط'),
        ('expired', 'منتهي'),
        ('suspended', 'معلق'),
        ('cancelled', 'ملغي'),
    ]

    DURATION_CHOICES = [
        ('monthly', 'شهري'),
        ('quarterly', 'ربع سنوي'),
        ('semi_annual', 'نصف سنوي'),
        ('annual', 'سنوي'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='gym_subscriptions', verbose_name='المستخدم')
    gym = models.ForeignKey(User, on_delete=models.CASCADE, related_name='subscribers', verbose_name='النادي')
    plan_name = models.CharField(max_length=100, verbose_name='اسم الخطة')
    duration = models.CharField(max_length=20, choices=DURATION_CHOICES, verbose_name='المدة')
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='السعر')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active', verbose_name='الحالة')
    start_date = models.DateField(verbose_name='تاريخ البدء')
    end_date = models.DateField(verbose_name='تاريخ الانتهاء')
    auto_renew = models.BooleanField(default=False, verbose_name='تجديد تلقائي')
    payment_method = models.CharField(max_length=50, blank=True, verbose_name='طريقة الدفع')
    invoice_number = models.CharField(max_length=100, unique=True, blank=True, verbose_name='رقم الفاتورة')
    notes = models.TextField(blank=True, verbose_name='ملاحظات')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'اشتراك نادي'
        verbose_name_plural = 'اشتراكات النوادي'
        ordering = ['-created_at']

    def __str__(self):
        return f'اشتراك {self.user.username} - {self.plan_name}'

    def is_active(self):
        """هل الاشتراك نشط؟"""
        return self.status == 'active' and self.end_date >= timezone.now().date()


class PaymentTransaction(models.Model):
    """معاملات الدفع"""
    STATUS_CHOICES = [
        ('pending', 'معلق'),
        ('completed', 'مكتمل'),
        ('failed', 'فشل'),
        ('refunded', 'مسترد'),
    ]

    PAYMENT_METHOD_CHOICES = [
        ('cash', 'نقدي'),
        ('card', 'بطاقة'),
        ('bank_transfer', 'تحويل بنكي'),
        ('online', 'دفع إلكتروني'),
    ]

    subscription = models.ForeignKey(GymSubscription, on_delete=models.CASCADE, related_name='transactions', verbose_name='الاشتراك')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='payment_transactions', verbose_name='المستخدم')
    amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='المبلغ')
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES, verbose_name='طريقة الدفع')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name='الحالة')
    transaction_id = models.CharField(max_length=200, unique=True, blank=True, verbose_name='رقم المعاملة')
    payment_date = models.DateTimeField(null=True, blank=True, verbose_name='تاريخ الدفع')
    gateway_response = models.JSONField(default=dict, blank=True, verbose_name='رد البوابة')
    notes = models.TextField(blank=True, verbose_name='ملاحظات')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'معاملة دفع'
        verbose_name_plural = 'معاملات الدفع'
        ordering = ['-created_at']

    def __str__(self):
        return f'معاملة {self.transaction_id or "pending"} - {self.amount}'


class Invoice(models.Model):
    """الفواتير"""
    STATUS_CHOICES = [
        ('draft', 'مسودة'),
        ('sent', 'مرسلة'),
        ('paid', 'مدفوعة'),
        ('overdue', 'متأخرة'),
        ('cancelled', 'ملغاة'),
    ]

    subscription = models.ForeignKey(GymSubscription, on_delete=models.CASCADE, related_name='invoices', verbose_name='الاشتراك')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='invoices', verbose_name='المستخدم')
    invoice_number = models.CharField(max_length=100, unique=True, verbose_name='رقم الفاتورة')
    amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='المبلغ')
    tax = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='الضريبة')
    discount = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='الخصم')
    total = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='الإجمالي')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft', verbose_name='الحالة')
    issue_date = models.DateField(verbose_name='تاريخ الإصدار')
    due_date = models.DateField(verbose_name='تاريخ الاستحقاق')
    paid_date = models.DateField(null=True, blank=True, verbose_name='تاريخ الدفع')
    notes = models.TextField(blank=True, verbose_name='ملاحظات')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'فاتورة'
        verbose_name_plural = 'الفواتير'
        ordering = ['-issue_date']

    def __str__(self):
        return f'فاتورة {self.invoice_number} - {self.total}'


# نظام التقييمات والمراجعات
class ServiceReview(models.Model):
    """تقييمات الخدمات"""
    RATING_CHOICES = [(i, str(i)) for i in range(1, 6)]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='service_reviews', verbose_name='المستخدم')
    gym = models.ForeignKey(User, on_delete=models.CASCADE, related_name='gym_service_reviews', verbose_name='النادي')
    trainer = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='service_trainer_reviews', verbose_name='المدرب')
    rating = models.PositiveIntegerField(choices=RATING_CHOICES, verbose_name='التقييم')
    title = models.CharField(max_length=200, verbose_name='العنوان')
    comment = models.TextField(verbose_name='التعليق')
    is_approved = models.BooleanField(default=False, verbose_name='موافق عليه')
    is_featured = models.BooleanField(default=False, verbose_name='مميز')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'تقييم خدمة'
        verbose_name_plural = 'تقييمات الخدمات'
        ordering = ['-created_at']

    def __str__(self):
        return f'تقييم {self.user.username} - {self.rating} نجوم'


class TrainerReviewDuplicate(models.Model):
    """تقييمات المدربين (نسخة مكررة - abstract لتجنب المشاكل)"""
    RATING_CHOICES = [(i, str(i)) for i in range(1, 6)]

    trainee = models.ForeignKey(User, on_delete=models.CASCADE, related_name='trainer_reviews_given_dup', verbose_name='المتدرب')
    trainer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='trainer_reviews_received_dup', verbose_name='المدرب')
    rating = models.PositiveIntegerField(choices=RATING_CHOICES, verbose_name='التقييم العام')
    knowledge = models.PositiveIntegerField(choices=RATING_CHOICES, null=True, blank=True, verbose_name='المعرفة')
    communication = models.PositiveIntegerField(choices=RATING_CHOICES, null=True, blank=True, verbose_name='التواصل')
    professionalism = models.PositiveIntegerField(choices=RATING_CHOICES, null=True, blank=True, verbose_name='الاحترافية')
    punctuality = models.PositiveIntegerField(choices=RATING_CHOICES, null=True, blank=True, verbose_name='المواعيد')
    comment = models.TextField(blank=True, verbose_name='التعليق')
    is_approved = models.BooleanField(default=False, verbose_name='موافق عليه')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'تقييم مدرب (مكرر)'
        verbose_name_plural = 'تقييمات المدربين (مكررة)'
        ordering = ['-created_at']
        unique_together = ['trainee', 'trainer']
        abstract = True  # Make it abstract to avoid registration

    def __str__(self):
        return f'تقييم {self.trainer.username} من {self.trainee.username}'


# نظام المحادثات والدردشة
class ChatRoom(models.Model):
    """غرف الدردشة"""
    ROOM_TYPE_CHOICES = [
        ('private', 'خاص'),
        ('group', 'جماعي'),
        ('broadcast', 'بث'),
    ]

    name = models.CharField(max_length=200, verbose_name='اسم الغرفة')
    room_type = models.CharField(max_length=20, choices=ROOM_TYPE_CHOICES, default='private', verbose_name='نوع الغرفة')
    gym = models.ForeignKey(User, on_delete=models.CASCADE, related_name='gym_chat_rooms', verbose_name='النادي')
    participants = models.ManyToManyField(User, related_name='gym_chat_participations', verbose_name='المشاركون')
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='gym_created_chat_rooms', verbose_name='أنشأه')
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'غرفة دردشة'
        verbose_name_plural = 'غرف الدردشة'
        ordering = ['-updated_at']

    def __str__(self):
        return f'غرفة: {self.name}'


class GymChatMessage(models.Model):
    """رسائل الدردشة"""
    MESSAGE_TYPE_CHOICES = [
        ('text', 'نص'),
        ('image', 'صورة'),
        ('video', 'فيديو'),
        ('audio', 'صوت'),
        ('file', 'ملف'),
        ('system', 'نظام'),
    ]

    room = models.ForeignKey(ChatRoom, on_delete=models.CASCADE, related_name='gym_messages', verbose_name='الغرفة')
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='gym_chat_messages', verbose_name='المرسل')
    message_type = models.CharField(max_length=20, choices=MESSAGE_TYPE_CHOICES, default='text', verbose_name='نوع الرسالة')
    content = models.TextField(verbose_name='المحتوى')
    file_url = models.URLField(blank=True, verbose_name='رابط الملف')
    is_read = models.BooleanField(default=False, verbose_name='مقروء')
    read_by = models.ManyToManyField(User, related_name='gym_read_messages', verbose_name='قرأه')
    reply_to = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, related_name='gym_replies', verbose_name='رد على')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'رسالة دردشة نادي'
        verbose_name_plural = 'رسائل الدردشة النادي'
        ordering = ['created_at']

    def __str__(self):
        return f'رسالة من {self.sender.username}'


# نظام المحتوى التعليمي
class BlogPost(models.Model):
    """مقالات التدوين"""
    STATUS_CHOICES = [
        ('draft', 'مسودة'),
        ('published', 'منشور'),
        ('archived', 'مؤرشف'),
    ]

    title = models.CharField(max_length=200, verbose_name='العنوان')
    slug = models.SlugField(max_length=200, unique=True, verbose_name='الرابط')
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='blog_posts', verbose_name='الكاتب')
    gym = models.ForeignKey(User, on_delete=models.CASCADE, related_name='gym_blog_posts', verbose_name='النادي')
    category = models.CharField(max_length=100, verbose_name='الفئة')
    excerpt = models.TextField(max_length=500, verbose_name='مقتطف')
    content = models.TextField(verbose_name='المحتوى')
    featured_image = models.URLField(blank=True, verbose_name='صورة مميزة')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft', verbose_name='الحالة')
    is_featured = models.BooleanField(default=False, verbose_name='مميز')
    views = models.PositiveIntegerField(default=0, verbose_name='المشاهدات')
    tags = models.JSONField(default=list, blank=True, verbose_name='الوسوم')
    published_at = models.DateTimeField(null=True, blank=True, verbose_name='تاريخ النشر')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'مقال'
        verbose_name_plural = 'المقالات'
        ordering = ['-published_at', '-created_at']

    def __str__(self):
        return self.title


class TrainingVideo(models.Model):
    """فيديوهات التدريب"""
    DIFFICULTY_CHOICES = [
        ('beginner', 'مبتدئ'),
        ('intermediate', 'متوسط'),
        ('advanced', 'متقدم'),
    ]

    title = models.CharField(max_length=200, verbose_name='العنوان')
    slug = models.SlugField(max_length=200, unique=True, verbose_name='الرابط')
    trainer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='training_videos', verbose_name='المدرب')
    gym = models.ForeignKey(User, on_delete=models.CASCADE, related_name='gym_training_videos', verbose_name='النادي')
    category = models.CharField(max_length=100, verbose_name='الفئة')
    description = models.TextField(verbose_name='الوصف')
    video_url = models.URLField(verbose_name='رابط الفيديو')
    thumbnail = models.URLField(blank=True, verbose_name='صورة مصغرة')
    duration = models.PositiveIntegerField(verbose_name='المدة (دقيقة)')
    difficulty = models.CharField(max_length=20, choices=DIFFICULTY_CHOICES, verbose_name='الصعوبة')
    calories_burned = models.PositiveIntegerField(null=True, blank=True, verbose_name='السعرات المحروقة')
    equipment_needed = models.JSONField(default=list, blank=True, verbose_name='المعدات المطلوبة')
    is_premium = models.BooleanField(default=False, verbose_name='مميز')
    views = models.PositiveIntegerField(default=0, verbose_name='المشاهدات')
    likes = models.PositiveIntegerField(default=0, verbose_name='الإعجابات')
    published_at = models.DateTimeField(null=True, blank=True, verbose_name='تاريخ النشر')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'فيديو تدريب'
        verbose_name_plural = 'فيديوهات التدريب'
        ordering = ['-published_at', '-created_at']

    def __str__(self):
        return self.title


class EducationalArticle(models.Model):
    """المقالات التعليمية"""
    CATEGORY_CHOICES = [
        ('nutrition', 'تغذية'),
        ('fitness', 'لياقة'),
        ('recovery', 'استشفاء'),
        ('mental', 'صحة عقلية'),
        ('injury_prevention', 'منع الإصابات'),
    ]

    title = models.CharField(max_length=200, verbose_name='العنوان')
    slug = models.SlugField(max_length=200, unique=True, verbose_name='الرابط')
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='educational_articles', verbose_name='الكاتب')
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES, verbose_name='الفئة')
    content = models.TextField(verbose_name='المحتوى')
    summary = models.TextField(max_length=500, verbose_name='ملخص')
    featured_image = models.URLField(blank=True, verbose_name='صورة مميزة')
    reading_time = models.PositiveIntegerField(verbose_name='وقت القراءة (دقيقة)')
    is_published = models.BooleanField(default=False, verbose_name='منشور')
    views = models.PositiveIntegerField(default=0, verbose_name='المشاهدات')
    tags = models.JSONField(default=list, blank=True, verbose_name='الوسوم')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'مقال تعليمي'
        verbose_name_plural = 'المقالات التعليمية'
        ordering = ['-created_at']

    def __str__(self):
        return self.title


# نظام تتبع الصحة واللياقة
class HealthMetric(models.Model):
    """مقاييس الصحة واللياقة"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='health_metrics', verbose_name='المستخدم')
    date = models.DateField(verbose_name='التاريخ')
    steps = models.PositiveIntegerField(default=0, verbose_name='الخطوات')
    distance_km = models.DecimalField(max_digits=5, decimal_places=2, default=0, verbose_name='المسافة (كم)')
    calories_burned = models.PositiveIntegerField(default=0, verbose_name='السعرات المحروقة')
    active_minutes = models.PositiveIntegerField(default=0, verbose_name='الدقائق النشطة')
    heart_rate_avg = models.PositiveIntegerField(null=True, blank=True, verbose_name='متوسط نبض القلب')
    heart_rate_max = models.PositiveIntegerField(null=True, blank=True, verbose_name='أقصى نبض القلب')
    sleep_hours = models.DecimalField(max_digits=3, decimal_places=1, null=True, blank=True, verbose_name='ساعات النوم')
    water_intake_ml = models.PositiveIntegerField(default=0, verbose_name='مياه (مل)')
    weight = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, verbose_name='الوزن (كغ)')
    notes = models.TextField(blank=True, verbose_name='ملاحظات')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'مقياس صحة'
        verbose_name_plural = 'مقاييس الصحة'
        ordering = ['-date']
        unique_together = ['user', 'date']

    def __str__(self):
        return f'مقاييس {self.user.username} - {self.date}'


class WorkoutSession(models.Model):
    """جلسات التمرين"""
    STATUS_CHOICES = [
        ('planned', 'مخطط'),
        ('in_progress', 'جاري'),
        ('completed', 'مكتمل'),
        ('skipped', 'متخطى'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='workout_sessions', verbose_name='المستخدم')
    trainer = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='trainer_sessions', verbose_name='المدرب')
    date = models.DateField(verbose_name='التاريخ')
    start_time = models.TimeField(null=True, blank=True, verbose_name='وقت البدء')
    end_time = models.TimeField(null=True, blank=True, verbose_name='وقت الانتهاء')
    duration_minutes = models.PositiveIntegerField(default=0, verbose_name='المدة (دقيقة)')
    workout_type = models.CharField(max_length=100, verbose_name='نوع التمرين')
    exercises_completed = models.PositiveIntegerField(default=0, verbose_name='التمارين المكتملة')
    calories_burned = models.PositiveIntegerField(default=0, verbose_name='السعرات المحروقة')
    heart_rate_data = models.JSONField(default=list, blank=True, verbose_name='بيانات نبض القلب')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='planned', verbose_name='الحالة')
    notes = models.TextField(blank=True, verbose_name='ملاحظات')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'جلسة تمرين'
        verbose_name_plural = 'جلسات التمرين'
        ordering = ['-date', '-start_time']

    def __str__(self):
        return f'تمرين {self.user.username} - {self.date}'


class WearableDevice(models.Model):
    """الأجهزة القابلة للارتداء"""
    DEVICE_TYPE_CHOICES = [
        ('fitness_tracker', 'جهاز لياقة'),
        ('smartwatch', 'ساعة ذكية'),
        ('heart_rate_monitor', 'جهاز نبض القلب'),
        ('smart_scale', 'ميزان ذكي'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='wearable_devices', verbose_name='المستخدم')
    device_type = models.CharField(max_length=20, choices=DEVICE_TYPE_CHOICES, verbose_name='نوع الجهاز')
    brand = models.CharField(max_length=100, verbose_name='العلامة التجارية')
    model = models.CharField(max_length=100, verbose_name='الموديل')
    serial_number = models.CharField(max_length=100, unique=True, blank=True, verbose_name='الرقم التسلسلي')
    is_connected = models.BooleanField(default=False, verbose_name='متصل')
    last_sync = models.DateTimeField(null=True, blank=True, verbose_name='آخر مزامنة')
    battery_level = models.PositiveIntegerField(null=True, blank=True, verbose_name='مستوى البطارية %')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'جهاز قابل للارتداء'
        verbose_name_plural = 'الأجهزة القابلة للارتداء'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.brand} {self.model}'


# نظام الرسائل والإشعارات
class GymNotification(models.Model):
    """إشعارات النادي"""
    NOTIFICATION_TYPE_CHOICES = [
        ('reminder', 'تذكير'),
        ('promotion', 'ترويج'),
        ('alert', 'تنبيه'),
        ('info', 'معلومات'),
        ('achievement', 'إنجاز'),
    ]

    PRIORITY_CHOICES = [
        ('low', 'منخفض'),
        ('medium', 'متوسط'),
        ('high', 'عالي'),
        ('urgent', 'عاجل'),
    ]

    CHANNEL_CHOICES = [
        ('app', 'تطبيق'),
        ('sms', 'رسالة نصية'),
        ('email', 'بريد إلكتروني'),
        ('push', 'إشعار دفع'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='gym_notifications', verbose_name='المستخدم')
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPE_CHOICES, verbose_name='نوع الإشعار')
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default='medium', verbose_name='الأولوية')
    channel = models.CharField(max_length=20, choices=CHANNEL_CHOICES, default='app', verbose_name='القناة')
    title = models.CharField(max_length=200, verbose_name='العنوان')
    message = models.TextField(verbose_name='الرسالة')
    is_read = models.BooleanField(default=False, verbose_name='مقروء')
    read_at = models.DateTimeField(null=True, blank=True, verbose_name='وقت القراءة')
    action_url = models.URLField(blank=True, verbose_name='رابط الإجراء')
    scheduled_at = models.DateTimeField(null=True, blank=True, verbose_name='وقت الجدولة')
    sent_at = models.DateTimeField(null=True, blank=True, verbose_name='وقت الإرسال')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'إشعار نادي'
        verbose_name_plural = 'إشعارات النادي'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.title} - {self.user.username}'


class NotificationTemplate(models.Model):
    """قوالب الإشعارات"""
    TEMPLATE_TYPE_CHOICES = [
        ('reminder', 'تذكير'),
        ('payment', 'دفع'),
        ('welcome', 'ترحيب'),
        ('birthday', 'عيد ميلاد'),
        ('promotion', 'ترويج'),
    ]

    name = models.CharField(max_length=200, verbose_name='اسم القالب')
    template_type = models.CharField(max_length=20, choices=TEMPLATE_TYPE_CHOICES, verbose_name='نوع القالب')
    subject = models.CharField(max_length=200, verbose_name='الموضوع')
    body = models.TextField(verbose_name='نص الرسالة')
    variables = models.JSONField(default=list, blank=True, verbose_name='المتغيرات')
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'قالب إشعار'
        verbose_name_plural = 'قوالب الإشعارات'
        ordering = ['name']

    def __str__(self):
        return self.name


class SMSCampaign(models.Model):
    """حملات الرسائل النصية"""
    STATUS_CHOICES = [
        ('draft', 'مسودة'),
        ('scheduled', 'مجدولة'),
        ('sent', 'مرسلة'),
        ('cancelled', 'ملغاة'),
    ]

    name = models.CharField(max_length=200, verbose_name='اسم الحملة')
    gym = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sms_campaigns', verbose_name='النادي')
    message = models.TextField(verbose_name='الرسالة')
    target_audience = models.JSONField(default=list, blank=True, verbose_name='الجمهور المستهدف')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft', verbose_name='الحالة')
    scheduled_at = models.DateTimeField(null=True, blank=True, verbose_name='وقت الجدولة')
    sent_at = models.DateTimeField(null=True, blank=True, verbose_name='وقت الإرسال')
    total_recipients = models.PositiveIntegerField(default=0, verbose_name='إجمالي المستلمين')
    delivered_count = models.PositiveIntegerField(default=0, verbose_name='عدد المرسلة')
    failed_count = models.PositiveIntegerField(default=0, verbose_name='عدد الفاشلة')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'حملة رسائل نصية'
        verbose_name_plural = 'حملات الرسائل النصية'
        ordering = ['-created_at']

    def __str__(self):
        return self.name


# نظام الوصفات والتغذية
class Recipe(models.Model):
    """الوصفات"""
    DIFFICULTY_CHOICES = [
        ('easy', 'سهل'),
        ('medium', 'متوسط'),
        ('hard', 'صعب'),
    ]

    MEAL_TYPE_CHOICES = [
        ('breakfast', 'إفطار'),
        ('lunch', 'غداء'),
        ('dinner', 'عشاء'),
        ('snack', 'وجبة خفيفة'),
    ]

    title = models.CharField(max_length=200, verbose_name='العنوان')
    slug = models.SlugField(max_length=200, unique=True, verbose_name='الرابط')
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='recipes', verbose_name='الكاتب')
    meal_type = models.CharField(max_length=20, choices=MEAL_TYPE_CHOICES, verbose_name='نوع الوجبة')
    difficulty = models.CharField(max_length=20, choices=DIFFICULTY_CHOICES, verbose_name='الصعوبة')
    prep_time = models.PositiveIntegerField(verbose_name='وقت التحضير (دقيقة)')
    cook_time = models.PositiveIntegerField(verbose_name='وقت الطهي (دقيقة)')
    servings = models.PositiveIntegerField(verbose_name='عدد الحصص')
    ingredients = models.JSONField(default=list, verbose_name='المكونات')
    instructions = models.TextField(verbose_name='التعليمات')
    calories_per_serving = models.PositiveIntegerField(verbose_name='السعرات لكل حصة')
    protein = models.DecimalField(max_digits=5, decimal_places=2, verbose_name='البروتين (غ)')
    carbs = models.DecimalField(max_digits=5, decimal_places=2, verbose_name='الكربوهيدرات (غ)')
    fats = models.DecimalField(max_digits=5, decimal_places=2, verbose_name='الدهون (غ)')
    fiber = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, verbose_name='الألياف (غ)')
    image_url = models.URLField(blank=True, verbose_name='صورة الوصفة')
    is_published = models.BooleanField(default=False, verbose_name='منشور')
    views = models.PositiveIntegerField(default=0, verbose_name='المشاهدات')
    likes = models.PositiveIntegerField(default=0, verbose_name='الإعجابات')
    tags = models.JSONField(default=list, blank=True, verbose_name='الوسوم')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'وصفة'
        verbose_name_plural = 'الوصفات'
        ordering = ['-created_at']

    def __str__(self):
        return self.title


class NutritionPlan(models.Model):
    """خطط التغذية"""
    GOAL_CHOICES = [
        ('weight_loss', 'خسارة وزن'),
        ('weight_gain', 'زيادة وزن'),
        ('muscle_gain', 'بناء عضل'),
        ('maintenance', 'الحفاظ على الوزن'),
        ('general_health', 'صحة عامة'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='nutrition_plans', verbose_name='المستخدم')
    trainer = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_nutrition_plans', verbose_name='المدرب')
    name = models.CharField(max_length=200, verbose_name='اسم الخطة')
    goal = models.CharField(max_length=20, choices=GOAL_CHOICES, verbose_name='الهدف')
    daily_calories = models.PositiveIntegerField(verbose_name='السعرات اليومية')
    protein_target = models.DecimalField(max_digits=5, decimal_places=2, verbose_name='هدف البروتين (غ)')
    carbs_target = models.DecimalField(max_digits=5, decimal_places=2, verbose_name='هدف الكربوهيدرات (غ)')
    fats_target = models.DecimalField(max_digits=5, decimal_places=2, verbose_name='هدف الدهون (غ)')
    fiber_target = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, verbose_name='هدف الألياف (غ)')
    water_target_ml = models.PositiveIntegerField(default=2000, verbose_name='هدف المياه (مل)')
    start_date = models.DateField(verbose_name='تاريخ البدء')
    end_date = models.DateField(verbose_name='تاريخ الانتهاء')
    notes = models.TextField(blank=True, verbose_name='ملاحظات')
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'خطة تغذية'
        verbose_name_plural = 'خطط التغذية'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.name} - {self.user.username}'


class Supplement(models.Model):
    """المكملات الغذائية"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='supplements', verbose_name='المستخدم')
    name = models.CharField(max_length=200, verbose_name='الاسم')
    brand = models.CharField(max_length=100, blank=True, verbose_name='العلامة التجارية')
    type = models.CharField(max_length=100, verbose_name='النوع')
    dosage = models.CharField(max_length=100, verbose_name='الجرعة')
    frequency = models.CharField(max_length=100, verbose_name='التكرار')
    start_date = models.DateField(verbose_name='تاريخ البدء')
    end_date = models.DateField(null=True, blank=True, verbose_name='تاريخ الانتهاء')
    time_of_day = models.CharField(max_length=100, blank=True, verbose_name='وقت اليوم')
    notes = models.TextField(blank=True, verbose_name='ملاحظات')
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'مكمل غذائي'
        verbose_name_plural = 'المكملات الغذائية'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.name} - {self.user.username}'


# نظام الأحداث والفعاليات
class Event(models.Model):
    """الأحداث والفعاليات"""
    EVENT_TYPE_CHOICES = [
        ('competition', 'مسابقة'),
        ('workshop', 'ورشة عمل'),
        ('seminar', 'ندوة'),
        ('challenge', 'تحدي'),
        ('social', 'اجتماعي'),
        ('charity', 'خيري'),
    ]

    STATUS_CHOICES = [
        ('upcoming', 'قادم'),
        ('ongoing', 'جاري'),
        ('completed', 'مكتمل'),
        ('cancelled', 'ملغي'),
    ]

    gym = models.ForeignKey(User, on_delete=models.CASCADE, related_name='events', verbose_name='النادي')
    title = models.CharField(max_length=200, verbose_name='العنوان')
    slug = models.SlugField(max_length=200, unique=True, verbose_name='الرابط')
    event_type = models.CharField(max_length=20, choices=EVENT_TYPE_CHOICES, verbose_name='نوع الحدث')
    description = models.TextField(verbose_name='الوصف')
    start_date = models.DateTimeField(verbose_name='تاريخ البدء')
    end_date = models.DateTimeField(verbose_name='تاريخ الانتهاء')
    location = models.CharField(max_length=200, verbose_name='الموقع')
    max_participants = models.PositiveIntegerField(null=True, blank=True, verbose_name='الحد الأقصى للمشاركين')
    current_participants = models.PositiveIntegerField(default=0, verbose_name='المشاركون الحاليين')
    registration_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='رسوم التسجيل')
    prize = models.TextField(blank=True, verbose_name='الجائزة')
    requirements = models.TextField(blank=True, verbose_name='المتطلبات')
    image_url = models.URLField(blank=True, verbose_name='صورة الحدث')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='upcoming', verbose_name='الحالة')
    is_published = models.BooleanField(default=False, verbose_name='منشور')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'حدث'
        verbose_name_plural = 'الأحداث'
        ordering = ['-start_date']

    def __str__(self):
        return self.title

    def is_full(self):
        """هل الحدث ممتلئ؟"""
        return self.max_participants and self.current_participants >= self.max_participants


class EventRegistration(models.Model):
    """تسجيلات الأحداث"""
    STATUS_CHOICES = [
        ('registered', 'مسجل'),
        ('confirmed', 'مؤكد'),
        ('attended', 'حضر'),
        ('cancelled', 'ملغي'),
        ('no_show', 'لم يحضر'),
    ]

    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='registrations', verbose_name='الحدث')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='event_registrations', verbose_name='المستخدم')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='registered', verbose_name='الحالة')
    registration_date = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ التسجيل')
    payment_status = models.BooleanField(default=False, verbose_name='مدفوع')
    payment_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='المبلغ المدفوع')
    notes = models.TextField(blank=True, verbose_name='ملاحظات')

    class Meta:
        verbose_name = 'تسجيل حدث'
        verbose_name_plural = 'تسجيلات الأحداث'
        ordering = ['-registration_date']
        unique_together = ['event', 'user']

    def __str__(self):
        return f'{self.user.username} - {self.event.title}'


class EventReview(models.Model):
    """تقييمات الأحداث"""
    RATING_CHOICES = [(i, str(i)) for i in range(1, 6)]

    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='reviews', verbose_name='الحدث')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='event_reviews', verbose_name='المستخدم')
    rating = models.PositiveIntegerField(choices=RATING_CHOICES, verbose_name='التقييم')
    comment = models.TextField(verbose_name='التعليق')
    is_approved = models.BooleanField(default=False, verbose_name='موافق عليه')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'تقييم حدث'
        verbose_name_plural = 'تقييمات الأحداث'
        ordering = ['-created_at']
        unique_together = ['event', 'user']

    def __str__(self):
        return f'تقييم {self.event.title} من {self.user.username}'


# نظام التقارير المتقدمة
class CustomReport(models.Model):
    """التقارير المخصصة"""
    REPORT_TYPE_CHOICES = [
        ('financial', 'مالي'),
        ('attendance', 'حضور'),
        ('performance', 'أداء'),
        ('membership', 'اشتراكات'),
        ('equipment', 'معدات'),
        ('inventory', 'مخزون'),
        ('marketing', 'تسويق'),
        ('custom', 'مخصص'),
    ]

    FREQUENCY_CHOICES = [
        ('daily', 'يومي'),
        ('weekly', 'أسبوعي'),
        ('monthly', 'شهري'),
        ('quarterly', 'ربع سنوي'),
        ('yearly', 'سنوي'),
        ('on_demand', 'عند الطلب'),
    ]

    FORMAT_CHOICES = [
        ('pdf', 'PDF'),
        ('excel', 'Excel'),
        ('csv', 'CSV'),
        ('html', 'HTML'),
    ]

    name = models.CharField(max_length=200, verbose_name='اسم التقرير')
    gym = models.ForeignKey(User, on_delete=models.CASCADE, related_name='custom_reports', verbose_name='النادي')
    report_type = models.CharField(max_length=20, choices=REPORT_TYPE_CHOICES, verbose_name='نوع التقرير')
    frequency = models.CharField(max_length=20, choices=FREQUENCY_CHOICES, default='monthly', verbose_name='التكرار')
    format = models.CharField(max_length=10, choices=FORMAT_CHOICES, default='pdf', verbose_name='التنسيق')
    parameters = models.JSONField(default=dict, blank=True, verbose_name='المعاملات')
    filters = models.JSONField(default=dict, blank=True, verbose_name='الفلاتر')
    columns = models.JSONField(default=list, blank=True, verbose_name='الأعمدة')
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    auto_email = models.BooleanField(default=False, verbose_name='إرسال تلقائي')
    email_recipients = models.JSONField(default=list, blank=True, verbose_name='المستلمين')
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='created_reports', verbose_name='أنشأه')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'تقرير مخصص'
        verbose_name_plural = 'التقارير المخصصة'
        ordering = ['-created_at']

    def __str__(self):
        return self.name


class ReportSchedule(models.Model):
    """جدولة التقارير"""
    STATUS_CHOICES = [
        ('pending', 'معلق'),
        ('running', 'جاري'),
        ('completed', 'مكتمل'),
        ('failed', 'فشل'),
    ]

    report = models.ForeignKey(CustomReport, on_delete=models.CASCADE, related_name='schedules', verbose_name='التقرير')
    scheduled_at = models.DateTimeField(verbose_name='وقت الجدولة')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name='الحالة')
    started_at = models.DateTimeField(null=True, blank=True, verbose_name='وقت البدء')
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name='وقت الانتهاء')
    output_file = models.CharField(max_length=500, blank=True, verbose_name='ملف الإخراج')
    error_message = models.TextField(blank=True, verbose_name='رسالة الخطأ')
    email_sent = models.BooleanField(default=False, verbose_name='تم إرسال البريد')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'جدولة تقرير'
        verbose_name_plural = 'جدولات التقارير'
        ordering = ['-scheduled_at']

    def __str__(self):
        return f'{self.report.name} - {self.scheduled_at}'


class DashboardWidget(models.Model):
    """أدوات لوحة المعلومات"""
    WIDGET_TYPE_CHOICES = [
        ('chart', 'رسم بياني'),
        ('metric', 'مقياس'),
        ('table', 'جدول'),
        ('list', 'قائمة'),
        ('map', 'خريطة'),
        ('calendar', 'تقويم'),
    ]

    CHART_TYPE_CHOICES = [
        ('line', 'خط'),
        ('bar', 'أعمدة'),
        ('pie', 'دائري'),
        ('area', 'منطقة'),
        ('scatter', 'نقاط'),
    ]

    name = models.CharField(max_length=200, verbose_name='اسم الأداة')
    gym = models.ForeignKey(User, on_delete=models.CASCADE, related_name='dashboard_widgets', verbose_name='النادي')
    widget_type = models.CharField(max_length=20, choices=WIDGET_TYPE_CHOICES, verbose_name='نوع الأداة')
    chart_type = models.CharField(max_length=20, choices=CHART_TYPE_CHOICES, blank=True, verbose_name='نوع الرسم')
    data_source = models.CharField(max_length=200, verbose_name='مصدر البيانات')
    query = models.JSONField(default=dict, blank=True, verbose_name='الاستعلام')
    position_x = models.PositiveIntegerField(default=0, verbose_name='الموضع X')
    position_y = models.PositiveIntegerField(default=0, verbose_name='الموضع Y')
    width = models.PositiveIntegerField(default=4, verbose_name='العرض')
    height = models.PositiveIntegerField(default=3, verbose_name='الارتفاع')
    refresh_interval = models.PositiveIntegerField(default=300, verbose_name='فترة التحديث (ثانية)')
    is_visible = models.BooleanField(default=True, verbose_name='مرئي')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'أداة لوحة معلومات'
        verbose_name_plural = 'أدوات لوحة المعلومات'
        ordering = ['position_y', 'position_x']

    def __str__(self):
        return self.name


class Dashboard(models.Model):
    """لوحات المعلومات"""
    name = models.CharField(max_length=200, verbose_name='اسم اللوحة')
    gym = models.ForeignKey(User, on_delete=models.CASCADE, related_name='dashboards', verbose_name='النادي')
    widgets = models.ManyToManyField(DashboardWidget, related_name='dashboards', verbose_name='الأدوات')
    layout = models.JSONField(default=dict, blank=True, verbose_name='التخطيط')
    is_default = models.BooleanField(default=False, verbose_name='افتراضي')
    is_public = models.BooleanField(default=False, verbose_name='عام')
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='created_dashboards', verbose_name='أنشأه')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'لوحة معلومات'
        verbose_name_plural = 'لوحات المعلومات'
        ordering = ['-created_at']

    def __str__(self):
        return self.name


class DataExport(models.Model):
    """تصدير البيانات"""
    STATUS_CHOICES = [
        ('pending', 'معلق'),
        ('processing', 'قيد المعالجة'),
        ('completed', 'مكتمل'),
        ('failed', 'فشل'),
    ]

    EXPORT_TYPE_CHOICES = [
        ('members', 'الأعضاء'),
        ('trainers', 'المدربين'),
        ('subscriptions', 'الاشتراكات'),
        ('payments', 'المدفوعات'),
        ('attendance', 'الحضور'),
        ('equipment', 'المعدات'),
        ('inventory', 'المخزون'),
        ('custom', 'مخصص'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='data_exports', verbose_name='المستخدم')
    gym = models.ForeignKey(User, on_delete=models.CASCADE, related_name='gym_data_exports', verbose_name='النادي')
    export_type = models.CharField(max_length=20, choices=EXPORT_TYPE_CHOICES, verbose_name='نوع التصدير')
    format = models.CharField(max_length=10, choices=[('pdf', 'PDF'), ('excel', 'Excel'), ('csv', 'CSV')], verbose_name='التنسيق')
    filters = models.JSONField(default=dict, blank=True, verbose_name='الفلاتر')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name='الحالة')
    file_path = models.CharField(max_length=500, blank=True, verbose_name='مسار الملف')
    file_size = models.PositiveIntegerField(null=True, blank=True, verbose_name='حجم الملف (بايت)')
    row_count = models.PositiveIntegerField(null=True, blank=True, verbose_name='عدد الصفوف')
    started_at = models.DateTimeField(null=True, blank=True, verbose_name='وقت البدء')
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name='وقت الانتهاء')
    error_message = models.TextField(blank=True, verbose_name='رسالة الخطأ')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'تصدير بيانات'
        verbose_name_plural = 'تصديرات البيانات'
        ordering = ['-created_at']

    def __str__(self):
        return f'تصدير {self.get_export_type_display()} - {self.user.username}'


# نظام التسويق الرقمي
class MarketingCampaign(models.Model):
    """حملات التسويق الرقمي"""
    STATUS_CHOICES = [
        ('draft', 'مسودة'),
        ('active', 'نشط'),
        ('paused', 'متوقف'),
        ('completed', 'مكتمل'),
        ('cancelled', 'ملغي'),
    ]

    CHANNEL_CHOICES = [
        ('email', 'بريد إلكتروني'),
        ('sms', 'رسالة نصية'),
        ('social', 'وسائل التواصل'),
        ('push', 'إشعار دفع'),
        ('google_ads', 'إعلانات جوجل'),
        ('facebook_ads', 'إعلانات فيسبوك'),
    ]

    name = models.CharField(max_length=200, verbose_name='اسم الحملة')
    gym = models.ForeignKey(User, on_delete=models.CASCADE, related_name='marketing_campaigns', verbose_name='النادي')
    channel = models.CharField(max_length=20, choices=CHANNEL_CHOICES, verbose_name='القناة')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft', verbose_name='الحالة')
    budget = models.DecimalField(max_digits=12, decimal_places=2, default=0, verbose_name='الميزانية')
    spent = models.DecimalField(max_digits=12, decimal_places=2, default=0, verbose_name='المصروف')
    target_audience = models.JSONField(default=dict, blank=True, verbose_name='الجمهور المستهدف')
    start_date = models.DateField(verbose_name='تاريخ البدء')
    end_date = models.DateField(verbose_name='تاريخ الانتهاء')
    impressions = models.PositiveIntegerField(default=0, verbose_name='الظهورات')
    clicks = models.PositiveIntegerField(default=0, verbose_name='النقرات')
    conversions = models.PositiveIntegerField(default=0, verbose_name='التحويلات')
    ctr = models.DecimalField(max_digits=5, decimal_places=2, default=0, verbose_name='معدل النقر %')
    roi = models.DecimalField(max_digits=5, decimal_places=2, default=0, verbose_name='العائد على الاستثمار %')
    notes = models.TextField(blank=True, verbose_name='ملاحظات')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'حملة تسويق'
        verbose_name_plural = 'حملات التسويق'
        ordering = ['-created_at']

    def __str__(self):
        return self.name


class LandingPage(models.Model):
    """صفحات الهبوط"""
    STATUS_CHOICES = [
        ('draft', 'مسودة'),
        ('published', 'منشور'),
        ('archived', 'مؤرشف'),
    ]

    name = models.CharField(max_length=200, verbose_name='اسم الصفحة')
    gym = models.ForeignKey(User, on_delete=models.CASCADE, related_name='landing_pages', verbose_name='النادي')
    slug = models.SlugField(max_length=200, unique=True, verbose_name='الرابط')
    title = models.CharField(max_length=200, verbose_name='العنوان')
    description = models.TextField(verbose_name='الوصف')
    content = models.TextField(verbose_name='المحتوى')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft', verbose_name='الحالة')
    meta_title = models.CharField(max_length=200, blank=True, verbose_name='عنوان META')
    meta_description = models.TextField(blank=True, verbose_name='وصف META')
    keywords = models.JSONField(default=list, blank=True, verbose_name='الكلمات المفتاحية')
    views = models.PositiveIntegerField(default=0, verbose_name='المشاهدات')
    conversions = models.PositiveIntegerField(default=0, verbose_name='التحويلات')
    conversion_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0, verbose_name='معدل التحويل %')
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'صفحة هبوط'
        verbose_name_plural = 'صفحات الهبوط'
        ordering = ['-created_at']

    def __str__(self):
        return self.name


class SEOSetting(models.Model):
    """إعدادات SEO"""
    gym = models.OneToOneField(User, on_delete=models.CASCADE, related_name='seo_settings', verbose_name='النادي')
    site_title = models.CharField(max_length=200, verbose_name='عنوان الموقع')
    site_description = models.TextField(verbose_name='وصف الموقع')
    keywords = models.JSONField(default=list, blank=True, verbose_name='الكلمات المفتاحية')
    google_analytics_id = models.CharField(max_length=100, blank=True, verbose_name='معرف Google Analytics')
    google_tag_manager_id = models.CharField(max_length=100, blank=True, verbose_name='معرف Google Tag Manager')
    facebook_pixel_id = models.CharField(max_length=100, blank=True, verbose_name='معرف Facebook Pixel')
    twitter_handle = models.CharField(max_length=100, blank=True, verbose_name='حساب تويتر')
    instagram_handle = models.CharField(max_length=100, blank=True, verbose_name='حساب إنستغرام')
    facebook_url = models.URLField(blank=True, verbose_name='رابط فيسبوك')
    youtube_url = models.URLField(blank=True, verbose_name='رابط يوتيوب')
    linkedin_url = models.URLField(blank=True, verbose_name='رابط لينكد إن')
    sitemap_url = models.URLField(blank=True, verbose_name='رابط Sitemap')
    robots_txt = models.TextField(blank=True, verbose_name='Robots.txt')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'إعدادات SEO'
        verbose_name_plural = 'إعدادات SEO'

    def __str__(self):
        return f'SEO {self.gym.username}'


# نظام الوصول والأمان
class AccessLog(models.Model):
    """سجلات الوصول"""
    ACTION_CHOICES = [
        ('login', 'تسجيل دخول'),
        ('logout', 'تسجيل خروج'),
        ('failed_login', 'فشل تسجيل دخول'),
        ('password_change', 'تغيير كلمة المرور'),
        ('password_reset', 'إعادة تعيين كلمة المرور'),
        ('profile_update', 'تحديث الملف الشخصي'),
    ]

    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='access_logs', verbose_name='المستخدم')
    action = models.CharField(max_length=50, choices=ACTION_CHOICES, verbose_name='الإجراء')
    ip_address = models.GenericIPAddressField(verbose_name='عنوان IP')
    user_agent = models.TextField(blank=True, verbose_name='User Agent')
    device_type = models.CharField(max_length=50, blank=True, verbose_name='نوع الجهاز')
    browser = models.CharField(max_length=100, blank=True, verbose_name='المتصفح')
    os = models.CharField(max_length=100, blank=True, verbose_name='نظام التشغيل')
    location = models.CharField(max_length=200, blank=True, verbose_name='الموقع')
    success = models.BooleanField(default=True, verbose_name='نجح')
    failure_reason = models.CharField(max_length=200, blank=True, verbose_name='سبب الفشل')
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='الوقت')

    class Meta:
        verbose_name = 'سجل وصول'
        verbose_name_plural = 'سجلات الوصول'
        ordering = ['-timestamp']

    def __str__(self):
        return f'{self.user.username if self.user else "Anonymous"} - {self.action}'


class SecurityAlert(models.Model):
    """تنبيهات الأمان"""
    SEVERITY_CHOICES = [
        ('low', 'منخفض'),
        ('medium', 'متوسط'),
        ('high', 'عالي'),
        ('critical', 'حرج'),
    ]

    TYPE_CHOICES = [
        ('suspicious_login', 'تسجيل دخول مشبوه'),
        ('brute_force', 'محاولة اختراق'),
        ('data_breach', 'اختراق بيانات'),
        ('unusual_activity', 'نشاط غير عادي'),
        ('permission_change', 'تغيير صلاحيات'),
        ('system_error', 'خطأ نظام'),
    ]

    gym = models.ForeignKey(User, on_delete=models.CASCADE, related_name='security_alerts', verbose_name='النادي')
    alert_type = models.CharField(max_length=50, choices=TYPE_CHOICES, verbose_name='نوع التنبيه')
    severity = models.CharField(max_length=20, choices=SEVERITY_CHOICES, verbose_name='الخطورة')
    description = models.TextField(verbose_name='الوصف')
    ip_address = models.GenericIPAddressField(null=True, blank=True, verbose_name='عنوان IP')
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='received_alerts', verbose_name='المستخدم')
    is_resolved = models.BooleanField(default=False, verbose_name='تم الحل')
    resolved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='resolved_security_alerts', verbose_name='حله')
    resolved_at = models.DateTimeField(null=True, blank=True, verbose_name='وقت الحل')
    resolution_notes = models.TextField(blank=True, verbose_name='ملاحظات الحل')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'تنبيه أمان'
        verbose_name_plural = 'تنبيهات الأمان'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.get_alert_type_display()} - {self.gym.username}'


class Permission(models.Model):
    """الصلاحيات"""
    MODULE_CHOICES = [
        ('members', 'الأعضاء'),
        ('trainers', 'المدربين'),
        ('subscriptions', 'الاشتراكات'),
        ('payments', 'المدفوعات'),
        ('equipment', 'المعدات'),
        ('inventory', 'المخزون'),
        ('reports', 'التقارير'),
        ('settings', 'الإعدادات'),
        ('marketing', 'التسويق'),
        ('security', 'الأمان'),
    ]

    ACTION_CHOICES = [
        ('view', 'عرض'),
        ('create', 'إنشاء'),
        ('edit', 'تعديل'),
        ('delete', 'حذف'),
        ('export', 'تصدير'),
        ('approve', 'موافقة'),
    ]

    name = models.CharField(max_length=200, verbose_name='اسم الصلاحية')
    module = models.CharField(max_length=50, choices=MODULE_CHOICES, verbose_name='الوحدة')
    action = models.CharField(max_length=20, choices=ACTION_CHOICES, verbose_name='الإجراء')
    description = models.TextField(blank=True, verbose_name='الوصف')
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'صلاحية'
        verbose_name_plural = 'الصلاحيات'
        ordering = ['module', 'action']
        unique_together = ['module', 'action']

    def __str__(self):
        return f'{self.get_module_display()} - {self.get_action_display}'


class Role(models.Model):
    """الأدوار"""
    name = models.CharField(max_length=100, unique=True, verbose_name='اسم الدور')
    description = models.TextField(blank=True, verbose_name='الوصف')
    permissions = models.ManyToManyField(Permission, related_name='roles', verbose_name='الصلاحيات')
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'دور'
        verbose_name_plural = 'الأدوار'
        ordering = ['name']

    def __str__(self):
        return self.name


# نظام المحاسبة المالية
class Account(models.Model):
    """الحسابات المحاسبية"""
    ACCOUNT_TYPE_CHOICES = [
        ('asset', 'أصل'),
        ('liability', 'التزام'),
        ('equity', 'حقوق ملكية'),
        ('revenue', 'إيراد'),
        ('expense', 'مصروف'),
    ]

    gym = models.ForeignKey(User, on_delete=models.CASCADE, related_name='accounts', verbose_name='النادي')
    account_code = models.CharField(max_length=20, unique=True, verbose_name='رمز الحساب')
    account_name = models.CharField(max_length=200, verbose_name='اسم الحساب')
    account_type = models.CharField(max_length=20, choices=ACCOUNT_TYPE_CHOICES, verbose_name='نوع الحساب')
    parent_account = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, related_name='child_accounts', verbose_name='الحساب الأب')
    description = models.TextField(blank=True, verbose_name='الوصف')
    opening_balance = models.DecimalField(max_digits=15, decimal_places=2, default=0, verbose_name='الرصيد الافتتاحي')
    current_balance = models.DecimalField(max_digits=15, decimal_places=2, default=0, verbose_name='الرصيد الحالي')
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'حساب محاسبي'
        verbose_name_plural = 'الحسابات المحاسبية'
        ordering = ['account_code']

    def __str__(self):
        return f'{self.account_code} - {self.account_name}'


class JournalEntry(models.Model):
    """القيود المحاسبية"""
    STATUS_CHOICES = [
        ('draft', 'مسودة'),
        ('posted', 'مرحلة'),
        ('voided', 'ملغاة'),
    ]

    gym = models.ForeignKey(User, on_delete=models.CASCADE, related_name='journal_entries', verbose_name='النادي')
    entry_number = models.CharField(max_length=50, unique=True, verbose_name='رقم القيد')
    entry_date = models.DateField(verbose_name='تاريخ القيد')
    description = models.TextField(verbose_name='الوصف')
    reference = models.CharField(max_length=200, blank=True, verbose_name='المرجع')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft', verbose_name='الحالة')
    total_debit = models.DecimalField(max_digits=15, decimal_places=2, default=0, verbose_name='إجمالي المدين')
    total_credit = models.DecimalField(max_digits=15, decimal_places=2, default=0, verbose_name='إجمالي الدائن')
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='created_entries', verbose_name='أنشأه')
    posted_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='posted_entries', verbose_name='مرحله')
    posted_at = models.DateTimeField(null=True, blank=True, verbose_name='وقت الترحيل')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'قيد محاسبي'
        verbose_name_plural = 'القيود المحاسبية'
        ordering = ['-entry_date', '-entry_number']

    def __str__(self):
        return f'{self.entry_number} - {self.entry_date}'


class JournalLine(models.Model):
    """بنود القيود المحاسبية"""
    journal_entry = models.ForeignKey(JournalEntry, on_delete=models.CASCADE, related_name='lines', verbose_name='القيد')
    account = models.ForeignKey(Account, on_delete=models.PROTECT, related_name='journal_lines', verbose_name='الحساب')
    description = models.CharField(max_length=500, blank=True, verbose_name='الوصف')
    debit_amount = models.DecimalField(max_digits=15, decimal_places=2, default=0, verbose_name='مبلغ المدين')
    credit_amount = models.DecimalField(max_digits=15, decimal_places=2, default=0, verbose_name='مبلغ الدائن')
    cost_center = models.CharField(max_length=100, blank=True, verbose_name='مركز التكلفة')

    class Meta:
        verbose_name = 'بند قيد'
        verbose_name_plural = 'بنود القيود'
        ordering = ['account']

    def __str__(self):
        return f'{self.account.account_code} - {self.debit_amount}/{self.credit_amount}'


class TaxRate(models.Model):
    """معدلات الضرائب"""
    gym = models.ForeignKey(User, on_delete=models.CASCADE, related_name='tax_rates', verbose_name='النادي')
    name = models.CharField(max_length=200, verbose_name='اسم الضريبة')
    rate = models.DecimalField(max_digits=5, decimal_places=2, verbose_name='معدل الضريبة %')
    description = models.TextField(blank=True, verbose_name='الوصف')
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    effective_from = models.DateField(verbose_name='ساري من')
    effective_to = models.DateField(null=True, blank=True, verbose_name='ساري إلى')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'معدل ضريبة'
        verbose_name_plural = 'معدلات الضرائب'
        ordering = ['-effective_from']

    def __str__(self):
        return f'{self.name} - {self.rate}%'


# ==================== نظام إدارة الأحداث والفعاليات المتقدم ====================

class AdvancedEvent(models.Model):
    """الأحداث والفعاليات المتقدمة"""
    gym = models.ForeignKey(User, on_delete=models.CASCADE, related_name='advanced_events', verbose_name='النادي')
    title = models.CharField(max_length=200, verbose_name='عنوان الفعالية')
    description = models.TextField(verbose_name='الوصف')
    event_type = models.CharField(max_length=50, choices=[
        ('competition', 'مسابقة'),
        ('workshop', 'ورشة عمل'),
        ('seminar', 'ندوة'),
        ('charity', 'خيري'),
        ('social', 'اجتماعي'),
        ('exhibition', 'معرض'),
    ], verbose_name='نوع الفعالية')
    location = models.CharField(max_length=200, verbose_name='الموقع')
    max_participants = models.PositiveIntegerField(verbose_name='الحد الأقصى للمشاركين')
    current_participants = models.PositiveIntegerField(default=0, verbose_name='المشاركون الحاليين')
    registration_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='رسوم التسجيل (د.ع)')
    start_date = models.DateTimeField(verbose_name='تاريخ البدء')
    end_date = models.DateTimeField(verbose_name='تاريخ الانتهاء')
    image = models.URLField(blank=True, null=True, verbose_name='صورة الفعالية')
    requirements = models.TextField(blank=True, verbose_name='المتطلبات')
    prize = models.TextField(blank=True, verbose_name='الجوائز')
    is_featured = models.BooleanField(default=False, verbose_name='مميز')
    is_published = models.BooleanField(default=False, verbose_name='منشور')
    registration_deadline = models.DateTimeField(verbose_name='موعد نهائي للتسجيل')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'فعالية متقدمة'
        verbose_name_plural = 'الفعاليات المتقدمة'
        ordering = ['-start_date']

    def __str__(self):
        return self.title


class EventTicket(models.Model):
    """تذاكر الفعاليات"""
    event = models.ForeignKey(AdvancedEvent, on_delete=models.CASCADE, related_name='tickets', verbose_name='الفعالية')
    participant = models.ForeignKey(User, on_delete=models.CASCADE, related_name='event_tickets', verbose_name='المشارك')
    ticket_number = models.CharField(max_length=50, unique=True, verbose_name='رقم التذكرة')
    qr_code = models.CharField(max_length=200, blank=True, verbose_name='رمز QR')
    status = models.CharField(max_length=20, choices=[
        ('registered', 'مسجل'),
        ('confirmed', 'مؤكد'),
        ('checked_in', 'حضر'),
        ('cancelled', 'ملغي'),
        ('no_show', 'لم يحضر'),
    ], default='registered', verbose_name='الحالة')
    payment_status = models.CharField(max_length=20, choices=[
        ('pending', 'معلق'),
        ('paid', 'مدفوع'),
        ('refunded', 'مسترد'),
    ], default='pending', verbose_name='حالة الدفع')
    amount_paid = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='المبلغ المدفوع')
    registered_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ التسجيل')
    checked_in_at = models.DateTimeField(null=True, blank=True, verbose_name='وقت الحضور')

    class Meta:
        verbose_name = 'تذكرة فعالية'
        verbose_name_plural = 'تذاكر الفعاليات'
        ordering = ['-registered_at']

    def __str__(self):
        return f'{self.ticket_number} - {self.participant.username}'


# ==================== نظام التجارة الإلكترونية ====================

class Product(models.Model):
    """المنتجات الرياضية"""
    gym = models.ForeignKey(User, on_delete=models.CASCADE, related_name='products', verbose_name='النادي')
    name = models.CharField(max_length=200, verbose_name='اسم المنتج')
    description = models.TextField(verbose_name='الوصف')
    category = models.CharField(max_length=50, choices=[
        ('supplements', 'مكملات غذائية'),
        ('equipment', 'معدات'),
        ('clothing', 'ملابس'),
        ('accessories', 'إكسسوارات'),
        ('drinks', 'مشروبات'),
        ('other', 'أخرى'),
    ], verbose_name='الفئة')
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='السعر (د.ع)')
    discount_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, verbose_name='سعر الخصم')
    stock_quantity = models.PositiveIntegerField(default=0, verbose_name='الكمية في المخزون')
    minimum_stock = models.PositiveIntegerField(default=10, verbose_name='الحد الأدنى للمخزون')
    sku = models.CharField(max_length=50, unique=True, verbose_name='رمز المنتج')
    barcode = models.CharField(max_length=50, blank=True, verbose_name='الباركود')
    image = models.URLField(blank=True, null=True, verbose_name='صورة المنتج')
    images = models.JSONField(default=list, blank=True, verbose_name='صور إضافية')
    weight = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True, verbose_name='الوزن (كجم)')
    dimensions = models.CharField(max_length=50, blank=True, verbose_name='الأبعاد')
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    is_featured = models.BooleanField(default=False, verbose_name='مميز')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'منتج'
        verbose_name_plural = 'المنتجات'
        ordering = ['-created_at']

    def __str__(self):
        return self.name


class ProductCategory(models.Model):
    """فئات المنتجات"""
    name = models.CharField(max_length=100, verbose_name='اسم الفئة')
    description = models.TextField(blank=True, verbose_name='الوصف')
    icon = models.CharField(max_length=50, blank=True, verbose_name='الأيقونة')
    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='children', verbose_name='الفئة الأب')
    order = models.PositiveIntegerField(default=0, verbose_name='الترتيب')
    is_active = models.BooleanField(default=True, verbose_name='نشط')

    class Meta:
        verbose_name = 'فئة منتج'
        verbose_name_plural = 'فئات المنتجات'
        ordering = ['order', 'name']

    def __str__(self):
        return self.name


class Order(models.Model):
    """الطلبات"""
    gym = models.ForeignKey(User, on_delete=models.CASCADE, related_name='orders', verbose_name='النادي')
    customer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='customer_orders', verbose_name='العميل')
    order_number = models.CharField(max_length=50, unique=True, verbose_name='رقم الطلب')
    status = models.CharField(max_length=20, choices=[
        ('pending', 'معلق'),
        ('confirmed', 'مؤكد'),
        ('processing', 'قيد المعالجة'),
        ('shipped', 'تم الشحن'),
        ('delivered', 'تم التوصيل'),
        ('cancelled', 'ملغي'),
        ('refunded', 'مسترد'),
    ], default='pending', verbose_name='الحالة')
    payment_status = models.CharField(max_length=20, choices=[
        ('pending', 'معلق'),
        ('paid', 'مدفوع'),
        ('failed', 'فشل'),
        ('refunded', 'مسترد'),
    ], default='pending', verbose_name='حالة الدفع')
    payment_method = models.CharField(max_length=50, choices=[
        ('cash', 'نقدي'),
        ('card', 'بطاقة'),
        ('transfer', 'تحويل بنكي'),
        ('online', 'دفع إلكتروني'),
    ], verbose_name='طريقة الدفع')
    subtotal = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='المجموع الفرعي')
    tax = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='الضريبة')
    shipping_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='رسوم الشحن')
    discount = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='الخصم')
    total = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='الإجمالي')
    notes = models.TextField(blank=True, verbose_name='ملاحظات')
    shipping_address = models.TextField(verbose_name='عنوان الشحن')
    tracking_number = models.CharField(max_length=100, blank=True, verbose_name='رقم التتبع')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'طلب'
        verbose_name_plural = 'الطلبات'
        ordering = ['-created_at']

    def __str__(self):
        return self.order_number


class OrderItem(models.Model):
    """بنود الطلب"""
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items', verbose_name='الطلب')
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name='order_items', verbose_name='المنتج')
    quantity = models.PositiveIntegerField(verbose_name='الكمية')
    unit_price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='السعر الوحد')
    discount = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='الخصم')
    subtotal = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='المجموع')

    class Meta:
        verbose_name = 'بند طلب'
        verbose_name_plural = 'بنود الطلب'

    def __str__(self):
        return f'{self.product.name} x {self.quantity}'


# ==================== نظام Booking/Cancellation المتقدم ====================

class BookingRule(models.Model):
    """قواعد الحجز"""
    gym = models.ForeignKey(User, on_delete=models.CASCADE, related_name='booking_rules', verbose_name='النادي')
    name = models.CharField(max_length=200, verbose_name='اسم القاعدة')
    description = models.TextField(blank=True, verbose_name='الوصف')
    max_advance_booking_days = models.PositiveIntegerField(default=30, verbose_name='أقصى أيام للحجز المسبق')
    min_advance_booking_hours = models.PositiveIntegerField(default=2, verbose_name='أقل ساعات للحجز المسبق')
    max_cancellation_hours = models.PositiveIntegerField(default=24, verbose_name='أقصى ساعات للإلغاء')
    cancellation_fee_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=0, verbose_name='نسبة رسوم الإلغاء %')
    allow_waitlist = models.BooleanField(default=True, verbose_name='السماح بقائمة الانتظار')
    max_waitlist_size = models.PositiveIntegerField(default=20, verbose_name='حجم قائمة الانتظار الأقصى')
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'قاعدة حجز'
        verbose_name_plural = 'قواعد الحجز'

    def __str__(self):
        return self.name


class Waitlist(models.Model):
    """قائمة الانتظار"""
    booking = models.ForeignKey('GymBooking', on_delete=models.CASCADE, related_name='waitlist_entries', verbose_name='الحجز')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='waitlist_entries', verbose_name='المستخدم')
    position = models.PositiveIntegerField(verbose_name='الموقع في القائمة')
    notified = models.BooleanField(default=False, verbose_name='تم الإشعار')
    notified_at = models.DateTimeField(null=True, blank=True, verbose_name='وقت الإشعار')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإضافة')

    class Meta:
        verbose_name = 'قائمة انتظار'
        verbose_name_plural = 'قوائم الانتظار'
        ordering = ['position', 'created_at']

    def __str__(self):
        return f'{self.user.username} - الموقع {self.position}'


class BookingHistory(models.Model):
    """سجل الحجوزات"""
    booking = models.ForeignKey('GymBooking', on_delete=models.CASCADE, related_name='history', verbose_name='الحجز')
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='booking_history', verbose_name='المستخدم')
    action = models.CharField(max_length=50, choices=[
        ('created', 'إنشاء'),
        ('confirmed', 'تأكيد'),
        ('cancelled', 'إلغاء'),
        ('rescheduled', 'إعادة جدولة'),
        ('no_show', 'عدم حضور'),
        ('completed', 'إكمال'),
    ], verbose_name='الإجراء')
    notes = models.TextField(blank=True, verbose_name='ملاحظات')
    old_date = models.DateTimeField(null=True, blank=True, verbose_name='التاريخ القديم')
    new_date = models.DateTimeField(null=True, blank=True, verbose_name='التاريخ الجديد')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإجراء')

    class Meta:
        verbose_name = 'سجل حجز'
        verbose_name_plural = 'سجلات الحجوزات'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.booking.id} - {self.action}'


# ==================== نظام المراسلة الداخلية المتقدم ====================

class InternalMessage(models.Model):
    """الرسائل الداخلية"""
    gym = models.ForeignKey(User, on_delete=models.CASCADE, related_name='internal_messages', verbose_name='النادي')
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_internal_messages', verbose_name='المرسل')
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_internal_messages', verbose_name='المستقبل')
    subject = models.CharField(max_length=200, verbose_name='الموضوع')
    message = models.TextField(verbose_name='الرسالة')
    priority = models.CharField(max_length=20, choices=[
        ('low', 'منخفض'),
        ('normal', 'عادي'),
        ('high', 'عالي'),
        ('urgent', 'عاجل'),
    ], default='normal', verbose_name='الأولوية')
    is_read = models.BooleanField(default=False, verbose_name='تم القراءة')
    read_at = models.DateTimeField(null=True, blank=True, verbose_name='وقت القراءة')
    has_attachment = models.BooleanField(default=False, verbose_name='يحتوي مرفقات')
    parent_message = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='replies', verbose_name='الرسالة الأب')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإرسال')

    class Meta:
        verbose_name = 'رسالة داخلية'
        verbose_name_plural = 'الرسائل الداخلية'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.sender.username} → {self.recipient.username}: {self.subject}'


class MessageAttachmentDuplicate(models.Model):
    """مرفقات الرسائل (نسخة مكررة - يجب حذفها)"""
    message = models.ForeignKey(InternalMessage, on_delete=models.CASCADE, related_name='attachments_dup', verbose_name='الرسالة')
    file = models.FileField(upload_to='message_attachments/%Y/%m/', verbose_name='الملف')
    file_name = models.CharField(max_length=200, blank=True, verbose_name='اسم الملف')
    file_size = models.PositiveIntegerField(null=True, blank=True, verbose_name='حجم الملف (بايت)')
    file_type = models.CharField(max_length=50, blank=True, verbose_name='نوع الملف')
    uploaded_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الرفع')

    class Meta:
        verbose_name = 'مرفق رسالة (مكرر)'
        verbose_name_plural = 'مرفقات الرسائل (مكررة)'
        abstract = True  # Make abstract to avoid duplicate registration

    def __str__(self):
        return self.file_name


class GroupMessage(models.Model):
    """الرسائل الجماعية"""
    gym = models.ForeignKey(User, on_delete=models.CASCADE, related_name='group_messages', verbose_name='النادي')
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_group_messages', verbose_name='المرسل')
    subject = models.CharField(max_length=200, verbose_name='الموضوع')
    message = models.TextField(verbose_name='الرسالة')
    recipients = models.ManyToManyField(User, related_name='received_group_messages', verbose_name='المستقبلين')
    recipient_type = models.CharField(max_length=50, choices=[
        ('all', 'الجميع'),
        ('trainers', 'المدربين'),
        ('trainees', 'المتدربين'),
        ('managers', 'المديرين'),
        ('custom', 'مخصص'),
    ], default='all', verbose_name='نوع المستقبلين')
    sent_count = models.PositiveIntegerField(default=0, verbose_name='عدد الإرسال')
    read_count = models.PositiveIntegerField(default=0, verbose_name='عدد القراءة')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإرسال')

    class Meta:
        verbose_name = 'رسالة جماعية'
        verbose_name_plural = 'الرسائل الجماعية'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.sender.username}: {self.subject}'


class NotificationSetting(models.Model):
    """إعدادات الإشعارات"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='notification_settings', verbose_name='المستخدم')
    email_notifications = models.BooleanField(default=True, verbose_name='إشعارات البريد الإلكتروني')
    sms_notifications = models.BooleanField(default=False, verbose_name='إشعارات الرسائل النصية')
    push_notifications = models.BooleanField(default=True, verbose_name='إشعارات الدفع')
    receive_messages = models.BooleanField(default=True, verbose_name='استقبال الرسائل')
    receive_announcements = models.BooleanField(default=True, verbose_name='استقبال الإعلانات')
    receive_updates = models.BooleanField(default=True, verbose_name='استقبال التحديثات')
    quiet_hours_start = models.TimeField(null=True, blank=True, verbose_name='بداية ساعات الصمت')
    quiet_hours_end = models.TimeField(null=True, blank=True, verbose_name='نهاية ساعات الصمت')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'إعدادات إشعارات'
        verbose_name_plural = 'إعدادات الإشعارات'

    def __str__(self):
        return f'إعدادات {self.user.username}'


# ==================== نظام Helpdesk ====================

class HelpdeskTicket(models.Model):
    """تذاكر الدعم الفني"""
    gym = models.ForeignKey(User, on_delete=models.CASCADE, related_name='helpdesk_tickets', verbose_name='النادي')
    requester = models.ForeignKey(User, on_delete=models.CASCADE, related_name='requested_tickets', verbose_name='مقدم الطلب')
    subject = models.CharField(max_length=200, verbose_name='الموضوع')
    description = models.TextField(verbose_name='الوصف')
    category = models.CharField(max_length=50, choices=[
        ('technical', 'فني'),
        ('billing', 'فوترة'),
        ('account', 'حساب'),
        ('feature', 'ميزة'),
        ('other', 'أخرى'),
    ], verbose_name='الفئة')
    priority = models.CharField(max_length=20, choices=[
        ('low', 'منخفض'),
        ('medium', 'متوسط'),
        ('high', 'عالي'),
        ('urgent', 'عاجل'),
    ], default='medium', verbose_name='الأولوية')
    status = models.CharField(max_length=20, choices=[
        ('open', 'مفتوح'),
        ('in_progress', 'قيد المعالجة'),
        ('resolved', 'محلول'),
        ('closed', 'مغلق'),
    ], default='open', verbose_name='الحالة')
    assigned_to = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='helpdesk_assigned_tickets', verbose_name='المسؤول')
    resolution = models.TextField(blank=True, verbose_name='الحل')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'تذكرة دعم'
        verbose_name_plural = 'تذاكر الدعم'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.subject} - {self.requester.username}'


class TicketCommentDuplicate(models.Model):
    """تعليقات التذاكر (نسخة مكررة - يجب حذفها)"""
    ticket = models.ForeignKey(HelpdeskTicket, on_delete=models.CASCADE, related_name='comments_dup', verbose_name='التذكرة')
    author = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True, verbose_name='الكاتب')
    comment = models.TextField(verbose_name='التعليق')
    is_internal = models.BooleanField(default=False, verbose_name='داخلي')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإضافة')

    class Meta:
        verbose_name = 'تعليق تذكرة (مكرر)'
        verbose_name_plural = 'تعليقات التذاكر (مكررة)'
        ordering = ['created_at']
        abstract = True  # Make abstract to avoid duplicate registration

    def __str__(self):
        return f'{self.ticket.subject} - {self.author.username}'


# ==================== نظام CRM ====================

class CustomerProfile(models.Model):
    """ملف العميل"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='customer_profile', verbose_name='المستخدم')
    membership_level = models.CharField(max_length=50, choices=[
        ('bronze', 'برونزي'),
        ('silver', 'فضي'),
        ('gold', 'ذهبي'),
        ('platinum', 'بلاتين'),
    ], default='bronze', verbose_name='مستوى العضوية')
    total_spent = models.DecimalField(max_digits=15, decimal_places=2, default=0, verbose_name='إجمالي الإنفاق')
    total_visits = models.PositiveIntegerField(default=0, verbose_name='إجمالي الزيارات')
    last_visit = models.DateTimeField(null=True, blank=True, verbose_name='آخر زيارة')
    notes = models.TextField(blank=True, verbose_name='ملاحظات')
    preferences = models.JSONField(default=dict, blank=True, verbose_name='التفضيلات')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'ملف عميل'
        verbose_name_plural = 'ملفات العملاء'

    def __str__(self):
        return f'عميل: {self.user.username}'


class FollowUp(models.Model):
    """المتابعات"""
    gym = models.ForeignKey(User, on_delete=models.CASCADE, related_name='follow_ups', verbose_name='النادي')
    customer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='customer_follow_ups', verbose_name='العميل')
    assigned_to = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='assigned_follow_ups', verbose_name='المسؤول')
    type = models.CharField(max_length=50, choices=[
        ('call', 'اتصال'),
        ('email', 'بريد إلكتروني'),
        ('visit', 'زيارة'),
        ('meeting', 'اجتماع'),
    ], verbose_name='نوع المتابعة')
    notes = models.TextField(verbose_name='ملاحظات')
    status = models.CharField(max_length=20, choices=[
        ('scheduled', 'مجدول'),
        ('completed', 'مكتمل'),
        ('cancelled', 'ملغي'),
    ], default='scheduled', verbose_name='الحالة')
    follow_up_date = models.DateTimeField(verbose_name='تاريخ المتابعة')
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name='تاريخ الإكمال')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'متابعة'
        verbose_name_plural = 'المتابعات'
        ordering = ['follow_up_date']

    def __str__(self):
        return f'{self.customer.username} - {self.follow_up_date}'


# ==================== نظام تحليلات الأداء ====================

class PerformanceReport(models.Model):
    """تقرير الأداء"""
    gym = models.ForeignKey(User, on_delete=models.CASCADE, related_name='gym_performance_reports', verbose_name='النادي')
    trainee = models.ForeignKey(User, on_delete=models.CASCADE, related_name='trainee_performance_reports', verbose_name='المتدرب')
    trainer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='trainer_performance_reports', verbose_name='المدرب')
    report_period = models.CharField(max_length=50, choices=[
        ('weekly', 'أسبوعي'),
        ('monthly', 'شهري'),
        ('quarterly', 'ربع سنوي'),
    ], verbose_name='فترة التقرير')
    start_date = models.DateField(verbose_name='تاريخ البدء')
    end_date = models.DateField(verbose_name='تاريخ الانتهاء')
    overall_score = models.DecimalField(max_digits=5, decimal_places=2, verbose_name='النتيجة العامة')
    strength_score = models.DecimalField(max_digits=5, decimal_places=2, verbose_name='نتيجة القوة')
    endurance_score = models.DecimalField(max_digits=5, decimal_places=2, verbose_name='نتيجة التحمل')
    flexibility_score = models.DecimalField(max_digits=5, decimal_places=2, verbose_name='نتيجة المرونة')
    attendance_rate = models.DecimalField(max_digits=5, decimal_places=2, verbose_name='نسبة الحضور %')
    goals_achieved = models.PositiveIntegerField(verbose_name='الأهداف المحققة')
    trainer_notes = models.TextField(blank=True, verbose_name='ملاحظات المدرب')
    recommendations = models.TextField(blank=True, verbose_name='التوصيات')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'تقرير أداء'
        verbose_name_plural = 'تقارير الأداء'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.trainee.username} - {self.report_period}'


class Goal(models.Model):
    """الأهداف"""
    trainee = models.ForeignKey(User, on_delete=models.CASCADE, related_name='goals', verbose_name='المتدرب')
    trainer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='assigned_goals', verbose_name='المدرب')
    title = models.CharField(max_length=200, verbose_name='العنوان')
    description = models.TextField(verbose_name='الوصف')
    target_value = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='القيمة المستهدفة')
    current_value = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='القيمة الحالية')
    unit = models.CharField(max_length=50, verbose_name='الوحدة')
    start_date = models.DateField(verbose_name='تاريخ البدء')
    target_date = models.DateField(verbose_name='تاريخ الهدف')
    status = models.CharField(max_length=20, choices=[
        ('pending', 'معلق'),
        ('in_progress', 'قيد التقدم'),
        ('achieved', 'محقق'),
        ('missed', 'فات'),
    ], default='pending', verbose_name='الحالة')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'هدف'
        verbose_name_plural = 'الأهداف'
        ordering = ['target_date']

    def __str__(self):
        return self.title


# ==================== نظام تسجيل التمارين ====================

class WorkoutRecording(models.Model):
    """تسجيلات التمارين"""
    gym = models.ForeignKey(User, on_delete=models.CASCADE, related_name='workout_recordings', verbose_name='النادي')
    trainee = models.ForeignKey(User, on_delete=models.CASCADE, related_name='recorded_workouts', verbose_name='المتدرب')
    trainer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='conducted_recordings', verbose_name='المدرب')
    title = models.CharField(max_length=200, verbose_name='العنوان')
    description = models.TextField(blank=True, verbose_name='الوصف')
    video_url = models.URLField(verbose_name='رابط الفيديو')
    duration = models.PositiveIntegerField(verbose_name='المدة (دقيقة)')
    date = models.DateTimeField(verbose_name='تاريخ التمرين')
    exercises_count = models.PositiveIntegerField(default=0, verbose_name='عدد التمارين')
    calories_burned = models.PositiveIntegerField(default=0, verbose_name='السعرات المحروقة')
    is_public = models.BooleanField(default=False, verbose_name='عام')
    views = models.PositiveIntegerField(default=0, verbose_name='المشاهدات')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ التسجيل')

    class Meta:
        verbose_name = 'تسجيل تمرين'
        verbose_name_plural = 'تسجيلات التمارين'
        ordering = ['-date']

    def __str__(self):
        return f'{self.trainee.username} - {self.title}'


class RecordingComment(models.Model):
    """تعليقات التسجيلات"""
    recording = models.ForeignKey(WorkoutRecording, on_delete=models.CASCADE, related_name='comments', verbose_name='التسجيل')
    author = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='الكاتب')
    comment = models.TextField(verbose_name='التعليق')
    timestamp = models.PositiveIntegerField(verbose_name='الوقت (ثانية)')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإضافة')

    class Meta:
        verbose_name = 'تعليق تسجيل'
        verbose_name_plural = 'تعليقات التسجيلات'
        ordering = ['timestamp']

    def __str__(self):
        return f'{self.recording.title} - {self.author.username}'


# ==================== نظام HR (الموارد البشرية) ====================

class Employee(models.Model):
    """الموظفين"""
    gym = models.ForeignKey(User, on_delete=models.CASCADE, related_name='employees', verbose_name='النادي')
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='employee_profile', verbose_name='المستخدم')
    employee_id = models.CharField(max_length=50, unique=True, verbose_name='رقم الموظف')
    position = models.CharField(max_length=100, verbose_name='المسمى الوظيفي')
    department = models.CharField(max_length=100, verbose_name='القسم')
    hire_date = models.DateField(verbose_name='تاريخ التعيين')
    salary = models.DecimalField(max_digits=15, decimal_places=2, verbose_name='الراتب')
    work_hours = models.CharField(max_length=50, verbose_name='ساعات العمل')
    status = models.CharField(max_length=20, choices=[
        ('active', 'نشط'),
        ('on_leave', 'في إجازة'),
        ('suspended', 'موقوف'),
        ('terminated', 'منتهي'),
    ], default='active', verbose_name='الحالة')
    contract_end_date = models.DateField(null=True, blank=True, verbose_name='تاريخ انتهاء العقد')
    emergency_contact = models.CharField(max_length=200, blank=True, verbose_name='جهة الاتصال الطارئة')
    notes = models.TextField(blank=True, verbose_name='ملاحظات')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'موظف'
        verbose_name_plural = 'الموظفين'
        ordering = ['-hire_date']

    def __str__(self):
        return f'{self.user.username} - {self.position}'


class Attendance(models.Model):
    """الحضور والانصراف"""
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='attendance_records', verbose_name='الموظف')
    date = models.DateField(verbose_name='التاريخ')
    check_in = models.TimeField(verbose_name='وقت الحضور')
    check_out = models.TimeField(null=True, blank=True, verbose_name='وقت الانصراف')
    hours_worked = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, verbose_name='ساعات العمل')
    status = models.CharField(max_length=20, choices=[
        ('present', 'حاضر'),
        ('absent', 'غائب'),
        ('late', 'متأخر'),
        ('half_day', 'نصف يوم'),
    ], default='present', verbose_name='الحالة')
    notes = models.TextField(blank=True, verbose_name='ملاحظات')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ التسجيل')

    class Meta:
        verbose_name = 'سجل حضور'
        verbose_name_plural = 'سجلات الحضور'
        ordering = ['-date']
        unique_together = ['employee', 'date']

    def __str__(self):
        return f'{self.employee.user.username} - {self.date}'


class LeaveRequest(models.Model):
    """طلبات الإجازة"""
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='leave_requests', verbose_name='الموظف')
    leave_type = models.CharField(max_length=50, choices=[
        ('annual', 'سنوية'),
        ('sick', 'مرضية'),
        ('personal', 'شخصية'),
        ('unpaid', 'بدون راتب'),
    ], verbose_name='نوع الإجازة')
    start_date = models.DateField(verbose_name='تاريخ البدء')
    end_date = models.DateField(verbose_name='تاريخ الانتهاء')
    days_requested = models.PositiveIntegerField(verbose_name='عدد الأيام')
    reason = models.TextField(verbose_name='السبب')
    status = models.CharField(max_length=20, choices=[
        ('pending', 'معلق'),
        ('approved', 'موافق عليه'),
        ('rejected', 'مرفوض'),
        ('cancelled', 'ملغي'),
    ], default='pending', verbose_name='الحالة')
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_leaves', verbose_name='وافق عليه')
    approved_at = models.DateTimeField(null=True, blank=True, verbose_name='تاريخ الموافقة')
    rejection_reason = models.TextField(blank=True, verbose_name='سبب الرفض')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الطلب')

    class Meta:
        verbose_name = 'طلب إجازة'
        verbose_name_plural = 'طلبات الإجازة'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.employee.user.username} - {self.leave_type}'


class Payroll(models.Model):
    """كشوف الرواتب"""
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='payrolls', verbose_name='الموظف')
    period = models.CharField(max_length=50, verbose_name='الفترة')
    base_salary = models.DecimalField(max_digits=15, decimal_places=2, verbose_name='الراتب الأساسي')
    overtime_hours = models.DecimalField(max_digits=5, decimal_places=2, default=0, verbose_name='ساعات العمل الإضافي')
    overtime_pay = models.DecimalField(max_digits=15, decimal_places=2, default=0, verbose_name='بدل العمل الإضافي')
    bonuses = models.DecimalField(max_digits=15, decimal_places=2, default=0, verbose_name='المكافآت')
    deductions = models.DecimalField(max_digits=15, decimal_places=2, default=0, verbose_name='الخصومات')
    net_salary = models.DecimalField(max_digits=15, decimal_places=2, verbose_name='صافي الراتب')
    paid_date = models.DateField(null=True, blank=True, verbose_name='تاريخ الدفع')
    status = models.CharField(max_length=20, choices=[
        ('pending', 'معلق'),
        ('paid', 'مدفوع'),
        ('cancelled', 'ملغي'),
    ], default='pending', verbose_name='الحالة')
    notes = models.TextField(blank=True, verbose_name='ملاحظات')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'كشف راتب'
        verbose_name_plural = 'كشوف الرواتب'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.employee.user.username} - {self.period}'


# ==================== نظام API Integrations ====================

class APIIntegration(models.Model):
    """تكاملات API"""
    gym = models.ForeignKey(User, on_delete=models.CASCADE, related_name='api_integrations', verbose_name='النادي')
    name = models.CharField(max_length=100, verbose_name='اسم التكامل')
    provider = models.CharField(max_length=100, choices=[
        ('stripe', 'Stripe'),
        ('paypal', 'PayPal'),
        ('twilio', 'Twilio'),
        ('sendgrid', 'SendGrid'),
        ('google_fit', 'Google Fit'),
        ('apple_health', 'Apple Health'),
        ('fitbit', 'Fitbit'),
        ('custom', 'مخصص'),
    ], verbose_name='المزود')
    api_key = models.CharField(max_length=500, verbose_name='مفتاح API')
    api_secret = models.CharField(max_length=500, blank=True, verbose_name='سر API')
    webhook_url = models.URLField(blank=True, verbose_name='رابط Webhook')
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    last_sync = models.DateTimeField(null=True, blank=True, verbose_name='آخر مزامنة')
    configuration = models.JSONField(default=dict, blank=True, verbose_name='الإعدادات')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'تكامل API'
        verbose_name_plural = 'تكاملات API'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.name} - {self.provider}'


class APIRequestLog(models.Model):
    """سجل طلبات API"""
    integration = models.ForeignKey(APIIntegration, on_delete=models.CASCADE, related_name='request_logs', verbose_name='التكامل')
    endpoint = models.CharField(max_length=500, verbose_name='النقطة النهائية')
    method = models.CharField(max_length=10, choices=[
        ('GET', 'GET'),
        ('POST', 'POST'),
        ('PUT', 'PUT'),
        ('DELETE', 'DELETE'),
        ('PATCH', 'PATCH'),
    ], verbose_name='الطريقة')
    request_data = models.JSONField(default=dict, blank=True, verbose_name='بيانات الطلب')
    response_data = models.JSONField(default=dict, blank=True, verbose_name='بيانات الاستجابة')
    status_code = models.PositiveIntegerField(null=True, blank=True, verbose_name='رمز الحالة')
    success = models.BooleanField(default=False, verbose_name='نجح')
    error_message = models.TextField(blank=True, verbose_name='رسالة الخطأ')
    response_time = models.DecimalField(max_digits=10, decimal_places=3, null=True, blank=True, verbose_name='وقت الاستجابة (ثانية)')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الطلب')

    class Meta:
        verbose_name = 'سجل طلب API'
        verbose_name_plural = 'سجلات طلبات API'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.integration.name} - {self.method} {self.endpoint}'


class WebhookEvent(models.Model):
    """أحداث Webhook"""
    integration = models.ForeignKey(APIIntegration, on_delete=models.CASCADE, related_name='webhook_events', verbose_name='التكامل')
    event_type = models.CharField(max_length=100, verbose_name='نوع الحدث')
    payload = models.JSONField(default=dict, blank=True, verbose_name='البيانات')
    processed = models.BooleanField(default=False, verbose_name='تمت المعالجة')
    processed_at = models.DateTimeField(null=True, blank=True, verbose_name='تاريخ المعالجة')
    error_message = models.TextField(blank=True, verbose_name='رسالة الخطأ')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الاستلام')

    class Meta:
        verbose_name = 'حدث Webhook'
        verbose_name_plural = 'أحداث Webhook'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.integration.name} - {self.event_type}'
