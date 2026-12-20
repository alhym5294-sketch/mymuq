"""صلاحيات على مستوى الخادم — إخفاء الأزرار في المتصفح لا يُعتبر تحكّماً."""
from rest_framework.permissions import SAFE_METHODS, BasePermission
from rest_framework.exceptions import PermissionDenied, AuthenticationFailed


# البادئة = الوحدة، النهاية: view للاطلاع / manage للكتابة. تُخزَّن في Role.permissions
PERMISSION_CATALOG = {
    'students': ('view', 'manage'),
    'admissions': ('view', 'manage'),
    'academic': ('view', 'manage'),
    'attendance': ('view', 'manage'),
    'grades': ('view', 'manage'),
    'hr': ('view', 'manage'),
    'finance': ('view', 'manage'),
    'health': ('view', 'manage'),
    'behavior': ('view', 'manage'),
    'library': ('view', 'manage'),
    'transport': ('view', 'manage'),
    'cafeteria': ('view', 'manage'),
    'facilities': ('view', 'manage'),
    'inventory': ('view', 'manage'),
    'comms': ('view', 'manage'),
    'reports': ('view', 'manage'),
    'users': ('view', 'manage'),
    'roles': ('view', 'manage'),
    'schools': ('view', 'manage'),
    'settings': ('view', 'manage'),
}

ALL_PERMISSION_CODES = sorted(
    f'{module}.{action}' for module, actions in PERMISSION_CATALOG.items() for action in actions
)


def has_school_access(user, school):
    """لا يصل أحد إلى بيانات مدرسة بلا انتساب نشط فيها (المدير العام يستثنى superuser)."""
    if not (user and user.is_authenticated):
        return False
    if user.is_superuser:
        return True
    return user.memberships.filter(school=school, is_active=True).exists()


class IsSuperUserPermission(BasePermission):
    """لمنشئ المدرسة والحذف النهائي — لا يملكهما إلا المدير العام."""

    message = 'هذا الإجراء محجوب لمدير العام على مستوى المنصة.'

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_superuser)


class HasScopedPermission(BasePermission):
    """يتحقق من انتساب المستخدم للمدرسة النشطة ثم من رمز الصلاحية المطلوبة."""

    message = 'لا تملك صلاحية لهذا الإجراء في المدرسة الحالية.'

    def has_permission(self, request, view):
        user = request.user
        if not (user and user.is_authenticated):
            raise AuthenticationFailed('يجب تسجيل الدخول أولاً.')

        school = getattr(request, 'school', None)
        if school is None:
            raise PermissionDenied('لم تُحدَّد مدرسة نشطة لهذا المستخدم.')

        if not has_school_access(user, school):
            raise PermissionDenied('لا انتساب نشط لك في هذه المدرسة.')

        reading = request.method in SAFE_METHODS
        required = getattr(view, 'read_permission' if reading else 'write_permission', None)
        if not required:
            # الفشل المغلق على القراءات والكتابات معاً: نقطة نهاية بلا رمز مُعلَن
            # خطأٌ برمجي، وتجاهله كان يفتح القراءة على أي منتسب بأي صلاحية.
            raise PermissionDenied(
                'نقطة النهاية هذه لا تملك رمز صلاحية للكتابة.' if not reading
                else 'نقطة النهاية هذه لا تملك رمز صلاحية للاطلاع.')
        if not user.can(school, required):
            raise PermissionDenied(self.message)
        return True
