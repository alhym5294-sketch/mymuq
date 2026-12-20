"""قصص القنوات: انتهاء صلاحية 24 ساعة + تتبع المشاهدات (إضافي بالكامل)."""

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('properties', '0287_chatmessage_document_alter_chatmessage_message_type_and_more'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name='channelcontent',
            name='expires_at',
            field=models.DateTimeField(blank=True, null=True, verbose_name='تاريخ الانتهاء'),
        ),
        migrations.AddIndex(
            model_name='channelcontent',
            index=models.Index(fields=['content_type', 'status', 'expires_at'],
                               name='properties__content_e1a2b3_idx'),
        ),
        migrations.CreateModel(
            name='StoryView',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True,
                                           serialize=False, verbose_name='ID')),
                ('viewed_at', models.DateTimeField(auto_now_add=True,
                                                   verbose_name='تاريخ المشاهدة')),
                ('story', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,
                                            related_name='story_views',
                                            to='properties.channelcontent',
                                            verbose_name='القصة')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,
                                           related_name='story_views',
                                           to=settings.AUTH_USER_MODEL,
                                           verbose_name='المستخدم')),
            ],
            options={
                'verbose_name': 'مشاهدة قصة',
                'verbose_name_plural': 'مشاهدات القصص',
                'ordering': ['-viewed_at'],
                'unique_together': {('story', 'user')},
            },
        ),
    ]
