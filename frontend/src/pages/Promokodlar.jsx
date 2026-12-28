import { Fragment, useCallback, useEffect, useState } from 'react'
import {
  aksessuarlar, kategoriyalar, promokodOzgartir, promokodYarat, promokodlar, salonchilar, som, xatoMatni,
} from '../api'
import SummaInput from '../components/SummaInput'
import useBand from '../components/useBand'
import NavIkona from '../components/NavIkona'
import { Yorliq } from '../components/SozlamaUI'
import { haftaKuni, oyKunli } from '../components/kalendar/sana'
import { t, tn } from '../lugat'

const HOLAT = {
  faol: t('Faol'), rejalashtirilgan: t('Rejalashtirilgan'), muddati_otgan: t("Muddati o'tgan"), limiti_tugagan: t('Limiti tugagan'),
  toxtatilgan: t("To'xtatilgan"), arxiv: t('Arxiv'),
}
const KUNLAR = [0, 1, 2, 3, 4, 5, 6].map((i) => haftaKuni(i, true))

const qiymatMatni = (p) => {
  if (p.chegirma_turi === 'foiz') return `${p.qiymat}%`
  if (p.chegirma_turi === 'summa') return som(p.qiymat)
  return t('bepul: {a}', { a: p.aksessuar || t('aksessuar') })
}

// 4.18: promokodlar — faqat rahbar yaratadi va boshqaradi; har kod bo'yicha statistika (FT-21.11).
export default function Promokodlar() {
  const [royxat, setRoyxat] = useState([])
  const [filtr, setFiltr] = useState('hammasi')
  const [xabar, setXabar] = useState({ turi: '', matn: '' })
  const [forma, setForma] = useState(false)
  const [ochiq, setOchiq] = useState(null)

  const yukla = useCallback(() => promokodlar().then(setRoyxat), [])
  useEffect(() => { yukla().catch((e) => setXabar({ turi: 'xato', matn: xatoMatni(e) })) }, [yukla])

  const bajar = async (fn, ok) => {
    setXabar({ turi: '', matn: '' })
    try {
      const r = await fn()
      setXabar({ turi: 'ok', matn: typeof ok === 'function' ? ok(r) : ok })
      await yukla().catch(() => {})  // (747) amal bajarildi: qayta yuklash xatosi uni «xato» qilmasin — forma to'lgan qolib, qayta bosilsa ikki marta yozilardi
      return true
    } catch (e) { setXabar({ turi: 'xato', matn: xatoMatni(e) }); return false }
  }

  const korinadigan = royxat.filter((p) => (filtr === 'hammasi' ? p.holat !== 'arxiv' : p.holat === filtr))

  // Kanvas: «Kodlar» sarlavhasi, o'ngda holat filtri va «Promokod yaratish»; kodlar — jadval, qator bosilsa tafsilot va amallar
  return (
    <div className="soz-kodlar">
      <div className="soz-kichik-bosh soz-kodlar-bosh">
        <h3>{t('Kodlar')}</h3>
        <select className="soz-tanlov" aria-label={t('Kod holati')} value={filtr} onChange={(e) => setFiltr(e.target.value)}>
          <option value="hammasi">{t('Hammasi (arxivsiz)')}</option>
          {Object.entries(HOLAT).map(([k, nom]) => <option key={k} value={k}>{nom}</option>)}
        </select>
        <button type="button" className="ikkinchi kichik" aria-expanded={forma} onClick={() => setForma(!forma)}>{forma ? t('Yopish') : t('Promokod yaratish')}</button>
      </div>
      {xabar.matn && <p className={xabar.turi === 'xato' ? 'xato' : 'soz-izoh'}>{xabar.matn}</p>}
      {forma && <PromokodForma onYuborish={(b) => bajar(() => promokodYarat(b),
        (r) => (r.kodlar.length === 1 ? t('Kod yaratildi: {k}', { k: r.kodlar[0] }) : tn(r.kodlar.length, '{n} ta kod yaratildi: {k}', { k: r.kodlar.join(', ') }))).then((ok) => { if (ok) setForma(false); return ok })} />}
      {korinadigan.length === 0 ? <p className="soz-izoh">{t("Bu holatda kod yo'q.")}</p> : (
        <table className="soz-jadval soz-kod-jadval">
          <thead><tr><th>{t('Kod')}</th><th className="ong">{t('Chegirma')}</th><th>{t('Muddat')}</th><th className="ong">{t('Ishlatildi')}</th><th>{t('Holat')}</th></tr></thead>
          <tbody>
            {korinadigan.map((p) => (
              <Fragment key={p.id}>
                <tr className={`soz-bosiladi${ochiq === p.id ? ' ochiq' : ''}`} tabIndex={0} aria-expanded={ochiq === p.id}
                  onClick={() => setOchiq(ochiq === p.id ? null : p.id)} onKeyDown={(e) => (e.key === 'Enter' || e.key === ' ') && (e.preventDefault(), setOchiq(ochiq === p.id ? null : p.id))}>
                  <td><span className="soz-kod"><NavIkona nom="yorliq" className="tugma-ikon" />{p.kod}</span></td>
                  <td className="ong">{qiymatMatni(p)}</td>
                  <td className="soz-mute">{muddatMatni(p)}</td>
                  <td className="ong">{p.limit ? `${p.ishlatilgan} / ${p.limit}` : p.ishlatilgan || '—'}</td>
                  <td><Yorliq tur={HOLAT_RANG[p.holat]}>{HOLAT[p.holat]}</Yorliq></td>
                </tr>
                {ochiq === p.id && (
                  <tr className="soz-kod-tafsilot"><td colSpan={5}>
                    <p className="soz-izoh">
                      {p.turi === 'bir_martalik' ? t('Bir martalik') : `${t("Ko'p martalik")}${p.limit ? `, ${t('limit {n}', { n: p.limit })}` : ''}`}
                      {p.min_summa ? ` · ${t('min. {s}', { s: som(p.min_summa) })}` : ''}
                      {p.maks_chegirma ? ` · ${t('maks. {s}', { s: som(p.maks_chegirma) })}` : ''}
                      {p.kategoriyalar.length > 0 ? ` · ${p.kategoriyalar.join(', ')}` : ''}
                      {p.hafta_kunlari ? ` · ${p.hafta_kunlari.map((k) => KUNLAR[k]).join(', ')}` : ''}
                      {p.salonchi ? ` · ${t('salonchi: {s}', { s: p.salonchi })}` : ''}
                      {p.tugashiga_kun !== null && p.holat === 'faol' ? ` · ${tn(p.tugashiga_kun, 'tugashiga {n} kun')}` : ''}
                    </p>
                    <p className="soz-izoh">
                      {t('Chegirma: {c} · tushum: {s} · yangi mijoz: {y} · qaytgan: {q}', { c: som(p.chegirma_jami), s: som(p.tushum), y: p.yangi_mijozlar, q: p.qaytgan_mijozlar })}
                      {p.sotuvchilar.length > 0 && ` · ${p.sotuvchilar.join(', ')}`}
                    </p>
                    {p.izoh && <p className="soz-izoh">{p.izoh}</p>}
                    <div className="soz-tugmalar">
                      {p.holat === 'toxtatilgan' || p.holat === 'arxiv' ? (
                        <button className="ikkinchi kichik" onClick={() => bajar(() => promokodOzgartir(p.id, { holat: 'faol' }), t('Kod yoqildi.'))}>{t('Yoqish')}</button>
                      ) : (
                        <button className="ikkinchi kichik" onClick={() => bajar(() => promokodOzgartir(p.id, { holat: 'toxtatilgan' }), t("Kod to'xtatildi."))}>{t("To'xtatish")}</button>
                      )}
                      {p.holat !== 'arxiv' && (
                        <button className="ikkinchi kichik" onClick={() => bajar(() => promokodOzgartir(p.id, { holat: 'arxiv' }), t('Kod arxivlandi.'))}>{t('Arxivlash')}</button>
                      )}
                      <Uzaytirish p={p} bajar={bajar} />
                    </div>
                  </td></tr>
                )}
              </Fragment>
            ))}
          </tbody>
        </table>
      )}
    </div>
  )
}

const HOLAT_RANG = { faol: 'yashil', rejalashtirilgan: 'kok', muddati_otgan: 'yopiq', limiti_tugagan: 'ogoh', toxtatilgan: 'yopiq', arxiv: 'yopiq' }
const qisqaSana = (s) => { const [, m, d] = String(s).split('-'); return `${Number(d)} ${oyKunli(Number(m) - 1)}` }
const muddatMatni = (p) => {
  if (!p.boshlanish && !p.tugash) return p.salonchi ? `${t('doimiy')} · ${t('salonchi')}` : t('doimiy')
  return `${p.boshlanish ? qisqaSana(p.boshlanish) : '…'} – ${p.tugash ? qisqaSana(p.tugash) : t('muddatsiz')}`
}

function Uzaytirish({ p, bajar }) {
  const [sana, setSana] = useState('')
  const [limit, setLimit] = useState('')
  if (p.holat === 'arxiv') return null
  return (
    <>
      {p.turi !== 'bir_martalik' && (
        <>
          <input type="number" min="1" value={limit} placeholder={p.limit ? t('Limit: {n}', { n: p.limit }) : t('Limit')} aria-label={t('Yangi limit')}
            onChange={(e) => setLimit(e.target.value)} />
          <button className="ikkinchi kichik" disabled={!(Number(limit) > 0)}
            onClick={() => bajar(() => promokodOzgartir(p.id, { limit: Number(limit) }), t('Limit yangilandi.')).then((ok) => ok && setLimit(''))}>
            {t("Limitni o'zgartirish")}
          </button>
        </>
      )}
      <input type="date" value={sana} min={p.boshlanish || undefined} onChange={(e) => setSana(e.target.value)} aria-label={t('Yangi tugash sanasi')} />
      <button className="ikkinchi kichik" disabled={!sana}
        onClick={() => bajar(() => promokodOzgartir(p.id, { tugash: sana }), t('Muddat yangilandi.')).then((ok) => ok && setSana(''))}>
        {t("Muddatni o'zgartirish")}
      </button>
    </>
  )
}

const BOSH = { kod: '', turi: 'kop_martalik', chegirma_turi: 'foiz', qiymat: '', muddat: '', manba: 'aksiya', soni: 1, bir_mijozga: 1 }

function PromokodForma({ onYuborish }) {
  const [f, setF] = useState(BOSH)
  const [kats, setKats] = useState([])
  const [aks, setAks] = useState([])
  const [sal, setSal] = useState([])
  const [tanKat, setTanKat] = useState([])
  const [kunlar, setKunlar] = useState([])
  useEffect(() => {
    kategoriyalar().then((k) => setKats(k.filter((x) => x.turi === 'libos'))).catch(() => {})
    aksessuarlar().then(setAks).catch(() => {})
    salonchilar().then(setSal).catch(() => {})
  }, [])
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })
  const almash = (royxat, setRoyxat, v) => setRoyxat(royxat.includes(v) ? royxat.filter((x) => x !== v) : [...royxat, v])
  const kop = Number(f.soni) > 1
  const tayyor = f.chegirma_turi === 'aksessuar' ? !!f.aksessuar : Number(f.qiymat) > 0

  const [band, ishla] = useBand()  // (612) 500 talik to'plam ikki bosishda 1000 ta bo'lmasin
  const yubor = () => ishla(() => {
    const b = {
      kod: kop ? '' : f.kod, prefiks: kop ? f.kod : '', soni: Number(f.soni) || 1,
      turi: f.turi, chegirma_turi: f.chegirma_turi, qiymat: f.chegirma_turi === 'aksessuar' ? 0 : Number(f.qiymat),
      manba: f.manba, izoh: f.izoh || '', bir_mijozga: Number(f.bir_mijozga) || 1, kategoriyalar: tanKat,
    }
    if (f.chegirma_turi === 'aksessuar') b.aksessuar = Number(f.aksessuar)
    if (f.boshlanish) b.boshlanish = f.boshlanish
    if (['1', '3', '6'].includes(f.muddat)) b.muddat_oy = Number(f.muddat)
    else if (f.muddat === 'sana' && f.tugash) b.tugash = f.tugash
    for (const k of ['limit', 'min_summa', 'maks_chegirma', 'salonchi']) if (f[k]) b[k] = Number(f[k])
    if (kunlar.length > 0) b.hafta_kunlari = [...kunlar].sort()
    return onYuborish(b).then((ok) => { if (ok) { setF(BOSH); setTanKat([]); setKunlar([]) } })
  })

  return (
    <div className="soz-tahrir soz-promo-forma">
      <h4 className="r2-kichik-sarlavha">{t('Yangi promokod')}</h4>
      <div className="stack">
        <label>{t('Nechta kod')}
          <input type="number" min="1" max="500" value={f.soni} onChange={set('soni')} />
        </label>
        <label>{kop ? t('Kod boshi (ixtiyoriy, masalan TOY-)') : t("Kod (bo'sh qoldirilsa tizim o'zi yaratadi)")}
          <input value={f.kod} maxLength={kop ? 10 : 30} onChange={(e) => setF({ ...f, kod: e.target.value.toUpperCase() })} />
        </label>
        {kop ? <p className="malumot">{t("Bir yo'la yaratilgan kodlarning har biri noyob va bir martalik bo'ladi.")}</p> : (
          <select value={f.turi} onChange={set('turi')}>
            <option value="kop_martalik">{t("Ko'p martalik")}</option>
            <option value="bir_martalik">{t('Bir martalik')}</option>
          </select>
        )}
        <select value={f.chegirma_turi} onChange={set('chegirma_turi')}>
          <option value="foiz">{t('Foiz chegirma')}</option>
          <option value="summa">{t("Summa chegirma (so'm)")}</option>
          <option value="aksessuar">{t('Bepul aksessuar')}</option>
        </select>
        {f.chegirma_turi === 'aksessuar' ? (
          <select value={f.aksessuar || ''} onChange={set('aksessuar')}>
            <option value="">{t('Aksessuarni tanlang')}</option>
            {aks.map((a) => <option key={a.id} value={a.id}>{a.nomi}</option>)}
          </select>
        ) : (
          <label>{f.chegirma_turi === 'foiz' ? t('Foiz (1–100)') : t("Summa, so'm")}
            {f.chegirma_turi === 'foiz'
              ? <input type="number" min="1" max="100" value={f.qiymat} onChange={set('qiymat')} />
              : <SummaInput value={f.qiymat} onChange={set('qiymat')} />}
          </label>
        )}
        <label>{t("Boshlanish (bo'sh — bugundan)")}
          <input type="date" value={f.boshlanish || ''} onChange={set('boshlanish')} />
        </label>
        <select value={f.muddat} onChange={set('muddat')}>
          <option value="">{t('Muddatsiz')}</option>
          <option value="1">{tn(1, '{n} oy')}</option><option value="3">{tn(3, '{n} oy')}</option><option value="6">{tn(6, '{n} oy')}</option>
          <option value="sana">{t('Tugash sanasini tanlash')}</option>
        </select>
        {f.muddat === 'sana' && <input type="date" value={f.tugash || ''} min={f.boshlanish || undefined} onChange={set('tugash')} aria-label={t('Tugash sanasi')} />}
        {!kop && f.turi === 'kop_martalik' && (
          <div className="qator keng">
            <label>{t('Umumiy limit')}<input type="number" min="1" placeholder={t('cheksiz')} value={f.limit || ''} onChange={set('limit')} /></label>
            <label>{t('Bitta mijozga')}<input type="number" min="1" value={f.bir_mijozga} onChange={set('bir_mijozga')} /></label>
          </div>
        )}
        <div className="qator keng">
          <label>{t('Minimal summa')}<SummaInput value={f.min_summa || ''} onChange={set('min_summa')} /></label>
          <label>{t('Maks. chegirma')}<SummaInput value={f.maks_chegirma || ''} onChange={set('maks_chegirma')} /></label>
        </div>
        {kats.length > 0 && (
          <fieldset className="guruh stack">
            <legend>{t('Faqat shu kategoriyalar (belgilanmasa — hammasi)')}</legend>
            {kats.map((k) => (
              <label key={k.id} className="qator">
                <input type="checkbox" checked={tanKat.includes(k.id)} onChange={() => almash(tanKat, setTanKat, k.id)} />{k.nomi}
              </label>
            ))}
          </fieldset>
        )}
        <fieldset className="guruh">
          <legend>{t('Olib ketish kuni (belgilanmasa — istalgan kun)')}</legend>
          <div className="qator kunlar">
            {KUNLAR.map((nom, i) => (
              <label key={nom}><input type="checkbox" checked={kunlar.includes(i)} onChange={() => almash(kunlar, setKunlar, i)} />{nom}</label>
            ))}
          </div>
        </fieldset>
        <select value={f.salonchi || ''} onChange={set('salonchi')}>
          <option value="">{t("Salonchiga bog'lanmagan")}</option>
          {sal.map((s) => <option key={s.id} value={s.id}>{t('Salonchi: {s}', { s: s.ism })}</option>)}
        </select>
        {!f.salonchi && (
          <select value={f.manba} onChange={set('manba')}>
            <option value="aksiya">{t('Manba: aksiya')}</option>
            <option value="instagram">{t('Manba: {m}', { m: 'Instagram' })}</option>
            <option value="telegram">{t('Manba: {m}', { m: 'Telegram' })}</option>
          </select>
        )}
        <label>{t('Izoh')}<input value={f.izoh || ''} maxLength={300} onChange={set('izoh')} /></label>
        <button disabled={!tayyor || band} onClick={yubor}>{band ? t('Saqlanmoqda…') : t('Yaratish')}</button>
      </div>
    </div>
  )
}
