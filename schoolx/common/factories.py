"""صناعة كائنات اختبار مشتركة — مدرسة واحدة لكل اختبار عزل + مستخدم بدور محدد."""
import uuid
from datetime import date, time

from schoolx.accounts.models import Membership, Role, User
from schoolx.academics.models import SchoolClass, Section
from schoolx.attendance.models import AttendancePeriod
from schoolx.hr.models import StaffProfile
from schoolx.schools.models import AcademicYear, School, Stage
from schoolx.students.models import Student

ALL_CODES = ['sx_students.view', 'sx_students.manage', 'academic.view', 'academic.manage',
             'sx_attendance.view', 'sx_attendance.manage', 'sx_hr.view', 'sx_hr.manage',
             'sx_finance.view', 'sx_finance.manage', 'health.view', 'health.manage',
             'grades.view', 'grades.manage', 'admissions.view', 'admissions.manage',
             'users.view', 'users.manage', 'roles.view', 'roles.manage',
             'sx_schools.view', 'sx_schools.manage', 'reports.view']


def make_school(code='RAWBA', name='مدرسة الرواة للبنين', **kwargs):
    return School.objects.create(code=code, name=name, governorate='بغداد',
                                 address='بغداد — الكرادة', phone='0770 000 0000',
                                 principal_name='خالد سمير', **kwargs)


def make_stage(school, name='المتوسطة', grade_from=7, grade_to=9):
    """get_or_create — اسم المرحلة فريد لكل مدرسة، والصناعة المتكررة شائعة في الاختبارات."""
    stage, _ = Stage.objects.get_or_create(school=school, name=name,
                                           defaults={'grade_from': grade_from,
                                                     'grade_to': grade_to})
    return stage


def make_section(school, name='A', capacity=35):
    section, _ = Section.objects.get_or_create(school=school, name=name,
                                               defaults={'capacity': capacity})
    return section


def make_class(school, grade=7, section_name='A', label=None, stage=None, capacity=35):
    section = make_section(school, section_name) if isinstance(section_name, str) else section_name
    stage = stage or make_stage(school)
    classroom, _ = SchoolClass.objects.get_or_create(
        school=school, grade_number=grade, section=section,
        defaults={'label': label or f'{grade}-{section.name}', 'room': 'قاعة 12',
                  'capacity': capacity, 'stage': stage})
    return classroom


def make_year(school, code='AY-2425', status=AcademicYear.Status.ACTIVE, **kwargs):
    return AcademicYear.objects.create(school=school, code=code, name='2024 / 2025',
                                       start_date=kwargs.pop('start', date(2024, 9, 1)),
                                       end_date=kwargs.pop('end', date(2025, 6, 15)),
                                       status=status, **kwargs)


def make_period(school, number=1, label='الحصة الأولى'):
    return AttendancePeriod.objects.create(school=school, number=number, label=label,
                                          start_time=time(8), end_time=time(9))


def make_student(school, code='ST-2024-0847', full_name='فاطمة الزهراء حسن', **kwargs):
    defaults = {'gender': Student.Gender.FEMALE, 'birth_date': date(2012, 3, 15),
                'nationality': 'عراقي', 'governorate': 'بغداد',
                'primary_phone': '07701234567', 'status': Student.Status.ACTIVE}
    defaults.update(kwargs)
    return Student.objects.create(school=school, code=code, full_name=full_name, **defaults)


def make_staff(school, code='T-101', full_name='سارة محمد علي', **kwargs):
    defaults = {'kind': StaffProfile.Kind.TEACHER, 'hired_on': date(2017, 9, 1),
                'phone': '07701112233', 'email': 'sara@school.iq',
                'base_salary': 750000, 'status': StaffProfile.Status.ACTIVE}
    defaults.update(kwargs)
    return StaffProfile.objects.create(school=school, code=code, full_name=full_name, **defaults)


def make_role(code='registrar', name='مسجل', permissions=('sx_students.view', 'sx_students.manage',
                                                          'admissions.view', 'admissions.manage')):
    """رمز الدور فريد عالمياً — تُضاف لاحقة عشوائية كي تُستدعى الصناعة أكثر من مرة."""
    return Role.objects.create(code=f'{code}-{uuid.uuid4().hex[:8]}', name=name,
                               permissions=list(permissions))


def make_user(email='user@school.iq', password='Str0ng-Pass-2026', school=None,
              role=None, full_name='علي مهدي', **kwargs):
    user = User.objects.create_user(email=email, password=password, full_name=full_name, **kwargs)
    if school is not None:
        Membership.objects.create(user=user, school=school,
                                 role=role or make_role(), is_active=True)
    return user


def make_membership(user, school, role=None, is_active=True):
    return Membership.objects.create(user=user, school=school, role=role or make_role(),
                                     is_active=is_active)


def grant(user, school, *codes):
    """يمنح صلاحيات إضافية بدور جديد — للاختبارات التي تتحقق من صلاحية مفردة."""
    role = Role.objects.create(code=f'tmp-{uuid.uuid4().hex[:8]}',
                               name='دور اختبار', permissions=list(codes))
    membership = user.memberships.filter(school=school).first()
    if membership:
        membership.role = role
        membership.save(update_fields=['role'])
    else:
        make_membership(user, school, role)
    return role
