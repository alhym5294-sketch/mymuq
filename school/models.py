from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class SchoolUser(models.Model):
    """نموذج المستخدمين في نظام المدرسة"""
    USER_TYPES = (
        ('admin', 'مدير'),
        ('teacher', 'معلم'),
        ('student', 'طالب'),
        ('parent', 'ولي أمر'),
    )

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='school_profile')
    user_type = models.CharField(max_length=20, choices=USER_TYPES, default='teacher')
    phone = models.CharField(max_length=15, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    date_of_birth = models.DateField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.user.username} - {self.get_user_type_display()}"

    class Meta:
        verbose_name = 'مستخدم مدرسي'
        verbose_name_plural = 'المستخدمون المدرسيون'


class TeacherProfile(models.Model):
    """ملف المعلم"""
    school_user = models.OneToOneField(SchoolUser, on_delete=models.CASCADE, related_name='teacher_profile')
    specialization = models.CharField(max_length=100, verbose_name='التخصص')
    qualification = models.CharField(max_length=100, verbose_name='المؤهل العلمي')
    experience_years = models.IntegerField(default=0, verbose_name='سنوات الخبرة')
    hire_date = models.DateField(default=timezone.now, verbose_name='تاريخ التعيين')
    salary = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='الراتب')
    subjects = models.ManyToManyField('Subject', blank=True, verbose_name='المواد التي يدرسها')

    def __str__(self):
        return f"{self.school_user.user.get_full_name()} - {self.specialization}"

    class Meta:
        verbose_name = 'ملف المعلم'
        verbose_name_plural = 'ملفات المعلمين'


class StudentProfile(models.Model):
    """ملف الطالب"""
    school_user = models.OneToOneField(SchoolUser, on_delete=models.CASCADE, related_name='student_profile')
    grade = models.CharField(max_length=50, verbose_name='الصف الدراسي')
    class_name = models.CharField(max_length=50, verbose_name='الفصل')
    enrollment_date = models.DateField(default=timezone.now, verbose_name='تاريخ التسجيل')
    parent_name = models.CharField(max_length=100, verbose_name='اسم ولي الأمر')
    parent_phone = models.CharField(max_length=15, verbose_name='رقم ولي الأمر')
    emergency_contact = models.CharField(max_length=15, blank=True, null=True, verbose_name='رقم الطوارئ')

    def __str__(self):
        return f"{self.school_user.user.get_full_name()} - {self.grade}"

    class Meta:
        verbose_name = 'ملف الطالب'
        verbose_name_plural = 'ملفات الطلاب'


class Subject(models.Model):
    """المادة الدراسية"""
    name = models.CharField(max_length=100, verbose_name='اسم المادة')
    code = models.CharField(max_length=20, unique=True, verbose_name='رمز المادة')
    description = models.TextField(blank=True, null=True, verbose_name='الوصف')
    hours_per_week = models.IntegerField(default=4, verbose_name='عدد الساعات أسبوعياً')
    is_active = models.BooleanField(default=True, verbose_name='نشط')

    def __str__(self):
        return f"{self.name} ({self.code})"

    class Meta:
        verbose_name = 'مادة دراسية'
        verbose_name_plural = 'المواد الدراسية'


class ClassRoom(models.Model):
    """الفصل الدراسي"""
    GRADES = (
        ('1', 'الصف الأول'),
        ('2', 'الصف الثاني'),
        ('3', 'الصف الثالث'),
        ('4', 'الصف الرابع'),
        ('5', 'الصف الخامس'),
        ('6', 'الصف السادس'),
    )

    grade = models.CharField(max_length=1, choices=GRADES, verbose_name='الصف')
    section = models.CharField(max_length=1, verbose_name='الشعبة')
    room_number = models.CharField(max_length=10, verbose_name='رقم الغرفة')
    capacity = models.IntegerField(default=30, verbose_name='السعة القصوى')
    homeroom_teacher = models.ForeignKey(TeacherProfile, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='معلم الفصل')
    is_active = models.BooleanField(default=True, verbose_name='نشط')

    def __str__(self):
        return f"{self.get_grade_display()} - {self.section}"

    class Meta:
        verbose_name = 'فصل دراسي'
        verbose_name_plural = 'الفصول الدراسية'
        unique_together = ['grade', 'section']
