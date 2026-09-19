#!/usr/bin/env python
"""
Script to add missing fields back to models.py
This prevents Django from creating destructive migrations
"""

SERVICEPROVIDER_FIELDS = """
    # ==================== RESTORED FIELDS ====================
    # These fields exist in production DB but were removed from models.py
    # Restoring them prevents destructive migrations
    
    # Contact & Social
    phone_secondary = models.CharField(max_length=20, blank=True, verbose_name='هاتف ثانوي')
    instagram_url = models.URLField(blank=True, verbose_name='إنستغرام')
    facebook_url = models.URLField(blank=True, verbose_name='فيسبوك')  
    portfolio_url = models.URLField(blank=True, verbose_name='رابط الأعمال')
    website_url = models.URLField(blank=True, verbose_name='الموقع الإلكتروني')
    tiktok_url = models.URLField(blank=True, verbose_name='تيك توك')
    google_maps_url = models.URLField(blank=True, verbose_name='خرائط جوجل')
    
    # Business Hours
    monday_hours = models.CharField(max_length=50, blank=True, verbose_name='دوام الاثنين')
    tuesday_hours = models.CharField(max_length=50, blank=True, verbose_name='دوام الثلاثاء')
    wednesday_hours = models.CharField(max_length=50, blank=True, verbose_name='دوام الأربعاء')
    thursday_hours = models.CharField(max_length=50, blank=True, verbose_name='دوام الخميس')
    friday_hours = models.CharField(max_length=50, blank=True, verbose_name='دوام الجمعة')
    saturday_hours = models.CharField(max_length=50, blank=True, verbose_name='دوام السبت')
    sunday_hours = models.CharField(max_length=50, blank=True, verbose_name='دوام الأحد')
    open_24_hours = models.BooleanField(default=False, verbose_name='مفتوح 24 ساعة')
    
    # Business Information
    company_description = models.TextField(blank=True, verbose_name='وصف الشركة')
    trade_name = models.CharField(max_length=200, blank=True, verbose_name='الاسم التجاري')
    commercial_registration = models.CharField(max_length=100, blank=True, verbose_name='السجل التجاري')
    establishment_date = models.DateField(null=True, blank=True, verbose_name='تاريخ التأسيس')
    owner_name = models.CharField(max_length=200, blank=True, verbose_name='اسم المالك')
    ownership_type = models.CharField(max_length=50, blank=True, verbose_name='نوع الملكية')
    team_skills = models.TextField(blank=True, verbose_name='مهارات الفريق')
    services_offered = models.TextField(blank=True, verbose_name='الخدمات المقدمة')
    additional_services = models.TextField(blank=True, verbose_name='خدمات إضافية')
    completed_projects_count = models.IntegerField(default=0, verbose_name='عدد المشاريع المكتملة')
    clients_count = models.IntegerField(default=0, verbose_name='عدد العملاء')
    business_status = models.CharField(max_length=50, blank=True, verbose_name='حالة العمل')
    
    # Pricing
    pricing_method = models.CharField(max_length=50, blank=True, verbose_name='طريقة التسعير')
    currency = models.CharField(max_length=10, default='IQD', verbose_name='العملة')
    negotiable = models.BooleanField(default=False, verbose_name='قابل للتفاوض')
    
    # Service Options
    emergency_service = models.BooleanField(default=False, verbose_name='خدمة طوارئ')
    home_service = models.BooleanField(default=False, verbose_name='خدمة منزلية')
    free_consultation = models.BooleanField(default=False, verbose_name='استشارة مجانية')
    preferred_contact = models.CharField(max_length=50, blank=True, verbose_name='طريقة التواصل المفضلة')
    
    # Location
    city = models.CharField(max_length=100, blank=True, verbose_name='المدينة')
    district = models.CharField(max_length=100, blank=True, verbose_name='المنطقة')
    areas_served = models.TextField(blank=True, verbose_name='المناطق المخدومة')
    
    # Media
    catalog_pdf = models.FileField(upload_to='service_providers/catalogs/', blank=True, null=True, verbose_name='كتالوج PDF')
    
    # ==================== END RESTORED FIELDS ====================
"""

JOB_FIELDS = """
    # ==================== RESTORED FIELDS ====================
    # These fields exist in production DB but were removed from models.py
    
    # Application
    application_deadline = models.DateField(null=True, blank=True, verbose_name='آخر موعد للتقديم')
    application_method = models.CharField(max_length=100, blank=True, verbose_name='طريقة التقديم')
    accept_recent_graduates = models.BooleanField(default=False, verbose_name='يقبل خريجين جدد')
    available_for_students = models.BooleanField(default=False, verbose_name='متاح للطلاب')
    applicant_notes = models.TextField(blank=True, verbose_name='ملاحظات للمتقدمين')
    
    # Requirements
    additional_requirements = models.TextField(blank=True, verbose_name='متطلبات إضافية')
    education_specialization = models.CharField(max_length=200, blank=True, verbose_name='التخصص المطلوب')
    required_certificates = models.TextField(blank=True, verbose_name='الشهادات المطلوبة')
    required_software = models.TextField(blank=True, verbose_name='البرامج المطلوبة')
    driving_license_required = models.BooleanField(default=False, verbose_name='رخصة قيادة مطلوبة')
    driving_license_type = models.CharField(max_length=50, blank=True, verbose_name='نوع رخصة القيادة')
    
    # Benefits
    bonuses = models.TextField(blank=True, verbose_name='المكافآت')
    commission = models.CharField(max_length=100, blank=True, verbose_name='العمولة')
    additional_benefits = models.TextField(blank=True, verbose_name='مزايا إضافية')
    meals_provided = models.BooleanField(default=False, verbose_name='وجبات مقدمة')
    transport_provided = models.BooleanField(default=False, verbose_name='مواصلات مقدمة')
    housing_provided = models.BooleanField(default=False, verbose_name='سكن مقدم')
    paid_vacations = models.BooleanField(default=False, verbose_name='إجازات مدفوعة')
    training_development = models.BooleanField(default=False, verbose_name='تدريب وتطوير')
    promotion_opportunity = models.BooleanField(default=False, verbose_name='فرص ترقي')
    
    # Work Details
    department = models.CharField(max_length=100, blank=True, verbose_name='القسم')
    field = models.CharField(max_length=100, blank=True, verbose_name='المجال')
    day_off = models.CharField(max_length=100, blank=True, verbose_name='يوم العطلة')
    work_days = models.CharField(max_length=100, blank=True, verbose_name='أيام العمل')
    interview_location = models.CharField(max_length=200, blank=True, verbose_name='مكان المقابلة')
    interview_method = models.CharField(max_length=100, blank=True, verbose_name='طريقة المقابلة')
    language_level = models.CharField(max_length=100, blank=True, verbose_name='مستوى اللغة')
    
    # Location
    district = models.CharField(max_length=100, blank=True, verbose_name='المنطقة')
    neighborhood = models.CharField(max_length=100, blank=True, verbose_name='الحي')
    
    # Contact
    contact_whatsapp = models.CharField(max_length=20, blank=True, verbose_name='واتساب')
    
    # Other
    company_type = models.CharField(max_length=100, blank=True, verbose_name='نوع الشركة')
    enable_gps = models.BooleanField(default=False, verbose_name='تفعيل GPS')
    
    # ==================== END RESTORED FIELDS ====================
"""

print("""
====================================================================
        RESTORE MISSING FIELDS TO MODELS.PY
====================================================================

This script will help you add missing fields back to models.py to
prevent destructive migrations.

INSTRUCTIONS:
1. Open properties/models.py
2. Find the ServiceProvider class (around line 6441)
3. Add the fields shown below BEFORE the 'class Meta:' line
4. Find the Job class (around line 13669)
5. Add the fields shown below BEFORE the 'class Meta:' line
6. Save the file
7. Run: python manage.py makemigrations
8. You should get a migration with NO RemoveField operations

====================================================================
""")

print("\n\n========== SERVICEPROVIDER FIELDS TO ADD ==========")
print(SERVICEPROVIDER_FIELDS)

print("\n\n========== JOB FIELDS TO ADD ==========")
print(JOB_FIELDS)

print("""
====================================================================
AFTER ADDING FIELDS:
1. python manage.py makemigrations
2. Check the new migration - should have NO RemoveField
3. git add properties/models.py properties/migrations/0248_*.py
4. git commit -m "Restore missing fields to prevent data loss"
5. git push
====================================================================
""")
