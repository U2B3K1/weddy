import axios from 'axios'
import { TIL, t } from '../lugat'
import takrorHimoya from './takror'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || `http://${window.location.hostname}:8000/api`,
})
takrorHimoya(api)

const QURILMA = 'weddy.qurilma_token'
const TOKEN = 'weddy.token'
const XODIM = 'weddy.xodim'
const OFLAYN = 'weddy.oflayn'
// Rahbarning yuqori paneldagi filial tanlovi (id yoki 'barcha'): har so'rovda `X-Filial` bilan ketadi. Planshetning o'z
// filiali (Sozlama → Qurilmalar) o'zgarmaydi — rahbar hisobot ko'rib, sotuvchilarni planshetdan chiqarib yubormasin.
const FILIAL_TANLOV = 'weddy.filial_tanlov'

export const saqlangan = {
  qurilma: () => localStorage.getItem(QURILMA),
  token: () => sessionStorage.getItem(TOKEN),
  qurilmaSaqla: (k) => localStorage.setItem(QURILMA, k),
  tokenSaqla: (k) => sessionStorage.setItem(TOKEN, k),
  // oflayn kesh — chiqqan xodimniki (rahbarniki — barcha filiallar): keyingi xodimga qolmasin; u kirishi bilan o'ziniki yuklanadi
  chiqish: () => { sessionStorage.removeItem(TOKEN); sessionStorage.removeItem(XODIM); sessionStorage.removeItem(FILIAL_TANLOV); localStorage.removeItem(OFLAYN) },
  // oflaynda sahifa yangilansa sessiyani tiklash uchun (faqat shu tab ichida)
  xodimSaqla: (x) => sessionStorage.setItem(XODIM, JSON.stringify(x)),
  xodim: () => { try { return JSON.parse(sessionStorage.getItem(XODIM)) } catch { return null } },
  qurilmaOchir: () => {
    localStorage.removeItem(QURILMA)
    localStorage.removeItem(OFLAYN)
    sessionStorage.removeItem(TOKEN)
    sessionStorage.removeItem(XODIM)
  },
}

api.interceptors.request.use((cfg) => {
  const q = saqlangan.qurilma()
  const tok = saqlangan.token()
  if (q) cfg.headers['X-Device-Token'] = q
  const ft = sessionStorage.getItem(FILIAL_TANLOV)
  if (ft && !cfg.headers['X-Filial']) cfg.headers['X-Filial'] = ft  // faqat rahbar uchun hisobga olinadi; so'rov o'zi bersa — o'zinikini
  cfg.headers['X-Til'] = TIL  // server xabarlari va akademiya darslari ilova tilida (profil tili bo'sh bo'lsa) — docs/TIL_TZ.md
  if (tok && !cfg.headers.Authorization) cfg.headers.Authorization = `Bearer ${tok}`  // Telegram ilovasi o'z sarlavhasini beradi
  return cfg
})

// Tarmoq holati: javob kelmasa (server yoki internet yo'q) ilova oflayn rejimga o'tadi (7-bo'lim).
// C-14: bitta uzilish ilovani almashtirmaydi — faqat brauzer «aloqa yo'q» desa yoki ketma-ket 2+ so'rov javobsiz qolsa.
export const tarmoqXatosi = (e) => !e.response
// Server bergan nisbiy media manzili (`/media/...`) — API serveriga nisbatan (lokal ishlashda boshqa port)
export const mediaManzil = (u) => (!u || /^(https?:|data:)/.test(u) ? u : api.defaults.baseURL.replace(/\/api\/?$/, '') + u)
let ketmaKetXato = 0
api.interceptors.response.use(
  (r) => { ketmaKetXato = 0; window.dispatchEvent(new Event('weddy-onlayn')); return r },
  (e) => {
    if (tarmoqXatosi(e)) {
      ketmaKetXato += 1
      if (!navigator.onLine || ketmaKetXato >= 2) window.dispatchEvent(new Event('weddy-oflayn'))
    } else {
      ketmaKetXato = 0  // server javob berdi (4xx/5xx) — aloqa bor
      window.dispatchEvent(new Event('weddy-onlayn'))
    }
    return Promise.reject(e)
  },
)

// Oflayn kesh: bugungi/ertangi bronlar, telefonlar va saqlanayotgan garovlar. Qurilma salondan chiqarilsa o'chadi.
export const oflaynKesh = {
  // Kesh qaysi xodimniki ekani bilan saqlanadi: tab «Chiqish»siz yopilsa kesh qoladi — shu qurilmaga keyin kirgan
  // boshqa filial sotuvchisi oflaynda avvalgi xodimning (rahbarning — barcha filiallar) mijozlarini ko'rmasin
  saqla: (d) => { try { localStorage.setItem(OFLAYN, JSON.stringify({ ...d, egasi: saqlangan.xodim()?.id ?? null })) } catch { /* joy yo'q bo'lsa keshsiz ishlaydi */ } },
  oqi: () => {
    try {
      const d = JSON.parse(localStorage.getItem(OFLAYN))
      return d && d.egasi != null && d.egasi === saqlangan.xodim()?.id ? d : null
    } catch { return null }
  },
}
export const oflaynToplam = () => api.get('/oflayn-toplam/').then((r) => r.data)

// Rahbar qurilmalar ro'yxatida ajrata olishi uchun: «Chrome · Windows · 09.10 12:50» kabi nom (FT-22.2)
const qurilmaNomi = () => {
  const ua = navigator.userAgent
  const brauzer = BRAUZERLAR.find(([re]) => re.test(ua))?.[1] || 'Brauzer'  // model qatoridagi brauzer bilan bir xil
  const tizim = /iPad/.test(ua) ? 'iPad' : /iPhone/.test(ua) ? 'iPhone' : /Android/.test(ua) ? 'Android'
    : /Windows/.test(ua) ? 'Windows' : /Mac/.test(ua) ? 'Mac' : 'qurilma'
  const d = new Date()
  const ikki = (n) => String(n).padStart(2, '0')
  return `${brauzer} · ${tizim} · ${ikki(d.getDate())}.${ikki(d.getMonth() + 1)} ${ikki(d.getHours())}:${ikki(d.getMinutes())}`
}

// Qurilma modeli: «Samsung SM-T505 · Android 13 · Chrome 130». Chromium brauzerlari aniq modelni
// userAgentData orqali beradi (oddiy userAgent da Android modeli endi «K» deb yashiriladi); qolganlari userAgent dan.
// Tartib muhim: Edge/Opera/Yandex userAgent ida «Chrome/…» ham bor (va undan oldin turadi), shuning uchun
// bitta umumiy regex hammasini Chrome deb olardi. iOS dagi Chrome/Firefox/Edge nomini boshqacha yozadi.
// Samsung plansheti standart brauzeri (SamsungBrowser) ham «Chrome/…» deb yozadi.
const BRAUZERLAR = [[/(?:EdgA?|EdgiOS)\/(\d+)/, 'Edge'], [/(?:OPR|OPT)\/(\d+)/, 'Opera'], [/YaBrowser\/(\d+)/, 'Yandex'],
  [/SamsungBrowser\/(\d+)/, 'Samsung Internet'], [/(?:Firefox|FxiOS)\/(\d+)/, 'Firefox'], [/(?:Chrome|CriOS)\/(\d+)/, 'Chrome'], [/Version\/(\d+(?:\.\d+)?).*Safari\//, 'Safari']]
const brauzerVersiyasi = (ua) => {
  for (const [re, nomi] of BRAUZERLAR) {
    const m = ua.match(re)
    if (m) return `${nomi} ${m[1]}`
  }
  return ''
}
const BRENDLAR = [[/^SM-/, 'Samsung'], [/^Pixel/, ''], [/^(Redmi|POCO|Mi )/i, 'Xiaomi'], [/^(CPH|RMX)\d/, 'Oppo/Realme']]
let modelKesh
export const qurilmaModeli = async () => {
  if (modelKesh !== undefined) return modelKesh
  const ua = navigator.userAgent
  let model = ''
  let tizim = ''
  try {
    const h = await navigator.userAgentData?.getHighEntropyValues(['model', 'platformVersion'])
    if (h) {
      model = h.model || ''
      const v = h.platformVersion || ''
      tizim = h.platform === 'Windows' ? (parseInt(v, 10) >= 13 ? 'Windows 11' : 'Windows 10')
        : h.platform === 'Android' ? `Android ${parseInt(v, 10) || ''}`.trim()
          : h.platform === 'macOS' ? `macOS ${v.split('.').slice(0, 2).join('.')}`.trim() : h.platform || ''
    }
  } catch { /* brauzer bermasa — userAgent dan */ }
  const ios = ua.match(/OS (\d+)_(\d+)/)
  const ipad = /iPad/.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1)  // iPadOS o'zini Mac deb ko'rsatadi
  if (ipad) { model = 'iPad'; tizim = ios ? `iPadOS ${ios[1]}.${ios[2]}` : 'iPadOS' }
  else if (/iPhone/.test(ua)) { model = 'iPhone'; tizim = ios ? `iOS ${ios[1]}.${ios[2]}` : 'iOS' }
  if (!tizim) {
    const a = ua.match(/Android ([\d.]+);\s*([^;)]+)/)
    // «K» — Chrome yashirgan model; «Mobile/Tablet» — Firefox modelni umuman bermaydi
    if (a) { tizim = `Android ${parseInt(a[1], 10)}`; if (!model && !/^(K|Mobile|Tablet)$/.test(a[2].trim())) model = a[2].replace(/ Build\/.*/, '').trim() }
    else tizim = /Windows/.test(ua) ? 'Windows' : /Mac/.test(ua) ? 'Mac' : /Linux/.test(ua) ? 'Linux' : ''
  }
  const brend = BRENDLAR.find(([re]) => re.test(model))
  if (brend?.[1]) model = `${brend[1]} ${model}`
  const brauzer = brauzerVersiyasi(ua)
  modelKesh = [model, tizim, brauzer].filter(Boolean).join(' · ').slice(0, 200)
  return modelKesh
}

export const salonLogin = async (login, parol) =>
  api.post('/auth/salon-login/', { login, parol, qurilma_nomi: qurilmaNomi(), qurilma_modeli: await qurilmaModeli() })
    .then((r) => r.data)
export const xodimlar = () => api.get('/auth/xodimlar/').then((r) => r.data)
// Ruxsat kutayotgan qurilma: Telegram tasdiq havolasi va Telegram ulamagan rahbarlar (FT-22.2)
export const qurilmaTasdiqHolati = () => api.get('/auth/qurilma-tasdiq/').then((r) => r.data)
export const qurilmaPinTasdiq = (xodim_id, pin) => api.post('/auth/qurilma-tasdiq/', { xodim_id, pin }).then((r) => r.data)
// Rahbar Telegram ulagan bo'lsa server 202 {telegram_kod_kerak} qaytaradi; kod bilan qayta yuboriladi (FT-22.3)
// telegram_kutish — Telegramdagi «Ruxsat berish» bosilishini kutayotgan takroriy so'rov (yangi xabar yuborilmaydi)
export const pinLogin = async (xodim_id, pin, telegram_kod, telegram_kutish) =>
  api.post('/auth/pin-login/', { xodim_id, pin, telegram_kod, telegram_kutish, qurilma_modeli: await qurilmaModeli() }).then((r) => r.data)
export const pinTekshir = (pin) => api.post('/auth/pin-tekshir/', { pin }).then((r) => r.data)
export const arizaYubor = (body) => api.post('/auth/ariza/', body).then((r) => r.data)
export const me = () => api.get('/auth/me/').then((r) => r.data)
// Xodimning ilova tili ('uz' | 'ru'; '' — qurilma tanlovi), docs/TIL_TZ.md
export const meTil = (til) => api.patch('/auth/me/', { til }).then((r) => r.data)
// O'z profil rasmi (kirish ekranidagi kartochka va shapka): yuklash/almashtirish va olib tashlash
export const profilRasmYukla = (fayl) => {
  const fd = new FormData()
  fd.append('rasm', fayl)
  return api.post('/auth/me/rasm/', fd).then((r) => r.data)
}
export const profilRasmOchir = () => api.delete('/auth/me/rasm/').then((r) => r.data)
// O'z brendi (premium): kirish ekrani uchun (qurilma tokeni bilan) va sozlamadagi «Dastur ko'rinishi» — apps/tenants/brend.py
export const qurilmaBrend = () => api.get('/auth/brend/').then((r) => r.data)
export const dasturKorinishi = () => api.get('/dastur-korinishi/').then((r) => r.data)
export const dasturKorinishiSaqla = (body) => api.patch('/dastur-korinishi/', body).then((r) => r.data)
export const salonLogoYukla = (fayl) => {
  const fd = new FormData()
  fd.append('rasm', fayl)
  return api.post('/dastur-korinishi/logo/', fd).then((r) => r.data)
}
export const salonLogoOchir = () => api.delete('/dastur-korinishi/logo/').then((r) => r.data)
// turi: 'standart-rasm' (rasmi yo'q libos va aksessuar) yoki 'fon' (kirish ekrani foni)
export const brendRasmYukla = (turi, fayl) => {
  const fd = new FormData()
  fd.append('rasm', fayl)
  return api.post(`/dastur-korinishi/${turi}/`, fd).then((r) => r.data)
}
export const brendRasmOchir = (turi) => api.delete(`/dastur-korinishi/${turi}/`).then((r) => r.data)
// `filial` (ixtiyoriy) — rahbar mavjud zakaz uchun tanlaganda: zakaz filiali liboslari (sotuvchiga e'tiborga olinmaydi)
export const boshLiboslar = (dan, gacha, bandlarniKorsat = false, q = '', filial = null) =>
  api
    .get('/bronlar/bosh/', {
      params: { dan, gacha, bandlarni_korsat: bandlarniKorsat ? 1 : undefined, q: q || undefined, filial: filial || undefined },
    })
    .then((r) => r.data)

export const qulf = (libos, dan, gacha) =>
  api.post('/bronlar/qulf/', { libos, dan, gacha }).then((r) => r.data)
// Javob kutilmaydi: qulf baribir 15 daqiqada o'zi tugaydi, xato foydalanuvchini to'xtatmasin
export const qulfOchir = (libos) => api.delete(`/bronlar/qulf/${libos}/`).catch(() => {})
// A-39: topilmasa server 200 { topildi: false } beradi (404 emas). Orqaga moslik: `yangi` — eski iste'molchilar uchun
export const mijozQidir = (telefon) =>
  api.get('/mijozlar/qidirish/', { params: { telefon } }).then((r) => ({ ...r.data, yangi: r.data.topildi === false }))
export const zakazYarat = (body) => api.post('/zakazlar/', body).then((r) => r.data)

const get = (url, params) => api.get(url, { params }).then((r) => r.data)
const post = (url, body) => api.post(url, body || {}).then((r) => r.data)

export const boshEkran = () => get('/bosh-ekran/')
export const zakazlarRoyxat = (params) => get('/zakazlar/royxat/', params)
export const zakazSonlari = (params) => get('/zakazlar/sonlar/', params)
export const zakazTafsilot = (id) => get(`/zakazlar/${id}/`)
export const zakazTarixi = (id) => get(`/zakazlar/${id}/tarix/`)
// O'tkazmada chek (rasm fayli) majburiy: chek bo'lsa so'rov multipart (FormData) bo'lib ketadi
export const tolovQabul = (body) => {
  if (!body.chek) return post('/kassa/tolovlar/', body)
  const f = new FormData()
  Object.entries(body).forEach(([k, v]) => { if (v !== undefined && v !== null) f.append(k, v) })
  return post('/kassa/tolovlar/', f)
}
// O'tkazma cheki (maxfiy fayl, token bilan olinadi) — rasm uchun vaqtinchalik blob manzil
export const tolovCheki = (id) => api.get(`/kassa/tolovlar/${id}/chek/`, { responseType: 'blob' })
  .then((r) => URL.createObjectURL(r.data))
export const berish = (id, zaloglar, erta = false) => post(`/zakazlar/${id}/berish/`, { zaloglar, erta })
export const qaytarish = (id, body) => post(`/zakazlar/${id}/qaytarish/`, body)
export const qarzTolash = (id, summa, usul) => post(`/zakazlar/${id}/qarz-tolash/`, { summa, ...(usul ? { usul } : {}) })  // C-20: usul ixtiyoriy
export const bekorQilish = (id, body) => post(`/zakazlar/${id}/bekor/`, body)
// C-04 (R3): bekor qilishdan oldingi hisob → { tolangan, avans, oldindan, qolgan_kun, foiz, qaytariladi, ushlab_qolinadi };
// `qaytariladigan_foiz` — faqat rahbar (sotuvchida 409)
export const bekorHisobi = (id, qaytariladigan_foiz) => get(`/zakazlar/${id}/bekor/`, qaytariladigan_foiz != null ? { qaytariladigan_foiz } : undefined)
export const sanaKochirish = (id, body) => post(`/zakazlar/${id}/sana-kochirish/`, body)
export const chegirmaSora = (id, body) => post(`/zakazlar/${id}/chegirma/`, body)
export const zakazAksessuarQosh = (id, aksessuar, soni = 1) => post(`/zakazlar/${id}/aksessuar/`, { aksessuar, soni })
// C-07: `usul` (ixtiyoriy) — olib tashlangach to'langan summa jamidan oshsa, farq shu usulda qaytariladi
export const zakazAksessuarOchir = (id, qatorId, usul) => api.delete(`/zakazlar/${id}/aksessuar/${qatorId}/`, { params: usul ? { usul } : undefined }).then((r) => r.data)
// Salonchi xizmatlari (346): katalog (narxni faqat rahbar o'zgartiradi) va zakazdagi qatorlar
export const xizmatTurlari = (params) => get('/xizmat-turlari/', params)
export const xizmatTuriQosh = (body) => post('/xizmat-turlari/', body)
export const xizmatTuriOzgartir = (id, body) => api.patch(`/xizmat-turlari/${id}/`, body).then((r) => r.data)
export const zakazXizmatQosh = (id, body) => post(`/zakazlar/${id}/xizmatlar/`, body)
export const zakazXizmatOzgartir = (id, qatorId, body) => api.patch(`/zakazlar/${id}/xizmatlar/${qatorId}/`, body).then((r) => r.data)
export const zakazXizmatOchir = (id, qatorId, usul) => api.delete(`/zakazlar/${id}/xizmatlar/${qatorId}/`, { params: usul ? { usul } : undefined }).then((r) => r.data)
export const tayyorChegirmalar =() => get('/tayyor-chegirmalar/')
export const tozalandi = (libosId) => post(`/liboslar/${libosId}/tozalandi/`)

export const smenaHolati = () => get('/kassa/smena/')
export const smenaOchish = (boshlangich_qoldiq) => post('/kassa/smena/ochish/', { boshlangich_qoldiq })
// C-11: seyf farqi bo'lsa sababi bilan (smenada saqlanadi)
export const smenaOchishIzoh = (boshlangich_qoldiq, izoh) => post('/kassa/smena/ochish/', { boshlangich_qoldiq, izoh: izoh || '' })
export const smenaQoshilish = () => post('/kassa/smena/qoshilish/')
export const smenaChiqish = (summa, kimga) => post('/kassa/smena/chiqish/', { summa, kimga })
export const smenaYopish = (summa, izoh, rahbar, terminal) => post('/kassa/smena/yopish/', { summa, izoh, ...(rahbar ? { rahbar } : {}), ...(terminal != null ? { terminal } : {}) })
export const inkassatsiyaQil = (body) => post('/kassa/inkassatsiya/', body)
// Rahbar kassadagi yig'ilgan pulni oladi (336): { filial, summa, eski, oxirgi_id } — eski va oxirgi_id ekranda ko'ringan hisobdan
export const pulOlishHolati = () => get('/kassa/pul-olish/')
export const pulOl = (body) => post('/kassa/pul-olish/', body)
export const otkazmaTasdiq = (id, keldi) => post(`/kassa/tolovlar/${id}/tasdiq/`, { keldi })
export const tolovTuzat = (id, tana) => post(`/kassa/tolovlar/${id}/tuzatish/`, tana)
export const topshiriqQabul = (id, summa) => post(`/kassa/topshiriqlar/${id}/qabul/`, summa === undefined ? {} : { summa })

export const dashbord = (davr = 'oy', filial) => get('/dashbord/', { davr, filial: filial || undefined })
// Qo'ng'iroqcha uchun: doim butun salon (tasdiqlar, kassa farqi, ogohlantirishlar) — yuqori paneldagi filtr boshqa filialdagi
// kassa farqini rahbardan yashirmasin
export const dashbordSalon = () => api.get('/dashbord/', { params: { davr: 'oy' }, headers: { 'X-Filial': 'barcha' } }).then((r) => r.data)
// Rahbar bosh sahifasi kartalari: tushum dinamikasi (oldingi teng davr bilan), eng ko'p ijara, yaqin bronlar, liboslar holati, filiallar
export const dashbordPanel = (kun = 30, filial) => get('/dashbord/panel/', { kun, filial: filial || undefined })
export const chegirmaSorovlari = () => get('/chegirma-sorovlari/')
export const amallarJurnali = () => get('/jurnal/')
export const telegramXabarlari = () => get('/xabarlar/')
export const chegirmaQaror = (id, body) => post(`/chegirma-sorovlari/${id}/qaror/`, body)
export const xarajatlar = (params) => get('/xarajatlar/', params)
// qo'ng'iroqchadagi tasdiq kutayotgan xarajatlar — butun salon (rahbar filtri qaror sonini yashirmasin)
export const xarajatlarSalon = (params) => api.get('/xarajatlar/', { params, headers: { 'X-Filial': 'barcha' } }).then((r) => r.data)
export const xarajatYarat = (body) => post('/xarajatlar/', body)
export const xarajatQaror = (id, qaror, summa) => post(`/xarajatlar/${id}/qaror/`, { qaror, ...(summa ? { summa } : {}) })
export const xarajatModdalari = (hammasi) => get('/xarajat-moddalari/', hammasi ? { hammasi: 1 } : undefined)
export const moddaQosh = (body) => post('/xarajat-moddalari/', body)
export const moddaOzgartir = (id, body) => patch(`/xarajat-moddalari/${id}/`, body)
export const doimiyXarajatlar = () => get('/doimiy-xarajatlar/')
export const doimiyXarajatQosh = (body) => post('/doimiy-xarajatlar/', body)
export const doimiyXarajatOzgartir = (id, body) => patch(`/doimiy-xarajatlar/${id}/`, body)
export const kassaZaloglar = () => get('/kassa/zaloglar/')
export const zalogBelgila = (body) => post('/kassa/zaloglar/', body)
export const smenalar = () => get('/kassa/smenalar/')
// Smenalar tarixi filtr bilan: { farqli: 1 } — faqat kassa yoki terminal farqi bilan yopilganlar
export const smenalarRoyxat = (params) => get('/kassa/smenalar/', params)
export const pnl = (oy, filial) => get('/hisobotlar/pnl/', { oy, filial: filial || undefined })
// Yopilgan oydagi xato uchun tuzatish: { oy, summa (manfiy — foydadan ayiriladi), sabab }
export const tuzatishKirit = (body) => post('/hisobotlar/tuzatish/', body)

const patch = (url, body) => api.patch(url, body).then((r) => r.data)
export const sanoq = (id) => get('/sanoq/', id ? { sanoq: id } : undefined)
export const sanoqBoshla = (body) => post('/sanoq/', body)
export const sanoqBelgila = (body) => post('/sanoq/belgilash/', body)
export const sanoqYakunla = (body) => post('/sanoq/yakunlash/', body)
export const liboslar = (params) => get('/liboslar/', params)
export const libosYarat = (body) => post('/liboslar/', body)
// Bir nechta libos bir safarda: { prefiks, dan, gacha, xona, kategoriya, nomi?, ijara_narxi?, zalog?, tannarx? }
export const liboslarOmmaviy = (body) => post('/liboslar/ommaviy/', body)
// oraliqdagi qaysi artikullar salonda allaqachon bor — saqlashdan oldin formada ko'rsatish uchun
export const liboslarOmmaviyBor = (params) => get('/liboslar/ommaviy/bor/', params)
export const liboslarTasdiqKop = (body) => post('/liboslar/tasdiq-kop/', body)
export const liboslarRadKop = (idlar, sabab = '') => post('/liboslar/rad-kop/', { idlar, sabab })
export const liboslarOchirKop = (idlar) => post('/liboslar/ochir-kop/', { idlar })
export const libosToplamlari = () => get('/libos-toplamlari/')
export const xaridlar = () => get('/xaridlar/')
export const xaridOylari = (idlar) => post('/liboslar/xarid-oylari/', { idlar })
export const xarid = (id) => get(`/xaridlar/${id}/`)
export const xaridYarat = (body) => post('/xaridlar/', body)
export const xaridOzgartir = (id, body) => patch(`/xaridlar/${id}/`, body)
export const xaridQaytaBol = (id) => post(`/xaridlar/${id}/`, {})
// Kelgusi zakazi bor libos/donani boshqa filialga ko'chirish taqiqlangan (egasi, 2026-12-22) — server 409 va sababini qaytaradi
export const liboslarAmal = (idlar, amal, qiymat, tolandi) => post('/liboslar/amal/', { idlar, amal, qiymat, ...(tolandi !== undefined ? { tolandi } : {}) })
export const keyingiArtikul = () => get('/liboslar/keyingi-artikul/')
export const libosTasdiq = (id, body) => post(`/liboslar/${id}/tasdiq/`, body)
export const libosOzgartir = (id, body) => patch(`/liboslar/${id}/`, body)
export const libosTafsilot = (id) => get(`/liboslar/${id}/`)
export const yetkazibBeruvchilar = () => get('/yetkazib-beruvchilar/')
export const yetkazibBeruvchi = (id) => get(`/yetkazib-beruvchilar/${id}/`)
export const yetkazibYarat = (body) => post('/yetkazib-beruvchilar/', body)
export const yetkazibOzgartir = (id, body) => patch(`/yetkazib-beruvchilar/${id}/`, body)
export const yetkazibTolov = (id, body) => post(`/yetkazib-beruvchilar/${id}/tolovlar/`, body)
export const yetkazibTolovBekor = (id, sabab) => api.delete(`/yetkazib-tolovlari/${id}/`, { data: { sabab } })
export const rasmYukla = (libosId, fayl) => {
  const fd = new FormData()
  fd.append('rasm', fayl)
  return api.post(`/liboslar/${libosId}/rasmlar/`, fd).then((r) => r.data)
}
export const rasmOchir = (id) => api.delete(`/rasmlar/${id}/`)
// `filial` — zakaz yoziladigan (tanlangan libos) filiali: rahbar boshqa filial libosini olsa, aksessuar shu filialdan sanaladi
export const boshAksessuarlar = (dan, gacha, filial) => get('/bronlar/bosh-aksessuarlar/', filial ? { dan, gacha, filial } : { dan, gacha })
export const aksessuarlar = () => get('/aksessuarlar/')
export const aksessuarTafsilot = (id) => get(`/aksessuarlar/${id}/`)
export const aksessuarYarat = (body) => post('/aksessuarlar/', body)
export const aksessuarTasdiq = (id, body) => post(`/aksessuarlar/${id}/tasdiq/`, body)
export const aksessuarRad = (id, sabab = '') => post(`/aksessuarlar/${id}/rad/`, { sabab })
export const aksessuarOzgartir = (id, body) => patch(`/aksessuarlar/${id}/`, body)
export const donalarQosh = (id, body) => post(`/aksessuarlar/${id}/donalar/`, body)  // { soni, narx?, yetkazib_beruvchi?, tolandi? }
export const partiyaOzgartir = (id, body) => patch(`/aksessuar-partiyalari/${id}/`, body)
export const donaHolati = (id, holat) => patch(`/donalar/${id}/`, { holat })
export const tamirlar = (libosId) => get(`/liboslar/${libosId}/tamir/`)
export const tamirBer = (libosId, body) => post(`/liboslar/${libosId}/tamir/`, body)
export const tamirTugat = (id, body) => post(`/tamir/${id}/tugatish/`, body)
// (703) bonus_foiz serverdan Decimal matn («5.00») bo'lib keladi, Qadam tugmalari esa son yozadi: «+» keyin «−» bosilsa 5 ≠ «5.00»
// bo'lib, hech narsa o'zgarmasa ham «saqlanmagan o'zgarish» paneli ochilardi, menyuda «5.00%» ko'rinardi — son qilib olinadi.
// (704) Vaqt maydonlari ham shunday: server «21:00:00», <input type="time"> esa «21:00» yozadi — «SS:DD» qilib olinadi
const SOZLAMA_VAQTLARI = ['kunlik_hisobot_vaqti', 'qaytarish_tekshiruv_vaqti', 'kun_yopish_vaqti']
const sozlamaSon = (s) => {
  if (!s || typeof s !== 'object') return s
  const d = { ...s }
  if (d.bonus_foiz != null) d.bonus_foiz = Number(d.bonus_foiz)
  SOZLAMA_VAQTLARI.forEach((k) => { if (typeof d[k] === 'string') d[k] = d[k].slice(0, 5) })
  return d
}
export const sozlamalar = () => get('/sozlamalar/').then(sozlamaSon)
export const sozlamaSaqla = (body) => patch('/sozlamalar/', body).then(sozlamaSon)
export const xodimlarBoshqaruv = () => get('/xodimlar-boshqaruv/')
export const xodimQosh = (body) => post('/xodimlar-boshqaruv/', body)
// O'z PIN ini almashtirgan rahbarga server yangi token beradi (eski PIN bilan ochilgan sessiyalar yopiladi)
export const xodimOzgartir = (id, body) => patch(`/xodimlar-boshqaruv/${id}/`, body)
  .then(({ token, ...x }) => { if (token) saqlangan.tokenSaqla(token); return x })
export const xodimTelegramUlash = (id) => post(`/xodimlar-boshqaruv/${id}/telegram-ulash/`)
export const hujjat = (zakazId, tur) => get(`/zakazlar/${zakazId}/hujjat/`, { tur })
// Zakazning hujjat tili (shartnoma, kvitansiya, dalolatnoma) — chop oynasidagi tanlagichdan
export const hujjatTili = (zakazId, til) => patch(`/zakazlar/${zakazId}/hujjat/`, { til })
export const salonRekvizit = () => get('/salon/')
export const salonRekvizitSaqla = (body) => patch('/salon/', body)
export const kalendar = (dan, gacha) => get('/bronlar/kalendar/', { dan, gacha })
export const smsJurnali = () => get('/sms/')
export const integratsiyalar = () => get('/integratsiyalar/')
export const integratsiyaSaqla = (body) => patch('/integratsiyalar/', body)
export const tolovHavola = (zakazId, summa) => get(`/zakazlar/${zakazId}/tolov-havola/`, { summa: summa || undefined })
export const filiallar = (hammasi) => get('/filiallar/', hammasi ? { hammasi: 1 } : undefined)
export const filialQosh = (body) => post('/filiallar/', body)
// Shu qurilma qaysi filialda ishlaydi (yuqori paneldagi tanlov; rahbar). null — filialsiz (umumiy kassa)
// Rahbar filtri: shu tabda saqlanadi (planshet filialiga tegmaydi); server `X-Filial` dan o'qiydi
export const joriyFilial = (filial) => {
  sessionStorage.setItem(FILIAL_TANLOV, filial == null ? 'barcha' : String(filial))
  return get('/filiallar/')
}
export const filialOzgartir = (id, body) => patch(`/filiallar/${id}/`, body)
// bir nechta filialli salonda filialsiz libos/dona/zakaz — rahbar taqsimlaydi (sotuvchilar ularni ko'rmaydi)
export const filialsizlar = () => get('/filiallar/biriktirilmagan/')
export const filialgaBiriktir = (body) => post('/filiallar/biriktirilmagan/', body)
export const qurilmaFilial = (id, filial) => patch(`/qurilmalar/${id}/`, { filial })
export const qurilmalar = () => get('/qurilmalar/')
export const qurilmaTasdiq = (id) => patch(`/qurilmalar/${id}/`, { tasdiq: true })
export const qurilmaOchirish = (id) => api.delete(`/qurilmalar/${id}/`)
export const salonParol = (parol) => post('/salon/parol/', { parol })
export const boshlash = () => get('/boshlash/')
export const boshlashYop = () => post('/boshlash/')
export const mijozlar = (params) => get('/mijozlar/', params)
export const mijozKarta = (id) => get(`/mijozlar/${id}/`)
export const mijozOzgartir = (id, body) => patch(`/mijozlar/${id}/`, body)
export const mijozQoraRoyxat = (id, qora_royxat, sabab = '') => post(`/mijozlar/${id}/qora-royxat/`, { qora_royxat, sabab })
export const boglandim = (zakazId, tur, izoh = '') => post(`/zakazlar/${zakazId}/boglandim/`, { tur, izoh })
export const qarzdorlar = () => get('/hisobotlar/qarzdorlar/')
export const telegramHolat = () => get('/telegram/')
export const telegramUlash = () => post('/telegram/')
// Akademiya (academy.libosa.uz): haqiqiy ilovadan bir martalik havola; qolganlari faqat akademiya hostida ishlaydi
export const akademiyaHavola = () => post('/akademiya/havola/')
// Qo'llab-quvvatlash: Telegram botda platforma egasiga yozish havolasi → { havola, sabab }
export const yordamHavola = () => get('/yordam/')
export const akademiyaKirish = (kod) => post('/akademiya/kirish/', { kod })
export const akademiyaMehmon = () => post('/akademiya/mehmon/')  // kirmasdan sinab ko'rish: vaqtinchalik o'quv saloni
export const akademiyaDarslar = () => get('/akademiya/darslar/')
export const darsBoshla = (kod) => post(`/akademiya/darslar/${kod}/boshlash/`)
export const darsTekshir = (kod, javob) => post(`/akademiya/darslar/${kod}/tekshir/`, javob ? { javob } : {})
export const darsYordam = (kod) => post(`/akademiya/darslar/${kod}/yordam/`)
export const akademiyaQayta = () => post('/akademiya/qayta/')  // kursni boshidan: natijalar o'chadi, rekord qoladi
export const telegramUzish = () => api.delete('/telegram/').then((r) => r.data)
export const hisobotlarRoyxati = () => get('/hisobotlar/royxat/')
export const hisobot = (kalit, dan, gacha, filtr = {}) => get(`/hisobotlar/h/${kalit}/`, { dan, gacha, ...filtr })
export const oylikQator = (filial) => get('/hisobotlar/oylik/', { filial: filial || undefined })
export const bankHolati = (oy) => get('/hisobotlar/bank/', { oy })
export const bankKirit = (body) => post('/hisobotlar/bank/', body)
export const salonchilar = (params) => get('/salonchilar/', params)
export const salonchiQosh = (body) => post('/salonchilar/', body)
export const salonchiOzgartir = (id, body) => patch(`/salonchilar/${id}/`, body)
export const salonchi = (id) => get(`/salonchilar/${id}/`)  // tafsilot: statistika va zakazlari (rahbar)
export const zakazSalonchi = (zakazId, salonchi) => post(`/zakazlar/${zakazId}/salonchi/`, { salonchi })
export const kategoriyalar = () => get('/kategoriyalar/')
export const mavsumiyNarxlar = () => get('/mavsumiy-narxlar/')
export const mavsumiyQosh = (body) => post('/mavsumiy-narxlar/', body)
export const mavsumiyOzgartir = (id, body) => patch(`/mavsumiy-narxlar/${id}/`, body)
export const mavsumiyOchir = (id) => api.delete(`/mavsumiy-narxlar/${id}/`).then((r) => r.data)
export const ustamaFoiz = (sana) => get('/narx/ustama/', { sana })
export const hisobotTafsilot = (nom, kalit, dan, gacha, filtrlar = {}) =>
  get(`/hisobotlar/h/${nom}/tafsilot/`, { kalit, dan, gacha, ...filtrlar })
export const pnlTafsilot = (oy, qator, filial) => get('/hisobotlar/pnl/tafsilot/', { oy, qator, filial: filial || undefined })
export const bonusHisobot = (oy) => get('/hisobotlar/bonus/', { oy })
export const primerkaBelgila = (zakazId, vaqt) => post(`/zakazlar/${zakazId}/primerka/`, { vaqt })
export const primerkaOzgartir = (id, body) => patch(`/primerkalar/${id}/`, body)
export const rasmFonsiz = (rasmId) => post(`/rasmlar/${rasmId}/fonsiz/`)
export const donaFilial = (donaId, filial) => patch(`/donalar/${donaId}/`, { filial })
export const donaTamirga = (donaId, body) => post(`/donalar/${donaId}/tamir/`, body)
export const donaTamirTugat = (tamirId, body) => post(`/dona-tamir/${tamirId}/tugatish/`, body)
export const aksessuarManekinYukla = (id, fayl) => {
  const fd = new FormData()
  fd.append('rasm', fayl)
  return api.post(`/aksessuarlar/${id}/manekin/`, fd).then((r) => r.data)
}
export const aksessuarManekinSaqla = (id, body) => patch(`/aksessuarlar/${id}/manekin/`, body)
export const aksessuarManekinOchir = (id) => api.delete(`/aksessuarlar/${id}/manekin/`).then((r) => r.data)
// Aksessuarning kartochka rasmi (libos rasmi kabi): yuklash/almashtirish va olib tashlash (rahbar)
export const aksessuarRasmYukla = (id, fayl) => {
  const fd = new FormData()
  fd.append('rasm', fayl)
  return api.post(`/aksessuarlar/${id}/rasm/`, fd).then((r) => r.data)
}
export const aksessuarRasmOchir = (id) => api.delete(`/aksessuarlar/${id}/rasm/`).then((r) => r.data)
export const manekinSaqla = (libosId, body) => patch(`/liboslar/${libosId}/manekin/`, body)
export const promokodlar = () => get('/promokodlar/')
export const promokodYarat = (body) => post('/promokodlar/', body)
export const promokodOzgartir = (id, body) => patch(`/promokodlar/${id}/`, body)
export const promokodQolla = (zakazId, kod) => post(`/zakazlar/${zakazId}/promokod/`, { kod })
export const promokodOlibTashla = (zakazId) => api.delete(`/zakazlar/${zakazId}/promokod/`).then((r) => r.data)
export const kategoriyaYarat = (body) => post('/kategoriyalar/', body)
export const kategoriyaOzgartir = (id, body) => patch(`/kategoriyalar/${id}/`, body)
export const kategoriyaOchir = (id) => api.delete(`/kategoriyalar/${id}/`).then((r) => r.data)
export const tayyorChegirmalarHammasi = () => get('/tayyor-chegirmalar/', { hammasi: 1 })
export const tayyorChegirmaQosh = (body) => post('/tayyor-chegirmalar/', body)
export const tayyorChegirmaOzgartir = (id, body) => patch(`/tayyor-chegirmalar/${id}/`, body)
export const xarajatTuzat = (id, body) => patch(`/xarajatlar/${id}/`, body)
export const xarajatBekor = (id) => api.delete(`/xarajatlar/${id}/`).then((r) => r.data)
export const libosAlmashtirish = (zakazId, body) => post(`/zakazlar/${zakazId}/libos-almashtirish/`, body)
// R1 (D1): sahifalangan zakazlar ro'yxati → { natija, jami }; params: holat (faol | holat | bugun_olib …), q, limit, offset
export const zakazlarSahifa = (params) => get('/zakazlar/royxat/', { ...params, sahifa: 1 })
// Kassa → To'lov qabul: avans/qoldiq olinadigan barcha zakazlar (vaqtinchalik + bron), olib ketish sanasi bo'yicha, kesimsiz
export const tolovKutayotganlar = (q) => get('/zakazlar/royxat/', { holat: 'tolov_kutmoqda', q: q || undefined })
// Mijozlar: sahifalangan → { natija, jami } (oxirgi zakaz sanasi bo'yicha); params: q, qora_royxat, limit, offset
export const mijozlarSahifa = (params) => get('/mijozlar/', { ...params, sahifa: 1 })
export const mijozSonlari = () => get('/mijozlar/sonlar/')
// R3 (D1): chegirmani olib tashlash yoki kutilayotgan so'rovni qaytarib olish (avans olinguncha) — D3 backend shartnomasi
export const chegirmaOlibTashla = (zakazId) => api.delete(`/zakazlar/${zakazId}/chegirma/`).then((r) => r.data)
// Chegirma summasi — backend (`discounts._qollash`, FT-4.3) bilan bir xil: ustama qo'shilgan summadan, promokod qismidan oshmaydi
export const chegirmaMiqdori = (z, { foiz, summa } = {}) => {
  const asos = (z.asosiy_narx || 0) + (z.ustama || 0)
  const m = foiz != null && foiz !== '' ? Math.round((asos * Number(foiz)) / 100) : Number(summa || 0)
  return Math.max(0, Math.min(m, asos - (z.promokod_chegirma || 0)))
}
// R2 (D1): xodim qo'ng'iroqchasi → { xabarlar: [{ kalit, tur, matn, soni, zakaz_id?, summa? }], soni }
export const bildirishnomalar = () => get('/bildirishnomalar/')
// R1 (D2): ochiq sanoqni bekor qilish — Telegramga hech narsa yuborilmaydi, tarixda qolmaydi
export const sanoqBekor = (sanoq) => api.delete('/sanoq/', { params: { sanoq } }).then((r) => r.data)
// R2 (D2): libos pasporti — hozir kimda, kelgusi bronlar, rahbarga samaradorlik
export const libosPasport = (id) => get(`/liboslar/${id}/pasport/`)
// Libos tarixi (rahbar): kimlar kiygan, ta'mirlar, libos jurnali (egasi, 2026-12-28)
export const libosTarix = (id) => get(`/liboslar/${id}/tarix/`)
// R3 (D2, C-25): rahbar tasdiq kutayotgan libosni rad etadi (arxivga, jurnalga)
export const libosRad = (id, sabab = '') => post(`/liboslar/${id}/rad/`, { sabab })

// C-18: server matnidagi ichki kodlar («(FT-7.6)») foydalanuvchiga ko'rsatilmaydi
const kodsiz = (m) => String(m).replace(/\s*\(FT-[\d.]+\)/g, '')
// Standart matn (server tushunarsiz javob berganda): nima bo'lgani + nima qilish kerak — «Xatolik yuz berdi.» hech narsa demasdi
// DRF ichma-ich xatolari ({xizmatlar: [{narx: [...]}]}, many=True) ham ochiladi — `.flat()` bitta qavatni ochib, qolgani «[object Object]» bo'lardi
const xatoQatorlari = (v) => (Array.isArray(v) ? v.flatMap(xatoQatorlari) : v && typeof v === 'object' ? Object.values(v).flatMap(xatoQatorlari) : v == null || v === '' ? [] : [String(v)])
export const xatoMatni = (e, standart = t("Serverda xatolik yuz berdi. Sahifani yangilab, natijani tekshiring va qayta urinib ko'ring.")) => {
  // C-14: javob kelmadi — amal bajarildimi-yo'qmi noma'lum; foydalanuvchi buni bilishi kerak
  if (e?.isAxiosError && !e.response) return t("Server bilan aloqa uzildi — amal bajarilmagan bo'lishi mumkin. Aloqani tekshirib, natijani ko'rib qayta urining.")
  const d = e.response?.data
  if (!d || typeof d !== 'object') return standart // masalan, server 500 da HTML qaytarsa
  if (typeof d.detail === 'string') return kodsiz(d.detail)
  return kodsiz(xatoQatorlari(d).join(' ')) || standart
}

// ISO sana (2026-10-22 yoki to'liq vaqt) → 22.10.2026; bo'sh qiymat — bo'sh satr
// To'liq vaqt serverdan UTC da keladi: kesib olinsa, 00:00–05:00 dagi amal oldingi kun bo'lib ko'rinardi
export const sanaMatni = (s) => {
  if (!s) return ''
  const kun = String(s).includes('T') ? new Date(s).toLocaleDateString('sv-SE') : String(s).slice(0, 10)
  return kun.split('-').reverse().join('.')
}
export const sanaSoat = (s) => (s ? `${sanaMatni(s)} ${new Date(s).toTimeString().slice(0, 5)}` : '')
// Brauzerdan qat'i nazar bir xil ko'rinish: 2 400 000 so'm (hujjatlardagi matn bilan mos)
export const guruhla = (n) => String(Math.round(Number(n || 0))).replace(/\B(?=(\d{3})+(?!\d))/g, ' ')
// Telefon bir xil ko'rinishda: +998 90 555 12 34 (kvitansiya, kassa, zakaz kartasi); yashirilgan raqam o'zgarmaydi
export const telefonMatni = (tel) => { const m = /^\+998(\d{2})(\d{3})(\d{2})(\d{2})$/.exec(tel || ''); return m ? `+998 ${m[1]} ${m[2]} ${m[3]} ${m[4]}` : (tel || '') }
// birlik ilova tilida («so'm» / «сум»); chop hujjatlarida — hujjat tilida (Hujjat.jsx, h.yozuv)
export const som = (n) => `${guruhla(n)} ${t("so'm")}`

export default api

// Telegram ichidagi ilova (Mini App, src/tg/): kirish — Telegram bergan imzolangan `initData` bilan (`tma …`)
const tgSarlavha = (initData) => ({ headers: { Authorization: `tma ${initData}` } })
export const tgHolat = (initData) => api.get('/tg/', tgSarlavha(initData)).then((r) => r.data)
export const tgSozla = (initData, xodim, bolim, qiymat) =>
  api.post('/tg/sozlama/', { xodim, bolim, qiymat }, tgSarlavha(initData)).then((r) => r.data)
export const tgTolov = (initData, xodim, amal, tarif) =>
  api.post('/tg/tolov/', { xodim, amal, ...(tarif != null ? { tarif } : {}) }, tgSarlavha(initData)).then((r) => r.data)
export const tgEga = (initData, malumot) => api.post('/tg/ega/', malumot, tgSarlavha(initData)).then((r) => r.data)
export const tgPul = (initData, xodim) => api.post('/tg/pul/', { xodim }, tgSarlavha(initData)).then((r) => r.data)
export const tgYordam = (initData, xodim) => api.post('/tg/yordam/', { xodim }, tgSarlavha(initData)).then((r) => r.data)
