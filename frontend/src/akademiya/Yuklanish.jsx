import { useEffect, useRef, useState } from 'react'
import { t } from '../lugat'
import { BELGI_D } from '../pages/ezazBelgi'

// Akademiyaga kirish ekrani (ega talabi, 2026-12-06: «shu sahifa chiqishi printsipi kabi» — libosa.uz bosh sahifasidagi
// yuklanish ekrani, pages/Reklama.jsx → Yuklanish). Tilla bulutli osmon (osmon.mp4), foiz va «Xush kelibsiz» tugmasi.
// Tugma bosilishi — foydalanuvchi harakati: shundan keyin ochiladigan kirish filmi (Kino.jsx) ovozi bilan boshlanadi
// (brauzer sahifa bosilmaguncha ovozga ruxsat bermaydi). Bosilgach ekran tuman bo'lib erib ketadi, ostidan film chiqadi.
const REVEAL = 8.5   // osmon.mp4 da bulutlar tarqalib saroy ~8.5 soniyada to'liq ko'rinadi — foiz shunga bog'langan
const HARAKATSIZ = typeof window !== 'undefined' && window.matchMedia?.('(prefers-reduced-motion: reduce)').matches

export default function Yuklanish({ onKir, onTayyor }) {
  const [foiz, setFoiz] = useState(HARAKATSIZ ? 100 : 0)
  const [ketmoqda, setKetmoqda] = useState(false)
  const video = useRef(null)
  const bosildi = useRef(false)
  const tugma = useRef(null)

  useEffect(() => {
    if (HARAKATSIZ) return undefined
    const v = video.current
    let yakun = false, zaxira = null, taymer = null
    const bitir = () => {
      if (yakun) return
      yakun = true
      setFoiz(100); v?.pause()   // saroy kadrida qotib qoladi
      if (taymer) clearInterval(taymer)
      if (zaxira) clearTimeout(zaxira)
    }
    const surish = () => {
      if (yakun || !v?.duration) return
      const p = Math.min(1, v.currentTime / REVEAL)
      setFoiz(Math.round((1 - (1 - p) ** 3) * 100))
      if (p >= 1) bitir()
    }
    // Zaxira: video 2.5 s ichida o'ynamasa (sekin internet, xato) — oddiy taymer, ekran osilib qolmaydi
    const taymerli = () => {
      if (yakun || taymer) return
      const bosh = performance.now()
      taymer = setInterval(() => {
        const p = Math.min(1, (performance.now() - bosh) / 1600)
        setFoiz(Math.round((1 - (1 - p) ** 3) * 100))
        if (p >= 1) bitir()
      }, 30)
    }
    const xato = () => { if (zaxira) clearTimeout(zaxira); taymerli() }
    const boshlandi = () => { if (zaxira) { clearTimeout(zaxira); zaxira = null } }
    v?.addEventListener('timeupdate', surish)
    v?.addEventListener('playing', boshlandi)
    v?.addEventListener('error', xato)
    v?.play?.().catch(() => {})
    zaxira = setTimeout(taymerli, 2500)
    return () => {
      if (zaxira) clearTimeout(zaxira)
      if (taymer) clearInterval(taymer)
      v?.removeEventListener('timeupdate', surish)
      v?.removeEventListener('playing', boshlandi)
      v?.removeEventListener('error', xato)
    }
  }, [])

  // tayyor bo'lgach tugma klaviaturada ham darhol bosiladigan bo'lsin
  useEffect(() => { if (foiz >= 100) tugma.current?.focus({ preventScroll: true }) }, [foiz])

  const kir = () => {
    if (bosildi.current) return
    bosildi.current = true
    onKir?.()   // film shu bosishning o'zida (foydalanuvchi harakati ichida) ostida quriladi
    requestAnimationFrame(() => requestAnimationFrame(() => { setKetmoqda(true); setTimeout(onTayyor, 1100) }))
  }

  return (
    <div className={`ak-yk${ketmoqda ? ' ketmoqda' : ''}`} role="dialog" aria-modal="true" aria-label={t('Libosa Academy')}>
      {!HARAKATSIZ && (
        <video ref={video} className="ak-yk-video" src="/yakun/osmon.mp4" poster="/yakun/osmon.jpg" muted autoPlay playsInline
          preload="auto" aria-hidden="true" tabIndex={-1} />
      )}
      <div className="ak-yk-ichki">
        <svg className="ak-yk-belgi" viewBox="-60 -40 640 640" aria-hidden="true">
          <circle className="ak-yk-halqa" cx="260" cy="280" r="300" fill="none" stroke="currentColor" strokeWidth="10" strokeDasharray="20 52" />
          <path d={BELGI_D} fill="currentColor" />
        </svg>
        <p className="ak-yk-nom">{t('Libosa Academy')}</p>
        <p className="ak-yk-foiz" aria-hidden="true">{foiz}%</p>
        <span className="ak-yk-chiziq" aria-hidden="true"><i style={{ transform: `scaleX(${foiz / 100})` }} /></span>
        <p className="ak-yk-holat" aria-live="polite">{foiz < 100 ? t('Tayyorlanmoqda') : t('Tayyor')}</p>
        <button ref={tugma} type="button" className="ak-yk-tugma" disabled={foiz < 100} onClick={kir}>
          <b>{t('Xush kelibsiz')}</b><span>{t('Akademiyani ochish')}</span>
        </button>
      </div>
    </div>
  )
}
