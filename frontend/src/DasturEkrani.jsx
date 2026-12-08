import { useEffect, useRef, useState } from 'react'
import { BELGI_D } from './pages/ezazBelgi'
import { brend, salonLogosi } from './brend'
import { ilovaTili } from './lugat'

// O'rnatilgan dastur ochilgandagi birinchi ekran (egasi, 2026-12-07: «tugma bosiladi»): bosh sahifadagi «Xush kelibsiz»
// ekrani bilan bir xil — tilla bulutli osmon, foiz, tugma. Premium salonda belgi o'rnida salon logosi va dastur nomi.
// Foiz ilova kodi yuklanishiga bog'liq: kod tayyor bo'lmaguncha 100% ga yetmaydi; tugma bosilgach ekran tuman bo'lib eriydi.
// Ilova tili hali yuklanmagan bo'lishi mumkin — yozuvlar shu yerda (uz/ru).
const MATN = {
  uz: { tayyorlanmoqda: 'Tayyorlanmoqda', tayyor: 'Tayyor', xush: 'Xush kelibsiz', ochish: 'Dasturni ochish' },
  ru: { tayyorlanmoqda: 'Загрузка', tayyor: 'Готово', xush: 'Добро пожаловать', ochish: 'Открыть приложение' },
}
const ENG_KAM_MS = 1400
// Bulutlar saytdagi «Xush kelibsiz» ekranidagidek (Reklama.jsx → Yuklanish, REVEAL) shu soniyada qotadi — oxirigacha
// tarqalib ketmaydi va qayta boshlanmaydi (egasi, 2026-12-08)
const QOTISH_S = 8.5

export default function DasturEkrani({ tayyor, onOch }) {
  const M = MATN[ilovaTili()] || MATN.uz
  const [foiz, setFoiz] = useState(0)
  const [ketmoqda, setKetmoqda] = useState(false)
  const tayyorRef = useRef(tayyor)
  useEffect(() => { tayyorRef.current = tayyor }, [tayyor])
  const video = useRef(null)
  const logo = salonLogosi()
  const b = brend()

  useEffect(() => {
    const bosh = performance.now()
    let kadr
    const qadam = () => {
      const p = Math.min(1, (performance.now() - bosh) / ENG_KAM_MS)
      // kod yuklanmaguncha 92% da to'xtab turadi (kadrlar davom etadi — kod tayyor bo'lishi bilan 100% ga yetadi)
      const chegara = tayyorRef.current ? 1 : 0.92
      const yangi = Math.round(Math.min(chegara, 1 - (1 - p) ** 3) * 100)
      setFoiz(yangi)
      if (yangi < 100) kadr = requestAnimationFrame(qadam)
    }
    kadr = requestAnimationFrame(qadam)
    return () => cancelAnimationFrame(kadr)
  }, [])

  useEffect(() => {
    const v = video.current
    if (!v) return undefined
    const tekshir = () => { if (v.currentTime >= QOTISH_S) { v.pause(); v.currentTime = QOTISH_S; v.removeEventListener('timeupdate', tekshir) } }
    v.addEventListener('timeupdate', tekshir)
    return () => v.removeEventListener('timeupdate', tekshir)
  }, [])

  const och = () => {
    if (ketmoqda) return
    setKetmoqda(true)
    setTimeout(onOch, 1000)
  }
  return (
    <div className="rk dastur-ekrani">
      <div className={`rk-yuklanish ${ketmoqda ? 'rk-ketmoqda' : ''}`}>
        <video ref={video} className="rk-yuklanish-video" src="/yakun/osmon.mp4" poster="/yakun/osmon.jpg" muted autoPlay playsInline preload="auto" aria-hidden="true" />
        <div className="rk-yuklanish-ichki">
          {logo
            ? <img className="dastur-ekrani-logo" src={logo} alt={b?.nomi || ''} draggable="false" />
            : (
              <svg className="rk-belgi" viewBox="-60 -40 640 640" aria-hidden="true">
                <circle className="rk-belgi-halqa" cx="260" cy="280" r="300" fill="none" stroke="currentColor" strokeWidth="10" strokeDasharray="20 52" />
                <path d={BELGI_D} fill="currentColor" />
              </svg>
            )}
          {b?.premium && <p className="dastur-ekrani-nomi">{b.nomi}</p>}
          <p className="rk-foiz">{foiz}%</p>
          <span className="rk-foiz-chiziq"><i style={{ transform: `scaleX(${foiz / 100})` }} /></span>
          <p className="rk-foiz-matn">{foiz < 100 ? M.tayyorlanmoqda : M.tayyor}</p>
          <button type="button" className="rk-kirish-btn" disabled={foiz < 100} onClick={och}>
            <b>{M.xush}</b><span>{M.ochish}</span>
          </button>
        </div>
      </div>
    </div>
  )
}
