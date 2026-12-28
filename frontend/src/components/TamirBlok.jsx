import { useCallback, useEffect, useState } from 'react'
import { sanaMatni, som, tamirBer, tamirTugat, tamirlar, xatoMatni } from '../api'
import SummaInput from './SummaInput'
import { t, tn } from '../lugat'

// FT-3.10: ta'mir va moslash jurnali — nima qilindi, kim qildi, narxi, libos necha kun ta'mirda turdi.
export default function TamirBlok({ libosId, rahbar, onOzgardi }) {
  const [royxat, setRoyxat] = useState([])
  const [f, setF] = useState({})
  const [xabar, setXabar] = useState({ turi: '', matn: '' })

  const yukla = useCallback(() => tamirlar(libosId).then(setRoyxat), [libosId])
  useEffect(() => { yukla().catch((e) => setXabar({ turi: 'xato', matn: xatoMatni(e) })) }, [yukla])

  const bajar = async (fn, ok) => {
    setXabar({ turi: '', matn: '' })
    try {
      await fn()
      setF({})
      setXabar({ turi: 'ok', matn: ok })
      await yukla().catch(() => {})  // (747) ta'mir yozildi — ro'yxat yuklanmasa ham «xato» emas
      onOzgardi?.()
    } catch (e) {
      setXabar({ turi: 'xato', matn: xatoMatni(e) })
    }
  }
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })
  const ochiq = royxat.find((x) => x.ochiq)

  return (
    <details className="amal tamir">
      <summary>{t("Ta'mir jurnali ({n})", { n: royxat.length })}{ochiq ? ` · ${t("hozir ta'mirda")}` : ''}</summary>
      <div className="stack">
        {xabar.matn && <p className={`amal-xabar${xabar.turi === 'xato' ? ' xato' : ''}`}>{xabar.matn}</p>}

        {ochiq ? (
          <div className="stack">
            <p className="ogohlantirish">
              {/* (547) avval tarjimasiz edi — ruscha interfeysda ham o'zbekcha chiqardi */}
              {t("Ta'mirda")}: {ochiq.ish_turi}{ochiq.kim ? ` (${ochiq.kim})` : ''} · {t('{sana} dan', { sana: sanaMatni(ochiq.boshlangan) })}, {tn(ochiq.kunlar, '{n} kun')}
            </p>
            <label>{t("Ta'mir narxi")}<SummaInput value={f.narx || ''} onChange={set('narx')} /></label>
            {!rahbar && <p className="malumot">{t("Narx kassadan chiqim bo'ladi va rahbar tasdig'ini kutadi (ochiq smena kerak).")}</p>}
            <button onClick={() => bajar(() => tamirTugat(ochiq.id, { narx: Number(f.narx || 0) }), t("Ta'mir tugatildi, libos bo'sh."))}>
              {t("Ta'mirni tugatish")}
            </button>
          </div>
        ) : (
          <div className="stack">
            <label>{t('Nima qilinadi')}<input placeholder={t('Masalan: etagini qisqartirish')} maxLength={300} value={f.ish_turi || ''} onChange={set('ish_turi')} /></label>
            <label>{t('Kim qiladi (usta)')}<input maxLength={200} value={f.kim || ''} onChange={set('kim')} /></label>
            <button className="ikkinchi" disabled={!f.ish_turi?.trim()}
              onClick={() => bajar(() => tamirBer(libosId, { ish_turi: f.ish_turi, kim: f.kim || '' }), t("Libos ta'mirga berildi."))}>
              {t("Ta'mirga berish")}
            </button>
          </div>
        )}

        {royxat.filter((x) => !x.ochiq).map((x) => (
          <p key={x.id} className="qator-matn">
            {sanaMatni(x.boshlangan)} – {sanaMatni(x.tugagan)} · {tn(x.kunlar, '{n} kun')} · {x.ish_turi}{x.kim ? ` (${x.kim})` : ''} · {som(x.narx)}
          </p>
        ))}
      </div>
    </details>
  )
}
