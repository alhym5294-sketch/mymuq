"""نقاط نهاية المدارس والسنون الدراسية."""
from django.db.models import Prefetch
from rest_framework import viewsets
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated

from schoolx.common.permissions import HasScopedPermission, IsSuperUserPermission
from schoolx.common.views import SchoolScopedModelViewSet
from schoolx.schools.models import AcademicYear, School
from schoolx.schools.serializers import AcademicYearSerializer, SchoolSerializer


class SchoolViewSet(viewsets.ModelViewSet):
    """يعرض المستخدم مدارس التي ينتسب إليها فقط — لا كشف عن مدارس غيره.

    الحذف وإنشاء المدارس محجوبان للمدير العام: إنشاء مدرسة جديدتها بلا انتساب
    لا يفتح لها باب، والحذف يمسح وراءه كل السلاسل — الأرشفة بوضع status هي المسار الاعتيادي.
    """

    serializer_class = SchoolSerializer
    permission_classes = [IsAuthenticated]
    read_permission = 'sx_schools.view'
    write_permission = 'sx_schools.manage'
    queryset = School.objects.all()

    def get_queryset(self):
        queryset = School.objects.filter(status=School.Status.ACTIVE).prefetch_related(
            Prefetch('academic_years',
                     queryset=AcademicYear.objects.filter(status=AcademicYear.Status.ACTIVE),
                     to_attr='active_years_qs'))
        user = self.request.user
        if user.is_superuser:
            return queryset
        return queryset.filter(memberships__user=user, memberships__is_active=True).distinct()

    def get_permissions(self):
        if self.action in ('destroy', 'create'):
            return [IsSuperUserPermission()]
        if self.action in ('update', 'partial_update'):
            return [HasScopedPermission()]
        return [IsAuthenticated()]

    def update(self, request, *args, **kwargs):
        """عزل المدارس على السطر المستهدف: صلاحية schools.manage تُفحص على
        المدرسة النشطة، فلا يمتد أثرها إلى سجل مدرسة أخرى ينتسب إليها المستخدم."""
        instance = self.get_object()
        school = getattr(request, 'school', None)
        if not request.user.is_superuser and (school is None or instance.pk != school.pk):
            raise PermissionDenied('لا تُعدَّل إلا المدرسة النشطة الحالية.')
        return super().update(request, *args, **kwargs)


class AcademicYearViewSet(SchoolScopedModelViewSet):
    queryset = AcademicYear.objects.select_related('school')
    serializer_class = AcademicYearSerializer
    read_permission = 'academic.view'
    write_permission = 'academic.manage'
    exclude_archived = False

    def filter_queryset(self, queryset):
        status_ = self.request.query_params.get('status')
        if status_:
            queryset = queryset.filter(status=status_)
        return queryset
