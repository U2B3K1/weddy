import { BELGI_D, BELGI_VB } from '../pages/ezazBelgi'

// Rasmi yo'q libos va aksessuar uchun standart rasm — oq fonda o'rtada bronza Libosa belgisi
// (egasi, 2026-12-03: «buni default rasim qil liboslar uchun», «aksessuarlar uchun ham»).
// O'zi o'lcham tanlamaydi: o'rab turgan katakni to'liq egallaydi yoki `className` bilan rasmning o'z
// sinfini oladi (masalan `eskiz`, `aks-eskiz`) — shunda rasmi bor va yo'q qatorlar bir xil o'lchamda.
export default function StandartRasm({ className = '' }) {
  return (
    <span className={`standart-rasm${className ? ` ${className}` : ''}`} aria-hidden="true">
      <svg viewBox={BELGI_VB} focusable="false"><path d={BELGI_D} fill="currentColor" /></svg>
    </span>
  )
}
