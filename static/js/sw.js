const CACHE_NAME = 'muqano-pwa-v3';
const OFFLINE_URL = '/offline/';
const PRECACHE_URLS = [
  '/',
  '/offline/',
  '/static/css/style.css',
  '/static/css/dalal-theme.css',
  '/static/css/premium-ui.css',
  '/static/css/responsive.css',
  '/static/js/app.js',
  '/static/js/push-notifications.js',
  '/static/images/favicon.svg',
  '/static/manifest.json'
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(PRECACHE_URLS)).then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k)))
    ).then(() => self.clients.claim())
  );
});

// Push Notification Handler
// Payload structure (set by properties/web_push_service.py build_payload):
// { title, body, icon, badge, link, notification_id, type, data, actions, timestamp }
self.addEventListener('push', (event) => {
  if (!event.data) {
    return;
  }

  let payload = {};
  try {
    payload = event.data.json();
  } catch (e) {
    payload = { title: 'إشعار جديد', body: event.data.text() || '' };
  }

  const options = {
    body: payload.body || payload.message || '',
    icon: payload.icon || '/static/images/favicon.svg',
    badge: payload.badge || '/static/images/favicon.svg',
    vibrate: [200, 100, 200],
    data: {
      link: payload.link || payload.data?.link || '/',
      notification_id: payload.notification_id || null,
      type: payload.type || ''
    },
    tag: payload.notification_id ? ('n' + payload.notification_id) : 'muqano-default'
  };

  event.waitUntil(
    self.registration.showNotification(payload.title || 'إشعار جديد', options)
      .then(() => self.clients.matchAll({ type: 'window' }))
      .then((clients) => {
        clients.forEach((client) => {
          client.postMessage({ type: 'push_received', payload: payload });
        });
      })
  );
});

// Notification Click Handler - open/focus the correct internal page
self.addEventListener('notificationclick', (event) => {
  event.notification.close();
  const link = (event.notification.data && event.notification.data.link) || '/';

  event.waitUntil(
    self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then((clients) => {
      for (const client of clients) {
        try {
          const samePath = new URL(client.url).pathname === new URL(link, self.location.origin).pathname;
          if (samePath) {
            return client.focus();
          }
        } catch (e) { /* ignore malformed URLs */ }
      }
      if (self.clients.openWindow) {
        return self.clients.openWindow(link);
      }
      return undefined;
    })
  );
});

self.addEventListener('fetch', (event) => {
  const request = event.request;
  if (request.method !== 'GET') return;

  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;

  // Network-first for API / dashboard (always fresh)
  if (url.pathname.startsWith('/api/') || url.pathname.startsWith('/dashboard/') || url.pathname.startsWith('/admin/')) {
    event.respondWith(fetch(request).catch(() => caches.match(OFFLINE_URL)));
    return;
  }

  // Cache-first for static assets
  if (url.pathname.startsWith('/static/') || url.pathname.startsWith('/media/')) {
    event.respondWith(
      caches.match(request).then((cached) => {
        const fetchPromise = fetch(request).then((response) => {
          if (response && response.status === 200) {
            const clone = response.clone();
            caches.open(CACHE_NAME).then((cache) => cache.put(request, clone));
          }
          return response;
        }).catch(() => cached);
        return cached || fetchPromise;
      })
    );
    return;
  }

  // Network-first for pages, fallback to cache / offline
  event.respondWith(
    fetch(request)
      .then((response) => {
        if (response && response.status === 200 && response.type === 'basic') {
          const clone = response.clone();
          caches.open(CACHE_NAME).then((cache) => cache.put(request, clone));
        }
        return response;
      })
      .catch(() =>
        caches.match(request).then((cached) => cached || caches.match(OFFLINE_URL))
      )
  );
});
