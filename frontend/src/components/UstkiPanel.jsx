import { useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import { chegirmaSorovlari, xarajatlarSalon } from '../api'
import { Tasdiqlar } from '../pages/BoshEkran'
import FilialTanlov from './FilialTanlov'
import NavIkona from './NavIkona'
import TelegramBlok from './TelegramBlok'
import XodimMenyu from './XodimMenyu'
import { t } from '../lugat'
import { serverNomi } from '../nomlar'

const OYLAR = ['yanvar', 'fevral', 'mart', 'aprel', 'may', 'iyun', 'iyul', 'avgust', 'sentabr', 'oktabr', 'noyabr', 'dekabr']
const bugunMatn = () => { const d = new Date(); return `${d.getDate()} ${t(OYLAR[d.getMonth()])}, ${d.getFullYear()}` }  // ruschada qaratqich: «6 декабря» (lugat: dinamik — oylar ru.js DINAMIK da)

// Kontent ustidagi yuqori panel (barcha sahifalarda): sahifa nomi, bildirishnomalar (rahbarga: qaror kutayotganlar va
// ogohlantirishlar) va xodim menyusi. Zakaz qidiruvi faqat telefonda (shapkadagi lupa) — planshet va kompyuterda yo'q
// (egasi, 2026-12-03: «tepadagi qidiruv kerak emas»): Zakazlar va Mijozlar sahifalarining o'z qidiruvi bor.
// `dashbord` — rahbar Dashboard'i: bugungi sana o'rnida sahifaning o'z davr tanlovi turadi (ikki sana ko'rinmasin),
// qurilma filiali xodim menyusida; zakaz qidiruvi yo'q (egasi, 2026-12-03: «dashboardga bu qism kerak emas»)
// `shapkaJoy` — Shapka'dagi joy: telefonda (≤699) lupa va qo'ng'iroqcha logo qatorida chiziladi (egasining maketi, 2026-12-03),
// qidiruv maydoni esa shu panelda ochiladi; keng ekranda hammasi shu panelda
const TOR = '(max-width: 699px)'
export default function UstkiPanel({ ikon, telefonNomi, sarlavha, izoh, xulosa, xulosaRef, amal, asbob, xodim, rahbar, xabarlar, sozlash, qarorSoni, onQarorOzgardi, onQidir, onBolim, onChiqish, onRasm, onRasmOchir, onIsm, onKassa, onFilialOzgardi, shapkaJoy = null, dashbord = false, onOrqaga = null, qidirJoy = null }) {
  const [q, setQ] = useState('')
  const [ochiq, setOchiq] = useState(null) // 'xabar' | null
  const [qidirOchiq, setQidirOchiq] = useState(false)  // telefon: qidiruv maydoni lupa bosilganda ochiladi (maket)
  const qidirInput = useRef(null)
  // (297) boshqa sahifaga o'tilganda ochiq qolgan qidiruv maydoni yopiladi (avval keyingi sahifada ham ochiq turardi)
  const [oldingiSarlavha, setOldingiSarlavha] = useState(sarlavha)
  if (oldingiSarlavha !== sarlavha) { setOldingiSarlavha(sarlavha); setQidirOchiq(false); setQ('') }
  useEffect(() => { if (qidirOchiq) qidirInput.current?.focus() }, [qidirOchiq])  // ochilganda darrov yozish mumkin
  const joy = useRef(null)
  const [tor, setTor] = useState(() => window.matchMedia(TOR).matches)
  useEffect(() => {
    const m = window.matchMedia(TOR); const h = (e) => setTor(e.matches)
    m.addEventListener('change', h)
    return () => m.removeEventListener('change', h)
  }, [])
  const tepada = tor ? shapkaJoy : null  // lupa va qo'ng'iroqcha shapkada (portal)
  const qidiruvBor = !dashbord && tor
  // Qo'ng'iroqcha menyusi ekrandan chiqmasin. U qo'ng'iroqchaning o'ng chetiga tekislangan; planshetdagi Dashboard'da
  // qo'ng'iroqcha qatorning chap tomonida (qidiruv yo'q) — 440 px menyu chap chetdan chiqib ketardi (700 px da −251 px).
  // Ochilganda o'lchanadi va sahifa mazmuni chegarasiga suriladi; kengligi o'zgarsa (qarorlar yuklandi) qayta o'lchanadi
  const menyuRef = useRef(null)
  useLayoutEffect(() => {
    const m = menyuRef.current
    if (ochiq !== 'xabar' || !m) return undefined
    const joyla = () => {
      m.style.translate = ''
      const r = m.getBoundingClientRect()
      const main = m.closest('main')?.getBoundingClientRect()
      const chap = Math.max(0, main ? main.left : 0) + 8
      const ong = Math.min(window.innerWidth, main ? main.right : window.innerWidth) - 8
      const s = r.left < chap ? chap - r.left : r.right > ong ? Math.max(ong - r.right, chap - r.left) : 0
      if (s) m.style.translate = `${Math.round(s)}px 0`
    }
    joyla()
    const kuzat = new ResizeObserver(joyla)
    kuzat.observe(m)
    window.addEventListener('resize', joyla)
    return () => { kuzat.disconnect(); window.removeEventListener('resize', joyla) }
  }, [ochiq])
  useEffect(() => {
    if (!ochiq) return undefined
    // menyu ichidan ochilgan tasdiq oynasi (portal, body'da) — tashqariga bosish hisoblanmaydi; telefonda qo'ng'iroqcha shapkada
    const yop = (e) => { if (!joy.current?.contains(e.target) && !tepada?.contains(e.target) && !e.target.closest?.('.oyna-parda')) setOchiq(null) }
    const esc = (e) => { if (e.key === 'Escape' && !document.querySelector('[role="alertdialog"]')) setOchiq(null) }
    document.addEventListener('pointerdown', yop)
    document.addEventListener('keydown', esc)
    return () => { document.removeEventListener('pointerdown', yop); document.removeEventListener('keydown', esc) }
  }, [ochiq, tepada])

  const rol = rahbar ? t('Rahbar') : xodim.rol === 'kassir' ? t('Kassir') : t('Sotuvchi')
  // Rahbar qarorlari (chegirma, xarajat, yangi libos) — menyuning o'zida hal qilinadi; dashboardda alohida blok yo'q
  const katalogKutmoqda = (qarorSoni?.liboslar || 0) + (qarorSoni?.aksessuarlar || 0)  // tasdiq kutayotgan libos va aksessuarlar
  const qarorJami = rahbar && qarorSoni ? qarorSoni.chegirmalar + qarorSoni.xarajatlar + katalogKutmoqda : 0
  const [qarorlar, setQarorlar] = useState(null)
  const qarorYukla = useCallback(() => Promise.all([chegirmaSorovlari(), xarajatlarSalon({ holat: 'kutilmoqda' })])
    .then(([sorovlar, xarajat]) => setQarorlar({ sorovlar, xarajat })).catch(() => {}), [])
  // menyu ochilganda qarorlar va sonlar yangilanadi (2 daqiqalik yangilanishni kutmasdan)
  useEffect(() => {
    if (!rahbar || ochiq !== 'xabar') return
    qarorYukla()
    onQarorOzgardi?.()
  }, [rahbar, ochiq, qarorYukla])  // eslint-disable-line react-hooks/exhaustive-deps
  const qarorKorinadi = rahbar && ((qarorlar && qarorlar.sorovlar.length + qarorlar.xarajat.length > 0) || katalogKutmoqda > 0)
  const qarorSon = qarorlar ? qarorlar.sorovlar.length + qarorlar.xarajat.length + katalogKutmoqda : qarorJami
  const soni = xabarlar.reduce((s, x) => s + x.soni, 0) + (sozlash?.qolgan.length || 0) + qarorJami
  const bor = (x) => () => { setOchiq(null); onBolim(x.bolim, x) }

  // (297) sahifaning o'zida zakaz qidiruvi ko'rinib tursa (qidiruv natijasi ro'yxati) — ikkinchi maydon ochilmaydi, o'shaniki tanlanadi
  const lupaBos = () => {
    const ich = !qidirOchiq && document.querySelector('main .zakaz-qidiruv input')
    if (ich && ich.offsetParent) { ich.closest('label').scrollIntoView({ behavior: 'smooth', block: 'start' }); ich.focus({ preventScroll: true }); return }
    setQidirOchiq(!qidirOchiq); setQ('')
  }
  const lupa = (
    <button type="button" className="ustki-tugma ustki-qidir-tugma" aria-label={t('Zakaz qidirish')} aria-expanded={qidirOchiq}
      onClick={lupaBos}><NavIkona nom="qidiruv" className="tugma-ikon" /></button>
  )
  // Qo'ng'iroqcha hamma xodimda: rahbarga — qarorlar va ogohlantirishlar, sotuvchiga — chegirma natijasi, pul, qo'ng'iroqlar (R2)
  const qongiroq = (
    <div className="ustki-joy">
      <button type="button" className="ustki-tugma" aria-label={t('Bildirishnomalar: {soni}', { soni })} aria-expanded={ochiq === 'xabar'}
        onClick={() => setOchiq(ochiq === 'xabar' ? null : 'xabar')}>
        <svg className="tugma-ikon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
          <path d="M6 8a6 6 0 1 1 12 0c0 7 3 8 3 8H3s3-1 3-8" /><path d="M10.3 21a1.94 1.94 0 0 0 3.4 0" />
        </svg>
        {soni > 0 && <span className="ustki-son">{soni > 99 ? '99+' : soni}</span>}
      </button>
      {ochiq === 'xabar' && (
        <div className={`ustki-menyu xabar-menyu${qarorKorinadi ? ' keng' : ''}`} ref={menyuRef}>
          {sozlash && (
            <div className="xabar-sozlash" aria-label={t('Salonni sozlash')}>
              <div className="xabar-sozlash-bosh">
                <b>{t('Salonni sozlash')}</b><span>{sozlash.bajarilgan} / {sozlash.jami}</span>
                <button type="button" className="havola" onClick={sozlash.onYashir}>{t('Yashirish')}</button>
              </div>
              <div className="progress" aria-hidden="true"><i style={{ '--foiz': `${(sozlash.bajarilgan / sozlash.jami) * 100}%` }} /></div>
              {sozlash.qolgan.map((q) => (
                <button key={q.kalit} type="button" className="xabar-qadam" onClick={() => { setOchiq(null); sozlash.onQadam(q.bolim) }}>
                  <NavIkona nom="doira" className="tugma-ikon" />{serverNomi(q.nomi)}
                </button>
              ))}
            </div>
          )}
          {qarorKorinadi && (
            <div className="xabar-qarorlar" role="region" aria-label={t('Qaroringiz kerak')}>
              <b className="xabar-bolim-nom">{t('Qaroringiz kerak')} <span className="ish-son">{qarorSon}</span></b>
              {qarorlar && (
                <Tasdiqlar sorovlar={qarorlar.sorovlar} xarajat={qarorlar.xarajat} soni={qarorSoni}
                  onZakaz={(id) => { setOchiq(null); onBolim(`zakaz:${id}`) }} onBolim={(b) => { setOchiq(null); onBolim(b) }}
                  onOzgardi={() => { qarorYukla(); onQarorOzgardi?.() }} />
              )}
            </div>
          )}
          <div role="menu" aria-label={t('Bildirishnomalar')}>
            <b>{t('Bildirishnomalar')}</b>
            {xabarlar.length === 0 && <p className="malumot">{t('Hozircha hammasi joyida.')}</p>}
            {xabarlar.map((x) => (
              <button key={x.kalit || x.matn} type="button" role="menuitem" onClick={bor(x)} className={x.tur === 'elon' ? 'xabar-elon' : undefined}>
                <i className={`nuqta ${x.tur}`} aria-hidden="true" />
                {x.tur === 'elon' ? <span><b>{t('Libosa yangiligi')}</b><span className="xabar-elon-matn">{x.matn}</span></span> : x.matn}
              </button>
            ))}
          </div>
          {/* Telegram — shu xabarlarning qo'shimcha kanali (avval bosh sahifa oxirida edi) */}
          <div className="xabar-telegram"><TelegramBlok rahbar={rahbar} /></div>
        </div>
      )}
    </div>
  )

  return (
    <header className="ustki" ref={joy}>
      <div className="ustki-nom">
        {/* Telefon (maket): sarlavha oldida bo'lim belgisi; `telefonNomi` — telefondagi sarlavha va izoh (rahbar Dashboard'ida salom, Kassa bo'limlari) */}
        {/* (296) telefon: Profil ichidan ochilgan bo'lim (Liboslar, Mijozlar, Hisobotlar, Sozlama) — sarlavha oldida «‹» orqaga */}
        <h1>{onOrqaga && <button type="button" className="ustki-orqaga" aria-label={t('Profilga qaytish')} onClick={onOrqaga}><NavIkona nom="chap" /></button>}
          {ikon && <NavIkona nom={ikon} className="ustki-nom-ikon" />}
          {telefonNomi ? <><span className="nom-keng">{sarlavha}</span><span className="nom-tor">{telefonNomi[0]}</span></> : sarlavha}</h1>
        {telefonNomi && <p className="nom-tor nom-tor-izoh">{telefonNomi[1]}</p>}
        {izoh && <p>{izoh}</p>}
        {/* Kanvas: sarlavha ostida bir qatorli xulosa — statik (App) yoki sahifaning o'zi qo'yadi (BoshXulosa, ref orqali) */}
        <div className="ustki-xulosa" ref={xulosaRef}>{xulosa && <span>{xulosa}</span>}</div>
        {amal}
      </div>
      {!tepada && qidiruvBor && lupa}
      {qidiruvBor && (
        <form className={`qidiruv-maydon ustki-qidiruv${qidirOchiq ? ' ochiq' : ''}`} role="search"
          onSubmit={(e) => { e.preventDefault(); if (q.trim()) { onQidir(q.trim()); setQ(''); setQidirOchiq(false) } }}>
          <NavIkona nom="qidiruv" className="tugma-ikon" />
          <input ref={qidirInput} type="search" enterKeyHint="search" placeholder={t('Zakaz: raqam, telefon yoki ism')} aria-label={t('Zakaz qidirish')} value={q}
            onChange={(e) => setQ(e.target.value)} onKeyDown={(e) => { if (e.key === 'Escape') { setQidirOchiq(false); setQ('') } }} />
          {/* (297) yopish tugmasi — avval maydonni faqat lupani qayta bosib yopish mumkin edi */}
          <button type="button" className="ustki-qidiruv-yop" aria-label={t('Qidiruvni yopish')} onClick={() => { setQidirOchiq(false); setQ('') }}>
            <NavIkona nom="yop" className="tugma-ikon" />
          </button>
        </form>
      )}
      {/* qidirJoy — sahifaning o'z qidiruvi (Sozlama) lupasi qo'ng'iroqcha oldida; bo'lsa, zakaz lupasi yashiriladi (CSS) */}
      {tepada ? createPortal(<>{qidiruvBor && lupa}{qidirJoy}{qongiroq}</>, tepada) : <>{qidirJoy}{qongiroq}</>}
      {/* Salon nomi o'rnida — shu qurilma filiali (rahbar almashtiradi); bugungi sana — ma'lumot belgisi.
          Rahbar Dashboard'ida ikkalasi ham yo'q (egasining maketi, 2026-12-02): o'rnida sahifaning filial va davr tanlovlari
          (`asbob` joyi), qurilma filiali esa xodim menyusida */}
      {!dashbord && <FilialTanlov rahbar={rahbar} ochiq={ochiq === 'filial'} onOch={(o) => setOchiq(o ? 'filial' : null)} onOzgardi={onFilialOzgardi} />}
      {!dashbord && <span className="ustki-pill"><NavIkona nom="kalendar" />{bugunMatn()}</span>}
      {asbob}
      {/* onKassa — smenada naqd puli bor xodim «Chiqish»ni bossa ogohlantirishdagi «Kassaga o'tish» (A-19, D3) */}
      <XodimMenyu xodim={xodim} rol={rol} onChiqish={onChiqish} onRasm={onRasm} onRasmOchir={onRasmOchir} onIsm={onIsm} onKassa={onKassa}
        filialBolimi={dashbord && rahbar} onFilialOzgardi={onFilialOzgardi} />
    </header>
  )
}

