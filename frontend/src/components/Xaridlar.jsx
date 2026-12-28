import { useCallback, useEffect, useState } from 'react'
import KpiFiltr from './KpiFiltr'
import NavIkona from './NavIkona'
import Tasdiq from './Tasdiq'
import { qisqa } from './DashMaket'
import { Belgi } from './ZakazQatorlari'
import { oyKunli } from './kalendar/sana'
import { guruhla, xarid as xaridOl, xaridOzgartir, xaridQaytaBol, xaridlar as xaridlarOl, xatoMatni } from '../api'
import { t, tn } from '../lugat'

// Xaridlar (egasi, 2026-12-11): bir narxga olingan liboslar to'plami — masalan, bir salonning hamma liboslari. Qaysi libos
// qanchaligi noma'lum: jami summa ijara narxiga qarab bo'lingan. Bu yerda — har xarid o'zini qanchalik oqlagani:
// qaytgan pul = liboslarning ijara tushumi + sotilganlari puli. Xarid yopiq: keyin keltirilgan liboslar — yangi xarid.
const sanaQisqa = (s) => { if (!s) return ''; const [y, m, d] = String(s).slice(0, 10).split('-'); return `${Number(d)} ${oyKunli(Number(m) - 1)} ${y}` }
const HOLAT = {
  bosh: t("Bo'sh"), tasdiq_kutilmoqda: t('Tasdiq kutilmoqda'), tozalashda: t('Tozalashda'), tamirda: t("Ta'mirda"),
  sotildi: t('Sotildi'), hisobdan_chiqarildi: t('Hisobdan chiqarildi'), arxiv: t('Arxiv'),
}

function Chiziq({ foiz }) {
  const f = Math.max(0, Math.min(foiz ?? 0, 100))
  return (
    <span className={`xr-chiziq${(foiz ?? 0) >= 100 ? ' toldi' : ''}`} role="img" aria-label={t('{p}% qoplandi', { p: foiz ?? 0 })}>
      <span style={{ width: `${f}%` }} />
    </span>
  )
}

export default function Xaridlar() {
  const [royxat, setRoyxat] = useState(null)
  const [ochiq, setOchiq] = useState(null)
  const [xabar, setXabar] = useState({ turi: '', matn: '' })
  const [keng, setKeng] = useState(() => window.matchMedia('(min-width: 1024px)').matches)
  useEffect(() => {
    const m = window.matchMedia('(min-width: 1024px)'); const h = (e) => setKeng(e.matches)
    m.addEventListener('change', h); return () => m.removeEventListener('change', h)
  }, [])
  const yukla = useCallback(() => xaridlarOl().then(setRoyxat), [])
  useEffect(() => { yukla().catch((e) => setXabar({ turi: 'xato', matn: xatoMatni(e) })) }, [yukla])
  const bajar = async (fn, ok) => {
    setXabar({ turi: '', matn: '' })
    try { await fn(); setXabar({ turi: 'ok', matn: ok }); await yukla().catch(() => {}); return true } catch (e) {
      setXabar({ turi: 'xato', matn: xatoMatni(e) }); return false
    }
  }
  // nomli xaridlar tepada (egasi kiritgan), keyin avtomatik to'plamlar; ichida — yangisi tepada
  const tartib = [...(royxat || [])].sort((a, b) => Number(b.nomli) - Number(a.nomli) || String(b.sana).localeCompare(String(a.sana)))
  const jamiXarid = tartib.reduce((s, x) => s + x.xarid, 0)
  const jamiQaytdi = tartib.reduce((s, x) => s + x.qaytdi, 0)
  const qoplangan = tartib.filter((x) => x.xarid && x.qaytdi >= x.xarid).length
  const joriyId = ochiq ?? (keng ? tartib[0]?.id ?? null : null)

  return (
    <div className="stack yb-sahifa xr-sahifa">
      {xabar.matn && joriyId == null && <p className={`amal-xabar${xabar.turi === 'xato' ? ' xato' : ''}`}>{xabar.matn}</p>}
      <section className="dash-kpi libos-kpi yb-kpi" aria-label={t("Xaridlar ko'rsatkichlari")}>
        <KpiFiltr nom={t('Xaridlarga ketgan')} son={qisqa(jamiXarid)} ikon="hamyon" rang="tilla" izoh={tn(tartib.length, '{n} ta xarid')} />
        <KpiFiltr nom={t('Qaytgan pul')} son={qisqa(jamiQaytdi)} ikon="bajarildi" rang="yashil"
          izoh={jamiXarid ? t('{p}% qoplandi', { p: Math.round(jamiQaytdi / jamiXarid * 100) }) : '—'} />
        <KpiFiltr nom={t("O'zini oqlagan")} son={`${qoplangan} / ${tartib.length}`} ikon="foiz" rang="pushti" izoh={t("to'liq qoplangan xaridlar")} />
      </section>
      <div className={`yb-ikki${joriyId == null ? ' bitta' : ''}`}>
        <section className="blok yb-royxat" aria-label={t('Xaridlar')}>
          <div className="sanoq-panel-bosh">
            <h3 className="sanoq-panel-nom"><Belgi nom="libos" className="tugma-ikon" />{t('Xaridlar')}</h3>
            <small>{t('yangisi tepada')}</small>
          </div>
          {royxat && royxat.length === 0 && (
            <p className="malumot jadval-bosh">{t("Hali xarid yo'q. «Ro'yxat»da liboslarni belgilab «Xarid qilib yozish» ni tanlang yoki ko'plab qo'shishda xarid nomini yozing.")}</p>
          )}
          {tartib.map((x) => (
            <div key={x.id} className={`yetkazib-qator${joriyId === x.id ? ' tanlangan' : ''}`}>
              <button type="button" className="yb-tugma xr-tugma" aria-pressed={joriyId === x.id} onClick={() => { setOchiq(x.id); setXabar({ turi: '', matn: '' }) }}>
                <span className="soz-matn">
                  <b>{x.nomi}</b>
                  <small>{[sanaQisqa(x.sana), x.yetkazib_beruvchi, tn(x.soni, '{n} ta libos')].filter(Boolean).join(' · ')}</small>
                  <Chiziq foiz={x.foiz} />
                </span>
                <span className="yb-qarz">
                  <b className={x.foiz >= 100 ? 'yashil' : ''}>{x.foiz != null ? `${x.foiz}%` : '—'}</b>
                  <small>{t('{a} dan {b}', { a: qisqa(x.xarid), b: qisqa(x.qaytdi) })}</small>
                </span>
              </button>
            </div>
          ))}
          <p className="aks-t-izoh"><NavIkona nom="yordam" className="tugma-ikon" />{t("Qaytgan pul = liboslarning ijara tushumi + sotilgan liboslar puli. Xarid summasi liboslarga ijara narxiga qarab bo'linib, tannarx bo'lib yozilgan.")}</p>
        </section>
        {joriyId != null && <Tafsilot key={joriyId} id={joriyId} bajar={bajar} xabar={xabar} onYop={keng ? null : () => setOchiq(null)} />}
      </div>
    </div>
  )
}

function Tafsilot({ id, bajar, xabar, onYop }) {
  const [d, setD] = useState(null)
  const [xato, setXato] = useState('')
  const [tahrir, setTahrir] = useState(false)
  const [f, setF] = useState({ nomi: '', izoh: '' })
  const [bolSurov, setBolSurov] = useState(false)
  const [tartib, setTartib] = useState('foiz')
  const yukla = useCallback(() => xaridOl(id).then((r) => { setD(r); setF({ nomi: r.nomli ? r.nomi : '', izoh: r.izoh || '' }) }), [id])
  useEffect(() => { yukla().catch((e) => setXato(xatoMatni(e))) }, [yukla])
  const amal = async (fn, ok) => { const r = await bajar(fn, ok); if (r) await yukla().catch(() => {}); return r }
  if (!d) return <section className="blok yb-tafsilot">{xato ? <p className="xato">{xato}</p> : <p className="malumot">{t('Yuklanmoqda…')}</p>}</section>
  const liboslar = [...d.liboslar].sort((a, b) => (tartib === 'foiz' ? (b.foiz ?? -1) - (a.foiz ?? -1)
    : tartib === 'tushum' ? b.tushum - a.tushum : a.artikul.localeCompare(b.artikul)))
  return (
    <section className="blok yb-tafsilot xr-tafsilot" aria-label={d.nomi}>
      {xabar.matn && <p className={`aks-xabar amal-xabar${xabar.turi === 'xato' ? ' xato' : ''}`} role="status">{xabar.matn}</p>}
      <div className="aks-t-bosh">
        <span className="aks-plitka katta" aria-hidden="true"><Belgi nom="libos" className="tugma-ikon" /></span>
        <div>
          <h3>{d.nomi}</h3>
          <p>{[sanaQisqa(d.xarid_sanasi || d.sana), d.yetkazib_beruvchi, d.izoh].filter(Boolean).join(' · ') || t("izoh yo'q")}</p>
          {/* eski liboslar keyin xarid qilib yozilgan: tushum ular salonga kelgan kundan — sana farqi aytiladi */}
          {d.xarid_sanasi && d.sana && d.sana < d.xarid_sanasi && (
            <p className="malumot">{t("Liboslar {s} dan beri salonda — tushum shu kundan hisoblangan.", { s: sanaQisqa(d.sana) })}</p>
          )}
        </div>
        <button type="button" className="havola yb-tahrir-tugma" aria-expanded={tahrir} onClick={() => setTahrir(!tahrir)}>{t('Tahrirlash')}</button>
        {onYop && <button type="button" className="ikon-tugma" aria-label={t('Yopish')} onClick={onYop}><NavIkona nom="yop" className="tugma-ikon" /></button>}
      </div>
      {tahrir && (
        <div className="stack xr-tahrir">
          <label>{t('Xarid nomi')}<input maxLength={120} value={f.nomi} placeholder={t('masalan: Nodira salonining liboslari')} onChange={(e) => setF({ ...f, nomi: e.target.value })} /></label>
          <label>{t('Izoh')}<input maxLength={500} value={f.izoh} onChange={(e) => setF({ ...f, izoh: e.target.value })} /></label>
          <div className="qator">
            <button type="button" className="ikkinchi" disabled={!f.nomi.trim()}
              onClick={() => amal(() => xaridOzgartir(id, { nomi: f.nomi, izoh: f.izoh }), t('Saqlandi.')).then((ok) => ok && setTahrir(false))}>{t('Saqlash')}</button>
            <button type="button" className="havola" onClick={() => setTahrir(false)}>{t('Bekor qilish')}</button>
          </div>
        </div>
      )}
      <div className="yb-uch">
        <div><span>{t('Xarid summasi')}</span><b>{guruhla(d.xarid)}</b></div>
        <div><span>{t('Qaytdi')}</span><b>{guruhla(d.qaytdi)}</b><small>{t('ijara {a} · sotuv {b}', { a: qisqa(d.ijara), b: qisqa(d.sotuv) })}</small></div>
        <div className={d.qoldi > 0 ? 'qarz' : ''}><span>{d.qoldi > 0 ? t('Qoldi') : t("O'zini oqladi")}</span><b>{d.qoldi > 0 ? guruhla(d.qoldi) : `${d.foiz}%`}</b>
          {d.oy_qoldi != null && <small>{t("shu sur'atda ≈ {n} oy", { n: d.oy_qoldi })}</small>}</div>
      </div>
      <Chiziq foiz={d.foiz} />
      <p className="malumot">
        {[tn(d.soni, '{n} ta libos'), d.berilmagan && tn(d.berilmagan, '{n} tasi hali hech berilmagan'), d.sotilgan && tn(d.sotilgan, '{n} tasi sotilgan'),
          d.kutmoqda && tn(d.kutmoqda, "{n} tasi tasdiq kutmoqda («Ro'yxat»da)")].filter(Boolean).join(' · ')}
      </p>
      <div className="xr-jadval-bosh">
        <div className="hisobot-chiplar" role="radiogroup" aria-label={t('Saralash')}>
          {[['foiz', t("O'zini oqlagani")], ['tushum', t('Ijaradan')], ['artikul', t('Artikul')]].map(([k, nom]) => (
            <button key={k} type="button" role="radio" aria-checked={tartib === k} className={tartib === k ? 'faol' : ''} onClick={() => setTartib(k)}>{nom}</button>
          ))}
        </div>
        {d.jami_summa != null && <button type="button" className="havola" onClick={() => setBolSurov(true)}>{t("Summani narxlarga qarab qayta bo'lish")}</button>}
      </div>
      <div className="tt-jadval-ora">
        <table className="jadval tt-jadval xr-jadval">
          <thead><tr><th>{t('Libos')}</th><th>{t('Holat')}</th><th className="son">{t('Ijara narxi')}</th><th className="son">{t('Ulushi')}</th>
            <th className="son">{t('Berilgan')}</th><th className="son">{t('Ijaradan')}</th><th className="son">{t('Qoplash')}</th></tr></thead>
          <tbody>
            {liboslar.map((l) => (
              <tr key={l.id} className={!l.berilgan ? 'tt-chetda' : ''}>
                <td><b>{l.artikul}</b> {l.nomi}</td>
                <td>{HOLAT[l.holat] || l.holat}{l.holat === 'sotildi' && l.sotilgan_narx ? ` · ${qisqa(l.sotilgan_narx)}` : ''}</td>
                <td className="son">{guruhla(l.ijara_narxi)}</td>
                <td className="son">{l.tannarx != null ? guruhla(l.tannarx) : '—'}</td>
                <td className="son">{l.berilgan || '—'}</td>
                <td className="son">{l.tushum ? guruhla(l.tushum) : '—'}</td>
                <td className="son">{l.foiz != null ? `${l.foiz}%` : '—'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {bolSurov && (
        <Tasdiq sarlavha={t("Summa qayta bo'linsinmi?")} tugma={t("Ha, qayta bo'lish")}
          matn={t("Xarid summasi ({s}) liboslarning hozirgi ijara narxiga qarab qayta bo'linadi va tannarxlar yangilanadi. Jami summa va yetkazib beruvchi qarzi o'zgarmaydi.", { s: guruhla(d.jami_summa) })}
          onYop={() => setBolSurov(false)} onTasdiq={() => { setBolSurov(false); amal(() => xaridQaytaBol(id), t("Summa qayta bo'lindi.")) }} />
      )}
    </section>
  )
}
