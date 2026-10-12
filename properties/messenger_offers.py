"""عروض الأسعار داخل الماسنجر — إرسال بطاقة عرض والتفاعل معها.

الطبقة تربط PropertyOffer الموجود بنمط البطاقات في ChatMessage (مثل بطاقة العقار
والفندق) دون أن تغيّر مسار /api/offers/ القديم.
"""

import logging
from datetime import timedelta
from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework import permissions, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from .chat_views import _get_conversation_or_404
from .message_service import MessageService, _offer_card, serialize_chat_message
from .models import Property, PropertyOffer

logger = logging.getLogger('properties')

MAX_OFFER_VALID_DAYS = 90


def _price(value):
    if value in (None, ''):
        return None
    try:
        price = Decimal(str(value).replace(',', ''))
    except (InvalidOperation, ValueError):
        return None
    if price <= 0:
        return None
    return price


def _error(message, code='offer_error', http_status=status.HTTP_400_BAD_REQUEST):
    return Response({'success': False, 'error': message, 'error_code': code},
                    status=http_status)


def _counterpart_conversation_user(conversation, user):
    return conversation.participants.exclude(id=user.id).first()


def _property_seller(property_obj):
    if property_obj.broker is not None and property_obj.broker.user_id:
        return property_obj.broker.user
    return property_obj.owner


def _valid_until(data):
    raw = data.get('valid_until')
    if raw:
        parsed = parse_datetime(str(raw))
        if parsed is None:
            return None, 'valid_until غير صالح (ISO 8601 مطلوب)'
        try:
            if timezone.is_naive(parsed):
                parsed = timezone.make_aware(parsed, timezone.get_current_timezone())
        except ValueError:
            pass
        if parsed <= timezone.now():
            return None, 'لا يمكن أن تكون صلاحية العرض في الماضي'
        return parsed, None
    try:
        days = int(data.get('valid_days', 7))
    except (TypeError, ValueError):
        return None, 'valid_days يجب أن يكون رقماً'
    if days < 1 or days > MAX_OFFER_VALID_DAYS:
        return None, f'valid_days يجب أن يكون بين 1 و{MAX_OFFER_VALID_DAYS}'
    return timezone.now() + timedelta(days=days), None


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def messenger_offer_send_api(request):
    """ينشئ عرض سعر ويرسله كبطاقة داخل المحادثة."""
    data = request.data
    conversation = _get_conversation_or_404(data.get('conversation_id'), request.user)
    if conversation is None:
        return _error('المحادثة غير موجودة أو لست مشاركاً فيها',
                      'conversation_not_found', status.HTTP_404_NOT_FOUND)

    property_obj = Property.objects.filter(pk=data.get('property_id')).select_related(
        'broker__user', 'owner').first()
    if property_obj is None:
        return _error('العقار غير موجود', 'property_not_found', status.HTTP_404_NOT_FOUND)
    if property_obj.status != 'available':
        return _error('العقار غير متاح للعروض حالياً', 'property_not_available')

    offered_price = _price(data.get('offered_price'))
    if offered_price is None:
        return _error('offered_price مطلوب ويجب أن يكون رقماً أكبر من صفر', 'invalid_price')

    valid_until, validity_error = _valid_until(data)
    if validity_error:
        return _error(validity_error, 'invalid_validity')

    seller = _property_seller(property_obj)
    if seller is not None and request.user.pk == seller.pk:
        buyer = _counterpart_conversation_user(conversation, request.user)
        if buyer is None:
            return _error('لا يوجد طرف ثانٍ في المحادثة ليُوجَّه إليه العرض', 'no_counterpart')
    else:
        buyer = request.user

    message_text = str(data.get('message', ''))[:2000]

    with transaction.atomic():
        offer = PropertyOffer.objects.create(
            property_obj=property_obj,
            buyer=buyer,
            offered_price=offered_price,
            currency=str(data.get('currency', 'IQD'))[:3] or 'IQD',
            message=message_text,
            financing_method=str(data.get('financing_method', ''))[:50],
            payment_timeline=str(data.get('payment_timeline', ''))[:100],
            valid_until=valid_until,
            is_exclusive=bool(data.get('is_exclusive', False)),
            conversation=conversation,
            proposed_by=request.user,
        )
        card = MessageService.send_offer_card(
            sender=request.user,
            conversation=conversation,
            offer=offer,
        )

    return Response({
        'success': True,
        'offer_id': offer.pk,
        'message': serialize_chat_message(card, for_user=request.user),
    }, status=status.HTTP_201_CREATED)


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def messenger_offer_action_api(request, offer_id):
    """قبول / رفض / سحب / عرض مضاد على بطاقة عرض داخل الماسنجر."""
    offer = PropertyOffer.objects.select_related(
        'property_obj__broker__user', 'property_obj__owner', 'conversation',
        'proposed_by', 'buyer').filter(pk=offer_id).first()
    if offer is None:
        return _error('العرض غير موجود', 'offer_not_found', status.HTTP_404_NOT_FOUND)

    action = str(request.data.get('action', '')).strip().lower()
    if action not in ('accept', 'reject', 'withdraw', 'counter'):
        return _error('إجراء غير صالح. استخدم: accept أو reject أو withdraw أو counter',
                      'invalid_action')

    conversation = offer.conversation
    if conversation is None or not conversation.participants.filter(id=request.user.id).exists():
        return _error('العرض غير مرتبط بمحادثة يصل إليها المستخدم',
                      'not_a_chat_offer', status.HTTP_403_FORBIDDEN)

    note = str(request.data.get('message', ''))[:2000]
    actor_label = request.user.get_full_name() or request.user.username
    price_text = f"{offer.offered_price} {offer.currency}"

    if action == 'withdraw':
        if not offer.can_withdraw_by(request.user):
            return _error('لا يمكنك سحب هذا العرض', 'unauthorized', status.HTTP_403_FORBIDDEN)
        offer.withdraw()
        MessageService.record_offer_event(offer, request.user,
                                          f"{actor_label} سحب العرض ({price_text}).")
        return Response({'success': True, 'offer_id': offer.pk, 'status': offer.status})

    if request.user != offer.responder:
        return _error('لا يمكنك الرد على هذا العرض', 'unauthorized', status.HTTP_403_FORBIDDEN)

    if offer.status != 'pending':
        return _error('هذا العرض لم يعد بانتظار الرد', 'offer_not_pending', status.HTTP_409_CONFLICT)

    if offer.is_expired:
        offer.status = 'expired'
        offer.save(update_fields=['status', 'updated_at'])
        return _error('انتهت صلاحية هذا العرض', 'offer_expired', status.HTTP_409_CONFLICT)

    if action in ('accept', 'reject'):
        if action == 'accept':
            offer.accept(note)
            MessageService.record_offer_event(
                offer, request.user, f"{actor_label} قبل العرض ({price_text}).")
        else:
            offer.reject(note)
            MessageService.record_offer_event(
                offer, request.user, f"{actor_label} رفض العرض ({price_text}).")
        return Response({'success': True, 'offer_id': offer.pk, 'status': offer.status})

    counter_price = _price(request.data.get('offered_price'))
    if counter_price is None:
        return _error('offered_price مطلوب للعرض المضاد', 'invalid_price')

    with transaction.atomic():
        new_offer = offer.counter(counter_price, request.user, note)
        card = MessageService.send_offer_card(
            sender=request.user, conversation=conversation, offer=new_offer)

    return Response({
        'success': True,
        'offer_id': new_offer.pk,
        'replaced_offer_id': offer.pk,
        'status': new_offer.status,
        'message': serialize_chat_message(card, for_user=request.user),
    }, status=status.HTTP_201_CREATED)


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def messenger_offer_list_api(request, conversation_id):
    """كل العروض المرتبطة بمحادثة، بحلتها الحالية."""
    conversation = _get_conversation_or_404(conversation_id, request.user)
    if conversation is None:
        return _error('المحادثة غير موجودة أو لست مشاركاً فيها',
                      'conversation_not_found', status.HTTP_404_NOT_FOUND)

    offers = PropertyOffer.objects.filter(
        conversation=conversation).select_related(
        'property_obj__broker__user', 'property_obj__owner', 'proposed_by', 'buyer'
    ).order_by('created_at')

    return Response({
        'success': True,
        'offers': [_offer_card(offer, request.user) for offer in offers],
    })
