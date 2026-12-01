/* Service worker Nusa Wallet (PWA)
 * - Cangkang aplikasi + fitur + wallet di-cache saat pemasangan -> bisa dibuka offline
 * - File milik sendiri: stale-while-revalidate (cepat, lalu diperbarui di latar belakang)
 * - Pustaka CDN (Tailwind, Font Awesome, CryptoJS, dll): di-cache
 * - API blockchain, Blogger, Google Sheets, gambar luar: TIDAK di-cache (selalu online)
 * VERSION diisi otomatis oleh tools/build.py (hash isi file) agar pembaruan terdeteksi. */
const VERSION = '8b40b45e05';
const CACHE = 'nusawallet-' + VERSION;

const CORE = [
  './', 'index.html', 'manifest.webmanifest', 'logo.png', 'features-index.json',
  'icons/icon-192.png', 'icons/icon-512.png', 'icons/icon-maskable-512.png', 'icons/apple-touch-icon.png', 'icons/favicon-32.png',
  // Nusa Wallet (tab Dompet) + jembatan DApp
  'wallet/index.html', 'wallet/app.js', 'wallet/app.css', 'wallet/nux-bridge.js',
  'wallet/lib/nusa-core.js', 'wallet/lib/nusa-seed.js', 'wallet/lib/qrcode.js',
  'wallet/icons/logo.png', 'wallet/icons/icon-192.png'
];
// @generated:cdn (diisi tools/build.py dari tag <script>/<link> di HTML)
const CDN_ASSETS = [
  "https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=Titillium+Web:wght@400;600;700&display=swap",
  "https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css",
  "https://cdn.tailwindcss.com",
  "https://cdnjs.cloudflare.com/ajax/libs/crypto-js/4.1.1/crypto-js.min.js",
  "https://cdnjs.cloudflare.com/ajax/libs/elliptic/6.5.4/elliptic.min.js",
  "https://cdnjs.cloudflare.com/ajax/libs/qrcodejs/1.0.0/qrcode.min.js",
  "https://cdn.jsdelivr.net/npm/jsqr@1.4.0/dist/jsQR.js",
  "https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.min.js",
  "https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js",
  "https://fonts.googleapis.com",
  "https://fonts.googleapis.com/css2?family=Sora:wght@500;600;700;800&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;700&display=swap",
  "https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.1/css/all.min.css",
  "https://cdnjs.cloudflare.com/ajax/libs/html2canvas/1.4.1/html2canvas.min.js",
  "https://cdnjs.cloudflare.com/ajax/libs/html5-qrcode/2.3.8/html5-qrcode.min.js",
  "https://cdnjs.cloudflare.com/ajax/libs/jsQR/1.4.0/jsQR.min.js",
  "https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap"
];
// @end
const CDN_HOSTS = ['cdn.tailwindcss.com', 'cdnjs.cloudflare.com', 'cdn.jsdelivr.net', 'code.jquery.com', 'fonts.googleapis.com', 'fonts.gstatic.com'];

self.addEventListener('install', event => {
  event.waitUntil((async () => {
    const cache = await caches.open(CACHE);
    await cache.addAll(CORE);                                   // wajib berhasil
    // Fitur (halaman di folder features/) sesuai daftar terbaru
    let files = ['features/Nusa-Card.html', 'features/shop.html', 'features/login.html'];
    try {
      const list = await (await fetch('features-index.json', { cache: 'no-cache' })).json();
      files = files.concat(list.map(f => 'features/' + encodeURIComponent(f.file)));
    } catch (_) {}
    await Promise.allSettled(files.map(u => cache.add(u)));
    // Pustaka CDN (tanpa CORS -> respons opaque, cukup untuk <script>/<link>)
    await Promise.allSettled(CDN_ASSETS.map(u => cache.add(new Request(u, { mode: 'no-cors' }))));
  })());
});

self.addEventListener('activate', event => {
  event.waitUntil((async () => {
    const names = await caches.keys();
    await Promise.all(names.filter(n => n.startsWith('nusawallet-') && n !== CACHE).map(n => caches.delete(n)));
    await self.clients.claim();
  })());
});

self.addEventListener('message', event => { if (event.data === 'SKIP_WAITING') self.skipWaiting(); });

const storable = res => res && (res.status === 200 || res.type === 'opaque');

async function staleWhileRevalidate(event, sameOrigin) {
  const req = event.request;
  const cache = await caches.open(CACHE);
  const cached = await cache.match(req, { ignoreSearch: sameOrigin });
  const fresh = fetch(sameOrigin ? new Request(req, { cache: 'no-cache' }) : req)
    .then(res => { if (storable(res)) cache.put(req, res.clone()); return res; })
    .catch(() => null);
  if (cached) { event.waitUntil(fresh); return cached; }
  const res = await fresh;
  if (res) return res;
  if (req.mode === 'navigate') { const shell = await cache.match('index.html'); if (shell) return shell; }
  return Response.error();
}

async function networkFirst(event) {
  const req = event.request;
  const cache = await caches.open(CACHE);
  try {
    const res = await fetch(new Request(req, { cache: 'no-cache' }));
    if (storable(res)) cache.put(req, res.clone());
    return res;
  } catch (_) {
    const cached = await cache.match(req, { ignoreSearch: true });
    return cached || new Response('[]', { headers: { 'Content-Type': 'application/json' } });
  }
}

self.addEventListener('fetch', event => {
  const req = event.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin === self.location.origin) {
    if (url.pathname.endsWith('/features-index.json')) return event.respondWith(networkFirst(event));
    return event.respondWith(staleWhileRevalidate(event, true));
  }
  if (CDN_HOSTS.includes(url.hostname)) return event.respondWith(staleWhileRevalidate(event, false));
  // selain itu (API, Blogger, Google Sheets, gambar): langsung ke jaringan
});
