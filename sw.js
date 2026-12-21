/* Saturn service worker (r713): shows push notifications sent from the Saturn admin. No caching: the app always loads fresh. */
self.addEventListener('install', e => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
self.addEventListener('push', e => {
  let d = {}; try { d = e.data ? e.data.json() : {}; } catch (x) { d = { body: e.data ? e.data.text() : '' }; }
  const title = String(d.title || 'Saturn').slice(0, 60);
  e.waitUntil(self.registration.showNotification(title, { body: String(d.body || '').slice(0, 300), icon: 'saturn-icon-180.png', badge: 'saturn-favicon-64.png', tag: d.tag || undefined, data: { url: d.url || null } }));
});
self.addEventListener('notificationclick', e => {
  e.notification.close();
  const url = (e.notification.data && e.notification.data.url) || self.registration.scope;
  e.waitUntil(self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then(list => {
    for (const c of list) if (c.url.startsWith(self.registration.scope) && 'focus' in c) { if (url !== self.registration.scope && 'navigate' in c) c.navigate(url); return c.focus(); }
    return self.clients.openWindow(url);
  }));
});
