// O'rnatiladigan dastur (PWA) uchun Libosa standart ikonkalari → public/ikonka/ (brend.js, apps/tenants/brend.py STANDART).
// Malika belgisi (src/pages/ezazBelgi.js) to'q fonda tilla rangda; Playwright Chromium bilan PNG ga chiziladi.
// Ishga tushirish (frontend/ ichidan): node scripts/ikonka_yasa.mjs — belgi yoki ranglar o'zgarganda bir marta.
import { mkdirSync, readFileSync } from 'fs'
import { chromium } from 'playwright'

const D = readFileSync('src/pages/ezazBelgi.js', 'utf8').match(/BELGI_D = '([^']+)'/)[1]
const CHIQISH = 'public/ikonka'
// [fayl nomi, o'lcham, belgi egallaydigan ulush]; maskable — Android doira bilan qirqadi (xavfsiz zona 80%), belgi kichikroq
const TURLAR = [['libosa-192', 192, 0.78], ['libosa-512', 512, 0.78], ['libosa-maskable', 512, 0.62], ['libosa-180', 180, 0.76]]

const svg = (olcham, ulush) => `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 640" width="${olcham}" height="${olcham}">
<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2a2018"/><stop offset="1" stop-color="#100c09"/></linearGradient>
<linearGradient id="t" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#f3d9ae"/><stop offset="1" stop-color="#cc9866"/></linearGradient></defs>
<rect width="640" height="640" fill="url(#g)"/>
<g transform="translate(320 320) scale(${ulush}) translate(-260 -280)">
<circle cx="260" cy="280" r="300" fill="none" stroke="url(#t)" stroke-width="10" stroke-dasharray="20 52"/>
<path d="${D}" fill="url(#t)"/></g></svg>`

mkdirSync(CHIQISH, { recursive: true })
const brauzer = await chromium.launch()
const sahifa = await brauzer.newPage()
for (const [nom, olcham, ulush] of TURLAR) {
  await sahifa.setViewportSize({ width: olcham, height: olcham })
  await sahifa.setContent(`<html><body style="margin:0">${svg(olcham, ulush)}</body></html>`)
  await sahifa.screenshot({ path: `${CHIQISH}/${nom}.png`, clip: { x: 0, y: 0, width: olcham, height: olcham } })
  console.log(`${CHIQISH}/${nom}.png`)
}
await brauzer.close()
