import { useEffect, useRef } from 'react'
import { OSMON, useBulutOchilish } from './bulutOchilish'
import { BELGI_D } from './pages/ezazBelgi'
import { brend, salonLogosi } from './brend'
import { ilovaTili } from './lugat'

// O'rnatilgan dastur ochilgandagi birinchi ekran: bosh sahifadagi «Xush kelibsiz» ekrani bilan bir xil — tilla bulutli
// osmon, foiz. Premium salonda belgi o'rnida salon logosi va dastur nomi. Tugma yo'q (egasi, 2026-12-08: «bulutlar ochilib
// birdan keyingisiga o'tib ketsa, 5 sekund animatsiya va kirish ochiladi»): bulutlar 5 soniya ajraladi (saroy ko'rinmasdan
// oldin qotadi), shu zahoti ekran tuman bo'lib eriydi va ostidan kirish oynasi chiqadi (Ildiz kirish oynasini tuman ostida oldindan quradi).
// Vaqt va o'tish — bulutOchilish.js.
// Ilova tili hali yuklanmagan bo'lishi mumkin — yozuvlar shu yerda (uz/ru).
const MATN = {
  uz: { tayyorlanmoqda: 'Tayyorlanmoqda', tayyor: 'Tayyor' },
  ru: { tayyorlanmoqda: 'Загрузка', tayyor: 'Готово' },
}

export default function DasturEkrani({ tayyor, onUygon, onTugadi }) {
  const M = MATN[ilovaTili()] || MATN.uz
  const tayyorRef = useRef(tayyor)
  useEffect(() => { tayyorRef.current = tayyor }, [tayyor])
  const video = useRef(null)
  const { foiz, ketmoqda } = useBulutOchilish(video, { tayyorRef, onUygon, onTugadi })
  const logo = salonLogosi()
  const b = brend()

  return (
    <div className="rk dastur-ekrani">
      <div className={`rk-yuklanish ${ketmoqda ? 'rk-ketmoqda' : ''}`}>
        <video ref={video} className="rk-yuklanish-video" src={OSMON} poster="/yakun/osmon.jpg" muted autoPlay playsInline preload="auto" aria-hidden="true" />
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
          <p className="rk-foiz-matn" role="status">{foiz < 100 ? M.tayyorlanmoqda : M.tayyor}</p>
        </div>
      </div>
    </div>
  )
}
