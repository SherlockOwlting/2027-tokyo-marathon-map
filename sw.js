const APP_CACHE = "tokyo2027-app-v10";
const TILE_CACHE = "tokyo2027-tiles-v1";
const APP_SHELL = [
  "./",
  "./index.html",
  "./manifest.webmanifest",
  "./icon-192.png",
  "./icon-512.png"
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(APP_CACHE).then((cache) => cache.addAll(APP_SHELL)).then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(
        keys
          .filter((k) => k !== APP_CACHE && k !== TILE_CACHE)
          .map((k) => caches.delete(k))
      )
    ).then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);

  // OpenStreetMap tile cache-first handler
  if (url.hostname === "tile.openstreetmap.org") {
    event.respondWith(
      caches.open(TILE_CACHE).then(async (cache) => {
        const hit = await cache.match(req.url);
        if (hit) return hit;
        try {
          const res = await fetch(req);
          if (res && res.status === 200) {
            cache.put(req.url, res.clone()).catch(() => {});
          }
          return res;
        } catch (_) {
          return new Response("", { status: 504, statusText: "Offline Tile Miss" });
        }
      })
    );
    return;
  }

  // Same-origin app shell
  if (url.origin === self.location.origin) {
    if (req.mode === "navigate" || url.pathname.endsWith("/") || url.pathname.endsWith("/index.html")) {
      event.respondWith(
        caches.open(APP_CACHE).then(async (cache) => {
          const cached = (await cache.match(req.url)) || (await cache.match("./index.html")) || (await cache.match("./"));
          const controller = new AbortController();
          const timer = setTimeout(() => controller.abort(), 2200);
          try {
            const net = await fetch(req, { signal: controller.signal });
            clearTimeout(timer);
            if (net && net.status === 200) {
              cache.put("./index.html", net.clone()).catch(() => {});
            }
            return net;
          } catch (_) {
            clearTimeout(timer);
            if (cached) return cached;
            return new Response("Offline", { status: 503, statusText: "Offline" });
          }
        })
      );
      return;
    }

    event.respondWith(
      caches.open(APP_CACHE).then(async (cache) => {
        const hit = await cache.match(req.url);
        if (hit) return hit;
        try {
          const net = await fetch(req);
          if (net && net.status === 200) cache.put(req.url, net.clone()).catch(() => {});
          return net;
        } catch (_) {
          return new Response("", { status: 504 });
        }
      })
    );
  }
});
