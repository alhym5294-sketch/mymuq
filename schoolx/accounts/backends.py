"""مصادقة مستخدمي schoolx (sx_accounts.User) — منفصلة عن auth.User في دلال."""
from django.contrib.auth.backends import ModelBackend

from schoolx.accounts.models import User


class SchoolxBackend(ModelBackend):
    """يقبل فقط معامل email= — لا يتداخل مع تسجيل دخول auth.User في دلال.

    Django's authenticate() في منازع دلال يمرر username=، بينما واجهة
    المدارس ترسل email= فقط، لذا هذا الشرط يعزل النظامين تماماً.
    """

    def authenticate(self, request, username=None, password=None, **kwargs):
        email = kwargs.get('email')
        if not email or password is None:
            return None
        try:
            user = User._default_manager.get_by_natural_key(email)
        except User.DoesNotExist:
            return None
        if user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None

    def get_user(self, user_id):
        try:
            return User._default_manager.get(pk=user_id)
        except User.DoesNotExist:
            return None
