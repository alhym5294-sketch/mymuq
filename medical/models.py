from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone

User = get_user_model()


# ==================== نظام المرضى والأطباء ====================

class MedicalProfile(models.Model):
    """الملف الطبي للمستخدم"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='medical_profile', verbose_name='المستخدم')
    medical_id = models.CharField(max_length=50, unique=True, verbose_name='الرقم الطبي')
    date_of_birth = models.DateField(verbose_name='تاريخ الميلاد')
    blood_type = models.CharField(max_length=5, choices=[
        ('A+', 'A+'),
        ('A-', 'A-'),
        ('B+', 'B+'),
        ('B-', 'B-'),
        ('AB+', 'AB+'),
        ('AB-', 'AB-'),
        ('O+', 'O+'),
        ('O-', 'O-'),
    ], blank=True, verbose_name='فصيلة الدم')
    gender = models.CharField(max_length=10, choices=[
        ('male', 'ذكر'),
        ('female', 'أنثى'),
    ], verbose_name='الجنس')
    phone = models.CharField(max_length=20, verbose_name='رقم الهاتف')
    address = models.TextField(blank=True, verbose_name='العنوان')
    emergency_contact = models.CharField(max_length=200, blank=True, verbose_name='جهة الاتصال الطارئة')
    emergency_phone = models.CharField(max_length=20, blank=True, verbose_name='رقم الطوارئ')
    allergies = models.TextField(blank=True, verbose_name='الحساسية')
    chronic_diseases = models.TextField(blank=True, verbose_name='الأمراض المزمنة')
    current_medications = models.TextField(blank=True, verbose_name='الأدوية الحالية')
    medical_history = models.TextField(blank=True, verbose_name='التاريخ الطبي')
    insurance_number = models.CharField(max_length=50, blank=True, verbose_name='رقم التأمين')
    insurance_provider = models.CharField(max_length=100, blank=True, verbose_name='مزود التأمين')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'ملف طبي'
        verbose_name_plural = 'الملفات الطبية'

    def __str__(self):
        return f'{self.user.username} - {self.medical_id}'


class Doctor(models.Model):
    """الأطباء"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='doctor_profile', verbose_name='المستخدم')
    license_number = models.CharField(max_length=50, unique=True, verbose_name='رقم الترخيص')
    specialty = models.CharField(max_length=100, verbose_name='التخصص')
    sub_specialty = models.CharField(max_length=100, blank=True, verbose_name='التخصص الفرعي')
    qualification = models.CharField(max_length=200, verbose_name='المؤهل العلمي')
    university = models.CharField(max_length=200, verbose_name='الجامعة')
    graduation_year = models.PositiveIntegerField(verbose_name='سنة التخرج')
    experience_years = models.PositiveIntegerField(default=0, verbose_name='سنوات الخبرة')
    consultation_fee = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='رسوم الاستشارة')
    clinic_address = models.TextField(verbose_name='عنوان العيادة')
    clinic_phone = models.CharField(max_length=20, verbose_name='هاتف العيادة')
    consultation_hours = models.CharField(max_length=100, verbose_name='ساعات الاستشارة')
    rating = models.DecimalField(max_digits=3, decimal_places=2, default=0.0, verbose_name='التقييم')
    total_reviews = models.PositiveIntegerField(default=0, verbose_name='إجمالي التقييمات')
    is_available = models.BooleanField(default=True, verbose_name='متاح')
    bio = models.TextField(blank=True, verbose_name='السيرة الذاتية')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'طبيب'
        verbose_name_plural = 'الأطباء'
        ordering = ['-rating']

    def __str__(self):
        return f'د. {self.user.username} - {self.specialty}'


class Union(models.Model):
    """النقابات الطبية"""
    name = models.CharField(max_length=200, verbose_name='اسم النقابة')
    manager = models.ForeignKey(User, on_delete=models.CASCADE, related_name='managed_unions', verbose_name='مدير النقابة')
    license_number = models.CharField(max_length=50, unique=True, verbose_name='رقم الترخيص')
    address = models.TextField(verbose_name='العنوان')
    phone = models.CharField(max_length=20, verbose_name='الهاتف')
    email = models.EmailField(verbose_name='البريد الإلكتروني')
    website = models.URLField(blank=True, verbose_name='الموقع الإلكتروني')
    description = models.TextField(blank=True, verbose_name='الوصف')
    total_doctors = models.PositiveIntegerField(default=0, verbose_name='إجمالي الأطباء')
    total_patients = models.PositiveIntegerField(default=0, verbose_name='إجمالي المرضى')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'نقابة'
        verbose_name_plural = 'النقابات'

    def __str__(self):
        return self.name


class DoctorUnion(models.Model):
    """ربط الأطباء بالنقابات"""
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE, related_name='unions', verbose_name='الطبيب')
    union = models.ForeignKey(Union, on_delete=models.CASCADE, related_name='doctors', verbose_name='النقابة')
    pin_code = models.CharField(max_length=10, unique=True, verbose_name='الرمز السري')
    join_date = models.DateField(auto_now_add=True, verbose_name='تاريخ الانضمام')
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'عضوية نقابة'
        verbose_name_plural = 'عضويات النقابات'
        unique_together = ['doctor', 'union']

    def __str__(self):
        return f'{self.doctor.user.username} - {self.union.name}'


# ==================== نظام المواعيد ====================

class Appointment(models.Model):
    """المواعيد الطبية"""
    patient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='medical_appointments', verbose_name='المريض')
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE, related_name='medical_appointments', verbose_name='الطبيب')
    appointment_date = models.DateTimeField(verbose_name='تاريخ الموعد')
    duration = models.PositiveIntegerField(default=30, verbose_name='المدة (دقيقة)')
    reason = models.TextField(verbose_name='سبب الزيارة')
    symptoms = models.TextField(blank=True, verbose_name='الأعراض')
    status = models.CharField(max_length=20, choices=[
        ('scheduled', 'مجدول'),
        ('confirmed', 'مؤكد'),
        ('in_progress', 'قيد المعالجة'),
        ('completed', 'مكتمل'),
        ('cancelled', 'ملغي'),
        ('no_show', 'لم يحضر'),
    ], default='scheduled', verbose_name='الحالة')
    notes = models.TextField(blank=True, verbose_name='ملاحظات')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الحجز')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'موعد'
        verbose_name_plural = 'المواعيد'
        ordering = ['-appointment_date']

    def __str__(self):
        return f'{self.patient.username} - {self.doctor.user.username} - {self.appointment_date}'


class AvailableSlot(models.Model):
    """الأوقات المتاحة للحجز"""
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE, related_name='available_slots', verbose_name='الطبيب')
    date = models.DateField(verbose_name='التاريخ')
    start_time = models.TimeField(verbose_name='وقت البدء')
    end_time = models.TimeField(verbose_name='وقت الانتهاء')
    is_available = models.BooleanField(default=True, verbose_name='متاح')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'وقت متاح'
        verbose_name_plural = 'الأوقات المتاحة'
        ordering = ['date', 'start_time']

    def __str__(self):
        return f'{self.doctor.user.username} - {self.date} {self.start_time}'


# ==================== نظام الوصفات الطبية ====================

class Prescription(models.Model):
    """الوصفات الطبية"""
    appointment = models.ForeignKey(Appointment, on_delete=models.CASCADE, related_name='prescriptions', verbose_name='الموعد')
    patient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='medical_prescriptions', verbose_name='المريض')
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE, related_name='medical_prescriptions', verbose_name='الطبيب')
    diagnosis = models.TextField(verbose_name='التشخيص')
    notes = models.TextField(blank=True, verbose_name='ملاحظات')
    is_follow_up = models.BooleanField(default=False, verbose_name='متابعة')
    follow_up_date = models.DateField(null=True, blank=True, verbose_name='تاريخ المتابعة')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'وصفة طبية'
        verbose_name_plural = 'الوصفات الطبية'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.patient.username} - {self.created_at}'


class Medication(models.Model):
    """الأدوية في الوصفة"""
    prescription = models.ForeignKey(Prescription, on_delete=models.CASCADE, related_name='medications', verbose_name='الوصفة')
    name = models.CharField(max_length=200, verbose_name='اسم الدواء')
    dosage = models.CharField(max_length=100, verbose_name='الجرعة')
    frequency = models.CharField(max_length=100, verbose_name='التكرار')
    duration = models.CharField(max_length=100, verbose_name='المدة')
    instructions = models.TextField(blank=True, verbose_name='التعليمات')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإضافة')

    class Meta:
        verbose_name = 'دواء'
        verbose_name_plural = 'الأدوية'

    def __str__(self):
        return self.name


# ==================== نظام الفحوصات الطبية ====================

class MedicalTest(models.Model):
    """الفحوصات الطبية"""
    patient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='medical_lab_tests', verbose_name='المريض')
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE, related_name='requested_lab_tests', verbose_name='الطبيب')
    test_type = models.CharField(max_length=100, choices=[
        ('blood', 'فحص دم'),
        ('urine', 'فحص بول'),
        ('xray', 'أشعة سينية'),
        ('mri', 'رنين مغناطيسي'),
        ('ct', 'تمسح محوري'),
        ('ultrasound', 'موجات صوتية'),
        ('ecg', 'تخطيط قلب'),
        ('other', 'أخرى'),
    ], verbose_name='نوع الفحص')
    test_name = models.CharField(max_length=200, verbose_name='اسم الفحص')
    reason = models.TextField(verbose_name='السبب')
    status = models.CharField(max_length=20, choices=[
        ('requested', 'مطلوب'),
        ('in_progress', 'قيد التنفيذ'),
        ('completed', 'مكتمل'),
        ('cancelled', 'ملغي'),
    ], default='requested', verbose_name='الحالة')
    test_date = models.DateField(null=True, blank=True, verbose_name='تاريخ الفحص')
    result = models.TextField(blank=True, verbose_name='النتيجة')
    notes = models.TextField(blank=True, verbose_name='ملاحظات')
    attachment = models.FileField(upload_to='medical_tests/%Y/%m/', blank=True, verbose_name='المرفق')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الطلب')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'فحص طبي'
        verbose_name_plural = 'الفحوصات الطبية'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.patient.username} - {self.test_name}'


class TestResult(models.Model):
    """نتائج الفحوصات"""
    medical_test = models.ForeignKey(MedicalTest, on_delete=models.CASCADE, related_name='results', verbose_name='الفحص')
    parameter = models.CharField(max_length=200, verbose_name='المعيار')
    value = models.CharField(max_length=200, verbose_name='القيمة')
    unit = models.CharField(max_length=50, blank=True, verbose_name='الوحدة')
    reference_range = models.CharField(max_length=200, blank=True, verbose_name='المدى المرجعي')
    is_abnormal = models.BooleanField(default=False, verbose_name='غير طبيعي')
    notes = models.TextField(blank=True, verbose_name='ملاحظات')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإضافة')

    class Meta:
        verbose_name = 'نتيجة فحص'
        verbose_name_plural = 'نتائج الفحوصات'

    def __str__(self):
        return f'{self.medical_test.test_name} - {self.parameter}'


# ==================== نظام EHR (السجلات الصحية الإلكترونية) ====================

class VitalSigns(models.Model):
    """العلامات الحيوية"""
    patient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='medical_vital_signs', verbose_name='المريض')
    recorded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='medical_recorded_vitals', verbose_name='سجل بواسطة')
    blood_pressure_systolic = models.PositiveIntegerField(null=True, blank=True, verbose_name='ضغط الدم الانقباضي')
    blood_pressure_diastolic = models.PositiveIntegerField(null=True, blank=True, verbose_name='ضغط الدم الانبساطي')
    heart_rate = models.PositiveIntegerField(null=True, blank=True, verbose_name='معدل ضربات القلب')
    respiratory_rate = models.PositiveIntegerField(null=True, blank=True, verbose_name='معدل التنفس')
    temperature = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, verbose_name='درجة الحرارة')
    oxygen_saturation = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, verbose_name='تشبع الأكسجين')
    weight = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, verbose_name='الوزن (كجم)')
    height = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, verbose_name='الطول (سم)')
    bmi = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, verbose_name='مؤشر كتلة الجسم')
    blood_glucose = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, verbose_name='سكر الدم')
    notes = models.TextField(blank=True, verbose_name='ملاحظات')
    recorded_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ التسجيل')

    class Meta:
        verbose_name = 'علامة حيوية'
        verbose_name_plural = 'العلامات الحيوية'
        ordering = ['-recorded_at']

    def __str__(self):
        return f'{self.patient.username} - {self.recorded_at}'


class MedicalRecord(models.Model):
    """السجل الطبي الشامل"""
    patient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='ehr_medical_records', verbose_name='المريض')
    doctor = models.ForeignKey(Doctor, on_delete=models.SET_NULL, null=True, related_name='medical_records', verbose_name='الطبيب')
    record_type = models.CharField(max_length=50, choices=[
        ('consultation', 'استشارة'),
        ('examination', 'فحص'),
        ('procedure', 'إجراء'),
        ('surgery', 'جراحة'),
        ('admission', 'دخول'),
        ('discharge', 'خروج'),
        ('follow_up', 'متابعة'),
    ], verbose_name='نوع السجل')
    chief_complaint = models.TextField(verbose_name='الشكوى الرئيسية')
    history_of_present_illness = models.TextField(blank=True, verbose_name='تاريخ المرض الحالي')
    physical_examination = models.TextField(blank=True, verbose_name='الفحص البدني')
    diagnosis = models.TextField(verbose_name='التشخيص')
    treatment_plan = models.TextField(verbose_name='خطة العلاج')
    prognosis = models.CharField(max_length=50, choices=[
        ('excellent', 'ممتاز'),
        ('good', 'جيد'),
        ('fair', 'متوسط'),
        ('poor', 'سيء'),
        ('guarded', 'حذر'),
        ('critical', 'حرج'),
    ], blank=True, verbose_name='التشخيص')
    follow_up_instructions = models.TextField(blank=True, verbose_name='تعليمات المتابعة')
    attachments = models.FileField(upload_to='medical_records/%Y/%m/', blank=True, verbose_name='المرفقات')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'سجل طبي'
        verbose_name_plural = 'السجلات الطبية'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.patient.username} - {self.record_type}'


class Immunization(models.Model):
    """التطعيمات واللقاحات"""
    patient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='medical_immunizations', verbose_name='المريض')
    vaccine_name = models.CharField(max_length=200, verbose_name='اسم اللقاح')
    vaccine_type = models.CharField(max_length=100, verbose_name='نوع اللقاح')
    administration_date = models.DateField(verbose_name='تاريخ الإعطاء')
    administered_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='medical_administered_vaccines', verbose_name='أعطى بواسطة')
    dose = models.CharField(max_length=50, verbose_name='الجرعة')
    route = models.CharField(max_length=50, choices=[
        ('intramuscular', 'عضلي'),
        ('subcutaneous', 'تحت الجلد'),
        ('oral', 'فموي'),
        ('nasal', 'أنفي'),
    ], verbose_name='طريقة الإعطاء')
    site = models.CharField(max_length=100, blank=True, verbose_name='موقع الحقن')
    lot_number = models.CharField(max_length=100, blank=True, verbose_name='رقم اللوط')
    expiration_date = models.DateField(blank=True, null=True, verbose_name='تاريخ انتهاء الصلاحية')
    adverse_reactions = models.TextField(blank=True, verbose_name='الآثار الجانبية')
    next_dose_date = models.DateField(blank=True, null=True, verbose_name='تاريخ الجرعة التالية')
    notes = models.TextField(blank=True, verbose_name='ملاحظات')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ التسجيل')

    class Meta:
        verbose_name = 'تطعيم'
        verbose_name_plural = 'التطعيمات'
        ordering = ['-administration_date']

    def __str__(self):
        return f'{self.patient.username} - {self.vaccine_name}'


class AllergyRecord(models.Model):
    """سجل الحساسية"""
    patient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='medical_allergy_records', verbose_name='المريض')
    allergen = models.CharField(max_length=200, verbose_name='المسبب للحساسية')
    allergy_type = models.CharField(max_length=50, choices=[
        ('drug', 'دوائي'),
        ('food', 'غذائي'),
        ('environmental', 'بيئي'),
        ('other', 'أخرى'),
    ], verbose_name='نوع الحساسية')
    severity = models.CharField(max_length=20, choices=[
        ('mild', 'خفيفة'),
        ('moderate', 'متوسطة'),
        ('severe', 'شديدة'),
        ('life_threatening', 'مهددة للحياة'),
    ], verbose_name='الشدة')
    reaction = models.TextField(verbose_name='التفاعل')
    onset_date = models.DateField(blank=True, null=True, verbose_name='تاريخ البدء')
    diagnosed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='medical_diagnosed_allergies', verbose_name='شخص بواسطة')
    treatment = models.TextField(blank=True, verbose_name='العلاج')
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    notes = models.TextField(blank=True, verbose_name='ملاحظات')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ التسجيل')

    class Meta:
        verbose_name = 'حساسية'
        verbose_name_plural = 'الحساسيات'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.patient.username} - {self.allergen}'


# ==================== نظام التقارير الطبية ====================

class MedicalReport(models.Model):
    """التقارير الطبية"""
    report_type = models.CharField(max_length=50, choices=[
        ('patient_summary', 'ملخص المريض'),
        ('doctor_performance', 'أداء الطبيب'),
        ('appointment_stats', 'إحصائيات المواعيد'),
        ('prescription_stats', 'إحصائيات الوصفات'),
        ('test_stats', 'إحصائيات الفحوصات'),
        ('revenue', 'الإيرادات'),
        ('custom', 'مخصص'),
    ], verbose_name='نوع التقرير')
    title = models.CharField(max_length=200, verbose_name='عنوان التقرير')
    description = models.TextField(blank=True, verbose_name='الوصف')
    generated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='medical_generated_reports', verbose_name='أنشأ بواسطة')
    start_date = models.DateField(verbose_name='تاريخ البدء')
    end_date = models.DateField(verbose_name='تاريخ الانتهاء')
    parameters = models.JSONField(default=dict, blank=True, verbose_name='المعايير')
    data = models.JSONField(default=dict, blank=True, verbose_name='البيانات')
    file_path = models.CharField(max_length=500, blank=True, verbose_name='مسار الملف')
    status = models.CharField(max_length=20, choices=[
        ('generating', 'قيد الإنشاء'),
        ('completed', 'مكتمل'),
        ('failed', 'فشل'),
    ], default='generating', verbose_name='الحالة')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'تقرير طبي'
        verbose_name_plural = 'التقارير الطبية'
        ordering = ['-created_at']

    def __str__(self):
        return self.title


class DailyStats(models.Model):
    """الإحصائيات اليومية"""
    date = models.DateField(unique=True, verbose_name='التاريخ')
    total_patients = models.PositiveIntegerField(default=0, verbose_name='إجمالي المرضى')
    total_doctors = models.PositiveIntegerField(default=0, verbose_name='إجمالي الأطباء')
    total_appointments = models.PositiveIntegerField(default=0, verbose_name='إجمالي المواعيد')
    completed_appointments = models.PositiveIntegerField(default=0, verbose_name='المواعيد المكتملة')
    cancelled_appointments = models.PositiveIntegerField(default=0, verbose_name='المواعيد الملغاة')
    total_prescriptions = models.PositiveIntegerField(default=0, verbose_name='إجمالي الوصفات')
    total_tests = models.PositiveIntegerField(default=0, verbose_name='إجمالي الفحوصات')
    completed_tests = models.PositiveIntegerField(default=0, verbose_name='الفحوصات المكتملة')
    total_revenue = models.DecimalField(max_digits=15, decimal_places=2, default=0, verbose_name='إجمالي الإيرادات')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'إحصائيات يومية'
        verbose_name_plural = 'الإحصائيات اليومية'
        ordering = ['-date']

    def __str__(self):
        return f'إحصائيات {self.date}'


class DoctorPerformance(models.Model):
    """أداء الأطباء"""
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE, related_name='performance_records', verbose_name='الطبيب')
    period = models.CharField(max_length=50, choices=[
        ('daily', 'يومي'),
        ('weekly', 'أسبوعي'),
        ('monthly', 'شهري'),
    ], verbose_name='الفترة')
    start_date = models.DateField(verbose_name='تاريخ البدء')
    end_date = models.DateField(verbose_name='تاريخ الانتهاء')
    total_appointments = models.PositiveIntegerField(default=0, verbose_name='إجمالي المواعيد')
    completed_appointments = models.PositiveIntegerField(default=0, verbose_name='المواعيد المكتملة')
    cancelled_appointments = models.PositiveIntegerField(default=0, verbose_name='المواعيد الملغاة')
    no_show_appointments = models.PositiveIntegerField(default=0, verbose_name='لم يحضر')
    total_prescriptions = models.PositiveIntegerField(default=0, verbose_name='إجمالي الوصفات')
    total_tests = models.PositiveIntegerField(default=0, verbose_name='إجمالي الفحوصات')
    total_revenue = models.DecimalField(max_digits=15, decimal_places=2, default=0, verbose_name='إجمالي الإيرادات')
    average_rating = models.DecimalField(max_digits=3, decimal_places=2, default=0.0, verbose_name='متوسط التقييم')
    patient_satisfaction = models.DecimalField(max_digits=5, decimal_places=2, default=0.0, verbose_name='رضا المرضى %')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'أداء طبيب'
        verbose_name_plural = 'أداء الأطباء'
        ordering = ['-start_date']

    def __str__(self):
        return f'{self.doctor.user.username} - {self.period}'


# ==================== نظام المختبرات الطبية ====================

class LabTestRequest(models.Model):
    """طلبات الفحوصات المخبرية"""
    patient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='lab_test_requests', verbose_name='المريض')
    doctor = models.ForeignKey(Doctor, on_delete=models.SET_NULL, null=True, related_name='lab_test_requests', verbose_name='الطبيب')
    test_type = models.CharField(max_length=100, verbose_name='نوع الفحص')
    specimen_type = models.CharField(max_length=50, choices=[
        ('blood', 'دم'),
        ('urine', 'بول'),
        ('stool', 'براز'),
        ('tissue', 'أنسجة'),
        ('swab', 'مسحة'),
        ('other', 'أخرى'),
    ], verbose_name='نوع العينة')
    priority = models.CharField(max_length=20, choices=[
        ('routine', 'روتيني'),
        ('urgent', 'عاجل'),
        ('stat', 'فوري'),
    ], default='routine', verbose_name='الأولوية')
    clinical_info = models.TextField(verbose_name='المعلومات السريرية')
    collection_date = models.DateTimeField(null=True, blank=True, verbose_name='تاريخ الجمع')
    collected_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='collected_lab_tests', verbose_name='جمع بواسطة')
    status = models.CharField(max_length=20, choices=[
        ('requested', 'مطلوب'),
        ('collected', 'تم الجمع'),
        ('in_progress', 'قيد المعالجة'),
        ('completed', 'مكتمل'),
        ('cancelled', 'ملغي'),
    ], default='requested', verbose_name='الحالة')
    notes = models.TextField(blank=True, verbose_name='ملاحظات')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الطلب')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'طلب فحص مخبري'
        verbose_name_plural = 'طلبات الفحوصات المخبرية'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.patient.username} - {self.test_type}'


class LabResult(models.Model):
    """نتائج المختبر"""
    lab_request = models.ForeignKey(LabTestRequest, on_delete=models.CASCADE, related_name='results', verbose_name='طلب الفحص')
    parameter = models.CharField(max_length=200, verbose_name='المعيار')
    value = models.CharField(max_length=200, verbose_name='القيمة')
    unit = models.CharField(max_length=50, blank=True, verbose_name='الوحدة')
    reference_range = models.CharField(max_length=200, blank=True, verbose_name='المدى المرجعي')
    is_abnormal = models.BooleanField(default=False, verbose_name='غير طبيعي')
    flag = models.CharField(max_length=20, choices=[
        ('normal', 'طبيعي'),
        ('low', 'منخفض'),
        ('high', 'مرتفع'),
        ('critical', 'حرج'),
    ], default='normal', verbose_name='العلامة')
    comments = models.TextField(blank=True, verbose_name='تعليقات')
    verified_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='verified_lab_results', verbose_name='تحقق بواسطة')
    verified_at = models.DateTimeField(null=True, blank=True, verbose_name='تاريخ التحقق')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإضافة')

    class Meta:
        verbose_name = 'نتيجة مخبرية'
        verbose_name_plural = 'النتائج المخبرية'

    def __str__(self):
        return f'{self.lab_request.test_type} - {self.parameter}'


# ==================== نظام الصيدلية ====================

class MedicationInventory(models.Model):
    """مخزون الأدوية"""
    medication_name = models.CharField(max_length=200, verbose_name='اسم الدواء')
    generic_name = models.CharField(max_length=200, blank=True, verbose_name='الاسم العلمي')
    barcode = models.CharField(max_length=100, unique=True, verbose_name='الباركود')
    manufacturer = models.CharField(max_length=200, verbose_name='الشركة المصنعة')
    category = models.CharField(max_length=100, choices=[
        ('antibiotic', 'مضاد حيوي'),
        ('analgesic', 'مسكن'),
        ('antipyretic', 'خافض حرارة'),
        ('anti_inflammatory', 'مضاد التهاب'),
        ('cardiovascular', 'قلب وعائي'),
        ('respiratory', 'تنفسي'),
        ('gastrointestinal', 'جهاز هضمي'),
        ('diabetes', 'سكري'),
        ('vitamin', 'فيتامين'),
        ('supplement', 'مكمل'),
        ('other', 'أخرى'),
    ], verbose_name='الفئة')
    dosage_form = models.CharField(max_length=50, choices=[
        ('tablet', 'أقراص'),
        ('capsule', 'كبسولات'),
        ('syrup', 'شراب'),
        ('injection', 'حقن'),
        ('cream', 'كريم'),
        ('ointment', 'مرهم'),
        ('drops', 'قطرات'),
        ('inhaler', 'بخاخ'),
        ('other', 'أخرى'),
    ], verbose_name='شكل الجرعة')
    strength = models.CharField(max_length=50, verbose_name='القوة')
    unit_price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='سعر الوحدة')
    stock_quantity = models.PositiveIntegerField(default=0, verbose_name='الكمية في المخزون')
    minimum_stock = models.PositiveIntegerField(default=10, verbose_name='الحد الأدنى للمخزون')
    maximum_stock = models.PositiveIntegerField(default=1000, verbose_name='الحد الأقصى للمخزون')
    expiry_date = models.DateField(blank=True, null=True, verbose_name='تاريخ انتهاء الصلاحية')
    batch_number = models.CharField(max_length=100, verbose_name='رقم الدفعة')
    storage_conditions = models.TextField(blank=True, verbose_name='شروط التخزين')
    is_prescription_required = models.BooleanField(default=True, verbose_name='يتطلب وصفة')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإضافة')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'دواء'
        verbose_name_plural = 'الأدوية'
        ordering = ['medication_name']

    def __str__(self):
        return f'{self.medication_name} {self.strength}'


class PharmacyDispense(models.Model):
    """صرف الأدوية"""
    prescription = models.ForeignKey(Prescription, on_delete=models.CASCADE, related_name='dispenses', verbose_name='الوصفة')
    pharmacist = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='dispensed_medications', verbose_name='الصيدلي')
    dispensed_date = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الصرف')
    notes = models.TextField(blank=True, verbose_name='ملاحظات')
    status = models.CharField(max_length=20, choices=[
        ('pending', 'معلق'),
        ('dispensed', 'تم الصرف'),
        ('partial', 'جزئي'),
        ('cancelled', 'ملغي'),
    ], default='pending', verbose_name='الحالة')

    class Meta:
        verbose_name = 'صرف دواء'
        verbose_name_plural = 'صرف الأدوية'
        ordering = ['-dispensed_date']

    def __str__(self):
        return f'{self.prescription.id} - {self.dispensed_date}'


class DispensedItem(models.Model):
    """بنود الصرف"""
    dispense = models.ForeignKey(PharmacyDispense, on_delete=models.CASCADE, related_name='items', verbose_name='الصرف')
    medication = models.ForeignKey(MedicationInventory, on_delete=models.CASCADE, verbose_name='الدواء')
    quantity = models.PositiveIntegerField(verbose_name='الكمية')
    unit_price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='سعر الوحدة')
    total_price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='الإجمالي')
    instructions = models.TextField(blank=True, verbose_name='التعليمات')

    class Meta:
        verbose_name = 'بند صرف'
        verbose_name_plural = 'بنود الصرف'

    def __str__(self):
        return f'{self.medication.medication_name} - {self.quantity}'


# ==================== نظام ICU/ER ====================

class ICUAdmission(models.Model):
    """دخول العناية المركزة"""
    patient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='icu_admissions', verbose_name='المريض')
    admitting_doctor = models.ForeignKey(Doctor, on_delete=models.SET_NULL, null=True, related_name='icu_admissions', verbose_name='الطبيب المعالج')
    admission_date = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الدخول')
    discharge_date = models.DateTimeField(null=True, blank=True, verbose_name='تاريخ الخروج')
    admission_reason = models.TextField(verbose_name='سبب الدخول')
    diagnosis = models.TextField(verbose_name='التشخيص')
    bed_number = models.CharField(max_length=20, verbose_name='رقم السرير')
    severity_score = models.PositiveIntegerField(verbose_name='درجة الخطورة')
    is_ventilated = models.BooleanField(default=False, verbose_name='متنفس')
    ventilation_type = models.CharField(max_length=50, blank=True, choices=[
        ('invasive', 'غزوي'),
        ('non_invasive', 'غير غزوي'),
        ('oxygen', 'أكسجين'),
    ], verbose_name='نوع التنفس')
    is_isolated = models.BooleanField(default=False, verbose_name='معزول')
    isolation_reason = models.TextField(blank=True, verbose_name='سبب العزل')
    status = models.CharField(max_length=20, choices=[
        ('admitted', 'مقيم'),
        ('transferred', 'منقول'),
        ('discharged', 'مخرج'),
        ('deceased', 'متوفى'),
    ], default='admitted', verbose_name='الحالة')
    notes = models.TextField(blank=True, verbose_name='ملاحظات')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'دخول ICU'
        verbose_name_plural = 'دخول ICU'
        ordering = ['-admission_date']

    def __str__(self):
        return f'{self.patient.username} - {self.bed_number}'


class ERVisit(models.Model):
    """زيارة الطوارئ"""
    patient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='er_visits', verbose_name='المريض')
    attending_doctor = models.ForeignKey(Doctor, on_delete=models.SET_NULL, null=True, related_name='er_visits', verbose_name='الطبيب المعالج')
    visit_date = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الزيارة')
    discharge_date = models.DateTimeField(null=True, blank=True, verbose_name='تاريخ الخروج')
    chief_complaint = models.TextField(verbose_name='الشكوى الرئيسية')
    triage_level = models.CharField(max_length=20, choices=[
        ('immediate', 'فوري'),
        ('urgent', 'عاجل'),
        ('delayed', 'مؤجل'),
        ('expectant', 'متوقع'),
    ], verbose_name='مستوى التسلسل')
    vital_signs = models.JSONField(default=dict, blank=True, verbose_name='العلامات الحيوية')
    diagnosis = models.TextField(blank=True, verbose_name='التشخيص')
    treatment = models.TextField(blank=True, verbose_name='العلاج')
    disposition = models.CharField(max_length=50, choices=[
        ('discharged', 'مخرج'),
        ('admitted', 'مقبول'),
        ('transferred', 'منقول'),
        ('ama', 'خروج طوعي'),
        ('deceased', 'متوفى'),
    ], blank=True, verbose_name='التدبير')
    follow_up = models.TextField(blank=True, verbose_name='المتابعة')
    notes = models.TextField(blank=True, verbose_name='ملاحظات')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'زيارة طوارئ'
        verbose_name_plural = 'زيارات الطوارئ'
        ordering = ['-visit_date']

    def __str__(self):
        return f'{self.patient.username} - {self.visit_date}'


# ==================== نظام المراسلة الطبية ====================

class MedicalMessage(models.Model):
    """الرسائل الطبية"""
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_medical_messages', verbose_name='المرسل')
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_medical_messages', verbose_name='المستقبل')
    subject = models.CharField(max_length=200, verbose_name='الموضوع')
    message = models.TextField(verbose_name='الرسالة')
    message_type = models.CharField(max_length=50, choices=[
        ('consultation', 'استشارة'),
        ('referral', 'إحالة'),
        ('result', 'نتيجة'),
        ('prescription', 'وصفة'),
        ('appointment', 'موعد'),
        ('general', 'عام'),
    ], verbose_name='نوع الرسالة')
    priority = models.CharField(max_length=20, choices=[
        ('low', 'منخفض'),
        ('normal', 'عادي'),
        ('high', 'عالي'),
        ('urgent', 'عاجل'),
    ], default='normal', verbose_name='الأولوية')
    is_read = models.BooleanField(default=False, verbose_name='مقروء')
    read_at = models.DateTimeField(null=True, blank=True, verbose_name='تاريخ القراءة')
    attachment = models.FileField(upload_to='medical_messages/%Y/%m/', blank=True, verbose_name='المرفق')
    reply_to = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, related_name='replies', verbose_name='رد على')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإرسال')

    class Meta:
        verbose_name = 'رسالة طبية'
        verbose_name_plural = 'الرسائل الطبية'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.sender.username} → {self.recipient.username}'


class MedicalNotification(models.Model):
    """الإشعارات الطبية"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='medical_notifications', verbose_name='المستخدم')
    notification_type = models.CharField(max_length=50, choices=[
        ('appointment_reminder', 'تذكير موعد'),
        ('prescription_refill', 'تعبئة وصفة'),
        ('test_result', 'نتيجة فحص'),
        ('message', 'رسالة'),
        ('system', 'نظام'),
    ], verbose_name='نوع الإشعار')
    title = models.CharField(max_length=200, verbose_name='العنوان')
    message = models.TextField(verbose_name='الرسالة')
    link = models.URLField(blank=True, verbose_name='الرابط')
    is_read = models.BooleanField(default=False, verbose_name='مقروء')
    read_at = models.DateTimeField(null=True, blank=True, verbose_name='تاريخ القراءة')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'إشعار طبي'
        verbose_name_plural = 'الإشعارات الطبية'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.user.username} - {self.title}'
