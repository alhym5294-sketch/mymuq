"""
Super Admin Advanced Reports System
This module provides advanced reporting and analytics capabilities for the Super Admin.
"""

from django.db.models import Count, Sum, Avg, Q, F, Max, Min, StdDev, Variance
from django.db.models.functions import TruncDate, TruncMonth, TruncYear, TruncWeek
from django.utils import timezone
from datetime import timedelta, datetime
from django.http import HttpResponse
import json
import csv
from io import StringIO
from collections import defaultdict
import statistics

from .models import (
    Property, Broker, Office, BrokerChannel, User, 
    SuperAdminAuditLog, DashboardStats, UserRole
)


class ReportGenerator:
    """
    Advanced Report Generator with custom queries and data analysis
    """
    
    def __init__(self):
        self.today = timezone.now().date()
        self.now = timezone.now()
    
    def generate_property_report(self, filters=None):
        """
        Generate comprehensive property report with analytics
        """
        filters = filters or {}
        
        # Base queryset
        queryset = Property.objects.all()
        
        # Apply filters
        if filters.get('status'):
            queryset = queryset.filter(status=filters['status'])
        if filters.get('property_type'):
            queryset = queryset.filter(property_type=filters['property_type'])
        if filters.get('category'):
            queryset = queryset.filter(category=filters['category'])
        if filters.get('governorate'):
            queryset = queryset.filter(governorate=filters['governorate'])
        if filters.get('date_from'):
            queryset = queryset.filter(created_at__date__gte=filters['date_from'])
        if filters.get('date_to'):
            queryset = queryset.filter(created_at__date__lte=filters['date_to'])
        
        # Basic statistics
        total_properties = queryset.count()
        published_properties = queryset.filter(status='published').count()
        pending_properties = queryset.filter(status='pending').count()
        
        # Price statistics
        price_stats = queryset.aggregate(
            avg_price=Avg('price'),
            min_price=Min('price'),
            max_price=Max('price'),
            total_value=Sum('price')
        )
        
        # Category distribution
        category_dist = queryset.values('category').annotate(
            count=Count('id')
        ).order_by('-count')
        
        # Type distribution
        type_dist = queryset.values('property_type').annotate(
            count=Count('id')
        ).order_by('-count')
        
        # Geographic distribution
        geo_dist = queryset.values('governorate').annotate(
            count=Count('id'),
            avg_price=Avg('price')
        ).order_by('-count')
        
        # Time-based analysis
        daily_stats = queryset.annotate(
            date=TruncDate('created_at')
        ).values('date').annotate(
            count=Count('id')
        ).order_by('date')
        
        weekly_stats = queryset.annotate(
            week=TruncWeek('created_at')
        ).values('week').annotate(
            count=Count('id')
        ).order_by('week')
        
        monthly_stats = queryset.annotate(
            month=TruncMonth('created_at')
        ).values('month').annotate(
            count=Count('id')
        ).order_by('month')
        
        # Broker performance
        broker_performance = queryset.values('broker__user__username').annotate(
            count=Count('id'),
            avg_price=Avg('price'),
            total_value=Sum('price')
        ).order_by('-count')[:20]
        
        # Office performance
        office_performance = queryset.values('office__name').annotate(
            count=Count('id'),
            avg_price=Avg('price'),
            total_value=Sum('price')
        ).order_by('-count')[:20]
        
        return {
            'summary': {
                'total_properties': total_properties,
                'published_properties': published_properties,
                'pending_properties': pending_properties,
                'publication_rate': (published_properties / total_properties * 100) if total_properties > 0 else 0
            },
            'price_statistics': price_stats,
            'category_distribution': list(category_dist),
            'type_distribution': list(type_dist),
            'geographic_distribution': list(geo_dist),
            'time_analysis': {
                'daily': list(daily_stats),
                'weekly': list(weekly_stats),
                'monthly': list(monthly_stats)
            },
            'broker_performance': list(broker_performance),
            'office_performance': list(office_performance),
            'generated_at': self.now.isoformat()
        }
    
    def generate_user_report(self, filters=None):
        """
        Generate comprehensive user report with behavior analysis
        """
        filters = filters or {}
        
        # Base queryset
        queryset = User.objects.all()
        
        # Apply filters
        if filters.get('is_active'):
            queryset = queryset.filter(is_active=filters['is_active'])
        if filters.get('date_from'):
            queryset = queryset.filter(date_joined__date__gte=filters['date_from'])
        if filters.get('date_to'):
            queryset = queryset.filter(date_joined__date__lte=filters['date_to'])
        
        # Basic statistics
        total_users = queryset.count()
        active_users = queryset.filter(is_active=True).count()
        
        # Role distribution
        role_dist = UserRole.objects.filter(
            user__in=queryset,
            role__is_active=True
        ).values('role__name').annotate(
            count=Count('user')
        ).order_by('-count')
        
        # User activity
        recent_users = queryset.filter(
            date_joined__gte=self.now - timedelta(days=30)
        ).count()
        
        # User engagement
        user_with_properties = queryset.filter(
            property__isnull=False
        ).distinct().count()
        
        user_with_favorites = queryset.filter(
            favorite_areas__isnull=False
        ).distinct().count()
        
        # Time-based analysis
        daily_new_users = queryset.annotate(
            date=TruncDate('date_joined')
        ).values('date').annotate(
            count=Count('id')
        ).order_by('date')
        
        monthly_new_users = queryset.annotate(
            month=TruncMonth('date_joined')
        ).values('month').annotate(
            count=Count('id')
        ).order_by('month')
        
        return {
            'summary': {
                'total_users': total_users,
                'active_users': active_users,
                'inactive_users': total_users - active_users,
                'recent_users': recent_users,
                'activation_rate': (active_users / total_users * 100) if total_users > 0 else 0
            },
            'role_distribution': list(role_dist),
            'engagement': {
                'users_with_properties': user_with_properties,
                'users_with_favorites': user_with_favorites,
                'property_rate': (user_with_properties / total_users * 100) if total_users > 0 else 0,
                'favorite_rate': (user_with_favorites / total_users * 100) if total_users > 0 else 0
            },
            'time_analysis': {
                'daily': list(daily_new_users),
                'monthly': list(monthly_new_users)
            },
            'generated_at': self.now.isoformat()
        }
    
    def generate_broker_report(self, filters=None):
        """
        Generate comprehensive broker report with performance metrics
        """
        filters = filters or {}
        
        # Base queryset
        queryset = Broker.objects.all()
        
        # Apply filters
        if filters.get('is_active'):
            queryset = queryset.filter(is_active=filters['is_active'])
        if filters.get('office'):
            queryset = queryset.filter(office=filters['office'])
        
        # Basic statistics
        total_brokers = queryset.count()
        active_brokers = queryset.filter(is_active=True).count()
        
        # Property counts per broker
        broker_property_counts = queryset.annotate(
            property_count=Count('property')
        ).order_by('-property_count')
        
        # Average performance
        avg_properties_per_broker = broker_property_counts.aggregate(
            avg=Avg('property_count')
        )['avg'] or 0
        
        # Top performers
        top_brokers = broker_property_counts[:20]
        
        # Office distribution
        office_dist = queryset.values('office__name').annotate(
            count=Count('id')
        ).order_by('-count')
        
        return {
            'summary': {
                'total_brokers': total_brokers,
                'active_brokers': active_brokers,
                'inactive_brokers': total_brokers - active_brokers,
                'avg_properties_per_broker': round(avg_properties_per_broker, 2)
            },
            'top_performers': [
                {
                    'broker': broker.user.username,
                    'property_count': broker.property_count,
                    'office': broker.office.name if broker.office else 'Independent'
                }
                for broker in top_brokers
            ],
            'office_distribution': list(office_dist),
            'generated_at': self.now.isoformat()
        }
    
    def generate_office_report(self, filters=None):
        """
        Generate comprehensive office report with analytics
        """
        filters = filters or {}
        
        # Base queryset
        queryset = Office.objects.all()
        
        # Apply filters
        if filters.get('is_active'):
            queryset = queryset.filter(is_active=filters['is_active'])
        
        # Basic statistics
        total_offices = queryset.count()
        active_offices = queryset.filter(is_active=True).count()
        
        # Broker counts per office
        office_broker_counts = queryset.annotate(
            broker_count=Count('broker')
        ).order_by('-broker_count')
        
        # Property counts per office
        office_property_counts = queryset.annotate(
            property_count=Count('property')
        ).order_by('-property_count')
        
        # Combined performance
        office_performance = queryset.annotate(
            broker_count=Count('broker'),
            property_count=Count('property')
        ).order_by('-property_count')
        
        return {
            'summary': {
                'total_offices': total_offices,
                'active_offices': active_offices,
                'inactive_offices': total_offices - active_offices
            },
            'performance': [
                {
                    'office': office.name,
                    'broker_count': office.broker_count,
                    'property_count': office.property_count,
                    'avg_properties_per_broker': round(office.property_count / office.broker_count, 2) if office.broker_count > 0 else 0
                }
                for office in office_performance
            ],
            'generated_at': self.now.isoformat()
        }
    
    def generate_audit_report(self, filters=None):
        """
        Generate comprehensive audit log report with security analysis
        """
        filters = filters or {}
        
        # Base queryset
        queryset = SuperAdminAuditLog.objects.all()
        
        # Apply filters
        if filters.get('action'):
            queryset = queryset.filter(action=filters['action'])
        if filters.get('target_type'):
            queryset = queryset.filter(target_type=filters['target_type'])
        if filters.get('date_from'):
            queryset = queryset.filter(timestamp__date__gte=filters['date_from'])
        if filters.get('date_to'):
            queryset = queryset.filter(timestamp__date__lte=filters['date_to'])
        
        # Basic statistics
        total_actions = queryset.count()
        successful_actions = queryset.filter(success=True).count()
        failed_actions = queryset.filter(success=False).count()
        
        # Action distribution
        action_dist = queryset.values('action').annotate(
            count=Count('id')
        ).order_by('-count')
        
        # Target distribution
        target_dist = queryset.values('target_type').annotate(
            count=Count('id')
        ).order_by('-count')
        
        # Super admin activity
        admin_activity = queryset.values('super_admin__username').annotate(
            count=Count('id')
        ).order_by('-count')
        
        # Time-based analysis
        daily_actions = queryset.annotate(
            date=TruncDate('timestamp')
        ).values('date').annotate(
            count=Count('id')
        ).order_by('date')
        
        # Security analysis
        suspicious_activity = queryset.filter(
            success=False
        ).values('super_admin__username').annotate(
            failed_count=Count('id')
        ).order_by('-failed_count')
        
        return {
            'summary': {
                'total_actions': total_actions,
                'successful_actions': successful_actions,
                'failed_actions': failed_actions,
                'success_rate': (successful_actions / total_actions * 100) if total_actions > 0 else 0
            },
            'action_distribution': list(action_dist),
            'target_distribution': list(target_dist),
            'admin_activity': list(admin_activity),
            'time_analysis': {
                'daily': list(daily_actions)
            },
            'security_analysis': {
                'suspicious_activity': list(suspicious_activity)
            },
            'generated_at': self.now.isoformat()
        }


class ReportExporter:
    """
    Export reports to various formats (CSV, Excel, PDF, JSON)
    """
    
    @staticmethod
    def export_to_csv(data, filename):
        """
        Export report data to CSV format
        """
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{filename}.csv"'
        
        writer = csv.writer(response)
        
        # Flatten the data for CSV
        flattened = ReportExporter._flatten_dict(data)
        
        # Write headers
        writer.writerow(flattened.keys())
        
        # Write data
        writer.writerow(flattened.values())
        
        return response
    
    @staticmethod
    def export_to_json(data, filename):
        """
        Export report data to JSON format
        """
        response = HttpResponse(content_type='application/json')
        response['Content-Disposition'] = f'attachment; filename="{filename}.json"'
        
        json_data = json.dumps(data, indent=2, default=str)
        response.write(json_data)
        
        return response
    
    @staticmethod
    def _flatten_dict(d, parent_key='', sep='_'):
        """
        Flatten nested dictionary for CSV export
        """
        items = []
        for k, v in d.items():
            new_key = f"{parent_key}{sep}{k}" if parent_key else k
            if isinstance(v, dict):
                items.extend(ReportExporter._flatten_dict(v, new_key, sep=sep).items())
            elif isinstance(v, list):
                # Convert lists to comma-separated strings
                items.append((new_key, ', '.join(str(item) for item in v)))
            else:
                items.append((new_key, v))
        return dict(items)


class AnalyticsEngine:
    """
    Advanced analytics engine with predictive capabilities
    """
    
    def __init__(self):
        self.generator = ReportGenerator()
    
    def predict_growth(self, data_points, periods=7):
        """
        Predict future growth based on historical data
        Uses simple linear regression for prediction
        """
        if len(data_points) < 2:
            return []
        
        # Extract values from data points
        values = [point['count'] for point in data_points]
        
        # Calculate linear regression
        n = len(values)
        x = list(range(n))
        
        # Calculate slope and intercept
        sum_x = sum(x)
        sum_y = sum(values)
        sum_xy = sum(xi * yi for xi, yi in zip(x, values))
        sum_x2 = sum(xi ** 2 for xi in x)
        
        slope = (n * sum_xy - sum_x * sum_y) / (n * sum_x2 - sum_x ** 2)
        intercept = (sum_y - slope * sum_x) / n
        
        # Generate predictions
        predictions = []
        for i in range(periods):
            predicted_value = slope * (n + i) + intercept
            predictions.append(max(0, int(predicted_value)))
        
        return predictions
    
    def calculate_trend(self, data_points):
        """
        Calculate trend direction and strength
        """
        if len(data_points) < 2:
            return 'stable', 0
        
        values = [point['count'] for point in data_points]
        
        # Calculate simple trend
        first_half = values[:len(values)//2]
        second_half = values[len(values)//2:]
        
        avg_first = statistics.mean(first_half) if first_half else 0
        avg_second = statistics.mean(second_half) if second_half else 0
        
        if avg_second > avg_first * 1.1:
            return 'increasing', ((avg_second - avg_first) / avg_first * 100) if avg_first > 0 else 0
        elif avg_second < avg_first * 0.9:
            return 'decreasing', ((avg_first - avg_second) / avg_first * 100) if avg_first > 0 else 0
        else:
            return 'stable', 0
    
    def detect_anomalies(self, data_points, threshold=2):
        """
        Detect anomalies in data using standard deviation
        """
        if len(data_points) < 3:
            return []
        
        values = [point['count'] for point in data_points]
        
        mean = statistics.mean(values)
        std_dev = statistics.stdev(values) if len(values) > 1 else 0
        
        anomalies = []
        for i, point in enumerate(data_points):
            z_score = (point['count'] - mean) / std_dev if std_dev > 0 else 0
            if abs(z_score) > threshold:
                anomalies.append({
                    'index': i,
                    'value': point['count'],
                    'z_score': z_score,
                    'type': 'high' if z_score > 0 else 'low'
                })
        
        return anomalies
    
    def generate_insights(self, report_data):
        """
        Generate actionable insights from report data
        """
        insights = []
        
        # Analyze property trends
        if 'time_analysis' in report_data:
            monthly_data = report_data['time_analysis'].get('monthly', [])
            if monthly_data:
                trend, strength = self.calculate_trend(monthly_data)
                insights.append({
                    'category': 'Property Trends',
                    'type': trend,
                    'strength': strength,
                    'message': f"Property listings are {trend} by {strength:.1f}% month-over-month"
                })
                
                # Detect anomalies
                anomalies = self.detect_anomalies(monthly_data)
                if anomalies:
                    insights.append({
                        'category': 'Anomaly Detection',
                        'type': 'warning',
                        'message': f"Detected {len(anomalies)} unusual patterns in property listings"
                    })
        
        # Analyze user engagement
        if 'engagement' in report_data:
            engagement = report_data['engagement']
            if engagement.get('property_rate', 0) < 10:
                insights.append({
                    'category': 'User Engagement',
                    'type': 'warning',
                    'message': f"Low property engagement rate: {engagement['property_rate']:.1f}%"
                })
        
        # Analyze broker performance
        if 'top_performers' in report_data:
            top_performers = report_data['top_performers']
            if top_performers:
                top_broker = top_performers[0]
                insights.append({
                    'category': 'Top Performer',
                    'type': 'info',
                    'message': f"Top broker: {top_broker['broker']} with {top_broker['property_count']} properties"
                })
        
        return insights


class ScheduledReport:
    """
    Scheduled report generation and delivery
    """
    
    def __init__(self):
        self.generator = ReportGenerator()
        self.exporter = ReportExporter()
        self.analytics = AnalyticsEngine()
    
    def generate_daily_report(self):
        """
        Generate daily summary report
        """
        yesterday = timezone.now().date() - timedelta(days=1)
        
        property_report = self.generator.generate_property_report({
            'date_from': yesterday,
            'date_to': yesterday
        })
        
        user_report = self.generator.generate_user_report({
            'date_from': yesterday,
            'date_to': yesterday
        })
        
        return {
            'date': yesterday.isoformat(),
            'properties': property_report,
            'users': user_report,
            'insights': self.analytics.generate_insights(property_report)
        }
    
    def generate_weekly_report(self):
        """
        Generate weekly summary report
        """
        week_start = timezone.now().date() - timedelta(days=7)
        
        property_report = self.generator.generate_property_report({
            'date_from': week_start
        })
        
        user_report = self.generator.generate_user_report({
            'date_from': week_start
        })
        
        broker_report = self.generator.generate_broker_report()
        
        return {
            'week_start': week_start.isoformat(),
            'properties': property_report,
            'users': user_report,
            'brokers': broker_report,
            'insights': self.analytics.generate_insights(property_report)
        }
    
    def generate_monthly_report(self):
        """
        Generate monthly summary report
        """
        month_start = timezone.now().date().replace(day=1)
        
        property_report = self.generator.generate_property_report({
            'date_from': month_start
        })
        
        user_report = self.generator.generate_user_report({
            'date_from': month_start
        })
        
        broker_report = self.generator.generate_broker_report()
        
        office_report = self.generator.generate_office_report()
        
        audit_report = self.generator.generate_audit_report({
            'date_from': month_start
        })
        
        return {
            'month': month_start.isoformat(),
            'properties': property_report,
            'users': user_report,
            'brokers': broker_report,
            'offices': office_report,
            'audit': audit_report,
            'insights': self.analytics.generate_insights(property_report)
        }
