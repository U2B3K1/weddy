import { Fragment, useEffect, useMemo, useRef, useState } from 'react'
import { BoshAmal } from './components/BoshJoy'
import { BoshJoyi } from './components/boshJoyi'
import { akademiyaHavola, bildirishnomalar, boshlash, boshlashYop, dashbordSalon, me, mediaManzil, oflaynKesh, oflaynToplam, profilRasmOchir, profilRasmYukla, saqlangan, som, tarmoqXatosi, xatoMatni, xodimOzgartir } from './api'
import BoshEkran from './pages/BoshEkran'
import Tasdiq from './components/Tasdiq'
import Oyna from './components/Oyna'
import NavIkona from './components/NavIkona'
import Shapka from './components/Shapka'
import UstkiPanel from './components/UstkiPanel'
import FilialTanlov from './components/FilialTanlov'
import XodimMenyu from './components/XodimMenyu'
import Dashbord from './pages/Dashbord'
import Hisobotlar from './pages/Hisobotlar'
import Kalendar from './pages/Kalendar'
import Kassa from './pages/Kassa'
import Katalog from './pages/Katalog'
import Kirish from './pages/Kirish'
import Mijozlar from './pages/Mijozlar'
import Oflayn from './pages/Oflayn'
import Platforma from './pages/Platforma'
import PlatformaFon from './pages/PlatformaFon'
import Reklama from './pages/Reklama'
import Sozlamalar from './pages/Sozlamalar'
import YangiZakaz from './pages/YangiZakaz'
import Vitrina from './components/Vitrina'
import { vitrinaSaqlangan, vitrinaYop } from './components/vitrinaHolat'
import Zakazlar from './pages/Zakazlar'
import BrendBelgi, { useBrendNomi } from './components/BrendBelgi'
import { brendQoy, dasturdami, ishchiniUla, kirishFoni } from './brend'
import { AKADEMIYA } from './akademiya/host'
import { OYLAR } from './components/kalendar/sana'
import { bogin, xodimIsmi } from './nomlar'
import { belgili, ilovaTili, qurilmaTiliniSaqla, t, TIL, tn } from './lugat'
import { TIL as BOSH_TIL } from './pages/til'

// Akademiya kirish sahifasidan kelgan odam: manzildagi `?akademiya=1` shu tab uchun eslab qolinadi va manzildan olib tashlanadi
// O'rnatiladigan dastur (PWA): fon ishchisi faqat asosiy saytda (akademiya ichidagi ilova o'rnatilmaydi)
if (!AKADEMIYA) ishchiniUla()
// me() javobidagi brend (premium: salon logosi) — ilova ichidagi hamma logolar shunga qaraydi (brend.js)
// Chiqqach kirish ekrani qurilma tilida bo'lishi kerak (F5 dagidek): ruscha xodim chiqqanda ekran ruscha qolib, o'zbekcha
// qurilmada keyingi xodim ruscha kirish ekranini ko'rardi. Til boshqa bo'lsa — «#kirish» bilan qayta yuklanadi (true qaytaradi)
const tilBoshqami = () => {
  window.location.hash = '#kirish'
  if (AKADEMIYA || ilovaTili() === TIL) return false
  window.location.reload()
  return true
}
const meBrend = () => me().then((x) => { if (x?.brend && !AKADEMIYA) brendQoy(x.brend); return x })

const AKADEMIYAGA = 'weddy.akademiyaga'
if (new URLSearchParams(window.location.search).has('akademiya')) {
  sessionStorage.setItem(AKADEMIYAGA, '1')
  window.history.replaceState(null, '', window.location.pathname + window.location.hash)
}

const HARAKATSIZLIK_MS = 10 * 60 * 1000
const OGOHLANTIRISH_MS = 30 * 1000 // chiqishdan 30 soniya oldin «Davom etyapsizmi?»
const OFLAYN_KESH_MS = 5 * 60 * 1000
const KORILGAN = 'weddy.korilgan_xabarlar'  // qo'ng'iroqchada ochilgan bir martalik xabarlar: «xodim:kalit» (eski yozuvlar — faqat kalit)
const korilganOqi = () => { try { return JSON.parse(localStorage.getItem(KORILGAN)) || [] } catch { return [] } }

// Qo'ng'iroqchadagi «Kassa farqi» (egasi, 2026-12-05): Dashboard'dagi «Kassada kamomad» bilan bitta manba — oxirgi 7 kunda
// yopilgan, farqi bor smenalar (`nazorat.kassa_farqlari`). Sana — farq chiqqan (yopilgan) kun; smena boshqa kuni ochilgan bo'lsa
// ikkalasi: Smenalar tarixi smenani ochilgan kuni bilan ko'rsatadi
const sanaKun = (iso) => {
  const [y, m, d] = String(iso).split('-').map(Number)
  return `${y !== new Date().getFullYear() ? `${y}-yil ` : ''}${d}-${OYLAR[m - 1].toLowerCase()}`
}
function kassaFarqiXabari(nazorat) {
  const farqlar = nazorat?.kassa_farqlari || []
  if (!farqlar.length) return null
  if (farqlar.length === 1) {
    const [s] = farqlar
    const qaysi = s.sana === s.yopilgan ? t('{sana} smenasi', { sana: sanaKun(s.yopilgan) })
      : t('{ochilgan}da ochilib, {yopilgan}da yopilgan smena', { ochilgan: sanaKun(s.sana), yopilgan: sanaKun(s.yopilgan) })
    return { matn: t('Kassa farqi: {summa} — {qaysi}', { summa: som(s.farq), qaysi }), soni: 1, bolim: 'kassa:tarix', tur: 'qarz' }
  }
  const kam = farqlar.reduce((a, s) => a + Math.min(s.farq, 0), 0), ort = farqlar.reduce((a, s) => a + Math.max(s.farq, 0), 0)
  const qismlar = [kam && t('kamomad {summa}', { summa: som(-kam) }), ort && t('ortiqcha {summa}', { summa: som(ort) })].filter(Boolean).join(', ')
  return { matn: tn(farqlar.length, 'Oxirgi {kun} kunda {n} ta smenada kassa farqi: {qismlar}', { kun: nazorat.kun, qismlar }), soni: farqlar.length, bolim: 'kassa:tarix', tur: 'qarz' }
}

export default function App() {
  const [xodim, setXodim] = useState(null)
  const [tayyor, setTayyor] = useState(!saqlangan.token())
  // Asosiy bo'limlar: bosh, yangi, zakazlar, mijozlar, katalog, kassa, hisobotlar, sozlamalar
  const [sahifa, setSahifaXom] = useState('bosh')
  const [zakazId, setZakazId] = useState(null)
  const [onlayn, setOnlayn] = useState(() => navigator.onLine)
  const [platforma, setPlatforma] = useState(() => window.location.hash === '#platforma')
  // Bosh sahifa — reklama taqdimoti; kirish ekrani «Kirish» tugmasi yoki #kirish manzili bilan ochiladi.
  // Xodim chiqqanda (yoki harakatsizlikdan keyin) reklamaga emas, to'g'ridan-to'g'ri kirish ekraniga qaytadi.
  // O'rnatilgan dasturda reklama sahifasi yo'q — doim kirish ekrani.
  const [kirish, setKirish] = useState(() => window.location.hash === '#kirish' || dasturdami())
  const brendNomi = useBrendNomi()
  // Sozlama ichidagi tanlangan bo'lim (bo'limlar ro'yxati Sozlamalar sahifasining o'zida).
  const [sozlamaBolim, setSozlamaBolim] = useState('bosh')  // 'bosh' — «Barcha sozlamalar» (guruhlar kartalar to'rida)
  // Chap panel rejimi: Kassa, Hisobotlar yoki Sozlama bosilganda panel o'sha bo'lim menyusiga aylanadi; «Asosiy» — asosiy menyuga qaytish
  const [navRejim, setNavRejim] = useState(null)
  // Chap panel bor ekranda (≥700: planshet va kompyuter) Sozlama, Kassa, Hisobotlar va Liboslar ochiq bo'lsa panel o'sha bo'lim
  // menyusiga aylanadi (foydalanuvchi qarori, 2026-11-10 — kompyuterda; egasi, 2026-12-05 — planshetda ham: «planshet chap paneli
  // kampyuter versiyasiday ishlashi kerak»). «‹ Asosiy» — asosiy menyuni ko'rsatadi (boshqa bo'limga o'tilganda yana avvalgidek).
  // Planshetda (700–1199) panel kengaymaydi — 80 px'lik ixcham ko'rinishda bo'lim menyusi ham belgi ustida, nomi ostida
  // (egasi, 2026-12-05: «Chap panel shunday ixchamligicha qolsin. Bolimlar ochilishi qaytish knopkalar komp versiya kabi»).
  // Brend rangi va shrifti (premium, brend.js → uslubQoy) faqat ilova va kirish ekranlarida: bosh sahifa (reklama),
  // platforma va Academy Libosa ranglarida qoladi
  const brendFaol = !AKADEMIYA && !platforma && (kirish || !!xodim)
  useEffect(() => { document.body.classList.toggle('brend-faol', brendFaol) }, [brendFaol])
  const [yonPanel, setYonPanel] = useState(() => window.matchMedia('(min-width: 700px)').matches)
  useEffect(() => {
    const m = window.matchMedia('(min-width: 700px)'); const h = (e) => setYonPanel(e.matches)
    m.addEventListener('change', h)
    return () => m.removeEventListener('change', h)
  }, [])
  const [asosiyMenyu, setAsosiyMenyu] = useState(false)
  const [sozlamaYonJoy, setSozlamaYonJoy] = useState(null)  // chap paneldagi joy — Sozlamalar ro'yxatini portal orqali chizadi
  const [shapkaTugmaJoy, setShapkaTugmaJoy] = useState(null)  // shapkadagi joy — telefonda qidiruv va qo'ng'iroqcha logo qatorida
  // Ichki bo'limlar faqat sahifa tepasidagi segmentda chiqadi; chap panel doim asosiy bo'limlarni ko'rsatadi.
  const [zakazlarBolim, setZakazlarBolim] = useState('royxat')
  // Dashboard «Tezkor amallar» → «Libos qo'shish»: Liboslar ochilib qo'shish oynasi ko'rinadi (n — har bosishda yangi)
  const [libosQosh, setLibosQosh] = useState(false)
  const [katalogBolim, setKatalogBolim] = useState('liboslar')
  const [mijozlarBolim, setMijozlarBolim] = useState('mijozlar')
  // Kassa — POS ish joyi; «Yangi zakaz» ham uning ichki bo'limi
  const [kassaBolim, setKassaBolim] = useState('yangi')
  // Zakaz yaratilgach to'g'ridan-to'g'ri to'lovga: shu zakaz tanlangan holda (n — har safar yangi)
  const [tolovZakaz, setTolovZakaz] = useState(null)
  const [hisobotlarBolim, setHisobotlarBolim] = useState('hisobot')
  // Rahbar uchun boshlash ro'yxati (bosh sahifadagi bosqichma-bosqich sozlash yo'riqnomasi).
  const [bosh, setBosh] = useState(null)
  // Telefonda nav chapdan chiqadigan menyu: shapkadagi tugma ochadi, bo'lim tanlanganda yopiladi.
  const [menyu, setMenyu] = useState(false)
  const [filialKalit, setFilialKalit] = useState(0) // filial filtri almashtirilganda sahifa qayta yuklanadi
  useEffect(() => {
    const ozgardi = () => setFilialKalit((k) => k + 1)
    window.addEventListener('libosa:filial', ozgardi)
    return () => window.removeEventListener('libosa:filial', ozgardi)
  }, [])
  // Bo'lim boshidagi joylar (xulosa va o'ngdagi tugma) — sahifalar BoshXulosa/BoshAmal bilan to'ldiradi
  const [xulosaJoy, setXulosaJoy] = useState(null)
  const [amalJoy, setAmalJoy] = useState(null)
  const [nomAmalJoy, setNomAmalJoy] = useState(null)
  const [asbobJoy, setAsbobJoy] = useState(null)
  const [qidirJoy, setQidirJoy] = useState(null)  // (308) sahifa qidiruvi lupasi — qo'ng'iroqcha oldida
  const boshJoyi = useMemo(() => ({ xulosa: xulosaJoy, amal: amalJoy, sozlamaYon: sozlamaYonJoy, nomAmal: nomAmalJoy, asbob: asbobJoy, qidir: qidirJoy }),
    [xulosaJoy, amalJoy, sozlamaYonJoy, nomAmalJoy, asbobJoy, qidirJoy])
  // «Davom etyapsizmi?» — chiqish vaqti (ms) yoki null; faollikRef — taymerni qayta boshlash (oynadagi «Davom etish»)
  const [uxlayapti, setUxlayapti] = useState(null)
  const faollikRef = useRef(null)
  // Yuqori paneldagi global qidiruv Zakazlar ro'yxatiga uzatiladi (n — bir xil matnni qayta qidirish uchun)
  const [qidiruv, setQidiruv] = useState(null)
  // Qo'ng'iroqchadan aniq ro'yxatga (A-09): Zakazlar holat filtri («kechikkan») yoki bosh sahifa tabi («tasdiq»)
  const [zakazFiltr, setZakazFiltr] = useState(null)
  const [boshTab, setBoshTab] = useState(null)
  const [libosFiltr, setLibosFiltr] = useState(null)  // { holat, n } — Liboslar ro'yxatini shu holat bilan ochish
  // R2: Yangi zakaz oldindan to'ldirilgan holda (kalendar bo'sh katagi, mijoz kartasi) — YangiZakaz `boshlangich`:
  // { n, dan?, gacha?, libos_id?, mijoz?: { telefon, fio } }; n — har safar yangi
  const [yangiBosh, setYangiBosh] = useState(null)
  // Kassadan zakaz kartasiga: { id, amal } — amal 'berish' bo'lsa karta berish formasiga suriladi
  const [zakazAmal, setZakazAmal] = useState(null)
  // Xodim (sotuvchi) qo'ng'iroqchasi: chegirma natijasi, topshirilgan pul, bugungi qo'ng'iroqlar — har 2 daqiqada
  const [xodimXabar, setXodimXabar] = useState(null)
  const [korilgan, setKorilgan] = useState(korilganOqi)
  const [elon, setElon] = useState(null)  // qo'ng'iroqchadan ochilgan Libosa e'loni (to'liq matn oynada)
  // Rahbar bildirishnomalari (qo'ng'iroqcha): qaror kutayotganlar va ogohlantirishlar — har 2 daqiqada
  const [xabarD, setXabarD] = useState(null)
  useEffect(() => {
    if (xodim?.rol !== 'rahbar') return undefined
    const yukla = () => dashbordSalon().then(setXabarD).catch(() => {})
    yukla()
    const taymer = setInterval(yukla, 120000)
    return () => clearInterval(taymer)
  }, [xodim?.rol])

  // Shaxsiy xabarlar va «Bugungi ishlar» (olib ketadi, qaytaradi, kechikkan, qo'ng'iroq, rahbarga — qarzdorlar) — hamma xodimga
  useEffect(() => {
    if (!xodim) return undefined
    const yukla = () => bildirishnomalar().then(setXodimXabar).catch(() => {})
    yukla()
    const taymer = setInterval(yukla, 120000)
    return () => clearInterval(taymer)
  }, [xodim])

  // Boshlash ro'yxatini faqat rahbar ko'radi — nav tarkibiga qarab yuklanadi.
  useEffect(() => {
    if (xodim?.rol !== 'rahbar') return
    boshlash().then(setBosh).catch(() => {})
  }, [xodim?.rol])


  // Akademiya kirish sahifasidan kelgan odam (`?akademiya=1`): kirgach Dashboard ko'rsatilmaydi — bir martalik havola
  // olinib, shu tabning o'zida akademiya ochiladi. Havola olinmasa (masalan, internet yo'q) — odatdagi ilova qoladi.
  const [akademiyaga, setAkademiyaga] = useState(() => !!sessionStorage.getItem(AKADEMIYAGA))
  // «Mijozga ko'rsatish» (FT-23.1) butun ilova ustida va tab sessiyasida saqlanadi (526): sahifa yangilansa yoki «orqaga»
  // bosilsa ham ichki panel PIN siz ochilmaydi; ostidagi zakaz formasi o'chmaydi (faqat `inert`)
  const [vitrina, setVitrina] = useState(vitrinaSaqlangan)
  useEffect(() => {
    const h = (e) => setVitrina(e.detail)
    window.addEventListener('weddy-vitrina', h)
    return () => window.removeEventListener('weddy-vitrina', h)
  }, [])
  // Havola bir marta so'raladi: kirgach `xodim` ikki marta yangilanadi (kirish javobi, keyin me()) — ikkinchi so'rov
  // birinchi kodni serverda o'chirib yuborardi va akademiya «Havola eskirgan» deb chiqardi.
  const havolaSoraldi = useRef(false)
  useEffect(() => {
    if (!xodim || !akademiyaga || havolaSoraldi.current) return
    havolaSoraldi.current = true
    sessionStorage.removeItem(AKADEMIYAGA)
    akademiyaHavola().then(({ havola }) => { window.location.href = havola }).catch(() => setAkademiyaga(false))
  }, [xodim, akademiyaga])

  // Sahifa yangilanganda mavjud sessiyani tiklash.
  useEffect(() => {
    if (!saqlangan.token()) return
    meBrend().then((x) => { setXodim(x); saqlangan.xodimSaqla(x) })
      .catch((e) => {
        // Internet yo'q bo'lsa sessiya o'chirilmaydi: oflayn ko'rish rejimi uchun xodim keshdan tiklanadi.
        if (tarmoqXatosi(e) && saqlangan.xodim()) setXodim(saqlangan.xodim())
        else { saqlangan.chiqish(); vitrinaYop() }
      })
      .finally(() => setTayyor(true))
  }, [])

  // 7-bo'lim: internet uzilsa «faqat ko'rish» rejimi; aloqa tiklansa o'zi qaytadi.
  useEffect(() => {
    const yoq = () => setOnlayn(true)
    const ochir = () => setOnlayn(false)
    window.addEventListener('online', yoq); window.addEventListener('weddy-onlayn', yoq)
    window.addEventListener('offline', ochir); window.addEventListener('weddy-oflayn', ochir)
    return () => {
      window.removeEventListener('online', yoq); window.removeEventListener('weddy-onlayn', yoq)
      window.removeEventListener('offline', ochir); window.removeEventListener('weddy-oflayn', ochir)
    }
  }, [])

  // FT-1.6: 10 daqiqa harakatsizlikdan keyin xodim avtomatik chiqadi; salon logini qurilmada qoladi.
  const kirgan = xodim !== null
  useEffect(() => {
    if (!kirgan) return undefined
    // kirgach manzilda «#kirish» qolmaydi (chiqishda qayta qo'yiladi); tarixga yangi qadam qo'shilmaydi
    if (window.location.hash === '#kirish') window.history.replaceState(null, '', window.location.pathname + window.location.search)
    let t1, t0  // `t` emas — tarjima funksiyasi (lugat) shu nom bilan
    // chiqishda «Mijozga ko'rsatish» yozuvi ham o'chadi (526): ilova kirish oynasida himoyalangan, qayta kirgan xodimdan PIN ikkinchi marta so'ralmasin
    const chiq = () => { saqlangan.chiqish(); vitrinaYop(); if (tilBoshqami()) return; setKirish(true); setUxlayapti(null); setXodim(null) }
    const qayta = (e) => {
      // oyna tugmalari («Chiqish» / «Davom etish») o'z ishini qiladi — bosish oynani oldindan yopib yubormasin
      if (e?.target?.closest?.(`[role="alertdialog"][aria-label="${t('Davom etyapsizmi?')}"]`)) return
      clearTimeout(t1); clearTimeout(t0); setUxlayapti(null)
      t0 = setTimeout(() => setUxlayapti(Date.now() + OGOHLANTIRISH_MS), HARAKATSIZLIK_MS - OGOHLANTIRISH_MS)
      t1 = setTimeout(chiq, HARAKATSIZLIK_MS)
    }
    faollikRef.current = qayta
    const hodisalar = ['pointerdown', 'keydown', 'scroll', 'touchstart']
    hodisalar.forEach((h) => window.addEventListener(h, qayta, { passive: true }))
    qayta()
    return () => { clearTimeout(t1); clearTimeout(t0); hodisalar.forEach((h) => window.removeEventListener(h, qayta)) }
  }, [kirgan])

  // Onlayn paytda oflayn keshni yangilab turadi; oflaynda esa aloqa tiklanganini tekshiradi.
  useEffect(() => {
    if (!kirgan) return undefined
    const yangila = () => oflaynToplam().then(oflaynKesh.saqla).catch(() => {})
    yangila()
    const taymer = setInterval(yangila, onlayn ? OFLAYN_KESH_MS : 10000)
    return () => clearInterval(taymer)
  }, [kirgan, onlayn])

  // Telefonda tepadagi segment suriladi: tanlangan bo'lim yarim kesilib qolmasin (sahifa vertikal surilmaydi)
  const segmentRef = useRef(null)
  useEffect(() => {
    const s = segmentRef.current, b = s?.querySelector('.faol')
    if (!b) return
    const d = b.getBoundingClientRect().left - s.getBoundingClientRect().left
    s.scrollLeft += d - (s.clientWidth - b.offsetWidth) / 2
  }, [sahifa, zakazlarBolim, katalogBolim, mijozlarBolim, kassaBolim, hisobotlarBolim])

  if (!tayyor) return null
  if (platforma) return (
    <>
      <PlatformaFon nurli />
      <Platforma onOrqaga={() => { window.location.hash = ''; setPlatforma(false) }} />
    </>
  )
  const kirishga = (ochiq) => { window.location.hash = ochiq ? '#kirish' : ''; window.scrollTo(0, 0); setKirish(ochiq) }
  // bosh sahifa tili ilovanikidan boshqa bo'lsa (ruscha bosh sahifadan «Войти») — kirish ekrani o'sha tilda qayta yuklanadi
  const reklamadanKirish = () => {
    qurilmaTiliniSaqla(BOSH_TIL)
    if (BOSH_TIL === TIL) return kirishga(true)
    window.location.hash = '#kirish'; window.location.reload()
  }
  if (!xodim && !kirish) return <Reklama onKirish={reklamadanKirish} />
  if (!xodim) {
    return (
      <>
        <SahifaNomi nom={t('Kirish')} />
        <PlatformaFon nurli toliq rasm={kirishFoni()} />
        {/* o'rnatilgan dasturda bosh sahifa (reklama) yo'q — dastur kirishdan boshlanadi */}
        {!dasturdami() && <button className="kirish-orqaga ikkinchi kichik" onClick={() => kirishga(false)}>← {t('Bosh sahifa')}</button>}
        <Kirish onKirdi={(x) => { setXodim(x); setSahifaXom('bosh'); meBrend().then(setXodim).catch(() => {}) }} />
      </>
    )
  }
  if (akademiyaga) {
    return (
      <>
        <PlatformaFon nurli />
        <p role="status" style={{ position: 'fixed', inset: 0, display: 'grid', placeItems: 'center', margin: 0, color: '#F5F2EE', fontSize: 18 }}>{t('Akademiya ochilmoqda…')}</p>
      </>
    )
  }

  const rahbar = xodim.rol === 'rahbar'
  // C-12: obuna tugagan — yangi zakaz ochiladigan tugmalar o'chiq (sababi sarlavhada); mavjud zakaz bilan ishlash ochiq
  const faqatKorish = xodim.salon_holati === 'faqat_korish'
  const YOPIQ_SABAB = t("Obuna muddati tugagan: yangi zakaz ochib bo'lmaydi")
  // Bo'limga o'tish. «kassa:zalog» ko'rinishida ichki bo'lim ham beriladi (ogohlantirish aynan kerakli joyni ochsin).
  // Eski nomlar ham qabul qilinadi: «dashbord» — bosh sahifa, «kalendar» — zakazlardagi bandlik
  // (backend «boshlash» ro'yxati shu nomlarni yuborishi mumkin).
  const setSahifa = (manzil) => {
    let [k, ich] = manzil.split(':')
    if (k === 'dashbord') k = 'bosh'
    if (k === 'yangi') { k = 'kassa'; ich = 'yangi' }  // «Yangi zakaz» endi Kassa ichida
    // «zakazlar:kechikkan» — ro'yxat shu filtr bilan; «bosh:tasdiq» — bosh sahifadagi shu tab (A-09)
    if (k === 'zakazlar') {
      const filtr = ich && !['royxat', 'bandlik'].includes(ich) ? ich : null
      setZakazFiltr((eski) => (filtr ? { holat: filtr, n: (eski?.n || 0) + 1 } : null))
      if (filtr) ich = 'royxat'
    }
    setQidiruv(null)  // (297) eski qidiruv natijasi keyingi o'tishda qolib ketmasin (telefonda Zakazlar odatdagi ro'yxati o'rniga chiqardi)
    // «katalog:bosh» / «katalog:mijozda» / «katalog:xizmatda» — Liboslar ro'yxati shu holat filtri bilan (xodim bosh sahifasi kartalari)
    if (k === 'katalog' && ['bosh', 'mijozda', 'xizmatda'].includes(ich)) { const holat = ich; setLibosFiltr((eski) => ({ holat, n: (eski?.n || 0) + 1 })); ich = 'liboslar' }
    else if (k === 'katalog') setLibosFiltr(null)
    if (k === 'hisobotlar' && ich === 'grafik') ich = 'pnl'  // B-14: «Grafik» bo'limi yo'q — 12 oylik grafik P&L ostida
    if (k === 'bosh') { const tab = ich; setBoshTab((eski) => (tab ? { tab, n: (eski?.n || 0) + 1 } : null)); ich = undefined }
    if (ich) {
      ({ zakazlar: setZakazlarBolim, katalog: setKatalogBolim, mijozlar: setMijozlarBolim, kassa: setKassaBolim,
        hisobotlar: setHisobotlarBolim, sozlamalar: setSozlamaBolim })[k]?.(ich)
    }
    if (k === 'kalendar') { k = 'zakazlar'; setZakazlarBolim('bandlik') }
    if (k === 'zakazlar') setZakazId(null)
    // Shisha uslubi (Ndiz): Kassa va Hisobotlar bo'limlari — sahifa tepasidagi ikonkali tablar; Sozlama bo'limlari — keng ekranda
    // chap panelda (Sozlamalar.jsx ro'yxati portal orqali), torroqda sahifaning o'zida
    setNavRejim(null)
    setAsosiyMenyu(false)
    setSahifaXom(k)
    setLibosQosh(false)  // Dashboard'dan «Libos qo'shish» belgisi faqat o'sha o'tishga tegishli
    setMenyu(false)
    window.scrollTo(0, 0)
  }
  // Zakaz kartasi ochiladi; «‹» bosilganda qaysi ichki bo'limdan (ro'yxat yoki bandlik) kelgan bo'lsa, o'shanga qaytadi
  const zakaz = (id) => { setZakazId(id); if (sahifa !== 'zakazlar') setZakazlarBolim('royxat'); setNavRejim(null); setSahifaXom('zakazlar'); window.scrollTo(0, 0) }
  // Kassa → «Libosni berish →»: karta ochilib, berish formasiga suriladi
  const zakazOch = (id, amal) => { setZakazAmal(amal ? { id, amal } : null); zakaz(id) }
  // Kalendar bo'sh katagi / mijoz kartasi → oldindan to'ldirilgan Yangi zakaz
  const yangiZakazga = (bosh) => { setYangiBosh((eski) => ({ ...bosh, n: (eski?.n || 0) + 1 })); setSahifa('kassa:yangi') }
  // Qo'ng'iroqcha bandi: «zakaz:12» — zakaz kartasi, aks holda bo'lim; ochilgan chegirma natijasi qayta chiqmaydi
  const xabargaOt = (manzil, x) => {
    // bir martalik xabarlar (chegirma natijasi, o'tkazma kelmadi, rad etilgan xarajat) ochilgach qayta chiqmaydi
    if (/^(chegirma|kelmadi|xarajat-rad|elon)-/.test(x?.kalit || '')) {
      const k = `${xodim?.id}:${x.kalit}`  // xodimniki: umumiy planshetda bitta xodim ochgan e'lon boshqalardan yo'qolmasin
      const yangi = [...korilgan.filter((e) => e !== k), k].slice(-50)
      setKorilgan(yangi)
      try { localStorage.setItem(KORILGAN, JSON.stringify(yangi)) } catch { /* saqlanmasa — keyingi safar yana ko'rinadi */ }
    }
    if (manzil === 'elon') setElon(x)  // platforma e'loni: bo'limga o'tmaydi — to'liq matni oynada
    else if (manzil.startsWith('zakaz:')) zakaz(Number(manzil.slice(6)))
    else setSahifa(manzil)
  }
  // Hisobotlar bo'limlari: [id, nomi, ikonka] — chap paneldagi Hisobotlar menyusi va telefondagi segment.
  // B-14: «Grafik» olib tashlandi (Dashboard grafigini takrorlardi; 12 oylik sof foyda grafigi — «Oylik foyda» ostida).
  // QA-07: nav nomi sahifa sarlavhasi bilan bir xil — «Oylik foyda»
  const HISOBOT_ROYXAT = [['hisobot', t('Umumiy hisobot'), 'hisobotlar'], ['pnl', t('Oylik foyda'), 'tarozi'], ['xarajat', t('Xarajatlar'), 'hamyon'],
    ['bonus', t('Sotuvchi bonusi'), 'sovga'], ['bank', t('Bank solishtirish'), 'bank']]
  const bolimlar = [
    ['bosh', t('Dashboard')], ['kassa', t('Kassa')], ['katalog', t('Liboslar')], ['zakazlar', t('Zakazlar')], ['mijozlar', t('Mijozlar')],
    ...(rahbar ? [['hisobotlar', t('Hisobotlar')], ['sozlamalar', t('Sozlama')]] : []),
  ]

  // Ichki bo'limlar — sahifa tepasidagi segment (barcha ekranlarda bir xil joyda). Sozlama o'z menyusiga ega.
  // Kassa (POS): smena amallari (ochish, chiqish, yopish) — smena panelida; bu yerda ish ekranlari
  // «Alohida kassir» rejimida sotuvchi pul bilan ishlamaydi — faqat zakaz oladi
  const pulOladi = !(xodim.rol === 'sotuvchi' && xodim.kassa_rejimi === 'kassir')
  const kassaRoyxat = [['yangi', t('Yangi zakaz'), 'yangi'], ...(pulOladi ? [['tolov', t("To'lov qabul"), 'kassa'], ['xarajat', t('Xarajat'), 'hamyon'],
    ['inkassatsiya', t('Inkassatsiya'), 'seyf'], ['zalog', t('Garovlar'), 'qalqon'], ['hisobot', t('Smena hisoboti'), 'hujjat']] : []),
    ...(rahbar ? [['olish', t('Pul olish'), 'hamyon'], ['tarix', t('Smenalar tarixi'), 'tarix']] : [])]
  const ichki = {
    zakazlar: { joriy: zakazlarBolim, tanla: (b) => { setZakazlarBolim(b); setZakazId(null) }, royxat: [['royxat', t("Ro'yxat")], ['bandlik', t('Bandlik kalendari')]] },
    katalog: { joriy: katalogBolim, tanla: setKatalogBolim, royxat: [['liboslar', t("Ro'yxat")], ['aksessuarlar', t('Aksessuarlar')], ['sanoq', t('Sanoq')], ...(rahbar ? [['xaridlar', t('Xaridlar')], ['yetkazib', t('Yetkazib beruvchilar')]] : [])] },
    mijozlar: { joriy: mijozlarBolim, tanla: setMijozlarBolim, royxat: [['mijozlar', t('Mijozlar')], ['salonchilar', t('Salonchilar')]] },
    kassa: { joriy: kassaBolim, tanla: setKassaBolim, royxat: kassaRoyxat },
    hisobotlar: { joriy: hisobotlarBolim, tanla: setHisobotlarBolim, royxat: HISOBOT_ROYXAT },
  }[sahifa]
  // Chap panelli ekranda (≥700) ko'p bo'limli sahifalarning ichki bo'limlari Sozlama kabi chap panelda (foydalanuvchi so'rovi,
  // 2026-11-10; planshetda ham — 2026-12-05): Kassa, Hisobotlar, Liboslar. Zakazlar va Mijozlar (2 tadan) — tepada tab: sotuvchi
  // ular orasida bir bosishda o'tadi. «‹ Asosiy» — asosiy menyu (asosiyMenyu); boshqa bo'limga o'tilganda yana avvalgidek.
  // Telefonda — tepadagi tablar.
  const LIBOS_IKON = { liboslar: 'katalog', aksessuarlar: 'yorliq', sanoq: 'bajarildi', xaridlar: 'hamyon', yetkazib: 'bino' }
  const yonBolimlar = yonPanel ? {
    kassa: { nomi: t('Kassa'), royxat: kassaRoyxat, joriy: kassaBolim, tanla: setKassaBolim },
    ...(rahbar ? { hisobotlar: { nomi: t('Hisobotlar'), royxat: HISOBOT_ROYXAT, joriy: hisobotlarBolim, tanla: setHisobotlarBolim } } : {}),
    katalog: { nomi: t('Liboslar'), royxat: ichki?.royxat.map(([id, nomi]) => [id, nomi, LIBOS_IKON[id]]), joriy: katalogBolim, tanla: setKatalogBolim },
  }[sahifa] || null : null
  // bitta bo'lim (masalan, kassir rejimidagi sotuvchi) — chap menyu kerak emas, tepada ham tab chiqmaydi
  const yonda = yonBolimlar?.royxat?.length > 1 ? yonBolimlar : null
  // «‹ Asosiy» bosilganda chap panelda asosiy menyu; tepadagi tablar baribir chiqmaydi (eski ko'rinish aralashmasin) —
  // asosiy menyudagi shu bo'lim (masalan, Liboslar) qayta bosilsa, ro'yxat qaytadi (Sozlama bilan bir xil)
  const navTekis = yonda && !menyu && !asosiyMenyu ? yonda : null
  // Sozlama menyusi chap panelda (rahbar, chap panelli ekran)
  const sozlamaYonda = sahifa === 'sozlamalar' && rahbar && yonPanel
  // Bo'lim menyusi chap panelda (≥700) — Sozlama sahifasidagi ro'yxat ustuni va ☰ menyu shunda chiqmaydi, mazmun butun enda
  // («‹ Asosiy» bosilganda ham): CSS `.ilova[data-yon]`
  const yonBolim = Boolean(yonda || sozlamaYonda)
  // Bo'lim tablari chap panelda bo'lsa (≥700) bo'limning asosiy tugmasi (BoshAmal: «Libos qo'shish», eksport…) alohida qator
  // egallamaydi — sarlavha ostidagi xulosa qatorining o'ng chetida turadi (egasi, 2026-12-05: «Hali ham kamchiliklar bor» —
  // tugma o'z qatorida yolg'iz turardi). Telefonda va tablari tepada qolgan sahifalarda — avvalgidek tablar qatorida
  const amalTepada = Boolean(yonda)
  // Telefon «Profil» sahifasi (maket): pastki panelda yo'q bo'limlar shu yerdan ochiladi — ular ochiq turganda ham «Profil» belgilanadi
  const profilBolimlari = bolimlar.filter(([k]) => k !== 'bosh' && k !== 'zakazlar' && !(k === 'kassa' && pulOladi) && !(k === 'mijozlar' && !pulOladi))
  const profilda = sahifa === 'profil' || profilBolimlari.some(([k]) => k === sahifa)
  const tabBar = [['bosh', t('Bosh')], ['zakazlar', t('Zakazlar')], pulOladi ? ['kassa', t('Kassa')] : ['mijozlar', t('Mijozlar')]]
  // Qo'ng'iroqcha ro'yxati: har biri bosilganda aynan kerakli bo'limni ochadi
  const tk = xabarD?.tasdiq_kutmoqda, og = xabarD?.ogohlantirishlar
  // Rahbarga — dashbord ma'lumotidan; sotuvchi/kassirga — /bildirishnomalar/ (R2)
  const xodimXabarlari = (xodimXabar?.xabarlar || []).filter((x) => !korilgan.includes(`${xodim?.id}:${x.kalit}`) && !korilgan.includes(x.kalit)).map((x) => ({
    kalit: x.kalit, matn: x.matn, soni: x.soni, rasm: x.rasm,
    tur: { elon: 'elon', chegirma_tasdiq: 'ok', chegirma_rad: 'qarz', otkazma_kelmadi: 'qarz', xarajat_rad: 'qarz', kechikkan: 'qarz', qarzdor: 'qarz' }[x.tur] || 'vaqt',
    bolim: x.tur === 'elon' ? 'elon' : x.zakaz_id ? `zakaz:${x.zakaz_id}` : {
      topshiriq: 'kassa', xarajat_rad: 'kassa:xarajat', olib: 'bosh:olib', qaytar: 'bosh:qaytar', kechikkan: 'zakazlar:kechikkan',
      qarzdor: 'bosh:qarz', oy_yopiladi: 'hisobotlar:pnl' }[x.tur] || 'bosh:eslatma',
  }))
  // Rahbarga: avval qarorlar, keyin bugungi ishlar (umumiy manba — /bildirishnomalar/), oxirida ogohlantirishlar
  const xabarlar = !rahbar ? xodimXabarlari : !xabarD ? xodimXabarlari : [
    tk.otkazmalar > 0 && { matn: tn(tk.otkazmalar, "{n} ta o'tkazma: hisobingizga kelganini tasdiqlang"), soni: tk.otkazmalar, bolim: 'kassa:tolov', tur: 'vaqt' },
    og.kutayotgan_qurilmalar > 0 && { matn: tn(og.kutayotgan_qurilmalar, '{n} ta yangi qurilma ruxsat kutmoqda'), soni: og.kutayotgan_qurilmalar, bolim: 'sozlamalar:qurilmalar', tur: 'vaqt' },
    ...xodimXabarlari,
    // «Kechikish jarimasi o'chirilgan» eslatmasi yo'q (egasi, 2026-12-05): jarima ataylab o'chiq; kechikkan qaytarishning o'zi
    // yuqoridagi xodimXabarlari'da, jarima izohi qaytarish oynasida
    kassaFarqiXabari(xabarD.nazorat),
    og.tannarxsiz_liboslar > 0 && { matn: tn(og.tannarxsiz_liboslar, "{n} ta libosning tannarxi kiritilmagan — foyda haqiqatdagidan yuqori ko'rinadi"), soni: 1, bolim: 'katalog', tur: 'vaqt' },
    og.saqlanayotgan_zaloglar > 0 && { matn: tn(og.saqlanayotgan_zaloglar, '{n} ta hujjat/tillo garov saqlanmoqda'), soni: 1, bolim: 'kassa:zalog', tur: 'yopildi' },
    og.tugayotgan_promokodlar > 0 && { matn: tn(og.tugayotgan_promokodlar, '{n} ta promokod muddati 7 kun ichida tugaydi'), soni: 1, bolim: 'sozlamalar:promokod', tur: 'yopildi' },
    og.filialsiz_yozuvlar > 0 && { matn: tn(og.filialsiz_yozuvlar, "{n} ta libos, dona yoki zakaz filialga biriktirilmagan — sotuvchilar ularni ko'rmaydi"), soni: 1, bolim: 'sozlamalar:filiallar', tur: 'qarz' },
    og.filialsiz_xodimlar > 0 && { matn: tn(og.filialsiz_xodimlar, "{n} xodim filialga biriktirilmagan — u filial ishlarini ko'rmaydi va Telegram eslatmalarini olmaydi"), soni: 1, bolim: 'sozlamalar:xodimlar', tur: 'qarz' },
    og.telegramsiz_xodimlar > 0 && { matn: tn(og.telegramsiz_xodimlar, '{n} xodim Telegramni ulamagan — xabarlar ularga bormaydi'), soni: 1, bolim: 'sozlamalar:xodimlar', tur: 'yopildi' },
  ].filter(Boolean)
  const hozir = new Date()
  const soat = hozir.getHours()
  const salom = soat < 11 ? t('Xayrli tong') : soat < 18 ? t('Xayrli kun') : t('Xayrli kech')
  // Xodim bosh sahifasida vaqtga qarab salom; rahbar Dashboard'ida — «Assalomu alaykum» (egasining maketi, 2026-12-02)
  // Bo'lim boshi kanvasdagidek (foydalanuvchi: «har bo'limda har xil, kanvas bilan ishlanmagan»): sarlavha — ochiq tabning nomi,
  // ostida bir qatorli xulosa. `null` xulosa — sahifaning o'zi hisoblab qo'yadi (BoshXulosa: zakaz va libos sonlari).
  // Telefon (maket): Kassa ichki ekranlarining o'z sarlavhasi va izohi
  const KASSA_TELEFON = {
    tolov: [t("To'lov qabul qilish"), t("Ijara to'lovini qabul qilish")], xarajat: [t('Xarajat'), t('Salon xarajatini kiritish')],
    inkassatsiya: [t('Pul topshirish'), t("Kassadan pul topshirish yoki kassaga qo'shish")], zalog: [t('Garovlar'), t('Zakazlar uchun olingan garovlar')],
    hisobot: [t('Smena hisoboti'), t("Joriy smena bo'yicha qisqa hisobot")], tarix: [t('Smenalar tarixi'), t('Smenalar yakuni va farqlar')],
    olish: [t('Pul olish'), t("Kassada yig'ilgan pulni olish va hisoboti")],
    yangi: [t('Yangi zakaz'), t('Yangi ijara zakazini yaratish')],  // pastki panelda «Zakazlar» belgilanadi (maket)
  }
  const BOSH = {
    'zakazlar:royxat': [t('Zakazlar'), null],
    'zakazlar:bandlik': [t('Bandlik kalendari'), t('Qaysi libos qachon band — bir qarashda')],
    'katalog:liboslar': [t('Liboslar'), null],
    'katalog:aksessuarlar': [t('Aksessuarlar'), t("Fata, toj, taqinchoq — har dona o'z yorlig'i bilan hisobda")],
    'katalog:sanoq': [t("Libos sanog'i"), t("Javondagini belgilang — yo'qolgan yoki zakazsiz berilgan buyum shu yerda ko'rinadi")],
    'katalog:xaridlar': [t('Xaridlar'), t("Bir narxga olingan liboslar to'plami — qancha to'landi, qanchasi qaytdi")],
    'katalog:yetkazib': [t('Yetkazib beruvchilar'), t('Libos va aksessuar kimdan olingan, kimga qancha qarz qoldi')],
    'mijozlar:mijozlar': [t('Mijozlar'), t("Kim qachon to'y qiladi, kimda qoldiq yoki qarz bor")],
    'mijozlar:salonchilar': [t('Salonchilar'), t('Mijoz olib keladigan makiyaj ustalari va salonlar')],
    'hisobotlar:hisobot': [t('Umumiy hisobot'), t("Egasining savollari: qaysi libos o'zini oqladi, xodimlar qanday ishladi, kim qarzdor")],
    'hisobotlar:pnl': [t('Oylik foyda'), t('Kassa usuli: pul kirgan kuni — tushum, qaytarilgan pul — qaytarilgan kuni ayiriladi')],
    'hisobotlar:xarajat': [t('Xarajatlar'), t("Pul qayerga ketdi — moddalar bo'yicha")],
    'hisobotlar:bonus': [t('Sotuvchi bonusi'), t('Sotuvchilarga zakazlardan hisoblangan foizli mukofot')],
    'hisobotlar:bank': [t('Bank solishtirish'), t("Bankka tushgan pul tizimdagi to'lovlar bilan solishtiriladi")],
    // Kassa tablari (kanvas KassaBolimShisha): sarlavha «Kassa», ostida tab nima uchunligi
    'kassa:uy': [t('Kassa'), t('Salon kassa va smena boshqaruvi')],
    'kassa:xarajat': [t('Kassa'), t('Xarajat — kassadan chiqqan pul, modda va izoh bilan')],
    'kassa:inkassatsiya': [t('Kassa'), t('Pul topshirish — kassadagi naqdni rahbarga yoki keyingi kassirga')],
    'kassa:zalog': [t('Kassa'), t('Saqlanayotgan garovlar — smena yopilishidan oldin seyf bilan solishtiring')],
    'kassa:hisobot': [t('Kassa'), t('Smena hisoboti — naqd pul qayerdan keldi va qayerga ketdi')],
    'kassa:olish': [t('Kassa'), t("Pul olish — oxirgi olishdan keyin yig'ilgan pul va uning hisoboti")],
    'kassa:tarix': [t('Kassa'), t('Smenalar tarixi — har smenaning yakuni, farqlar va tuzatishlar')],
    sozlamalar: [t('Sozlama'), t('Salon qoidalari bir marta sozlanadi — kassa, zakaz va hisobotlar shunga amal qiladi')],
  }
  const bosh2 = BOSH[ichki && !(sahifa === 'zakazlar' && zakazId) ? `${sahifa}:${ichki.joriy}` : sahifa]
  const panelNomi = sahifa === 'bosh'
    ? (rahbar ? <>{t('Assalomu alaykum, {ism}!', { ism: xodimIsmi(xodim.ism) })} <span className="salom-qol" aria-hidden="true">👋</span></> : <><span className="salom-birinchi">{salom},</span> {xodimIsmi(xodim.ism)}</>)
    : bosh2?.[0] || Object.fromEntries(bolimlar)[sahifa]
  const panelXulosa = bosh2?.[1] || null
  // Rahbar Dashboard'ida: salom va bir qator izoh (egasining maketi, 2026-12-02); «Yangi zakaz» tugmasi yo'q (2026-11-09) —
  // yangi zakaz «Tezkor amallar» va Kassa orqali ochiladi
  const panelIzoh = sahifa === 'bosh'
    ? (rahbar ? t('Salon biznesining bugungi holati') : null)
    : sahifa === 'kassa' && !bosh2 ? kassaRoyxat.find(([id]) => id === kassaBolim)?.[1] || null : null
  // «Salonni sozlash» — qo'ng'iroqcha menyusining tepasida ixcham: progress va qolgan qadamlar (bosh sahifada emas)
  const sozlash = rahbar && bosh?.korsatilsin && bosh.qadamlar ? {
    bajarilgan: bosh.qadamlar.filter((q) => q.bajarildi).length, jami: bosh.qadamlar.length,
    qolgan: bosh.qadamlar.filter((q) => !q.bajarildi), onQadam: setSahifa, onYashir: () => boshlashYop().then(setBosh),
  } : null
  const chiqish = () => { saqlangan.chiqish(); vitrinaYop(); if (tilBoshqami()) return; setKirish(true); setXodim(null) }
  const rolNomi = rahbar ? t('Rahbar') : xodim.rol === 'kassir' ? t('Kassir') : t('Sotuvchi')
  // Profil rasmi: yangi manzil xodim holatiga va oflayn nusxaga yoziladi (shapka va kirish ekrani shu zahoti yangilanadi)
  const rasmniYangila = (r) => { const x = { ...xodim, rasm: r.rasm }; setXodim(x); saqlangan.xodimSaqla(x) }
  const rasmYukla = (f) => profilRasmYukla(f).then(rasmniYangila).catch((e) => { throw new Error(xatoMatni(e)) })
  const rasmOchir = () => profilRasmOchir().then(rasmniYangila).catch((e) => { throw new Error(xatoMatni(e)) })
  // Rahbar o'z ismini profil menyusidan o'zgartiradi (egasi, 2026-12-28); Sozlama → Xodimlar'da o'zini o'zgartirsa ham —
  // shapka, profil va oflayn nusxa shu zahoti yangi ism bilan (avval ilovaga qayta kirguncha eski ism turardi)
  const ismniYangila = (ism) => { const x = { ...xodim, ism }; setXodim(x); saqlangan.xodimSaqla(x) }
  const ismOzgartir = rahbar ? (ism) => xodimOzgartir(xodim.id, { ism }).then((r) => ismniYangila(r?.ism || ism))
    .catch((e) => { throw new Error(xatoMatni(e)) }) : undefined

  const vitrinaOchiq = !!(vitrina?.liboslar?.length && vitrina.egasi === xodim.id)

  return (
    <>
    <div className="ilova" inert={vitrinaOchiq || undefined} data-nav={navRejim || undefined} data-yon={yonBolim ? 'bolim' : undefined}>
      {/* Klaviatura va ekran o'quvchi: menyuni har safar bosib o'tmasdan mazmunga o'tish (WCAG 2.4.1) */}
      <a className="mazmunga-otish" href="#asosiy-mazmun" onClick={(e) => { e.preventDefault(); document.getElementById('asosiy-mazmun')?.focus() }}>{t("Asosiy mazmunga o'tish")}</a>
      <SahifaNomi nom={sahifa === 'bosh' ? (rahbar ? t('Dashboard') : t('Bosh sahifa')) : sahifa === 'profil' ? t('Profil') : (typeof panelNomi === 'string' ? panelNomi : Object.fromEntries(bolimlar)[sahifa])} />
      <PlatformaFon nurli />
      <Shapka ochiq={menyu} onMenyu={() => setMenyu(!menyu)} tugmaJoy={setShapkaTugmaJoy}>
        {/* Telefon shapkasi; keng ekranda xodim chap panel pastida */}
        {/* Telefon: belgi bosilsa — xodim menyusi (profil rasmi va «Chiqish»), kompyuterdagi bilan bir xil */}
        <XodimMenyu xodim={xodim} rol={rolNomi} onChiqish={chiqish} onRasm={rasmYukla} onRasmOchir={rasmOchir} onIsm={ismOzgartir} ixcham
          onKassa={() => setSahifa('kassa:hisobot')}
          filialBolimi={sahifa === 'bosh' && rahbar} />
      </Shapka>
      {faqatKorish && (
        <p className="ogohlantirish obuna-banner" role="status">{t("Obuna muddati tugagan: yangi zakaz, katalog va sozlamalar yopiq. Boshlangan zakazlarni yakunlash mumkin — to'lov, berish, qaytarish va smena ishlaydi.")}</p>
      )}
      {xodim.obuna_qolgan_kun != null && rahbar && (
        <p className="ogohlantirish obuna-banner">
          {xodim.obuna_qolgan_kun === 0 ? t('Obuna muddati bugun tugaydi.') : tn(xodim.obuna_qolgan_kun, 'Obuna muddati {n} kundan keyin tugaydi.')} {t('Salon uzilishsiz ishlashi uchun obunani uzaytiring.')}
        </p>
      )}
      {!onlayn && <p className="ogohlantirish obuna-banner" role="status">{t("Internet yo'q: faqat ko'rish rejimi. Kiritilganlar sahifada qoladi — aloqa tiklangach davom eting.")}</p>}
      {/* C-14: aloqa uzilsa joriy sahifa olib tashlanmaydi (forma holati yo'qolmasin) — saqlangan ma'lumot ustida chiqadi */}
      <BoshJoyi.Provider value={boshJoyi}>
      <main id="asosiy-mazmun" tabIndex={-1}>
        <UstkiPanel ikon={(sahifa === 'kassa' && kassaRoyxat.find(([id]) => id === kassaBolim)?.[2]) || { bosh: 'hisobotlar', zakazlar: 'kalendar' }[sahifa] || sahifa}
          telefonNomi={sahifa === 'bosh' && rahbar ? [t('Assalomu alaykum, {ism}!', { ism: xodimIsmi(xodim.ism) }), t('Salon biznesining bugungi holati')] : sahifa === 'kassa' ? KASSA_TELEFON[kassaBolim] || null : null}
          sarlavha={panelNomi} izoh={panelIzoh} xulosa={panelXulosa} xulosaRef={setXulosaJoy} xodim={xodim} rahbar={rahbar} xabarlar={xabarlar} sozlash={sozlash}
          qarorSoni={rahbar ? tk : null} onQarorOzgardi={() => dashbordSalon().then(setXabarD).catch(() => {})}
          onBolim={xabargaOt} onChiqish={chiqish} onRasm={rasmYukla} onRasmOchir={rasmOchir} onIsm={ismOzgartir} onKassa={() => setSahifa('kassa:hisobot')}
          onQidir={(q) => { setSahifa('zakazlar'); setZakazlarBolim('royxat'); setQidiruv({ q, n: Date.now() }) }}
          dashbord={sahifa === 'bosh' && rahbar} shapkaJoy={shapkaTugmaJoy}
          onOrqaga={profilBolimlari.some(([k]) => k === sahifa) ? () => setSahifa('profil') : null}
          amal={<><div className="ustki-nom-amal" ref={setNomAmalJoy} />{amalTepada && <div className="bolim-amal" ref={setAmalJoy} />}</>}
          asbob={<div className="ustki-asbob" ref={setAsbobJoy} />} qidirJoy={<div className="ustki-qidir-joy" ref={setQidirJoy} />} />
        {!onlayn && <section className="oflayn-qatlam" aria-label={t("Saqlangan ma'lumot")}><Oflayn /></section>}
        {/* Kanvas: tablar chapda, bo'limning asosiy tugmasi o'ngda (sahifa BoshAmal bilan qo'yadi) */}
        <div className="bolim-qator">
          {ichki && ichki.royxat.length > 1 && !(sahifa === 'zakazlar' && zakazId) && (
            <div className={`ichki-segment${yonda ? ' faqat-telefon' : ''}`} role="tablist" ref={segmentRef}>
              {ichki.royxat.map(([id, nomi, ikon]) => (
                <button key={id} type="button" role="tab" aria-selected={ichki.joriy === id} className={ichki.joriy === id ? 'faol' : ''}
                  onClick={() => ichki.tanla(id)}>{ikon && <NavIkona nom={ikon} />}{nomi}</button>
              ))}
            </div>
          )}
          {!amalTepada && <div className="bolim-amal" ref={setAmalJoy} />}
        </div>
        {sahifa === 'zakazlar' && zakazlarBolim === 'bandlik' && !zakazId && (
          <BoshAmal><button type="button" className="bosh-tugma" disabled={faqatKorish} title={faqatKorish ? YOPIQ_SABAB : undefined}
            onClick={() => yangiZakazga()}><NavIkona nom="qosh" className="tugma-ikon" />{t('Yangi zakaz')}</button></BoshAmal>
        )}
        {/* Filial almashganda sahifa ma'lumoti (kassa, filtrlar) yangi filial bo'yicha qayta yuklanadi */}
        <Fragment key={filialKalit}>
        {sahifa === 'bosh' && (
          <BoshEkran key={boshTab?.n} rahbar={rahbar} pulOladi={pulOladi} onZakaz={zakaz} onKassa={() => setSahifa('kassa')} tab={boshTab} yangiYopiq={faqatKorish ? YOPIQ_SABAB : null}
            yuqori={rahbar ? (orta) => <Dashbord orta={orta} onZakaz={zakaz}
              onBolim={(b) => { if (b === 'libos:qosh') { setSahifa('katalog:liboslar'); setLibosQosh(true) } else setSahifa(b) }} /> : null} tasdiqSoni={tk} onBolim={setSahifa} />
        )}
        {sahifa === 'zakazlar' && (zakazlarBolim === 'bandlik' && !zakazId
          ? <Kalendar onZakaz={zakaz} onYangi={faqatKorish ? undefined : yangiZakazga} />
          : <Zakazlar key={`${qidiruv?.n}-${zakazFiltr?.n}`} tanlangan={zakazId} onTanla={setZakazId} onYangi={() => setSahifa('yangi')}
            yangiYopiq={faqatKorish ? YOPIQ_SABAB : null} onBandlik={() => setZakazlarBolim('bandlik')}
            amal={zakazAmal?.id === zakazId ? zakazAmal.amal : null}
            onKassa={() => setSahifa('kassa')} boshQ={zakazFiltr ? undefined : qidiruv?.q} boshHolat={zakazFiltr?.holat} />)}
        {sahifa === 'profil' && (
          // (296) Profil — «sozlamalar» ko'rinishi: profil kartasi, bo'limlar, ilova (til, Akademiya, yordam), chiqish
          <XodimMenyu sahifa xodim={xodim} ism={xodimIsmi(xodim.ism)} rol={rolNomi} onChiqish={chiqish} onRasm={rasmYukla} onRasmOchir={rasmOchir} onIsm={ismOzgartir}
            onKassa={() => setSahifa('kassa:hisobot')} qoshimcha={<FilialTanlov rahbar={false} />}>
            {profilBolimlari.map(([k, nom]) => (
              <button key={k} type="button" className="profil-qator" onClick={() => setSahifa(k)}>
                <span className="pq-belgi"><NavIkona nom={k} /></span><span className="pq-nom">{nom}</span><NavIkona nom="ong" className="nav-ikon pq-ong" />
              </button>
            ))}
          </XodimMenyu>
        )}
        {sahifa === 'mijozlar' && <Mijozlar rahbar={rahbar} onZakaz={zakaz} bolim={mijozlarBolim} onYangiZakaz={faqatKorish ? undefined : (mijoz) => yangiZakazga({ mijoz })} />}
        {sahifa === 'katalog' && <Katalog key={libosFiltr?.n} rahbar={rahbar} bolim={katalogBolim} boshHolat={libosFiltr?.holat} onZakaz={zakaz} yangiOch={libosQosh} onYangiYopildi={setLibosQosh} />}
        {sahifa === 'kassa' && (
          <Kassa rahbar={rahbar} bolim={kassaBolim} onBolim={setKassaBolim} tolovZakaz={tolovZakaz} onZakaz={zakazOch} onSahifa={setSahifa}
            yangiYopiq={faqatKorish ? YOPIQ_SABAB : null}
            yangiZakaz={faqatKorish
              // Zakazlar sahifasidagi kabi: obuna tugaganda forma ochilmaydi (avval Kassa → «Yangi zakaz» uni ochib,
              // xodim hammasini to'ldirgach saqlashda rad etilardi)
              ? <section className="blok pos-bosh"><p className="malumot">{YOPIQ_SABAB}</p></section>
              : <YangiZakaz onTayyor={zakaz} boshlangich={yangiBosh}
                  onTolov={(id) => { setTolovZakaz({ id, n: Date.now() }); setKassaBolim('tolov'); window.scrollTo(0, 0) }} />} />
        )}
        {sahifa === 'hisobotlar' && rahbar && <Hisobotlar bolim={hisobotlarBolim} onZakaz={zakaz} onBolim={setSahifa} />}
        {sahifa === 'sozlamalar' && rahbar && <Sozlamalar menId={xodim.id} onMenIsm={ismniYangila} bolim={sozlamaBolim} onBolim={(b) => setSahifa(`sozlamalar:${b}`)} />}
        </Fragment>
      </main>
      {/* Telefon: pastki panel — eng ko'p ishlatiladigan bo'limlar, qolgani «Ko'proq» menyusida */}
      {/* Telefon pastki paneli (maket): Bosh, Zakazlar, Kassa, Profil. «Yangi zakaz» — Zakazlar sahifasidagi katta tugma va
          Kassa bo'limi; qolgan bo'limlar (Liboslar, Mijozlar, Hisobotlar, Sozlama) — «Profil» ochadigan menyuda */}
      <nav className="tab-bar" aria-label={t("Asosiy bo'limlar")}>
        {tabBar.map(([k, nom]) => k === 'kassa' ? (
          <button key={k} type="button" className={sahifa === 'kassa' && kassaBolim !== 'yangi' ? 'faol' : ''}
            onClick={() => setSahifa('kassa:uy')}><NavIkona nom={k} /><span>{nom}</span></button>
        ) : (
          <button key={k} type="button" className={sahifa === k || (k === 'zakazlar' && sahifa === 'kassa' && kassaBolim === 'yangi') ? 'faol' : ''} onClick={() => setSahifa(k)}>
            <NavIkona nom={k} /><span>{nom}</span></button>
        ))}
        <button type="button" className={profilda ? 'faol' : ''} onClick={() => setSahifa('profil')}><NavIkona nom="profil" /><span>{t('Profil')}</span></button>
      </nav>
      {uxlayapti && (
        <DavomOynasi muddat={uxlayapti} onDavom={() => faollikRef.current?.()} onChiqish={() => { setUxlayapti(null); chiqish() }} />
      )}
      {menyu && <div className="menyu-parda" onClick={() => setMenyu(false)} />}
      {/* Chap panel (planshet va kompyuter) / telefonda chapdan chiqadigan menyu — doim bir xil asosiy bo'limlar */}
      <nav className={`pastki ${menyu ? 'ochiq' : ''}`} aria-label={t("Bo'limlar")}>
        {/* chap panel pastidagi tilla nur tasmasi — faqat bezak (egasining maketi, 2026-12-03: «shu effekt menga yoqdi»,
            keyin «tilla tasma barcha sahifalarda»); planshet va kompyuterda, telefon menyusida CSS yashiradi */}
        <svg className="nav-tolqin" viewBox="0 0 200 220" preserveAspectRatio="none" aria-hidden="true" focusable="false">
          <defs>
            <linearGradient id="nav-tolqin-ip" x1="0" y1="0" x2="1" y2="0">
              <stop offset="0" stopColor="var(--tilla)" stopOpacity="0" />
              <stop offset=".3" stopColor="var(--tilla)" stopOpacity=".45" />
              <stop offset=".7" stopColor="#FFE2B0" stopOpacity=".95" />
              <stop offset="1" stopColor="var(--tilla)" stopOpacity="0" />
            </linearGradient>
            <linearGradient id="nav-tolqin-tasma" x1="0" y1="1" x2="1" y2="0">
              <stop offset="0" stopColor="var(--tilla)" stopOpacity="0" />
              <stop offset=".55" stopColor="var(--tilla)" stopOpacity=".16" />
              <stop offset="1" stopColor="var(--tilla)" stopOpacity="0" />
            </linearGradient>
          </defs>
          <path className="tasma" d="M-10 190C40 185 80 150 115 118C150 86 175 62 210 52L210 80C185 88 165 110 130 135C95 160 50 196-10 205Z" />
          <path className="nur" d="M-10 190C40 185 80 150 115 118C150 86 175 62 210 52" />
          <path className="ip" d="M-10 190C40 185 80 150 115 118C150 86 175 62 210 52" />
          <path className="ip ikkinchi" d="M-10 205C50 196 95 160 130 135C165 110 185 88 210 80" />
        </svg>
        <div className={`nav-brend${brendNomi ? ' nav-brend-salon' : ''}`}>
          <BrendBelgi />
          <span className="nav-brend-matn"><b>{brendNomi || 'LIBOSA'}</b></span>{/* salon nomi bu yerda ortiqcha (foydalanuvchi) — xodim menyusida bor */}
        </div>
        {navTekis ? (
          <div className="nav-asosiy nav-sozlama">
            <button type="button" className="nav-orqaga" onClick={() => setAsosiyMenyu(true)}>
              <NavIkona nom="chap" /><span className="nav-nom">{t('Asosiy')}</span>
            </button>
            {/* bo'lim nomi («Kassa», «Hisobotlar»…) yozilmaydi — egasi, 2026-12-03: «boshqa bo'limlardan ham ol nomni»;
                tepadagi tablar o'rnida — vertikal tablar (sahifa mazmunini almashtiradi) */}
            <div className="nav-tablar" role="tablist" aria-orientation="vertical" aria-label={t("{nom} bo'limlari", { nom: navTekis.nomi })}>
              {navTekis.royxat.map(([id, nomi, ikon]) => (
                <button key={id} type="button" role="tab" aria-selected={navTekis.joriy === id} className={navTekis.joriy === id ? 'faol' : undefined}
                  disabled={faqatKorish && id === 'yangi'} title={faqatKorish && id === 'yangi' ? YOPIQ_SABAB : undefined}
                  onClick={() => { navTekis.tanla(id); window.scrollTo(0, 0) }}>
                  <NavIkona nom={ikon || 'doira'} /><span className="nav-nom">{bogin(nomi)}</span>
                </button>
              ))}
            </div>
          </div>
        ) : sozlamaYonda && !menyu && !asosiyMenyu ? (
          <div className="nav-asosiy nav-sozlama">
            {/* Sozlama ikki bosqichli (egasi, 2026-12-03): umumiy ko'rinishda — «‹ Asosiy» va guruhlar; guruh ochilganda
                «‹ Asosiy» o'rnida Sozlamalar'ning «‹ Sozlama» tugmasi turadi (ikki qaytish tugmasi ustma-ust chiqmasin) */}
            {sozlamaBolim === 'bosh' && (
              <button type="button" className="nav-orqaga" onClick={() => setAsosiyMenyu(true)}>
                <NavIkona nom="chap" /><span className="nav-nom">{t('Asosiy')}</span>
              </button>
            )}
            {/* Sozlamalar.jsx shu yerga o'z ro'yxatini chizadi (guruhlar yoki ochiq guruh bo'limlari, e'tibor nuqtalari bilan) */}
            <div className="nav-sozlama-joy" ref={setSozlamaYonJoy} />
          </div>
        ) : (
        <div className="nav-asosiy">
            {bolimlar.map(([k, nom]) => (
              <button key={k} type="button" aria-label={nom}
                className={[sahifa === k && 'faol', tabBar.some(([x]) => x === k) && 'tabda'].filter(Boolean).join(' ') || undefined}
                aria-current={sahifa === k ? 'page' : undefined} onClick={() => setSahifa(k === 'kassa' && pulOladi && sahifa !== 'kassa' ? 'kassa:tolov' : k)}>{/* Kassa ichidan («‹ Asosiy» dan keyin) bosilsa ochiq bo'lim o'zgarmaydi */}
                <NavIkona nom={k} /><span className="nav-nom">{nom}</span>
              </button>
            ))}
          </div>
        )}
        {/* Chap panel pasti. Kompyuterda (≥1200) faqat «Chiqish» — xodim belgisi va menyusi yuqori panelda.
            Planshetda (700–1199) xodim belgisi va ismi — menyusi panel yonida ochiladi (egasi, 2026-12-03: «Adminni chap panel
            pastiga tushir»); yuqori qatordagi belgi u yerda yashirin. Qaysi biri ko'rinishini CSS hal qiladi */}
        <div className="yon-past">
          <XodimMenyu xodim={xodim} rol={rolNomi} onChiqish={chiqish} onRasm={rasmYukla} onRasmOchir={rasmOchir} onIsm={ismOzgartir} yon
            onKassa={() => setSahifa('kassa:hisobot')} />
          <XodimMenyu xodim={xodim} rol={rolNomi} onChiqish={chiqish} onRasm={rasmYukla} onRasmOchir={rasmOchir} onIsm={ismOzgartir} panel
            onKassa={() => setSahifa('kassa:hisobot')}
            filialBolimi={sahifa === 'bosh' && rahbar} />
        </div>
      </nav>
      {elon && (
        <Oyna sarlavha={t('Libosa yangiligi')} onYop={() => setElon(null)}>
          {elon.rasm && <img className="elon-rasm" src={mediaManzil(elon.rasm)} alt="" />}
          <p className="elon-matn">{elon.matn}</p>
          <button type="button" onClick={() => setElon(null)}>{t('Tushunarli')}</button>
        </Oyna>
      )}
      </BoshJoyi.Provider>
    </div>
    {vitrinaOchiq && <Vitrina liboslar={vitrina.liboslar} onChiqish={vitrinaYop} />}
    </>
  )
}

// C-23: harakatsizlikdan oldin — «Chiqish» (darhol) yoki «Ha, davom etaman» (fokus shunda), jonli sanoq bilan.
// C-13: qoralama endi xodimga bog'langan (boshqa xodimga ochilmaydi); nima saqlanishi aniq aytiladi.
// Brauzer tabi nomi ochiq bo'limga mos (WCAG 2.4.2): bir nechta tab ochilganda va ekran o'quvchida farqlanadi
function SahifaNomi({ nom }) {
  useEffect(() => {
    const asl = document.title
    if (nom) document.title = `${nom} — Libosa`
    return () => { document.title = asl }
  }, [nom])
  return null
}

function DavomOynasi({ muddat, onDavom, onChiqish }) {
  const [hozir, setHozir] = useState(() => Date.now())
  useEffect(() => {
    const taymer = setInterval(() => setHozir(Date.now()), 1000)
    return () => clearInterval(taymer)
  }, [])
  const soniya = Math.max(0, Math.ceil((muddat - hozir) / 1000))
  return (
    <Tasdiq sarlavha={t('Davom etyapsizmi?')} tugma={t('Ha, davom etaman')} xavfli={false} fokus="tasdiq"
      bekorMatn={t('Chiqish')} onBekor={onChiqish} onYop={onDavom} onTasdiq={onDavom}
      matn={<>{belgili(tn(soniya, '*{n} soniyadan* keyin xavfsizlik uchun tizimdan chiqiladi.'), 'b')} {t('Boshlangan yangi zakazning sanasi va mijozi siz uchun saqlanadi — qayta kirganingizda davom etasiz, libosni qayta tanlaysiz.')}</>} />
  )
}
