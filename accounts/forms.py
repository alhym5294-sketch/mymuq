from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from .models import User


class CustomUserCreationForm(UserCreationForm):
    """نموذج إنشاء حساب متدرب"""
    error_messages = {
        'password_mismatch': 'كلمتا المرور غير متطابقتين',
    }
    
    full_name = forms.CharField(max_length=100, required=True, widget=forms.TextInput(attrs={
        'placeholder': 'الاسم الكامل',
        'class': 'input-field'
    }))
    age = forms.IntegerField(required=True, widget=forms.NumberInput(attrs={
        'placeholder': 'العمر',
        'class': 'input-field'
    }))
    weight = forms.DecimalField(max_digits=5, decimal_places=2, required=True, widget=forms.NumberInput(attrs={
        'placeholder': 'الوزن (كغم)',
        'class': 'input-field'
    }))
    height = forms.DecimalField(max_digits=5, decimal_places=2, required=True, widget=forms.NumberInput(attrs={
        'placeholder': 'الطول (سم)',
        'class': 'input-field'
    }))
    goal = forms.ChoiceField(choices=User.GOAL_CHOICES, required=True, widget=forms.Select(attrs={
        'class': 'input-field'
    }))
    workout_days_per_week = forms.IntegerField(required=True, widget=forms.NumberInput(attrs={
        'placeholder': 'عدد أيام التمرين بالأسبوع',
        'class': 'input-field'
    }))

    class Meta:
        model = User
        fields = ('username', 'full_name', 'age', 'weight', 'height', 'goal', 'workout_days_per_week', 'password1', 'password2')
        widgets = {
            'username': forms.TextInput(attrs={'placeholder': 'اسم المستخدم', 'class': 'input-field'}),
            'password1': forms.PasswordInput(attrs={'placeholder': 'كلمة المرور', 'class': 'input-field'}),
            'password2': forms.PasswordInput(attrs={'placeholder': 'تأكيد كلمة المرور', 'class': 'input-field'}),
        }
    
    def clean_weight(self):
        """التحقق من قيمة الوزن"""
        weight = self.cleaned_data.get('weight')
        if weight is None or weight == '':
            raise forms.ValidationError('يرجى إدخال الوزن')
        try:
            weight_val = float(weight)
            if weight_val <= 0 or weight_val > 300:
                raise forms.ValidationError('الوزن يجب أن يكون بين 1 و 300 كغم')
            return weight
        except (ValueError, TypeError):
            raise forms.ValidationError('يرجى إدخال رقم صحيح للوزن')
    
    def clean_height(self):
        """التحقق من قيمة الطول"""
        height = self.cleaned_data.get('height')
        if height is None or height == '':
            raise forms.ValidationError('يرجى إدخال الطول')
        try:
            height_val = float(height)
            if height_val <= 0 or height_val > 250:
                raise forms.ValidationError('الطول يجب أن يكون بين 1 و 250 سم')
            return height
        except (ValueError, TypeError):
            raise forms.ValidationError('يرجى إدخال رقم صحيح للطول')
    
    def clean_age(self):
        """التحقق من قيمة العمر"""
        age = self.cleaned_data.get('age')
        if age is None or age == '':
            raise forms.ValidationError('يرجى إدخال العمر')
        try:
            age_val = int(age)
            if age_val < 10 or age_val > 100:
                raise forms.ValidationError('العمر يجب أن يكون بين 10 و 100 سنة')
            return age
        except (ValueError, TypeError):
            raise forms.ValidationError('يرجى إدخال رقم صحيح للعمر')
    
    def clean_workout_days_per_week(self):
        """التحقق من عدد أيام التمرين"""
        days = self.cleaned_data.get('workout_days_per_week')
        if days is None or days == '':
            raise forms.ValidationError('يرجى إدخال عدد أيام التمرين')
        try:
            days_val = int(days)
            if days_val < 1 or days_val > 7:
                raise forms.ValidationError('عدد أيام التمرين يجب أن يكون بين 1 و 7')
            return days
        except (ValueError, TypeError):
            raise forms.ValidationError('يرجى إدخال رقم صحيح لأيام التمرين')


class CustomAuthenticationForm(AuthenticationForm):
    """نموذج تسجيل الدخول المخصص"""
    username = forms.CharField(widget=forms.TextInput(attrs={
        'placeholder': 'اسم المستخدم',
        'class': 'input-field'
    }))
    password = forms.CharField(widget=forms.PasswordInput(attrs={
        'placeholder': 'كلمة المرور',
        'class': 'input-field'
    }))
