# -*- coding: utf-8 -*-
"""
DALAL GLOBAL GYM - Seed Data
Initial data for countries, categories, and sample gyms
"""

from django.db import models
from .global_gym_models import (
    GlobalGymCountry as Country,
    GlobalGymCity as City,
    GymCategory,
    GlobalGym,
)


def seed_countries():
    """Seed countries data"""
    countries_data = [
        # Middle East & North Africa
        {'iso_code': 'IQ', 'name_ar': 'العراق', 'name_en': 'Iraq', 'flag_emoji': '🇮🇶', 'currency_code': 'IQD', 'calling_code': '+964', 'region': 'Middle East', 'display_order': 1},
        {'iso_code': 'SA', 'name_ar': 'السعودية', 'name_en': 'Saudi Arabia', 'flag_emoji': '🇸🇦', 'currency_code': 'SAR', 'calling_code': '+966', 'region': 'Middle East', 'display_order': 2},
        {'iso_code': 'AE', 'name_ar': 'الإمارات', 'name_en': 'United Arab Emirates', 'flag_emoji': '🇦🇪', 'currency_code': 'AED', 'calling_code': '+971', 'region': 'Middle East', 'display_order': 3},
        {'iso_code': 'TR', 'name_ar': 'تركيا', 'name_en': 'Turkey', 'flag_emoji': '🇹🇷', 'currency_code': 'TRY', 'calling_code': '+90', 'region': 'Middle East', 'display_order': 4},
        {'iso_code': 'EG', 'name_ar': 'مصر', 'name_en': 'Egypt', 'flag_emoji': '🇪🇬', 'currency_code': 'EGP', 'calling_code': '+20', 'region': 'Middle East', 'display_order': 5},
        {'iso_code': 'JO', 'name_ar': 'الأردن', 'name_en': 'Jordan', 'flag_emoji': '🇯🇴', 'currency_code': 'JOD', 'calling_code': '+962', 'region': 'Middle East', 'display_order': 6},
        {'iso_code': 'KW', 'name_ar': 'الكويت', 'name_en': 'Kuwait', 'flag_emoji': '🇰🇼', 'currency_code': 'KWD', 'calling_code': '+965', 'region': 'Middle East', 'display_order': 7},
        {'iso_code': 'QA', 'name_ar': 'قطر', 'name_en': 'Qatar', 'flag_emoji': '🇶🇦', 'currency_code': 'QAR', 'calling_code': '+974', 'region': 'Middle East', 'display_order': 8},
        {'iso_code': 'BH', 'name_ar': 'البحرين', 'name_en': 'Bahrain', 'flag_emoji': '🇧🇭', 'currency_code': 'BHD', 'calling_code': '+973', 'region': 'Middle East', 'display_order': 9},
        {'iso_code': 'OM', 'name_ar': 'عمان', 'name_en': 'Oman', 'flag_emoji': '🇴🇲', 'currency_code': 'OMR', 'calling_code': '+968', 'region': 'Middle East', 'display_order': 10},
        {'iso_code': 'LB', 'name_ar': 'لبنان', 'name_en': 'Lebanon', 'flag_emoji': '🇱🇧', 'currency_code': 'LBP', 'calling_code': '+961', 'region': 'Middle East', 'display_order': 11},
        {'iso_code': 'SY', 'name_ar': 'سوريا', 'name_en': 'Syria', 'flag_emoji': '🇸🇾', 'currency_code': 'SYP', 'calling_code': '+963', 'region': 'Middle East', 'display_order': 12},
        {'iso_code': 'YE', 'name_ar': 'اليمن', 'name_en': 'Yemen', 'flag_emoji': '🇾🇪', 'currency_code': 'YER', 'calling_code': '+967', 'region': 'Middle East', 'display_order': 13},
        {'iso_code': 'PS', 'name_ar': 'فلسطين', 'name_en': 'Palestine', 'flag_emoji': '🇵🇸', 'currency_code': 'ILS', 'calling_code': '+970', 'region': 'Middle East', 'display_order': 14},
        {'iso_code': 'MA', 'name_ar': 'المغرب', 'name_en': 'Morocco', 'flag_emoji': '🇲🇦', 'currency_code': 'MAD', 'calling_code': '+212', 'region': 'North Africa', 'display_order': 15},
        {'iso_code': 'DZ', 'name_ar': 'الجزائر', 'name_en': 'Algeria', 'flag_emoji': '🇩🇿', 'currency_code': 'DZD', 'calling_code': '+213', 'region': 'North Africa', 'display_order': 16},
        {'iso_code': 'TN', 'name_ar': 'تونس', 'name_en': 'Tunisia', 'flag_emoji': '🇹🇳', 'currency_code': 'TND', 'calling_code': '+216', 'region': 'North Africa', 'display_order': 17},
        {'iso_code': 'LY', 'name_ar': 'ليبيا', 'name_en': 'Libya', 'flag_emoji': '🇱🇾', 'currency_code': 'LYD', 'calling_code': '+218', 'region': 'North Africa', 'display_order': 18},
        {'iso_code': 'SD', 'name_ar': 'السودان', 'name_en': 'Sudan', 'flag_emoji': '🇸🇩', 'currency_code': 'SDG', 'calling_code': '+249', 'region': 'North Africa', 'display_order': 19},
        {'iso_code': 'MR', 'name_ar': 'موريتانيا', 'name_en': 'Mauritania', 'flag_emoji': '🇲🇷', 'currency_code': 'MRU', 'calling_code': '+222', 'region': 'North Africa', 'display_order': 20},
        
        # Europe
        {'iso_code': 'GB', 'name_ar': 'بريطانيا', 'name_en': 'United Kingdom', 'flag_emoji': '🇬🇧', 'currency_code': 'GBP', 'calling_code': '+44', 'region': 'Europe', 'display_order': 21},
        {'iso_code': 'DE', 'name_ar': 'ألمانيا', 'name_en': 'Germany', 'flag_emoji': '🇩🇪', 'currency_code': 'EUR', 'calling_code': '+49', 'region': 'Europe', 'display_order': 22},
        {'iso_code': 'FR', 'name_ar': 'فرنسا', 'name_en': 'France', 'flag_emoji': '🇫🇷', 'currency_code': 'EUR', 'calling_code': '+33', 'region': 'Europe', 'display_order': 23},
        {'iso_code': 'IT', 'name_ar': 'إيطاليا', 'name_en': 'Italy', 'flag_emoji': '🇮🇹', 'currency_code': 'EUR', 'calling_code': '+39', 'region': 'Europe', 'display_order': 24},
        {'iso_code': 'ES', 'name_ar': 'إسبانيا', 'name_en': 'Spain', 'flag_emoji': '🇪🇸', 'currency_code': 'EUR', 'calling_code': '+34', 'region': 'Europe', 'display_order': 25},
        {'iso_code': 'NL', 'name_ar': 'هولندا', 'name_en': 'Netherlands', 'flag_emoji': '🇳🇱', 'currency_code': 'EUR', 'calling_code': '+31', 'region': 'Europe', 'display_order': 26},
        {'iso_code': 'BE', 'name_ar': 'بلجيكا', 'name_en': 'Belgium', 'flag_emoji': '🇧🇪', 'currency_code': 'EUR', 'calling_code': '+32', 'region': 'Europe', 'display_order': 27},
        {'iso_code': 'CH', 'name_ar': 'سويسرا', 'name_en': 'Switzerland', 'flag_emoji': '🇨🇭', 'currency_code': 'CHF', 'calling_code': '+41', 'region': 'Europe', 'display_order': 28},
        {'iso_code': 'AT', 'name_ar': 'النمسا', 'name_en': 'Austria', 'flag_emoji': '🇦🇹', 'currency_code': 'EUR', 'calling_code': '+43', 'region': 'Europe', 'display_order': 29},
        {'iso_code': 'SE', 'name_ar': 'السويد', 'name_en': 'Sweden', 'flag_emoji': '🇸🇪', 'currency_code': 'SEK', 'calling_code': '+46', 'region': 'Europe', 'display_order': 30},
        {'iso_code': 'NO', 'name_ar': 'النرويج', 'name_en': 'Norway', 'flag_emoji': '🇳🇴', 'currency_code': 'NOK', 'calling_code': '+47', 'region': 'Europe', 'display_order': 31},
        {'iso_code': 'DK', 'name_ar': 'الدنمارك', 'name_en': 'Denmark', 'flag_emoji': '🇩🇰', 'currency_code': 'DKK', 'calling_code': '+45', 'region': 'Europe', 'display_order': 32},
        {'iso_code': 'FI', 'name_ar': 'فنلندا', 'name_en': 'Finland', 'flag_emoji': '🇫🇮', 'currency_code': 'EUR', 'calling_code': '+358', 'region': 'Europe', 'display_order': 33},
        {'iso_code': 'PL', 'name_ar': 'بولندا', 'name_en': 'Poland', 'flag_emoji': '🇵🇱', 'currency_code': 'PLN', 'calling_code': '+48', 'region': 'Europe', 'display_order': 34},
        {'iso_code': 'CZ', 'name_ar': 'التشيك', 'name_en': 'Czech Republic', 'flag_emoji': '🇨🇿', 'currency_code': 'CZK', 'calling_code': '+420', 'region': 'Europe', 'display_order': 35},
        {'iso_code': 'HU', 'name_ar': 'المجر', 'name_en': 'Hungary', 'flag_emoji': '🇭🇺', 'currency_code': 'HUF', 'calling_code': '+36', 'region': 'Europe', 'display_order': 36},
        {'iso_code': 'RO', 'name_ar': 'رومانيا', 'name_en': 'Romania', 'flag_emoji': '🇷🇴', 'currency_code': 'RON', 'calling_code': '+40', 'region': 'Europe', 'display_order': 37},
        {'iso_code': 'BG', 'name_ar': 'بلغاريا', 'name_en': 'Bulgaria', 'flag_emoji': '🇧🇬', 'currency_code': 'BGN', 'calling_code': '+359', 'region': 'Europe', 'display_order': 38},
        {'iso_code': 'GR', 'name_ar': 'اليونان', 'name_en': 'Greece', 'flag_emoji': '🇬🇷', 'currency_code': 'EUR', 'calling_code': '+30', 'region': 'Europe', 'display_order': 39},
        {'iso_code': 'PT', 'name_ar': 'البرتغال', 'name_en': 'Portugal', 'flag_emoji': '🇵🇹', 'currency_code': 'EUR', 'calling_code': '+351', 'region': 'Europe', 'display_order': 40},
        {'iso_code': 'IE', 'name_ar': 'أيرلندا', 'name_en': 'Ireland', 'flag_emoji': '🇮🇪', 'currency_code': 'EUR', 'calling_code': '+353', 'region': 'Europe', 'display_order': 41},
        {'iso_code': 'RU', 'name_ar': 'روسيا', 'name_en': 'Russia', 'flag_emoji': '🇷🇺', 'currency_code': 'RUB', 'calling_code': '+7', 'region': 'Europe', 'display_order': 42},
        
        # North America
        {'iso_code': 'US', 'name_ar': 'الولايات المتحدة', 'name_en': 'United States', 'flag_emoji': '🇺🇸', 'currency_code': 'USD', 'calling_code': '+1', 'region': 'North America', 'display_order': 43},
        {'iso_code': 'CA', 'name_ar': 'كندا', 'name_en': 'Canada', 'flag_emoji': '🇨🇦', 'currency_code': 'CAD', 'calling_code': '+1', 'region': 'North America', 'display_order': 44},
        {'iso_code': 'MX', 'name_ar': 'المكسيك', 'name_en': 'Mexico', 'flag_emoji': '🇲🇽', 'currency_code': 'MXN', 'calling_code': '+52', 'region': 'North America', 'display_order': 45},
        
        # South America
        {'iso_code': 'BR', 'name_ar': 'البرازيل', 'name_en': 'Brazil', 'flag_emoji': '🇧🇷', 'currency_code': 'BRL', 'calling_code': '+55', 'region': 'South America', 'display_order': 46},
        {'iso_code': 'AR', 'name_ar': 'الأرجنتين', 'name_en': 'Argentina', 'flag_emoji': '🇦🇷', 'currency_code': 'ARS', 'calling_code': '+54', 'region': 'South America', 'display_order': 47},
        {'iso_code': 'CO', 'name_ar': 'كولومبيا', 'name_en': 'Colombia', 'flag_emoji': '🇨🇴', 'currency_code': 'COP', 'calling_code': '+57', 'region': 'South America', 'display_order': 48},
        {'iso_code': 'CL', 'name_ar': 'تشيلي', 'name_en': 'Chile', 'flag_emoji': '🇨🇱', 'currency_code': 'CLP', 'calling_code': '+56', 'region': 'South America', 'display_order': 49},
        {'iso_code': 'PE', 'name_ar': 'بيرو', 'name_en': 'Peru', 'flag_emoji': '🇵🇪', 'currency_code': 'PEN', 'calling_code': '+51', 'region': 'South America', 'display_order': 50},
        
        # Asia
        {'iso_code': 'JP', 'name_ar': 'اليابان', 'name_en': 'Japan', 'flag_emoji': '🇯🇵', 'currency_code': 'JPY', 'calling_code': '+81', 'region': 'Asia', 'display_order': 51},
        {'iso_code': 'CN', 'name_ar': 'الصين', 'name_en': 'China', 'flag_emoji': '🇨🇳', 'currency_code': 'CNY', 'calling_code': '+86', 'region': 'Asia', 'display_order': 52},
        {'iso_code': 'KR', 'name_ar': 'كوريا الجنوبية', 'name_en': 'South Korea', 'flag_emoji': '🇰🇷', 'currency_code': 'KRW', 'calling_code': '+82', 'region': 'Asia', 'display_order': 53},
        {'iso_code': 'IN', 'name_ar': 'الهند', 'name_en': 'India', 'flag_emoji': '🇮🇳', 'currency_code': 'INR', 'calling_code': '+91', 'region': 'Asia', 'display_order': 54},
        {'iso_code': 'TH', 'name_ar': 'تايلاند', 'name_en': 'Thailand', 'flag_emoji': '🇹🇭', 'currency_code': 'THB', 'calling_code': '+66', 'region': 'Asia', 'display_order': 55},
        {'iso_code': 'VN', 'name_ar': 'فيتنام', 'name_en': 'Vietnam', 'flag_emoji': '🇻🇳', 'currency_code': 'VND', 'calling_code': '+84', 'region': 'Asia', 'display_order': 56},
        {'iso_code': 'ID', 'name_ar': 'إندونيسيا', 'name_en': 'Indonesia', 'flag_emoji': '🇮🇩', 'currency_code': 'IDR', 'calling_code': '+62', 'region': 'Asia', 'display_order': 57},
        {'iso_code': 'MY', 'name_ar': 'ماليزيا', 'name_en': 'Malaysia', 'flag_emoji': '🇲🇾', 'currency_code': 'MYR', 'calling_code': '+60', 'region': 'Asia', 'display_order': 58},
        {'iso_code': 'SG', 'name_ar': 'سنغافورة', 'name_en': 'Singapore', 'flag_emoji': '🇸🇬', 'currency_code': 'SGD', 'calling_code': '+65', 'region': 'Asia', 'display_order': 59},
        {'iso_code': 'PH', 'name_ar': 'الفلبين', 'name_en': 'Philippines', 'flag_emoji': '🇵🇭', 'currency_code': 'PHP', 'calling_code': '+63', 'region': 'Asia', 'display_order': 60},
        {'iso_code': 'PK', 'name_ar': 'باكستان', 'name_en': 'Pakistan', 'flag_emoji': '🇵🇰', 'currency_code': 'PKR', 'calling_code': '+92', 'region': 'Asia', 'display_order': 61},
        {'iso_code': 'BD', 'name_ar': 'بنغلاديش', 'name_en': 'Bangladesh', 'flag_emoji': '🇧🇩', 'currency_code': 'BDT', 'calling_code': '+880', 'region': 'Asia', 'display_order': 62},
        {'iso_code': 'LK', 'name_ar': 'سريلانكا', 'name_en': 'Sri Lanka', 'flag_emoji': '🇱🇰', 'currency_code': 'LKR', 'calling_code': '+94', 'region': 'Asia', 'display_order': 63},
        
        # Oceania
        {'iso_code': 'AU', 'name_ar': 'أستراليا', 'name_en': 'Australia', 'flag_emoji': '🇦🇺', 'currency_code': 'AUD', 'calling_code': '+61', 'region': 'Oceania', 'display_order': 64},
        {'iso_code': 'NZ', 'name_ar': 'نيوزيلندا', 'name_en': 'New Zealand', 'flag_emoji': '🇳🇿', 'currency_code': 'NZD', 'calling_code': '+64', 'region': 'Oceania', 'display_order': 65},
        
        # Africa
        {'iso_code': 'ZA', 'name_ar': 'جنوب أفريقيا', 'name_en': 'South Africa', 'flag_emoji': '🇿🇦', 'currency_code': 'ZAR', 'calling_code': '+27', 'region': 'Africa', 'display_order': 66},
        {'iso_code': 'NG', 'name_ar': 'نيجيريا', 'name_en': 'Nigeria', 'flag_emoji': '🇳🇬', 'currency_code': 'NGN', 'calling_code': '+234', 'region': 'Africa', 'display_order': 67},
        {'iso_code': 'KE', 'name_ar': 'كينيا', 'name_en': 'Kenya', 'flag_emoji': '🇰🇪', 'currency_code': 'KES', 'calling_code': '+254', 'region': 'Africa', 'display_order': 68},
        {'iso_code': 'ET', 'name_ar': 'إثيوبيا', 'name_en': 'Ethiopia', 'flag_emoji': '🇪🇹', 'currency_code': 'ETB', 'calling_code': '+251', 'region': 'Africa', 'display_order': 69},
        {'iso_code': 'GH', 'name_ar': 'غانا', 'name_en': 'Ghana', 'flag_emoji': '🇬🇭', 'currency_code': 'GHS', 'calling_code': '+233', 'region': 'Africa', 'display_order': 70},
        {'iso_code': 'TZ', 'name_ar': 'تنزانيا', 'name_en': 'Tanzania', 'flag_emoji': '🇹🇿', 'currency_code': 'TZS', 'calling_code': '+255', 'region': 'Africa', 'display_order': 71},
        {'iso_code': 'UG', 'name_ar': 'أوغندا', 'name_en': 'Uganda', 'flag_emoji': '🇺🇬', 'currency_code': 'UGX', 'calling_code': '+256', 'region': 'Africa', 'display_order': 72},
        {'iso_code': 'RW', 'name_ar': 'رواندا', 'name_en': 'Rwanda', 'flag_emoji': '🇷🇼', 'currency_code': 'RWF', 'calling_code': '+250', 'region': 'Africa', 'display_order': 73},
    ]
    
    for country_data in countries_data:
        Country.objects.update_or_create(
            iso_code=country_data['iso_code'],
            defaults=country_data
        )
    
    return len(countries_data)


def seed_categories():
    """Seed gym categories"""
    categories_data = [
        {'category_type': 'gym', 'name_ar': 'صالات رياضية', 'name_en': 'Gyms', 'icon': '🏋️', 'display_order': 1},
        {'category_type': 'fitness', 'name_ar': 'مراكز اللياقة البدنية', 'name_en': 'Fitness Centers', 'icon': '💪', 'display_order': 2},
        {'category_type': 'bodybuilding', 'name_ar': 'أندية كمال الأجسام', 'name_en': 'Bodybuilding Clubs', 'icon': '🏋️', 'display_order': 3},
        {'category_type': 'crossfit', 'name_ar': 'مراكز كروس فت', 'name_en': 'CrossFit', 'icon': '🏃', 'display_order': 4},
        {'category_type': 'boxing', 'name_ar': 'أندية الملاكمة', 'name_en': 'Boxing Clubs', 'icon': '🥊', 'display_order': 5},
        {'category_type': 'martial_arts', 'name_ar': 'مراكز الفنون القتالية', 'name_en': 'Martial Arts', 'icon': '🥋', 'display_order': 6},
        {'category_type': 'swimming', 'name_ar': 'أندية السباحة', 'name_en': 'Swimming Clubs', 'icon': '🏊', 'display_order': 7},
        {'category_type': 'yoga', 'name_ar': 'استوديوهات اليوغا', 'name_en': 'Yoga Studios', 'icon': '🧘', 'display_order': 8},
        {'category_type': 'pilates', 'name_ar': 'استوديوهات البيلاتس', 'name_en': 'Pilates Studios', 'icon': '🤸', 'display_order': 9},
        {'category_type': 'personal_training', 'name_ar': 'التدريب الشخصي', 'name_en': 'Personal Training', 'icon': '👤', 'display_order': 10},
        {'category_type': 'sports', 'name_ar': 'الأندية الرياضية', 'name_en': 'Sports Clubs', 'icon': '⚽', 'display_order': 11},
        {'category_type': 'women_fitness', 'name_ar': 'مراكز اللياقة النسائية', 'name_en': 'Women Fitness Centers', 'icon': '👩', 'display_order': 12},
        {'category_type': 'men_fitness', 'name_ar': 'مراكز اللياقة الرجالية', 'name_en': 'Men Fitness Centers', 'icon': '👨', 'display_order': 13},
        {'category_type': 'mixed_fitness', 'name_ar': 'المراكز المختلطة', 'name_en': 'Mixed Fitness Centers', 'icon': '👥', 'display_order': 14},
    ]
    
    for category_data in categories_data:
        GymCategory.objects.update_or_create(
            category_type=category_data['category_type'],
            defaults=category_data
        )
    
    return len(categories_data)


def seed_cities():
    """Seed major cities for each country"""
    cities_data = [
        # Iraq
        {'country': 'IQ', 'name_ar': 'بغداد', 'name_en': 'Baghdad', 'is_capital': True, 'display_order': 1},
        {'country': 'IQ', 'name_ar': 'البصرة', 'name_en': 'Basra', 'is_capital': False, 'display_order': 2},
        {'country': 'IQ', 'name_ar': 'أربيل', 'name_en': 'Erbil', 'is_capital': False, 'display_order': 3},
        {'country': 'IQ', 'name_ar': 'النجف', 'name_en': 'Najaf', 'is_capital': False, 'display_order': 4},
        {'country': 'IQ', 'name_ar': 'كربلاء', 'name_en': 'Karbala', 'is_capital': False, 'display_order': 5},
        {'country': 'IQ', 'name_ar': 'الموصل', 'name_en': 'Mosul', 'is_capital': False, 'display_order': 6},
        {'country': 'IQ', 'name_ar': 'الناصرية', 'name_en': 'Nasiriyah', 'is_capital': False, 'display_order': 7},
        {'country': 'IQ', 'name_ar': 'الكوت', 'name_en': 'Kut', 'is_capital': False, 'display_order': 8},
        {'country': 'IQ', 'name_ar': 'ذي قار', 'name_en': 'Dhi Qar', 'is_capital': False, 'display_order': 9},
        {'country': 'IQ', 'name_ar': 'العمارة', 'name_en': 'Amarah', 'is_capital': False, 'display_order': 10},
        
        # Saudi Arabia
        {'country': 'SA', 'name_ar': 'الرياض', 'name_en': 'Riyadh', 'is_capital': True, 'display_order': 1},
        {'country': 'SA', 'name_ar': 'جدة', 'name_en': 'Jeddah', 'is_capital': False, 'display_order': 2},
        {'country': 'SA', 'name_ar': 'مكة المكرمة', 'name_en': 'Mecca', 'is_capital': False, 'display_order': 3},
        {'country': 'SA', 'name_ar': 'المدينة المنورة', 'name_en': 'Medina', 'is_capital': False, 'display_order': 4},
        {'country': 'SA', 'name_ar': 'الدمام', 'name_en': 'Dammam', 'is_capital': False, 'display_order': 5},
        {'country': 'SA', 'name_ar': 'الخبر', 'name_en': 'Khobar', 'is_capital': False, 'display_order': 6},
        {'country': 'SA', 'name_ar': 'تبوك', 'name_en': 'Tabuk', 'is_capital': False, 'display_order': 7},
        {'country': 'SA', 'name_ar': 'أبها', 'name_en': 'Abha', 'is_capital': False, 'display_order': 8},
        {'country': 'SA', 'name_ar': 'ينبع', 'name_en': 'Yanbu', 'is_capital': False, 'display_order': 9},
        {'country': 'SA', 'name_ar': 'خميس مشيط', 'name_en': 'Khamis Mushait', 'is_capital': False, 'display_order': 10},
        
        # UAE
        {'country': 'AE', 'name_ar': 'دبي', 'name_en': 'Dubai', 'is_capital': False, 'display_order': 1},
        {'country': 'AE', 'name_ar': 'أبوظبي', 'name_en': 'Abu Dhabi', 'is_capital': True, 'display_order': 2},
        {'country': 'AE', 'name_ar': 'الشارقة', 'name_en': 'Sharjah', 'is_capital': False, 'display_order': 3},
        {'country': 'AE', 'name_ar': 'عجمان', 'name_en': 'Ajman', 'is_capital': False, 'display_order': 4},
        {'country': 'AE', 'name_ar': 'رأس الخيمة', 'name_en': 'Ras Al Khaimah', 'is_capital': False, 'display_order': 5},
        {'country': 'AE', 'name_ar': 'الفجيرة', 'name_en': 'Fujairah', 'is_capital': False, 'display_order': 6},
        {'country': 'AE', 'name_ar': 'أم القيوين', 'name_en': 'Umm Al Quwain', 'is_capital': False, 'display_order': 7},
        
        # Turkey
        {'country': 'TR', 'name_ar': 'إسطنبول', 'name_en': 'Istanbul', 'is_capital': False, 'display_order': 1},
        {'country': 'TR', 'name_ar': 'أنقرة', 'name_en': 'Ankara', 'is_capital': True, 'display_order': 2},
        {'country': 'TR', 'name_ar': 'إزمير', 'name_en': 'Izmir', 'is_capital': False, 'display_order': 3},
        {'country': 'TR', 'name_ar': 'أنطاليا', 'name_en': 'Antalya', 'is_capital': False, 'display_order': 4},
        {'country': 'TR', 'name_ar': 'بورصة', 'name_en': 'Bursa', 'is_capital': False, 'display_order': 5},
        {'country': 'TR', 'name_ar': 'أضنة', 'name_en': 'Adana', 'is_capital': False, 'display_order': 6},
        {'country': 'TR', 'name_ar': 'غازي عنتاب', 'name_en': 'Gaziantep', 'is_capital': False, 'display_order': 7},
        {'country': 'TR', 'name_ar': 'قونية', 'name_en': 'Konya', 'is_capital': False, 'display_order': 8},
        {'country': 'TR', 'name_ar': 'مرسين', 'name_en': 'Mersin', 'is_capital': False, 'display_order': 9},
        {'country': 'TR', 'name_ar': 'ديار بكر', 'name_en': 'Diyarbakir', 'is_capital': False, 'display_order': 10},
        
        # Egypt
        {'country': 'EG', 'name_ar': 'القاهرة', 'name_en': 'Cairo', 'is_capital': True, 'display_order': 1},
        {'country': 'EG', 'name_ar': 'الإسكندرية', 'name_en': 'Alexandria', 'is_capital': False, 'display_order': 2},
        {'country': 'EG', 'name_ar': 'الجيزة', 'name_en': 'Giza', 'is_capital': False, 'display_order': 3},
        {'country': 'EG', 'name_ar': 'المنصورة', 'name_en': 'Mansoura', 'is_capital': False, 'display_order': 4},
        {'country': 'EG', 'name_ar': 'طنطا', 'name_en': 'Tanta', 'is_capital': False, 'display_order': 5},
        {'country': 'EG', 'name_ar': 'أسيوط', 'name_en': 'Asyut', 'is_capital': False, 'display_order': 6},
        {'country': 'EG', 'name_ar': 'بورسعيد', 'name_en': 'Port Said', 'is_capital': False, 'display_order': 7},
        {'country': 'EG', 'name_ar': 'سوهاج', 'name_en': 'Sohag', 'is_capital': False, 'display_order': 8},
        {'country': 'EG', 'name_ar': 'الزقازيق', 'name_en': 'Zagazig', 'is_capital': False, 'display_order': 9},
        {'country': 'EG', 'name_ar': 'الأقصر', 'name_en': 'Luxor', 'is_capital': False, 'display_order': 10},
        
        # UK
        {'country': 'GB', 'name_ar': 'لندن', 'name_en': 'London', 'is_capital': True, 'display_order': 1},
        {'country': 'GB', 'name_ar': 'مانشستر', 'name_en': 'Manchester', 'is_capital': False, 'display_order': 2},
        {'country': 'GB', 'name_ar': 'برمنغهام', 'name_en': 'Birmingham', 'is_capital': False, 'display_order': 3},
        {'country': 'GB', 'name_ar': 'ليفربول', 'name_en': 'Liverpool', 'is_capital': False, 'display_order': 4},
        {'country': 'GB', 'name_ar': 'إدنبرة', 'name_en': 'Edinburgh', 'is_capital': False, 'display_order': 5},
        {'country': 'GB', 'name_ar': 'غلاسكو', 'name_en': 'Glasgow', 'is_capital': False, 'display_order': 6},
        {'country': 'GB', 'name_ar': 'بريستول', 'name_en': 'Bristol', 'is_capital': False, 'display_order': 7},
        {'country': 'GB', 'name_ar': 'ليدز', 'name_en': 'Leeds', 'is_capital': False, 'display_order': 8},
        {'country': 'GB', 'name_ar': 'شيفيلد', 'name_en': 'Sheffield', 'is_capital': False, 'display_order': 9},
        {'country': 'GB', 'name_ar': 'نيوكاسل', 'name_en': 'Newcastle', 'is_capital': False, 'display_order': 10},
        
        # Germany
        {'country': 'DE', 'name_ar': 'برلين', 'name_en': 'Berlin', 'is_capital': True, 'display_order': 1},
        {'country': 'DE', 'name_ar': 'ميونخ', 'name_en': 'Munich', 'is_capital': False, 'display_order': 2},
        {'country': 'DE', 'name_ar': 'هامبورغ', 'name_en': 'Hamburg', 'is_capital': False, 'display_order': 3},
        {'country': 'DE', 'name_ar': 'فرانكفورت', 'name_en': 'Frankfurt', 'is_capital': False, 'display_order': 4},
        {'country': 'DE', 'name_ar': 'كولونيا', 'name_en': 'Cologne', 'is_capital': False, 'display_order': 5},
        {'country': 'DE', 'name_ar': 'شتوتغارت', 'name_en': 'Stuttgart', 'is_capital': False, 'display_order': 6},
        {'country': 'DE', 'name_ar': 'دوسلدورف', 'name_en': 'Düsseldorf', 'is_capital': False, 'display_order': 7},
        {'country': 'DE', 'name_ar': 'لايبزيغ', 'name_en': 'Leipzig', 'is_capital': False, 'display_order': 8},
        {'country': 'DE', 'name_ar': 'دورتموند', 'name_en': 'Dortmund', 'is_capital': False, 'display_order': 9},
        {'country': 'DE', 'name_ar': 'إيسن', 'name_en': 'Essen', 'is_capital': False, 'display_order': 10},
        
        # USA
        {'country': 'US', 'name_ar': 'نيويورك', 'name_en': 'New York', 'is_capital': False, 'display_order': 1},
        {'country': 'US', 'name_ar': 'لوس أنجلوس', 'name_en': 'Los Angeles', 'is_capital': False, 'display_order': 2},
        {'country': 'US', 'name_ar': 'شيكاغو', 'name_en': 'Chicago', 'is_capital': False, 'display_order': 3},
        {'country': 'US', 'name_ar': 'هيوستن', 'name_en': 'Houston', 'is_capital': False, 'display_order': 4},
        {'country': 'US', 'name_ar': 'فينيكس', 'name_en': 'Phoenix', 'is_capital': False, 'display_order': 5},
        {'country': 'US', 'name_ar': 'فيلادلفيا', 'name_en': 'Philadelphia', 'is_capital': False, 'display_order': 6},
        {'country': 'US', 'name_ar': 'سان أنطونيو', 'name_en': 'San Antonio', 'is_capital': False, 'display_order': 7},
        {'country': 'US', 'name_ar': 'سان دييغو', 'name_en': 'San Diego', 'is_capital': False, 'display_order': 8},
        {'country': 'US', 'name_ar': 'دالاس', 'name_en': 'Dallas', 'is_capital': False, 'display_order': 9},
        {'country': 'US', 'name_ar': 'سان خوسيه', 'name_en': 'San Jose', 'is_capital': False, 'display_order': 10},
        
        # Japan
        {'country': 'JP', 'name_ar': 'طوكيو', 'name_en': 'Tokyo', 'is_capital': True, 'display_order': 1},
        {'country': 'JP', 'name_ar': 'أوساكا', 'name_en': 'Osaka', 'is_capital': False, 'display_order': 2},
        {'country': 'JP', 'name_ar': 'يوكوهاما', 'name_en': 'Yokohama', 'is_capital': False, 'display_order': 3},
        {'country': 'JP', 'name_ar': 'ناغويا', 'name_en': 'Nagoya', 'is_capital': False, 'display_order': 4},
        {'country': 'JP', 'name_ar': 'سابورو', 'name_en': 'Sapporo', 'is_capital': False, 'display_order': 5},
        {'country': 'JP', 'name_ar': 'كيوتو', 'name_en': 'Kyoto', 'is_capital': False, 'display_order': 6},
        {'country': 'JP', 'name_ar': 'فوكوكا', 'name_en': 'Fukuoka', 'is_capital': False, 'display_order': 7},
        {'country': 'JP', 'name_ar': 'كوبي', 'name_en': 'Kobe', 'is_capital': False, 'display_order': 8},
        {'country': 'JP', 'name_ar': 'كورايوشي', 'name_en': 'Kurashiki', 'is_capital': False, 'display_order': 9},
        {'country': 'JP', 'name_ar': 'أوكاياما', 'name_en': 'Okayama', 'is_capital': False, 'display_order': 10},
        
        # Australia
        {'country': 'AU', 'name_ar': 'سيدني', 'name_en': 'Sydney', 'is_capital': False, 'display_order': 1},
        {'country': 'AU', 'name_ar': 'ملبورن', 'name_en': 'Melbourne', 'is_capital': False, 'display_order': 2},
        {'country': 'AU', 'name_ar': 'بريزبان', 'name_en': 'Brisbane', 'is_capital': False, 'display_order': 3},
        {'country': 'AU', 'name_ar': 'بيرث', 'name_en': 'Perth', 'is_capital': False, 'display_order': 4},
        {'country': 'AU', 'name_ar': 'أديلايد', 'name_en': 'Adelaide', 'is_capital': False, 'display_order': 5},
        {'country': 'AU', 'name_ar': 'كانبرا', 'name_en': 'Canberra', 'is_capital': True, 'display_order': 6},
        {'country': 'AU', 'name_ar': 'هوبارت', 'name_en': 'Hobart', 'is_capital': False, 'display_order': 7},
        {'country': 'AU', 'name_ar': 'داروين', 'name_en': 'Darwin', 'is_capital': False, 'display_order': 8},
        {'country': 'AU', 'name_ar': 'غولد كوست', 'name_en': 'Gold Coast', 'is_capital': False, 'display_order': 9},
        {'country': 'AU', 'name_ar': 'سان فرانسيسكو', 'name_en': 'San Francisco', 'is_capital': False, 'display_order': 10},
    ]
    
    for city_data in cities_data:
        country = Country.objects.get(iso_code=city_data['country'])
        slug = f"{city_data['name_en'].lower().replace(' ', '-')}-{city_data['country'].lower()}"
        City.objects.update_or_create(
            country=country,
            name_ar=city_data['name_ar'],
            defaults={
                'name_en': city_data['name_en'],
                'slug': slug,
                'is_capital': city_data['is_capital'],
                'display_order': city_data['display_order'],
            }
        )
    
    return len(cities_data)


def seed_sample_gyms():
    """Seed sample gyms for testing"""
    # This is just a placeholder - in production, gyms should be added by users
    # or through admin panel
    pass


def run_all_seeds():
    """Run all seed functions"""
    countries_count = seed_countries()
    categories_count = seed_categories()
    cities_count = seed_cities()
    
    return {
        'countries': countries_count,
        'categories': categories_count,
        'cities': cities_count,
    }
