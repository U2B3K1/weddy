import { BELGI_D } from '../pages/ezazBelgi'
import { salonLogosi, useBrend } from '../brend'

// Kirish oynasidagi logo: malika belgisi, atrofida nuqtali halqa, yonida LIBOSA yozuvi.
// Premium salonda (o'z brendi) — salon logosi va dastur nomi. `libosa` — doim Libosa (platforma paneli).
export default function Logo({ className = '', libosa = false }) {
  const b = useBrend()
  const logo = !libosa && salonLogosi()
  if (!libosa && b?.premium) {
    return (
      <span className={`logo logo-salon ${className}`} role="img" aria-label={b.nomi}>
        {logo
          ? <img className="brend-rasm" src={logo} alt="" draggable="false" />
          : <svg viewBox="-60 -40 640 640" aria-hidden="true"><path d={BELGI_D} fill="currentColor" /></svg>}
        <span aria-hidden="true">{b.nomi}</span>
      </span>
    )
  }
  return (
    <span className={`logo ${className}`} role="img" aria-label="Libosa">
      <svg viewBox="-60 -40 640 640" aria-hidden="true">
        <circle cx="260" cy="280" r="300" fill="none" stroke="currentColor" strokeWidth="10" strokeDasharray="20 52" />
        <path d={BELGI_D} fill="currentColor" />
      </svg>
      <span aria-hidden="true">LIBOSA</span>
    </span>
  )
}
