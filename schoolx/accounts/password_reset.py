"""رموز استعادة كلمة المرور — موقّعة بلا جدول جديد في قاعدة البيانات.

الاختيار: توقيع Django (SaltedHMAC) بدل نموذج Token. لا يضيف هجرة ولا جدولاً،
والصلاحية تُضبط بـ max_age. الإبطال بعد الاستعمال يأتي من بصمة كلمة المرور:
الرمز يحمل بصمة الـhash الحالي، وتغيير كلمة المرور يُغيّر البصمة فيسقط الرمز.
"""
import hashlib

from django.contrib.auth import get_user_model
from django.core import signing

SALT = 'sx_accounts.password-reset'
MAX_AGE_SECONDS = 30 * 60


def _fingerprint(user):
    return hashlib.sha256(user.password.encode('utf-8')).hexdigest()[:16]


def make_reset_token(user):
    return signing.dumps({'uid': user.pk, 'pwd': _fingerprint(user)}, salt=SALT)


def user_from_reset_token(token):
    """يُرجع المستخدم أو None — بلا تفصيل يقول لماذا فشل، فلا كشف لبريد موجود."""
    try:
        payload = signing.loads(token, salt=SALT, max_age=MAX_AGE_SECONDS)
    except signing.BadSignature:
        return None
    user = get_user_model().objects.filter(pk=payload.get('uid')).first()
    if user is None or not user.is_active:
        return None
    if _fingerprint(user) != payload.get('pwd'):
        return None
    return user
