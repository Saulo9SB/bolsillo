/* Service worker de Bolsillo: funciona sin internet y revisa pendientes en segundo plano. */
const VER = 'bolsillo-f4eae47d';
const SHELL = ['./', './index.html', './manifest.webmanifest', './icon-192.png', './icon-512.png', './icon-maskable-512.png', './apple-touch-icon.png'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(VER).then(c => c.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', e => {
  e.waitUntil(caches.keys()
    .then(ks => Promise.all(ks.filter(k => k.startsWith('bolsillo-') && k !== VER).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  // La app: primero la red (para recibir actualizaciones), y si no hay internet, la copia guardada.
  if (req.mode === 'navigate') {
    e.respondWith(fetch(req).then(r => {
      const copy = r.clone(); caches.open(VER).then(c => c.put('./index.html', copy)); return r;
    }).catch(() => caches.match('./index.html')));
    return;
  }
  // Íconos, manifiesto y tipografías: primero la copia guardada.
  // De los otros sitios del mismo dominio solo se guardan sus íconos.
  const propio = url.href.startsWith(self.registration.scope) || (url.origin === location.origin && req.destination === 'image');
  if (propio || /fonts\.(googleapis|gstatic)\.com$/.test(url.hostname)) {
    e.respondWith(caches.match(req).then(hit => hit || fetch(req).then(r => {
      if (r.ok || r.type === 'opaque') { const copy = r.clone(); caches.open(VER).then(c => c.put(req, copy)); }
      return r;
    })));
  }
});

// ---- Avisos en segundo plano (Chrome con la app instalada) ----
const pad = n => String(n).padStart(2, '0');
const hoy = () => { const d = new Date(); return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`; };
function leer(store) {
  return new Promise(res => {
    const r = indexedDB.open('bolsillo');
    r.onerror = () => res([]);
    r.onupgradeneeded = () => { r.transaction.abort(); res([]); };
    r.onsuccess = () => {
      const db = r.result;
      if (!db.objectStoreNames.contains(store)) { db.close(); return res([]); }
      const q = db.transaction(store).objectStore(store).getAll();
      q.onsuccess = () => { db.close(); res(q.result || []); };
      q.onerror = () => { db.close(); res([]); };
    };
  });
}
async function revisar() {
  const h = hoy();
  const [prog, prest, tareas, procs] = await Promise.all([leer('programados'), leer('prestamos'), leer('tareas'), leer('procesos')]);
  const terminados = new Set(procs.filter(p => p.estado === 'terminado').map(p => p.id));
  const pagos = [
    ...prog.filter(p => p.activo !== false && p.tipo !== 'entrada' && p.proximaFecha && p.proximaFecha <= h).map(p => p.nombre),
    ...prest.filter(p => p.estado !== 'liquidado' && p.proximaFecha && p.proximaFecha <= h).map(p => p.nombre)
  ];
  const tts = tareas.filter(t => t.estado !== 'hecha' && t.fechaLimite && t.fechaLimite <= h && !terminados.has(t.procesoId)).map(t => t.titulo);
  const n = pagos.length + tts.length;
  if (self.navigator.setAppBadge) { n ? self.navigator.setAppBadge(n) : self.navigator.clearAppBadge(); }
  if (!n) return;
  const body = [pagos.length ? `${pagos.length} pago(s): ${pagos.slice(0, 3).join(', ')}` : '', tts.length ? `${tts.length} tarea(s): ${tts.slice(0, 3).join(', ')}` : ''].filter(Boolean).join('\n');
  await self.registration.showNotification('Bolsillo: pendientes de hoy', { body, icon: 'icon-192.png', badge: 'icon-192.png', tag: 'bolsillo-hoy' });
}
self.addEventListener('periodicsync', e => { if (e.tag === 'bolsillo-avisos') e.waitUntil(revisar()); });

self.addEventListener('notificationclick', e => {
  e.notification.close();
  e.waitUntil(self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then(cs => {
    const c = cs.find(x => 'focus' in x);
    return c ? c.focus() : self.clients.openWindow('./');
  }));
});
