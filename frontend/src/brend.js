// O'z brendi (premium tarif) va o'rnatiladigan dastur (PWA) — backend: apps/tenants/brend.py.
//
// Brend ma'lumoti qurilmada saqlanadi: dastur ochilganda (birinchi ekran, kirish oynasi) logo internetni kutmasdan chiqsin.
// Manba: kirish ekrani (`/auth/brend/`, qurilma tokeni bilan) va kirgandan keyin `me().brend`. Qurilma salondan
// chiqarilsa — tozalanadi va hamma joyda yana Libosa logosi.
//
// Manifest havolasi faqat ilova ichida qo'yiladi (bosh sahifa — reklama, uni dastur qilib o'rnatish taklif qilinmaydi).
import { useSyncExternalStore } from 'react'

const KALIT = 'weddy.brend'
const STANDART_MANIFEST = '/api/pwa/manifest/'
const STANDART_APPLE = '/ikonka/libosa-180.png'
const FON = '#100c05'

const oqi = () => {
  try { return JSON.parse(localStorage.getItem(KALIT)) || null } catch { return null }
}
let joriy = oqi()
const tinglovchilar = new Set()

export const brend = () => joriy
// Premium va logo yuklangan — ilova ichidagi logolar salonniki
export const salonLogosi = () => (joriy?.premium && joriy.logo) || null
// Premium: rasmi yo'q libos va aksessuarning standart rasmi va kirish ekrani foni (yuklanmagan bo'lsa — null, Libosa standarti)
export const salonStandartRasmi = () => (joriy?.premium && joriy.standartRasm) || null
export const kirishFoni = () => (joriy?.premium && joriy.fon) || null

export function brendQoy(b) {
  const yangi = b ? { premium: !!b.premium, nomi: b.nomi || 'Libosa', salon: b.salon || '', logo: b.logo || null,
    ikonka: b.ikonka || null, apple: b.apple || null, manifest: b.manifest || STANDART_MANIFEST,
    standartRasm: b.standart_rasm || null, fon: b.fon || null } : null
  if (JSON.stringify(yangi) === JSON.stringify(joriy)) return
  joriy = yangi
  try { if (yangi) localStorage.setItem(KALIT, JSON.stringify(yangi)); else localStorage.removeItem(KALIT) } catch { /* — */ }
  if (manifestQoyilgan) manifestQoy()
  tinglovchilar.forEach((f) => f())
}

const obuna = (f) => { tinglovchilar.add(f); return () => tinglovchilar.delete(f) }
export const useBrend = () => useSyncExternalStore(obuna, brend)

let manifestQoyilgan = false
const teg = (selektor, yarat) => document.head.querySelector(selektor) || document.head.appendChild(yarat())
const link = (rel) => () => Object.assign(document.createElement('link'), { rel })
const meta = (name) => () => Object.assign(document.createElement('meta'), { name })

// Dastur manifesti, iPhone ikonkasi va nomi — brendga mos. Chrome o'rnatish taklifini manifest qo'yilgandan keyin beradi.
export function manifestQoy() {
  manifestQoyilgan = true
  teg('link[rel="manifest"]', link('manifest')).href = joriy?.manifest || STANDART_MANIFEST
  teg('link[rel="apple-touch-icon"]', link('apple-touch-icon')).href = joriy?.apple || STANDART_APPLE
  teg('meta[name="apple-mobile-web-app-title"]', meta('apple-mobile-web-app-title')).content = joriy?.nomi || 'Libosa'
  teg('meta[name="apple-mobile-web-app-capable"]', meta('apple-mobile-web-app-capable')).content = 'yes'
  teg('meta[name="mobile-web-app-capable"]', meta('mobile-web-app-capable')).content = 'yes'
  teg('meta[name="apple-mobile-web-app-status-bar-style"]', meta('apple-mobile-web-app-status-bar-style')).content = 'black-translucent'
  teg('meta[name="theme-color"]', meta('theme-color')).content = FON
}

// --- O'rnatish (PWA) ---
// Dastur o'rnatilgan oynada ochilganmi (brauzer qatorisiz)
// dev'da `?dastur` — o'rnatilgan dastur rejimini ko'rik uchun taqlid qiladi (yig'ilgan versiyada yo'q)
export const dasturdami = () => window.matchMedia?.('(display-mode: standalone)').matches || window.navigator.standalone === true
  || (import.meta.env.DEV && new URLSearchParams(window.location.search).has('dastur'))

const ios = () => /iphone|ipad|ipod/i.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1)
let taklif = null      // Chrome'ning `beforeinstallprompt` hodisasi — tugma bosilganda ko'rsatiladi
let ornatildi = false
const ornatishTinglovchi = new Set()
const ornatishXabar = () => ornatishTinglovchi.forEach((f) => f())
if (typeof window !== 'undefined') {
  window.addEventListener('beforeinstallprompt', (e) => { e.preventDefault(); taklif = e; ornatishXabar() })
  window.addEventListener('appinstalled', () => { taklif = null; ornatildi = true; ornatishXabar() })
}
let holatKesh = null
const ornatishHolati = () => {
  const yangi = dasturdami() || ornatildi ? 'ornatilgan' : taklif ? 'mumkin' : ios() ? 'ios' : 'yoq'
  if (!holatKesh || holatKesh.holat !== yangi) holatKesh = { holat: yangi }
  return holatKesh
}
// holat: 'mumkin' — tugma Chrome oynasini ochadi; 'ios' — Safari'da qo'lda qo'shish ko'rsatmasi;
// 'ornatilgan' — dastur ichidamiz yoki hozirgina o'rnatildi; 'yoq' — brauzer o'rnatishni qo'llamaydi (yoki hali tayyor emas)
export const useOrnatish = () => useSyncExternalStore((f) => { ornatishTinglovchi.add(f); return () => ornatishTinglovchi.delete(f) }, ornatishHolati).holat

export async function ornat() {
  if (!taklif) return false
  const t = taklif
  taklif = null
  t.prompt()
  const { outcome } = await t.userChoice.catch(() => ({ outcome: 'dismissed' }))
  if (outcome === 'accepted') ornatildi = true
  ornatishXabar()
  return outcome === 'accepted'
}

// Fon ishchisi (service worker): faqat jonli build'da va asosiy saytda. U hech narsani keshlamaydi — faqat internet
// yo'qligida «oflayn» sahifasini ko'rsatadi (public/sw.js), shuning uchun yangi versiya chiqqanda eski sahifa qolib ketmaydi.
export function ishchiniUla() {
  if (!import.meta.env.PROD || !('serviceWorker' in navigator)) return
  navigator.serviceWorker.register('/sw.js').catch(() => {})
}
