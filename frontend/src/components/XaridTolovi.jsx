import SummaInput from './SummaInput'
import { som } from '../api'
import { t } from '../lugat'

// Ko'plab xarid uchun to'lov (egasi, 2026-12-11: «qarzsiz naqdga olinishi ham mumkin»). Bittalab qo'shishdagi
// «Hozir to'landi» bilan bir xil ma'no: to'liq to'langan — qarz yo'q; qarzga — hammasi qarz; qisman — qolgani qarz.
// Pul kassadan chiqmaydi: yetkazib beruvchiga to'lov sifatida yoziladi.
export const TOLOV_BOSH = { tur: 'toliq', summa: '' }
// serverga: hozir to'langan summa (to'liq — xarid summasi, qarzga — 0)
export const tolovQiymati = (v, xarid) => (v.tur === 'toliq' ? xarid : v.tur === 'qarz' ? 0 : Number(v.summa || 0))

export default function XaridTolovi({ xarid = 0, value, onChange }) {
  const qarz = value.tur === 'qarz' ? xarid : value.tur === 'qisman' ? Math.max(xarid - Number(value.summa || 0), 0) : 0
  const ortiq = value.tur === 'qisman' && Number(value.summa || 0) > xarid
  return (
    <div className="stack xarid-tolovi">
      <div className="hisobot-chiplar" role="radiogroup" aria-label={t("To'lov")}>
        {[['toliq', t("To'liq to'landi (naqd)")], ['qarz', t('Qarzga')], ['qisman', t('Qisman')]].map(([k, nom]) => (
          <button key={k} type="button" role="radio" aria-checked={value.tur === k} className={value.tur === k ? 'faol' : ''}
            onClick={() => onChange({ ...value, tur: k })}>{nom}</button>
        ))}
      </div>
      {value.tur === 'qisman' && (
        <label className="kop-foiz">{t("Hozir to'landi")}<SummaInput value={value.summa} onChange={(e) => onChange({ ...value, summa: e.target.value })} /></label>
      )}
      {ortiq ? <p className="ogoh-matn" role="status">{t("To'langan summa xarid summasidan ({s}) katta.", { s: som(xarid) })}</p>
        : <p className="malumot">{xarid > 0
          ? (qarz > 0 ? t('Xarid: {x}. Yetkazib beruvchiga qarz: {q}.', { x: som(xarid), q: som(qarz) }) : t("Xarid: {x}. Qarz qolmaydi.", { x: som(xarid) }))
          : t("Tannarx kiritilmagan — qarz yozilmaydi.")} {t('Pul kassadan chiqmaydi.')}</p>}
    </div>
  )
}
