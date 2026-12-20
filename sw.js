/* Offline support for the web version of the Bible app (GitHub Pages / iPad home-screen icon).
   The Android app never uses this file: kjv-bible.html registers it only when it is served over
   http(s) and is not running inside Capacitor.

   WHEN YOU CHANGE ANY data-*.js FILE: raise VERSION below (v1 -> v2). Devices then throw away their
   old copy and download the new one. The page itself (kjv-bible.html) refreshes on its own: open the
   app once to fetch the new page in the background, and it is in use the next time you open it. */
const VERSION = 'v1';
const CACHE = 'kjv-bible-' + VERSION;
const CORE = ['./', 'index.html', 'kjv-bible.html', 'manifest.webmanifest', 'precache.json',
  'apple-touch-icon.png', 'icon-192.png', 'icon-512.png',
  'home/', 'home/index.html', 'home/manifest.webmanifest',
  'home/apple-touch-icon.png', 'home/icon-192.png', 'home/icon-512.png'];
const SHELL = new Set(['', 'index.html', 'kjv-bible.html', 'manifest.webmanifest', 'precache.json']);

self.addEventListener('install', e => {
  e.waitUntil(
    caches.open(CACHE)
      .then(c => c.addAll(CORE.map(u => new Request(u, { cache: 'reload' }))))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', e => {
  e.waitUntil(
    caches.keys()
      .then(keys => Promise.all(keys
        .filter(k => k.startsWith('kjv-bible-') && k !== CACHE)
        .map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', e => {
  const r = e.request;
  if (r.method !== 'GET') return;
  const u = new URL(r.url);
  if (u.origin !== location.origin) return;
  const key = u.origin + u.pathname;
  const name = u.pathname.split('/').pop();
  if (r.mode === 'navigate' || SHELL.has(name)) e.respondWith(shell(e, key));
  else e.respondWith(cacheFirst(e, key));
});

/* The page, icons and file list: show the saved copy at once, refresh it quietly for next time. */
async function shell(e, key) {
  const cache = await caches.open(CACHE);
  const hit = await cache.match(key);
  const net = fetch(key, { cache: 'no-cache' })
    .then(res => { if (res && res.ok) cache.put(key, res.clone()); return res; })
    .catch(() => null);
  if (hit) { e.waitUntil(net); return hit; }
  return (await net) || Response.error();
}

/* The big data files: saved once, then always read from the device. */
async function cacheFirst(e, key) {
  const cache = await caches.open(CACHE);
  const hit = await cache.match(key);
  if (hit) return hit;
  const res = await fetch(key);
  if (res && res.ok) e.waitUntil(cache.put(key, res.clone()));
  return res;
}
