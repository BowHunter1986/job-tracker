// Lets the app open with no signal. Always uses the newest files when there is one.
const FILES = ['./', 'index.html', 'hosted.js', 'drawing.js', 'manifest.json', 'icon-180.png', 'icon-512.png', 'logo.webp', 'logo-full.webp', 'logo-full-dark.webp'];
self.addEventListener('install', e => { self.skipWaiting(); e.waitUntil(caches.open('app').then(c => c.addAll(FILES))); });
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET' || u.origin !== location.origin || u.pathname.endsWith('api.php') || /\/(share|privacy|terms|manual)\.html$/.test(u.pathname)) return;
  const key = e.request.mode === 'navigate' ? 'index.html' : e.request;
  e.respondWith((async () => {
    const c = await caches.open('app'), old = await c.match(key, { ignoreSearch: true });
    const net = fetch(e.request).then(r => { if (r.ok) c.put(key, r.clone()); return r; });
    if (!old) return net;
    return Promise.race([net.catch(() => old), new Promise(r => setTimeout(() => r(old), 4000))]);
  })());
});
