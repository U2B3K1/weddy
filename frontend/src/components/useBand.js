import { useCallback, useRef, useState } from 'react'

// Bitta bosish — bitta amal (612): so'rov ketayotganda tugma bloklanadi, `ishla(fn)` band paytida chaqirilsa hech narsa
// qilmaydi (false qaytaradi). Kassa'dagi usul (2026-12-01: tez ikki bosilgan «Xarajatni yozish» ikkita xarajat yozgan edi) —
// server takror deb bilmaydigan yozuvlar uchun: promokod to'plami, xodim, filial, xarajat.
export default function useBand() {
  const [band, setBand] = useState(false)
  const ref = useRef(false)
  const ishla = useCallback(async (fn) => {
    if (ref.current) return false
    ref.current = true; setBand(true)
    try { return await fn() } finally { ref.current = false; setBand(false) }
  }, [])
  return [band, ishla]
}
