"""قواعد مشتركة لواجهات API المدرسية وتقديم الواجهة الحالية."""
import mimetypes
from pathlib import Path

from django.conf import settings
from django.db import IntegrityError, transaction
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import redirect
from django.views.decorators.http import require_safe

from rest_framework import viewsets

from schoolx.common.exceptions import DataConflict
from schoolx.common.permissions import HasScopedPermission

# ما يُسمح بتقديمه من جذر الواجهة: صفحات HTML في الجذر ومجلدات أصول محددة
# locales لازم لأن القاموس ar.json مطلوب لبعض أدوات الفحص، وحجبه كان يُنتج 404 صامتاً
ALLOWED_ASSET_DIRS = ('css', 'js', 'assets', 'locales')
ALLOWED_ASSET_EXTENSIONS = {'.css', '.js', '.svg', '.png', '.jpg', '.jpeg', '.webp',
                            '.woff', '.woff2', '.ico', '.json'}
ALLOWED_PAGE_EXTENSIONS = {'.html'}

# أصول قد تحمل بيانات شخصية (صور مرفوعة ووثائق) — لا تُقرأ قبل تسجيل الدخول.
# لا شيء يُرفع إلى هذه المسارات حالياً، فالقصد منع القراءة المستقبلية لا الحجب الآن.
AUTH_ASSET_PREFIXES = ('assets/uploads', 'assets/avatars', 'assets/documents')

# الصفحات التي تُخدم قبل تسجيل الدخول — لا بيانات فيها
PUBLIC_PAGES = {'login.html', 'forgot-password.html', 'reset-password.html',
                '403.html', '404.html', 'maintenance.html'}

# رمز الصلاحية لكل صفحة داخلية: المنع على الخادم لا بإخفاء الزر في المتصفح
PAGE_PERMISSIONS = {
    'sx_students.html': 'sx_students.view',
    'student-profile.html': 'sx_students.view',
    'admissions.html': 'admissions.view',
    'teachers.html': 'sx_hr.view',
    'teacher-profile.html': 'sx_hr.view',
    'leaves.html': 'sx_hr.view',
    'hr-attendance.html': 'sx_hr.view',
    'hr-performance.html': 'sx_hr.view',
    'classes.html': 'academic.view',
    'subjects.html': 'academic.view',
    'timetables.html': 'academic.view',
    'homework.html': 'academic.view',
    'sx_attendance.html': 'sx_attendance.view',
    'exams.html': 'grades.view',
    'online-exams.html': 'grades.view',
    'take-exam.html': 'grades.view',
    'grades.html': 'grades.view',
    'results.html': 'grades.view',
    'exam-results.html': 'grades.view',
    'certificates.html': 'grades.view',
    'behavior.html': 'behavior.view',
    'health.html': 'health.view',
    'medical.html': 'health.view',
    'sx_finance.html': 'sx_finance.view',
    'hr-payroll.html': 'sx_finance.view',
    'announcements.html': 'sx_comms.view',
    'messages.html': 'sx_comms.view',
    'messages-internal.html': 'sx_comms.view',
    'notifications.html': 'sx_comms.view',
    'parent-communication.html': 'sx_comms.view',
    'library.html': 'library.view',
    'transport.html': 'transport.view',
    'cafeteria.html': 'cafeteria.view',
    'inventory.html': 'inventory.view',
    'reports.html': 'reports.view',
    'facilities.html': 'facilities.view',
    'users.html': 'users.view',
    'roles.html': 'roles.view',
    'settings.html': 'settings.view',
    'sx_schools.html': 'sx_schools.view',
    'backup.html': 'settings.view',
    'activities.html': 'sx_comms.view',
    'activity-logs.html': 'settings.view',
    'ai-center.html': 'reports.view',
    'analytics.html': 'reports.view',
    'archive.html': 'facilities.view',
    'digital-library.html': 'library.view',
    'events.html': 'sx_comms.view',
    'events-management.html': 'sx_comms.view',
    'medical-records.html': 'health.view',
    'meetings.html': 'sx_comms.view',
    'online-classes.html': 'academic.view',
    'parent-portal.html': 'sx_comms.view',
    'security-surveillance.html': 'facilities.view',
    'surveys.html': 'sx_comms.view',
    'transport-advanced.html': 'transport.view',
}

# صفحات مشرّعة لكل جلسة مسجّلة — لا بيانات حساسة فيها
DEFAULT_OPEN_PAGES = {'index.html', 'dashboard.html'}


def _resolve_within_root(relative):
    """يمنع تجاوز المسار (../) ويحصر ما يُقرأ من القرص ضمن الجذر المصرَّح له."""
    root = Path(settings.SCHOOLX_FRONTEND_ROOT).resolve()
    candidate = (root / relative).resolve()
    if root not in candidate.parents and candidate != root:
        raise Http404('مسار خارج جذر الواجهة.')
    parts = candidate.relative_to(root).parts
    if not parts:
        raise Http404('مسار غير محدد.')
    return root, candidate, parts


def page_denied(request, relative):
    """يقرر ما إذا كان الوصول إلى الصفحة مرفوضاً، وأين يُعاد توجيه الزائر."""
    if relative in PUBLIC_PAGES:
        return None
    if not request.user.is_authenticated:
        return 'login.html'
    required = PAGE_PERMISSIONS.get(relative)
    if required:
        if not request.user.can(getattr(request, 'school', None), required):
            return 'dashboard.html'
        return None
    if relative in DEFAULT_OPEN_PAGES:
        return None
    # صفحة داخلية بلا خريطة صلاحية: المنع هو الافتراضي — الإهمال في
    # PAGE_PERMISSIONS كان يفتح أي صفحة جديدة لكل جلسة مسجلة
    return 'dashboard.html'


@require_safe
def frontend_page(request, relative):
    """يقدّم صفحة HTML من جذر المشروع كما هي — بلا قوالب ولا إعادة كتابة للـ55 صفحة.

    البوابة على الخادم: المجهول لا يرى أي صفحة داخلية، ومن بلا صلاحية
    يعود إلى لوحة التحكم. المحتوى نفسه لا يُعدَّل — التصميم العربي محفوظ.
    """
    root, candidate, parts = _resolve_within_root(relative)
    if len(parts) != 1 or candidate.suffix not in ALLOWED_PAGE_EXTENSIONS or not candidate.is_file():
        raise Http404('الصفحة غير موجودة.')
    redirect_to = page_denied(request, relative)
    if redirect_to:
        return redirect(redirect_to)
    from dalal_project.site_views import inject_dalal_chrome
    html = candidate.read_text(encoding='utf-8', errors='replace')
    return HttpResponse(inject_dalal_chrome(html), content_type='text/html; charset=utf-8')


@require_safe
def frontend_asset(request, relative):
    """يقدّم css/js/assets من نفس بادئة المسارات التي تستخدمها الصفحات حالياً."""
    root, candidate, parts = _resolve_within_root(relative)
    if parts[0] not in ALLOWED_ASSET_DIRS:
        raise Http404('هذا المسار غير مقدَّم.')
    if tuple(parts[:2]) in AUTH_ASSET_PREFIXES and not request.user.is_authenticated:
        return redirect('login.html')
    if candidate.suffix.lower() not in ALLOWED_ASSET_EXTENSIONS or not candidate.is_file():
        raise Http404('الأصل غير موجود.')
    content_type, _ = mimetypes.guess_type(candidate)
    response = FileResponse(open(candidate, 'rb'),
                            content_type=content_type or 'application/octet-stream')
    # مسارات css/js بلا بصمة نسخة، لذا التخزين الطويل كان يُبقي المتصفح على
    # ملفات إصدار قديم بعد كل نشر — دقائق قليلة مع إعادة تحقق تكفي.
    response['Cache-Control'] = ('public, max-age=120, must-revalidate'
                                 if not settings.DEBUG else 'no-store')
    return response


class SchoolScopedViewSetMixin:
    """يُلزم كل استعلام بمدرسة الطلب، ويملأ school/created_by/updated_by تلقائياً.

    نقاط النهاية التي لا تحتاج نطاقاً مدرسياً (مثل اختيار المدرسة) لا ترث هذه الفئة.
    """

    permission_classes = [HasScopedPermission]
    read_permission = None
    write_permission = None
    scope_field = 'school'
    exclude_archived = True
    hard_delete = False

    def get_queryset(self):
        """يبدأ من `self.queryset` لا من المدير: إعادة البناء كانت تُلغي
        select_related/prefetch_related والتجميعات المعلَّنة في كل نقاط النهاية،
        فيستعلم الخادم عن المدرسة والطالب والشعبة لكل سطر على حدة.

        مرشّح المدرسة يُطبَّق هنا بدل ذلك، فيبقى العزل المدرسي مفروضاً كما هو.
        """
        queryset = self.queryset.filter(**{self.scope_field: self.request.school})
        model = self.queryset.model
        if self.exclude_archived and self._has_field(model, 'is_archived'):
            queryset = queryset.filter(is_archived=False)
        if not queryset.ordered:
            # التجميع على علاقة متعددة يُلغي الترتيب الافتراضي — بدونه تُبدّل
            # الترقيم الصفحات موضع الأسطر بين طلب وآخر
            queryset = queryset.order_by(*(model._meta.ordering or ['pk']))
        return queryset

    @staticmethod
    def _has_field(model, name):
        try:
            model._meta.get_field(name)
        except Exception:
            return False
        return True

    def perform_create(self, serializer):
        fields = {self.scope_field: self.request.school}
        declared = serializer.get_fields()
        if 'created_by' in declared:
            fields['created_by'] = self.request.user
        self.save_with_integrity_guard(serializer, **fields)

    def perform_update(self, serializer):
        declared = serializer.get_fields()
        fields = {}
        if 'updated_by' in declared:
            fields['updated_by'] = self.request.user
        fields.update(self.extra_update_fields(serializer))
        self.save_with_integrity_guard(serializer, **fields)

    @staticmethod
    def save_with_integrity_guard(serializer, **fields):
        """فحوص المسلسل تقرأ ثم تكتب، فطلبان متزامنان قد يمرّان معاً قبل أن يصطدما بالقيد.

        القاعدة هي الفيصل: تعارض القيد الفريد يردّ ٤٠٩ (DataConflict) بدل خطأ خادم ٥٠٠،
        والحفظ يُلفّ في نقطة حفظ مستقلة حتى لا يُسمّم الاستثناء معاملة الطلب الجارية.
        """
        try:
            with transaction.atomic():
                return serializer.save(**fields)
        except IntegrityError:
            raise DataConflict from None

    def extra_update_fields(self, serializer):
        """خطّاف للنقاط التي يجب أن تملأ حقولاً من الجلسة لا من جسم الطلب."""
        return {}

    def perform_destroy(self, instance):
        """الحذف الافتراضي أرشفة — سجلات المدارس لا تُمحى بطلب من الواجهة."""
        if self.hard_delete or not self._has_field(instance, 'is_archived'):
            instance.delete()
            return
        instance.is_archived = True
        if self._has_field(instance, 'updated_by'):
            instance.updated_by = self.request.user
        instance.save(update_fields=self._destroy_update_fields(instance))

    def _destroy_update_fields(self, instance):
        fields = ['is_archived']
        if self._has_field(instance, 'updated_by'):
            fields.append('updated_by')
        if self._has_field(instance, 'updated_at'):
            fields.append('updated_at')
        return fields


class SchoolScopedModelViewSet(SchoolScopedViewSetMixin, viewsets.ModelViewSet):
    """CRUD كامل داخل نطاق مدرسة واحدة."""


class SchoolScopedReadOnlyViewSet(SchoolScopedViewSetMixin, viewsets.ReadOnlyModelViewSet):
    """قراءة فقط — لا يتطلب write_permission."""
