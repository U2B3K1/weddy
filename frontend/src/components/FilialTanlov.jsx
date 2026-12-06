import { useEffect, useState } from 'react'
import { filiallar, joriyFilial, xatoMatni } from '../api'
import NavIkona from './NavIkona'
import { t } from '../lugat'

// Shu qurilma ishlayotgan filial: ro'yxat, joriy filial va almashtirish (Sozlama → Qurilmalar'dagi biriktirish bilan bir xil —
// kassa, yangi zakaz va libos filiali shunga bog'liq). Yuqori paneldagi tugma ham, xodim menyusidagi bo'lim ham shundan foydalanadi.
function useQurilmaFiliali() {
  const [d, setD] = useState(null) // { filiallar, joriy }
  const [band, setBand] = useState(false)
  const [xato, setXato] = useState('')
  useEffect(() => { filiallar().then(setD).catch(() => {}) }, [])
  // true — filial almashdi (sahifa ma'lumoti qayta yuklanadi), false — o'sha filial tanlandi yoki xato
  const tanla = async (id) => {
    if (id === d.joriy) return false
    setBand(true); setXato('')
    try {
      const r = await joriyFilial(id)
      setD((x) => ({ ...x, joriy: r.joriy }))
      return true
    } catch (e) { setXato(xatoMatni(e)); return false } finally { setBand(false) }
  }
  const variantlar = d ? [...d.filiallar.map((f) => [f.id, f.nomi, f.manzil]), [null, t('Filialsiz'), t('umumiy kassa')]] : []
  return { d, band, xato, tanla, variantlar, joriy: d?.filiallar.find((f) => f.id === d.joriy) }
}

function Variantlar({ q, onTanla }) {
  return (
    <>
      {q.variantlar.map(([id, n, izoh]) => (
        <button key={id ?? 'yoq'} type="button" role="menuitemradio" aria-checked={id === q.d.joriy} disabled={q.band} onClick={() => onTanla(id)}>
          <span><b>{n}</b>{izoh && <small>{izoh}</small>}</span>
          {id === q.d.joriy && <NavIkona nom="bajarildi" className="tugma-ikon" />}
        </button>
      ))}
      <p className="malumot">{t("Kassa, yangi zakaz va libos filiali shu tanlovga bog'liq.")}</p>
      {q.xato && <p className="xato" role="alert">{q.xato}</p>}
    </>
  )
}

// Yuqori paneldagi «Filial: …» (salon nomi o'rnida, foydalanuvchi so'rovi). Rahbar shu yerning o'zida almashtiradi, boshqa
// xodimga — faqat ko'rsatiladi. Salonda filial bo'lmasa — umuman chiqmaydi.
// `ochiq`/`onOch` — UstkiPanel'ning umumiy menyu holati (tashqariga bosish va Escape bilan yopiladi).
export default function FilialTanlov({ rahbar, ochiq, onOch, onOzgardi }) {
  const q = useQurilmaFiliali()
  if (!q.d || q.d.filiallar.length === 0) return null
  const yorliq = q.joriy ? t('Filial: {nom}', { nom: q.joriy.nomi }) : t('Filial tanlanmagan')
  if (!rahbar) {
    return <span className="ustki-pill filial-pill" title={t('Shu qurilma ishlayotgan filial')}><NavIkona nom="joy" />{yorliq}</span>
  }
  const tanla = async (id) => { const ozgardi = await q.tanla(id); if (ozgardi || id === q.d.joriy) onOch(false); if (ozgardi) onOzgardi?.() }
  return (
    <div className="ustki-joy filial-joy">
      <button type="button" className="ustki-pill filial-pill" aria-haspopup="menu" aria-expanded={ochiq} onClick={() => onOch(!ochiq)}
        title={t('Shu qurilma ishlayotgan filial — almashtirish')}>
        <NavIkona nom="joy" />{yorliq}<NavIkona nom="ong" className="filial-belgi" />
      </button>
      {ochiq && (
        <div className="ustki-menyu filial-menyu" role="menu" aria-label={t('Filialni almashtirish')}>
          <b>{t('Shu qurilma filiali')}</b>
          <Variantlar q={q} onTanla={tanla} />
        </div>
      )}
    </div>
  )
}

// Xodim menyusidagi bo'lim (rahbar Dashboard'ida yuqori panelda qurilma filiali tugmasi yo'q — egasining maketi, 2026-12-02).
// Salonda filial bo'lmasa — chiqmaydi.
export function QurilmaFilialiBolimi({ onOzgardi }) {
  const q = useQurilmaFiliali()
  if (!q.d || q.d.filiallar.length === 0) return null
  return (
    <div className="xodim-filial filial-menyu" role="group" aria-label={t('Shu qurilma filiali')}>
      <b>{t('Shu qurilma filiali')}{q.joriy ? `: ${q.joriy.nomi}` : ''}</b>
      <Variantlar q={q} onTanla={async (id) => { if (await q.tanla(id)) onOzgardi?.() }} />
    </div>
  )
}
