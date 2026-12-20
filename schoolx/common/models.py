from django.conf import settings
from django.db import models


class TimeStampedModel(models.Model):
    """أساس مشترك: تواريخ الإنشاء والتعديل لكل جدول أعمال."""

    created_at = models.DateTimeField('تاريخ الإنشاء', auto_now_add=True)
    updated_at = models.DateTimeField('تاريخ التعديل', auto_now=True)

    class Meta:
        abstract = True
        verbose_name = 'سجلّ مُؤرَّخ'
        verbose_name_plural = 'سجلات مُؤرَّخة'


class AuditFieldsModel(models.Model):
    """من أنشأ آخر تعديل — تُستخدم بدل الاعتماد على localStorage لتحديد الهوية."""

    created_by = models.ForeignKey(
        'sx_accounts.User',
        null=True,
        blank=True,
        editable=False,
        on_delete=models.SET_NULL,
        related_name='+',
        verbose_name='أنشئه',
    )
    updated_by = models.ForeignKey(
        'sx_accounts.User',
        null=True,
        blank=True,
        editable=False,
        on_delete=models.SET_NULL,
        related_name='+',
        verbose_name='عدّله',
    )

    class Meta:
        abstract = True


class SchoolScopedManager(models.Manager):
    """يجبر الاستعلامات على الالتزام بمدرسة واحدة — يمنع تسرّب بيانات مدرسة لأخرى."""

    def for_school(self, school):
        return self.get_queryset().filter(school=school)


class SchoolScopedModel(models.Model):
    """أساس كل جداول الأعمال: عمود school إلزامي + فهرسة + عزل عند الاستعلام.

    الوصول عبر `Model.objects` مباشرة غير ممنوع تقنياً لكن كل نقطة نهاية تمرّ
    بـ`for_school()`؛ والحقل `is_archived` يحلّ محل الحذف الفعلي للبيانات المدرسية.
    """

    school = models.ForeignKey(
        'sx_schools.School',
        on_delete=models.PROTECT,
        related_name='%(class)ss',
        verbose_name='المدرسة',
    )
    is_archived = models.BooleanField('مؤرشف', default=False)

    objects = SchoolScopedManager()

    class Meta:
        abstract = True
