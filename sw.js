/* keeps the site on this device: pages open at once, and a new version replaces all files together */
const NAME = 'phg-1622d25151', KEEP = ["./","src/map.js","src/graph.js","vendor/maplibre-gl.js","data/core.js","data/bio.js","data/geo.js","data/fam.js","data/faces.js","data/cred.js"];
addEventListener('install', e => e.waitUntil(caches.open(NAME).then(c => c.addAll(KEEP.map(u => new Request(u, { cache: 'no-cache' })))).then(() => skipWaiting())));
addEventListener('activate', e => e.waitUntil(caches.keys().then(a => Promise.all(a.filter(n => /^phg-/.test(n) && n !== NAME).map(n => caches.delete(n)))).then(() => clients.claim())));
addEventListener('fetch', e => {
  if (e.request.method !== 'GET' || new URL(e.request.url).origin !== location.origin) return;
  e.respondWith(caches.open(NAME).then(async c => { const old = await c.match(e.request, { ignoreSearch: true }); if (old) return old; const r = await fetch(e.request); if (r.ok) c.put(e.request, r.clone()); return r }));
});
