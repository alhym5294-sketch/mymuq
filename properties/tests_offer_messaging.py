"""Tests for price-offer cards inside the modern messenger.

Covers: sending an offer card, responding (accept/reject/withdraw), counter-offers,
live status in the serialized payload, and permission boundaries.
"""

import uuid
from datetime import timedelta

from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone

from .message_service import serialize_chat_message
from .models import (
    Broker, ChatMessage, Conversation, Office, Property, PropertyOffer,
)

SEND_URL = '/api/messaging/offers/send/'


def _unique():
    return uuid.uuid4().hex[:8]


class OfferMessagingMixin:
    def make_user(self, username):
        return User.objects.create_user(username=username, password='x')

    def setUp(self):
        cache.clear()
        self.buyer = self.make_user(f'buyer_{_unique()}')
        self.seller_user = self.make_user(f'seller_{_unique()}')
        self.outsider = self.make_user(f'out_{_unique()}')

        office = Office.objects.create(
            name='مكتب العروض', owner=self.seller_user,
            short_link=f'off-{_unique()}',
            search_number=f'O{uuid.uuid4().int % 10**8:08d}')
        self.broker = Broker.objects.create(user=self.seller_user, office=office,
                                            role='main', office_name='sn', phone='3001')

        self.property = Property.objects.create(
            title='دار للاختبار', type='apartment', district='d', location='l',
            price=300000, phone='0599', slug=f'prop-{_unique()}', status='available',
            broker=self.broker, owner=self.seller_user)

        self.conv = Conversation.objects.create(conversation_type='private')
        self.conv.participants.set([self.buyer, self.seller_user])

    def login(self, user):
        self.assertTrue(self.client.login(username=user.username, password='x'))

    def send_offer(self, user, price='250000', **extra):
        self.login(user)
        data = {'conversation_id': str(self.conv.conversation_id),
                'property_id': self.property.pk,
                'offered_price': price}
        data.update(extra)
        return self.client.post(SEND_URL, data)


class SendOfferTests(OfferMessagingMixin, TestCase):
    def test_offer_card_is_created_and_linked(self):
        resp = self.send_offer(self.buyer, message='نقداً')
        self.assertEqual(resp.status_code, 201, resp.content)
        offer = PropertyOffer.objects.get()
        self.assertEqual(offer.buyer, self.buyer)
        self.assertEqual(offer.proposed_by, self.buyer)
        self.assertEqual(offer.conversation, self.conv)
        self.assertEqual(offer.status, 'pending')

        card = ChatMessage.objects.get(message_type='offer')
        self.assertEqual(card.offer, offer)
        self.assertEqual(card.sender, self.buyer)
        self.assertEqual(card.conversation, self.conv)

    def test_payload_exposes_offer_card_with_permissions(self):
        self.send_offer(self.buyer)
        card = ChatMessage.objects.get(message_type='offer')
        offer = card.offer

        as_seller = serialize_chat_message(card, for_user=self.seller_user)
        self.assertIn('offer_data', as_seller)
        self.assertTrue(as_seller['offer_data']['can_respond'])
        self.assertFalse(as_seller['offer_data']['can_withdraw'])
        self.assertEqual(as_seller['offer_data']['status'], 'pending')
        self.assertEqual(as_seller['offer_data']['message'], '')

        as_buyer = serialize_chat_message(card, for_user=self.buyer)
        self.assertFalse(as_buyer['offer_data']['can_respond'])
        self.assertTrue(as_buyer['offer_data']['can_withdraw'])

    def test_plain_text_message_has_no_offer_data(self):
        resp = self.send_offer(self.buyer)
        self.assertEqual(resp.status_code, 201)
        text = ChatMessage.objects.create(
            conversation=self.conv, sender=self.buyer,
            message_type='text', content='هل ما زالت متاحة؟')
        self.assertNotIn('offer_data', serialize_chat_message(text, for_user=self.buyer))

    def test_seller_side_offer_targets_the_other_participant(self):
        resp = self.send_offer(self.seller_user, price='290000')
        self.assertEqual(resp.status_code, 201, resp.content)
        offer = PropertyOffer.objects.get()
        self.assertEqual(offer.buyer, self.buyer)
        self.assertEqual(offer.proposer, self.seller_user)
        self.assertEqual(offer.responder, self.buyer)

    def test_rejects_bad_price_and_missing_property(self):
        resp = self.send_offer(self.buyer, price='abc')
        self.assertEqual(resp.status_code, 400)
        self.assertFalse(PropertyOffer.objects.exists())

        resp = self.send_offer(self.buyer, property_id=999999)
        self.assertEqual(resp.status_code, 404)

    def test_non_participant_cannot_send(self):
        resp = self.send_offer(self.outsider)
        self.assertEqual(resp.status_code, 404)
        self.assertFalse(PropertyOffer.objects.exists())
        self.assertFalse(ChatMessage.objects.filter(message_type='offer').exists())

    def test_unavailable_property_rejected(self):
        PropertyOffer.objects.all().delete()
        self.property.status = 'sold'
        self.property.save(update_fields=['status'])
        resp = self.send_offer(self.buyer)
        self.assertEqual(resp.status_code, 400)
        self.assertFalse(PropertyOffer.objects.exists())


class OfferActionTests(OfferMessagingMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.send_offer(self.buyer, message='دفعة واحدة')
        self.offer = PropertyOffer.objects.get()
        self.action_url = f'/api/messaging/offers/{self.offer.pk}/action/'

    def test_accept_updates_offer_and_records_system_line(self):
        self.login(self.seller_user)
        resp = self.client.post(self.action_url, {'action': 'accept', 'message': 'تم'})
        self.assertEqual(resp.status_code, 200, resp.content)
        self.offer.refresh_from_db()
        self.assertEqual(self.offer.status, 'accepted')
        self.assertIsNotNone(self.offer.responded_at)
        self.assertTrue(ChatMessage.objects.filter(
            conversation=self.conv, message_type='system',
            content__contains='قبل العرض').exists())

    def test_reject_by_responder(self):
        self.login(self.seller_user)
        resp = self.client.post(self.action_url, {'action': 'reject'})
        self.assertEqual(resp.status_code, 200, resp.content)
        self.offer.refresh_from_db()
        self.assertEqual(self.offer.status, 'rejected')

    def test_wrong_side_cannot_respond(self):
        self.login(self.buyer)
        resp = self.client.post(self.action_url, {'action': 'accept'})
        self.assertEqual(resp.status_code, 403)
        self.offer.refresh_from_db()
        self.assertEqual(self.offer.status, 'pending')

    def test_outsider_cannot_act_on_offer(self):
        self.login(self.outsider)
        resp = self.client.post(self.action_url, {'action': 'accept'})
        self.assertEqual(resp.status_code, 403)

    def test_withdraw_only_by_proposer(self):
        self.login(self.seller_user)
        self.assertEqual(self.client.post(self.action_url, {'action': 'withdraw'}).status_code, 403)
        self.login(self.buyer)
        resp = self.client.post(self.action_url, {'action': 'withdraw'})
        self.assertEqual(resp.status_code, 200, resp.content)
        self.offer.refresh_from_db()
        self.assertEqual(self.offer.status, 'withdrawn')

    def test_counter_creates_linked_offer_and_new_card(self):
        self.login(self.seller_user)
        resp = self.client.post(self.action_url,
                                {'action': 'counter', 'offered_price': '285000',
                                 'message': 'أقرب سعر'})
        self.assertEqual(resp.status_code, 201, resp.content)
        self.offer.refresh_from_db()
        self.assertEqual(self.offer.status, 'countered')

        counter = PropertyOffer.objects.get(pk=resp.json()['offer_id'])
        self.assertEqual(counter.parent_offer, self.offer)
        self.assertEqual(counter.proposed_by, self.seller_user)
        self.assertEqual(counter.buyer, self.buyer)
        self.assertEqual(str(counter.offered_price), '285000.00')
        self.assertEqual(counter.conversation, self.conv)

        cards = ChatMessage.objects.filter(message_type='offer').order_by('created_at')
        self.assertEqual(cards.count(), 2)
        self.assertEqual(cards.last().offer, counter)

        payload = serialize_chat_message(cards.last(), for_user=self.buyer)
        self.assertTrue(payload['offer_data']['can_respond'])
        self.assertEqual(payload['offer_data']['parent_offer_id'], self.offer.pk)

    def test_counter_requires_price(self):
        self.login(self.seller_user)
        resp = self.client.post(self.action_url, {'action': 'counter'})
        self.assertEqual(resp.status_code, 400)
        self.offer.refresh_from_db()
        self.assertEqual(self.offer.status, 'pending')

    def test_invalid_action_rejected(self):
        self.login(self.seller_user)
        resp = self.client.post(self.action_url, {'action': 'explode'})
        self.assertEqual(resp.status_code, 400)

    def test_expired_offer_cannot_be_accepted(self):
        PropertyOffer.objects.filter(pk=self.offer.pk).update(
            valid_until=timezone.now() - timedelta(hours=1))
        self.login(self.seller_user)
        resp = self.client.post(self.action_url, {'action': 'accept'})
        self.assertEqual(resp.status_code, 409)
        self.offer.refresh_from_db()
        self.assertEqual(self.offer.status, 'expired')

    def test_card_reflects_live_status_for_viewer(self):
        card = ChatMessage.objects.get(message_type='offer')
        self.login(self.seller_user)
        self.client.post(self.action_url, {'action': 'accept'})
        payload = serialize_chat_message(
            ChatMessage.objects.get(pk=card.pk), for_user=self.buyer)
        self.assertEqual(payload['offer_data']['status'], 'accepted')
        self.assertEqual(payload['offer_data']['status_label'], 'مقبول')
        self.assertFalse(payload['offer_data']['can_respond'])
        self.assertFalse(payload['offer_data']['can_withdraw'])


class OfferListTests(OfferMessagingMixin, TestCase):
    def test_list_offers_for_conversation(self):
        self.send_offer(self.buyer, price='250000')
        first = PropertyOffer.objects.get()
        self.login(self.seller_user)
        self.client.post(f'/api/messaging/offers/{first.pk}/action/',
                         {'action': 'counter', 'offered_price': '280000'})

        url = f'/api/messaging/conversations/{self.conv.conversation_id}/offers/'
        self.login(self.buyer)
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200, resp.content)
        rows = resp.json()['offers']
        self.assertEqual(len(rows), 2)
        self.assertEqual({r['id'] for r in rows},
                         {first.pk, PropertyOffer.objects.get(parent_offer=first).pk})

    def test_outsider_cannot_list(self):
        self.send_offer(self.buyer)
        url = f'/api/messaging/conversations/{self.conv.conversation_id}/offers/'
        self.login(self.outsider)
        self.assertEqual(self.client.get(url).status_code, 404)
