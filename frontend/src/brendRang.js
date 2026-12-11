// Brend rangi va sarlavha shrifti (premium, egasi 2026-12-11: «1a 2a 3a 4a») — backend: apps/tenants/brend.py.
//
// Rang: salon bitta asosiy rang tanlaydi (tilla o'rniga). Ilovadagi har bir tilla tusi (CSS'da `--z-<hex>` o'zgaruvchisi,
// ro'yxati — brendTuslar.js, scripts/brend_rang.mjs yasaydi) OKLCH fazosida shu rangga «buriladi»: tilla bilan asosiy
// rang orasidagi farq (yorug'lik, to'yinganlik nisbati, tus burchagi) har bir tusga qo'shiladi — tuslar orasidagi
// munosabat (och chet, to'q tugma soyasi…) saqlanadi. Qorong'i fon, qizil (qarz, xato), yashil (to'landi) va
// ogohlantirish sariq rangi o'zgarmaydi — ular ma'no bildiradi.
// O'qilishi uchun asosiy rangning yorug'ligi tilla oralig'ida ushlanadi (to'q fonda yozuv, tugmada to'q yozuv — ikkalasi
// ham ≥ 4.5:1), qizil va yashilga juda yaqin tus biroz suriladi (qarz yoki to'lov bilan adashmasin).

export const TILLA = '#F3BF70'

// Sarlavha shriftlari: kalit → Google Fonts oilasi (backend brend.SHRIFTLAR bilan bir xil). Hammasida kirill va 600–700 vazn
export const SHRIFTLAR = [
  ['playfair', 'Playfair Display'], ['cormorant', 'Cormorant Garamond'], ['lora', 'Lora'], ['alegreya', 'Alegreya'],
  ['montserrat', 'Montserrat'], ['raleway', 'Raleway'], ['comfortaa', 'Comfortaa'], ['el-messiri', 'El Messiri'], ['caveat', 'Caveat'],
]
export const shriftOilasi = (k) => SHRIFTLAR.find(([x]) => x === k)?.[1] || null
export const shriftManzili = (oila) => `https://fonts.googleapis.com/css2?family=${oila.replace(/ /g, '+')}:wght@600;700&display=swap`

// Tayyor ranglar (bosib tanlash) — har biri tekshirilgan: qizil/yashil bilan adashmaydi, to'q fonda o'qiladi
export const TAYYOR_RANGLAR = [
  [TILLA, 'Tilla'], ['#E6A6C6', 'Pushti'], ['#C9A7EB', 'Lavanda'], ['#8EC5E8', 'Osmon'], ['#82CCD6', 'Firuza'],
  ['#E8B796', 'Shaftoli'], ['#D9D2C5', 'Shampan'], ['#C9CDD6', 'Kumush'],
]

// --- sRGB ↔ OKLCH ---
const lin = (c) => { c /= 255; return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4 }
const gam = (c) => (c <= 0.0031308 ? 12.92 * c : 1.055 * c ** (1 / 2.4) - 0.055)

export function oklch([r, g, b]) {
  const [R, G, B] = [lin(r), lin(g), lin(b)]
  const l = Math.cbrt(0.4122214708 * R + 0.5363325363 * G + 0.0514459929 * B)
  const m = Math.cbrt(0.2119034982 * R + 0.6806995451 * G + 0.1073969566 * B)
  const s = Math.cbrt(0.0883024619 * R + 0.2817188376 * G + 0.6299787005 * B)
  const L = 0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s
  const a = 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s
  const bb = 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s
  return [L, Math.hypot(a, bb), ((Math.atan2(bb, a) * 180) / Math.PI + 360) % 360]
}

function xom(L, C, H) {
  const h = (H * Math.PI) / 180
  const a = C * Math.cos(h), b = C * Math.sin(h)
  const l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
  const m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
  const s = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
  return [4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
    -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
    -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s]
}

// OKLCH → sRGB; ekran chegarasidan chiqsa to'yinganlik kamaytiriladi (tus va yorug'lik saqlanadi)
export function rgb(L, C, H) {
  L = Math.min(Math.max(L, 0), 1)
  let c = C, x = xom(L, c, H)
  for (let i = 0; i < 30 && x.some((v) => v < -1e-4 || v > 1 + 1e-4); i++) { c *= 0.92; x = xom(L, c, H) }
  return x.map((v) => Math.round(Math.min(Math.max(gam(Math.min(Math.max(v, 0), 1)), 0), 1) * 255))
}

export const hexRgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16))
export const rgbHex = (x) => '#' + x.map((v) => v.toString(16).padStart(2, '0')).join('').toUpperCase()
export const togriRang = (h) => typeof h === 'string' && /^#[0-9a-fA-F]{6}$/.test(h)

const T0 = oklch(hexRgb(TILLA))                      // [0.84, 0.114, 77]
const QIZIL = oklch(hexRgb('#F08089'))[2]            // --xavf, --h-qarz
const YASHIL = oklch(hexRgb('#62D4A3'))[2]           // --yaxshi, --h-bron
const ORA = 28                                       // qizil/yashil tusidan kamida shuncha gradus uzoq
const farq = (a, b) => ((a - b + 540) % 360) - 180

// Tanlangan rangdan ishlatiladigan asosiy rang: yorug'lik tilla oralig'ida, to'yinganlik chegarada, tus qizil/yashildan uzoq.
// Natija: { hex, ochartirildi, surildi } — sozlamada egasiga «biroz o'zgartirildi» deb ko'rsatiladi
export function brendAsosi(hex) {
  let [L, C, H] = oklch(hexRgb(hex))
  const L2 = Math.min(Math.max(L, 0.74), 0.9)
  const C2 = Math.min(C, 0.16)
  let surildi = false
  if (C2 >= 0.04) {
    for (const q of [QIZIL, YASHIL]) {
      const f = farq(H, q)
      if (Math.abs(f) < ORA) { H = (q + (f < 0 ? -ORA : ORA) + 360) % 360; surildi = true }
    }
  }
  const x = rgb(L2, C2, H)
  return { hex: rgbHex(x), L: L2, C: C2, H, ochartirildi: Math.abs(L2 - L) > 0.02, surildi }
}

// Tilla tusini brend rangiga burish: tilla → asosiy rang farqini shu tusga qo'llash
export function tusniBur(asos, [r, g, b]) {
  const [L, C, H] = oklch([r, g, b])
  const k = asos.C / T0[1]
  return rgb(L + (asos.L - T0[0]), C * k, H + (asos.H - T0[2]))
}

// Oq qog'ozda (chop hujjatlari) o'qiladigan to'q varianti — sarlavha va chiziq uchun
export function qogozRangi(hex) {
  const a = brendAsosi(hex)
  return rgbHex(rgb(0.42, Math.min(a.C, 0.12), a.H))
}
