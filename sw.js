const CACHE_NAME = "beinventoryspace-pro-v6-login-professionnel";
const ASSETS = ["/", "/styles.css", "/app.js", "/manifest.json", "/assets/icon.svg", "/assets/icon-192.png", "/assets/icon-512.png", "/assets/app-preview.svg"];
self.addEventListener("install", event => event.waitUntil(caches.open(CACHE_NAME).then(cache => cache.addAll(ASSETS))));
self.addEventListener("activate", event => event.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(key => key !== CACHE_NAME).map(key => caches.delete(key))))));
self.addEventListener("fetch", event => { if (event.request.method === "GET") event.respondWith(fetch(event.request).then(response => { const copy=response.clone(); caches.open(CACHE_NAME).then(cache=>cache.put(event.request,copy)); return response; }).catch(()=>caches.match(event.request))); });
