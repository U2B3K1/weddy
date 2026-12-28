import { useCallback, useEffect, useRef, useState } from 'react'
import useOxirgi from '../oxirgi'
import {
  doimiyXarajatOzgartir, doimiyXarajatQosh, doimiyXarajatlar, filiallar, hisobot, moddaOzgartir, moddaQosh, som, xarajatModdalari,
  xarajatBekor, xarajatQaror, xarajatTuzat, xarajatYarat, xarajatlar, xatoMatni,
  sanaMatni, guruhla,
} from '../api'
import KpiFiltr from './KpiFiltr'
import { qisqa as kpiPul } from './DashMaket'
import { BoshAmal } from './BoshJoy'
import { Belgi } from './ZakazQatorlari'
import NavIkona from './NavIkona'
import Oyna from './Oyna'
import OyTanlash from './OyTanlash'
import Sahifali from './Sahifalash'
import SummaInput from './SummaInput'
import Tasdiq from './Tasdiq'
import { bugunIso, kunQosh, oyKunli } from './kalendar/sana'
import { t, tn } from '../lugat'
import { serverNomi } from '../nomlar'
import ulushlar from '../ulushlar'

// (736) server bilan bir xil: xarajat sanasi kelajakda emas va bir yildan eski emas (1026 deb terib yuborilmasin)
const SANA_CHEGARASI = () => { const bugun = bugunIso(); return { min: kunQosh(bugun, -366), max: bugun } }

const iso = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
const oyOraligi = (oy) => { const [y, m] = oy.split('-').map(Number); return [`${oy}-01`, iso(new Date(y, m, 0))] }
const oldingiOy = (oy) => { const [y, m] = oy.split('-').map(Number); const d = new Date(y, m - 2, 1); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}` }

// Rahbar uchun xarajatlar (4.13). Kanvas (HisobotXarajatShisha): 4 ko'rsatkich; chapda oy jadvali (modda bo'yicha chiplar,
// tasdiq kutayotganlar tepada, pastda jami), o'ngda «Taqsimot» halqasi (turlar bo'yicha, faqat tasdiqlangan) va doimiy xarajatlar.
// «Xarajat kiritish» — tablar qatori o'ngida, oynada. Xarajat turlari (FT-13.1) — chap ustun ostida.
const RANGLAR = ['#F3BF70', '#79A9F2', '#62D4A3', '#B79CF2', '#F08FB8', '#F2C46D', '#7FD1D9', '#C9CCD4']
const kunOy = (s) => { const [, m, d] = String(s).split('-'); return `${Number(d)} ${oyKunli(Number(m) - 1)}` }

export default function Xarajatlar() {
  const [oy, setOy] = useState(() => OyTanlash.joriy())
  const [royxat, setRoyxat] = useState([])
  const [moddalar, setModdalar] = useState([])
  const [doimiy, setDoimiy] = useState([])
  const [fil, setFil] = useState([])
  const [turlar, setTurlar] = useState(null)  // [{nom, bu, otgan}]
  const [xabar, setXabar] = useState({ turi: '', matn: '' })
  const [oyna, setOyna] = useState(null)  // 'yangi' | xarajat (tuzatish)
  const [radSurov, setRadSurov] = useState(null)
  const [filtr, setFiltr] = useState('')

  const [royxatOy, setRoyxatOy] = useState(null)  // ekrandagi raqamlar qaysi oyniki
  const oxirgi = useOxirgi()
  const yukla = useCallback(() => oxirgi(Promise.all([xarajatlar({ oy }), xarajatModdalari(true), doimiyXarajatlar(),
      hisobot('xarajat', ...oyOraligi(oy)), hisobot('xarajat', ...oyOraligi(oldingiOy(oy)))]), ([a, b, c, bu, otgan]) => {
    setRoyxat(a); setRoyxatOy(oy); setModdalar(b); setDoimiy(c)
    // Turlar bo'yicha jamlanma: faqat tasdiqlangan (foydaga kirgan) summalar
    const nomlar = [...new Set([...bu.qatorlar, ...otgan.qatorlar].map((q) => q[0]))]
    const summa = (h, nom) => h.qatorlar.find((q) => q[0] === nom)?.[1] || 0
    setTurlar(nomlar.map((nom) => ({ nom, bu: summa(bu, nom), otgan: summa(otgan, nom) }))
      .filter((x) => x.bu || x.otgan).sort((x, y) => y.bu - x.bu || y.otgan - x.otgan))
  }), [oxirgi, oy])
  useEffect(() => { yukla().catch((e) => setXabar({ turi: 'xato', matn: xatoMatni(e) })) }, [yukla])
  useEffect(() => { filiallar().then((r) => setFil(r.filiallar)).catch(() => {}) }, [])

  const bajar = async (fn, ok) => {
    setXabar({ turi: '', matn: '' })
    try { await fn(); setXabar({ turi: 'ok', matn: ok }); await yukla().catch(() => {}); return true } catch (e) {
      setXabar({ turi: 'xato', matn: xatoMatni(e) }); return false
    }
  }
  const faol = moddalar.filter((m) => m.faol)
  // Tasdiq kutayotganlar tepada (ajratilgan), qolgani sana bo'yicha
  const tartib = [...royxat].sort((a, b) => (a.holat === 'kutilmoqda' ? 0 : 1) - (b.holat === 'kutilmoqda' ? 0 : 1) || (b.sana > a.sana ? 1 : b.sana < a.sana ? -1 : 0))
  const korinadi = filtr ? tartib.filter((x) => x.modda_nomi === filtr) : tartib
  const kutayotgan = royxat.filter((x) => x.holat === 'kutilmoqda')
  const tasdiqlangan = royxat.filter((x) => x.holat === 'tasdiqlandi')
  const jami = tasdiqlangan.reduce((s, x) => s + x.summa, 0)
  const doimiySumma = tasdiqlangan.filter((x) => x.doimiy).reduce((s, x) => s + x.summa, 0)
  const doimiyNomlar = [...new Set(tasdiqlangan.filter((x) => x.doimiy).map((x) => x.modda_nomi))]
  const ozgaruvchanNomlar = [...new Set(tasdiqlangan.filter((x) => !x.doimiy).map((x) => x.modda_nomi))]
  const filtrNomlar = [...new Set(royxat.map((x) => x.modda_nomi))]
  const koringanJami = korinadi.filter((x) => x.holat === 'tasdiqlandi').reduce((s, x) => s + x.summa, 0)
  const qisqa = (r) => r.slice(0, 2).map(serverNomi).join(', ').toLowerCase() + (r.length > 2 ? ` ${t('va boshqalar')}` : '')

  return (
    <div className={`stack xarajat-sahifa${royxatOy && royxatOy !== oy ? ' yangilanmoqda' : ''}`}>
      <BoshAmal>
        <button type="button" className="bosh-tugma" onClick={() => setOyna('yangi')}><NavIkona nom="qosh" className="tugma-ikon" />{t('Xarajat kiritish')}</button>
      </BoshAmal>
      <section className="dash-kpi libos-kpi" aria-label={t("Xarajat ko'rsatkichlari")}>
        <KpiFiltr nom={t('Jami xarajat')} son={kpiPul(jami)} ikon="chiqdi" rang="pushti" izoh={tn(tasdiqlangan.length, '{n} ta tasdiqlangan yozuv')} />
        <KpiFiltr nom={t('Doimiy')} son={kpiPul(doimiySumma)} ikon="kun" rang="kok" izoh={doimiyNomlar.length ? qisqa(doimiyNomlar) : t("bu oy hali yo'q")} />
        <KpiFiltr nom={t("O'zgaruvchan")} son={kpiPul(jami - doimiySumma)} ikon="tushum" rang="tilla" izoh={ozgaruvchanNomlar.length ? qisqa(ozgaruvchanNomlar) : t("bu oy hali yo'q")} />
        <KpiFiltr nom={t('Tasdiq kutmoqda')} son={kpiPul(kutayotgan.reduce((s, x) => s + x.summa, 0))} ikon="soat" rang="sariq"
          izoh={kutayotgan.length ? tn(kutayotgan.length, '{n} ta · jamiga kirmagan') : t("kutayotgani yo'q")} />
      </section>
      {xabar.matn && <p className={`amal-xabar r2-xabar${xabar.turi === 'xato' ? ' xato' : ''}`} role="status">{xabar.matn}</p>}

      <div className="xarajat-ikki">
        <div className="sanoq-ustun">
          <section className="blok xarajat-panel r2-xarajat" aria-label={t("Xarajatlar ro'yxati")}>
            <div className="sanoq-panel-bosh">
              <h3 className="sanoq-panel-nom"><Belgi nom="filtr" className="tugma-ikon" />{t('Xarajatlar')}</h3>
              <OyTanlash value={oy} onChange={(v) => { setOy(v); setFiltr('') }} />
            </div>
            {filtrNomlar.length > 1 && (
              <div className="hisobot-chiplar xarajat-chiplar" role="group" aria-label={t("Xarajat turi bo'yicha")}>
                {['', ...filtrNomlar].map((n) => (
                  <button key={n || 'hammasi'} type="button" className={filtr === n ? 'faol' : ''} aria-pressed={filtr === n} onClick={() => setFiltr(n)}>{n ? serverNomi(n) : t('Hammasi')}</button>
                ))}
              </div>
            )}
            {royxat.length === 0 ? <p className="malumot jadval-bosh">{t("Bu oyda xarajat yo'q.")}</p> : (
              <Sahifali royxat={korinadi} hajm={15} kalit={`${oy}-${filtr}`}>{(qism) => (
                <table className="soz-jadval r2-xarajat-jadval">
                  <thead>
                    <tr><th>{t('Sana')}</th><th>{t('Modda')}</th><th>{t('Izoh · kim yozdi')}</th><th className="ong">{t('Summa')}</th><th>{t('Holat')}</th><th aria-label={t('Amallar')} /></tr>
                  </thead>
                  <tbody>
                    {qism.map((x) => (
                      <XarajatQator key={`${x.id}-${x.summa}-${x.holat}`} x={x} bajar={bajar}
                        onTuzat={() => setOyna(x)} onRad={() => setRadSurov(x)} />
                    ))}
                  </tbody>
                  <tfoot>
                    <tr><td>{t('Jami')}</td><td colSpan={2} className="soz-mute">{kutayotgan.length ? t('tasdiq kutayotgan jamiga kirmaydi') : t('tasdiqlangan xarajatlar')}</td>
                      <td className="ong">−{guruhla(koringanJami)}</td><td colSpan={2} /></tr>
                  </tfoot>
                </table>
              )}</Sahifali>
            )}
          </section>
          <ModdalarBloki moddalar={moddalar} bajar={bajar} />
        </div>

        <div className="sanoq-ustun">
          <Taqsimot turlar={turlar} oy={oy} />
          <section className="blok xarajat-panel" aria-label={t('Doimiy xarajatlar')}>
            <DoimiyBlok doimiy={doimiy} royxat={royxat} moddalar={faol} fil={fil} oy={oy} bajar={bajar} />
          </section>
        </div>
      </div>

      {oyna === 'yangi' && (
        <Oyna sarlavha={t("Xarajat qo'shish")} onYop={() => setOyna(null)} xato={xabar.turi === 'xato' ? xabar.matn : ''}>
          <Forma moddalar={faol} onYuborish={(b) => bajar(() => xarajatYarat(b), t('Xarajat yozildi.')).then((ok) => { if (ok) setOyna(null); return ok })} />
        </Oyna>
      )}
      {oyna && oyna !== 'yangi' && (
        <Oyna sarlavha={`${t('Xarajatni tuzatish')} · ${sanaMatni(oyna.sana)}`} onYop={() => setOyna(null)} xato={xabar.turi === 'xato' ? xabar.matn : ''}>
          <XarajatTahrir x={oyna} moddalar={faol}
            bajar={(fn, ok) => bajar(fn, ok).then((r) => { if (r) setOyna(null); return r })} />
        </Oyna>
      )}
      {radSurov && (
        <Tasdiq sarlavha={t('Xarajat rad etilsinmi?')} tugma={t('Ha, rad etish')}
          matn={`${som(radSurov.summa)} kassadan chiqib bo'lgan: rad etilsa, bu summa ${radSurov.kiritgan || 'xodim'}ning kamomadi bo'ladi.`}
          onYop={() => setRadSurov(null)}
          onTasdiq={() => { const x = radSurov; setRadSurov(null); bajar(() => xarajatQaror(x.id, 'rad'), t('Rad etildi — {s}: {kim} kamomadi.', { s: som(x.summa), kim: x.kiritgan || t('xodim') })) }} />
      )}
    </div>
  )
}

// «Taqsimot» — halqa diagramma: tasdiqlangan xarajatlar turlar bo'yicha; ostida ro'yxat (summa va ulush), o'tgan oy bilan farq
function Taqsimot({ turlar, oy }) {
  const bor = (turlar || []).filter((q) => q.bu > 0)
  const jami = bor.reduce((s, q) => s + q.bu, 0)
  const otgan = (turlar || []).reduce((s, q) => s + q.otgan, 0)
  const R = 54, C = 2 * Math.PI * R
  // har bo'lak boshlanishi — oldingilar uzunligi yig'indisi (render ichida o'zgaruvchi qayta yozilmasin)
  const boshlar = bor.map((_, i) => bor.slice(0, i).reduce((s, q) => s + (q.bu / jami) * C, 0))
  const ul = ulushlar(bor.map((q) => q.bu), jami)  // yig'indi 100%
  return (
    <section className="blok xarajat-panel" aria-label={t('Taqsimot')}>
      <h3 className="sanoq-panel-nom"><NavIkona nom="foiz" className="tugma-ikon" />{t('Taqsimot')}</h3>
      {!jami ? <p className="soz-izoh">{t("Bu oy tasdiqlangan xarajat yo'q.")}</p> : (
        <>
          <div className="taqsimot-halqa">
            <svg viewBox="0 0 140 140" role="img" aria-label={`${t('Xarajatlar taqsimoti')}: ${bor.map((q, i) => `${serverNomi(q.nom)} ${ul[i]}%`).join(', ')}`}>
              <circle cx="70" cy="70" r={R} fill="none" stroke="rgba(255,255,255,.07)" strokeWidth="16" />
              {bor.map((q, i) => (
                <circle key={q.nom} cx="70" cy="70" r={R} fill="none" stroke={RANGLAR[i % RANGLAR.length]} strokeWidth="16"
                  strokeDasharray={`${Math.max((q.bu / jami) * C - 2, 0.5)} ${C}`} strokeDashoffset={-boshlar[i]} transform="rotate(-90 70 70)" />
              ))}
            </svg>
            <span className="taqsimot-markaz"><b>{kpiPul(jami)}</b><small>{OyTanlash.nomi(oy)}</small></span>
          </div>
          <ul className="taqsimot-royxat">
            {bor.map((q, i) => (
              <li key={q.nom}>
                <i style={{ background: RANGLAR[i % RANGLAR.length] }} aria-hidden="true" />
                <span>{serverNomi(q.nom)}</span><b>{guruhla(q.bu)}</b><small>{ul[i]}%</small>
              </li>
            ))}
          </ul>
          {otgan > 0 && (
            <p className="soz-izoh">{t("O'tgan oy jami: {s}", { s: guruhla(otgan) })} ({jami >= otgan ? '+' : '−'}{Math.abs(Math.round(((jami - otgan) * 100) / otgan))}%).</p>
          )}
        </>
      )}
    </section>
  )
}

// Doimiy xarajatlar (FT-13.3): har oy boshida qoralama yaratiladi — rahbar summani tekshirib tasdiqlaydi yoki rad etadi.
// Holat: shu oyda shu turdagi doimiy xarajat tasdiqlangan bo'lsa — «to'landi», aks holda — «kutilmoqda».
function DoimiyBlok({ doimiy, royxat, moddalar, fil, oy, bajar }) {
  const [forma, setForma] = useState(false)
  const holati = (d) => {
    const bu = royxat.filter((x) => x.doimiy && x.modda === d.modda)
    return bu.some((x) => x.holat === 'tasdiqlandi') ? ['yashil', t("to'landi")] : ['yopiq', t('kutilmoqda')]
  }
  return (
    <>
      <div className="sanoq-panel-bosh">
        <h3 className="sanoq-panel-nom"><Belgi nom="kun" className="tugma-ikon" />{t('Doimiy xarajatlar')}</h3>
        <small>{OyTanlash.nomi(oy).split(' ')[0].toLowerCase()}</small>
      </div>
      {doimiy.length === 0 && <p className="soz-izoh">{t("Doimiy xarajat yo'q. Qo'shilsa, har oy boshida qoralama yaratiladi — siz tasdiqlaysiz yoki rad etasiz.")}</p>}
      {doimiy.map((d) => <DoimiyQator key={d.id} d={d} holat={holati(d)} bajar={bajar} />)}
      <button type="button" className="ikkinchi kichik xarajat-doimiy-qosh" aria-expanded={forma} onClick={() => setForma(!forma)}>
        {forma ? t('Yopish') : `+ ${t('Doimiy xarajat')}`}
      </button>
      {forma && (
        <div className="soz-tahrir">
          <Forma moddalar={moddalar} doimiy fil={fil} tugma={t("Doimiy xarajat qo'shish")}
            onYuborish={(b) => bajar(() => doimiyXarajatQosh(b), t("Doimiy xarajat qo'shildi.")).then((ok) => { if (ok) setForma(false); return ok })} />
        </div>
      )}
    </>
  )
}

function XarajatQator({ x, bajar, onTuzat, onRad }) {
  const [summa, setSumma] = useState(x.summa)
  const kutmoqda = x.holat === 'kutilmoqda'
  return (
    <tr className={`${kutmoqda ? 'r2-kutmoqda' : ''} ${x.holat === 'rad' ? 'r2-rad' : ''}`}>
      <td><b>{kunOy(x.sana)}</b></td>
      <td>{serverNomi(x.modda_nomi)}{x.doimiy && <small className="r2-belgi">{t('doimiy')}</small>}{x.kassadan && <small className="r2-belgi">{t('kassadan')}</small>}</td>
      <td><span className="soz-matn xarajat-izoh"><span>{x.izoh || '—'}</span><small>{x.kiritgan || '—'}</small></span></td>
      <td className="ong">{kutmoqda && !x.kassadan
        ? <SummaInput value={summa} aria-label={t('Tasdiqlanadigan summa')} className="r2-summa" onChange={(e) => setSumma(e.target.value)} />
        : <b className="xarajat-summa">−{guruhla(x.summa)}</b>}</td>
      <td>{kutmoqda ? <span className="soz-holat ogoh">{t('kutilmoqda')}</span> : x.holat === 'rad' ? <span className="soz-holat qizil">{t('Rad etilgan')}</span> : <span className="soz-mute">{t('tasdiqlangan')}</span>}</td>
      <td className="r2-amallar"><div>
        {kutmoqda && (
          <>
            <button type="button" className="kichik" disabled={!x.kassadan && !(Number(summa) > 0)}
              onClick={() => bajar(() => xarajatQaror(x.id, 'tasdiq', x.kassadan ? undefined : Number(summa)), t('Tasdiqlandi.'))}>{t('Tasdiqlash')}</button>
            {/* kassadan to'langan pul chiqib bo'lgan — rad etilsa kiritgan xodimning kamomadi bo'ladi (tasdiq oynasi bilan) */}
            <button type="button" className="ikkinchi kichik" title={x.kassadan ? t('Rad etilsa — {kim} kamomadi', { kim: x.kiritgan || t('xodim') }) : undefined}
              onClick={() => (x.kassadan ? onRad() : bajar(() => xarajatQaror(x.id, 'rad'), t('Rad etildi.')))}>{t('Rad etish')}</button>
          </>
        )}
        {x.holat !== 'rad' && <button type="button" className="havola" onClick={onTuzat}>{t('Tuzatish')}</button>}
        {/* tik planshetda «Holat» ustuni yashirin (308) — rad etilgani shu yerda ko'rinadi */}
        {x.holat === 'rad' && <span className="soz-holat qizil r2-rad-belgi">{t('Rad etilgan')}</span>}
      </div></td>
    </tr>
  )
}

// Rahbar xatoni tuzatadi yoki xarajatni bekor qiladi. Kassadan to'langanida summa va sana o'zgarmaydi.
function XarajatTahrir({ x, moddalar, bajar }) {
  const [f, setF] = useState({ modda: x.modda, summa: x.summa, sana: x.sana, izoh: x.izoh || '' })
  const [bekorSurov, setBekorSurov] = useState(false)
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })
  const tana = () => ({
    modda: f.modda, izoh: f.izoh,
    ...(x.kassadan ? {} : { summa: Number(f.summa), sana: f.sana }),
  })
  return (
    <div className="stack">
      <label>{t('Xarajat turi')}
        <select value={f.modda} onChange={set('modda')}>
          {!moddalar.some((m) => m.kod === x.modda) && <option value={x.modda}>{serverNomi(x.modda_nomi)}</option>}
          {moddalar.map((m) => <option key={m.kod} value={m.kod}>{m.nomi}</option>)}
        </select>
      </label>
      {x.kassadan ? <p className="malumot">{t("Kassadan to'langan: summa va sana o'zgartirilmaydi, bekor ham qilinmaydi.")}</p> : (
        <div className="libos-narxlar">
          <label>{t("Summa, so'm")}<SummaInput value={f.summa} onChange={set('summa')} /></label>
          <label>{t('Sana')}<input type="date" value={f.sana} {...SANA_CHEGARASI()} onChange={set('sana')} /></label>
        </div>
      )}
      <label>{t('Izoh')}<input value={f.izoh} maxLength={300} onChange={set('izoh')} /></label>
      <div className="qator">
        <button disabled={!x.kassadan && !(Number(f.summa) > 0)}
          onClick={() => bajar(() => xarajatTuzat(x.id, tana()), t('Xarajat tuzatildi.'))}>{t('Saqlash')}</button>
        {!x.kassadan && x.holat === 'tasdiqlandi' && (
          <button className="xavfli" onClick={() => setBekorSurov(true)}>{t('Xarajatni bekor qilish')}</button>
        )}
      </div>
      {bekorSurov && (
        <Tasdiq sarlavha={t('Xarajat bekor qilinsinmi?')} tugma={t('Ha, bekor qilish')}
          matn={t("{m}, {s} — endi foydadan ayirilmaydi. Yozuv «rad etilgan» bo'lib qoladi; qaytarib bo'lmaydi.", { m: serverNomi(x.modda_nomi), s: som(x.summa) })}
          onYop={() => setBekorSurov(false)}
          onTasdiq={() => { setBekorSurov(false); bajar(() => xarajatBekor(x.id), t('Xarajat bekor qilindi.')) }} />
      )}
    </div>
  )
}

function DoimiyQator({ d, holat, bajar }) {
  const [summa, setSumma] = useState(d.summa)
  const [izoh, setIzoh] = useState(d.izoh || '')
  const [ochiq, setOchiq] = useState(false)
  return (
    <div className={`tasdiq doimiy-q ${d.faol ? '' : 'bajarilgan'}`}>
      <div className="doimiy-q-bosh">
        <span className="soz-matn"><b>{serverNomi(d.modda_nomi)}</b><small>{[d.izoh, d.filial_nomi, !d.faol && t("o'chirilgan")].filter(Boolean).join(' · ') || t('har oy')}</small></span>
        <b className="doimiy-summa">{som(d.summa)}</b>
        {d.faol && <span className={`soz-holat ${holat[0]}`}>{holat[1]}</span>}
        <button type="button" className="havola" aria-expanded={ochiq} onClick={() => setOchiq(!ochiq)}>{t('Tahrirlash')}</button>
      </div>
      {ochiq && (
        <div className="soz-tahrir">
          <div className="soz-tugmalar">
            <SummaInput value={summa} aria-label={t('Summa')} onChange={(e) => setSumma(e.target.value)} />
            <input value={izoh} maxLength={300} placeholder={t('Izoh')} aria-label={t('Izoh')} onChange={(e) => setIzoh(e.target.value)} />
          </div>
          <div className="soz-tugmalar">
            <button className="kichik" disabled={!(Number(summa) > 0) || (Number(summa) === d.summa && izoh === (d.izoh || ''))}
              onClick={() => bajar(() => doimiyXarajatOzgartir(d.id, { summa: Number(summa), izoh }), t('Doimiy xarajat saqlandi.'))}>{t('Saqlash')}</button>
            <button className="ikkinchi kichik" onClick={() => bajar(() => doimiyXarajatOzgartir(d.id, { faol: !d.faol }), d.faol ? t("O'chirildi.") : t('Yoqildi.'))}>
              {d.faol ? "O'chirish" : 'Yoqish'}
            </button>
          </div>
        </div>
      )}
    </div>
  )
}

function ModdaQator({ m, bajar }) {
  const [nomi, setNomi] = useState(m.nomi)
  return (
    <div className={`tasdiq ${m.faol ? '' : 'bajarilgan'}`}>
      {!m.faol && <span className="malumot">{t('nofaol')}</span>}
      <input value={nomi} maxLength={100} aria-label={t('Xarajat turi nomi')} onChange={(e) => setNomi(e.target.value)} />
      <div className="qator">
        <button className="ikkinchi kichik" disabled={!nomi.trim() || nomi.trim() === m.nomi}
          onClick={() => bajar(() => moddaOzgartir(m.id, { nomi: nomi.trim() }), t("Nomi o'zgartirildi."))}>{t('Nomini saqlash')}</button>
        <button className="ikkinchi kichik" onClick={() => bajar(() => moddaOzgartir(m.id, { faol: !m.faol }), m.faol ? t('Nofaol qilindi.') : t('Faollashtirildi.'))}>
          {m.faol ? t('Nofaol qilish') : t('Faollashtirish')}
        </button>
      </div>
    </div>
  )
}

// Majburiy maydonlar « *» bilan; tugma o'chiq bo'lsa ostida nima yetishmayotgani yoziladi (B-29)
function Forma({ moddalar, onYuborish, doimiy, fil = [], tugma = t('Xarajat kiritish') }) {
  const [f, setF] = useState(() => ({ modda: '', summa: '', izoh: '', sana: iso(new Date()), filial: '' }))
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })
  const yetishmaydi = [!f.modda && t('Xarajat turi'), !(Number(f.summa) > 0) && t('Summa')].filter(Boolean)
  const kichik = Number(f.summa) > 0 && Number(f.summa) < 1000  // 5 so'm — nollar tushib qolgani (Kassa xarajatidagi kabi)
  // (612) so'rov ketayotganda ikkinchi bosish ikkinchi xarajat yozmasin — server bir xil xarajatni takror deb bilmaydi
  const bandRef = useRef(false)
  const [band, setBand] = useState(false)
  const yubor = async () => {
    if (bandRef.current) return false
    bandRef.current = true; setBand(true)
    const b = { modda: f.modda, summa: Number(f.summa), izoh: f.izoh }
    if (doimiy) { if (f.filial) b.filial = Number(f.filial) } else b.sana = f.sana
    try { const ok = await onYuborish(b); if (ok) setF({ ...f, summa: '', izoh: '' }); return ok } finally { bandRef.current = false; setBand(false) }
  }
  return (
    <div className="stack">
      <label>{t('Xarajat turi *')}
        <select value={f.modda} onChange={set('modda')} aria-label={t('Xarajat turi')}>
          <option value="">{t('Tanlang')}</option>
          {moddalar.map((m) => <option key={m.kod} value={m.kod}>{serverNomi(m.nomi)}</option>)}
        </select>
      </label>
      <div className="libos-narxlar">
        <label>{t("Summa, so'm *")}<SummaInput value={f.summa} onChange={set('summa')} /></label>
        {!doimiy && <label>{t('Sana')}<input type="date" value={f.sana} {...SANA_CHEGARASI()} onChange={set('sana')} /></label>}
      </div>
      {doimiy && fil.length > 0 && (
        <label>{t('Filial')}
          <select value={f.filial} onChange={set('filial')}>
            <option value="">{t('Butun salon uchun (umumiy)')}</option>
            {fil.map((x) => <option key={x.id} value={x.id}>{t('Filial: {f}', { f: x.nomi })}</option>)}
          </select>
        </label>
      )}
      <label>{t('Izoh')}<input value={f.izoh} maxLength={300} onChange={set('izoh')} /></label>
      {kichik && <p className="xato">{t("Summa juda kichik — kamida 1 000 so'm. Nol tushib qolmadimi?")}</p>}
      <button className={doimiy ? 'ikkinchi' : undefined} disabled={yetishmaydi.length > 0 || kichik || band} onClick={yubor}>{band ? t('Saqlanmoqda…') : tugma}</button>
      {yetishmaydi.length > 0 && <p className="malumot r2-sabab">{t("To'ldiring: {nima}", { nima: yetishmaydi.join(', ') })}</p>}
    </div>
  )
}

// Xarajat turlari (avvalgi «moddalar»). Ichki «to'g'ridan-to'g'ri / operatsion» bo'linishi foyda hisobotida alohida
// qator bo'lib ko'rinmaydi — tanlovi UI dan olib tashlandi (yangi tur oddiy xarajat bo'ladi).
function ModdalarBloki({ moddalar, bajar }) {
  const [nomi, setNomi] = useState('')
  const oz = moddalar.filter((m) => !m.standart)
  return (
    <details className="blok amal">
      <summary>{t('Xarajat turlari')}</summary>
      <div className="stack">
        <p className="malumot">{t('Tayyor turlar: {r}.', { r: moddalar.filter((m) => m.standart).map((m) => serverNomi(m.nomi)).join(', ') })}</p>
        {oz.map((m) => <ModdaQator key={`${m.kod}-${m.nomi}`} m={m} bajar={bajar} />)}
        <label>{t('Yangi xarajat turi')}<input value={nomi} maxLength={100} placeholder={t('masalan: Gul bezak')} onChange={(e) => setNomi(e.target.value)} /></label>
        <button className="ikkinchi" disabled={!nomi.trim()}
          onClick={() => bajar(() => moddaQosh({ nomi, togridan: false }), t("Xarajat turi qo'shildi.")).then((ok) => ok && setNomi(''))}>{t("Qo'shish")}</button>
      </div>
    </details>
  )
}
