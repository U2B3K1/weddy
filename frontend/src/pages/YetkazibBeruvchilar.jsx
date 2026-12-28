import { useCallback, useEffect, useState } from 'react'
import SummaInput from '../components/SummaInput'
import useBand from '../components/useBand'
import Tasdiq from '../components/Tasdiq'
import Oyna from '../components/Oyna'
import NavIkona from '../components/NavIkona'
import StandartRasm from '../components/StandartRasm'
import KpiFiltr from '../components/KpiFiltr'
import { BoshAmal } from '../components/BoshJoy'
import { Belgi } from '../components/ZakazQatorlari'
import { oyKunli } from '../components/kalendar/sana'
import OyTanlash from '../components/OyTanlash'
import { t, tn } from '../lugat'
import { serverNomi } from '../nomlar'
import {
  guruhla, som, xatoMatni, yetkazibBeruvchi, yetkazibBeruvchilar, yetkazibOzgartir, yetkazibTolov, yetkazibTolovBekor,
  yetkazibYarat,
} from '../api'

// «12 avg 2026» (kanvas jadvallari)
const sanaQisqa = (s) => { if (!s) return ''; const [y, m, d] = String(s).slice(0, 10).split('-'); return `${Number(d)} ${oyKunli(Number(m) - 1)} ${y}` }
const HOLAT_RANG = { bosh: 'yashil', tamirda: 'ogoh', tozalashda: 'ogoh', tasdiq_kutilmoqda: 'ogoh', arxiv: 'yopiq', sotildi: 'yopiq', hisobdan_chiqarildi: 'qizil' }
const SONI = { libos: 4, tolov: 3 }  // tafsilotda birinchi ko'rinadiganlar; qolgani «hammasini ko'rsatish»

// Libos va aksessuar qayerdan olingani va yetkazib beruvchiga qolgan qarz (faqat rahbar). Kanvas (LibosYetkazibShisha):
// 3 ko'rsatkich; chapda «Kimdan olamiz» (qarzi kattasi tepada), o'ngda tanlangani — olingan, to'langan, qarz, to'lov yozish va tarix.
// Qarz = undan olingan liboslar tannarxi + aksessuarlar (dona tannarxi × soni) − unga to'langan pul. To'lov kassadan emas va foydaga kirmaydi.
export default function YetkazibBeruvchilar() {
  const [royxat, setRoyxat] = useState(null)
  const [ochiq, setOchiq] = useState(null)  // tanlangan yetkazib beruvchi id
  const [xabar, setXabar] = useState({ turi: '', matn: '' })
  const [oyna, setOyna] = useState(false)
  const [keng, setKeng] = useState(() => window.matchMedia('(min-width: 1024px)').matches)
  useEffect(() => {
    const m = window.matchMedia('(min-width: 1024px)'); const h = (e) => setKeng(e.matches)
    m.addEventListener('change', h); return () => m.removeEventListener('change', h)
  }, [])

  const yukla = useCallback(() => yetkazibBeruvchilar().then(setRoyxat), [])
  useEffect(() => { yukla().catch((e) => setXabar({ turi: 'xato', matn: xatoMatni(e) })) }, [yukla])

  const bajar = async (fn, ok) => {
    setXabar({ turi: '', matn: '' })
    try { await fn(); setXabar({ turi: 'ok', matn: ok }); await yukla().catch(() => {}); return true } catch (e) {
      setXabar({ turi: 'xato', matn: xatoMatni(e) }); return false
    }
  }
  const tartib = [...(royxat || [])].sort((a, b) => b.qarz - a.qarz || a.nomi.localeCompare(b.nomi))
  const qarzdor = tartib.filter((y) => y.qarz > 0)
  const jamiQarz = qarzdor.reduce((s, y) => s + y.qarz, 0)
  const oxirgi = tartib.filter((y) => y.oxirgi_tolov).sort((a, b) => String(b.oxirgi_tolov.sana).localeCompare(String(a.oxirgi_tolov.sana)))[0]
  const jamiLibos = tartib.reduce((s, y) => s + y.liboslar_soni, 0)
  const jamiDona = tartib.reduce((s, y) => s + y.aksessuar_donalar, 0)
  const joriyId = ochiq ?? (keng ? tartib[0]?.id ?? null : null)

  return (
    <div className="stack yb-sahifa">
      <BoshAmal>
        <button type="button" className="bosh-tugma" onClick={() => setOyna(true)}><NavIkona nom="qosh" className="tugma-ikon" />{t("Yetkazib beruvchi qo'shish")}</button>
      </BoshAmal>
      {xabar.matn && joriyId == null && <p className={`amal-xabar${xabar.turi === 'xato' ? ' xato' : ''}`}>{xabar.matn}</p>}
      <section className="dash-kpi libos-kpi yb-kpi" aria-label={t("Yetkazib beruvchilar ko'rsatkichlari")}>
        <KpiFiltr nom={t('Yetkazib beruvchilar')} son={royxat?.length ?? '—'} ikon="yuk" rang="tilla" izoh={t('{a} libos · {b} dona aksessuar', { a: jamiLibos, b: jamiDona })} />
        <KpiFiltr nom={t('Ularga qarzimiz')} son={guruhla(jamiQarz)} ikon="hamyon" rang="pushti" xavf={jamiQarz > 0} izoh={qarzdor.length ? tn(qarzdor.length, '{n} tasiga') : t("hech kimga qarz yo'q")} />
        <KpiFiltr nom={t("Oxirgi to'lov")} son={oxirgi ? guruhla(oxirgi.oxirgi_tolov.summa) : '—'} ikon="bajarildi" rang="yashil"
          izoh={oxirgi ? `${sanaQisqa(oxirgi.oxirgi_tolov.sana)} · ${oxirgi.nomi}` : t("hali to'lov yo'q")} />
      </section>

      {oyna && (
        <Oyna sarlavha={t("Yetkazib beruvchi qo'shish")} onYop={() => setOyna(false)} xato={xabar.turi === 'xato' ? xabar.matn : ''}>
          <YangiForma onYuborish={async (b) => { const ok = await bajar(() => yetkazibYarat(b), t("Yetkazib beruvchi qo'shildi.")); if (ok) setOyna(false); return ok }} />
        </Oyna>
      )}

      <div className={`yb-ikki${joriyId == null ? ' bitta' : ''}`}>
        <section className="blok yb-royxat" aria-label={t('Kimdan olamiz')}>
          <div className="sanoq-panel-bosh">
            <h3 className="sanoq-panel-nom"><Belgi nom="yuk" className="tugma-ikon" />{t('Kimdan olamiz')}</h3>
            <small>{t('qarzi kattasi tepada')}</small>
          </div>
          {royxat && royxat.length === 0 && (
            <p className="malumot jadval-bosh">{t("Hali yo'q. Qo'shgach, libos va aksessuar qo'shishda «Qayerdan olingan» va «Hozir to'landi» maydonlari chiqadi.")}</p>
          )}
          {tartib.map((y) => (
            <div key={y.id} className={`yetkazib-qator${joriyId === y.id ? ' tanlangan' : ''}`}>
              <button type="button" className="yb-tugma" aria-pressed={joriyId === y.id} onClick={() => { setOchiq(y.id); setXabar({ turi: '', matn: '' }) }}>
                <span className="aks-plitka" aria-hidden="true"><Belgi nom={y.aksessuar_donalar && !y.liboslar_soni ? 'toj' : 'libos'} className="tugma-ikon" /></span>
                <span className="soz-matn"><b>{y.nomi}</b><small>{[y.izoh, y.telefon].filter(Boolean).join(' · ') || '—'}</small></span>
                <span className="yb-qarz">
                  <b className={y.qarz > 0 ? 'qizil' : ''}>{y.qarz > 0 ? guruhla(y.qarz) : y.qarz < 0 ? t('oldindan {s}', { s: guruhla(-y.qarz) }) : t("qarz yo'q")}</b>
                  <small>{[y.liboslar_soni && tn(y.liboslar_soni, '{n} libos'), y.aksessuar_donalar && tn(y.aksessuar_donalar, '{n} dona')].filter(Boolean).join(' · ') || t("xarid yo'q")}</small>
                </span>
              </button>
            </div>
          ))}
          <p className="aks-t-izoh"><NavIkona nom="yordam" className="tugma-ikon" />{t("Bu bo'limni faqat rahbar ko'radi. Qarz = olingan liboslar va aksessuarlar tannarxi − ularga to'langan pul.")}</p>
        </section>
        {joriyId != null && <Tafsilot key={joriyId} id={joriyId} bajar={bajar} xabar={xabar} onYop={keng ? null : () => setOchiq(null)} />}
      </div>
    </div>
  )
}

function Tafsilot({ id, bajar, xabar, onYop }) {
  const [tolovBand, tolovIshla] = useBand()  // (613) ikki bosish ikkita to'lov yozmasin — ortig'i avans bo'lib qabul qilinadi
  const [d, setD] = useState(null)
  const [f, setF] = useState({ summa: '', izoh: '' })
  const [xato, setXato] = useState('')
  const [ochirSurov, setOchirSurov] = useState(null)
  const [bekorSabab, setBekorSabab] = useState('')
  const [tahrir, setTahrir] = useState(false)
  const [toliq, setToliq] = useState({})
  const yukla = useCallback(() => yetkazibBeruvchi(id).then(setD), [id])
  // Xato jimgina yutilmasin: aks holda «Yuklanmoqda…» abadiy turardi (B-35)
  useEffect(() => { yukla().catch((e) => setXato(xatoMatni(e))) }, [yukla])
  const amal = async (fn, ok) => { const r = await bajar(fn, ok); if (r) await yukla().catch(() => {}); return r }
  if (!d) return <section className="blok yb-tafsilot">{xato ? <p className="xato">{xato}</p> : <p className="malumot">{t('Yuklanmoqda…')}</p>}</section>
  const liboslar = toliq.libos ? d.liboslar : d.liboslar.slice(0, SONI.libos)
  const qolganLibos = d.liboslar.slice(SONI.libos)
  const tolovlar = toliq.tolov ? d.tolovlar : d.tolovlar.slice(0, SONI.tolov)
  return (
    <section className="blok yb-tafsilot" aria-label={t('{nom} hisobi', { nom: d.nomi })}>
      {xabar.matn && <p className={`aks-xabar amal-xabar${xabar.turi === 'xato' ? ' xato' : ''}`} role="status">{xabar.matn}</p>}
      <div className="aks-t-bosh">
        <span className="aks-plitka katta" aria-hidden="true"><Belgi nom="libos" className="tugma-ikon" /></span>
        <div>
          <h3>{d.nomi}</h3>
          <p>{[d.izoh, d.telefon].filter(Boolean).join(' · ') || t('izoh va telefon kiritilmagan')}</p>
        </div>
        <button type="button" className="havola yb-tahrir-tugma" aria-expanded={tahrir} onClick={() => setTahrir(!tahrir)}>{t('Tahrirlash')}</button>
        {onYop && <button type="button" className="ikon-tugma" aria-label={t('Yopish')} onClick={onYop}><NavIkona nom="yop" className="tugma-ikon" /></button>}
      </div>
      {tahrir && <Tahrir d={d} onSaqla={(b) => amal(() => yetkazibOzgartir(id, b), t('Saqlandi.')).then((ok) => ok && setTahrir(false))} />}
      <div className="yb-uch">
        <div><span>{t('Olingan')}</span><b>{guruhla(d.xarid)}</b></div>
        <div><span>{t("To'langan")}</span><b>{guruhla(d.tolangan)}</b></div>
        <div className={d.qarz > 0 ? 'qarz' : ''}><span>{d.qarz < 0 ? t("Oldindan to'langan") : t('Qarz')}</span><b>{guruhla(Math.abs(d.qarz))}</b></div>
      </div>
      <div className="yb-tolov">
        <div className="yb-tolov-q">
          <label>{t("To'lov summasi")}<SummaInput placeholder={d.qarz > 0 ? t('qarz: {s}', { s: guruhla(d.qarz) }) : ''} value={f.summa}
            onChange={(e) => setF({ ...f, summa: e.target.value })} /></label>
          <label>{t('Izoh')}<input maxLength={300} value={f.izoh} placeholder={t("masalan: Oq ko'ylak — 3-qism")} onChange={(e) => setF({ ...f, izoh: e.target.value })} /></label>
          <button type="button" className="ikkinchi" disabled={!(Number(f.summa) > 0) || tolovBand}
            onClick={() => tolovIshla(() => amal(() => yetkazibTolov(id, { summa: Number(f.summa), izoh: f.izoh }).then(() => setF({ summa: '', izoh: '' })), t("To'lov yozildi.")))}>
            {tolovBand ? t('Saqlanmoqda…') : t("To'lov yozish")}
          </button>
        </div>
        {d.qarz > 0 && (
          <small>{t('Qisman ham yozish mumkin')} · <button type="button" className="havola" onClick={() => setF({ ...f, summa: String(d.qarz) })}>{t("qarzni to'liq yopish")}</button></small>
        )}
      </div>
      <p className="aks-t-izoh"><NavIkona nom="yordam" className="tugma-ikon" />{t("Bu to'lov kassadan chiqmaydi va oylik foydaga kirmaydi — libos sarmoya, u ijaradan o'zini qaytaradi. Hisobotda shu oy xaridiga qo'shiladi: «Qo'lingizda qolgan pul» shuncha kamayadi.")}</p>

      <div className="yb-bolim-bosh"><h4>{t('Olingan liboslar')}</h4><small>{tn(d.liboslar.length, '{n} ta')}</small></div>
      {d.liboslar.length === 0 ? <p className="soz-izoh">{t("Libos qo'shishda yoki libos kartasida «Qayerdan olingan» ni tanlang.")}</p> : (
        <table className="soz-jadval yb-jadval">
          <thead><tr><th>{t('Sana')}</th><th>{t('Libos')}</th><th>{t('Hozir')}</th><th className="ong">{t('Tannarx')}</th></tr></thead>
          <tbody>
            {liboslar.map((l) => (
              <tr key={l.id}>
                <td className="soz-mute">{sanaQisqa(l.sana)}</td>
                <td><span className="yb-libos">
                  {l.rasm ? <img src={l.rasm} alt="" /> : <span className="sanoq-plitka" aria-hidden="true"><StandartRasm /></span>}
                  <span className="soz-matn"><b>{l.nomi}</b><small>{l.artikul}</small></span>
                </span></td>
                <td><span className={`soz-holat ${HOLAT_RANG[l.holat] || 'yopiq'}`}>{serverNomi(l.holat_nomi)}</span></td>
                <td className="ong">{l.tannarx == null ? <span className="soz-mute">{t('kiritilmagan')}</span> : guruhla(l.tannarx)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {!toliq.libos && qolganLibos.length > 0 && (
        <p className="sanoq-yana">{tn(qolganLibos.length, 'yana {n} ta libos')} · {guruhla(qolganLibos.reduce((s, l) => s + (l.tannarx || 0), 0))} ·{' '}
          <button type="button" className="havola" onClick={() => setToliq({ ...toliq, libos: true })}>{t("hammasini ko'rsatish")}</button></p>
      )}
      {d.aksessuarlar.length > 0 && (
        <>
          <div className="yb-bolim-bosh"><h4>{t('Olingan aksessuarlar')}</h4><small>{tn(d.aksessuarlar.length, '{n} partiya')}</small></div>
          <table className="soz-jadval yb-jadval">
            <thead><tr><th>{t('Sana')}</th><th>{t('Aksessuar')}</th><th className="ong">{t('Soni')}</th><th className="ong">{t('Narx')}</th><th className="ong">{t('Jami')}</th></tr></thead>
            <tbody>
              {d.aksessuarlar.map((a) => (
                <tr key={a.id}>
                  <td className="soz-mute">{sanaQisqa(a.sana)}</td><td><b>{a.kod}</b> {a.nomi}</td><td className="ong">{a.soni}</td>
                  <td className="ong">{a.narx == null ? <span className="soz-mute">{t('kiritilmagan')}</span> : som(a.narx)}</td>
                  <td className="ong">{a.narx == null ? '—' : som(a.jami)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}
      <div className="yb-bolim-bosh"><h4>{t("To'lovlar")}</h4><small>{tn(d.tolovlar.length, '{n} ta')}{d.tolovlar.length > SONI.tolov && !toliq.tolov ? ` · ${tn(SONI.tolov, 'oxirgi {n} tasi')}` : ''}</small></div>
      {d.tolovlar.length === 0 ? <p className="soz-izoh">{t("Hali to'lov yozilmagan.")}</p> : (
        <table className="soz-jadval yb-jadval">
          <thead><tr><th>{t('Sana')}</th><th className="ong">{t('Summa')}</th><th>{t('Izoh')}</th><th aria-label={t('Amallar')} /></tr></thead>
          <tbody>
            {tolovlar.map((x) => (
              <tr key={x.id} className={x.bekor ? 'yb-bekor' : undefined}>
                <td className="soz-mute">{sanaQisqa(x.sana)}</td><td className="ong"><b>{guruhla(x.summa)}</b></td>
                <td>{x.bekor ? <small>{t('Bekor qilingan')}: {x.bekor.sabab}{x.bekor.kim ? ` · ${x.bekor.kim}` : ''}</small> : x.izoh || '—'}</td>
                <td className="ong">{!x.bekor && <button type="button" className="havola soz-mute-havola" onClick={() => { setBekorSabab(''); setOchirSurov(x) }}>{t("To'lovni bekor qilish")}</button>}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {!toliq.tolov && d.tolovlar.length > SONI.tolov && (
        <p className="sanoq-yana"><button type="button" className="havola" onClick={() => setToliq({ ...toliq, tolov: true })}>{t("hamma to'lovlar ({n})", { n: d.tolovlar.length })}</button></p>
      )}
      {ochirSurov && (
        <Tasdiq sarlavha={t("To'lov bekor qilinsinmi?")} tugma={t('Ha, bekor qilish')} tayyor={!!bekorSabab.trim()}
          matn={[
            t("{sana}dagi {s} to'lov bekor qilinadi: yetkazib beruvchiga qarz shuncha oshadi. Sof foyda o'zgarmaydi.", { sana: sanaQisqa(ochirSurov.sana), s: som(ochirSurov.summa) }),
            ochirSurov.yopilgan_oy
              ? t("O'sha oy yopilgan, hisoboti o'zgarmaydi. Farq {oy}ga yoziladi: xarid kamayadi, «Qo'lingizda qolgan pul» ko'payadi.", { oy: OyTanlash.nomi(d.farq_oyi) })
              : t("O'sha oyning xaridi shuncha kamayadi, «Qo'lingizda qolgan pul» ko'payadi."),
            t("Yozuv ro'yxatda ustidan chizilgan holda qoladi."),
          ].join(' ')}
          onYop={() => setOchirSurov(null)}
          onTasdiq={() => { const x = ochirSurov; setOchirSurov(null); amal(() => yetkazibTolovBekor(x.id, bekorSabab.trim()), t("To'lov bekor qilindi.")) }}>
          <label>{t('Sababi')}<input value={bekorSabab} maxLength={300} placeholder={t("masalan: summa xato yozilgan")} onChange={(e) => setBekorSabab(e.target.value)} /></label>
        </Tasdiq>
      )}
    </section>
  )
}

function Tahrir({ d, onSaqla }) {
  const [f, setF] = useState({ nomi: d.nomi, telefon: d.telefon, izoh: d.izoh })
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })
  return (
    <div className="soz-tahrir stack">
      <label>{t('Nomi')}<input value={f.nomi} maxLength={120} onChange={set('nomi')} /></label>
      <label>{t('Telefon')}<input inputMode="tel" value={f.telefon} maxLength={30} onChange={set('telefon')} /></label>
      <label>{t('Izoh (shahar, nima olinadi)')}<input value={f.izoh} maxLength={300} onChange={set('izoh')} /></label>
      <div className="soz-tugmalar"><button type="button" className="kichik" disabled={!f.nomi.trim()} onClick={() => onSaqla(f)}>{t('Saqlash')}</button></div>
    </div>
  )
}

function YangiForma({ onYuborish }) {
  const [f, setF] = useState({ nomi: '', telefon: '', izoh: '' })
  return (
    <div className="stack">
      <label>{t('Nomi')} *<input value={f.nomi} maxLength={120} placeholder={t('masalan: Istanbul Bridal')} onChange={(e) => setF({ ...f, nomi: e.target.value })} /></label>
      <label>{t('Telefon')}<input inputMode="tel" value={f.telefon} maxLength={30} onChange={(e) => setF({ ...f, telefon: e.target.value })} /></label>
      <label>{t('Izoh')}<input value={f.izoh} maxLength={300} placeholder={t("masalan: Istanbul · to'y liboslari")} onChange={(e) => setF({ ...f, izoh: e.target.value })} /></label>
      <button disabled={!f.nomi.trim()} onClick={async () => { if (await onYuborish(f)) setF({ nomi: '', telefon: '', izoh: '' }) }}>{t("Qo'shish")}</button>
    </div>
  )
}
