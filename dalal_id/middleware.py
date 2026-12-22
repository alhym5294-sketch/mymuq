"""جسر SSO بين جلسة MUQANO المركزية (auth.User) وأنظمة الجلسات المنفصلة.

- schoolx: يملأ session['sx_user_id'] من حساب sx_accounts.User المطابق
  بالبريد/اسم المستخدم عند غيابه — دون إنشاء حسابات مكررة.
- باقي الأنظمة على auth.User تتشارك الجلسة أصلاً.
"""
from django.utils.deprecation import MiddlewareMixin


class DalalSSOBridgeMiddleware(MiddlewareMixin):
    """يربط جلسة المشروع المنفصلة بجلسة دلال عند توفرها."""

    # بادئات مسارات المشاريع ذات الجلسات المنفصلة
    SX_PREFIXES = ('/schoolx/',)

    def process_request(self, request):
        user = getattr(request, 'user', None)
        if not user or not user.is_authenticated:
            return None

        path = request.path
        for prefix in self.SX_PREFIXES:
            if path.startswith(prefix):
                self._bridge_schoolx(request, user)
                break
        return None

    def _bridge_schoolx(self, request, user):
        if request.session.get('sx_user_id'):
            return
        try:
            from schoolx.accounts.models import User as SXUser
        except Exception:
            return
        sx_user = None
        email = (getattr(user, 'email', '') or '').strip()
        if email:
            sx_user = SXUser.objects.filter(email__iexact=email).first()
        if sx_user is None:
            sx_user = SXUser.objects.filter(username=user.username).first()
        if sx_user is not None:
            request.session['sx_user_id'] = sx_user.pk
            request.session.modified = True
