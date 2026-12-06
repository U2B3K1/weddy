import { StrictMode, Suspense, lazy } from 'react'
import { createRoot } from 'react-dom/client'
import './uslublar.js'   // barcha uslublar, qat'iy tartibda — birinchi import bo'lib turishi shart
import Ildiz from './Ildiz.jsx'
import { AKADEMIYA } from './akademiya/host'
import { ilovaTili, t, tilniYukla } from './lugat'

// Google shriftlari uslubi index.html da oldindan yuklanadi (preload) va shu yerda ulanadi — birinchi ko'rinishni to'smaydi
const shriftlar = document.getElementById('shriftlar')
if (shriftlar) shriftlar.rel = 'stylesheet'

// Akademiya manzili o'sha index.html ni oladi — nomi va tavsifi o'ziniki bo'lsin (qidiruvda alohida sahifa bo'lib chiqadi)
// Til akademiya kodi yuklanishidan oldin: panel ham, ichki oynadagi ilova ham o'quvchi tanlagan tilda (docs/TIL_TZ.md, 6)
function akademiyaNomi() {
  document.title = t('Libosa Academy — kelin liboslari saloni xodimlari uchun bepul darslar')
  const tavsif = t("Salon ishini haqiqiy ilovaning o'zida o'rganing: hikoya ichida, qadam-baqadam. Bron, zakaz, kassa va mijoz bilan ishlash — 46 ta bepul dars.")
  document.querySelector('meta[name="description"]')?.setAttribute('content', tavsif)
  document.querySelector('meta[property="og:title"]')?.setAttribute('content', t('Libosa Academy — salon xodimlari uchun bepul darslar'))
  document.querySelector('meta[property="og:description"]')?.setAttribute('content', tavsif)
  // bosh sahifaning uz/ru juftligi akademiyaga tegishli emas
  document.querySelectorAll('link[hreflang]').forEach((l) => l.remove())
}

// Akademiya kodi faqat akademiya manzilida yuklanadi (asosiy saytga kerak emas)
const Akademiya = lazy(() => import('./akademiya/Akademiya.jsx'))
const IchkiIlova = lazy(() => import('./akademiya/IchkiIlova.jsx'))

// Telegram ichidagi ilova (botdagi «Libosa» tugmasi): o'z sahifasi, asosiy ilova kodi yuklanmaydi
const TgIlova = lazy(() => import('./tg/TgIlova.jsx'))
const TG = !AKADEMIYA && window.location.pathname.replace(/\/+$/, '') === '/tg'

// Akademiya manzilida: tashqi sahifa — dars paneli va ichki oyna; ichki oyna (`?ilova`) — ilovaning o'zi
const ICHKI = new URLSearchParams(window.location.search).has('ilova')

const chiz = () => createRoot(document.getElementById('root')).render(
  <StrictMode>
    {TG ? <Suspense fallback={null}><TgIlova /></Suspense> : !AKADEMIYA ? <Ildiz /> : <Suspense fallback={null}>{ICHKI ? <IchkiIlova /> : <Akademiya />}</Suspense>}
  </StrictMode>,
)
if (AKADEMIYA) tilniYukla(ilovaTili()).then(() => { if (!ICHKI) akademiyaNomi() }).finally(chiz)
else chiz()
