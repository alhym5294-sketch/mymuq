"""
Simple views for dalal project
No model imports to avoid all issues
"""
from django.shortcuts import render, redirect
from django.contrib import messages

def home(request):
    """الصفحة الرئيسية"""
    return render(request, 'properties/home.html', {})

def about_page(request):
    """صفحة من نحن"""
    return render(request, 'properties/about.html', {})

def contact_page(request):
    """صفحة تواصل معنا"""
    from django import forms

    class ContactForm(forms.Form):
        name = forms.CharField(max_length=100, label='الاسم', required=True)
        email = forms.EmailField(label='البريد الإلكتروني', required=True)
        phone = forms.CharField(max_length=20, label='رقم الهاتف', required=False)
        message = forms.CharField(widget=forms.Textarea, label='الرسالة', required=True)

    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            # Temporarily disabled database save
            # Will be re-enabled when properties app is restored
            messages.success(request, 'تم إرسال رسالتك بنجاح! سنتواصل معك قريباً.')
            return redirect('contact')
    else:
        form = ContactForm()

    return render(request, 'properties/contact.html', {'form': form})

def settings_page(request):
    """صفحة الإعدادات"""
    return render(request, 'properties/settings.html')

def explore(request):
    """صفحة الاستكشاف"""
    return render(request, 'properties/explore.html', {'properties': []})

def interactive_map_view(request):
    """صفحة الخريطة التفاعلية"""
    return render(request, 'properties/interactive_map.html', {})

def dashboard(request):
    """لوحة التحكم"""
    if not request.user.is_authenticated:
        return redirect('/login/')
    return render(request, 'properties/dashboard.html', {})

def property_detail(request, slug):
    """تفاصيل العقار"""
    return render(request, 'properties/property_detail.html', {'property': None})

def property_detail_legacy(request, property_id):
    """تفاصيل العقار (قديم)"""
    return render(request, 'properties/property_detail.html', {'property': None})

def category_inside_iraq(request):
    """عقارات داخل العراق"""
    return render(request, 'properties/category_inside_iraq.html', {'properties': []})

def category_outside_iraq(request):
    """عقارات خارج العراق"""
    return render(request, 'properties/category_outside_iraq.html', {'properties': []})

def category_hotels(request):
    """الفنادق"""
    return render(request, 'properties/category_hotels.html', {'properties': []})

def category_resorts(request):
    """المنتجعات"""
    return render(request, 'properties/category_resorts.html', {'properties': []})

def category_hotels_outside(request):
    """فنادق خارج العراق"""
    return render(request, 'properties/category_hotels_outside.html', {'properties': []})

def travel_companies(request):
    """شركات السياحة"""
    return render(request, 'properties/travel_companies.html', {'companies': []})

def travel_packages(request):
    """باقات السفر"""
    return render(request, 'properties/travel_packages.html', {'packages': []})

def jobs(request):
    """الوظائف"""
    return render(request, 'properties/jobs.html', {'jobs': []})

def job_post(request):
    """نشر وظيفة"""
    return render(request, 'properties/job_post.html')

def job_apply(request, slug):
    """التقدم للوظيفة"""
    return render(request, 'properties/job_apply.html', {'slug': slug})

def job_detail_slug(request, slug):
    """تفاصيل الوظيفة"""
    return render(request, 'properties/job_detail.html', {'job': None})

def login_page(request):
    """صفحة تسجيل الدخول"""
    return render(request, 'properties/login.html')

def logout_page(request):
    """صفحة تسجيل الخروج"""
    from django.contrib.auth import logout as auth_logout
    auth_logout(request)
    return redirect('/')

def channels_list_legacy(request):
    """قائمة القنوات القديمة"""
    return render(request, 'properties/channels_list.html', {'channels': []})

def channels_list(request):
    """قائمة القنوات"""
    return render(request, 'properties/channels_list.html', {'channels': []})

def channel_detail_view(request, slug):
    """تفاصيل القناة"""
    return render(request, 'properties/channel_detail.html', {'channel': None})

def broker_channel_detail(request, channel_id):
    """تفاصيل قناة الدلال"""
    return render(request, 'properties/broker_channel_detail.html', {'channel': None})

def admin_panel(request):
    """لوحة تحكم الإدارة"""
    if not request.user.is_staff:
        return redirect('/')
    return render(request, 'properties/admin_panel.html')

def admin_users_list(request):
    """قائمة المستخدمين للإدارة"""
    if not request.user.is_staff:
        return redirect('/')
    return render(request, 'properties/admin_users_list.html', {'users': []})

def admin_properties_list(request):
    """قائمة العقارات للإدارة"""
    if not request.user.is_staff:
        return redirect('/')
    return render(request, 'properties/admin_properties_list.html', {'properties': []})

def chat_view(request):
    """صفحة المحادثة"""
    return render(request, 'properties/chat.html')

def user_messages(request):
    """قائمة المحادثات"""
    if not request.user.is_authenticated:
        return redirect('/login/')
    return render(request, 'properties/conversations_list.html', {'conversations': []})

def conversation_detail(request, conversation_id):
    """تفاصيل المحادثة"""
    if not request.user.is_authenticated:
        return redirect('/login/')
    return render(request, 'properties/conversation_detail.html', {'conversation': None})

def start_conversation(request, user_id):
    """بدء محادثة"""
    if not request.user.is_authenticated:
        return redirect('/login/')
    return redirect('/messages/')

def public_service_advertisements(request):
    """إعلانات الخدمات"""
    return render(request, 'properties/service_advertisements.html', {'ads': []})

def submit_report(request):
    """تقديم بلاغ"""
    return render(request, 'properties/submit_report.html')

def smart_assistant(request):
    """المساعد الذكي"""
    return render(request, 'properties/smart_assistant.html')

def property_detail_legacy(request, property_id):
    """تفاصيل العقار (قديم)"""
    return render(request, 'properties/property_detail.html', {'property': None})
