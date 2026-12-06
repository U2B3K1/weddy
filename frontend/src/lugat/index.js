// Ilova tili (docs/TIL_TZ.md). Kalit — o'zbekcha iboraning o'zi: t("Kim *kirmoqda?*") ruscha lug'atda shu iboraga mos
// tarjimani qaytaradi, topilmasa o'zbekchasi qoladi (o'zbekcha — asosiy til va zaxira, ilova hech qachon bo'sh joy
// ko'rsatmaydi). Butun ibora tarjima qilinadi: ajratilgan bo'lak «*…*» bilan ibora ichida turadi (belgili() ga qarang).
//
// Til ilova yuklanishidan OLDIN aniqlanadi (tilniYukla) — ba'zi yozuvlar (nomlar.js) fayl yuklanayotganda yasaladi.
// Ruscha lug'at alohida bo'lak: o'zbekcha foydalanuvchi uni yuklamaydi. Tilni almashtirish — sahifani qayta yuklash
// (kirgan holat sessionStorage da saqlanadi).

import { createElement } from 'react'

export const TILLAR = { uz: "O'zbekcha", ru: 'Русский' }
const QURILMA_TILI = 'weddy.til'          // kirishdan oldingi tanlov (bosh sahifa yoki kirish ekranidagi tanlagich)
const XODIM = 'weddy.xodim'               // api/index.js dagi kalit bilan bir xil — kirgan xodimning nusxasi

let LUGAT = null
export let TIL = 'uz'

const toza = (til) => (til in TILLAR ? til : '')

export function qurilmaTili() {
  try { return toza(localStorage.getItem(QURILMA_TILI)) } catch { return '' }
}
export function qurilmaTiliniSaqla(til) {
  try { localStorage.setItem(QURILMA_TILI, toza(til) || 'uz') } catch { /* saqlanmasa ham ishlaydi */ }
}

// Kirgan xodimning o'z tili ustun; u tanlamagan bo'lsa (bo'sh) — qurilma tanlovi; bo'lmasa o'zbekcha
export function ilovaTili() {
  let xodimTili = ''
  try { xodimTili = toza(JSON.parse(sessionStorage.getItem(XODIM))?.til) } catch { /* — */ }
  return xodimTili || qurilmaTili() || 'uz'
}

export async function tilniYukla(til = ilovaTili()) {
  TIL = toza(til) || 'uz'
  LUGAT = TIL === 'ru' ? (await import('./ru.js')).default : null
  document.documentElement.lang = TIL
  return TIL
}

const qoy = (s, p) => (p ? s.replace(/\{(\w+)\}/g, (m, k) => (p[k] ?? m)) : s)

// Tarjima: t("Salon logini"), t("{n} ta libos", { n: 3 })
export function t(uz, p) {
  return qoy((LUGAT && LUGAT[uz]) || uz, p)
}

// Ko'plik: o'zbekchada bitta shakl; ruscha lug'atda — uch shakl [1, 2–4, 5+]: tn(3, "{n} ta libos")
export function tn(n, uz, p) {
  const r = LUGAT && LUGAT[uz]
  let s = uz
  if (Array.isArray(r)) {
    const m10 = Math.abs(n) % 10, m100 = Math.abs(n) % 100
    s = m10 === 1 && m100 !== 11 ? r[0] : m10 >= 2 && m10 <= 4 && (m100 < 12 || m100 > 14) ? r[1] : r[2]
  } else if (r) s = r
  return qoy(s, { n, ...p })
}

// «Kim *kirmoqda?*» → ['Kim ', <b>kirmoqda?</b>] — ajratilgan bo'lak o'z tegida (rang, kursiv); bo'lak tarjimada ham bor
export function belgili(matn, Teg = 'span', props) {
  return matn.split(/\*([^*]+)\*/).map((b, i) => (i % 2 ? createElement(Teg, { key: i, ...props }, b) : b))
}

// Kirish ekranidagi tanlagich: qurilma tanlovi (kirishdan oldingi til va o'z tilini tanlamagan xodimlar uchun), sahifa qayta yuklanadi
export function qurilmaTiliniAlmashtir(til) {
  qurilmaTiliniSaqla(til)
  window.location.reload()
}

// Xodim menyusidagi tanlov: faqat o'sha xodimning tili (serverga saqlangandan keyin chaqiriladi). Qurilma tanloviga tegmaydi —
// salondagi umumiy planshetda bir xodimning tanlovi kirish ekrani va boshqa xodimlar tilini o'zgartirmasin (har kim o'zi)
export function xodimTiliniAlmashtir(til) {
  try {
    const x = JSON.parse(sessionStorage.getItem(XODIM))
    if (x) sessionStorage.setItem(XODIM, JSON.stringify({ ...x, til }))
  } catch { /* — */ }
  window.location.reload()
}
