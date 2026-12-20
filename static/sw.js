// IRAQ GYM - Advanced Service Worker
// Version: 2.0
// Features: Offline support, Cache strategies, Background sync

const CACHE_VERSION = 'v2';
const CACHE_NAME = `iraq-gym-${CACHE_VERSION}`;

// Cache strategies
const CACHE_STRATEGIES = {
  // Assets that never change - cache first
  STATIC_ASSETS: [
    '/static/css/',
    '/static/js/',
    '/static/icons/',
    '/static/manifest.json',
    '/static/sw.js'
  ],
  
  // Pages that should be cached but updated
  DYNAMIC_PAGES: [
    '/',
    '/accounts/login/',
    '/accounts/dashboard/',
    '/admin-panel/'
  ],
  
  // API calls - network first with fallback
  API_ROUTES: [
    '/api/'
  ]
};

// Offline fallback page
const OFFLINE_FALLBACK = '/offline.html';

// Install event - pre-cache critical assets
self.addEventListener('install', event => {
  console.log('[SW] Installing Service Worker:', CACHE_VERSION);
  
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then(cache => {
        console.log('[SW] Pre-caching static assets');
        return cache.addAll(CACHE_STRATEGIES.STATIC_ASSETS);
      })
      .then(() => {
        // Skip waiting to activate immediately
        return self.skipWaiting();
      })
  );
});

// Activate event - clean old caches
self.addEventListener('activate', event => {
  console.log('[SW] Activating Service Worker:', CACHE_VERSION);
  
  event.waitUntil(
    caches.keys()
      .then(cacheNames => {
        return Promise.all(
          cacheNames.map(cacheName => {
            if (cacheName !== CACHE_NAME) {
              console.log('[SW] Deleting old cache:', cacheName);
              return caches.delete(cacheName);
            }
          })
        );
      })
      .then(() => {
        // Take control of all clients immediately
        return self.clients.claim();
      })
  );
});

// Fetch event - handle different strategies
self.addEventListener('fetch', event => {
  const { request } = event;
  const url = new URL(request.url);

  // Skip non-GET requests
  if (request.method !== 'GET') {
    return;
  }

  // Skip chrome extensions and other protocols
  if (!url.protocol.startsWith('http')) {
    return;
  }

  // API routes - Network First with fallback
  if (url.pathname.startsWith('/api/')) {
    event.respondWith(networkFirstStrategy(request));
    return;
  }

  // Static assets - Cache First
  if (CACHE_STRATEGIES.STATIC_ASSETS.some(path => url.pathname.startsWith(path))) {
    event.respondWith(cacheFirstStrategy(request));
    return;
  }

  // Dynamic pages - Stale While Revalidate
  if (CACHE_STRATEGIES.DYNAMIC_PAGES.some(path => url.pathname.startsWith(path) || url.pathname === path)) {
    event.respondWith(staleWhileRevalidateStrategy(request));
    return;
  }

  // Default - Network First with offline fallback
  event.respondWith(networkFirstWithFallback(request));
});

// Cache First Strategy - best for static assets
async function cacheFirstStrategy(request) {
  const cache = await caches.open(CACHE_NAME);
  const cachedResponse = await cache.match(request);
  
  if (cachedResponse) {
    return cachedResponse;
  }
  
  try {
    const networkResponse = await fetch(request);
    if (networkResponse.ok) {
      cache.put(request, networkResponse.clone());
    }
    return networkResponse;
  } catch (error) {
    console.error('[SW] Cache First failed:', error);
    throw error;
  }
}

// Network First Strategy - best for API calls
async function networkFirstStrategy(request) {
  const cache = await caches.open(CACHE_NAME);
  
  try {
    const networkResponse = await fetch(request);
    if (networkResponse.ok) {
      cache.put(request, networkResponse.clone());
    }
    return networkResponse;
  } catch (error) {
    console.log('[SW] Network failed, trying cache:', error);
    const cachedResponse = await cache.match(request);
    if (cachedResponse) {
      return cachedResponse;
    }
    throw error;
  }
}

// Stale While Revalidate Strategy - best for dynamic pages
async function staleWhileRevalidateStrategy(request) {
  const cache = await caches.open(CACHE_NAME);
  const cachedResponse = await cache.match(request);
  
  // Fetch in background
  const fetchPromise = fetch(request).then(networkResponse => {
    if (networkResponse.ok) {
      cache.put(request, networkResponse.clone());
    }
    return networkResponse;
  }).catch(error => {
    console.error('[SW] Background fetch failed:', error);
    return cachedResponse;
  });
  
  // Return cached version immediately, or fetch if no cache
  return cachedResponse || fetchPromise;
}

// Network First with Offline Fallback
async function networkFirstWithFallback(request) {
  const cache = await caches.open(CACHE_NAME);
  
  try {
    const networkResponse = await fetch(request);
    if (networkResponse.ok) {
      cache.put(request, networkResponse.clone());
    }
    return networkResponse;
  } catch (error) {
    console.log('[SW] Network failed, trying cache or fallback:', error);
    const cachedResponse = await cache.match(request);
    if (cachedResponse) {
      return cachedResponse;
    }
    
    // Return offline fallback for HTML requests
    if (request.headers.get('accept').includes('text/html')) {
      return cache.match(OFFLINE_FALLBACK) || new Response('Offline - No connection available', {
        status: 503,
        statusText: 'Service Unavailable',
        headers: new Headers({
          'Content-Type': 'text/plain'
        })
      });
    }
    
    throw error;
  }
}

// Background Sync for offline actions
self.addEventListener('sync', event => {
  console.log('[SW] Background sync:', event.tag);
  
  if (event.tag === 'sync-attendance') {
    event.waitUntil(syncAttendance());
  } else if (event.tag === 'sync-payments') {
    event.waitUntil(syncPayments());
  }
});

// Handle push notifications
self.addEventListener('push', event => {
  console.log('[SW] Push notification received');
  
  const options = {
    body: event.data ? event.data.text() : 'IRAQ GYM - إشعار جديد',
    icon: '/static/icons/icon-192x192.png',
    badge: '/static/icons/icon-72x72.png',
    vibrate: [200, 100, 200],
    data: {
      dateOfArrival: Date.now(),
      primaryKey: 1
    },
    actions: [
      {
        action: 'explore',
        title: 'عرض',
        icon: '/static/icons/icon-96x96.png'
      },
      {
        action: 'close',
        title: 'إغلاق',
        icon: '/static/icons/icon-96x96.png'
      }
    ]
  };
  
  event.waitUntil(
    self.registration.showNotification('IRAQ GYM', options)
  );
});

// Handle notification clicks
self.addEventListener('notificationclick', event => {
  console.log('[SW] Notification clicked:', event.notification.data);
  
  event.notification.close();
  
  if (event.action === 'explore') {
    event.waitUntil(
      clients.openWindow('/')
    );
  }
});

// Sync attendance data (placeholder)
async function syncAttendance() {
  // Implement sync logic for attendance data
  console.log('[SW] Syncing attendance data');
}

// Sync payment data (placeholder)
async function syncPayments() {
  // Implement sync logic for payment data
  console.log('[SW] Syncing payment data');
}

// Periodic cache cleanup (every 24 hours)
setInterval(() => {
  caches.open(CACHE_NAME).then(cache => {
    cache.keys().then(keys => {
      keys.forEach(request => {
        const url = new URL(request.url);
        // Keep API cache for 1 hour, static assets for 30 days
        if (url.pathname.startsWith('/api/')) {
          cache.delete(request);
        }
      });
    });
  });
}, 24 * 60 * 60 * 1000);
