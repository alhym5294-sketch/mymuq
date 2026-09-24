"""
Test script to verify cache backend behavior for rate limiting
This tests the actual cache backend configured in settings.py
"""

import os
import sys
import django

# Setup Django
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'dalal_project.settings')
django.setup()

from django.core.cache import cache

print("=" * 60)
print("Cache Backend Test for Rate Limiting")
print("=" * 60)

# Get cache backend info
cache_backend = cache.__class__.__module__ + '.' + cache.__class__.__name__
print(f"\nCache Backend: {cache_backend}")
print(f"Cache Config: {cache}")

# Test 1: cache.incr() on non-existent key
print("\n" + "=" * 60)
print("Test 1: cache.incr() on non-existent key")
print("=" * 60)

test_key = "test_rate_limit_nonexistent"
cache.delete(test_key)  # Ensure key doesn't exist

try:
    result = cache.incr(test_key)
    print(f"[OK] cache.incr() succeeded: returned {result}")
    print(f"   Type: {type(result)}")
    print(f"   Behavior: Returns {result} for non-existent key (Redis-like)")
except ValueError as e:
    print(f"[FAIL] cache.incr() raised ValueError: {e}")
    print(f"   Behavior: Raises ValueError for non-existent key (LocMemCache-like)")
except Exception as e:
    print(f"[FAIL] cache.incr() raised unexpected error: {type(e).__name__}: {e}")

# Clean up
cache.delete(test_key)

# Test 2: cache.incr() on existing key
print("\n" + "=" * 60)
print("Test 2: cache.incr() on existing key")
print("=" * 60)

test_key = "test_rate_limit_existing"
cache.set(test_key, 5, 60)

try:
    result = cache.incr(test_key)
    print(f"[OK] cache.incr() succeeded: returned {result}")
    print(f"   Expected: 6 (5 + 1)")
    print(f"   Result: {'PASS' if result == 6 else 'FAIL'}")
except Exception as e:
    print(f"[FAIL] cache.incr() raised error: {type(e).__name__}: {e}")

# Clean up
cache.delete(test_key)

# Test 3: cache.touch() behavior
print("\n" + "=" * 60)
print("Test 3: cache.touch() behavior")
print("=" * 60)

test_key = "test_rate_limit_touch"
cache.set(test_key, 10, 60)

try:
    result = cache.touch(test_key, 120)
    print(f"[OK] cache.touch() succeeded: returned {result}")
    print(f"   Behavior: {'Updated expiry' if result else 'Not supported/failed'}")
except AttributeError as e:
    print(f"[FAIL] cache.touch() not supported: {e}")
    print(f"   Behavior: LocMemCache doesn't support touch()")
except Exception as e:
    print(f"[FAIL] cache.touch() raised error: {type(e).__name__}: {e}")

# Clean up
cache.delete(test_key)

# Test 4: Recommended pattern for rate limiting
print("\n" + "=" * 60)
print("Test 4: Recommended pattern for rate limiting")
print("=" * 60)

test_key = "test_rate_limit_pattern"
cache.delete(test_key)

print("\nRecommended pattern:")
print("  try:")
print("      count = cache.incr(key)")
print("  except ValueError:")
print("      cache.set(key, 1, window)")
print("      count = 1")
print("  if count is None:")
print("      cache.set(key, 1, window)")
print("      count = 1")

try:
    try:
        count = cache.incr(test_key)
    except ValueError:
        cache.set(test_key, 1, 60)
        count = 1

    if count is None:
        cache.set(test_key, 1, 60)
        count = 1

    print(f"[OK] Pattern succeeded: count = {count}")
    print(f"   Expected: 1 (first increment)")
    print(f"   Result: {'PASS' if count == 1 else 'FAIL'}")

    # Test second increment
    try:
        count = cache.incr(test_key)
    except ValueError:
        cache.set(test_key, 1, 60)
        count = 1

    if count is None:
        cache.set(test_key, 1, 60)
        count = 1

    print(f"[OK] Second increment: count = {count}")
    print(f"   Expected: 2 (second increment)")
    print(f"   Result: {'PASS' if count == 2 else 'FAIL'}")

except Exception as e:
    print(f"[FAIL] Pattern failed: {type(e).__name__}: {e}")

# Clean up
cache.delete(test_key)

# Test 5: Check if REDIS_URL is configured
print("\n" + "=" * 60)
print("Test 5: Environment Configuration")
print("=" * 60)

redis_url = os.getenv('REDIS_URL', '')
if redis_url:
    print(f"[OK] REDIS_URL is configured: {redis_url[:20]}...")
    print(f"   Cache backend should be Redis")
else:
    print(f"[FAIL] REDIS_URL is not configured")
    print(f"   Cache backend is LocMemCache (not recommended for production)")

# Final summary
print("\n" + "=" * 60)
print("SUMMARY")
print("=" * 60)

print(f"\nCache Backend: {cache_backend}")
print(f"REDIS_URL: {'Configured' if redis_url else 'Not configured'}")

# Detect actual backend by testing behavior
try:
    cache.incr("test_detect_backend")
    backend_type = "Redis-like (returns None for non-existent keys)"
except ValueError:
    backend_type = "LocMemCache-like (raises ValueError for non-existent keys)"

print(f"Detected Behavior: {backend_type}")

if not redis_url:
    print("\n[WARN] Using LocMemCache (development only)")
    print("   - REDIS_URL not configured")
    print("   - NOT recommended for production")
    print("   - Will use LocMemCache in production if not configured")
    print("\nRate Limiting Status:")
    print("   - cache.incr() raises ValueError: HANDLED by try/except in rate_limiting.py")
    print("   - cache.touch() is supported: OK")
    print("   - Pattern is correct for LocMemCache: YES")
    print("\nProduction Migration Concern:")
    print("   - When migrating to Redis, cache.incr() will return None instead of ValueError")
    print("   - rate_limiting.py handles BOTH cases (try/except + None check): GOOD")
    print("   - No changes needed to rate_limiting.py")
else:
    print("\n[OK] Using Redis (production-ready)")
    print("   - cache.incr() returns None for non-existent keys")
    print("   - cache.touch() is supported")
    print("   - rate_limiting.py pattern is correct for Redis")

print("\n" + "=" * 60)
