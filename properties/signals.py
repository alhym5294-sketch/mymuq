"""
Cache Invalidation Signals
Automatically invalidate cache when models are modified
"""

from django.conf import settings
from django.db.models.deletion import ProtectedError
from django.db.models.signals import post_save, post_delete, pre_delete, pre_save
from django.dispatch import receiver
from django.core.cache import cache
from django.contrib.sessions.models import Session
from .models import Property, PropertyImage, HotelPage
from .cache_utils import (
    invalidate_property_cache,
    invalidate_category_cache,
    invalidate_location_cache,
    CACHE_KEYS
)

PROPERTY_TRACKED_FIELDS = ('price', 'status')


@receiver(pre_save, sender=Property)
def snapshot_property_tracked_fields(sender, instance, **kwargs):
    """Remember previous price/status so post_save can detect real changes."""
    if instance.pk is None:
        instance._tracked_before = None
        return
    try:
        values = Property.objects.filter(pk=instance.pk).values(*PROPERTY_TRACKED_FIELDS).first()
    except Exception:
        values = None
    instance._tracked_before = values


@receiver(post_save, sender=Property)
def notify_property_price_or_status_change(sender, instance, created, **kwargs):
    """Dispatch notifications when price or availability status actually changed."""
    if created:
        return
    before = getattr(instance, '_tracked_before', None)
    if not before:
        return
    changes = {}
    for field in PROPERTY_TRACKED_FIELDS:
        old_value = before.get(field)
        new_value = getattr(instance, field, None)
        if old_value is not None and new_value is not None and str(old_value) != str(new_value):
            changes[field] = {'old': old_value, 'new': new_value}
    if not changes:
        return
    try:
        from .messaging_notifications import dispatch_property_change
        dispatch_property_change(instance, changes)
    except Exception:
        import logging
        logging.getLogger(__name__).warning("Property change notification failed for %s", instance.pk, exc_info=True)


@receiver(pre_delete)
def prevent_hard_delete(sender, instance, using, **kwargs):
    """Fail closed when production data-deletion protection is enabled.

    This catches both ``instance.delete()`` and ``QuerySet.delete()`` from the
    Django application.  Database owners can still alter a database directly,
    so the Railway database credentials must remain private.
    
    Exceptions: System models that are routinely deleted (sessions, cache, etc.)
    """
    if getattr(settings, 'DATA_DELETION_PROTECTION', False):
        # Allow deletion of system models that are routinely deleted
        # Django sessions are routinely deleted during login/logout/session cycling
        if sender is Session:
            return
        
        raise ProtectedError(
            'Hard deletion is disabled while DATA_DELETION_PROTECTION is enabled.',
            [instance],
        )


@receiver(post_save, sender=Property)
@receiver(post_delete, sender=Property)
def invalidate_property_related_cache(sender, instance, **kwargs):
    """
    Invalidate cache when a property is saved or deleted
    """
    # Invalidate specific property cache
    if instance.id:
        invalidate_property_cache(instance.id)
    
    # Invalidate category cache
    if instance.category:
        invalidate_category_cache(instance.category)
    
    # Invalidate location caches
    if instance.governorate:
        invalidate_location_cache('governorate', instance.governorate)
    if instance.city:
        invalidate_location_cache('city', instance.city)
    
    # Invalidate general property caches
    cache.delete_many([
        CACHE_KEYS['featured_properties'],
        CACHE_KEYS['latest_properties'],
        'dynamic:properties_count',
        'dynamic:published_properties',
    ])


@receiver(post_save, sender=PropertyImage)
@receiver(post_delete, sender=PropertyImage)
def invalidate_property_image_cache(sender, instance, **kwargs):
    """
    Invalidate cache when property images are modified
    """
    if instance.property_id:
        invalidate_property_cache(instance.property_id)
        
        # Invalidate property detail cache
        cache.delete(f"property_detail:{instance.property_id}")
        cache.delete(f"property_images:{instance.property_id}")


@receiver(post_save, sender=HotelPage)
@receiver(post_delete, sender=HotelPage)
def invalidate_hotel_cache(sender, instance, **kwargs):
    """
    Invalidate cache when hotels are modified
    """
    # Invalidate specific hotel cache
    cache.delete(f"hotel:{instance.id}")
    cache.delete(f"hotel_detail:{instance.id}")
    
    # Invalidate location caches
    if instance.governorate:
        invalidate_location_cache('governorate', instance.governorate)
    if instance.city:
        invalidate_location_cache('city', instance.city)
    
    # Invalidate general hotel caches
    cache.delete_many([
        'dynamic:featured_hotels',
        'dynamic:latest_hotels',
        'dynamic:hotels_count',
    ])


def invalidate_user_cache(user_id: int):
    """
    Invalidate user-specific cache
    """
    cache.delete_many([
        f"user:{user_id}:favorites",
        f"user:{user_id}:saves",
        f"user:{user_id}:properties",
        f"user:{user_id}:notifications",
    ])
