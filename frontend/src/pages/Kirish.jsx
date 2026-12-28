import { useEffect, useRef, useState } from 'react'
import Logo from '../components/Logo'
import OrnatishKarta from '../components/OrnatishKarta'
import NavIkona from '../components/NavIkona'
import { pinLogin, qurilmaBrend, qurilmaPinTasdiq, qurilmaTasdiqHolati, salonLogin, saqlangan, tarmoqXatosi, xodimlar } from '../api'
import { brendQoy } from '../brend'
import { belgili, t, TIL, tn, ilovaTili } from '../lugat'
import { AKADEMIYA } from '../akademiya/host'

const QAYTA_URINISH = 15 * 1000         // holat olinmasa shuncha vaqtdan keyin qayta so'raladi
const HAVOLA_ZAXIRA = 2.5 * 60 * 1000   // server havolani tugashiga 2 daqiqa qolganda almashtiradi — biroz oldinroq so'raymiz
const INTERNET_YOQ = () => t("Internet yo'q. Kirish uchun aloqa kerak.")

// FT-22.2: yangi qurilma ruxsat kutadi. Rahbar Telegramdagi havolani bosib (yoki QR ni telefonida skanerlab)
// botda «Ha, bu men» desa, qurilma o'zi ochiladi. Telegramdan foydalana olmaydigan rahbar shu yerda PIN bilan tasdiqlaydi.
function QurilmaKutish({ setXato, onTasdiqlandi, onBekor }) {
  const [holat, setHolat] = useState(null)
  const [qr, setQr] = useState('')
  const [rahbar, setRahbar] = useState(null)
  const [pin, setPin] = useState('')

  useEffect(() => {
    let tirik = true
    let taymer
    const ol = () => {
      clearTimeout(taymer)
      qurilmaTasdiqHolati().then(async (d) => {
        if (!tirik) return
        if (d.tasdiqlangan) return onTasdiqlandi()
        setHolat(d)
        // Havola muddati tugashidan oldin yangisini so'raymiz (server o'sha havolani qaytaradi, eskisi buzilmaydi)
        if (d.tg_tugaydi) taymer = setTimeout(ol, Math.max(QAYTA_URINISH, new Date(d.tg_tugaydi) - Date.now() - HAVOLA_ZAXIRA))
        if (!d.tg_havola) return setQr('')
        try {
          const { default: QRCode } = await import('qrcode')  // faqat shu ekranda kerak — umumiy yuklamaga qo'shilmaydi
          const rasm = await QRCode.toDataURL(d.tg_havola, { margin: 1, width: 220 })
          if (tirik) setQr(rasm)
        } catch { if (tirik) setQr('') }
      }).catch((e) => {
        if (!tirik) return
        if (e.response?.status === 401) return onBekor()  // qurilma rad etilgan — salon logini sahifasiga
        taymer = setTimeout(ol, QAYTA_URINISH)
      })
    }
    // Uxlagan planshetda taymerlar to'xtaydi: ekran yonganda eskirgan QR o'rniga yangisini olamiz
    const korindi = () => { if (document.visibilityState === 'visible') ol() }
    ol()
    document.addEventListener('visibilitychange', korindi)
    return () => { tirik = false; clearTimeout(taymer); document.removeEventListener('visibilitychange', korindi) }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const ketmoqda = useRef(false)  // javob kelguncha qayta bosish ikkinchi PIN urinishini sanatmasin
  const pinBilan = async (e) => {
    e.preventDefault()
    if (ketmoqda.current) return
    ketmoqda.current = true
    setXato('')
    try {
      await qurilmaPinTasdiq(rahbar.id, pin)
      onTasdiqlandi()
    } catch (err) {
      if (tarmoqXatosi(err)) return setXato(INTERNET_YOQ())
      setPin('')
      const s = err.response.status
      if (s === 401) return onBekor()  // qurilma shu orada rad etilgan
      // 404: rahbar shu orada Telegram uladi yoki o'chirildi; 403: PIN bloki, sutkalik chegara yoki «faqat ko'rish»
      if (s === 404) { setRahbar(null); return setXato(err.response.data?.detail || t('Rahbar topilmadi.')) }
      if (s === 400) return setXato(t("PIN noto'g'ri."))
      setXato(err.response.data?.detail || t("Ruxsat berib bo'lmadi. Birozdan keyin urinib ko'ring."))
    } finally {
      ketmoqda.current = false
    }
  }

  if (rahbar) {
    return (
      <form onSubmit={pinBilan}>
        <p className="kirish-sarlavha">{belgili(t('*{ism},* qurilmaga ruxsat bering', { ism: rahbar.ism }), 'em')}</p>
        <label>{t('Shaxsiy PIN kodingiz')}
          <input type="password" inputMode="numeric" maxLength={6} value={pin} onChange={(e) => setPin(e.target.value)} autoFocus />
        </label>
        <button type="submit" disabled={pin.length < 4}>{t('Ruxsat berish')}</button>
        <button type="button" className="havola-tugma kirish-chiqish" onClick={() => { setRahbar(null); setPin('') }}>‹ {t('Orqaga')}</button>
      </form>
    )
  }

  return (
    <div className="xodimlar qurilma-kutish">
      <p className="kirish-sarlavha">{belgili(t('Qurilma *ruxsat kutmoqda*'), 'em')}</p>
      {!holat ? (
        <p className="malumot">{t('Yuklanmoqda…')}</p>
      ) : holat.tg_havola ? (
        <>
          <p className="malumot">{t("Rahbar Telegram orqali ruxsat beradi. Bu rahbarning telefoni bo'lsa — tugmani bosing, planshet yoki kompyuter bo'lsa — QR kodni rahbar telefonida skanerlang. Botda «Ha, bu men» ni bosing.")}</p>
          <a className="tugma-havola" href={holat.tg_havola} target="_blank" rel="noopener noreferrer">{t('Telegram orqali tasdiqlash')}</a>
          {qr && <img className="qurilma-qr" src={qr} alt={t('Telegram tasdiq havolasi QR kodi')} width="220" height="220" />}
        </>
      ) : (
        <p className="malumot">{t("Rahbar o'z qurilmasida «Sozlama → Qurilmalar va salon paroli» bo'limida ruxsat berishi kerak.")}</p>
      )}
      {holat?.rahbarlar?.length > 0 && (
        <>
          <p className="malumot">{t('Siz rahbarmisiz? Shu yerda PIN kodingiz bilan ruxsat bering:')}</p>
          <div className="xodim-kartalar" data-guruh={profilGuruhi(holat.rahbarlar.length)} data-yakka={holat.rahbarlar.length === 1 || undefined}>
            {holat.rahbarlar.map((x) => (
              <XodimKarta key={x.id} x={x} onClick={() => setRahbar(x)} />
            ))}
          </div>
        </>
      )}
      <p className="malumot">{t("Ruxsat berilgach sahifa o'zi ochiladi.")}</p>
      <button type="button" className="havola-tugma kirish-chiqish" onClick={onBekor}>{t('Bekor qilish')}</button>
    </div>
  )
}

// FT-1.1: avval salon logini (qurilmada bir marta), keyin xodim ismi va shaxsiy PIN.
export default function Kirish({ onKirdi }) {
  const [qurilma, setQurilma] = useState(saqlangan.qurilma())
  const [xato, setXato] = useState('')

  return (
    <main className="kirish">
      <div className="kirish-panel">
        <Logo className="kirish-logo" />
        {xato && <p className="xato" role="alert">{xato}</p>}
        {qurilma ? (
          <XodimTanlash setXato={setXato} onKirdi={onKirdi}
            onQurilmaOchirildi={() => { saqlangan.qurilmaOchir(); if (!AKADEMIYA) brendQoy(null); setQurilma(null) }} />
        ) : (
          <SalonKirish setXato={setXato} onTayyor={(token) => { saqlangan.qurilmaSaqla(token); setQurilma(token) }} />
        )}
      </div>
    </main>
  )
}

function SalonKirish({ setXato, onTayyor }) {
  const [login, setLogin] = useState('')
  const [parol, setParol] = useState('')

  // javob kelguncha qayta bosilsa ikkinchi so'rov ketmasin: ikkita qurilma yozilardi (ikkinchisi rahbar ruxsatini
  // kutib qolardi) yoki xato parol ikki marta sanalardi
  const ketmoqda = useRef(false)
  const yuborish = async (e) => {
    e.preventDefault()
    if (ketmoqda.current) return
    ketmoqda.current = true
    setXato('')
    try {
      const r = await salonLogin(login, parol)
      onTayyor(r.qurilma_token)
    } catch (err) {
      if (tarmoqXatosi(err)) return setXato(INTERNET_YOQ())
      // 403: parol ko'p marta xato kiritilgan — to'g'ri parol ham vaqtincha o'tmaydi
      setXato(err.response.status === 403 ? err.response.data?.detail || t("Keyinroq urinib ko'ring.") : t("Login yoki parol noto'g'ri."))
    } finally {
      ketmoqda.current = false
    }
  }

  return (
    <form onSubmit={yuborish}>
      <p className="kirish-sarlavha">{belgili(t('Salonga *kirish*'), 'em')}</p>
      <label>{t('Salon logini')}<input value={login} onChange={(e) => setLogin(e.target.value)} autoFocus
          autoCapitalize="none" autoCorrect="off" spellCheck={false} autoComplete="username" /></label>
      <label>{t('Parol')}<input type="password" value={parol} onChange={(e) => setParol(e.target.value)} /></label>
      <button type="submit">{t('Davom etish')}</button>
    </form>
  )
}

function XodimTanlash({ setXato, onKirdi, onQurilmaOchirildi }) {
  const [royxat, setRoyxat] = useState([])
  const [tanlangan, setTanlangan] = useState(null)
  const [pin, setPin] = useState('')
  const [kutilmoqda, setKutilmoqda] = useState(false)
  const [kodKerak, setKodKerak] = useState(false)
  const [tgKod, setTgKod] = useState('')
  const kutishRef = useRef(false)
  kutishRef.current = kutilmoqda

  // Faqat server «qurilma ishonchli emas» desa qurilma unutiladi; internet uzilganda emas.
  const yukla = () => xodimlar().then((r) => {
    setRoyxat(r); setKutilmoqda(false); setXato('')
    // salon brendi (premium: logo va dastur nomi) — kirish oynasi va o'rnatiladigan dastur shunga moslanadi
    if (!AKADEMIYA) qurilmaBrend().then(brendQoy).catch(() => {})
  })
    .catch((e) => {
      if (tarmoqXatosi(e)) return setXato(INTERNET_YOQ())
      // FT-22.2: yangi qurilma rahbar ruxsatini kutadi; token saqlanadi va holat tekshirib turiladi
      if (e.response?.data?.kod === 'qurilma_kutilmoqda') return setKutilmoqda(true)
      return onQurilmaOchirildi()
    })
  useEffect(() => {
    yukla()
    const taymer = setInterval(() => { if (kutishRef.current) yukla() }, 5000)
    return () => clearInterval(taymer)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const kirdi = (r) => {
    saqlangan.tokenSaqla(r.token)
    saqlangan.xodimSaqla(r.xodim)
    // xodimning tili (tanlamagan bo'lsa — qurilma tili) ekrandagidan boshqa — ilova shu tilda qayta yuklanadi (kirgan holat
    // saqlanadi). Faqat tanlangan tilga qaralsa, ruscha xodim chiqib, tili tanlanmagan xodim kirganda ilova ruscha qolardi
    // (F5 dan keyin esa o'zbekchaga o'tardi). Academy ichidagi ilova hozircha faqat o'zbekcha — u yerda qayta yuklanmaydi
    if (!AKADEMIYA && ilovaTili() !== TIL) { window.location.reload(); return }
    onKirdi(r.xodim)
  }
  // so'rov ketayotganda «Kirish» yana bosilsa — ikkinchi so'rov yuborilmaydi (xato PIN 5 tadan ikki urinishni yeb qo'yardi)
  const ketmoqda = useRef(false)
  const yuborish = async (e, pinQiymat = pin) => {
    e?.preventDefault()
    if (ketmoqda.current) return
    ketmoqda.current = true
    setXato('')
    try {
      const r = await pinLogin(tanlangan.id, pinQiymat, kodKerak ? tgKod : undefined)
      if (r.telegram_kod_kerak) { setKodKerak(true); return }
      kirdi(r)
    } catch (err) {
      if (tarmoqXatosi(err)) return setXato(INTERNET_YOQ())
      if (kodKerak) { setTgKod(''); return setXato(err.response?.data?.detail || t("Telegram kod noto'g'ri.")) }
      setPin('')
      if (err.response?.status === 503) return setXato(err.response.data.detail)
      setXato(err.response?.status === 403
        ? t("PIN ko'p marta xato kiritildi. 15 daqiqadan keyin urinib ko'ring.")
        : t("PIN noto'g'ri."))
    } finally {
      ketmoqda.current = false
    }
  }

  // Telegramda «Ruxsat berish» bosilishini kutish: har 2,5 soniyada so'raladi, bosilgach o'zi kiradi.
  // So'rov 5 daqiqa amal qiladi — keyin PIN qayta so'raladi.
  useEffect(() => {
    if (!kodKerak) return undefined
    let tugadi = false
    const boshi = Date.now()
    const taymer = setInterval(async () => {
      if (Date.now() - boshi > 5 * 60 * 1000) {
        clearInterval(taymer); setKodKerak(false); setPin(''); setTgKod('')
        return setXato(t("Telegram so'rovi muddati o'tdi. PIN kodni qayta kiriting."))
      }
      try {
        const r = await pinLogin(tanlangan.id, pin, undefined, true)
        if (!tugadi && r.token) { clearInterval(taymer); kirdi(r) }
      } catch { /* tarmoq uzilishi — keyingi urinishda */ }
    }, 2500)
    return () => { tugadi = true; clearInterval(taymer) }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [kodKerak])

  // PIN klaviaturasi: 6 raqam terilganda o'zi yuboriladi; 4–5 raqamli PIN uchun «Kirish» tugmasi.
  const raqam = (d) => {
    if (kodKerak || pin.length >= 6) return
    const r = pin + d
    setPin(r)
    if (r.length === 6) yuborish(null, r)
  }
  const ochir = () => { if (!kodKerak) setPin(pin.slice(0, -1)) }
  const orqaga = () => { setTanlangan(null); setPin(''); setKodKerak(false); setTgKod('') }

  // Kompyuter klaviaturasi ham ishlaydi (matn maydonida yozilayotganda bo'lmasa)
  const amallar = useRef(null)
  amallar.current = { raqam, ochir, yubor: () => { if (pin.length >= 4) yuborish(null, pin) }, orqaga }
  useEffect(() => {
    if (!tanlangan) return undefined
    const h = (e) => {
      if (e.target.tagName === 'INPUT') return
      if (/^[0-9]$/.test(e.key)) amallar.current.raqam(e.key)
      else if (e.key === 'Backspace') amallar.current.ochir()
      else if (e.key === 'Enter') { e.preventDefault(); amallar.current.yubor() }
      else if (e.key === 'Escape') amallar.current.orqaga()
    }
    window.addEventListener('keydown', h)
    return () => window.removeEventListener('keydown', h)
  }, [tanlangan])

  if (kutilmoqda) return <QurilmaKutish setXato={setXato} onTasdiqlandi={yukla} onBekor={onQurilmaOchirildi} />


  if (!tanlangan) {
    // Backend faqat shu qurilmada kira oladiganlarni beradi: shu filial xodimlari, filialsizlar va rahbar
    // (boshqa filial sotuvchi/kassiri bu qurilmada ishlamaydi — egasi, 2026-12-21)
    const korinadi = royxat
    return (
      <div className="xodimlar">
        <p className="kirish-sarlavha">{belgili(t('Kim *kirmoqda?*'), 'em')}</p>
        <div className="xodim-kartalar" data-guruh={profilGuruhi(korinadi.length)} data-yakka={korinadi.length === 1 || undefined}>
          {korinadi.map((x) => (
            <XodimKarta key={x.id} x={x} onClick={() => setTanlangan(x)} />
          ))}
        </div>
        {!AKADEMIYA && <OrnatishKarta />}
        <button type="button" className="havola-tugma kirish-chiqish" onClick={onQurilmaOchirildi}>
          <NavIkona nom="chiqish" className="kirish-chiqish-ikon" />{t('Hisobdan chiqish')}
        </button>
      </div>
    )
  }
  // Rahbar kirishi: kod terish o'rniga Telegramdagi «Ruxsat berish» tugmasi; kod — zaxira
  if (kodKerak) {
    return (
      <div className="pin-forma tg-kutish">
        {tanlangan.rasm && <img className="pin-foto" src={tanlangan.rasm} alt="" />}
        <p className="kirish-sarlavha">{belgili(t('*{ism},* Telegramda ruxsat bering', { ism: tanlangan.ism }), 'em')}</p>
        <p className="malumot">{belgili(t("Telegramga so'rov yuborildi. Undagi *«✅ Ruxsat berish»* tugmasini bosing — ilova o'zi kiradi."), 'b')}</p>
        <p className="tg-kutish-holat" role="status"><i aria-hidden="true" />{t('Ruxsat kutilmoqda…')}</p>
        <details className="tg-kod">
          <summary>{t("Kodni qo'lda kiritish")}</summary>
          <form onSubmit={yuborish} className="tg-kod-forma">
            <label>{t('Xabardagi 6 raqamli kod')}
              <input inputMode="numeric" autoComplete="one-time-code" maxLength={6} value={tgKod}
                onChange={(e) => setTgKod(e.target.value.replace(/\D/g, ''))} />
            </label>
            <button type="submit" disabled={tgKod.length < 6}>{t('Kirish')}</button>
          </form>
        </details>
        <button type="button" className="havola-tugma kirish-chiqish" onClick={orqaga}>{t('Orqaga')}</button>
      </div>
    )
  }
  return (
    <form onSubmit={yuborish} className="pin-forma">
      {tanlangan.rasm && <img className="pin-foto" src={tanlangan.rasm} alt="" />}
      <p className="kirish-sarlavha">{belgili(t('*{ism},* PIN kodingizni kiriting', { ism: tanlangan.ism }), 'em')}</p>
      <div className="pin-nuqtalar" role="img" aria-label={tn(pin.length, '{n} ta raqam kiritildi')}>
        {Array.from({ length: 6 }).map((_, i) => <i key={i} className={i < pin.length ? 'to-liq' : ''} />)}
      </div>
      <div className="pin-klaviatura">
        {['1', '2', '3', '4', '5', '6', '7', '8', '9'].map((d) => (
          <button key={d} type="button" className="ikkinchi pin-tugma" onClick={() => raqam(d)}>{d}</button>
        ))}
        <button type="button" className="ikkinchi pin-tugma" aria-label={t('Orqaga')} onClick={orqaga}>‹</button>
        <button type="button" className="ikkinchi pin-tugma" onClick={() => raqam('0')}>0</button>
        <button type="button" className="ikkinchi pin-tugma" aria-label={t("Oxirgi raqamni o'chirish")} onClick={ochir}>⌫</button>
      </div>
      <button type="submit" disabled={pin.length < 4}>{t('Kirish')}</button>
    </form>
  )
}

// «Kim kirmoqda?» — profillar soniga qarab ustunlar (egasi yuborgan jadval, 2026-12-07; ichki.css dagi .xodim-kartalar):
// a: 1–2, b: 3–4, c: 5–6, d: 7–12, e: 13 va undan ko'p (ro'yxat o'z ichida aylanadi)
const profilGuruhi = (n) => (n <= 2 ? 'a' : n <= 4 ? 'b' : n <= 6 ? 'c' : n <= 12 ? 'd' : 'e')
const rolNomi = (rol) => (rol === 'rahbar' ? t('Rahbar') : rol === 'kassir' ? t('Kassir') : t('Sotuvchi'))

// Profil: katta doira rasm (bo'lmasa — ismning bosh harfi), ostida ism va lavozim — kartasiz, Netflix'dagidek
function XodimKarta({ x, onClick }) {
  return (
    <button type="button" className={`xodim-karta${x.rasm ? ' rasmli' : ''}`} onClick={onClick}>
      {x.rasm
        ? <img className="xodim-harf xodim-foto" src={x.rasm} alt="" />
        : <span className="xodim-harf" aria-hidden="true">{(x.ism || '?').trim().charAt(0).toUpperCase()}</span>}
      <span className="xodim-karta-ism">{x.ism}</span>
      {x.rol && <small className="xodim-karta-rol">{rolNomi(x.rol)}</small>}
    </button>
  )
}
