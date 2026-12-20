from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.core.validators import RegexValidator
from django.db import models

from schoolx.common.models import TimeStampedModel

# صلاحيات نظامنا نسبية؛ هذه استثناءات إدارية عامة تُقرأ من الواجهة عبر /api/auth/me/
SYSTEM_PERMISSIONS = ('sx_schools.manage', 'users.manage', 'roles.manage')


class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create_user(self, email, password, **extra):
        if not email:
            raise ValueError('البريد الإلكتروني مطلوب')
        user = self.model(email=self.normalize_email(str(email)), **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra):
        extra.setdefault('is_staff', False)
        extra.setdefault('is_superuser', False)
        return self._create_user(email, password, **extra)

    def create_superuser(self, email, password=None, **extra):
        extra['is_staff'] = True
        extra['is_superuser'] = True
        return self._create_user(email, password, **extra)


class User(AbstractBaseUser, PermissionsMixin):
    """مستخدم النظام — الدخول بالبريد الإلكتروني فقط، والصلاحيات عبر Membership."""

    email = models.EmailField('البريد الإلكتروني', unique=True)
    full_name = models.CharField('الاسم الكامل', max_length=150)
    phone = models.CharField('رقم الهاتف', max_length=20, blank=True,
                             validators=[RegexValidator(regex=r'^\+?[0-9 ()-]{7,20}$',
                                                       message='رقم هاتف غير صالح.')])
    is_active = models.BooleanField('نشط', default=True)
    is_staff = models.BooleanField('طاقم إداري', default=False)
    date_joined = models.DateTimeField('تاريخ الانضمام', auto_now_add=True)

    # Override PermissionsMixin fields to avoid clashes with auth.User
    groups = models.ManyToManyField(
        'auth.Group',
        verbose_name='groups',
        blank=True,
        help_text='The groups this user belongs to.',
        related_name="sx_user_set",
        related_query_name="sx_user",
    )
    user_permissions = models.ManyToManyField(
        'auth.Permission',
        verbose_name='user permissions',
        blank=True,
        help_text='Specific permissions for this user.',
        related_name="sx_user_set",
        related_query_name="sx_user",
    )

    USERNAME_FIELD = 'email'
    EMAIL_FIELD = 'email'
    REQUIRED_FIELDS = ['full_name']

    objects = UserManager()

    class Meta:
        verbose_name = 'مستخدم'
        verbose_name_plural = 'المستخدمون'
        db_table = 'sx_accounts_user'
        ordering = ['full_name']
        # Fix reverse accessor clash with auth.User
        default_permissions = ()

    def __str__(self):
        return self.full_name or self.email

    def memberships_for(self, school):
        return self.memberships.filter(school=school, is_active=True).select_related('role')

    def permissions_in(self, school):
        """الصلاحيات الفعلية على الخادم — لا تُقرأ من localStorage إطلاقاً."""
        if self.is_superuser:
            return {'*'}
        codes = set()
        for membership in self.memberships_for(school):
            codes.update(membership.role.permission_codes())
        return codes

    def can(self, school, permission):
        if self.is_superuser:
            return True
        return permission in self.permissions_in(school)


class Role(TimeStampedModel):
    """دور قابل للتهيئة: قائمة رموز صلاحيات نسبية مثل students.view."""

    code = models.CharField('رمز الدور', max_length=48, unique=True)
    name = models.CharField('اسم الدور', max_length=120)
    description = models.CharField('الوصف', max_length=255, blank=True)
    permissions = models.JSONField('الصلاحيات', default=list, blank=True)
    is_active = models.BooleanField('نشط', default=True)

    class Meta:
        verbose_name = 'دور'
        verbose_name_plural = 'الأدوار'
        db_table = 'accounts_role'
        ordering = ['name']

    def __str__(self):
        return self.name

    def permission_codes(self):
        codes = self.permissions or []
        return {c for c in codes if isinstance(c, str) and c}


class Membership(TimeStampedModel):
    """ربط مستخدم بمدرسة ودور — أساس العزل: لا صلاحية بلا انتساب نشط."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='memberships',
                             verbose_name='المستخدم')
    school = models.ForeignKey('sx_schools.School', on_delete=models.CASCADE,
                               related_name='memberships', verbose_name='المدرسة')
    role = models.ForeignKey(Role, on_delete=models.PROTECT, related_name='memberships',
                             verbose_name='الدور')
    staff_profile = models.ForeignKey('sx_hr.StaffProfile', null=True, blank=True,
                                      on_delete=models.SET_NULL, related_name='memberships',
                                      verbose_name='الملف الوظيفي المرتبط')
    is_active = models.BooleanField('نشط', default=True)

    class Meta:
        verbose_name = 'انتساب'
        verbose_name_plural = 'الانتسابات'
        db_table = 'accounts_membership'
        constraints = [
            models.UniqueConstraint(fields=['user', 'school'], name='uniq_user_school_membership'),
        ]
        indexes = [models.Index(fields=['school', 'role'])]

    def __str__(self):
        return f'{self.user} في {self.school} — {self.role}'
