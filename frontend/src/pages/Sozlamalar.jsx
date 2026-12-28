import { faqatOzgargan } from '../ozgargan'
import Tasir from '../components/Tasir'
import { bonusTasiri } from '../tasir'
import { Fragment, useCallback, useEffect, useRef, useState } from 'react'
import Integratsiyalar from '../components/Integratsiyalar'
import DasturKorinishi from '../components/DasturKorinishi'
import { brend } from '../brend'
import MavsumiyNarx from '../components/MavsumiyNarx'
import useBand from '../components/useBand'
import TayyorChegirmalar from '../components/TayyorChegirmalar'
import Promokodlar from './Promokodlar'
import Jurnal from '../components/Jurnal'
import NavIkona from '../components/NavIkona'
import SahifaQidiruv from '../components/SahifaQidiruv'
import Sahifali from '../components/Sahifalash'
import Oyna from '../components/Oyna'
import Tasdiq from '../components/Tasdiq'
import { SozlamaYon } from '../components/BoshJoy'
import { Almash, BelgiKarta, Qadam, RadioKarta, SPanel, SQator, Yorliq } from '../components/SozlamaUI'
import { ESKI_BOLIM, GURUHLAR, SOZLAMA_BOLIMLAR, guruhNomi, sozlamaQidir } from './sozlamaBolimlari'
import { bogin, serverNomi } from '../nomlar'
import { t, tn } from '../lugat'
import { filiallar, filialgaBiriktir, filialOzgartir, filialQosh, filialsizlar, guruhla, som, qurilmaFilial, qurilmalar, qurilmaOchirish, qurilmaTasdiq, salonParol, salonRekvizit, salonRekvizitSaqla, smsJurnali, sozlamalar, sozlamaSaqla, telefonMatni, xatoMatni, xodimlarBoshqaruv, xodimOzgartir, xodimQosh, xodimTelegramUlash } from '../api'

// GET /sozlamalar/ javobidagi faqat o'qiladigan belgilar (integratsiyalardan) saqlashga yuborilmaydi
const faqatSozlama = ({ fiskal_eslatma: _f, fiskal_izoh: _i, tolov_havolasi: _t, ...qolgan }) => qolgan
// planshet (yotiq va tik): ro'yxat sahifasi qisqaroq — panel bitta ekranga sig'adi (310)
const PAST_EKRAN = () => window.matchMedia('(min-width: 700px) and (max-height: 800px), (min-width: 700px) and (max-width: 1199px)').matches
const ROLLAR = [['sotuvchi', t('Sotuvchi')], ['kassir', t('Kassir')], ['rahbar', t('Rahbar')]]
// Rol o'zgarganda nima bo'lishi — tasdiq oynasida (B-07)
const ROL_IZOH = {
  rahbar: t("hamma bo'limni ko'radi: hisobot, sozlama, tannarx va xodimlar"),
  kassir: t("pul qabul qiladi va kassani yuritadi; hisobot va sozlamani ko'rmaydi"),
  sotuvchi: t("zakaz oladi; hisobot, sozlama va tannarxni ko'rmaydi"),
}
// Server vaqti → mahalliy «07.11.2026 02:10» (boshqa joylardagi sana formati bilan bir xil, B-38)
const vaqtMatni = (v) => {
  if (!v) return ''
  const v2 = new Date(v), n = (x) => String(x).padStart(2, '0')
  return `${n(v2.getDate())}.${n(v2.getMonth() + 1)}.${v2.getFullYear()} ${n(v2.getHours())}:${n(v2.getMinutes())}`
}
const boshHarf = (ism) => String(ism || '?').trim().split(/\s+/).slice(0, 2).map((s) => s.charAt(0).toUpperCase()).join('')

// Kanvas (SozlamaBolimShisha): bo'lim tanlansa uning GURUHI bir sahifada — har bo'lim alohida panel. Panellar tartibi kanvasdagidek
// (chap ro'yxat tartibi sozlamaBolimlari.js da); ichki massiv — yonma-yon ikki panel.
const PANEL_TARTIBI = {
  'Zakaz qoidalari': ['bandlik', 'kechikish', 'qaytarish', 'shartnoma'],
  'Narx va chegirma': ['promokod', 'chegirmalar', 'mavsumiy'],
  Liboslar: ['katalog', 'artikul'],
  'Salon va xodimlar': ['xodimlar', 'kassa', 'bonus', ['rekvizitlar', 'filiallar']],
  "Ko'rinish va xabarlar": ['dastur', 'integratsiyalar', 'sms', 'dashbord'],
  Xavfsizlik: ['qurilmalar', 'jurnal'],
}
const ZALOG = [
  ['zalog_pul', t('Pul'), t('Naqd yoki karta — libos qaytgach qaytariladi')],
  ['zalog_hujjat', t('Hujjat'), t('Pasport nusxasi yoki ID karta')],
  ['zalog_tillo', t('Tillo buyum'), t("Uzuk, bilaguzuk — qarz yopilguncha ushlanadi")],
]
const foizRang = (f) => (Number(f) >= 100 ? 'yashil' : Number(f) <= 0 ? 'qizil' : 'tilla')

// Sozlama bo'limlarining statik ro'yxati (sozlamaBolimlari.js) — chap ro'yxat ham, mazmun ham shu ro'yxatga mos.
// Pastdagi `panellar` dagi kalitlar shu ro'yxatdagi id lar bilan bir xil bo'lishi shart.

// 4.16: admin panel. Keng ekranda bo'limlar sahifaning o'zida chapda; telefonda — sahifa tepasidagi ochiladigan menyu.
export default function Sozlamalar({ menId, onMenIsm, bolim, onBolim }) {
  const [s, setS] = useState(null)
  const [xodimlar, setXodimlar] = useState([])
  const [rek, setRek] = useState(null)
  const [rekAsl, setRekAsl] = useState(null)
  const [qur, setQur] = useState([])
  const [yangiParol, setYangiParol] = useState('')
  const [parolOchiq, setParolOchiq] = useState(false)
  const [fil, setFil] = useState([])
  const [filQoshish, setFilQoshish] = useState(false)  // faqat o'quv salonida; haqiqiy filialni platforma egasi qo'shadi
  const [sms, setSms] = useState(null)
  useEffect(() => { smsJurnali().then(setSms).catch(() => {}) }, [])
  const [yangiFilial, setYangiFilial] = useState({ nomi: '', manzil: '' })
  const [filialBand, filialIshla] = useBand()  // (612) ikki bosish ikkita bir xil filial yaratmasin
  const [filialForma, setFilialForma] = useState(false)
  const [xabar, setXabar] = useState({ turi: '', matn: '' })
  // Serverdagi holat — o'zgarish bor-yo'qligini bilish uchun (saqlash paneli faqat o'zgarishda chiqadi)
  const [asl, setAsl] = useState(null)
  const [xodimOyna, setXodimOyna] = useState(false)
  const [bandOchiq, setBandOchiq] = useState(null)  // tahrirlanayotgan shartnoma bandi
  // Tor ekranda bo'lim almashish menyusi (keng ekranda bo'limlar chapda doim ko'rinadi).
  const [menuOchiq, setMenuOchiq] = useState(false)
  const [qidiruv, setQidiruv] = useState('')
  const [chiqarSurov, setChiqarSurov] = useState(null)  // ro'yxatdan chiqariladigan qurilma

  const tahrir = useRef({})
  useEffect(() => { tahrir.current = { s, asl: asl && JSON.parse(asl), rek, rekAsl: rekAsl && JSON.parse(rekAsl) } }, [s, asl, rek, rekAsl])
  const yukla = useCallback(async () => {
    const [a, b, c, d, f] = await Promise.all([sozlamalar(), xodimlarBoshqaruv(), salonRekvizit(), qurilmalar(), filiallar(true)])
    // Boshqa amaldan keyin (xodim, filial, qurilma) sahifa yangilansa, hali saqlanmagan o'zgarishlar yo'qolmaydi (329)
    const e = tahrir.current
    setS(e.s ? { ...a, ...faqatOzgargan(e.s, e.asl) } : a); setAsl(JSON.stringify(a)); setXodimlar(b)
    setRek(e.rek ? { ...c, ...faqatOzgargan(e.rek, e.rekAsl) } : c); setRekAsl(JSON.stringify(c)); setQur(d); setFil(f.filiallar); setFilQoshish(!!f.qoshish_mumkin)
  }, [])
  useEffect(() => { yukla().catch((e) => setXabar({ turi: 'xato', matn: xatoMatni(e) })) }, [yukla])

  // Bo'lim tanlanganda: guruh sahifasida shu panelga o'tadi (guruhning birinchi bo'limi — sahifa boshiga)
  const yuklandi = s !== null
  const [keng, setKeng] = useState(() => window.matchMedia('(min-width: 700px)').matches)
  useEffect(() => {
    const m = window.matchMedia('(min-width: 700px)'); const h = (e) => setKeng(e.matches)
    m.addEventListener('change', h)
    return () => m.removeEventListener('change', h)
  }, [])
  useEffect(() => {
    if (!yuklandi) return
    // planshetda sahifa emas, `.sozlama-joy` o'zi suriladi (307) — uni ham boshiga qaytaramiz
    const boshiga = () => { window.scrollTo(0, 0); document.querySelector('.sozlama-joy')?.scrollTo(0, 0) }
    if (bolim === 'bosh') { boshiga(); return }
    const id = ESKI_BOLIM[bolim] || bolim
    const g = SOZLAMA_BOLIMLAR.find((b) => b.id === id)?.guruh
    // keng ekranda (≥700) faqat tanlangan panel ko'rinadi (310) — har doim boshidan
    if (keng || !g || PANEL_TARTIBI[g].flat()[0] === id) boshiga()
    else document.getElementById(`soz-${id}`)?.scrollIntoView({ block: 'start' })
  }, [bolim, yuklandi, keng])

  const bajar = async (fn, ok) => {
    setXabar({ turi: '', matn: '' })
    try { await fn(); setXabar({ turi: 'ok', matn: ok }); await yukla().catch(() => {}); return true } catch (e) {
      setXabar({ turi: 'xato', matn: xatoMatni(e) }); return false
    }
  }

  if (!s) return <p className="malumot">{xabar.matn || 'Yuklanmoqda…'}</p>
  const set = (k, v) => setS({ ...s, [k]: v })
  const qoida = (i, j) => (e) => set('qaytarish_qoidasi',
    s.qaytarish_qoidasi.map((q, n) => (n === i ? q.map((v, m) => (m === j ? Number(e.target.value) : v)) : q)))
  const vaqt = (k) => String(s[k] || '').slice(0, 5)
  const bandlar = s.shartnoma_bandlari || []
  const setBand = (i, k, v) => set('shartnoma_bandlari', bandlar.map((x, n) => (n === i ? { ...x, [k]: v } : x)))
  const faolFilial = fil.some((f) => f.faol)

  // B-37: har bo'limda bitta usul — maydon va almashtirgichlar (rekvizitlar ham) pastdagi umumiy panel orqali saqlanadi;
  // ro'yxat elementlari (qoida, filial, xodim, qurilma) — har biri o'z tugmasi bilan
  const sOzgardi = JSON.stringify(s) !== asl
  const bonusOzgardi = Boolean(s && asl) && ['bonus_foiz', 'sotuvchi_bonusi'].some((k) => String(s[k]) !== String(JSON.parse(asl)[k]))
  const rekOzgardi = rek !== null && JSON.stringify(rek) !== rekAsl
  const saqlash = () => (rekOzgardi && !String(rek.nomi || '').trim()
    ? setXabar({ turi: 'xato', matn: t("Salon nomi bo'sh bo'lmasligi kerak (Rekvizitlar).") })
    : bajar(async () => {
    if (sOzgardi) {
      const b = faqatOzgargan(faqatSozlama(s), JSON.parse(asl))
      if (b.shartnoma_bandlari) b.shartnoma_bandlari = b.shartnoma_bandlari.filter((x) => x.sarlavha.trim() || x.matn.trim())
      await sozlamaSaqla(b)
    }
    // faqat o'zgargan maydonlar: bo'sh qolgan boshqa maydon («yuridik nom» va h.k.) saqlashni to'xtatmasin
    if (rekOzgardi) {
      const a = JSON.parse(rekAsl)
      await salonRekvizitSaqla(Object.fromEntries(Object.entries(rek).filter(([k, v]) => v !== a[k])))
    }
    tahrir.current = {}  // saqlandi — endi serverdagi qiymatlar ko'rsatiladi
  }, rekOzgardi && !sOzgardi ? t('Rekvizitlar saqlandi.') : t('Sozlamalar saqlandi.')))

  // Almashtirgichli qator (bitta sozlama maydoni)
  const almashQator = (k, nomi, izoh) => (
    <SQator key={k} nomi={nomi} izoh={izoh}><Almash checked={s[k]} onChange={(v) => set(k, v)} nomi={nomi} /></SQator>
  )

  const panellar = {
    bandlik: () => (
      <SPanel id="bandlik" ikon="kalendar" nomi={t('Bron va garov')} izoh={t('Libos qancha vaqt band turadi va qanday garov olinadi')}>
        <div className="soz-uch">
          <div className="soz-qiymat-k">
            <b>{t('Tozalash buferi')}</b>
            <Qadam qiymat={s.bufer_kun} onChange={(v) => set('bufer_kun', v)} nomi={t('Tozalash buferi, kun')} min={0} max={30} birlik={t('kun')} />
            <small>{t("Qaytgan libos keyingi zakazgacha shuncha kun band turadi. Libos yoki kategoriyada alohida berilmagan bo'lsa.")}</small>
          </div>
          <div className="soz-qiymat-k">
            <b>{t('Avanssiz bron')}</b>
            <Qadam qiymat={s.vaqtinchalik_bron_soat} onChange={(v) => set('vaqtinchalik_bron_soat', v)} nomi={t('Avanssiz bron, soat')} min={1} max={168} birlik={t('soat')} />
            <small>{t("Avans to'lanmagan «vaqtinchalik» bron shuncha soatdan keyin o'zi bo'shaydi.")}</small>
          </div>
          <div className="soz-qiymat-k">
            <b>{t('Libosni qulflash')}</b>
            <Qadam qiymat={s.qulf_daqiqa} onChange={(v) => set('qulf_daqiqa', v)} nomi={t('Libosni qulflash, daqiqa')} min={1} max={120} birlik={t('daqiqa')} />
            <small>{t('Sotuvchi tanlagan libos boshqa sotuvchidan shuncha daqiqa yashiriladi — ikki kishi bir libosni sotmaydi.')}</small>
          </div>
        </div>
        <div className="soz-kichik-bosh"><b>{t('Garov turlari')}</b><small>{t('Libos berishda qaysi garovlarni qabul qilasiz. Zakazda faqat belgilanganlari chiqadi.')}</small></div>
        <div className="soz-uch" role="group" aria-label={t('Garov turlari')}>
          {ZALOG.map(([k, nomi, izoh]) => <BelgiKarta key={k} checked={s[k]} onChange={(v) => set(k, v)} nomi={nomi} izoh={izoh} />)}
        </div>
      </SPanel>
    ),
    kechikish: () => (
      <SPanel id="kechikish" ikon="soat" nomi={t('Kechikish jarimasi')} izoh={t('Libosni vaqtida qaytarmagan mijozga')}
        ong={<Almash checked={s.kechikish_jarimasi} onChange={(v) => set('kechikish_jarimasi', v)} nomi={t('Kechikish jarimasi yoqilgan')} />}>
        <SQator nomi={t('Kunlik summa')} className={s.kechikish_jarimasi ? '' : 'ochiq-emas'}
          izoh={s.kechikish_jarimasi
            ? t("Qaytarishda o'zi hisoblanadi: libos 2 kun kechiksa — {s}.", { s: som(2 * (Number(s.kechikish_kunlik_summa) || 0)) })
            : t("O'chiq: kechikkan mijozdan jarima olinmaydi.")}>
          <Qadam qiymat={s.kechikish_kunlik_summa} onChange={(v) => set('kechikish_kunlik_summa', v)} nomi={t("Kunlik jarima, so'm")} summa
            qadam={10000} max={100_000_000} birlik={t("so'm")} disabled={!s.kechikish_jarimasi} />
        </SQator>
        <SQator nomi={t('Qaytmagan libos eslatmasi')}
          izoh={t("Qaytish kuni kelgan, lekin «Qaytarildi» qilinmagan libos haqida sotuvchi va rahbarga Telegramda — har kuni bir marta, libos qabul qilinguncha. Tunda yoki ertalab (soat 12:00 gacha) tanlansa, o'tgan kun tekshiriladi.")}>
          <input type="time" className="soz-tanlov" aria-label={t('Qaytmagan libos eslatmasi vaqti')} value={vaqt('qaytarish_tekshiruv_vaqti')}
            onChange={(e) => e.target.value && set('qaytarish_tekshiruv_vaqti', e.target.value)} />
        </SQator>
      </SPanel>
    ),
    qaytarish: () => {
      const q = s.qaytarish_qoidasi
      return (
        <SPanel id="qaytarish" ikon="qaytar" nomi={t('Avans qaytarish')} izoh={t('Zakaz bekor qilinganda avansning qancha qismi qaytadi')}>
          {'avans_foizi' in s && <AvansFoizi s={s} set={set} />}
          <SQator nomi={t("Qoida nimaga qo'llanadi")}
            izoh={s.qaytarish_asosi === 'tolangan' ? t("Qoida mijoz to'lagan hamma summaga qo'llanadi.") : t("Avansdan ortiq oldindan to'langan qoldiq har doim to'liq qaytadi.")}>
            <select className="soz-tanlov" aria-label={t("Qoida nimaga qo'llanadi")} value={s.qaytarish_asosi} onChange={(e) => set('qaytarish_asosi', e.target.value)}>
              <option value="avans">{t('Faqat avansga')}</option>
              <option value="tolangan">{t("Hamma to'langan summaga")}</option>
            </select>
          </SQator>
          <table className="soz-jadval soz-qoida">
            <thead><tr><th>{t('Olib ketishgacha qolgan kun, kamida')}</th><th className="ong">{t('Qaytariladi')}</th></tr></thead>
            <tbody>
              {q.map(([kun, foiz], i) => {
                const oxirgi = i === q.length - 1
                return (
                  <tr key={i}>
                    <td>{oxirgi
                      ? (i > 0 ? t('{n} kundan kam', { n: q[i - 1][0] }) : t('Har qanday muddat'))
                      : <span className="soz-ichki"><input type="number" min="0" value={kun} onChange={qoida(i, 0)} aria-label={t('{n}-qoida: qolgan kun, kamida', { n: i + 1 })} />{t('kun')}</span>}
                    </td>
                    <td className="ong">
                      <span className={`soz-ichki ${foizRang(foiz)}`}>
                        <input type="number" min="0" max="100" value={foiz} onChange={qoida(i, 1)} aria-label={t('{n}-qoida: qaytariladigan foiz', { n: i + 1 })} />%
                      </span>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
          <p className="soz-misol"><b>{t('Misol:')}</b> {s.qaytarish_asosi === 'tolangan'
            ? t("olib ketishgacha qolgan kunga qarab to'langan summaning shu qismi qaytariladi, qolgani salonda qoladi. Avans 1 mln, qoldiq 4 mln to'langan, qoida 50% — 2,5 mln qaytariladi.")
            : t("olib ketishgacha qolgan kunga qarab avansning shu qismi qaytariladi, qolgani salonda qoladi. Avans 1 mln, qoldiq 4 mln to'langan, qoida 50% — 4,5 mln qaytariladi.")}</p>
        </SPanel>
      )
    },
    shartnoma: () => (
      <SPanel id="shartnoma" ikon="hujjat" nomi={t('Shartnoma bandlari')} izoh={t("Ijara shartnomasiga qo'shiladigan bandlar")}
        ong={bandlar.length < 15 && (
          <button type="button" className="ikkinchi kichik" onClick={() => { set('shartnoma_bandlari', [...bandlar, { sarlavha: '', matn: '' }]); setBandOchiq(bandlar.length) }}>
            {t("Band qo'shish")}
          </button>
        )}>
        {bandlar.length === 0 && <p className="soz-izoh">{t("Qo'shimcha band yo'q — shartnomada faqat avtomatik bandlar chiqadi.")}</p>}
        {bandlar.map((b, i) => (bandOchiq === i ? (
          <div key={i} className="soz-tahrir stack">
            <label>{t('Sarlavha')}<input value={b.sarlavha} maxLength={100} onChange={(e) => setBand(i, 'sarlavha', e.target.value)} /></label>
            <label>{t('Matn')}<textarea rows={3} value={b.matn} maxLength={2000} onChange={(e) => setBand(i, 'matn', e.target.value)} /></label>
            <div className="soz-tugmalar">
              <button type="button" className="kichik" onClick={() => setBandOchiq(null)}>{t('Tayyor')}</button>
              <button type="button" className="ikkinchi kichik" onClick={() => { set('shartnoma_bandlari', bandlar.filter((_, n) => n !== i)); setBandOchiq(null) }}>
                {t('Bandni olib tashlash')}
              </button>
            </div>
          </div>
        ) : (
          <SQator key={i} className="soz-band" nomi={`${i + 1}. ${b.sarlavha.trim() || t('Sarlavhasiz band')}`} izoh={b.matn}>
            <button type="button" className="havola" onClick={() => setBandOchiq(i)}>{t('Tahrirlash')}</button>
          </SQator>
        )))}
        <p className="soz-izoh">{t("Ijara muddati, to'lov, garov, jarima va avans qaytarish bandlari sozlamalardan avtomatik yoziladi — bu yerdagilar ulardan keyin chiqadi.")}</p>
      </SPanel>
    ),
    promokod: () => (
      <SPanel id="promokod" ikon="yorliq" nomi={t('Promokodlar')} izoh={t('Salonchi va aksiya kodlari — qoidalar va kodlar bir joyda')}
        ong={<Almash checked={s.promokodlar_bolimi} onChange={(v) => set('promokodlar_bolimi', v)} nomi={t("Promokodlar bo'limi yoqilgan")} />}>
        {almashQator('promokod_tasdiqsiz', t("Sotuvchi tasdiqsiz qo'llaydi"), t("O'chirilsa, promokod rahbar tasdig'ini kutadi."))}
        {almashQator('promokod_chegirma_birga', t("Promokod va qo'shimcha chegirma birga"), t("O'chiq: bittasi tanlanadi — salon ikki marta chegirma bermaydi."))}
        {almashQator('salonchi_kodlari', t("Salonchi kodi zakazni salonchiga bog'laydi"), t("Salonchi kodi bilan kelgan mijoz Salonchilar statistikasiga o'zi tushadi."))}
        {s.promokodlar_bolimi ? <Promokodlar /> : <p className="soz-izoh">{t("Bo'lim o'chiq — kodlar ro'yxati ko'rinmaydi.")}</p>}
      </SPanel>
    ),
    chegirmalar: () => <TayyorChegirmalar />,
    mavsumiy: () => (
      <SPanel id="mavsumiy" ikon="quyosh" nomi={t('Mavsumiy narx')} izoh={t("To'y mavsumida narxga ustama — zakazga o'zi qo'shiladi")}
        ong={<Almash checked={s.mavsumiy_narx} onChange={(v) => set('mavsumiy_narx', v)} nomi={t('Mavsumiy narx yoqilgan')} />}>
        {!s.mavsumiy_narx && <p className="soz-izoh">{t("O'chiq: qoidalar saqlanadi, lekin narxga ta'sir qilmaydi.")}</p>}
        <MavsumiyNarx />
      </SPanel>
    ),
    katalog: () => (
      <SPanel id="katalog" ikon="katalog" nomi={t("Libos qo'shish va manekin")} izoh={t("Kim katalogga libos va aksessuar qo'sha oladi")}>
        {almashQator('sotuvchi_libos_qoshadi', t("Sotuvchi libos va aksessuar qo'sha oladi"),
          t("Rahbar narx va tannarxni kiritib tasdiqlagach ijaraga chiqadi — tannarxsiz libos katalogga tushmaydi. O'chirilsa — faqat rahbar qo'shadi."))}
        {almashQator('manekin', t('Raqamli manekin'), t("Libos rasmini fonsiz qilib manekinda ko'rsatadi."))}
      </SPanel>
    ),
    artikul: () => {
      const xona = s.artikul_xona || 4
      const namuna = (n) => `${s.artikul_prefiks || ''}${String(n).padStart(xona, '0')}`
      const bosh = Number(s.artikul_boshlanish) || 0
      return (
        <SPanel id="artikul" ikon="raqam" nomi={t('Libos artikuli')} izoh={t('Yorliqdagi kod — sanoq, zakaz va hisobot shu bilan ishlaydi')}>
          {almashQator('artikul_avto', t("Raqam avtomatik qo'yilsin"),
            t("Libos qo'shishda artikul bo'sh qoldirilsa, tizim keyingisini beradi (oxirgisi {a} bo'lsa — {b}). Ikki xodim bir vaqtda qo'shsa ham takrorlanmaydi.", { a: namuna(57), b: namuna(58) }))}
          <SQator nomi={t('Prefiks')} izoh={t('Har artikul boshidagi bir xil qism, masalan «L-» yoki «OQ-». Ixtiyoriy.')}>
            <input className="soz-tanlov soz-prefiks" maxLength={10} placeholder="L-" aria-label={t('Artikul prefiksi')} value={s.artikul_prefiks}
              onChange={(e) => set('artikul_prefiks', e.target.value.replace(/\s/g, ''))} />
          </SQator>
          {s.artikul_avto ? (
            <>
              <SQator nomi={t('Sanoq nechidan boshlansin')} izoh={t("Salonda shu prefiksli kattaroq raqam bo'lsa, undan keyingisi beriladi.")}>
                <Qadam qiymat={s.artikul_boshlanish} onChange={(v) => set('artikul_boshlanish', v)} nomi={t('Sanoq nechidan boshlansin')} min={0} max={99_999_999} />
              </SQator>
              <SQator nomi={t('Raqam necha xonali')} izoh={`${t('Namuna')}: ${namuna(bosh)}, ${namuna(bosh + 1)}, ${namuna(bosh + 2)}…`}>
                <select className="soz-tanlov" aria-label={t('Raqam necha xonali')} value={xona} onChange={(e) => set('artikul_xona', Number(e.target.value))}>
                  {[1, 2, 3, 4, 5, 6].map((n) => <option key={n} value={n}>{n} — {'0'.repeat(n - 1)}1</option>)}
                </select>
              </SQator>
            </>
          ) : <p className="soz-izoh">{t("Avtomatik raqam o'chiq: artikulni har safar o'zingiz yozasiz.")}</p>}
        </SPanel>
      )
    },
    xodimlar: () => (
      <SPanel id="xodimlar" ikon="mijozlar" nomi={t('Xodimlar')} izoh={t("Har kim o'z PIN kodi bilan kiradi; rol nimani ko'rishini belgilaydi")}
        ong={<button type="button" className="ikkinchi kichik" onClick={() => setXodimOyna(true)}>{t("Xodim qo'shish")}</button>}>
        <div className="soz-xq bosh" aria-hidden="true"><span>{t('Xodim')}</span><span>{t('Rol')}</span><span>{t('PIN')}</span><span>{t('Telegram')}</span><span /></div>
        {xodimlar.map((x) => (
          <Xodim key={x.id} x={x} men={x.id === menId} filiallar={fil} onOzgartir={(b, ok) => bajar(() => xodimOzgartir(x.id, b)
            // o'z ismini o'zgartirgan rahbar — shapka va profil ham yangi ism bilan (ilovaga qayta kirmasdan)
            .then((r) => { if (x.id === menId && b.ism) onMenIsm?.(r?.ism || b.ism) }), ok)} />
        ))}
        {xodimlar.some((x) => x.faol && !x.telegram_ulangan) && (
          <p className="soz-izoh">{t("Telegram ulanmagan xodimga pul topshirish tasdig'i va eslatmalar bormaydi — xodim menyusidan ulang.")}</p>
        )}
        {xodimOyna && (
          <Oyna sarlavha={t("Xodim qo'shish")} onYop={() => setXodimOyna(false)} xato={xabar.turi === 'xato' ? xabar.matn : ''}>
            <XodimForma filiallar={fil} onYuborish={async (b) => { const ok = await bajar(() => xodimQosh(b), t("Xodim qo'shildi.")); if (ok) setXodimOyna(false); return ok }} />
          </Oyna>
        )}
      </SPanel>
    ),
    kassa: () => (
      <SPanel id="kassa" ikon="kassa" nomi={t('Kassa — kim pul qabul qiladi')} izoh={t('Ochiq smenani yopib, keyin almashtiring. «Saqlash» bosilgach kuchga kiradi.')}>
        <div className="soz-ikki" role="radiogroup" aria-label={t('Kim pul qabul qiladi')}>
          <RadioKarta name="kassa_rejimi" checked={s.kassa_rejimi === 'sotuvchi'} onChange={() => set('kassa_rejimi', 'sotuvchi')} nomi={t("Sotuvchining o'zi kassir")}
            izoh={t("Har sotuvchi o'z mijozidan pul oladi va o'z naqdiga javob beradi. Ketishda pulni topshiradi — qabul qiluvchi Telegramda tasdiqlaydi.")} />
          <RadioKarta name="kassa_rejimi" checked={s.kassa_rejimi === 'kassir'} onChange={() => set('kassa_rejimi', 'kassir')} nomi={t('Alohida kassir')}
            izoh={t("Sotuvchi faqat zakaz oladi; pulni kassir qabul qiladi. Kassada sotuvchining zakazi «To'lov kutayotgan zakazlar» da chiqadi. Kamida bitta xodimga «Kassir» roli kerak.")} />
        </div>
        {almashQator('otkazma_tasdigi', t("O'tkazmani rahbar tasdiqlaydi"), t("Telegramda «Hisobingizga tushdimi?» — Keldi / Kelmadi. «Kelmadi» bo'lsa, to'lov hisobdan chiqadi va qoldiq qayta chiqadi. Tasdiqlanmaguncha libos berilmaydi — rahbar aloqada bo'lmasa mijoz kutib qoladi."))}
        {almashQator('terminal_sverkasi', t('Smena yopishda terminal hisobotini solishtirish'), t("Terminal chiqargan kunlik summa kiritiladi; farq bo'lsa rahbarga xabar."))}
        <SQator nomi={t("Kun qachon o'zi yopiladi")}
          izoh={t("Xodim smenani yopmasa, shu soatda tizim o'zi yopadi va ertalab smenani ochgan xodim pulni sanaydi — farq bo'lsa, sizga xabar keladi. Oy ham o'zi yopiladi: keyingi oyning 5-kuni oxirida.")}>
          <input type="time" className="soz-tanlov" aria-label={t("Kun o'zi yopiladigan soat")} value={vaqt('kun_yopish_vaqti')}
            onChange={(e) => e.target.value && set('kun_yopish_vaqti', e.target.value)} />
        </SQator>
      </SPanel>
    ),
    bonus: () => (
      <SPanel id="bonus" ikon="sovga" nomi={t('Sotuvchi bonusi')} izoh={t('Qaytarib olingan zakazlar summasidan foiz')}
        ong={<Almash checked={s.sotuvchi_bonusi} onChange={(v) => set('sotuvchi_bonusi', v)} nomi={t('Sotuvchi bonusi yoqilgan')} />}>
        <SQator nomi={t('Bonus foizi')} className={s.sotuvchi_bonusi ? '' : 'ochiq-emas'}
          izoh={t("Zakaz qaytarilgan oyda foydadan o'zi ayiriladi — bonusni berganda xarajatga qayta yozmang. Har sotuvchi summasi: Hisobot → «Sotuvchi bonusi».")}>
          <Qadam qiymat={s.bonus_foiz} kasr qadam={0.5} max={100} birlik="%" nomi={t('Bonus, zakazlar summasidan %')} disabled={!s.sotuvchi_bonusi}
            onChange={(v) => set('bonus_foiz', v)} />
        </SQator>
        {bonusOzgardi && <Tasir r={bonusTasiri()} />}
      </SPanel>
    ),
    rekvizitlar: () => (
      <SPanel id="rekvizitlar" ikon="bino" nomi={t('Rekvizitlar')} izoh={t('Shartnoma va kvitansiyada chiqadi')}>
        {!rek ? <p className="soz-izoh">{t('Yuklanmoqda…')}</p> : (
          <div className="soz-kv-royxat">
            {[['nomi', t('Salon nomi *')], ['yuridik_nom', t('Yuridik nom')], ['stir', 'STIR'], ['manzil', t('Manzil')], ['telefon', t('Telefon')]].map(([k, nom]) => (
              <label key={k} className="soz-kv"><span>{nom}</span>
                <input value={rek[k] || ''} placeholder={t('kiritilmagan')} onChange={(e) => setRek({ ...rek, [k]: e.target.value })} />
              </label>
            ))}
          </div>
        )}
      </SPanel>
    ),
    filiallar: () => (
      <SPanel id="filiallar" ikon="joy" nomi={t('Filiallar')} izoh={t("Har filial o'z logini bilan kiradi; sotuvchi va kassir faqat o'z filialida ishlaydi")}
        ong={filQoshish ? <button type="button" className="ikkinchi kichik" aria-expanded={filialForma} onClick={() => setFilialForma(!filialForma)}>{filialForma ? t('Yopish') : t("Filial qo'shish")}</button> : null}>
        {fil.length === 0 && <p className="soz-izoh">{t("Filial yo'q — salon bitta joyda ishlaydi.")}</p>}
        {fil.map((f) => (
          <FilialQator key={f.id} f={f} qurilma={qur.filter((q) => q.filial === f.id).length}
            onFaol={() => bajar(() => filialOzgartir(f.id, { faol: !f.faol }), f.faol ? t('Filial nofaol qilindi.') : t('Filial faollashtirildi.'))}
            onSaqla={(b) => bajar(() => filialOzgartir(f.id, b), t('Filial saqlandi.'))} />
        ))}
        {filialForma && (
          <div className="stack soz-tahrir">
            <h4 className="r2-kichik-sarlavha">{t('Yangi filial')}</h4>
            <label>{t('Filial nomi *')}<input placeholder={t('masalan: Chilonzor')} value={yangiFilial.nomi} maxLength={100} onChange={(e) => setYangiFilial({ ...yangiFilial, nomi: e.target.value })} /></label>
            <label>{t('Manzil')}<input value={yangiFilial.manzil} maxLength={300} onChange={(e) => setYangiFilial({ ...yangiFilial, manzil: e.target.value })} /></label>
            <div className="soz-tugmalar">
              <button type="button" className="kichik" disabled={!yangiFilial.nomi.trim() || filialBand}
                onClick={() => filialIshla(() => bajar(() => filialQosh(yangiFilial), t("Filial qo'shildi.")).then((ok) => { if (ok) { setYangiFilial({ nomi: '', manzil: '' }); setFilialForma(false) } }))}>{filialBand ? t('Saqlanmoqda…') : t("Qo'shish")}</button>
            </div>
          </div>
        )}
        {faolFilial && <FilialTaqsimi key={fil.map((f) => `${f.id}${f.faol}`).join()} />}
        {faolFilial && <p className="soz-izoh">{t("Har filialning o'z kassasi va smenasi bor; libos, zakaz, mijoz va pul filiallar orasida aralashmaydi. Narx, kategoriya va sozlamalar — umumiy.")}</p>}
        <p className="soz-izoh">{filQoshish ? t('Filiallar soni tarif bilan cheklangan.') : t("Yangi filialni platforma egasi qo'shadi va uning login-parolini beradi. Filiallar soni tarif bilan cheklangan.")}</p>
      </SPanel>
    ),
    dastur: () => <DasturKorinishi />,
    integratsiyalar: () => <Integratsiyalar />,
    sms: () => (
      <SPanel id="sms" ikon="xabar" nomi={t('Mijozga SMS')} izoh={t('Eskiz orqali — har SMS balansdan (Eskiz tarifi)')}>
        {almashQator('sms_eslatma', t('Ertaga olib ketish va qaytarish eslatmasi'), t("Mijozga kechqurun: ertaga libosni olib ketish yoki qaytarish haqida. Har zakazga bir marta."))}
        {almashQator('sms_kvitansiya', t("To'lovdan keyin SMS kvitansiya"),
          t("«Zakaz #123 uchun 2 000 000 so'm qabul qilindi (naqd)» — xodim kamroq yoki boshqa usul bilan yozsa, mijoz darhol ko'radi."))}
        {sms && !sms.sozlangan && (
          <p className="soz-ogoh">{t('Eskiz.uz hisobi kiritilmagan (Integratsiyalar → Eskiz SMS): SMS lar hozircha yuborilmaydi, faqat jurnalga yoziladi.')}</p>
        )}
        {sms && sms.xabarlar.length > 0 && (
          <table className="soz-jadval">
            <thead><tr><th>{t('Oxirgi SMS')}</th><th>{t('Kimga')}</th><th className="ong">{t('Holat')}</th></tr></thead>
            <tbody>
              {sms.xabarlar.slice(0, 5).map((x, i) => (
                <tr key={i}>
                  <td className="soz-mute">{vaqtMatni(x.vaqt)}</td>
                  <td>{telefonMatni(x.telefon)}</td>
                  <td className="ong">{x.holat === 'yuborildi' ? <Yorliq tur="yashil">{t('yetkazildi')}</Yorliq>
                    : x.holat === 'xato' ? <Yorliq tur="qizil" title={x.xato}>{t('xato')}</Yorliq> : <Yorliq tur="ogoh">{t('kutilmoqda')}</Yorliq>}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </SPanel>
    ),
    dashbord: () => (
      <SPanel id="dashbord" ikon="ustun" nomi={t('Dashboard va kunlik hisobot')} izoh={t("Rahbar nimani ko'radi va qachon xabar oladi")}>
        {almashQator('kunlik_hisobot', t('Rahbarga kunlik hisobot Telegramda'),
          s.kunlik_hisobot ? t('Kassa, zakazlar, qarz — bir xabarda. Yuborish vaqti: {v}.', { v: vaqt('kunlik_hisobot_vaqti') }) : t("O'chiq: kunlik hisobot yuborilmaydi."))}
        {s.kunlik_hisobot && (
          <SQator nomi={t('Yuborish vaqti')} izoh={t("Salon yopilishiga yaqin vaqtni qo'ying. Tunda yoki ertalab (soat 12:00 gacha) tanlansa, hisobot o'tgan kun haqida keladi.")}>
            <input type="time" className="soz-tanlov" aria-label={t('Kunlik hisobot yuborish vaqti')} value={vaqt('kunlik_hisobot_vaqti')}
              onChange={(e) => e.target.value && set('kunlik_hisobot_vaqti', e.target.value)} />
          </SQator>
        )}
        <SQator nomi={t('Oylik tushum rejasi')}
          izoh={Number(s.oylik_reja) > 0
            ? t("Dashboardda va kunlik hisobotda: shu oyda kirgan pul rejaning necha foizi, oy tugashiga necha kun qoldi.")
            : t("0 — reja qo'yilmagan, Dashboardda chiqmaydi.")}>
          <Qadam qiymat={s.oylik_reja} onChange={(v) => set('oylik_reja', v)} nomi={t("Oylik reja, so'm")} summa
            qadam={1_000_000} max={100_000_000_000} birlik={t("so'm")} />
        </SQator>
        {almashQator('qoplamagan_royxat', t("Uzoq bo'sh turgan liboslar ro'yxati"),
          s.qoplamagan_royxat ? t("{n} kundan beri berilmagan va o'zini oqlamagan libos Dashboardda chiqadi.", { n: s.qoplamagan_kun }) : t("O'chiq: Dashboardda bu ro'yxat chiqmaydi."))}
        {s.qoplamagan_royxat && (
          <SQator nomi={t("Necha kundan keyin ro'yxatga tushadi")}>
            <Qadam qiymat={s.qoplamagan_kun} onChange={(v) => set('qoplamagan_kun', v)} nomi={t("Bo'sh turgan kun")} min={1} max={730} qadam={5} birlik={t('kun')} />
          </SQator>
        )}
      </SPanel>
    ),
    qurilmalar: () => (
      <SPanel id="qurilmalar" ikon="qurilma" nomi={t('Qurilmalar va salon paroli')} izoh={t('Faqat ruxsat berilgan qurilmadan kiriladi')}>
        <Sahifali royxat={qur} hajm={PAST_EKRAN() ? 5 : 8} nomi="qurilma">{(qism) => qism.map((q) => (
          <QurilmaQator key={q.id} q={q} fil={faolFilial ? fil : null} onChiqar={() => setChiqarSurov(q)}
            onRuxsat={() => bajar(() => qurilmaTasdiq(q.id), t('Qurilmaga ruxsat berildi.'))}
            onFilial={(filial) => bajar(() => qurilmaFilial(q.id, filial), t('Qurilma filiali saqlandi.'))} />
        ))}</Sahifali>
        <SQator nomi={t('Salon paroli')} izoh={t('Yangi qurilmada birinchi kirish uchun — salon logini bilan birga.')}>
          {parolOchiq ? (
            <span className="soz-parol">
              <input type="password" className="soz-tanlov" aria-label={t('Yangi salon paroli (kamida 8 belgi)')} placeholder={t('kamida 8 belgi')} value={yangiParol}
                autoComplete="new-password" onChange={(e) => setYangiParol(e.target.value)} />
              <button type="button" className="kichik" disabled={yangiParol.length < 8}
                onClick={() => bajar(() => salonParol(yangiParol), t("Salon paroli o'zgartirildi.")).then((ok) => { if (ok) { setYangiParol(''); setParolOchiq(false) } })}>{t('Saqlash')}</button>
              <button type="button" className="ikkinchi kichik" onClick={() => { setYangiParol(''); setParolOchiq(false) }}>{t('Bekor')}</button>
            </span>
          ) : <button type="button" className="ikkinchi kichik" onClick={() => setParolOchiq(true)}>{t("O'zgartirish")}</button>}
        </SQator>
        <p className="soz-izoh">{t("Yangi qurilmada salon logini kiritilgach, u shu yerda ruxsat kutadi. Telegram ulangan bo'lsa, ruxsatni botdagi tugma yoki qurilma ekranidagi havola/QR orqali ham berasiz. Chiqarilgan qurilmadagi ochiq sessiyalar darhol yopiladi.")}</p>
        {chiqarSurov && (
          <Tasdiq sarlavha={chiqarSurov.tasdiqlangan ? t('«{nom}» chiqarilsinmi?', { nom: chiqarSurov.nomi }) : t('«{nom}» rad etilsinmi?', { nom: chiqarSurov.nomi })} tugma={chiqarSurov.tasdiqlangan ? t('Ha, chiqarish') : t('Ha, rad etish')}
            matn={t("Undagi ochiq sessiyalar darhol yopiladi; qayta kirish uchun salon logini va rahbar ruxsati kerak bo'ladi. Agar bu shu qurilma bo'lsa — siz ham tizimdan chiqasiz.")}
            onYop={() => setChiqarSurov(null)}
            onTasdiq={() => { const q = chiqarSurov; setChiqarSurov(null); bajar(() => qurilmaOchirish(q.id), t("Qurilma ro'yxatdan chiqarildi.")) }} />
        )}
      </SPanel>
    ),
    jurnal: () => <Jurnal />,
  }

  // Kanvas: umumiy ko'rinishda har bo'limning joriy qiymati (saqlangan holat bo'yicha — tahrirdagi o'zgarish emas)
  const sa = asl ? JSON.parse(asl) : s
  const faolXodim = xodimlar.filter((x) => x.faol !== false)
  const faolFil = fil.filter((f) => f.faol).length
  const kutQur = qur.filter((q) => !q.tasdiqlangan).length
  const qoidalar = (sa.qaytarish_qoidasi || []).length, bandlarSoni = (sa.shartnoma_bandlari || []).length
  const qoidaSoni = tn(qoidalar, '{n} qoida')
  const qiymat = {
    bandlik: t('{a} kun · {b} soat · {c} daq', { a: sa.bufer_kun, b: sa.vaqtinchalik_bron_soat, c: sa.qulf_daqiqa }),
    kechikish: sa.kechikish_jarimasi ? t('{s} / kun', { s: guruhla(sa.kechikish_kunlik_summa || 0) }) : t("o'chiq"),
    qaytarish: `${sa.avans_foizi ? t('avans {n}%', { n: sa.avans_foizi }) : t("to'liq avans")} · ${qoidaSoni}`,
    shartnoma: tn(bandlarSoni, '{n} band'),
    mavsumiy: sa.mavsumiy_narx ? t('yoqilgan') : t("o'chiq"),
    promokod: sa.promokodlar_bolimi ? t('yoqilgan') : t("o'chiq"),
    katalog: !sa.sotuvchi_libos_qoshadi ? t('faqat rahbar') : t("rahbar tasdig'i bilan"),
    artikul: sa.artikul_avto ? `${t('avtomatik')}${sa.artikul_prefiks ? ` · ${sa.artikul_prefiks}` : ''}` : t("qo'lda"),
    xodimlar: tn(faolXodim.length, '{n} xodim'),
    bonus: sa.sotuvchi_bonusi ? `${sa.bonus_foiz}%` : t("o'chiq"),
    kassa: sa.kassa_rejimi === 'kassir' ? t('alohida kassir') : t("sotuvchi o'zi oladi"),
    filiallar: fil.length ? `${t('{n} faol', { n: faolFil })}${fil.length - faolFil ? ` · ${t('{n} nofaol', { n: fil.length - faolFil })}` : ''}` : t("yo'q"),
    rekvizitlar: rekAsl ? (JSON.parse(rekAsl).yuridik_nom || JSON.parse(rekAsl).nomi || '') : '',
    dashbord: sa.kunlik_hisobot ? t('har kuni {v}', { v: String(sa.kunlik_hisobot_vaqti).slice(0, 5) }) : t("hisobot o'chiq"),
    sms: sa.sms_eslatma || sa.sms_kvitansiya ? t('yoqilgan') : t("o'chiq"),
    qurilmalar: kutQur ? t('{n} ruxsat kutmoqda', { n: kutQur }) : tn(qur.length, '{n} qurilma'),
    dastur: brend()?.premium ? brend().nomi : t('Libosa logosi'),
  }
  const diqqat = new Set([kutQur && 'qurilmalar', faolXodim.some((x) => !x.telegram_ulangan) && 'xodimlar'].filter(Boolean))

  // 'bosh' — «Barcha sozlamalar»: guruhlar kartalar to'rida; aks holda tanlangan bo'lim guruhi (hamma panellari)
  const joriyId = ESKI_BOLIM[bolim] || bolim
  const guruh = bolim === 'bosh' ? null : (SOZLAMA_BOLIMLAR.find((b) => b.id === joriyId)?.guruh || GURUHLAR[0].nomi)
  const topildi = sozlamaQidir(qidiruv)
  // (310) planshet va kompyuterda (≥700) guruh sahifasida faqat tanlangan bo'lim paneli — ekranga sig'adi, «dastur kabi»
  // (egasi: «Sozlamalarni gorizontal va vertikalga ekranga joylashadigan qil»); telefonda — guruhning hamma panellari ketma-ket
  const guruhIdlari = guruh ? PANEL_TARTIBI[guruh].flat() : []
  const tanlangan = guruhIdlari.includes(joriyId) ? joriyId : guruhIdlari[0]

  return (
    <div className="sozlama-joy">
    {/* Bo'limlar ro'yxati: keng ekranda (≥1200) chap panelda — App joy beradi (foydalanuvchi qarori); 1024–1199 da sahifaning
        o'zida chapda; telefon va planshetda — ☰ menyu */}
    <SozlamaYon>
      <nav className="sozlama-yon" aria-label={t('Sozlama menyusi')}>
        <BolimRoyxati bolim={joriyId} guruh={guruh} onTanla={onBolim} diqqat={diqqat} />
      </nav>
    </SozlamaYon>
    <div className="sozlama-mazmun">
      <div className="sozlama-menu">
        <button type="button" className="sozlama-menu-tugma" aria-expanded={menuOchiq}
          onClick={() => setMenuOchiq(!menuOchiq)}>
          <span className="sozlama-menu-belgi" aria-hidden="true">☰</span>
          <span className="sozlama-menu-nom">{guruh ? guruhNomi(guruh) : t('Barcha sozlamalar')}</span>
          <span className="sozlama-menu-chevron" aria-hidden="true">▾</span>
        </button>
        {menuOchiq && (
          <div className="sozlama-menu-rohat">
            <BolimRoyxati bolim={joriyId} guruh={guruh} diqqat={diqqat} onTanla={(id) => { onBolim(id); setMenuOchiq(false) }} />
          </div>
        )}
      </div>
      {/* Qidiruv: «PIN», «SMS», «artikul», «filial»… — 20 ta bo'lim ichida adashmaslik uchun (B-36); (308) qo'ng'iroqcha oldidagi lupa */}
      <SahifaQidiruv yorliq={t('Sozlamadan qidirish')} placeholder={t('Sozlamani qidirish: jarima, PIN, SMS…')} q={qidiruv} setQ={setQidiruv}>
        {(yop) => qidiruv.trim() ? (
          <div className="r2-qidiruv-natija" role="list" aria-label={t("Topilgan bo'limlar")}>
            {topildi.length === 0 && <p className="malumot">{t("Topilmadi. Boshqacha yozib ko'ring: masalan, «jarima», «parol».")}</p>}
            {topildi.map((b) => (
              <button key={b.id} type="button" role="listitem" onClick={() => { onBolim(b.id); yop(); setMenuOchiq(false) }}>
                <NavIkona nom={b.ikon} /><span>{b.nomi}</span><small>{guruhNomi(b.guruh)}</small>
              </button>
            ))}
          </div>
        ) : <p className="malumot sahifa-qidir-maslahat">{t("Bo'lim nomi yoki so'z yozing: jarima, PIN, SMS, filial…")}</p>}
      </SahifaQidiruv>
      {guruh === null
        ? <SozlamaMarkazi onTanla={onBolim} qiymat={qiymat} diqqat={diqqat} />
        : (
          <>
            <nav className="soz-yol" aria-label={t("Sozlama yo'li")}>
              <button type="button" className="havola" onClick={() => onBolim('bosh')}>{t('Barcha sozlamalar')}</button>
              <span aria-hidden="true">/</span><b>{guruhNomi(guruh)}</b>
            </nav>
            {keng ? <Fragment key={tanlangan}>{panellar[tanlangan]()}</Fragment> : PANEL_TARTIBI[guruh].map((x) => (Array.isArray(x)
              ? <div key={x.join('-')} className="soz-juft">{x.map((id) => <Fragment key={id}>{panellar[id]()}</Fragment>)}</div>
              : <Fragment key={x}>{panellar[x]()}</Fragment>))}
          </>
        )}
      {/* Pastda yopishib turadi: xabar va (o'zgarish bo'lsa) saqlash paneli — uzun guruh sahifasida ham ko'rinadi */}
      {(xabar.matn || sOzgardi || rekOzgardi) && (
        <div className="soz-past">
          {xabar.matn && <p role="status" className={`soz-xabar ${xabar.turi === 'xato' ? 'xato' : ''}`}>{xabar.matn}</p>}
          {(sOzgardi || rekOzgardi) && (
            <div className="sozlama-saqlash" role="region" aria-label={t("Saqlanmagan o'zgarishlar")}>
              <NavIkona nom="soat" className="tugma-ikon" />
              <span>{t("Saqlanmagan o'zgarishlar bor")}</span>
              <button type="button" className="ikkinchi kichik" onClick={() => { setS(JSON.parse(asl)); if (rekAsl) setRek(JSON.parse(rekAsl)); setBandOchiq(null) }}>{t('Bekor qilish')}</button>
              <button type="button" className="kichik" onClick={saqlash}>{t('Saqlash')}</button>
            </div>
          )}
        </div>
      )}
    </div>
    </div>
  )
}

// C-21 (foydalanuvchi qarori): har salon o'zi tanlaydi — qaysi qism «avans» (qoida bo'yicha ushlab qolinishi mumkin),
// qaysi qism «oldindan to'lov» (bekor qilinganda to'liq qaytariladi). null — birinchi to'lov to'liq avans.
const MISOL_JAMI = 3_000_000
function AvansFoizi({ s, set }) {
  const foiz = s.avans_foizi
  const avans = foiz ? (MISOL_JAMI * foiz) / 100 : null
  return (
    <fieldset className="soz-qator soz-avans">
      <legend className="sr-only">{t('Avans qancha')}</legend>
      <span className="soz-matn">
        <b>{t('Avans miqdori')}</b>
        <small>
          {foiz == null
            ? t("Misol: mijoz 3 000 000 lik zakazga birinchi marta 1 500 000 to'lasa — hammasi avans, bekor qilinganda pastdagi qoida qo'llanadi; keyingi to'lovlar to'liq qaytariladi.")
            : t("Misol: {jami} lik zakazda {foiz}% → avans {avans}. Mijoz 1 500 000 to'lagan bo'lsa, bekor qilinganda {qism}", {
              jami: guruhla(MISOL_JAMI), foiz, avans: guruhla(avans),
              qism: 1_500_000 > avans
                ? t("{a} to'liq qaytariladi, {b} ga pastdagi qoida qo'llanadi.", { a: guruhla(1_500_000 - avans), b: guruhla(avans) })
                : t("hammasi avans — pastdagi qoida qo'llanadi."),
            })}
        </small>
      </span>
      <span className="soz-ong soz-avans-tanlov">
        <label className="soz-chip">
          <input type="radio" name="avans_foizi" checked={foiz == null} onChange={() => set('avans_foizi', null)} />
          {t("Birinchi to'lov to'liq avans")}
        </label>
        <label className="soz-chip">
          <input type="radio" name="avans_foizi" checked={foiz != null} onChange={() => set('avans_foizi', foiz ?? 30)} />
          {t('Zakazdan foiz')}
        </label>
        <Qadam qiymat={foiz ?? 30} disabled={foiz == null} nomi={t('Avans, zakaz summasidan foiz')} min={1} max={100} qadam={5} birlik="%"
          onChange={(v) => set('avans_foizi', v)} />
      </span>
    </fieldset>
  )
}

// Qurilma qatori (kanvas): belgi, nom va holat · oxirgi kirish · filial; ruxsat kutayotgani ajralib turadi.
// Filial — matnda; «Filial» bosilsa tanlov ochiladi (har qatorda doim ochiq tanlov ro'yxatni og'irlashtirardi)
function QurilmaQator({ q, fil, onChiqar, onRuxsat, onFilial }) {
  const [filialOchiq, setFilialOchiq] = useState(false)
  const filialNomi = fil && (q.filial_logini ? t('{f} logini bilan', { f: fil.find((f) => f.id === q.filial)?.nomi || '' })
    : (fil.find((f) => f.id === q.filial)?.nomi || t('filialsiz')))
  return (
    <div className={`soz-qurilma${q.tasdiqlangan ? '' : ' kutadi'}`}>
      <span className="soz-plitka kichik" aria-hidden="true"><NavIkona nom="qurilma" className="tugma-ikon" /></span>
      <span className="soz-matn">
        <b>{q.nomi}{q.tasdiqlangan ? '' : ` — ${t('yangi qurilma')}`}</b>
        <small>{[q.tasdiqlangan ? t('ishonchli') : t('ruxsat kutmoqda'), q.oxirgi_kirish && t('oxirgi kirish {v}', { v: vaqtMatni(q.oxirgi_kirish) }),
          q.modeli, filialNomi].filter(Boolean).join(' · ')}</small>
        {fil && filialOchiq && <QurilmaFiliali q={q} fil={fil} onSaqla={(v) => onFilial(v).then((ok) => ok && setFilialOchiq(false))} />}
      </span>
      <span className="soz-ong">
        {fil && !q.filial_logini && <button type="button" className="havola soz-mute-havola" aria-expanded={filialOchiq} onClick={() => setFilialOchiq(!filialOchiq)}>{t('Filial')}</button>}
        {q.tasdiqlangan ? <button type="button" className="havola" onClick={onChiqar}>{t('Chiqarish')}</button> : (
          <>
            <button type="button" className="ikkinchi kichik" onClick={onChiqar}>{t('Rad etish')}</button>
            <button type="button" className="kichik soz-yashil" onClick={onRuxsat}>{t('Ruxsat berish')}</button>
          </>
        )}
      </span>
    </div>
  )
}

function QurilmaFiliali({ q, fil, onSaqla }) {
  const [v, setV] = useState(q.filial ? String(q.filial) : '')
  return (
    <span className="soz-qurilma-filial">
      <select className="soz-tanlov" value={v} aria-label={t('Qurilma filiali')} onChange={(e) => setV(e.target.value)}>
        <option value="">{t('Filialga biriktirilmagan')}</option>
        {fil.filter((f) => f.faol || f.id === q.filial).map((f) => <option key={f.id} value={f.id}>{f.nomi}</option>)}
      </select>
      {v !== (q.filial ? String(q.filial) : '') && (
        <button type="button" className="ikkinchi kichik" onClick={() => onSaqla(v ? Number(v) : null)}>{t('Saqlash')}</button>
      )}
    </span>
  )
}

// «Barcha sozlamalar» (kanvas SozlamaBolimShisha): 6 guruh — ikki ustunda kartalar, har qator — bo'lim nomi va joriy qiymati
// (tilla), bosilsa bo'lim ochiladi. Qisqa izoh — sichqoncha ostida (title). E'tibor talab qiladigan holatlar (Telegram ulamagan xodim,
// ruxsat kutayotgan qurilma) — qo'ng'iroqchada (foydalanuvchi so'rovi); bu yerda faqat qiymat rangi va chap ro'yxatdagi nuqta.
// Kartalar bitta to'rda, ustunma-ustun (chapda birinchi uchtasi): yonma-yon kartalar bir qatorda — tepasi va pasti bir chiziqda
// (egasi, 2026-12-03: «bloklarni tekisla»); qatorlar soni — `--qator`
function SozlamaMarkazi({ onTanla, qiymat, diqqat }) {
  return (
    <div className="sozlama-umumiy">
      <div className="sozlama-tor ikki-ustun" role="group" aria-label={t("Sozlama bo'limlari")} style={{ '--qator': Math.ceil(GURUHLAR.length / 2) }}>
        {GURUHLAR.map(({ nomi: g, ikon }) => (
          <section key={g} className="blok dash-karta sozlama-guruh-karta" aria-label={guruhNomi(g)}>
            <div className="dash-karta-bosh"><h3><NavIkona nom={ikon} className="tugma-ikon" />{guruhNomi(g)}</h3></div>
            <ul className="sozlama-qatorlar">
              {SOZLAMA_BOLIMLAR.filter((b) => b.guruh === g).map((b) => (
                <li key={b.id}>
                  <button type="button" title={b.izoh} onClick={() => onTanla(b.id)}>
                    <span className="sozlama-matn"><b>{b.nomi}</b></span>
                    {qiymat[b.id] && <span className={`sozlama-qiymat${diqqat.has(b.id) ? ' diqqat' : ''}`}>{qiymat[b.id]}</span>}
                    <NavIkona nom="ong" className="tugma-ikon sozlama-ong" />
                  </button>
                </li>
              ))}
            </ul>
          </section>
        ))}
      </div>
    </div>
  )
}

// Bo'limlar ro'yxati — ikki bosqichli (egasi, 2026-12-03: «asosiy bo'limlar qolsin, tanlangani ochiladi qaytish knopkasi bilan»):
// umumiy ko'rinishda faqat guruhlar (Zakaz qoidalari, Narx va chegirma…); guruh bosilsa uning sahifasi ochiladi, ro'yxatda esa
// «‹ Sozlama» (umumiy ko'rinishga qaytaradi) va shu guruhning bo'limlari — tanlangani belgilanadi. E'tibor kerak bo'lsa — tilla nuqta
// (guruhlar ro'yxatida — shu guruh yonida). Keng ekranda «‹ Sozlama» chap paneldagi «‹ Asosiy» o'rnida turadi (App)
function BolimRoyxati({ bolim, guruh, onTanla, diqqat }) {
  if (!guruh) {
    return (
      <div className="sozlama-guruh soz-guruhlar">
        {GURUHLAR.map(({ nomi: g, ikon }) => {
          const ichida = SOZLAMA_BOLIMLAR.filter((b) => b.guruh === g)
          return (
            <button key={g} type="button" onClick={() => onTanla(PANEL_TARTIBI[g]?.flat()[0] || ichida[0].id)}>
              <NavIkona nom={ikon} /><span>{bogin(guruhNomi(g))}</span>
              {ichida.some((b) => diqqat?.has(b.id)) && <i className="soz-nuqta" aria-hidden="true" title={t("e'tibor kerak")} />}
            </button>
          )
        })}
      </div>
    )
  }
  // ochiq guruh bo'limlari sahifadagi panellar tartibida — ro'yxatda birinchisi sahifada ham birinchi (guruhga kirilganda u belgilanadi)
  const tartib = PANEL_TARTIBI[guruh]?.flat() || []
  const orni = (id) => (tartib.includes(id) ? tartib.indexOf(id) : tartib.length)
  const ichida = SOZLAMA_BOLIMLAR.filter((b) => b.guruh === guruh).sort((a, b) => orni(a.id) - orni(b.id))
  return (
    <>
      <button type="button" className="nav-orqaga soz-orqaga" onClick={() => onTanla('bosh')}>
        <NavIkona nom="chap" /><span className="nav-nom">{t('Sozlama')}</span>
      </button>
      <div className="sozlama-guruh soz-ochiq" role="group" aria-label={guruhNomi(guruh)}>
        {ichida.map((b) => (
          <button key={b.id} type="button" className={b.id === bolim ? 'faol' : undefined}
            aria-current={b.id === bolim ? 'page' : undefined} onClick={() => onTanla(b.id)}>
            <NavIkona nom={b.ikon} /><span>{bogin(b.nomi)}</span>
            {diqqat?.has(b.id) && <i className="soz-nuqta" aria-hidden="true" title={t("e'tibor kerak")} />}
          </button>
        ))}
      </div>
    </>
  )
}

// Filialga biriktirilmagan liboslar, donalar va faol zakazlar (egasi, 2026-12-22): bir nechta filialli salonda ularni
// sotuvchilar ko'rmaydi — rahbar shu yerda taqsimlaydi. Hammasi taqsimlangach blok o'zi yo'qoladi
function FilialTaqsimi() {
  const [d, setD] = useState(null)
  const [xabar, setXabar] = useState({ turi: '', matn: '' })
  useEffect(() => { filialsizlar().then(setD).catch(() => {}) }, [])
  if (!d || !d.kerak) return null
  const guruhlar = [
    ['libos', t('Liboslar'), d.liboslar, (l) => `${l.artikul} · ${l.nomi} · ${l.kategoriya}`, null],
    ['dona', t('Aksessuar donalari'), d.donalar, (x) => `${x.yorliq} · ${x.aksessuar}`, null],
    ['zakaz', t('Faol zakazlar'), d.zakazlar, (z) => `#${z.raqam} · ${z.mijoz} · ${serverNomi(z.holat_nomi)}`,
      t("Zakaz biriktirilsa, u o'sha filial hisobotiga qo'shiladi; salonning umumiy hisobi o'zgarmaydi.")],
  ].filter((g) => g[2].length > 0)
  if (!guruhlar.length && !d.xodimlar.length) return null
  const biriktir = async (turi, idlar, filial) => {
    setXabar({ turi: '', matn: '' })
    try {
      const j = await filialgaBiriktir({ turi, idlar, filial: Number(filial) })
      const ozi = j.ozi.zakaz + j.ozi.libos + j.ozi.dona
      setD(j)
      setXabar({ turi: 'ok', matn: ozi ? t("{n} ta biriktirildi, yana {m} tasi o'zi ergashdi.", { n: j.biriktirildi, m: ozi })
        : t('{n} ta biriktirildi.', { n: j.biriktirildi }) })
    } catch (e) { setXabar({ turi: 'xato', matn: xatoMatni(e) }) }
  }
  return (
    <div className="soz-taqsim" role="region" aria-label={t('Filialga biriktirilmaganlar')}>
      <h4 className="r2-kichik-sarlavha">{t('Filialga biriktirilmaganlar')}</h4>
      <p className="soz-izoh">{t("Bularni sotuvchilar ko'rmaydi — har birini o'z filialiga biriktiring. Libos biriktirilsa, uning zakazi ham o'sha filialga o'tadi.")}</p>
      {xabar.matn && <p className={`amal-xabar${xabar.turi === 'xato' ? ' xato' : ''}`} role="status">{xabar.matn}</p>}
      {guruhlar.map(([turi, nomi, royxat, matn, izoh]) => (
        <TaqsimGuruhi key={turi} nomi={nomi} royxat={royxat} matn={matn} izoh={izoh} filiallar={d.filiallar}
          onBiriktir={(idlar, filial) => biriktir(turi, idlar, filial)} />
      ))}
      {d.xodimlar.length > 0 && (
        <p className="soz-izoh">{t("Filiali tanlanmagan xodimlar: {ismlar}. Ularning filialini «Xodimlar» bo'limida tanlang.",
          { ismlar: d.xodimlar.map((x) => x.ism).join(', ') })}</p>
      )}
    </div>
  )
}

function TaqsimGuruhi({ nomi, royxat, matn, izoh, filiallar, onBiriktir }) {
  const [tanlangan, setTanlangan] = useState(() => new Set())
  const [filial, setFilial] = useState('')
  const [band, setBand] = useState(false)
  const hammasi = tanlangan.size === royxat.length
  const almash = (id) => setTanlangan((s) => { const y = new Set(s); if (y.has(id)) y.delete(id); else y.add(id); return y })
  return (
    <fieldset className="soz-taqsim-guruh">
      <legend>{nomi} <span className="tab-son">{royxat.length}</span></legend>
      <label className="soz-taqsim-q"><input type="checkbox" checked={hammasi}
        onChange={() => setTanlangan(hammasi ? new Set() : new Set(royxat.map((x) => x.id)))} />{t('Hammasini belgilash')}</label>
      <div className="soz-taqsim-royxat">
        {royxat.map((x) => (
          <label key={x.id} className="soz-taqsim-q"><input type="checkbox" checked={tanlangan.has(x.id)} onChange={() => almash(x.id)} />{matn(x)}</label>
        ))}
      </div>
      {izoh && <p className="soz-izoh">{izoh}</p>}
      <div className="soz-tugmalar">
        <select className="soz-tanlov" value={filial} aria-label={t('Qaysi filialga')} onChange={(e) => setFilial(e.target.value)}>
          <option value="">{t('Filialni tanlang')}</option>
          {filiallar.map((f) => <option key={f.id} value={f.id}>{f.nomi}</option>)}
        </select>
        <button type="button" className="kichik" disabled={!filial || !tanlangan.size || band}
          onClick={async () => { setBand(true); await onBiriktir([...tanlangan], filial); setTanlangan(new Set()); setBand(false) }}>
          {tanlangan.size ? t('Biriktirish ({n})', { n: tanlangan.size }) : t('Biriktirish')}</button>
      </div>
    </fieldset>
  )
}

function FilialQator({ f, qurilma, onFaol, onSaqla }) {
  const [tahrir, setTahrir] = useState(false)
  return (
    <div className={`tasdiq soz-filial${f.faol ? '' : ' bajarilgan'}`}>
      <div className="soz-qator">
        <span className="soz-matn"><b>{f.nomi}</b>
          <small>{[f.manzil, f.login ? t('login: {l}', { l: f.login }) : '', qurilma ? tn(qurilma, '{n} qurilma') : ''].filter(Boolean).join(' · ') || t('manzil kiritilmagan')}</small>
        </span>
        <span className="soz-ong">
          <Yorliq tur={f.faol ? 'yashil' : 'yopiq'}>{f.faol ? t('Faol') : t('Nofaol')}</Yorliq>
          <button type="button" className="havola" aria-expanded={tahrir} onClick={() => setTahrir(!tahrir)}>{t('Tahrirlash')}</button>
        </span>
      </div>
      {tahrir && <FilialTahrir f={f} onFaol={onFaol} onSaqla={(b) => onSaqla(b).then((ok) => ok && setTahrir(false))} />}
    </div>
  )
}

function FilialTahrir({ f, onSaqla, onFaol }) {
  const [nomi, setNomi] = useState(f.nomi)
  const [manzil, setManzil] = useState(f.manzil || '')
  return (
    <div className="stack soz-tahrir">
      <label>{t('Nomi')}<input value={nomi} maxLength={100} onChange={(e) => setNomi(e.target.value)} /></label>
      <label>{t('Manzil')}<input value={manzil} maxLength={300} onChange={(e) => setManzil(e.target.value)} /></label>
      <div className="soz-tugmalar">
        <button type="button" className="kichik" disabled={!nomi.trim() || (nomi.trim() === f.nomi && manzil === (f.manzil || ''))}
          onClick={() => onSaqla({ nomi: nomi.trim(), manzil })}>{t('Saqlash')}</button>
        <button type="button" className="ikkinchi kichik" onClick={onFaol}>{f.faol ? t('Nofaol qilish') : t('Faollashtirish')}</button>
      </div>
    </div>
  )
}

// Xodim qatori (kanvas jadvali): ism va telefon, rol, PIN, Telegram; «···» — tahrirlash menyusi qator ostida ochiladi
function Xodim({ x, men, filiallar, onOzgartir }) {
  const [ochiq, setOchiq] = useState(false)
  const [yangiRol, setYangiRol] = useState(null)
  const [pin, setPin] = useState('')
  const [ism, setIsm] = useState(x.ism)
  const [telefon, setTelefon] = useState(x.telefon || '')
  const rolNomi = ROLLAR.find(([k]) => k === x.rol)?.[1]
  // Filial — faqat salonda filial bo'lsa. Sotuvchi va kassir faqat o'z filialida ishlaydi; rahbar — hamma filialda
  const filialBor = filiallar.some((f) => f.faol) || x.filial != null
  const filialNomi = !filialBor ? null : x.rol === 'rahbar' ? t('barcha filiallar')
    : (filiallar.find((f) => f.id === x.filial)?.nomi || t('filial tanlanmagan'))
  return (
    <div className={`soz-xodim${x.faol ? '' : ' nofaol'}`}>
      <div className="soz-xq">
        <span className="soz-xodim-ism">
          <i className="soz-avatar" aria-hidden="true">{boshHarf(x.ism)}</i>
          <span className="soz-matn"><b className="xodim-ism">{x.ism}</b>
            <small>{[x.telefon, filialNomi, men && t('siz'), !x.faol && t('nofaol')].filter(Boolean).join(' · ') || '—'}</small></span>
        </span>
        <span><Yorliq tur={x.rol === 'rahbar' ? 'tilla' : 'yopiq'}>{rolNomi}</Yorliq></span>
        <span className="soz-mute">{x.bloklangan ? <Yorliq tur="qizil">{t('bloklangan')}</Yorliq> : t("o'rnatilgan")}</span>
        <span>{x.telegram_ulangan ? <Yorliq tur="yashil">{t('ulangan')}</Yorliq> : (
          <button type="button" className="soz-holat ogoh" title={t('Xodim menyusida «Telegram» → «Kod olish»')} onClick={() => setOchiq(true)}>{t('ulanmagan · ulash')}</button>
        )}</span>
        <button type="button" className="soz-uch-nuqta" aria-label={t('Xodim menyusi')} aria-expanded={ochiq} onClick={() => setOchiq(!ochiq)}>
          <NavIkona nom="koproq" className="tugma-ikon" />
        </button>
      </div>
      {ochiq && (
        <div className="xodim-menyu stack soz-tahrir">
          <XodimTelegram x={x} />
          <label>{t('Ism')}<input value={ism} maxLength={200} aria-label={t('Ism')} onChange={(e) => setIsm(e.target.value)} /></label>
          <label>{t('Telefon')}<input value={telefon} maxLength={20} inputMode="tel" aria-label={t('Telefon')} onChange={(e) => setTelefon(e.target.value)} /></label>
          <button className="ikkinchi" disabled={!ism.trim() || (ism.trim() === x.ism && telefon === (x.telefon || ''))}
            onClick={() => onOzgartir({ ism: ism.trim(), telefon }, t("Xodim ma'lumoti saqlandi."))}>{t('Ism / telefonni saqlash')}</button>
          <label>{t('Yangi PIN (4–6 raqam)')}
            <input type="password" inputMode="numeric" maxLength={6} value={pin} onChange={(e) => setPin(e.target.value)} />
          </label>
          <button className="ikkinchi" disabled={!/^\d{4,6}$/.test(pin)}
            onClick={() => onOzgartir({ pin }, t('PIN tiklandi.')).then((ok) => ok && setPin(''))}>{t('PIN ni tiklash')}</button>
          <label>{t('Rol')}
            <select value={x.rol} onChange={(e) => e.target.value !== x.rol && setYangiRol(e.target.value)}>
              {ROLLAR.map(([k, nom]) => <option key={k} value={k}>{nom}</option>)}
            </select>
          </label>
          {filialBor && x.rol !== 'rahbar' && (
            <label>{t('Filial')}
              <select value={x.filial ?? ''} onChange={(e) => e.target.value && onOzgartir({ filial: Number(e.target.value) }, t("Xodim filiali o'zgartirildi."))}>
                {x.filial == null && <option value="" disabled>{t('Filialni tanlang')}</option>}
                {filiallar.filter((f) => f.faol || f.id === x.filial).map((f) => (
                  <option key={f.id} value={f.id}>{f.nomi}{f.faol ? '' : ` (${t('nofaol')})`}</option>
                ))}
              </select>
              <small className="soz-izoh">{t('Kirish ekranida shu filial planshetida birinchi chiqadi; boshqa filialda ham kira oladi.')}</small>
            </label>
          )}
          {yangiRol && (
            <Tasdiq sarlavha={`${x.ism} — ${ROLLAR.find(([k]) => k === yangiRol)[1]}?`} tugma={t("Ha, rolni o'zgartirish")}
              xavfli={yangiRol === 'rahbar'}
              matn={t("{ism} {rol} bo'ladi: {izoh}.", { ism: x.ism, rol: ROLLAR.find(([k]) => k === yangiRol)[1].toLowerCase(), izoh: ROL_IZOH[yangiRol] })}
              onYop={() => setYangiRol(null)}
              onTasdiq={() => { const rol = yangiRol; setYangiRol(null); onOzgartir({ rol }, t("Rol o'zgartirildi.")) }} />
          )}
          <button className="ikkinchi" onClick={() => onOzgartir({ faol: !x.faol }, x.faol ? t('Xodim nofaol qilindi.') : t('Xodim faollashtirildi.'))}>
            {x.faol ? t('Nofaol qilish') : t('Faollashtirish')}
          </button>
        </div>
      )}
    </div>
  )
}

function XodimTelegram({ x }) {
  const [ulash, setUlash] = useState(null)
  const [ulangan, setUlangan] = useState(x.telegram_ulangan)

  // Boshqa joyda yangilansa (masalan, ro'yxat qayta yuklansa) holatni moslab turadi
  useEffect(() => { if (x.telegram_ulangan) { setUlangan(true); setUlash(null) } }, [x.telegram_ulangan])

  // Kod ko'rsatilganda xodim ulanganini kuzatib turadi (TelegramBlok bilan bir xil usul)
  useEffect(() => {
    if (!ulash || ulangan) return undefined
    const taymer = setInterval(async () => {
      const roy = await xodimlarBoshqaruv().catch(() => null)
      if (roy?.find((v) => v.id === x.id)?.telegram_ulangan) { setUlangan(true); setUlash(null) }
    }, 3000)
    return () => clearInterval(taymer)
  }, [ulash, ulangan, x.id])

  return (
    <details className="amal telegram">
      <summary>Telegram · {ulangan ? t('ulangan') : t('ulanmagan')}</summary>
      <div className="stack">
        {ulangan ? (
          <p className="malumot">{t('Bu xodim Telegramga ulangan — yangi bron, eslatma va ogohlantirishlar uning akkauntiga boradi.')}</p>
        ) : (
          <>
            <p>{t('Telegram nima uchun kerak: bot bu xodimga yangi bron, eslatma va ogohlantirishlarni yuboradi. Ulanmasa, xodim bu xabarlarni olmaydi.')}</p>
            {ulash ? (
              <>
                <p>{t('Telegramda botni oching')}{ulash.bot ? <> (<b>@{ulash.bot}</b>)</> : ''} {t('va shu xabarni yuboring:')}</p>
                <p className="kod">/start {ulash.kod}</p>
                {ulash.havola && <a className="tugma-havola" href={ulash.havola} target="_blank" rel="noreferrer">{t('Botni ochish')}</a>}
                <p className="malumot">{t("Kod 5 daqiqa amal qiladi. Xodim ulangach bu oyna o'zi yangilanadi.")}</p>
              </>
            ) : (
              <button className="ikkinchi" onClick={async () => setUlash(await xodimTelegramUlash(x.id))}>{t('Kod olish')}</button>
            )}
          </>
        )}
      </div>
    </details>
  )
}

function XodimForma({ filiallar, onYuborish }) {
  const [band, ishla] = useBand()  // (612) ikki bosish ikkinchi xodimni yozmasin
  const [f, setF] = useState({ rol: 'sotuvchi' })
  const faollar = filiallar.filter((v) => v.faol)
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })
  // filialli salonda sotuvchi va kassir filialsiz qo'shilmaydi (har kim faqat o'z filialida ishlaydi)
  const filialKerak = faollar.length > 0 && f.rol !== 'rahbar'
  const yetishmaydi = [!f.ism?.trim() && t('Ism'), !/^\d{4,6}$/.test(f.pin || '') && t('PIN (4–6 raqam)'), filialKerak && !f.filial && t('Filial')].filter(Boolean)
  return (
    <div className="stack">
        <label>{t('Ism *')}<input value={f.ism || ''} onChange={set('ism')} /></label>
        <label>{t('Telefon')}<input inputMode="tel" value={f.telefon || ''} placeholder={t('masalan: +998 90 123 45 67')} onChange={set('telefon')} /></label>
        <label>{t('Rol')}
          <select value={f.rol} onChange={set('rol')}>
            {ROLLAR.map(([k, nom]) => <option key={k} value={k}>{nom}</option>)}
          </select>
        </label>
        {filialKerak && (
          <label>{t('Filial *')}
            <select value={f.filial || ''} onChange={set('filial')}>
              <option value="" disabled>{t('Filialni tanlang')}</option>
              {faollar.map((v) => <option key={v.id} value={v.id}>{v.nomi}</option>)}
            </select>
          </label>
        )}
        <label>{t('PIN (4–6 raqam) *')}
          <input type="password" inputMode="numeric" maxLength={6} value={f.pin || ''} onChange={set('pin')} />
        </label>
        <button disabled={yetishmaydi.length > 0 || band}
          onClick={() => ishla(() => onYuborish({ ism: f.ism, telefon: f.telefon || '', rol: f.rol, pin: f.pin, filial: filialKerak && f.filial ? Number(f.filial) : null })
            .then((ok) => ok && setF({ rol: 'sotuvchi' })))}>
          {band ? t('Saqlanmoqda…') : t("Qo'shish")}
        </button>
        {yetishmaydi.length > 0 && (
          <p className="malumot r2-sabab">{t("To'ldiring")}: {yetishmaydi.join(', ')}</p>
        )}
    </div>
  )
}
