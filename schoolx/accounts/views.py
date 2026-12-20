"""نقاط نهاية المصادقة والجلسة والصلاحيات والأدوار."""
import logging
from urllib.parse import quote

from django.conf import settings
from django.contrib.auth import update_session_auth_hash
from django.core.mail import send_mail
from django.middleware.csrf import get_token
from rest_framework import status, viewsets
from rest_framework.authentication import SessionAuthentication
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import AllowAny, IsAuthenticated, SAFE_METHODS
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.response import Response
from rest_framework.views import APIView

from schoolx.accounts.models import Membership, Role, User
from schoolx.accounts.password_reset import MAX_AGE_SECONDS, make_reset_token
from schoolx.accounts.serializers import (ChangePasswordSerializer, ForgotPasswordSerializer,
                                       LoginSerializer, MembershipSerializer,
                                       MembershipWriteSerializer, ResetPasswordSerializer,
                                       RoleSerializer, SchoolSwitchSerializer)
from schoolx.common.middleware import SCHOOL_SESSION_KEY, USER_SESSION_KEY
from schoolx.common.permissions import ALL_PERMISSION_CODES, HasScopedPermission
from schoolx.common.views import SchoolScopedModelViewSet

logger = logging.getLogger(__name__)


def set_active_school(request, school):
    """يحدّث الجلسة وطلب الجاري معاً — الوسيط قرأ المدرسة قبل تسجيل الدخول."""
    if school is None:
        request.session.pop(SCHOOL_SESSION_KEY, None)
    else:
        request.session[SCHOOL_SESSION_KEY] = school.pk
    request.school = school


def session_payload(request):
    """ما تحتاجه الواجهة لتبني القشرة والأدوار من الخادم لا من localStorage."""
    user = request.user
    school = getattr(request, 'school', None)
    memberships = (user.memberships.select_related('role', 'school')
                   .filter(is_active=True).order_by('school__name'))
    return {
        'user': {
            'id': user.pk,
            'email': user.email,
            'fullName': user.full_name,
            'isSuperuser': user.is_superuser,
        },
        'activeSchool': None if school is None else {
            'id': school.pk, 'code': school.code, 'name': school.name,
        },
        'memberships': MembershipSerializer(memberships, many=True).data,
        'permissions': sorted(user.permissions_in(school)) if school else [],
        'availablePermissions': list(ALL_PERMISSION_CODES),
    }


class EnsureCSRFMixin:
    """يمنح المتصفح قالب CSRF قبل أول طلب كتابة."""

    def _csrf(self, request):
        get_token(request)


class LoginCSRFSessionAuth(SessionAuthentication):
    """يفرض رمز CSRF على الطلبات المجهولة أيضاً.

    DRF يستدعي enforce_csrf فقط عندما توجد جلسة مستخدم، ووسم كل وجهاته
    بـ csrf_exempt، فيصبح POST /api/auth/login/ بلا حماية (login CSRF).
    هذه الفئة تُعيد الفحص قبل أي تحقق آخر.
    """

    def authenticate(self, request):
        self.enforce_csrf(request)
        return None


class LoginThrottle(ScopedRateThrottle):
    """يفصل الزوّار خلف بروكسي Railway برأس X-Forwarded-For.

    الافتراضي يقرأ REMOTE_ADDR، وفي الإنتاج هذا عنوان البروكسي نفسه: حدّ
    12/دقيقة كان يغلق بوابة الدخول على المدرسة كلها أو يُرفع حتى يفقد معناه.
    """

    def get_ident(self, request):
        if not settings.DEBUG:
            forwarded = request.META.get('HTTP_X_FORWARDED_FOR', '')
            if forwarded:
                return forwarded.split(',')[0].strip() or super().get_ident(request)
        return super().get_ident(request)


class CsrfTokenView(APIView):
    """GET /api/auth/csrf/ — يهيّئ cookie الـCSRF لصفحة الدخول الثابتة.

    الصفحات تُقدَّم كملفات HTML بلا قوالب، فلا يوجد ما يستدعي get_token قبل
    أول POST؛ هذه النقطة العامة هي ذلك الاستدعاء. الوصول لها لا يطلب جلسة.
    """

    permission_classes = [AllowAny]
    authentication_classes = [SessionAuthentication]

    def get(self, request):
        get_token(request)
        return Response({'detail': 'تم تهيئة رمز CSRF.'})


class SessionView(EnsureCSRFMixin, APIView):
    """GET /api/auth/session/ — حالة الجلسة الحالية، ويهيّئ cookie الـCSRF."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        self._csrf(request)
        return Response(session_payload(request))


class LoginView(EnsureCSRFMixin, APIView):
    """POST /api/auth/login/ — تحقق حقيقي من كلمة المرور على الخادم.

    SessionAuthentication مقصود هنا حتى لا يوسم الطلب بـ csrf_exempt: تسجيل
    الدخول بلا رمز CSRF مرفوض، فلا يُجبر زائر على جلسة يهيّئها مهاجم.
    """

    permission_classes = [AllowAny]
    authentication_classes = [LoginCSRFSessionAuth]
    throttle_classes = [LoginThrottle]
    throttle_scope = 'login'

    def post(self, request):
        serializer = LoginSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']
        # جلسة schoolx منفصلة: لا نستخدم django.contrib.auth.login لأن
        # AUTH_USER_MODEL في دلال يشير إلى auth.User لا إلى sx_accounts.User.
        request.session[USER_SESSION_KEY] = user.pk
        request.session.cycle_key()
        request.user = user  # الوسيط قرأ الجلسة قبل تسجيل الدخول
        membership = (user.memberships.filter(is_active=True)
                      .select_related('school').order_by('school__name').first())
        set_active_school(request, membership.school if membership else None)
        self._csrf(request)
        return Response(session_payload(request))


class LogoutView(APIView):
    """POST /api/auth/logout/ — تُنهى الجلسة وتُمسح بياناتها."""

    permission_classes = [IsAuthenticated]
    # SessionAuthentication يفرض CSRF على الطلبات غير الآمنة تلقائياً

    def post(self, request):
        # نُزيل مفتاح جلسة schoolx فقط — logout() الكامل كان سيمسح جلسة
        # مستخدم دلال (auth.User) المشتركة في نفس المتصفح.
        request.session.pop(USER_SESSION_KEY, None)
        request.session.pop(SCHOOL_SESSION_KEY, None)
        return Response({'detail': 'تم تسجيل الخروج.'}, status=status.HTTP_200_OK)


class ChangePasswordView(APIView):
    """POST /api/auth/change-password/ — تغيير ذاتي بكلمة مرور قديمة صحيحة.

    لا يوجد مسار استعادة كلمات مرور بالبريد، فغياب هذه النقطة كان يترك المستخدم
    عالقاً بكلمة مرور مؤقتة إلى الأبد. update_session_auth_hash تُبقي الجلسة
    الحالية صالحة بعد تغيير كلمة المرور بدل إسقاطها في منتصف الاستخدام.
    """

    permission_classes = [IsAuthenticated]
    authentication_classes = [SessionAuthentication]
    throttle_classes = [LoginThrottle]
    throttle_scope = 'password-change'

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        update_session_auth_hash(request, request.user)
        request.session.cycle_key()
        get_token(request)
        return Response({'detail': 'تم تحديث كلمة المرور.'})


class ForgotPasswordView(APIView):
    """POST /api/auth/forgot-password/ — يرسل رابط إعادة تعيين موقّعاً بالبريد.

    الرد واحد سواء وُجد البريد أو لا: كشف وجود الحساب يحوّل شاشة الاستعادة إلى
    قائمة تحقق للمهاجم. CSRF مفروض على الطلب المجهول كما في تسجيل الدخول.
    """

    permission_classes = [AllowAny]
    authentication_classes = [LoginCSRFSessionAuth]
    throttle_classes = [LoginThrottle]
    throttle_scope = 'password-reset'

    def post(self, request):
        serializer = ForgotPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data['email'].strip()
        user = User.objects.filter(email__iexact=email, is_active=True).first()
        if user is not None:
            self._send_link(request, user)
        get_token(request)
        return Response({'detail': 'إن كان هذا البريد مسجلاً في النظام فقد أُرسل إليه رابط إعادة التعيين.'})

    def _reset_origin(self, request):
        """الرابط يُبنى من إعداد النشر لا من رأس Host وحده — حتى لا يُرسل رابط مهاجم."""
        configured = getattr(settings, 'PASSWORD_RESET_BASE_URL', '') or ''
        if configured:
            return configured.rstrip('/')
        scheme = 'https' if request.is_secure() else 'http'
        return f'{scheme}://{request.get_host()}'

    def _send_link(self, request, user):
        token = make_reset_token(user)
        prefix = getattr(settings, 'SCHOOLX_URL_PREFIX', '/schoolx')
        link = f'{self._reset_origin(request)}{prefix}/reset-password.html?token={quote(token, safe="")}'
        minutes = max(1, MAX_AGE_SECONDS // 60)
        body = (f'طلب أحدٌ إعادة تعيين كلمة مرور حسابك في نظام إدارة المدارس.\n\n'
                f'افتح هذا الرابط خلال {minutes} دقيقة لتعيين كلمة مرور جديدة:\n{link}\n\n'
                f'إن لم تطلب إعادة التعيين تجاهل الرسالة ولن يتغيّر شيء في حسابك.')
        try:
            send_mail(subject='إعادة تعيين كلمة المرور — نظام إدارة المدارس',
                      message=body, from_email=settings.DEFAULT_FROM_EMAIL,
                      recipient_list=[user.email])
        except Exception:
            # لا يفشل الطلب ولا يتسرب السبب: عطل المزوّد لا يعني كشف حالة الحساب
            logger.error('تعذّر إرسال بريد إعادة تعيين كلمة المرور')


class ResetPasswordView(APIView):
    """POST /api/auth/reset-password/ — الرمز الموقّع هو ما يخوّل التغيير.

    لا جلسة ولا اسم مستخدم: من يملك الرمز وصلاحية البريد فقط يعيّن كلمة مرور،
    والرمز يسقط من نفسه بعد التغيير لأن بصمة كلمة المرور فيه تتقادم.
    """

    permission_classes = [AllowAny]
    authentication_classes = [LoginCSRFSessionAuth]
    throttle_classes = [LoginThrottle]
    throttle_scope = 'password-reset'

    def post(self, request):
        serializer = ResetPasswordSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        get_token(request)
        return Response({'detail': 'تم تعيين كلمة المرور الجديدة، يمكنك تسجيل الدخول الآن.'})


class SchoolSwitchView(APIView):
    """POST /api/auth/school/ — تبديل المدرسة النشطة بعد التحقق من الانتساب."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = SchoolSwitchSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        school = serializer.validated_data['school_id']
        set_active_school(request, school)
        return Response(session_payload(request))


class PermissionCatalogView(APIView):
    """GET /api/auth/permissions/ — قائمة الرموز التي تظهر في شاشة الأدوار."""

    permission_classes = [HasScopedPermission]
    read_permission = 'roles.view'

    def get(self, request):
        return Response({'permissions': ALL_PERMISSION_CODES})


class RoleViewSet(viewsets.ModelViewSet):
    """الأدوار قالب صلاحيات على مستوى المنصة؛ الانتساب هو ما يربطها بالمدرسة.

    القراءة داخل المدرسة تتطلب roles.view، أما الكتابة فمحجوبة للمدير العام:
    تعديل دور واحد يمسّ كل المدارس التي تنتسب إليه، ولا عمود school في Role.
    """

    queryset = Role.objects.all()
    serializer_class = RoleSerializer
    permission_classes = [HasScopedPermission]
    read_permission = 'roles.view'
    write_permission = 'roles.manage'

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        if request.method in SAFE_METHODS:
            return
        if not request.user.is_superuser:
            raise PermissionDenied('تعديل قوالب الأدوار محجوب لمدير العام على مستوى المنصة.')

    def perform_destroy(self, instance):
        """لا يُمحى دور له انتسابات قائمة — يُعطَّل حمايةً للسجلات."""
        if instance.memberships.filter(is_active=True).exists():
            instance.is_active = False
            instance.save(update_fields=['is_active'])
            return
        from django.db.models import ProtectedError

        try:
            instance.delete()
        except ProtectedError:
            # انتساب حُدّث بالتزامن بعد الفحص: التعطيل بديل آمن لا يكسر المسار
            instance.is_active = False
            instance.save(update_fields=['is_active'])


class MembershipViewSet(SchoolScopedModelViewSet):
    """إدارة انتسابات المدرسة الحالية — تحتاج users.manage للكتابة."""

    queryset = Membership.objects.select_related('user', 'role', 'school', 'staff_profile')
    read_permission = 'users.view'
    write_permission = 'users.manage'
    exclude_archived = False

    def get_queryset(self):
        # الانتسابات المنهية تبقى للتدقيق لكنها لا تُعرض في قائمة الإدارة
        return Membership.objects.filter(school=self.request.school, is_active=True).select_related(
            'user', 'role', 'school', 'staff_profile').order_by('user__full_name', 'pk')

    def perform_destroy(self, instance):
        """المستخدم لا يملك is_archived — الإنهاء يُعطَّل الانتساب ولا يمحو سجل التفويض."""
        instance.is_active = False
        instance.save(update_fields=['is_active'])

    def get_serializer_class(self):
        if self.action in ('create', 'update', 'partial_update'):
            return MembershipWriteSerializer
        return MembershipSerializer
