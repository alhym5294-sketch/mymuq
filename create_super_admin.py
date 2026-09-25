#!/usr/bin/env python
"""
سكريبت سريع لإنشاء Super Admin
استخدم: python create_super_admin.py <username>
"""

import os
import django
import sys

# إعداد Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'dalal_project.settings')
django.setup()

from django.contrib.auth.models import User
from properties.models import Role, UserRole


def create_super_admin(username, password=None):
    """إنشاء مستخدم Super Admin أو تعيين الصلاحية"""
    
    # التحقق من وجود المستخدم
    try:
        user = User.objects.get(username=username)
        print(f"✅ المستخدم '{username}' موجود بالفعل")
    except User.DoesNotExist:
        print(f"⚠️  المستخدم '{username}' غير موجود")
        
        # إذا لم يتم توفير كلمة المرور، اسأل عنها
        if password is None:
            print("هل تريد إنشاء مستخدم جديد؟ (y/n): ", end="")
            choice = input().lower()
            
            if choice == 'y':
                email = input("البريد الإلكتروني: ")
                password = input("كلمة المرور: ")
            else:
                print("❌ لم يتم إنشاء المستخدم")
                return
        else:
            email = f"{username}@example.com"
        
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password
        )
        print(f"✅ تم إنشاء المستخدم '{username}' بنجاح")
    
    # إنشاء أو الحصول على دور Super Admin
    role, created = Role.objects.get_or_create(
        name='super_admin',
        defaults={
            'display_name': 'Super Admin',
            'is_active': True,
            'priority': 100,
            'can_access_admin_panel': True,
            'can_manage_users': True,
            'can_manage_brokers': True,
            'can_manage_properties': True,
            'can_approve_content': True,
            'can_view_statistics': True,
            'can_export_data': True,
            'can_manage_settings': True,
            'can_send_notifications': True,
            'can_moderate_users': True,
            'can_issue_warnings': True,
            'can_suspend_users': True,
            'can_delete_users': True,
        }
    )
    
    if created:
        print("✅ تم إنشاء دور Super Admin")
    else:
        print("✅ دور Super Admin موجود بالفعل")
    
    # تعيين الدور للمستخدم
    user_role, role_created = UserRole.objects.get_or_create(
        user=user,
        role=role,
        defaults={'assigned_by': user}
    )
    
    if role_created:
        print(f"✅ تم تعيين دور Super Admin للمستخدم '{username}'")
    else:
        print(f"⚠️  المستخدم '{username}' لديه بالفعل دور Super Admin")
    
    # عرض المعلومات
    print(f"\n🎉 معلومات المستخدم:")
    print(f"   اسم المستخدم: {user.username}")
    print(f"   البريد: {user.email}")
    print(f"   هو Superuser: {user.is_superuser}")
    print(f"   هو Staff: {user.is_staff}")
    print(f"   الدور: {role.display_name}")
    
    print(f"\n🔗 روابط الوصول:")
    print(f"   لوحة التحكم المركزية: /super-admin/")
    print(f"   لوحة الإدارة العادية: /admin-panel/")
    print(f"   Django Admin: /admin/")
    
    return user


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("الاستخدام: python create_super_admin.py <username> [password]")
        print("مثال: python create_super_admin.py SuperAdmin 12345")
        sys.exit(1)
    
    username = sys.argv[1]
    password = sys.argv[2] if len(sys.argv) > 2 else None
    create_super_admin(username, password)