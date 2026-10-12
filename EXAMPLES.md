# 💡 أمثلة عملية - Practical Examples

دليل شامل بأمثلة عملية لاستخدام جميع الميزات الجديدة

---

## 📋 فهرس الأمثلة

1. [البحث الذكي](#1-البحث-الذكي)
2. [التحليلات المتقدمة](#2-التحليلات-المتقدمة)
3. [استخدام الـ API](#3-استخدام-الـ-api)
4. [المقارنات](#4-المقارنات)
5. [التوقعات](#5-التوقعات)
6. [الفلاتر](#6-الفلاتر)

---

## 1. البحث الذكي

### مثال 1.1: بحث بسيط

```python
from properties.advanced_search_engine import SmartSearchEngine

# بحث بسيط بكلمة مفتاحية
engine = SmartSearchEngine(query_text="شقة")
properties = engine.search()

print(f"Found {properties.count()} properties")
for prop in properties[:5]:
    print(f"- {prop.title} - {prop.price} IQD")
```

### مثال 1.2: بحث بلغة طبيعية

```python
# محرك البحث يفهم العربية الطبيعية
queries = [
    "شقة في بغداد",
    "بيت في الكرادة 3 غرف",
    "أرض للبيع أقل من 50 مليون",
    "فيلا بين 100 و 150 مليون دينار"
]

for query in queries:
    engine = SmartSearchEngine(query_text=query)
    results = engine.search()
    print(f"{query}: {results.count()} نتيجة")
```

### مثال 1.3: بحث مع فلاتر

```python
# بحث متقدم مع فلاتر متعددة
engine = SmartSearchEngine(
    query_text="شقة",
    filters={
        'governorate': 'baghdad',
        'property_type': 'apartment',
        'min_price': 70000000,
        'max_price': 90000000,
        'rooms': 3,
        'has_parking': True,
        'has_elevator': True,
        'verified_only': True,
        'sort_by': 'newest'
    },
    user=request.user  # لتطبيق التفضيلات الشخصية
)

properties = engine.search()
```

### مثال 1.4: اقتراحات البحث

```python
# الحصول على اقتراحات أثناء الكتابة
engine = SmartSearchEngine(query_text="شق")
suggestions = engine.get_suggestions()

print("الاقتراحات:")
for suggestion in suggestions:
    print(f"  - {suggestion}")

# مخرجات محتملة:
# - شقة في بغداد
# - شقة 3 غرف
# - شقة في الكرادة
# - شقة للبيع
```

---

## 2. التحليلات المتقدمة

### مثال 2.1: تحليلات عقار كاملة

```python
from properties.property_analytics import PropertyAnalytics, get_property_analytics

# طريقة 1: استخدام الكلاس
analytics = PropertyAnalytics(property_obj)

score = analytics.get_property_score()
print(f"نقاط العقار: {score}/100")

market = analytics.get_market_analysis()
print(f"الموقع السوقي: {market['price_position']}")
print(f"مستوى الطلب: {market['demand_level']}")

metrics = analytics.get_performance_metrics()
print(f"المشاهدات اليومية: {metrics['views_per_day']:.2f}")
print(f"معدل التفاعل: {metrics['engagement_rate']:.2f}%")

recommendations = analytics.get_recommendations()
print(f"\nالتوصيات ({len(recommendations)}):")
for rec in recommendations:
    print(f"  {rec['type']}: {rec['title']}")

# طريقة 2: استخدام الدالة المختصرة
all_analytics = get_property_analytics(property_obj)
print(all_analytics)
```

### مثال 2.2: تحليل مجموعة عقارات

```python
# تحليل جميع عقارات دلال
from properties.models import Property

broker_properties = Property.objects.filter(
    broker=broker_obj,
    status='published'
)

analytics_data = []
for prop in broker_properties:
    analytics = PropertyAnalytics(prop)
    analytics_data.append({
        'property': prop.title,
        'score': analytics.get_property_score(),
        'views': prop.views_count,
        'engagement': analytics.get_performance_metrics()['engagement_rate']
    })

# ترتيب حسب النقاط
analytics_data.sort(key=lambda x: x['score'], reverse=True)

print("أفضل 5 عقارات:")
for i, data in enumerate(analytics_data[:5], 1):
    print(f"{i}. {data['property']} - {data['score']} نقطة")
```

### مثال 2.3: إحصائيات المنصة

```python
# إحصائيات عامة للمنصة
insights = PropertyAnalytics.get_platform_insights()

print(f"إجمالي العقارات: {insights['total_properties']}")
print(f"نشطة هذا الأسبوع: {insights['active_this_week']}")
print(f"معدل النمو: {insights['growth_rate']:.2f}%")

print("\nأكثر المحافظات نشاطاً:")
for loc in insights['top_governorates']:
    print(f"  - {loc['governorate']}: {loc['count']} عقار")

print(f"\nمتوسط السعر: {insights['price_stats']['avg_price']:,.0f} IQD")
```

---

## 3. استخدام الـ API

### مثال 3.1: البحث عن عقارات (JavaScript)

```javascript
// استخدام Fetch API
async function searchProperties(query, filters = {}) {
    const params = new URLSearchParams({
        q: query,
        page: 1,
        per_page: 20,
        ...filters
    });
    
    const response = await fetch(`/api/v1/properties/?${params}`);
    const data = await response.json();
    
    if (data.success) {
        console.log(`Found ${data.pagination.total_count} properties`);
        return data.data;
    } else {
        console.error(data.message);
        return [];
    }
}

// استخدام
const properties = await searchProperties('شقة في بغداد', {
    min_price: 70000000,
    max_price: 90000000,
    rooms: 3
});

properties.forEach(prop => {
    console.log(`${prop.title} - ${prop.price} IQD`);
});
```

### مثال 3.2: تفاصيل عقار

```javascript
async function getPropertyDetails(propertyId) {
    const response = await fetch(`/api/v1/properties/${propertyId}/`);
    const data = await response.json();
    
    if (data.success) {
        const prop = data.data;
        console.log(`
            العنوان: ${prop.title}
            السعر: ${prop.price.toLocaleString()} IQD
            المساحة: ${prop.area} م²
            الموقع: ${prop.location.district}, ${prop.location.governorate}
            النقاط: ${prop.analytics.score}/100
        `);
        return prop;
    }
}

// استخدام
const property = await getPropertyDetails(123);
```

### مثال 3.3: الإعجاب والحفظ

```javascript
async function likeProperty(propertyId) {
    const csrfToken = getCookie('csrftoken');
    
    const response = await fetch(`/api/v1/properties/${propertyId}/like/`, {
        method: 'POST',
        headers: {
            'X-CSRFToken': csrfToken,
            'Content-Type': 'application/json'
        }
    });
    
    const data = await response.json();
    
    if (data.success) {
        console.log(data.message);
        return data.data.liked;
    }
}

async function saveProperty(propertyId) {
    const csrfToken = getCookie('csrftoken');
    
    const response = await fetch(`/api/v1/properties/${propertyId}/save/`, {
        method: 'POST',
        headers: {
            'X-CSRFToken': csrfToken,
            'Content-Type': 'application/json'
        }
    });
    
    const data = await response.json();
    
    if (data.success) {
        console.log(data.message);
        return data.data.saved;
    }
}

// استخدام
await likeProperty(123);
await saveProperty(123);
```

### مثال 3.4: Python Requests

```python
import requests

# البحث
response = requests.get('http://localhost:8000/api/v1/properties/', params={
    'q': 'شقة في بغداد',
    'page': 1,
    'per_page': 20
})

data = response.json()
if data['success']:
    properties = data['data']
    print(f"Found {len(properties)} properties")

# تفاصيل عقار
response = requests.get('http://localhost:8000/api/v1/properties/123/')
property_data = response.json()['data']

# الإعجاب (يحتاج authentication)
session = requests.Session()
# تسجيل الدخول أولاً
session.post('http://localhost:8000/login/', data={
    'username': 'user',
    'password': 'pass'
})

# ثم الإعجاب
response = session.post('http://localhost:8000/api/v1/properties/123/like/')
print(response.json()['message'])
```

---

## 4. المقارنات

### مثال 4.1: مقارنة عقارات

```python
from properties.property_analytics import PropertyComparisonEngine

# مقارنة 3 عقارات
property_ids = [123, 456, 789]
comparison = PropertyComparisonEngine.compare_properties(property_ids)

print("مقارنة العقارات:\n")

for prop_data in comparison['properties']:
    prop = prop_data['property']
    print(f"\n{prop['title']}")
    print(f"  السعر: {prop['price']:,.0f} IQD")
    print(f"  المساحة: {prop['area']} م²")
    print(f"  النقاط: {prop_data['score']}/100")
    print(f"  الموقع السوقي: {prop_data['market_position']}")
    
    if prop_data['highlights']:
        print(f"  المزايا: {', '.join(prop_data['highlights'])}")

print(f"\n أفضل سعر: {comparison['best_price']:,.0f} IQD")
print(f"أكبر مساحة: {comparison['best_area']} م²")
```

### مثال 4.2: واجهة API للمقارنة

```javascript
async function compareProperties(propertyIds) {
    const response = await fetch('/api/v1/properties/compare/', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': getCookie('csrftoken')
        },
        body: JSON.stringify({
            property_ids: propertyIds
        })
    });
    
    const data = await response.json();
    
    if (data.success) {
        const comparison = data.data;
        
        // عرض المقارنة
        comparison.properties.forEach(prop => {
            console.log(`
                ${prop.property.title}
                النقاط: ${prop.score}/100
                المزايا: ${prop.highlights.join(', ')}
            `);
        });
    }
}

// استخدام
await compareProperties([123, 456, 789]);
```

---

## 5. التوقعات

### مثال 5.1: توقع سعر عقار

```python
from properties.property_analytics import PropertyPricePredictor

# توقع سعر شقة في بغداد
prediction = PropertyPricePredictor.predict_price(
    governorate='baghdad',
    property_type='apartment',
    area=120,
    rooms=3
)

if prediction:
    print(f"السعر المتوقع: {prediction['predicted_price']:,.0f} IQD")
    print(f"النطاق: {prediction['min_price']:,.0f} - {prediction['max_price']:,.0f} IQD")
    print(f"مستوى الثقة: {prediction['confidence']}")
    print(f"حجم العينة: {prediction['sample_size']} عقار")
else:
    print("لا توجد بيانات كافية للتوقع")
```

### مثال 5.2: اتجاهات الأسعار

```python
# تتبع أسعار العقارات عبر الوقت
trends = PropertyPricePredictor.get_price_trends(
    governorate='baghdad',
    property_type='apartment',
    months=6
)

if trends:
    print("اتجاهات الأسعار:")
    for trend in trends['trends']:
        print(f"  {trend['month']}: {trend['avg_price']:,.0f} IQD ({trend['count']} عقار)")
    
    print(f"\nالاتجاه العام: {trends['overall_trend']}")
    print(f"التغيير: {trends['change_percentage']:.2f}%")
```

---

## 6. الفلاتر

### مثال 6.1: الحصول على الفلاتر المتاحة

```python
from properties.advanced_search_engine import FilterBuilder

# الحصول على جميع الفلاتر المتاحة
filters = FilterBuilder.get_available_filters()

print("المحافظات المتاحة:")
for code, data in filters['governorates'].items():
    print(f"  {data['name']}: {data['count']} عقار")

print("\nأنواع العقارات:")
for code, data in filters['property_types'].items():
    print(f"  {data['name']}: {data['count']} عقار")

print(f"\nنطاق الأسعار:")
print(f"  من {filters['price_stats']['min']:,.0f} إلى {filters['price_stats']['max']:,.0f} IQD")
print(f"  المتوسط: {filters['price_stats']['avg']:,.0f} IQD")
```

### مثال 6.2: بناء نطاقات أسعار ديناميكية

```python
# بناء نطاقات أسعار بناءً على البيانات الفعلية
price_ranges = FilterBuilder.build_price_ranges(
    governorate='baghdad',
    property_type='apartment'
)

print("نطاقات الأسعار المقترحة:")
for range_item in price_ranges:
    print(f"  {range_item['label']}: {range_item['count']} عقار")
```

### مثال 6.3: واجهة API للفلاتر

```javascript
async function loadFilters() {
    const response = await fetch('/api/v1/search/filters/');
    const data = await response.json();
    
    if (data.success) {
        const filters = data.data;
        
        // عرض المحافظات
        const governorateSelect = document.getElementById('governorate');
        Object.entries(filters.governorates).forEach(([code, info]) => {
            const option = new Option(`${info.name} (${info.count})`, code);
            governorateSelect.add(option);
        });
        
        // عرض أنواع العقارات
        const typeSelect = document.getElementById('property_type');
        Object.entries(filters.property_types).forEach(([code, info]) => {
            const option = new Option(`${info.name} (${info.count})`, code);
            typeSelect.add(option);
        });
        
        // تحديث نطاق الأسعار
        document.getElementById('min_price').min = filters.price_stats.min;
        document.getElementById('max_price').max = filters.price_stats.max;
    }
}

// تحميل الفلاتر عند تحميل الصفحة
loadFilters();
```

---

## 7. أمثلة متقدمة

### مثال 7.1: نظام توصيات مخصص

```python
def get_personalized_recommendations(user):
    """توصيات مخصصة بناءً على تاريخ المستخدم"""
    from properties.models import PropertyView, PropertySave
    
    # الحصول على العقارات التي شاهدها المستخدم
    viewed_properties = PropertyView.objects.filter(
        user=user
    ).values_list('property', flat=True).distinct()[:10]
    
    # تحليل التفضيلات
    from properties.models import Property
    viewed = Property.objects.filter(id__in=viewed_properties)
    
    # استخراج أنماط التفضيلات
    common_governorate = viewed.values('governorate').annotate(
        count=Count('id')
    ).order_by('-count').first()
    
    common_type = viewed.values('property_type').annotate(
        count=Count('id')
    ).order_by('-count').first()
    
    avg_price = viewed.aggregate(avg=Avg('price'))['avg']
    
    # البحث عن عقارات مشابهة
    recommendations = Property.objects.filter(
        status='published',
        governorate=common_governorate['governorate'],
        property_type=common_type['property_type'],
        price__gte=avg_price * 0.8,
        price__lte=avg_price * 1.2
    ).exclude(id__in=viewed_properties)[:10]
    
    return recommendations

# استخدام
recommendations = get_personalized_recommendations(request.user)
print(f"لديك {recommendations.count()} توصية جديدة")
```

### مثال 7.2: تنبيهات ذكية

```python
def create_smart_alert(user, search_criteria):
    """إنشاء تنبيه ذكي للمستخدم"""
    from properties.models import SavedSearch
    
    # حفظ معايير البحث
    saved_search = SavedSearch.objects.create(
        user=user,
        name=f"تنبيه {search_criteria.get('governorate', 'عام')}",
        filters=json.dumps(search_criteria)
    )
    
    return saved_search

def check_new_matches(saved_search):
    """التحقق من عقارات جديدة تطابق معايير البحث"""
    import json
    from datetime import timedelta
    from django.utils import timezone
    
    filters = json.loads(saved_search.filters)
    last_check = saved_search.created_at
    
    # البحث عن عقارات جديدة
    engine = SmartSearchEngine(filters=filters)
    new_properties = engine.search().filter(
        created_at__gt=last_check
    )
    
    if new_properties.exists():
        # إرسال إشعار
        print(f"وجدنا {new_properties.count()} عقار جديد يطابق بحثك!")
        for prop in new_properties:
            print(f"  - {prop.title}")
    
    return new_properties

# استخدام
alert = create_smart_alert(request.user, {
    'governorate': 'baghdad',
    'property_type': 'apartment',
    'min_price': 70000000,
    'max_price': 90000000
})

new_matches = check_new_matches(alert)
```

---

## 8. أمثلة Dashboard

### مثال 8.1: لوحة تحكم الدلال

```python
def broker_dashboard_stats(broker):
    """إحصائيات شاملة للدلال"""
    from properties.models import Property
    from django.db.models import Avg, Count, Sum
    
    properties = Property.objects.filter(broker=broker)
    
    # إحصائيات أساسية
    stats = {
        'total_properties': properties.count(),
        'active_properties': properties.filter(status='published').count(),
        'total_views': properties.aggregate(total=Sum('views_count'))['total'] or 0,
        'total_likes': properties.aggregate(total=Sum('likes_count'))['total'] or 0,
        'avg_price': properties.aggregate(avg=Avg('price'))['avg'] or 0,
    }
    
    # تحليلات متقدمة
    for prop in properties.filter(status='published'):
        analytics = PropertyAnalytics(prop)
        prop.score = analytics.get_property_score()
        prop.recommendations_count = len(analytics.get_recommendations())
    
    # أفضل 5 عقارات
    top_properties = sorted(
        properties.filter(status='published'),
        key=lambda x: getattr(x, 'score', 0),
        reverse=True
    )[:5]
    
    stats['top_properties'] = top_properties
    
    return stats

# استخدام
stats = broker_dashboard_stats(broker_obj)
print(f"إجمالي العقارات: {stats['total_properties']}")
print(f"المشاهدات: {stats['total_views']}")
print(f"متوسط السعر: {stats['avg_price']:,.0f} IQD")
```

---

<div align="center">

## 🎓 تعلمت شيئاً جديداً؟

**هذه مجرد أمثلة بسيطة. النظام يدعم إمكانيات لا محدودة!**

📖 [العودة للتوثيق الكامل](PROPERTY_SYSTEM_ENHANCEMENTS.md)

</div>
