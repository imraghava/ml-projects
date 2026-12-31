// Offline support: the first visit stores the app (and Python) in the browser's cache.
const CACHE = "year-in-review-44b454a5eb10";
const ASSETS = [
  "./",
  "app.js",
  "duckdb/duckdb-browser-eh.worker.js",
  "duckdb/duckdb-eh.wasm",
  "duckdb/duckdb.mjs",
  "icons/apple-touch-icon.png",
  "icons/icon-192.png",
  "icons/icon-512.png",
  "icons/icon-maskable-512.png",
  "index.html",
  "manifest.webmanifest",
  "py/data/families.csv",
  "py/data/planned.csv",
  "py/data/repo.json",
  "py/files.json",
  "py/review/__init__.py",
  "py/review/api.py",
  "py/review/cluster.py",
  "py/review/model.py",
  "py/review/sqlfile.py",
  "py/review/text.py",
  "pyodide/pyodide-lock.json",
  "pyodide/pyodide.asm.mjs",
  "pyodide/pyodide.asm.wasm",
  "pyodide/pyodide.mjs",
  "pyodide/python_stdlib.zip",
  "results.json",
  "sql/dashboard.sql",
  "style.css",
  "tables/commits.csv",
  "tables/loc.csv",
  "tables/planned.csv",
  "tables/projects.csv",
  "tables/setup.sql"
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
    caches.match(e.request, { ignoreSearch: true }).then((hit) => hit || fetch(e.request)),
  );
});
