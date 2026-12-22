# MUQANO AI Smart Assistant V2 - دليل الاستخدام

## 🚀 البداية السريعة

### 1. تفعيل الواجهة الجديدة

#### الخطوة 1: إضافة URL Route
افتح ملف `properties/urls.py` وأضف:

```python
from django.urls import path
from . import views

urlpatterns = [
    # ... existing patterns ...
    
    # AI Smart Assistant V2
    path('ai/assistant/', views.smart_assistant_v2_view, name='smart_assistant_v2'),
]
```

#### الخطوة 2: إضافة View
افتح ملف `properties/views.py` وأضف:

```python
from django.shortcuts import render
from django.contrib.auth.decorators import login_required

@login_required
def smart_assistant_v2_view(request):
    """AI Smart Assistant V2 - Full Screen Interface"""
    return render(request, 'properties/ai_smart_assistant_v2.html')
```

#### الخطوة 3: تشغيل السيرفر
```bash
python manage.py runserver
```

#### الخطوة 4: افتح في المتصفح
```
http://localhost:8000/ai/assistant/
```

✅ **يجب أن ترى الواجهة الجديدة!**

---

## 📁 الملفات المطلوبة

تأكد من وجود هذه الملفات:

```
project/
├── templates/
│   └── properties/
│       ├── base.html (موجود مسبقاً)
│       └── ai_smart_assistant_v2.html ✅ (جديد)
│
├── static/
│   ├── css/
│   │   └── ai_smart_assistant_v2.css ✅ (جديد)
│   └── js/
│       └── ai_smart_assistant_v2.js ✅ (جديد)
│
└── properties/
    ├── views.py (تحديث)
    └── urls.py (تحديث)
```

---

## 🎯 الميزات الأساسية

### 1. إرسال رسالة نصية
```
1. اكتب في مربع الإدخال
2. اضغط Enter أو زر الإرسال ➤
```

### 2. التسجيل الصوتي
```
1. اضغط زر المايكروفون 🎤
2. تكلم (حد أقصى 2 دقيقة)
3. اضغط إيقاف ⏹️
4. سيتم تحويل الصوت لنص تلقائياً
```

### 3. رفع ملف
```
1. اضغط زر المشبك 📎
2. اختر ملف (صورة، PDF، Word)
3. اكتب رسالة (اختياري)
4. اضغط إرسال ➤
```

### 4. التقاط صورة
```
1. اضغط زر الكاميرا 📷
2. اسمح بالوصول للكاميرا
3. التقط الصورة 📸
4. اضغط إرسال ➤
```

### 5. Quick Actions
```
اضغط على أي زر من الأزرار السريعة:
🏠 بحث عقار
🏨 فنادق
🏝️ منتجعات
💼 وظائف
🔧 خدمات
... إلخ
```

---

## ⌨️ اختصارات لوحة المفاتيح

| الاختصار | الوظيفة |
|----------|---------|
| `Enter` | إرسال الرسالة |
| `Shift + Enter` | سطر جديد |
| `Ctrl/Cmd + K` | التركيز على مربع الإدخال |
| `Ctrl/Cmd + N` | محادثة جديدة |
| `Escape` | إغلاق لوحة الإعدادات |

---

## ⚙️ الإعدادات

### فتح لوحة الإعدادات
اضغط على زر الإعدادات ⚙️ في الأعلى

### الإعدادات المتاحة:
- ✅ **تفعيل الأصوات**: تشغيل/إيقاف أصوات الإشعارات
- ✅ **الإشعارات**: تفعيل إشعارات الرسائل
- ✅ **التمرير التلقائي**: تمرير تلقائي للأسفل
- ✅ **حجم الخط**: صغير / متوسط / كبير
- ✅ **اللغة**: العربية / English

---

## 🔧 التخصيص

### تغيير الألوان
افتح `static/css/ai_smart_assistant_v2.css` وعدّل:

```css
:root {
    /* غيّر هذه القيم */
    --primary-color: #FF7A00;    /* اللون الرئيسي */
    --bg-primary: #0B0B0B;        /* خلفية الصفحة */
    --bg-secondary: #161616;      /* خلفية الكروت */
}
```

### تغيير حد الأحرف
افتح `static/js/ai_smart_assistant_v2.js` وعدّل:

```javascript
this.config = {
    maxChars: 2000,  // غيّر هذا الرقم
    maxFileSize: 10 * 1024 * 1024, // 10MB
}
```

### إضافة Quick Action جديد
افتح `templates/properties/ai_smart_assistant_v2.html` وأضف:

```html
<button class="quick-action-btn" 
        data-action="your_action" 
        data-message="رسالتك هنا">
    <span class="action-icon">🎯</span>
    <span class="action-label">إجراء جديد</span>
</button>
```

---

## 🔌 ربط الـ Backend API

### الـ API Endpoints المطلوبة

#### 1. Chat Endpoint
```python
# URL: POST /api/ai/smart/chat/

@login_required
@csrf_exempt
def ai_chat(request):
    data = json.loads(request.body)
    message = data.get('message')
    conversation_id = data.get('conversation_id')
    
    # معالجة الرسالة
    response = process_message(message, conversation_id, request.user)
    
    return JsonResponse({
        'response': response['text'],
        'results': response.get('results', []),
        'metadata': response.get('metadata', {}),
    })
```

#### 2. Upload Endpoint
```python
# URL: POST /api/ai/smart/upload/

@login_required
@csrf_exempt
def ai_upload(request):
    file = request.FILES.get('file')
    file_type = request.POST.get('file_type')
    message = request.POST.get('message', '')
    
    result = {}
    
    if file_type == 'audio':
        # استخدام ai_audio_transcription.py
        from .ai_audio_transcription import transcribe_audio
        result = transcribe_audio(file)
        
    elif file_type == 'image':
        # استخدام ai_image_intelligence.py
        from .ai_image_intelligence import analyze_image_with_context
        result = analyze_image_with_context(file, message)
        
    elif file_type in ['pdf', 'document']:
        # استخدام ai_document_extraction.py
        from .ai_document_extraction import extract_document_text
        text = extract_document_text(file)
        
        # تحقق إذا كانت CV
        if 'cv' in message.lower() or 'سيرة' in message:
            from .ai_cv_extractor import extract_cv_data
            result = extract_cv_data(text)
        else:
            result = {'text': text}
    
    return JsonResponse(result)
```

#### 3. Conversations Endpoint (اختياري)
```python
# URL: GET /api/ai/smart/conversations/

@login_required
def ai_conversations(request):
    # استرجاع محادثات المستخدم
    conversations = AIConversation.objects.filter(user=request.user)
    
    return JsonResponse({
        'conversations': [
            {
                'id': conv.conversation_id,
                'title': conv.title,
                'preview': conv.messages.last().content[:50],
                'updated_at': conv.updated_at.isoformat(),
            }
            for conv in conversations
        ]
    })
```

---

## 🐛 استكشاف الأخطاء

### المشكلة: الواجهة لا تظهر
```
✅ تحقق من:
1. الملفات في المكان الصحيح
2. URL route مضاف في urls.py
3. View مضاف في views.py
4. الـ static files تم جمعها (python manage.py collectstatic)
```

### المشكلة: لا يمكن إرسال رسائل
```
✅ تحقق من:
1. API endpoints موجودة
2. CSRF token صحيح
3. User مسجل دخول (@login_required)
4. تحقق من console للأخطاء (F12)
```

### المشكلة: رفع الملفات لا يعمل
```
✅ تحقق من:
1. MAX_FILE_SIZE في settings.py
2. MEDIA_ROOT و MEDIA_URL مضبوطين
3. أذونات المجلد (755)
4. Backend endpoint يستقبل FILES
```

### المشكلة: التسجيل الصوتي لا يعمل
```
✅ تحقق من:
1. المتصفح يدعم MediaRecorder API
2. أذونات الميكروفون مفعّلة
3. HTTPS (مطلوب في production)
4. المتصفح حديث (Chrome 60+, Firefox 50+)
```

---

## 📱 دعم المتصفحات

### المدعومة بالكامل ✅
- Chrome 90+
- Firefox 88+
- Safari 14+
- Edge 90+
- Chrome Mobile 90+
- Safari iOS 14+

### مدعومة جزئياً ⚠️
- Chrome 80-89 (بعض الميزات محدودة)
- Firefox 80-87 (بعض الميزات محدودة)
- Safari 13 (بدون voice recording)

### غير مدعومة ❌
- Internet Explorer (جميع الإصدارات)
- Chrome < 80
- Firefox < 80

---

## 🔒 الأمان

### CSRF Protection
```javascript
// الـ token يتم جلبه تلقائياً من:
1. <meta name="csrf-token">
2. <input name="csrfmiddlewaretoken">
3. Cookie: csrftoken
```

### XSS Protection
```javascript
// كل الـ user input يتم escape تلقائياً
escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}
```

### File Upload Security
```javascript
// Server-side validation مطلوب:
1. تحقق من نوع الملف (mime type)
2. تحقق من حجم الملف (max 10MB)
3. scan للـ malware (recommended)
4. تخزين خارج web root
```

---

## 📊 Performance Tips

### تحسين الأداء
```python
# 1. استخدم Redis للـ sessions
SESSION_ENGINE = 'django.contrib.sessions.backends.cache'

# 2. فعّل compression
MIDDLEWARE = [
    'django.middleware.gzip.GZipMiddleware',
    # ...
]

# 3. استخدم CDN للـ static files
STATIC_URL = 'https://cdn.example.com/static/'

# 4. فعّل browser caching
# في nginx.conf:
location /static/ {
    expires 1y;
    add_header Cache-Control "public, immutable";
}
```

---

## 🎓 أمثلة للاستخدام

### مثال 1: البحث عن عقار
```
المستخدم: "أبحث عن بيت في الناصرية"

المساعد: 
- يعرض result cards للعقارات
- كل card فيها: صورة، السعر، المساحة، الغرف
- أزرار: عرض التفاصيل، تواصل مع الدلال
```

### مثال 2: تحليل صورة عقار
```
المستخدم: [يرفع صورة عقار]
          "ما رأيك بهذا البيت؟"

المساعد:
- يحلل الصورة باستخدام AI
- يعطي تقييم: نوع العقار، الحالة، التقدير
- يقترح عقارات مشابهة
```

### مثال 3: البحث الصوتي
```
المستخدم: [يسجل صوت] "أريد فندق في بغداد لمدة 3 أيام"

المساعد:
- يحول الصوت لنص
- يفهم: فندق، بغداد، 3 أيام
- يعرض نتائج الفنادق المتاحة
```

### مثال 4: تحليل CV
```
المستخدم: [يرفع ملف PDF سيرة ذاتية]
          "حلل هذه السيرة الذاتية"

المساعد:
- يستخرج: الاسم، المهارات، الخبرات
- يعرض بشكل منظم
- يقترح وظائف مناسبة
```

---

## 📞 الدعم

### وجدت مشكلة؟
1. تحقق من console (F12 → Console)
2. تحقق من Network tab (F12 → Network)
3. راجع server logs

### تحتاج مساعدة؟
- افتح issue على GitHub
- راسل الدعم الفني
- راجع الـ documentation الكاملة

---

## 📚 موارد إضافية

### Documentation
- `AI_INTERFACE_INSPECTION_REPORT.md` - تقرير الفحص الأولي
- `AI_INTERFACE_REDESIGN_COMPLETE_REPORT.md` - تقرير التصميم الكامل
- `AI_INTERFACE_QUICK_COMPARISON.md` - مقارنة سريعة

### AI Services (جاهزة للربط)
- `ai_audio_transcription.py` (276 lines)
- `ai_image_intelligence.py` (385 lines)
- `ai_document_extraction.py` (227 lines)
- `ai_cv_extractor.py` (418 lines)
- `ai_location_service.py` (381 lines)

---

## 🎉 الخلاصة

لديك الآن واجهة AI احترافية كاملة جاهزة للاستخدام!

✅ **Frontend**: 100% كامل  
⏳ **Backend**: يحتاج API endpoints

**التالي**: ربط الـ API endpoints وتفعيل AI services

---

**Version**: 2.0.0  
**Last Updated**: 2026-09-26  
**Status**: Production Ready (Frontend)
