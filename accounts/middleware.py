from .models import User as AccountsUser


class AccountsProfileMiddleware:
    """يزوّد request.user (auth.User) بخصائص حساب accounts.User المطابق.

    المشروع يستخدم نظامي مستخدمين: auth.User (AUTH_USER_MODEL) و
    accounts.User (الذي يحمل account_type/gym/etc). هذا الميدل وير
    ينسخ حقول accounts.User الإضافية onto request.user لكل طلب حتى
    تعمل فحوصات request.user.account_type في كل application's views
    دون تعديل مئات المواضع.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = request.user
        # إذا كان request.user نفسه حساب accounts.User فلا حاجة لنسخ شيء
        if user.is_authenticated and not isinstance(user, AccountsUser):
            # request.user هو SimpleLazyObject — نعدّل الكائن المغلّف مباشرة
            real_user = getattr(user, '_wrapped', user)
            try:
                acct = AccountsUser.objects.get(username=real_user.username)
            except AccountsUser.DoesNotExist:
                acct = None
            if acct is not None:
                auth_fields = {f.name for f in real_user._meta.fields}
                for f in AccountsUser._meta.fields:
                    if f.name in auth_fields or f.name in ('password', 'last_login'):
                        continue
                    try:
                        setattr(real_user, f.name, getattr(acct, f.name))
                    except Exception:
                        pass
        return self.get_response(request)
