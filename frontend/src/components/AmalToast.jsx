import { createPortal } from 'react-dom'
import { t } from '../lugat'

// Amal natijasi xabari — sahifa ustida suzib turadi, tarkibni surmaydi. Kassada xabar formaning tepasiga qo'shilib
// hamma narsani pastga surardi va keyingi bosish boshqa tugmaga tushardi (jonli sinov, 2026-12-01: ikkita
// adashgan xarajat). Muvaffaqiyat 5–12 soniyada o'zi yo'qoladi; xato yopilguncha turadi. `children` — xato yonidagi tugma.
export default function AmalToast({ xabar, onYop, children }) {
  if (!xabar?.matn) return null
  const xato = xabar.turi === 'xato'
  // uzun xabar («…Mijozga 1 000 000 so'm qaytaring») o'qib ulgurilsin: 5–12 soniya, matn uzunligiga qarab
  const turadi = Math.min(12, Math.max(5, String(xabar.matn).length / 12))
  return createPortal(
    <div key={xabar.n || xabar.matn} className={`amal-toast${xato ? ' xato' : ''}`} role={xato ? 'alert' : 'status'}
      style={{ '--toast-turadi': `${turadi}s` }}>
      <span>{xabar.matn}{children && <> {children}</>}</span>
      {onYop && <button type="button" className="amal-toast-yop" aria-label={t('Xabarni yopish')} onClick={onYop}>×</button>}
    </div>,
    document.body,
  )
}
