# الإصلاح 0278 — حقول إحصائيات الجولات 360°
#
# صفحة عرض الجولة وقالبها كانا يعرضان عدد المشاهدات والتفاعلات رغم عدم وجود
# هذين الحقلين في النموذج ولا في قاعدة البيانات، فلا يوجد مصدر رقمي حقيقي لهما.
# الهجرة إضافية فقط (AddField بقيم افتراضية) ولا تغيّر أي بيانات موجودة،
# ولا تعتمد على حذف جداول أو أعمدة.

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('properties', '0277_advancedsubscriptionplan_brokerplansubscription_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='virtualtour360',
            name='interaction_count',
            field=models.PositiveIntegerField(default=0, verbose_name='عدد التفاعلات'),
        ),
        migrations.AddField(
            model_name='virtualtour360',
            name='view_count',
            field=models.PositiveIntegerField(default=0, verbose_name='عدد المشاهدات'),
        ),
    ]
