// Decision Ease service worker.
// Privacy rule: pages that belong to a logged-in user are NEVER stored on the device cache.
// We only cache public files (CSS, JS, icons) so the app opens fast, plus one offline page.
const VERSION = "v1";
const STATIC_CACHE = "decision-ease-static-" + VERSION;
const OFFLINE_URL = "/offline";
const PRECACHE = [
  "/static/css/style.css",
  "/static/js/pwa.js",
  "/static/icons/icon-192.png",
  "/static/icons/icon-512.png",
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(STATIC_CACHE).then((cache) =>
      Promise.all([
        cache.addAll(PRECACHE),
        fetch(OFFLINE_URL).then((res) => (res.ok ? cache.put(OFFLINE_URL, res) : null)),
      ])
    )
  );
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== STATIC_CACHE).map((k) => caches.delete(k)))
    ).then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  const request = event.request;
  if (request.method !== "GET") { return; }
  const url = new URL(request.url);
  if (url.origin !== self.location.origin) { return; }

  // Public static files: cache first, refresh in the background.
  if (url.pathname.startsWith("/static/")) {
    event.respondWith(
      caches.open(STATIC_CACHE).then((cache) =>
        cache.match(request).then((cached) => {
          const network = fetch(request).then((res) => {
            if (res.ok) { cache.put(request, res.clone()); }
            return res;
          }).catch(() => cached);
          return cached || network;
        })
      )
    );
    return;
  }

  // Page visits: always go to the network (fresh, private). Offline page only if it fails.
  if (request.mode === "navigate") {
    event.respondWith(
      fetch(request).catch(() => caches.match(OFFLINE_URL))
    );
  }
});
