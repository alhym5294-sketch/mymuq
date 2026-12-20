"""وسيط المدرسة النشطة — يحدد نطاق بيانات كل طلب على الخادم."""
from django.conf import settings
from django.contrib.auth.models import AnonymousUser
from django.utils.deprecation import MiddlewareMixin

SCHOOL_SESSION_KEY = 'active_school_id'
# مفتاح جلسة منفصل عن جلسة django.contrib.auth: نظام المدارس (schoolx)
# له نموذجه الخاص sx_accounts.User، فلا يمكنه استخدام مفاتيح جلسة
# AUTH_USER_MODEL في مشروع دلال الموحّد.
USER_SESSION_KEY = 'sx_user_id'


def schoolx_prefix():
    return getattr(settings, 'SCHOOLX_URL_PREFIX', '/schoolx')


class SchoolxUserMiddleware(MiddlewareMixin):
    """يحمّل مستخدم schoolx من جلسته الخاصة داخل بادئة /schoolx/ فقط.

    خارج البادئة يبقى request.user هو مستخدم مشروع دلال (auth.User)، فلا
    يتداخل النظامان. داخل البادئة تستبدل request.user بمستخدم المدرسة حتى
    تعمل صلاحيات DRF وقرارات الصفحات على الهوية الصحيحة.
    """

    def process_request(self, request):
        if not request.path.startswith(schoolx_prefix()):
            return
        user_id = request.session.get(USER_SESSION_KEY)
        if not user_id:
            request.user = AnonymousUser()
            return
        from schoolx.accounts.models import User
        request.user = User.objects.filter(pk=user_id).first() or AnonymousUser()


class SchoolContextMiddleware(MiddlewareMixin):
    """يضع request.school من الجلسة بعد التحقق من الانتساب، فلا يُقبل معرّف مُرسل من المتصفح.

    الشريط الجانبي يظل يعمل بلا مدرسة مختارة (صفحة اختيار المدرسة)، لكن كل
    نقطة نهاية بيانات ترفض الطلب حين تكون request.school=None.
    """

    def process_request(self, request):
        request.school = None
        if not request.path.startswith(schoolx_prefix()):
            return
        from schoolx.schools.models import School

        user = getattr(request, 'user', None)
        if not (user and user.is_authenticated):
            request.session.pop(SCHOOL_SESSION_KEY, None)
            return

        active_id = request.session.get(SCHOOL_SESSION_KEY)
        if active_id:
            school = School.objects.filter(pk=active_id).first()
            if school and self._can_access(request, school):
                request.school = school
                return

        membership = (user.memberships.filter(is_active=True)
                      .select_related('school').order_by('school__name').first())
        if membership:
            request.school = membership.school
            request.session[SCHOOL_SESSION_KEY] = membership.school.pk
        else:
            request.session.pop(SCHOOL_SESSION_KEY, None)

    @staticmethod
    def _can_access(request, school):
        user = request.user
        if user.is_superuser:
            return True
        return user.memberships.filter(school=school, is_active=True).exists()
