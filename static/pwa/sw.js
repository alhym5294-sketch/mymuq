/* IRAQ GYM PWA service worker — استراتيجية بسيطة:
   - الملفات الساكنة (css/js/icons): cache-first
   - صفحات التطبيق: network-first مع الرجوع للكاش عند انقطاع الاتصال
   - مسارات API/البوابات: لا تُخزَّن أبداً
*/
const VERSION = 'iraqgym-v1';
const STATIC_CACHE = VERSION + '-static';
const PAGE_CACHE = VERSION + '-pages';

self.addEventListener('install', (event) => {
  self.skipWaiting();
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) => Promise.all(
      keys.filter((k) => !k.startsWith(VERSION)).map((k) => caches.delete(k))
    ))
  );
  event.waitUntil(self.clients.claim());
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;

  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;
  // لا نخزن أي شيء تحت /api/ أو بوابات الأردوينو
  if (url.pathname.includes('/api/') || url.pathname.startsWith('/media/')) return;

  if (url.pathname.startsWith('/static/')) {
    event.respondWith(
      caches.open(STATIC_CACHE).then(async (cache) => {
        const hit = await cache.match(req);
        if (hit) return hit;
        const res = await fetch(req);
        cache.put(req, res.clone());
        return res;
      })
    );
    return;
  }

  if (req.mode === 'navigate') {
    event.respondWith(
      caches.open(PAGE_CACHE).then(async (cache) => {
        try {
          const res = await fetch(req);
          cache.put(req, res.clone());
          return res;
        } catch (err) {
          const hit = await cache.match(req);
          if (hit) return hit;
          return new Response('لا يوجد اتصال بالإنترنت — افتح التطبيق لاحقاً من شبكة تعمل', {
            status: 503,
            headers: { 'Content-Type': 'text/html; charset=utf-8' },
          });
        }
      })
    );
  }
});
