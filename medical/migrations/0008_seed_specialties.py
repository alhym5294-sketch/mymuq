# -*- coding: utf-8 -*-
# بذر التخصصات الطبية الافتراضية — idempotent (get_or_create)

from django.db import migrations


SPECIALTIES = [
    ('باطنية عامة', 'General Medicine'),
    ('أمراض القلب', 'Cardiology'),
    ('الأمراض الصدرية', 'Pulmonology'),
    ('أمراض الجهاز الهضمي', 'Gastroenterology'),
    ('غدد صماء وسكري', 'Endocrinology'),
    ('أمراض الكلى', 'Nephrology'),
    ('أمراض الروماتيزم', 'Rheumatology'),
    ('أمراض الدم', 'Hematology'),
    ('الأمراض العصبية', 'Neurology'),
    ('الطب النفسي', 'Psychiatry'),
    ('الأمراض الجلدية', 'Dermatology'),
    ('أمراض العيون', 'Ophthalmology'),
    ('أمراض الأنف والأذن والحنجرة', 'ENT'),
    ('أمراض الأسنان', 'Dentistry'),
    ('أمراض العظام', 'Orthopedics'),
    ('الجراحة العامة', 'General Surgery'),
    ('جراحة العظام', 'Orthopedic Surgery'),
    ('جراحة الأعصاب', 'Neurosurgery'),
    ('جراحة القلب', 'Cardiac Surgery'),
    ('التوليد وأمراض النساء', 'Obstetrics & Gynecology'),
    ('الأطفال وحديثي الولادة', 'Pediatrics'),
    ('التخدير والعناية المركزة', 'Anesthesiology & ICU'),
    ('الأشعة التشخيصية', 'Radiology'),
    ('الأمراض البولية', 'Urology'),
    ('جراحة التجميل', 'Plastic Surgery'),
    ('أمراض الأوعية الدموية', 'Vascular Surgery'),
    ('الأمراض المعدية', 'Infectious Diseases'),
    ('الطب الطبيعي والتأهيل', 'Physical Medicine'),
    ('الطب الشرعي', 'Forensic Medicine'),
    ('أمراض الطوارئ', 'Emergency Medicine'),
]


def seed_specialties(apps, schema_editor):
    Specialty = apps.get_model('medical', 'Specialty')
    for name, name_en in SPECIALTIES:
        Specialty.objects.get_or_create(name=name, defaults={'name_en': name_en})


def unseed_specialties(apps, schema_editor):
    Specialty = apps.get_model('medical', 'Specialty')
    Specialty.objects.filter(name__in=[s[0] for s in SPECIALTIES]).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('medical', '0007_department_head_doctor'),
    ]

    operations = [
        migrations.RunPython(seed_specialties, unseed_specialties),
    ]
