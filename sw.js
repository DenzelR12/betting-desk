/* Betting Desk service worker (Dec 18, 2026, F8).
   Network-first for page navigations, so a home-screen install
   always loads the newest published snapshot and only falls back
   to the cached page when the network is gone. The icons and the
   manifest are cache-first. The cache name is versioned; old
   caches are deleted on activate. This file is a STATIC repo file
   like the icons - the refresh jobs must never delete it. */
var CACHE = "betting-desk-v1";
var STATIC_FILES = ["./manifest.json", "./apple-touch-icon.png", "./icon-192.png", "./icon-512.png", "./icon.svg"];

self.addEventListener("install", function (event) {
  self.skipWaiting();
  event.waitUntil(
    caches.open(CACHE).then(function (cache) { return cache.addAll(STATIC_FILES); }).catch(function () {})
  );
});

self.addEventListener("activate", function (event) {
  event.waitUntil(
    caches.keys().then(function (names) {
      return Promise.all(names.map(function (name) {
        return name === CACHE ? Promise.resolve() : caches.delete(name);
      }));
    }).then(function () { return self.clients.claim(); })
  );
});

self.addEventListener("fetch", function (event) {
  var request = event.request;
  if (request.method !== "GET") return;
  if (request.cache === "no-store") return; // the page's self-update check must reach the network untouched
  if (request.mode === "navigate") {
    event.respondWith(
      fetch(request).then(function (response) {
        var copy = response.clone();
        caches.open(CACHE).then(function (cache) { cache.put("./index.html", copy); }).catch(function () {});
        return response;
      }).catch(function () {
        return caches.match("./index.html", { ignoreSearch: true });
      })
    );
    return;
  }
  event.respondWith(
    caches.match(request, { ignoreSearch: true }).then(function (hit) {
      return hit || fetch(request);
    })
  );
});
