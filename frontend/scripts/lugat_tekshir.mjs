// Lug'at nazorati (docs/TIL_TZ.md): src/ dagi t("…") va tn(n, "…") kalitlari ruscha lug'at (src/lugat/ru.js) bilan solishtiriladi.
//   node scripts/lugat_tekshir.mjs            — lug'atda yo'q kalitlar va hech qayerda ishlatilmagan tarjimalar
//   node scripts/lugat_tekshir.mjs --kalitlar — hamma kalitlar ro'yxati (yangi tarjima yozishda qulay)
//   node scripts/lugat_tekshir.mjs --ochiq src/pages/Kirish.jsx … — o'girilgan faylda t() ga o'ralmay qolgan matn
//     (JSX matni va aria-label/placeholder/title/alt qiymatlari; taxminiy — izohlar va kod nomlari hisobga olinmaydi)
// Topilmagan kalit bo'lsa chiqish kodi 1 — ruscha ekranda o'sha joy o'zbekcha qolgan bo'ladi.
import { readdirSync, readFileSync, statSync } from 'node:fs'
import { join, relative } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'

const ILDIZ = fileURLToPath(new URL('../src/', import.meta.url))
const fayllar = (papka) => readdirSync(papka).flatMap((n) => {
  const p = join(papka, n)
  return statSync(p).isDirectory() ? fayllar(p) : /\.(jsx?|mjs)$/.test(n) ? [p] : []
})

// t('…') / t("…") / tn(son, '…') — birinchi satr argumenti (qo'shtirnoq ichidagi \' va \" hisobga olinadi)
const SATR = String.raw`(['"])((?:\\.|(?!\1)[^\\])*)\1`
const T = new RegExp(String.raw`(?<![\w.$])t\(\s*` + SATR, 'g')
const TN = new RegExp(String.raw`(?<![\w.$])tn\(\s*[^,()]+(?:\([^()]*\))?[^,()]*,\s*` + SATR, 'g')
const ochir = (s) => s.replace(/\\(['"\\])/g, '$1')

// t(o'zgaruvchi) — skript kalitni ko'rmaydi: bunday chaqiruv faqat «lugat: dinamik» izohi bilan (kalitlari ru.js DINAMIK da)
const DINAMIK_T = /(?<![\w.$])t\(\s*(?![\s'"])/   // tn(n, …) ning birinchi argumenti son — u tekshirilmaydi
// lugat'ni import qilgan faylda `t` nomli lokal o'zgaruvchi (`const t = setInterval(…)`) tarjima funksiyasini yopib qo'yadi —
// o'sha joyda t("…") taymer raqamini chaqiradi va yiqiladi (lint buni ko'rmaydi)
const SOYA = /\b(?:const|let|var)\s+t\b|\(\s*t\s*\)\s*=>|(?<![\w.$])t\s*=>|\(\s*t\s*,|,\s*t\s*\)\s*=>/

const kalitlar = new Map()   // kalit → [fayl, …]
const dinamik = [], soya = []
for (const f of fayllar(ILDIZ)) {
  if (f.includes(join('lugat', 'ru.js')) || f.includes(join('lugat', 'index.js'))) continue  // lug'at va izohdagi misollar
  const matn = readFileSync(f, 'utf8')
  const nom = relative(ILDIZ, f).replaceAll('\\', '/')
  for (const re of [T, TN]) {
    for (const m of matn.matchAll(re)) {
      const k = ochir(m[2])
      if (!kalitlar.has(k)) kalitlar.set(k, new Set())
      kalitlar.get(k).add(nom)
    }
  }
  if (!/from '\.{1,2}(?:\/\.\.)*\/lugat'/.test(matn)) continue
  matn.split(/\r?\n/).forEach((q, i) => {
    const kod = q.replace(/\/\/.*$/, '')
    if (DINAMIK_T.test(kod) && !q.includes('lugat: dinamik')) dinamik.push(`${nom}:${i + 1}  ${q.trim()}`)
    if (SOYA.test(kod)) soya.push(`${nom}:${i + 1}  ${q.trim()}`)
  })
}

const ochiqI = process.argv.indexOf('--ochiq')
if (ochiqI > 0) {
  let jami = 0
  for (const f of process.argv.slice(ochiqI + 1)) {
    readFileSync(f, 'utf8').split(/\r?\n/).forEach((qator, i) => {
      const toza = qator.replace(/\{\/\*.*?\*\/\}/g, '').replace(/^\s*\/\/.*$/, '').replace(/\s\/\/\s.*$/, '')
      const topildi = [
        ...[...toza.matchAll(/>([^<>{}]*[A-Za-zА-Яа-я]{2,}[^<>{}]*)</g)].map((m) => m[1].trim()),
        ...[...toza.matchAll(/(?:aria-label|placeholder|title|alt)="([^"]*[A-Za-z]{2,}[^"]*)"/g)].map((m) => m[1]),
      ].filter((m) => m && !/^[\s\p{P}\p{S}\d]*$/u.test(m) && !/^libosa$/i.test(m))  // brend nomi o'girilmaydi
      for (const m of topildi) { jami++; console.log(`${f}:${i + 1}  ${m}`) }
    })
  }
  console.log(jami ? `\n${jami} ta o'ralmagan matn (taxminiy)` : "O'ralmagan matn topilmadi")
  process.exit(jami ? 1 : 0)
}

if (process.argv.includes('--kalitlar')) {
  for (const [k, f] of kalitlar) console.log(JSON.stringify(k), '//', [...f].join(', '))
  process.exit(0)
}

const { default: ru, DINAMIK = [] } = await import(pathToFileURL(join(ILDIZ, 'lugat', 'ru.js')).href)
const yoq = [...kalitlar.keys()].filter((k) => !(k in ru))
const ortiqcha = Object.keys(ru).filter((k) => !kalitlar.has(k) && !DINAMIK.includes(k))
// parametr nomlari ({n}, {ism}) tarjimada ham bo'lishi shart
const parametr = (s) => [...String(s).matchAll(/\{(\w+)\}/g)].map((m) => m[1]).sort().join(',')
const parametrXato = Object.entries(ru).filter(([k, v]) => kalitlar.has(k)
  && [v].flat().some((s) => parametr(s) !== parametr(k)))
// ajratilgan bo'lak «*…*» tarjimada ham bo'lsin (belgili())
const yulduzXato = Object.entries(ru).filter(([k, v]) => /\*[^*]+\*/.test(k) && [v].flat().some((s) => !/\*[^*]+\*/.test(s)))

console.log(`Kalitlar: ${kalitlar.size}, ruscha tarjimalar: ${Object.keys(ru).length}`)
if (yoq.length) {
  console.log(`\nRuscha lug'atda yo'q (${yoq.length}):`)
  for (const k of yoq) console.log(' ', JSON.stringify(k), '—', [...kalitlar.get(k)].join(', '))
}
if (parametrXato.length) {
  console.log(`\nParametrlari mos emas (${parametrXato.length}):`)
  for (const [k] of parametrXato) console.log(' ', JSON.stringify(k))
}
if (yulduzXato.length) {
  console.log(`\nAjratilgan bo'lak («*…*») tarjimada yo'q (${yulduzXato.length}):`)
  for (const [k] of yulduzXato) console.log(' ', JSON.stringify(k))
}
if (dinamik.length) {
  console.log(`\nt() ga o'zgaruvchi berilgan — kalit tekshirilmaydi (iborani t("…") ga o'rang yoki «lugat: dinamik» deb belgilang) (${dinamik.length}):`)
  for (const q of dinamik) console.log(' ', q)
}
if (soya.length) {
  console.log(`\n\`t\` nomli lokal o'zgaruvchi — tarjima funksiyasini yopadi, boshqa nom bering (${soya.length}):`)
  for (const q of soya) console.log(' ', q)
}
if (ortiqcha.length) {
  console.log(`\nIshlatilmayotgan tarjimalar (${ortiqcha.length}):`)
  for (const k of ortiqcha) console.log(' ', JSON.stringify(k))
}
process.exit(yoq.length || parametrXato.length || yulduzXato.length || dinamik.length || soya.length ? 1 : 0)
