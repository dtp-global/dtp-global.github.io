const CACHE_NAME = "dtp-global-cache-v7";
const STATIC_ASSETS = [
  "./",
  "./index.html",
  "./jobs.html",
  "./scores.html",
  "./indicator.html",
  "./traffic.html",
  "./style.css",
  "./manifest.json",
  "./logo.jpg"
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(STATIC_ASSETS)).catch(() => {})
  );
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(
        keys
          .filter((key) => key !== CACHE_NAME)
          .map((key) => caches.delete(key))
      )
    )
  );
  self.clients.claim();
});

self.addEventListener("fetch", (event) => {
  const { request } = event;
  if (request.method !== "GET") return;

  const url = new URL(request.url);

  // Always prefer fresh network data for Supabase API and ESPN live score endpoints
  if (
    url.hostname.includes("supabase.co") ||
    url.hostname.includes("espn.com")
  ) {
    event.respondWith(
      fetch(request).catch(() => caches.match(request))
    );
    return;
  }

  // Always network-first without caching rotated data JSON files
  if (url.origin === self.location.origin && url.pathname.includes("/data/")) {
    event.respondWith(
      fetch(request, { cache: "no-store" }).catch(() => caches.match(request))
    );
    return;
  }

  // Same-origin navigation and static files: network first, fallback to cache
  if (url.origin === self.location.origin) {
    event.respondWith(
      fetch(request)
        .then((response) => {
          if (response && response.ok) {
            const copy = response.clone();
            caches.open(CACHE_NAME).then((cache) => cache.put(request, copy)).catch(() => {});
          }
          return response;
        })
        .catch(() => caches.match(request).then((cached) => cached || caches.match("./index.html")))
    );
  }
});

self.addEventListener("push", (event) => {
  let payload = {
    title: "⚽ LIVE SCOREBOX • DTP GLOBAL",
    body: "PREMIER LEAGUE • LIVE\nHome: 0\nAway: 0",
    url: "./?install=1&source=push",
    scoresUrl: "./scores.html?install=1&source=push",
    tag: "dtp-live-scorebox"
  };

  if (event.data) {
    try {
      payload = { ...payload, ...event.data.json() };
    } catch {
      payload.body = event.data.text();
    }
  }

  const options = {
    body: payload.body,
    icon: "./logo.jpg",
    badge: "./logo.jpg",
    tag: payload.tag || "dtp-live-scorebox",
    renotify: true,
    vibrate: [120, 60, 120],
    data: {
      url: payload.url || "./?install=1",
      scoresUrl: payload.scoresUrl || payload.url || "./scores.html?install=1"
    },
    actions: [
      { action: "open_scores", title: "⚽ Live Scoreboard" },
      { action: "open_jobs", title: "💼 Jobs & Market" }
    ]
  };

  event.waitUntil(
    self.registration.showNotification(payload.title, options)
  );
});

self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  const data = event.notification.data || {};
  let targetUrl = data.url || "./index.html?install=1";

  if (event.action === "open_scores") {
    targetUrl = data.scoresUrl || "./scores.html?install=1";
  } else if (event.action === "open_jobs") {
    targetUrl = "./jobs.html?install=1";
  }

  event.waitUntil(
    self.clients.matchAll({ type: "window", includeUncontrolled: true }).then((clientList) => {
      for (const client of clientList) {
        if ("focus" in client) {
          client.navigate(targetUrl).catch(() => {});
          return client.focus();
        }
      }
      if (self.clients.openWindow) {
        return self.clients.openWindow(targetUrl);
      }
    })
  );
});

self.addEventListener("periodicsync", (event) => {
  if (event.tag === "dtp-live-scores-sync") {
    event.waitUntil(
      fetch("https://site.api.espn.com/apis/site/v2/sports/soccer/eng.1/scoreboard").catch(() => {})
    );
  }
});
