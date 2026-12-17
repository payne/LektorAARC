{#- Service worker, rendered by the build so its cache is named after the commit: each deploy
    installs a new worker, which drops the old cache. Paths are relative to this file (the site root). -#}
{%- set v = site_version() -%}
// Ak-Sar-Ben ARC service worker. Built from commit {{ v.commit }}.
const CACHE = "aarc-{{ v.commit }}";

// Saved at install so the main pages work offline.
const PRECACHE = [
  "./",
  "events/", "repeaters/", "get-licensed/", "news/", "about/", "about-this-site/", "contacts/", "join/",
  "data/meetings.json", "data/events.json", "data/repeaters.json", "data/nets.json",
  "{{ '/css/site.css'|asseturl }}", "{{ '/js/site.js'|asseturl }}",
  "img/shield.gif", "favicon.ico", "manifest.webmanifest", "icons/icon-192.png",
];

self.addEventListener("install", (event) => {
  event.waitUntil(caches.open(CACHE).then((cache) =>
    // One missing page shouldn't stop the worker from installing.
    Promise.all(PRECACHE.map((url) => cache.add(new Request(url, { cache: "reload" })).catch(() => {})))));
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(caches.keys()
    .then((keys) => Promise.all(keys.filter((k) => k.startsWith("aarc-") && k !== CACHE).map((k) => caches.delete(k))))
    .then(() => self.clients.claim()));
});

const OFFLINE = `<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Offline · Ak-Sar-Ben ARC</title><body style="font:16px/1.5 system-ui,sans-serif;max-width:32rem;margin:4rem auto;padding:0 1rem;color:#1b2420">
<h1>You're offline</h1><p>This page hasn't been saved on this device yet. Check your connection and try again.</p>
<p><a href="./" style="color:#17602f">Go to the home page</a></p></body></html>`;

const save = (request, response) => {
  if (response.ok && response.type === "basic") {
    const copy = response.clone();
    caches.open(CACHE).then((cache) => cache.put(request, copy));
  }
  return response;
};

self.addEventListener("fetch", (event) => {
  const request = event.request;
  const url = new URL(request.url);
  // Only this site's own files; PDFs (large, often downloads) and the version check go straight to the network.
  if (request.method !== "GET" || url.origin !== location.origin || !url.pathname.startsWith(new URL("./", location).pathname)) return;
  if (url.pathname.endsWith(".pdf") || url.pathname.endsWith("/version.json") || url.pathname.endsWith("/sw.js")) return;

  if (request.mode === "navigate" || url.pathname.endsWith(".json")) {
    // Pages and data: newest from the network (revalidated, not from the browser's HTTP cache);
    // the saved copy only when offline.
    event.respondWith(
      fetch(request.mode === "navigate" ? request.url : request, { cache: "no-cache" })
        .then((response) => {
          if (request.mode === "navigate" && response.redirected) return Response.redirect(response.url, 302);
          return save(request, response);
        })
        .catch(() => caches.match(request, { ignoreSearch: request.mode === "navigate" }).then((hit) => hit ||
          (request.mode === "navigate" ? new Response(OFFLINE, { headers: { "Content-Type": "text/html; charset=utf-8" } }) : Response.error()))));
    return;
  }

  // Styles, scripts and pictures: saved copy first. Their URLs change when they do
  // (site.css?h=…), and the whole cache is replaced with each deploy.
  event.respondWith(caches.match(request).then((hit) => hit || fetch(request).then((response) => save(request, response))));
});
