"""
Minimal views for dalal project
Only essential views to avoid import issues
"""
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages

def home(request):
    """الصفحة الرئيسية"""
    try:
        from .models import SiteSettings
        site_settings = SiteSettings.objects.first()
    except Exception:
        site_settings = None
    return render(request, 'properties/home.html', {'site_settings': site_settings})

def about_page(request):
    """صفحة من نحن"""
    try:
        from .models import SiteSettings
        site_settings = SiteSettings.objects.first()
    except Exception:
        site_settings = None
    return render(request, 'properties/about.html', {'site_settings': site_settings})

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
            from .models import SupportMessage
            SupportMessage.objects.create(
                user=request.user if request.user.is_authenticated else None,
                message_type='inquiry',
                subject=f"رسالة من {form.cleaned_data['name']}",
                content=f"""
الاسم: {form.cleaned_data['name']}
البريد: {form.cleaned_data['email']}
الهاتف: {form.cleaned_data.get('phone', 'غير متوفر')}

الرسالة:
{form.cleaned_data['message']}
                """.strip(),
                status='pending',
                priority='medium'
            )
            messages.success(request, 'تم إرسال رسالتك بنجاح! سنتواصل معك قريباً.')
            return redirect('contact')
    else:
        form = ContactForm()

    try:
        from .models import SiteSettings
        site_settings = SiteSettings.objects.first()
    except Exception:
        site_settings = None

    return render(request, 'properties/contact.html', {
        'site_settings': site_settings,
        'form': form
    })

def settings_page(request):
    """صفحة الإعدادات"""
    return render(request, 'properties/settings.html')

def explore(request):
    """صفحة الاستكشاف"""
    try:
        from .models import Property
        properties = Property.objects.filter(status='published')[:12]
    except Exception:
        properties = []
    return render(request, 'properties/explore.html', {'properties': properties})

def interactive_map_view(request):
    """صفحة الخريطة التفاعلية"""
    return render(request, 'properties/interactive_map.html', {})

def property_detail(request, slug):
    """تفاصيل العقار"""
    try:
        from .models import Property
        property = get_object_or_404(Property, slug=slug)
    except Exception:
        property = None
    return render(request, 'properties/property_detail.html', {'property': property})

def category_inside_iraq(request):
    """عقارات داخل العراق"""
    try:
        from .models import Property
        properties = Property.objects.filter(type='inside_iraq', status='published')
    except Exception:
        properties = []
    return render(request, 'properties/category_inside_iraq.html', {'properties': properties})

def category_outside_iraq(request):
    """عقارات خارج العراق"""
    try:
        from .models import Property
        properties = Property.objects.filter(type='outside_iraq', status='published')
    except Exception:
        properties = []
    return render(request, 'properties/category_outside_iraq.html', {'properties': properties})

def category_hotels(request):
    """الفنادق"""
    try:
        from .models import Property
        properties = Property.objects.filter(type='hotel', status='published')
    except Exception:
        properties = []
    return render(request, 'properties/category_hotels.html', {'properties': properties})

def category_resorts(request):
    """المنتجعات"""
    try:
        from .models import Property
        properties = Property.objects.filter(type='resort', status='published')
    except Exception:
        properties = []
    return render(request, 'properties/category_resorts.html', {'properties': properties})

def category_hotels_outside(request):
    """فنادق خارج العراق"""
    try:
        from .models import Property
        properties = Property.objects.filter(type='hotel_outside', status='published')
    except Exception:
        properties = []
    return render(request, 'properties/category_hotels_outside.html', {'properties': properties})

def travel_companies(request):
    """شركات السياحة"""
    try:
        from .models import TravelCompany
        companies = TravelCompany.objects.all()
    except Exception:
        companies = []
    return render(request, 'properties/travel_companies.html', {'companies': companies})

def travel_packages(request):
    """باقات السفر"""
    try:
        from .models import TravelPackage
        packages = TravelPackage.objects.all()
    except Exception:
        packages = []
    return render(request, 'properties/travel_packages.html', {'packages': packages})

def jobs(request):
    """الوظائف"""
    try:
        from .models import Job
        jobs = Job.objects.all()
    except Exception:
        jobs = []
    return render(request, 'properties/jobs.html', {'jobs': jobs})

def job_post(request):
    """نشر وظيفة"""
    return render(request, 'properties/job_post.html')

def job_apply(request, slug):
    """التقدم للوظيفة"""
    return render(request, 'properties/job_apply.html', {'slug': slug})

def job_detail_slug(request, slug):
    """تفاصيل الوظيفة"""
    try:
        from .models import Job
        job = get_object_or_404(Job, slug=slug)
    except Exception:
        job = None
    return render(request, 'properties/job_detail.html', {'job': job})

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
    try:
        from .models import BrokerChannel
        channels = BrokerChannel.objects.all()
    except Exception:
        channels = []
    return render(request, 'properties/channels_list.html', {'channels': channels})

def channels_list(request):
    """قائمة القنوات"""
    return channels_list_legacy(request)

def channel_detail_view(request, slug):
    """تفاصيل القناة"""
    try:
        from .models import BrokerChannel
        channel = get_object_or_404(BrokerChannel, slug=slug)
    except Exception:
        channel = None
    return render(request, 'properties/channel_detail.html', {'channel': channel})

def broker_channel_detail(request, channel_id):
    """تفاصيل قناة الدلال"""
    try:
        from .models import BrokerChannel
        channel = get_object_or_404(BrokerChannel, id=channel_id)
    except Exception:
        channel = None
    return render(request, 'properties/broker_channel_detail.html', {'channel': channel})

def admin_panel(request):
    """لوحة تحكم الإدارة"""
    if not request.user.is_staff:
        return redirect('/')
    return render(request, 'properties/admin_panel.html')

def admin_users_list(request):
    """قائمة المستخدمين للإدارة"""
    if not request.user.is_staff:
        return redirect('/')
    try:
        from django.contrib.auth.models import User
        users = User.objects.all()
    except Exception:
        users = []
    return render(request, 'properties/admin_users_list.html', {'users': users})

def admin_properties_list(request):
    """قائمة العقارات للإدارة"""
    if not request.user.is_staff:
        return redirect('/')
    try:
        from .models import Property
        properties = Property.objects.all()
    except Exception:
        properties = []
    return render(request, 'properties/admin_properties_list.html', {'properties': properties})

def chat_view(request):
    """صفحة المحادثة"""
    return render(request, 'properties/chat.html')

def user_messages(request):
    """قائمة المحادثات"""
    if not request.user.is_authenticated:
        return redirect('/login/')
    try:
        from .models import Conversation
        conversations = Conversation.objects.filter(participants=request.user)
    except Exception:
        conversations = []
    return render(request, 'properties/conversations_list.html', {'conversations': conversations})

def conversation_detail(request, conversation_id):
    """تفاصيل المحادثة"""
    if not request.user.is_authenticated:
        return redirect('/login/')
    try:
        from .models import Conversation
        conversation = get_object_or_404(Conversation, id=conversation_id, participants=request.user)
    except Exception:
        conversation = None
    return render(request, 'properties/conversation_detail.html', {'conversation': conversation})

def start_conversation(request, user_id):
    """بدء محادثة"""
    if not request.user.is_authenticated:
        return redirect('/login/')
    return redirect('/messages/')

def public_service_advertisements(request):
    """إعلانات الخدمات"""
    try:
        from .models import ServiceAdvertisement
        ads = ServiceAdvertisement.objects.all()
    except Exception:
        ads = []
    return render(request, 'properties/service_advertisements.html', {'ads': ads})

def submit_report(request):
    """تقديم بلاغ"""
    return render(request, 'properties/submit_report.html')

def smart_assistant(request):
    """المساعد الذكي"""
    return render(request, 'properties/smart_assistant.html')

def property_detail_legacy(request, property_id):
    """تفاصيل العقار (قديم)"""
    try:
        from .models import Property
        property = get_object_or_404(Property, id=property_id)
    except Exception:
        property = None
    return render(request, 'properties/property_detail.html', {'property': property})
