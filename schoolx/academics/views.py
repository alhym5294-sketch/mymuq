"""نقاط نهاية البنية الأكاديمية: المراحل، المواد، الشعب، الصفوف، التكليفات."""
from django.db.models import Count, Q

from rest_framework import viewsets

from schoolx.academics.models import SchoolClass, Section, Subject, TeachingAssignment
from schoolx.academics.serializers import (SchoolClassSerializer, SectionSerializer,
                                         StageSerializer, SubjectSerializer,
                                         TeachingAssignmentSerializer)
from schoolx.common.queryparams import int_param as _int_param
from schoolx.common.views import SchoolScopedModelViewSet
from schoolx.schools.models import Stage


class StageViewSet(SchoolScopedModelViewSet):
    queryset = Stage.objects.all()
    serializer_class = StageSerializer
    read_permission = 'academic.view'
    write_permission = 'academic.manage'
    exclude_archived = False


class SubjectViewSet(SchoolScopedModelViewSet):
    queryset = Subject.objects.select_related('stage')
    serializer_class = SubjectSerializer
    read_permission = 'academic.view'
    write_permission = 'academic.manage'

    def filter_queryset(self, queryset):
        search = self.request.query_params.get('search')
        if search:
            queryset = queryset.filter(name__icontains=search) | queryset.filter(code=search.upper())
        stage = _int_param(self.request.query_params, 'stage')
        if stage:
            queryset = queryset.filter(stage_id=stage)
        return queryset


class SectionViewSet(SchoolScopedModelViewSet):
    """عدد الصفوف لكل شعبة يُجمَّع في استعلام واحد بدل استعلام لكل سطر.

    التجميع على علاقة متعددة القيم يُلغي الترتيب الافتراضي للنموذج؛
    `SchoolScopedViewSetMixin.get_queryset` يُعيده حتى لا تتبدّل الترقيم صفحاتها.
    """

    queryset = Section.objects.annotate(
        class_count=Count('classes', filter=Q(classes__is_archived=False)))
    serializer_class = SectionSerializer
    read_permission = 'academic.view'
    write_permission = 'academic.manage'


class SchoolClassViewSet(SchoolScopedModelViewSet):
    queryset = (SchoolClass.objects.select_related('section', 'stage')
                # العدّ للسنة الجارية فقط: بلا هذا الشرط يتضخم رأس الفصل بعد كل ترقية سنة
                .annotate(enrolled_count=Count('enrollments',
                                               filter=Q(enrollments__status='active',
                                                        enrollments__is_archived=False,
                                                        enrollments__academic_year__status='active'))))
    serializer_class = SchoolClassSerializer
    read_permission = 'academic.view'
    write_permission = 'academic.manage'

    def filter_queryset(self, queryset):
        params = self.request.query_params
        grade = _int_param(params, 'grade')
        if grade:
            queryset = queryset.filter(grade_number=grade)
        stage = _int_param(params, 'stage')
        if stage:
            queryset = queryset.filter(stage_id=stage)
        section = _int_param(params, 'section')
        if section:
            queryset = queryset.filter(section_id=section)
        return queryset


class TeachingAssignmentViewSet(SchoolScopedModelViewSet):
    queryset = TeachingAssignment.objects.select_related('teacher', 'subject',
                                                         'school_class', 'academic_year')
    serializer_class = TeachingAssignmentSerializer
    read_permission = 'academic.view'
    write_permission = 'academic.manage'

    def filter_queryset(self, queryset):
        params = self.request.query_params
        for field in ('teacher', 'subject', 'school_class', 'academic_year'):
            value = _int_param(params, field)
            if value:
                queryset = queryset.filter(**{field: value})
        return queryset
