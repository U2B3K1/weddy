import { useCallback, useEffect, useState } from 'react'
import { som, tayyorChegirmaOzgartir, tayyorChegirmaQosh, tayyorChegirmalarHammasi, xatoMatni } from '../api'
import SummaInput from './SummaInput'
import { SPanel, Yorliq } from './SozlamaUI'
import { t } from '../lugat'
import { serverNomi } from '../nomlar'

const qiymat = (ch) => (ch.foiz != null ? `${Number(ch.foiz)}%` : som(ch.summa))

// FT-11.7: rahbar oldindan tasdiqlagan chegirmalar — sotuvchi zakazda tanlasa tasdiqsiz qo'llanadi.
// Kanvas: panel, har chegirma — qator «nom · qiymat» va «Tahrirlash»; «Qo'shish» — panel tepasida.
export default function TayyorChegirmalar() {
  const [royxat, setRoyxat] = useState([])
  const [f, setF] = useState({ nomi: '', turi: 'foiz', qiymat: '' })
  const [xabar, setXabar] = useState({ turi: '', matn: '' })
  const [forma, setForma] = useState(false)
  const [ochiq, setOchiq] = useState(null)  // tahrirlanayotgan chegirma id si (saqlangach ham ochiq qoladi)

  const yukla = useCallback(() => tayyorChegirmalarHammasi().then(setRoyxat), [])
  useEffect(() => { yukla().catch((e) => setXabar({ turi: 'xato', matn: xatoMatni(e) })) }, [yukla])

  const bajar = async (fn, ok) => {
    setXabar({ turi: '', matn: '' })
    try { await fn(); setXabar({ turi: 'ok', matn: ok }); await yukla().catch(() => {}); return true } catch (e) {
      setXabar({ turi: 'xato', matn: xatoMatni(e) }); return false
    }
  }
  const tana = (x) => ({ nomi: x.nomi.trim(), ...(x.turi === 'foiz' ? { foiz: x.qiymat, summa: null } : { summa: Number(x.qiymat), foiz: null }) })
  const yaroqli = (x) => x.nomi.trim() && Number(x.qiymat) > 0 && (x.turi !== 'foiz' || Number(x.qiymat) <= 100)
  const qosh = () => {
    const b = tana(f)
    if (b.foiz === null) delete b.foiz; else delete b.summa
    return bajar(() => tayyorChegirmaQosh(b), t("Tayyor chegirma qo'shildi.")).then((ok) => { if (ok) { setF({ nomi: '', turi: 'foiz', qiymat: '' }); setForma(false) } })
  }

  return (
    <SPanel id="chegirmalar" ikon="foiz" nomi={t('Tayyor chegirmalar')} izoh={t("Sotuvchi bir bosishda beradi — rahbar tasdig'isiz")}
      ong={<button type="button" className="ikkinchi kichik" aria-expanded={forma} onClick={() => setForma(!forma)}>{forma ? t('Yopish') : t("Chegirma qo'shish")}</button>}>
      {xabar.matn && <p className={xabar.turi === 'xato' ? 'xato' : 'soz-izoh'}>{xabar.matn}</p>}
      {forma && (
        <div className="soz-tahrir soz-qosh">
          <input placeholder={t('Nomi (masalan, Doimiy mijoz)')} aria-label={t('Chegirma nomi')} value={f.nomi} maxLength={100} onChange={(e) => setF({ ...f, nomi: e.target.value })} />
          <div className="soz-tugmalar">
            <select className="soz-tanlov" value={f.turi} aria-label={t('Chegirma turi')} onChange={(e) => setF({ ...f, turi: e.target.value, qiymat: '' })}>
              <option value="foiz">{t('Foiz, %')}</option><option value="summa">{t("Summa, so'm")}</option>
            </select>
            {f.turi === 'foiz'
              ? <input type="number" min="1" max="100" value={f.qiymat} aria-label={t('Qiymat')} onChange={(e) => setF({ ...f, qiymat: e.target.value })} />
              : <SummaInput value={f.qiymat} aria-label={t('Qiymat')} onChange={(e) => setF({ ...f, qiymat: e.target.value })} />}
            <button type="button" className="kichik" disabled={!yaroqli(f)} onClick={qosh}>{t("Qo'shish")}</button>
          </div>
        </div>
      )}
      {royxat.length === 0 && <p className="soz-izoh">{t("Tayyor chegirma yo'q.")}</p>}
      {royxat.map((ch) => (
        <Qator key={ch.id} ch={ch} tana={tana} yaroqli={yaroqli} ochiq={ochiq === ch.id} onOch={() => setOchiq(ochiq === ch.id ? null : ch.id)}
          onSaqla={(b, ok) => bajar(() => tayyorChegirmaOzgartir(ch.id, b), ok)} />
      ))}
      <p className="soz-izoh">{t("Ro'yxatda yo'q chegirma (masalan, sotuvchining o'z taklifi) rahbar tasdig'iga boradi.")}</p>
    </SPanel>
  )
}

function Qator({ ch, tana, yaroqli, ochiq, onOch, onSaqla }) {
  const [f, setF] = useState({ nomi: ch.nomi, turi: ch.foiz != null ? 'foiz' : 'summa', qiymat: ch.foiz != null ? Number(ch.foiz) : ch.summa })
  return (
    <div className={`tasdiq soz-royxat-q${ch.faol ? '' : ' bajarilgan'}`}>
      <div className="soz-qator">
        <span className="soz-matn"><b>{serverNomi(ch.nomi)} · {qiymat(ch)}</b><small>{ch.faol ? t('Sotuvchi zakazda tanlaydi') : t("nofaol — sotuvchiga ko'rinmaydi")}</small></span>
        <span className="soz-ong">
          {!ch.faol && <Yorliq>{t('Nofaol')}</Yorliq>}
          <button type="button" className="havola" aria-expanded={ochiq} onClick={onOch}>{t('Tahrirlash')}</button>
        </span>
      </div>
      {ochiq && (
        <div className="soz-tahrir">
          <div className="soz-tugmalar">
            <input value={f.nomi} maxLength={100} aria-label={t('Nomi')} onChange={(e) => setF({ ...f, nomi: e.target.value })} />
            <select className="soz-tanlov" value={f.turi} aria-label={t('Chegirma turi')} onChange={(e) => setF({ ...f, turi: e.target.value, qiymat: '' })}>
              <option value="foiz">%</option><option value="summa">{t("so'm")}</option>
            </select>
            {f.turi === 'foiz'
              ? <input type="number" min="1" value={f.qiymat} aria-label={t('Qiymat')} onChange={(e) => setF({ ...f, qiymat: e.target.value })} />
              : <SummaInput value={f.qiymat} aria-label={t('Qiymat')} onChange={(e) => setF({ ...f, qiymat: e.target.value })} />}
          </div>
          <div className="soz-tugmalar">
            <button type="button" className="kichik" disabled={!yaroqli(f)} onClick={() => onSaqla(tana(f), t('Chegirma saqlandi.'))}>{t('Saqlash')}</button>
            <button type="button" className="ikkinchi kichik" onClick={() => onSaqla({ faol: !ch.faol }, ch.faol ? t('Nofaol qilindi.') : t('Faollashtirildi.'))}>
              {ch.faol ? t('Nofaol qilish') : t('Faollashtirish')}
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
