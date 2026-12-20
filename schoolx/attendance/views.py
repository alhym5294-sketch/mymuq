"""نقاط نهاية حضور الطلاب."""
from django.db import IntegrityError, transaction
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response

from schoolx.attendance.models import AttendanceEntry, AttendancePeriod
from schoolx.attendance.serializers import (AttendanceBulkSerializer,
                                         AttendanceEntrySerializer,
                                         AttendancePeriodSerializer)
from schoolx.common.exceptions import DataConflict
from schoolx.common.queryparams import date_param, int_param
from schoolx.common.views import SchoolScopedModelViewSet


class AttendancePeriodViewSet(SchoolScopedModelViewSet):
    """الحصص المعتمدة — يقرأها من يملك attendance.view ويعدّلها من يملك attendance.manage."""

    queryset = AttendancePeriod.objects.all()
    serializer_class = AttendancePeriodSerializer
    read_permission = 'sx_attendance.view'
    write_permission = 'sx_attendance.manage'
    exclude_archived = False


class AttendanceEntryViewSet(SchoolScopedModelViewSet):
    queryset = AttendanceEntry.objects.select_related('enrollment__student',
                                                      'enrollment__school_class',
                                                      'academic_year', 'period')
    serializer_class = AttendanceEntrySerializer
    read_permission = 'sx_attendance.view'
    write_permission = 'sx_attendance.manage'
    filterset_fields = None

    def filter_queryset(self, queryset):
        params = self.request.query_params
        date_ = date_param(params, 'date')
        if date_:
            queryset = queryset.filter(date=date_)
        status_ = params.get('status')
        if status_:
            queryset = queryset.filter(status=status_)
        for field in ('period', 'enrollment', 'academic_year'):
            value = int_param(params, field)
            if value:
                queryset = queryset.filter(**{field: value})
        school_class = int_param(params, 'class')
        if school_class:
            queryset = queryset.filter(enrollment__school_class_id=school_class)
        student = int_param(params, 'student')
        if student:
            queryset = queryset.filter(enrollment__student_id=student)
        date_from, date_to = date_param(params, 'from'), date_param(params, 'to')
        if date_from:
            queryset = queryset.filter(date__gte=date_from)
        if date_to:
            queryset = queryset.filter(date__lte=date_to)
        return queryset

    @action(detail=False, methods=['post'], url_path='bulk')
    def bulk(self, request):
        """إثبات حضور صفّ كامل دفعة واحدة — كل السجلات أو لا شيء."""
        serializer = AttendanceBulkSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        created, updated = [], []

        try:
            with transaction.atomic():
                for row in data['entries']:
                    defaults = {'school': request.school, 'academic_year': data['academic_year'],
                                'date': data['date'], 'period': data.get('period'),
                                'status': row['status'], 'note': row.get('note', '')}
                    entry, was_created = AttendanceEntry.objects.update_or_create(
                        enrollment_id=row['enrollment'], date=data['date'],
                        period=data.get('period'), defaults=defaults)
                    (created if was_created else updated).append(entry)
        except IntegrityError:
            # متزامِن آخر كتب نفس الخانة أولاً: الدفعة كاملة تُرفض حتى لا يُقرأ نصفها محفوظاً
            raise DataConflict('سبقتك دفعة حضور إلى نفس الخانة — أعد الإرسال بعد التحديث.') from None

        # إعادة قراءة بعلاقات محمّلة: update_or_create يرجع أسطراً عارية، والمسلسل
        # يقرأ اسم الطالب وتسمية الصف — بدونها استعلامات زائدة لكل سطر في الدفعة
        entry_ids = [entry.pk for entry in [*created, *updated]]
        fresh = {entry.pk: entry for entry in AttendanceEntry.objects.filter(
            pk__in=entry_ids).select_related('enrollment__student', 'enrollment__school_class')}
        rows = [fresh[entry.pk] for entry in [*created, *updated] if entry.pk in fresh]

        return Response({
            'created': len(created),
            'updated': len(updated),
            'results': AttendanceEntrySerializer(
                rows, many=True, context={'request': request}).data,
        }, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)

    @action(detail=False, methods=['get'], url_path='summary')
    def summary(self, request):
        """مؤشرات الحضور للطابور الحالي — تُحسب على الخادم لا في المتصفح."""
        from django.db.models import Count

        params = request.query_params
        queryset = self.get_queryset()
        date_ = date_param(params, 'date')
        if date_:
            queryset = queryset.filter(date=date_)
        year = int_param(params, 'academic_year')
        if year:
            queryset = queryset.filter(academic_year=year)
        school_class = int_param(params, 'class')
        if school_class:
            queryset = queryset.filter(enrollment__school_class_id=school_class)
        rows = (queryset.values('status').annotate(total=Count('id'))
                .order_by('status'))
        by_status = {row['status']: row['total'] for row in rows}
        total = sum(by_status.values())
        present = by_status.get(AttendanceEntry.Status.PRESENT, 0)
        return Response({
            'total': total,
            'byStatus': by_status,
            'rate': round((present / total) * 100, 1) if total else 0,
        })
