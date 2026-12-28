import { faqatOzgargan } from '../ozgargan'
import { Fragment, useCallback, useEffect, useRef, useState } from 'react'
import useOxirgi from '../oxirgi'
import useBand from '../components/useBand'
import Info from '../components/Info'
import NavIkona from '../components/NavIkona'
import Oyna from '../components/Oyna'
import RasmBlok from '../components/RasmBlok'
import Tasdiq from '../components/Tasdiq'
import RasmTanlash from '../components/RasmTanlash'
import TamirBlok from '../components/TamirBlok'
import AksessuarBolimi from './AksessuarBolimi'
import LibosSanogi from './LibosSanogi'
import YetkazibBeruvchilar from './YetkazibBeruvchilar'
import ToplamTasdiq, { jamiBolinadi } from '../components/ToplamTasdiq'
import LibosKopAmal from '../components/LibosKopAmal'
import Xaridlar from '../components/Xaridlar'
import Tasir, { useXaridOylari } from '../components/Tasir'
import { birlashtir, filialTasiri, holatTasiri, kategoriyaTasiri, narxTasiri, tannarxTasiri, yetkazibTasiri } from '../tasir'
import XaridTolovi, { TOLOV_BOSH, tolovQiymati } from '../components/XaridTolovi'
import {
  filiallar, kategoriyalar, kategoriyaOchir, kategoriyaOzgartir, kategoriyaYarat, keyingiArtikul, libosOzgartir, libosPasport, libosRad, libosTarix, libosTasdiq, libosYarat, liboslar, liboslarOmmaviy, liboslarOmmaviyBor, libosToplamlari, rasmYukla, som, xatoMatni, yetkazibBeruvchilar, guruhla,
} from '../api'
import { bugunIso, kunlarSoni, oyKunliToliq } from '../components/kalendar/sana'
import { belgili, t, tn } from '../lugat'
import SummaInput from '../components/SummaInput'
import StandartRasm from '../components/StandartRasm'
import { Belgi } from '../components/ZakazQatorlari'
import { BoshAmal, BoshXulosa } from '../components/BoshJoy'
import { filialniTanla, useFilialdaSaqla } from '../components/FilialTanlov'
import { harakatNomi, qiymat } from '../components/Jurnal'

// Ro'yxatda odatda faqat ishlaydigan liboslar; sotilgan/arxiv — holat filtri bilan
const NOFAOL = ['sotildi', 'hisobdan_chiqarildi', 'arxiv']
// «Bo'sh» — ijaraga tayyor: holati bo'sh va hozir mijozda emas. «Mijozda» — berilgan zakazda (B-02)
const HOLAT_FILTR = [['', t('Faol liboslar')], ['bosh', t('Ijaraga tayyor')], ['mijozda', t('Mijozda')], ['xizmatda', t("Ta'mir yoki tozalashda")],
  ['tamirda', t("Ta'mirda")], ['tozalashda', t('Tozalashda')], ['sotildi', t('Sotilgan')], ['arxiv', t('Arxiv')], ['hammasi', t('Hammasi')]]
// Faqat rahbarga: kamchiligi bor liboslar (tannarx yo'q, rasm nisbati mos emas)
const RAHBAR_FILTR = [['tannarxsiz', t('Tannarxi kiritilmagan')], ['rasm', t('Rasmi 2:3 emas')]]
const mosHolat = (l, holat) => {
  if (holat === 'hammasi') return true
  if (holat === 'mijozda') return l.mijozda
  if (holat === 'bosh') return l.holat === 'bosh' && !l.mijozda
  if (holat === 'xizmatda') return ['tamirda', 'tozalashda'].includes(l.holat)
  if (holat === 'tannarxsiz') return l.tannarx == null && !NOFAOL.includes(l.holat)
  if (holat === 'rasm') return l.standart_emas > 0 && !NOFAOL.includes(l.holat)
  return holat ? l.holat === holat : !NOFAOL.includes(l.holat)
}
const kunOy = (s) => (s ? String(s).slice(5, 10).split('-').reverse().join('.') : '')
// Kanvas saralashlari: artikul (standart), ko'p ijaraga berilgan (shu oy), narx, eng yaqin bron
const TARTIBLAR = [['artikul', t("Artikul bo'yicha")], ['kop', t("Ko'p ijaraga berilgan")], ['narx', t('Narxi qimmatdan')], ['bron', t('Yaqin bron')]]
// Artikul — raqami bilan: LB2, LB10, LB100 (oddiy matn tartibida LB10 LB100 LB2 bo'lardi — oraliq bilan qo'shilganda chalkash)
const artikulTartib = (a, b) => String(a.artikul).localeCompare(String(b.artikul), 'uz', { numeric: true, sensitivity: 'base' })
function saralash(royxat, tartib) {
  if (tartib === 'kop') return [...royxat].sort((a, b) => (b.bu_oy || 0) - (a.bu_oy || 0))
  if (tartib === 'narx') return [...royxat].sort((a, b) => b.ijara_narxi - a.ijara_narxi)
  if (tartib === 'bron') return [...royxat].sort((a, b) => String(a.keyingi_bron || '9999').localeCompare(String(b.keyingi_bron || '9999')))
  return [...royxat].sort(artikulTartib)
}
// «Tasdiq kutmoqda»: ko'plab qo'shilganda (masalan, 101 ta) hammasi birdan chizilmaydi — har biri o'z rasmlarini so'raydi
// va katalog ro'yxati pastda qolib ketadi. Avval shuncha, qolgani «Yana N ta» bilan ochiladi.
const KUTAYOTGAN_KORSAT = 5
// «bugun», «ertaga» yoki «15 noyabr»
function kunMatni(sana) {
  const d = kunlarSoni(bugunIso(), sana)
  if (d === 0) return t('bugun')
  if (d === 1) return t('ertaga')
  const [, m, k] = String(sana).split('-').map(Number)
  return `${k} ${oyKunliToliq(m - 1)}`
}
// kartada «Bron» belgisi — bron bugun yoki ertaga bo'lsa (sotuvchi libosni boshqaga va'da qilmasin)
const yaqinBron = (sana) => Boolean(sana) && kunlarSoni(bugunIso(), sana) <= 1
// O'lchamlar: raqamlilari o'sish tartibida, keyin harfli (S, M, L…)
const olchamTartib = (a, b) => (Number.isNaN(+a) - Number.isNaN(+b)) || (+a - +b) || a.localeCompare(b)
// «i» matnlari: qo'shish va tahrirlash formalarida bir xil
// Garov libosda yozilmaydi (egasi, 2026-12-15): summa zakaz ochilganda kelishiladi (YangiZakaz), pul berishda olinadi
const TANNARX_INFO = t("Libosni sotib olishga ketgan pul. Faqat rahbarga ko'rinadi. «Qaysi libos o'zini oqladi» hisobotidagi qoplash (tushum ÷ tannarx) va yetkazib beruvchiga qarz shundan hisoblanadi.")
// Juda kichik narx (masalan, 5 so'm) odatda nol tushib qolgani — saqlashni to'xtatmaydi, faqat ko'zga tashlanadi
// (jonli sinov, 2026-11-30: «5» yozilib, libos 5 so'mlik bo'lib qoldi)
function KichikNarx({ f }) {
  const kichik = [['ijara_narxi', t('ijara narxi')], ['tannarx', t('tannarx')]]
    .filter(([k]) => Number(f[k]) > 0 && Number(f[k]) < 1000).map(([, nom]) => nom)
  if (!kichik.length) return null
  return <p className="ogoh-matn" role="status">{t("Juda kichik summa: {nima} 1 000 so'mdan kam. Nol tushib qolmadimi?", { nima: kichik.join(', ') })}</p>
}

const TOLANDI_INFO = t("Yetkazib beruvchiga hozir berilgan pul. Bo'sh qoldirsangiz — tannarx to'liq to'langan deb yoziladi; kamroq yozsangiz, qolgani unga qarz bo'lib turadi. Bu pul kassadan chiqmaydi.")
const bugunIsoK = () => { const d = new Date(); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}` }
const kunFarqi = (s) => Math.round((new Date(`${bugunIsoK()}T00:00:00`) - new Date(`${s}T00:00:00`)) / 864e5)
const holatSinfi = (h) => ({ bosh: 'bron', tamirda: 'qarz', tozalashda: 'vaqtinchalik', tasdiq_kutilmoqda: 'vaqtinchalik' }[h] || 'qaytarildi')
const HOLAT = {
  bosh: t("Bo'sh"), tasdiq_kutilmoqda: t('Tasdiq kutilmoqda'), tozalashda: t('Tozalashda'), tamirda: t("Ta'mirda"),
  sotildi: t('Sotildi'), hisobdan_chiqarildi: t('Hisobdan chiqarildi'), arxiv: t('Arxiv'),
}

// 4.3: katalog. Tannarx faqat rahbarga ko'rinadi; sotuvchi qo'shgan libos rahbar tasdig'ini kutadi (FT-3.6).
// `onZakaz` (ixtiyoriy) — pasportdagi «#98» zakaz kartasini ochadi; berilmasa raqam oddiy matn
// `yangiOch` — Dashboard «Tezkor amallar»dan kelinganda «Libos qo'shish» oynasi ochiq boshlanadi; oyna yopilgach
// `onYangiYopildi` App'dagi belgini tozalaydi (ichki bo'lim almashib Liboslar qayta yaratilganda qayta ochilmasin)
export default function Katalog({ rahbar, bolim, onZakaz, yangiOch, onYangiYopildi, boshHolat }) {
  return (
    <div className="stack">
      {bolim === 'liboslar' ? <Liboslar rahbar={rahbar} boshHolat={boshHolat} onZakaz={onZakaz} yangiOch={yangiOch} onYangiYopildi={onYangiYopildi} /> : bolim === 'sanoq' ? <LibosSanogi />
        : bolim === 'yetkazib' && rahbar ? <YetkazibBeruvchilar /> : bolim === 'xaridlar' && rahbar ? <Xaridlar /> : <AksessuarBolimi rahbar={rahbar} />}
    </div>
  )
}

// Keng ekranda (≥1024 px) blok ekranning qolgan balandligiga cheklanadi va ichidan suriladi — sahifa joyida turadi,
// liboslar ro'yxat kabi yuqoriga suriladi (foydalanuvchi so'rovi). Torroq ekranda — oddiy sahifa.
function useEkrangaSigdir(ref, deps) {
  useEffect(() => {
    const hisobla = () => {
      const el = ref.current
      if (!el) return
      if (window.innerWidth < 1024) { el.style.maxHeight = ''; return }
      const tepa = el.getBoundingClientRect().top + window.scrollY
      el.style.maxHeight = `${Math.max(320, window.innerHeight - tepa - 28)}px`
    }
    hisobla()
    window.addEventListener('resize', hisobla)
    return () => window.removeEventListener('resize', hisobla)
  }, deps)  // eslint-disable-line react-hooks/exhaustive-deps
}

// Planshet va kompyuterda (≥700) Liboslar sahifasi «dastur kabi» joyida turadi (egasi, 2026-12-08: «Sahifa joyida turadi.
// Ko'ylaklar 3 ta 3 ta tepaga swipe bo'lib chiqadi»): ro'yxat oynasiga aynan 3 qator karta sig'adi (balandlik — `--libos-qator`),
// har 3-qator boshida snap nuqtasi — bir surish keyingi 3 qatorni chiqaradi (past ekranda 2 yoki 1). Ustunlar soni CSS grididan
function useUchtalab(ref, deps) {
  useEffect(() => {
    const el = ref.current
    if (!el) return undefined
    const hisobla = () => {
      const kartalar = [...el.querySelectorAll(':scope > .libos-karta')]
      if (window.innerWidth < 700) { el.style.removeProperty('--libos-qator'); kartalar.forEach((k) => { k.style.scrollSnapAlign = '' }); return }
      const cs = getComputedStyle(el)
      const gap = parseFloat(cs.rowGap) || 0
      const ichki = el.clientHeight - (parseFloat(cs.paddingTop) || 0) - (parseFloat(cs.paddingBottom) || 0)
      // sig'ganicha qator (ko'pi bilan 4; egasi, 2026-12-09: «ko'ylaklarning ko'prog'i ko'rinsin»); karta 150 px dan,
      // bitta keng ustunda (tik planshet) — 140 px dan pastga tushmaydi
      const ustun = Math.max(1, cs.gridTemplateColumns.split(' ').filter(Boolean).length)
      const eng = ustun === 1 ? 140 : 150
      const qator = Math.max(1, Math.min(4, Math.floor((ichki + gap) / (eng + gap))))
      el.style.setProperty('--libos-qator', `${Math.max(eng, Math.floor((ichki - (qator - 1) * gap) / qator))}px`)
      kartalar.forEach((k, i) => { k.style.scrollSnapAlign = Math.floor(i / ustun) % qator === 0 ? 'start' : '' })
    }
    hisobla()
    const ro = new ResizeObserver(hisobla)
    ro.observe(el)
    return () => ro.disconnect()
  }, deps)  // eslint-disable-line react-hooks/exhaustive-deps
}

function Liboslar({ rahbar, onZakaz, yangiOch, onYangiYopildi, boshHolat }) {
  const torRef = useRef(null)
  const filtrRef = useRef(null)
  const [royxat, setRoyxat] = useState([])
  const [kats, setKats] = useState([])
  const [q, setQ] = useState('')
  const [tanlangan, setTanlangan] = useState(null)
  const [fil, setFil] = useState([])
  const [kat, setKat] = useFilialdaSaqla('katalog:kat', '')  // filial almashganda filtrlar saqlanadi
  const [holat, setHolat] = useFilialdaSaqla('katalog:holat', boshHolat || '')  // xodim bosh sahifasidagi karta bosilsa — shu holat bilan ochiladi
  const [tartib, setTartib] = useFilialdaSaqla('katalog:tartib', 'artikul')  // kanvas: «Ko'p ijaraga berilgan» va boshqa saralashlar
  const [olcham, setOlcham] = useFilialdaSaqla('katalog:olcham', '')
  const [oyna, setOyna] = useState(yangiOch ? 'yangi' : null) // 'yangi' | 'kategoriya' | null
  const [qoshishRejimi, setQoshishRejimi] = useState('bitta') // «Libos qo'shish» oynasida: 'bitta' | 'kop' (oraliq)
  const [kutayotganHammasi, setKutayotganHammasi] = useState(false) // «Tasdiq kutmoqda» to'liq ochilganmi
  const [kutayotganOchiq, setKutayotganOchiq] = useState(false) // sotuvchida «Rahbar tasdig'ini kutmoqda» ro'yxati ochiqmi
  // Belgilash rejimi (rahbar): kartalarni belgilab, ularga bitta amal — narx, kategoriya, holat, filial, yetkazib beruvchi
  const [belgiRejim, setBelgiRejim] = useState(false)
  const [belgi, setBelgi] = useState(() => new Map()) // id → libos
  const [amalOyna, setAmalOyna] = useState(false)
  // belgilangan libos qidiruv natijasidan chiqib ketsa ham amalga kiradi («5 ta belgilandi» — amal ham 5 tasiga)
  const belgiAlmashtir = (l) => setBelgi((b) => { const n = new Map(b); if (n.has(l.id)) n.delete(l.id); else n.set(l.id, l); return n })
  const belgidanChiq = () => { setBelgiRejim(false); setBelgi(new Map()) }
  useEffect(() => { if (yangiOch && oyna !== 'yangi') onYangiYopildi?.(false) }, [yangiOch, oyna, onYangiYopildi])
  const [joriyFil, setJoriyFil] = useState(null)  // shu qurilma filiali — ko'plab qo'shishda odatiy tanlov
  const [qotirilgan, setQotirilgan] = useState(false)  // filial logini bilan kirgan qurilma — filtr tanlovi yo'q
  useEffect(() => { filiallar().then((r) => { setFil(r.filiallar); setJoriyFil(r.joriy ?? null); setQotirilgan(Boolean(r.qotirilgan)) }).catch(() => {}) }, [])
  const [ybs, setYbs] = useState([])  // yetkazib beruvchilar (faqat rahbar)
  useEffect(() => { if (rahbar) yetkazibBeruvchilar().then(setYbs).catch(() => {}) }, [rahbar])
  const [xabar, setXabar] = useState({ turi: '', matn: '' })

  const [toplamlar, setToplamlar] = useState([])  // tasdiq kutayotgan to'plamlar (ko'plab qo'shilganlar) — rahbarda guruhlanadi
  const oxirgi = useOxirgi()
  // filial — rahbarning yuqori paneldagi filtri (server o'zi qo'llaydi)
  const yukla = useCallback(() => oxirgi(Promise.all([liboslar({ q: q || undefined }), kategoriyalar(),
    rahbar ? libosToplamlari().catch(() => []) : []]), ([l, k, tp]) => { setRoyxat(l); setKats(k); setToplamlar(tp) }), [oxirgi, q, rahbar])
  useEffect(() => { yukla().catch((e) => setXabar({ turi: 'xato', matn: xatoMatni(e) })) }, [yukla])

  const bajar = async (fn, ok) => {
    setXabar({ turi: '', matn: '' })
    try {
      await fn()
      setXabar({ turi: 'ok', matn: typeof ok === 'function' ? ok() : ok })
      await yukla().catch(() => {})  // (747) amal bajarildi: qayta yuklash xatosi uni «xato» qilmasin — forma to'lgan qolib, qayta bosilsa ikki marta yozilardi
      return true
    } catch (e) {
      setXabar({ turi: 'xato', matn: xatoMatni(e) })
      return false
    }
  }

  useEkrangaSigdir(filtrRef, [royxat.length, xabar.matn])
  const kutayotgan = royxat.filter((l) => l.holat === 'tasdiq_kutilmoqda').sort(artikulTartib)
  // rahbarda ko'plab qo'shilganlar to'plam bo'yicha guruhlanadi (birdan tasdiqlanadi); qolgani — bittalab formalar
  const toplamGuruhlari = rahbar ? toplamlar.map((tp) => ({ tp, l: kutayotgan.filter((x) => x.toplam === tp.id) })).filter((g) => g.l.length) : []
  const guruhdagi = new Set(toplamGuruhlari.flatMap((g) => g.l.map((x) => x.id)))
  const bittalab = kutayotgan.filter((l) => !guruhdagi.has(l.id))
  // To'plamsiz kutayotganlar (to'plam yozilishidan oldin qo'shilgan yoki bittalab qo'shilganlar) ham ikkitadan ko'p
  // bo'lsa — bitta jadvalda birdan tasdiqlanadi: avval 100 ta libos uchun 100 ta alohida forma chiqardi (345)
  const yakkaJadval = rahbar && bittalab.length > 1
  const qoshganlar = new Set(bittalab.map((l) => l.qoshgan || ''))
  const yakkaToplam = yakkaJadval ? { qoshgan: qoshganlar.size === 1 ? [...qoshganlar][0] : '' } : null
  const sahifali = rahbar ? (yakkaJadval ? [] : bittalab) : kutayotgan
  const korinadiganKutayotgan = kutayotganHammasi ? sahifali : sahifali.slice(0, KUTAYOTGAN_KORSAT)
  const kutayotganTugma = sahifali.length > KUTAYOTGAN_KORSAT && (
    <button type="button" className="havola" aria-expanded={kutayotganHammasi} onClick={() => setKutayotganHammasi(!kutayotganHammasi)}>
      {kutayotganHammasi ? t("Kamroq ko'rsatish") : tn(sahifali.length - KUTAYOTGAN_KORSAT, "Yana {n} ta libos — ko'rsatish")}
    </button>
  )
  const libosKats = kats.filter((k) => k.turi === 'libos')
  const katalogda = royxat.filter((l) => l.holat !== 'tasdiq_kutilmoqda')
  const faol = katalogda.filter((l) => !NOFAOL.includes(l.holat))
  const korinadi = saralash(katalogda.filter((l) => (!kat || l.kategoriya === kat) && (!olcham || l.olcham === olcham) && mosHolat(l, holat)), tartib)
  useUchtalab(torRef, [korinadi.map((l) => l.id).join(','), tanlangan, xabar.matn, kutayotganHammasi])
  const katNomlari = [...new Set(katalogda.map((l) => l.kategoriya))].sort()
  const olchamlar = [...new Set(faol.map((l) => (l.olcham || '').trim()).filter(Boolean))].sort(olchamTartib)
  const mijozda = faol.filter((l) => l.mijozda).length
  const tayyor = faol.filter((l) => l.holat === 'bosh' && !l.mijozda).length
  // Filtr ustuni sonlari — boshqa tanlangan filtrlar hisobga olingan holda (kategoriya: holat+o'lcham; holat: kategoriya+o'lcham)
  const katSoni = (k) => katalogda.filter((l) => (!k || l.kategoriya === k) && (!olcham || l.olcham === olcham) && mosHolat(l, holat)).length
  const holatSoni = (h) => katalogda.filter((l) => (!kat || l.kategoriya === kat) && (!olcham || l.olcham === olcham) && mosHolat(l, h)).length
  const holatFiltrlari = [...HOLAT_FILTR, ...(rahbar ? RAHBAR_FILTR : [])]
  const tannarxsiz = rahbar ? faol.filter((l) => l.tannarx == null).length : 0
  const rasmiMosEmas = rahbar ? faol.filter((l) => l.standart_emas > 0).length : 0

  return (
    <div className="stack libos-sahifa">
      {/* Bo'lim boshidagi xulosa (kanvas «25 ta libos · bugun 14 tasi bo'sh») */}
      {faol.length > 0 && <BoshXulosa>{`${tn(faol.length, '{n} ta libos')} · ${t('ijaraga tayyor: {n}', { n: tayyor })}${mijozda ? `, ${t('mijozda: {n}', { n: mijozda })}` : ''}`}</BoshXulosa>}
      {/* libos ochiq bo'lsa xabar uning ichida chiqadi — tugmalar pastda, tepadagi xabar ko'rinmay qolardi */}
      {xabar.matn && tanlangan === null && <p className={`amal-xabar${xabar.turi === 'xato' ? ' xato' : ''}`}>{xabar.matn}</p>}

      {/* (300) 4 ko'rsatkich kartasi olib tashlandi: Dashboard'dagi «Liboslar holati» bilan bir xil edi va katalogga joy qoldirmasdi
          (egasi, 2026-12-10: «Dashboardda bor ma'lumotlar takrorlangan»). Holat bo'yicha filtr — asboblar qatoridagi tanlovda (sonlari bilan) */}
      {/* Kamchiliklar kartochkalarda emas — statlar ostida bitta qator (B-13, B-17) */}
      {(tannarxsiz > 0 || rasmiMosEmas > 0) && !(rahbar && kutayotgan.length > 0) && (
        <p className="malumot r2-katalog-eslatma">
          {tannarxsiz > 0 && <span>{tn(tannarxsiz, '{n} ta libosning tannarxi kiritilmagan')} <button type="button" className="havola" onClick={() => setHolat('tannarxsiz')}>{t("Ko'rsatish")}</button></span>}
          {rasmiMosEmas > 0 && <span>{tn(rasmiMosEmas, '{n} ta libosning rasmini tik (2:3) qilib qayta olish kerak')} <button type="button" className="havola" onClick={() => setHolat('rasm')}>{t("Ko'rsatish")}</button></span>}
        </p>
      )}

      {/* C-25: sotuvchi ham ko'radi — o'zi qo'shgan libos «yo'qolib qolmaydi» va takror qo'shilmaydi; rahbarda — tasdiq yoki rad */}
      {/* (298) egasi (2026-12-10, planshet: «asosiy kontekst uchun joy kam, vidjetlarga ko'p joy berilgan»): rahbarda ham
          «Tasdiq kutmoqda» bitta qator — formalar «Ko'rib chiqish» bosilganda; avval 100 ta libos formasi katalogni ekrandan surib yuborardi */}
      {kutayotgan.length > 0 && (rahbar ? (
        <section className={`blok diqqat-blok r3k-kutayotgan${kutayotganOchiq ? '' : ' yopiq'}`}>
          <div className="r3k-qator">
            <h3>{t('Tasdiq kutmoqda ({n})', { n: kutayotgan.length })}<small className="malumot">{t('narx va tannarxni kiritib tasdiqlang')}</small></h3>
            {/* (301) egasi: «rahbarniki ham xodimniki kabi ko'proq libos ko'rinsin» — kamchilik eslatmalari alohida qator emas, shu qatorda */}
            {(tannarxsiz > 0 || rasmiMosEmas > 0) && (
              <span className="r3k-eslatma">
                {tannarxsiz > 0 && <button type="button" className="havola" title={tn(tannarxsiz, '{n} ta libosning tannarxi kiritilmagan')} onClick={() => setHolat('tannarxsiz')}>{t('Tannarxi kiritilmagan')}: {tannarxsiz}</button>}
                {rasmiMosEmas > 0 && <button type="button" className="havola" title={tn(rasmiMosEmas, '{n} ta libosning rasmini tik (2:3) qilib qayta olish kerak')} onClick={() => setHolat('rasm')}>{t('Rasmi 2:3 emas')}: {rasmiMosEmas}</button>}
              </span>
            )}
            <button type="button" className="havola" aria-expanded={kutayotganOchiq} onClick={() => setKutayotganOchiq(!kutayotganOchiq)}>
              {kutayotganOchiq ? t('Yopish') : t("Ko'rib chiqish")}
            </button>
          </div>
          {kutayotganOchiq && (<>
            <p className="malumot">
              {t("Har bir libos uchun 3–5 ta rasm yuklang (old, yon, orqa, tafsilot). Tik (2:3) rasm eng yaxshi ko'rinadi.")}{' '}
              {t("Kamera yoki telefon rasmini to'g'ridan-to'g'ri yuklang — tizim uni o'zi 2:3 ga keltiradi va kichraytiradi.")}
            </p>
            {toplamGuruhlari.map(({ tp, l: ls }) => (
              <ToplamTasdiq key={tp.id} toplam={tp} liboslar={ls} ybs={ybs} onRasm={yukla} onBajar={bajar} xato={xabar.turi === 'xato' ? xabar.matn : ''} />
            ))}
            {yakkaJadval && <ToplamTasdiq key={`yakka-${bittalab.map((l) => l.id).join(',')}`} toplam={yakkaToplam} liboslar={bittalab} ybs={ybs} onRasm={yukla} onBajar={bajar} xato={xabar.turi === 'xato' ? xabar.matn : ''} />}
            {korinadiganKutayotgan.map((l) => (
              <TasdiqForma key={l.id} libos={l} rahbar={rahbar} onRasm={yukla} xato={xabar.turi === 'xato' ? xabar.matn : ''}
                onYuborish={(b) => bajar(() => libosTasdiq(l.id, b), t('{a} katalogga chiqdi.', { a: l.artikul }))}
                onRad={(sabab) => bajar(() => libosRad(l.id, sabab), t("{a} rad etildi — arxivga o'tdi.", { a: l.artikul }))} />
            ))}
            {kutayotganTugma}
          </>)}
        </section>
      ) : (
        // egasi (2026-12-09): «juda muhim emas» — sotuvchida bitta ixcham qator, ro'yxat faqat «Ko'rsatish» bosilganda
        <section className={`blok diqqat-blok r3k-kutayotgan${kutayotganOchiq ? '' : ' yopiq'}`}>
          <div className="r3k-qator">
            <h3>{t("Rahbar tasdig'ini kutmoqda ({n})", { n: kutayotgan.length })}</h3>
            <button type="button" className="havola" aria-expanded={kutayotganOchiq} onClick={() => setKutayotganOchiq(!kutayotganOchiq)}>
              {kutayotganOchiq ? t('Yopish') : t("Ko'rsatish")}
            </button>
          </div>
          {kutayotganOchiq && (<>
            <p className="malumot">{t("Bu liboslar rahbar narx va tannarxni tasdiqlagach katalogga chiqadi. Qayta qo'shmang.")}</p>
            <ul>
              {korinadiganKutayotgan.map((l) => (
                <li key={l.id}><b>{l.artikul}</b> {l.nomi}<span className="malumot"> · {l.kategoriya}{l.olcham ? `, ${l.olcham}` : ''} · {t("qo'shdi: {ism}", { ism: l.qoshgan || '—' })}</span></li>
              ))}
            </ul>
            {kutayotganTugma}
          </>)}
        </section>
      ))}

      {oyna === 'yangi' && (
        <Oyna sarlavha={t("Libos qo'shish")} onYop={() => setOyna(null)} yon ikon="katalog"
          xato={qoshishRejimi !== 'kop' && xabar.turi === 'xato' ? xabar.matn : ''} /* ko'plabda OmmaviyForma o'zi ko'rsatadi */
          izoh={qoshishRejimi === 'kop'
            ? (rahbar ? t('Narx va tannarx kiritilsa — darhol katalogga chiqadi') : t('Rahbar narx va tannarxni tasdiqlagach katalogga chiqadi'))
            : (rahbar ? t("Rahbar qo'shgani darhol katalogga chiqadi") : t('Rahbar narx va tannarxni tasdiqlagach katalogga chiqadi'))}>
          {/* Bittalab (to'liq forma) yoki ko'plab: prefiks + raqamlar oralig'i, masalan LB100 dan LB200 gacha */}
          <div className="hisobot-chiplar lf-rejim" role="radiogroup" aria-label={t("Qanday qo'shiladi")}>
            {[['bitta', t('Bittalab')], ['kop', t("Ko'plab (raqamlar oralig'i)")]].map(([k, nom]) => (
              <button key={k} type="button" role="radio" aria-checked={qoshishRejimi === k} className={qoshishRejimi === k ? 'faol' : ''}
                onClick={() => setQoshishRejimi(k)}>{nom}</button>
            ))}
          </div>
          {qoshishRejimi === 'kop' ? (
            <OmmaviyForma kats={libosKats} rahbar={rahbar} ybs={ybs} fil={fil} joriyFil={joriyFil} onBekor={() => setOyna(null)} serverXato={xabar.turi === 'xato' ? xabar.matn : ''}
              onYuborish={async (b) => {
                let n = null
                const ok = await bajar(async () => { n = await liboslarOmmaviy(b) }, '')
                if (ok && n) {
                  const qayer = n.holat === 'bosh' ? t('katalogga tushdi')
                    : n.holat === 'aralash' ? t("{a} tasi katalogga tushdi, {b} tasi «Tasdiq kutmoqda» ro'yxatida (narx yoki tannarx yo'q)", { a: n.katalogda, b: n.kutmoqda })
                    : rahbar ? t("«Tasdiq kutmoqda» ro'yxatiga tushdi — narx va tannarxni kiritib tasdiqlang") : t("rahbar tasdig'iga yuborildi")
                  setXabar({ turi: 'ok', matn: tn(n.qoshildi, "{n} ta libos ({a} — {b}) «{kat}» kategoriyasiga qo'shildi va {qayer}.", { a: n.birinchi, b: n.oxirgi, kat: n.kategoriya, qayer })
                    + (n.otkazildi.length ? ` ${tn(n.otkazildi.length, "{n} tasi salonda allaqachon bor edi, o'tkazib yuborildi: {r}.", { r: `${n.otkazildi.slice(0, 10).join(', ')}${n.otkazildi.length > 10 ? ' …' : ''}` })}` : '') })
                  setOyna(null)
                }
                return ok
              }} />
          ) : (
          <LibosForma kats={libosKats} rahbar={rahbar} ybs={ybs} onBekor={() => setOyna(null)} xato={xabar.turi === 'xato' ? xabar.matn : ''}
            olchamlar={[...new Set(royxat.map((l) => l.olcham).filter(Boolean))].sort((a, b) => (Number(a) || 999) - (Number(b) || 999) || a.localeCompare(b)).slice(0, 8)}
            onYuborish={async (b, rasmlar) => {
              // libos saqlangach tanlangan rasmlar ketma-ket yuklanadi; birortasi o'tmasa — libos qoladi, xabarda aytiladi
              let otmadi = 0
              const ok = await bajar(async () => {
                const l = await libosYarat(b)
                for (const f of rasmlar) { try { await rasmYukla(l.id, f) } catch { otmadi++ } }
              }, rahbar ? t("Libos katalogga qo'shildi.") : t("Libos rahbar tasdig'iga yuborildi."))
              if (ok && otmadi) setXabar({ turi: 'xato', matn: tn(otmadi, "Libos qo'shildi, lekin {n} ta rasm yuklanmadi — libosni ochib qayta qo'shing.") })
              if (ok) setOyna(null)
              return ok
            }} />
          )}
        </Oyna>
      )}
      {rahbar && oyna === 'kategoriya' && (
        <Oyna sarlavha={t('Kategoriyalar ({n})', { n: kats.length })} onYop={() => setOyna(null)} xato={xabar.turi === 'xato' ? xabar.matn : ''}>
          <div className="stack">
            <KategoriyaForma onYuborish={(b) => bajar(() => kategoriyaYarat(b), t("Kategoriya qo'shildi."))} />
            {kats.map((k) => (
              <KategoriyaQator key={`${k.id}-${k.nomi}`} k={k}
                onSaqla={(nomi) => bajar(() => kategoriyaOzgartir(k.id, { nomi }), t("Kategoriya nomi o'zgartirildi."))}
                onOchir={() => bajar(() => kategoriyaOchir(k.id), t("Kategoriya o'chirildi."))} />
            ))}
            <p className="malumot">{t("Ichida libos yoki aksessuar bor kategoriya o'chirilmaydi.")}</p>
          </div>
        </Oyna>
      )}

      <div className="libos-joy">
      {/* Keng ekranda chapda filtr ustuni (maket: kategoriya, o'lcham, holat — yonida soni); torroqda — asboblar panelidagi tablar */}
      <aside className="blok libos-filtr-ustun" aria-label={t('Filtrlar')} ref={filtrRef}>
        <div className="libos-filtr-guruh">
          <h4>{t('Kategoriya')}{rahbar && <button type="button" className="havola libos-kat-tahrir" aria-label={t('Kategoriyalar')} title={t('Kategoriyalar')} onClick={() => setOyna('kategoriya')}><NavIkona nom="sozlamalar" className="tugma-ikon" /></button>}</h4>
          <ul>
            {[['', t('Hammasi')], ...katNomlari.map((k) => [k, k])].map(([k, nom]) => (
              <li key={k || 'hammasi'}>
                <button type="button" className="filtr-qator" aria-pressed={kat === k} onClick={() => setKat(k)}>
                  <span>{nom}</span><small>{katSoni(k)}</small>
                </button>
              </li>
            ))}
          </ul>
        </div>
        {olchamlar.length > 1 && (
          <div className="libos-filtr-guruh">
            <h4>{t("O'lcham")}</h4>
            <div className="r2-olcham-chiplar" role="group" aria-label={t("O'lcham")}>
              {['', ...olchamlar].map((o) => (
                <button key={o || 'hammasi'} type="button" className={`r2-chip${olcham === o ? ' faol' : ''}`} aria-pressed={olcham === o}
                  onClick={() => setOlcham(o)}>{o || t('Hammasi')}</button>
              ))}
            </div>
          </div>
        )}
        <div className="libos-filtr-guruh">
          <h4>{t('Holat')}</h4>
          <ul>
            {/* soni 0 bo'lganlar yashirin (tanlangani va «Faol»/«Hammasi»dan tashqari); «Ta'mir yoki tozalashda» — faqat kartada */}
            {holatFiltrlari.filter(([k]) => k !== 'xizmatda' && (k === holat || k === '' || k === 'hammasi' || holatSoni(k) > 0)).map(([k, nom]) => (
              <li key={k || 'faol'}>
                <button type="button" className="filtr-qator" aria-pressed={holat === k} onClick={() => setHolat(k)}>
                  <span>{nom}</span><small>{holatSoni(k)}</small>
                </button>
              </li>
            ))}
          </ul>
        </div>
        {(kat || olcham || holat) && (
          <button type="button" className="havola libos-filtr-tozala" onClick={() => { setKat(''); setOlcham(''); setHolat('') }}>
            <Belgi nom="filtr" className="tugma-ikon" />{t('Filtrlarni tozalash')}
          </button>
        )}
      </aside>
      <section className="blok jadval-panel">
        {/* Asboblar paneli: qidiruv va amallar; kategoriya tablari, holat va o'lcham — faqat filtr ustuni yo'q (tor) ekranda */}
        <div className="jadval-asboblar">
          <div className="tezkor-tablar tor-filtr" role="tablist" aria-label={t('Kategoriya')}>
            {[['', t('Hammasi')], ...katNomlari.map((k) => [k, k])].map(([k, nom]) => (
              <button key={k || 'hammasi'} type="button" role="tab" aria-selected={kat === k} className={kat === k ? 'faol' : ''} onClick={() => setKat(k)}>{nom}</button>
            ))}
          </div>
          <select className="kichik-tanlov tor-filtr" value={holat} aria-label={t('Holat')} onChange={(e) => setHolat(e.target.value)}>
            {holatFiltrlari.map(([k, nom]) => <option key={k} value={k}>{nom}</option>)}
          </select>
          {rahbar && fil.length > 0 && !qotirilgan && (
            <select className="kichik-tanlov" value={joriyFil == null ? '' : String(joriyFil)} aria-label={t('Filial')}
              onChange={(e) => filialniTanla(e.target.value).catch((err) => setXabar({ turi: 'xato', matn: xatoMatni(err) }))}>
              <option value="">{t('Barcha filiallar')}</option>
              {fil.map((f) => <option key={f.id} value={f.id}>{f.nomi}</option>)}
            </select>
          )}
          <label className="qidiruv-maydon libos-qidiruv">
            <NavIkona nom="qidiruv" className="tugma-ikon" />
            <input type="search" className="jadval-qidiruv" placeholder={t('Libos nomi yoki artikul')} aria-label={t('Libos qidirish')} value={q} onChange={(e) => setQ(e.target.value)} />
          </label>
          <select className="kichik-tanlov" value={tartib} aria-label={t('Saralash')} onChange={(e) => setTartib(e.target.value)}>
            {TARTIBLAR.map(([k, nom]) => <option key={k} value={k}>{nom}</option>)}
          </select>
          {/* (301) matnli tugma planshetda alohida qatorga tushib, ro'yxatni pastga surardi — endi ikonka */}
          {rahbar && <button type="button" className="ikkinchi kichik tor-filtr libos-kat-tugma" aria-label={t('Kategoriyalar')} title={t('Kategoriyalar')} onClick={() => setOyna('kategoriya')}><NavIkona nom="sozlamalar" className="tugma-ikon" /></button>}
          {rahbar && (
            <button type="button" className={`ikkinchi kichik libos-belgi-tugma${belgiRejim ? ' faol' : ''}`} aria-pressed={belgiRejim}
              onClick={() => (belgiRejim ? belgidanChiq() : (setBelgiRejim(true), setTanlangan(null)))}>
              <Belgi nom="bajarildi" className="tugma-ikon" />{belgiRejim ? t('Belgilashni tugatish') : t('Belgilash')}
            </button>
          )}
          {/* «Libos qo'shish» — kanvasdagidek bo'lim boshida, tablar qatorining o'ngida (BoshAmal) */}
          <BoshAmal><button type="button" className="bosh-tugma" onClick={() => { setQoshishRejimi('bitta'); setXabar({ turi: '', matn: '' }); setOyna('yangi') }}><NavIkona nom="qosh" className="tugma-ikon" />{t("Libos qo'shish")}</button></BoshAmal>
        </div>
        {/* O'lcham chiplari: «44 o'lchamda nima bor?» — bir bosishda (2 va undan ko'p o'lcham bo'lsa) */}
        {olchamlar.length > 1 && (
          <div className="r2-olcham-chiplar tor-filtr" role="group" aria-label={t("O'lcham")}>
            <span className="malumot">{t("O'lcham")}</span>
            {['', ...olchamlar].map((o) => (
              <button key={o || 'hammasi'} type="button" className={`r2-chip${olcham === o ? ' faol' : ''}`} aria-pressed={olcham === o}
                onClick={() => setOlcham(o)}>{o || t('Hammasi')}</button>
            ))}
          </div>
        )}
        {korinadi.length === 0 && <p className="malumot jadval-bosh">{q || kat || holat || olcham ? t("Bu filtr bo'yicha libos yo'q.") : t("Hali libos yo'q — birinchi libosni qo'shing.")}</p>}
      {/* Butik javoni: tanlangan libos tafsiloti o'z qatoridan keyin butun kenglikda.
          Foydalanuvchi so'rovi: sahifa joyida turadi — keng ekranda kartalar ro'yxat kabi o'z oynasi ichida yuqoriga suriladi (CSS) */}
      {belgiRejim && (
        <div className="libos-belgi-panel" role="toolbar" aria-label={t('Belgilangan liboslar')}>
          <b>{tn(belgi.size, '{n} ta belgilandi')}</b>
          <button type="button" className="havola" onClick={() => setBelgi(new Map(korinadi.map((l) => [l.id, l])))}>{tn(korinadi.length, "Ko'rinayotganlarning hammasi ({n})")}</button>
          {belgi.size > 0 && <button type="button" className="havola" onClick={() => setBelgi(new Map())}>{t('Belgini olib tashlash')}</button>}
          <button type="button" className="pos-tugma kichik" disabled={!belgi.size} onClick={() => { setXabar({ turi: '', matn: '' }); setAmalOyna(true) }}>{t('Amal tanlash')}</button>
        </div>
      )}
      {amalOyna && (
        <LibosKopAmal liboslar={[...belgi.values()].map((b) => katalogda.find((l) => l.id === b.id) || b)} kats={libosKats} fil={fil} ybs={ybs} holatNomi={HOLAT}
          onYop={() => setAmalOyna(false)} xato={xabar.turi === 'xato' ? xabar.matn : ''}
          onBajar={async (fn, ok) => { const r = await bajar(fn, ok); if (r) belgidanChiq(); return r }} />
      )}
      <div className={`libos-tor panel-ichi${tanlangan !== null ? ' ochiq' : ''}`} ref={torRef}>
        {korinadi.map((l) => (
          <Fragment key={l.id}>
            <button type="button" className={`libos-karta ${tanlangan === l.id ? 'tanlandi' : ''}${belgiRejim && belgi.has(l.id) ? ' belgilangan' : ''}`}
              aria-expanded={belgiRejim ? undefined : tanlangan === l.id} aria-pressed={belgiRejim ? belgi.has(l.id) : undefined}
              onClick={() => { if (belgiRejim) { belgiAlmashtir(l); return } setTanlangan(tanlangan === l.id ? null : l.id); setXabar({ turi: '', matn: '' }) }}>
              {belgiRejim && <span className="libos-belgi" aria-hidden="true">{belgi.has(l.id) && <svg viewBox="0 0 24 24"><path d="m5 12.5 4.5 4.5L19 7.5" /></svg>}</span>}
              <span className="libos-foto">
                {l.rasm ? <img src={l.rasm} alt="" loading="lazy" /> : <StandartRasm />}
              </span>
              {/* Shisha uslubi: surat chapda (yuz ochiq — belgi suratda emas), o'ngda artikul · kategoriya, nom, xususiyatlar,
                  ijara narxi va holat belgisi */}
              <span className="libos-matn">
                <span className="libos-kat">{l.artikul} · {l.kategoriya}</span>
                <span className="libos-nom">{l.nomi}</span>
                <span className="libos-qatorlar">
                  <span className="libos-qator"><span>{t("O'lcham")}</span><b>{l.olcham || '—'}</b></span>
                  <span className="libos-qator"><span>{t('Ijara narxi')}</span><b>{guruhla(l.ijara_narxi)}</b></span>
                  <span className="libos-qator"><span>{t('Bu oy')}</span><b>{l.bu_oy ? tn(l.bu_oy, '{n} marta') : '—'}</b></span>
                  {/* necha marta kiyilgani (butun vaqt) — faqat rahbarga (egasi, 2026-12-28) */}
                  {rahbar && l.kiyilgan !== undefined && <span className="libos-qator"><span>{t('Kiyilgan')}</span><b>{l.kiyilgan ? tn(l.kiyilgan, '{n} marta') : '—'}</b></span>}
                  <span className="libos-qator"><span>{t('Keyingi bron')}</span><b>{l.keyingi_bron ? kunMatni(l.keyingi_bron) : '—'}</b></span>
                </span>
                {/* «Bo'sh» — odatiy holat, har kartochkada yozilmaydi; faqat ijaraga chiqmaydigan holat ko'rsatiladi.
                    Mijozdagi libos holati «bo'sh» qoladi — shuning uchun alohida belgi (sotuvchi va'da berib qo'ymasin) */}
                {l.holat !== 'bosh'
                  ? <span className={`holat ${holatSinfi(l.holat)} libos-holat`}>{HOLAT[l.holat]}</span>
                  : l.mijozda ? (l.qaytish && String(l.qaytish) < bugunIsoK()
                    // qaytish kuni o'tgan — qizil «kechikdi» (avval bir oy kechikkan libos ham oddiy «Mijozda · 9-noyabr gacha» edi)
                    ? <span className="holat qarz libos-holat">{tn(kunFarqi(l.qaytish), '{n} kun kechikdi')}</span>
                    : <span className="holat berildi libos-holat">{t('Mijozda')}{l.qaytish ? ` · ${t('{sana} gacha', { sana: kunOy(l.qaytish) })}` : ''}</span>)
                    : yaqinBron(l.keyingi_bron) && <span className="holat bron libos-holat">{t('Bron')} · {kunMatni(l.keyingi_bron)}</span>}
              </span>
            </button>
            {tanlangan === l.id && (
              <div className="blok libos-tafsilot varaq">
                <div className="libos-tafsilot-bosh">
                  <h3><b>{l.artikul}</b> {l.nomi}</h3>
                  <button type="button" className="ikkinchi kichik" onClick={() => setTanlangan(null)}>{t('Yopish')}</button>
                </div>
                {xabar.matn && <p className={`amal-xabar${xabar.turi === 'xato' ? ' xato' : ''}`} role="status">{xabar.matn}</p>}
                <Tafsilot key={l.id}
                  l={l} rahbar={rahbar} fil={fil} ybs={ybs} kats={libosKats} onRasm={yukla} onZakaz={onZakaz}
                  onSaqla={(b, ok = t("O'zgartirildi.")) => bajar(() => libosOzgartir(l.id, b), ok)}
                  onYashirildi={(ok) => { setTanlangan(null); setXabar({ turi: 'ok', matn: ok }) }} />
              </div>
            )}
          </Fragment>
        ))}
      </div>
      </section>
      </div>
    </div>
  )
}

function Tafsilot({ l, rahbar, onSaqla, onRasm, onYashirildi, onZakaz, fil = [], ybs = [], kats = [] }) {
  const narxlar = { ijara_narxi: l.ijara_narxi, tannarx: l.tannarx ?? '' }
  const [f, setF] = useState(narxlar)
  // Narx boshqa joydan o'zgarsa (ko'plab narx o'zgartirish, boshqa qurilma) forma yangisini ko'rsatadi: aks holda
  // «Narxlarni saqlash» eski narxni qaytarib yuborardi (329)
  const nAsl = JSON.stringify(narxlar)
  const [nOldin, setNOldin] = useState(nAsl)
  if (nOldin !== nAsl) { setNOldin(nAsl); setF({ ...narxlar, ...faqatOzgargan(f, JSON.parse(nOldin)) }) }
  const narxTana = faqatOzgargan({
    // (748) bo'sh maydon — o'zgarmagan: tozalab «Saqlash» bosilsa narx jimgina 0 so'm bo'lib qolardi (qo'shishda 0 man etilgan)
    ...(f.ijara_narxi !== '' ? { ijara_narxi: Number(f.ijara_narxi) } : {}), ...(f.tannarx !== '' ? { tannarx: Number(f.tannarx) } : {}),
  }, l)
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })
  // Joyi va holati — bitta «Saqlash» bilan (avval har select darhol saqlanardi, B-06)
  const [j, setJ] = useState({ filial: l.filial || '', yetkazib_beruvchi: l.yetkazib_beruvchi || '', holat: l.holat, sotilgan: l.sotilgan_narx != null ? String(l.sotilgan_narx) : '' })
  // Saqlangach (yoki ta'mirdan keyin) server qiymati o'zgarsa — forma unga moslanadi. Tafsilotni qayta yaratmaymiz:
  // aks holda ichidagi ta'mir/rasm bloklarining xabari («Libos ta'mirga berildi.») o'chib ketardi
  const jAsl = `${l.filial}|${l.yetkazib_beruvchi}|${l.holat}|${l.sotilgan_narx}`
  const [jOldin, setJOldin] = useState(jAsl)
  if (jOldin !== jAsl) { setJOldin(jAsl); setJ({ filial: l.filial || '', yetkazib_beruvchi: l.yetkazib_beruvchi || '', holat: l.holat, sotilgan: l.sotilgan_narx != null ? String(l.sotilgan_narx) : '' }) }
  const [holatSurov, setHolatSurov] = useState(false)
  const sotNarxOzgardi = j.holat === 'sotildi' && j.sotilgan !== '' && j.sotilgan !== String(l.sotilgan_narx ?? '')
  const jOzgardi = String(j.filial) !== String(l.filial || '') || String(j.yetkazib_beruvchi) !== String(l.yetkazib_beruvchi || '') || j.holat !== l.holat || sotNarxOzgardi
  const jTana = () => ({
    ...(String(j.filial) !== String(l.filial || '') ? { filial: j.filial ? Number(j.filial) : null } : {}),
    ...(String(j.yetkazib_beruvchi) !== String(l.yetkazib_beruvchi || '') ? { yetkazib_beruvchi: j.yetkazib_beruvchi ? Number(j.yetkazib_beruvchi) : null } : {}),
    ...(j.holat !== l.holat ? { holat: j.holat } : {}),
    ...(sotNarxOzgardi ? { sotilgan_narx: Number(j.sotilgan) } : {}),
  })
  // Saqlashdan oldingi izoh (334): qaysi hisob o'zgaradi — rahbar bilib qaror qiladi
  const tannarxOzgardi = narxTana.tannarx !== undefined && f.tannarx !== ''
  const ybOzgardi = String(j.yetkazib_beruvchi) !== String(l.yetkazib_beruvchi || '')
  const xmap = useXaridOylari([l.id], Boolean(rahbar) && (tannarxOzgardi || ybOzgardi))
  const ybNomi = (id) => ybs.find((y) => String(y.id) === String(id))?.nomi || ''
  const narxIzohi = birlashtir(
    tannarxOzgardi && tannarxTasiri({ eski: l.tannarx, yangi: narxTana.tannarx, toplam: l.toplam, yb: l.yetkazib_beruvchi && ybNomi(l.yetkazib_beruvchi), x: xmap[l.id] }),
    narxTana.ijara_narxi !== undefined && narxTasiri())
  const joyIzohi = birlashtir(
    ybOzgardi && yetkazibTasiri({ ls: [l], yangi: j.yetkazib_beruvchi, nomi: ybNomi, xmap }),
    String(j.filial) !== String(l.filial || '') && filialTasiri(),
    (j.holat !== l.holat || sotNarxOzgardi) && holatTasiri(j.holat))
  const jSaqla = async () => {
    setHolatSurov(false)
    const yashirinadi = j.holat !== l.holat && NOFAOL.includes(j.holat)
    const filtr = { sotildi: t('Sotilgan'), arxiv: t('Arxiv'), hisobdan_chiqarildi: t('Hammasi') }[j.holat]
    const ok = yashirinadi ? t("{a} «{h}» deb belgilandi — endi holat filtridagi «{f}» ro'yxatida.", { a: l.artikul, h: HOLAT[j.holat], f: filtr }) : t('Saqlandi.')
    if (await onSaqla(jTana(), ok) && yashirinadi) onYashirildi?.(ok)
  }
  return (
    <div className="stack">
      <p className="malumot">
        {/* (547) tarjimasiz edi */}
        {t("O'lcham")}: {l.olcham || '—'} · {t('Rang')}: {l.rang || '—'} · {t("Qo'shgan")}: {l.qoshgan || '—'}
        {fil.length > 0 && !rahbar && ` · ${t('Filial')}: ${fil.find((x) => x.id === l.filial)?.nomi || t('Biriktirilmagan')}`}
      </p>
      <Pasport l={l} rahbar={rahbar} onZakaz={onZakaz} />
      <RasmBlok libosId={l.id} rahbar={rahbar} onOzgardi={onRasm} />
      <TamirBlok libosId={l.id} rahbar={rahbar} onOzgardi={onRasm} />
      {rahbar ? (
        <>
          <div className="libos-narxlar">
            <label>{t('Ijara narxi')}<SummaInput value={f.ijara_narxi} onChange={set('ijara_narxi')} /></label>
            <label>{t('Tannarx')}<SummaInput value={f.tannarx} onChange={set('tannarx')} /><Info nom={t('Tannarx')}>{TANNARX_INFO}</Info></label>
          </div>
          <Tasir r={narxIzohi} />
          <button onClick={() => onSaqla(narxTana)}>{t('Narxlarni saqlash')}</button>
          <fieldset className="guruh r2-joy-holat">
            <legend>{t('Joyi va holati')}</legend>
            <div className="libos-narxlar">
              {fil.length > 0 && (
                <label>{t('Filial')}
                  <select value={j.filial} onChange={(e) => setJ({ ...j, filial: e.target.value })}>
                    <option value="">{fil.filter((x) => x.faol !== false).length > 1 ? t("Biriktirilmagan (sotuvchilar ko'rmaydi)") : t('Biriktirilmagan (hamma filialda)')}</option>
                    {fil.map((x) => <option key={x.id} value={x.id}>{x.nomi}</option>)}
                  </select>
                </label>
              )}
              {ybs.length > 0 && (
                <label>{t('Qayerdan olingan')}
                  <select value={j.yetkazib_beruvchi} onChange={(e) => setJ({ ...j, yetkazib_beruvchi: e.target.value })}>
                    <option value="">{t("Ko'rsatilmagan")}</option>
                    {ybs.map((y) => <option key={y.id} value={y.id}>{y.nomi}</option>)}
                  </select>
                </label>
              )}
              <label>{t('Holati')}
                <select value={j.holat} onChange={(e) => setJ({ ...j, holat: e.target.value })}>
                  {['bosh', 'sotildi', 'hisobdan_chiqarildi', 'arxiv'].map((h) => (
                    <option key={h} value={h}>{HOLAT[h]}</option>
                  ))}
                  {!['bosh', 'sotildi', 'hisobdan_chiqarildi', 'arxiv'].includes(l.holat) && (
                    <option value={l.holat}>{HOLAT[l.holat]}</option>
                  )}
                </select>
              </label>
              {j.holat === 'sotildi' && (
                <label>{t('Qanchaga sotildi')}<SummaInput value={j.sotilgan} onChange={(e) => setJ({ ...j, sotilgan: e.target.value })} />
                  <small className="soz-mute">{t("Xarid o'zini oqladimi hisobotiga qo'shiladi")}</small>
                </label>
              )}
            </div>
            <Tasir r={joyIzohi} />
            <div className="qator">
              <button className="ikkinchi" disabled={!jOzgardi}
                onClick={() => (j.holat !== l.holat && NOFAOL.includes(j.holat) ? setHolatSurov(true) : jSaqla())}>{t('Saqlash')}</button>
              {jOzgardi && <button type="button" className="havola" onClick={() => setJ({ filial: l.filial || '', yetkazib_beruvchi: l.yetkazib_beruvchi || '', holat: l.holat, sotilgan: l.sotilgan_narx != null ? String(l.sotilgan_narx) : '' })}>{t('Bekor qilish')}</button>}
            </div>
          </fieldset>
          {holatSurov && (
            <Tasdiq sarlavha={t('{a} «{h}» deb belgilansinmi?', { a: l.artikul, h: HOLAT[j.holat] })} tugma={t('Ha, {h}', { h: HOLAT[j.holat].toLowerCase() })}
              matn={t("Libos faol ro'yxatdan yashiriladi va yangi zakazga tanlanmaydi. Keyin holatni qaytadan «Bo'sh» qilish mumkin.")}
              onYop={() => setHolatSurov(false)} onTasdiq={jSaqla} />
          )}
          <MalumotTahrir key={`${l.artikul}|${l.nomi}|${l.kategoriya_id}|${l.olcham}|${l.rang}`} l={l} kats={kats}
            onSaqla={(b) => onSaqla(b, t("Libos ma'lumoti saqlandi."))} />
        </>
      ) : null}
    </div>
  )
}

const sanaMatniQisqa = (s) => String(s).slice(0, 10).split('-').reverse().join('.')

// B-05: rahbar libos ma'lumotini tuzatadi (xato o'lcham filtrni buzadi; arxivlab qayta qo'shish — tarix yo'qoladi).
// Har o'zgarish jurnalga yoziladi; artikul salonda takrorlanmaydi (server tekshiradi).
function MalumotTahrir({ l, kats, onSaqla }) {
  const asl = { artikul: l.artikul, nomi: l.nomi, kategoriya: String(l.kategoriya_id), olcham: l.olcham || '', rang: l.rang || '' }
  const [f, setF] = useState(asl)
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })
  const ozgargan = Object.keys(asl).filter((k) => f[k].trim() !== asl[k])
  const yetishmaydi = [!f.artikul.trim() && t('Artikul'), !f.nomi.trim() && t('Nomi')].filter(Boolean)
  return (
    <details className="amal">
      <summary>{t("Ma'lumotni tahrirlash")}</summary>
      <div className="stack">
        <div className="libos-narxlar">
          <label>{t('Artikul')} *<input value={f.artikul} maxLength={50} onChange={set('artikul')} /></label>
          <label>{t('Nomi')} *<input value={f.nomi} maxLength={200} onChange={set('nomi')} /></label>
        </div>
        <label>{t('Kategoriya')}
          <select value={f.kategoriya} onChange={set('kategoriya')}>
            {!kats.some((k) => String(k.id) === asl.kategoriya) && <option value={asl.kategoriya}>{l.kategoriya}</option>}
            {kats.map((k) => <option key={k.id} value={k.id}>{k.nomi}</option>)}
          </select>
        </label>
        <div className="libos-narxlar">
          <label>{t("O'lcham")}<input value={f.olcham} maxLength={20} placeholder={t('masalan: 44')} onChange={set('olcham')} /></label>
          <label>{t('Rang')}<input value={f.rang} maxLength={50} placeholder={t('masalan: oq')} onChange={set('rang')} /></label>
        </div>
        <Tasir r={ozgargan.includes('kategoriya') ? kategoriyaTasiri() : null} />
        <button className="ikkinchi" disabled={!ozgargan.length || yetishmaydi.length > 0}
          onClick={() => onSaqla(Object.fromEntries(ozgargan.map((k) => [k, k === 'kategoriya' ? Number(f[k]) : f[k].trim()])))}>
          {t('Saqlash')}
        </button>
        {yetishmaydi.length > 0 && <p className="malumot r2-sabab">{t("To'ldiring: {nima}", { nima: yetishmaydi.join(', ') })}</p>}
        <p className="malumot">{t("O'zgarishlar jurnalga yoziladi (kim, qachon, eski va yangi qiymat).")}</p>
      </div>
    </details>
  )
}

function TasdiqForma({ libos, onYuborish, onRad, rahbar, onRasm, xato = '' }) {
  const [narx, setNarx] = useState(libos.ijara_narxi || '')
  // (741) xaridga kirgan libosning tannarxi (xarid ulushi) oldindan qo'yiladi — to'plam jadvalidagi kabi (ToplamTasdiq)
  const [tannarx, setTannarx] = useState(libos.tannarx != null ? String(libos.tannarx) : '')
  const [radOyna, setRadOyna] = useState(false)
  const [sabab, setSabab] = useState('')
  return (
    <div className="tasdiq">
      <span><b>{libos.artikul}</b> {libos.nomi} ({t("{kim} qo'shdi, narx {s}", { kim: libos.qoshgan, s: som(libos.ijara_narxi) })})</span>
      <RasmBlok libosId={libos.id} rahbar={rahbar} onOzgardi={onRasm} izohsiz />
      <div className="libos-narxlar">
        <label>{t('Ijara narxi')} *<SummaInput value={narx} onChange={(e) => setNarx(e.target.value)} /></label>
        <label>{t('Tannarx')} *<SummaInput value={tannarx} onChange={(e) => setTannarx(e.target.value)} /><Info nom={t('Tannarx')}>{TANNARX_INFO}</Info></label>
      </div>
      <div className="qator r3k-tugmalar">
        <button disabled={narx === '' || tannarx === ''}
          onClick={() => onYuborish({ ijara_narxi: Number(narx), tannarx: Number(tannarx) })}>{t('Tasdiqlash')}</button>
        {onRad && <button type="button" className="ikkinchi" onClick={() => setRadOyna(true)}>{t('Rad etish')}</button>}
      </div>
      {(narx === '' || tannarx === '') && <p className="malumot r2-sabab">{t("To'ldiring: {nima}", { nima: [narx === '' && t('Ijara narxi'), tannarx === '' && t('Tannarx')].filter(Boolean).join(', ') })}</p>}
      {radOyna && (
        <Oyna sarlavha={t('{nom} rad etilsinmi?', { nom: libos.artikul })} onYop={() => setRadOyna(false)} xato={xato}>
          <div className="stack">
            <p className="malumot">{t("Xato yoki takror yozuv katalogga chiqmaydi: libos arxivga o'tadi, jurnalga yoziladi. {ism} buni ro'yxatda ko'rmaydi.", { ism: libos.qoshgan || t('Xodim') })}</p>
            <label>{t('Sabab (ixtiyoriy)')}<input value={sabab} maxLength={300} placeholder={t('masalan: takror yozuv — L012 bilan bir xil')} onChange={(e) => setSabab(e.target.value)} /></label>
            <div className="qator">
              <button type="button" className="xavfli" onClick={async () => { if (await onRad(sabab)) setRadOyna(false) }}>{t('Ha, rad etish')}</button>
              <button type="button" className="ikkinchi" onClick={() => setRadOyna(false)}>{t("Yo'q, qaytish")}</button>
            </div>
          </div>
        </Oyna>
      )}
    </div>
  )
}

function LibosForma({ kats, rahbar, ybs = [], onYuborish, onBekor, olchamlar = [], xato = '' }) {
  const [band, ishla] = useBand()  // (614) avto artikulda ikki bosish ikki libos (va ikki xarid) yaratmasin
  const [f, setF] = useState({ kategoriya: '' })
  // Rasmlar libos saqlangach yuklanadi; oldindan ko'rish uchun brauzer ichidagi vaqtinchalik manzil
  const [rasmlar, setRasmlar] = useState([])
  const rasmQosh = (fayllar) => setRasmlar((r) => [...r, ...fayllar.map((fayl) => ({ fayl, url: URL.createObjectURL(fayl) }))])
  const rasmOl = (i) => setRasmlar((r) => { URL.revokeObjectURL(r[i].url); return r.filter((_, j) => j !== i) })
  // Sozlama → «Libos artikuli»: avto bo'lsa keyingi raqam ko'rsatiladi, bo'lmasa maydon prefiks bilan boshlanadi
  const [art, setArt] = useState({ prefiks: '', artikul: null })
  useEffect(() => {
    keyingiArtikul().then((a) => {
      setArt(a)
      if (!a.artikul && a.prefiks) setF((x) => (x.artikul ? x : { ...x, artikul: a.prefiks }))
    }).catch(() => {})
  }, [])
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })
  const artikul = (f.artikul || '').trim()
  // rahbar qo'shgani darhol katalogga chiqadi — narx va tannarxsiz bo'lmasin (sotuvchinikini rahbar tasdiqlashda to'ldiradi)
  const tannarxBor = f.tannarx !== undefined && f.tannarx !== ''
  const yetishmaydi = [!(art.artikul || (artikul && artikul !== art.prefiks)) && t('Artikul'), !f.nomi?.trim() && t('Nomi'),
    !(f.kategoriya || kats[0]) && t('Kategoriya'), rahbar && !(Number(f.ijara_narxi) > 0) && t('Ijara narxi'),
    rahbar && !tannarxBor && 'Tannarx'].filter(Boolean)
  const tayyor = yetishmaydi.length === 0
  const yubor = async () => {
    const body = {
      artikul, nomi: f.nomi, kategoriya: Number(f.kategoriya || kats[0].id), olcham: f.olcham || '',
      rang: f.rang || '', ijara_narxi: Number(f.ijara_narxi || 0),
      ...(rahbar && tannarxBor ? { tannarx: Number(f.tannarx) } : {}),
      // bo'sh qoldirilsa — tannarx to'liq to'langan; kami — yetkazib beruvchiga qarz
      ...(rahbar && f.yetkazib_beruvchi ? { yetkazib_beruvchi: Number(f.yetkazib_beruvchi), ...(f.tolandi !== undefined && f.tolandi !== '' ? { tolandi: Number(f.tolandi) } : {}) } : {}),
    }
    if (await onYuborish(body, rasmlar.map((r) => r.fayl))) { setF({ kategoriya: '' }); setRasmlar([]) }
  }
  // Kanvas (LibosQoshishShisha): tepada «katalogda shunday ko'rinadi», keyin Asosiy / Narx / Qayerdan olingan / Rasmlar bo'limlari,
  // pastda yopishib turadigan «Bekor qilish» va «Qo'shish»
  const katId = String(f.kategoriya || kats[0]?.id || '')
  const katNomi = kats.find((k) => String(k.id) === katId)?.nomi
  const qoplash = rahbar && Number(f.tannarx) > 0 && Number(f.ijara_narxi) > 0 ? Math.ceil(Number(f.tannarx) / Number(f.ijara_narxi)) : null
  return (
    <div className="stack libos-forma">
      <div className="lf-korinish">
        {rasmlar[0] ? <img src={rasmlar[0].url} alt="" /> : <StandartRasm />}
        <span className="lf-korinish-matn">
          <small>{t("Katalogda shunday ko'rinadi")}</small>
          <b>{f.nomi?.trim() || t('Libos nomi')}</b>
          <small>{[artikul || art.artikul || 'artikul', katNomi, f.olcham].filter(Boolean).join(' · ')}</small>
        </span>
        {Number(f.ijara_narxi) > 0 && <span className="lf-narx">{som(Number(f.ijara_narxi))} · ijara</span>}
      </div>
      <fieldset className="lf-bolim">
        <legend>{t('Asosiy')}</legend>
        <div className="libos-narxlar">
          <label>{t('Nomi')} *
            <input value={f.nomi || ''} placeholder={t('masalan: Oq atlas, uzun shleyf')} onChange={set('nomi')} />
            <Info nom={t('Nomi')}>{t("Sotuvchi ro'yxatda darrov tanishi uchun qisqa tavsif: «Oq atlas, uzun shleyf». Takrorlanishi mumkin.")}</Info>
          </label>
          <label>{t('Artikul')}{art.artikul ? '' : ' *'}
            <input value={f.artikul || ''} placeholder={art.artikul ? t('avtomatik: {a}', { a: art.artikul }) : t('masalan: L-0001')} maxLength={50} onChange={set('artikul')} />
            <Info nom={t('Artikul')}>
              {t("Libosning salondagi takrorlanmas kodi — yorlig'iga yoziladi. Zakazda libosni tez topish, sanoqda skanerlash va hisobotlar shu kod bilan ishlaydi. Ikki libosning artikuli bir xil bo'lolmaydi.")}
              {art.artikul
                ? <> {belgili(t("Bo'sh qoldirsangiz, tizim keyingi raqamni o'zi beradi: *{a}*. O'zingiz yozsangiz, yozganingiz qoladi.", { a: art.artikul }), 'b')}</>
                : <> {t('Avtomatik raqamlashni Sozlama → «Libos artikuli» da yoqasiz.')}</>}
            </Info>
          </label>
        </div>
        <div className="lf-qator">
          <div className="lf-maydon">
            <span className="forma-yorliq" id="lf-kat">{t('Kategoriya')}</span>
            <div className="hisobot-chiplar" role="radiogroup" aria-labelledby="lf-kat">
              {kats.map((k) => (
                <button key={k.id} type="button" role="radio" aria-checked={katId === String(k.id)} className={katId === String(k.id) ? 'faol' : ''}
                  onClick={() => setF({ ...f, kategoriya: String(k.id) })}>{k.nomi}</button>
              ))}
            </div>
          </div>
          <label>{t('Rang')}<input placeholder={t('masalan: oq (ivory)')} maxLength={50} value={f.rang || ''} onChange={set('rang')} /></label>
        </div>
        <div className="lf-maydon">
          <label>{t("O'lcham")}<input placeholder={t('masalan: 44')} maxLength={20} value={f.olcham || ''} onChange={set('olcham')} /></label>
          {olchamlar.length > 0 && (
            <div className="hisobot-chiplar lf-olchamlar" role="group" aria-label={t("Tez tanlash: o'lcham")}>
              {olchamlar.map((o) => (
                <button key={o} type="button" className={f.olcham === o ? 'faol' : ''} aria-pressed={f.olcham === o} onClick={() => setF({ ...f, olcham: o })}>{o}</button>
              ))}
            </div>
          )}
        </div>
      </fieldset>
      <fieldset className="lf-bolim">
        <legend>{t('Narx')}</legend>
        <div className="libos-narxlar">
          <label>Ijara narxi{rahbar ? ' *' : ''}<SummaInput value={f.ijara_narxi || ''} onChange={set('ijara_narxi')} /></label>
          {rahbar && (
            <label className="lf-tannarx">{t('Tannarx')} *<SummaInput value={f.tannarx ?? ''} onChange={set('tannarx')} /><Info nom={t('Tannarx')}>{TANNARX_INFO}</Info>
              <small className="soz-mute">{t("faqat rahbar ko'radi")}</small>
            </label>
          )}
        </div>
        <KichikNarx f={f} />
        {qoplash != null && (
          <p className="lf-qoplash"><Belgi nom="tushum" className="tugma-ikon" />{tn(qoplash, "O'zini oqlashi: taxminan {n} ta ijarada (tannarx ÷ ijara narxi)")}</p>
        )}
      </fieldset>
      {rahbar && ybs.length > 0 && (
        <fieldset className="lf-bolim">
          <legend>{t('Qayerdan olingan')}</legend>
          <div className="libos-narxlar">
            <label>{t('Qayerdan olingan')}
              <select value={f.yetkazib_beruvchi || ''} onChange={set('yetkazib_beruvchi')}>
                <option value="">{t("Ko'rsatilmagan")}</option>
                {ybs.map((y) => <option key={y.id} value={y.id}>{y.nomi}</option>)}
              </select>
            </label>
            {f.yetkazib_beruvchi && (
              <label>{t("Hozir to'landi")}<SummaInput placeholder={f.tannarx ? t("to'liq: {s}", { s: som(Number(f.tannarx)) }) : ''} value={f.tolandi ?? ''} onChange={set('tolandi')} /><Info nom={t("Hozir to'landi")}>{TOLANDI_INFO}</Info>
                <small className="soz-mute">{t("bo'sh — to'liq to'langan")}</small>
              </label>
            )}
          </div>
          {f.yetkazib_beruvchi && f.tolandi !== undefined && f.tolandi !== '' && Number(f.tolandi) < Number(f.tannarx || 0) && (
            <p className="malumot">{belgili(t('Yetkazib beruvchiga qarz: *{s}*', { s: som(Number(f.tannarx) - Number(f.tolandi)) }), 'b')}</p>
          )}
        </fieldset>
      )}
      <fieldset className="lf-bolim">
        <legend>{t('Rasmlar')}</legend>
        {rasmlar.length > 0 && (
          <div className="rasm-tor">
            {rasmlar.map((r, i) => (
              <figure key={r.url} className="rasm-katak">
                <img src={r.url} alt={t('Tanlangan rasm {n}', { n: i + 1 })} />
                <button type="button" className="rasm-ochir" aria-label={t('Rasmni olib tashlash')} onClick={() => rasmOl(i)}>×</button>
              </figure>
            ))}
          </div>
        )}
        <RasmTanlash onTanla={rasmQosh} />
        <p className="malumot">{t("Old, yon, orqa va tafsilot — 3–5 ta rasm. Tik (2:3) rasm eng yaxshi ko'rinadi; tizim o'zi kichraytiradi.")}</p>
      </fieldset>
      {!rahbar && <p className="malumot">{t('Libos rahbar narx va tannarxni tasdiqlagach katalogga chiqadi.')}</p>}
      <div className="lf-past">
        {/* server xatosi (masalan, «artikul allaqachon bor») — tugma yonida: sahifadagi xabar oyna orqasida qolib ketardi */}
        {xato && <p className="xato r2-sabab" role="alert">{xato}</p>}
        {!tayyor && <p className="malumot r2-sabab">{t("To'ldiring: {nima}", { nima: yetishmaydi.join(', ') })}</p>}
        <div className="lf-tugmalar">
          {onBekor && <button type="button" className="ikkinchi" onClick={onBekor}>{t('Bekor qilish')}</button>}
          <button type="button" className="pos-tugma" disabled={!tayyor || band} onClick={() => ishla(yubor)}>
            <NavIkona nom="bajarildi" className="tugma-ikon" />{band ? t('Saqlanmoqda…') : t("Qo'shish")}{!band && rasmlar.length > 0 && ` · ${tn(rasmlar.length, '{n} ta rasm bilan')}`}
          </button>
        </div>
      </div>
    </div>
  )
}

// Bir nechta libos bir safarda: prefiks + raqamlar oralig'i (ikkala chegara kiradi), bitta kategoriyaga.
// Raqam yozilganidek olinadi: «001» dan boshlansa — LB001, LB002 … (oldidagi nollar bilan). Narx hammasiga bir xil;
// rahbar ijara narxi va tannarxni kiritmasa, liboslar «Tasdiq kutmoqda» ga tushadi (tannarxsiz libos katalogga chiqmaydi).
const OMMAVIY_MAKS = 500
// Ko'plab qo'shish — «bitta xarid» tartibida (egasi, 2026-12-15): to'plam nomi → kategoriya → filial → artikullar
// (bor artikullar shu yerda, saqlashdan oldin ko'rinadi) → libos nomi → narx → tannarx → yetkazib beruvchi → izoh → jadval
function OmmaviyForma({ kats, rahbar, ybs = [], fil = [], joriyFil = null, onYuborish, onBekor, serverXato = '' }) {
  const [f, setF] = useState({ prefiks: '', dan: '', gacha: '', kategoriya: '', nomi: '', tnTur: 'jami', filial: joriyFil == null ? '' : String(joriyFil) })
  const [qatorlar, setQatorlar] = useState({})  // {artikul: {olcham, rang, ijara_narxi, tannarx}} — bo'sh maydon = umumiy qiymat
  const [jadval, setJadval] = useState(false)
  const [tolov, setTolov] = useState(TOLOV_BOSH)
  const [band, setBand] = useState(false)
  const [bor, setBor] = useState({ kalit: '', royxat: [] })  // oraliqdagi salonda allaqachon bor artikullar
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })
  const raqam = (k) => (e) => setF({ ...f, [k]: e.target.value.replace(/\D/g, '').slice(0, 9) })
  const prefiks = f.prefiks.trim()
  const dan = f.dan === '' ? null : Number(f.dan)
  const gacha = f.gacha === '' ? null : Number(f.gacha)
  const xona = f.dan.length > 1 && f.dan.startsWith('0') ? f.dan.length : 0
  const art = (n) => prefiks + String(n).padStart(xona, '0')
  const soni = dan != null && gacha != null && gacha >= dan ? gacha - dan + 1 : 0
  const katId = String(f.kategoriya || kats[0]?.id || '')
  const katNomi = kats.find((k) => String(k.id) === katId)?.nomi
  const filTanlov = rahbar && fil.length > 1
  const jamiTur = f.tnTur === 'jami'
  const tannarxBor = jamiTur ? f.jami_tannarx !== undefined && f.jami_tannarx !== '' : f.tannarx !== undefined && f.tannarx !== ''
  const xato = dan != null && gacha != null && gacha < dan ? t("«Gacha» raqami «Dan» raqamidan kichik bo'lmasin.")
    : soni > OMMAVIY_MAKS ? t("Bir safarda ko'pi bilan {m} ta libos qo'shiladi (hozir {n} ta).", { m: OMMAVIY_MAKS, n: soni })
      : soni && art(gacha).length > 50 ? t('Artikul juda uzun: 50 belgidan oshmasin.') : ''
  const artikullar = soni && !xato ? Array.from({ length: soni }, (_, i) => art(dan + i)) : []
  // bor artikullar serverdan so'raladi (yozish to'xtagach); kalit — qaysi oraliq uchun javob ekani
  const kalit = artikullar.length ? `${prefiks}|${dan}|${gacha}|${xona}` : ''
  useEffect(() => {
    if (!kalit) return undefined
    let bekor = false
    const v = setTimeout(() => {
      liboslarOmmaviyBor({ prefiks, dan, gacha, xona }).then((r) => { if (!bekor) setBor({ kalit, royxat: r.bor }) }).catch(() => {})
    }, 350)
    return () => { bekor = true; clearTimeout(v) }
  }, [kalit])  // eslint-disable-line react-hooks/exhaustive-deps
  const borRoyxat = bor.kalit === kalit ? bor.royxat : []
  const borTekshirildi = !kalit || bor.kalit === kalit
  const borTo = new Set(borRoyxat)
  const yangilar = artikullar.filter((a) => !borTo.has(a))
  const hammasiBor = artikullar.length > 0 && borTekshirildi && !yangilar.length
  // jami tannarx bor artikul bo'lsa qolganlarga bo'linib, har birining tannarxi oshib ketadi — server ham rad etadi
  const jamiBorXato = rahbar && jamiTur && tannarxBor && borRoyxat.length > 0
  const darhol = rahbar && Number(f.ijara_narxi) > 0 && tannarxBor
  const narxXil = yangilar.some((a) => qatorlar[a]?.ijara_narxi && Number(qatorlar[a].ijara_narxi) !== Number(f.ijara_narxi || 0))
  const birga = jamiTur && tannarxBor && yangilar.length && !narxXil ? jamiBolinadi(Number(f.jami_tannarx), yangilar.length)[0] : null
  const yetishmaydi = [dan == null && t('Dan'), gacha == null && t('Gacha'), !katId && t('Kategoriya')].filter(Boolean)
  const xarid = !rahbar || !f.yetkazib_beruvchi ? 0 : jamiTur ? Number(f.jami_tannarx || 0)
    : yangilar.reduce((s, a) => s + Number(qatorlar[a]?.tannarx || f.tannarx || 0), 0)
  const tolovXato = xarid > 0 && tolov.tur === 'qisman' && Number(tolov.summa || 0) > xarid
  const tayyor = !yetishmaydi.length && !xato && soni > 0 && !band && !tolovXato && !hammasiBor && !jamiBorXato
  const qoshiladi = borTekshirildi ? yangilar.length : soni
  const misol = !soni || xato ? '' : soni <= 3 ? artikullar.join(', ') : `${art(dan)}, ${art(dan + 1)} … ${art(gacha)}`
  const borMatn = borRoyxat.slice(0, 10).join(', ') + (borRoyxat.length > 10 ? ' …' : '')
  const qatorOzgar = (a, k) => (e) => setQatorlar((q) => ({ ...q, [a]: { ...q[a], [k]: e.target.value } }))
  const yubor = async () => {
    setBand(true)
    try {
      await onYuborish({
        prefiks, dan, gacha, xona, kategoriya: Number(katId), nomi: f.nomi.trim(),
        ijara_narxi: Number(f.ijara_narxi || 0),
        ...(filTanlov ? { filial: f.filial === '' ? null : Number(f.filial) } : {}),
        ...(rahbar && tannarxBor ? (jamiTur ? { jami_tannarx: Number(f.jami_tannarx) } : { tannarx: Number(f.tannarx) }) : {}),
        ...(rahbar ? { toplam_nomi: (f.toplam_nomi || '').trim(), izoh: (f.izoh || '').trim() } : {}),
        ...(rahbar && f.yetkazib_beruvchi ? { yetkazib_beruvchi: Number(f.yetkazib_beruvchi), ...(xarid > 0 ? { tolandi: tolovQiymati(tolov, xarid) } : {}) } : {}),
        qatorlar: Object.fromEntries(yangilar.filter((a) => qatorlar[a]).map((a) => [a, Object.fromEntries(Object.entries(qatorlar[a])
          .filter(([k, v]) => v !== '' && v != null && !(k === 'tannarx' && (!rahbar || jamiTur))))]).filter(([, q]) => Object.keys(q).length)),
      })
    } finally {
      setBand(false)
    }
  }
  return (
    <div className="stack libos-forma">
      <div className="lf-korinish">
        <StandartRasm />
        <span className="lf-korinish-matn" aria-live="polite">
          <small>{t("Qo'shiladi")}</small>
          <b>{soni && !xato ? tn(qoshiladi, '{n} ta libos') : t('Oraliqni kiriting')}</b>
          <small>{[(f.toplam_nomi || '').trim(), misol || 'masalan: LB100 … LB200', katNomi].filter(Boolean).join(' · ')}</small>
        </span>
      </div>
      <fieldset className="lf-bolim">
        <legend>{t("To'plam")}</legend>
        {rahbar && (
          <label>{t("To'plam nomi")}<input maxLength={120} value={f.toplam_nomi || ''} placeholder={t('masalan: Toshkentdan olingan, dekabr')} onChange={set('toplam_nomi')} />
            <Info nom={t("To'plam nomi")}>{t("Yozsangiz, bu liboslar «Xaridlar» yorlig'ida shu nom bilan chiqadi: qancha to'langani va qanchasi qaytgani ko'rinadi. Xarid yopiq — keyin keltirilganlar yangi xarid bo'ladi.")}</Info>
          </label>
        )}
        <div className="lf-maydon">
          <span className="forma-yorliq" id="om-kat">{t('Kategoriya')}</span>
          <div className="hisobot-chiplar" role="radiogroup" aria-labelledby="om-kat">
            {kats.map((k) => (
              <button key={k.id} type="button" role="radio" aria-checked={katId === String(k.id)} className={katId === String(k.id) ? 'faol' : ''}
                onClick={() => setF({ ...f, kategoriya: String(k.id) })}>{k.nomi}</button>
            ))}
          </div>
        </div>
        {filTanlov && (
          <label>{t('Filial')}
            <select value={f.filial} onChange={set('filial')}>
              {fil.map((x) => <option key={x.id} value={x.id}>{x.nomi}</option>)}
              <option value="">{t('Biriktirilmagan')}</option>
            </select>
          </label>
        )}
      </fieldset>
      <fieldset className="lf-bolim">
        <legend>{t('Artikullar')}</legend>
        <div className="libos-narxlar">
          <label>{t('Prefiks')}
            <input value={f.prefiks} placeholder={t('masalan: LB')} maxLength={40} onChange={set('prefiks')} />
            <Info nom={t('Prefiks')}>{t("Artikul boshidagi harflar — har bir libosda bir xil: «LB» → LB100, LB101 … Bo'sh qoldirsangiz, artikul faqat raqamdan iborat bo'ladi.")}</Info>
          </label>
          <label>{t('Dan')} *<input inputMode="numeric" value={f.dan} placeholder="100" onChange={raqam('dan')} /></label>
          <label>{t('Gacha')} *<input inputMode="numeric" value={f.gacha} placeholder="200" onChange={raqam('gacha')} /></label>
        </div>
        {hammasiBor ? <p className="xato" role="alert">{t("Bu oraliqdagi hamma artikul salonda allaqachon bor.")}</p>
          : borRoyxat.length > 0 ? <p className="malumot ogoh" role="status">{tn(borRoyxat.length, "{n} tasi salonda allaqachon bor, qo'shilmaydi: {r}.", { r: borMatn })}</p>
            : <p className="malumot">{t("Ikkala raqam ham kiradi: 100 dan 200 gacha — 101 ta libos. «001» dan boshlasangiz, raqamlar oldidagi nollar bilan yoziladi (LB001, LB002 …).")}</p>}
      </fieldset>
      <fieldset className="lf-bolim">
        <legend>{t('Narx — hammasiga bir xil')}</legend>
        <label>{t('Libos nomi')}
          <input value={f.nomi} placeholder={katNomi ? t("bo'sh qolsa: {nom}", { nom: katNomi }) : ''} maxLength={200} onChange={set('nomi')} />
          <Info nom={t('Libos nomi')}>{t("Hamma libosga bir xil nom beriladi. Bo'sh qoldirsangiz — kategoriya nomi. Keyin har birini alohida o'zgartirish mumkin.")}</Info>
        </label>
        <div className="libos-narxlar">
          <label>{t('Standart narx')}<SummaInput value={f.ijara_narxi || ''} onChange={set('ijara_narxi')} /></label>
        </div>
        {rahbar && (
          <>
            <div className="hisobot-chiplar" role="radiogroup" aria-label={t('Tannarx qanday kiritiladi')}>
              {[['jami', t("Tannarx — to'plamga jami")], ['bitta', t('Tannarx — har libosniki')]].map(([k, nom]) => (
                <button key={k} type="button" role="radio" aria-checked={f.tnTur === k} className={f.tnTur === k ? 'faol' : ''} onClick={() => setF({ ...f, tnTur: k })}>{nom}</button>
              ))}
            </div>
            <div className="libos-narxlar">
              {jamiTur ? (
                <label className="lf-tannarx">{t("To'plam tannarxi (jami)")}<SummaInput value={f.jami_tannarx ?? ''} onChange={set('jami_tannarx')} /><Info nom={t('Tannarx')}>{t("Butun to'plamni sotib olishga ketgan pul. Liboslarga ijara narxiga qarab bo'linadi (qimmatrog'iga ko'proq; narxi bir xil bo'lsa — teng) — yig'indisi aynan shu summa bo'ladi.")}</Info>
                  <small className="soz-mute">{birga != null ? t('har biriga ≈ {s}', { s: som(birga) }) : narxXil && tannarxBor ? t("ijara narxiga qarab bo'linadi") : t("faqat rahbar ko'radi")}</small>
                </label>
              ) : (
                <label className="lf-tannarx">{t('Tannarx (bittasiniki)')}<SummaInput value={f.tannarx ?? ''} onChange={set('tannarx')} /><Info nom={t('Tannarx')}>{TANNARX_INFO}</Info>
                  <small className="soz-mute">{t("faqat rahbar ko'radi")}</small>
                </label>
              )}
            </div>
            {jamiBorXato && <p className="xato" role="alert">{t("Oraliqda salonda bor artikullar bor — jami tannarx qolganlariga bo'linib, har birining tannarxi oshib ketadi. Oraliqni tuzating yoki «Tannarx — har libosniki» ni tanlang.")}</p>}
          </>
        )}
        <KichikNarx f={f} />
        <p className="malumot">
          {darhol ? t("Liboslar darhol katalogga chiqadi. Keyin har birining narxini alohida o'zgartirish mumkin.")
            : rahbar ? t("Ijara narxi va tannarx kiritilmasa, liboslar «Tasdiq kutmoqda» ro'yxatiga tushadi — narxni har biriga keyin kiritasiz.")
              : t('Liboslar rahbar narx va tannarxni tasdiqlagach katalogga chiqadi.')}
        </p>
      </fieldset>
      {rahbar && ybs.length > 0 && (
        <fieldset className="lf-bolim">
          <legend>{t('Qayerdan olingan')}</legend>
          <label>{t('Yetkazib beruvchi')}
            <select value={f.yetkazib_beruvchi || ''} onChange={set('yetkazib_beruvchi')}>
              <option value="">{t("Ko'rsatilmagan")}</option>
              {ybs.map((y) => <option key={y.id} value={y.id}>{y.nomi}</option>)}
            </select>
          </label>
          {f.yetkazib_beruvchi && <XaridTolovi xarid={xarid} value={tolov} onChange={setTolov} />}
        </fieldset>
      )}
      {rahbar && (
        <label>{t('Izoh')}<input maxLength={500} value={f.izoh || ''} onChange={set('izoh')} /></label>
      )}
      {yangilar.length > 0 && (
        <fieldset className="lf-bolim">
          <legend>{t('Har bir libos')}</legend>
          <p className="malumot">{t("Liboslar har xil bo'lsa — o'lcham, rang va narxni shu yerda alohida yozing. Bo'sh qolgan maydonga umumiy qiymat qo'yiladi.")}</p>
          <button type="button" className="havola" aria-expanded={jadval} onClick={() => setJadval(!jadval)}>
            {jadval ? t('Jadvalni yopish') : tn(yangilar.length, "Jadvalni ochish ({n} ta qator)")}
          </button>
          {jadval && (
            <div className="tt-jadval-ora">
              <table className="jadval tt-jadval">
                <thead><tr>
                  <th>{t('Artikul')}</th><th>{t("O'lcham")}</th><th>{t('Rang')}</th><th>{t('Ijara narxi')}</th>
                  {rahbar && !jamiTur && <th>{t('Tannarx')}</th>}
                </tr></thead>
                <tbody>
                  {yangilar.map((a) => (
                    <tr key={a}>
                      <td><b>{a}</b></td>
                      <td><input aria-label={t("{a} o'lchami", { a })} maxLength={20} value={qatorlar[a]?.olcham ?? ''} onChange={qatorOzgar(a, 'olcham')} /></td>
                      <td><input aria-label={t('{a} rangi', { a })} maxLength={50} value={qatorlar[a]?.rang ?? ''} onChange={qatorOzgar(a, 'rang')} /></td>
                      <td><SummaInput aria-label={t('{a} ijara narxi', { a })} placeholder={f.ijara_narxi ? guruhla(f.ijara_narxi) : ''} value={qatorlar[a]?.ijara_narxi ?? ''} onChange={qatorOzgar(a, 'ijara_narxi')} /></td>
                      {rahbar && !jamiTur && <td><SummaInput aria-label={t('{a} tannarxi', { a })} placeholder={f.tannarx ? guruhla(f.tannarx) : ''} value={qatorlar[a]?.tannarx ?? ''} onChange={qatorOzgar(a, 'tannarx')} /></td>}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </fieldset>
      )}
      <div className="lf-past">
        {xato ? <p className="xato r2-sabab">{xato}</p>
          : serverXato ? <p className="xato r2-sabab" role="alert">{serverXato}</p>
          : yetishmaydi.length > 0 && <p className="malumot r2-sabab">{t("To'ldiring: {nima}", { nima: yetishmaydi.join(', ') })}</p>}
        <div className="lf-tugmalar">
          {onBekor && <button type="button" className="ikkinchi" onClick={onBekor}>{t('Bekor qilish')}</button>}
          <button type="button" className="pos-tugma" disabled={!tayyor} onClick={yubor}>
            <NavIkona nom="bajarildi" className="tugma-ikon" />{band ? t("Qo'shilmoqda…") : soni && !xato && qoshiladi ? tn(qoshiladi, "{n} ta libosni qo'shish") : t("Liboslarni qo'shish")}
          </button>
        </div>
      </div>
    </div>
  )
}

function KategoriyaQator({ k, onSaqla, onOchir }) {
  const [nomi, setNomi] = useState(k.nomi)
  const [surov, setSurov] = useState(false)
  return (
    <div className="kategoriya-qator">
      <input value={nomi} maxLength={100} aria-label={t('Kategoriya nomi')} onChange={(e) => setNomi(e.target.value)} />
      <span className="malumot">{k.turi === 'aksessuar' ? t('Aksessuar') : t('Libos')}</span>
      <button className="ikkinchi kichik" disabled={!nomi.trim() || nomi.trim() === k.nomi} onClick={() => onSaqla(nomi.trim())}>{t('Saqlash')}</button>
      <button className="xavfli kichik" onClick={() => setSurov(true)}>{t("O'chirish")}</button>
      {surov && (
        <Tasdiq sarlavha={t("«{nom}» kategoriyasi o'chirilsinmi?", { nom: k.nomi })} tugma={t("Ha, o'chirish")}
          matn={t("Qaytarib bo'lmaydi. Ichida libos yoki aksessuar bo'lsa, o'chirilmaydi.")}
          onYop={() => setSurov(false)} onTasdiq={() => { setSurov(false); onOchir() }} />
      )}
    </div>
  )
}

function KategoriyaForma({ onYuborish }) {
  const [nomi, setNomi] = useState('')
  const [turi, setTuri] = useState('libos')
  return (
    <div className="kategoriya-forma">
        <input placeholder={t('Yangi kategoriya, masalan: Kuyov kostyumi')} aria-label={t('Kategoriya nomi')} value={nomi} onChange={(e) => setNomi(e.target.value)} />
        <select value={turi} aria-label={t('Kategoriya turi')} onChange={(e) => setTuri(e.target.value)}>
          <option value="libos">{t('Libos kategoriyasi')}</option>
          <option value="aksessuar">{t('Aksessuar kategoriyasi')}</option>
        </select>
        <button className="kichik" disabled={!nomi.trim()} onClick={() => onYuborish({ nomi: nomi.trim(), turi }).then((ok) => ok && setNomi(''))}>{t("Qo'shish")}</button>
    </div>
  )
}

// Libos pasporti (R2): «libos qachon bo'sh?» va «o'zini oqlayaptimi?» — tafsilot tepasida bir qarashda.
// Hozir kimda va qachon qaytadi; kelgusi bronlar; rahbarga — necha marta berilgan, ijara narxi bo'yicha jami va tannarxni qoplash.
const ZAKAZ_KORINADI = 4
function Pasport({ l, rahbar, onZakaz }) {
  const [p, setP] = useState(null)
  const [xato, setXato] = useState('')
  const [hammasi, setHammasi] = useState(false)
  // libos holati yoki joyi o'zgarsa (berish, qaytarish, ta'mir) — qayta o'qiladi
  const belgi = `${l.id}|${l.holat}|${l.mijozda}|${l.qaytish}`
  useEffect(() => {
    let bekor = false
    libosPasport(l.id).then((d) => { if (!bekor) { setP(d); setXato('') } }).catch((e) => { if (!bekor) setXato(xatoMatni(e)) })
    return () => { bekor = true }
  }, [l.id, belgi])
  if (xato) return <p className="xato">{xato}</p>
  if (!p) return <div className="r2p-pasport" aria-busy="true"><p className="malumot">{t('Pasport yuklanmoqda…')}</p></div>
  // boshqa filial zakazi (filialsiz libos): raqami va mijozi ko'rsatilmaydi — faqat sanalar
  const zakaz = (z) => (z.boshqa_filial ? <span className="malumot">{t('boshqa filialda')}</span> : onZakaz
    ? <button type="button" className="havola" onClick={() => onZakaz(z.zakaz_id)}>#{z.raqam}</button>
    : <span>#{z.raqam}</span>)
  const kelgusi = hammasi ? p.kelgusi : p.kelgusi.slice(0, ZAKAZ_KORINADI)
  const s = p.samaradorlik
  return (
    <section className="r2p-pasport" aria-label={t('Libos pasporti')}>
      <div className="r2p-band">
        <h4>{t('Hozir')}</h4>
        {p.hozir ? (
          <p>
            <span className={`holat ${p.hozir.kechikkan ? 'qarz' : 'berildi'}`}>{p.hozir.kechikkan ? t('Kechikmoqda') : t('Mijozda')}</span>{' '}
            {zakaz(p.hozir)}{p.hozir.mijoz ? ` · ${p.hozir.mijoz}` : ''}
            <small>{t('{sana} da qaytishi kerak', { sana: sanaMatniQisqa(p.hozir.qaytarish) })}</small>
          </p>
        ) : <p>{l.holat === 'bosh' ? t('Salonda — ijaraga tayyor') : `${t('Salonda')} · ${HOLAT[l.holat] || l.holat}`}</p>}
      </div>
      <div className="r2p-band">
        <h4>{t('Kelgusi bronlar')}{p.kelgusi.length > 0 && <span className="tab-son">{p.kelgusi.length}</span>}</h4>
        {p.kelgusi.length === 0 ? <p className="malumot">{t("Bron yo'q — istalgan sanaga berish mumkin.")}</p> : (
          <ul className="r2p-bronlar">
            {kelgusi.map((z, i) => (
              <li key={z.zakaz_id ?? `b${i}`}>
                <b>{sanaMatniQisqa(z.olib_ketish).slice(0, 5)}–{sanaMatniQisqa(z.qaytarish).slice(0, 5)}</b> {zakaz(z)} <span className="malumot">{z.mijoz}</span>
              </li>
            ))}
          </ul>
        )}
        {p.kelgusi.length > ZAKAZ_KORINADI && (
          <button type="button" className="havola" onClick={() => setHammasi(!hammasi)}>
            {hammasi ? t('Kamroq') : tn(p.kelgusi.length - ZAKAZ_KORINADI, 'Yana {n} ta')}
          </button>
        )}
      </div>
      {rahbar && s && (
        <div className="r2p-band">
          <h4>{t("O'zini oqlashi")}</h4>
          <p>{s.kiyilgan > 0 ? tn(s.kiyilgan, '{n} marta kiyilgan') : t('Hali kiyilmagan')}<small>{t('mijozga berilgan zakazlar')}</small></p>
          <p>{s.berilgan > 0 ? tn(s.berilgan, "{n} ta ijara (to'langan zakaz)") : t('Hali ijaraga berilmagan')}
            {s.oxirgi_berilgan && <small>{t('oxirgi marta {sana}', { sana: sanaMatniQisqa(s.oxirgi_berilgan) })}</small>}</p>
          <p>{belgili(t("Ijara narxi bo'yicha jami: *{s}*", { s: som(s.ijara_jami) }), 'b')}
            <small>{s.qoplash_foiz == null ? t('tannarx kiritilmagan — qoplash hisoblanmaydi') : t('tannarxning {p} foizi qoplangan', { p: s.qoplash_foiz })}</small></p>
          {s.qoplash_foiz != null && (
            <div className="r2p-qoplash" role="img" aria-label={t('Tannarx {p}% qoplangan', { p: s.qoplash_foiz })}>
              <i style={{ '--foiz': `${Math.min(100, s.qoplash_foiz)}%` }} />
            </div>
          )}
        </div>
      )}
      {rahbar && <LibosTarixi id={l.id} belgi={belgi} onZakaz={onZakaz} />}
    </section>
  )
}

const TARIX_KORINADI = 8
const ZAKAZ_HOLATI = () => ({ bron: t('bron'), berildi: t('mijozda'), qaytarildi: t('qaytarildi'), yopildi: t('yopildi') })
// Jurnal vaqti (UTC) — mahalliy «YYYY-MM-DDTHH:MM»: kun sanalari bilan bir qatorda saralanadi
const mahalliy = (v) => { const d = new Date(v), n = (x) => String(x).padStart(2, '0'); return `${d.getFullYear()}-${n(d.getMonth() + 1)}-${n(d.getDate())}T${n(d.getHours())}:${n(d.getMinutes())}` }

// Libos tarixi (egasi, 2026-12-28) — rahbarga: kimlar kiygan, ta'mirlar va libos o'zgarishlari, yangisi birinchi.
// Bosilgandagina yuklanadi; libos berilsa yoki qaytsa (`belgi`) qayta o'qiladi
function LibosTarixi({ id, belgi, onZakaz }) {
  const [ochiq, setOchiq] = useState(false)
  const [d, setD] = useState(null)
  const [xato, setXato] = useState('')
  const [hammasi, setHammasi] = useState(false)
  useEffect(() => {
    if (!ochiq) return undefined
    let bekor = false
    libosTarix(id).then((r) => { if (!bekor) { setD(r); setXato('') } }).catch((e) => { if (!bekor) setXato(xatoMatni(e)) })
    return () => { bekor = true }
  }, [ochiq, id, belgi])
  const holat = ZAKAZ_HOLATI()
  const voqealar = !d ? [] : [
    ...d.ijaralar.map((z) => ({ k: `z${z.zakaz_id}`, sana: String(z.olib_ketish), tur: 'ijara', z })),
    ...d.tamirlar.map((x, i) => ({ k: `t${i}`, sana: String(x.boshlangan), tur: 'tamir', x })),
    ...d.jurnal.map((j, i) => ({ k: `j${i}`, sana: mahalliy(j.vaqt), tur: 'jurnal', j })),
    // ko'plab qo'shilgan libosning jurnali umumiy («5 ta libos») — qo'shilgan kuni baribir ko'rinsin
    ...(d.jurnal.some((j) => j.harakat === 'libos_qoshildi') ? [] : [{ k: 'q', sana: String(d.qoshilgan), tur: 'qoshildi' }]),
  ].sort((a, b) => (a.sana < b.sana ? 1 : a.sana > b.sana ? -1 : 0))
  const korinadi = hammasi ? voqealar : voqealar.slice(0, TARIX_KORINADI)
  const qator = (v) => {
    if (v.tur === 'ijara') {
      const z = v.z
      return (
        <>
          <b>{sanaMatniQisqa(z.olib_ketish).slice(0, 5)}–{sanaMatniQisqa(z.qaytarish)}</b>{' '}
          {onZakaz ? <button type="button" className="havola" onClick={() => onZakaz(z.zakaz_id)}>#{z.raqam}</button> : <span>#{z.raqam}</span>}{' '}
          <span>{z.mijoz}</span>{' '}
          <span className="malumot">{[som(z.narx), z.holat === 'bron' && String(z.olib_ketish) < bugunIso() ? t('olib ketilmagan') : (holat[z.holat] || z.holat_nomi)].join(' · ')}</span>
        </>
      )
    }
    if (v.tur === 'tamir') {
      const x = v.x
      return (
        <>
          <b>{sanaMatniQisqa(x.boshlangan)}</b> {t("Ta'mir: {ish}", { ish: x.ish_turi })}{' '}
          <span className="malumot">{[x.kim, x.narx ? som(x.narx) : null, x.tugagan ? null : t("hali ta'mirda")].filter(Boolean).join(' · ')}</span>
        </>
      )
    }
    if (v.tur === 'qoshildi') return <><b>{sanaMatniQisqa(v.sana)}</b> {t("Katalogga qo'shildi")}{d.qoshgan && <span className="malumot"> · {d.qoshgan}</span>}</>
    const j = v.j
    const ozgarish = j.eski ? `${qiymat(j.eski, j.harakat)} → ${qiymat(j.yangi, j.harakat)}` : (j.yangi ? qiymat(j.yangi, j.harakat) : '')
    return (
      <>
        <b>{sanaMatniQisqa(v.sana)}</b> {harakatNomi(j.harakat)}{ozgarish && `: ${ozgarish}`}
        {j.xodim && <span className="malumot"> · {j.xodim}</span>}
      </>
    )
  }
  return (
    <div className="r2p-band r2p-tarix">
      <h4>{t('Libos tarixi')}{d && <span className="tab-son">{tn(d.kiyilgan, '{n} marta kiyilgan')}</span>}</h4>
      {!ochiq ? (
        <button type="button" className="havola" aria-expanded={false} onClick={() => setOchiq(true)}>{t('Tarixni ko\'rish')}</button>
      ) : xato ? (
        <>
          <p className="xato" role="alert">{xato}</p>
          <button type="button" className="havola" onClick={() => { setOchiq(false); setXato('') }}>{t('Tarixni yopish')}</button>
        </>
      ) : !d ? <p className="malumot" aria-busy="true">{t('Yuklanmoqda…')}</p> : (
        <>
          <ul className="r2p-bronlar r2p-tarix-royxat">
            {korinadi.map((v) => <li key={v.k}>{qator(v)}</li>)}
          </ul>
          {d.ijaralar_jami > d.ijaralar.length && (
            <p className="malumot">{t('Oxirgi {n} ta ijara ko\'rsatildi (jami {j} ta).', { n: d.ijaralar.length, j: d.ijaralar_jami })}</p>
          )}
          <span className="r2p-tarix-tugmalar">
            {voqealar.length > TARIX_KORINADI && (
              <button type="button" className="havola" onClick={() => setHammasi(!hammasi)}>
                {hammasi ? t('Kamroq') : tn(voqealar.length - TARIX_KORINADI, 'Yana {n} ta')}
              </button>
            )}
            <button type="button" className="havola" aria-expanded onClick={() => { setOchiq(false); setHammasi(false) }}>{t('Tarixni yopish')}</button>
          </span>
        </>
      )}
    </div>
  )
}
