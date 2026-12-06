import { useEffect, useRef, useState } from 'react'
import { haftaKuni, haftalar, iso, isoOch, kunQosh, oyKunlari, oyKunliToliq, oyQosh, oyToliq } from './sana'
import { t } from '../../lugat'

const QADAM = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -7, ArrowDown: 7 }

// Klaviatura: strelkalar — kun/hafta, PageUp/PageDown — oy. Faqat bitta kun Tab bilan tanlanadi (roving tabindex).
export default function CalendarGrid({ y, m, dan, gacha, bugun, fokus, klaviatura, yon, onTanla, onFokus, boshSoni }) {
  const jadval = useRef(null)
  // Olib ketish tanlangach, kursor/fokus turgan kungacha oraliq oldindan ko'rsatiladi
  const [ustida, setUstida] = useState(null)
  const oldindan = dan && !gacha && ustida && ustida > dan ? ustida : null
  const oyBoshi = iso(y, m, 1).slice(0, 8)
  const shuOyda = (k) => k && k.startsWith(oyBoshi)
  const tabKun = [fokus, dan, gacha, bugun].find(shuOyda) || iso(y, m, 1)

  useEffect(() => {
    if (klaviatura.current && fokus) jadval.current?.querySelector(`[data-kun="${fokus}"]`)?.focus()
  }, [fokus, klaviatura])

  const tugma = (e, k) => {
    let keyingi = null
    if (e.key in QADAM) keyingi = kunQosh(k, QADAM[e.key])
    else if (e.key === 'PageUp' || e.key === 'PageDown') {
      const s = isoOch(k)
      const o = oyQosh(s, e.key === 'PageUp' ? -1 : 1)
      keyingi = iso(o.y, o.m, Math.min(s.d, oyKunlari(o.y, o.m)))
    }
    if (!keyingi) return
    e.preventDefault()
    klaviatura.current = true
    onFokus(keyingi)
  }

  const yorliq = (k, ustun) => {
    const rol = k === dan && k === gacha ? t('olib ketish va qaytarish') : k === dan ? t('olib ketish') : k === gacha ? t('qaytarish') : ''
    const sana = t('{d}-{oy}, {hk}', { d: Number(k.slice(8)), oy: oyKunliToliq(m), hk: haftaKuni(ustun) })
    return rol ? `${sana}, ${rol}` : sana
  }

  return (
    <table ref={jadval} className={`kuz-jadval${yon > 0 ? ' kuz-otish-old' : yon < 0 ? ' kuz-otish-orqa' : ''}`}
      onMouseDown={() => { klaviatura.current = false }} onMouseLeave={() => setUstida(null)}>
      <caption className="kuz-yashirin">{oyToliq(m)} {y}</caption>
      <thead>
        <tr>{[0, 1, 2, 3, 4, 5, 6].map((i) => <th key={i} scope="col" abbr={haftaKuni(i)}>{haftaKuni(i, true)}</th>)}</tr>
      </thead>
      <tbody>
        {haftalar(y, m).map((hafta, i) => (
          <tr key={i}>
            {hafta.map((k, ustun) => {
              if (!k) return <td key={`b${ustun}`} className="kuz-bosh-katak" />
              const otgan = k < bugun
              const chet = k === dan || k === gacha
              const ichida = dan && gacha && k > dan && k < gacha
              const lenta = dan && gacha && dan !== gacha // oraliq lentasi bitta kunlik tanlovda chizilmaydi
              const sinf = [chet && 'kuz-chet', lenta && k === dan && 'kuz-bosh-chet', lenta && k === gacha && 'kuz-oxir-chet',
                ichida && 'kuz-ichida', k === bugun && 'kuz-bugun',
                oldindan && k >= dan && k <= oldindan && 'kuz-oldindan', oldindan && k === dan && 'kuz-bosh-chet',
                oldindan && k === oldindan && 'kuz-oxir-chet kuz-oldindan-oxir'].filter(Boolean).join(' ')
              return (
                <td key={k} className={sinf || undefined}>
                  <button type="button" className="kuz-kun" data-kun={k} tabIndex={k === tabKun ? 0 : -1}
                    aria-label={yorliq(k, ustun)} aria-pressed={Boolean(chet || ichida)} aria-disabled={otgan || undefined}
                    aria-current={k === bugun ? 'date' : undefined}
                    onClick={() => { if (!otgan) { onFokus(k); onTanla(k) } }} onKeyDown={(e) => tugma(e, k)}
                    onMouseEnter={() => setUstida(k)} onFocus={() => setUstida(k)}>
                    <span className="kuz-raqam">{Number(k.slice(8))}</span>
                    {!otgan && boshSoni && boshSoni(k) != null && <small className="kuz-bosh-son">{t("{n} bo'sh", { n: boshSoni(k) })}</small>}
                  </button>
                </td>
              )
            })}
          </tr>
        ))}
      </tbody>
    </table>
  )
}
