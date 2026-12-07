// KitProof offline shell. Pages and assets are network-first with a cached fallback.
// API responses are never cached: a plan must come from the server or not at all.
const CACHE = "kitproof-shell-v2";
const SHELL = ["/", "/app.css", "/field.css", "/studio.css", "/app.js", "/icon.svg", "/manifest.webmanifest",
  "/fonts/source-sans-3.woff2", "/fonts/playfair-display-latin-600-normal.woff2",
  "/fonts/ibm-plex-mono-latin-400-normal.woff2"];
self.addEventListener("install", (event) => {
  event.waitUntil(caches.open(CACHE).then((cache) => cache.addAll(SHELL)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", (event) => {
  event.waitUntil(caches.keys().then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
    .then(() => self.clients.claim()));
});
self.addEventListener("fetch", (event) => {
  const url = new URL(event.request.url);
  if (event.request.method !== "GET" || url.origin !== location.origin || url.pathname.startsWith("/api/") || url.pathname === "/mcp") return;
  event.respondWith(
    fetch(event.request).then((response) => {
      if (response.ok && (SHELL.includes(url.pathname) || url.pathname.startsWith("/fonts/"))) {
        const copy = response.clone();
        caches.open(CACHE).then((cache) => cache.put(url.pathname, copy));
      }
      return response;
    }).catch(() => caches.match(url.pathname).then((hit) => hit || caches.match("/")))
  );
});
