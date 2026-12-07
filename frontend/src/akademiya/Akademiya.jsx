import { useCallback, useEffect, useRef, useState } from 'react'
import { t } from '../lugat'
import { akademiyaKirish, akademiyaMehmon, saqlangan, xatoMatni } from '../api'
import DarsPaneli from './DarsPaneli.jsx'
import Kino from './Kino.jsx'
import Muqova from './Muqova.jsx'
import './akademiya.css'

const KALIT = '#akademiya='
const REJIM = 'weddy.akademiya_rejim'
const KORILDI = 'weddy.akademiya_kirish'   // kirish filmi shu oynada (sessiyada) ko'rsatilgan — bir marta
const KINO = 'weddy.akademiya_kino'        // kirish filmi shu qurilmada ko'rilgan (DarsPaneli.jsx dagi bilan bir xil kalit)

// Bot javobidagi havola (`?dars=S1`): shu dars tanlangan holda ochiladi — kirish yoki mehmon bo'lib kirishdan keyin ham
// (tanlov sessionStorage da, DarsPaneli o'sha kalitdan o'qiydi). Manzildan olib tashlanadi.
try {
  const d = new URLSearchParams(window.location.search).get('dars')
  if (d && /^[A-Za-z0-9]{1,6}$/.test(d)) {
    sessionStorage.setItem('weddy.akademiya_dars', d.toUpperCase())
    window.history.replaceState(null, '', window.location.pathname + window.location.hash)
  }
} catch { /* sessionStorage yopiq — xarita ochiladi */ }

// Havoladagi kod bir marta ishlaydi: StrictMode effektni ikki marta chaqirsa ham so'rov bitta bo'lsin
let kirishSorovi = null
function koddanKirish() {
  const h = window.location.hash
  if (!h.startsWith(KALIT)) return null
  if (!kirishSorovi) {
    const kod = decodeURIComponent(h.slice(KALIT.length))
    // kod manzilda qolmasin (tarix, skrinshot, nusxalash)
    window.history.replaceState(null, '', window.location.pathname)
    saqlangan.qurilmaOchir()  // shu manzilda eski sessiya qolgan bo'lsa — yangisi bilan almashadi
    kirishSorovi = akademiyaKirish(kod).then((d) => {
      saqlangan.tokenSaqla(d.token)
      saqlangan.xodimSaqla(d.xodim)
    })
  }
  return kirishSorovi
}

// Akademiya manzilidagi ildiz. Dars paneli va ilova yonma-yon: ilova ichki oynada (iframe) ochiladi —
// shunda u o'z enini «ekran» deb biladi (tor joyda planshet ko'rinishiga o'zi o'tadi) va oynalari panel ustiga chiqmaydi.
export default function Akademiya() {
  // yuklanmoqda (havoladagi kod almashtirilmoqda) | kirilmagan | tayyor
  const [holat, setHolat] = useState(() => (window.location.hash.startsWith(KALIT) ? 'yuklanmoqda'
    : saqlangan.token() ? 'tayyor' : 'kirilmagan'))
  const [xato, setXato] = useState('')
  // Mehmon: ro'yxatdan o'tmasdan sinab ko'rish — server vaqtinchalik o'quv saloni ochadi (uchta ochiq dars)
  const [mehmonBand, setMehmonBand] = useState(false)
  const mehmonKir = () => {
    setMehmonBand(true); setXato('')
    saqlangan.qurilmaOchir()
    akademiyaMehmon().then((d) => { saqlangan.tokenSaqla(d.token); saqlangan.xodimSaqla(d.xodim); setHolat('tayyor') })
      .catch((e) => setXato(xatoMatni(e))).finally(() => setMehmonBand(false))
  }
  // Kirish filmi (ega talabi, 2026-12-06/07: «academyga kirishda kirish videosi ochilishi kerak», «kirish filmini
  // so'radim, kirish tugmasini emas»): akademiya ochilishi bilan oldindan tugma yoki ekransiz darhol kirish filmi chiqadi.
  // Bir oynada bir marta (sessionStorage): film yopilgach til almashtirilsa yoki sahifa yangilansa qayta chiqmaydi.
  // Kirgan o'quvchida ham chiqadi; u holda dars panelining o'z «birinchi ochilishda film» i ishlamaydi.
  // Ovoz: brauzer sahifa bosilmaguncha ovozga ruxsat bermaydi — film subtitr bilan boshlanadi, ekranga birinchi
  // tegishda ovoz o'zi yoqiladi (Kino.jsx).
  const [kino, setKino] = useState(() => { try { return !sessionStorage.getItem(KORILDI) } catch { return false } })
  const [filmBor] = useState(kino)
  const kinoYop = () => {
    try { localStorage.setItem(KINO, '1'); sessionStorage.setItem(KORILDI, '1') } catch { /* saqlanmasa ham ishlaydi */ }
    setKino(false)
  }
  const ustki = kino && <Kino onYop={kinoYop} onTugadi={holat === 'kirilmagan' ? () => { kinoYop(); mehmonKir() } : kinoYop} />
  // Tor ekranda (planshet, telefon) bir vaqtda bittasi ko'rinadi: dars yoki mashq
  const [rejim, setRejimXom] = useState(() => sessionStorage.getItem(REJIM) || 'dars')
  const setRejim = useCallback((r) => { sessionStorage.setItem(REJIM, r); setRejimXom(r) }, [])
  const ilova = useRef(null)
  // Ilova faqat yo'naltirilgan qadam paytida ochiq: dars boshlanmagan yoki tugagan bo'lsa ustidan parda tushadi —
  // o'quvchi o'quv salonida maqsadsiz kezib, sozlamalarni o'zgartirib yurmaydi
  const [mashqda, setMashqda] = useState(false)
  const mashqHolati = useCallback((aktiv) => setMashqda(aktiv), [])

  useEffect(() => {
    koddanKirish()?.then(() => setHolat('tayyor')).catch((e) => { setXato(xatoMatni(e)); setHolat('kirilmagan') })
  }, [])

  // Panelda o'qib turgan odam «harakatsiz» hisoblanmasin: paneldagi harakat ilovaga ham bildiriladi
  // (ilova 10 daqiqa harakatsizlikdan keyin o'zi chiqadi).
  useEffect(() => {
    if (holat !== 'tayyor') return undefined
    const bildir = () => { try { ilova.current?.contentWindow?.dispatchEvent(new Event('keydown')) } catch { /* yuklanmoqda */ } }
    // g'ildirak va barmoq bilan aylantirish ham «faollik»: bob sahifasi yoki varaqni o'qiyotgan odam hech narsa bosmaydi
    const hodisalar = ['pointerdown', 'keydown', 'wheel', 'touchmove']
    hodisalar.forEach((h) => window.addEventListener(h, bildir, { passive: true }))
    return () => hodisalar.forEach((h) => window.removeEventListener(h, bildir))
  }, [holat])

  // Dars boshlanganda server o'quv salonini qayta tayyorlaydi — ilova ma'lumotni boshidan o'qishi kerak
  const oynaOl = useCallback(() => ilova.current, [])
  const ilovaniYangila = useCallback(() => { ilova.current?.contentWindow?.location.reload() }, [])

  if (holat === 'yuklanmoqda') return <div className="ak-kirish"><p className="ak-xira">{t('Akademiya ochilmoqda…')}</p>{ustki}</div>
  // Kirish so'ralmaydi: «Boshlash» mehmon sifatida ichkariga olib kiradi; kirish bepul darslar tugaganda so'raladi
  if (holat === 'kirilmagan') return <Muqova xato={xato} band={mehmonBand} onBoshla={mehmonKir} qulf={kino} ustki={ustki} />
  return (
    // Mashq paytida — panel va ilova yonma-yon; qolgan paytda (yo'l xaritasi, hikoya, yakun) akademiya butun ekranda:
    // ilova ko'rinmaydi, shuning uchun o'quv salonida maqsadsiz kezib bo'lmaydi
    <div className="ak-qobiq" data-rejim={rejim} data-mashq={mashqda ? 'ha' : 'yoq'} data-parda={mashqda === 'yakun' ? 'ha' : undefined}>
      <DarsPaneli rejim={rejim} onRejim={setRejim} onIlovaYangila={ilovaniYangila} oynaOl={oynaOl} onMashq={mashqHolati} avtoKino={!filmBor} />
      <div className="ak-oyna">
        {/* doimiy belgi: bu haqiqiy salon emas */}
        <p className="ak-belgi"><b>{t("O'quv saloni")}</b><span>{t("Bu yerdagi mijoz, zakaz va pullar haqiqiy emas — haqiqiy saloningizga ta'sir qilmaydi")}</span></p>
        <iframe ref={ilova} className="ak-ilova" src="/?ilova=1" title={t("O'quv saloni — Libosa ilovasi")} />
      </div>
      {ustki}
    </div>
  )
}
