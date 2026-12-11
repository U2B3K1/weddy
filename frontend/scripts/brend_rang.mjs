// Brend rangi uchun CSS tayyorlash (premium, src/brendRang.js): ilova uslublaridagi har bir tilla tusini `--z-<hex>`
// o'zgaruvchisiga aylantiradi. Standart qiymat — o'sha tusning o'zi (src/brend-rang.css, :root), shuning uchun brend
// rangi tanlanmagan salonda ko'rinish o'zgarmaydi; tanlanganda brend.js shu o'zgaruvchilarni qayta hisoblaydi.
//   node scripts/brend_rang.mjs           — CSS'dagi yangi tilla tuslarini o'zgaruvchiga aylantiradi, ro'yxatni yangilaydi
//   node scripts/brend_rang.mjs --tekshir — faqat tekshiradi: aylantirilmagan tilla tusi bo'lsa chiqish kodi 1
// Tilla tusi: OKLCH tusi 60–100°, to'yinganligi ≥ 0.035, yorug'ligi ≥ 0.45. Ogohlantirish sarig'i (--ogoh, #F2C46D)
// ma'no bildiradi — o'zgarmaydi. Bosh sahifa (reklama), Academy va Telegram uslublari tegilmaydi.
import { readFileSync, writeFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { oklch } from '../src/brendRang.js'

const SRC = fileURLToPath(new URL('../src/', import.meta.url))
const FAYLLAR = ['index.css', 'ichki.css', 'yangi-dizayn.css', 'brend.css', 'components/kalendar/kalendar.css']
const QOLADI = new Set(['f2c46d'])
const tekshir = process.argv.includes('--tekshir')

const RX = /rgba?\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})\s*(,\s*[\d.]+\s*)?\)|#([0-9a-fA-F]{6})\b/g
const hex = (r, g, b) => [r, g, b].map((v) => Number(v).toString(16).padStart(2, '0')).join('')
const tillami = (r, g, b) => {
  const [L, C, H] = oklch([+r, +g, +b])
  return H >= 60 && H <= 100 && C >= 0.035 && L >= 0.45 && !QOLADI.has(hex(r, g, b))
}

const ROYXAT_JS = SRC + 'brendTuslar.js'
const tuslar = new Map(Object.entries(JSON.parse(readFileSync(ROYXAT_JS, 'utf8').match(/\{[\s\S]*\}/)[0])))
let topildi = 0
for (const f of FAYLLAR) {
  const yol = SRC + f
  const eski = readFileSync(yol, 'utf8')
  const yangi = eski.replace(RX, (m, r, g, b, alfa, h) => {
    if (h) [r, g, b] = [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16))
    if (!tillami(r, g, b)) return m
    topildi++
    const k = hex(r, g, b)
    tuslar.set(k, [+r, +g, +b])
    return alfa ? `rgba(var(--z-${k})${alfa.replace(/\s+$/, '')})` : `rgb(var(--z-${k}))`
  })
  if (tekshir && yangi !== eski) console.log(`${f}: aylantirilmagan tilla tusi bor`)
  if (!tekshir && yangi !== eski) writeFileSync(yol, yangi)
}
if (tekshir) {
  if (topildi) { console.log(`${topildi} ta tilla tusi o'zgaruvchisiz — «node scripts/brend_rang.mjs» ni ishga tushiring`); process.exit(1) }
  console.log('Hammasi o\'zgaruvchida.')
  process.exit(0)
}
const tartib = [...tuslar.entries()].sort(([a], [b]) => a.localeCompare(b))
writeFileSync(ROYXAT_JS, `// AVTOMATIK — scripts/brend_rang.mjs yasaydi. Ilova uslublaridagi tilla tuslari: «hex» → [r, g, b] (standart qiymat).\n`
  + `export default ${JSON.stringify(Object.fromEntries(tartib), null, 0).replace(/\],/g, '],\n  ').replace('{', '{\n  ').replace(/\]\}$/, ']\n}')}\n`)
writeFileSync(SRC + 'brend-rang.css', `/* AVTOMATIK — scripts/brend_rang.mjs yasaydi. Tilla tuslarining standart qiymati; brend rangi tanlangan salonda\n`
  + `   brend.js ularni body.brend-faol da qayta yozadi (brendRang.js). */\n:root {\n`
  + tartib.map(([k, v]) => `  --z-${k}: ${v.join(', ')};`).join('\n') + '\n}\n')
console.log(`${topildi} joy aylantirildi, ${tartib.length} xil tus.`)
