"""نقاط نهاية الطلاب وأولياء الأمور والقبول والانتساب."""
from django.db.models import Prefetch, Q

from schoolx.academics.models import Enrollment
from schoolx.common.queryparams import date_param as _date_param
from schoolx.common.queryparams import int_param as _int_param
from schoolx.common.views import SchoolScopedModelViewSet
from schoolx.schools.models import AcademicYear
from schoolx.students.models import Admission, Guardian, Student, StudentGuardian
from schoolx.students.serializers import (AdmissionSerializer, EnrollmentSerializer,
                                       GuardianSerializer, StudentGuardianSerializer,
                                       StudentSerializer)


class StudentFilterMixin:
    """بحث وفلترة تُنفَّذ على الخادم — لا جلب كل السجلات إلى المتصفح."""

    def filter_queryset(self, queryset):
        params = self.request.query_params
        search = params.get('search')
        if search:
            # رقم الجنسية ليس مجال بحث عام — البحث به يجعل القائمة عداد كشف أرقام
            queryset = queryset.filter(
                Q(full_name__icontains=search) | Q(code__icontains=search)
                | Q(primary_phone__icontains=search))
        for field in ('status', 'gender', 'governorate', 'blood_group'):
            value = params.get(field)
            if value:
                queryset = queryset.filter(**{field: value})
        stage = _int_param(params, 'stage')
        if stage:
            queryset = queryset.filter(stage_id=stage)
        class_id = _int_param(params, 'class')
        if class_id:
            queryset = queryset.filter(
                enrollments__school_class_id=class_id,
                enrollments__status=Enrollment.Status.ACTIVE,
                enrollments__is_archived=False)
        grade = _int_param(params, 'grade')
        if grade:
            queryset = queryset.filter(
                enrollments__school_class__grade_number=grade,
                enrollments__status=Enrollment.Status.ACTIVE,
                enrollments__is_archived=False)
        section = params.get('section')
        if section:
            queryset = queryset.filter(
                enrollments__school_class__section__name=section,
                enrollments__status=Enrollment.Status.ACTIVE,
                enrollments__is_archived=False)
        joined_after = _date_param(params, 'joined_after')
        if joined_after:
            queryset = queryset.filter(enrollments__enrolled_on__gte=joined_after)
        archived = params.get('archived')
        queryset = queryset.filter(is_archived=archived == '1')
        return queryset.distinct()


class StudentViewSet(SchoolScopedModelViewSet):
    serializer_class = StudentSerializer
    queryset = Student.objects.select_related('stage').prefetch_related(
        Prefetch('enrollments', to_attr='current_enrollments',
                 queryset=(Enrollment.objects
                           .select_related('school_class__section', 'academic_year')
                           .filter(status=Enrollment.Status.ACTIVE,
                                   is_archived=False,
                                   academic_year__status=AcademicYear.Status.ACTIVE)
                           .order_by('-academic_year__start_date'))),
        # ترتيب الروابط بالأساسية أولاً: بلا ترتيب يبقى اسم الولي المعروض غير ثابت
        Prefetch('guardians', queryset=StudentGuardian.objects
                 .select_related('guardian').order_by('-is_primary', 'pk')))
    read_permission = 'sx_students.view'
    write_permission = 'sx_students.manage'
    # الفلترة تتولى حالة الأرشفة عبر معامل ?archived=1
    exclude_archived = False

    def get_queryset(self):
        return StudentFilterMixin.filter_queryset(self, super().get_queryset())


class GuardianViewSet(SchoolScopedModelViewSet):
    serializer_class = GuardianSerializer
    queryset = Guardian.objects.all()
    read_permission = 'sx_students.view'
    write_permission = 'sx_students.manage'

    def filter_queryset(self, queryset):
        """بحث بالاسم أو الهاتف — لتعرف الواجهة وليّاً مسجّلاً بدل تكراره."""
        params = self.request.query_params
        phone = params.get('phone')
        if phone:
            queryset = queryset.filter(phone=phone)
        search = params.get('search')
        if search:
            queryset = queryset.filter(Q(full_name__icontains=search)
                                       | Q(phone__icontains=search))
        return queryset


class StudentGuardianViewSet(SchoolScopedModelViewSet):
    """ربط الطالب بوليّه — القراءة students.view والكتابة students.manage."""

    queryset = StudentGuardian.objects.select_related('student', 'guardian')
    serializer_class = StudentGuardianSerializer
    read_permission = 'sx_students.view'
    write_permission = 'sx_students.manage'
    exclude_archived = False

    def filter_queryset(self, queryset):
        params = self.request.query_params
        for field in ('student', 'guardian'):
            value = _int_param(params, field)
            if value:
                queryset = queryset.filter(**{field: value})
        return queryset


class AdmissionViewSet(SchoolScopedModelViewSet):
    serializer_class = AdmissionSerializer
    queryset = Admission.objects.all()
    read_permission = 'admissions.view'
    write_permission = 'admissions.manage'

    def filter_queryset(self, queryset):
        stage = self.request.query_params.get('stage')
        if stage:
            queryset = queryset.filter(stage=stage)
        return queryset


class EnrollmentViewSet(SchoolScopedModelViewSet):
    serializer_class = EnrollmentSerializer
    queryset = Enrollment.objects.select_related('student', 'school_class__section',
                                                 'academic_year')
    read_permission = 'academic.view'
    write_permission = 'academic.manage'

    def filter_queryset(self, queryset):
        params = self.request.query_params
        for field in ('student', 'school_class', 'academic_year'):
            value = _int_param(params, field)
            if value:
                queryset = queryset.filter(**{field: value})
        status_ = params.get('status')
        if status_:
            queryset = queryset.filter(status=status_)
        return queryset
