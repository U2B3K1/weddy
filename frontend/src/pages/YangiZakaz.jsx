import { useCallback, useEffect, useRef, useState } from 'react'
import Info from '../components/Info'
import { vitrinaOch } from '../components/vitrinaHolat'
import NavIkona from '../components/NavIkona'
import StandartRasm from '../components/StandartRasm'
import { SalonchiForma } from './Salonchilar'
import Manekin from '../components/Manekin'
import CalendarPage from '../components/kalendar/CalendarPage'
import { Bezak, Muhr, VaraqSana } from '../components/Varaq'
import { BoshXulosa } from '../components/BoshJoy'
import { bugunIso, kunQosh, oyKunli, oyKunliToliq } from '../components/kalendar/sana'
import { ilovaTili, t, tn } from '../lugat'
import { kalendar, aksessuarManekinSaqla, boshAksessuarlar, filiallar, boshLiboslar, kategoriyalar, mijozQidir, qulf, qulfOchir, manekinSaqla, salonchiQosh, salonchilar, saqlangan, som, guruhla, ustamaFoiz, xizmatTurlari, zakazYarat, xatoMatni, sanaMatni } from '../api'
import SummaInput from '../components/SummaInput'
import Tasdiq from '../components/Tasdiq'

// Yangi zakaz: 1) sana, 2) libos tanlash, 3) mijoz va saqlash (4-bo'lim). O'ngda (telefonda pastda) zakaz
// varaqasi tanlangan sari to'ladi; saqlangach unga muhr bosiladi.
// C-13: qoralama xodimga bog'langan — planshetga boshqa xodim kirsa, oldingining sana va mijozi unda ochilmaydi
// (aks holda zakaz va bonus boshqa xodimga yozilib ketardi). Eski umumiy kalit bir marta tozalanadi.
const QORALAMA = 'libosa.yangi_zakaz'
const qoralamaKaliti = () => `${QORALAMA}.${saqlangan.xodim()?.id ?? 'nomalum'}`
const qoralamaOl = () => {
  let q
  try { sessionStorage.removeItem(QORALAMA); q = JSON.parse(sessionStorage.getItem(qoralamaKaliti())) || {} } catch { return {} }
  // Kecha qoldirilgan qoralama: o'tgan sana bilan davom etib bo'lmaydi (server rad etadi) — sana qaytadan tanlanadi
  if (q.dan && q.dan < bugunIso()) q = { ...q, dan: '', gacha: '', qadam: 1 }
  // Tanlangan liboslar qoralamada saqlanmaydi — 3-qadamga libossiz qaytib qolmaslik uchun libos tanloviga
  return { ...q, qadam: Math.min(q.qadam || 1, 2) }
}
// Telefondagi raqamlar soni: 9 (90 123 45 67) yoki 12 (998 90 123 45 67) — to'liq raqam
const UZUN_IJARA_KUN = 30  // backend orders/views.py bilan bir xil: bundan uzun ijara — tasdiq (egasi, 2026-12-24)
const telefonRaqamlari = (v) => v.replace(/\D/g, '').length
const faqatRaqam = (v) => v.replace(/\D/g, '')
// Raqam to'liq terildimi: mahalliy 9 xona yoki +998 bilan 12 xona — shunda mijoz o'zi qidiriladi
// («+998 90 1234» kabi chala raqam bo'yicha «yangi mijoz» chiqib ketmasin)
// «8 90 123 45 67» (eski terish) va «00998 …» ham to'liq — server ularni +998 ga keltiradi (orders.models.telefon_normal)
const toliqRaqam = (v) => { const r = faqatRaqam(v); return r.startsWith('00998') ? r.length === 14 : r.startsWith('998') ? r.length === 12 : r.length === 9 || (r.length === 10 && r[0] === '8' && !v.trim().startsWith('+')) }
// Shundan uzoq ijara odatda kalendarda adashib bosilgan bo'ladi — sotuvchi ogohlantiriladi
const UZOQ_IJARA_KUN = 7
// Server vaqti UTC da keladi — mahalliy vaqtda «25.10.2026 14:30»
const vaqtMatni = (s) => {
  const v = new Date(s), n = (x) => String(x).padStart(2, '0')
  return `${n(v.getDate())}.${n(v.getMonth() + 1)}.${v.getFullYear()} ${n(v.getHours())}:${n(v.getMinutes())}`
}
const kunlar = (a, b) => Math.round((Date.parse(b) - Date.parse(a)) / 86400000) + 1
const QADAMLAR = [t('Sana'), t('Libos tanlash'), t('Mijoz va tasdiq')]  // kanvas nomlari
const sanaMatniQisqa = (iso) => { const [, m, d] = iso.split('-').map(Number); return `${d} ${oyKunli(m - 1)}` }
const sanaUzun = (iso) => { if (!iso) return '—'; const [, m, d] = iso.split('-').map(Number); return `${d} ${oyKunliToliq(m - 1)}` }
// Bron muddati: «bugun 21:06», «ertaga 21:06» yoki «03.11.2026 21:06»
const muddatMatni = (s) => {
  const v = new Date(s), n = (x) => String(x).padStart(2, '0'), soat = `${n(v.getHours())}:${n(v.getMinutes())}`
  const kunFarqi = Math.round((new Date(v.getFullYear(), v.getMonth(), v.getDate()) - new Date().setHours(0, 0, 0, 0)) / 86400000)
  return kunFarqi === 0 ? t('bugun {s}', { s: soat }) : kunFarqi === 1 ? t('ertaga {s}', { s: soat }) : vaqtMatni(s)
}

// Zakaz varaqasi: to'y taklifnomasidek — sana, kimga, liboslar va jami tanlangan sari yozilib boradi.
// Saqlangach (muhr bilan) shu varaq zakazning yakuniy ko'rinishi bo'ladi.
function VaraqRoyxat({ liboslar, aksessuarlar, aksSoni, ustama, ustamaSumma }) {
  const aks = aksessuarlar.filter((a) => aksSoni[a.id] > 0)
  if (liboslar.length === 0 && aks.length === 0) return null
  return (
    <ul className="varaq-royxat">
      {liboslar.map((l) => (
        <li key={l.id}>
          {l.rasm ? <img src={l.rasm} alt="" /> : <span className="varaq-siluet"><StandartRasm /></span>}
          <span><b>{l.artikul}</b> {l.nomi}</span>
          <span className="varaq-narx">{som(l.ijara_narxi)}</span>
        </li>
      ))}
      {aks.map((a) => (
        <li key={`a${a.id}`} className="varaq-aks">
          <span>{a.nomi} × {aksSoni[a.id]}</span>
          <span className="varaq-narx">{som(a.ijara_narxi * aksSoni[a.id])}</span>
        </li>
      ))}
      {ustama.foiz > 0 && (
        <li className="varaq-aks">
          <span>{t('Ustama {f}% ({nom})', { f: ustama.foiz, nom: ustama.nomi || t('mavsumiy') })}</span>
          <span className="varaq-narx">{som(ustamaSumma)}</span>
        </li>
      )}
    </ul>
  )
}

// Tashqaridan ochilganda (Kalendar katagi, Mijoz kartasi) — `boshlangich` = { n, dan?, gacha?, libos_id?, mijoz?: { telefon, fio } }.
// Har yangi `n` bir marta qo'llanadi va sessiya qoralamasi ustidan yoziladi; bo'limga keyin qaytilganda qoralama davom etadi
// (qo'llangan `n` modulda eslab qolinadi — App eski `boshlangich` ni uzatib tursa ham ish qayta tozalanmaydi. Sahifa yangilansa
// App dagi `n` hisobi ham, bu qiymat ham noldan boshlanadi — shuning uchun sessionStorage emas).
let qollanganN = null
const yangiBoshlangich = (b) => Boolean(b?.n) && b.n !== qollanganN
// Boshlang'ich qiymatlar: o'tgan sana olinmaydi; sana va libos bo'lsa — 2-qadam (libos yuklangach tanlanadi)
const boshlangichdan = (b) => {
  const sana = Boolean(b.dan && b.gacha && b.gacha >= b.dan && b.dan >= bugunIso())
  return { qadam: sana && b.libos_id ? 2 : 1, dan: sana ? b.dan : '', gacha: sana ? b.gacha : '',
    telefon: b.mijoz?.telefon || '', fio: b.mijoz?.fio || '', salonchi: '' }
}

export default function YangiZakaz({ boshlangich, ...props }) {
  const [faolN, setFaolN] = useState(() => (yangiBoshlangich(boshlangich) ? boshlangich.n : null))
  // ochiq turganda yangi `n` kelsa — forma yangidan (avvalgi render ma'lumotidan holat: React tavsiya qilgan usul)
  if (boshlangich?.n && boshlangich.n !== faolN && yangiBoshlangich(boshlangich)) setFaolN(boshlangich.n)
  useEffect(() => { if (faolN) qollanganN = faolN }, [faolN])
  return <YangiZakazForma key={faolN ?? 'qoralama'} boshlangich={faolN && boshlangich?.n === faolN ? boshlangich : null} {...props} />
}

function YangiZakazForma({ onTayyor, onTolov, boshlangich }) {
  const q0 = useState(() => (boshlangich ? boshlangichdan(boshlangich) : qoralamaOl()))[0]
  // Kalendardan kelgan libos — ro'yxat yuklangach tanlanadi (bir marta)
  const kutilganLibos = useRef(q0.qadam === 2 ? boshlangich?.libos_id : null)
  // Mijoz kartasidan kelgan ism faqat o'sha raqamga tegishli — raqam almashtirilsa (o'zgartirilmagan) ism ham tozalanadi
  const boshMijoz = useRef(boshlangich?.mijoz || null)
  const [qadam, setQadam] = useState(q0.qadam || 1) // 1 Sana → 2 Libos → 3 Mijoz
  // Qadam almashganda sahifa boshidan ko'rinadi (telefonda oldingi qadamning pastida qolib ketmasin)
  useEffect(() => { window.scrollTo(0, 0) }, [qadam])
  const [dan, setDan] = useState(q0.dan || '')
  const [gacha, setGacha] = useState(q0.gacha || '')
  // Kanvas: kalendar kunlarida «N bo'sh» — 90 kunlik bandlik bir marta olinadi
  const [bandlik, setBandlik] = useState(null)
  useEffect(() => { const b = bugunIso(); kalendar(b, kunQosh(b, 89)).then(setBandlik).catch(() => {}) }, [])
  const boshSoni = useCallback((k) => (bandlik
    ? bandlik.filter((l) => l.holat === 'bosh' && !l.bronlar.some((b) => k >= b.dan && k <= b.band_gacha)).length : null), [bandlik])
  const [telefon, setTelefon] = useState(q0.telefon || '')
  const [mijoz, setMijoz] = useState(null)
  const [fio, setFio] = useState(q0.fio || '')
  const [saqlanmoqda, setSaqlanmoqda] = useState(false)
  const [uzunSurov, setUzunSurov] = useState(false)  // 30 kundan uzun ijara — tasdiq oynasi
  const [manba, setManba] = useState('boshqa')
  const [salonchiRoyxat, setSalonchiRoyxat] = useState([])
  const [salonchi, setSalonchi] = useState(q0.salonchi || '')
  // Mijozga beriladigan hujjatlar (shartnoma, chek) tili — xodim tilidan alohida (TIL_TZ, 4-bosqich); boshida ilova tili
  const [hujjatTili, setHujjatTili] = useState(q0.hujjatTili || ilovaTili())
  // kelishilgan pul garovi (ixtiyoriy; egasi, 2026-12-15) — faqat yoziladi, pul libos berilganda olinadi
  const [garov, setGarov] = useState(q0.garov || '')
  useEffect(() => { salonchilar().then(setSalonchiRoyxat).catch(() => {}) }, [])
  // Salonchi xizmatlari (makiyaj va boshqa): libos narxi o'zgarmaydi, xizmat alohida qo'shiladi. Narxni faqat rahbar o'zgartiradi
  const [xizmatRoyxat, setXizmatRoyxat] = useState([])
  const [xizmatTanlov, setXizmatTanlov] = useState({})  // { turId: { narx, salonchi } }
  const rahbarMi = saqlangan.xodim()?.rol === 'rahbar'
  useEffect(() => { xizmatTurlari().then(setXizmatRoyxat).catch(() => {}) }, [])
  const xizmatSumma = xizmatRoyxat.reduce((s, x) => s + (xizmatTanlov[x.id] ? Number(xizmatTanlov[x.id].narx ?? x.narx) || 0 : 0), 0)
  const xizmatTanla = (x) => setXizmatTanlov((e) => { const { [x.id]: bor, ...qolgan } = e; return bor ? qolgan : { ...e, [x.id]: { narx: String(x.narx), salonchi: '' } } })
  const tanlanganSalonchi = salonchiRoyxat.find((s) => String(s.id) === String(salonchi))
  const [bandlar, setBandlar] = useState(false)
  // Telefonda o'lcham, rang, narx, filial va «Bandlar ham» — «Filtr» tugmasi ortida (ro'yxat birinchi ekranda ko'rinsin)
  const [filtrOchiq, setFiltrOchiq] = useState(false)
  // Kategoriya tablari Sozlamadagi tartibda (alifbo emas): salonning asosiy kategoriyasi birinchi ochiladi
  const [katTartib, setKatTartib] = useState([])
  useEffect(() => { kategoriyalar().then((r) => setKatTartib(r.filter((k) => k.turi !== 'aksessuar').map((k) => k.nomi))).catch(() => {}) }, [])
  const [liboslar, setLiboslar] = useState(null)
  const [tanlangan, setTanlangan] = useState([])
  // Sahifadan chiqib ketilsa yoki sana o'zgarsa qulflar bo'shatiladi — boshqa sotuvchi 15 daqiqa kutmasin
  const qulflangan = useRef([])
  useEffect(() => { qulflangan.current = tanlangan.map((l) => l.id) }, [tanlangan])
  const qulflarniOchir = () => { qulflangan.current.forEach(qulfOchir); qulflangan.current = [] }
  useEffect(() => qulflarniOchir, [])
  const [aksessuarlar, setAksessuarlar] = useState([])
  const [aksSoni, setAksSoni] = useState({})
  // Zakaz libos turgan filialga yoziladi: aksessuarlar ham o'sha filialdan sanalsin (rahbar «Barcha filiallar»da boshqa
  // filial libosini tanlasa, ro'yxatda «bo'sh» ko'ringan aksessuar saqlashda rad etilardi)
  const aksFilial = tanlangan.find((l) => l.filial)?.filial || null
  const aksFilialRef = useRef(aksFilial)
  useEffect(() => { aksFilialRef.current = aksFilial }, [aksFilial])
  // aksessuar tanlangan soni bo'sh donalardan oshmasin (ro'yxat yangilanganda)
  const aksSoniniMosla = (a) => setAksSoni((eski) => {
    const yangiSon = Object.fromEntries(Object.entries(eski).map(([id, n]) => [id, Math.min(n, a.find((x) => String(x.id) === id)?.bosh_soni || 0)]))
    return Object.keys(eski).some((id) => yangiSon[id] !== eski[id]) ? yangiSon : eski
  })
  const [xabar, setXabar] = useState('')
  const [zakaz, setZakaz] = useState(null)
  // Saqlangach fokus sarlavhaga: ekran o'quvchi va klaviatura «Zakaz #N saqlandi» dan boshlaydi
  const sarlavha = useRef(null)
  useEffect(() => { if (zakaz) sarlavha.current?.focus() }, [zakaz])
  const [manekin, setManekin] = useState(null) // 4.5: tanlangan libos manekinda
  // FT-3.2: kategoriya, o'lcham, rang, narx bo'yicha filtr; qidiruvda band libos ham chiqadi (FT-2.2)
  const [filtr, setFiltr] = useState({ kat: '', olcham: '', rang: '', narx: '', q: '', filial: '' })
  // Filiallar: standart — shu qurilma filiali; biriktirilmagan libos bitta filialli salonda hamma joyda, bir nechtasida faqat filtrsiz
  const [fil, setFil] = useState([])
  useEffect(() => {
    filiallar().then((r) => { setFil(r.filiallar); if (r.joriy) setFiltr((f) => ({ ...f, filial: String(r.joriy) })) }).catch(() => {})
  }, [])

  // Qoralama: 10 daqiqa harakatsizlikdan keyin chiqib ketilsa yoki sahifa yangilansa yarim zakaz yo'qolmaydi.
  useEffect(() => {
    try { sessionStorage.setItem(qoralamaKaliti(), JSON.stringify({ qadam, dan, gacha, telefon, fio, salonchi, hujjatTili, garov })) } catch { /* xotira yopiq */ }
  }, [qadam, dan, gacha, telefon, fio, salonchi, hujjatTili, garov])

  const aksJami = aksessuarlar.reduce((s, a) => s + a.ijara_narxi * (aksSoni[a.id] || 0), 0)
  const asosiy = tanlangan.reduce((s, l) => s + l.ijara_narxi, 0) + aksJami
  // FT-15.2: mavsumiy ustama olib ketish kuniga qarab; yakuniy narxni server hisoblaydi
  const [ustama, setUstama] = useState({ foiz: 0, nomi: null })
  useEffect(() => {
    let bekor = false
    const nol = { foiz: 0, nomi: null }
    const so = dan ? ustamaFoiz(dan).then((r) => ({ foiz: Number(r.foiz), nomi: r.nomi })).catch(() => nol) : Promise.resolve(nol)
    so.then((r) => { if (!bekor) setUstama(r) })
    return () => { bekor = true }
  }, [dan])
  const ustamaSumma = Math.round((asosiy * ustama.foiz) / 100)
  const jami = asosiy + ustamaSumma

  // Mijoz qidiruvi: to'liq raqam terilganda o'zi (300 ms dan keyin), chala raqamda — maydondan chiqqanda.
  // Natija qaysi raqamga tegishliligi eslab qolinadi: raqam o'zgarsa eski mijoz (yoki «yangi mijoz») hisobga olinmaydi.
  const [qidirilgan, setQidirilgan] = useState('')
  const sorov = useRef(0)
  const mijozniTekshir = async () => {
    const r = faqatRaqam(telefon)
    if (!r || r === qidirilgan) return
    const n = ++sorov.current
    setQidirilgan(r); setMijoz(null)
    let m
    try {
      const javob = await mijozQidir(telefon)
      m = javob?.topildi === false ? { yangi: true } : javob  // A-39: topilmasa 200 { topildi: false }
    } catch { m = { yangi: true } }  // eski backend 404 qaytaradi (o'tish davri); tarmoq xatosida ham — saqlashda server raqam bo'yicha topadi
    if (n === sorov.current) setMijoz(m)  // orada boshqa raqam qidirilgan bo'lsa — eski javob yozilmaydi
  }
  useEffect(() => {
    if (!toliqRaqam(telefon)) return undefined
    const taymer = setTimeout(mijozniTekshir, 300)
    return () => clearTimeout(taymer)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [telefon])
  const joriyMijoz = faqatRaqam(telefon) === qidirilgan ? mijoz : null
  // Yangi mijoz ismsiz yaratilmaydi: ro'yxat, eslatma va qo'ng'iroqlarda ism o'rnida raqam chiqib qolardi
  const ismKerak = Boolean(joriyMijoz?.yangi && !fio.trim())

  // Kalendardan kelgan libos: bo'sh bo'lsa qulf bilan tanlanadi va o'z kategoriyasi ochiladi; bo'lmasa — sababi bilan xabar
  const boshLibosniTanla = async (id, royxat) => {
    const libos = royxat.find((x) => x.id === id)
    if (libos && !libos.band && !libos.qulflangan) {
      try {
        await qulf(libos.id, dan, gacha)
        setTanlangan([libos])
        setFiltr((f) => ({ ...f, kat: libos.kategoriya, filial: libos.filial == null || String(libos.filial) === f.filial ? f.filial : '' }))
      } catch (e) { setXabar(xatoMatni(e, t("Libosni tanlab bo'lmadi — ro'yxatdan boshqasini tanlang."))) }
      return
    }
    let b = libos  // bo'shlar ro'yxatida yo'q — band yoki boshqa sotuvchi rasmiylashtiryapti: nomi va eng yaqin bo'sh sanasi uchun
    if (!b) { try { b = (await boshLiboslar(dan, gacha, true)).find((x) => x.id === id) } catch { /* xabar umumiy bo'ladi */ } }
    const nom = b ? `${b.artikul} ${b.nomi}` : ''
    setXabar(!b ? t("Tanlangan libos bu sanalarda bo'sh emas — ro'yxatdan boshqasini tanlang.")
      : b.qulflangan ? t("{l} bu sanalarda boshqa sotuvchi rasmiylashtiryapti — ro'yxatdan boshqasini tanlang.", { l: nom })
        : b.eng_yaqin_bosh ? t("{l} bu sanalarda band (eng yaqin bo'sh sana: {s}) — ro'yxatdan boshqasini tanlang.", { l: nom, s: b.eng_yaqin_bosh })
          : t("{l} bu sanalarda band — ro'yxatdan boshqasini tanlang.", { l: nom }))
  }

  const telefonOzgar = (v) => {
    setTelefon(v)
    const b = boshMijoz.current
    if (b && faqatRaqam(v) !== faqatRaqam(b.telefon || '')) { boshMijoz.current = null; if (fio === (b.fio || '')) setFio('') }
  }

  const tanlash = async (l) => {
    setXabar('')
    if (tanlangan.some((x) => x.id === l.id)) {
      qulfOchir(l.id)
      return setTanlangan((eski) => eski.filter((x) => x.id !== l.id))
    }
    try {
      await qulf(l.id, dan, gacha) // 15 daqiqaga boshqa sotuvchidan yashiriladi
      // (745) javob kelgandagi tanlov ustiga: ikki libos tez ketma-ket bosilsa birinchisi tushib qolmasin, bittasi
      // ikki marta bosilsa — ikki marta qo'shilmasin
      setTanlangan((eski) => (eski.some((x) => x.id === l.id) ? eski : [...eski, l]))
    } catch (e) {
      setXabar(xatoMatni(e, t("Libosni tanlab bo'lmadi.")))
      setLiboslar(await boshLiboslar(dan, gacha, bandlar, filtr.q))
    }
  }

  // `uzunTasdiq` — faqat tasdiq oynasidan `true` (tugma bosilganda birinchi argument — hodisa obyekti)
  const saqlash = async (uzunTasdiq) => {
    setXabar('')
    if (!telefon) return setXabar(t('Mijoz telefonini kiriting.'))
    if (telefonRaqamlari(telefon) < 9) return setXabar(t("Telefon raqami to'liq emas: masalan, +998 90 123 45 67."))
    if (!joriyMijoz || ismKerak) return undefined  // tugma o'chiq bo'ladi; sababi tugma ostida yozilgan
    if (saqlanmoqda) return undefined // ikki marta bosilsa ikkinchi so'rov yuborilmaydi
    if (kunlar(dan, gacha) > UZUN_IJARA_KUN && uzunTasdiq !== true) return setUzunSurov(true)  // «Muddat» kabi ikki chetini qo'shib (511)
    setSaqlanmoqda(true)
    try {
      const yaratildi = await zakazYarat({ telefon, fio: joriyMijoz.yangi ? fio.trim() : '', manba: joriyMijoz.yangi && !salonchi ? manba : undefined,
        salonchi: salonchi ? Number(salonchi) : undefined, dan, gacha, liboslar: tanlangan.map((l) => l.id),
        aksessuarlar: Object.entries(aksSoni).flatMap(([id, n]) => Array(n).fill(Number(id))), hujjat_tili: hujjatTili,
        ...(uzunTasdiq === true ? { uzun_ijara_tasdiq: true } : {}),
        ...(Number(garov) > 0 ? { garov_summa: Number(garov) } : {}),
        ...(xizmatSumma > 0 || Object.keys(xizmatTanlov).length ? { xizmatlar: Object.entries(xizmatTanlov).map(([id, v]) => {
          const x = xizmatRoyxat.find((q) => q.id === Number(id))
          return { tur: Number(id), ...(rahbarMi && Number(v.narx) !== x?.narx ? { narx: Number(v.narx) || 0 } : {}), ...(v.salonchi ? { salonchi: Number(v.salonchi) } : {}) }
        }) } : {}) })
      try { sessionStorage.removeItem(qoralamaKaliti()) } catch { /* xotira yopiq */ }
      qulflangan.current = [] // server qulflarni o'zi olib tashladi
      setZakaz(yaratildi)
    } catch (e) {
      setXabar(xatoMatni(e, t("Zakazni saqlab bo'lmadi.")))  // maydon xatosi va uzilgan aloqa (C-14) ham — faqat `detail` emas
      // Faqat band bo'lib qolgan liboslar tanlovdan chiqadi; qolganlari (va mijoz ma'lumotlari) saqlanadi
      try {
        const l = await boshLiboslar(dan, gacha, bandlar, filtr.q)
        setLiboslar(l)
        // qidiruv yozilgan bo'lsa ro'yxatda faqat mos liboslar: tanlov qidiruvsiz ro'yxat bo'yicha tekshiriladi
        // (aks holda qidiruvga mos kelmagan tanlangan libos «band» deb chiqib ketardi)
        const toliq = filtr.q ? await boshLiboslar(dan, gacha, bandlar) : l
        setTanlangan((eski) => eski.filter((y) => toliq.some((x) => x.id === y.id && !x.band && !x.qulflangan)))
      } catch { /* tarmoq: tanlov o'zgarmaydi */ }
    } finally {
      setSaqlanmoqda(false)
    }
  }

  const yangi = () => {
    setZakaz(null); setLiboslar(null); setTanlangan([]); setMijoz(null); setQidirilgan(''); setAksessuarlar([]); setAksSoni({})
    setDan(''); setGacha(''); setTelefon(''); setFio(''); setSalonchi(''); setManba('boshqa'); setGarov(''); setXizmatTanlov({}); setQadam(1)
  }

  // Sanalar to'lishi bilan libos ro'yxati o'zi yangilanadi («Liboslarni ko'rsatish» tugmasi kerak emas).
  useEffect(() => {
    if (!dan || !gacha || gacha < dan || zakaz) return undefined
    let bekor = false
    qulflarniOchir() // eski sanalar uchun olingan qulflar endi kerak emas — tanlov baribir tozalanadi
    Promise.all([boshLiboslar(dan, gacha, bandlar, filtr.q), boshAksessuarlar(dan, gacha)]).then(([l, a]) => {
      if (bekor) return
      setLiboslar(l); setAksessuarlar(a); setTanlangan([]); setAksSoni({})
      const id = kutilganLibos.current
      if (id) { kutilganLibos.current = null; boshLibosniTanla(id, l) }
    }).catch(() => {})
    return () => { bekor = true }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [dan, gacha])

  // FT-1.4: boshqa sotuvchi libosni band qilsa yoki qulflasa, ro'yxat sahifani yangilamasdan o'zgaradi.
  const royxatOchiq = liboslar !== null && !zakaz
  // Libos tanlanib zakaz filiali o'zgarsa — aksessuarlar darhol o'sha filial bo'yicha qayta sanaladi
  useEffect(() => {
    if (!royxatOchiq || !dan || !gacha) return undefined
    let bekor = false
    boshAksessuarlar(dan, gacha, aksFilial).then((a) => { if (!bekor) { setAksessuarlar(a); aksSoniniMosla(a) } }).catch(() => {})
    return () => { bekor = true }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [aksFilial])
  useEffect(() => {
    if (!royxatOchiq || !dan || !gacha) return undefined
    let bekor = false
    const taymer = setInterval(async () => {
      try {
        const f = aksFilialRef.current
        // qidiruvda ro'yxat faqat mos liboslar — tanlov qidiruvsiz ro'yxat bo'yicha tekshiriladi
        const [l, a, toliqQ] = await Promise.all([boshLiboslar(dan, gacha, bandlar, filtr.q), boshAksessuarlar(dan, gacha, f),
          filtr.q ? boshLiboslar(dan, gacha, bandlar) : null])
        const toliq = toliqQ || l
        if (bekor) return // orada qidiruv yoki sana almashgan — eski javob yangi ro'yxat ustiga yozilmaydi
        setLiboslar(l)
        // so'rov paytida boshqa filial libosi tanlangan bo'lsa — eski filial sanog'i yangisining ustiga yozilmasin
        if (aksFilialRef.current === f) {
          setAksessuarlar(a)
          // Aksessuar donasi orada boshqa zakazga ketgan bo'lsa, tanlangan soni bo'sh donalardan oshmasin
          aksSoniniMosla(a)
        }
        // tanlangan libos orada band bo'lib qolgan bo'lsa (masalan, qulf muddati o'tib), tanlovdan chiqariladi
        setTanlangan((eski) => {
          const mavjud = eski.filter((t2) => toliq.some((x) => x.id === t2.id && !x.band && !x.qulflangan))
          if (mavjud.length !== eski.length) setXabar(t("Tanlangan libos band bo'lib qoldi va ro'yxatdan chiqarildi."))
          return mavjud.length === eski.length ? eski : mavjud
        })
      } catch { /* tarmoq uzilsa keyingi urinishda yangilanadi */ }
    }, 4000)
    return () => { bekor = true; clearInterval(taymer) }
  }, [royxatOchiq, dan, gacha, bandlar, filtr.q])

  // Qidiruv matni yoki «Bandlar ham» o'zgarsa ro'yxat (300 ms kechikish bilan) qayta olinadi — tanlangan liboslar saqlanadi
  useEffect(() => {
    if (!royxatOchiq || !dan || !gacha) return undefined
    let bekor = false // «A» javobi «AB» javobidan keyin kelsa — eski natija ko'rsatilmaydi
    const taymer = setTimeout(() => boshLiboslar(dan, gacha, bandlar, filtr.q)
      .then((l) => { if (!bekor) setLiboslar(l) }).catch(() => {}), 300)
    return () => { bekor = true; clearTimeout(taymer) }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [filtr.q, bandlar])

  const noyob = (kalit) => [...new Set((liboslar || []).map((l) => l[kalit]).filter(Boolean))].sort()
  // Kategoriya tablari: libos kategoriyasi — faqat o'sha liboslar, «Aksessuarlar» — faqat aksessuarlar.
  // «Hammasi» yo'q: boshida birinchi kategoriya (Sozlamadagi tartib bo'yicha) ochiq. Qidiruv esa hamma kategoriya va
  // aksessuarlar bo'ylab (artikul terilganda u qaysi tabda ekanini bilish shart emas)
  const AKS = '__aksessuar'
  const katOrni = (k) => { const i = katTartib.indexOf(k); return i < 0 ? katTartib.length : i }
  const katlar = [...new Set((liboslar || []).map((l) => l.kategoriya).filter(Boolean))]
    .sort((a, b) => katOrni(a) - katOrni(b) || a.localeCompare(b))
  const tablar = [...katlar.map((k) => [k, k]), ...(aksessuarlar.length > 0 ? [[AKS, t('Aksessuarlar')]] : [])]
  // Telefonda «Filtr» tugmasidagi son: nechta qo'shimcha filtr yoqilgan
  const filtrSoni = [filtr.olcham, filtr.rang, filtr.narx, bandlar].filter(Boolean).length
  const qidirilmoqda = filtr.q.trim() !== ''
  const kat = qidirilmoqda ? '' : tablar.some(([k]) => k === filtr.kat) ? filtr.kat : tablar[0]?.[0] ?? ''
  const libosKorinadi = kat !== AKS
  const aksKorinadi = !kat || kat === AKS
  const qAks = filtr.q.trim().toLowerCase()
  const aksKorinadigan = aksessuarlar.filter((a) => (!qAks || a.nomi.toLowerCase().includes(qAks) || a.kod.toLowerCase().includes(qAks))
    && (!filtr.narx || a.ijara_narxi <= Number(filtr.narx)))
  const korinadi = (liboslar || []).filter((l) => (!kat || l.kategoriya === kat)
    && (!filtr.olcham || l.olcham === filtr.olcham) && (!filtr.rang || l.rang === filtr.rang)
    && (!filtr.narx || l.ijara_narxi <= Number(filtr.narx))
    && (!filtr.filial || l.filial == null || l.filial === Number(filtr.filial)))

  const korsatiladigan = tanlangan.length > 0 ? tanlangan : (liboslar || []).filter((l) => !l.band && !l.qulflangan)

  const mijozNomi = (joriyMijoz?.yangi ? fio : joriyMijoz?.fio || '').trim()
  const royxat = <VaraqRoyxat liboslar={tanlangan} aksessuarlar={aksessuarlar} aksSoni={aksSoni} ustama={ustama} ustamaSumma={ustamaSumma} />

  if (zakaz) {
    return (
      <section className="muhr-sahna" aria-labelledby="muhr-sarlavha">
        <div className="varaq varaq-yakun">
          <Muhr raqam={zakaz.raqam} />
          <h2 id="muhr-sarlavha" ref={sarlavha} tabIndex={-1}>{t('Zakaz #{n} saqlandi', { n: zakaz.raqam })}</h2>
          {mijozNomi && <p className="varaq-kimga">{mijozNomi}</p>}
          <Bezak />
          <VaraqSana dan={dan} gacha={gacha} />
          {royxat}
          {zakaz.salonchi_xizmati > 0 && <div className="varaq-jami varaq-xizmat"><span>{t('Shundan salonchi xizmati')}</span><b>{som(zakaz.salonchi_xizmati)}</b></div>}
          <div className="varaq-jami"><span>{t('Jami')}</span><b>{som(zakaz.jami)}</b></div>
          <p className="varaq-izoh">
            {zakaz.bron_muddati ? t('Bron {m} gacha turadi.', { m: muddatMatni(zakaz.bron_muddati) }) : t('Bron vaqtinchalik.')} {t("Avans olinmasa, bron o'zi bekor bo'ladi.")}
          </p>
        </div>
        <div className="muhr-tugmalar">
          {onTolov && zakaz.jami > 0 && <button onClick={() => onTolov(zakaz.id)}>{t('Avans qabul qilish')}</button>}
          <button className={onTolov ? 'ikkinchi' : ''} onClick={() => onTayyor(zakaz.id)}>{t('Zakaz kartasini ochish')}</button>
          <button className="ikkinchi" onClick={yangi}>{t('Yangi zakaz')}</button>
        </div>
      </section>
    )
  }

  const sanaTayyor = dan && gacha && gacha >= dan
  // Kanvas: kalendar kunlarida «N bo'sh» va tanlangan oraliqqa bo'sh liboslar soni — 90 kunlik bandlik bir marta olinadi
  const oraliqBosh = bandlik && sanaTayyor
    ? bandlik.filter((l) => l.holat === 'bosh' && l.bronlar.every((b) => b.band_gacha < dan || b.dan > kunQosh(gacha, l.bufer ?? 0))).length : null
  const kunSoni = sanaTayyor ? kunlar(dan, gacha) : 0
  const tanlanganSoni = tanlangan.length
  const qadamIzoh = [sanaTayyor ? `${sanaMatniQisqa(dan)} – ${sanaMatniQisqa(gacha)} · ${tn(kunSoni, '{n} kun')}` : t('olib ketish va qaytarish'),
    tanlanganSoni ? tn(tanlanganSoni, '{n} ta libos tanlandi') : t("bo'shlari ko'rsatiladi"), t('telefon va saqlash')]
  const davom = qadam === 2 ? () => { setXabar(''); setQadam(3) } : saqlash
  return (
    <div className="stack">
      <BoshXulosa>{qadam === 1 ? t("Avval sana — keyin faqat shu kunlarga bo'sh liboslar ko'rsatiladi")
        : qadam === 2 ? t("Faqat tanlangan kunlarga bo'sh liboslar") : t("Oxirgi qadam: mijoz ma'lumoti va saqlash")}</BoshXulosa>
      {/* Qadamlar — kanvasdagidek tepada, keng shisha panelda; o'tilgan qadamga bosib qaytiladi */}
      {/* telefon (maket): tasma o'rnida — «‹ Libos tanlash  2 / 3» */}
      <div className="yz-tel-bosh">
        {qadam > 1 && <button type="button" aria-label={t('Oldingi qadam')} onClick={() => { setXabar(''); setQadam(qadam - 1) }}><NavIkona nom="chap" /></button>}
        <b>{[t('Sanani tanlang'), t('Libos tanlash'), t('Mijoz va tasdiq')][qadam - 1]}</b>
        <span>{qadam} / 3</span>
      </div>
      <section className="blok yz-qadamlar" aria-label={t('Zakaz qadamlari')}>
        <ol className="zakaz-ip" aria-label={t('Qadamlar')}>
          {QADAMLAR.map((n, i) => {
            const q = i + 1
            const ichi = <><span className="ip-tugun" aria-hidden="true">{q < qadam ? '✓' : q}</span>
              <span className="ip-matn"><b>{n}</b><small>{qadamIzoh[i]}</small></span></>
            return (
              <li key={n} className={q === qadam ? 'joriy' : q < qadam ? 'otdi' : ''} aria-current={q === qadam ? 'step' : undefined}>
                {q < qadam ? <button type="button" onClick={() => { setXabar(''); setQadam(q) }}>{ichi}</button> : <span>{ichi}</span>}
              </li>
            )
          })}
        </ol>
      </section>
      {xabar && <p className="xato">{xabar}</p>}

      <div className="zakaz-joy">
        <div className="stack">
          {qadam === 1 && (
            <section className="blok">
              <CalendarPage dan={dan} gacha={gacha} onTanla={(d, g) => { setDan(d); setGacha(g) }} boshSoni={boshSoni} />
              {sanaTayyor && kunSoni > UZOQ_IJARA_KUN && (
                <p className="ogohlantirish">{tn(kunSoni, "Ijara {n} kun — odatdagidan uzoq. Qaytarish kuni to'g'ri tanlanganini tekshiring.")}</p>
              )}
            </section>
          )}

          {qadam === 2 && liboslar && (<>
            {/* Filtrlar — Katalogdagi asboblar qatori bilan bir xil: kategoriya tablari, ixcham tanlovlar, ikonali qidiruv */}
            <section className="blok jadval-panel libos-filtr" aria-label={t('Libos filtrlari')}>
              <div className="jadval-asboblar">
                <div className="tezkor-tablar" role="tablist" aria-label={t('Kategoriya')}>
                  {tablar.map(([k, nom]) => (
                    <button key={k} type="button" role="tab" aria-selected={kat === k}
                      className={kat === k ? 'faol' : ''} onClick={() => setFiltr({ ...filtr, kat: k, q: '' })}>
                      {nom}{k === AKS && <span className="tab-son">{aksessuarlar.length}</span>}
                    </button>
                  ))}
                </div>
                {korsatiladigan.length > 0 && (
                  <span className="filtr-amal">
                    <button type="button" className="ikkinchi kichik" onClick={() => vitrinaOch(saqlangan.xodim()?.id, korsatiladigan)}
                      title={tanlangan.length > 0 ? t('Tanlangan liboslar') : t("Shu sanalardagi bo'sh liboslar")}>
                      {t("Mijozga ko'rsatish")}
                    </button>
                  </span>
                )}
              </div>
              <div className="jadval-asboblar">
                <label className="qidiruv-maydon" title={t('Qidiruvda band libos ham chiqadi')}>
                  <NavIkona nom="qidiruv" className="tugma-ikon" />
                  <input type="search" className="jadval-qidiruv" aria-label={t('Libos qidirish')} placeholder={t('Artikul yoki nom')} value={filtr.q}
                    onChange={(e) => setFiltr({ ...filtr, q: e.target.value })} />
                </label>
                {/* faqat telefonda ko'rinadi; keng ekranda filtrlar doim ochiq */}
                <button type="button" className="ikkinchi kichik filtr-tugma" aria-expanded={filtrOchiq} aria-controls="libos-filtrlari"
                  onClick={() => setFiltrOchiq(!filtrOchiq)}>
                  {t('Filtr')}{filtrSoni > 0 && <span className="tab-son">{filtrSoni}</span>}
                </button>
                <div id="libos-filtrlari" className={`filtr-qoshimcha${filtrOchiq ? ' ochiq' : ''}`}>
                  {rahbarMi && fil.length > 0 && (
                    <select className="kichik-tanlov" value={filtr.filial} aria-label={t('Filial')} onChange={(e) => setFiltr({ ...filtr, filial: e.target.value })}>
                      <option value="">{t('Barcha filiallar')}</option>
                      {fil.map((f) => <option key={f.id} value={f.id}>{f.nomi}</option>)}
                    </select>
                  )}
                  {libosKorinadi && (<>
                    <select className="kichik-tanlov" value={filtr.olcham} aria-label={t("O'lcham")} onChange={(e) => setFiltr({ ...filtr, olcham: e.target.value })}>
                      <option value="">{t("O'lcham")}</option>
                      {noyob('olcham').map((o) => <option key={o} value={o}>{o}</option>)}
                    </select>
                    <select className="kichik-tanlov" value={filtr.rang} aria-label={t('Rang')} onChange={(e) => setFiltr({ ...filtr, rang: e.target.value })}>
                      <option value="">{t('Rang')}</option>
                      {noyob('rang').map((o) => <option key={o} value={o}>{o}</option>)}
                    </select>
                  </>)}
                  <SummaInput className="narx-filtr" aria-label={t('Narx gacha')} placeholder={t('Narx gacha')} value={filtr.narx}
                    onChange={(e) => setFiltr({ ...filtr, narx: e.target.value })} />
                  {libosKorinadi && (
                    <button type="button" className="bugun-chip" aria-pressed={bandlar} onClick={() => setBandlar(!bandlar)}
                      title={t("Band liboslar ham ro'yxatda — eng yaqin bo'sh sanasi va o'xshash bo'sh liboslar bilan")}>{t('Bandlar ham')}</button>
                  )}
                </div>
              </div>
            </section>
            {libosKorinadi && <ul className="liboslar libos-grid">
              {korinadi.length === 0 && (
                <li className="libos-bosh">
                  {liboslar.length === 0 ? (<>
                    {t("Bu sanalarga bo'sh libos yo'q. Boshqa sanani tanlang yoki band liboslarni ham ko'ring.")}{' '}
                    {!bandlar && <button type="button" className="ikkinchi kichik" onClick={() => setBandlar(true)}>{t("Bandlarni ko'rsatish")}</button>}
                  </>) : t('Filtrga mos libos topilmadi.')}
                </li>
              )}
              {korinadi.map((l) => {
                const tanlandi = tanlangan.some((x) => x.id === l.id)
                const yopiq = l.band || l.qulflangan
                return (
                  <li key={l.id} className={`${yopiq ? 'band' : ''} ${tanlandi ? 'tanlandi' : ''}`}>
                    <span className="libos-rasm">
                      {l.rasm ? <img className="eskiz" src={l.rasm} alt="" /> : <StandartRasm className="eskiz" />}
                      {/* kanvas: rasm ustida holat yorlig'i (bo'sh yoki band) */}
                      <span className={`yz-holat ${yopiq ? 'band' : 'bosh'}`}>{l.qulflangan ? t('Rasmiylashtirilmoqda') : l.band ? t('Band') : t("Bo'sh")}</span>
                      {tanlandi && <span className="tanlov-belgi" aria-hidden="true">✓</span>}
                    </span>
                    <span className="matn-ustun">
                      {/* DOM tartibi «artikul nom» (qidiruv va testlar), ko'rinishda — nom chapda, artikul o'ngda (kanvas) */}
                      <span className="libos-nom"><b>{l.artikul}</b> <span className="yz-nom">{l.nomi}</span></span>
                      <span className="malumot">{[l.kategoriya, l.olcham && t("o'lcham {o}", { o: l.olcham }), l.rang].filter(Boolean).join(' · ')}</span>
                      <span className="libos-narx"><b>{som(l.ijara_narxi)}</b> / {t('ijara')}</span>
                    </span>
                    {l.qulflangan && <em>{t('Hozir boshqa sotuvchi rasmiylashtiryapti')}</em>}
                    {l.band && (
                      <em>
                        {l.eng_yaqin_bosh ? t("Band, eng yaqin bo'sh sana: {s}", { s: l.eng_yaqin_bosh }) : t('Band')}
                        {l.oxshashlar?.length > 0 && `. ${t("O'xshash bo'sh: {r}", { r: l.oxshashlar.map((o) => `${o.artikul} ${o.nomi}`).join(', ') })}`}
                      </em>
                    )}
                    {l.manekin && (
                      <button type="button" className="ikkinchi kichik" onClick={() => setManekin(l)}>{t('Manekinda')}</button>
                    )}
                    {!yopiq && (
                      <button className="kichik ikkinchi yz-qosh" onClick={() => tanlash(l)}>
                        {tanlandi ? t('Olib tashlash') : t("Qo'shish")}
                      </button>
                    )}
                  </li>
                )
              })}
            </ul>}
            {aksKorinadi && aksessuarlar.length > 0 && (
              <section className="stack aks-bolim">
                {libosKorinadi && <h3>{t('Aksessuarlar')}</h3>}
                {aksKorinadigan.length === 0 && <p className="malumot">{t('Qidiruvga mos aksessuar topilmadi.')}</p>}
                {/* Ko'ylaklar bilan bir xil kartochka: rasm (Katalog → Aksessuarlar → Rasm), nomi, narxi, shu sanalarga
                    nechta bor. Tanlanmagan — «Qo'shish», tanlangan — soni va hisob (2 × 300 000 = 600 000) */}
                <ul className="liboslar libos-grid aks-kartalar">
                  {aksKorinadigan.map((a) => {
                    const n = aksSoni[a.id] || 0
                    const o = (d) => setAksSoni({ ...aksSoni, [a.id]: Math.max(0, Math.min(a.bosh_soni, n + d)) })
                    return (
                      <li key={a.id} className={n > 0 ? 'tanlandi' : ''}>
                        <span className="libos-rasm">
                          {a.rasm ? <img className="eskiz" src={a.rasm} alt="" /> : <StandartRasm className="eskiz" />}
                          {n > 0 && <span className="tanlov-belgi" aria-hidden="true">{n}</span>}
                        </span>
                        <span className="matn-ustun">
                          <span className="libos-nom"><b>{a.kod}</b> {a.nomi}</span>
                          <span className="libos-narx">{som(a.ijara_narxi)} <small>/ {t('dona')}</small></span>
                          <span className="malumot">{tn(a.bosh_soni, 'Shu sanalarga {n} dona bor')}</span>
                        </span>
                        {n === 0 ? (
                          <button type="button" className="ikkinchi kichik" onClick={() => o(1)}>{t("Qo'shish")}</button>
                        ) : (<>
                          <div className="aks-son" role="group" aria-label={t('{nom} soni', { nom: a.nomi })}>
                            <button type="button" className="ikkinchi kichik" aria-label={t('{nom}: bittaga kamaytirish', { nom: a.nomi })} onClick={() => o(-1)}>−</button>
                            <output aria-live="polite">{tn(n, '{n} dona')}</output>
                            <button type="button" className="ikkinchi kichik" aria-label={t("{nom}: bittaga ko'paytirish", { nom: a.nomi })} onClick={() => o(1)} disabled={n >= a.bosh_soni}>+</button>
                          </div>
                          <span className="aks-jami">{n} × {som(a.ijara_narxi)} = <b>{som(n * a.ijara_narxi)}</b></span>
                        </>)}
                      </li>
                    )
                  })}
                </ul>
              </section>
            )}
          </>)}

          {qadam === 3 && (
            <section className="blok yz-mijoz">
              <h3 className="sanoq-panel-nom"><NavIkona nom="mijozlar" className="tugma-ikon" />{t('Mijoz')}</h3>
              <label className="yz-tel"><span>{t('Mijoz telefoni')}</span>
                <span className="yz-tel-maydon">
                  <NavIkona nom="telefon" className="tugma-ikon" />
                  <input value={telefon} inputMode="tel" placeholder="+998 90 123 45 67" aria-label={t('Mijoz telefoni')}
                    onChange={(e) => telefonOzgar(e.target.value)} onBlur={mijozniTekshir} />
                </span>
              </label>
              {telefon && telefonRaqamlari(telefon) < 9 && <p className="malumot">{t("Raqam to'liq emas: masalan, +998 90 123 45 67.")}</p>}
              {joriyMijoz && !joriyMijoz.yangi && (
                // kanvas: mavjud mijoz kartasi — avatar, ism, zakazlari soni va yorliq
                <div className={`yz-mavjud${joriyMijoz.qora_royxat ? ' qora' : ''}`}>
                  <span className="soz-avatar" aria-hidden="true">{(joriyMijoz.fio || '?').trim().split(/\s+/).slice(0, 2).map((s) => s[0]).join('').toUpperCase()}</span>
                  <span className="soz-matn">
                    <b>{joriyMijoz.fio || t('Ismsiz mijoz')}</b>
                    <small>
                      {joriyMijoz.qora_royxat ? t("Qora ro'yxat: {s}", { s: joriyMijoz.qora_royxat_sabab }) : tn(joriyMijoz.tarix.length, '{n} ta zakaz')}
                      {joriyMijoz.olchamlar && Object.values(joriyMijoz.olchamlar).some((v) => v != null) && (
                        <> · {t("o'lchamlar")}: {[joriyMijoz.olchamlar.kokrak, joriyMijoz.olchamlar.bel, joriyMijoz.olchamlar.son].map((v) => v ?? '—').join('/')}{joriyMijoz.olchamlar.boy ? `, ${t("bo'y {b}", { b: joriyMijoz.olchamlar.boy })}` : ''}</>
                      )}
                    </small>
                  </span>
                  <span className={`soz-holat ${joriyMijoz.qora_royxat ? 'qizil' : 'yashil'}`}>{joriyMijoz.qora_royxat ? t("Qora ro'yxat") : t('Mavjud mijoz')}</span>
                </div>
              )}
              {joriyMijoz?.yangi && (
                <label><span>{t('Yangi mijoz — F.I.O.')} <span className="majburiy" aria-hidden="true">*</span></span>
                  <input value={fio} maxLength={200} required aria-invalid={ismKerak || undefined} autoComplete="off" onChange={(e) => setFio(e.target.value)} />
                </label>
              )}
              {joriyMijoz?.yangi && !salonchi && (
                <div className="yz-maydon">
                  <span className="yz-yorliq" id="yz-manba">{t('Qayerdan bildi?')}</span>
                  <div className="hisobot-chiplar yz-chiplar" role="radiogroup" aria-labelledby="yz-manba">
                    {[['instagram', 'Instagram'], ['tavsiya', t('Tanish tavsiyasi')], ['telegram', 'Telegram'], ['boshqa', t('Boshqa')]].map(([k, nom]) => (
                      <button key={k} type="button" role="radio" aria-checked={manba === k} className={manba === k ? 'faol' : ''} onClick={() => setManba(k)}>{nom}</button>
                    ))}
                  </div>
                </div>
              )}
              <div className="yz-maydon">
                <span className="yz-yorliq" id="yz-hujjat-tili">{t('Shartnoma va chek tili')}</span>
                {/* til nomi o'z tilida — mijozga qaysi tilda berilishini tanlash uchun */}
                <div className="hisobot-chiplar yz-chiplar" role="radiogroup" aria-labelledby="yz-hujjat-tili">
                  {[['uz', "O'zbekcha"], ['ru', 'Русский']].map(([k, nom]) => (
                    <button key={k} type="button" role="radio" aria-checked={hujjatTili === k} className={hujjatTili === k ? 'faol' : ''} onClick={() => setHujjatTili(k)}>{nom}</button>
                  ))}
                </div>
              </div>
              <label>{t('Salonchi (ixtiyoriy)')}
                <select value={salonchi} aria-label={t('Salonchi (makiyaj ustasi)')} onChange={(e) => setSalonchi(e.target.value)}>
                  <option value="">{t('Tanlanmagan')}</option>
                  {salonchiRoyxat.map((s) => <option key={s.id} value={s.id}>{s.ism}{s.salon_nomi ? `, ${s.salon_nomi}` : ''}</option>)}
                </select>
                <Info nom={t('Salonchi')}>{t("Mijozni olib kelgan yoki tavsiya qilgan makiyaj ustasi. Unga komissiya hisoblanmaydi — faqat «Salonchilar» hisobotida kim qancha mijoz olib kelgani ko'rinadi.")}</Info>
              </label>
              {tanlanganSalonchi?.instagram && (
                <a className="tugma-havola" href={tanlanganSalonchi.instagram} target="_blank" rel="noreferrer">
                  {t("{ism} ishlarini Instagramda ko'rish", { ism: tanlanganSalonchi.ism })}
                </a>
              )}
              <SalonchiForma onYuborish={async (b) => {
                const yangiS = await salonchiQosh(b)  // xato bo'lsa forma o'zi ko'rsatadi
                setSalonchiRoyxat(await salonchilar()); setSalonchi(String(yangiS.id)); setXabar('')
                return true
              }} />
              {xizmatRoyxat.length > 0 && (
                <div className="yz-maydon yz-xizmat">
                  <span className="yz-yorliq" id="yz-xizmat">{t('Salonchi xizmati (ixtiyoriy)')}</span>
                  <div className="hisobot-chiplar yz-chiplar" role="group" aria-labelledby="yz-xizmat">
                    {xizmatRoyxat.map((x) => (
                      <button key={x.id} type="button" aria-pressed={!!xizmatTanlov[x.id]} className={xizmatTanlov[x.id] ? 'faol' : ''} onClick={() => xizmatTanla(x)}>
                        {x.nomi} · {som(x.narx)}
                      </button>
                    ))}
                  </div>
                  {xizmatRoyxat.filter((x) => xizmatTanlov[x.id]).map((x) => (
                    <div key={x.id} className="yz-xizmat-qator">
                      <b>{x.nomi}</b>
                      {rahbarMi && <SummaInput value={xizmatTanlov[x.id].narx} aria-label={t('{nom}: narxi', { nom: x.nomi })}
                        onChange={(e) => setXizmatTanlov((q) => ({ ...q, [x.id]: { ...q[x.id], narx: e.target.value } }))} />}
                      <select value={xizmatTanlov[x.id].salonchi} aria-label={t('{nom}: salonchi', { nom: x.nomi })}
                        onChange={(e) => setXizmatTanlov((q) => ({ ...q, [x.id]: { ...q[x.id], salonchi: e.target.value } }))}>
                        <option value="">{salonchi ? t('Zakazdagi salonchi') : t('Salonchi belgilanmagan')}</option>
                        {salonchiRoyxat.map((s) => <option key={s.id} value={s.id}>{s.ism}</option>)}
                      </select>
                    </div>
                  ))}
                  <small className="soz-izoh">{t("Libosning ijara narxi o'zgarmaydi — xizmat alohida qo'shiladi. Mijozga ikkala narx aytiladi.")}</small>
                </div>
              )}
            </section>
          )}
          {manekin && (
            <Manekin sarlavha={manekin.nomi} faylNomi={manekin.artikul} onYopish={() => setManekin(null)}
              qatlamlar={[
                { kalit: 'libos', nomi: t('Libos'), standart: { x: 0, y: 0.08, k: 0.8 }, ...manekin.manekin, saqla: (b) => manekinSaqla(manekin.id, b) },
                // FT-5.2: zakazga tanlangan (soni > 0) va manekin rasmi bor aksessuarlar libos ustidan qo'yiladi
                ...aksessuarlar.filter((a) => a.manekin && aksSoni[a.id] > 0)
                  .map((a) => ({ kalit: `a${a.id}`, nomi: a.nomi, ...a.manekin, saqla: (b) => aksessuarManekinSaqla(a.id, b) })),
              ]}
              onSaqlandi={(q) => {
                const yangi = (eski, kalit) => { const v = q.find((x) => x.kalit === kalit); return v ? { ...eski, x: v.x, y: v.y, kattalik: v.kattalik } : eski }
                setLiboslar((eski) => eski && eski.map((x) => (x.id === manekin.id ? { ...x, manekin: yangi(x.manekin, 'libos') } : x)))
                setAksessuarlar((eski) => eski.map((a) => (a.manekin ? { ...a, manekin: yangi(a.manekin, `a${a.id}`) } : a)))
                setManekin({ ...manekin, manekin: yangi(manekin.manekin, 'libos') })
              }} />
          )}
        </div>
        {qadam === 1 ? (
        <aside className="zakaz-jami varaq" aria-label={t('Zakaz varaqasi')}>
          <h3 className="yz-varaq-nom"><NavIkona nom="hujjat" className="tugma-ikon" />{t('Zakaz varaqasi')}</h3>
          <VaraqSana dan={dan} gacha={gacha} />
          {/* kanvas: tanlangan kunlar uchun bo'sh liboslar */}
          {/* joy oldindan band qilinadi: sana tanlanganda qator paydo bo'lib, «Davom etish» tugmasini pastga surardi
              (jonli sinov, 2026-11-30 — tugma bosilmay qoldi) */}
          <p className={`yz-bosh${oraliqBosh === 0 ? ' yoq' : ''}`} style={oraliqBosh == null ? { visibility: 'hidden' } : undefined}
            aria-hidden={oraliqBosh == null || undefined}>{oraliqBosh
              ? tn(oraliqBosh, "{d} uchun {n} ta libos bo'sh", { d: `${sanaMatniQisqa(dan)} – ${sanaMatniQisqa(gacha)}` })
              : oraliqBosh === 0 ? t("Bu kunlarga bo'sh libos yo'q — boshqa sana tanlang") : t('Kunlarni tanlang')}</p>
          <label className="yz-garov">{t('Garov summasi (ixtiyoriy)')}
            <SummaInput value={garov} onChange={(e) => setGarov(e.target.value)} placeholder={t("bo'sh — berishda yoziladi")} />
            <small className="soz-izoh">{t("Mijoz bilan kelishilgan pul garovi. Pul libos berilganda olinadi — summa o'zi qo'yiladi.")}</small>
          </label>
          <div className="zakaz-tugmalar">
            <button disabled={!sanaTayyor} onClick={() => { setXabar(''); setQadam(2) }}>{t('Davom etish — liboslarni tanlash')}</button>
          </div>
        </aside>
        ) : (
        // Kanvas (YangiZakaz/YangiZakazMijoz): 2-qadamda «Zakaz xulosasi», 3-qadamda «Zakaz qisqacha» — sanalar, tanlanganlar, jami
        <aside className={`zakaz-jami yz-xulosa yz-q${qadam}`} aria-label={qadam === 2 ? t('Zakaz xulosasi') : t('Zakaz qisqacha')}>
          <div className="sanoq-panel-bosh">
            <h3 className="sanoq-panel-nom"><NavIkona nom="zakazlar" className="tugma-ikon" />{qadam === 2 ? t('Zakaz xulosasi') : t('Zakaz qisqacha')}</h3>
            {tanlanganSoni > 0 && <span className="soz-holat tilla">{tn(tanlanganSoni, '{n} ta libos')}</span>}
          </div>
          {qadam === 3 && tanlangan[0] && (
            <div className="yz-bosh-libos">
              {tanlangan[0].rasm ? <img src={tanlangan[0].rasm} alt="" /> : <span className="varaq-siluet"><StandartRasm /></span>}
              <span><b>{tanlangan[0].nomi}</b><small>{[tanlangan[0].artikul, tanlangan[0].kategoriya, tanlangan[0].olcham && t("o'lcham {o}", { o: tanlangan[0].olcham })].filter(Boolean).join(' · ')}</small></span>
            </div>
          )}
          {/* 3-qadamda qator doim turadi — ism yozilganda paydo bo'lib, «Zakazni saqlash» ni pastga surardi */}
          {qadam === 3 && <p className="yz-kimga">{t('Mijoz')}: <b>{mijozNomi || '—'}</b></p>}
          <div className={`yz-sanalar${qadam === 2 ? ' quti' : ''}`}>
            <div><span>{t('Olib ketish')}</span><b>{sanaUzun(dan)}</b></div>
            <div><span>{t('Qaytarish')}</span><b>{sanaUzun(gacha)}</b></div>
            {qadam === 2 && <div><span>{t('Muddat')}</span><b>{tn(kunSoni, '{n} kun')} · <button type="button" className="havola" onClick={() => setQadam(1)}>{t("o'zgartirish")}</button></b></div>}
          </div>
          {qadam === 2 && (
            royxat ? (
              <ul className="varaq-royxat yz-tanlanganlar">
                {tanlangan.map((l) => (
                  <li key={l.id}>
                    {l.rasm ? <img src={l.rasm} alt="" /> : <span className="varaq-siluet"><StandartRasm /></span>}
                    <span className="soz-matn"><b>{l.nomi}</b><small>{l.artikul}{l.olcham ? ` · ${t("o'lcham {o}", { o: l.olcham })}` : ''}</small></span>
                    <span className="varaq-narx">{guruhla(l.ijara_narxi)}</span>
                    <button type="button" className="yz-olib" aria-label={t('{l}: olib tashlash', { l: `${l.artikul} ${l.nomi}` })} onClick={() => tanlash(l)}><NavIkona nom="yop" className="tugma-ikon" /></button>
                  </li>
                ))}
                {aksessuarlar.filter((a) => aksSoni[a.id] > 0).map((a) => (
                  <li key={`a${a.id}`} className="varaq-aks">
                    <span className="soz-matn"><b>{a.nomi} × {aksSoni[a.id]}</b><small>{a.kod}</small></span>
                    <span className="varaq-narx">{guruhla(a.ijara_narxi * aksSoni[a.id])}</span>
                  </li>
                ))}
              </ul>
            ) : <p className="soz-izoh">{t('Libos hali tanlanmagan.')}</p>
          )}
          <div className="yz-hisob">
            <div><span>{t('Ijara summasi')}</span><b>{som(asosiy)}</b></div>
            {ustama.foiz > 0 && <div><span>{t('Ustama {f}% ({nom})', { f: ustama.foiz, nom: ustama.nomi || t('mavsumiy') })}</span><b>{som(ustamaSumma)}</b></div>}
            {Number(garov) > 0 && <div className="yz-garov-qator"><span>{t('Garov (berishda, ijaraga kirmaydi)')}</span><b>{som(Number(garov))}</b></div>}
            {xizmatSumma > 0 && <div><span>{t('Salonchi xizmati')}</span><b>{som(xizmatSumma)}</b></div>}
          </div>
          {xizmatSumma > 0 && <div className="yz-ikki-narx"><div><span>{t('Salonchisiz')}</span><b>{som(jami)}</b></div><div><span>{t('Salonchi bilan')}</span><b>{som(jami + xizmatSumma)}</b></div></div>}
          <div className="yz-jami"><span>{xizmatSumma > 0 ? t('Jami') : t('Jami ijara')}</span><small className="yz-jami-son">{tanlanganSoni > 0 ? tn(tanlanganSoni, '{n} ta libos tanlandi') : t('Libos tanlanmagan')}</small><b>{guruhla(jami + xizmatSumma)}</b></div>
          {qadam === 3 && <p className="yz-izoh"><NavIkona nom="soat" className="tugma-ikon" />{t("Saqlangach libos vaqtinchalik band bo'ladi. Avans olingach — bron.")}</p>}
          <div className="zakaz-tugmalar yz-tugmalar">
            <button className="pos-tugma" onClick={davom} disabled={saqlanmoqda || tanlangan.length === 0
              || (qadam === 3 && (!telefon || !joriyMijoz || joriyMijoz.qora_royxat || ismKerak))}>
              {qadam === 2 ? t('Davom etish') : saqlanmoqda ? t('Saqlanmoqda…') : t('Zakazni saqlash')}
              <NavIkona nom={qadam === 2 ? 'ong' : 'bajarildi'} className="tugma-ikon" />
            </button>
            <button className="ikkinchi" onClick={() => setQadam(qadam - 1)}>
              <NavIkona nom="chap" className="tugma-ikon" />{qadam === 2 ? t('Sanaga qaytish') : t('Liboslarga qaytish')}
            </button>
          </div>
          {uzunSurov && (
            <Tasdiq sarlavha={t('Ijara 30 kundan uzun')} tugma={t('Ha, saqlash')} xavfli={false} fokus="tasdiq"
              matn={`${sanaMatni(dan)} – ${sanaMatni(gacha)}: ${tn(kunlar(dan, gacha), 'ijara {n} kun')}. ${t("Sanalar to'g'ri terilganini tekshiring.")}`}
              onYop={() => setUzunSurov(false)} onTasdiq={() => { setUzunSurov(false); saqlash(true) }} />
          )}
          {/* o'chiq «Davom etish» sababi: libos hali qo'shilmagan (tugma jim turib qolmasin) */}
          {qadam === 2 && <p className="yz-izoh"><NavIkona nom="yordam" className="tugma-ikon" />{tanlangan.length === 0
            ? t("Davom etish uchun avval libos qo'shing: ro'yxatdagi libos ostidagi «Qo'shish» ni bosing.")
            : t("«Qo'shish» bosilganda libos siz uchun vaqtincha qulflanadi — boshqa sotuvchi uni ololmaydi.")}</p>}
          {/* o'chiq «Zakazni saqlash» sababi — tugma ostida */}
          {qadam === 3 && ismKerak && <p className="zakaz-sabab" role="status">{t('Yangi mijozning ismini yozing')}</p>}
          {qadam === 3 && telefon && !joriyMijoz && telefonRaqamlari(telefon) >= 9 && (
            <p className="zakaz-sabab" role="status">{toliqRaqam(telefon) || faqatRaqam(telefon) === qidirilgan ? t('Mijoz tekshirilmoqda…') : t('Mijozni tekshirish uchun telefon maydonidan chiqing')}</p>
          )}
        </aside>
        )}
      </div>
    </div>
  )
}
