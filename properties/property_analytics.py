"""
Property Analytics - Advanced Analytics System for Properties
تحليلات متقدمة للعقارات مع ذكاء اصطناعي وتوقعات السوق
"""

import logging
from datetime import datetime, timedelta
from decimal import Decimal
from django.utils import timezone
from django.db.models import Avg, Count, Sum, Q, F, Max, Min
from django.core.cache import cache
from collections import defaultdict
import json

logger = logging.getLogger('properties')


class PropertyAnalytics:
    """نظام تحليلات متقدم للعقارات"""
    
    def __init__(self, property=None):
        self.property = property
    
    def get_property_score(self):
        """حساب نقاط العقار بناءً على عدة عوامل"""
        if not self.property:
            return 0
        
        score = 0
        
        # Quality Score (30 points)
        if self.property.gallery_images.count() >= 5:
            score += 10
        elif self.property.gallery_images.count() >= 3:
            score += 5
        
        if self.property.description and len(self.property.description) > 100:
            score += 10
        elif self.property.description:
            score += 5
        
        if self.property.virtual_tours.filter(is_active=True).exists():
            score += 10
        
        # Activity Score (30 points)
        views_count = getattr(self.property, 'views_count', 0)
        if views_count > 1000:
            score += 15
        elif views_count > 500:
            score += 10
        elif views_count > 100:
            score += 5
        
        likes_count = getattr(self.property, 'likes_count', 0)
        if likes_count > 50:
            score += 15
        elif likes_count > 20:
            score += 10
        elif likes_count > 5:
            score += 5
        
        # Freshness Score (20 points)
        days_old = (timezone.now() - self.property.created_at).days
        if days_old < 7:
            score += 20
        elif days_old < 30:
            score += 15
        elif days_old < 90:
            score += 10
        elif days_old < 180:
            score += 5
        
        # Verification Score (20 points)
        if getattr(self.property, 'is_verified', False):
            score += 20
        
        return min(score, 100)
    
    def get_market_analysis(self):
        """تحليل السوق للعقار"""
        from .models import Property
        
        if not self.property:
            return {}
        
        cache_key = f'market_analysis_{self.property.id}'
        cached_data = cache.get(cache_key)
        if cached_data:
            return cached_data
        
        # Get similar properties
        similar_properties = Property.objects.filter(
            governorate=self.property.governorate,
            type=self.property.type,
            status='published'
        ).exclude(id=self.property.id)
        
        if self.property.price:
            similar_properties = similar_properties.filter(
                price__gte=self.property.price * Decimal('0.7'),
                price__lte=self.property.price * Decimal('1.3')
            )
        
        analysis = {
            'similar_count': similar_properties.count(),
            'avg_price': similar_properties.aggregate(avg=Avg('price'))['avg'],
            'min_price': similar_properties.aggregate(min=Min('price'))['min'],
            'max_price': similar_properties.aggregate(max=Max('price'))['max'],
            'price_position': 'competitive',
            'market_trend': 'stable',
            'demand_level': 'medium',
        }
        
        # Calculate price position (Avg() returns float on SQLite, Decimal on PG)
        if analysis['avg_price'] and self.property.price:
            avg = Decimal(str(analysis['avg_price']))
            if self.property.price < avg * Decimal('0.9'):
                analysis['price_position'] = 'below_market'
            elif self.property.price > avg * Decimal('1.1'):
                analysis['price_position'] = 'above_market'
        
        # Calculate demand level
        recent_properties = similar_properties.filter(
            created_at__gte=timezone.now() - timedelta(days=30)
        )
        if recent_properties.count() > 20:
            analysis['demand_level'] = 'high'
        elif recent_properties.count() < 5:
            analysis['demand_level'] = 'low'
        
        cache.set(cache_key, analysis, 3600)  # Cache for 1 hour
        return analysis
    
    def get_performance_metrics(self):
        """مقاييس أداء العقار"""
        if not self.property:
            return {}
        
        days_active = (timezone.now() - self.property.created_at).days or 1
        views_count = getattr(self.property, 'views_count', 0)
        likes_count = getattr(self.property, 'likes_count', 0)
        saves_count = getattr(self.property, 'saves_count', 0)
        
        return {
            'days_active': days_active,
            'views_count': views_count,
            'likes_count': likes_count,
            'saves_count': saves_count,
            'views_per_day': views_count / days_active,
            'engagement_rate': ((likes_count + saves_count) / views_count * 100) if views_count > 0 else 0,
            'conversion_rate': (saves_count / views_count * 100) if views_count > 0 else 0,
        }
    
    def get_recommendations(self):
        """توصيات لتحسين العقار"""
        if not self.property:
            return []
        
        recommendations = []
        
        # Image recommendations
        image_count = self.property.gallery_images.count()
        if image_count == 0:
            recommendations.append({
                'type': 'critical',
                'category': 'images',
                'title': 'أضف صور للعقار',
                'description': 'العقارات بدون صور تحصل على مشاهدات أقل بنسبة 90%',
                'priority': 1
            })
        elif image_count < 3:
            recommendations.append({
                'type': 'warning',
                'category': 'images',
                'title': 'أضف المزيد من الصور',
                'description': 'العقارات بـ 5 صور أو أكثر تحصل على ضعف المشاهدات',
                'priority': 2
            })
        
        # Description recommendations
        if not self.property.description:
            recommendations.append({
                'type': 'critical',
                'category': 'description',
                'title': 'أضف وصف للعقار',
                'description': 'الوصف التفصيلي يزيد من فرص البيع بنسبة 80%',
                'priority': 1
            })
        elif len(self.property.description) < 100:
            recommendations.append({
                'type': 'info',
                'category': 'description',
                'title': 'حسّن الوصف',
                'description': 'أضف تفاصيل أكثر عن موقع وميزات العقار',
                'priority': 3
            })
        
        # Virtual tour recommendation
        if not self.property.virtual_tours.filter(is_active=True).exists():
            recommendations.append({
                'type': 'info',
                'category': 'virtual_tour',
                'title': 'أضف جولة افتراضية',
                'description': 'الجولات الافتراضية تزيد الثقة وتقلل الاستفسارات غير الجادة',
                'priority': 3
            })
        
        # Price recommendation
        market_analysis = self.get_market_analysis()
        if market_analysis.get('price_position') == 'above_market':
            recommendations.append({
                'type': 'warning',
                'category': 'price',
                'title': 'السعر أعلى من السوق',
                'description': f'متوسط السعر في المنطقة: {market_analysis.get("avg_price")}',
                'priority': 2
            })
        
        # Performance recommendation
        metrics = self.get_performance_metrics()
        if metrics['days_active'] > 30 and metrics['views_count'] < 50:
            recommendations.append({
                'type': 'warning',
                'category': 'performance',
                'title': 'معدل مشاهدة منخفض',
                'description': 'حاول تحديث الصور أو تحسين العنوان والوصف',
                'priority': 2
            })
        
        return sorted(recommendations, key=lambda x: x['priority'])
    
    @staticmethod
    def get_platform_insights():
        """رؤى على مستوى المنصة"""
        from .models import Property
        
        cache_key = 'platform_insights'
        cached_data = cache.get(cache_key)
        if cached_data:
            return cached_data
        
        total_properties = Property.objects.filter(status='published').count()
        active_this_week = Property.objects.filter(
            status='published',
            created_at__gte=timezone.now() - timedelta(days=7)
        ).count()
        
        # Top governorates
        top_governorates = Property.objects.filter(
            status='published'
        ).values('governorate').annotate(
            count=Count('id')
        ).order_by('-count')[:5]
        
        # Property type distribution
        type_distribution = Property.objects.filter(
            status='published'
        ).values('type').annotate(
            count=Count('id')
        ).order_by('-count')
        
        # Price statistics
        price_stats = Property.objects.filter(
            status='published',
            price__isnull=False
        ).aggregate(
            avg_price=Avg('price'),
            min_price=Min('price'),
            max_price=Max('price')
        )
        
        insights = {
            'total_properties': total_properties,
            'active_this_week': active_this_week,
            'growth_rate': (active_this_week / total_properties * 100) if total_properties > 0 else 0,
            'top_governorates': list(top_governorates),
            'type_distribution': list(type_distribution),
            'price_stats': price_stats,
            'timestamp': timezone.now().isoformat()
        }
        
        cache.set(cache_key, insights, 1800)  # Cache for 30 minutes
        return insights


class PropertyPricePredictor:
    """نظام توقع أسعار العقارات"""
    
    @staticmethod
    def predict_price(governorate, property_type, area=None, rooms=None):
        """توقع سعر العقار بناءً على المعطيات"""
        from .models import Property
        
        # Get similar properties
        filters = {
            'governorate': governorate,
            'type': property_type,
            'status': 'published',
            'price__isnull': False
        }
        
        if area:
            filters['area__gte'] = area * 0.8
            filters['area__lte'] = area * 1.2
        
        similar_properties = Property.objects.filter(**filters)
        
        if not similar_properties.exists():
            return None
        
        avg_price = similar_properties.aggregate(avg=Avg('price'))['avg']
        min_price = similar_properties.aggregate(min=Min('price'))['min']
        max_price = similar_properties.aggregate(max=Max('price'))['max']
        
        return {
            'predicted_price': avg_price,
            'min_price': min_price,
            'max_price': max_price,
            'confidence': 'high' if similar_properties.count() > 10 else 'medium' if similar_properties.count() > 5 else 'low',
            'sample_size': similar_properties.count()
        }
    
    @staticmethod
    def get_price_trends(governorate, property_type, months=6):
        """احصل على اتجاهات الأسعار"""
        from .models import Property
        
        cache_key = f'price_trends_{governorate}_{property_type}_{months}'
        cached_data = cache.get(cache_key)
        if cached_data:
            return cached_data
        
        start_date = timezone.now() - timedelta(days=months*30)
        
        properties = Property.objects.filter(
            governorate=governorate,
            type=property_type,
            status='published',
            price__isnull=False,
            created_at__gte=start_date
        ).order_by('created_at')
        
        if not properties.exists():
            return None
        
        # Group by month
        trends = []
        current_date = start_date
        
        while current_date < timezone.now():
            month_end = current_date + timedelta(days=30)
            month_properties = properties.filter(
                created_at__gte=current_date,
                created_at__lt=month_end
            )
            
            if month_properties.exists():
                avg_price = month_properties.aggregate(avg=Avg('price'))['avg']
                trends.append({
                    'month': current_date.strftime('%Y-%m'),
                    'avg_price': float(avg_price) if avg_price else 0,
                    'count': month_properties.count()
                })
            
            current_date = month_end
        
        result = {
            'trends': trends,
            'overall_trend': 'stable',
            'change_percentage': 0
        }
        
        if len(trends) >= 2:
            first_price = trends[0]['avg_price']
            last_price = trends[-1]['avg_price']
            if first_price > 0:
                change = ((last_price - first_price) / first_price) * 100
                result['change_percentage'] = round(change, 2)
                
                if change > 5:
                    result['overall_trend'] = 'increasing'
                elif change < -5:
                    result['overall_trend'] = 'decreasing'
        
        cache.set(cache_key, result, 3600)  # Cache for 1 hour
        return result


class PropertyViewTracker:
    """نظام تتبع مشاهدات العقارات المتقدم"""
    
    @staticmethod
    def track_view(property_obj, user=None, ip_address=None, user_agent=None):
        """تتبع مشاهدة عقار"""
        from .analytics_utils import PropertyView
        
        view_data = {
            'property': property_obj,
            'ip_address': ip_address,
            'user_agent': user_agent[:200] if user_agent else ''
        }
        
        if user and user.is_authenticated:
            view_data['user'] = user
        
        PropertyView.objects.create(**view_data)
        
        # Update property view count
        if hasattr(property_obj, 'views_count'):
            property_obj.views_count = F('views_count') + 1
            property_obj.save(update_fields=['views_count'])
    
    @staticmethod
    def get_view_analytics(property_obj, days=30):
        """تحليلات المشاهدات"""
        from .analytics_utils import PropertyView
        
        start_date = timezone.now() - timedelta(days=days)
        
        views = PropertyView.objects.filter(
            property=property_obj,
            timestamp__gte=start_date
        )
        
        total_views = views.count()
        unique_users = views.filter(user__isnull=False).values('user').distinct().count()
        unique_ips = views.values('ip_address').distinct().count()
        
        # Views by day
        views_by_day = []
        for i in range(days):
            day = timezone.now() - timedelta(days=i)
            day_views = views.filter(
                timestamp__date=day.date()
            ).count()
            views_by_day.append({
                'date': day.strftime('%Y-%m-%d'),
                'count': day_views
            })
        
        return {
            'total_views': total_views,
            'unique_users': unique_users,
            'unique_ips': unique_ips,
            'views_by_day': views_by_day,
            'avg_views_per_day': total_views / days if days > 0 else 0
        }


class PropertyComparisonEngine:
    """محرك مقارنة العقارات"""
    
    @staticmethod
    def compare_properties(property_ids):
        """مقارنة عدة عقارات"""
        from .models import Property
        
        properties = Property.objects.filter(id__in=property_ids)
        
        if properties.count() < 2:
            return None
        
        comparison_data = []
        
        for prop in properties:
            analytics = PropertyAnalytics(prop)
            
            comparison_data.append({
                'property': {
                    'id': prop.id,
                    'title': prop.title,
                    'price': float(prop.price) if prop.price else None,
                    'area': float(prop.area) if prop.area else None,
                    'rooms': prop.bedrooms,
                    'bathrooms': prop.bathrooms,
                    'location': f"{prop.district}, {prop.governorate}",
                    'image': prop.get_main_image()
                },
                'score': analytics.get_property_score(),
                'metrics': analytics.get_performance_metrics(),
                'market_position': analytics.get_market_analysis().get('price_position', 'unknown')
            })
        
        # Calculate best features
        best_price = min([d['property']['price'] for d in comparison_data if d['property']['price']], default=None)
        best_area = max([d['property']['area'] for d in comparison_data if d['property']['area']], default=None)
        best_score = max([d['score'] for d in comparison_data])
        
        for data in comparison_data:
            data['highlights'] = []
            if data['property']['price'] == best_price:
                data['highlights'].append('أفضل سعر')
            if data['property']['area'] == best_area:
                data['highlights'].append('أكبر مساحة')
            if data['score'] == best_score:
                data['highlights'].append('أعلى تقييم')
        
        return {
            'properties': comparison_data,
            'best_price': best_price,
            'best_area': best_area,
            'best_score': best_score
        }


# Export functions
def get_property_analytics(property_obj):
    """Get analytics for a property"""
    analytics = PropertyAnalytics(property_obj)
    return {
        'score': analytics.get_property_score(),
        'market_analysis': analytics.get_market_analysis(),
        'performance_metrics': analytics.get_performance_metrics(),
        'recommendations': analytics.get_recommendations()
    }
