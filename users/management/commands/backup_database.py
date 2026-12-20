"""
Management command للنسخ الاحتياطي لقاعدة البيانات
"""
from django.core.management.base import BaseCommand
from django.core.management import call_command
from django.conf import settings
import os
from datetime import datetime
import shutil


class Command(BaseCommand):
    help = 'إنشاء نسخة احتياطية من قاعدة البيانات'

    def add_arguments(self, parser):
        parser.add_argument(
            '--output-dir',
            type=str,
            default='database_backups',
            help='مجلد حفظ النسخ الاحتياطية'
        )

    def handle(self, *args, **options):
        output_dir = options['output_dir']
        
        # إنشاء المجلد إذا لم يكن موجوداً
        os.makedirs(output_dir, exist_ok=True)
        
        # اسم الملف بالتاريخ والوقت
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_file = os.path.join(output_dir, f'backup_{timestamp}.json')
        
        self.stdout.write(f'إنشاء نسخة احتياطية...')
        
        try:
            # تصدير البيانات
            with open(backup_file, 'w', encoding='utf-8') as f:
                call_command(
                    'dumpdata',
                    '--natural-foreign',
                    '--natural-primary',
                    '--exclude=contenttypes',
                    '--exclude=auth.Permission',
                    '--indent=2',
                    stdout=f
                )
            
            # حساب حجم الملف
            file_size = os.path.getsize(backup_file)
            size_mb = file_size / (1024 * 1024)
            
            self.stdout.write(
                self.style.SUCCESS(
                    f'✅ تم إنشاء النسخة الاحتياطية بنجاح!'
                )
            )
            self.stdout.write(f'الملف: {backup_file}')
            self.stdout.write(f'الحجم: {size_mb:.2f} MB')
            
            # حذف النسخ القديمة (الاحتفاظ بآخر 10 نسخ)
            self.cleanup_old_backups(output_dir, keep=10)
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'❌ فشل في إنشاء النسخة الاحتياطية: {str(e)}')
            )
    
    def cleanup_old_backups(self, output_dir, keep=10):
        """حذف النسخ الاحتياطية القديمة"""
        backups = []
        for filename in os.listdir(output_dir):
            if filename.startswith('backup_') and filename.endswith('.json'):
                filepath = os.path.join(output_dir, filename)
                backups.append((filepath, os.path.getmtime(filepath)))
        
        # ترتيب حسب التاريخ
        backups.sort(key=lambda x: x[1], reverse=True)
        
        # حذف الزائد
        if len(backups) > keep:
            for filepath, _ in backups[keep:]:
                os.remove(filepath)
                self.stdout.write(f'حذف نسخة قديمة: {os.path.basename(filepath)}')
