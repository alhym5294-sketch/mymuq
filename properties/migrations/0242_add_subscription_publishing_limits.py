# Generated migration for subscription publishing limits

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('properties', '0241_fix_related_name_conflicts'),
    ]

    operations = [
        migrations.AddField(
            model_name='broker',
            name='allowed_property_types',
            field=models.JSONField(blank=True, default=list, help_text='قائمة أنواع المنشورات المسموح بها من خلال الاشتراك', verbose_name='أنواع المنشورات المسموح بها'),
        ),
        migrations.AddField(
            model_name='broker',
            name='remaining_premium_posts',
            field=models.PositiveIntegerField(default=0, verbose_name='المنشورات المميزة المتبقية'),
        ),
        migrations.AddField(
            model_name='broker',
            name='remaining_publication_days',
            field=models.PositiveIntegerField(default=0, verbose_name='أيام النشر المتبقية'),
        ),
        migrations.AddField(
            model_name='broker',
            name='remaining_regular_posts',
            field=models.PositiveIntegerField(default=0, verbose_name='المنشورات العادية المتبقية'),
        ),
        migrations.AddField(
            model_name='subscriptionrenewalrequest',
            name='allowed_property_types',
            field=models.JSONField(blank=True, default=list, help_text='قائمة أنواع المنشورات المسموح بها من خلال الاشتراك', verbose_name='أنواع المنشورات المسموح بها'),
        ),
        migrations.AddField(
            model_name='subscriptionrenewalrequest',
            name='remaining_premium_posts',
            field=models.PositiveIntegerField(default=0, verbose_name='المنشورات المميزة المتبقية'),
        ),
        migrations.AddField(
            model_name='subscriptionrenewalrequest',
            name='remaining_publication_days',
            field=models.PositiveIntegerField(default=0, verbose_name='أيام النشر المتبقية'),
        ),
        migrations.AddField(
            model_name='subscriptionrenewalrequest',
            name='remaining_regular_posts',
            field=models.PositiveIntegerField(default=0, verbose_name='المنشورات العادية المتبقية'),
        ),
    ]
