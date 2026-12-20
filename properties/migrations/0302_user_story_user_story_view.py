# Generated manually for UserStory and UserStoryView models

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('properties', '0301_alter_supportmessage_user'),
    ]

    operations = [
        migrations.CreateModel(
            name='UserStory',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('content', models.TextField(blank=True, verbose_name='النص')),
                ('image', models.ImageField(blank=True, null=True, upload_to='user_stories/images/', verbose_name='صورة')),
                ('video', models.FileField(blank=True, null=True, upload_to='user_stories/videos/', verbose_name='فيديو')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')),
                ('expires_at', models.DateTimeField(verbose_name='تاريخ الانتهاء')),
                ('views_count', models.PositiveIntegerField(default=0, verbose_name='عدد المشاهدات')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='user_stories', to=settings.AUTH_USER_MODEL, verbose_name='المستخدم')),
            ],
            options={
                'verbose_name': 'قصة المستخدم',
                'verbose_name_plural': 'قصص المستخدمين',
                'ordering': ['-created_at'],
            },
        ),
        migrations.CreateModel(
            name='UserStoryView',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('viewed_at', models.DateTimeField(auto_now_add=True, verbose_name='تاريخ المشاهدة')),
                ('story', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='views', to='properties.userstory', verbose_name='القصة')),
                ('viewer', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='user_story_views', to=settings.AUTH_USER_MODEL, verbose_name='المشاهد')),
            ],
            options={
                'verbose_name': 'مشاهدة قصة مستخدم',
                'verbose_name_plural': 'مشاهدات قصص المستخدمين',
                'ordering': ['-viewed_at'],
            },
        ),
        migrations.AddConstraint(
            model_name='userstoryview',
            constraint=models.UniqueConstraint(fields=('story', 'viewer'), name='unique_story_viewer'),
        ),
    ]
