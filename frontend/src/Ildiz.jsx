import { useEffect, useState } from 'react'
import Reklama from './pages/Reklama'
import { saqlangan } from './api'
import { AKADEMIYA } from './akademiya/host'
import { TIL as BOSH_TIL } from './pages/til'
import { ilovaTili, qurilmaTiliniSaqla, tilniYukla } from './lugat'
import { dasturdami, ishchiniUla, manifestQoy } from './brend'
import DasturEkrani from './DasturEkrani'

// Ildiz: bosh sahifa mehmoniga faqat reklama taqdimoti ko'rsatiladi, ilovaning o'zi (App.jsx — kirish ekrani va
// barcha ichki sahifalar, ≈0,7 MB kod) esa kerak bo'lgandagina yuklanadi. Avval mehmon ham butun ilovani yuklab olardi —
// telefonda birinchi ko'rinish shundan kechikardi.
//
// Ilova bitta bo'lak bo'lib yuklanadi: ichkarida sahifalar alohida-alohida yuklanmaydi, shuning uchun salonda internet
// uzilib qolsa ham ochilgan ilovaning hamma sahifasi ishlayveradi (oflayn rejim).

let Ilova = null   // yuklangach — App komponenti
let yuklanmoqda = null

// Mehmon — kirmagan va manzilda kirish/platforma belgisi yo'q odam. Qolgan hollarda ilova darhol kerak.
// O'rnatilgan dastur ichida mehmon bo'lmaydi — dastur doim kirishdan boshlanadi.
const mehmon = () => !saqlangan.token() && window.location.hash !== '#kirish' && window.location.hash !== '#platforma' && !dasturdami()

// Ilova tili (docs/TIL_TZ.md) App.jsx yuklanishidan OLDIN aniqlanadi — ba'zi yozuvlar fayl yuklanganda yasaladi. Bosh sahifadan
// kirayotgan mehmon — bosh sahifa tilida (ruscha sahifadan «Войти» — ruscha kirish ekrani); qolganlar — xodim yoki qurilma tanlovi
const ilovaYukla = () => {
  if (!yuklanmoqda) {
    yuklanmoqda = tilniYukla(mehmon() ? BOSH_TIL : ilovaTili()).then(() => import('./App.jsx'))
      .then((m) => { Ilova = m.default }).catch((e) => { yuklanmoqda = null; throw e })
  }
  return yuklanmoqda
}
const QAYTA = 'weddy.ilova_qayta'   // bo'lak yuklanmay qolganda sahifa bir marta yangilanadi (shu belgining vaqti bilan)

// Ilova kerakligi oldindan ma'lum bo'lsa — kutmasdan yuklana boshlaydi (akademiya manzilida bu fayl ishlatilmaydi)
if (!AKADEMIYA && !mehmon()) ilovaYukla().catch(() => {})

// Dastur manifesti va fon ishchisi bosh sahifada ham kerak: mehmonga App.jsx yuklanmaydi, ularsiz esa Chrome o'rnatish
// taklifini bermaydi va menyudagi «Ilovamiz» ko'rinmay qolardi (egasi, 2026-12-07)
if (!AKADEMIYA) { manifestQoy(); ishchiniUla() }

// O'rnatilgan dastur ochilganda — avval bulutli ochilish ekrani (DasturEkrani, 5 s), keyin o'zi kirishga o'tadi; har ochilishda bir marta
const EKRAN = 'weddy.dastur_ekrani'
const ekranKerak = () => {
  if (AKADEMIYA || !dasturdami()) return false
  try { return !sessionStorage.getItem(EKRAN) } catch { return true }
}

export default function Ildiz() {
  const [holat, setHolat] = useState(() => (ekranKerak() ? 'ekran' : mehmon() ? 'reklama' : Ilova ? 'ilova' : 'kutish'))
  const [ilovaTayyor, setIlovaTayyor] = useState(!!Ilova)
  const [ostida, setOstida] = useState(false)
  useEffect(() => {
    if (holat !== 'ekran') return
    ilovaYukla().then(() => setIlovaTayyor(true)).catch(() => setIlovaTayyor(true))
  }, [holat])

  // Ilovani ochish: bo'lak yuklangach ko'rsatiladi. Yuklanmasa — odatda yangi versiya chiqqan va eski bo'lak serverda
  // qolmagan: sahifa bir marta yangilanadi (yangi index.html yangi bo'lakni oladi). Yana bo'lmasa — xabar.
  // kirishga=true — bosh sahifadagi «Kirish»: manzilga «#kirish» qo'yiladi (App shu belgiga qarab kirish ekranini ochadi).
  // Belgi ilova tayyor bo'lgandagina qo'yiladi — ungacha mehmon bosh sahifada o'z joyida qoladi.
  const och = (kirishga) => {
    if (kirishga) qurilmaTiliniSaqla(BOSH_TIL)   // bosh sahifa tili kirish ekraniga o'tadi va qurilmada eslab qolinadi
    const belgi = () => { if (kirishga) { window.location.hash = '#kirish'; window.scrollTo(0, 0) } }
    ilovaYukla().then(() => { belgi(); setHolat('ilova') }).catch(() => {
      let oldingi = 0
      try { oldingi = Number(sessionStorage.getItem(QAYTA)) || 0 } catch { /* saqlanmasa ham ishlaydi */ }
      if (Date.now() - oldingi > 15000) {
        try { sessionStorage.setItem(QAYTA, String(Date.now())) } catch { /* — */ }
        belgi(); window.location.reload()
      } else setHolat('xato')
    })
  }
  useEffect(() => { if (holat === 'kutish') och(false) }, [holat])   // eslint-disable-line react-hooks/exhaustive-deps

  // Bosh sahifada: mehmon birinchi marta biror narsaga tegishi bilan ilova fonda yuklana boshlaydi —
  // «Kirish» bosilganda u odatda tayyor turadi. Tegmagan mehmonga (va tezlik o'lchagichlarga) u yuklanmaydi.
  useEffect(() => {
    if (holat !== 'reklama') return undefined
    const hodisalar = ['pointerdown', 'keydown', 'wheel', 'touchstart']
    const boshla = () => { tozala(); ilovaYukla().catch(() => {}) }
    const tozala = () => hodisalar.forEach((h) => window.removeEventListener(h, boshla))
    hodisalar.forEach((h) => window.addEventListener(h, boshla, { passive: true }))
    return tozala
  }, [holat])

  if (holat === 'ekran') {
    // Tuman tarqalayotganda ostida kirish oynasi allaqachon turadi (ostida) — orada bo'sh ekran qolmaydi.
    // Ilova ikkala holatda ham ro'yxatning birinchi o'rnida — ekran yopilganda qayta qurilmaydi (miltillamaydi).
    // Kod yuklanmagan bo'lsa (xato) — odatdagi yo'l: yuklab ko'radi, bo'lmasa xabar.
    return (
      <>
        {ostida && Ilova && <Ilova />}
        <DasturEkrani tayyor={ilovaTayyor}
          onUygon={() => { try { sessionStorage.setItem(EKRAN, '1') } catch { /* — */ } if (Ilova) setOstida(true) }}
          onTugadi={() => { if (Ilova) setHolat('ilova'); else och(false) }} />
      </>
    )
  }
  if (holat === 'ilova' && Ilova) return <><Ilova />{null}</>
  if (holat === 'xato') {
    return (
      <p role="alert" style={{ position: 'fixed', inset: 0, display: 'grid', placeItems: 'center', margin: 0, padding: 24, textAlign: 'center', color: '#F5F2EE', background: '#0e1a2b', fontSize: 18 }}>
        Sahifani ochib bo'lmadi. Internet aloqasini tekshirib, sahifani yangilang.
      </p>
    )
  }
  if (holat === 'kutish') return null
  return <Reklama onKirish={() => och(true)} />
}
