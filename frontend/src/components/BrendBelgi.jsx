import { BELGI_D } from '../pages/ezazBelgi'
import { salonLogosi, useBrend } from '../brend'

// Ilova ichidagi logo belgisi: premium salonda — salon logosi (rasm), aks holda Libosa malika belgisi.
// `halqa` — Libosa belgisi atrofidagi nuqtali halqa (kirish oynasidagi katta logo uchun).
export default function BrendBelgi({ halqa = false, className = '' }) {
  useBrend()
  const logo = salonLogosi()
  if (logo) return <img className={`brend-rasm ${className}`} src={logo} alt="" draggable="false" />
  return (
    <svg className={className || undefined} viewBox="-60 -40 640 640" aria-hidden="true">
      {halqa && <circle cx="260" cy="280" r="300" fill="none" stroke="currentColor" strokeWidth="10" strokeDasharray="20 52" />}
      <path d={BELGI_D} fill="currentColor" />
    </svg>
  )
}

// Logo yonidagi nom: premium salonda — dastur (salon) nomi, aks holda LIBOSA
export function useBrendNomi() {
  const b = useBrend()
  return b?.premium ? b.nomi : null
}
