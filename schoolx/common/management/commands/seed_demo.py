"""بذر بيانات تجريبية للتحقق البصري — يكتب في القاعدة التي تشير إليها إعدادات التشغيل.

تُقرأ كلمة المرور من الوسائط ولا يُخزَّن أي سرّ داخل الملف.

البذر يكتب بيانات مصطنعة (مدرسة «DEMO» ومستخدم بصلاحية كاملة)، لذا هو محصور
في التطوير: في الإنتاج يتوقف إلا بـ --allow-production مع تأكيد مكتوب صريح.
"""
from datetime import date
from decimal import Decimal

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from schoolx.academics.models import Enrollment, Subject, TeachingAssignment
from schoolx.attendance.models import AttendanceEntry
from schoolx.common import factories as f
from schoolx.hr.models import PayrollEntry, PayrollRun
from schoolx.students.models import Guardian, StudentGuardian


class Command(BaseCommand):
    help = 'يبذر مدرسة تجريبية ببيانات مصطنعة للتحقق على المتصفح.'

    def add_arguments(self, parser):
        parser.add_argument('--email', required=True)
        parser.add_argument('--password', required=True)
        parser.add_argument('--school-code', default='DEMO')
        parser.add_argument('--allow-production', action='store_true',
                            help='استثناء صريح لتشغيل البذر خارج بيئة التطوير.')
        parser.add_argument('--yes', action='store_true',
                            help='تخطي التأكيد التفاعلي (للأدوات غير التفاعلية).')

    def _refuse_unless_confirmed(self, options):
        """بوابة البذر: الإنتاج ممنوع إلا بـ --allow-production، والجميع يطلب تأكيداً."""
        db_name = settings.DATABASES['default'].get('NAME')
        if not settings.DEBUG and not options['allow_production']:
            raise CommandError(
                'البذر محصور ببيئة التطوير (DEBUG=True). في الإنتاج استعمل '
                '--allow-production مع تأكيد صريح — سيُكتب مستخدم بصلاحية كاملة.')
        if options['yes']:
            return
        if not self.stdout.isatty():
            raise CommandError('التأكيد يحتاج طرفاً تفاعلياً؛ مرّر --yes إن كنت متأكداً.')
        warning = ('تحذير: سيكتب هذا الأمر بيانات مدرسة تجريبية مستخدمَها يملك كل '
                   'الصلاحيات في قاعدة غير مطابقة للتطوير:\n  {url}'.format(url=db_name))
        self.stderr.write(warning)
        answer = input('اكتب SEED للتأكيد، وأي شيء آخر للإلغاء: ').strip()
        if answer != 'SEED':
            raise CommandError('أُلغي البذر — لم يُكتب شيء.')

    def handle(self, *args, **options):
        self._refuse_unless_confirmed(options)
        school = f.make_school(code=options['school_code'], name='مدرسة النور التجريبية')
        year = f.make_year(school)
        stage = f.make_stage(school)

        sections = [f.make_section(school, name) for name in ('أ', 'ب')]
        classes = [f.make_class(school, grade=grade, section_name=section, stage=stage,
                                label=f'{grade} — {section.name}')
                   for grade in (7, 8, 9) for section in sections]

        subjects = []
        for index, name in enumerate(('الرياضيات', 'اللغة العربية', 'العلوم', 'التاريخ',
                                      'الجغرافية', 'اللغة الإنكليزية'), start=1):
            subjects.append(Subject.objects.create(school=school, stage=stage, name=name,
                                                   code=f'S-{index}'))

        staff = []
        for index, subject in enumerate(subjects, start=1):
            member = f.make_staff(school, code=f'T-{100 + index}',
                                  full_name=f'معلّم تجريبي {index}',
                                  email=f'teacher{index}@demo.school.iq')
            staff.append(member)
            TeachingAssignment.objects.create(school=school, teacher=member, subject=subject,
                                              school_class=classes[index % len(classes)],
                                              academic_year=year)

        enrollments = []
        for index in range(1, 21):
            student = f.make_student(school, code=f'ST-{index:03d}',
                                     full_name=f'طالب تجريبي {index}')
            enrollment = Enrollment.objects.create(
                school=school, student=student, school_class=classes[index % len(classes)],
                academic_year=year, enrolled_on=year.start_date, status=Enrollment.Status.ACTIVE)
            enrollments.append(enrollment)
            guardian = Guardian.objects.create(school=school, full_name=f'ولي أمر {index}',
                                               phone=f'0770100{index:04d}')
            StudentGuardian.objects.create(school=school, student=student, guardian=guardian,
                                           is_primary=True)

        period = f.make_period(school)
        for offset, enrollment in enumerate(enrollments[:8]):
            AttendanceEntry.objects.create(school=school, academic_year=year,
                                           enrollment=enrollment, date=date(2024, 9, 1),
                                           period=period,
                                           status='present' if offset % 3 else 'absent')

        run = PayrollRun.objects.create(school=school, period=date(2024, 9, 1),
                                        status=PayrollRun.Status.PENDING)
        for member in staff:
            basic = Decimal(member.base_salary)
            PayrollEntry.objects.create(school=school, payroll=run, staff=member,
                                        basic_salary=basic, allowances=Decimal('50000'),
                                        deductions=Decimal('25000'),
                                        net_salary=basic + Decimal('25000'))

        user = get_user_model().objects.create_user(email=options['email'],
                                                   password=options['password'],
                                                   full_name='مدير التجريب')
        role = f.make_role(code='demo-director', name='مدير المدرسة',
                           permissions=f.ALL_CODES)
        f.make_membership(user, school, role)
        self.stdout.write(self.style.SUCCESS(
            f'تم البذر: {school.code} — {school.students.count()} طالباً، '
            f'{len(staff)} موظفاً، المستخدم {user.email}'))
