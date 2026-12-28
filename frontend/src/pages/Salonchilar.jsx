import { faqatOzgargan } from '../ozgargan'
import { useCallback, useEffect, useRef, useState } from 'react'
import NavIkona from '../components/NavIkona'
import Tasma from '../components/Tasma'
import Oyna from '../components/Oyna'
import { guruhla, salonchi, salonchilar, salonchiOzgartir, salonchiQosh, telefonMatni, xatoMatni } from '../api'
import KpiFiltr from '../components/KpiFiltr'
import XizmatTurlari from '../components/XizmatTurlari'
import { BoshAmal } from '../components/BoshJoy'
import { Belgi } from '../components/ZakazQatorlari'
import { oyKunli } from '../components/kalendar/sana'
import { t, tn } from '../lugat'

// 4.6: salonchilar (makiyaj ustalari) bazasi. Komissiya berilmaydi — faqat statistika.
// Kanvas (MijozSalonchiShisha): rahbarga — 3 ko'rsatkich, chapda «Kim ko'p mijoz olib keladi» reytingi, o'ngda tanlangan salonchi
// (statistika, aloqa, olib kelgan mijozlari). Sotuvchiga — faqat ro'yxat; bosilsa tahrir oynasi. Qo'shish va tahrir — `Oyna` da.
const BOSH_FORMA = { ism: '', telefon: '', instagram: '', salon_nomi: '', manzil: '', izoh: '' }
const salonchiForma = (s) => Object.fromEntries(Object.keys(BOSH_FORMA).map((k) => [k, s[k] || '']))
const boshHarf = (ism) => String(ism || '?').trim().split(/\s+/).slice(0, 2).map((s) => s.charAt(0).toUpperCase()).join('')
const kunOy = (s) => { if (!s) return '—'; const [, m, d] = String(s).split('-'); return `${Number(d)} ${oyKunli(Number(m) - 1)}` }
const oraliq = (a, b) => { if (!a) return ''; const [, m1, d1] = a.split('-'); const [, m2, d2] = (b || a).split('-'); return m1 === m2 ? `${Number(d1)} – ${Number(d2)} ${oyKunli(Number(m1) - 1)}` : `${kunOy(a)} – ${kunOy(b)}` }
const instagramNomi = (h) => { const m = /instagram\.com\/([^/?]+)/.exec(h || ''); return m ? `@${m[1]}` : h }

export default function Salonchilar({ rahbar }) {
  const [royxat, setRoyxat] = useState(null)
  const [xabar, setXabar] = useState({ turi: '', matn: '' })
  const [q, setQ] = useState('')
  const [oyna, setOyna] = useState(null)  // 'yangi' | salonchi (tahrir)
  const [tanlangan, setTanlangan] = useState(null)
  const [keng, setKeng] = useState(() => window.matchMedia('(min-width: 1024px)').matches)
  useEffect(() => {
    const m = window.matchMedia('(min-width: 1024px)'); const h = (e) => setKeng(e.matches)
    m.addEventListener('change', h); return () => m.removeEventListener('change', h)
  }, [])
  const [tYangi, setTYangi] = useState(0)  // tafsilotni qayta yuklash belgisi

  const yukla = useCallback(() => salonchilar(rahbar ? { hammasi: 1 } : {}).then(setRoyxat), [rahbar])
  useEffect(() => { yukla().catch((e) => setXabar({ turi: 'xato', matn: xatoMatni(e) })) }, [yukla])

  const bajar = async (fn, ok) => {
    setXabar({ turi: '', matn: '' })
    try { await fn(); setXabar({ turi: 'ok', matn: ok }); await yukla().catch(() => {}); setTYangi((n) => n + 1); return true } catch (e) {
      setXabar({ turi: 'xato', matn: xatoMatni(e) }); return false
    }
  }
  const qidir = q.trim().toLowerCase()
  // reyting: ko'p mijoz olib kelgani tepada (rahbar), nofaollar oxirida
  const tartib = [...(royxat || [])].sort((a, b) => (b.faol - a.faol) || ((b.mijozlar_soni || 0) - (a.mijozlar_soni || 0)) || ((b.tushum || 0) - (a.tushum || 0)) || a.ism.localeCompare(b.ism))
  const korinadi = tartib.filter((x) => !qidir || [x.ism, x.salon_nomi, x.telefon, x.instagram].some((v) => String(v || '').toLowerCase().includes(qidir)))
  const maks = Math.max(1, ...tartib.map((x) => x.mijozlar_soni || 0))
  const faollar = tartib.filter((x) => x.faol).length
  const jamiMijoz = tartib.reduce((s, x) => s + (x.mijozlar_soni || 0), 0)
  const jamiSumma = tartib.reduce((s, x) => s + (x.tushum || 0), 0)
  const joriyId = rahbar ? (tanlangan ?? (keng ? korinadi[0]?.id ?? null : null)) : null
  const bos = (x) => (rahbar ? setTanlangan(x.id) : setOyna(x))

  return (
    <div className="stack salonchi-sahifa">
      <BoshAmal>
        <button type="button" className="bosh-tugma" onClick={() => setOyna('yangi')}><NavIkona nom="qosh" className="tugma-ikon" />{t("Salonchi qo'shish")}</button>
      </BoshAmal>
      {xabar.matn && <p className={`amal-xabar${xabar.turi === 'xato' ? ' xato' : ''}`} role="status">{xabar.matn}</p>}
      {rahbar && (
        <section className="dash-kpi libos-kpi yb-kpi" aria-label={t("Salonchilar ko'rsatkichlari")}>
          <KpiFiltr nom={t('Salonchilar')} son={tartib.length} ikon="foiz" rang="tilla" izoh={t('{a} faol · {b} nofaol', { a: faollar, b: tartib.length - faollar })} />
          <KpiFiltr nom={t('Ular olib kelgan mijozlar')} son={jamiMijoz} ikon="mijoz" rang="kok" izoh={t('zakazda salonchi belgilangan')} />
          <KpiFiltr nom={t('Shu mijozlar zakazlari')} son={guruhla(jamiSumma)} ikon="tushum" rang="yashil" izoh={t('komissiya berilmaydi')} />
        </section>
      )}
      {rahbar && <XizmatTurlari />}
      <div className={`yb-ikki salonchi-ikki${joriyId == null ? ' bitta' : ''}`}>
        <section className="blok salonchi-royxat" aria-label={t("Salonchilar ro'yxati")}>
          <div className="sanoq-panel-bosh">
            <h3 className="sanoq-panel-nom"><Belgi nom="foiz" className="tugma-ikon" />{rahbar ? t("Kim ko'p mijoz olib keladi") : t('Salonchilar')}</h3>
            <label className="qidiruv-maydon">
              <NavIkona nom="qidiruv" className="tugma-ikon" />
              <input type="search" className="jadval-qidiruv" aria-label={t('Salonchi qidirish')} placeholder={t('Ism, salon yoki telefon')} value={q} onChange={(e) => setQ(e.target.value)} />
            </label>
          </div>
          {royxat && royxat.length === 0 && (
            <div className="jadval-bosh r2s-bosh">
              <p>{t("Hali salonchi yo'q. Salonchi — mijoz olib keladigan makiyaj ustasi yoki boshqa salon. Zakazda belgilansa, kim qancha mijoz olib kelgani shu yerda ko'rinadi.")}</p>
            </div>
          )}
          {royxat && royxat.length > 0 && korinadi.length === 0 && <p className="malumot jadval-bosh">{t("Bu qidiruv bo'yicha salonchi yo'q.")}</p>}
          {korinadi.length > 0 && (
            <Tasma className="jadval-ora" pastki={48}>
              <table className="r2s-jadval salonchi-jadval">
                <thead>
                  <tr><th>{t('Salonchi')}</th><th className="tor-yashir">{t('Telefon')}</th>
                    {rahbar && <><th>{t('Mijozlar')}</th><th className="ong">{t('Zakazlar')}</th></>}</tr>
                </thead>
                <tbody>
                  {korinadi.map((x, i) => (
                    <tr key={x.id} className={`${x.faol ? '' : 'r2s-nofaol'}${joriyId === x.id ? ' tanlangan' : ''}`} onClick={() => bos(x)}>
                      <td>
                        <button type="button" className="salonchi-nom" aria-pressed={rahbar ? joriyId === x.id : undefined} onClick={(e) => { e.stopPropagation(); bos(x) }}>
                          {rahbar && <span className={`salonchi-orin o${i + 1}`} aria-label={t("{n}-o'rin", { n: i + 1 })}>{i + 1}</span>}
                          <span className="soz-avatar" aria-hidden="true">{boshHarf(x.ism)}</span>
                          <span className="soz-matn"><b>{x.ism}{!x.faol && <span className="soz-holat yopiq salonchi-holat">{t('Nofaol')}</span>}</b>
                            <small>{[x.salon_nomi, x.manzil].filter(Boolean).join(' · ') || '—'}</small></span>
                        </button>
                      </td>
                      <td className="tor-yashir">{x.telefon ? <a href={`tel:${x.telefon}`} onClick={(e) => e.stopPropagation()}>{telefonMatni(x.telefon)}</a> : <span className="soz-mute">—</span>}</td>
                      {rahbar && (
                        <>
                          <td><span className="salonchi-bar"><i style={{ width: `${Math.round(((x.mijozlar_soni || 0) * 100) / maks)}%` }} /></span><b className="salonchi-son">{x.mijozlar_soni}</b></td>
                          <td className="ong"><b>{guruhla(x.tushum)}</b></td>
                        </>
                      )}
                    </tr>
                  ))}
                </tbody>
              </table>
            </Tasma>
          )}
          <p className="aks-t-izoh"><NavIkona nom="yordam" className="tugma-ikon" />{t('Salonchi — mijoz olib keladigan makiyaj ustasi yoki boshqa salon. Zakazda belgilansa, shu yerda hisoblanadi.')}
            {rahbar && ` ${t("Mijozlar davrdan qat'i nazar; summa — to'liq to'langan zakazlar; komissiya berilmaydi — faqat statistika.")}`}</p>
        </section>
        {joriyId != null && (
          <SalonchiTafsilot key={`${joriyId}-${tYangi}`} id={joriyId} onTahrir={(s) => setOyna(s)} onYop={keng ? null : () => setTanlangan(null)}
            onFaol={(s) => bajar(() => salonchiOzgartir(s.id, { faol: !s.faol }), s.faol ? t('Nofaol qilindi.') : t('Faollashtirildi.'))} />
        )}
      </div>
      {oyna === 'yangi' && (
        <Oyna sarlavha={t("Salonchi qo'shish")} onYop={() => setOyna(null)} xato={xabar.turi === 'xato' ? xabar.matn : ''}>
          <SalonchiMaydonlar boshlangich={BOSH_FORMA} tugma={t("Qo'shish")}
            onSaqla={(b) => bajar(() => salonchiQosh(b), t("Salonchi qo'shildi.")).then((ok) => { if (ok) setOyna(null); return ok })} />
        </Oyna>
      )}
      {oyna && oyna !== 'yangi' && (
        <Oyna sarlavha={oyna.ism} onYop={() => setOyna(null)} xato={xabar.turi === 'xato' ? xabar.matn : ''}>
          <SalonchiMaydonlar tugma={t('Saqlash')}
            boshlangich={salonchiForma(oyna)}
            onSaqla={(b) => bajar(() => salonchiOzgartir(oyna.id, faqatOzgargan(b, salonchiForma(oyna))), t('Salonchi saqlandi.')).then((ok) => { if (ok) setOyna(null); return ok })} />
          <div className="qator r2s-qoshimcha">
            {oyna.instagram && <a className="tugma-havola" href={oyna.instagram} target="_blank" rel="noreferrer">Instagram</a>}
            <button type="button" className="ikkinchi kichik"
              onClick={() => bajar(() => salonchiOzgartir(oyna.id, { faol: !oyna.faol }), oyna.faol ? t('Nofaol qilindi.') : t('Faollashtirildi.')).then((ok) => ok && setOyna(null))}>
              {oyna.faol ? t('Nofaol qilish') : t('Faollashtirish')}
            </button>
          </div>
          {oyna.faol && <p className="malumot">{t('Nofaol salonchi yangi zakazda tanlanmaydi; statistikasi saqlanadi.')}</p>}
        </Oyna>
      )}
    </div>
  )
}

// O'ng panel (faqat rahbar): statistika, aloqa va shu salonchi olib kelgan mijozlarning zakazlari
function SalonchiTafsilot({ id, onTahrir, onFaol, onYop }) {
  const [d, setD] = useState(null)
  const [xato, setXato] = useState('')
  const [toliq, setToliq] = useState(false)
  useEffect(() => { salonchi(id).then(setD).catch((e) => setXato(xatoMatni(e))) }, [id])
  if (!d) return <section className="blok yb-tafsilot">{xato ? <p className="xato">{xato}</p> : <p className="malumot">{t('Yuklanmoqda…')}</p>}</section>
  const zz = toliq ? d.zakazlar : d.zakazlar.slice(0, 3)
  return (
    <section className="blok yb-tafsilot salonchi-tafsilot" aria-label={t('{nom} tafsiloti', { nom: d.ism })}>
      <div className="aks-t-bosh">
        <span className="soz-avatar katta" aria-hidden="true">{boshHarf(d.ism)}</span>
        <div>
          <h3>{d.ism}</h3>
          <p>{[d.salon_nomi, d.manzil].filter(Boolean).join(' · ') || t('salon nomi kiritilmagan')}</p>
          <span className="salonchi-yorliqlar">
            <span className={`soz-holat ${d.faol ? 'yashil' : 'yopiq'}`}>{d.faol ? t('Faol') : t('Nofaol')}</span>
            {d.izoh && <span className="soz-holat yopiq">{d.izoh}</span>}
          </span>
        </div>
        {onYop && <button type="button" className="ikon-tugma" aria-label={t('Yopish')} onClick={onYop}><NavIkona nom="yop" className="tugma-ikon" /></button>}
      </div>
      <div className="yb-uch salonchi-uch">
        <div><span>{t('Mijozlar')}</span><b>{d.mijozlar_soni}</b></div>
        <div><span>{t('Zakazlar')}</span><b>{guruhla(d.tushum)}</b></div>
        <div><span>{t('Oxirgisi')}</span><b>{kunOy(d.oxirgi)}</b></div>
      </div>
      <div className="aks-t-qatorlar">
        <div className="aks-t-q"><span>{t('Telefon')}</span><b>{d.telefon ? <a href={`tel:${d.telefon}`}>{telefonMatni(d.telefon)}</a> : '—'}</b></div>
        <div className="aks-t-q"><span>Instagram</span><b>{d.instagram ? <a className="salonchi-insta" href={d.instagram} target="_blank" rel="noreferrer">{instagramNomi(d.instagram)}</a> : '—'}</b></div>
        <div className="aks-t-q"><span>{t('Manzil')}</span><b>{d.manzil || '—'}</b></div>
      </div>
      <div className="yb-bolim-bosh"><h4>{t('Olib kelgan mijozlari')}</h4><small>{d.zakazlar.length ? t('oxirgilari') : ''}</small></div>
      {d.zakazlar.length === 0 ? <p className="soz-izoh">{t('Hali zakazda belgilanmagan.')}</p> : (
        <div className="salonchi-zakazlar">
          {zz.map((z) => (
            <div key={z.id} className="salonchi-z">
              <span className="soz-avatar" aria-hidden="true">{boshHarf(z.mijoz)}</span>
              <span className="soz-matn"><b>{z.mijoz}</b><small>#{z.raqam}{z.liboslar ? ` · ${z.liboslar}` : ''} · {oraliq(z.olib_ketish, z.qaytarish)}</small></span>
              <b className="salonchi-z-summa">{guruhla(z.jami)}</b>
            </div>
          ))}
        </div>
      )}
      {!toliq && d.zakazlar.length > 3 && (
        <p className="sanoq-yana">{tn(d.zakazlar.length - 3, 'yana {n} ta zakaz')} · <button type="button" className="havola" onClick={() => setToliq(true)}>{t("hammasini ko'rsatish")}</button></p>
      )}
      <div className="salonchi-amallar">
        <button type="button" className="ikkinchi kichik" onClick={() => onTahrir(d)}>{t('Tahrirlash')}</button>
        <button type="button" className="havola" onClick={() => onFaol(d)}>{d.faol ? t('Nofaol qilish') : t('Faollashtirish')}</button>
      </div>
      <p className="soz-izoh">{t('Nofaol salonchi yangi zakazda tanlanmaydi; statistikasi saqlanadi.')}</p>
    </section>
  )
}

function SalonchiMaydonlar({ boshlangich, tugma, onSaqla }) {
  const [f, setF] = useState(boshlangich)
  const [band, setBand] = useState(false)  // (609) so'rov ketayotganda ikkinchi bosish ikkinchi salonchi yaratmasin
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })
  const saqla = async () => { setBand(true); try { await onSaqla({ ...f, ism: f.ism.trim() }) } finally { setBand(false) } }
  return (
    <div className="stack">
      <label>{t('Ism *')}<input value={f.ism} maxLength={200} onChange={set('ism')} /></label>
      <div className="libos-narxlar">
        <label>{t('Telefon')}<input inputMode="tel" value={f.telefon} placeholder={t('masalan: +998 90 123 45 67')} onChange={set('telefon')} /></label>
        <label>{t('Instagram (@nomi yoki havola)')}<input value={f.instagram} onChange={set('instagram')} /></label>
      </div>
      <div className="libos-narxlar">
        <label>{t('Salon nomi')}<input value={f.salon_nomi} onChange={set('salon_nomi')} /></label>
        <label>{t('Manzil')}<input value={f.manzil} onChange={set('manzil')} /></label>
      </div>
      <label>{t('Izoh')}<input value={f.izoh} maxLength={300} onChange={set('izoh')} /></label>
      <button disabled={!f.ism.trim() || band} onClick={saqla}>{band ? t('Saqlanmoqda…') : tugma}</button>
      {!f.ism.trim() && <p className="malumot">{t("To'ldiring: {nima}", { nima: t('Ism') })}</p>}
    </div>
  )
}

// onYuborish: true/false qaytaradi yoki xato otadi — xato forma ichida ko'rsatiladi
// (yangi zakazda forma sahifa pastida, tepadagi xabar ko'rinmay qolardi).
export function SalonchiForma({ onYuborish, ochiq }) {
  const [f, setF] = useState({})
  const [yuborilmoqda, setYuborilmoqda] = useState(false)
  const [xato, setXato] = useState('')
  const quti = useRef(null)
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })
  const yubor = async () => {
    setXato(''); setYuborilmoqda(true)
    try {
      if (await onYuborish({ ...f, ism: f.ism.trim() })) { setF({}); if (!ochiq && quti.current) quti.current.open = false }
    } catch (e) { setXato(xatoMatni(e)) } finally { setYuborilmoqda(false) }
  }
  return (
    <details ref={quti} className="blok amal" open={ochiq}>
      <summary>{t("Salonchi qo'shish")}</summary>
      <div className="stack">
        <label>{t('Ism *')}<input value={f.ism || ''} onChange={set('ism')} /></label>
        <label>{t('Telefon')}<input inputMode="tel" value={f.telefon || ''} onChange={set('telefon')} /></label>
        <label>{t('Instagram (@nomi yoki havola)')}<input value={f.instagram || ''} onChange={set('instagram')} /></label>
        <label>{t('Salon nomi')}<input value={f.salon_nomi || ''} onChange={set('salon_nomi')} /></label>
        <label>{t('Manzil')}<input value={f.manzil || ''} onChange={set('manzil')} /></label>
        {xato && <p className="xato">{xato}</p>}
        <button type="button" disabled={!f.ism?.trim() || yuborilmoqda} onClick={yubor}>
          {yuborilmoqda ? t("Qo'shilmoqda…") : t("Qo'shish")}
        </button>
      </div>
    </details>
  )
}
