import { useEffect, useState } from 'react'
import { xaridOylari } from '../api'
import { t } from '../lugat'

// Summa qator oxirida bo'linib ketmasin («4 200 | 000 so'm»)
const butun = (s) => s.replace(/(\d) (?=\d{3}|so'm|сум)/g, '$1\u00a0')

// Saqlashdan oldingi izoh: nima o'zgaradi, nima o'zgarmaydi (matnlar — ../tasir.js). Biror qiymat o'zgartirilgandagina chiqadi.
export default function Tasir({ r }) {
  if (!r || !(r.ozgaradi?.length || r.ogoh?.length)) return null
  const royxat = (sinf, nom, q) => q?.length > 0 && (
    <div className={sinf}><b>{nom}</b><ul>{q.map((m) => <li key={m}>{butun(m)}</li>)}</ul></div>
  )
  return (
    <section className="tasir" aria-label={t("Bu o'zgarish nimaga ta'sir qiladi")}>
      <h4>{t("Bu o'zgarish nimaga ta'sir qiladi")}</h4>
      {r.ogoh?.map((m) => <p key={m} className="ogoh-matn">{butun(m)}</p>)}
      {royxat('tasir-ha', t("O'zgaradi"), r.ozgaradi)}
      {royxat('tasir-yoq', t("O'zgarmaydi"), r.ozgarmaydi)}
    </section>
  )
}

// Liboslar puli qaysi oyga yozilgan va u yopilganmi: {id: {oy, yopilgan, xaridda}}. `kerak` bo'lmasa so'ralmaydi.
export function useXaridOylari(idlar, kerak) {
  const [m, setM] = useState({})
  const kalit = idlar.join(',')
  useEffect(() => {
    if (!kerak || !kalit) return undefined
    let bekor = false
    xaridOylari(kalit.split(',').map(Number)).then((r) => { if (!bekor) setM(r) }).catch(() => { /* oy qismi ko'rinmaydi, qolgan izoh turadi */ })
    return () => { bekor = true }
  }, [kalit, kerak])
  return m
}
