// Offline support: the app shell is stored on install; PHP itself (php_8_3.wasm, about 18 MB) is stored the first
// time the browser fetches it, so after one visit the app works without a network.
const CACHE = "price-war-5f43301ce607";
const ASSETS = [
  "./",
  "agents.json",
  "assets/index-BCK0DF9a.js",
  "assets/index-CVRob1-2.css",
  "assets/no-php-CONIJioe.js",
  "assets/php-8-3-Dm58i_0J.js",
  "assets/php_8_3-KscCzYhi.js",
  "assets/worker-CqmMwE65.js",
  "icons/apple-touch-icon.png",
  "icons/icon-192.png",
  "icons/icon-512.png",
  "icons/icon-maskable-512.png",
  "index.html",
  "manifest.json",
  "php/PriceWar/App.php",
  "php/PriceWar/Bots.php",
  "php/PriceWar/Json.php",
  "php/PriceWar/Market.php",
  "php/PriceWar/Session.php",
  "php/PriceWar/autoload.php",
  "results.json"
];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(ASSETS)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim()),
  );
});

self.addEventListener("fetch", (e) => {
  if (e.request.method !== "GET" || new URL(e.request.url).origin !== location.origin) return;
  e.respondWith(
    caches.match(e.request, { ignoreSearch: true }).then((hit) => hit || fetch(e.request).then((res) => {
      if (res.ok && res.status === 200) {
        const copy = res.clone();
        caches.open(CACHE).then((c) => c.put(e.request, copy));
      }
      return res;
    })),
  );
});
