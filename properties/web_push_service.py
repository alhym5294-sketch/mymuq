"""
Web Push Notification Service
Handles sending web push notifications to subscribers using VAPID
"""

import logging
import json
from typing import Dict, List, Optional, Any
from datetime import datetime

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

logger = logging.getLogger(__name__)


class WebPushService:
    """Service for sending web push notifications"""
    
    def __init__(self):
        """Initialize Web Push service with VAPID credentials"""
        self.vapid_public_key = getattr(settings, 'VAPID_PUBLIC_KEY', None)
        self.vapid_private_key = getattr(settings, 'VAPID_PRIVATE_KEY', None)
        self.vapid_subject = getattr(settings, 'VAPID_SUBJECT', None)
        
        self._validate_credentials()
    
    def _validate_credentials(self):
        """Validate VAPID credentials are configured"""
        if not self.vapid_private_key:
            logger.warning("VAPID_PRIVATE_KEY not configured - push notifications will not work")
        if not self.vapid_public_key:
            logger.warning("VAPID_PUBLIC_KEY not configured - push notifications will not work")
        if not self.vapid_subject:
            logger.warning("VAPID_SUBJECT not configured - using default")
    
    def _get_vapid_claims(self) -> Dict[str, str]:
        """Get VAPID claims for push notification"""
        return {
            'sub': self.vapid_subject or 'mailto:admin@localhost'
        }
    
    def send_push_notification(
        self,
        subscription_info: Dict[str, str],
        title: str,
        body: str,
        icon: Optional[str] = None,
        badge: Optional[str] = None,
        data: Optional[Dict[str, Any]] = None,
        actions: Optional[List[Dict[str, str]]] = None,
        ttl: int = 3600
    ) -> Dict[str, Any]:
        """
        Send a push notification to a single subscription
        
        Args:
            subscription_info: Dictionary containing endpoint, p256dh, auth
            title: Notification title
            body: Notification body text
            icon: URL to notification icon
            badge: URL to notification badge
            data: Additional data payload
            actions: List of action buttons
            ttl: Time to live in seconds
            
        Returns:
            Dictionary with success status and details
        """
        try:
            from pywebpush import webpush
            
            # Validate subscription info
            if not subscription_info.get('endpoint'):
                return {
                    'success': False,
                    'error': 'Missing endpoint in subscription info'
                }
            
            # Construct payload
            payload = {
                'title': title,
                'body': body,
                'icon': icon,
                'badge': badge,
                'data': data or {},
                'actions': actions or [],
                'timestamp': datetime.now().isoformat()
            }
            
            # Convert to JSON bytes
            payload_json = json.dumps(payload, ensure_ascii=False)
            payload_bytes = payload_json.encode('utf-8')
            
            # VAPID claims
            vapid_claims = self._get_vapid_claims()
            
            # Send push notification
            response = webpush(
                subscription_info=subscription_info,
                data=payload_bytes,
                vapid_private_key=self.vapid_private_key,
                vapid_claims=vapid_claims,
                ttl=ttl
            )
            
            logger.info(f"Push notification sent successfully to {subscription_info['endpoint']}")
            
            return {
                'success': True,
                'endpoint': subscription_info['endpoint'],
                'status_code': response.status_code if hasattr(response, 'status_code') else None,
                'timestamp': datetime.now().isoformat()
            }
            
        except ImportError:
            logger.error("pywebpush not installed - cannot send push notifications")
            return {
                'success': False,
                'error': 'pywebpush library not installed'
            }
        except Exception as e:
            logger.error(f"Error sending push notification: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'endpoint': subscription_info.get('endpoint', 'unknown')
            }
    
    def send_bulk_push_notification(
        self,
        subscriptions: List[Dict[str, str]],
        title: str,
        body: str,
        icon: Optional[str] = None,
        badge: Optional[str] = None,
        data: Optional[Dict[str, Any]] = None,
        actions: Optional[List[Dict[str, str]]] = None,
        ttl: int = 3600
    ) -> Dict[str, Any]:
        """
        Send push notification to multiple subscriptions
        
        Args:
            subscriptions: List of subscription info dictionaries
            title: Notification title
            body: Notification body text
            icon: URL to notification icon
            badge: URL to notification badge
            data: Additional data payload
            actions: List of action buttons
            ttl: Time to live in seconds
            
        Returns:
            Dictionary with success count, failure count, and details
        """
        results = {
            'total': len(subscriptions),
            'success': 0,
            'failed': 0,
            'errors': [],
            'timestamp': datetime.now().isoformat()
        }
        
        for subscription in subscriptions:
            result = self.send_push_notification(
                subscription_info=subscription,
                title=title,
                body=body,
                icon=icon,
                badge=badge,
                data=data,
                actions=actions,
                ttl=ttl
            )
            
            if result['success']:
                results['success'] += 1
            else:
                results['failed'] += 1
                results['errors'].append({
                    'endpoint': subscription.get('endpoint', 'unknown'),
                    'error': result.get('error', 'Unknown error')
                })
        
        logger.info(f"Bulk push notification completed: {results['success']}/{results['total']} successful")
        
        return results
    
    def send_notification_to_user(
        self,
        user_id: int,
        title: str,
        body: str,
        icon: Optional[str] = None,
        badge: Optional[str] = None,
        data: Optional[Dict[str, Any]] = None,
        actions: Optional[List[Dict[str, str]]] = None
    ) -> Dict[str, Any]:
        """
        Send push notification to all active subscriptions for a user
        
        Args:
            user_id: User ID to send notification to
            title: Notification title
            body: Notification body text
            icon: URL to notification icon
            badge: URL to notification badge
            data: Additional data payload
            actions: List of action buttons
            
        Returns:
            Dictionary with results
        """
        from .models import PushSubscription
        
        try:
            # Get all active subscriptions for the user
            subscriptions = PushSubscription.objects.filter(
                user_id=user_id,
                is_active=True
            )
            
            if not subscriptions.exists():
                return {
                    'success': False,
                    'error': 'No active subscriptions found for user',
                    'user_id': user_id
                }
            
            # Convert to subscription info format
            subscription_list = []
            for sub in subscriptions:
                subscription_list.append({
                    'endpoint': sub.endpoint,
                    'keys': {
                        'p256dh': sub.p256dh,
                        'auth': sub.auth
                    }
                })
            
            # Send bulk notification
            results = self.send_bulk_push_notification(
                subscriptions=subscription_list,
                title=title,
                body=body,
                icon=icon,
                badge=badge,
                data=data,
                actions=actions
            )
            
            results['user_id'] = user_id
            return results
            
        except Exception as e:
            logger.error(f"Error sending notification to user {user_id}: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'user_id': user_id
            }
    
    def send_property_notification(
        self,
        user_id: int,
        property_id: int,
        property_title: str,
        notification_type: str = 'new_property'
    ) -> Dict[str, Any]:
        """
        Send property-related notification
        
        Args:
            user_id: User ID to send notification to
            property_id: Property ID
            property_title: Property title
            notification_type: Type of notification (new_property, price_drop, etc.)
            
        Returns:
            Dictionary with results
        """
        titles = {
            'new_property': 'عقار جديد متاح',
            'price_drop': 'انخفاض سعر العقار',
            'property_update': 'تحديث العقار',
            'message': 'رسالة جديدة'
        }
        
        bodies = {
            'new_property': f'عقار جديد: {property_title}',
            'price_drop': f'انخفاض سعر: {property_title}',
            'property_update': f'تحديث: {property_title}',
            'message': f'رسالة بخصوص: {property_title}'
        }
        
        return self.send_notification_to_user(
            user_id=user_id,
            title=titles.get(notification_type, 'إشعار جديد'),
            body=bodies.get(notification_type, property_title),
            data={
                'type': notification_type,
                'property_id': property_id,
                'property_title': property_title
            }
        )


# Singleton instance
web_push_service = WebPushService()
