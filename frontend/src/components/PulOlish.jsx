import { useCallback, useEffect, useState } from 'react'
import { guruhla, pulOl, pulOlishHolati, sanaMatni, som, xatoMatni } from '../api'
import { t, tn } from '../lugat'
import { serverNomi } from '../nomlar'
import useOxirgi from '../oxirgi'
import NavIkona from './NavIkona'
import Sahifali from './Sahifalash'
import SummaInput from './SummaInput'
import Tasdiq from './Tasdiq'

// Rahbar kassadagi yig'ilgan pulni oladi (336). Hisob serverda (backend/apps/cash/pul_olish.py), Telegramdagi bilan bir xil:
// yopilgan kunlar puli va ochiq smenaning bugungi puli alohida turadi, aralashmaydi.
const USTUN = [['naqd', t('Naqd')], ['karta', t('Terminal')], ['otkazma', t("O'tkazma")]]
const vaqtMatni = (v) => new Date(v).toLocaleString('ru-RU', { day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit' }).replace(',', '')
const davr = (h) => (!h.kun ? t("Yopilgan kun yo'q") : h.kun === 1 ? sanaMatni(h.dan) : `${sanaMatni(h.dan)} – ${sanaMatni(h.gacha)} · ${tn(h.kun, '{n} kun')}`)

function Jadval({ h }) {
  if (!h.qatorlar.length) return <p className="malumot">{t("Bu davrda pul harakati yo'q.")}</p>
  const son = (n) => (n ? <span className={n < 0 ? 'kassa-chiqim' : ''}>{n < 0 ? '−' : ''}{guruhla(Math.abs(n))}</span> : <span className="malumot">—</span>)
  return (
    <div className="hisobot-ora">
      <table className="kassa-jadval po-jadval">
        <thead><tr><th>{t('Nimadan')}</th>{USTUN.map(([k, n]) => <th key={k} className="ong">{n}</th>)}</tr></thead>
        <tbody>
          {h.qatorlar.map((q) => (
            <tr key={q.nomi}>
              <td>{serverNomi(q.nomi)}
                {q.nomi === 'Xarajatlar' && h.xarajatlar.map(([m, s]) => <small key={m} className="po-modda">{serverNomi(m)}: {guruhla(s)}</small>)}</td>
              {USTUN.map(([k]) => <td key={k} className="ong">{son(q[k])}</td>)}
            </tr>
          ))}
        </tbody>
        <tfoot><tr><td>{t('Jami')}</td>{USTUN.map(([k]) => <td key={k} className="ong">{guruhla(h[k])}</td>)}</tr></tfoot>
      </table>
    </div>
  )
}

function KassaPuli({ h, onOl, band }) {
  const [qaysi, setQaysi] = useState(h.eski ? 'eski' : 'jami') // 'eski' | 'jami' | 'boshqa'
  const [yozilgan, setYozilgan] = useState('')
  const [tasdiq, setTasdiq] = useState(false)
  const summa = qaysi === 'eski' ? h.eski : qaysi === 'jami' ? h.jami : Number(yozilgan || 0)
  const kop = summa > h.jami
  const bugundan = Math.max(0, summa - h.eski)
  const tanlov = [...(h.eski ? [['eski', t('Yopilgan kunlar puli'), h.eski]] : []),
    ...(h.jami > h.eski ? [['jami', h.eski ? t('Bugungisi bilan') : t('Bugungi pul'), h.jami]] : []), ['boshqa', t('Boshqa summa'), null]]
  return (
    <div className="po-tor">
      <section className="blok kassa-panel" aria-label={t("Yig'ilgan pul hisoboti")}>
        <div className="kassa-panel-bosh"><h3><NavIkona nom="hujjat" className="tugma-ikon" />{h.filial_nomi || (h.umumiy ? t('Umumiy kassa') : t("Yig'ilgan pul"))}</h3><span className="malumot">{davr(h)}</span></div>
        {h.oxirgi && <p className="malumot">{t('Oxirgi marta olingan: {vaqt}, {ism}, {summa}', { vaqt: vaqtMatni(h.oxirgi.vaqt), ism: h.oxirgi.rahbar, summa: som(h.oxirgi.summa) })}</p>}
        <Jadval h={h.hisobot} />
        {h.hisobot.tasdiqlanmagan > 0 && <p className="malumot">{t("O'tkazmaning {summa} qismi hali tasdiqlanmagan.", { summa: som(h.hisobot.tasdiqlanmagan) })}</p>}
        {h.bugun && (
          <div className="po-bugun">
            <h4>{t('Ochiq smena puli ({sana})', { sana: sanaMatni(h.smena_sana) })}</h4>
            <p className="malumot">{t("Yuqoridagi hisobga qo'shilmagan.")}</p>
            <Jadval h={h.bugun} />
          </div>
        )}
      </section>
      <section className="blok kassa-panel" aria-label={t('Kassadan olish')}>
        <div className="kassa-panel-bosh"><h3><NavIkona nom="hamyon" className="tugma-ikon" />{t('Kassadan olish')}</h3></div>
        {h.jami === 0 ? <p className="malumot">{t("Hozir kassada olinadigan naqd yo'q.")}</p> : (
          <>
            <div className="oluvchilar" role="radiogroup" aria-label={t('Qancha olinadi')}>
              {tanlov.map(([k, nomi, s]) => (
                <button key={k} type="button" role="radio" aria-checked={qaysi === k} className={`oluvchi${qaysi === k ? ' tanlandi' : ''}`} onClick={() => setQaysi(k)}>
                  <span className="oluvchi-radio" aria-hidden="true" />
                  <span className="oluvchi-matn"><b>{nomi}</b>{s != null && <small>{som(s)}</small>}</span>
                </button>
              ))}
            </div>
            {qaysi === 'boshqa' && (
              <label className="kassa-yorliq">{t('Olgan summangiz')}
                <SummaInput className="kassa-maydon" value={yozilgan} onChange={(e) => setYozilgan(e.target.value)} placeholder="0" /></label>
            )}
            <div className="kassa-final"><span>{t('Olinadi')}</span><b>{som(summa)}</b></div>
            {kop && <p className="xato">{t("Kassada hisob bo'yicha {summa} bor.", { summa: som(h.jami) })}</p>}
            {h.sanalmagan && <p className="izoh-q"><NavIkona nom="yordam" className="tugma-ikon" /><span>{t("Oxirgi smena o'zi yopilgan, pul sanalmagan. Olishdan oldin sanang.")}</span></p>}
            {h.kutmoqda > 0 && <p className="izoh-q"><NavIkona nom="yordam" className="tugma-ikon" /><span>{t('Sizga topshirilgan {summa} hali qabul qilinmagan, u bu hisobga kirmaydi.', { summa: som(h.kutmoqda) })}</span></p>}
            <button type="button" className="kassa-toliq" disabled={band || summa <= 0 || kop} onClick={() => setTasdiq(true)}>{t('Pulni oldim')}</button>
          </>
        )}
      </section>
      {tasdiq && (
        <Tasdiq sarlavha={t('{summa} oldingizmi?', { summa: som(summa) })} xavfli={false} tugma={t('Ha, oldim')} tayyor={!band}
          matn={[t('Pulni xodim bilan sanang.'), bugundan > 0 ? t('Shundan {summa} — ochiq smenaning bugungi puli.', { summa: som(bugundan) }) : '',
            t('Kassada {summa} qoladi.', { summa: som(h.jami - summa) })].filter(Boolean).join(' ')}
          onYop={() => setTasdiq(false)} onTasdiq={() => { setTasdiq(false); onOl(h, summa) }} />
      )}
    </div>
  )
}

export default function PulOlish({ onOlindi }) {
  const [d, setD] = useState(null)
  const [xabar, setXabar] = useState({ turi: '', matn: '' })
  const [band, setBand] = useState(false)
  const [ochiq, setOchiq] = useState(null)
  const oxirgi = useOxirgi()
  // (752) «Olindi» xabari yangilash xatosi bilan almashmasin: pul olingan, rahbar esa «xato» ko'rib qayta urinardi
  const yukla = useCallback(() => oxirgi(pulOlishHolati(), setD).catch((e) => setXabar((x) => (x.turi === 'ok' ? x
    : { turi: 'xato', matn: xatoMatni(e) }))), [oxirgi])
  useEffect(() => { yukla() }, [yukla])
  const ol = async (h, summa) => {
    if (band) return
    setBand(true)
    setXabar({ turi: '', matn: '' })
    try {
      const r = await pulOl({ filial: h.filial, summa, eski: h.eski, oxirgi_id: h.oxirgi_id })
      setXabar({ turi: 'ok', matn: t('Olindi: {summa}. Yangi hisob boshlandi.', { summa: som(r.summa) }) })
      onOlindi?.()
    } catch (e) {
      setXabar({ turi: 'xato', matn: xatoMatni(e) })
    }
    await yukla()  // xatoda ham: hisob o'zgargan bo'lsa yangisi ko'rinsin
    setBand(false)
  }
  if (!d) return xabar.matn ? <p className="xato">{xabar.matn}</p> : <p className="malumot">{t('Yuklanmoqda…')}</p>
  return (
    <>
      {xabar.matn && <p className={`amal-xabar${xabar.turi === 'xato' ? ' xato' : ''}`} role="status">{xabar.matn}</p>}
      {!d.kassalar.length && <p className="malumot">{t('Kassada hali smena ochilmagan.')}</p>}
      {d.kassalar.map((h) => <KassaPuli key={`${h.filial}|${h.oxirgi_id}|${h.eski}|${h.jami}`} h={h} band={band} onOl={ol} />)}
      {d.tarix.length > 0 && (
        <section className="blok kassa-panel" aria-label={t('Oldingi olishlar')}>
          <div className="kassa-panel-bosh"><h3><NavIkona nom="tarix" className="tugma-ikon" />{t('Oldingi olishlar')}</h3></div>
          <Sahifali royxat={d.tarix} hajm={10} kalit="olish">{(qism) => qism.map((o) => (
            <div key={o.id} className="po-tarix">
              <button type="button" className="po-tarix-bosh" aria-expanded={ochiq === o.id} onClick={() => setOchiq(ochiq === o.id ? null : o.id)}>
                <span><b>{vaqtMatni(o.vaqt)}</b><small>{o.rahbar}{o.filial_nomi ? ` · ${o.filial_nomi}` : o.umumiy ? ` · ${t('Umumiy kassa')}` : ''} · {o.kun ? davr(o) : t('Bugungi pul')}{o.kun > 0 && o.bugungi ? ` ${t('va bugungi pul')}` : ''}</small></span>
                <b>{som(o.summa)}</b>
              </button>
              {ochiq === o.id && (
                <div className="po-tarix-ich">
                  {o.summa !== o.kutilgan && <p className="malumot">{t("Hisob bo'yicha {summa} edi.", { summa: som(o.kutilgan) })}</p>}
                  <Jadval h={o.hisobot.eski} />
                  {o.hisobot.bugun && <div className="po-bugun"><h4>{t('Ochiq smena puli')}</h4><Jadval h={o.hisobot.bugun} /></div>}
                </div>
              )}
            </div>
          ))}</Sahifali>
        </section>
      )}
    </>
  )
}
