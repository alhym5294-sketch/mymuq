"""
Push Notifications API Views
API endpoints for sending and managing web push notifications
"""

from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.response import Response
from django.views.decorators.csrf import csrf_exempt

from .models import Notification, PushSubscription
from .web_push_service import web_push_service


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def send_push_notification(request):
    """
    Send a push notification to the current user
    
    POST /api/push/send/
    
    Body:
    {
        "title": "Notification title",
        "body": "Notification body",
        "icon": "optional_icon_url",
        "data": {"key": "value"}
    }
    """
    try:
        data = request.data
        title = data.get('title')
        body = data.get('body')
        icon = data.get('icon')
        notification_data = data.get('data', {})
        
        if not title or not body:
            return Response(
                {'error': 'Title and body are required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Send push notification to current user
        result = web_push_service.send_notification_to_user(
            user_id=request.user.id,
            title=title,
            body=body,
            icon=icon,
            data=notification_data
        )
        
        return Response(result, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
@permission_classes([IsAdminUser])
def send_push_notification_to_user(request, user_id):
    """
    Send a push notification to a specific user (Admin only)
    
    POST /api/push/send/{user_id}/
    
    Body:
    {
        "title": "Notification title",
        "body": "Notification body",
        "icon": "optional_icon_url",
        "data": {"key": "value"}
    }
    """
    try:
        data = request.data
        title = data.get('title')
        body = data.get('body')
        icon = data.get('icon')
        notification_data = data.get('data', {})
        
        if not title or not body:
            return Response(
                {'error': 'Title and body are required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Send push notification to specified user
        result = web_push_service.send_notification_to_user(
            user_id=user_id,
            title=title,
            body=body,
            icon=icon,
            data=notification_data
        )
        
        return Response(result, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
@permission_classes([IsAdminUser])
def send_push_notification_bulk(request):
    """
    Send a push notification to multiple users (Admin only)
    
    POST /api/push/bulk/
    
    Body:
    {
        "user_ids": [1, 2, 3],
        "title": "Notification title",
        "body": "Notification body",
        "icon": "optional_icon_url",
        "data": {"key": "value"}
    }
    """
    try:
        data = request.data
        user_ids = data.get('user_ids', [])
        title = data.get('title')
        body = data.get('body')
        icon = data.get('icon')
        notification_data = data.get('data', {})
        
        if not title or not body:
            return Response(
                {'error': 'Title and body are required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if not user_ids:
            return Response(
                {'error': 'user_ids is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Send to each user
        results = {
            'total': len(user_ids),
            'sent': 0,
            'failed': 0,
            'errors': []
        }
        
        for user_id in user_ids:
            result = web_push_service.send_notification_to_user(
                user_id=user_id,
                title=title,
                body=body,
                icon=icon,
                data=notification_data
            )
            
            if result.get('success'):
                results['sent'] += 1
            else:
                results['failed'] += 1
                results['errors'].append({
                    'user_id': user_id,
                    'error': result.get('error', 'Unknown error')
                })
        
        return Response(results, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def send_property_notification(request):
    """
    Send a property-related push notification
    
    POST /api/push/property/
    
    Body:
    {
        "property_id": 123,
        "property_title": "Property title",
        "notification_type": "new_property"
    }
    """
    try:
        data = request.data
        property_id = data.get('property_id')
        property_title = data.get('property_title')
        notification_type = data.get('notification_type', 'new_property')
        
        if not property_id or not property_title:
            return Response(
                {'error': 'property_id and property_title are required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Send property notification to current user
        result = web_push_service.send_property_notification(
            user_id=request.user.id,
            property_id=property_id,
            property_title=property_title,
            notification_type=notification_type
        )
        
        return Response(result, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def send_notification_from_model(request, notification_id):
    """
    Send a push notification from an existing Notification model
    
    POST /api/push/notification/{notification_id}/send/
    """
    try:
        # Get the notification
        notification = Notification.objects.get(id=notification_id)
        
        # Send push notification to all recipients
        result = notification.send_push_notification()
        
        return Response(result, status=status.HTTP_200_OK)
        
    except Notification.DoesNotExist:
        return Response(
            {'error': 'Notification not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    except Exception as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_push_subscriptions(request):
    """
    Get current user's push subscriptions
    
    GET /api/push/subscriptions/
    """
    try:
        subscriptions = PushSubscription.objects.filter(
            user=request.user,
            is_active=True
        )
        
        data = []
        for sub in subscriptions:
            data.append({
                'id': sub.id,
                'endpoint': sub.endpoint,
                'browser': sub.browser,
                'platform': sub.platform,
                'created_at': sub.created_at.isoformat(),
                'updated_at': sub.updated_at.isoformat()
            })
        
        return Response({
            'count': len(data),
            'subscriptions': data
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def delete_push_subscription(request, subscription_id):
    """
    Delete a push subscription
    
    DELETE /api/push/subscriptions/{subscription_id}/
    """
    try:
        subscription = PushSubscription.objects.get(
            id=subscription_id,
            user=request.user
        )
        
        subscription.delete()
        
        return Response(
            {'message': 'Subscription deleted successfully'},
            status=status.HTTP_200_OK
        )
        
    except PushSubscription.DoesNotExist:
        return Response(
            {'error': 'Subscription not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    except Exception as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
