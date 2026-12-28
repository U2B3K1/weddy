import { useCallback, useEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import NavIkona from './NavIkona'
import { QurilmaFilialiBolimi } from './FilialTanlov'
import { akademiyaHavola, meTil, smenaHolati, som, xatoMatni, yordamHavola } from '../api'
import { AKADEMIYA } from '../akademiya/host'
import { belgili, t, TIL, TILLAR, xodimTiliniAlmashtir } from '../lugat'

// Xodim menyusi: belgi (profil rasmi yoki ismning bosh harfi) bosilsa — salon nomi, profil rasmi va «Ilovadan chiqish».
// Kompyuterda yuqori panelda ism va rol bilan; telefonda (`ixcham`) shapkada faqat doira belgi.
// `onKassa` (ixtiyoriy) — smenada naqd bilan chiqmoqchi bo'lganda «Kassaga o'tish» tugmasi shu bo'limni ochadi.
// `yon` — chap panel pastida faqat «Chiqish» tugmasi (smena ogohlantirishi bilan); xodim belgisi va menyusi yuqori panelda.
// `panel` — planshetda (700–1199) chap panel pastida: belgi va ism, nav tugmalaridek (egasi, 2026-12-03: «Adminni chap panel
//   pastiga tushir»); menyu panelning o'ng yonida, belgi bilan bir chiziqda ochiladi. Kompyuterda (≥1200) CSS yashiradi.
// `filialBolimi` — menyu tepasida «Shu qurilma filiali» (rahbar Dashboard'ida yuqori panelda bu tugma yo'q).
// `sahifa` — telefondagi «Profil» sahifasi (296): menyuning o'zi sahifa ko'rinishida — tepada profil kartasi, `children` —
//   «Bo'limlar» guruhi (pastki panelda yo'q bo'limlar), keyin «Ilova» guruhi (til, Akademiya, yordam), oxirida «Ilovadan chiqish».
//   `ism` — ko'rsatiladigan ism, `qoshimcha` — kartadagi qo'shimcha (filial tanlovi)
// `onIsm` (faqat rahbarga) — profil kartasida «Ismni o'zgartirish» (egasi, 2026-12-28); Promise, xato bo'lsa — matni bilan
export default function XodimMenyu({ xodim, rol, onChiqish, onRasm, onRasmOchir, onIsm, onKassa, ixcham = false, yon = false, panel = false,
  filialBolimi = false, onFilialOzgardi, sahifa = false, ism, qoshimcha, children }) {
  const [ochiq, setOchiq] = useState(false)
  const [rasmXato, setRasmXato] = useState('')
  const [yuklanmoqda, setYuklanmoqda] = useState(false)
  const [tekshirilmoqda, setTekshirilmoqda] = useState(false)
  const [ogoh, setOgoh] = useState(null)  // { naqd, yolgiz } — smenada pul bilan chiqmoqchi
  const ogohYop = useCallback(() => setOgoh(null), [])
  const [joyi, setJoyi] = useState(null)  // `panel`: menyu o'rni — { left, bottom } (ekranga nisbatan)
  const joy = useRef(null)
  const menyuRef = useRef(null)
  const ochilganEn = useRef(0)  // `panel`: menyu ochilgandagi ekran eni
  const fayl = useRef(null)
  useEffect(() => {
    if (!ochiq) return undefined
    // `panel` menyusi ilova ildiziga chiqariladi (chap panel o'z mazmunini qirqadi) — tashqi bosishda u ham «ichkari» hisoblanadi
    const yop = (e) => { if (!joy.current?.contains(e.target) && !menyuRef.current?.contains(e.target)) setOchiq(false) }
    const esc = (e) => { if (e.key === 'Escape') setOchiq(false) }
    // planshet burilsa (en o'zgaradi) — menyu eski joyida osilib qolmasin. Faqat balandlik o'zgarsa (Android Chrome manzil
    // qatori yashirinib-chiqadi, rasm tanlash oynasi) yopilmaydi: menyu pastga — panelga — bog'langan, joyi to'g'ri qoladi;
    // yopilsa ichidagi fayl maydoni ham yo'qolib, tanlangan rasm yuklanmay qolardi
    const yopOlcham = () => { if (window.innerWidth !== ochilganEn.current) setOchiq(false) }
    document.addEventListener('pointerdown', yop)
    document.addEventListener('keydown', esc)
    if (panel) window.addEventListener('resize', yopOlcham)
    return () => {
      document.removeEventListener('pointerdown', yop); document.removeEventListener('keydown', esc)
      window.removeEventListener('resize', yopOlcham)
    }
  }, [ochiq, panel])
  const almashtir = (e) => {
    if (panel && !ochiq) {
      // menyu chap panelning o'ng chetidan 10 px narida, pasti belgi pasti bilan bir chiziqda (yuqoriga ochiladi)
      const r = e.currentTarget.getBoundingClientRect()
      const chet = e.currentTarget.closest('.pastki')?.getBoundingClientRect().right ?? r.right
      setJoyi({ left: Math.round(chet + 10), bottom: Math.max(8, Math.round(window.innerHeight - r.bottom)) })
      ochilganEn.current = window.innerWidth
    }
    setOchiq(!ochiq)
  }

  const rasmTanla = async (e) => {
    const f = e.target.files?.[0]
    e.target.value = ''  // shu faylni qayta tanlasa ham ishlasin
    if (!f) return
    setRasmXato(''); setYuklanmoqda(true)
    try { await onRasm(f); setOchiq(false) } catch (err) { setRasmXato(err.message) } finally { setYuklanmoqda(false) }
  }
  // Smenada qo'lida naqd bilan ilovadan chiqsa — ogohlantirish: pul topshirilmasa hamkasbi smenani yopa olmaydi.
  // Tanaffusga chiqish odatiy hol — «Baribir chiqish» doim bor. Holatni bilib bo'lmasa (internet yo'q) — oddiy chiqish.
  const chiqishBos = async () => {
    setTekshirilmoqda(true)
    let s = null
    try { s = await smenaHolati() } catch { /* tarmoq — chiqishni to'xtatmaydi */ }
    setTekshirilmoqda(false); setOchiq(false)
    if (s?.ochiq && s.men_ishtirokchi && s.mening_hisobim > 0) setOgoh({ naqd: s.mening_hisobim, yolgiz: s.ishtirokchilar.length === 1 })
    else onChiqish()
  }
  // Akademiya yangi tabda ochiladi. Tab bosish paytida ochiladi (so'rovdan keyin ochilsa brauzer to'sib qo'yadi),
  // manzil esa havola kelgach beriladi; tab ochilmasa — shu tabning o'zida.
  const [akademiya, setAkademiya] = useState(false)
  const akademiyaOch = async () => {
    const tab = window.open('', '_blank')
    if (tab) tab.opener = null  // (566) ochilgan sahifa ilova tabini boshqa manzilga yo'naltira olmasin
    setAkademiya(true); setRasmXato('')
    try {
      const { havola } = await akademiyaHavola()
      if (tab) tab.location.href = havola
      else window.location.href = havola
      setOchiq(false)
    } catch (err) { tab?.close(); setRasmXato(xatoMatni(err)) } finally { setAkademiya(false) }
  }
  // Qo'llab-quvvatlash — Telegram botda platforma egasiga yozish (bot havolasi yangi tabda / Telegram ilovasida ochiladi).
  // Akademiya kabi: tab bosish paytida ochiladi, manzil havola kelgach beriladi; havola bo'lmasa — sababi menyuda.
  const [yordam, setYordam] = useState(false)
  const yordamOch = async () => {
    const tab = window.open('', '_blank')
    if (tab) tab.opener = null  // (566) ochilgan sahifa ilova tabini boshqa manzilga yo'naltira olmasin
    setYordam(true); setRasmXato('')
    try {
      const { havola, sabab } = await yordamHavola()
      if (!havola) { tab?.close(); setRasmXato(sabab); return }
      if (tab) tab.location.href = havola
      else window.location.href = havola
      setOchiq(false)
    } catch (err) { tab?.close(); setRasmXato(xatoMatni(err)) } finally { setYordam(false) }
  }
  // Ilova tili — har xodim o'zi tanlaydi (profilida saqlanadi, boshqa qurilmada ham shu til). Saqlangach sahifa qayta yuklanadi
  const [tilSaqlanmoqda, setTilSaqlanmoqda] = useState(false)
  const tilTanla = async (til) => {
    if (til === TIL) return
    setTilSaqlanmoqda(true); setRasmXato('')
    try { await meTil(til); xodimTiliniAlmashtir(til) } catch (err) { setRasmXato(xatoMatni(err)); setTilSaqlanmoqda(false) }
  }
  const harf = (xodim.ism || '?').trim().charAt(0).toUpperCase()

  const menyu = ochiq && (
    <div className={panel ? 'ustki-menyu panel-menyu' : 'ustki-menyu'} role="menu" ref={menyuRef}
      style={panel && joyi ? { left: joyi.left, bottom: joyi.bottom, '--past': `${joyi.bottom}px` } : undefined}>
      {/* (294) egasi, 2026-12-09: «professional UX dek emas» — tepada profil kartasi (rasm, ism, rol; rasm ustiga bosib almashtiriladi),
          keyin guruhlar ajratgich bilan: filial / til, Akademiya va yordam, oxirida — «Ilovadan chiqish» */}
      <div className="xm-profil">
        <button type="button" className="xm-rasm" disabled={yuklanmoqda} onClick={() => fayl.current?.click()}
          aria-label={xodim.rasm ? t('Profil rasmini almashtirish') : t('Profil rasmini yuklash')}
          title={xodim.rasm ? t('Profil rasmini almashtirish') : t('Profil rasmini yuklash')}>
          <XodimBelgi xodim={xodim} harf={harf} />
          <span className="xm-kamera" aria-hidden="true"><NavIkona nom="kamera" /></span>
        </button>
        <div className="xm-kim">
          <b>{xodim.ism}</b>
          {xodim.ism?.trim() !== rol && <small>{rol}</small>}
          <span className="xm-rasm-amallar">
            <button type="button" className="havola" disabled={yuklanmoqda} onClick={() => fayl.current?.click()}>
              {yuklanmoqda ? t('Yuklanmoqda…') : xodim.rasm ? t('Rasmni almashtirish') : t('Rasm yuklash')}
            </button>
            {xodim.rasm && !yuklanmoqda && (
              <button type="button" className="havola xm-ochir" aria-label={t('Rasmni olib tashlash')} title={t('Rasmni olib tashlash')}
                onClick={() => onRasmOchir().catch((err) => setRasmXato(err.message))}>
                <NavIkona nom="savat" />
              </button>
            )}
          </span>
          {onIsm && <IsmTahrir ism={xodim.ism} onSaqla={onIsm} />}
        </div>
      </div>
      <input ref={fayl} type="file" accept="image/jpeg,image/png,image/webp" hidden onChange={rasmTanla} />
      {filialBolimi && <QurilmaFilialiBolimi onOzgardi={() => { setOchiq(false); onFilialOzgardi?.() }} />}
      {/* til nomi o'z tilida yoziladi — boshqa tilni tanlagan odam ham o'z tilini taniydi. Academy ichidagi ilovada yo'q:
          u hozircha faqat o'zbekcha (docs/TIL_TZ.md, 6-bosqich) */}
      {!AKADEMIYA && <div className="menyu-til" role="group" aria-label={t('Ilova tili')}>
        <span>{t('Til')}</span>
        <span className="xm-segment">
          {Object.entries(TILLAR).map(([k, nom]) => (
            <button key={k} type="button" lang={k} aria-pressed={k === TIL} className={k === TIL ? 'faol' : undefined}
              disabled={tilSaqlanmoqda} onClick={() => tilTanla(k)}>{nom}</button>
          ))}
        </span>
      </div>}
      {rasmXato && <p className="xato ustki-menyu-xato" role="alert">{rasmXato}</p>}
      {!AKADEMIYA && <hr className="xm-ajratgich" />}
      {/* Akademiya — alohida manzilda (academy.libosa.uz), o'quv salonida; bir martalik havola bilan parolsiz ochiladi */}
      {!AKADEMIYA && (
        <button type="button" role="menuitem" disabled={akademiya} onClick={akademiyaOch}>
          <NavIkona nom="akademiya" className="tugma-ikon" />{akademiya ? t('Ochilmoqda…') : t('Akademiya')}
        </button>
      )}
      {/* savol yoki muammo — platforma egasiga Telegram bot orqali; javob ham botga keladi */}
      {!AKADEMIYA && (
        <button type="button" role="menuitem" disabled={yordam} onClick={yordamOch}>
          <NavIkona nom="yordam" className="tugma-ikon" />{yordam ? t('Ochilmoqda…') : t("Qo'llab-quvvatlash")}
        </button>
      )}
      <hr className="xm-ajratgich" />
      {/* xodim ilovadan chiqadi (PIN ekrani); salon logini qurilmada qoladi — keyingi xodim o'z PIN'i bilan kiradi.
          Smenadan chiqish bu emas — u Kassadagi «Pulni topshirib chiqish» */}
      <button type="button" role="menuitem" className="xm-chiqish" disabled={tekshirilmoqda} onClick={chiqishBos}>
        <NavIkona nom="chiqish" className="tugma-ikon" />{t('Ilovadan chiqish')}
      </button>
    </div>
  )
  const ogohlantirish = ogoh && (
    <ChiqishOgohlantirish {...ogoh} onYop={ogohYop}
      onKassa={onKassa && (() => { setOgoh(null); onKassa() })}
      onChiqish={() => { setOgoh(null); onChiqish() }} />
  )

  if (sahifa) {
    const rasmMatni = xodim.rasm ? t('Profil rasmini almashtirish') : t('Profil rasmini yuklash')
    return (
      <div className="profil-sahifa">
        <section className="blok profil-karta" aria-label={t('Profil')}>
          <button type="button" className="profil-rasm" disabled={yuklanmoqda} onClick={() => fayl.current?.click()} aria-label={rasmMatni} title={rasmMatni}>
            {xodim.rasm ? <img src={xodim.rasm} alt="" /> : <b aria-hidden="true">{harf}</b>}
            <span className="xm-kamera" aria-hidden="true"><NavIkona nom="kamera" /></span>
          </button>
          <span className="profil-matn">
            <b>{ism || xodim.ism}</b>
            {(ism || xodim.ism)?.trim() !== rol && <small>{rol}</small>}
            <span className="xm-rasm-amallar">
              <button type="button" className="havola" disabled={yuklanmoqda} onClick={() => fayl.current?.click()}>
                {yuklanmoqda ? t('Yuklanmoqda…') : xodim.rasm ? t('Rasmni almashtirish') : t('Rasm yuklash')}
              </button>
              {xodim.rasm && !yuklanmoqda && (
                <button type="button" className="havola xm-ochir" aria-label={t('Rasmni olib tashlash')} title={t('Rasmni olib tashlash')}
                  onClick={() => onRasmOchir().catch((err) => setRasmXato(err.message))}>
                  <NavIkona nom="savat" />
                </button>
              )}
            </span>
            {onIsm && <IsmTahrir ism={xodim.ism} onSaqla={onIsm} />}
            {qoshimcha}
          </span>
        </section>
        <input ref={fayl} type="file" accept="image/jpeg,image/png,image/webp" hidden onChange={rasmTanla} />
        {rasmXato && <p className="xato" role="alert">{rasmXato}</p>}
        {children && (
          <section className="profil-guruh" aria-labelledby="profil-bolimlar">
            <h2 id="profil-bolimlar">{t("Bo'limlar")}</h2>
            <div className="profil-royxat">{children}</div>
          </section>
        )}
        {!AKADEMIYA && (
          <section className="profil-guruh" aria-labelledby="profil-ilova">
            <h2 id="profil-ilova">{t('Ilova')}</h2>
            <div className="profil-royxat">
              <div className="profil-qator profil-til" role="group" aria-label={t('Ilova tili')}>
                <span className="pq-belgi"><NavIkona nom="til" /></span><span className="pq-nom">{t('Til')}</span>
                <span className="xm-segment">
                  {Object.entries(TILLAR).map(([k, nom]) => (
                    <button key={k} type="button" lang={k} aria-pressed={k === TIL} className={k === TIL ? 'faol' : undefined}
                      disabled={tilSaqlanmoqda} onClick={() => tilTanla(k)}>{nom}</button>
                  ))}
                </span>
              </div>
              <button type="button" className="profil-qator" disabled={akademiya} onClick={akademiyaOch}>
                <span className="pq-belgi"><NavIkona nom="akademiya" /></span>
                <span className="pq-nom">{akademiya ? t('Ochilmoqda…') : t('Akademiya')}</span><NavIkona nom="ong" className="nav-ikon pq-ong" />
              </button>
              <button type="button" className="profil-qator" disabled={yordam} onClick={yordamOch}>
                <span className="pq-belgi"><NavIkona nom="yordam" /></span>
                <span className="pq-nom">{yordam ? t('Ochilmoqda…') : t("Qo'llab-quvvatlash")}</span><NavIkona nom="ong" className="nav-ikon pq-ong" />
              </button>
            </div>
          </section>
        )}
        {/* chiqish — alohida, eng pastda; smenada naqd bo'lsa avval ogohlantiradi (chiqishBos) */}
        <div className="profil-royxat profil-chiqish">
          <button type="button" className="profil-qator xavfli" disabled={tekshirilmoqda} onClick={chiqishBos}>
            <span className="pq-belgi"><NavIkona nom="chiqish" /></span><span className="pq-nom">{t('Ilovadan chiqish')}</span>
          </button>
        </div>
        {ogohlantirish}
      </div>
    )
  }

  if (yon) {
    return (
      <div className="ustki-joy yon-joy">
        <button type="button" className="yon-chiqish" disabled={tekshirilmoqda} onClick={chiqishBos}>
          <NavIkona nom="chiqish" className="tugma-ikon" />{t('Chiqish')}
        </button>
        {ogohlantirish}
      </div>
    )
  }

  if (panel) {
    return (
      <div className="panel-joy" ref={joy}>
        <button type="button" className="panel-xodim" aria-expanded={ochiq} aria-haspopup="menu"
          aria-label={t('{kim}: profil va chiqish', { kim: `${xodim.ism}${xodim.ism?.trim() !== rol ? `, ${rol}` : ''}` })} onClick={almashtir}>
          <span className="xodim-chip"><XodimBelgi xodim={xodim} harf={harf} /></span>
          <span className="nav-nom" aria-hidden="true">{xodim.ism}</span>
        </button>
        {menyu && createPortal(menyu, document.querySelector('.ilova') || document.body)}
        {ogohlantirish}
      </div>
    )
  }

  return (
    <div className="ustki-joy" ref={joy}>
      <button type="button" className={ixcham ? 'shapka-xodim' : 'ustki-xodim'} aria-expanded={ochiq} aria-haspopup="menu"
        aria-label={ixcham ? t('{kim}: profil va chiqish', { kim: xodim.ism }) : undefined} onClick={almashtir}>
        <span className="xodim-chip">
          <XodimBelgi xodim={xodim} harf={harf} />
          {!ixcham && <span><b>{xodim.ism}</b>{xodim.ism?.trim() !== rol && <small>{rol}</small>}</span>}
        </span>
        {!ixcham && <NavIkona nom="ong" className="tugma-ikon pastga" />}
      </button>
      {menyu}
      {ogohlantirish}
    </div>
  )
}

// «Siz hali smenadasiz» — Tasdiq oynasi uslubida. Ilova ildiziga (.ilova) chiqariladi: shapka shishasi ichida `fixed`
// kichrayib qolmasin, body'da esa yangi dizayn tokenlari (shrift, ranglar) tushmaydi.
function ChiqishOgohlantirish({ naqd, yolgiz, onKassa, onChiqish, onYop }) {
  const asosiy = useRef(null)
  useEffect(() => {
    asosiy.current?.focus()
    const esc = (e) => { if (e.key === 'Escape') onYop() }
    window.addEventListener('keydown', esc)
    return () => window.removeEventListener('keydown', esc)
  }, [onYop])
  return createPortal(
    <div className="oyna-parda" onClick={onYop}>
      <div className="oyna" role="alertdialog" aria-modal="true" aria-labelledby="chiqish-ogoh-nom" aria-describedby="chiqish-ogoh-matn"
        onClick={(e) => e.stopPropagation()}>
        <h3 id="chiqish-ogoh-nom">{t('Siz hali smenadasiz')}</h3>
        <p className="malumot" id="chiqish-ogoh-matn">
          {belgili(t('Sizda *{summa}* naqd.', { summa: som(naqd) }), 'b')} {yolgiz
            ? t("Ish kuni tugagan bo'lsa, avval smenani yoping.")
            : t("Ketayotgan bo'lsangiz, avval pulni topshirib chiqing — aks holda hamkasbingiz smenani yopa olmaydi.")}
        </p>
        <div className="oyna-tugmalar">
          <button type="button" className="ikkinchi" onClick={onChiqish}>{t('Baribir chiqish')}</button>
          {onKassa
            ? <button type="button" ref={asosiy} onClick={onKassa}>{t("Kassaga o'tish")}</button>
            : <button type="button" ref={asosiy} onClick={onYop}>{t('Qolish')}</button>}
        </div>
      </div>
    </div>,
    document.querySelector('.ilova') || document.body,
  )
}

// Profil kartasida ismni o'zgartirish (rahbar): bosilganda maydon ochiladi; Enter — saqlash, Escape — bekor (menyu yopilmaydi)
function IsmTahrir({ ism, onSaqla }) {
  const [ochiq, setOchiq] = useState(false)
  const [qiymat, setQiymat] = useState(ism || '')
  const [band, setBand] = useState(false)
  const [xato, setXato] = useState('')
  if (!ochiq) {
    return (
      <button type="button" className="havola xm-ism-tugma" onClick={() => { setQiymat(ism || ''); setXato(''); setOchiq(true) }}>
        {t("Ismni o'zgartirish")}
      </button>
    )
  }
  const yangi = qiymat.trim()
  const saqla = async (e) => {
    e.preventDefault()
    if (!yangi || yangi === ism || band) return
    setBand(true); setXato('')
    try { await onSaqla(yangi); setOchiq(false) } catch (err) { setXato(err.message) } finally { setBand(false) }
  }
  return (
    // Escape forma ichida (maydon yoki tugmada) — faqat formani yopadi, menyu ochiq qoladi; saqlash paytida maydon `readOnly`
    // (disabled bo'lsa fokus yo'qolib, keyingi Escape butun menyuni yopardi)
    <form className="xm-ism" onSubmit={saqla} onKeyDown={(e) => { if (e.key === 'Escape') { e.stopPropagation(); if (!band) setOchiq(false) } }}>
      <input value={qiymat} maxLength={200} autoFocus aria-label={t('Yangi ism')} readOnly={band}
        onChange={(e) => setQiymat(e.target.value)} />
      <span className="xm-ism-tugmalar">
        <button type="submit" className="kichik" disabled={band || !yangi || yangi === ism}>{band ? t('Saqlanmoqda…') : t('Saqlash')}</button>
        <button type="button" className="ikkinchi kichik" disabled={band} onClick={() => setOchiq(false)}>{t('Bekor qilish')}</button>
      </span>
      {xato && <p className="xato" role="alert">{xato}</p>}
    </form>
  )
}

// Xodim belgisi: profil rasmi, bo'lmasa ismning bosh harfi
export function XodimBelgi({ xodim, harf }) {
  return <i aria-hidden="true">{xodim.rasm ? <img src={xodim.rasm} alt="" /> : harf}</i>
}
