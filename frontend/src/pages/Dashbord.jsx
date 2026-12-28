import { Children, useCallback, useEffect, useRef, useState } from 'react'
import useOxirgi from '../oxirgi'
import { Belgi, Bosqichlar, Filiallar, Kpi as DmKpi, KartaSarlavha, LiboslarHolati, OylikUstunlar, Ozgarish, TopLiboslar, Tuzilma, qisqa } from '../components/DashMaket'
import TushumChizigi from '../components/TushumChizigi'
import { BoshAsbob, BoshNomAmal } from '../components/BoshJoy'
import { BandlikVidjet } from '../components/XodimGrafiklar'
import { dashbord, dashbordPanel, som, xatoMatni, zakazlarSahifa } from '../api'
import { useFilialdaSaqla, useFilialFiltri } from '../components/FilialTanlov'
import { isoOch, oyKunli, oyQisqa } from '../components/kalendar/sana'
import { t, tn } from '../lugat'

// KPI va savol belgilari — ixcham stroke SVG (Lucide uslubi), yangi bog'liqlik talab qilmaydi.
const BELGILAR = {
  tushum: (<><path d="M22 7l-8.5 8.5-5-5L2 17" /><path d="M16 7h6v6" /></>),
  zakaz: (<><path d="M6 2 3 6v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6l-3-4Z" /><path d="M3 6h18M16 10a4 4 0 0 1-8 0" /></>),
  libos: (<><path d="M9 3c1 1.5 2 2 3 2s2-.5 3-2M9 3 8 6l2 6h4l2-6-1-3" /><path d="M10 12c-1 4-3 7-6 9 3 1 5 1.5 8 1.5s5-.5 8-1.5c-3-2-5-5-6-9" /></>),
  mijoz: (<><circle cx="9" cy="8" r="3.5" /><path d="M2 21a7 7 0 0 1 14 0" /><path d="M16 4.5a3.5 3.5 0 0 1 0 7M22 21a7 7 0 0 0-4-6.3" /></>),
  qalqon: (<><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10Z" /></>),
  diqqat: (<><path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z" /><path d="M12 9v4M12 17h.01" /></>),
  yorliq: (<><path d="M20.6 13.4 13.4 20.6a2 2 0 0 1-2.8 0L2 12V2h10l8.6 8.6a2 2 0 0 1 0 2.8Z" /><path d="M7 7h.01" /></>),
  joy: (<><path d="M12 21s7-6.2 7-11.5a7 7 0 0 0-14 0C5 14.8 12 21 12 21Z" /><circle cx="12" cy="9.5" r="2.5" /></>),
  kassa: (<><path d="M2 8a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2Z" /><circle cx="12" cy="12" r="2" /><path d="M6 12h.01M18 12h.01" /></>),
}
const Ikona = ({ nom, className = 'kpi-ikon' }) => (
  <svg className={className} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    {BELGILAR[nom]}
  </svg>
)
// Qorong'i yuza uchun dataviz validatordan o'tgan tilla (bitta qator — legenda kerak emas, sarlavha nomlaydi)
const GRAFIK_RANG = 'var(--tilla)'  // shisha uslubi: yorqin tilla (to'q shisha ustida kontrast yetarli)
const DAVRLAR = [7, 30, 90, 365]
// egasining savollari kartalarida: 1 mln dan boshlab qisqa («4 mln so'm») — «4 000 000 so'…» tor kartada qirqilardi
const qisqaSumma = (n) => (Math.abs(n) >= 1e6 ? `${(n / 1e6).toLocaleString('uz-UZ', { maximumFractionDigits: 1 })} ${t('mln')} ${t("so'm")}` : som(n))
// karta qiymati: «so'm» alohida — planshetda to'rt karta bir qatorda turganda (karta 200 px dan tor) yashirinadi:
// «148.6 mln», yuqoridagi KPI'dagi «50 mln» kabi (CSS `.sav-birlik`)
const qisqaSummaQiymat = (n) => <>{qisqaSumma(n).replace(` ${t("so'm")}`, '')}<span className="sav-birlik"> {t("so'm")}</span></>
// «1–9 noy» (bir oy ichida) yoki «28 okt – 3 noy»
const davrQisqa = (dan, gacha) => { const a = isoOch(dan), b = isoOch(gacha); return a.m === b.m ? `${a.d}–${b.d} ${oyKunli(b.m)}` : `${qisqaSana(dan)} – ${qisqaSana(gacha)}` }
const qisqaSana = (iso) => { const s = isoOch(iso); return `${s.d} ${oyKunli(s.m)}` }

// Taqqoslash belgisi: oldingi teng davrga nisbatan. Oldingi davr 0 bo'lsa foiz ma'nosiz — «yangi».
function Trend({ foiz, oldingi }) {
  if (foiz == null) return oldingi === 0 ? <span className="trend-pill">{t('yangi')}</span> : null
  const tur = foiz > 0 ? 'osish' : foiz < 0 ? 'tushish' : ''
  return (
    <span className={`trend-pill ${tur}`} title={t('Oldingi xuddi shuncha kunga nisbatan')}>
      {foiz > 0 ? '↑' : foiz < 0 ? '↓' : '='} {Math.abs(foiz)}%
    </span>
  )
}

// Raqam sahifa birinchi ochilganda 0 dan sanab chiqadi (~0,9 s, sekinlashib). Har daqiqadagi yangilanishda —
// darhol yangi qiymat (faqat birinchi marta). «Harakatni kamaytirish» yoqilgan bo'lsa — sanamaydi.
function useSanoq(qiymat) {
  const [v, setV] = useState(qiymat)
  const boshlandi = useRef(false)
  useEffect(() => {
    if (qiymat == null) return undefined
    if (boshlandi.current || !qiymat || window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      boshlandi.current = true; setV(qiymat); return undefined
    }
    boshlandi.current = true
    const t0 = performance.now(), dav = 900
    let id
    const qadam = (vaqt) => {
      const k = Math.min(1, (vaqt - t0) / dav)
      setV(Math.round(qiymat * (1 - (1 - k) ** 3)))
      if (k < 1) id = requestAnimationFrame(qadam)
    }
    setV(0); id = requestAnimationFrame(qadam)
    return () => cancelAnimationFrame(id)
  }, [qiymat])
  return v
}
const SanabChiq = ({ n, f = som }) => f(useSanoq(n))

function Kpi({ ikon, rang, nom, qiymat, trend, izoh, title }) {
  return (
    <div className="dash-kpi-karta" title={title}>
      <span className={`kpi-plitka ${rang}`}><Ikona nom={ikon} /></span>
      <div className="kpi-matn">
        <span className="kpi-nom">{nom}</span>
        <b>{qiymat}</b>
        <small>{izoh}</small>
      </div>
      {trend}
    </div>
  )
}

// Kanvas (MainShisha) 1-qator — egasining savollari: qancha ishladim, kassada kamomad bormi, xodimlar nima kutmoqda, kim qarzdor.
// Batafsili: Oylik foyda, Hisobotlar → «Kunlik kassa», qo'ng'iroqcha menyusidagi qarorlar, Umumiy hisobot → qarzdorlar.
function EgasiSavollari({ d }) {
  const n = d.nazorat
  const foyda = d.shu_oy.taxminiy_sof_foyda
  const oldF = d.oldingi_oy_foyda
  const foyz = oldF ? Math.round(((foyda - oldF) * 100) / Math.abs(oldF)) : null
  const tk = d.tasdiq_kutmoqda
  const qarorlar = tk.chegirmalar + tk.xarajatlar + tk.liboslar + tk.otkazmalar
  const qarorIzoh = [tk.chegirmalar && tn(tk.chegirmalar, "{n} ta chegirma so'rovi"), tk.xarajatlar && tn(tk.xarajatlar, '{n} ta xarajat'),
    tk.liboslar && tn(tk.liboslar, '{n} ta yangi libos'), tk.otkazmalar && tn(tk.otkazmalar, "{n} ta o'tkazma")].filter(Boolean).join(', ')
  return (
    <section className="dash-kpi" aria-label={t('Egasining savollari')}>
      <Kpi ikon="tushum" rang="tilla" nom={t('Bu oy qancha ishladim')} qiymat={<SanabChiq n={foyda} f={qisqaSummaQiymat} />}
        trend={foyz != null ? <Trend foiz={foyz} oldingi={oldF} /> : null}
        // o'tgan oyning faqat shu kunlarigacha (butun oy emas) — yozuvda ham shunday, aks holda butun oy foydasi deb o'qilardi
        izoh={oldF != null ? t("o'tgan oy, 1–{kun}: {s}", { kun: Number(String(d.davr.gacha).slice(8, 10)), s: qisqaSumma(oldF) }) : t('sof foyda, kassa usulida')}
        title={oldF != null
          ? t("Shu oydagi sof foyda: {s}; o'tgan oyning shu kunlarigacha: {o}. Kassa usuli: kirgan pul minus xarajat va bonus — batafsili Hisobotlar → «Oylik foyda».", { s: som(foyda), o: som(oldF) })
          : t('Shu oydagi sof foyda: {s}. Kassa usuli: kirgan pul minus xarajat va bonus — batafsili Hisobotlar → «Oylik foyda».', { s: som(foyda) })} />
      {n && (
        // smena o'zi yopilib, puli hali sanalmagan bo'lsa «Yo'q» emas — noma'lum (335)
        <Kpi ikon="qalqon" rang={n.kamomad ? 'qizil' : n.sanalmagan ? 'sariq' : 'yashil'} nom={t('Kassada kamomad')}
          qiymat={n.kamomad ? qisqaSummaQiymat(n.kamomad) : n.sanalmagan ? t('Sanalmagan') : t("Yo'q")}
          trend={<span className={`trend-pill ${n.kamomad ? 'tushish' : n.sanalmagan ? 'yangi' : 'osish'}`}>{tn(n.kun, '{n} kun')}</span>}
          izoh={[...n.kamomad_xodimlar.map((x) => `${x.ism} ${som(x.summa)}`), n.avto_kamomad && t("o'zi yopilgan smena {s}", { s: som(n.avto_kamomad) }),
            n.sanalmagan && tn(n.sanalmagan, "{n} ta smena o'zi yopilgan, pul sanalmagan")].filter(Boolean).join(', ') || tn(n.kun, "oxirgi {n} kunda farq yo'q")}
          title={tn(n.kun, 'Oxirgi {n} kunda xodimlar pulni topshirganda yoki smenani yopganda kam chiqqan naqd. Batafsil: Hisobotlar → «Kunlik kassa».')} />
      )}
      <Kpi ikon="diqqat" rang="sariq" nom={t('Xodimlar nazorati')} qiymat={qarorlar ? tn(qarorlar, '{n} ta qaror') : t("Qaror yo'q")}
        trend={qarorlar ? <span className="trend-pill yangi">{t('yangi')}</span> : null}
        izoh={qarorIzoh || t("tasdiq kutayotgan narsa yo'q")}
        title={t("Rahbar qarori kerak: chegirma so'rovlari, xarajatlar, yangi liboslar, o'tkazmalar — qo'ng'iroqcha menyusida hal qilinadi.")} />
      <Kpi ikon="mijoz" rang="qizil" nom={t('Qarzdorlar')} qiymat={d.qarz.jami ? qisqaSummaQiymat(d.qarz.jami) : t("Yo'q")}
        izoh={d.qarz.soni ? `${tn(d.qarz.soni, '{n} mijoz')} · ${tn(d.qarz.eng_eski_kun, '{n} kun')}` : t("qarz yo'q")}
        title={t("Libosi berilgan zakazlardagi to'lanmagan qoldiq, qaytarishdagi jarima va zarar (Umumiy hisobot → qarzdorlar).")} />
    </section>
  )
}

const bosHarflar = (ism) => (ism || '?').trim().split(/\s+/).slice(0, 2).map((s) => s[0]).join('').toUpperCase()

// Kanvas «Diqqat talab»: kechikkan zakazlar, tez bo'shab qoladigan avanssiz bronlar, «keldimi?» kutayotgan o'tkazmalar
function DiqqatTalab({ n, yaqin = [], onZakaz, onBolim }) {
  const [q, setQ] = useState(null)
  const [hozir] = useState(() => Date.now())
  useEffect(() => {
    Promise.all([zakazlarSahifa({ holat: 'kechikkan', tartib: 'qaytarish', limit: 3, offset: 0 }), zakazlarSahifa({ holat: 'bron_tugaydi', tartib: 'bron_muddati', limit: 20, offset: 0 }),
      zakazlarSahifa({ holat: 'olib_ketilmagan', tartib: 'olib_ketish', limit: 3, offset: 0 }), zakazlarSahifa({ holat: 'muddatida', tartib: 'qaytarish', limit: 20, offset: 0 })])
      .then(([k, v, o, b]) => setQ({ kech: k.natija, olinmagan: o.natija, mijozda: b.natija, vaqt: v.natija.filter((z) => z.bron_muddati)
        .sort((a, b) => String(a.bron_muddati).localeCompare(String(b.bron_muddati))).slice(0, 2) }))
      // yuklanmasa «Hammasi joyida» demaydi — kechikkan zakaz bor bo'lsa ham egasi tinchlanib qolardi
      .catch(() => setQ({ xato: true, kech: [], olinmagan: [], mijozda: [], vaqt: [] }))
  }, [])
  const bugun = new Date(new Date(hozir).toDateString()).getTime()
  const qatorlar = q ? [
    ...q.kech.map((z) => ({ id: z.id, nom: z.mijoz, izoh: `#${z.raqam} · ${z.liboslar[0] || t('libos')} · ${t('kechikdi')}`, tur: 'qarz',
      belgi: tn(Math.max(1, Math.round((bugun - new Date(z.qaytarish).getTime()) / 86400000)), '{n} kun') })),
    // olib ketish kuni o'tgan, mijoz kelmagan bron (libos band turibdi) — mijoz bilan gaplashib, berish yoki bekor qilish
    ...q.olinmagan.map((z) => ({ id: z.id, nom: z.mijoz, izoh: `#${z.raqam} · ${z.liboslar[0] || t('libos')} · ${t('olib ketilmadi')}`, tur: 'qarz',
      belgi: tn(Math.max(1, Math.round((bugun - new Date(z.olib_ketish).getTime()) / 86400000)), '{n} kun') })),
    ...q.vaqt.map((z) => {
      const soat = Math.max(1, Math.ceil((new Date(z.bron_muddati).getTime() - hozir) / 3600000))
      // chegirma kutayotgan bron ham o'zi bekor bo'ladi — rahbar qarori kerak (unga to'lov olinmaydi)
      const nima = z.holat === 'chegirma_kutilmoqda' ? t('chegirma kutmoqda') : t("avans yo'q")
      return { id: z.id, nom: z.mijoz, izoh: `#${z.raqam} · ${z.liboslar[0] || t('libos')} · ${nima}`, tur: 'vaqt', belgi: soat < 48 ? tn(soat, '{n} soat') : tn(Math.round(soat / 24), '{n} kun') }
    }),
    ...(n?.otkazmalar ? [{ kalit: 'otkazma', nom: t("O'tkazma tasdig'i"), izoh: tn(n.otkazmalar, "{n} ta to'lov «keldimi?» kutmoqda"), tur: 'kok', belgi: t('kassa'), bolim: 'kassa' }] : []),
  ].slice(0, 4) : []
  const band = new Set(qatorlar.map((x) => x.id))
  // «Oldinda»: yaqin olib ketishlar (bronlar) va qaytishlar (mijozdagi liboslar) — sanasi bo'yicha, eng yaqini birinchi
  const bugunIsoS = new Date(bugun).toLocaleDateString('sv-SE')
  const oldinda = q ? [
    ...yaqin.map((z) => ({ id: z.id, mijoz: z.mijoz, raqam: z.raqam, libos: z.libos, sana: z.olib_ketish, tur: 'olib' })),
    ...(q.mijozda || []).filter((z) => z.qaytarish >= bugunIsoS)
      .map((z) => ({ id: z.id, mijoz: z.mijoz, raqam: z.raqam, libos: z.liboslar?.[0], sana: z.qaytarish, tur: 'qaytar' })),
  ].filter((z) => !band.has(z.id)).sort((a, b) => String(a.sana).localeCompare(String(b.sana)))
    .slice(0, Math.max(0, 4 - qatorlar.length)) : []
  const qachon = (iso) => {
    const k = Math.round((new Date(iso).setHours(0, 0, 0, 0) - bugun) / 86400000)
    return k <= 0 ? t('bugun') : k === 1 ? t('ertaga') : tn(k, '{n} kundan keyin')
  }
  return (
    <section className="blok dash-karta dash-bronlar dash-diqqat" aria-label={t('Diqqat talab')}>
      <KartaBosh nom={t('Diqqat talab')} ikon="diqqat">
        <button type="button" className="havola" onClick={() => onBolim?.('zakazlar')}>{t('Barchasi')} →</button>
      </KartaBosh>
      {q?.xato && <p className="dash-joyida" role="alert">{t("Ro'yxatni ochib bo'lmadi — sahifani yangilang.")}</p>}
      {q && !q.xato && qatorlar.length === 0 && (oldinda.length > 0
        ? <p className="dash-joyida"><Ikona nom="qalqon" className="dash-joyida-ikon" />{t("Hammasi joyida — kechikkan va olib ketilmagan zakaz yo'q")}</p>
        : (
          <div className="dash-bosh-holat">
            <span className="dash-bosh-belgi" aria-hidden="true"><Ikona nom="qalqon" /></span>
            <b>{t('Hammasi joyida')}</b>
            <small>{t("Kechikkan va olib ketilmagan zakaz ham, bo'shab qoladigan bron ham yo'q.")}</small>
          </div>
        ))}
      {qatorlar.length > 0 && (
        <ul className="dash-bron-royxat">
          {qatorlar.map((x) => (
            <li key={x.id || x.kalit}>
              <button type="button" onClick={() => (x.id ? onZakaz?.(x.id) : onBolim?.(x.bolim))}>
                <span className="dash-avatar" aria-hidden="true">{x.id ? bosHarflar(x.nom) : <Ikona nom="kassa" />}</span>
                <span className="dash-bron-matn"><b>{x.nom}</b><small>{x.izoh}</small></span>
                <span className="dash-bron-ong"><span className={`holat-pill ${x.tur}`}>{x.belgi}</span></span>
              </button>
            </li>
          ))}
        </ul>
      )}
      {/* muammo kam bo'lsa bo'sh joyda — yaqin olib ketish va qaytishlar (karta qo'shnilari bilan bir balandlikda, ichi bo'sh qolmasin) */}
      {oldinda.length > 0 && (
        <>
          <h4 className="dash-ichki-sarlavha">{t('Oldinda')}</h4>
          <ul className="dash-bron-royxat">
            {oldinda.map((z) => (
              <li key={z.id}>
                <button type="button" onClick={() => onZakaz?.(z.id)}>
                  <span className="dash-avatar" aria-hidden="true">{bosHarflar(z.mijoz)}</span>
                  <span className="dash-bron-matn"><b>{z.mijoz}</b><small>#{z.raqam} · {z.libos || t('libos')} · {z.tur === 'olib' ? t('olib ketadi {sana}', { sana: qisqaSana(z.sana) }) : t('qaytaradi {sana}', { sana: qisqaSana(z.sana) })}</small></span>
                  <span className="dash-bron-ong"><span className={`holat-pill ${z.tur === 'olib' ? 'bron' : 'berildi'}`}>{qachon(z.sana)}</span></span>
                </button>
              </li>
            ))}
          </ul>
        </>
      )}
    </section>
  )
}

// «Liboslar joyidami?» (egasining savoli) — Liboslar holati kartasi ostida oxirgi sanoq natijasi
function Sanoq({ s }) {
  const muammo = !!s && (s.yoq > 0 || s.ortiqcha > 0)
  return (
    <p className={`dash-sanoq${muammo ? ' muammo' : ''}`} title={t("Oxirgi libos sanog'i: javonda bo'lishi kerak, lekin topilmagan liboslar. Liboslar → «Sanoq».")}>
      {!s ? t('Sanoq: hali sanalmagan') : t('Oxirgi sanoq {qachon}: {natija}', {
        qachon: s.kun_oldin ? tn(s.kun_oldin, '{n} kun oldin') : t('bugun'),
        natija: (s.yoq ? tn(s.yoq, "{n} ta yo'q") : t('hammasi joyida')) + (s.ortiqcha ? `, ${tn(s.ortiqcha, '{n} ta qaytgani kiritilmagan')}` : ''),
      })}
    </p>
  )
}

// Kanvas «Xodimlar»: davrda kim kassaga qancha pul qabul qildi (eng ko'pi — to'liq chiziq)
function XodimlarKassasi({ royxat, davr }) {
  const eng = Math.max(1, ...royxat.map((x) => x.summa))
  const qolgan = royxat.slice(5)  // karta cho'zilmasin: beshtasi alohida, qolgani bitta qatorda — jami to'liq
  return (
    <section className="blok dash-karta dash-xodimlar" aria-label={t('Xodimlar')}>
      <KartaBosh nom={t('Xodimlar')} ikon="mijoz"><span className="malumot">{t('kassaga')} · {davr}</span></KartaBosh>
      {royxat.length === 0 ? (
        <div className="dash-bosh-holat">
          <span className="dash-bosh-belgi" aria-hidden="true"><Ikona nom="kassa" /></span>
          <small>{t('Bu davrda kassaga pul qabul qilinmagan.')}</small>
        </div>
      ) : (
        <ul className="dash-xodim-royxat">
          {royxat.slice(0, 5).map((x) => (
            <li key={x.id}>
              <span>{x.ism}{x.soni ? <small> · {tn(x.soni, "{n} ta to'lov")}</small> : null}</span><b>{som(x.summa)}</b>
              <span className="dash-xodim-chiziq" aria-hidden="true"><span style={{ width: `${Math.round((Math.max(x.summa, 0) * 100) / eng)}%` }} /></span>
            </li>
          ))}
          {qolgan.length > 0 && <li><span>{t('Yana {n} xodim', { n: qolgan.length })}</span><b>{som(qolgan.reduce((a, x) => a + x.summa, 0))}</b></li>}
        </ul>
      )}
      {/* jami — kartaning pastida: xodim bitta bo'lsa ham karta tepadan pastgacha to'ladi */}
      {royxat.length > 0 && (
        <p className="dash-xodim-jami"><span>{t('Jami kassaga')}</span><b>{som(royxat.reduce((a, x) => a + x.summa, 0))}</b></p>
      )}
    </section>
  )
}

function KartaBosh({ nom, ikon, children }) {
  return (
    <div className="dash-karta-bosh">
      <h3>{ikon && <Ikona nom={ikon} className="dash-karta-ikon" />}{nom}</h3>
      {children}
    </div>
  )
}

// Planshet va kompyuter (≥700): sahifaning filial va davr tanlovlari yuqori qatorda (egasining maketi; zakaz qidiruvi Dashboard'dan
// olib tashlangach planshetda ham sig'adi, 2026-12-03), telefonda — salom ostida.
// Bitta joyda chiziladi (ikki nusxa bo'lmasin: bir xil «Davr» yorlig'i ikki marta chiqardi).
function useKeng(sorov = '(min-width: 700px)') {
  const [k, setK] = useState(() => window.matchMedia(sorov).matches)
  useEffect(() => {
    const m = window.matchMedia(sorov)
    const f = () => setK(m.matches)
    m.addEventListener('change', f)
    return () => m.removeEventListener('change', f)
  }, [sorov])
  return k
}

// Telefonda (≤699, `tor`) kartalar yonma-yon suriladi (scroll-snap): bitta karta ko'rinadi, keyingisi chetdan chiqib turadi,
// ostida nuqtalar — nechanchi karta. Egasi: telefonda sahifa juda uzun (2026-12-02); matn kichraytirilmaydi. Kattaroq
// ekranda o'ram ko'rinmaydi (CSS: tahlil — `display: contents`, kartalar panjara joylarida; nazorat — grid), nuqtalar yo'q.
function Surish({ className, nom, tor, children }) {
  const ref = useRef(null)
  const [faol, setFaol] = useState(0)
  const soni = Children.toArray(children).length
  const surildi = () => {
    const el = ref.current
    const birinchi = el?.firstElementChild
    if (!birinchi) return
    const qadam = birinchi.getBoundingClientRect().width + (parseFloat(getComputedStyle(el).columnGap) || 0)
    setFaol(Math.max(0, Math.min(soni - 1, Math.round(el.scrollLeft / qadam))))
  }
  return (
    <>
      <div ref={ref} className={`dm-surish ${className}`} onScroll={tor ? surildi : undefined}
        {...(tor ? { role: 'region', 'aria-label': t('{nom} — yonga suring', { nom }), tabIndex: 0 } : {})}>
        {children}
      </div>
      {tor && soni > 1 && (
        <div className="dm-nuqtalar" aria-hidden="true">
          {Array.from({ length: soni }, (_, i) => <i key={i} className={i === faol ? 'faol' : undefined} />)}
        </div>
      )}
    </>
  )
}


const DAVR_NOMI = { 7: t('Hafta'), 30: t('Oy'), 90: t('Chorak'), 365: t('Yil') }
const oyYorligi = (iso) => oyQisqa(isoOch(iso).m)
// «3 noy – 2 dek»; yil almashsa — boshida yil ham («3 dek 2025 – 2 dek»)
const oraliq = (dan, gacha) => `${qisqaSana(dan)}${isoOch(dan).y !== isoOch(gacha).y ? ` ${isoOch(dan).y}` : ''} – ${qisqaSana(gacha)}`
const isoKun = (sana) => sana.toLocaleDateString('sv-SE')
const davrOraligi = (k) => { const b = new Date(), a = new Date(); a.setDate(b.getDate() - (k - 1)); return oraliq(isoKun(a), isoKun(b)) }

// «Yil» grafigi: oxirgi 12 ta TO'LIQ oy (joriy oy tugamagan — chiziq oxirida yolg'on «tushish» chiqmasin; maketda ham
// to'liq oylar), ma'lumot boshlanmagan oylar tashlab yuboriladi; taqqoslash — bir yil oldingi xuddi shu oylar.
// `oylar` — backend'dan 25 oy (24 to'liq + joriy).
function yillikQator(oylar, kalit) {
  const toliq = oylar.slice(0, -1)
  const songgi = toliq.slice(-12), oldin = toliq.slice(-24, -12)
  let bosh = songgi.findIndex((o) => o[kalit] > 0)
  if (bosh < 0) bosh = 0
  bosh = Math.max(0, Math.min(bosh, songgi.length - 2))
  return songgi.slice(bosh).map((o, i) => ({ sana: `${o.oy}-01`, summa: o[kalit], oldingi: oldin[bosh + i]?.[kalit] || 0 }))
}

// Sarlavha qatoridagi tanlov: ko'rinadigan yozuv (`matn`) alohida, ustida shaffof tizim tanlovi (bosilganda telefonning
// o'z ro'yxati to'liq nomlar bilan ochiladi). Telefonda yozuv qisqa — davr nomisiz, faqat oraliq («4 sen – 2 dek»,
// maketdagidek): to'liq «Chorak: 4 sen – 2 dek» tor ekranda qirqilardi; davr nomi grafikdagi H / O / Ch / Y da ko'rinadi.
function Tanlov({ ikon, matn, title, children, ...select }) {
  return (
    <label className="dm-tanlov" title={title}>
      <Belgi nom={ikon} className="dm-tanlov-ikon" />
      <span className="dm-tanlov-matn" aria-hidden="true">{matn}</span>
      <svg className="dm-tanlov-ochar" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="m6 9 6 6 6-6" /></svg>
      <select {...select}>{children}</select>
    </label>
  )
}

// Yig'ilib boruvchi qator (Hafta / Oy / Chorak): har nuqta — davr boshidan shu kungacha jami, oxirgisi KPI'dagi raqamga
// teng; `kunlik` — o'sha kunning o'zi (grafik izohida). Kunlik pul bo'lak-bo'lak (avans, qoldiq) kelgani uchun kunlik
// chiziq tishli chiqardi (egasi, 2026-12-02: maketdagidek silliq bo'lsin). Uzuq chiziq — oldingi davr, xuddi shunday.
const jamla = (a) => { let s = 0; return a.map((v) => (s += v || 0)) }
function yigindi(kunlar) {
  const s = jamla(kunlar.map((k) => k.summa)), o = jamla(kunlar.map((k) => k.oldingi))
  return kunlar.map((k, i) => ({ sana: k.sana, kunlik: k.summa, summa: s[i], oldingi: o[i] }))
}

// Rahbar bosh sahifasi — egasi yuborgan maketlar (2026-12-02): kompyuter, planshet va telefon uchun bitta tuzilma, CSS grid
// joylashuvi o'lchamga qarab o'zgaradi. Yuqorida — maket bloklari (tanlangan davr bo'yicha), pastda «Bugungi nazorat»:
// egasining savollari, diqqat talab, zakazlar bosqichi va xodimlar (telefonda savollar KPI ostida). Davr — tepadagi tanlov
// (grafikdagi H/O/Ch/Y tugmalari ikkinchi maketda yo'q — olib tashlandi).
export default function Dashbord({ orta = null, onBolim, onZakaz }) {
  const keng = useKeng()
  const tor = useKeng('(max-width: 699px)')
  // tik planshet (egasiniki ~711 px): maketdagi bloklardan keyin «Bugungi nazorat» — to'rt karta bir qatorda, maketdan
  // tashqari nazorat kartalari (diqqat talab, bosqich + xodimlar, filiallar) telefondagidek yonga suriladigan bitta qatorda
  const planshet = useKeng('(min-width: 700px) and (max-width: 1023px)')
  const [d, setD] = useState(null)
  const [p, setP] = useState(null)
  const [kun, setKun] = useFilialdaSaqla('dashbord:kun', 30)  // filial almashganda tanlangan davr saqlanadi
  const ff = useFilialFiltri()  // rahbar filtri — yuqori paneldagi bilan bitta (egasi, 2026-12-22)
  const { fil, filial } = ff
  const [xato, setXato] = useState('')
  const [olchov, setOlchov] = useState('tushum')
  const oxirgi = useOxirgi()

  const yukla = useCallback(async () => {
    try {
      await oxirgi(Promise.all([dashbord('oy', filial), dashbordPanel(kun, filial)]), ([a, b]) => { setD(a); setP({ ...b, tanlov: `${kun}/${filial}` }); setXato('') })
    } catch (e) { setXato(xatoMatni(e)) }
  }, [oxirgi, kun, filial])
  useEffect(() => {
    yukla()
    const taymer = setInterval(yukla, 60000) // FT-19.1: har 1 daqiqada o'zi yangilanadi
    return () => clearInterval(taymer)
  }, [yukla])

  const asboblar = (
    <div className="dm-asboblar">
      {fil.length > 0 && (
        <Tanlov ikon="bino" title={t("Qaysi filial ko'rinsin — butun ilovada shu filial")}
          matn={fil.find((f) => String(f.id) === String(filial))?.nomi || t('Barcha filiallar')}
          value={filial} aria-label={t('Filial')} onChange={(e) => ff.tanla(e.target.value)}>
          <option value="">{t('Barcha filiallar')}</option>
          {fil.map((f) => <option key={f.id} value={f.id}>{f.nomi}</option>)}
        </Tanlov>
      )}
      <Tanlov ikon="kalendar" title={t("Ko'rsatkichlar davri — oldingi xuddi shuncha kun bilan taqqoslanadi")}
        matn={<><span className="dm-davr-nomi">{DAVR_NOMI[kun]}: </span>{kun === 365 ? t('oxirgi 12 oy') : davrOraligi(kun)}</>}
        value={kun} aria-label={t('Davr')} onChange={(e) => setKun(Number(e.target.value))}>
        {DAVRLAR.map((k) => <option key={k} value={k}>{DAVR_NOMI[k]}: {k === 365 ? t('oxirgi 12 oy') : davrOraligi(k)}</option>)}
      </Tanlov>
    </div>
  )

  // tanlovlar yuqori panelda (planshet va kompyuterda yuqori qatorda, telefonda salom ostida) — sahifada alohida qator olmaydi
  if (!p || !d) {
    return (
      <div className="dm">
        {keng ? <BoshAsbob>{asboblar}</BoshAsbob> : <BoshNomAmal>{asboblar}</BoshNomAmal>}
        {xato ? <p className="xato">{xato}</p> : <div className="dm-skelet" aria-busy="true" aria-label={t('Yuklanmoqda…')} />}
      </div>
    )
  }

  const yil = p.kun === 365
  const kalit = olchov === 'tushum' ? 'tushum' : 'zakazlar'
  const zakazKunlar = p.tushum.kunlar.map((k, i) => ({ sana: k.sana, summa: p.zakazlar.kunlar?.[i] || 0, oldingi: p.zakazlar.oldingi_kunlar?.[i] || 0 }))
  const chiziq = yil ? yillikQator(p.oylar, kalit) : yigindi(olchov === 'tushum' ? p.tushum.kunlar : zakazKunlar)
  const oldingiYoq = chiziq.every((k) => !k.oldingi)
  const chiziqOraligi = yil ? `${oyYorligi(chiziq[0].sana)} ${isoOch(chiziq[0].sana).y} – ${oyYorligi(chiziq[chiziq.length - 1].sana)} ${isoOch(chiziq[chiziq.length - 1].sana).y}` : null
  // KPI kichik grafiklari — katta grafik bilan bir xil: davr boshidan yig'ilib boradi, xira uzuq chiziq — oldingi davr
  // (pasayishda ham chiziq «o'sish» bo'lib ko'rinmasin); yil davrida — to'liq oylar va bir yil oldingisi
  const uchqun = (k) => {
    const q = yil ? yillikQator(p.oylar, k) : yigindi(k === 'tushum' ? p.tushum.kunlar : zakazKunlar)
    return { qator: q.map((x) => x.summa), oldingi: q.map((x) => x.oldingi) }
  }
  const uchqunZ = uchqun('zakazlar'), uchqunT = uchqun('tushum')
  // «Daromadlilik» va «Faol mijozlar» kartalarida ham kichik grafik (egasi, 2026-12-05: «grafigi ishlamayabdi» — bu ikki
  // kartada chizilmagan edi): davr boshidan yig'ilib boruvchi sof foyda (oxiri — izohdagi «sof foyda») va faol mijozlar
  // soni (oxiri — kartadagi raqam); uzuq chiziq — oldingi davr. Backend eski bo'lsa (qatorlar yo'q) — grafik chiqmaydi
  const yigilgan = (a) => { let s = 0; return (a || []).map((v) => (s += v)) }
  const uchqunF = { qator: yigilgan(p.foyda.kunlar), oldingi: yigilgan(p.foyda.oldingi_kunlar) }
  const uchqunM = { qator: yigilgan(p.mijozlar.faol_kunlar), oldingi: yigilgan(p.mijozlar.faol_oldingi_kunlar) }
  const ren = p.foyda.rentabellik
  const renFarq = ren != null && p.foyda.oldingi_rentabellik != null ? Math.round(ren - p.foyda.oldingi_rentabellik) : null
  const m = p.mijozlar
  const faolYangi = m.faol_yangi ?? m.faol - m.qaytgan
  const kopFilial = p.filiallar.filter((f) => f.id != null).length >= 2  // «Filialsiz» qatori filial emas
  // filiallar kartasi: telefonda va ≥1024 da tahlil kartalari qatorida; tik planshetda — pastdagi suriladigan qatorda
  // (maketda yo'q blok maket tartibini bo'lmasin — egasi, 2026-12-03: «sahifani qisqartirish»)
  const filialKartasi = kopFilial && <Filiallar royxat={p.filiallar} kun={p.kun} />
  // grafik sarlavhasidagi davr summalari (maketdagidek) — KPI'dagi raqamlarning o'zi, qayta yig'ilmaydi
  const tushumda = olchov === 'tushum'
  const joriyJami = tushumda ? qisqa(p.tushum.jami) : tn(p.zakazlar.soni, '{n} ta zakaz')
  const oldingiJami = tushumda ? qisqa(p.tushum.oldingi_jami) : tn(p.zakazlar.oldingi, '{n} ta zakaz')
  // «Bugungi nazorat» sarlavhasi va egasining savollari. Telefonda — KPI ostida (egasi, 2026-12-03): maketda hammasi
  // bitta ekranda, savollar ochilishi bilan ko'rinadi; bizda sahifa ~2 ekran, pastda bo'lsa bir ekran surish kerak edi.
  // Kattaroq ekranda — maketdagidek, maket bloklaridan keyin
  const savollar = <><h2 className="dm-zona">{t('Bugungi nazorat')}</h2><EgasiSavollari d={d} /></>

  return (
    <div className={`dm${p.tanlov !== `${kun}/${filial}` ? ' yangilanmoqda' : ''}`}>
      {keng ? <BoshAsbob>{asboblar}</BoshAsbob> : <BoshNomAmal>{asboblar}</BoshNomAmal>}

      {/* egasining yangi maketi (2026-12-02, ikkinchi): KPI; ijara tuzilmasi va dinamika; oylik taqqoslash (oylik reja bilan),
          liboslar holati va eng ko'p ijaraga berilganlar; filiallar (2 tadan ko'p bo'lsa). O'sish kartalari va ko'rsatkich
          yoylari olib tashlandi (foizlar KPI va oylik taqqoslashda) */}
      <div className={`dm-panjara${kopFilial && !planshet ? ' filialli' : ''}${tor ? ' savolli' : ''}`}>
        <div className="dm-kpilar">
          {/* KPI ostidagi izoh qatorlari («sof foyda …», «… tasi yangi») olib tashlandi — to'rt karta bir xil bo'yda, ixcham
              (egasi, 2026-12-10); ma'lumot karta ustida (title) qoladi */}
          <DmKpi ikon="kalendar" nom={t('Yangi zakazlar')} qiymat={<SanabChiq n={p.zakazlar.soni} f={String} />}
            oz={<Ozgarish foiz={p.zakazlar.ozgarish_foiz} oldingi={p.zakazlar.oldingi} />} qator={uchqunZ.qator} oldingi={uchqunZ.oldingi}
            title={tn(p.kun, "Oxirgi {n} kunda birinchi to'lovi olingan zakazlar; oldingi {n} kunda: {o}", { o: p.zakazlar.oldingi })}
            onClick={() => onBolim?.('zakazlar')} />
          <DmKpi ikon="qatlam" nom={t('Jami tushum')}
            qiymat={<><span className="dm-toliq"><SanabChiq n={p.tushum.jami} f={(x) => som(x).replace(` ${t("so'm")}`, '')} /> <small>{t("so'm")}</small></span><span className="dm-qisqa">{qisqa(p.tushum.jami)}</span></>}
            oz={<Ozgarish foiz={p.tushum.ozgarish_foiz} oldingi={p.tushum.oldingi_jami} />} qator={uchqunT.qator} oldingi={uchqunT.oldingi}
            title={tn(p.kun, 'Oxirgi {n} kunda kirgan pul (avans, qoldiq, jarima − qaytarilgan): {s}; oldingi {n} kunda: {o}', { s: som(p.tushum.jami), o: som(p.tushum.oldingi_jami) })}
            onClick={() => onBolim?.('hisobotlar')} />
          <DmKpi ikon="foiz" nom={t('Daromadlilik')} qiymat={ren == null ? '—' : `${Math.round(ren)}%`}
            oz={renFarq != null ? <Ozgarish foiz={renFarq} birlik={` ${t('p.p.')}`} /> : null}
            qator={uchqunF.qator} oldingi={uchqunF.oldingi}
            title={tn(p.kun, "Sof foyda kirgan pulning necha foizi (oxirgi {n} kun): {s}. Xarajat kiritilmagan bo'lsa 100% ga yaqin chiqadi. Kassa usulida — Hisobotlar → «Oylik foyda».", { s: som(p.foyda.sof) })}
            onClick={() => onBolim?.('hisobotlar:pnl')} />
          <DmKpi ikon="odamlar" nom={t('Faol mijozlar')} qiymat={<SanabChiq n={m.faol} f={String} />}
            oz={<Ozgarish foiz={m.faol_foiz} oldingi={m.faol_oldingi} />}
            qator={uchqunM.qator} oldingi={uchqunM.oldingi}
            title={tn(p.kun, 'Oxirgi {n} kunda ijara zakazi ochgan mijozlar: {yangi} tasi birinchi marta, {qaytgan} tasi avval ham ijaraga olgan; oldingi {n} kunda: {o}', { yangi: faolYangi, qaytgan: m.qaytgan, o: m.faol_oldingi })}
            onClick={() => onBolim?.('mijozlar')} />
        </div>
        {tor && savollar}

        <section className="dm-k dm-dinamika" aria-label={t('Tushum dinamikasi')}>
          <KartaSarlavha nom={olchov === 'tushum' ? t('Tushum dinamikasi') : t('Zakazlar dinamikasi')}
            izoh={yil ? t("Oxirgi to'liq oylar ({oraliq}); uzuq chiziq — bir yil oldingi xuddi shu oylar", { oraliq: chiziqOraligi })
              : olchov === 'tushum'
                ? tn(p.kun, "Davr boshidan yig'ilib boruvchi kirgan pul: oxirgi nuqta — yuqoridagi «Jami tushum». Uzuq chiziq — oldingi {n} kun, xuddi shu tartibda. Nuqta ustida — o'sha kunning o'zi ham")
                : tn(p.kun, "Davr boshidan yig'ilib boruvchi yangi zakazlar soni: oxirgi nuqta — yuqoridagi «Yangi zakazlar». Uzuq chiziq — oldingi {n} kun, xuddi shu tartibda. Nuqta ustida — o'sha kunning o'zi ham")}>
            <div className="dm-boshqaruv">
              {/* davr summalari (maketdagidek): KPI'dagi raqamlar; yilda — oylar oralig'i (KPI 365 kun, grafik to'liq oylar) */}
              <p className="dm-dinamika-legenda">
                <span><i className="joriy" aria-hidden="true" />{yil ? t("{oraliq}, to'liq oylar", { oraliq: chiziqOraligi }) : <>{t('Joriy davr')}: <b>{joriyJami}</b></>}</span>
                {!oldingiYoq && <span><i className="otgan" aria-hidden="true" />{yil ? t('bir yil oldin') : <>{t('Oldingi davr')}: <b>{oldingiJami}</b></>}</span>}
              </p>
              <div className="dm-davr kichik" role="group" aria-label={t("Ko'rsatkich")}>
                <button type="button" aria-pressed={tushumda} className={tushumda ? 'faol' : undefined} onClick={() => setOlchov('tushum')}>{t('Tushum')}</button>
                <button type="button" aria-pressed={!tushumda} className={!tushumda ? 'faol' : undefined} onClick={() => setOlchov('zakaz')}>{t('Zakaz')}</button>
              </div>
            </div>
          </KartaSarlavha>
          <TushumChizigi key={`${olchov}${p.kun}`} kunlar={chiziq} rang={GRAFIK_RANG} past={130} birlik={tushumda ? 'som' : 'ta'}
            nom={tushumda ? (yil ? t("Tushum, oylar bo'yicha") : t("Tushum, davr boshidan yig'ilib")) : (yil ? t("Yangi zakazlar, oylar bo'yicha") : t("Yangi zakazlar, davr boshidan yig'ilib"))} yigma={!yil}
            yorliq={yil ? oyYorligi : qisqaSana} oldingiNom={yil ? t('bir yil oldin') : t('oldingi davrda')} oldingiYoq={oldingiYoq} />
        </section>

        {/* telefonda suriladigan qator; tartib — maketdagidek (egasi, 2026-12-03): ijara tuzilmasi, oylik taqqoslash
            (oylik reja bilan), liboslar holati, eng ko'p ijaraga berilganlar, filiallar. Kattaroq ekranda kartalar panjara
            joylarida (joylashuvi CSS'da) */}
        <Surish className="dm-tahlil" nom={t('Tahlil kartalari')} tor={tor}>
          <Tuzilma t={p.tuzilma} kun={p.kun} />
          <OylikUstunlar qator={p.oylar.slice(-6)} oz={<Ozgarish foiz={p.osish.oy.foiz} oldingi={p.osish.oy.oldin} pill />} oldin={p.osish.oy.oldin}
            reja={p.reja} onRejaQoy={!p.reja && !filial ? () => onBolim?.('sozlamalar:dashbord') : undefined} />
          <LiboslarHolati l={p.liboslar}><Sanoq s={d.nazorat?.sanoq} /></LiboslarHolati>
          <TopLiboslar royxat={p.top_liboslar} onBolim={onBolim} />
          {!planshet && filialKartasi}
        </Surish>
      </div>

      {/* Bandlik (7 kun) — Bandlik kalendari tepasidagi 4 ko'rsatkich grafik bilan (egasi, 2026-12-09) */}
      <BandlikVidjet onBolim={onBolim} />

      {/* «Bugungi nazorat»: egasining savollari (telefonda — yuqorida, KPI ostida); kechikkan va olib ketilmaganlar,
          zakazlar bosqichi (hozirgi holat), xodimlar kassasi (shu oy — boshqa bo'limda bunday jami yo'q). «Bugun kassada»
          olib tashlandi — Kassa → «Smena hisoboti» */}
      {!tor && savollar}
      {orta}
      {/* telefonda va tik planshetda — yonga suriladigan qator (planshetda ham bitta karta, keyingisi chetdan ko'rinadi):
          maketda bu kartalar yo'q, lekin egasi «nazorat qolsin» degan (2026-12-02) — sahifani cho'zmasdan turadi */}
      <Surish className="dm-nazorat" nom={t('Nazorat kartalari')} tor={tor || planshet}>
        <DiqqatTalab n={d.nazorat} yaqin={p.yaqin_bronlar?.royxat} onZakaz={onZakaz} onBolim={onBolim} />
        {/* suriladigan qatorda bitta slayd — ikkalasi ustma-ust, bo'yi «Diqqat talab» bilan teng (ostida bo'sh joy qolmaydi);
            ≥1024 da o'ram yo'qdek (`display: contents`), kartalar nazorat panjarasida */}
        <div className="dm-juft">
          <Bosqichlar b={p.bosqich} dan={p.dan} onBolim={onBolim} />
          <XodimlarKassasi royxat={d.xodimlar_kassasi || []} davr={davrQisqa(d.davr.dan, d.davr.gacha)} />
        </div>
        {planshet && filialKartasi}
      </Surish>
    </div>
  )
}
