import { useContext } from 'react'
import { createPortal } from 'react-dom'
import { BoshJoyi } from './boshJoyi'

// Bo'lim boshi (kanvas «sarlavha» qolipi): sarlavha ostida bir qatorli xulosa, tablar qatorining o'ngida asosiy tugma.
// App ikki joy beradi; sahifa o'zi bilgan narsani o'sha joyga chizadi (masalan, Zakazlar ro'yxatida «+ Yangi zakaz»,
// kartasi ochilganda — yo'q). Joy hali tayyor bo'lmasa (birinchi chizish) — hech narsa chiqmaydi.
export function BoshXulosa({ children }) {
  const { xulosa } = useContext(BoshJoyi)
  return xulosa ? createPortal(children, xulosa) : null
}

export function BoshAmal({ children }) {
  const { amal } = useContext(BoshJoyi)
  return amal ? createPortal(children, amal) : null
}

// Sarlavha (salom) ostidagi boshqaruvlar — matn uslubi va bir qatorga qirqish yo'q (xulosa joyidan farqi)
export function BoshNomAmal({ children }) {
  const { nomAmal } = useContext(BoshJoyi)
  return nomAmal ? createPortal(children, nomAmal) : null
}

// Yuqori qatordagi boshqaruvlar (qidiruv va qo'ng'iroqchadan keyin, xodim belgisidan oldin)
export function BoshAsbob({ children }) {
  const { asbob } = useContext(BoshJoyi)
  return asbob ? createPortal(children, asbob) : null
}

// Sahifaning o'z qidiruvi (lupa) — yuqori qatorda qo'ng'iroqcha oldida; telefonda shapkada (308)
export function BoshQidir({ children }) {
  const { qidir } = useContext(BoshJoyi)
  return qidir ? createPortal(children, qidir) : null
}

// Sozlama bo'limlari ro'yxati: keng ekranda (≥1200) chap panelga — App joy bersa; aks holda sahifaning o'zida (planshet, ☰)
export function SozlamaYon({ children }) {
  const { sozlamaYon } = useContext(BoshJoyi)
  return sozlamaYon ? createPortal(children, sozlamaYon) : children
}
