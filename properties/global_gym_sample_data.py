# -*- coding: utf-8 -*-
"""
DALAL GLOBAL GYM - Sample Gyms Data
Create sample gyms for testing
"""

from django.db import models
from .global_gym_models import (
    GlobalGymCountry as Country,
    GlobalGymCity as City,
    GymCategory,
    GlobalGym,
    GymImage,
    GymReview,
)


def create_sample_gyms():
    """Create sample gyms for testing"""
    
    # Get references
    try:
        iraq = Country.objects.get(iso_code='IQ')
        saudi = Country.objects.get(iso_code='SA')
        uae = Country.objects.get(iso_code='AE')
        turkey = Country.objects.get(iso_code='TR')
        egypt = Country.objects.get(iso_code='EG')
        uk = Country.objects.get(iso_code='GB')
        germany = Country.objects.get(iso_code='DE')
        usa = Country.objects.get(iso_code='US')
        japan = Country.objects.get(iso_code='JP')
        australia = Country.objects.get(iso_code='AU')
    except Country.DoesNotExist:
        print("Please run seed_global_gym first")
        return
    
    try:
        baghdad = City.objects.get(name_ar='بغداد')
        basra = City.objects.get(name_ar='البصرة')
        erbil = City.objects.get(name_ar='أربيل')
        riyadh = City.objects.get(name_ar='الرياض')
        jeddah = City.objects.get(name_ar='جدة')
        dubai = City.objects.get(name_ar='دبي')
        istanbul = City.objects.get(name_ar='إسطنبول')
        cairo = City.objects.get(name_ar='القاهرة')
        london = City.objects.get(name_ar='لندن')
        berlin = City.objects.get(name_ar='برلين')
        newyork = City.objects.get(name_ar='نيويورك')
        tokyo = City.objects.get(name_ar='طوكيو')
        sydney = City.objects.get(name_ar='سيدني')
    except City.DoesNotExist:
        print("Please run seed_global_gym first")
        return
    
    try:
        gym_cat = GymCategory.objects.get(category_type='gym')
        fitness_cat = GymCategory.objects.get(category_type='fitness')
        bodybuilding_cat = GymCategory.objects.get(category_type='bodybuilding')
        crossfit_cat = GymCategory.objects.get(category_type='crossfit')
        yoga_cat = GymCategory.objects.get(category_type='yoga')
        swimming_cat = GymCategory.objects.get(category_type='swimming')
        martial_arts_cat = GymCategory.objects.get(category_type='martial_arts')
        pilates_cat = GymCategory.objects.get(category_type='pilates')
        personal_training_cat = GymCategory.objects.get(category_type='personal_training')
    except GymCategory.DoesNotExist:
        print("Please run seed_global_gym first")
        return
    
    # Sample gyms data
    gyms_data = [
        # Iraq
        {
            'name': 'نادي النور الرياضي',
            'category': gym_cat,
            'country': iraq,
            'city': baghdad,
            'address': 'شارع الرشيد، بغداد',
            'district': 'الكرادة',
            'phone': '+964 771 123 4567',
            'email': 'info@alnoor-gym.com',
            'website': 'https://alnoor-gym.com',
            'description': 'نادي رياضي متكامل يقدم أحدث المعدات والتدريب الشخصي',
            'about_us': 'نادي النور الرياضي هو أحد أقدم وأعرق الأندية الرياضية في بغداد، تأسس عام 1990',
            'services': ['تدريب شخصي', 'يوغا', 'كارديو', 'أوزان'],
            'facilities': ['مسبح', 'ساونا', 'غرفة changing', 'موقف سيارات'],
            'opening_hours': {'السبت': '06:00-22:00', 'الأحد': '06:00-22:00', 'الاثنين': '06:00-22:00', 'الثلاثاء': '06:00-22:00', 'الأربعاء': '06:00-22:00', 'الخميس': '06:00-22:00', 'الجمعة': 'مغلق'},
            'is_24_7': False,
            'gym_type': 'independent',
            'capacity': 200,
            'owner_name': 'أحمد محمد',
            'manager_name': 'علي حسن',
            'status': 'active',
            'is_verified': True,
            'is_featured': True,
            'rating': 4.5,
            'reviews_count': 25,
            'latitude': 33.3152,
            'longitude': 44.3661,
        },
        {
            'name': 'جيم القوة',
            'category': fitness_cat,
            'country': iraq,
            'city': basra,
            'address': 'شارع الكورنيش، البصرة',
            'district': 'المعقل',
            'phone': '+964 771 234 5678',
            'description': 'مركز لياقة متطور مع مدربين محترفين',
            'services': ['لياقة', 'تغذية', 'تدريب جماعي'],
            'facilities': ['مسبح', 'صالة'],
            'opening_hours': {'السبت': '05:00-23:00', 'الأحد': '05:00-23:00'},
            'is_24_7': False,
            'gym_type': 'independent',
            'capacity': 150,
            'status': 'active',
            'is_verified': True,
            'rating': 4.2,
            'reviews_count': 18,
        },
        {
            'name': 'نادي أربيل اللياقة',
            'category': fitness_cat,
            'country': iraq,
            'city': erbil,
            'address': 'شارع 60 م، أربيل',
            'district': 'المعيف',
            'phone': '+964 771 345 6789',
            'description': 'مركز لياقة حديث في قلب أربيل',
            'services': ['لياقة', 'يوغا', 'بيلاتس'],
            'facilities': ['صالة'],
            'opening_hours': {'السبت': '06:00-22:00', 'الأحد': '06:00-22:00'},
            'is_24_7': False,
            'gym_type': 'independent',
            'capacity': 180,
            'status': 'active',
            'is_verified': True,
            'rating': 4.7,
            'reviews_count': 32,
        },
        
        # Saudi Arabia
        {
            'name': 'Fitness First Riyadh',
            'category': gym_cat,
            'country': saudi,
            'city': riyadh,
            'address': 'King Fahd Road, Riyadh',
            'district': 'Al Olaya',
            'phone': '+966 11 234 5678',
            'email': 'riyadh@fitnessfirst.com',
            'website': 'https://fitnessfirst.com.sa',
            'description': 'International fitness chain with state-of-the-art equipment',
            'services': ['Personal Training', 'Group Classes', 'Swimming', 'Spa'],
            'facilities': ['Pool', 'Sauna', 'Changing Rooms', 'Parking'],
            'opening_hours': {'Saturday': '06:00-23:00', 'Sunday': '06:00-23:00', 'Monday': '06:00-23:00', 'Tuesday': '06:00-23:00', 'Wednesday': '06:00-23:00', 'Thursday': '06:00-23:00', 'Friday': 'Closed'},
            'is_24_7': False,
            'gym_type': 'chain',
            'capacity': 500,
            'owner_name': 'Fitness First International',
            'status': 'active',
            'is_verified': True,
            'is_featured': True,
            'rating': 4.8,
            'reviews_count': 156,
            'latitude': 24.7136,
            'longitude': 46.6753,
        },
        {
            'name': 'Jeddah Fitness Center',
            'category': fitness_cat,
            'country': saudi,
            'city': jeddah,
            'address': 'Tahlia Street, Jeddah',
            'district': 'Al Hamra',
            'phone': '+966 12 345 6789',
            'description': 'Modern fitness center in the heart of Jeddah',
            'services': ['Fitness', 'Yoga', 'Pilates'],
            'facilities': ['Pool', 'Sauna'],
            'opening_hours': {'Saturday': '06:00-22:00', 'Sunday': '06:00-22:00'},
            'is_24_7': False,
            'gym_type': 'independent',
            'capacity': 250,
            'status': 'active',
            'is_verified': True,
            'rating': 4.5,
            'reviews_count': 89,
        },
        
        # UAE
        {
            'name': "Gold's Gym Dubai",
            'category': gym_cat,
            'country': uae,
            'city': dubai,
            'address': 'Sheikh Zayed Road, Dubai',
            'district': 'Business Bay',
            'phone': '+971 4 123 4567',
            'email': 'dubai@goldsgym.com',
            'website': 'https://goldsgym.ae',
            'description': 'Premium fitness club with world-class facilities',
            'services': ['Personal Training', 'Group Classes', 'Boxing', 'Swimming'],
            'facilities': ['Pool', 'Sauna', 'Changing Rooms', 'Parking', 'Cafe'],
            'opening_hours': {'Saturday': '06:00-23:00', 'Sunday': '06:00-23:00', 'Monday': '06:00-23:00', 'Tuesday': '06:00-23:00', 'Wednesday': '06:00-23:00', 'Thursday': '06:00-23:00', 'Friday': 'Closed'},
            'is_24_7': False,
            'gym_type': 'chain',
            'capacity': 800,
            'owner_name': "Gold's Gym International",
            'status': 'active',
            'is_verified': True,
            'is_featured': True,
            'rating': 4.9,
            'reviews_count': 234,
            'latitude': 25.2048,
            'longitude': 55.2708,
        },
        
        # Turkey
        {
            'name': 'CrossFit Istanbul',
            'category': crossfit_cat,
            'country': turkey,
            'city': istanbul,
            'address': 'Bağdat Caddesi, Istanbul',
            'district': 'Kadıköy',
            'phone': '+90 216 123 4567',
            'description': 'CrossFit gym with certified coaches',
            'services': ['CrossFit', 'Weightlifting', 'Nutrition Coaching'],
            'facilities': ['Rig', 'Barbells', 'Dumbbells', 'Rowing Machines'],
            'opening_hours': {'Saturday': '07:00-21:00', 'Sunday': '07:00-21:00', 'Monday': '07:00-21:00', 'Tuesday': '07:00-21:00', 'Wednesday': '07:00-21:00', 'Thursday': '07:00-21:00', 'Friday': 'Closed'},
            'is_24_7': False,
            'gym_type': 'independent',
            'capacity': 120,
            'status': 'active',
            'is_verified': True,
            'rating': 4.6,
            'reviews_count': 45,
        },
        
        # Egypt
        {
            'name': 'Cairo Fitness Center',
            'category': fitness_cat,
            'country': egypt,
            'city': cairo,
            'address': 'Tahrir Square, Cairo',
            'district': 'Downtown',
            'phone': '+20 2 123 4567',
            'description': 'Modern fitness center in downtown Cairo',
            'services': ['Fitness', 'Yoga', 'Personal Training'],
            'facilities': ['Pool', 'Sauna', 'Changing Rooms'],
            'opening_hours': {'Saturday': '06:00-22:00', 'Sunday': '06:00-22:00'},
            'is_24_7': False,
            'gym_type': 'independent',
            'capacity': 300,
            'status': 'active',
            'is_verified': True,
            'rating': 4.3,
            'reviews_count': 67,
        },
        
        # UK
        {
            'name': 'PureGym London',
            'category': gym_cat,
            'country': uk,
            'city': london,
            'address': 'Oxford Street, London',
            'district': 'West End',
            'phone': '+44 20 1234 5678',
            'email': 'london@puregym.com',
            'website': 'https://puregym.com',
            'description': '24/7 gym with no contract',
            'services': ['Gym', 'Personal Training', 'Classes'],
            'facilities': ['Changing Rooms', 'Showers', 'Parking'],
            'opening_hours': {'Monday': '24:00', 'Tuesday': '24:00', 'Wednesday': '24:00', 'Thursday': '24:00', 'Friday': '24:00', 'Saturday': '24:00', 'Sunday': '24:00'},
            'is_24_7': True,
            'gym_type': 'chain',
            'capacity': 1000,
            'owner_name': 'PureGym Ltd',
            'status': 'active',
            'is_verified': True,
            'is_featured': True,
            'rating': 4.4,
            'reviews_count': 567,
            'latitude': 51.5074,
            'longitude': -0.1278,
        },
        
        # Germany
        {
            'name': 'McFit Berlin',
            'category': fitness_cat,
            'country': germany,
            'city': berlin,
            'address': 'Friedrichstraße, Berlin',
            'district': 'Mitte',
            'phone': '+49 30 1234 5678',
            'description': 'Affordable fitness club with modern equipment',
            'services': ['Fitness', 'Personal Training', 'Group Classes'],
            'facilities': ['Changing Rooms', 'Showers', 'Sauna'],
            'opening_hours': {'Monday': '06:00-23:00', 'Tuesday': '06:00-23:00', 'Wednesday': '06:00-23:00', 'Thursday': '06:00-23:00', 'Friday': '06:00-23:00', 'Saturday': '08:00-20:00', 'Sunday': 'Closed'},
            'is_24_7': False,
            'gym_type': 'chain',
            'capacity': 800,
            'status': 'active',
            'is_verified': True,
            'rating': 4.2,
            'reviews_count': 345,
        },
        
        # USA
        {
            'name': 'Equinox New York',
            'category': gym_cat,
            'country': usa,
            'city': newyork,
            'address': 'Upper East Side, New York',
            'district': 'Manhattan',
            'phone': '+1 212 123 4567',
            'email': 'newyork@equinox.com',
            'website': 'https://equinox.com',
            'description': 'Luxury fitness club with premium amenities',
            'services': ['Personal Training', 'Group Classes', 'Spa', 'Pool', 'Tennis'],
            'facilities': ['Pool', 'Sauna', 'Steam Room', 'Changing Rooms', 'Tennis Courts', 'Spa'],
            'opening_hours': {'Monday': '06:00-22:00', 'Tuesday': '06:00-22:00', 'Wednesday': '06:00-22:00', 'Thursday': '06:00-22:00', 'Friday': '06:00-22:00', 'Saturday': '08:00-20:00', 'Sunday': '08:00-20:00'},
            'is_24_7': False,
            'gym_type': 'chain',
            'capacity': 1500,
            'owner_name': 'Equinox Holdings',
            'status': 'active',
            'is_verified': True,
            'is_featured': True,
            'rating': 4.9,
            'reviews_count': 1234,
            'latitude': 40.7831,
            'longitude': -73.9712,
        },
        
        # Japan
        {
            'name': 'Konami Sports Tokyo',
            'category': fitness_cat,
            'country': japan,
            'city': tokyo,
            'address': 'Shibuya, Tokyo',
            'district': 'Shibuya',
            'phone': '+81 3 1234 5678',
            'description': 'Modern fitness center with Japanese efficiency',
            'services': ['Fitness', 'Yoga', 'Martial Arts'],
            'facilities': ['Changing Rooms', 'Showers', 'Sauna'],
            'opening_hours': {'Monday': '07:00-22:00', 'Tuesday': '07:00-22:00', 'Wednesday': '07:00-22:00', 'Thursday': '07:00-22:00', 'Friday': '07:00-22:00', 'Saturday': '09:00-20:00', 'Sunday': 'Closed'},
            'is_24_7': False,
            'gym_type': 'chain',
            'capacity': 600,
            'status': 'active',
            'is_verified': True,
            'rating': 4.7,
            'reviews_count': 456,
        },
        
        # Australia
        {
            'name': 'Goodlife Sydney',
            'category': gym_cat,
            'country': australia,
            'city': sydney,
            'address': 'George Street, Sydney',
            'district': 'CBD',
            'phone': '+61 2 1234 5678',
            'email': 'sydney@goodlife.com.au',
            'website': 'https://goodlife.com.au',
            'description': '24/7 gym with pool and spa',
            'services': ['Gym', 'Personal Training', 'Classes', 'Swimming'],
            'facilities': ['Pool', 'Sauna', 'Changing Rooms', 'Parking', 'Cafe'],
            'opening_hours': {'Monday': '24:00', 'Tuesday': '24:00', 'Wednesday': '24:00', 'Thursday': '24:00', 'Friday': '24:00', 'Saturday': '24:00', 'Sunday': '24:00'},
            'is_24_7': True,
            'gym_type': 'chain',
            'capacity': 1200,
            'owner_name': 'Goodlife Health Clubs',
            'status': 'active',
            'is_verified': True,
            'is_featured': True,
            'rating': 4.5,
            'reviews_count': 678,
            'latitude': -33.8688,
            'longitude': 151.2093,
        },
    ]
    
    created_gyms = []
    for gym_data in gyms_data:
        # Create gym
        gym = GlobalGym.objects.create(**gym_data)
        created_gyms.append(gym)
        
        # Add sample reviews
        if gym.reviews_count > 0:
            # Create a few sample reviews
            reviews_data = [
                {
                    'user_name': 'Ahmed Ali',
                    'user_email': f'ahmed{gym.id}@example.com',
                    'rating': 5,
                    'title': 'ممتاز!',
                    'content': 'نادي رائع جداً، المعدات ممتازة والمدربون محترفون',
                    'pros': 'معدات حديثة، مدربون محترفون، بيئة نظيفة',
                    'cons': 'السعر مرتفع قليلاً',
                    'is_approved': True,
                },
                {
                    'user_name': 'Sara Mohamed',
                    'user_email': f'sara{gym.id}@example.com',
                    'rating': 4,
                    'title': 'جيد جداً',
                    'content': 'تجربة جيدة بشكل عام، لكن أوقات الذروة مزدحمة',
                    'pros': 'موقع مميز، خدمات متنوعة',
                    'cons': 'ازدحام في أوقات الذروة',
                    'is_approved': True,
                },
            ]
            
            for review_data in reviews_data:
                GymReview.objects.create(gym=gym, **review_data)
    
    return created_gyms
