import { Fragment, useCallback, useEffect, useRef, useState } from 'react'
import useOxirgi from '../oxirgi'
import Info from '../components/Info'
import NavIkona from '../components/NavIkona'
import StandartRasm from '../components/StandartRasm'
import Tasma from '../components/Tasma'
import Xarajatlar from '../components/Xarajatlar'
import { BoshAmal } from '../components/BoshJoy'
import { OYLAR, oyToliq } from '../components/kalendar/sana'
import OyTanlash from '../components/OyTanlash'
import Tasdiq from '../components/Tasdiq'
import { useFilialdaSaqla, useFilialFiltri } from '../components/FilialTanlov'
import {
  bankHolati, bankKirit, bonusHisobot, hisobot, hisobotTafsilot, hisobotlarRoyxati, kategoriyalar,
  oylikQator, pnl, pnlTafsilot, som, tuzatishKirit, xatoMatni, xodimlarBoshqaruv,
  sanaMatni, guruhla,
} from '../api'
import SummaInput from '../components/SummaInput'
import KpiFiltr from '../components/KpiFiltr'
import { Belgi } from '../components/ZakazQatorlari'
import { belgili, t, tn } from '../lugat'
import { serverNomi } from '../nomlar'
import Yorliqlar, { useKeng, useMedia } from '../components/Yorliqlar'
import { qisqa as kpiPul } from '../components/DashMaket'
import ulushlar from '../ulushlar'

const iso = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`

// Ko'rsatkich kartasida summa qisqa: «62,3 mln», «320 ming» (egasi, 2026-12-10: «sonlarni kichraytir yoki qisqartma
// ishlat»; to'liq summa — jadval jami qatorida)
const kpiQiymat = (v, tur) => (tur === 'pul' && typeof v === 'number' ? kpiPul(v) : korsat(v, tur))
const korsat = (v, tur) => {
  if (v === null || v === undefined || v === '') return '—'
  if (tur === 'pul') return som(v)
  if (tur === 'foiz') return `${v}%`
  if (tur === 'sana') return sanaMatni(v)
  return hMatn(String(v))
}

// Serverdan keladigan hisobot matni (sarlavha, ustun, izoh, katak) — ilova tilida. Qat'iy matnlar ru.js DINAMIK da,
// son qo'shilganlari andoza bilan. Foydalanuvchi ma'lumoti (ism, libos nomi) lug'atda yo'q — o'zgarmay qoladi.
const DIQQAT = [
  [/^kamomad (\d+) marta$/, (n) => tn(n, 'kamomad {n} marta')],
  [/^xarajati rad etildi (\d+) marta$/, (n) => tn(n, 'xarajati rad etildi {n} marta')],
  [/^o'tkazma kelmadi (\d+) marta$/, (n) => tn(n, "o'tkazma kelmadi {n} marta")],
  [/^pul topshirishda kelishmovchilik (\d+) marta$/, (n) => tn(n, 'pul topshirishda kelishmovchilik {n} marta')],
  [/^smena ochishda seyfda farq (\d+) marta$/, (n) => tn(n, 'smena ochishda seyfda farq {n} marta')],
  [/^bekor qilish ko'p$/, () => t("bekor qilish ko'p")],
]
function hMatn(s) {
  if (typeof s !== 'string' || !s) return s
  let m
  if ((m = s.match(/^Salonda (\d+) ta$/))) return tn(Number(m[1]), 'Salonda {n} ta')
  if ((m = s.match(/^(\d+) kundan beri berilmagan va hali o'zini oqlamagan \(tushumi tannarxidan kam\) liboslar\.$/))) {
    return tn(Number(m[1]), "{n} kundan beri berilmagan va hali o'zini oqlamagan (tushumi tannarxidan kam) liboslar.")
  }
  if ((m = s.match(/^Davr: (\d+) kun\. Band kunlarga tozalash \(bufer\) kunlari ham kiradi\.$/))) {
    return tn(Number(m[1]), 'Davr: {n} kun. Band kunlarga tozalash (bufer) kunlari ham kiradi.')
  }
  if ((m = s.match(/^([A-Z][a-z]+) (\d{4})$/)) && OYLAR.includes(m[1])) return `${oyToliq(OYLAR.indexOf(m[1]))} ${m[2]}`
  const qism = s.split(', ').map((b) => DIQQAT.reduce((v, [r, f]) => v ?? (b.match(r) ? f(Number(b.match(r)[1])) : null), null))
  if (qism.every((b) => b !== null)) return qism.join(', ')
  if (s.includes(' · ')) return s.split(' · ').map(qismMatn).join(' · ')
  return serverNomi(s)
}

// « · » bilan yig'ilgan server matni (Kunlik kassa izohi, P&L tafsiloti) — har bo'lak alohida; noma'lumi o'zgarmaydi
function qismMatn(b) {
  let m
  if ((m = b.match(/^(.+) topshirishda ([+-][\d ]+)$/))) return t('{ism} topshirishda {s}', { ism: m[1], s: m[2] })
  if ((m = b.match(/^seyf: oldingi smena ([\d ]+) qoldirgan, (.+) ochishda ([\d ]+) sanadi$/))) {
    return t('seyf: oldingi smena {a} qoldirgan, {ism} ochishda {b} sanadi', { a: m[1], ism: m[2], b: m[3] })
  }
  if ((m = b.match(/^ochuvchi izohi: (.*)$/))) return t('ochuvchi izohi: {izoh}', { izoh: m[1] })
  if ((m = b.match(/^zakaz #(\d+)$/))) return t('zakaz #{n}', { n: m[1] })
  if ((m = b.match(/^(.+) \((\d\d\.\d\d) olingan\)$/))) return t('{usul} ({sana} olingan)', { usul: serverNomi(m[1]), sana: m[2] })
  if (b === 'smena ochiq') return t('smena ochiq')
  return serverNomi(b)
}

// FT-18.1: tayyor davrlar — oy, chorak, yil (ixtiyoriy oraliq pastdagi sana maydonlarida)
const DAVRLAR = [
  [t('Shu oy'), (d) => [new Date(d.getFullYear(), d.getMonth(), 1), d]],
  [t("O'tgan oy"), (d) => [new Date(d.getFullYear(), d.getMonth() - 1, 1), new Date(d.getFullYear(), d.getMonth(), 0)]],
  [t('Shu chorak'), (d) => [new Date(d.getFullYear(), Math.floor(d.getMonth() / 3) * 3, 1), d]],
  [t('Shu yil'), (d) => [new Date(d.getFullYear(), 0, 1), d]],
]

// Oldingi davr bilan taqqoslash belgisi (rangsiz: xarajat o'sishi yaxshi emas, tushum o'sishi — yaxshi; hukm — o'quvchida).
// Manfiy qiymatda (kassa farqi, zarar) foiz ma'nosiz: −150 000 → 0 «↑ 100%» chiqardi — ko'rsatilmaydi, raqamning o'zi izohda
function Taqqos({ hozir, oldin, nomi }) {
  if (typeof hozir !== 'number' || typeof oldin !== 'number' || hozir < 0 || oldin < 0) return null
  if (!oldin) return hozir > 0 ? <span className="trend-pill" title={nomi}>{t('yangi')}</span> : null  // manfiy (farq, zarar) — «yangi» emas
  const f = Math.round(((hozir - oldin) / Math.abs(oldin)) * 100)
  // 10 barobardan ortiq o'sish foizda o'qilmaydi (+12350%) — «125 barobar»
  const matn = f >= 900 ? t('{n} barobar', { n: Math.round(f / 100 + 1) }) : `${Math.abs(f)}%`
  return <span className="trend-pill" title={nomi}>{f > 0 ? '↑' : f < 0 ? '↓' : '='} {matn}</span>
}
const kunQosh = (s, n) => { const d = new Date(`${s}T00:00:00`); d.setDate(d.getDate() + n); return iso(d) }

// Taqqoslanadigan oldingi davr. Davr oy boshidan boshlansa — oldingi oy(lar)ning xuddi shu kunlari: «Shu oy» (1–12 dekabr) —
// 1–12 noyabr bilan, «O'tgan oy» — butun oktabr bilan (Oylik foyda kabi). Avval doim oldingi N kun olinardi: 1–12 dekabr
// 19–30 noyabr bilan solishtirilib, «↓ 100%», «yangi» kabi ma'nosiz belgilar chiqardi (2026-12-12). Boshqa oraliq — oldingi N kun.
export function oldingiDavr(dan, gacha) {
  const d = new Date(`${dan}T00:00:00`), g = new Date(`${gacha}T00:00:00`)
  const kunlar = Math.round((g - d) / 864e5) + 1
  if (d.getDate() !== 1) return { dan: kunQosh(dan, -kunlar), gacha: kunQosh(dan, -1), nomi: tn(kunlar, 'oldingi {n} kun') }
  const oylar = (g.getFullYear() - d.getFullYear()) * 12 + g.getMonth() - d.getMonth() + 1
  const oyOxiri = (y, m) => new Date(y, m + 1, 0).getDate()
  const toliq = g.getDate() === oyOxiri(g.getFullYear(), g.getMonth())
  const pd = new Date(d.getFullYear(), d.getMonth() - oylar, 1)
  const gy = g.getFullYear(), gm = g.getMonth() - oylar
  const pg = new Date(gy, gm, Math.min(g.getDate(), oyOxiri(gy, gm)))
  if (toliq) pg.setDate(oyOxiri(pg.getFullYear(), pg.getMonth()))
  const oyKalit = (x) => `${x.getFullYear()}-${String(x.getMonth() + 1).padStart(2, '0')}`
  const nom = oylar === 1 ? OyTanlash.nomi(oyKalit(pd)) : `${OyTanlash.nomi(oyKalit(pd))} – ${OyTanlash.nomi(oyKalit(pg))}`
  return { dan: iso(pd), gacha: iso(pg), nomi: toliq ? nom : `${nom}, 1–${pg.getDate()}` }
}

// Hisobot tepasida (maket uslubi) — jami qatoridagi pul va son ustunlari, ko'pi bilan 4; oldingi teng davr bilan taqqoslanadi
const KPI_RANG = ['tilla', 'yashil', 'kok', 'pushti']
function HisobotKorsatkichlari({ h, oldingi, oldNomi, kalit, davrsiz }) {
  const tanlangan = KPI_USTUNLAR[kalit]
  const ustunlar = h.ustunlar.map((u, j) => ({ ...u, j }))
    .filter((u) => ['pul', 'son'].includes(u.tur) && typeof h.jami?.[u.j] === 'number')
    .sort((a, b) => (tanlangan ? (tanlangan.indexOf(a.nom) + 99) % 99 - (tanlangan.indexOf(b.nom) + 99) % 99 : 0))
    .slice(0, 4)
  if (ustunlar.length < 2) return null  // bitta raqam — jadval jami qatorining o'zi yetadi
  return (
    <section className="dash-kpi kpi-filtrlar hisobot-kpi" aria-label={t("Hisobot ko'rsatkichlari")}>
      {ustunlar.map((u, i) => {
        const oldin = oldingi?.jami?.[u.j]
        return (
          <KpiFiltr key={u.nom} nom={hMatn(u.nom)} son={kpiQiymat(h.jami[u.j], u.tur)} ikon={u.tur === 'pul' ? 'kassa' : 'son'} rang={KPI_RANG[i]}
            // davrsiz hisobotda (kelgusi bronlar, xaridlar) «davr bo'yicha» yozuvi sarlavhadagi «davrga bog'liq emas» ga zid edi
            izoh={typeof oldin === 'number' ? `${oldNomi}: ${korsat(oldin, u.tur)}` : davrsiz ? t('hozirgi holat') : t("davr bo'yicha jami")}
            trend={<Taqqos hozir={h.jami[u.j]} oldin={oldin} nomi={t('{s} bilan', { s: oldNomi })} />} />
        )
      })}
    </section>
  )
}

// Hisobot turlari egasining 3 savoli bo'yicha guruhlanadi («qancha ishladim», «kassada kamomad bormi»,
// «xodim aldamayaptimi») — 16 ta tur bitta tartibsiz ro'yxatda emas. Ro'yxatda yo'q yangi kalit oxirgi guruhga tushadi.
const GURUHLAR = [
  [t('Pul va foyda'), ['pul-oqimi', 'kelgusi', 'bekor', 'kechikish']],
  [t('Kassa va xodimlar'), ['kassa', 'nazorat', 'sotuvchi', 'chegirma', 'zalog']],
  [t('Liboslar va mijozlar'), ['libos', 'xarid', 'kategoriya', 'bandlik', 'bosh-liboslar', 'manba', 'salonchi', 'salonchi-xizmat']],
]
// Kanvas «Nima bo'yicha»: eng ko'p ochiladigan uch hisobot tugmada (qolganlari — yonidagi ro'yxatda)
const TEZKOR = [['libos', t('Liboslar')], ['nazorat', t('Xodimlar')], ['pul-oqimi', t('Pul oqimi')]]
// Keng hisobotlarda standart holatda asosiy ustunlar; qolganlari «Batafsil» bilan (ustun nomi bo'yicha, shu tartibda)
// C-11: seyf farqi ham asosiy — smenalar orasida seyfdan kamaygan pul
// Farq ustunlari Xodimdan keyin (backenddagi tartib): telefonda o'ng chet kesiladi — «Seyf farqi» sarlavhasi ko'rinmay,
// qizil −6 849 000 qaysi ustunligi noma'lum qolardi (egasi, 2026-12-11)
const ASOSIY_USTUNLAR = { kassa: ['Sana', 'Xodim', 'Farq', 'Seyf farqi', "Kassada bo'lishi kerak", 'Sanaldi'] }
// Hisobot tepasidagi KPI kartalari: odatda jami qatoridagi birinchi 4 ta raqam; bu yerda — egasi birinchi qaraydiganlari
const KPI_USTUNLAR = { kassa: ['Farq', 'Seyf farqi', 'Naqd kirdi', "Terminal va o'tkazma"] }
// Jadvaldagi summa zakaz/ijara narxi bo'yicha — salonning rasmiy tushumi emas (u faqat «Oylik foyda»da)
const TUSHUM_EMAS = new Set(['libos', 'xarid', 'kategoriya', 'sotuvchi', 'salonchi', 'manba', 'bosh-liboslar', 'pul-oqimi', 'nazorat'])

// 6.6: hisobotlar faqat rahbarga va faqat sahifada ko'rsatiladi — fayl sifatida yuklab olinmaydi (FT-18.3, FT-20.2).
// Bo'limlar: umumiy hisobot, oylik foyda (12 oylik grafik bilan), xarajatlar, sotuvchi bonusi, bank solishtirish.
// Bitta bo'lim — bitta nom (QA-07): nav, sahifa sarlavhasi va havolalarda «Oylik foyda».
// Avvalgi «Grafik» bo'limi olib tashlandi (Dashboard grafigini takrorlardi): «grafik» chaqirilsa — Oylik foyda,
// sahifa grafikka suriladi. `onBolim` (ixtiyoriy) — boshqa bo'limga o'tish («Ko'rsatish» havolalari uchun).
export default function Hisobotlar({ bolim, onZakaz, onBolim }) {
  if (bolim === 'pnl' || bolim === 'grafik') return <PnlBolim grafikka={bolim === 'grafik'} />
  if (bolim === 'xarajat') return <div className="stack hisobot-sahifa"><Xarajatlar /></div>
  if (bolim === 'bonus') return <div className="stack hisobot-sahifa"><Bonus onBolim={onBolim} /></div>
  if (bolim === 'bank') return <div className="stack hisobot-sahifa"><Bank onZakaz={onZakaz} /></div>
  return <HisobotBolim onZakaz={onZakaz} onBolim={onBolim} />
}

// «Oylik foyda» ga o'tish qatori: jadvaldagi summa tushum emasligini eslatadi (B-01)
function TushumEslatma({ onBolim }) {
  return (
    <p className="malumot r2-tushum-eslatma">
      {t("Salonning tushumi (pul kirgan kun bo'yicha) — «Oylik foyda» bo'limida.")}
      {onBolim && <> <button type="button" className="havola" onClick={() => onBolim('hisobotlar:pnl')}>{t('Ochish')}</button></>}
    </p>
  )
}

// Asosiy davr bo'yicha hisobot — turli jadvallar va qator tafsiloti.
function HisobotBolim({ onZakaz, onBolim }) {
  const [bugun] = useState(() => new Date())
  const [royxat, setRoyxat] = useState([])
  // filial almashganda tanlangan hisobot va davr saqlanadi (aks holda «Pul oqimi»dan «Liboslar»ga qaytib qolardi)
  const [kalit, setKalit] = useFilialdaSaqla('hisobot:kalit', 'libos')  // kanvas: standart — «Qaysi libos o'zini oqladi»
  const [dan, setDan] = useFilialdaSaqla('hisobot:dan', () => { const d = new Date(); d.setDate(1); return iso(d) })
  const [gacha, setGacha] = useFilialdaSaqla('hisobot:gacha', () => iso(new Date()))
  const [h, setH] = useState(null)
  const [xato, setXato] = useState('')
  // filial — rahbarning yuqori paneldagi filtri (bitta, butun ilovada; server o'zi qo'llaydi)
  const [filtr, setFiltr] = useState({ kategoriya: '', sotuvchi: '', filial: '' })
  const ff = useFilialFiltri()
  const fil = ff.fil
  const [kats, setKats] = useState([])
  const [xodimlar, setXodimlar] = useState([])
  const [batafsil, setBatafsil] = useState(false)
  const [oraliq, setOraliq] = useFilialdaSaqla('hisobot:oraliq', false)  // davr tanlovida «Boshqa oraliq» — sana maydonlari ko'rinadi
  const [oldingi, setOldingi] = useState(null)  // oldingi teng davr (ko'rsatkichlardagi taqqoslash uchun)
  useEffect(() => {
    kategoriyalar().then((k) => setKats(k.filter((x) => x.turi === 'libos'))).catch(() => {})
    xodimlarBoshqaruv().then(setXodimlar).catch(() => {})
  }, [])

  useEffect(() => {
    // «Oylik foyda» o'z bo'limida; bu yerdagi tanlovda faqat jadvalli hisobotlar
    hisobotlarRoyxati().then((r) => setRoyxat(r.filter((x) => x.kalit !== 'pnl'))).catch((e) => setXato(xatoMatni(e)))
  }, [])
  // FT-18.2: qatorni bosganda uni tashkil qilgan zakazlar
  const [taf, setTaf] = useState(null)
  const och = (i) => {
    if (taf?.i === i) return setTaf(null)
    // tafsilot ochilgan qator bilan bir xil filtrda (aks holda jami qatordagidan katta chiqardi)
    hisobotTafsilot(kalit, h.kalitlar[i], dan, gacha, { sotuvchi: filtr.sotuvchi || undefined, filial: filtr.filial || undefined }).then((r) => setTaf({ i, nom: h.qatorlar[i][0], ...r })).catch((e) => setXato(xatoMatni(e)))
  }
  useEffect(() => {
    let bekor = false
    hisobot(kalit, dan, gacha, { kategoriya: filtr.kategoriya || undefined, sotuvchi: filtr.sotuvchi || undefined, filial: filtr.filial || undefined })
      .then((d) => { if (!bekor) { setH({ ...d, kalit }); setTaf(null); setXato('') } })
      .catch((e) => { if (!bekor) { setH(null); setXato(xatoMatni(e)) } })
    return () => { bekor = true }
  }, [kalit, dan, gacha, filtr])
  // Oldingi davr (`oldingiDavr`): oy boshidan — oldingi oyning shu kunlari, aks holda oldingi N kun. Davrsizda taqqoslash yo'q.
  const old = oldingiDavr(dan, gacha)
  const davrsizTur = royxat.find((r) => r.kalit === kalit)?.davrsiz
  // natija qaysi so'rovniki ekani bilan saqlanadi — hisobot turi almashganda eski davr raqamlari boshqa ustunga tushmasin
  const oldingiKalit = `${kalit}|${dan}|${gacha}|${filtr.kategoriya}|${filtr.sotuvchi}|${filtr.filial}`
  useEffect(() => {
    if (davrsizTur) return undefined
    let bekor = false
    hisobot(kalit, old.dan, old.gacha, { kategoriya: filtr.kategoriya || undefined, sotuvchi: filtr.sotuvchi || undefined, filial: filtr.filial || undefined })
      .then((d) => { if (!bekor) setOldingi({ kalit: oldingiKalit, d }) }).catch(() => {})
    return () => { bekor = true }
  }, [kalit, dan, gacha, filtr, old.dan, old.gacha, davrsizTur, oldingiKalit])
  const oldingiMos = oldingi?.kalit === oldingiKalit ? oldingi.d : null

  const guruhlar = GURUHLAR.map(([nom, kalitlar]) => [nom, kalitlar.map((k) => royxat.find((r) => r.kalit === k)).filter(Boolean)])
  const qolgan = royxat.filter((r) => !GURUHLAR.some(([, k]) => k.includes(r.kalit)))
  if (qolgan.length) guruhlar[guruhlar.length - 1][1].push(...qolgan)
  const davrsiz = h?.davrsiz ?? royxat.find((r) => r.kalit === kalit)?.davrsiz
  // Ko'rsatiladigan ustunlar: asosiylari (Batafsil yopiq bo'lsa) yoki hammasi — asl tartibda indekslar
  const asosiy = ASOSIY_USTUNLAR[kalit]
  const ustunlar = h ? (asosiy && !batafsil
    ? asosiy.map((nom) => h.ustunlar.findIndex((u) => u.nom === nom)).filter((i) => i >= 0)
    : h.ustunlar.map((_, i) => i)) : []
  const zakazUstuni = h?.zakazlar ? h.ustunlar.findIndex((u) => u.nom === 'Zakaz') : -1
  const uzunIzoh = (h?.izoh || '').length > 140

  const tanla = (k) => { setKalit(k); setBatafsil(false) }
  const davrIndeks = DAVRLAR.findIndex(([, f]) => f(bugun).map(iso).join() === `${dan},${gacha}`)
  const qolda = oraliq || davrIndeks < 0
  const libosKorinish = h?.kalit === 'libos' && h.kalitlar && h.qatorlar.length > 0

  // Jadval ostidagi umumiy qism: qatorni bosish izohi, tafsilot, tushum eslatmasi
  const pastki = h && (
    <>
      {h.qoshimcha && <Qoshimcha q={h.qoshimcha} />}
      {h.kalitlar && h.qatorlar.length > 0 && !taf && <p className="malumot hisobot-bosing">{davrsiz
        ? t("Qatorni bosing — to'liq to'langan zakazlari ochiladi (butun vaqt).")
        : t("Qatorni bosing — shu davrda to'liq to'langan zakazlari ochiladi.")}</p>}
      {taf && <Tafsilot taf={taf} kalit={kalit} onZakaz={onZakaz} />}
      {TUSHUM_EMAS.has(kalit) && h.qatorlar.length > 0 && <TushumEslatma onBolim={onBolim} />}
    </>
  )

  return (
    <div className="stack hisobot-sahifa hisobot-umumiy">
      {/* kanvas (HisobotBolimShisha): «Nima bo'yicha» — asosiy hisobotlar tugmada, qolganlari ro'yxatda; o'ngda davr */}
      <div className="hisobot-asbob">
        <span className="malumot">{t("Nima bo'yicha:")}</span>
        <div className="hisobot-chiplar" role="group" aria-label={t('Asosiy hisobotlar')}>
          {TEZKOR.filter(([k]) => royxat.some((x) => x.kalit === k)).map(([k, nom]) => (
            <button key={k} type="button" className={kalit === k ? 'faol' : ''} aria-pressed={kalit === k} onClick={() => tanla(k)}>{nom}</button>
          ))}
        </div>
        <label className="hisobot-boshqa">
          <select value={kalit} aria-label={t('Hisobot turi')} onChange={(e) => tanla(e.target.value)}>
            {guruhlar.filter(([, r]) => r.length).map(([nom, r]) => (
              <optgroup key={nom} label={nom}>
                {r.map((x) => <option key={x.kalit} value={x.kalit}>{hMatn(x.sarlavha)}</option>)}
              </optgroup>
            ))}
          </select>
        </label>
        {h?.filtrlar?.includes('kategoriya') && (
          <select className="kichik-tanlov" value={filtr.kategoriya} aria-label={t('Kategoriya')} onChange={(e) => setFiltr({ ...filtr, kategoriya: e.target.value })}>
            <option value="">{t('Barcha kategoriyalar')}</option>
            {kats.map((k) => <option key={k.id} value={k.id}>{k.nomi}</option>)}
          </select>
        )}
        {h?.filtrlar?.includes('sotuvchi') && (
          <select className="kichik-tanlov" value={filtr.sotuvchi} aria-label={t('Sotuvchi')} onChange={(e) => setFiltr({ ...filtr, sotuvchi: e.target.value })}>
            <option value="">{t('Barcha sotuvchilar')}</option>
            {xodimlar.map((x) => <option key={x.id} value={x.id}>{x.ism}</option>)}
          </select>
        )}
        {fil.length > 0 && h?.filtrlar?.includes('filial') && (
          <select className="kichik-tanlov" value={ff.filial} aria-label={t('Filial')} onChange={(e) => ff.tanla(e.target.value)}>
            <option value="">{t('Barcha filiallar')}</option>
            {fil.map((f) => <option key={f.id} value={f.id}>{f.nomi}</option>)}
          </select>
        )}
        <div className="hisobot-davr">
          {davrsiz ? <span className="malumot r2-davrsiz">{t("Hozirgi holat — davrga bog'liq emas")}</span> : (
            <>
              <select className="kichik-tanlov" aria-label={t('Davr')} value={qolda ? 'oraliq' : String(davrIndeks)}
                onChange={(e) => {
                  if (e.target.value === 'oraliq') return setOraliq(true)
                  const [a, b] = DAVRLAR[Number(e.target.value)][1](bugun)
                  setOraliq(false); setDan(iso(a)); setGacha(iso(b))
                }}>
                {DAVRLAR.map(([nom], i) => <option key={nom} value={i}>{nom}</option>)}
                <option value="oraliq">{t('Boshqa oraliq…')}</option>
              </select>
              {qolda && (
                <div className="davr-sanalar" role="group" aria-label={t('Sanalar')}>
                  <input type="date" aria-label={t('Boshlanish sanasi')} value={dan} max={gacha} onChange={(e) => e.target.value && setDan(e.target.value)} />
                  <span aria-hidden="true">–</span>
                  <input type="date" aria-label={t('Tugash sanasi')} value={gacha} min={dan} onChange={(e) => e.target.value && setGacha(e.target.value)} />
                </div>
              )}
            </>
          )}
        </div>
      </div>
      {xato && <p className="xato">{xato}</p>}
      {h && (
        <div className="hisobot-ich" role="region" aria-label={hMatn(h.sarlavha)}>
          {libosKorinish ? (
            <LibosQoplash h={h} oldingi={davrsiz ? null : oldingiMos} oldNomi={old.nomi} taf={taf} och={och}>{pastki}</LibosQoplash>
          ) : (
            <>
              {h.qatorlar.length > 0 && <HisobotKorsatkichlari h={h} oldingi={davrsiz ? null : oldingiMos} oldNomi={old.nomi} kalit={kalit} davrsiz={davrsiz} />}
              <section className="blok jadval-panel hisobot-panel">
                <div className="hisobot-panel-bosh">
                  <h3>{hMatn(h.sarlavha)}</h3>
                  {uzunIzoh && <Info nom={hMatn(h.sarlavha)}>{hMatn(h.izoh)}</Info>}
                  {asosiy && h.qatorlar.length > 0 && (
                    <button type="button" className="ikkinchi kichik" aria-pressed={batafsil} onClick={() => setBatafsil(!batafsil)}>
                      {batafsil ? t('Qisqa') : t('Batafsil')}
                    </button>
                  )}
                </div>
                {h.izoh && !uzunIzoh && <p className="malumot hisobot-izoh">{hMatn(h.izoh)}</p>}
                {h.butun_salon && <p className="malumot hisobot-izoh">{t("Bu hisobot filial bo'yicha ajratilmaydi — raqamlar butun salon bo'yicha.")}</p>}
                {ff.filial && h.filtrlar?.includes('filial') && !h.butun_salon && <p className="malumot hisobot-izoh">{t("Filial natijasi: filialga biriktirilmagan (umumiy) xarajatlar, liboslar va zakazlar bu ko'rinishga kirmaydi.")}</p>}
                {h.qatorlar.length === 0 ? <p className="malumot">{davrsiz ? t("Hozircha yozuv yo'q.") : t("Bu davrda ma'lumot yo'q.")}</p> : (
                  <Tasma className="hisobot-ora" pastki={110}>
                    <table className="hisobot">
                      <thead>
                        <tr>{ustunlar.map((j) => <th key={h.ustunlar[j].nom} className={h.ustunlar[j].tur === 'matn' ? '' : 'ong'}>{hMatn(h.ustunlar[j].nom)}</th>)}</tr>
                      </thead>
                      <tbody>
                        {h.qatorlar.map((q, i) => (
                          <tr key={i} className={h.kalitlar ? `bosiladi ${taf?.i === i ? 'ochiq' : ''}` : undefined}
                            onClick={h.kalitlar ? () => och(i) : undefined}>
                            {ustunlar.map((j) => {
                              const v = q[j]
                              const tur = h.ustunlar[j].tur
                              return (
                                <td key={j} className={`${tur === 'matn' ? '' : 'ong'} ${typeof v === 'number' && v < 0 ? 'qizil' : ''}`}>
                                  {j === 0 && h.kalitlar
                                    ? <button type="button" className="havola" aria-expanded={taf?.i === i}>{korsat(v, tur)}</button>
                                    : j === zakazUstuni && h.zakazlar[i] && onZakaz
                                      ? <button type="button" className="havola" onClick={(e) => { e.stopPropagation(); onZakaz(h.zakazlar[i]) }}>{korsat(v, tur)}</button>
                                      : korsat(v, tur)}
                                </td>
                              )
                            })}
                          </tr>
                        ))}
                      </tbody>
                      {h.jami && (
                        <tfoot>
                          <tr>{ustunlar.map((j) => {
                            const v = h.jami[j]
                            return <td key={j} className={h.ustunlar[j].tur === 'matn' ? '' : 'ong'}>{v === null || v === '' ? '' : korsat(v, h.ustunlar[j].tur)}</td>
                          })}</tr>
                        </tfoot>
                      )}
                    </table>
                  </Tasma>
                )}
                {pastki}
              </section>
            </>
          )}
        </div>
      )}
    </div>
  )
}

// Kanvas «Qaysi libos o'zini oqladi»: qoplash bo'yicha saralangan, qatorda rasm, nom, artikul · kategoriya.
// Backend ustunlari: 0 Libos, 1 Kategoriya, 2 Berilgan, 3 Ijara narxi, 4 Tannarx, 5 Qoplash, 6 Oxirgi, 7 Bo'sh kun.
const raqam = (n) => (n || 0).toLocaleString('ru-RU')
const qisqaPul = kpiPul
function LibosQoplash({ h, oldingi, oldNomi, taf, och, children }) {
  const j = h.jami || []
  const old = oldingi?.jami
  const tartib = h.qatorlar.map((_, i) => i).sort((a, b) => (h.qatorlar[b][5] ?? -1) - (h.qatorlar[a][5] ?? -1))
  const oqlagan = h.qatorlar.filter((q) => q[5] >= 100).length
  const tannarxli = h.qatorlar.filter((q) => q[4]).length
  const nomi = t('{s} bilan', { s: oldNomi })
  return (
    <>
      <section className="dash-kpi kpi-filtrlar hisobot-kpi" aria-label={t("Hisobot ko'rsatkichlari")}>
        {/* belgi (↑/↓) nima bilan solishtirilgani ko'rinsin — boshqa KPI'lardagidek «oldingi davr: …» */}
        <KpiFiltr nom={t('Ijaralar')} son={raqam(j[2])} ikon="libos" rang="tilla"
          izoh={typeof old?.[2] === 'number' ? `${oldNomi}: ${raqam(old[2])}` : tn(h.qatorlar.length, '{n} ta libos')}
          trend={<Taqqos hozir={j[2]} oldin={old?.[2]} nomi={nomi} />} />
        <KpiFiltr nom={t('Ijara tushumi')} son={qisqaPul(j[3] || 0)} ikon="tushum" rang="yashil"
          izoh={typeof old?.[3] === 'number' ? `${oldNomi}: ${qisqaPul(old[3])}` : t("ijara narxi bo'yicha")}
          trend={<Taqqos hozir={j[3]} oldin={old?.[3]} nomi={nomi} />} />
        <KpiFiltr nom={t('Tannarx')} son={j[4] ? qisqaPul(j[4]) : '—'} ikon="hamyon" rang="kok"
          izoh={tannarxli < h.qatorlar.length ? t('{n} ta libosda kiritilgan', { n: tannarxli }) : t('sotib olingan narx')} />
        {/* «O'rtacha» emas: hamma liboslar tushumi ÷ hamma tannarx (ro'yxatda 1200% lar turib, «o'rtacha 74%» qarama-qarshi ko'rinardi) */}
        <KpiFiltr nom={t('Umumiy qoplash')} son={j[5] == null ? '—' : `${Math.round(j[5])}%`} ikon="foiz" rang="pushti"
          izoh={t("{n} tasi o'zini oqladi", { n: oqlagan })} />
      </section>
      <section className="blok jadval-panel hisobot-panel">
        {/* qoplash izohi «i» ichida — jadvalga joy qolsin (307, egasi: «bir sahifaga sig'sin») */}
        <div className="hisobot-panel-bosh"><h3>{hMatn(h.sarlavha)}</h3><Info nom={hMatn(h.sarlavha)}>{t("Qoplash = libosdan butun vaqtda tushgan ijara ÷ uning sotib olingan narxi. Chiziqdagi oq belgi — 100%: undan o'tsa, libos o'z narxini qaytargan, qolgani foyda. Ijaralar va tushum — tanlangan davr, to'liq to'langan zakazlar bo'yicha.")}</Info>
          <span className="malumot">{t("qoplash bo'yicha saralangan")}</span></div>
        <Tasma className="hisobot-ora" pastki={110}>
          <table className="hisobot libos-qoplash">
            <thead>
              <tr><th>{t('Libos')}</th><th className="ong">{t('Ijaralar')}</th><th className="ong">{t('Tushum')}</th><th className="ong">{t('Tannarx')}</th>
                {/* butun vaqt bo'yicha — davr ustunlari yonida «0 ijara, 0 tushum, 1200%» xato ko'rinardi (2026-12-12) */}
                <th>{t('Qoplash (jami)')}</th></tr>
            </thead>
            <tbody>
              {tartib.map((i) => {
                const q = h.qatorlar[i]
                const [sku, ...nom] = String(q[0]).split(' ')
                return (
                  <tr key={h.kalitlar[i]} className={`bosiladi ${taf?.i === i ? 'ochiq' : ''}`} onClick={() => och(i)}>
                    <td>
                      <span className="mk-libos">
                        <span className="mk-rasm" aria-hidden="true">{h.rasmlar?.[i] ? <img src={h.rasmlar[i]} alt="" loading="lazy" /> : <StandartRasm />}</span>
                        <span className="zakaz-nom">
                          <button type="button" className="havola" aria-expanded={taf?.i === i}>{nom.join(' ') || sku}</button>
                          <small>{sku} · {String(q[1]).split(' · ').map(hMatn).join(' · ')}</small>
                        </span>
                      </span>
                    </td>
                    <td className="ong">{q[2]}</td>
                    <td className="ong">{raqam(q[3])}</td>
                    <td className="ong lq-tannarx">{q[4] ? raqam(q[4]) : '—'}</td>
                    <td><Qoplash f={q[5]} /></td>
                  </tr>
                )
              })}
            </tbody>
            <tfoot>
              <tr><td>{t('Jami')}</td><td className="ong">{raqam(j[2])}</td><td className="ong">{raqam(j[3])}</td>
                <td className="ong">{j[4] ? raqam(j[4]) : '—'}</td>
                <td><span className="qoplash"><span aria-hidden="true" /><b>{j[5] == null ? '—' : `${Math.round(j[5])}%`}</b></span></td></tr>
            </tfoot>
          </table>
        </Tasma>
        {children}
      </section>
    </>
  )
}

// Qoplash chizig'i: shkala 300% gacha, oq belgi — 100% (kanvasdagidek); 100% dan yuqori — yashil, past — qizil
function Qoplash({ f }) {
  if (f == null) return <span className="malumot">{t("tannarx yo'q")}</span>
  const yaxshi = f >= 100
  return (
    <span className="qoplash">
      <span className={`qoplash-chiziq ${yaxshi ? 'yashil' : 'qizil'}`} aria-hidden="true"><i style={{ width: `${Math.min(100, f / 3)}%` }} /></span>
      <b className={yaxshi ? 'qoplash-yashil' : 'qoplash-qizil'}>{Math.round(f)}%</b>
    </span>
  )
}

// Hisobot ostidagi ikkinchi kichik jadval (masalan, Garovlar — davrda olinganlar turi bo'yicha)
function Qoshimcha({ q }) {
  return (
    <div className="r2h-qoshimcha">
      <h4>{hMatn(q.sarlavha)}</h4>
      <div className="hisobot-ora">
        <table className="hisobot">
          <thead><tr>{q.ustunlar.map((u) => <th key={u.nom} className={u.tur === 'matn' ? '' : 'ong'}>{hMatn(u.nom)}</th>)}</tr></thead>
          <tbody>
            {q.qatorlar.map((r, i) => (
              <tr key={i}>{r.map((v, j) => <td key={j} className={q.ustunlar[j].tur === 'matn' ? '' : 'ong'}>{korsat(v, q.ustunlar[j].tur)}</td>)}</tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

// Qator tafsiloti — ustunli kichik jadval; «#44» zakaz kartasini ochadi (B-19)
function Tafsilot({ taf, kalit, onZakaz }) {
  return (
    <div className="tafsilot">
      <b>{taf.nom} — {tn(taf.qatorlar.length, '{n} ta zakaz')}</b>
      {taf.qatorlar.length === 0 ? <p className="malumot">{t("Bu davrda to'liq to'langan zakaz yo'q.")}</p> : (
        <div className="hisobot-ora">
          <table className="hisobot r2-tafsilot">
            <thead>
              <tr><th>{t('Sana')}</th><th>{t('Zakaz')}</th><th>{t('Mijoz')}</th><th>{t('Libos')}</th>{kalit !== 'sotuvchi' && <th>{t('Sotuvchi')}</th>}<th className="ong">{t('Summa')}</th></tr>
            </thead>
            <tbody>
              {taf.qatorlar.map((q, i) => (
                <tr key={`${q.zakaz_id}-${i}`} className={q.storno ? 'r2-storno' : undefined}>
                  <td>{sanaMatni(q.sana)}{q.storno && <small className="r2-belgi">{t('Bekor qilindi')}</small>}{q.farq && <small className="r2-belgi">{t('Narx oshdi (yopilgan oy ustidan)')}</small>}</td>
                  <td>{onZakaz ? <button type="button" className="havola" onClick={() => onZakaz(q.zakaz_id)}>#{q.raqam}</button> : `#${q.raqam}`}</td>
                  <td>{q.mijoz}</td>
                  <td>{q.liboslar.join(', ')}</td>
                  {kalit !== 'sotuvchi' && <td>{q.sotuvchi || '—'}</td>}
                  <td className={`ong ${q.jami < 0 ? 'qizil' : ''}`}>{som(q.jami)}</td>
                </tr>
              ))}
            </tbody>
            <tfoot>
              <tr><td>{t('Zakazlar jami')}</td><td /><td /><td />{kalit !== 'sotuvchi' && <td />}<td className="ong">{som(taf.jami)}</td></tr>
            </tfoot>
          </table>
        </div>
      )}
      {['libos', 'kategoriya'].includes(kalit) && (
        <p className="malumot">{t("Zakaz summasi chegirma va ustama bilan; jadvaldagi «Ijara narxi bo'yicha» undan farq qilishi mumkin.")}</p>
      )}
    </div>
  )
}

// Oylik foyda (kanvas FoydaShisha) — oy tugmalari, 3 ko'rsatkich, «Qayerdan keldi, qayerga ketdi», foyda sharsharasi,
// oxirgi 6 oy grafigi va oylar jadvali. Filial bo'yicha, qator tafsiloti (FT-18.2) saqlanadi.
const oySiljit = (oy, n) => { const [y, m] = oy.split('-').map(Number); const d = new Date(y, m - 1 + n, 1); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}` }
// «Noyabr, 1–9» (joriy oy), «Oktabr» (shu yil), «Dekabr 2025» (boshqa yil)
const oyYorliq = (oy, joriy) => {
  const [y, m] = oy.split('-').map(Number)
  if (oy === joriy) return `${oyToliq(m - 1)}, 1–${new Date().getDate()}`
  return y === Number(joriy.slice(0, 4)) ? oyToliq(m - 1) : `${oyToliq(m - 1)} ${y}`
}
const mlnQ = (n) => (n === 0 ? '0' : `${(Math.round((n / 1e6) * 10) / 10).toLocaleString('uz-UZ')} ${t('mln')}`)  // KPI (`qisqa`) bilan bir xil kasr belgisi
// Yaxlit shkala qadami: 1, 2, 2.5, 5 × 10ⁿ (taxminan 4 bo'lak)
const yaxlitQadam = (oraliq) => {
  const xom = oraliq / 4 || 1
  const d = 10 ** Math.floor(Math.log10(xom))
  const n = xom / d
  return (n <= 1 ? 1 : n <= 2 ? 2 : n <= 2.5 ? 2.5 : n <= 5 ? 5 : 10) * d
}

function PnlBolim({ grafikka }) {
  const [joriy] = useState(() => OyTanlash.joriy())
  const [hisobot, setHisobot] = useState(null)
  const [oy, setOy] = useFilialdaSaqla('pnl:oy', joriy)
  const ff = useFilialFiltri()  // rahbarning yuqori paneldagi filtri
  const pnlFilial = ff.filial
  const fil = ff.fil
  const [oylik, setOylik] = useState(null)
  const [xato, setXato] = useState('')
  const grafikRef = useRef(null)
  const oxirgi = useOxirgi()
  const oxirgiQator = useOxirgi()
  const hisobotYukla = useCallback(() => oxirgi(pnl(oy, pnlFilial), (r) => { setHisobot({ ...r, filial: pnlFilial }); setXato('') }), [oxirgi, oy, pnlFilial])
  useEffect(() => { hisobotYukla().catch((e) => setXato(xatoMatni(e))) }, [hisobotYukla])
  useEffect(() => { oxirgiQator(oylikQator(pnlFilial), setOylik).catch(() => {}) }, [oxirgiQator, pnlFilial])
  // Yangi oy yuklanguncha ekranda oldingi raqamlar turadi — ular o'z oyi nomi bilan va xiralashtirib ko'rsatiladi
  const eskiRaqam = Boolean(hisobot) && (hisobot.oy !== oy || hisobot.filial !== pnlFilial)
  // Eski «Grafik» bo'limi chaqirilsa — shu sahifa, grafikka surilgan holda
  useEffect(() => { if (grafikka && oylik) grafikRef.current?.scrollIntoView({ block: 'start' }) }, [grafikka, oylik])
  const [tuzatish, setTuzatish] = useState(false)
  const [xabar, setXabar] = useState('')
  const oyTanla = (o) => { setXabar(''); setOy(o) }
  const tezkor = [0, -1, -2, -3].map((n) => oySiljit(joriy, n))
  return (
    <div className="stack hisobot-sahifa foyda-sahifa">
      {/* oy o'zi yopiladi va qayta ochilmaydi (335); yopilgan oydagi xato — «Tuzatish» */}
      {hisobot?.yopilgan && !eskiRaqam && (
        <BoshAmal>
          <button type="button" className="bosh-tugma ikkinchi-bosh" onClick={() => setTuzatish(true)}><NavIkona nom="hujjat" className="tugma-ikon" />{t('Tuzatish')}</button>
        </BoshAmal>
      )}
      {tuzatish && (
        <TuzatishOynasi oy={oy} joriy={joriy} onYop={() => setTuzatish(false)}
          onSaqlandi={() => { setTuzatish(false); setXabar(t("Tuzatish yozildi: {oy} foydasiga kiradi.", { oy: OyTanlash.nomi(joriy) })); hisobotYukla().catch((e) => setXato(xatoMatni(e))); oxirgiQator(oylikQator(pnlFilial), setOylik).catch(() => {}) }} />
      )}
      <div className="hisobot-asbob">
        <div className="hisobot-chiplar" role="group" aria-label={t('Oy')}>
          {tezkor.map((o) => (
            <button key={o} type="button" className={oy === o ? 'faol' : ''} aria-pressed={oy === o} onClick={() => oyTanla(o)}>{oyYorliq(o, joriy)}</button>
          ))}
        </div>
        <div className="hisobot-davr">
          <OyTanlash value={oy} onChange={oyTanla} yorliq={t('Boshqa oy')} />
          {fil.length > 0 && (
            <select value={pnlFilial} aria-label={t('Filial')} className="kichik-tanlov" onChange={(e) => ff.tanla(e.target.value)}>
              <option value="">{t('Barcha filiallar')}</option>
              {fil.map((f) => <option key={f.id} value={f.id}>{t('Filial')}: {f.nomi}</option>)}
            </select>
          )}
        </div>
      </div>
      {xato && <p className="xato">{xato}</p>}
      {pnlFilial && <p className="malumot">{t("Filial natijasi: filialga biriktirilmagan (umumiy) xarajatlar, liboslar va zakazlar bu ko'rinishga kirmaydi.")}</p>}
      {xabar && <p className="amal-xabar" role="status">{xabar}</p>}
      {hisobot && !eskiRaqam && <OyHolati r={hisobot} />}
      {/* KPI dan pastdagi bloklar bitta `.fy-surish` ichida — planshetda sarlavha va KPI joyida, bular suriladi (307) */}
      {hisobot ? (
        <Pnl r={hisobot} eski={eskiRaqam} oyNom={oyYorliq(hisobot.oy, joriy)} filial={hisobot.filial} boshYorliq={grafikka ? 'oylar' : 'oy'}
          oylar={oylik && <FoydaOylar oylik={oylik} oy={oy} joriy={joriy} onOy={setOy} grafikRef={grafikRef} />}
          qoshimcha={<PnlQoshimcha r={hisobot} />} />
      ) : oylik && <FoydaOylar oylik={oylik} oy={oy} joriy={joriy} onOy={setOy} grafikRef={grafikRef} />}
    </div>
  )
}

// Oy holati bir qatorda: yopilgan (va keyin yozilgan tuzatishlar) yoki qaysi kuni o'zi yopilishi
function OyHolati({ r }) {
  if (!r.yopilgan) {
    return r.yopiladi ? <p className="malumot oy-holati">{t("Bu oy {sana} kuni oxirida o'zi yopiladi. Shungacha xatolarni tuzatish mumkin, keyin raqamlar o'zgarmaydi.", { sana: sanaMatni(r.yopiladi) })}</p> : null
  }
  const keyin = r.keyingi_tuzatishlar || []
  return (
    <div className="malumot oy-holati">
      <p>{t("Bu oy yopilgan, raqamlari o'zgarmaydi. Xato topilsa, «Tuzatish» yozing — u joriy oy foydasiga kiradi.")}</p>
      {keyin.length > 0 && (
        <details>
          <summary>{t('Keyin tuzatilgan: {s}', { s: ishorali(keyin.reduce((a, x) => a + x.summa, 0)) })}</summary>
          <ul>{keyin.map((x) => <li key={x.id}>{sanaMatni(x.sana)} · <b>{ishorali(x.summa)}</b> · {x.sabab}{x.kiritgan ? ` · ${x.kiritgan}` : ''}</li>)}</ul>
        </details>
      )}
    </div>
  )
}
const ishorali = (n) => `${n > 0 ? '+' : n < 0 ? '−' : ''}${som(Math.abs(n))}`

function TuzatishOynasi({ oy, joriy, onYop, onSaqlandi }) {
  const [tur, setTur] = useState(-1)
  const [summa, setSumma] = useState('')
  const [sabab, setSabab] = useState('')
  const [xato, setXato] = useState('')
  const [band, setBand] = useState(false)
  const n = Number(summa) || 0
  const saqla = async () => {
    setBand(true); setXato('')
    try { await tuzatishKirit({ oy, summa: tur * n, sabab: sabab.trim() }); onSaqlandi() } catch (e) { setXato(xatoMatni(e)); setBand(false) }
  }
  return (
    <Tasdiq sarlavha={t('{oy} uchun tuzatish', { oy: OyTanlash.nomi(oy) })} tugma={t('Tuzatishni yozish')} xavfli={false}
      matn={t("Yopilgan oydagi xato farqi yoziladi. Yozilgach o'chirilmaydi.")}
      tayyor={n > 0 && !!sabab.trim() && !band} onYop={onYop} onTasdiq={saqla}>
      <div className="stack tuzatish-forma">
        <div className="hisobot-chiplar" role="radiogroup" aria-label={t('Foydaga qanday ta\'sir qiladi')}>
          {[[-1, t('Foydadan ayiriladi (−)')], [1, t("Foydaga qo'shiladi (+)")]].map(([v, nom]) => (
            <button key={v} type="button" role="radio" aria-checked={tur === v} className={tur === v ? 'faol' : ''} onClick={() => setTur(v)}>{nom}</button>
          ))}
        </div>
        <label>{t("Summa, so'm")}<SummaInput value={summa} onChange={(e) => setSumma(e.target.value)} /></label>
        <label>{t('Sababi')}<input value={sabab} maxLength={300} placeholder={t('masalan: avans ikki marta yozilgan')} onChange={(e) => setSabab(e.target.value)} /></label>
        {n > 0 && <p className="malumot">{tur < 0
          ? t("{joriy}: sof foyda {s}ga kamayadi. {oy} hisoboti va kassadagi pul o'zgarmaydi.", { joriy: OyTanlash.nomi(joriy), oy: OyTanlash.nomi(oy), s: som(n) })
          : t("{joriy}: sof foyda {s}ga ko'payadi. {oy} hisoboti va kassadagi pul o'zgarmaydi.", { joriy: OyTanlash.nomi(joriy), oy: OyTanlash.nomi(oy), s: som(n) })}</p>}
        {xato && <p className="xato" role="alert">{xato}</p>}
      </div>
    </Tasdiq>
  )
}

function Pnl({ r, eski, oyNom, filial, oylar, qoshimcha, boshYorliq = 'oy' }) {
  const keng = useKeng()
  // ≤1100 da ikki panel ustma-ust tushadi — har biri o'z yorlig'ida («Kirdi va chiqdi», «Foyda grafigi»)
  const ustma = useMedia('(max-width: 1100px)')
  const [yorliq, setYorliqXom] = useState(boshYorliq)  // eski «Grafik» bo'limidan kelinsa — «Oylar bo'yicha»
  const setYorliq = setYorliqXom
  if (yorliq === 'grafik' && !ustma) setYorliqXom('oy')  // ekran kengaysa — ikki panel yana yonma-yon
  // Kassa usuli: pul kirgan kun tushum. Kirdi − chiqdi = sof foyda (jarima kirdi, qaytarilgan/xarajat/bonus chiqdi).
  // «Kelmagan o'tkazma» — kirdi ichida ayiriladi: u pul hech qachon kelmagan va chiqmagan ham. Avval chiqdiga yozilardi —
  // «Kirgan pul» va «Chiqqan pul» ikkalasi shishib, Pul oqimidagi kirgan puldan farq qilardi (noyabr: 74 ↔ 71 mln, 2026-12-12)
  const kirdi = [
    { nom: t('Avans va qoldiq'), v: r.kirim, kalit: 'kirim' },
    { nom: t('Kechikish va boshqa jarimalar'), v: r.jarimalar, kalit: 'jarima' },
    { nom: t("Kelmagan o'tkazmalar"), v: -r.kelmadi, kalit: 'kelmadi' },
    { nom: t("Yopilgan oylar bo'yicha tuzatish"), v: Math.max(r.tuzatish || 0, 0), kalit: 'tuzatish' },
  ].filter((x) => x.v)
  const moddalar = r.xarajat_moddalari ? r.xarajat_moddalari.map((m) => ({ nom: serverNomi(m.nomi), v: m.summa, kalit: 'xarajat' }))
    : [{ nom: t('Xarajatlar'), v: r.xarajatlar, kalit: 'xarajat' }]
  const chiqdi = [
    { nom: t('Mijozlarga qaytarilgan'), v: r.qaytarilgan, kalit: 'qaytarilgan' },
    ...moddalar,
    { nom: t('Sotuvchi bonusi'), v: r.sotuvchi_bonusi, kalit: 'bonus' },
    { nom: t("Yopilgan oylar bo'yicha tuzatish"), v: Math.max(-(r.tuzatish || 0), 0), kalit: 'tuzatish' },
  ].filter((x) => x.v)
  const K = kirdi.reduce((a, x) => a + x.v, 0)
  const C = chiqdi.reduce((a, x) => a + x.v, 0)
  const F = K - C
  // ulush — yalpi kirimga nisbatan (kelmagan o'tkazma ham shu yalpining necha foizi ekani)
  const yalpi = kirdi.reduce((a, x) => a + Math.max(x.v, 0), 0)
  const kirU = ulushlar(kirdi.map((x) => x.v), yalpi).map((u, i) => (kirdi[i].v < 0 ? (yalpi ? Math.round((-kirdi[i].v * 100) / yalpi) : 0) : u))
  const chiU = ulushlar(chiqdi.map((x) => x.v), C)
  const [taf, setTaf] = useState(null)
  const [tafOy, setTafOy] = useState(`${r.oy}/${filial}`)
  if (tafOy !== `${r.oy}/${filial}`) { setTafOy(`${r.oy}/${filial}`); setTaf(null) } // oy almashsa tafsilot yopiladi
  const och = (kalit) => {
    if (taf?.qator === kalit) return setTaf(null)
    pnlTafsilot(r.oy, kalit, filial).then(setTaf).catch(() => setTaf(null))
  }
  const yozuvSoni = taf ? tn(taf.qatorlar.length, '{n} ta yozuv') : ''
  const otgan = r.taqqos?.otgan_oy
  const taqqosNomi = (x) => `${OyTanlash.nomi(x.oy)}${x.gacha_kun ? `, 1–${x.gacha_kun}` : ''}`
  const band = (x, i, foiz, chiq) => (
    <div className="fy-band" key={`${x.kalit}-${x.nom}-${i}`}>
      <div className="fy-band-yuqori">
        <button type="button" className="pnl-havola" aria-expanded={taf?.qator === x.kalit} onClick={() => och(x.kalit)}>{x.nom}</button>
        <b>{chiq ? '− ' : ''}{raqam(x.v)}</b>
      </div>
      <div className="fy-band-pastki">
        <span className={`fy-chiziq${chiq ? ' qizil' : ''}`} aria-hidden="true"><i style={{ width: `${foiz}%` }} /></span>
        <em>{foiz}%</em>
      </div>
    </div>
  )
  return (
    <>
      {/* Egasining birinchi savoli bir qarashda: qancha kirdi, qancha chiqdi, nima qoldi — o'tgan oyning shu kunigacha bilan */}
      <section className={`dash-kpi kpi-filtrlar pnl-kpi fy-kpi${eski ? ' yangilanmoqda' : ''}`} aria-busy={eski || undefined} aria-label={t("Oylik foyda ko'rsatkichlari")}>
        <KpiFiltr nom={t('Kirgan pul')} son={kpiPul(K)} ikon="hamyon" rang="tilla" izoh={r.kelmadi ? t("kelmagan o'tkazma ayirilgan") : t('avans, qoldiq va jarimalar')} />
        <KpiFiltr nom={t('Chiqqan pul')} son={kpiPul(C)} ikon="chiqdi" rang="qizil" izoh={K > 0 ? t('kirgan pulning {n}%', { n: Math.round((C / K) * 100) }) : t('xarajat, qaytarilgan va bonus')} />
        <KpiFiltr nom={F < 0 ? t('Zarar') : t('Sof foyda')} son={kpiPul(F)} ikon="tushum" rang="yashil" xavf={F < 0}
          izoh={otgan ? `${taqqosNomi(otgan)}: ${som(otgan.sof_foyda)}` : t('kirdi − chiqdi')}
          trend={otgan && <Taqqos hozir={r.sof_foyda} oldin={otgan.sof_foyda} nomi={t('{s} bilan', { s: taqqosNomi(otgan) })} />} />
      </section>
      {/* «tannarxi kiritilmagan» va «tasdiqlanmagan xarajat» ogohlantirishlari — qo'ng'iroqchada (foydalanuvchi so'rovi, 2026-11-10) */}
      {/* planshet va kompyuterda uch yorliq — har biri bitta ekranda (egasi, 2026-12-10, «A»); telefonda hammasi ketma-ket */}
      {keng && (
        <Yorliqlar nom={t("Oylik foyda bo'limlari")} joriy={yorliq} onTanla={setYorliq} className="fy-yorliqlar"
          royxat={[...(ustma ? [['oy', t('Kirdi va chiqdi')], ['grafik', t('Foyda grafigi')]] : [['oy', t('Shu oy')]]),
            ...(oylar ? [['oylar', t("Oylar bo'yicha")]] : []), ['bilish', t('Bilish foydali')]]} />
      )}
      <div className={`fy-surish${eski ? ' yangilanmoqda' : ''}`}>
      {(!keng || yorliq === 'oy' || (ustma && yorliq === 'grafik')) && <div className="fy-ikki">
        {(!keng || !ustma || yorliq === 'oy') && <section className="blok hisobot-panel" aria-label={t('Qayerdan keldi, qayerga ketdi')}>
          <div className="hisobot-panel-bosh"><h3>{t('Qayerdan keldi, qayerga ketdi')}</h3><span className="malumot">{oyNom}</span></div>
          <div className="fy-guruh">
            <p className="fy-guruh-bosh kirdi"><span>{t('Kirdi')}</span><span>{som(K)}</span></p>
            {kirdi.length ? kirdi.map((x, i) => (x.v < 0 ? band({ ...x, v: -x.v }, i, kirU[i], true) : band(x, i, kirU[i], false))) : <p className="malumot fy-bosh-izoh">{t('Bu oyda pul kirmagan.')}</p>}
          </div>
          <div className="fy-guruh">
            <p className="fy-guruh-bosh chiqdi"><span>{t('Chiqdi')}</span><span>− {som(C)}</span></p>
            {chiqdi.length ? chiqdi.map((x, i) => band(x, i, chiU[i], true)) : <p className="malumot fy-bosh-izoh">{t('Bu oyda pul chiqmagan.')}</p>}
          </div>
          <div className={`fy-natija${F < 0 ? ' zarar' : ''}`}><span>{F < 0 ? t('Zarar') : t('Sof foyda')}</span><b>{som(F)}</b></div>
          <p className="malumot">{t("Garov hisobga kirmaydi — u mijozning puli, qaytariladi. Foizlar — o'z guruhi ichida. Nomni bosing — yozuvlari ochiladi.")}</p>
          {taf && (
            <div className="tafsilot">
              <b>{hMatn(taf.sarlavha)} — {yozuvSoni}</b>
              {taf.qatorlar.length === 0 ? <p className="malumot">{t("Bu oyda yozuv yo'q.")}</p> : (
                <table className="jadval"><tbody>
                  {taf.qatorlar.map((q, i) => (
                    <tr key={i} className="kichik-qator"><td>{q.sana ? `${sanaMatni(q.sana)} · ` : ''}{hMatn(q.matn)}</td><td>{som(q.summa)}</td></tr>
                  ))}
                  <tr><td><b>{t('Jami')}</b></td><td><b>{som(taf.jami)}</b></td></tr>
                </tbody></table>
              )}
            </div>
          )}
        </section>}
        {(!keng || !ustma || yorliq === 'grafik') && <Sharshara K={K} chiqdi={chiqdi} F={F} oyNom={oyNom} jarima={r.jarimalar} />}
      </div>}
      {(!keng || yorliq === 'oylar') && oylar}
      {(!keng || yorliq === 'bilish') && qoshimcha}
      </div>
    </>
  )
}

// «Foyda qanday hosil bo'ldi» — sharshara: kirdi → har bir chiqim pastga → sof foyda. Chiqimlar 4 tadan ko'p bo'lsa,
// kichiklari «Boshqa»ga yig'iladi. Zararda sof foyda ustuni noldan pastga (qizil).
function Sharshara({ K, chiqdi, F, oyNom, jarima }) {
  if (!K) {
    return (
      <section className="blok hisobot-panel fy-sharshara" aria-label={t("Foyda qanday hosil bo'ldi")}>
        <div className="hisobot-panel-bosh"><h3>{t("Foyda qanday hosil bo'ldi")}</h3><span className="malumot">{oyNom}</span></div>
        <p className="malumot">{t('Bu oyda pul kirmagan — grafik chizilmaydi.')}</p>
      </section>
    )
  }
  const tartibli = [...chiqdi].sort((a, b) => b.v - a.v)
  const asosiy = tartibli.length > 4 ? tartibli.slice(0, 3) : tartibli
  const qolgan = tartibli.length > 4 ? tartibli.slice(3).reduce((a, x) => a + x.v, 0) : 0
  const bosqich = qolgan ? [...asosiy.map((x) => [x.nom, x.v]), [t('Boshqa'), qolgan]] : asosiy.map((x) => [x.nom, x.v])
  const qadam = yaxlitQadam(K - Math.min(0, F))
  const yuqori = Math.ceil(K / qadam) * qadam
  const quyi = F < 0 ? -Math.ceil(-F / qadam) * qadam : 0
  const f = (v) => Math.round(((v - quyi) / (yuqori - quyi)) * 1000) / 10
  const belgilar = []
  for (let v = quyi; v <= yuqori + qadam / 2; v += qadam) belgilar.push({ b: f(v), m: mlnQ(v), asos: v === 0 })  // `+ 1` emas: nol oyda shkala 0–1
  const ulush = ulushlar(bosqich.map(([, v]) => v).concat(Math.max(F, 0)), K)
  let tepa = K
  const ustunlar = [{ nom: t('Kirdi'), ulush: '100%', past: f(0), boy: f(K) - f(0), tepa: f(K), m: mlnQ(K), tur: 'kirdi' }]
  bosqich.forEach(([nom, v], k) => {
    const past = tepa - v
    ustunlar.push({ nom, ulush: `${ulush[k]}%`, past: f(past), boy: f(tepa) - f(past), tepa: f(tepa), m: `− ${mlnQ(v)}`, tur: 'chiqdi' })
    tepa = past
  })
  ustunlar.push(F >= 0
    ? { nom: t('Sof foyda'), ulush: `${ulush[ulush.length - 1]}%`, past: f(0), boy: f(F) - f(0), tepa: f(F), m: mlnQ(F), tur: 'foyda' }
    : { nom: t('Zarar'), ulush: '', past: f(F), boy: f(0) - f(F), tepa: f(0), m: `− ${mlnQ(-F)}`, tur: 'zarar' })
  const eng = tartibli[0]
  return (
    <section className="blok hisobot-panel fy-sharshara" aria-label={t("Foyda qanday hosil bo'ldi")}>
      <div className="hisobot-panel-bosh"><h3>{t("Foyda qanday hosil bo'ldi")}</h3><span className="malumot">{oyNom} · {t("so'm")}</span></div>
      <figure className="sh-figura" role="img" aria-label={F < 0
        ? t('{oy}: kirdi {k}, chiqdi {c}, zarar {f}', { oy: oyNom, k: mlnQ(K), c: mlnQ(K - F), f: mlnQ(Math.abs(F)) })
        : t('{oy}: kirdi {k}, chiqdi {c}, sof foyda {f}', { oy: oyNom, k: mlnQ(K), c: mlnQ(K - F), f: mlnQ(Math.abs(F)) })}>
        <div className="sh-quti">
          {belgilar.map((b) => <div key={b.b} className={`sh-chiziq${b.asos ? ' asos' : ''}`} style={{ bottom: `${b.b}%` }}><span>{b.m}</span></div>)}
          <div className="sh-ustunlar">
            {ustunlar.map((u, i) => (
              <div key={`${u.nom}-${i}`} className={`sh-ustun ${u.tur}`}>
                <i style={{ bottom: `${u.past}%`, height: `${u.boy}%` }} />
                <span className="sh-yorliq" style={{ bottom: `calc(${u.tepa}% + 6px)` }}>{u.m}</span>
              </div>
            ))}
          </div>
        </div>
        <div className="sh-nomlar" aria-hidden="true">
          {ustunlar.map((u, i) => <span key={`${u.nom}-${i}`}>{u.nom}{u.ulush && <small>{u.ulush}</small>}</span>)}
        </div>
      </figure>
      <div className="fy-xulosa">
        {K > 0 && <p><NavIkona nom="foiz" className="tugma-ikon" /><span>{belgili(F < 0
          ? t("Har 100 so'm kirgan puldan *{n} so'm* ham qolmadi — oy zararda.", { n: 0 })
          : t("Har 100 so'm kirgan puldan *{n} so'm* foyda bo'lib qoldi.", { n: Math.round((F / K) * 100) }), 'b')}</span></p>}
        {eng && K > 0 && <p><NavIkona nom="hamyon" className="tugma-ikon" /><span>{belgili(t('Eng katta chiqim — *{nom}*: kirgan pulning {n}%.', { nom: eng.nom.toLowerCase(), n: Math.round((eng.v / K) * 100) }), 'b')}</span></p>}
        {jarima > 0 && <p><NavIkona nom="soat" className="tugma-ikon" /><span>{belgili(t("Jarimalar kirgan pulga *{s}* qo'shdi.", { s: som(jarima) }), 'b')}</span></p>}
      </div>
    </section>
  )
}

// Pastki qator (kanvas): «Oxirgi 6 oy» chiziqli grafigi (to'liq oylar) va «Oylar bo'yicha» jadvali — oyni bosib tanlash
function FoydaOylar({ oylik, oy, joriy, onOy, grafikRef }) {
  const toliq = oylik.filter((o) => o.oy < joriy).slice(-6)
  const jadval = [...oylik].slice(-6).reverse()
  const X0 = 64, X1 = 540, Y0 = 214, Y1 = 20
  const kirdi = (o) => o.kirdi ?? o.tushum
  const maks = Math.max(1, ...toliq.map(kirdi))
  const minF = Math.min(0, ...toliq.map((o) => o.sof_foyda))
  const qadam = yaxlitQadam(maks - minF)
  const yuqori = Math.ceil(maks / qadam) * qadam
  const quyi = minF < 0 ? -Math.ceil(-minF / qadam) * qadam : 0
  const qx = toliq.length > 1 ? (X1 - X0) / (toliq.length - 1) : 0
  const xy = (v, i) => [X0 + i * qx, Y0 - ((v - quyi) / (yuqori - quyi)) * (Y0 - Y1)]
  const chegaraY = (y) => (quyi === 0 ? Math.min(Y0, y) : y)
  const silliq = (pts) => pts.map((p, i) => {
    if (i === 0) return `M${p[0].toFixed(1)},${p[1].toFixed(1)}`
    const p0 = pts[i - 2] || pts[i - 1], p1 = pts[i - 1], p3 = pts[i + 1] || p
    // salbiy qiymat bo'lmasa egri chiziq nol chizig'idan pastga «sakramasin»
    const c1 = [p1[0] + (p[0] - p0[0]) / 6, chegaraY(p1[1] + (p[1] - p0[1]) / 6)]
    const c2 = [p[0] - (p3[0] - p1[0]) / 6, chegaraY(p[1] - (p3[1] - p1[1]) / 6)]
    return `C${[...c1, ...c2, ...p].map((z) => z.toFixed(1)).join(',')}`
  }).join(' ')
  const kp = toliq.map((o, i) => xy(kirdi(o), i))
  const fp = toliq.map((o, i) => xy(o.sof_foyda, i))
  const nolY = xy(0, 0)[1]
  const yop = (d) => `${d} L${X1},${nolY} L${X0},${nolY} Z`
  const tanI = toliq.findIndex((o) => o.oy === oy)
  const panjara = []
  // `+ qadam / 2` — kasr xatosiga chidam; ilgari `+ 1` edi: hamma oy nol bo'lganda shkala 0–1 bo'lib, chiziqlar
  // grafikdan yuqoriga chiqib, tepadagi kartaning ustiga tushardi
  for (let v = quyi; v <= yuqori + qadam / 2; v += qadam) panjara.push(v)
  const bosh = toliq.every((o) => !kirdi(o) && !o.sof_foyda)
  const oyQisqa = (o) => oyToliq(Number(o.slice(5, 7)) - 1)
  return (
    <div className="fy-pastki">
      <section className="blok hisobot-panel" aria-label={t('Oxirgi 6 oy')} ref={grafikRef}>
        <div className="hisobot-panel-bosh">
          <h3>{t('Oxirgi 6 oy')}</h3>
          <span className="fy-belgilar"><span><i className="kirdi" />{t('Kirdi')}</span><span><i className="foyda" />{t('Sof foyda')}</span></span>
        </div>
        <p className="malumot">{tanI >= 0 ? t('{oy} ajratilgan — boshqa oyni tepadagi tugmalar yoki jadvaldan tanlang.', { oy: OyTanlash.nomi(oy) })
          : t("Joriy oy hali tugamagani uchun grafikda yo'q — to'liq oylardan birini tanlang.")}</p>
        {toliq.length < 2 ? <p className="malumot">{t("Grafik uchun kamida ikki to'liq oy kerak.")}</p>
          : bosh ? <p className="malumot">{t("Bu oylarda hali pul kirmagan — grafik birinchi to'liq oy tugagach chiqadi.")}</p> : (
          <figure className="fy-grafik">
            <svg viewBox="0 0 560 250" role="img" aria-label={`${toliq.map((o) => `${oyQisqa(o.oy)}: kirdi ${mlnQ(kirdi(o))}, foyda ${mlnQ(o.sof_foyda)}`).join('; ')}`}>
              <defs>
                <linearGradient id="fy-kirdi-g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" style={{ stopColor: 'var(--tilla)', stopOpacity: 0.34 }} /><stop offset="1" style={{ stopColor: 'var(--tilla)', stopOpacity: 0 }} /></linearGradient>
                <linearGradient id="fy-foyda-g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" style={{ stopColor: 'var(--yaxshi)', stopOpacity: 0.28 }} /><stop offset="1" style={{ stopColor: 'var(--yaxshi)', stopOpacity: 0 }} /></linearGradient>
              </defs>
              {panjara.map((v) => {
                const y = xy(v, 0)[1]
                return (
                  <g key={v}>
                    <line x1={X0} y1={y} x2={X1} y2={y} className={v === 0 ? 'fy-nol' : 'fy-panjara'} />
                  </g>
                )
              })}
              {tanI >= 0 && <rect x={kp[tanI][0] - 30} y={Y1} width="60" height={Y0 - Y1} rx="10" className="fy-tanlangan" />}
              <path d={yop(silliq(kp))} fill="url(#fy-kirdi-g)" />
              <path d={yop(silliq(fp))} fill="url(#fy-foyda-g)" />
              <path d={silliq(kp)} className="fy-chiziq-kirdi" />
              <path d={silliq(fp)} className="fy-chiziq-foyda" />
              {kp.map(([x, y], i) => <circle key={`k${i}`} cx={x} cy={y} r="3.5" className="fy-nuqta-kirdi" />)}
              {fp.map(([x, y], i) => <circle key={`f${i}`} cx={x} cy={y} r="3.5" className="fy-nuqta-foyda" />)}
            </svg>
            {/* O'q yozuvlari SVG ichida emas: SVG kenglikka qarab cho'ziladi va matn ham kattalashib ketardi (keng ekranda 13 → 20 px,
                telefonda 8 px). Bu yerda har doim bir xil o'lchamda — jadvaldagi oy nomlari bilan bir xil shrift */}
            {panjara.map((v) => <span key={`y${v}`} className="fy-o fy-o-y" aria-hidden="true" style={{ left: `${((X0 - 10) / 560) * 100}%`, top: `${(xy(v, 0)[1] / 250) * 100}%` }}>{mlnQ(v)}</span>)}
            {toliq.map((o, i) => <span key={`x${o.oy}`} className="fy-o fy-o-x" aria-hidden="true" style={{ left: `${((X0 + i * qx) / 560) * 100}%`, top: `${(234 / 250) * 100}%` }}>{oyQisqa(o.oy)}</span>)}
            {tanI >= 0 && (
              <div className="fy-izoh-oyna" style={{ left: `${(kp[tanI][0] / 560) * 100}%`, top: `${(kp[tanI][1] / 250) * 100}%` }}>
                <b>{OyTanlash.nomi(oy)}</b>
                <span className="kirdi">{t('Kirdi')}: {som(kirdi(toliq[tanI]))}</span>
                <span className="foyda">{t('Sof foyda')}: {som(toliq[tanI].sof_foyda)}</span>
              </div>
            )}
          </figure>
        )}
      </section>
      <section className="blok hisobot-panel" aria-label={t("Oylar bo'yicha")}>
        <div className="hisobot-panel-bosh"><h3>{t("Oylar bo'yicha")}</h3><span className="malumot">{t('oyni bosing')}</span></div>
        <div className="hisobot-ora">
          <table className="fy-oylar">
            <thead><tr><th>{t('Oy')}</th><th>{t('Kirdi')}</th><th>{t('Chiqdi')}</th><th>{t('Sof foyda')}</th><th>{t('Ulush')}</th></tr></thead>
            <tbody>
              {jadval.map((o) => {
                const k = kirdi(o)
                const c = o.chiqdi ?? k - o.sof_foyda
                return (
                  <tr key={o.oy} className={o.oy === oy ? 'tanlandi' : undefined}>
                    <td><button type="button" className="fy-oy-tugma" aria-pressed={o.oy === oy} onClick={() => onOy(o.oy)}>{oyYorliq(o.oy, joriy)}</button></td>
                    <td>{mlnQ(k)}</td>
                    <td className="fy-qizil">{mlnQ(c)}</td>
                    <td className={o.sof_foyda < 0 ? 'fy-qizil' : 'fy-yashil'}>{mlnQ(o.sof_foyda)}</td>
                    <td><span className={`fy-ulush${o.sof_foyda < 0 ? ' zarar' : ''}`}>{k ? `${Math.round((o.sof_foyda / k) * 100)}%` : '—'}</span></td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
        <p className="malumot">{t("Ulush — kirgan pulning qancha qismi foyda bo'lib qoldi.")}</p>
      </section>
    </div>
  )
}

// Foyda ostidagi qo'shimcha ma'lumotlar: kelgusi avanslar, libos xaridi, qarzlar, investitsiya, o'tgan yil bilan taqqos
function PnlQoshimcha({ r }) {
  const tq = r.taqqos
  const taqqosNomi = (x) => `${OyTanlash.nomi(x.oy)}${x.gacha_kun ? `, 1–${x.gacha_kun}` : ''}`
  const qatorlar = [
    r.kelgusi_avanslar > 0 && [t('Libosi hali berilmagan zakazlardan olingan pul'), som(r.kelgusi_avanslar),
      t("bugungi holat: tushumga kirgan, lekin zakaz bekor bo'lsa qoidaga ko'ra qaytarilishi mumkin")],
    (r.libos_xaridi > 0 || r.xarid_otgan) && [t('Shu oy libos va aksessuar xaridi'), som(r.libos_xaridi),
      r.xarid_otgan ? t("shundan {s} — yopilgan oylardagi xarid keyin o'zgargani uchun", { s: ishorali(r.xarid_otgan) }) : r.libos_xaridi_soni > 0 ? t("{n} ta yangi libos; foydadan ayirilmaydi — keyingi oylarda o'zini qoplaydi", { n: r.libos_xaridi_soni }) : t("foydadan ayirilmaydi — keyingi oylarda o'zini qoplaydi")],
    (r.libos_xaridi > 0 || r.xarid_otgan) && [t("Qo'lingizda qolgan pul"), som(r.sof_foyda - r.libos_xaridi), t('foyda minus xarid'), r.sof_foyda - r.libos_xaridi < 0],
    r.yetkazib_qarz > 0 && [t('Yetkazib beruvchilarga qarz'), som(r.yetkazib_qarz), t('bugungi holat — Liboslar › «Yetkazib beruvchilar»'), true],
    r.investitsiya > 0 && [t('Liboslarga sarflangan pul'), som(r.investitsiya), t('shundan qoplangan {s} ({n}%)', { s: som(r.investitsiya_qoplagan), n: r.qoplash_foiz })],
    tq?.otgan_yil && [t("O'tgan yil"), som(tq.otgan_yil.sof_foyda), t('{d}: tushum {s} · bu oy {o}', { d: taqqosNomi(tq.otgan_yil), s: som(tq.otgan_yil.tushum), o: ozgarish(r.tushum, tq.otgan_yil.tushum) })],
  ].filter(Boolean)
  return (
    <section className="blok hisobot-panel fy-qoshimcha" aria-label={t("Qo'shimcha")}>
      <div className="hisobot-panel-bosh"><h3>{t('Bilish foydali')}</h3><span className="malumot">{t("hisob pul kirgan kun bo'yicha")}</span></div>
      {qatorlar.map(([nom, v, izoh, qizil]) => (
        <div key={nom} className="fy-q-qator">
          <span><b>{nom}</b>{izoh && <small>{izoh}</small>}</span>
          <b className={qizil ? 'fy-qizil' : undefined}>{v}</b>
        </div>
      ))}
      <p className="malumot">{t("Avans olingan kuni, qoldiq to'langan kuni tushumga kiradi. Garov kirmaydi.")}
        {tq?.qisman && ` ${t("Oy hali tugamagan — taqqoslash o'tgan oylarning shu kungacha bo'lgan qismi bilan.")}`}</p>
    </section>
  )
}

// Tushumning taqqoslanayotgan davrga nisbatan o'zgarishi (FT-18.1); asos 0 bo'lsa foiz hisoblanmaydi
const ozgarish = (hozir, oldin) => {
  if (!oldin) return hozir ? t('yangi') : '—'
  const f = Math.round(((hozir - oldin) / Math.abs(oldin)) * 100)  // oldingi davr manfiy bo'lsa ham o'sish musbat
  return `${f > 0 ? '+' : ''}${f}%`
}

const USUL = { karta: t('Terminal'), otkazma: t("O'tkazma"), click: 'Click', payme: 'Payme' }

// FT-12.12: rahbar oyiga bir marta bank ko'chirmasidagi summani kiritadi; tizim farqni ko'rsatadi, komissiya xarajatga yoziladi.
// Kanvas (KassaBankShisha): tepada 5 ko'rsatkich, bitta jadval — usul, tizimda, komissiya, kutilgan sof, bank ko'chirmasi, farq;
// ko'chirma va komissiya qatorning o'zida kiritiladi, farq jonli hisoblanadi, «Solishtirishni saqlash» o'zgarganlarini yozadi.
function Bank({ onZakaz }) {
  const [oy, setOy] = useState(() => OyTanlash.joriy())
  const [d, setD] = useState(null)
  const [f, setF] = useState({})
  const [band, setBand] = useState(false)
  const [xabar, setXabar] = useState({ turi: '', matn: '' })

  useEffect(() => {
    let bekor = false
    bankHolati(oy).then((r) => { if (!bekor) { setD(r); setF({}) } }).catch((e) => { if (!bekor) setXabar({ turi: 'xato', matn: xatoMatni(e) }) })
    return () => { bekor = true }
  }, [oy])

  const qatorlar = (d?.usullar || []).map((u) => {
    const k = f[`${u.usul}_k`] ?? (u.kochirma ?? '')
    const m = f[`${u.usul}_m`] ?? (u.komissiya ?? '')
    const kom = Number(m) || 0
    const kutilgan = u.tizimda - kom
    return { ...u, k, m, kom, kutilgan, farq: k === '' ? null : Number(k) - kutilgan,
      ozgardi: f[`${u.usul}_k`] !== undefined || f[`${u.usul}_m`] !== undefined }
  })
  const jami = (fn) => qatorlar.reduce((a, q) => a + (fn(q) || 0), 0)
  const kiritilgan = qatorlar.filter((q) => q.k !== '')
  const J = { tizim: jami((q) => q.tizimda), kom: jami((q) => q.kom), kutilgan: jami((q) => q.kutilgan),
    bank: kiritilgan.length ? jami((q) => (q.k === '' ? 0 : Number(q.k))) : null,
    farq: kiritilgan.length ? kiritilgan.reduce((a, q) => a + q.farq, 0) : null }
  const ozgarganlar = qatorlar.filter((q) => q.ozgardi && q.k !== '')
  // ko'rsatkich kartasida katta summa qisqa («22,5 mln»); aniq summa — jadvalning jami qatorida
  const qisqa = kpiPul

  const saqla = async () => {
    setXabar({ turi: '', matn: '' }); setBand(true)
    let natija = d
    const saqlangan = []
    try {
      for (const q of ozgarganlar) {
        natija = await bankKirit({ oy, usul: q.usul, kochirma_summa: Number(q.k), komissiya: q.kom })
        saqlangan.push(q.usul)
      }
      setD(natija); setF({})
      setXabar({ turi: 'ok', matn: t('Saqlandi: {s}.', { s: ozgarganlar.map((q) => USUL[q.usul]).join(', ') }) })
    } catch (e) {
      // o'rtadagi usulda xato: oldingilari serverda saqlangan — jadval va xabar shuni ko'rsatsin (qolganlari formada qoladi)
      if (saqlangan.length) {
        setD(natija)
        setF((eski) => Object.fromEntries(Object.entries(eski).filter(([k]) => !saqlangan.includes(k.replace(/_[km]$/, '')))))
      }
      const oldin = saqlangan.length ? `${t('Saqlandi: {s}.', { s: saqlangan.map((u) => USUL[u]).join(', ') })} ` : ''
      setXabar({ turi: 'xato', matn: oldin + xatoMatni(e) })
    } finally { setBand(false) }
  }
  const farqPill = (v) => (v == null ? <span className="malumot">—</span>
    : <span className={`kassa-pill ${v === 0 ? 'yashil' : 'qizil'}`}>{v === 0 ? '0' : `${v > 0 ? '+' : '−'}${guruhla(Math.abs(v))}`}</span>)

  return (
    <div className="stack hisobot-sahifa bank-sahifa">
      {d?.butun_salon && <p className="malumot hisobot-izoh">{t("Bu hisobot filial bo'yicha ajratilmaydi — raqamlar butun salon bo'yicha.")}</p>}
      <section className="dash-kpi kpi-filtrlar bank-kpi" aria-label={t("Bank ko'rsatkichlari")}>
        <KpiFiltr nom={t('Tizimda')} son={qisqa(J.tizim)} ikon="tushum" rang="tilla" izoh={t("naqdsiz to'lovlar")} />
        <KpiFiltr nom={t('Komissiya')} son={qisqa(J.kom)} ikon="foiz" rang="kok" izoh={t('bank ushlab qolgan')} />
        <KpiFiltr nom={t('Kutilgan sof')} son={qisqa(J.kutilgan)} ikon="bajarildi" rang="yashil" izoh={t('tushum − komissiya')} />
        <KpiFiltr nom={t("Bank ko'chirmasi")} son={J.bank == null ? '—' : qisqa(J.bank)} ikon="bank" rang="pushti" izoh={J.bank == null ? t('hali kiritilmagan') : t("{n} usul bo'yicha", { n: kiritilgan.length })} />
        <KpiFiltr nom={t('Farq')} son={J.farq == null ? '—' : `${J.farq > 0 ? '+' : J.farq < 0 ? '−' : ''}${qisqa(Math.abs(J.farq))}`} ikon="diqqat" rang="yashil"
          xavf={J.farq != null && J.farq !== 0} izoh={J.farq == null ? t("ko'chirma kiritilgach") : J.farq === 0 ? t('mos keldi') : t('tekshiring')} />
      </section>
      <section className="blok kassa-panel" aria-label={t("To'lov usullari bo'yicha")}>
        <div className="kassa-panel-bosh"><h3><NavIkona nom="bank" className="tugma-ikon" />{t("To'lov usullari bo'yicha")}</h3>
          <OyTanlash value={oy} onChange={setOy} /></div>
        {d && qatorlar.length === 0 && <p className="malumot">{t("Bu oyda naqdsiz to'lov yo'q.")}</p>}
        {qatorlar.length > 0 && (
          <div className="hisobot-ora">
            <table className="kassa-jadval bank-jadval">
              <thead><tr><th>{t("To'lov usuli")}</th><th className="ong">{t('Tizimda')}</th><th className="ong">{t('Komissiya')}</th><th className="ong">{t('Kutilgan sof')}</th>
                <th className="ong">{t("Bank ko'chirmasi")}</th><th className="ong">{t('Farq')}</th></tr></thead>
              <tbody>
                {qatorlar.map((q) => (
                  <tr key={q.usul}>
                    <td><b>{USUL[q.usul]}</b></td>
                    <td className="ong">{guruhla(q.tizimda)}</td>
                    <td className="ong"><SummaInput className="bank-input" placeholder="0" aria-label={`${USUL[q.usul]} — bank komissiyasi`} value={q.m}
                      onChange={(e) => setF({ ...f, [`${q.usul}_m`]: e.target.value })} /></td>
                    <td className="ong">{guruhla(q.kutilgan)}</td>
                    <td className="ong"><SummaInput className="bank-input" placeholder="0" aria-label={`${USUL[q.usul]} — bank ko'chirmasi`} value={q.k}
                      onChange={(e) => setF({ ...f, [`${q.usul}_k`]: e.target.value })} /></td>
                    <td className="ong">{farqPill(q.farq)}</td>
                  </tr>
                ))}
              </tbody>
              <tfoot>
                <tr><td>{t('Jami')}</td><td className="ong">{guruhla(J.tizim)}</td><td className="ong">{guruhla(J.kom)}</td><td className="ong">{guruhla(J.kutilgan)}</td>
                  <td className="ong">{J.bank == null ? '—' : guruhla(J.bank)}</td><td className="ong">{farqPill(J.farq)}</td></tr>
              </tfoot>
            </table>
          </div>
        )}
        <div className="bank-oxir">
          <p className="izoh-q"><NavIkona nom="yordam" className="tugma-ikon" /><span>{t("Farq = bank ko'chirmasi − (tizimdagi tushum − komissiya). Ko'chirmadagi summani yozing — farq o'zi hisoblanadi. Komissiya avtomatik «Bank komissiyasi» xarajati bo'lib yoziladi.")}</span></p>
          <button type="button" disabled={!ozgarganlar.length || band} onClick={saqla}>{t('Solishtirishni saqlash')}</button>
        </div>
        {xabar.matn && <p className={`amal-xabar${xabar.turi === 'xato' ? ' xato' : ''}`} role="status">{xabar.matn}</p>}
      </section>
      {/* Nima uchun kerak — egasi tushunishi uchun oddiy tilda; farq chiqsa — har usulning to'lovlar tarixi */}
      <section className="blok kassa-panel" aria-label={t("To'lovlar tarixi")}>
        <div className="kassa-panel-bosh"><h3><NavIkona nom="tarix" className="tugma-ikon" />{t("Farq chiqsa — to'lovlar tarixi")}</h3></div>
        <div className="bank-izoh">
          <p><b>{t('Nima uchun:')}</b> {t("karta, Click va Payme orqali to'langan pul kassaga emas, bank hisobingizga tushadi. Sotuvchi «karta bilan to'ladi» deb yozgan pul haqiqatan kelganini faqat bank ko'chirmasi ko'rsatadi.")}</p>
          <p><b>{t('Farq chiqsa:')}</b> {t("to'lov noto'g'ri usulda yozilgan (masalan, naqd o'rniga karta) yoki pul kelmagan — quyidagi tarixdan qidiring.")}</p>
        </div>
        {qatorlar.map((q) => <TolovTarixi key={q.usul} nom={USUL[q.usul]} tolovlar={q.tolovlar || []} onZakaz={onZakaz} />)}
      </section>
    </div>
  )
}

// Shu usulda yozilgan to'lovlar: kim, qachon, qaysi zakazga — farq chiqsa qaysi to'lov shubhali ekanini topish uchun
const vaqtMatni = (v) => { const v2 = new Date(v); return `${sanaMatni(iso(v2))} ${String(v2.getHours()).padStart(2, '0')}:${String(v2.getMinutes()).padStart(2, '0')}` }
function TolovTarixi({ nom, tolovlar, onZakaz }) {
  if (tolovlar.length === 0) return <p className="malumot">{t("{nom}: bu oyda to'lov yozilmagan.", { nom })}</p>
  const xodimlar = {}
  for (const tl of tolovlar) if (tl.tasdiq !== 'kelmadi') xodimlar[tl.xodim] = (xodimlar[tl.xodim] || 0) + tl.summa
  return (
    <details className="bank-tarix">
      <summary>{t("{nom}: to'lovlar tarixi ({n}) — kim, qachon, qaysi zakazga", { nom, n: tolovlar.length })}</summary>
      <p className="malumot">{Object.entries(xodimlar).map(([ism, s]) => `${ism}: ${som(s)}`).join(' · ')}</p>
      <div className="hisobot-ora">
        <table className="hisobot">
          <thead><tr><th>{t('Vaqt')}</th><th>{t('Kim yozgan')}</th><th>{t('Zakaz')}</th><th>{t('Turi')}</th><th className="ong">{t('Summa')}</th></tr></thead>
          <tbody>
            {tolovlar.map((tl) => (
              <tr key={tl.id} className={tl.tasdiq === 'kelmadi' ? 'bank-kelmadi' : ''}>
                <td>{vaqtMatni(tl.vaqt)}</td>
                <td>{tl.xodim}</td>
                <td>{tl.zakaz_id
                  ? <button type="button" className="havola" onClick={() => onZakaz?.(tl.zakaz_id)}>{t('#{n}', { n: tl.zakaz_raqami })} {tl.mijoz}</button>
                  : (tl.izoh || '—')}</td>
                <td>{serverNomi(tl.tur)}{tl.tasdiq === 'kelmadi' ? ` · ${t('rahbar: kelmadi')}` : tl.tasdiq === 'kutilmoqda' ? ` · ${t('tasdiq kutilmoqda')}` : ''}</td>
                <td className="ong">{som(tl.summa)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </details>
  )
}

// FT-15.1: oy oxirida har bir sotuvchi uchun tayyor bonus summasi (funksiya sozlamalarda yoqiladi).
// Kanvas (HisobotBonusShisha): 4 ko'rsatkich; chapda «Sotuvchilar bo'yicha» (qator ochilsa — zakazlari), o'ngda «Formula» (tanlangan
// sotuvchi: ijara × stavka = bonus) va «Qoidalar».
function Bonus({ onBolim }) {
  const [oy, setOy] = useState(() => OyTanlash.joriy())
  const [d, setD] = useState(null)
  const [xato, setXato] = useState('')
  const [ochiq, setOchiq] = useState(null)  // zakazlari ko'rsatilayotgan sotuvchi

  useEffect(() => {
    let bekor = false
    bonusHisobot(oy).then((r) => { if (!bekor) { setD(r); setXato('') } }).catch((e) => { if (!bekor) setXato(xatoMatni(e)) })
    return () => { bekor = true }
  }, [oy])

  // O'chiq bo'lsa — bo'sh holat paneli: nima ekani va qayerda yoqiladi (B-22)
  if (d && !d.yoqilgan) {
    return (
      <section className="blok stack r2-bosh-holat bonus-ochiq-emas">
        <h3 className="sanoq-panel-nom"><NavIkona nom="sovga" className="tugma-ikon" />{t("Sotuvchi bonusi o'chirilgan")}</h3>
        <p className="malumot">{t("Yoqilsa, har oy har bir sotuvchi uchun tayyor bonus summasi shu yerda chiqadi: to'ydan keyin libos qaytarib olingan zakazlardan siz belgilagan foiz. Bonus foydadan avtomatik ayiriladi.")}</p>
        {onBolim
          ? <button type="button" className="ikkinchi" onClick={() => onBolim('sozlamalar:bonus')}>{t('Sozlamada yoqish')}</button>
          : <p className="malumot">{t('Yoqish: Sozlama → «Sotuvchi bonusi».')}</p>}
      </section>
    )
  }
  const sotuvchilar = d ? [...d.sotuvchilar].sort((a, b) => b.bonus - a.bonus) : []
  const zakazlar = sotuvchilar.reduce((s, q) => s + q.zakazlar, 0)
  const ijara = sotuvchilar.reduce((s, q) => s + q.tushum, 0)
  // Stavka oy o'rtasida emas, xodim roli o'zgarganda farq qilishi mumkin — qatorda o'sha zakazlarda amal qilgan foiz(lar)
  const stavka = (qq) => {
    const f = [...new Set(qq.flatMap((q) => q.zakaz_royxati.map((z) => Number(z.foiz))))]
    return f.length ? f.sort((a, b) => a - b).join('/') : Number(d?.foiz ?? 0)
  }
  const foiz = stavka(sotuvchilar)
  const formula = sotuvchilar.find((q) => q.id === ochiq) || sotuvchilar.find((q) => q.zakazlar > 0)
  return (
    <div className="stack">
      {d && (
        <section className="dash-kpi libos-kpi" aria-label={t("Bonus ko'rsatkichlari")}>
          <KpiFiltr nom={t('Hisobga kirgan zakazlar')} son={zakazlar} ikon="hujjat" rang="kok" izoh={t('libos shu oyda qaytarilgan')} />
          <KpiFiltr nom={t("Ular bo'yicha ijara")} son={kpiPul(ijara)} ikon="hamyon" rang="tilla" izoh={t('zakazlar summasi')} />
          <KpiFiltr nom={t('Bonus stavkasi')} son={`${foiz}%`} ikon="foiz" rang="pushti"
            pastki={onBolim ? <button type="button" className="kpi-pastki" onClick={() => onBolim('sozlamalar:bonus')}>{t('Sozlamada')}</button> : <small>{t('Sozlamada')}</small>} />
          <KpiFiltr nom={t('Jami bonus')} son={kpiPul(d.jami)} ikon="bajarildi" rang="yashil" izoh={t('foydadan ayiriladi')} />
        </section>
      )}
      <div className="xarajat-ikki">
        <section className="blok xarajat-panel" aria-label={t("Sotuvchilar bo'yicha")}>
          <div className="sanoq-panel-bosh">
            <h3 className="sanoq-panel-nom"><Belgi nom="mijoz" className="tugma-ikon" />{t("Sotuvchilar bo'yicha")}</h3>
            <OyTanlash value={oy} onChange={(v) => { setOy(v); setOchiq(null) }} />
          </div>
          {xato && <p className="xato">{xato}</p>}
          {d && (
            <table className="soz-jadval bonus-jadval">
              <thead><tr><th>{t('Sotuvchi')}</th><th className="ong">{t('Zakazlar')}</th><th className="ong">{t('Ijara')}</th><th className="ong">{t('Stavka')}</th><th className="ong">{t('Bonus')}</th></tr></thead>
              <tbody>
                {sotuvchilar.map((q) => (
                  <Fragment key={q.id}>
                    <tr className={ochiq === q.id ? 'tanlangan' : ''}>
                      <td>{q.zakazlar > 0
                        ? (
                          <button type="button" className="bonus-ism" aria-expanded={ochiq === q.id} onClick={() => setOchiq(ochiq === q.id ? null : q.id)}>
                            <NavIkona nom="ong" className={`tugma-ikon bonus-chevron${ochiq === q.id ? ' ochiq' : ''}`} />
                            <span className="soz-avatar" aria-hidden="true">{q.ism.split(/\s+/).slice(0, 2).map((s) => s[0]).join('').toUpperCase()}</span>
                            <b>{q.ism}</b>
                          </button>
                        )
                        : <span className="bonus-ism"><span className="bonus-chevron-joy" /><span className="soz-avatar" aria-hidden="true">{q.ism[0]?.toUpperCase()}</span><b>{q.ism}</b></span>}</td>
                      <td className="ong">{q.zakazlar}</td><td className="ong">{guruhla(q.tushum)}</td><td className="ong">{stavka([q])}%</td>
                      <td className="ong"><b className="bonus-summa">{guruhla(q.bonus)}</b></td>
                    </tr>
                    {ochiq === q.id && (
                      <tr className="bonus-ichki"><td colSpan={5}>
                        <table className="soz-jadval">
                          <thead><tr><th>{t('Zakaz')}</th><th>{t('Mijoz')}</th><th>{t('Qaytdi')}</th><th className="ong">{t('Ijara')}</th><th className="ong">{t('Bonus')}</th></tr></thead>
                          <tbody>
                            {q.zakaz_royxati.map((z) => (
                              <tr key={z.zakaz_id}>
                                <td><b>#{z.raqam}</b></td><td>{z.mijoz}</td><td className="soz-mute">{sanaMatni(z.qaytarilgan)}</td>
                                <td className="ong">{guruhla(z.summa)}</td><td className="ong"><b className="bonus-summa">{guruhla(z.bonus)}</b></td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </td></tr>
                    )}
                  </Fragment>
                ))}
              </tbody>
              <tfoot><tr><td>{t('Jami')}</td><td className="ong">{zakazlar}</td><td className="ong">{guruhla(ijara)}</td><td className="ong">{foiz}%</td>
                <td className="ong"><b className="bonus-summa">{guruhla(d.jami)}</b></td></tr></tfoot>
            </table>
          )}
          <p className="aks-t-izoh"><NavIkona nom="yordam" className="tugma-ikon" />{t("Sotuvchi ismini bosing — har bir zakaz va undan chiqqan bonus ko'rinadi.")}</p>
        </section>
        <div className="sanoq-ustun">
          {formula && (
            <section className="blok xarajat-panel" aria-label={t('Formula')}>
              <div className="sanoq-panel-bosh"><h3 className="sanoq-panel-nom"><Belgi nom="son" className="tugma-ikon" />{t('Formula')}</h3><small>{formula.ism}</small></div>
              <div className="bonus-formula">
                <small>{guruhla(formula.tushum)} × {stavka([formula])}% =</small>
                <b>{som(formula.bonus)}</b>
              </div>
              <div className="aks-t-q"><span>{t('Foydadan ayiriladi')}</span><b>{t("zakaz qaytgan oyda, o'zi")}</b></div>
              <p className="soz-izoh">{t('Bonusni berganingizda xarajatga qayta yozmang — u allaqachon hisobda.')}</p>
            </section>
          )}
          <section className="blok xarajat-panel" aria-label={t('Qoidalar')}>
            <h3 className="sanoq-panel-nom"><NavIkona nom="hujjat" className="tugma-ikon" />{t('Qoidalar')}</h3>
            <ul className="bonus-qoidalar">
              <li>{belgili(t('Bonus shu oyda *libosi qaytarib olingan* zakazlardan hisoblanadi.'), 'b')}</li>
              <li>{t('Qaytarilgan zakaz bekor qilinmaydi — bonus keyin kamaymaydi.')}</li>
              <li>{t('Bonus foydadan avtomatik ayiriladi — «Oylik foyda» da alohida qator.')}</li>
            </ul>
            {onBolim && <button type="button" className="havola" onClick={() => onBolim('sozlamalar:bonus')}>{t("Stavkani o'zgartirish — Sozlama →")}</button>}
          </section>
        </div>
      </div>
    </div>
  )
}
