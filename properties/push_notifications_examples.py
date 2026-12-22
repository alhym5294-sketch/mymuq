"""
أمثلة استخدام نظام إشعارات المتصفح (Web Push Notifications)
هذا الملف يحتوي على أمثلة عملية لاستخدام نظام الإشعارات
"""

from properties.web_push_service import web_push_service
from properties.models import PushSubscription, Notification, NotificationRecipient
from django.contrib.auth.models import User


# ==================== مثال 1: إرسال إشعار بسيط ====================

def send_simple_notification(user_id, title, body):
    """
    إرسال إشعار بسيط لمستخدم واحد
    """
    result = web_push_service.send_notification_to_user(
        user_id=user_id,
        title=title,
        body=body,
        icon='/static/images/favicon.svg',
        badge='/static/images/favicon.svg'
    )
    
    if result['success']:
        print(f"تم إرسال الإشعار بنجاح للمستخدم {user_id}")
    else:
        print(f"فشل إرسال الإشعار: {result.get('error')}")
    
    return result


# ==================== مثال 2: إرسال إشعار مع رابط ====================

def send_notification_with_link(user_id, title, body, link):
    """
    إرسال إشعار مع رابط للتنقل
    """
    result = web_push_service.send_notification_to_user(
        user_id=user_id,
        title=title,
        body=body,
        icon='/static/images/favicon.svg',
        data={
            'link': link,
            'type': 'navigation'
        }
    )
    
    return result


# ==================== مثال 3: إشعار عقار جديد ====================

def notify_new_property(user_id, property_id, property_title):
    """
    إرسال إشعار عند إضافة عقار جديد
    """
    result = web_push_service.send_property_notification(
        user_id=user_id,
        property_id=property_id,
        property_title=property_title,
        notification_type='new_property'
    )
    
    return result


# ==================== مثال 4: إشعار انخفاض السعر ====================

def notify_price_drop(user_id, property_id, property_title, old_price, new_price):
    """
    إرسال إشعار عند انخفاض سعر العقار
    """
    result = web_push_service.send_notification_to_user(
        user_id=user_id,
        title='انخفاض سعر العقار! 📉',
        body=f'{property_title}\nالسعر القديم: {old_price}\nالسعر الجديد: {new_price}',
        icon='/static/images/price-drop.png',
        data={
            'type': 'price_drop',
            'property_id': property_id,
            'old_price': old_price,
            'new_price': new_price,
            'link': f'/property/{property_id}'
        }
    )
    
    return result


# ==================== مثال 5: إشعار رسالة جديدة ====================

def notify_new_message(user_id, sender_name, message_preview):
    """
    إرسال إشعار عند استلام رسالة جديدة
    """
    result = web_push_service.send_notification_to_user(
        user_id=user_id,
        title='رسالة جديدة 💬',
        body=f'{sender_name}: {message_preview}',
        icon='/static/images/message.png',
        data={
            'type': 'message',
            'link': '/messages/'
        }
    )
    
    return result


# ==================== مثال 6: إرسال لمجموعة مستخدمين ====================

def send_bulk_notification(user_ids, title, body):
    """
    إرسال إشعار لمجموعة من المستخدمين
    """
    results = {
        'total': len(user_ids),
        'success': 0,
        'failed': 0
    }
    
    for user_id in user_ids:
        result = web_push_service.send_notification_to_user(
            user_id=user_id,
            title=title,
            body=body
        )
        
        if result['success']:
            results['success'] += 1
        else:
            results['failed'] += 1
    
    return results


# ==================== مثال 7: إشعار مزاد ====================

def notify_auction_starting(user_id, auction_title, start_time):
    """
    إرسال إشعار ببدء المزاد
    """
    result = web_push_service.send_notification_to_user(
        user_id=user_id,
        title='المزاد سوف يبدأ قريباً! 🔨',
        body=f'{auction_title}\nيبدأ في: {start_time}',
        icon='/static/images/auction.png',
        data={
            'type': 'auction',
            'link': f'/auction/{auction_id}'
        }
    )
    
    return result


# ==================== مثال 8: التحقق من اشتراكات المستخدم ====================

def check_user_subscriptions(user_id):
    """
    التحقق من اشتراكات المستخدم في إشعارات Push
    """
    subscriptions = PushSubscription.objects.filter(
        user_id=user_id,
        is_active=True
    )
    
    return {
        'has_subscription': subscriptions.exists(),
        'subscription_count': subscriptions.count(),
        'browsers': [sub.browser for sub in subscriptions],
        'platforms': [sub.platform for sub in subscriptions]
    }


# ==================== مثال 9: إرسال إشعار مع أزرار إجراء ====================

def send_notification_with_actions(user_id, title, body, actions):
    """
    إرسال إشعار مع أزرار إجراء
    """
    result = web_push_service.send_notification_to_user(
        user_id=user_id,
        title=title,
        body=body,
        actions=actions
    )
    
    return result


# ==================== مثال 10: إشعار تذكير ====================

def send_reminder_notification(user_id, reminder_title, reminder_details):
    """
    إرسال إشعار تذكير
    """
    result = web_push_service.send_notification_to_user(
        user_id=user_id,
        title=f'تذكير: {reminder_title} ⏰',
        body=reminder_details,
        icon='/static/images/reminder.png',
        data={
            'type': 'reminder',
            'priority': 'high'
        }
    )
    
    return result


# ==================== مثال استخدام في Signals ====================

from django.db.models.signals import post_save
from django.dispatch import receiver
from properties.models import Property


@receiver(post_save, sender=Property)
def notify_on_new_property(sender, instance, created, **kwargs):
    """
    إرسال إشعار عند إنشاء عقار جديد
    """
    if created:
        # إرسال إشعار للمستخدمين المهتمين بهذا النوع من العقارات
        # مثال: المستخدمين الذين لديهم بحث محفوظ مشابه
        from properties.models import SavedSearch
        
        # الحصول على المستخدمين المهتمين
        interested_users = get_interested_users(instance)
        
        for user in interested_users:
            notify_new_property(
                user_id=user.id,
                property_id=instance.id,
                property_title=instance.title
            )


def get_interested_users(property_obj):
    """
    الحصول على المستخدمين المهتمين بعقار معين
    """
    # منطق مخصص للبحث عن المستخدمين المهتمين
    # يمكن استخدام SavedSearch أو تفضيلات المستخدم
    return User.objects.filter(
        user_settings__notification_new_properties=True
    )[:100]  # حد أقصى 100 مستخدم


# ==================== مثال استخدام في Views ====================

from django.http import JsonResponse
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def send_test_notification(request):
    """
    إرسال إشعار تجريبي للمستخدم الحالي
    """
    result = web_push_service.send_notification_to_user(
        user_id=request.user.id,
        title='إشعار تجريبي',
        body='هذا إشعار تجريبي من منصة MUQANO',
        icon='/static/images/favicon.svg',
        data={
            'type': 'test',
            'link': '/settings/notifications/'
        }
    )
    
    return JsonResponse(result)


# ==================== مثال متكامل: إشعار عند الاستفسار ====================

def notify_property_inquiry(property_obj, inquirer, broker):
    """
    إرسال إشعار عند استفسار عن عقار
    """
    # إشعار للدلال
    web_push_service.send_notification_to_user(
        user_id=broker.user.id,
        title='استفسار جديد عن عقار 📩',
        body=f'{inquirer.username} يستفسر عن {property_obj.title}',
        icon='/static/images/inquiry.png',
        data={
            'type': 'inquiry',
            'property_id': property_obj.id,
            'inquirer_id': inquirer.id,
            'link': f'/property/{property_obj.id}/inquiries/'
        }
    )
    
    # إشعار للمستخدم (تأكيد الاستفسار)
    web_push_service.send_notification_to_user(
        user_id=inquirer.id,
        title='تم إرسال استفسارك ✅',
        body=f'تم إرسال استفسارك عن {property_obj.title} للدلال',
        icon='/static/images/success.png',
        data={
            'type': 'inquiry_confirmation',
            'property_id': property_obj.id,
            'link': f'/property/{property_obj.id}'
        }
    )


# ==================== استخدام الأمثلة ====================

if __name__ == '__main__':
    # مثال: إرسال إشعار بسيط
    send_simple_notification(
        user_id=1,
        title='مرحباً!',
        body='هذا إشعار تجريبي'
    )
    
    # مثال: إرسال إشعار عقار
    notify_new_property(
        user_id=1,
        property_id=123,
        property_title='شقة فاخرة في بغداد'
    )
    
    # مثال: التحقق من الاشتراكات
    subs = check_user_subscriptions(user_id=1)
    print(f"حالة الاشتراكات: {subs}")
