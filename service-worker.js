// A name for this version of the cache
const CACHE_NAME = "cafe-finigan-v25";

const STATIC_ASSETS = [
  "/",
  "/index",
  "/menu",
  "/orders",
  "/manifest.json",
  "/static/style.css",
  "/static/menu.js",
  "/static/orders.js",
  "/static/thanks.js",
  "/static/images/icons/logo-192.webp",
  "/static/images/icons/logo-512.webp",
  "/static/images/logo.webp",
  "/static/images/hero.webp",
  "/static/images/menu-banner.webp",
  "/static/images/poached_eggs_on_toast.webp",
  "/static/images/beef_burger.webp",
  "/static/images/ham_and_cheese_croissant.webp",
  "/static/images/potato_wedges.webp",
  "/static/images/banana_bread.webp",
  "/static/images/chocolate_muffin.webp",
  "/static/images/flat_white.webp",
  "/static/images/iced_latte.webp",
  "/static/images/orange_juice.webp",
  "/static/images/mocha.webp",
  "/static/menu-offline.json"
];

// Install event: pre-cache all static assets
self.addEventListener("install", event => {
  event.waitUntil(
  caches.open(CACHE_NAME).then(cache => {
    return cache.addAll(STATIC_ASSETS);
  })
  );
});

// Activate event: remove old caches that don't match the current version
self.addEventListener("activate", event => {
  event.waitUntil(
    caches.keys().then(keys => {
      return Promise.all(
        keys.map(key => {
          if (key !== CACHE_NAME) {
            return caches.delete(key);
          }
        })
      );
    })
  );
});

// Fetch event: use cache first, then network
self.addEventListener("fetch", event => {
  const Requesturl = new URL(event.request.url);

  // Avoids caching sensitive routes or information
  if (
    Requesturl.pathname.startsWith("/thanks") ||
    Requesturl.pathname.startsWith("/feedback") ||
    Requesturl.pathname.startsWith("/postorders")
  ) {
    event.respondWith(fetch(event.request));
    return;
  }

  // Run fetchmenu caching separately, try server -> put in cache, otherwise use cache
  else if (Requesturl.pathname.startsWith("/fetchmenu")) {
    event.respondWith(
      fetch(event.request)
        .then(res => {
          const clone = res.clone();

          return caches.open(CACHE_NAME).then(cache => {
          cache.put("/fetchmenu", clone);
          return res;
          });
        })
        .catch(() => {
          return caches.match("/fetchmenu").then(cached => {
            if (cached) return cached;

            // Only fallback if absolutely necessary
            return new Response(JSON.stringify({ error: "Offline" }), {
            headers: { "Content-Type": "application/json" }
            });
          });
        })
    );
    return; // prevent duplicate respondWith
  }
  else {
  event.respondWith(
    caches.match(event.request).then(cachedResponse => {
      return cachedResponse || fetch(event.request);
    })
  );
  }
});