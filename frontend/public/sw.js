// Libosa dasturining fon ishchisi (src/brend.js → ishchiniUla). Ataylab hech narsani keshlamaydi: sahifa va kod har doim
// serverdan olinadi — yangi versiya chiqqanda eski sahifa qolib ketmaydi. Faqat internet yo'q paytda ochilgan sahifa
// o'rniga oddiy «oflayn» xabari ko'rsatiladi. Ilova ichidagi oflayn rejim (ochiq ilovada ma'lumot keshi) bunga bog'liq emas.
const OFLAYN = `<!doctype html><html lang="uz"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Internet yo'q</title><style>html,body{height:100%;margin:0}body{display:grid;place-items:center;background:#100c05;color:#e4c196;
font-family:system-ui,sans-serif;text-align:center;padding:24px;box-sizing:border-box}button{margin-top:20px;padding:12px 28px;border-radius:999px;
border:1px solid #e4c196;background:none;color:#e4c196;font-size:16px}</style></head><body><div><p style="font-size:20px">Internet aloqasi yo'q</p>
<p style="opacity:.8">Ulanishni tekshirib, qayta urinib ko'ring.<br>Нет подключения к интернету.</p>
<button onclick="location.reload()">Qayta urinish</button></div></body></html>`

self.addEventListener('install', () => self.skipWaiting())
self.addEventListener('activate', (e) => e.waitUntil(self.clients.claim()))
self.addEventListener('fetch', (e) => {
  if (e.request.mode !== 'navigate') return
  e.respondWith(fetch(e.request).catch(() => new Response(OFLAYN, { headers: { 'Content-Type': 'text/html; charset=utf-8' } })))
})
