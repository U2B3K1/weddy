import { useEffect, useState } from 'react'

// Planshet va kompyuter (≥700): uzun bo'limni yorliqlarga bo'lib, har biri bitta ekranga sig'adi — «dastur kabi»
// (egasi, 2026-12-10, «A»). Telefonda yorliq yo'q — bloklar avvalgidek ketma-ket
export function useMedia(q) {
  const [mos, setMos] = useState(() => window.matchMedia(q).matches)
  useEffect(() => {
    const m = window.matchMedia(q); const h = (e) => setMos(e.matches)
    setMos(m.matches)
    m.addEventListener('change', h)
    return () => m.removeEventListener('change', h)
  }, [q])
  return mos
}
export const useKeng = () => useMedia('(min-width: 700px)')

// royxat: [[kalit, nom], ...]
export default function Yorliqlar({ nom, royxat, joriy, onTanla, className = '' }) {
  return (
    <div className={`tezkor-tablar bolim-yorliqlar ${className}`.trim()} role="tablist" aria-label={nom}>
      {royxat.map(([k, n]) => (
        <button key={k} type="button" role="tab" aria-selected={joriy === k} className={joriy === k ? 'faol' : ''} onClick={() => onTanla(k)}>{n}</button>
      ))}
    </div>
  )
}
