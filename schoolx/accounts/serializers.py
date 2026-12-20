"""مسلسّلات المصادقة والانتساب."""
from django.contrib.auth import authenticate
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from schoolx.accounts.models import Membership, Role, User
from schoolx.accounts.password_reset import user_from_reset_token
from schoolx.common.permissions import ALL_PERMISSION_CODES
from schoolx.schools.models import School


class SchoolBriefSerializer(serializers.ModelSerializer):
    class Meta:
        model = School
        fields = ('id', 'code', 'name', 'governorate')


class MembershipSerializer(serializers.ModelSerializer):
    school = SchoolBriefSerializer(read_only=True)
    role_code = serializers.CharField(source='role.code', read_only=True)
    role_name = serializers.CharField(source='role.name', read_only=True)
    permissions = serializers.SerializerMethodField()

    class Meta:
        model = Membership
        fields = ('id', 'school', 'role_code', 'role_name', 'permissions', 'is_active')

    def get_permissions(self, membership):
        return sorted(membership.role.permission_codes())


class RoleSerializer(serializers.ModelSerializer):
    """قالب صلاحيات على مستوى المنصة — الرموز مقيدة بالكتالوج المعروف."""

    class Meta:
        model = Role
        fields = ('id', 'code', 'name', 'description', 'permissions', 'is_active')
        read_only_fields = ('id',)

    def validate_permissions(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError('الصلاحيات قائمة رموز نصية.')
        catalog = set(ALL_PERMISSION_CODES)
        unknown = [code for code in value if not isinstance(code, str) or code not in catalog]
        if unknown:
            raise serializers.ValidationError(f'رموز صلاحيات غير معروفة: {", ".join(map(str, unknown))}')
        return sorted(set(value))


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id', 'email', 'full_name', 'phone', 'is_active', 'is_staff', 'date_joined')
        read_only_fields = fields


class MembershipWriteSerializer(serializers.ModelSerializer):
    """إسناد مستخدم إلى مدرسة ودور — التحقق من الانتساب على الخادم لا في الواجهة."""

    class Meta:
        model = Membership
        fields = ('id', 'user', 'school', 'role', 'staff_profile', 'is_active')
        read_only_fields = ('id', 'school')

    def validate_user(self, value):
        if not value.is_active:
            raise serializers.ValidationError('هذا الحساب معطّل.')
        return value

    def validate_role(self, value):
        if not value.is_active:
            raise serializers.ValidationError('هذا الدور معطّل.')
        return value

    def validate_staff_profile(self, value):
        school = self.context['request'].school
        if value and value.school_id != school.pk:
            raise serializers.ValidationError('الملف الوظيفي لا يتبع المدرسة الحالية.')
        return value

    def validate(self, attrs):
        user = attrs.get('user') or getattr(self.instance, 'user', None)
        if user is None:
            return attrs
        request = self.context['request']
        school = self.context['request'].school
        # 1) لا يمسّ أحد انتسابه بيده: لو جاز ذلك لرفع مديرُ مستخدمٍ دورَه
        #    إلى آخر يمنحه users.manage/roles.manage بنفسه — تصعيد كامل.
        if not request.user.is_superuser and user.pk == request.user.pk:
            raise serializers.ValidationError(
                {'user': 'لا تُعدَّل انتسابك لنفسك — أنشئ الانتساب مستخدمٌ آخر يملك users.manage.'})
        # 2) لا يمنح أحدٌ دوراً يتضمّن رموزاً لا يملكها هو نفسه في هذه المدرسة:
        #    التوكيط الصلاحيات يصعد إلى مانحها، فلا يعبر حدودها.
        role = attrs.get('role')
        if role is not None and not request.user.is_superuser:
            granted = role.permission_codes()
            missing = sorted(granted - set(request.user.permissions_in(school)))
            if missing:
                raise serializers.ValidationError(
                    {'role': f'الدور يمنح رموزاً لا تملكها: {", ".join(missing)}.'})
        existing = Membership.objects.filter(user=user, school=school).exclude(
            pk=getattr(self.instance, 'pk', None)).first()
        if existing is not None and existing.is_active:
            raise serializers.ValidationError({'user': 'لهذا المستخدم انتساب قائم في هذه المدرسة.'})
        if existing is not None and self.instance is None:
            # انتساب مُنهى سابقاً: يُعاد تفعيله بنفس السطر بدل صدام القيد الفريد
            attrs['_reactivate'] = existing
        attrs['school'] = school
        return attrs

    def create(self, validated_data):
        reactivated = validated_data.pop('_reactivate', None)
        if reactivated is not None:
            for field in ('role', 'staff_profile'):
                if field in validated_data:
                    setattr(reactivated, field, validated_data[field])
            reactivated.is_active = True
            reactivated.save(update_fields=['role', 'staff_profile', 'is_active', 'updated_at'])
            return reactivated
        return super().create(validated_data)


class LoginSerializer(serializers.Serializer):
    """التحقق الحقيقي على الخادم — لا كلمة مرور تُقارَن في JavaScript."""

    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, style={'input_type': 'password'})

    def validate(self, attrs):
        user = authenticate(request=self.context.get('request'),
                            email=attrs['email'], password=attrs['password'])
        if user is None:
            raise serializers.ValidationError({'detail': 'بيانات الدخول غير صحيحة.'})
        if not user.is_active:
            raise serializers.ValidationError({'detail': 'هذا الحساب معطّل.'})
        attrs['user'] = user
        return attrs


class ChangePasswordSerializer(serializers.Serializer):
    """تغيير كلمة المرور الذاتية — التحقق من القديمة على الخادم قبل الجديدة."""

    old_password = serializers.CharField(write_only=True, style={'input_type': 'password'})
    new_password = serializers.CharField(write_only=True, style={'input_type': 'password'})

    def validate_old_password(self, value):
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError('كلمة المرور الحالية غير صحيحة.')
        return value

    def validate_new_password(self, value):
        from django.contrib.auth.password_validation import validate_password
        from django.core.exceptions import ValidationError as DjangoValidationError

        user = self.context['request'].user
        if user.check_password(value):
            raise serializers.ValidationError('كلمة المرور الجديدة مطابقة للحالية.')
        try:
            validate_password(value, user=user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(list(exc.messages))
        return value

    def save(self, **kwargs):
        user = self.context['request'].user
        user.set_password(self.validated_data['new_password'])
        user.save(update_fields=['password'])
        return user


class ForgotPasswordSerializer(serializers.Serializer):
    """طلب رابط الاستعادة — البريد وحده، والبحث عن الحساب في الواجهة لا هنا.

    لو رفض المسلسل بريداً غير موجود لعرف المهاجم أي حسابات مسجّلة؛ الرفض
    الموحّد «إن وُجد الحساب أُُرسل الرابط» يبقى للـview.
    """

    email = serializers.EmailField()


class ResetPasswordSerializer(serializers.Serializer):
    """إعادة التعيين بالرمز — التحقق من الرمز وصلاحيته على الخادم."""

    token = serializers.CharField()
    new_password = serializers.CharField(write_only=True, style={'input_type': 'password'})

    def validate(self, attrs):
        from django.contrib.auth.password_validation import validate_password

        user = user_from_reset_token(attrs['token'])
        if user is None:
            raise serializers.ValidationError({'token': 'رابط إعادة التعيين غير صالح أو منتهي الصلاحية.'})
        value = attrs['new_password']
        if user.check_password(value):
            raise serializers.ValidationError({'new_password': 'كلمة المرور الجديدة مطابقة للحالية.'})
        try:
            validate_password(value, user=user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({'new_password': list(exc.messages)})
        attrs['user'] = user
        return attrs

    def save(self, **kwargs):
        user = self.validated_data['user']
        user.set_password(self.validated_data['new_password'])
        user.save(update_fields=['password'])
        return user


class SchoolSwitchSerializer(serializers.Serializer):
    school_id = serializers.IntegerField()

    def validate_school_id(self, value):
        """يُرجع كائن المدرسة بعد التحقق من الانتساب — لا معرّفاً يقبله العميل."""
        school = School.objects.filter(pk=value).first()
        if school is None:
            raise serializers.ValidationError('المدرسة غير موجودة.')
        user = self.context['request'].user
        if not user.is_superuser and not user.memberships.filter(school=school, is_active=True).exists():
            raise serializers.ValidationError('لا انتساب نشط لك في هذه المدرسة.')
        return school
