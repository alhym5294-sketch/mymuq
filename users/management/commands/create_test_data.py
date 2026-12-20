"""
Management command لإنشاء بيانات اختبار
"""
from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from accounts.models import User
from users.models import Subscription, Payment, Attendance
from coaches.models import TrainingProgram
import random


class Command(BaseCommand):
    help = 'إنشاء بيانات اختبار للمشروع'

    def add_arguments(self, parser):
        parser.add_argument(
            '--trainees',
            type=int,
            default=20,
            help='عدد المتدربين'
        )
        parser.add_argument(
            '--trainers',
            type=int,
            default=3,
            help='عدد المدربين'
        )

    def handle(self, *args, **options):
        trainees_count = options['trainees']
        trainers_count = options['trainers']
        
        self.stdout.write('إنشاء بيانات اختبار...\n')
        
        # إنشاء المدربين
        self.stdout.write('إنشاء المدربين...')
        trainers = []
        for i in range(trainers_count):
            trainer = User.objects.create_user(
                username=f'trainer_{i+1}',
                email=f'trainer{i+1}@gym.com',
                password='Trainer123!',
                account_type='trainer',
                full_name=f'مدرب {i+1}',
                phone=f'0770123456{i}'
            )
            trainers.append(trainer)
            self.stdout.write(f'  ✓ {trainer.username}')
        
        # إنشاء المتدربين
        self.stdout.write('\nإنشاء المتدربين...')
        trainees = []
        for i in range(trainees_count):
            trainee = User.objects.create_user(
                username=f'trainee_{i+1}',
                email=f'trainee{i+1}@gym.com',
                password='Trainee123!',
                account_type='trainee',
                full_name=f'متدرب {i+1}',
                phone=f'0780123456{i}',
                age=random.randint(18, 45),
                weight=random.randint(60, 100),
                height=random.randint(160, 190)
            )
            trainees.append(trainee)
            self.stdout.write(f'  ✓ {trainee.username} - {trainee.trainee_id}')
        
        # إنشاء الاشتراكات
        self.stdout.write('\nإنشاء الاشتراكات...')
        plan_types = ['daily', 'monthly', 'quarterly', 'half_yearly', 'yearly']
        subscriptions = []
        
        for trainee in trainees:
            plan_type = random.choice(plan_types)
            days_map = {
                'daily': 1,
                'monthly': 30,
                'quarterly': 90,
                'half_yearly': 180,
                'yearly': 365
            }
            
            start_date = timezone.now().date() - timedelta(days=random.randint(0, 30))
            end_date = start_date + timedelta(days=days_map[plan_type])
            
            subscription = Subscription.objects.create(
                trainee=trainee,
                plan_type=plan_type,
                start_date=start_date,
                end_date=end_date,
                is_active=end_date >= timezone.now().date()
            )
            subscriptions.append(subscription)
        
        self.stdout.write(f'  ✓ تم إنشاء {len(subscriptions)} اشتراك')
        
        # إنشاء المدفوعات
        self.stdout.write('\nإنشاء المدفوعات...')
        payment_methods = ['cash', 'card', 'transfer']
        payments_count = 0
        
        for subscription in subscriptions:
            # دفع كامل أو جزئي
            if random.random() > 0.3:  # 70% مدفوع كاملاً
                amount = subscription.price
            else:
                amount = subscription.price * random.uniform(0.3, 0.7)
            
            Payment.objects.create(
                trainee=subscription.trainee,
                subscription=subscription,
                amount=amount,
                payment_method=random.choice(payment_methods),
                received_by=random.choice(trainers)
            )
            payments_count += 1
        
        self.stdout.write(f'  ✓ تم إنشاء {payments_count} دفعة')
        
        # إنشاء سجلات الحضور
        self.stdout.write('\nإنشاء سجلات الحضور...')
        attendance_statuses = ['present', 'absent', 'late']
        attendance_count = 0
        
        for trainee in trainees:
            # إنشاء حضور لآخر 30 يوم
            for days_ago in range(30):
                date = timezone.now().date() - timedelta(days=days_ago)
                
                # احتمال 80% للحضور
                if random.random() < 0.8:
                    status = random.choices(
                        attendance_statuses,
                        weights=[0.85, 0.05, 0.10]  # 85% حاضر، 5% غائب، 10% متأخر
                    )[0]
                    
                    Attendance.objects.create(
                        trainee=trainee,
                        date=date,
                        status=status
                    )
                    attendance_count += 1
        
        self.stdout.write(f'  ✓ تم إنشاء {attendance_count} سجل حضور')
        
        # الملخص
        self.stdout.write(
            self.style.SUCCESS(
                f'\n✅ تم إنشاء البيانات بنجاح!\n'
                f'المدربين: {trainers_count}\n'
                f'المتدربين: {trainees_count}\n'
                f'الاشتراكات: {len(subscriptions)}\n'
                f'المدفوعات: {payments_count}\n'
                f'سجلات الحضور: {attendance_count}'
            )
        )
        
        # معلومات تسجيل الدخول
        self.stdout.write(
            self.style.WARNING(
                f'\nمعلومات تسجيل الدخول:\n'
                f'المدربين: trainer_1 إلى trainer_{trainers_count} / كلمة المرور: Trainer123!\n'
                f'المتدربين: trainee_1 إلى trainee_{trainees_count} / كلمة المرور: Trainee123!'
            )
        )
