from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend

from .models import User as AccountsUser

AuthUser = get_user_model()


class AccountsUserBackend(ModelBackend):
    """باكند مصادقة ثانٍ لنظام accounts.User الموازي.

    حسابات accounts.User (النوادي/المدربون/المتدربون) لا توجد في
    auth_user， ModelBackend لا يجدها. هذا الباكند يتحقق من
    كلمة مرور حساب accounts.User ويعيد نفس الكائن — فكل الـ FKs
    التي تشير إلى accounts.User وrequest.user.account_type تعمل
    بشكل صحيح، وتُخزَّن جلسة المستخدم بمفتاح accounts_user.id
    ويُسترجع عبر get_user().
    """

    def authenticate(self, request, username=None, password=None, **kwargs):
        if username is None:
            username = kwargs.get(AuthUser.USERNAME_FIELD)
        if not username or password is None:
            return None
        try:
            acct = AccountsUser.objects.get(username=username)
        except AccountsUser.DoesNotExist:
            return None
        if not acct.is_active or not acct.check_password(password):
            return None
        return acct

    def get_user(self, user_id):
        try:
            return AccountsUser.objects.get(pk=user_id)
        except (AccountsUser.DoesNotExist, ValueError, TypeError):
            return None
