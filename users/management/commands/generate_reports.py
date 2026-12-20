"""
Management command لإنشاء التقارير الشهرية
"""
from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from users.models import Subscription, Payment, Attendance
from accounts.models import User
from django.db.models import Sum, Count, Avg
import json


class Command(BaseCommand):
    help = 'إنشاء تقارير شهرية للنادي'

    def add_arguments(self, parser):
        parser.add_argument(
            '--month',
            type=int,
            help='الشهر (1-12)'
        )
        parser.add_argument(
            '--year',
            type=int,
            help='السنة'
        )
        parser.add_argument(
            '--output',
            type=str,
            default='report.json',
            help='ملف الإخراج'
        )

    def handle(self, *args, **options):
        # تحديد الشهر والسنة
        if options['month'] and options['year']:
            month = options['month']
            year = options['year']
        else:
            now = timezone.now()
            month = now.month
            year = now.year
        
        self.stdout.write(f'إنشاء تقرير لشهر {month}/{year}...')
        
        # تاريخ البداية والنهاية
        start_date = timezone.datetime(year, month, 1).date()
        if month == 12:
            end_date = timezone.datetime(year + 1, 1, 1).date()
        else:
            end_date = timezone.datetime(year, month + 1, 1).date()
        
        # إحصائيات المستخدمين
        total_users = User.objects.count()
        trainees_count = User.objects.filter(account_type='trainee').count()
        trainers_count = User.objects.filter(account_type='trainer').count()
        new_users = User.objects.filter(
            date_joined__gte=start_date,
            date_joined__lt=end_date
        ).count()
        
        # إحصائيات الاشتراكات
        active_subscriptions = Subscription.objects.filter(
            is_active=True,
            start_date__lt=end_date,
            end_date__gte=start_date
        ).count()
        
        new_subscriptions = Subscription.objects.filter(
            start_date__gte=start_date,
            start_date__lt=end_date
        ).count()
        
        # إحصائيات المدفوعات
        payments_data = Payment.objects.filter(
            payment_date__gte=start_date,
            payment_date__lt=end_date
        ).aggregate(
            total_revenue=Sum('amount'),
            total_payments=Count('id'),
            avg_payment=Avg('amount')
        )
        
        # إحصائيات الحضور
        attendance_data = Attendance.objects.filter(
            date__gte=start_date,
            date__lt=end_date
        ).aggregate(
            total_attendance=Count('id'),
            present_count=Count('id', filter=Attendance.objects.filter(status='present')),
        )
        
        # بناء التقرير
        report = {
            'period': {
                'month': month,
                'year': year,
                'start_date': start_date.isoformat(),
                'end_date': end_date.isoformat()
            },
            'users': {
                'total': total_users,
                'trainees': trainees_count,
                'trainers': trainers_count,
                'new_users': new_users
            },
            'subscriptions': {
                'active': active_subscriptions,
                'new': new_subscriptions
            },
            'revenue': {
                'total': float(payments_data['total_revenue'] or 0),
                'payments_count': payments_data['total_payments'],
                'average_payment': float(payments_data['avg_payment'] or 0)
            },
            'attendance': {
                'total': attendance_data['total_attendance'],
                'present': attendance_data['present_count'],
                'rate': (attendance_data['present_count'] / attendance_data['total_attendance'] * 100) 
                        if attendance_data['total_attendance'] > 0 else 0
            },
            'generated_at': timezone.now().isoformat()
        }
        
        # حفظ التقرير
        output_file = options['output']
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        
        # عرض الملخص
        self.stdout.write(self.style.SUCCESS('\n=== ملخص التقرير ==='))
        self.stdout.write(f'المستخدمون: {total_users} (جديد: {new_users})')
        self.stdout.write(f'الاشتراكات النشطة: {active_subscriptions}')
        self.stdout.write(f'الإيرادات: {payments_data["total_revenue"] or 0:,.0f} د.ع')
        self.stdout.write(f'معدل الحضور: {report["attendance"]["rate"]:.1f}%')
        self.stdout.write(self.style.SUCCESS(f'\nتم حفظ التقرير في: {output_file}'))
