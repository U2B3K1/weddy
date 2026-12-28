import TasdiqOyna from '../components/Tasdiq'
import useBand from '../components/useBand'
import { useCallback, useEffect, useRef, useState } from 'react'
import { useFilialdaSaqla } from '../components/FilialTanlov'
import KpiFiltr from '../components/KpiFiltr'
import { BoshAmal } from '../components/BoshJoy'
import Info from '../components/Info'
import Manekin from '../components/Manekin'
import StandartRasm from '../components/StandartRasm'
import NavIkona from '../components/NavIkona'
import Tasma from '../components/Tasma'
import { oyKunliToliq } from '../components/kalendar/sana'
import { t, tn } from '../lugat'
import { Belgi } from '../components/ZakazQatorlari'
import Oyna from '../components/Oyna'
import Tasir from '../components/Tasir'
import { narxTasiri } from '../tasir'
import {
  aksessuarManekinOchir, aksessuarManekinSaqla, aksessuarManekinYukla, aksessuarOzgartir, aksessuarRad, aksessuarRasmOchir, aksessuarRasmYukla, aksessuarTafsilot, aksessuarTasdiq, aksessuarYarat, aksessuarlar, donaFilial, donaHolati, filiallar, donaTamirTugat, donaTamirga, donalarQosh, partiyaOzgartir,
  kategoriyalar, sanaMatni, som, guruhla, xatoMatni, yetkazibBeruvchilar,
} from '../api'
import SummaInput from '../components/SummaInput'

// Dona soni: butun son 1..200 — backend `soni` (max_value=200) bilan bir xil (605)
const soniTogri = (v) => { const n = Number(v); return Number.isInteger(n) && n >= 1 && n <= 200 }

// «i» matni: partiya va yangi aksessuar formalarida bir xil
const TOLANDI_INFO = () => t("Yetkazib beruvchiga hozir berilgan pul. Bo'sh qoldirsangiz — to'liq to'langan deb yoziladi; kamroq yozsangiz, qolgani unga qarz bo'lib turadi. Bu pul kassadan chiqmaydi.")

const DONA_HOLAT = { bosh: t("Bo'sh"), tamirda: t("Ta'mirda"), yoqolgan: t("Yo'qolgan"), arxiv: t('Arxiv') }

// 4.4: aksessuarlar faqat ijaraga; har bir dona alohida raqamli yorliq bilan hisobga olinadi.
// Ko'rinish liboslar bilan bir xil (Point uslubi): kichik ko'rsatkichlar, bitta asboblar paneli, ustunli jadval,
// qator bosilganda tafsilot shu joyda ochiladi; qo'shish — oynada.
// Kanvas (LibosBolimShisha, «Aksessuarlar»): 4 ko'rsatkich, tasdiq kutayotganlar qatori; chapda ro'yxat — har dona rangli katak,
// o'ngda tanlangan aksessuar: narx, donalar kimda, ta'mir va dona qo'shish. Keng ekranda birinchisi o'zi tanlanadi.
const BU_YIL = new Date().getFullYear()
const RANG = { bosh: t("Bo'sh"), bron: t('Bron'), mijozda: t('Mijozda'), tamirda: t("Ta'mirda"), yoqolgan: t("Yo'qolgan") }
const sanaQisqa = (s) => { const [, m, d] = String(s).split('-'); return `${Number(d)} ${oyKunliToliq(Number(m) - 1)}` }

export default function AksessuarBolimi({ rahbar }) {
  const [royxat, setRoyxat] = useState([])
  const [kats, setKats] = useState(null)  // null — hali yuklanmagan (ogohlantirish yuklanayotganda chiqmasin)
  const [ochiq, setOchiq] = useState(null)
  const [xabar, setXabar] = useState({ turi: '', matn: '' })
  const [kat, setKat] = useFilialdaSaqla('aksessuar:kat', '')  // filial almashganda filtrlar saqlanadi
  const [holat, setHolat] = useFilialdaSaqla('aksessuar:holat', 'faol')
  const [q, setQ] = useState('')
  const [oyna, setOyna] = useState(false)
  const [tasdiqOchiq, setTasdiqOchiq] = useState(false)
  const [keng, setKeng] = useState(() => window.matchMedia('(min-width: 1024px)').matches)
  useEffect(() => {
    const m = window.matchMedia('(min-width: 1024px)'); const h = (e) => setKeng(e.matches)
    m.addEventListener('change', h); return () => m.removeEventListener('change', h)
  }, [])

  const yukla = useCallback(async () => {
    const [a, k] = await Promise.all([aksessuarlar(), kategoriyalar()])
    setRoyxat(a); setKats(k.filter((x) => x.turi === 'aksessuar'))
  }, [])
  useEffect(() => { yukla().catch((e) => setXabar({ turi: 'xato', matn: xatoMatni(e) })) }, [yukla])
  const [ybs, setYbs] = useState([])  // yetkazib beruvchilar (faqat rahbar)
  useEffect(() => { if (rahbar) yetkazibBeruvchilar().then(setYbs).catch(() => {}) }, [rahbar])

  const bajar = async (fn, ok) => {
    setXabar({ turi: '', matn: '' })
    try { await fn(); setXabar({ turi: 'ok', matn: ok }); await yukla().catch(() => {}); return true } catch (e) {
      setXabar({ turi: 'xato', matn: xatoMatni(e) }); return false
    }
  }

  const kutayotgan = royxat.filter((a) => a.holat === 'tasdiq_kutilmoqda')
  const katalogda = royxat.filter((a) => a.holat !== 'tasdiq_kutilmoqda')
  const faol = katalogda.filter((a) => a.holat !== 'arxiv')
  const s = q.trim().toLowerCase()
  const korinadi = katalogda.filter((a) => (!kat || a.kategoriya === kat)
    && (holat === 'hammasi' || (holat === 'arxiv' ? a.holat === 'arxiv' : a.holat !== 'arxiv'))
    && (!s || a.nomi.toLowerCase().includes(s) || a.kod.toLowerCase().includes(s)))
  const katNomlari = [...new Set(katalogda.map((a) => a.kategoriya))].sort()
  const hol = faol.flatMap((a) => a.dona_holatlari || [])
  const sana = (h) => hol.filter((x) => x === h).length
  const joriyId = ochiq ?? (keng ? korinadi[0]?.id ?? null : null)

  return (
    <div className="stack aks-sahifa">
      {/* «Aksessuar qo'shish» — tablar qatorining o'ng tomonida (kanvas) */}
      <BoshAmal>
        <button type="button" className="bosh-tugma" disabled={!kats?.length} onClick={() => setOyna(true)}>
          <NavIkona nom="qosh" className="tugma-ikon" />{t("Aksessuar qo'shish")}
        </button>
      </BoshAmal>
      {/* aksessuar ochiq bo'lsa xabar uning ichida chiqadi */}
      {xabar.matn && joriyId == null && <p className={`amal-xabar${xabar.turi === 'xato' ? ' xato' : ''}`}>{xabar.matn}</p>}
      {kats?.length === 0 && (
        <p className="ogohlantirish">{rahbar ? t("Aksessuar kategoriyasi yo'q: «Liboslar» bo'limidagi «Kategoriyalar» tugmasi orqali turi «Aksessuar» bo'lgan kategoriya yarating.") : t("Aksessuar kategoriyasi yo'q. Rahbar kategoriya yaratishi kerak.")}</p>
      )}

      <section className="dash-kpi libos-kpi" aria-label={t("Aksessuar ko'rsatkichlari")}>
        <KpiFiltr nom={t('Jami donalar')} son={hol.length} ikon="toj" rang="tilla" izoh={tn(faol.length, '{n} tur aksessuar')} />
        <KpiFiltr nom={t('Ijaraga tayyor')} son={sana('bosh')} ikon="bajarildi" rang="yashil" izoh={t("hozir javonda, bo'sh")} />
        <KpiFiltr nom={t('Band')} son={sana('bron') + sana('mijozda')} ikon="mijoz" rang="kok" izoh={t('{a} bron · {b} mijozda', { a: sana('bron'), b: sana('mijozda') })} />
        <KpiFiltr nom={t("Ta'mirda yoki yo'qolgan")} son={sana('tamirda') + sana('yoqolgan')} ikon="tamir" rang="pushti"
          izoh={t("{a} ta'mirda · {b} yo'qolgan", { a: sana('tamirda'), b: sana('yoqolgan') })} />
      </section>

      {rahbar && kutayotgan.length > 0 && (
        <div className="aks-tasdiq-qator">
          <NavIkona nom="soat" className="tugma-ikon" />
          <p><b>{t('Tasdiq kutmoqda:')}</b> {kutayotgan.map((a) => `${a.nomi} (${a.kod}) · ${tn(a.donalar_soni, '{n} dona')}${a.qoshgan ? ` · ${t("{kim} qo'shdi", { kim: a.qoshgan })}` : ''}`).join('; ')} — {t('narx va tannarxni tasdiqlagach ijaraga chiqadi.')}</p>
          <button type="button" className="havola" aria-expanded={tasdiqOchiq} onClick={() => setTasdiqOchiq(!tasdiqOchiq)}>{tasdiqOchiq ? t('Yopish') : t('Tasdiqlash →')}</button>
        </div>
      )}
      {rahbar && tasdiqOchiq && kutayotgan.length > 0 && (
        <section className="blok diqqat-blok">
          <h3>{t('Tasdiq kutmoqda ({n})', { n: kutayotgan.length })}</h3>
          {kutayotgan.map((a) => (
            <Tasdiq key={a.id} a={a} onYuborish={(b) => bajar(() => aksessuarTasdiq(a.id, b), t('{nom} tasdiqlandi.', { nom: a.nomi }))}
              onRad={() => bajar(() => aksessuarRad(a.id), t('{nom} rad etildi.', { nom: a.nomi }))} />
          ))}
        </section>
      )}

      {oyna && kats?.length > 0 && (
        <Oyna sarlavha={t("Aksessuar qo'shish")} onYop={() => setOyna(false)} xato={xabar.turi === 'xato' ? xabar.matn : ''}>
          <Forma kats={kats} rahbar={rahbar} ybs={ybs}
            onYuborish={async (b) => {
              const ok = await bajar(() => aksessuarYarat(b), rahbar ? t("Aksessuar qo'shildi.") : t("Aksessuar rahbar tasdig'iga yuborildi."))
              if (ok) setOyna(false)
              return ok
            }} />
        </Oyna>
      )}

      <div className={`aks-ikki${joriyId == null ? ' bitta' : ''}`}>
        <section className="blok aks-royxat" aria-label={t("Aksessuarlar ro'yxati")}>
          <div className="aks-asbob">
            <label className="qidiruv-maydon">
              <NavIkona nom="qidiruv" className="tugma-ikon" />
              <input type="search" className="jadval-qidiruv" placeholder={t('Nomi yoki kodi: FT, TJ…')} aria-label={t('Aksessuar qidirish')} value={q} onChange={(e) => setQ(e.target.value)} />
            </label>
            {katNomlari.length > 1 && (
              <select className="kichik-tanlov" value={kat} aria-label={t('Kategoriya')} onChange={(e) => setKat(e.target.value)}>
                <option value="">{t('Hamma turlar')}</option>
                {katNomlari.map((k) => <option key={k} value={k}>{k}</option>)}
              </select>
            )}
            <select className="kichik-tanlov" value={holat} aria-label={t('Holat')} onChange={(e) => setHolat(e.target.value)}>
              <option value="faol">{t('Faol')}</option><option value="arxiv">{t('Arxiv')}</option><option value="hammasi">{t('Hammasi')}</option>
            </select>
            <span className="aks-maslahat">{t("bosing — o'ngda donalari")}</span>
          </div>
          {korinadi.length === 0 ? (
            <p className="malumot jadval-bosh">{royxat.length === 0 ? t("Hali aksessuar yo'q — birinchisini qo'shing.") : t("Bu filtr bo'yicha aksessuar yo'q.")}</p>
          ) : (
            <Tasma className="jadval-ora" pastki={48}>
              <table className="aks-jadval">
                <thead><tr><th>{t('Aksessuar')}</th><th>{t('Donalar')}</th><th className="ong">{t('Tayyor')}</th><th className="ong">{t('Ijara narxi')}</th><th aria-hidden="true" /></tr></thead>
                <tbody>
                  {korinadi.map((a) => {
                    const band = (a.dona_holatlari || []).filter((h) => h === 'bron' || h === 'mijozda').length
                    return (
                      <tr key={a.id} className={joriyId === a.id ? 'tanlangan' : ''} onClick={() => { setOchiq(a.id); setXabar({ turi: '', matn: '' }) }}>
                        <td>
                          <button type="button" className="zakaz-katak" aria-pressed={joriyId === a.id}>
                            {a.rasm ? <img className="aks-eskiz" src={a.rasm} alt="" /> : <StandartRasm className="aks-eskiz" />}
                            <span className="zakaz-nom"><b>{a.nomi}</b><small>{a.kod} · {tn(a.donalar_soni, '{n} dona')}{a.holat === 'arxiv' ? ` · ${t('arxivda')}` : ''}</small></span>
                          </button>
                        </td>
                        <td>
                          <span className="aks-katakchalar" role="img" aria-label={(a.dona_holatlari || []).map((h) => RANG[h]).join(', ') || t("dona yo'q")}>
                            {(a.dona_holatlari || []).map((h, i) => <i key={i} className={`aks-k ${h}`} />)}
                          </span>
                        </td>
                        <td className="ong"><b>{Math.max(0, a.yaroqli_donalar - band)} / {a.donalar_soni}</b></td>
                        <td className="ong">{guruhla(a.ijara_narxi)}</td>
                        <td className="aks-chevron" aria-hidden="true"><NavIkona nom="ong" className="tugma-ikon" /></td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </Tasma>
          )}
          <div className="aks-izohlar" aria-hidden="true">
            {Object.entries(RANG).map(([k, nom]) => <span key={k}><i className={`aks-k ${k}`} />{nom}</span>)}
          </div>
        </section>
        {joriyId != null && (
          <Tafsilot key={joriyId} id={joriyId} rahbar={rahbar} bajar={bajar} ybs={ybs} xabar={xabar}
            onYop={keng ? null : () => setOchiq(null)} />
        )}
      </div>
    </div>
  )
}

function Tafsilot({ id, rahbar, bajar, ybs = [], xabar, onYop }) {
  const [a, setA] = useState(null)
  const [narx, setNarx] = useState('')
  const [narxOchiq, setNarxOchiq] = useState(false)
  const [forma, setForma] = useState(null)  // 'tamir' | 'dona' — panel pastidagi ikki tugma ochadigan forma
  const [donaOchiq, setDonaOchiq] = useState(null)
  const yukla = useCallback(() => aksessuarTafsilot(id).then((d) => { setA(d); setNarx(d.ijara_narxi) }), [id])
  const [yuklashXato, setYuklashXato] = useState('')
  // Xato jimgina yutilmasin: aks holda «Yuklanmoqda…» abadiy turardi (B-35)
  useEffect(() => { yukla().catch((e) => setYuklashXato(xatoMatni(e))) }, [yukla])
  // Qaytarib bo'lmaydigan amallar tasdiq bilan (B-07): donani «Yo'qolgan»/«Arxiv» qilish, aksessuarni arxivlash
  const [surov, setSurov] = useState(null)  // { sarlavha, matn, tugma, fn, ok }
  const amal = async (fn, ok) => { const r = await bajar(fn, ok); if (r) await yukla().catch(() => {}); return r }
  const fayl = useRef(null)
  const rasmFayl = useRef(null)
  const [fil, setFil] = useState([])
  useEffect(() => { filiallar().then((r) => setFil(r.filiallar)).catch(() => {}) }, [])
  const [manekinOyna, setManekinOyna] = useState(false)
  if (!a) return <section className="blok aks-tafsilot">{yuklashXato ? <p className="xato">{yuklashXato}</p> : <p className="malumot">{t('Yuklanmoqda…')}</p>}</section>
  const donaMatni = (d) => {
    if (d.tamir) return `${d.tamir.ish_turi}${d.tamir.kim ? ` · ${d.tamir.kim}` : ''} · ${tn(d.tamir.kunlar, '{n} kundan beri')}`
    if (d.holat === 'yoqolgan') return t('Sanoqda topilmagan')
    if (d.holat === 'arxiv') return t('Arxivda')
    // boshqa filial zakazi: raqam va mijoz kelmaydi (server yashiradi)
    if (d.band?.turi === 'mijozda') return d.band.zakaz ? `#${d.band.zakaz} ${d.band.mijoz}` : t('boshqa filialda')
    if (d.band?.turi === 'bron') return d.band.zakaz ? t('Javonda · bron #{z}, {sana}', { z: d.band.zakaz, sana: sanaQisqa(d.band.sana) })
      : t('Javonda · bron, {sana}', { sana: sanaQisqa(d.band.sana) })
    return t('Javonda')
  }
  const donaYorliq = (d) => (d.tamir || d.holat === 'tamirda' ? ['ogoh', t("Ta'mirda")] : d.holat === 'yoqolgan' ? ['qizil', t("Yo'qolgan")]
    : d.holat === 'arxiv' ? ['yopiq', t('Arxiv')] : d.band?.turi === 'mijozda' ? ['kok', t('Mijozda')] : d.band?.turi === 'bron' ? ['tilla', t('Bron')] : ['yashil', t("Bo'sh")])
  return (
    <section className="blok aks-tafsilot" aria-label={t('{nom} tafsiloti', { nom: a.nomi })}>
      {surov && (
        <TasdiqOyna sarlavha={surov.sarlavha} matn={surov.matn} tugma={surov.tugma} xavfli={surov.xavfli !== false}
          onYop={() => setSurov(null)} onTasdiq={() => { const x = surov; setSurov(null); amal(x.fn, x.ok) }} />
      )}
      {xabar.matn && <p className={`aks-xabar amal-xabar${xabar.turi === 'xato' ? ' xato' : ''}`} role="status">{xabar.matn}</p>}
      <div className="aks-t-bosh">
        {a.rasm_katta ? <img className="aks-rasm" src={a.rasm_katta} alt={a.nomi} /> : <StandartRasm className="aks-rasm" />}
        <div>
          <h3>{a.nomi}</h3>
          <p>{a.kod} · {tn(a.donalar_soni, '{n} dona')} · {a.kategoriya}{a.holat === 'arxiv' ? ` · ${t('arxivda')}` : ''}</p>
        </div>
        {onYop && <button type="button" className="ikon-tugma" aria-label={t('Yopish')} onClick={onYop}><NavIkona nom="yop" className="tugma-ikon" /></button>}
      </div>
      <div className="aks-t-qatorlar">
        <div className="aks-t-q">
          <span>{t('Ijara narxi')}{rahbar && <> · <button type="button" className="havola" aria-expanded={narxOchiq} onClick={() => setNarxOchiq(!narxOchiq)}>{t("o'zgartirish")}</button></>}</span>
          <b>{som(a.ijara_narxi)}</b>
        </div>
        {rahbar && narxOchiq && (
          <div className="ixcham-forma r2a-narx">
            <label>{t('Ijara narxi')}<SummaInput value={narx} onChange={(e) => setNarx(e.target.value)} /></label>
            {narx !== '' && Number(narx) !== Number(a.ijara_narxi) && <Tasir r={narxTasiri()} />}
            {/* (748) bo'sh maydon 0 so'm bo'lib saqlanmasin — 0 kerak bo'lsa, 0 yoziladi */}
            <button className="kichik" disabled={narx === ''} onClick={() => amal(() => aksessuarOzgartir(id, { ijara_narxi: Number(narx) }), t('Narx saqlandi.')).then((ok) => ok && setNarxOchiq(false))}>{t('Saqlash')}</button>
          </div>
        )}
        {rahbar && a.tannarx != null && <div className="aks-t-q"><span>{t('Tannarx, 1 dona')} · <small>{t('faqat rahbarga')}</small></span><b className="soz-mute">{som(a.tannarx)}</b></div>}
        <div className="aks-t-q"><span>{t('{y} yilda ijaraga berildi', { y: BU_YIL })}</span><b>{tn(a.bu_yil_berildi ?? 0, '{n} marta')}</b></div>
      </div>

      <div className="aks-donalar" role="list" aria-label={t('Donalar')}>
        {a.donalar.map((d) => {
          const [tur, nom] = donaYorliq(d)
          return (
            <div key={d.id} role="listitem" className={`dona aks-dona-q${d.holat !== 'bosh' ? ' dona-yaroqsiz' : ''}`}>
              <b>{d.yorliq}</b>
              <span className="aks-dona-matn">{donaMatni(d)}{fil.length > 0 ? ` · ${d.filial ? fil.find((f) => f.id === d.filial)?.nomi || '' : t('filialsiz')}` : ''}</span>
              {rahbar ? (
                <button type="button" className={`soz-holat ${tur}`} aria-expanded={donaOchiq === d.id} title={t("Holat va filialni o'zgartirish")}
                  onClick={() => setDonaOchiq(donaOchiq === d.id ? null : d.id)}>{nom}</button>
              ) : <span className={`soz-holat ${tur}`}>{nom}</span>}
              {rahbar && donaOchiq === d.id && (
                <div className="aks-dona-amal">
                  {/* Ta'mirga berish va undan qaytarish faqat «Ta'mirga berish» orqali (xarajat va jurnal yoziladi) */}
                  <select value={d.holat} disabled={d.holat === 'tamirda'} title={d.holat === 'tamirda' ? t("Avval ta'mirni tugating") : undefined}
                    aria-label={t('{y} holati', { y: d.yorliq })}
                    onChange={(e) => {
                      const h = e.target.value
                      const fn = () => donaHolati(d.id, h)
                      if (h === 'yoqolgan' || h === 'arxiv') {
                        setSurov({ sarlavha: t('{y} «{h}» deb belgilansinmi?', { y: d.yorliq, h: DONA_HOLAT[h] }), tugma: t('Ha, {h}', { h: DONA_HOLAT[h].toLowerCase() }), fn, ok: t("{y}: holat o'zgardi.", { y: d.yorliq }),
                          matn: t("Dona ijaraga chiqmaydi va sanoqda hisobga olinmaydi. Topilsa, holatini qaytadan «Bo'sh» qilasiz.") })
                      } else amal(fn, t("{y}: holat o'zgardi.", { y: d.yorliq }))
                    }}>
                    {Object.entries(DONA_HOLAT).filter(([k]) => k !== 'tamirda' || d.holat === 'tamirda')
                      .map(([k, v]) => <option key={k} value={k}>{v}</option>)}
                  </select>
                  {fil.length > 0 && (
                    <select value={d.filial || ''} aria-label={t('{y} filiali', { y: d.yorliq })}
                      onChange={(e) => amal(() => donaFilial(d.id, e.target.value ? Number(e.target.value) : null), t('{y}: filial saqlandi.', { y: d.yorliq }))}>
                      <option value="">{t('filialsiz')}</option>
                      {fil.map((f) => <option key={f.id} value={f.id}>{f.nomi}</option>)}
                    </select>
                  )}
                </div>
              )}
            </div>
          )
        })}
      </div>
      <DonaTamir a={a} rahbar={rahbar} amal={amal} ochiq={forma === 'tamir'} />

      <div className="aks-t-tugmalar">
        <button type="button" className="ikkinchi kichik" aria-expanded={forma === 'tamir'} onClick={() => setForma(forma === 'tamir' ? null : 'tamir')}>
          <Belgi nom="tamir" className="tugma-ikon" />{t("Ta'mirga berish")}
        </button>
        {rahbar && (
          <button type="button" className="ikkinchi kichik" aria-expanded={forma === 'dona'} onClick={() => setForma(forma === 'dona' ? null : 'dona')}>
            <NavIkona nom="qosh" className="tugma-ikon" />{t("Dona qo'shish")}
          </button>
        )}
      </div>
      {rahbar && forma === 'dona' && <DonaQoshish a={a} ybs={ybs} onYuborish={(b) => amal(() => donalarQosh(id, b), t("Donalar qo'shildi."))} />}
      <p className="aks-t-izoh"><NavIkona nom="yordam" className="tugma-ikon" />{t("Har dona yorlig'idagi kod bilan yuradi — zakazda qaysi biri berilgani, sanoqda qaysi biri yo'qligi shu koddan ko'rinadi.")}</p>

      {/* Kam ishlatiladigan amallar: rasm va manekin (yangi zakaz kartochkasi uchun), partiyalar, arxiv */}
      <div className="aks-t-boshqa">
        <input ref={rasmFayl} type="file" accept="image/jpeg,image/png,image/webp" hidden
          onChange={(e) => { const f = e.target.files?.[0]; e.target.value = ''; if (f) amal(() => aksessuarRasmYukla(id, f), t('Rasm saqlandi.')) }} />
        <input ref={fayl} type="file" accept="image/jpeg,image/png,image/webp" hidden
          onChange={(e) => { const f = e.target.files?.[0]; e.target.value = ''; if (f) amal(() => aksessuarManekinYukla(id, f), t('Manekin rasmi tayyor.')) }} />
        <div className="soz-tugmalar">
          <button type="button" className="havola" onClick={() => rasmFayl.current.click()}>{a.rasm ? t('Rasmni almashtirish') : t('Rasm yuklash')}</button>
          {/* FT-5.2: fonsiz rasm manekinda libos ustidan qo'yiladi */}
          <button type="button" className="havola" onClick={() => fayl.current.click()}>{a.manekin ? t('Manekin rasmini almashtirish') : t('Manekin uchun rasm')}</button>
          {a.manekin && <button type="button" className="havola" onClick={() => setManekinOyna(true)}>{t('Manekinda joylash')}</button>}
          {a.rasm && rahbar && <button type="button" className="havola soz-mute-havola" onClick={() => amal(() => aksessuarRasmOchir(id), t('Rasm olib tashlandi.'))}>{t('Rasmni olib tashlash')}</button>}
          {a.manekin && <button type="button" className="havola soz-mute-havola" onClick={() => amal(() => aksessuarManekinOchir(id), t('Manekin rasmi olib tashlandi.'))}>{t('Manekin rasmini olib tashlash')}</button>}
        </div>
        {rahbar && <Partiyalar a={a} ybs={ybs} sorov={setSurov} />}
        {rahbar && (
          <button type="button" className="havola soz-mute-havola" onClick={() => (a.holat === 'arxiv'
            ? amal(() => aksessuarOzgartir(id, { holat: 'faol' }), t("Holat o'zgardi."))
            : setSurov({ sarlavha: t("{nom} arxivga o'tkazilsinmi?", { nom: a.nomi }), tugma: t('Ha, arxivga'), ok: t("Holat o'zgardi."),
              fn: () => aksessuarOzgartir(id, { holat: 'arxiv' }),
              matn: t("Aksessuar ro'yxatdan yashiriladi va yangi zakazga tanlanmaydi. Keyin «Arxivdan chiqarish» mumkin.") }))}>
            {a.holat === 'arxiv' ? t('Arxivdan chiqarish') : t("Arxivga o'tkazish")}
          </button>
        )}
      </div>
      {manekinOyna && a.manekin && (
        <Manekin sarlavha={a.nomi} faylNomi={a.kod} onYopish={() => setManekinOyna(false)}
          qatlamlar={[{ kalit: 'aksessuar', nomi: a.nomi, ...a.manekin, saqla: (b) => aksessuarManekinSaqla(id, b) }]}
          onSaqlandi={() => yukla()} />
      )}
    </section>
  )
}

// Yangi donalar — alohida partiya: o'z narxi va yetkazib beruvchisi bilan (eski donalar qarzi o'zgarmaydi)
function DonaQoshish({ a, ybs, onYuborish }) {
  const [band, ishla] = useBand()  // (613) ikki bosish ikki partiya (ikki xarid va qarz) yozmasin
  const [f, setF] = useState({ soni: '1', narx: '', yb: '', tolandi: '' })
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })
  const jami = Number(f.narx || a.tannarx || 0) * Number(f.soni || 0)
  return (
    <div className="aks-forma soz-tahrir" role="region" aria-label={t("Dona qo'shish")}>
      <div className="stack">
        <div className="qator">
          <label>{t('Soni')}<input type="number" min="1" max="200" value={f.soni} onChange={set('soni')} /></label>
          <label>{t('Bir dona narxi')}<SummaInput placeholder={a.tannarx != null ? som(a.tannarx) : ''} value={f.narx} onChange={set('narx')} /><Info nom={t('Bir dona narxi')}>{t("Shu partiyadagi bir donaning xarid narxi. Har partiya o'z narxi bilan saqlanadi — keyingi xarid qimmatroq bo'lsa, eskilari o'zgarmaydi. Bo'sh qoldirilsa, aksessuarning odatiy tannarxi olinadi.")}</Info></label>
        </div>
        {ybs.length > 0 && (
          <div className="qator">
            <label>{t('Qayerdan olingan')}
              <select value={f.yb} onChange={set('yb')}>
                <option value="">{t("Ko'rsatilmagan")}</option>
                {ybs.map((y) => <option key={y.id} value={y.id}>{y.nomi}</option>)}
              </select>
            </label>
            {f.yb && <label>{t("Hozir to'landi")}<SummaInput placeholder={t("to'liq: {s}", { s: som(jami) })} value={f.tolandi} onChange={set('tolandi')} /><Info nom={t("Hozir to'landi")}>{TOLANDI_INFO()}</Info></label>}
          </div>
        )}
        {f.yb && f.tolandi !== '' && Number(f.tolandi) < jami && (
          <p className="malumot">{t('Yetkazib beruvchiga qarz:')} <b>{som(jami - Number(f.tolandi))}</b></p>
        )}
        {f.soni !== '' && !soniTogri(f.soni) && <p className="malumot r2-sabab">{t('Bir safarda 1 dan 200 tagacha dona.')}</p>}
        <button className="ikkinchi" disabled={!soniTogri(f.soni) || band} onClick={() => ishla(async () => {
          const ok = await onYuborish({
            soni: Number(f.soni), ...(f.narx !== '' ? { narx: Number(f.narx) } : {}),
            // bo'sh qoldirilsa — to'liq to'langan; kami — yetkazib beruvchiga qarz
            ...(f.yb ? { yetkazib_beruvchi: Number(f.yb), ...(f.tolandi !== '' ? { tolandi: Number(f.tolandi) } : {}) } : {}),
          })
          if (ok) setF({ soni: '1', narx: '', yb: '', tolandi: '' })
        })}>{band ? t('Saqlanmoqda…') : t("Qo'shish")}</button>
      </div>
    </div>
  )
}

// Har partiya kimdan va necha pulga olingani; yetkazib beruvchini keyin biriktirish mumkin (to'lov yozilmaydi — qarz)
function Partiyalar({ a, ybs, sorov }) {
  const p = a.partiyalar || []
  const nomi = (id) => ybs.find((y) => String(y.id) === String(id))?.nomi || ''
  // Darhol saqlanmaydi: avval qaysi hisob o'zgarishi aytiladi (334)
  const tanlandi = (x, yangi) => sorov({
    sarlavha: yangi ? t('Partiya «{nom}»dan olinganmi?', { nom: nomi(yangi) }) : t('Partiyaning yetkazib beruvchisi olib tashlansinmi?'),
    tugma: t('Ha, saqlash'), ok: t('Saqlandi.'), xavfli: false,
    fn: () => partiyaOzgartir(x.id, { yetkazib_beruvchi: yangi ? Number(yangi) : null }),
    matn: !x.jami ? t("Partiya narxi kiritilmagan — qarz va hisobotlar o'zgarmaydi.") : [
      x.yetkazib_beruvchi && t("«{nom}»ga qarz {s}ga kamayadi; unga yozilgan to'lovlar qoladi.", { nom: nomi(x.yetkazib_beruvchi), s: som(x.jami) }),
      yangi && t("«{nom}»ga qarz {s}ga ko'payadi; to'lovni uning sahifasida yozasiz.", { nom: nomi(yangi), s: som(x.jami) }),
      !x.yetkazib_beruvchi && t("{sana}dagi partiya puli o'sha oy xaridi va «Qo'lingizda qolgan pul»idan chiqadi: endi u to'lov yozilgan oyda hisoblanadi.", { sana: sanaMatni(x.sana) }),
      !yangi && t("{sana}dagi partiya puli o'sha oy xaridiga qo'shiladi, «Qo'lingizda qolgan pul» shuncha kamayadi.", { sana: sanaMatni(x.sana) }),
      t("O'sha oy yopilgan bo'lsa, u o'zgarmaydi — farq birinchi ochiq oyga yoziladi. Sof foyda o'zgarmaydi."),
    ].filter(Boolean).join(' '),
  })
  if (!p.length) return null
  return (
    <details className="amal">
      <summary>{t('Partiyalar ({n})', { n: p.length })}</summary>
      <div className="stack">
        {p.map((x) => (
          <div key={x.id} className="qator">
            <span className="qator-matn">{sanaMatni(x.sana)} · {tn(x.soni, '{n} dona')} × {x.narx == null ? t('narx kiritilmagan') : `${som(x.narx)} = ${som(x.jami)}`}</span>
            {ybs.length > 0 && (
              <select aria-label={t('{n} donalik partiya yetkazib beruvchisi', { n: x.soni })} value={x.yetkazib_beruvchi || ''}
                onChange={(e) => tanlandi(x, e.target.value)}>
                <option value="">{t("Ko'rsatilmagan")}</option>
                {ybs.map((y) => <option key={y.id} value={y.id}>{y.nomi}</option>)}
              </select>
            )}
          </div>
        ))}
      </div>
    </details>
  )
}

// Dona ta'mir jurnali: ta'mirga berish va tugatish (narx «ta'mirlash» xarajatiga tushadi)
function DonaTamir({ a, rahbar, amal, ochiq }) {
  const [dona, setDona] = useState('')
  const [ish, setIsh] = useState('')
  const [kim, setKim] = useState('')
  const [narx, setNarx] = useState({})
  const tamirda = a.donalar.filter((d) => d.tamir)
  const boshlar = a.donalar.filter((d) => d.holat === 'bosh')
  if (!ochiq && tamirda.length === 0) return null
  return (
    <div className="aks-forma soz-tahrir" role="region" aria-label={t("Ta'mir")}>
      <div className="stack">
        {tamirda.length > 0 && <h4 className="r2-kichik-sarlavha">{t("Ta'mirda ({n})", { n: tamirda.length })}</h4>}
        {tamirda.map((d) => (
          <div key={d.id} className="tasdiq">
            <span><b>{d.yorliq}</b> · {d.tamir.ish_turi}{d.tamir.kim ? ` · ${d.tamir.kim}` : ''} · {tn(d.tamir.kunlar, '{n} kun')}</span>
            <div className="qator">
              <SummaInput placeholder={t("Narxi, so'm")} value={narx[d.id] ?? ''} onChange={(e) => setNarx({ ...narx, [d.id]: e.target.value })} />
              <button className="ikkinchi kichik" onClick={() => amal(
                () => donaTamirTugat(d.tamir.id, { narx: Number(narx[d.id]) || 0, ...(rahbar ? {} : { kassadan: true }) }),
                t("{y}: ta'mir tugadi.", { y: d.yorliq }))}>{t('Tugatish')}</button>
            </div>
          </div>
        ))}
        {!ochiq ? null : boshlar.length > 0 ? (
          <>
            <select value={dona} onChange={(e) => setDona(e.target.value)} aria-label={t('Dona')}>
              <option value="">{t('Donani tanlang')}</option>
              {boshlar.map((d) => <option key={d.id} value={d.id}>{d.yorliq}</option>)}
            </select>
            <label>{t('Nima qilinadi')}<input value={ish} maxLength={300} onChange={(e) => setIsh(e.target.value)} /></label>
            <label>{t('Usta yoki ustaxona')}<input value={kim} maxLength={200} onChange={(e) => setKim(e.target.value)} /></label>
            <button className="ikkinchi" disabled={!dona || !ish.trim()}
              onClick={() => amal(() => donaTamirga(Number(dona), { ish_turi: ish, kim }), t("Dona ta'mirga berildi.")).then((ok) => { if (ok) { setDona(''); setIsh(''); setKim('') } })}>
              {t("Ta'mirga yuborish")}
            </button>
          </>
        ) : <p className="malumot">{t("Bo'sh dona yo'q.")}</p>}
        {!rahbar && ochiq && <p className="malumot">{t("Narx kassadan chiqim bo'ladi (ochiq smena kerak) va rahbar tasdig'ini kutadi.")}</p>}
      </div>
    </div>
  )
}

function Tasdiq({ a, onYuborish, onRad }) {
  const [radOyna, setRadOyna] = useState(false)
  const [narx, setNarx] = useState(a.ijara_narxi || '')
  const [tannarx, setTannarx] = useState('')
  return (
    <div className="tasdiq">
      <span><b>{a.kod}</b> {a.nomi} · {tn(a.donalar_soni, '{n} dona')} ({t("{kim} qo'shdi, narx {s}", { kim: a.qoshgan, s: som(a.ijara_narxi) })})</span>
      <div className="libos-narxlar">
        <label>{t('Ijara narxi')} *<SummaInput value={narx} onChange={(e) => setNarx(e.target.value)} /></label>
        <label>{t('Tannarx, 1 dona')} *<SummaInput value={tannarx} onChange={(e) => setTannarx(e.target.value)} /></label>
      </div>
      <div className="qator r3k-tugmalar">
        <button disabled={narx === '' || tannarx === ''}
          onClick={() => onYuborish({ ijara_narxi: Number(narx), tannarx: Number(tannarx) })}>{t('Tasdiqlash')}</button>
        <button type="button" className="ikkinchi" onClick={() => setRadOyna(true)}>{t('Rad etish')}</button>
      </div>
      {radOyna && (
        <TasdiqOyna sarlavha={t('{nom} rad etilsinmi?', { nom: a.nomi })} tugma={t('Ha, rad etish')} xavfli
          matn={t("Xato yoki takror yozuv ijaraga chiqmaydi: aksessuar arxivga o'tadi, jurnalga yoziladi.")}
          onYop={() => setRadOyna(false)} onTasdiq={() => { setRadOyna(false); onRad() }} />
      )}
      {(narx === '' || tannarx === '') && <p className="malumot r2-sabab">{t("To'ldiring: {nima}", { nima: [narx === '' && t('Ijara narxi'), tannarx === '' && t('Tannarx')].filter(Boolean).join(', ') })}</p>}
    </div>
  )
}

function Forma({ kats, rahbar, ybs = [], onYuborish }) {
  const [band, ishla] = useBand()  // (613)
  const [f, setF] = useState({ soni: '1' })
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })
  // rahbar qo'shgani darhol katalogga chiqadi — tannarxsiz bo'lmasin (foyda va qoplash noto'g'ri hisoblanardi)
  const tannarxBor = f.tannarx !== undefined && f.tannarx !== ''
  const yetishmaydi = [!f.nomi && t('Nomi'), !f.kod && t('Kod'), rahbar && !tannarxBor && t('Tannarx (1 dona)'),
    !soniTogri(f.soni || 1) && t('Dona soni (1–200)')].filter(Boolean)  // (605) input max brauzerda ishlamaydi — forma yo'q
  const yubor = async () => {
    const body = {
      nomi: f.nomi, kod: f.kod, kategoriya: Number(f.kategoriya || kats[0].id), soni: Number(f.soni || 1),
      ijara_narxi: Number(f.ijara_narxi || 0), ...(rahbar && tannarxBor ? { tannarx: Number(f.tannarx) } : {}),
      // bo'sh qoldirilsa — tannarx × soni to'liq to'langan; kami — yetkazib beruvchiga qarz
      ...(rahbar && f.yetkazib_beruvchi ? { yetkazib_beruvchi: Number(f.yetkazib_beruvchi), ...(f.tolandi ? { tolandi: Number(f.tolandi) } : {}) } : {}),
    }
    if (await onYuborish(body)) setF({ soni: '1' })
  }
  return (
    <div className="stack">
        <label>{t('Nomi')} *<input value={f.nomi || ''} placeholder={t('masalan: Fata klassik')} onChange={set('nomi')} /></label>
        <label>{t('Kod')} *<input placeholder={t('masalan: FT')} maxLength={10} value={f.kod || ''} onChange={set('kod')} /><Info nom={t('Kod')}>{t("Aksessuar turining qisqa kodi. Har donaning yorlig'i shu koddan yasaladi: FT → FT-01, FT-02… Salonda takrorlanmaydi.")}</Info></label>
        <label>{t('Kategoriya')}
          <select value={f.kategoriya || kats[0].id} onChange={set('kategoriya')}>
            {kats.map((k) => <option key={k.id} value={k.id}>{k.nomi}</option>)}
          </select>
        </label>
        <div className="libos-narxlar">
          <label>{t('Ijara narxi')}<SummaInput value={f.ijara_narxi || ''} onChange={set('ijara_narxi')} /></label>
          <label>{t('Dona soni')}<input type="number" min="1" max="200" value={f.soni} onChange={set('soni')} /></label>
          {rahbar && <label>{t('Tannarx (1 dona)')} *<SummaInput value={f.tannarx ?? ''} onChange={set('tannarx')} /><Info nom={t('Tannarx')}>{t("Bir donani sotib olishga ketgan pul. Faqat rahbarga ko'rinadi. Keyin qo'shiladigan donalar uchun ham odatiy narx bo'ladi.")}</Info></label>}
        </div>
        {rahbar && ybs.length > 0 && (
          <div className="libos-narxlar">
            <label>{t('Qayerdan olingan')}
              <select value={f.yetkazib_beruvchi || ''} onChange={set('yetkazib_beruvchi')}>
                <option value="">{t("Ko'rsatilmagan")}</option>
                {ybs.map((y) => <option key={y.id} value={y.id}>{y.nomi}</option>)}
              </select>
            </label>
            {f.yetkazib_beruvchi && (
              <label>{t("Hozir to'landi")}<SummaInput placeholder={f.tannarx ? t("to'liq: {s}", { s: som(Number(f.tannarx) * Number(f.soni || 1)) }) : ''} value={f.tolandi || ''} onChange={set('tolandi')} /><Info nom={t("Hozir to'landi")}>{TOLANDI_INFO()}</Info></label>
            )}
          </div>
        )}
        {rahbar && f.yetkazib_beruvchi && f.tolandi && Number(f.tolandi) < Number(f.tannarx || 0) * Number(f.soni || 1) && (
          <p className="malumot">{t('Yetkazib beruvchiga qarz:')} <b>{som(Number(f.tannarx) * Number(f.soni || 1) - Number(f.tolandi))}</b></p>
        )}
        <button disabled={yetishmaydi.length > 0 || band} onClick={() => ishla(yubor)}>{band ? t('Saqlanmoqda…') : t("Qo'shish")}</button>
        {yetishmaydi.length > 0 && <p className="malumot r2-sabab">{t("To'ldiring: {nima}", { nima: yetishmaydi.join(', ') })}</p>}
    </div>
  )
}
