import { useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react'
import { useFilialdaSaqla } from '../components/FilialTanlov'
import useOxirgi from '../oxirgi'
import Info from '../components/Info'
import Hujjat from '../components/Hujjat'
import CalendarPage from '../components/kalendar/CalendarPage'
import Tasdiq from '../components/Tasdiq'
import SmenaTugma from '../components/SmenaTugma'
import AmalToast from '../components/AmalToast'
import StandartRasm from '../components/StandartRasm'
import NavIkona from '../components/NavIkona'
import Tasma from '../components/Tasma'
import TolovTanlov, { ChekKorish, ChekMaydoni, UsulTanlov } from '../components/TolovTanlov'
import { IjaraSana, Muhr } from '../components/Varaq'
import { bekorHisobi, bekorQilish, berish, boshAksessuarlar, boshLiboslar, chegirmaMiqdori, chegirmaOlibTashla, chegirmaSora, libosAlmashtirish, mijozOzgartir, primerkaBelgila, primerkaOzgartir, promokodOlibTashla, promokodQolla, qarzTolash, qaytarish, salonchilar, sanaKochirish, sanaMatni, saqlangan, som, sozlamalar, tayyorChegirmalar, telefonMatni, tolovQabul, tolovTuzat, xatoMatni, xizmatTurlari, zakazAksessuarOchir, zakazAksessuarQosh, zakazlarSahifa, zakazXizmatOchir, zakazXizmatOzgartir, zakazXizmatQosh, zakazSalonchi, zakazSonlari, zakazTafsilot, zakazTarixi } from '../api'
import SummaInput from '../components/SummaInput'
import KpiFiltr from '../components/KpiFiltr'
import { Sahifalash } from '../components/Sahifalash'
import { Belgi, Qatorlar } from '../components/ZakazQatorlari'
import { BoshAmal, BoshXulosa } from '../components/BoshJoy'
import { t, TIL, tn } from '../lugat'

// Bo'lim boshidagi bir qatorli xulosa (kanvas «9 ta faol zakaz · bugun 3 ta beriladi, 1 tasi qaytadi»)
function zakazXulosa(s) {
  const olib = s.bugun_olib || 0, qaytar = s.bugun_qaytar || 0
  const bugun = olib || qaytar
    ? t('bugun {r}', { r: [olib && tn(olib, '{n} ta beriladi'), qaytar && tn(qaytar, '{n} tasi qaytadi')].filter(Boolean).join(', ') })
    : t("bugun berish va qaytarish yo'q")
  return `${tn(s.faol || 0, '{n} ta faol zakaz')} · ${bugun}`
}
import { TARIX_HARAKATLARI, ZAKAZ_HOLATLARI, serverNomi } from '../nomlar'
import { bugunIso, haftaKuni, kunlarSoni, oyKunliToliq } from '../components/kalendar/sana'

// Zakaz yo'li: 4 qadam (A-26); joriy — hozir kutilayotgani (ostida bir qator: qoldiq, muddat). Nomlar qisqa —
// telefonda ham hammasi sig'adi. «yopildi» — hammasi o'tilgan, «bekor» — ip chiqmaydi.
const QADAMLAR = [t('Bron'), t("To'lov"), t('Berildi'), t('Qaytdi')]
const bosHarflar = (ism) => (ism || '?').trim().split(/\s+/).slice(0, 2).map((x) => x[0]).join('').toUpperCase()
function qadamIndeksi(z) {
  const h = z.holat
  if (h === 'yopildi') return 4
  if (h === 'qaytarildi') return 3
  if (h === 'berildi') return 3
  if (h === 'bron') return z.qoldiq > 0 ? 1 : 2
  return 0  // vaqtinchalik, chegirma kutilmoqda — avans hali olinmagan
}
// Joriy qadam ostidagi bir qator: endi nima kerak (A-26)
function qadamIzohi(z) {
  const h = z.holat
  if (h === 'vaqtinchalik' || h === 'chegirma_kutilmoqda') return t('avans kutilmoqda')  // muddat — sarlavha ostida (QA-05)
  if (h === 'bron') return z.qoldiq > 0 ? t('qoldiq {s}', { s: som(z.qoldiq) }) : t("to'langan")
  if (h === 'berildi') return muddat(z, bugunIso())?.[0] || null  // «bugun qaytaradi», «2 kun kechikdi»
  if (h === 'qaytarildi' && z.qarz > 0) return t('qarz {s}', { s: som(z.qarz) })
  return null
}
// Vaqtinchalik bron muddati (A-17): bugun bo'lsa «02:06», boshqa kun — «08.11 02:06»
const ikki = (n) => String(n).padStart(2, '0')
function muddatVaqti(iso) {
  const d = new Date(iso)
  const soat = `${ikki(d.getHours())}:${ikki(d.getMinutes())}`
  return d.toDateString() === new Date().toDateString() ? soat : `${ikki(d.getDate())}.${ikki(d.getMonth() + 1)} ${soat}`
}
// To'lov va tarix qatorlari uchun: «07.11 14:30»
const qisqaVaqt = (iso) => { const d = new Date(iso); return `${ikki(d.getDate())}.${ikki(d.getMonth() + 1)} ${ikki(d.getHours())}:${ikki(d.getMinutes())}` }
// Holatga qarab bitta katta asosiy tugma matni (yo'riqnoma 8.1)
function asosiyTugma(z) {
  const h = z.holat
  if (h === 'vaqtinchalik' && z.qoldiq > 0) return t('Avans qabul qilish')
  if (h === 'bron' && z.qoldiq > 0) return t('Qoldiqni qabul qilish')
  if (h === 'bron') return t('Libosni berish')
  if (h === 'berildi') return t('Qaytarib olish')
  if (h === 'qaytarildi' && z.qarz > 0) return t('Qarzni yopish')
  if (h === 'qaytarildi' && z.qoldiq > 0) return t('Qoldiqni qabul qilish')  // C-03: o'tkazma kelmagan
  return null
}
// Avans olingach (bron tasdiqlangach) zakaz varaqasiga muhr bosiladi; vaqtinchalik bronda — bo'sh joy
const MUHRLI = ['bron', 'berildi', 'qaytarildi', 'yopildi']
// «Bekor qilingan» — xira (A-27): qizil «Qarz bor» bilan bir xil signal bermasin
const holatSinfi = (h) => ({ vaqtinchalik: 'vaqtinchalik', chegirma_kutilmoqda: 'vaqtinchalik', bron: 'bron', berildi: 'berildi', qaytarildi: 'qarz', yopildi: 'qaytarildi', bekor: 'bekor' }[h] || 'bron')

// Tezkor holat tablari (A-02): standart — «Faol» (ish davom etayotganlar), «Hammasi» oxirida.
// Chegirma tasdig'idagilar «Faol» va «Hammasi» ichida ko'rinadi.
const HOLAT_TABLARI = [['faol', t('Faol')], ['vaqtinchalik', t('Vaqtinchalik')], ['bron', t('Bron')], ['berildi', t('Berildi')],
  ['qaytarildi', t('Qarz bor')], ['yopildi', t('Yopilgan')], ['bekor', t('Bekor')], ['', t('Hammasi')]]
// Tepadagi ko'rsatkich kartalari (maket uslubi) — holat emas, bugungi ish: bosilsa ro'yxat shu bo'yicha filtrlanadi,
// yana bosilsa «Faol»ga qaytadi. Olib ketish/qaytarishda pastki qator — ertangisi (u ham filtr).
const KORSATKICHLAR = [
  { k: 'bugun_olib', nom: t('Bugun olib ketadi'), ertagaNom: t('Ertaga olib ketadi'), ikon: 'chiqdi', rang: 'tilla', ertaga: 'ertaga_olib' },
  { k: 'bugun_qaytar', nom: t('Bugun qaytaradi'), ertagaNom: t('Ertaga qaytaradi'), ikon: 'qaytdi', rang: 'kok', ertaga: 'ertaga_qaytar' },
  { k: 'kechikkan', nom: t('Kechikkan'), ikon: 'soat', rang: 'pushti', izoh: (n) => (n > 0 ? t("mijozga qo'ng'iroq qiling") : t('hammasi vaqtida')) },
  { k: 'tolov_kutmoqda', nom: t("To'lov kutmoqda"), ikon: 'kassa', rang: 'yashil', izoh: () => t('avans yoki qoldiq') },
]
const SAHIFA = 20  // ro'yxat sahifasi (raqamli sahifalar, Ndiz)
// Dashboard «Zakazlar bosqichi» kartalaridan kelgan filtrlar — tablarda yo'q, shuning uchun ro'yxat ustida nomi va soni yoziladi
const KARTA_FILTRLARI = { bron_qilingan: t('Bron qilingan (vaqtinchalik bilan)'), muddatida: t("Mijozda, qaytarish kuni o'tmagan") }
const kartaFiltri = (h) => KARTA_FILTRLARI[h] || (h?.startsWith('qaytdi_') ? t('{sana} dan beri qaytarilgan', { sana: sanaMatni(h.slice(7)) }) : null)
// «Bugun» ustuni (o'ngda) faqat keng ekranda — torroqda jadval ustunlari sig'maydi, ko'rsatkich kartalari shu ishni qiladi
const UCH_USTUN = '(min-width: 1440px)'
// Mijoz bilan gaplashish kerak bo'ladigan holatlar — qatorda qo'ng'iroq tugmasi
const QONGIROQ = ['vaqtinchalik', 'chegirma_kutilmoqda', 'bron', 'berildi', 'qaytarildi']
const kunFarqi = (a, b) => Math.round((Date.parse(b) - Date.parse(a)) / 86400000)
// Sotuvchi uchun eng muhim savol — «qachon?»: olib ketishgacha yoki qaytarishgacha qancha qoldi, kechikdimi
function muddat(z, bugun) {
  if (['vaqtinchalik', 'chegirma_kutilmoqda', 'bron'].includes(z.holat)) {
    const d = kunFarqi(bugun, z.olib_ketish)
    if (d < 0) return [t("olib ketish kuni o'tdi"), 'kech']
    if (d === 0) return [t('bugun olib ketadi'), 'bugun']
    if (d === 1) return [t('ertaga olib ketadi'), 'bugun']
    return [tn(d, '{n} kun qoldi'), '']
  }
  if (z.holat === 'berildi') {
    const d = kunFarqi(bugun, z.qaytarish)
    if (d < 0) return [tn(-d, '{n} kun kechikdi'), 'kech']
    if (d === 0) return [t('bugun qaytaradi'), 'bugun']
    if (d === 1) return [t('ertaga qaytaradi'), 'bugun']
    return [tn(d, 'mijozda, yana {n} kun'), '']
  }
  return null
}

// Zakazlar jadvali — kanvas (ZakazlarShisha) ustunlari: Zakaz (surat, raqam, libos) │ Mijoz (ism, telefon) │
// Ijara muddati (sana + «qachon?» belgisi) │ Holat (avanssiz bronda muddati) │ To'lov / jami (summa va chiziq).
const mlnSon = (n) => (n / 1e6).toLocaleString('uz-UZ', { minimumFractionDigits: 1, maximumFractionDigits: 1 })
export function ZakazJadvali({ royxat, onOch }) {
  const bugun = bugunIso()
  return (
    <Tasma className="jadval-ora" pastki={84}>
      <table className="zakaz-jadval">
        <thead>
          <tr><th>{t('Zakaz')}</th><th>{t('Mijoz')}</th><th>{t('Ijara muddati')}</th><th>{t('Holat')}</th><th className="ong">{t("To'lov / jami")}</th></tr>
        </thead>
        <tbody>
          {royxat.map((z) => {
            const foiz = z.jami ? Math.min(100, Math.round((z.tolangan / z.jami) * 100)) : 100
            const m = muddat(z, bugun)
            const avanssiz = ['vaqtinchalik', 'chegirma_kutilmoqda'].includes(z.holat) && !(z.tolangan > 0)
            return (
              <tr key={z.id} onClick={() => onOch(z.id)} className={m?.[1] === 'kech' ? 'kechikkan' : ''}>
                <td>
                  {/* tugma — klaviatura uchun; bosish hodisasi qatorga ko'tariladi */}
                  <button type="button" className="zakaz-katak" aria-label={t('Zakaz #{r}, {kim}', { r: z.raqam, kim: z.mijoz })}>
                    <span className="zakaz-eskiz">{z.rasm ? <img src={z.rasm} alt="" loading="lazy" /> : <StandartRasm />}</span>
                    <span className="zakaz-nom"><b>#{z.raqam}</b><small>{z.liboslar.join(', ')}</small></span>
                  </button>
                </td>
                <td className="mijoz-katak">
                  {/* ismsiz mijozda nom o'rnida telefon keladi — ikki marta chiqmasin (kartadagi kabi) */}
                  {z.mijoz !== z.telefon && <b>{z.mijoz}</b>}
                  {/* qatorni bosish kartani ochadi; telefon — alohida, telefon ilovasiga (faol zakazda) */}
                  {z.telefon && (QONGIROQ.includes(z.holat) ? (
                    <a className="qongiroq-matn" href={`tel:${z.telefon}`} aria-label={t("{kim} — qo'ng'iroq qilish", { kim: z.mijoz })}
                      onClick={(e) => e.stopPropagation()}><NavIkona nom="telefon" />{telefonMatni(z.telefon)}</a>
                  ) : <small>{telefonMatni(z.telefon)}</small>)}
                </td>
                <td className="ijara-katak">
                  <IjaraSana dan={z.olib_ketish} gacha={z.qaytarish} />
                  {m && <small className={`muddat ${m[1]}`}>{m[0]}</small>}
                </td>
                <td className="holat-katak">
                  <span className={`holat ${holatSinfi(z.holat)}`}>{ZAKAZ_HOLATLARI[z.holat]}</span>
                  {/* A-17: avans olinmasa bron qachon o'zi bekor bo'ladi */}
                  {z.bron_muddati && <small className="bron-muddat">{t('avans {v} gacha', { v: muddatVaqti(z.bron_muddati) })}</small>}
                </td>
                <td className="ong tolov-katak" title={t("{a} to'langan, jami {b}", { a: som(z.tolangan), b: som(z.jami) })}>
                  {z.holat === 'bekor' ? <span className="malumot">—</span> : (
                    <span className="tolov-progress">
                      <small>{foiz >= 100 ? `${t("To'liq")} · ${mlnSon(z.jami)} ${t('mln')}` : `${mlnSon(z.tolangan)} / ${mlnSon(z.jami)} ${t('mln')}`}{avanssiz && z.jami > 0 && ` · ${t("avans yo'q")}`}</small>
                      <i style={{ '--foiz': `${foiz}%` }} className={foiz >= 100 ? 'toliq' : ''} />
                    </span>
                  )}
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </Tasma>
  )
}

// Telefon ro'yxati (maket): Barchasi (faol zakazlar) / Bugun (olib ketadi + qaytaradi) / Kechikkan; har zakaz — rasmli karta
// (mijoz, #raqam · libos, «qachon?» belgisi); pastda «Yangi zakaz». Holat tablari va ko'rsatkich kartalari bu yerda yo'q.
const T_TABLAR = [['faol', t('Barchasi'), 'katalog'], ['bugun', t('Bugun'), 'kalendar'], ['kechikkan', t('Kechikkan'), 'soat']]
function TelefonZakazlar({ boshTab, onOch, onYangi, yangiYopiq, onBandlik }) {
  const [tab, setTab] = useState(boshTab)
  const [soni, setSoni] = useState(SAHIFA)
  const [r, setR] = useState(null)  // { royxat, jami }
  const [xato, setXato] = useState('')
  useEffect(() => {
    let bekor = false
    const sorov = tab === 'bugun'
      ? Promise.all(['bugun_olib', 'bugun_qaytar'].map((h) => zakazlarSahifa({ holat: h, limit: 200, offset: 0 })))
        .then(([a, b]) => { const royxat = [...a.natija, ...b.natija.filter((z) => !a.natija.some((x) => x.id === z.id))]; return { royxat, jami: royxat.length } })
      : zakazlarSahifa({ holat: tab, limit: soni, offset: 0 }).then((d) => ({ royxat: d.natija, jami: d.jami }))
    sorov.then((d) => { if (!bekor) { setR(d); setXato('') } }).catch((e) => { if (!bekor) setXato(xatoMatni(e)) })
    return () => { bekor = true }
  }, [tab, soni])
  const bugun = bugunIso()
  return (
    <div className="zakaz-sahifa zt">
      <BoshXulosa>{t('Kelin liboslari ijara zakazlari')}</BoshXulosa>
      <div className="tb-tablar" role="tablist" aria-label={t('Zakazlar')}>
        {T_TABLAR.map(([id, nom, ikon]) => (
          <button key={id} type="button" role="tab" aria-selected={tab === id} className={tab === id ? 'faol' : undefined}
            onClick={() => { setTab(id); setSoni(SAHIFA); setR(null) }}><NavIkona nom={ikon} />{nom}</button>
        ))}
      </div>
      {xato && <p className="xato">{xato}</p>}
      {r && r.royxat.length === 0 && (
        <p className="malumot zt-bosh">{tab === 'kechikkan' ? t("Kechikkan zakaz yo'q — hammasi vaqtida.") : tab === 'bugun' ? t("Bugun olib ketish ham, qaytarish ham yo'q.") : t("Faol zakaz yo'q.")}</p>
      )}
      <ul className="zt-royxat">
        {(r?.royxat || []).map((z) => {
          const m = muddat(z, bugun)
          return (
            <li key={z.id}>
              <button type="button" className="blok zt-karta" aria-label={t('Zakaz #{r}, {kim}', { r: z.raqam, kim: z.mijoz })} onClick={() => onOch(z.id)}>
                <span className="zt-rasm">{z.rasm ? <img src={z.rasm} alt="" loading="lazy" /> : <StandartRasm />}</span>
                <span className="zt-matn">
                  <b>{z.mijoz}</b>
                  <small>#{z.raqam} · {z.liboslar.join(', ') || t('libos')}</small>
                  <span className={`zt-belgi ${m?.[1] || ''}`}><NavIkona nom="soat" />{m ? m[0] : ZAKAZ_HOLATLARI[z.holat]}</span>
                </span>
                <NavIkona nom="ong" className="nav-ikon zt-ong" />
              </button>
            </li>
          )
        })}
      </ul>
      {r && tab !== 'bugun' && r.jami > r.royxat.length && (
        <button type="button" className="ikkinchi zt-yana" onClick={() => setSoni(soni + SAHIFA)}>{t("Yana ko'rsatish ({n} ta qoldi)", { n: r.jami - r.royxat.length })}</button>
      )}
      {onYangi && (
        <button type="button" className="bosh-tugma zt-yangi" onClick={onYangi} disabled={Boolean(yangiYopiq)} title={yangiYopiq || undefined} aria-describedby={yangiYopiq ? 'zt-yopiq' : undefined}>
          <NavIkona nom="qosh" className="tugma-ikon" />{t('Yangi zakaz')}
        </button>
      )}
      {/* Telefonda `title` ko'rinmaydi — tugma nega bosilmasligi ostida yozib qo'yiladi */}
      {onYangi && yangiYopiq && <p className="zt-yopiq" id="zt-yopiq">{yangiYopiq}</p>}
      {onBandlik && <button type="button" className="havola zt-bandlik" onClick={onBandlik}>{t('Bandlik kalendari →')}</button>}
    </div>
  )
}

export default function Zakazlar({ tanlangan, onTanla, onYangi, onKassa, boshQ, boshHolat, amal, yangiYopiq, onBandlik }) {
  // boshQ — yuqori paneldagi qidiruv matni, boshHolat — qo'ng'iroqchadan kelgan filtr (masalan, «kechikkan»);
  // har yangi qidiruvda App komponentni key bilan qayta ochadi
  const [q, setQ] = useState(boshQ || '')
  const oxirgiSon = useOxirgi()
  const [qKech, setQKech] = useState((boshQ || '').trim())  // A-35: har harfda emas, 300 ms to'xtagach so'raladi
  // A-02: standart — «Faol»; qidiruvda — «Hammasi» (yopilgan zakaz ham raqami bilan topilsin)
  const [holat, setHolat] = useFilialdaSaqla('zakazlar:holat', boshHolat ?? (boshQ ? '' : 'faol'))  // filial almashganda yorliq saqlanadi
  const [royxat, setRoyxat] = useState(null)
  const [jami, setJami] = useState(0)
  const [sonlar, setSonlar] = useState({})
  const [xato, setXato] = useState('')
  const [sahifa, setSahifa] = useState(1)  // raqamli sahifa (20 tadan); kartadan qaytganda shu sahifa qayta yuklanadi
  const skroll = useRef(null)
  const uchUstun = useMedia(UCH_USTUN)
  const telefon = useMedia('(max-width: 699px)')
  // (297) telefon: yuqoridagi lupadan qidirilganda natija KPI kartalari ostida qolib ketardi — ro'yxat qidiruviga suriladi
  // (ro'yxat yuklangach — undan oldin sahifa kalta, surib bo'lmaydi; bir marta)
  const qidiruvJoy = useRef(null)
  const qidiruvSuruldi = useRef(false)
  const royxatBor = royxat !== null
  useEffect(() => {
    if (!telefon || !boshQ || !royxatBor || qidiruvSuruldi.current) return
    qidiruvSuruldi.current = true
    qidiruvJoy.current?.scrollIntoView({ block: 'start' })
  }, [telefon, boshQ, royxatBor])

  useEffect(() => {
    const taymer = setTimeout(() => setQKech(q.trim()), 300)
    return () => clearTimeout(taymer)
  }, [q])
  useEffect(() => {
    if (tanlangan) return undefined
    let bekor = false
    zakazlarSahifa({ q: qKech || undefined, holat: holat || undefined, limit: SAHIFA, offset: (sahifa - 1) * SAHIFA })
      .then((d) => { if (!bekor) { setRoyxat(d.natija); setJami(d.jami); setXato('') } })
      .catch((e) => { if (!bekor) setXato(xatoMatni(e)) })
    return () => { bekor = true }
  }, [qKech, holat, tanlangan, sahifa])
  useEffect(() => {
    if (tanlangan) return
    oxirgiSon(zakazSonlari({ q: qKech || undefined }), setSonlar).catch(() => {})
  }, [oxirgiSon, qKech, tanlangan])
  // A-38: kartadan «‹» bilan qaytganda ro'yxat avvalgi joyida ochiladi
  useLayoutEffect(() => {
    if (!tanlangan && skroll.current != null) { window.scrollTo(0, skroll.current); skroll.current = null }
  }, [tanlangan])

  if (tanlangan) return <Karta key={tanlangan} id={tanlangan} amal={amal} onOrqaga={() => onTanla(null)} onKassa={onKassa} />
  // Telefon (maket 2026-11-10): uch tab va rasmli kartalar. Qidiruv (yuqoridagi lupa) natijasi — odatdagi ro'yxatda
  // Dashboard kartasi (Bron, Mijozda, Qaytdi, Vaqtinchalik) aniq holat bilan ochsa — odatdagi ro'yxat shu yorliqda: telefon
  // ro'yxatida bu holatlar yo'q va avval «Barchasi» ochilib, kartadagi son ro'yxatga mos kelmasdi
  if (telefon && !boshQ && (!boshHolat || boshHolat === 'faol' || boshHolat === 'kechikkan')) {
    return <TelefonZakazlar boshTab={boshHolat === 'kechikkan' ? 'kechikkan' : 'faol'} onYangi={onYangi} yangiYopiq={yangiYopiq} onBandlik={onBandlik}
      onOch={(id) => { skroll.current = window.scrollY; onTanla(id); window.scrollTo(0, 0) }} />
  }

  const filtr = (k) => { setSahifa(1); setHolat(k) }
  const qidir = (v) => {
    setSahifa(1)
    setQ(v)
    if (v.trim() && holat === 'faol') setHolat('')  // raqam bo'yicha qidiruv yopilgan zakazni ham topsin
  }
  const och = (id) => { skroll.current = window.scrollY; onTanla(id); window.scrollTo(0, 0) }
  return (
    <div className="zakaz-sahifa">
      {/* Bo'lim boshidagi xulosa (kanvas): «47 ta faol zakaz · bugun 2 ta beriladi, 2 tasi qaytadi» */}
      {sonlar.faol != null && <BoshXulosa>{zakazXulosa(sonlar)}</BoshXulosa>}
      <section className="dash-kpi zakaz-kpi kpi-filtrlar" aria-label={t("Zakazlar ko'rsatkichlari")}>
        {KORSATKICHLAR.map((c) => (
          <Korsatkich key={c.k} c={c} son={sonlar[c.k]} ertaga={c.ertaga ? sonlar[c.ertaga] : null}
            tanlangan={holat} onFiltr={(k) => filtr(holat === k ? 'faol' : k)} />
        ))}
      </section>
      <div className="zakaz-tor">
        <section className="blok jadval-panel">
          {kartaFiltri(holat) && (
            <p className="malumot zakaz-karta-filtr" role="status">{t('Filtr')}: <b>{kartaFiltri(holat)}</b>{royxat && ` — ${tn(jami, '{n} ta')}`}{' '}
              <button type="button" className="havola" onClick={() => filtr('faol')}>{t('Filtrni olib tashlash')}</button></p>
          )}
          {/* Asboblar paneli: tepada holat tablari (yonida soni), o'ngda qidiruv va asosiy amal — hammasi bir joyda, ixcham.
              Sahifa nomi yuqori panelda — bu yerda takrorlanmaydi (A-37) */}
          <div className="jadval-asboblar">
            <div className="tezkor-tablar" role="tablist" aria-label={t("Holat bo'yicha")}>
              {HOLAT_TABLARI.map(([k, nom]) => (
                <button key={k || 'hammasi'} type="button" role="tab" aria-selected={holat === k}
                  className={holat === k ? 'faol' : ''} onClick={() => filtr(k)}>
                  {nom}{sonlar[k] > 0 && <span className="tab-son">{sonlar[k]}</span>}
                </button>
              ))}
            </div>
            {/* Qidiruv tablar qatorining o'ng chetida (egasi, 2026-12-03: «qidiruvni shu yerga joylashtir akuratniy qilib»);
                qator sig'masa — tablar ostida, yana o'ng chetda */}
            <div className="zakaz-asboblar-ong">
              <label className="qidiruv-maydon zakaz-qidiruv" ref={qidiruvJoy}>
                <NavIkona nom="qidiruv" className="tugma-ikon" />
                <input type="search" className="jadval-qidiruv" placeholder={t('Raqam, telefon yoki ism')} aria-label={t('Zakaz qidirish')}
                  value={q} onChange={(e) => qidir(e.target.value)} />
                {/* topilgan zakazlar soni — maydon ichida, o'ngda; faqat qidirilganda (aks holda tanlangan tabdagi son bilan bir xil) */}
                <span className="zakaz-son" aria-live="polite">{royxat && qKech ? tn(jami, '{n} ta') : ''}</span>
              </label>
              {/* «Yangi zakaz» — kanvasdagidek bo'lim boshida, tablar qatorining o'ngida (BoshAmal) */}
              {onYangi && (
                <BoshAmal>
                  <button type="button" className="bosh-tugma" onClick={onYangi} disabled={Boolean(yangiYopiq)} title={yangiYopiq || undefined}>
                    <NavIkona nom="qosh" className="tugma-ikon" />{t('Yangi zakaz')}
                  </button>
                </BoshAmal>
              )}
            </div>
          </div>
          {xato && <p className="xato jadval-bosh">{xato}</p>}
          {royxat === null ? null : royxat.length === 0 ? (
            <p className="malumot jadval-bosh">{qKech ? t("«{q}» bo'yicha zakaz topilmadi.", { q: qKech }) : t("Bu filtr bo'yicha zakaz yo'q.")}</p>
          ) : (
            <>
              <ZakazJadvali royxat={royxat} onOch={och} />
              {/* sahifa cho'zilib ketmasin: 20 tadan, raqamli sahifalar (server sahifalaydi) */}
              {jami > SAHIFA && (
                <Sahifalash sahifa={sahifa} sahifalar={Math.ceil(jami / SAHIFA)} jami={jami} hajm={SAHIFA} nomi="ta" onTanla={setSahifa} />
              )}
            </>
          )}
        </section>
        {uchUstun && <BugunUstuni onOch={och} />}
      </div>
    </div>
  )
}

// Ko'rsatkich kartasi-filtr; olib ketish/qaytarishda «ertaga — N ta» — alohida kichik tugma ustida
function Korsatkich({ c, son, ertaga, tanlangan, onFiltr }) {
  return (
    <KpiFiltr nom={c.nom} son={son} ikon={c.ikon} rang={c.rang} tanlangan={tanlangan === c.k} xavf={c.k === 'kechikkan' && son > 0}
      onBos={() => onFiltr(c.k)} izoh={c.izoh?.(son)}
      pastki={c.ertaga && (
        <button type="button" className="kpi-ertaga" aria-pressed={tanlangan === c.ertaga}
          aria-label={`${c.ertagaNom}: ${ertaga ?? 0}`} onClick={() => onFiltr(c.ertaga)}>
          {tn(ertaga ?? 0, 'ertaga — {n} ta')}
        </button>
      )} />
  )
}

function useMedia(sorov) {
  const [mos, setMos] = useState(() => Boolean(window.matchMedia?.(sorov).matches))
  useEffect(() => {
    const mq = window.matchMedia?.(sorov)
    if (!mq) return undefined
    const ozgardi = () => setMos(mq.matches)
    mq.addEventListener('change', ozgardi)
    return () => mq.removeEventListener('change', ozgardi)
  }, [sorov])
  return mos
}

// «9 noyabr, yakshanba» — kanvasdagi «Bugun» paneli sarlavhasi uchun
function bugunSarlavha(iso) {
  const [y, m, d] = iso.split('-').map(Number)
  return `${d} ${oyKunliToliq(m - 1)}, ${haftaKuni((new Date(y, m - 1, d).getDay() + 6) % 7).toLowerCase()}`
}

// O'ng ustun — bugungi kun tartibi bir qarashda: kim olib ketadi (qoldig'i bilan), kim qaytaradi, kim kechikdi.
// Qator bosilsa zakaz kartasi; ro'yxatning o'zi esa o'z filtrida qoladi.
const BOSH_BUGUN = { olib: { natija: [], jami: 0 }, qaytar: { natija: [], jami: 0 }, kech: { natija: [], jami: 0 } }
function BugunUstuni({ onOch }) {
  const [d, setD] = useState(null)
  useEffect(() => {
    let bekor = false
    Promise.all(['bugun_olib', 'bugun_qaytar', 'kechikkan'].map((h) => zakazlarSahifa({ holat: h, tartib: 'qaytarish', limit: 200, offset: 0 })))
      .then(([olib, qaytar, kech]) => { if (!bekor) setD({ olib, qaytar, kech }) })
      .catch(() => { if (!bekor) setD(BOSH_BUGUN) })
    return () => { bekor = true }
  }, [])
  const bugun = bugunIso()
  const guruhlar = d ? [
    { k: 'olib', nom: t('Olib ketadi'), ikon: 'chiqdi', ...d.olib,
      ong: (z) => (z.qoldiq > 0 ? <><b>{som(z.qoldiq)}</b><span className="holat-pill vaqt">{t('qoldiq')}</span></> : <span className="holat-pill bron">{t("To'langan")}</span>) },
    { k: 'qaytar', nom: t('Qaytaradi'), ikon: 'qaytdi', ...d.qaytar, ong: () => <span className="holat-pill kok">{t('mijozda')}</span> },
    { k: 'kech', nom: t('Kechikkan'), ikon: 'soat', ...d.kech,
      ong: (z) => <span className="holat-pill qarz">{tn(Math.max(1, kunFarqi(z.qaytarish, bugun)), '{n} kun')}</span> },
  ].filter((g) => g.jami > 0) : []  // son — serverdagi jami
  return (
    <aside className="blok dash-karta zakaz-bugun" aria-label={t('Bugun')}>
      <div className="dash-karta-bosh"><h3><Belgi nom="kun" />{t('Bugun')}</h3><span className="malumot">{bugunSarlavha(bugun)}</span></div>
      {!d ? <p className="malumot">{t('Yuklanmoqda…')}</p> : guruhlar.length === 0 ? (
        <p className="zakaz-bugun-bosh"><Belgi nom="bajarildi" />{t("Bugun olib ketish ham, qaytarish ham yo'q.")}</p>
      ) : guruhlar.map((g) => (
        <section key={g.k} className={`zakaz-bugun-guruh${g.k === 'kech' ? ' xavf' : ''}`} aria-label={`${g.nom}: ${g.jami}`}>
          <h4><Belgi nom={g.ikon} />{g.nom}<span className="ish-son">{g.jami}</span></h4>
          <Qatorlar royxat={g.natija} onZakaz={onOch} ong={g.ong} kop={5} />
        </section>
      ))}
    </aside>
  )
}

function Karta({ id, amal, onOrqaga, onKassa }) {
  const [z, setZ] = useState(null)
  const [tarix, setTarix] = useState(null)
  const [tarixOchiq, setTarixOchiq] = useState(false)
  const [xabar, setXabar] = useState({ turi: '', matn: '' })
  const [soz, setSoz] = useState(null)
  const [chop, setChop] = useState(null)
  useEffect(() => { sozlamalar().then(setSoz).catch(() => {}) }, [])
  // «Alohida kassir» rejimida sotuvchi pul qabul qilmaydi — to'lov tugmalari o'rniga eslatma
  const kassirda = soz?.kassa_rejimi === 'kassir' && saqlangan.xodim()?.rol === 'sotuvchi'
  const rahbar = saqlangan.xodim()?.rol === 'rahbar'
  const [chekId, setChekId] = useState(null)  // ochiq o'tkazma cheki (to'lov id)

  const yukla = useCallback(() => zakazTafsilot(id).then((d) => { setZ(d); return d }), [id])
  useEffect(() => { yukla() }, [yukla])
  const [muhrBosildi, setMuhrBosildi] = useState(false)  // shu kartada avans olinib bron tasdiqlandi — muhr ko'z oldida bosiladi
  // R2: Kassadan «Libosni berish →» — karta yuklangach asosiy amal (berish formasi) ochilib ko'rinadigan joyga suriladi
  const yuklandi = Boolean(z)
  useEffect(() => {
    if (amal !== 'berish' || !yuklandi) return undefined
    const taymer = setTimeout(() => {
      const d = document.getElementById('asosiy-amal')
      if (d) { d.open = true; d.scrollIntoView({ behavior: 'smooth', block: 'center' }) }
    }, 150)
    return () => clearTimeout(taymer)
  }, [amal, yuklandi])

  // Har bir amal: muvaffaqiyatda kartani yangilaydi, xatoni ko'rsatadi. `ok` — matn yoki server javobidan matn (A-16).
  // `ok` — matn yoki (javob, yangiKarta, eskiKarta) => matn
  // Amal bajarilayotganda ikkinchi bosish e'tiborsiz qoladi: aks holda tez ikki bosilgan «Qabul qilish» qisman to'lovni
  // (yoki qarz to'lovini, aksessuar qo'shishni) ikki marta yozardi — server ikkinchisini ham qonuniy deb qabul qiladi
  const bandRef = useRef(false)
  const [band, setBand] = useState(false)
  const bajar = async (fn, ok = t('Bajarildi.')) => {
    if (bandRef.current) return false
    bandRef.current = true; setBand(true)
    try {
      setXabar({ turi: '', matn: '' })
      const oldingi = z
      let javob
      try {
        javob = await fn()
      } catch (e) {
        setXabar({ turi: 'xato', matn: xatoMatni(e), kod: e.response?.data?.kod, n: Date.now() })
        return false
      }
      setTarix(null); setTarixOchiq(false)
      let yangi = null
      try { yangi = await yukla() } catch { /* amal bajarildi, karta keyingi ochilishda yangilanadi */ }
      setXabar({ turi: 'ok', matn: typeof ok === 'function' ? ok(javob, yangi, oldingi) : ok, n: Date.now() })
      if (!MUHRLI.includes(oldingi?.holat) && MUHRLI.includes(yangi?.holat)) setMuhrBosildi(true)
      return true
    } finally {
      bandRef.current = false; setBand(false)
    }
  }
  // C-07, C-17, C-31: narxga ta'sir qiladigan amal natijasi — eski → yangi jami, qoldiq, mijozga qaytariladigan pul
  const narxXabari = (boshi) => (javob, yangi, oldingi) => {
    const jami = javob?.yangi_jami ?? yangi?.jami
    const qoldiq = javob?.qoldiq ?? yangi?.qoldiq
    let m = boshi
    if (oldingi && jami != null && jami !== oldingi.jami) m += ` ${t('Jami {a} → {b}', { a: som(oldingi.jami), b: som(jami) })}`
    if (qoldiq != null && (jami !== oldingi?.jami || qoldiq !== oldingi?.qoldiq)) m += m.endsWith('.') ? ` ${t('Qoldiq {s}', { s: som(qoldiq) })}` : `, ${t('qoldiq {s}', { s: som(qoldiq) })}`
    if (javob?.qaytariladi > 0) m += `. ${t('Mijozga {s} qaytaring', { s: som(javob.qaytariladi) })}`
    return m.endsWith('.') ? m : `${m}.`
  }
  // A-18: tarix tugmasi ochadi va yopadi; birinchi ochilishda yuklanadi
  const tarixniAlmashtir = () => {
    if (tarixOchiq) { setTarixOchiq(false); return }
    setTarixOchiq(true)
    if (!tarix) zakazTarixi(id).then(setTarix).catch(() => setTarix([]))
  }

  if (chop) return <Hujjat zakazId={id} tur={chop} onYop={() => setChop(null)} />
  if (!z) return <p className="malumot">{t('Yuklanmoqda…')}</p>
  const h = z.holat
  const q = qadamIndeksi(z)
  const izoh = qadamIzohi(z)
  // Kassadan mijozga qaytariladigan pul garov (A-16)
  const pulZalog = z.zaloglar.filter((g) => g.turi === 'pul' && g.holat === 'saqlanmoqda').reduce((s, g) => s + g.summa, 0)
  // Garov to'lovlari alohida qator bo'lib takrorlanmaydi — garov o'z qatorida holati bilan (A-30)
  const tolovlar = z.tolovlar.filter((x) => !['zalog', 'zalog_qaytarish'].includes(x.tur))
  const qaytarishXabari = (r) => {
    const qismlar = [t('Qaytarish rasmiylashtirildi.')]
    if (r?.mijozga_qaytariladi > 0) qismlar.push(`${t('Mijozga {s} qaytaring', { s: som(r.mijozga_qaytariladi) })}.`)
    if (r?.ushlab_qolingan > 0) qismlar.push(t('Garovdan jarimaga ushlab qolindi: {s}.', { s: som(r.ushlab_qolingan) }))
    if (r?.qarz > 0) qismlar.push(t('Mijoz qarzi: {s}.', { s: som(r.qarz) }))
    return qismlar.join(' ')
  }

  // «Boshqa amallar» — faqat shu holatda mavjud bandlar (A-21): bo'sh bo'lsa chiqmaydi, bitta bo'lsa ichma-ich ochilmaydi
  const ochiqZakaz = ['vaqtinchalik', 'chegirma_kutilmoqda', 'bron'].includes(h)
  const amallar = [
    // libosi almashtirilgan bron (z.chegirma_qayta): almashtirishda chegirmalar olib tashlanadi — to'lovdan keyin ham qayta kiritiladi
    ((h === 'vaqtinchalik' && z.tolangan === 0) || z.chegirma_qayta) && (soz?.promokodlar_bolimi !== false || z.promokod) && <PromokodForma key="promokod" z={z} bajar={bajar} />,
    (h === 'vaqtinchalik' || z.chegirma_qayta) && <ChegirmaForma key="chegirma" zakazId={z.id} z={z} bajar={bajar} />,
    ['vaqtinchalik', 'bron'].includes(h) && <AksessuarForma key="aksessuar" z={z} bajar={bajar} narxXabari={narxXabari} />,
    ochiqZakaz && <XizmatForma key="xizmat" z={z} bajar={bajar} narxXabari={narxXabari} />,
    ochiqZakaz && <LibosAlmashtirishForma key="libos" z={z} bajar={bajar} narxXabari={narxXabari} />,
    h !== 'bekor' && <SalonchiTanlash key="salonchi" z={z} bajar={bajar} />,
    (soz?.primerka || z.primerkalar.length > 0) && (
      <PrimerkaForma key="primerka" z={z} bajar={bajar} narxXabari={narxXabari} ochiq={ochiqZakaz && !!soz?.primerka} />
    ),
    ochiqZakaz && <KochirishForma key={`kochirish-${z.olib_ketish}-${z.qaytarish}`} z={z}
      onYuborish={(b) => bajar(() => sanaKochirish(z.id, b), narxXabari(t("Sana ko'chirildi.")))} />,
    ochiqZakaz && (kassirda && z.tolangan > 0
      ? <div key="bekor" className="blok"><p className="malumot">{t("To'lov qilingan zakazni kassir bekor qiladi — mijozga pul qaytarish kassada.")}</p></div>
      : <BekorForma key="bekor" soz={soz} z={z} rahbar={rahbar} onYuborish={(b) => bajar(() => bekorQilish(z.id, b), (r) => {
        const dum = [r?.qaytarilgan_avans > 0 && t('Mijozga {s} qaytaring', { s: som(r.qaytarilgan_avans) }),
          r?.ushlab_qolingan_avans > 0 && t('ushlab qolindi {s}', { s: som(r.ushlab_qolingan_avans) })].filter(Boolean).join(', ')
        return dum ? `${t('Zakaz bekor qilindi.')} ${dum[0].toUpperCase()}${dum.slice(1)}.` : t('Zakaz bekor qilindi.')
      })} />),
  ].filter(Boolean)

  return (
    <div className="stack karta" aria-busy={band || undefined}>
      <div className="karta-bosh">
        <button className="ikkinchi karta-orqaga" aria-label={t("Zakazlar ro'yxatiga qaytish")} onClick={onOrqaga}><NavIkona nom="chap" className="tugma-ikon" /></button>
        <h2>{t('Zakaz #{r}', { r: z.raqam })}</h2>
        <span className={`holat ${holatSinfi(h)}`}>{ZAKAZ_HOLATLARI[h]}</span>
        {/* kanvas: sarlavha ostida kim va qachon yaratgan, o'ngda «Chop etish» (shartnoma) */}
        {z.yaratilgan && <p className="karta-bosh-izoh">{t('Yaratildi {v}', { v: qisqaVaqt(z.yaratilgan) })}{z.sotuvchi ? ` · ${z.sotuvchi}` : ''}</p>}
        {!['chegirma_kutilmoqda', 'bekor'].includes(h) && (
          <button type="button" className="ikkinchi kichik karta-chop" onClick={() => setChop('shartnoma')}>
            <NavIkona nom="hujjat" className="tugma-ikon" />{t('Chop etish')}
          </button>
        )}
        {/* A-17: avanssiz bron qachon o'zi bekor bo'lishi — sotuvchi mijozga aniq vaqtni aytadi */}
        {z.bron_muddati && (
          <p className="bron-muddat-izoh">{h === 'chegirma_kutilmoqda'
            ? t("Rahbar {v} gacha qaror qilmasa, bron o'zi bekor bo'ladi", { v: muddatVaqti(z.bron_muddati) })
            : t("{v} gacha avans olinmasa, bron o'zi bekor bo'ladi", { v: muddatVaqti(z.bron_muddati) })}</p>
        )}
      </div>
      {/* Telefon (maket 2026-11-10): rasmli bosh karta va uch qator — To'lovlar, Garov, Hujjatlar (bosilsa o'sha bo'limga suradi);
          keng ekranda yashirin (u yerda varaq va o'ng ustun bor) */}
      <div className="zk-tel">
        <section className="blok tb-karta zk-bosh" aria-label={t('Zakaz qisqacha')}>
          <span className="zk-rasm">{z.libos_qatorlari[0]?.rasm ? <img src={z.libos_qatorlari[0].rasm} alt="" /> : <StandartRasm />}</span>
          <span className="zk-matn">
            <b>{z.mijoz}</b>
            {z.mijoz !== z.telefon && <a href={`tel:${z.telefon}`}><NavIkona nom="telefon" />{telefonMatni(z.telefon)}</a>}
            <span><NavIkona nom="katalog" />{z.libos_qatorlari.map((p) => p.nomi).join(', ') || '—'}</span>
            <span><NavIkona nom="kalendar" />{t('Olib ketish:')} {sanaMatni(z.olib_ketish)}</span>
            <span><NavIkona nom="kalendar" />{t('Qaytarish:')} {sanaMatni(z.qaytarish)}</span>
            {(() => { const m = muddat(z, bugunIso()); return <span className={`zt-belgi ${m?.[1] || ''}`}><NavIkona nom="soat" />{m ? m[0] : ZAKAZ_HOLATLARI[h]}</span> })()}
          </span>
        </section>
        <button type="button" className="blok tb-karta tb-qator" onClick={() => document.querySelector('.karta-tolovlar')?.scrollIntoView({ behavior: 'smooth', block: 'start' })}>
          <NavIkona nom="hamyon" /><span>{t("To'lovlar")}</span><b className="zk-qiymat">{som(z.tolangan)}{z.qoldiq > 0 ? ` / ${som(z.jami)}` : ''}</b><NavIkona nom="ong" className="nav-ikon tb-ong" />
        </button>
        {z.zaloglar.length > 0 && (
          <button type="button" className="blok tb-karta tb-qator" onClick={() => document.querySelector('.karta-tolovlar')?.scrollIntoView({ behavior: 'smooth', block: 'start' })}>
            <NavIkona nom="qalqon" /><span>{t('Garov')}</span><b className="zk-qiymat">{pulZalog > 0 ? som(pulZalog) : z.zaloglar.map((g) => serverNomi(g.turi_nomi)).join(', ')}</b><NavIkona nom="ong" className="nav-ikon tb-ong" />
          </button>
        )}
        {!['chegirma_kutilmoqda', 'bekor'].includes(h) && (
          <button type="button" className="blok tb-karta tb-qator" onClick={() => document.querySelector('.hujjat-havolalar')?.scrollIntoView({ behavior: 'smooth', block: 'center' })}>
            <NavIkona nom="hujjat" /><span>{t('Hujjatlar')}</span><b className="zk-qiymat">{[t('Shartnoma'), z.tolovlar.length > 0 && t('kvitansiya')].filter(Boolean).join(', ')}</b><NavIkona nom="ong" className="nav-ikon tb-ong" />
          </button>
        )}
      </div>
      {h !== 'bekor' && (
        <ol className="zakaz-ip holat-ip qadam-ip" aria-label={t('Zakaz bosqichlari')}>
          {QADAMLAR.map((n, i) => (
            <li key={n} className={i < q ? 'otdi' : i === q ? 'joriy' : ''} aria-current={i === q ? 'step' : undefined}>
              <span>
                <span className="ip-tugun" aria-hidden="true">{i < q ? '✓' : i + 1}</span>
                <span className="ip-matn"><span className="ip-nom">{n}</span>{i === q && izoh && <small className="ip-izoh">{izoh}</small>}</span>
              </span>
            </li>
          ))}
        </ol>
      )}
      {/* QA-02: telefonda joriy qadam izohi ip ichida qo'shni qadam ustiga chiqardi — u yerda alohida qatorda */}
      {h !== 'bekor' && izoh && <p className="qadam-izoh-tel"><b>{QADAMLAR[Math.min(q, QADAMLAR.length - 1)]}:</b> {izoh}</p>}
      {asosiyTugma(z) && (
        <button className="asosiy-tugma" onClick={() => {
          const d = document.getElementById('asosiy-amal')
          if (d) { d.open = true; d.scrollIntoView({ behavior: 'smooth', block: 'center' }) }
        }}>{asosiyTugma(z)}</button>
      )}
      {/* Zakaz varaqasi — «Yangi zakaz» dagi bilan bir xil qog'oz: mijoz, sanalar, liboslar, hisob.
          Muhr: bron tasdiqlangan (avans olingan) zakazda; vaqtinchalikda bo'sh joy; bekorda — shtamp */}
      <section className={`varaq karta-asosiy${h === 'bekor' ? ' varaq-bekor' : ''}`} aria-label={t("Zakaz ma'lumotlari")}>
        {MUHRLI.includes(h) ? <Muhr raqam={z.raqam} bosildi={muhrBosildi} className="muhr-karta" />
          : h === 'bekor' ? <span className="shtamp" aria-hidden="true">{t('Bekor qilindi')}</span>
          : <span className="muhr-joy" aria-hidden="true" />}
        {/* Kanvas (ZakazKartaShisha): mijoz qatori — bosh harflar doirasi, ism, telefon · to'y · manba */}
        <div className="km-mijoz">
          <span className="km-avatar" aria-hidden="true">{bosHarflar(z.mijoz)}</span>
          <div className="km-mijoz-matn">
            {z.mijoz !== z.telefon && <p className="varaq-kimga">{z.mijoz}</p>}
            <span className="km-meta">
              <a className="varaq-telefon" href={`tel:${z.telefon}`}>{telefonMatni(z.telefon)}</a>
              {z.toy_sanasi && <span>{t("to'y {sana}", { sana: sanaMatni(z.toy_sanasi) })}</span>}
              {z.manba && <span>{z.manba}</span>}
            </span>
          </div>
        </div>
        {/* Libos: surat, nom, artikul va o'lcham, ijara narxi — sotuvchi qaysi libos haqida gaplashayotganini bir qarashda ko'radi */}
        <div className="karta-liboslar">
          {z.libos_qatorlari.map((p) => (
            <figure key={p.id} className="karta-libos">
              <span className="karta-libos-foto">{p.rasm ? <img src={p.rasm} alt="" /> : <StandartRasm />}</span>
              <figcaption><b>{p.nomi}</b><small>{p.artikul}{p.olcham ? ` · ${t("o'lcham {o}", { o: p.olcham })}` : ''}</small>
                <span className="km-narx"><span>{t('Ijara narxi')}</span><b>{som(p.narx)}</b></span></figcaption>
            </figure>
          ))}
        </div>
        {/* uchta quti: olib ketish, qaytarish, muddat */}
        <div className="km-sanalar">
          <div><small>{t('Olib ketish')}</small><b>{sanaMatni(z.olib_ketish)}</b></div>
          <div><small>{t('Qaytarish')}</small><b>{sanaMatni(z.qaytarish)}</b></div>
          <div><small>{t('Muddat')}</small><b>{tn(kunFarqi(z.olib_ketish, z.qaytarish) + 1, '{n} kun')}</b></div>
        </div>
        <dl className="varaq-hisob">
          {z.aksessuarlar.length > 0 && <div className="varaq-hisob-matn"><dt>{t('Aksessuarlar')}</dt><dd>{z.aksessuarlar.join(', ')}</dd></div>}
          {z.salonchi && (
            <div className="varaq-hisob-matn"><dt>{t('Salonchi')}</dt><dd>{z.salonchi.ism}
              {z.salonchi.instagram && <>, <a href={z.salonchi.instagram} target="_blank" rel="noreferrer">Instagram</a></>}
            </dd></div>
          )}
          <div><dt>{t('Asosiy narx')}</dt><dd>{som(z.asosiy_narx - z.xizmatlar)}</dd></div>
          {z.xizmatlar > 0 && <div><dt>{t('Moslash xizmati')}</dt><dd>{som(z.xizmatlar)}</dd></div>}
          {z.ustama > 0 && <div><dt>{t('Mavsumiy ustama ({p}%)', { p: Number(z.ustama_foiz) })}</dt><dd>{som(z.ustama)}</dd></div>}
          {z.chegirma - z.promokod_chegirma > 0 && <div><dt>{t('Chegirma')}</dt><dd>−{som(z.chegirma - z.promokod_chegirma)}</dd></div>}
          {z.promokod && <div><dt>{t('Promokod {k}', { k: z.promokod })}</dt><dd>−{som(z.promokod_chegirma)}</dd></div>}
          {z.salonchi_xizmati > 0 && <div><dt>{t('Salonchi xizmati')}</dt><dd>{som(z.salonchi_xizmati)}</dd></div>}
        </dl>
        <div className="varaq-jami"><span>{t('Jami')}</span><b>{som(z.jami)}</b></div>
        <dl className="varaq-hisob">
          <div><dt>{t("To'langan")}</dt><dd>{som(z.tolangan)}</dd></div>
          {h !== 'bekor' && <div className={z.qoldiq > 0 ? 'varaq-qoldiq' : ''}><dt>{t('Qoldiq')}</dt><dd>{som(z.qoldiq)}</dd></div>}
          {z.qarz > 0 && <div className="varaq-qarz"><dt>{t('Jarima qarzi')}</dt><dd>{som(z.qarz)}</dd></div>}
        </dl>
        {z.bekor_sabab && <p className="varaq-izoh">{t('Bekor sababi:')} {z.bekor_sabab}</p>}
        <div className="qator hujjat-havolalar">
          {!['chegirma_kutilmoqda', 'bekor'].includes(h) && (
            <button className="ikkinchi kichik" onClick={() => setChop('shartnoma')}>{t('Shartnoma')}</button>
          )}
          {z.tolovlar.length > 0 && h !== 'chegirma_kutilmoqda' && (
            <button className="ikkinchi kichik" onClick={() => setChop('kvitansiya')}>{t('Kvitansiya')}</button>
          )}
          {z.zaloglar.length > 0 && (
            <button className="ikkinchi kichik" onClick={() => setChop('dalolatnoma')}>{t('Garov dalolatnomasi')}</button>
          )}
        </div>
        {h === 'chegirma_kutilmoqda' && <p className="varaq-izoh">{t('Chegirma tasdiqlanmaguncha shartnoma chop etilmaydi.')}</p>}
      </section>
      <div className="karta-ong">
      {/* suzuvchi xabar: «Libos berildi» qaytarish formasini pastga surmasin */}
      <AmalToast xabar={xabar} onYop={() => setXabar({ turi: '', matn: '' })}>
        {xabar.turi === 'xato' && (
          <SmenaTugma kod={xabar.kod} onKassa={onKassa}
            onTayyor={() => setXabar({ turi: 'ok', matn: t("Smenaga qo'shildingiz. Amalni qayta bajaring."), n: Date.now() })} />
        )}
      </AmalToast>

      {h === 'chegirma_kutilmoqda' && z.chegirma_sorovi?.holat === 'kutilmoqda' && (
        <ChegirmaKutilmoqda z={z} bajar={bajar} />
      )}
      {kassirda && (((h === 'vaqtinchalik' || h === 'bron' || h === 'berildi' || h === 'qaytarildi') && z.qoldiq > 0) || (h === 'qaytarildi' && z.qarz > 0)) && (
        <p className="malumot">{t("To'lovni kassir qabul qiladi — mijozni kassaga yuboring (zakaz #{r}).", { r: z.raqam })}</p>
      )}
      {!kassirda && (h === 'vaqtinchalik' || h === 'bron') && z.qoldiq > 0 && (
        <TolovForma key={`tolov-${z.qoldiq}`} sarlavha={h === 'bron' ? t("Qoldiq to'lov") : t('Avans qabul qilish')} maks={z.qoldiq} foizlar={h !== 'bron'}
          onYuborish={(summa, usul, chek) => bajar(
            () => tolovQabul({ zakaz: z.id, tur: h === 'bron' ? 'qoldiq' : 'avans', summa, usul, chek }),
            t("To'lov qabul qilindi."))} />
      )}
      {!kassirda && (h === 'berildi' || h === 'qaytarildi') && z.qoldiq > 0 && (
        <TolovForma key={`qoldiq-${z.qoldiq}`} sarlavha={t("Qoldiq to'lov (o'tkazma kelmagan)")} maks={z.qoldiq}
          id={h === 'qaytarildi' && !(z.qarz > 0) ? 'asosiy-amal' : null}
          izoh={t("To'lov hisobdan chiqqani uchun {s} mijozdan qayta olinadi.", { s: som(z.qoldiq) })}
          onYuborish={(summa, usul, chek) => bajar(() => tolovQabul({ zakaz: z.id, tur: 'qoldiq', summa, usul, chek }), t("To'lov qabul qilindi."))} />
      )}
      {!kassirda && h === 'vaqtinchalik' && z.jami === 0 && (
        <button onClick={() => bajar(() => tolovQabul({ zakaz: z.id, tur: 'avans', summa: 0, usul: 'naqd' }), t('Bron tasdiqlandi.'))}>
          {t("Bronni tasdiqlash (to'liq chegirma — to'lov yo'q)")}
        </button>
      )}
      {h === 'bron' && z.qoldiq === 0 && <BerishForma soz={soz} pulsiz={kassirda} libosZalogi={z.libos_zalogi} olibKetish={z.olib_ketish}
        kutilayotgan={z.tolovlar.filter((x) => x.tasdiq === 'kutilmoqda').reduce((s, x) => s + x.summa, 0)}
        onYuborish={(zaloglar, erta) => bajar(() => berish(z.id, zaloglar, erta), t('Libos berildi.'))} />}
      {h === 'berildi' && kassirda && pulZalog > 0 && (
        <p className="malumot">{t('Pul garovni kassir qaytaradi — libos qaytarilishini kassir rasmiylashtiradi (zakaz #{r}).', { r: z.raqam })}</p>
      )}
      {h === 'berildi' && !(kassirda && pulZalog > 0) && <QaytarishForma pulsiz={kassirda} pulZalog={pulZalog} aksessuarlar={z.aksessuar_qatorlari} qaytarish={z.qaytarish} kechikishJarimasi={soz ? (soz.kechikish_jarimasi ? soz.kechikish_kunlik_summa : 0) : null} tillo={z.zaloglar.some((g) => g.turi === 'tillo')} onYuborish={(b) => bajar(() => qaytarish(z.id, b), qaytarishXabari)} />}
      {!kassirda && h === 'qaytarildi' && z.qarz > 0 && (
        <TolovForma key={`qarz-${z.qarz}`} sarlavha={t("Jarima qarzini to'lash")} maks={z.qarz}
          onYuborish={(summa, usul) => bajar(() => qarzTolash(z.id, summa, usul), t("Qarz to'landi."))} />
      )}
      {amallar.length === 1 && amallar[0]}
      {amallar.length > 1 && (
        <details className="boshqa-amallar">
          <summary className="havola-tugma">{t('Boshqa amallar')}</summary>
          {amallar}
        </details>
      )}
      </div>
      <section className="blok karta-tolovlar">
        {chekId && <ChekKorish id={chekId} onYop={() => setChekId(null)} />}
        <h3>{t("To'lovlar")}</h3>
        {tolovlar.length === 0 && z.zaloglar.length === 0 && <p className="malumot">{t("Hali to'lov yo'q.")}</p>}
        {tolovlar.map((x) => (
          <div key={x.id} className={`tolov-qator${x.tasdiq === 'kelmadi' ? ' kelmadi' : ''}`}>
            <span className="tolov-nom">
              <b>{serverNomi(x.tur_nomi)}</b>
              {/* A-30: qachon va kim — «07.11 14:30 · Naqd, Malika» */}
              <small><time dateTime={x.vaqt}>{qisqaVaqt(x.vaqt)}</time> · {serverNomi(x.usul_nomi)}, {x.xodim}</small>
              {x.tasdiq === 'kutilmoqda' && <small className="tolov-kutish">{t("Rahbar tasdig'i kutilmoqda")}</small>}
              {x.tasdiq === 'kelmadi' && <small className="qizil">{t('Kelmadi — hisobga olinmagan')}</small>}
            </span>
            <b className="tolov-summa">{['vozvrat'].includes(x.tur) ? '−' : ''}{som(x.summa)}</b>
            {x.chek && (rahbar || x.xodim_id === saqlangan.xodim()?.id) && (
              <button type="button" className="ikkinchi kichik" onClick={() => setChekId(x.id)}>{t('Chek')}</button>
            )}
            {rahbar && x.tuzatsa_boladi && <TolovTuzatish tolov={x} onYuborish={(tana) => bajar(() => tolovTuzat(x.id, tana), t("To'lov tuzatildi."))} />}
          </div>
        ))}
        {z.zaloglar.map((g) => (
          <div key={g.id} className="tolov-qator">
            <span className="tolov-nom"><b>{t('Garov {y}', { y: g.yorliq })}</b><small>{serverNomi(g.turi_nomi)}{g.tavsif ? `, ${g.tavsif}` : ''}</small></span>
            {/* jarimaga ushlangan qismi alohida: «1 000 000, qaytarildi» deyilsa, mijozga hammasi qaytgandek ko'rinardi */}
            <span className="tolov-summa zalog-holat">{g.ushlandi > 0
              ? (g.ushlandi >= g.summa ? t('{s}, jarimaga ushlandi', { s: som(g.summa) })
                : t('{a} qaytarildi, {b} jarimaga ushlandi', { a: som(g.summa - g.ushlandi), b: som(g.ushlandi) }))
              : <>{g.turi === 'pul' && g.summa ? `${som(g.summa)}, ` : ''}{serverNomi(g.holat_nomi).toLowerCase()}</>}</span>
          </div>
        ))}
        <button type="button" className="ikkinchi kichik" aria-expanded={tarixOchiq} onClick={tarixniAlmashtir}>
          {tarixOchiq ? t('Tarixni yopish') : t("O'zgarishlar tarixi")}
        </button>
        {tarixOchiq && (
          tarix === null ? <p className="malumot">{t('Yuklanmoqda…')}</p>
            : tarix.length === 0 ? <p className="malumot">{t("O'zgarish yo'q.")}</p>
              : (
                <ol className="tarix-royxat">
                  {tarix.map((x, i) => (
                    <li key={i}>
                      <small className="tarix-kim"><time dateTime={x.vaqt}>{qisqaVaqt(x.vaqt)}</time> · {x.xodim || t('Tizim')}</small>
                      <span><b>{x.nomi ? serverNomi(x.nomi) : TARIX_HARAKATLARI[x.harakat] || x.harakat}</b>{x.matn ? ` — ${x.matn}` : ''}</span>
                      {x.sabab && <small className="tarix-sabab">{t('Sabab:')} {x.sabab}</small>}
                    </li>
                  ))}
                </ol>
              )
        )}
      </section>
    </div>
  )
}

// Saqlangan zakazga aksessuar qo'shish yoki olib tashlash; narx va bandlik serverda qayta hisoblanadi.
function AksessuarForma({ z, bajar, narxXabari }) {
  const [bosh, setBosh] = useState([])
  const [tanlov, setTanlov] = useState('')
  const [usul, setUsul] = useState('naqd')  // C-07: olib tashlansa va to'langan jamidan oshsa — farq shu usulda qaytariladi
  const ortiqcha = (q) => z.tolangan > z.jami - q.narx
  const qatorlar = z.aksessuar_qatorlari
  useEffect(() => {
    // dona zakaz filialidan olinadi — ro'yxat ham o'sha filial bo'yicha (rahbar boshqa filial zakazini ochganda)
    // (746) aksessuar tez qo'shilib/olib tashlansa — eski javob (o'sha paytdagi bo'sh donalar) yangisining ustiga yozilmasin
    let bekor = false
    boshAksessuarlar(z.olib_ketish, z.qaytarish, z.filial).then((r) => { if (!bekor) setBosh(r) }).catch(() => {})
    return () => { bekor = true }
  }, [z.olib_ketish, z.qaytarish, z.filial, qatorlar.length])
  const id = tanlov || bosh[0]?.id
  return (
    <Amal sarlavha={t('Aksessuarlar ({n})', { n: qatorlar.length })}>
      {qatorlar.map((q) => (
        <div key={q.id} className="qator aks-qator">
          <span className="matn-ustun">{q.nomi} ({q.yorliq}) · {som(q.narx)}</span>
          <button className="ikkinchi kichik"
            onClick={() => bajar(() => zakazAksessuarOchir(z.id, q.id, ortiqcha(q) ? usul : undefined), narxXabari(t('Aksessuar olib tashlandi.')))}>{t('Olib tashlash')}</button>
        </div>
      ))}
      {qatorlar.some(ortiqcha) && <UsulTanlov usul={usul} onUsul={setUsul} yorliq={t("Ortiqcha to'lov qanday qaytariladi")} />}
      {bosh.length > 0 ? (
        <div className="qator">
          <select value={id} aria-label={t("Qo'shiladigan aksessuar")} onChange={(e) => setTanlov(e.target.value)}>
            {bosh.map((a) => <option key={a.id} value={a.id}>{a.nomi} · {som(a.ijara_narxi)} · {t("bo'sh {n}", { n: a.bosh_soni })}</option>)}
          </select>
          <button className="ikkinchi" onClick={() => bajar(() => zakazAksessuarQosh(z.id, Number(id)), narxXabari(t("Aksessuar qo'shildi.")))}>{t("Qo'shish")}</button>
        </div>
      ) : <p className="malumot">{t("Bu sanalarga bo'sh aksessuar yo'q.")}</p>}
    </Amal>
  )
}

// Salonchi xizmati (makiyaj va boshqa; 346): libos narxi o'zgarmaydi, xizmat alohida qo'shiladi. Narxni faqat rahbar o'zgartiradi
function XizmatForma({ z, bajar, narxXabari }) {
  const rahbar = saqlangan.xodim()?.rol === 'rahbar'
  const [turlar, setTurlar] = useState([])
  const [salonchilarRoyxat, setSalonchilarRoyxat] = useState([])
  const [tur, setTur] = useState('')
  const [salonchi, setSalonchi] = useState(z.salonchi?.id ? String(z.salonchi.id) : '')
  const [narx, setNarx] = useState('')
  const [tahrir, setTahrir] = useState(null)  // { id, narx }
  const [usul, setUsul] = useState('naqd')
  const qatorlar = z.salonchi_xizmatlari || []
  const ortiqcha = (q) => z.tolangan > z.jami - q.narx
  useEffect(() => { xizmatTurlari().then(setTurlar).catch(() => {}); salonchilar().then(setSalonchilarRoyxat).catch(() => {}) }, [qatorlar.length])
  const tanlangan = turlar.find((x) => String(x.id) === String(tur)) || turlar[0]
  if (!turlar.length && !qatorlar.length) return null
  return (
    <Amal sarlavha={t('Salonchi xizmati ({n})', { n: qatorlar.length })}>
      {qatorlar.map((q) => (
        <div key={q.id} className="qator aks-qator">
          <span className="matn-ustun">{q.nomi}{q.salonchi ? ` — ${q.salonchi}` : ''} · {som(q.narx)}</span>
          {rahbar && <button className="ikkinchi kichik" onClick={() => setTahrir(tahrir?.id === q.id ? null : { id: q.id, narx: String(q.narx) })}>{t('Narxi')}</button>}
          <button className="ikkinchi kichik"
            onClick={() => bajar(() => zakazXizmatOchir(z.id, q.id, ortiqcha(q) ? usul : undefined), narxXabari(t('Xizmat olib tashlandi.')))}>{t('Olib tashlash')}</button>
          {tahrir?.id === q.id && (
            <div className="qator xizmat-narx-tahrir">
              <SummaInput value={tahrir.narx} aria-label={t('Xizmat narxi')} onChange={(e) => setTahrir({ ...tahrir, narx: e.target.value })} />
              {/* (748) bo'sh maydon 0 so'm bo'lib saqlanmasin (to'langan bo'lsa pul qaytarilardi) — 0 kerak bo'lsa, 0 yoziladi */}
              <button className="ikkinchi" disabled={tahrir.narx === ''} onClick={() => bajar(() => zakazXizmatOzgartir(z.id, q.id, { narx: Number(tahrir.narx) || 0, ...(Number(tahrir.narx) < q.narx && z.tolangan > z.jami - (q.narx - (Number(tahrir.narx) || 0)) ? { usul } : {}) }), narxXabari(t('Xizmat narxi saqlandi.')))
                .then((ok) => ok && setTahrir(null))}>{t('Saqlash')}</button>
            </div>
          )}
        </div>
      ))}
      {(qatorlar.some(ortiqcha) || tahrir) && <UsulTanlov usul={usul} onUsul={setUsul} yorliq={t("Ortiqcha to'lov qanday qaytariladi")} />}
      {turlar.length > 0 ? (
        <>
          <div className="qator">
            <select value={tanlangan?.id ?? ''} aria-label={t("Qo'shiladigan xizmat")} onChange={(e) => { setTur(e.target.value); setNarx('') }}>
              {turlar.map((x) => <option key={x.id} value={x.id}>{x.nomi} · {som(x.narx)}</option>)}
            </select>
            <select value={salonchi} aria-label={t('Salonchi')} onChange={(e) => setSalonchi(e.target.value)}>
              <option value="">{t('Salonchi belgilanmagan')}</option>
              {salonchilarRoyxat.map((s) => <option key={s.id} value={s.id}>{s.ism}</option>)}
            </select>
          </div>
          <div className="qator">
            {rahbar && <SummaInput value={narx} placeholder={tanlangan ? String(tanlangan.narx) : ''} aria-label={t('Xizmat narxi')} onChange={(e) => setNarx(e.target.value)} />}
            <button className="ikkinchi" disabled={!tanlangan}
              onClick={() => bajar(() => zakazXizmatQosh(z.id, { tur: tanlangan.id, ...(salonchi ? { salonchi: Number(salonchi) } : {}), ...(rahbar && narx !== '' ? { narx: Number(narx) } : {}) }), narxXabari(t("Xizmat qo'shildi.")))}>{t("Qo'shish")}</button>
          </div>
        </>
      ) : <p className="malumot">{t("Xizmat turlari hali kiritilmagan: Salonchilar sahifasidan rahbar qo'shadi.")}</p>}
    </Amal>
  )
}

// FT-17.2: zakazdagi libosni shu sanalarga bo'sh boshqa libosga almashtirish; narx farqi serverda hisoblanadi.
function LibosAlmashtirishForma({ z, bajar, narxXabari }) {
  const [bosh, setBosh] = useState(null)
  const [eski, setEski] = useState('')
  const [yangi, setYangi] = useState('')
  const [sabab, setSabab] = useState('')
  const [xato, setXato] = useState('')
  const qatorlar = z.libos_qatorlari || []
  const och = (e) => {
    if (!e.target.open || bosh) return
    // almashtiriladigan libos zakaz filialida bo'lishi shart (server boshqasini rad etadi) — ro'yxat ham o'sha filialdan
    boshLiboslar(z.olib_ketish, z.qaytarish, false, '', z.filial).then(setBosh).catch((x) => setXato(xatoMatni(x)))
  }
  const mavjud = (bosh || []).filter((l) => !l.band && !l.qulflangan && !qatorlar.some((q) => q.id === l.id))
  const eskiId = eski || qatorlar[0]?.id
  const eskiNarx = qatorlar.find((q) => String(q.id) === String(eskiId))?.narx || 0
  const yangiL = mavjud.find((l) => String(l.id) === String(yangi))
  const [usul, setUsul] = useState('naqd')  // C-07: arzonroq libos va to'langan summa yangi jamidan oshsa — farq qaytariladi
  const farq = (l) => l.ijara_narxi - eskiNarx
  // almashtirishda zakazdagi chegirma va promokod olib tashlanadi (egasi, 2026-12-06) — yangi jami chegirmasiz narxdan
  const chegirma = z.chegirma || 0
  const yangiJami = (l) => z.jami + chegirma + farq(l)
  const qaytadi = yangiL ? Math.max(0, z.tolangan - yangiJami(yangiL)) : 0
  return (
    <details className="blok amal" onToggle={och}>
      <summary>{t('Libosni almashtirish')}</summary>
      <div className="stack">
        {xato && <p className="xato">{xato}</p>}
        <label>{t('Qaysi libos')}
          <select value={eskiId} onChange={(e) => setEski(e.target.value)}>
            {qatorlar.map((q) => <option key={q.id} value={q.id}>{q.artikul} {q.nomi} · {som(q.narx)}</option>)}
          </select>
        </label>
        {bosh && mavjud.length === 0 && <p className="malumot">{t("Bu sanalarga bo'sh boshqa libos yo'q.")}</p>}
        {mavjud.length > 0 && (
          <label>{t('Yangi libos')}
            <select value={yangi} onChange={(e) => setYangi(e.target.value)}>
              <option value="">{t('Tanlang')}</option>
              {mavjud.map((l) => (
                <option key={l.id} value={l.id}>
                  {l.artikul} {l.nomi}{l.olcham ? ` · ${l.olcham}` : ''} · {som(l.ijara_narxi)}{farq(l) ? ` (${farq(l) > 0 ? '+' : '−'}${som(Math.abs(farq(l)))})` : ''}
                </option>
              ))}
            </select>
          </label>
        )}
        {yangiL && <p className="malumot">{t('Jami {a} → {b}', { a: som(z.jami), b: som(yangiJami(yangiL)) })}{qaytadi > 0 ? `; ${t('mijozga {s} qaytariladi', { s: som(qaytadi) })}` : ''}.</p>}
        {chegirma > 0 && <p className="ogohlantirish">{t("Chegirma (−{s}) olib tashlanadi — kerak bo'lsa almashtirgandan keyin qayta kiritasiz.", { s: som(chegirma) })}</p>}
        {z.holat === 'chegirma_kutilmoqda' && <p className="ogohlantirish">{t("Kutilayotgan chegirma so'rovi bekor bo'ladi — kerak bo'lsa qayta so'raysiz.")}</p>}
        {qaytadi > 0 && <UsulTanlov usul={usul} onUsul={setUsul} yorliq={t('Farq qanday qaytariladi')} />}
        <label>{t('Sabab')}<input value={sabab} maxLength={300} onChange={(e) => setSabab(e.target.value)} /></label>
        <button className="ikkinchi" disabled={!eskiId || !yangi}
          onClick={() => bajar(() => libosAlmashtirish(z.id, { eski: Number(eskiId), yangi: Number(yangi), sabab, ...(qaytadi > 0 ? { usul } : {}) }), narxXabari(t('Libos almashtirildi.')))
            .then((ok) => { if (ok) { setYangi(''); setEski(''); setSabab(''); setBosh(null) } })}>{t('Almashtirish')}</button>
      </div>
    </details>
  )
}

// Saqlangan zakazga salonchini belgilash yoki olib tashlash (FT-6.3).
function SalonchiTanlash({ z, bajar }) {
  const [royxat, setRoyxat] = useState(null)
  const [tanlov, setTanlov] = useState(z.salonchi?.id || '')
  const och = (e) => e.target.open && !royxat && salonchilar().then(setRoyxat).catch(() => setRoyxat([]))
  return (
    <details className="blok amal" onToggle={och}>
      <summary>{t('Salonchi')}{z.salonchi ? `: ${z.salonchi.ism}` : ''}</summary>
      <div className="stack">
        {royxat && royxat.length === 0 && !z.salonchi && <p className="malumot">{t("Salonchi yo'q — «Mijozlar» → «Salonchilar» bo'limida qo'shing.")}</p>}
        <select value={tanlov} onChange={(e) => setTanlov(e.target.value)} aria-label={t('Salonchi')}>
          <option value="">{t('Salonchisiz')}</option>
          {z.salonchi && !(royxat || []).some((s) => s.id === z.salonchi.id) && <option value={z.salonchi.id}>{z.salonchi.ism}</option>}
          {(royxat || []).map((s) => <option key={s.id} value={s.id}>{s.ism}{s.salon_nomi ? ` · ${s.salon_nomi}` : ''}</option>)}
        </select>
        <button className="ikkinchi" disabled={String(tanlov) === String(z.salonchi?.id || '')}
          onClick={() => bajar(() => zakazSalonchi(z.id, tanlov ? Number(tanlov) : null), tanlov ? t('Salonchi belgilandi.') : t('Salonchi olib tashlandi.'))}>{t('Saqlash')}</button>
      </div>
    </details>
  )
}

// Keng ekranda asosiy amal o'ng panelda ochiq turadi (katta tugma yashirin — ichki.css dagi 700px bilan bir xil);
// telefonda tugma shu blokka olib boradi. Ekran burilib kengaysa blok ochiladi, aks holda tugmasiz yopiq qolardi.
const KENG = '(min-width: 700px)'

function Amal({ sarlavha, children, id }) {
  const ref = useRef(null)
  useEffect(() => {
    if (id !== 'asosiy-amal' || !window.matchMedia) return undefined
    const mq = window.matchMedia(KENG)
    const och = () => { if (mq.matches && ref.current) ref.current.open = true }
    och()
    mq.addEventListener?.('change', och)
    return () => mq.removeEventListener?.('change', och)
  }, [id])
  return (
    <details className="blok amal" id={id} ref={ref}>
      <summary>{sarlavha}</summary>
      <div className="stack">{children}</div>
    </details>
  )
}

// To'lov formasi (A-12): summa standart — to'liq qoldiq (bir bosishda qabul), «To'liq / 50% / 30%», usul — tugmalar.
// Click/Payme havolasi bloki olib tashlandi (A-36): bu usullar 2026-11-01 dan tanlovda yo'q edi.
function TolovForma({ sarlavha, maks, onYuborish, usulsiz, foizlar, id = 'asosiy-amal', izoh }) {
  const [summa, setSumma] = useState(String(maks))
  const [usul, setUsul] = useState('naqd')
  const [chek, setChek] = useState(null)
  const n = Number(summa)
  const chekKerak = usul === 'otkazma' && !chek
  return (
    <Amal sarlavha={sarlavha} id={id || undefined}>
      {izoh && <p className="ogohlantirish">{izoh}</p>}
      <TolovTanlov maks={maks} summa={summa} onSumma={setSumma} usul={usul} onUsul={setUsul} usulsiz={usulsiz} foizlar={foizlar} />
      {usul === 'otkazma' && <ChekMaydoni chek={chek} onChek={setChek} />}
      <button disabled={!(n > 0) || n > maks || chekKerak} onClick={() => onYuborish(n, usul, usul === 'otkazma' ? chek : undefined)}>
        {t('Qabul qilish')}
      </button>
    </Amal>
  )
}

// FT-21.5: sotuvchi kodni kiritadi — tizim darhol qo'llaydi yoki sababini ko'rsatadi.
function PromokodForma({ z, bajar }) {
  const [kod, setKod] = useState('')
  if (z.promokod) {
    return (
      <Amal sarlavha={t('Promokod: {k}', { k: z.promokod })}>
        <p className="malumot">{t('Chegirma: {s}', { s: som(z.promokod_chegirma) })}</p>
        <button className="ikkinchi" onClick={() => bajar(() => promokodOlibTashla(z.id), t('Promokod olib tashlandi.'))}>{t('Olib tashlash')}</button>
      </Amal>
    )
  }
  return (
    <Amal sarlavha={t('Promokod')}>
      <label>{t('Kod')}
        <input value={kod} maxLength={30} autoCapitalize="characters" onChange={(e) => setKod(e.target.value.toUpperCase())} />
      </label>
      <button disabled={!kod.trim()}
        onClick={() => bajar(() => promokodQolla(z.id, kod), t('Promokod qabul qilindi.')).then((ok) => ok && setKod(''))}>
        {t("Qo'llash")}
      </button>
    </Amal>
  )
}

// C-06/C-15: chegirmani olib tashlash va so'rovni qaytarib olish — `DELETE /api/zakazlar/<id>/chegirma/` (D3).
// Olib tashlanadi faqat tayyor chegirma (rahbar tasdiqlagani bu yo'l bilan olinmaydi) va avans olinguncha
const CHEGIRMA_OLIB_TASHLASH = true

// C-06: chegirma so'rovi kutilayotganda — nima va qancha so'ralgani, kim so'ragani; so'rovni qaytarib olish (avans olish uchun)
function ChegirmaKutilmoqda({ z, bajar }) {
  const c = z.chegirma_sorovi
  const [surov, setSurov] = useState(false)
  const miqdor = chegirmaMiqdori(z, c)
  const vaqt = new Date(c.yaratilgan)
  const soat = `${String(vaqt.getHours()).padStart(2, '0')}:${String(vaqt.getMinutes()).padStart(2, '0')}`
  return (
    <section className="blok chegirma-kutilmoqda" aria-label={t("Chegirma so'rovi")}>
      <p><b>{c.sotuvchi || t('Sotuvchi')}</b> {t("{soat} da {m} chegirma so'radi — {nom}. Rahbar qarori kutilmoqda.", { soat, m: c.foiz != null ? `${Number(c.foiz)}% (${som(miqdor)})` : som(miqdor), nom: serverNomi(c.nomi).toLowerCase() })}</p>
      <p className="malumot">{t('Tasdiqlansa yangi jami {s}. Qaror kelguncha avans olinmaydi.', { s: som(z.asosiy_narx + z.ustama - (z.promokod_chegirma || 0) - miqdor) })}</p>
      {CHEGIRMA_OLIB_TASHLASH && <button type="button" className="ikkinchi kichik" onClick={() => setSurov(true)}>{t("So'rovni qaytarib olish")}</button>}
      {surov && (
        <Tasdiq sarlavha={t("So'rov qaytarib olinsinmi?")} tugma={t('Ha, qaytarib olish')} xavfli={false}
          matn={t("Zakaz chegirmasiz narxda ({s}) davom etadi — avans qabul qilish mumkin bo'ladi.", { s: som(z.jami) })}
          onYop={() => setSurov(false)} onTasdiq={() => { setSurov(false); bajar(() => chegirmaOlibTashla(z.id), t("So'rov qaytarib olindi.")) }} />
      )}
    </section>
  )
}

// C-15: tayyor chegirma tugmasida summa, qo'llashdan oldin tasdiq; qo'llangach forma o'rnida — qaysi chegirma va «Olib tashlash»
function ChegirmaForma({ zakazId, z, bajar }) {
  const [tayyor, setTayyor] = useState([])
  const [foiz, setFoiz] = useState('')
  const [tur, setTur] = useState('foiz')
  const [tanlangan, setTanlangan] = useState(null)  // tasdiq kutayotgan tayyor chegirma
  const [olibSurov, setOlibSurov] = useState(false)
  // chegirma ustama qo'shilgan summadan hisoblanadi (FT-4.3); promokod chegirmasi saqlanadi
  const asos = z.asosiy_narx + z.ustama - (z.promokod_chegirma || 0)
  const miqdor = chegirmaMiqdori(z, tur === 'foiz' ? { foiz: Number(foiz || 0) } : { summa: Number(foiz || 0) })
  const [sabab, setSabab] = useState('doimiy_mijoz')
  // rahbarning o'zi bergan chegirma darhol qo'llanadi — o'zidan so'rab, o'zi tasdiqlashi shart emas (egasi, 2026-12-05)
  const rahbar = saqlangan.xodim()?.rol === 'rahbar'
  // to'lov olingan zakaz (libosi almashgan bron): tasdiq kutish holati yo'q — boshqa chegirmani faqat rahbar kiritadi
  const tolovli = z.holat === 'bron'
  useEffect(() => { tayyorChegirmalar().then(setTayyor).catch(() => {}) }, [])
  const bor = z.chegirma - (z.promokod_chegirma || 0)
  if (bor > 0) {
    const c = z.chegirma_sorovi
    const olinadi = CHEGIRMA_OLIB_TASHLASH && c?.holat === 'tayyor'
    return (
      <Amal sarlavha={t('Chegirma: −{s}', { s: som(bor) })}>
        <p className="malumot">{c?.nomi ? `«${serverNomi(c.nomi)}», ` : ''}−{som(bor)}{c?.holat === 'tasdiqlandi' && c.rahbar ? `, ${t('tasdiqladi: {kim}', { kim: c.rahbar })}` : ''}.{olinadi ? ` ${tolovli ? t('Olib tashlash mumkin.') : t('Avans olinguncha olib tashlash mumkin.')}` : ''}</p>
        {olinadi && <button type="button" className="ikkinchi" onClick={() => setOlibSurov(true)}>{t('Olib tashlash')}</button>}
        {olibSurov && (
          <Tasdiq sarlavha={t('Chegirma olib tashlansinmi?')} tugma={t('Ha, olib tashlash')}
            matn={`${t('Jami {a} → {b}', { a: som(z.jami), b: som(z.jami + bor) })}.`}
            onYop={() => setOlibSurov(false)}
            onTasdiq={() => { setOlibSurov(false); bajar(() => chegirmaOlibTashla(zakazId), t('Chegirma olib tashlandi. Yangi jami {s}.', { s: som(z.jami + bor) })) }} />
        )}
      </Amal>
    )
  }
  const tMiqdor = (x) => chegirmaMiqdori(z, x)
  return (
    <Amal sarlavha={t('Chegirma')}>
      {tolovli && <p className="malumot">{t("Libos almashtirilganda chegirma olib tashlangan — kerak bo'lsa qayta kiriting.")}</p>}
      {tayyor.map((x) => (
        <button key={x.id} type="button" className="ikkinchi" onClick={() => setTanlangan(x)}>
          {serverNomi(x.nomi)}: −{som(tMiqdor(x))}
        </button>
      ))}
      {tanlangan && (
        <Tasdiq sarlavha={t("«{nom}» qo'llansinmi?", { nom: serverNomi(tanlangan.nomi) })} tugma={t("Ha, qo'llash")} xavfli={false}
          matn={t("Chegirma {c}: jami {a} → {b}. Rahbar tasdig'i kerak emas.", { c: som(tMiqdor(tanlangan)), a: som(z.jami), b: som(asos - tMiqdor(tanlangan)) })}
          onYop={() => setTanlangan(null)}
          onTasdiq={() => {
            const x = tanlangan
            setTanlangan(null)
            bajar(() => chegirmaSora(zakazId, { tayyor: x.id }), t("Chegirma qo'llandi: −{c}. Yangi jami {s}.", { c: som(tMiqdor(x)), s: som(asos - tMiqdor(x)) }))
          }} />
      )}
      {tolovli && !rahbar && <p className="malumot">{t("Boshqa chegirmani to'lov olingan zakazga rahbar o'z profilidan kiritadi.")}</p>}
      {(!tolovli || rahbar) && (<>
      <div className="segment">
        <button type="button" className={tur === 'foiz' ? '' : 'ikkinchi'} onClick={() => { setTur('foiz'); setFoiz('') }}>{t('Foizda')}</button>
        <button type="button" className={tur === 'summa' ? '' : 'ikkinchi'} onClick={() => { setTur('summa'); setFoiz('') }}>{t('Summada')}</button>
      </div>
      <label>{tur === 'foiz' ? t('Boshqa chegirma, %') : t("Boshqa chegirma, so'm")}
        {tur === 'foiz'
          ? <input type="number" min="1" max="100" value={foiz} onChange={(e) => setFoiz(e.target.value)} />
          : <SummaInput value={foiz} onChange={(e) => setFoiz(e.target.value)} />}
      </label>
      {Number(foiz) > 0 && (
        <p className="malumot">{t('Chegirma: {s}', { s: som(miqdor) })} · {t('yangi jami:')} <b>{som(asos - miqdor)}</b>{rahbar ? '' : ` ${t('(rahbar tasdiqlasa)')}`}</p>
      )}
      <label>{t('Sabab')}
        <select value={sabab} onChange={(e) => setSabab(e.target.value)}>
          <option value="doimiy_mijoz">{t('Doimiy mijoz')}</option>
          <option value="nuqson">{t('Libosda kichik nuqson')}</option>
          <option value="boshqa">{t('Boshqa')}</option>
        </select>
      </label>
      <button disabled={!(Number(foiz) > 0)}
        onClick={() => bajar(() => chegirmaSora(zakazId, tur === 'foiz' ? { foiz, sabab } : { summa: Number(foiz), sabab }),
          rahbar ? t("Chegirma qo'llandi: −{c}. Yangi jami {s}.", { c: som(miqdor), s: som(asos - miqdor) }) : t("Rahbar tasdig'iga yuborildi."))}>
        {rahbar ? t("Chegirmani qo'llash") : t("Rahbardan so'rash")}
      </button>
      </>)}
    </Amal>
  )
}

// Rahbar xato yozilgan to'lovni tuzatadi (naqd «Terminal» deb yoki summa xato) — faqat smena ochiq paytda
function TolovTuzatish({ tolov, onYuborish }) {
  const [usul, setUsul] = useState(tolov.usul)
  const [summa, setSumma] = useState(String(tolov.summa))
  const [sabab, setSabab] = useState('')
  const ozgardi = usul !== tolov.usul || Number(summa) !== tolov.summa
  return (
    <details className="tolov-tuzatish">
      <summary className="havola-tugma">{t('Tuzatish')}</summary>
      <div className="stack">
        <label>{t("To'lov usuli")}
          <select value={usul} onChange={(e) => setUsul(e.target.value)}>
            <option value="naqd">{t('Naqd')}</option><option value="karta">{t('Terminal')}</option><option value="otkazma">{t("O'tkazma")}</option>
          </select>
        </label>
        <label>{t('Summa')}<SummaInput value={summa} onChange={(e) => setSumma(e.target.value)} /></label>
        <label>{t('Sabab')}<input value={sabab} maxLength={200} placeholder={t('masalan: naqd edi, terminal deb yozilgan')} onChange={(e) => setSabab(e.target.value)} /></label>
        <button className="kichik" disabled={!ozgardi || !sabab.trim() || !(Number(summa) > 0)}
          onClick={() => onYuborish({ usul, summa: Number(summa), sabab })}>{t('Tuzatishni saqlash')}</button>
      </div>
    </details>
  )
}

// C-18: avval forma tekshiruvi (to'ldirilmaguncha tugma o'chiq, sababi ostida), keyin erta berish tasdig'i.
// C-03(4): rahbar tasdig'ini kutayotgan o'tkazma bo'lsa — ogohlantirish (pul kelmasa qoldiq qayta olinadi)
function BerishForma({ onYuborish, soz, libosZalogi, olibKetish, pulsiz, kutilayotgan = 0 }) {
  const TURLAR = [['pul', t('Pul'), 'zalog_pul'], ['hujjat', t('Hujjat'), 'zalog_hujjat'], ['tillo', t('Tillo buyum'), 'zalog_tillo']]
    .filter(([tur, , k]) => (!soz || soz[k]) && !(pulsiz && tur === 'pul'))  // admin panelda yoqilgan turlar (FT-7.1); kassir rejimida sotuvchi pul olmaydi
  const [tanlov, setTuri] = useState('')
  const turi = TURLAR.some(([tur]) => tur === tanlov) ? tanlov : TURLAR[0]?.[0]
  const [f, setF] = useState({})
  const [surov, setSurov] = useState(false)  // olib ketish sanasidan oldin berish tasdig'i
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })
  const ertaMi = () => Boolean(olibKetish) && olibKetish > new Date().toLocaleDateString('sv-SE')  // YYYY-MM-DD, mahalliy sana
  const pulSumma = f.summa ?? (libosZalogi ? String(libosZalogi) : '')  // standart — libos(lar)ning garov summasi
  const zalog = turi === 'pul'
    ? { turi, summa: Number(pulSumma || 0) }
    : turi === 'hujjat'
      ? { turi, hujjat_turi: f.hujjat_turi, hujjat_raqami: f.hujjat_raqami }
      : { turi, tavsif: f.tavsif, ogirlik_gr: f.ogirlik_gr, summa: Number(f.summa || 0) }
  // backend (rental.libos_berish) talablari bilan bir xil
  const yetmaydi = turi === 'pul' ? [!(Number(pulSumma) > 0) && t('garov summasi')]
    : turi === 'hujjat' ? [!f.hujjat_turi?.trim() && t('hujjat turi'), !f.hujjat_raqami?.trim() && t('hujjat raqami')]
      : [!f.tavsif?.trim() && t('tavsif'), !(Number(f.ogirlik_gr) > 0) && t("og'irligi")]
  const kerak = yetmaydi.filter(Boolean)
  return (
    <Amal sarlavha={t('Libosni berish (garov)')} id="asosiy-amal">
      {kutilayotgan > 0 && <p className="ogohlantirish">{t("{s} o'tkazma rahbar tasdig'ini kutmoqda — rahbar «Keldi» deb belgilagach libos beriladi.", { s: som(kutilayotgan) })}</p>}
      <label>{t('Garov turi')}
        <select value={turi} onChange={(e) => { setTuri(e.target.value); setF({}) }}>
          {TURLAR.map(([tur, nom]) => <option key={tur} value={tur}>{nom}</option>)}
        </select>
      </label>
      {turi === 'pul' && <label>{t('Garov summasi')} *<SummaInput value={pulSumma} onChange={set('summa')} /></label>}
      {turi === 'hujjat' && (<>
        <label>{t('Hujjat turi')} *<input placeholder={t('pasport')} maxLength={50} value={f.hujjat_turi || ''} onChange={set('hujjat_turi')} /></label>
        <label>{t('Raqami')} *<input maxLength={50} value={f.hujjat_raqami || ''} onChange={set('hujjat_raqami')} /></label>
      </>)}
      {turi === 'tillo' && (<>
        <label>{t('Tavsif')} *<input placeholder={t('uzuk')} maxLength={300} value={f.tavsif || ''} onChange={set('tavsif')} /></label>
        <label>{t("Og'irligi, g")} *<input type="number" step="0.01" value={f.ogirlik_gr || ''} onChange={set('ogirlik_gr')} /></label>
        <label>{t('Taxminiy qiymat')}<SummaInput onChange={set('summa')} /></label>
      </>)}
      {/* Foydalanuvchi qarori 2026-11-10: pul kelgani tasdiqlanmaguncha libos berilmaydi (backend ham rad etadi) */}
      <button disabled={kerak.length > 0 || kutilayotgan > 0} onClick={() => (ertaMi() ? setSurov(true) : onYuborish([zalog], false))}>{t('Garovni qabul qilib berish')}</button>
      {kerak.length > 0 && <p className="malumot tugma-sabab">{t("To'ldiring: {nima}", { nima: kerak.join(', ') })}.</p>}
      {kerak.length === 0 && kutilayotgan > 0 && <p className="malumot tugma-sabab">{t("O'tkazma tasdiqlanmaguncha libos berilmaydi.")}</p>}
      {surov && (
        <Tasdiq sarlavha={t('Libos oldinroq beriladimi?')} tugma={t('Ha, hozir berish')} xavfli={false}
          matn={t("Olib ketish sanasi {sana} — hali kelmagan. Libos hozir berilsa, bron bugundan boshlanadi (shu kunlarda libos boshqa zakazda band bo'lsa, berib bo'lmaydi).", { sana: sanaMatni(olibKetish) })}
          onYop={() => setSurov(false)} onTasdiq={() => { setSurov(false); onYuborish([zalog], true) }} />
      )}
    </Amal>
  )
}

// C-19, C-20, C-10: qaytarish — garovdan ushlanadigan, mijozga qaytadigan va qo'shimcha to'lanadigan summa jonli;
// qo'shimchani mijoz hozir to'lasa — belgi va usul; «aksessuar yo'q» — qaysi dona yo'qligi; yirtiq/dog' — libos ta'mirga
function QaytarishForma({ onYuborish, tillo, qaytarish, kechikishJarimasi, pulsiz, pulZalog = 0, aksessuarlar = [] }) {
  const [f, setF] = useState({ tekshiruv: 'butun' })
  const [usul, setUsul] = useState('naqd')
  const [tolandi, setTolandi] = useState(false)
  const [yoqolgan, setYoqolgan] = useState([])
  const [bugun] = useState(() => new Date().toLocaleDateString('sv-SE'))  // YYYY-MM-DD, mahalliy sana
  // Kechikkan qaytarish: jarima avtomatik hisoblanishi yoki o'chirilgani (jim nol jarima bo'lmasin)
  const kechikkan = qaytarish && qaytarish < bugun ? Math.round((new Date(bugun) - new Date(qaytarish)) / 86400000) : 0
  const kechJarima = kechikkan > 0 && kechikishJarimasi > 0 ? kechikkan * kechikishJarimasi : 0
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })
  // backend (rental.libos_qaytarish) hisobi: jarima avval pul garovidan ushlanadi, ortig'i — qo'shimcha to'lov yoki qarz
  const jarimaJami = Number(f.jarima || 0) + kechJarima
  const ushlanadi = Math.min(jarimaJami, pulZalog)
  const qoshimcha = jarimaJami - ushlanadi
  const mijozga = pulZalog - ushlanadi
  const aksYoq = f.tekshiruv === 'aksessuar_yoq'
  const body = {
    tekshiruv: f.tekshiruv, jarima: Number(f.jarima || 0), jarima_tolandi: tolandi && !pulsiz ? qoshimcha : 0,
    ...(tolandi && qoshimcha > 0 ? { usul } : {}),
    ...(aksYoq ? { yoqolgan_donalar: yoqolgan } : {}),
    ...(f.tortilgan_gr ? { tortilgan_gr: f.tortilgan_gr } : {}),
    izoh: f.izoh || '',
  }
  return (
    <Amal sarlavha={t('Qaytarish')} id="asosiy-amal">
      {/* A-16: kassadan pul chiqadigan joy — qancha qaytishi oldindan ko'rinadi */}
      {pulZalog > 0 && !pulsiz && jarimaJami === 0 && (
        <p className="zalog-qaytadi">{t('Pul garov')} <b>{som(pulZalog)}</b> — {t('mijozga qaytariladi.')}</p>
      )}
      {kechikkan > 0 && kechikishJarimasi > 0 && (
        <p className="malumot">{t('Kechikish: {k} · avtomatik jarima {j} ({s} × {n}).', { k: tn(kechikkan, '{n} kun'), j: som(kechJarima), s: som(kechikishJarimasi), n: kechikkan })}</p>
      )}
      {kechikkan > 0 && kechikishJarimasi === 0 && (
        <p className="ogohlantirish">
          {tn(kechikkan, "Mijoz {n} kun kechikdi, lekin kechikish jarimasi o'chirilgan — jarima hisoblanmaydi.")}{' '}
          {t("Kerak bo'lsa pastdagi «Jarima» maydoniga qo'lda kiriting yoki Sozlama → Kechikish jarimasi bo'limida yoqing.")}
        </p>
      )}
      <label>{t('Holat tekshiruvi')}
        <select value={f.tekshiruv} onChange={(e) => { set('tekshiruv')(e); setYoqolgan([]) }}>
          <option value="butun">{t('Butun')}</option><option value="dog">{t("Dog'")}</option>
          <option value="yirtiq">{t('Yirtiq')}</option><option value="aksessuar_yoq">{t("Aksessuar yo'q")}</option>
        </select>
      </label>
      {(f.tekshiruv === 'yirtiq' || f.tekshiruv === 'dog') && (
        <p className="malumot">{t("Libos «ta'mirda» holatiga o'tadi — ta'mirlanmaguncha ijaraga chiqmaydi.")}</p>
      )}
      {aksYoq && aksessuarlar.length > 0 && (
        <fieldset className="yoqolgan-donalar">
          <legend>{t('Qaysi aksessuar qaytmadi?')}</legend>
          {aksessuarlar.map((a) => (
            <label key={a.dona_id} className="belgi-qator">
              <input type="checkbox" checked={yoqolgan.includes(a.dona_id)}
                onChange={(e) => setYoqolgan(e.target.checked ? [...yoqolgan, a.dona_id] : yoqolgan.filter((x) => x !== a.dona_id))} />
              {a.nomi} ({a.yorliq})
            </label>
          ))}
        </fieldset>
      )}
      <label>{t('Jarima')}<SummaInput onChange={set('jarima')} /><Info nom={t('Jarima')}>{t("Libosga yetgan zarar uchun summa: dog', yirtiq, yo'qolgan aksessuar. Avval pul garovidan ushlanadi; zalog yetmasa, qolgani mijoz qarzi bo'ladi. Kechikish jarimasi (yoqilgan bo'lsa) bunga o'zi qo'shiladi.")}</Info></label>
      {jarimaJami > 0 && (
        <dl className="qaytarish-hisob" aria-live="polite">
          {pulZalog > 0 && <div><dt>{t('Garovdan ushlanadi')}</dt><dd>{som(ushlanadi)}</dd></div>}
          {pulZalog > 0 && !pulsiz && <div><dt>{t('Mijozga qaytariladi')}</dt><dd>{som(mijozga)}</dd></div>}
          {qoshimcha > 0 && <div className="qarz"><dt>{t("Mijoz qo'shimcha to'laydi")}</dt><dd>{som(qoshimcha)}</dd></div>}
        </dl>
      )}
      {qoshimcha > 0 && !pulsiz && (
        <>
          <label className="belgi-qator">
            <input type="checkbox" checked={tolandi} onChange={(e) => setTolandi(e.target.checked)} />
            {t("{s} hozir to'landi", { s: som(qoshimcha) })}
          </label>
          {tolandi ? <UsulTanlov usul={usul} onUsul={setUsul} yorliq={t("Jarima to'lov usuli")} />
            : <p className="malumot">{t("Belgilanmasa, {s} mijoz qarzi bo'lib qoladi.", { s: som(qoshimcha) })}</p>}
        </>
      )}
      {tillo && <label>{t('Tillo qayta tortildi, g')}<input type="number" step="0.01" onChange={set('tortilgan_gr')} /><Info nom={t("Tillo og'irligi")}>{t("Garovga olingan tillo buyumni qaytarishdan oldin qayta torting. Berilgandagi og'irlikdan farq qilsa, qaytarish to'xtatiladi — buyum almashtirilmaganiga ishonch hosil qilish uchun.")}</Info></label>}
      <button disabled={aksYoq && aksessuarlar.length > 0 && yoqolgan.length === 0} onClick={() => onYuborish(body)}>{t('Qaytarishni rasmiylashtirish')}</button>
      {aksYoq && aksessuarlar.length > 0 && yoqolgan.length === 0 && <p className="malumot tugma-sabab">{t('Qaysi aksessuar qaytmaganini belgilang.')}</p>}
    </Amal>
  )
}

// C-04: tasdiqda va natijada aniq summa — backend oldindan hisobi (`GET .../bekor/`, bitta haqiqat manbai);
// C-20: qaytarim usuli (standart — asl to'lov usuli), rahbarga qoidadan boshqa foiz
function BekorForma({ onYuborish, soz, z, rahbar }) {
  const qoida = (soz?.qaytarish_qoidasi || [[30, 100], [7, 50], [0, 0]])
    .map(([kun, foiz]) => (kun > 0 ? t('{k}+ kun — {f}%', { k: kun, f: foiz }) : t('undan kam — {f}%', { f: foiz }))).join(', ')
  const [sabab, setSabab] = useState('')
  const [foizQolda, setFoizQolda] = useState('')
  const aslUsul = z.tolovlar.find((x) => ['avans', 'qoldiq'].includes(x.tur) && x.tasdiq !== 'kelmadi')?.usul
  const [usul, setUsul] = useState(['naqd', 'karta', 'otkazma'].includes(aslUsul) ? aslUsul : 'naqd')
  const [surov, setSurov] = useState(false)
  const [h, setH] = useState(null)
  const [hXato, setHXato] = useState('')
  const pulBor = z.tolangan > 0
  useEffect(() => {
    if (!pulBor) return undefined
    const foiz = rahbar && foizQolda !== '' ? Number(foizQolda) : undefined
    let eskirgan = false  // kechikib kelgan eski javob yangi foiz hisobini bosib qo'ymasin
    const taymer = setTimeout(() => {
      bekorHisobi(z.id, foiz).then((r) => { if (!eskirgan) { setH({ ...r, uchun: foizQolda }); setHXato('') } })
        .catch((e) => { if (!eskirgan) setHXato(xatoMatni(e)) })
    }, foiz === undefined ? 0 : 300)
    return () => { eskirgan = true; clearTimeout(taymer) }
  }, [z.id, z.tolangan, pulBor, rahbar, foizQolda])
  const avansNomi = soz?.qaytarish_asosi === 'tolangan' ? t("To'langan") : t('Avans')
  const hisob = !pulBor ? t("To'lov olinmagan — pul qaytarilmaydi.")
    : !h ? '' : t('{nom} {s}, olib ketishgacha {k} — {f}% qaytadi.', { nom: avansNomi, s: som(h.avans), k: tn(h.qolgan_kun, '{n} kun'), f: h.foiz })
      + (h.oldindan > 0 ? ` ${t("Avansdan ortiq {s} to'liq qaytadi.", { s: som(h.oldindan) })}` : '')
      + ` ${t('Mijozga {a} qaytariladi, {b} ushlab qolinadi.', { a: som(h.qaytariladi), b: som(h.ushlab_qolinadi) })}`
  // Foiz yozilib, hisob hali kelmagan bo'lsa tugma kutadi: aks holda oynada eski summa turib, boshqasi qaytarilardi (2026-12-13)
  const tayyor = !pulBor || h?.uchun === foizQolda
  return (
    <Amal sarlavha={t('Zakazni bekor qilish')}>
      <p className="malumot">{t('Qaytarish qoidasi: {q}.', { q: qoida })}</p>
      {pulBor && (h && tayyor ? <p className="bekor-hisob" aria-live="polite">{hisob}</p> : !hXato && <p className="malumot">{t('Hisoblanmoqda…')}</p>)}
      {hXato && <p className="xato" role="alert">{hXato}</p>}
      {pulBor && rahbar && (
        <label>{t("Qaytariladigan foiz (qoidadan boshqa bo'lsa)")}
          <input type="number" min="0" max="100" value={foizQolda} placeholder={h && foizQolda === '' ? String(h.foiz) : ''}
            onChange={(e) => setFoizQolda(e.target.value)} />
        </label>
      )}
      {pulBor && h?.qaytariladi > 0 && <UsulTanlov usul={usul} onUsul={setUsul} yorliq={t('Pul qanday qaytariladi')} />}
      <label>{t('Sabab')}<input value={sabab} maxLength={300} onChange={(e) => setSabab(e.target.value)} /></label>
      <button className="xavfli" disabled={!sabab.trim() || !tayyor || Boolean(hXato)} onClick={() => setSurov(true)}>{t('Zakazni bekor qilish')}</button>
      {surov && (
        <Tasdiq sarlavha={t('Zakazni bekor qilasizmi?')} tugma={t('Ha, bekor qilish')}
          matn={t("Zakaz #{r} bekor qilinadi (sabab: {s}). {h} Bu amalni qaytarib bo'lmaydi.", { r: z.raqam, s: sabab.trim(), h: hisob })}
          onYop={() => setSurov(false)}
          onTasdiq={() => {
            setSurov(false)
            onYuborish({ sabab, ...(pulBor && h?.qaytariladi > 0 ? { usul } : {}),
              ...(rahbar && foizQolda !== '' ? { qaytariladigan_foiz: Number(foizQolda) } : {}) })
          }} />
      )}
    </Amal>
  )
}

const PRIMERKA_HOLAT = { rejalashtirilgan: t('rejalashtirilgan'), otkazildi: t("o'tkazildi"), bekor: t('bekor qilingan') }
const vaqtMatni = (v) => new Date(v).toLocaleString(TIL === 'ru' ? 'ru-RU' : 'uz-UZ', { day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit' })

const OLCHAMLAR = [['kokrak', t("Ko'krak")], ['bel', t('Bel')], ['son', t('Son')], ['boy', t("Bo'y")], ['oyoq_olchami', t('Oyoq kiyim')]]

// FT-8.4: mijoz o'lchamlari primerkada yangilanadi (keyingi safar libos tanlashda o'lcham filtriga qo'yiladi)
function OlchamForma({ z, bajar }) {
  const [f, setF] = useState({})
  const q = (k) => f[k] ?? z.olchamlar?.[k] ?? ''
  const tana = () => {
    const b = {}  // faqat shu yerda yozilganlari
    if ('kiyim_olchami' in f) b.kiyim_olchami = String(q('kiyim_olchami'))
    for (const [k] of OLCHAMLAR) if (k in f) b[k] = q(k) === '' ? null : Number(q(k))
    return b
  }
  return (
    <details className="amal">
      <summary>{t("Mijoz o'lchamlari")}</summary>
      <div className="stack">
        <div className="qator keng olcham-qator">
          {OLCHAMLAR.map(([k, nom]) => (
            <label key={k}>{nom}<input type="number" min="0" value={q(k)} onChange={(e) => setF({ ...f, [k]: e.target.value })} /></label>
          ))}
        </div>
        <label>{t("Kiyim o'lchami (masalan, 44 yoki M)")}
          <input value={q('kiyim_olchami')} maxLength={20} onChange={(e) => setF({ ...f, kiyim_olchami: e.target.value })} />
        </label>
        <button type="button" className="ikkinchi" disabled={Object.keys(f).length === 0}
          onClick={() => bajar(() => mijozOzgartir(z.mijoz_id, tana()), t("O'lchamlar saqlandi.")).then((ok) => ok && setF({}))}>
          {t("O'lchamlarni saqlash")}
        </button>
      </div>
    </details>
  )
}

// FT-2.8: primerka sanasi va vaqti; moslash kerak bo'lsa narxi zakazga qo'shiladi.
function PrimerkaForma({ z, bajar, narxXabari, ochiq }) {
  const [vaqt, setVaqt] = useState('')
  const [f, setF] = useState({})
  const [usul, setUsul] = useState('naqd')
  // (713) moslash narxi kamayib to'langan summadan oshsa — farq mijozga qaytariladi (xizmat olib tashlashdagidek)
  const ortiqcha = (p, yangi = 0) => z.tolangan > z.jami - ((p.moslash_narxi || 0) - yangi)
  const yangiNarx = (p) => Number(qiymat(p, 'moslash_narxi')) || 0
  const qiymat = (p, k) => f[`${p.id}_${k}`] ?? p[k] ?? ''
  const set = (p, k) => (e) => setF({ ...f, [`${p.id}_${k}`]: e.target.value })
  const primerkaSoni = z.primerkalar.filter((p) => p.holat !== 'bekor').length
  return (
    <Amal sarlavha={t('Primerka ({n})', { n: primerkaSoni })}>
      {z.primerkalar.map((p) => (
        <div key={p.id} className={`tasdiq ${p.holat === 'bekor' ? 'bajarilgan' : ''}`}>
          <span>
            <b>{vaqtMatni(p.vaqt)}</b> · {PRIMERKA_HOLAT[p.holat]}
            {p.moslash_narxi > 0 && ` · ${t('moslash {s}', { s: som(p.moslash_narxi) })}`}
            {p.natija && ` · ${p.natija}`}
          </span>
          {ochiq && p.holat !== 'bekor' && (
            <>
              <label>{t('Natija')}<input value={qiymat(p, 'natija')} maxLength={300} onChange={set(p, 'natija')} /></label>
              <label>{t("Moslash narxi, so'm (kerak bo'lmasa 0)")}
                <SummaInput value={qiymat(p, 'moslash_narxi')} onChange={set(p, 'moslash_narxi')} />
              </label>
              <div className="qator">
                <button className="ikkinchi kichik" onClick={() => bajar(() => primerkaOzgartir(p.id, {
                  natija: String(qiymat(p, 'natija')), moslash_narxi: yangiNarx(p), holat: 'otkazildi',
                  ...(yangiNarx(p) < (p.moslash_narxi || 0) && ortiqcha(p, yangiNarx(p)) ? { usul } : {}),
                }), narxXabari(t('Primerka natijasi saqlandi.'))).then((ok) => ok && setF({}))}>{t("O'tkazildi — saqlash")}</button>
                <button className="ikkinchi kichik" onClick={() => bajar(() => primerkaOzgartir(p.id, { holat: 'bekor', ...(p.moslash_narxi > 0 && ortiqcha(p) ? { usul } : {}) }), narxXabari(t('Primerka bekor qilindi.')))}>{t('Primerkani bekor qilish')}</button>
              </div>
              {p.moslash_narxi > 0 && ortiqcha(p) && <UsulTanlov usul={usul} onUsul={setUsul} yorliq={t("Ortiqcha to'lov qanday qaytariladi")} />}
            </>
          )}
        </div>
      ))}
      {ochiq && <OlchamForma z={z} bajar={bajar} />}
      {ochiq && (
        <>
          <label>{t('Sana va vaqt')}
            <input type="datetime-local" value={vaqt} max={`${z.olib_ketish}T23:59`} onChange={(e) => setVaqt(e.target.value)} />
          </label>
          <button disabled={!vaqt}
            onClick={() => bajar(() => primerkaBelgila(z.id, new Date(vaqt).toISOString()), t('Primerka belgilandi.')).then((ok) => ok && setVaqt(''))}>
            {t('Primerka belgilash')}
          </button>
        </>
      )}
    </Amal>
  )
}

// Yangi zakazdagi kalendar: o'tgan kun tanlanmaydi, oraliq oldindan ko'rinadi. Joriy sanalar tanlangan holda ochiladi.
function KochirishForma({ z, onYuborish }) {
  const [dan, setDan] = useState(z.olib_ketish)
  const [gacha, setGacha] = useState(z.qaytarish)
  const [sabab, setSabab] = useState('')
  const [surov, setSurov] = useState(false)
  const ozgardi = dan && gacha && (dan !== z.olib_ketish || gacha !== z.qaytarish)
  const ijaraKun = kunlarSoni(dan, gacha) + 1  // kartadagi «Muddat» kabi ikki chetini qo'shib (511)
  const uzun = ozgardi && ijaraKun > 30  // egasi (2026-12-24): 30 kundan uzun ijara — tasdiq oynasida aytiladi
  return (
    <Amal sarlavha={t("Sanani ko'chirish")}>
      <CalendarPage dan={dan} gacha={gacha} onTanla={(d, g) => { setDan(d); setGacha(g) }} />
      <label>{t("Sabab (rahbarga xabarda ko'rinadi)")}<input value={sabab} maxLength={300} onChange={(e) => setSabab(e.target.value)} /></label>
      <button disabled={!ozgardi} onClick={() => setSurov(true)}>{t("Ko'chirish")}</button>
      {surov && (
        <Tasdiq sarlavha={t("Sanani ko'chirasizmi?")} tugma={t("Ha, ko'chirish")}
          matn={`${sanaMatni(z.olib_ketish)} – ${sanaMatni(z.qaytarish)} → ${sanaMatni(dan)} – ${sanaMatni(gacha)}. `
            + t("Mavsumiy ustama va promokod chegirmasi yangi sanaga qarab qayta hisoblanadi; narx to'langan summadan pastga tushmaydi.")
            + (uzun ? ` ${tn(ijaraKun, "Ijara {n} kun — 30 kundan uzun, sanalar to'g'riligini tekshiring.")}` : '')}
          onYop={() => setSurov(false)}
          onTasdiq={() => { setSurov(false); onYuborish({ dan, gacha, sabab: sabab.trim(), ...(uzun ? { uzun_ijara_tasdiq: true } : {}) }) }} />
      )}
    </Amal>
  )
}
