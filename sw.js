// Offline support: the first visit stores the app (including the .NET runtime) in the browser cache.
const CACHE = "star-coach-8b3de97ad680";
const ASSETS = [
  "./",
  "_framework/Coach.Core.wasm",
  "_framework/Coach.Web.wasm",
  "_framework/Microsoft.AspNetCore.Components.Web.wasm",
  "_framework/Microsoft.AspNetCore.Components.WebAssembly.wasm",
  "_framework/Microsoft.AspNetCore.Components.wasm",
  "_framework/Microsoft.Extensions.Configuration.Abstractions.wasm",
  "_framework/Microsoft.Extensions.Configuration.Json.wasm",
  "_framework/Microsoft.Extensions.Configuration.wasm",
  "_framework/Microsoft.Extensions.DependencyInjection.Abstractions.wasm",
  "_framework/Microsoft.Extensions.DependencyInjection.wasm",
  "_framework/Microsoft.Extensions.Logging.Abstractions.wasm",
  "_framework/Microsoft.Extensions.Logging.wasm",
  "_framework/Microsoft.Extensions.Options.wasm",
  "_framework/Microsoft.Extensions.Primitives.wasm",
  "_framework/Microsoft.JSInterop.WebAssembly.wasm",
  "_framework/Microsoft.JSInterop.wasm",
  "_framework/System.Collections.Concurrent.wasm",
  "_framework/System.Collections.wasm",
  "_framework/System.ComponentModel.wasm",
  "_framework/System.Console.wasm",
  "_framework/System.Diagnostics.DiagnosticSource.wasm",
  "_framework/System.Linq.wasm",
  "_framework/System.Memory.wasm",
  "_framework/System.Net.Http.wasm",
  "_framework/System.Net.Primitives.wasm",
  "_framework/System.Private.CoreLib.wasm",
  "_framework/System.Private.Uri.wasm",
  "_framework/System.Runtime.InteropServices.JavaScript.wasm",
  "_framework/System.Runtime.wasm",
  "_framework/System.Text.Encodings.Web.wasm",
  "_framework/System.Text.Json.wasm",
  "_framework/blazor.boot.json",
  "_framework/blazor.webassembly.js",
  "_framework/dotnet.js",
  "_framework/dotnet.native.js",
  "_framework/dotnet.native.wasm",
  "_framework/dotnet.runtime.js",
  "css/app.css",
  "icons/apple-touch-icon.png",
  "icons/icon-192.png",
  "icons/icon-512.png",
  "icons/icon-maskable-512.png",
  "index.html",
  "manifest.webmanifest",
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
  e.respondWith(caches.match(e.request, { ignoreSearch: true }).then((hit) => hit || fetch(e.request)));
});
