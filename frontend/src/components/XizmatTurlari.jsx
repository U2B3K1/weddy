import { useCallback, useEffect, useState } from 'react'
import SummaInput from './SummaInput'
import { som, xatoMatni, xizmatTuriOzgartir, xizmatTuriQosh, xizmatTurlari } from '../api'
import { t } from '../lugat'

// Salonchi xizmatlari katalogi (makiyaj, soch turmagi...): standart narx va tannarx (salonchiga hisoblangan haq).
// Narxni faqat rahbar o'zgartiradi; eski zakazlardagi narx o'zgarmaydi. Pul salonchiga hozircha berilmaydi.
export default function XizmatTurlari() {
  const [royxat, setRoyxat] = useState(null)
  const [xabar, setXabar] = useState('')
  const [yangi, setYangi] = useState({ nomi: '', narx: '', tannarx: '' })
  const [tahrir, setTahrir] = useState(null)  // { id, nomi, narx, tannarx }
  const [band, setBand] = useState(false)  // ikki marta tez bosish ikkinchi so'rov yubormasin
  const yukla = useCallback(() => xizmatTurlari({ hammasi: 1 }).then(setRoyxat), [])
  useEffect(() => { yukla().catch((e) => setXabar(xatoMatni(e))) }, [yukla])
  const bajar = async (fn) => {
    if (band) return false
    setXabar(''); setBand(true)
    try { await fn(); await yukla().catch(() => {}); return true } catch (e) { setXabar(xatoMatni(e)); return false } finally { setBand(false) }
  }
  const qosh = async () => {
    const ok = await bajar(() => xizmatTuriQosh({ nomi: yangi.nomi.trim(), narx: Number(yangi.narx) || 0, tannarx: Number(yangi.tannarx) || 0 }))
    if (ok) setYangi({ nomi: '', narx: '', tannarx: '' })
  }
  const saqla = async () => {
    const ok = await bajar(() => xizmatTuriOzgartir(tahrir.id, { nomi: tahrir.nomi.trim(), narx: Number(tahrir.narx) || 0, tannarx: Number(tahrir.tannarx) || 0 }))
    if (ok) setTahrir(null)
  }
  return (
    <section className="blok xizmat-turlari" aria-label={t('Salonchi xizmatlari')}>
      <h3 className="sanoq-panel-nom">{t('Salonchi xizmatlari')}</h3>
      <p className="soz-izoh">{t("Makiyaj va boshqa xizmatlar: mijozga narx va salonchiga hisoblangan haq (tannarx). Narx o'zgarsa, eski zakazlar o'zgarmaydi. Salonchiga pul berish hozircha yo'q.")}</p>
      {xabar && <p className="amal-xabar xato" role="alert">{xabar}</p>}
      {royxat && royxat.length === 0 && <p className="malumot">{t("Hali xizmat yo'q. Pastdan birinchisini qo'shing.")}</p>}
      {royxat && royxat.length > 0 && (
        <ul className="xizmat-royxat">
          {royxat.map((x) => (
            <li key={x.id} className={x.faol ? '' : 'r2s-nofaol'}>
              {tahrir?.id === x.id ? (
                <div className="xizmat-forma">
                  <input value={tahrir.nomi} maxLength={100} aria-label={t('Xizmat nomi')} onChange={(e) => setTahrir({ ...tahrir, nomi: e.target.value })} />
                  <SummaInput value={tahrir.narx} aria-label={t('Narxi')} placeholder={t('Narxi')} onChange={(e) => setTahrir({ ...tahrir, narx: e.target.value })} />
                  <SummaInput value={tahrir.tannarx} aria-label={t('Tannarxi')} placeholder={t('Tannarxi')} onChange={(e) => setTahrir({ ...tahrir, tannarx: e.target.value })} />
                  <button type="button" disabled={band || !tahrir.nomi.trim()} onClick={saqla}>{t('Saqlash')}</button>
                  <button type="button" className="ikkinchi" onClick={() => setTahrir(null)}>{t('Bekor qilish')}</button>
                </div>
              ) : (
                <>
                  <span className="soz-matn"><b>{x.nomi}{!x.faol && <span className="soz-holat yopiq salonchi-holat">{t('Nofaol')}</span>}</b>
                    <small>{t('Narx {a} · tannarx {b}', { a: som(x.narx), b: som(x.tannarx) })}</small></span>
                  <button type="button" className="ikkinchi kichik" onClick={() => setTahrir({ id: x.id, nomi: x.nomi, narx: String(x.narx), tannarx: String(x.tannarx) })}>{t('Tahrirlash')}</button>
                  <button type="button" className="havola" disabled={band} onClick={() => bajar(() => xizmatTuriOzgartir(x.id, { faol: !x.faol }))}>{x.faol ? t("O'chirib qo'yish") : t('Faollashtirish')}</button>
                </>
              )}
            </li>
          ))}
        </ul>
      )}
      <div className="xizmat-forma xizmat-yangi">
        <input value={yangi.nomi} maxLength={100} aria-label={t('Xizmat nomi')} placeholder={t('Xizmat nomi (masalan: Makiyaj)')} onChange={(e) => setYangi({ ...yangi, nomi: e.target.value })} />
        <SummaInput value={yangi.narx} aria-label={t('Narxi')} placeholder={t('Narxi')} onChange={(e) => setYangi({ ...yangi, narx: e.target.value })} />
        <SummaInput value={yangi.tannarx} aria-label={t('Tannarxi')} placeholder={t('Tannarxi')} onChange={(e) => setYangi({ ...yangi, tannarx: e.target.value })} />
        <button type="button" disabled={band || !yangi.nomi.trim()} onClick={qosh}>{t("Qo'shish")}</button>
      </div>
    </section>
  )
}
