import { useEffect, useRef, useState } from 'react'
import { arizaYubor, xatoMatni } from '../api'
import { iosBrauzer, ornat, useOrnatish } from '../brend'
import { sahnaYarat } from './reklamaSahna'
import { tutqichga } from './gildirakTutqich'
import { BELGI_D } from './ezazBelgi'
import './reklama.css'
import './reklama-qasr.css'
import { QasrVideo } from './QasrVideo'
import { Kelinlar } from './Kelinlar'
import { SLAYDLAR, Tashvishlar } from './Tashvishlar'
import { Yakun } from './Yakun'
import { TIL, TIL_MANZIL } from './til'
import { M } from './reklamaMatn'

// Bosh sahifa: loyihaning taqdimoti (lusion.co/about ruhida). Fon va zarracha shakllari WebGL'da chiziladi (reklamaSahna.js),
// arka sahnasida libos videosi ochiladi; bu fayl matn sahnalari, aylantirishga bog'liq harakat, kursor, ovoz va formalarni boshqaradi.

const KORILDI = 'weddy.reklama_korildi'
const tinch = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches
// Faqat dev: ?sinov=0.35 — yuklanish ekranisiz, sahifaning shu ulushiga aylantirilgan holda ochadi (skrinshot bilan tekshirish uchun)
const SINOV = import.meta.env.DEV ? new URLSearchParams(window.location.search).get('sinov') : null
const chekla = (v, a, b) => Math.min(b, Math.max(a, v))

const YIL = new Date().getFullYear()   // futerdagi yil
const MENYU = [['imkoniyatlar', M.menyu.imkoniyatlar], ['azo', M.menyu.azo]]
const TILLAR = [['uz', 'UZ', "O'zbekcha"], ['ru', 'RU', 'Русский']]
const ikki = (n) => String(n).padStart(2, '0')
// Libosa Academy alohida manzilda: libosa.uz → academy.libosa.uz (ishlab chiqishda localhost → academy.localhost)
const AKADEMIYA_MANZIL = `${window.location.protocol}//academy.${window.location.host.replace(/^www\./, '')}/`

export default function Reklama({ onKirish }) {
  const ildiz = useRef(null)
  const tuval = useRef(null)
  const sahna = useRef(null)
  const aylantir = useRef(null)      // silliq aylantirish: (y) => void; yo'q bo'lsa oddiy scrollTo
  const menyuOchiq = useRef(false)
  const tovush = useRef(null)
  const [ochiq, setOchiq] = useState(() => { try { return SINOV !== null || !!sessionStorage.getItem(KORILDI) || tinch() } catch { return true } })
  // uygon — yuklanish ekranidagi «Xush kelibsiz» bosilgan lahza (ochiq undan 1,1 s keyin, tuman tarqalgach yonadi).
  // Og'ir qismlar (ikki WebGL sahna, har kadrda ishlaydigan sikllar, pastki bo'limlar) shu lahzagacha ishga tushmaydi:
  // yuklanish ekrani ortida ular ko'rinmaydi, lekin telefonni har kadrda band qilib, sahifani «qotirib» turardi.
  const [uygon, setUygon] = useState(ochiq)
  const [menyu, setMenyu] = useState(false)
  // «Yuklab olish» (egasi, 2026-12-07): faqat o'rnatish mumkin bo'lganda — Chrome'ning o'z oynasi, iPhone'da Safari ko'rsatmasi.
  // Boshqa holatda (brauzer taklif bermagan yoki dastur o'rnatilgan) band ko'rinmaydi — izoh bloki kerak emas (egasi)
  const ornatish = useOrnatish()
  const [iosIzoh, setIosIzoh] = useState(false)
  const iosB = ornatish === 'ios' ? iosBrauzer() : 'safari'
  const yuklab = () => { if (ornatish === 'ios') setIosIzoh(!iosIzoh); else ornat() }
  const [ovoz, setOvoz] = useState(false)
  const [jonli, setJonli] = useState(() => !tinch())

  // WebGL sahnasi: bo'lmasa (yoki harakat kamaytirilgan bo'lsa) sahifa oddiy gradient fonda ishlaydi.
  useEffect(() => {
    if (!uygon || tinch()) return undefined
    const s = sahnaYarat(tuval.current)
    if (!s) { setJonli(false); return undefined }
    sahna.current = s
    if (import.meta.env.DEV) window.__sahna = s   // brauzer konsolidan sahnani sinash uchun
    return () => { s.yop(); sahna.current = null }
  }, [uygon])

  // Aylantirishga bog'liq harakat: har sahnaga 0..1 oralig'idagi --p, bosh kadr uchun --bp, fondagi shakl uchun T.
  useEffect(() => {
    const el = ildiz.current
    if (!el || !ochiq) return undefined
    const sahnalar = [...el.querySelectorAll('[data-sahna]')]
    const langarlar = [...el.querySelectorAll('[data-t]')].map((x) => ({ x, t: Number(x.dataset.t) }))
    const bosh = el.querySelector('.rk-bosh')
    const kirlar = [...el.querySelectorAll('[data-kir]')]   // ekranni to'liq egallamaguncha qorong'i turadigan bo'limlar (a'zo, kelinlar, imkoniyatlar, yakun) — hammasida bir xil kirish
    // --jami va --bp ni faqat o'zini ishlatadigan element oladi: ildizga yozilsa, har kadrda butun sahifa stili qayta hisoblanadi
    const yolChizigi = el.querySelector('.rk-yol-chizigi')
    const xira = el.querySelector('.rk-qasr-xira')
    let kadr = 0
    const hisobla = () => {
      kadr = 0
      // Avval hamma o'lchovlar, keyin hamma yozuvlar. Aralashtirilsa, har yozuvdan keyingi getBoundingClientRect
      // brauzerni stil va layout'ni qayta hisoblashga majbur qiladi (bir kadrda o'nlab marta) — bosh kadr shundan qotardi.
      const vh = window.innerHeight, y = window.scrollY
      const jami = document.documentElement.scrollHeight - vh
      const plar = sahnalar.map((s) => {
        const r = s.getBoundingClientRect()
        const yol = r.height - vh
        // baland sahna — ichidagi yo'l; qolgani — ekrandan o'tishi
        return chekla(yol > 0 ? -r.top / yol : (vh - r.top) / (vh + r.height), 0, 1)
      })
      // Telefonda (tik ekran) bo'lim pastdan kirishi bilan yorisha boshlaydi: aks holda ekranning katta qismi
      // bo'sh qorong'i turib qolardi. Kompyuterda — avvalgidek, ekranni deyarli to'ldirganda ochiladi.
      const tik = window.innerWidth / vh < 0.8
      const kirQ = kirlar.map((k) => {
        const t = k.getBoundingClientRect().top
        return tik ? chekla((vh * .92 - t) / (vh * .5), 0, 1) : chekla(1 - t / (vh * .3), 0, 1)
      })
      // Fondagi shakl: ekran markaziga eng yaqin ikki langar orasida silliq o'tadi
      const m = langarlar.map((l) => { const r = l.x.getBoundingClientRect(); return { t: l.t, c: r.top + r.height / 2 - vh / 2 } })

      yolChizigi?.style.setProperty('--jami', jami > 0 ? (y / jami).toFixed(4) : '0')
      el.classList.toggle('rk-aylandi', y > 40)
      sahnalar.forEach((s, i) => {
        s.style.setProperty('--p', plar[i].toFixed(4))
        if (s === bosh) xira?.style.setProperty('--bp', plar[i].toFixed(4))
      })
      kirlar.forEach((k, i) => k.style.setProperty('--kir', kirQ[i].toFixed(3)))
      let T = m[0].t
      for (let i = 0; i < m.length; i++) {
        if (m[i].c > 0) break
        const k = m[i + 1]
        T = k && k.c > m[i].c ? m[i].t + (k.t - m[i].t) * Math.min(1, -m[i].c / (k.c - m[i].c)) : m[i].t
      }
      sahna.current?.sahnaga(T)
    }
    const aylan = () => { if (!kadr) kadr = requestAnimationFrame(hisobla) }
    const kuzat = new IntersectionObserver((yozuvlar) => {
      yozuvlar.forEach((y) => { if (y.isIntersecting) { y.target.classList.add('rk-koring'); kuzat.unobserve(y.target) } })
    }, { threshold: 0.15 })
    el.querySelectorAll('.rk-ochil').forEach((x) => kuzat.observe(x))
    hisobla()
    if (import.meta.env.DEV) window.__hisobla = hisobla
    let sinov = 0
    if (SINOV !== null) {
      sinov = setTimeout(() => {
        window.scrollTo(0, Number(SINOV) * (document.documentElement.scrollHeight - window.innerHeight))
        hisobla()
        if (sahna.current) sahna.current.darhol(sahna.current.holat().maqsad)
        el.querySelectorAll('.rk-ochil').forEach((x) => x.classList.add('rk-koring'))
      }, 400)
    }
    window.addEventListener('scroll', aylan, { passive: true })
    window.addEventListener('resize', aylan)
    return () => {
      window.removeEventListener('scroll', aylan); window.removeEventListener('resize', aylan)
      kuzat.disconnect(); cancelAnimationFrame(kadr); clearTimeout(sinov)
    }
  }, [ochiq])

  // Silliq aylantirish: g'ildirak maqsadni suradi, sahifa unga inersiya bilan yetib oladi. Brauzerning o'z aylantirishi saqlanadi
  // (klaviatura, teginish, aylantirish chizig'i ishlayveradi), shuning uchun yopishqoq sahnalar buzilmaydi.
  useEffect(() => {
    if (!ochiq || tinch()) return undefined
    let maqsad = window.scrollY, joriy = maqsad, kadr = 0
    const chegara = () => document.documentElement.scrollHeight - window.innerHeight
    const qadam = () => {
      joriy += (maqsad - joriy) * 0.11
      if (Math.abs(maqsad - joriy) < 0.5) { joriy = maqsad; kadr = 0 } else kadr = requestAnimationFrame(qadam)
      window.scrollTo(0, joriy)
    }
    const gildirak = (e) => {
      if (e.ctrlKey || e.target.closest?.('textarea')) return
      e.preventDefault()
      if (menyuOchiq.current) return
      // Hodisani bo'lim o'zi oldi (gildirakTutqich.js) — sahifaning inersiyasi shu joyda to'xtaydi
      if (tutqichga(e)) { cancelAnimationFrame(kadr); kadr = 0; maqsad = joriy = window.scrollY; return }
      const d = e.deltaMode === 1 ? e.deltaY * 32 : e.deltaMode === 2 ? e.deltaY * window.innerHeight : e.deltaY
      maqsad = chekla(maqsad + d, 0, chegara())
      if (!kadr) kadr = requestAnimationFrame(qadam)
    }
    // Boshqa yo'l bilan aylantirilsa (klaviatura, chiziq, teginish) — maqsad shu joyga tenglashadi
    const aylandi = () => { if (!kadr) maqsad = joriy = window.scrollY }
    aylantir.current = (y) => { maqsad = chekla(y, 0, chegara()); joriy = window.scrollY; if (!kadr) kadr = requestAnimationFrame(qadam) }
    window.addEventListener('wheel', gildirak, { passive: false })
    window.addEventListener('scroll', aylandi, { passive: true })
    return () => { cancelAnimationFrame(kadr); aylantir.current = null; window.removeEventListener('wheel', gildirak); window.removeEventListener('scroll', aylandi) }
  }, [ochiq])

  // Menyu: Esc bilan yopiladi, ochiq paytda sahifa aylanmaydi
  useEffect(() => {
    menyuOchiq.current = menyu
    if (!menyu) return undefined
    const tugma = (e) => { if (e.key === 'Escape') setMenyu(false) }
    window.addEventListener('keydown', tugma)
    return () => window.removeEventListener('keydown', tugma)
  }, [menyu])

  useEffect(() => () => { tovush.current?.yop() }, [])

  // Ruscha sahifa (/ru/): til belgisi, nom va tavsif ruscha. Faqat bosh sahifa ko'rinib turganda — ilovaga (o'zbekcha)
  // o'tilganda asl holiga qaytadi. O'zbekcha nom va tavsif index.html ning o'zida.
  useEffect(() => {
    if (!M.meta) return undefined
    const html = document.documentElement, eski = { til: html.lang, nom: document.title }
    const qoy = (tanlov, qiymat) => {
      const e = document.querySelector(tanlov), oldingi = e?.getAttribute('content')
      e?.setAttribute('content', qiymat)
      return () => e?.setAttribute('content', oldingi)
    }
    html.lang = 'ru'; document.title = M.meta.nom
    const qaytar = [
      qoy('meta[name="description"]', M.meta.tavsif), qoy('meta[property="og:title"]', M.meta.ogNom),
      qoy('meta[property="og:description"]', M.meta.ogTavsif), qoy('meta[property="og:locale"]', 'ru_RU'),
      qoy('meta[property="og:locale:alternate"]', 'uz_UZ'),
    ]
    return () => { html.lang = eski.til; document.title = eski.nom; qaytar.forEach((f) => f()) }
  }, [])

  const ot = (id) => (e) => {
    e?.preventDefault(); setMenyu(false)
    const nishon = document.getElementById(id)
    if (!nishon) return
    const y = nishon.getBoundingClientRect().top + window.scrollY
    if (aylantir.current) aylantir.current(y); else window.scrollTo(0, y)
  }
  const kirdi = () => { try { sessionStorage.setItem(KORILDI, '1') } catch { /* saqlanmasa ham ishlaydi */ } setOchiq(true) }
  // Ovoz standart holatda o'chiq; birinchi bosishda (foydalanuvchi harakati) WebAudio yaratiladi
  const ovozAlmash = () => {
    if (!tovush.current) tovush.current = tovushYarat()
    if (!tovush.current) return
    tovush.current.yoq(!ovoz); setOvoz(!ovoz)
  }

  return (
    <div className={`rk ${ochiq ? 'rk-ochiq' : 'rk-yopiq'} ${jonli ? '' : 'rk-statik'} ${menyu ? 'rk-menyuli' : ''}`} ref={ildiz}>
      <canvas className="rk-sahna" ref={tuval} aria-hidden="true" />
      {jonli && <QasrVideo faol={uygon} />}
      <span className="rk-soya" aria-hidden="true" />
      <span className="rk-tor" aria-hidden="true"><i /><i /><i /><i /><i /></span>
      {jonli && <Iz tovush={tovush} />}
      {!ochiq && <Yuklanish onUygon={() => setUygon(true)} onTayyor={kirdi} />}

      <div className="rk-nav">
        <a className="rk-logo" href="#bosh" onClick={ot('bosh')}><Belgi /><span>LIBOSA</span></a>
        <div className="rk-nav-ong">
          {/* Til: oddiy havolalar (qidiruv tizimi ikkinchi tildagi sahifani shu orqali ham topadi), sahifa qayta yuklanadi — til.js */}
          <nav className="rk-til" aria-label={M.nav.til}>
            {TILLAR.map(([t, nom, toliq]) => (
              <a key={t} href={TIL_MANZIL[t]} hrefLang={t} lang={t} aria-label={toliq} aria-current={t === TIL ? 'page' : undefined}>{nom}</a>
            ))}
          </nav>
          <button className={`rk-dumaloq ${ovoz ? 'rk-ovozli' : ''}`} aria-label={ovoz ? M.nav.ovozOch : M.nav.ovozYoq} aria-pressed={ovoz}
            title={ovoz ? M.nav.ovozOch : M.nav.ovozYoq} onClick={ovozAlmash} data-magnit>
            {/* ovoz to'lqini belgisi (egasi, 2026-12-11: «to'lqinli variant»): har xil bo'yli beshta chiziq. O'chiqda — xira va
                qimirlamaydi, yoqilganda — to'lqin bo'lib tebranadi (oldin uch nuqta «…» edi, ovoz ekani tushunilmasdi) */}
            <svg className="rk-ovoz-belgi" viewBox="0 0 24 24" aria-hidden="true">
              {[[4, 8], [8, 13], [12, 18], [16, 11], [20, 6]].map(([x, h], i) => (
                <line key={x} x1={x} x2={x} y1={12 - h / 2} y2={12 + h / 2} style={{ '--i': i }} />
              ))}
            </svg>
          </button>
          <button className="rk-pill" aria-expanded={menyu} aria-controls="rk-menyu" onClick={() => setMenyu(!menyu)} data-magnit>
            <span className="rk-pill-matn">{menyu ? M.nav.yopish : M.nav.menyu}</span><span className="rk-pill-belgi" aria-hidden="true"><i /><i /></span>
          </button>
        </div>
      </div>

      <div className="rk-menyu" id="rk-menyu" aria-hidden={!menyu} inert={!menyu}>
        <div className="rk-menyu-havolalar">
          <a href={AKADEMIYA_MANZIL} style={{ '--i': 0 }}><span><small>01</small>{M.menyu.akademiya}</span></a>
          {MENYU.map(([id, nom], i) => (
            <a key={id} href={`#${id}`} onClick={ot(id)} style={{ '--i': i + 1 }}><span><small>{`0${i + 2}`}</small>{nom}</span></a>
          ))}
          {(ornatish === 'mumkin' || ornatish === 'ios') && (
            <button onClick={yuklab} aria-expanded={ornatish === 'ios' ? iosIzoh : undefined} style={{ '--i': MENYU.length + 1 }}>
              <span><small>{`0${MENYU.length + 2}`}</small>{M.menyu.yuklab}</span></button>
          )}
          <button onClick={() => { setMenyu(false); onKirish() }} style={{ '--i': MENYU.length + 2 }}><span><small>→</small>{M.menyu.kirish}</span></button>
        </div>
        {iosIzoh && ornatish === 'ios' && (
          M.menyu.iosIzoh[iosB] ? <p className="rk-yuklab">{M.menyu.iosIzoh[iosB]}</p>
            : <ol className="rk-yuklab">{[M.menyu.iosBirinchi[iosB] || M.menyu.ios[0], ...M.menyu.ios.slice(1)].map((q, i) => <li key={q}><b>{i + 1}</b>{q}</li>)}</ol>
        )}
        <p className="rk-menyu-oyoq">{M.menyu.oyoq}</p>
      </div>
      <span className="rk-yol-chizigi" aria-hidden="true"><i /></span>

      {/* 1-sahna: bosh kadr. Ulkan so'z-belgi harflari aylantirganda qayrilib ketadi, ortidan bayonot qatorma-qator chiqadi. */}
      <div className="rk-bosh" id="bosh" data-sahna data-t="0">
        <div className="rk-bosh-sahna">
          {/* brend shiori — ulkan LIBOSA so'z-belgisi bilan bir kadrda */}
          <p className="rk-bosh-ustki">{M.bosh.ustki[0]}<br />{M.bosh.ustki[1]}</p>
          <div className="rk-bayonot">
            <div className="rk-bayonot-chap">
              <h1>
                <Qator j={0}>{M.bosh.h1[0]}</Qator><Qator j={1}>{M.bosh.h1[1]}</Qator><Qator j={2}>{M.bosh.h1[2]}</Qator>
              </h1>
              <div className="rk-amallar">
                <a className="rk-tugma" href="#azo" onClick={ot('azo')} data-magnit><span>{M.bosh.azo}</span></a>
                <button className="rk-tugma rk-tugma-chiziq" onClick={onKirish} data-magnit><span>{M.bosh.kirish}</span></button>
              </div>
            </div>
            <p className="rk-bayonot-ong">
              <Qator j={3}>{M.bosh.ong[0]}</Qator><Qator j={4}>{M.bosh.ong[1]}</Qator>
            </p>
          </div>
          <div className="rk-sozbelgi" aria-hidden="true">
            {[...'LIBOSA'].map((h, i) => <span key={i} style={{ '--i': i }}><b>{h}</b></span>)}
          </div>
          <a className="rk-pastga" href="#sahnalar" onClick={ot('sahnalar')}>{M.bosh.pastga}<i /></a>
        </div>
      </div>

      {/* 2-sahna: kelin obrazlari gologrammasi (Lusion TEAM uslubida), keyin «Imkoniyatlar» slayderi (Orano "Innovation"
          uslubida: tilla sim-karkas fonlar va milliy libosdagi tilla kelinlar). Slayder avvalgi «Uch tashvish» va
          «Imkoniyatlar» o'yin kartalarini birlashtiradi — menyudagi #imkoniyatlar shu yerga olib keladi. */}
      {/* 2- va 3-sahna «Xush kelibsiz» bosilgandan keyin quriladi: yuklanish ekrani ortida ular ko'rinmaydi, rasm,
          video va WebGL'lari esa (bir necha MB) birinchi ko'rinishni sekinlashtirardi. Asosiy matn (a'zo bo'lish va
          «Libosa haqida») bu shartdan tashqarida — qidiruv tizimi ham darhol ko'radi. */}
      {uygon && <>
      <div id="sahnalar" style={{ position: 'relative' }}>
        {/* fondagi zarrachalar shu oraliqda tinch "chang" shaklida turadi (kartalar ortida ko'rinadi) */}
        <i className="rk-langar" data-t="1" style={{ top: 0 }} />
        <i className="rk-langar" data-t="1" style={{ bottom: 0 }} />
        <Kelinlar />
        <Tashvishlar />
      </div>

      {/* 3-sahna: yakuniy qism (jjettas.com + atlasmotion.com uslubida) — «Imkoniyatlar» slaydidan keyin
          uchta yopishqoq sahna: Chaqiriq («Saloningiz Libosaga tayyormi?») → Raqamlar (gologramma guldasta)
          → Kirish (to'liq ekranli video). Yakun.jsx da. */}
      <Yakun onAzo={ot('azo')} />
      </>}

      {/* 7-sahna: a'zo bo'lish */}
      <div className="rk-azo-yol">
      <div className="rk-azo" id="azo" data-kir>
        {/* fon: anime uslubidagi yomg'irli bog' (public/yakun/bog.mp4 — 2026-10-11 da Kie'da yaratilgan, uzluksiz aylanadi).
            Fayllar «Xush kelibsiz» bosilgandan keyin so'raladi (yuqoridagi izohga qarang). */}
        <video className="rk-azo-video" src={uygon ? '/yakun/bog.mp4' : undefined} poster={uygon ? '/yakun/bog.jpg' : undefined}
          muted autoPlay loop playsInline preload="metadata" aria-hidden="true" />
        <div className="rk-azo-matn rk-ochil">
          <p className="rk-ustki">{M.azo.ustki}</p>
          <h2 className="rk-h2">{M.azo.h2[0]}<em>{M.azo.h2[1]}</em>{M.azo.h2[2]}</h2>
          <p className="rk-lid">{M.azo.lid}</p>
          <ul className="rk-belgilar">
            {M.azo.belgilar.map((b) => <li key={b}>{b}</li>)}
          </ul>
        </div>
        <ArizaForma tur="azo" />
      </div>
      </div>

      {/* Libosa haqida: tizim nima qilishi — oddiy matnda (sahifa tilida; ruschasi — /ru/). Qidiruv tizimlari sahifani shu
          matn bo'yicha taniydi (yuqoridagi sahnalarda matn bitta-bittalab, harakat bilan chiqadi). Yangi dizayndagi sahna:
          fonda «Imkoniyatlar» slaydlaridagi tilla sim-karkas saroy, sarlavhada kursiv tilla urg'u, sakkiz imkoniyat — shisha
          kartalarda (a'zo bo'lish formasidagidek), har birida o'z slaydidagi kelin rasmi, raqam va bo'lim nomi, shiori
          (bandlar — faqat keng va baland ekranda). Rasmlar slaydlardagi fayllarning o'zi — brauzer keshidan olinadi.
          Bo'lim boshqa sahnalar kabi bitta ekran: mazmun shunga sig'adi (reklama.css). Ro'yxat — «Imkoniyatlar» slayderining
          o'z ma'lumoti (Tashvishlar.jsx), takrorlanmaydi. */}
      <section className="rk-haqida" aria-labelledby="rk-haqida-sarlavha">
        <img className="rk-haqida-fon" src="/tashvish/fon-3.jpg" alt="" loading="lazy" decoding="async" />
        <div className="rk-haqida-bosh">
          <p className="rk-ustki">{M.haqida.ustki}</p>
          <h2 className="rk-haqida-h2" id="rk-haqida-sarlavha">{M.haqida.h2[0]}<em>{M.haqida.h2[1]}</em>{M.haqida.h2[2]}</h2>
          <p className="rk-haqida-lid">{M.haqida.lid}</p>
        </div>
        <ol className="rk-haqida-royxat">
          {SLAYDLAR.map((s, i) => (
            <li key={s.nom}>
              <p className="rk-haqida-nom">
                <span>{ikki(i + 1)}</span>{s.nom}
              </p>
              <h3>{s.shior}</h3>
              <ul>{s.qatorlar.map((q) => <li key={q}>{q}</li>)}</ul>
            </li>
          ))}
        </ol>
      </section>

      {/* Oyoq: bitta ingichka qator — logo, «Tizimga kirish», © va tepaga tugmasi */}
      <footer className="rk-oyoq">
        <span className="rk-oyoq-brend"><Belgi /><b>LIBOSA</b></span>
        <button className="rk-keyingi" onClick={onKirish} data-kursor={M.oyoq.kursor} data-magnit>
          <b>{M.oyoq.kirish}</b>
          <span className="rk-keyingi-yol"><i />→</span>
        </button>
        <span className="rk-oyoq-mualliflik">© {YIL} Libosa</span>
        <button className="rk-tepaga" aria-label={M.oyoq.tepaga} onClick={ot('bosh')} data-magnit>↑</button>
      </footer>
    </div>
  )
}

// Libos videosi (arka ichida). Sahna ekrandan chiqsa to'xtaydi; harakat kamaytirilgan bo'lsa faqat harakatsiz surat ko'rsatiladi.
function BoshVideo({ jonli }) {
  const ref = useRef(null)
  const [tor] = useState(() => window.matchMedia('(max-aspect-ratio: 11/10)').matches)
  const nom = tor ? 'bosh_tor' : 'bosh_keng'
  useEffect(() => {
    const v = ref.current, bosh = v?.closest('.rk-arka')
    if (!v || !bosh || !jonli) return undefined
    const kuzat = new IntersectionObserver(([y]) => { if (y.isIntersecting) v.play().catch(() => {}); else v.pause() })
    kuzat.observe(bosh)
    return () => kuzat.disconnect()
  }, [jonli])
  if (!jonli) return <img className="rk-video" src={`/video/${nom}.jpg`} alt="" aria-hidden="true" />
  return (
    <video className="rk-video" ref={ref} poster={`/video/${nom}.jpg`} muted loop playsInline autoPlay preload="metadata" aria-hidden="true">
      <source src={`/video/${nom}.webm`} type="video/webm" />
      <source src={`/video/${nom}.mp4`} type="video/mp4" />
    </video>
  )
}

// Bayonot qatori: niqob ichidan ko'tariladi (bosh kadr yo'liga bog'langan, --j — navbati).
// Oxiridagi bo'sh joy ko'rinmaydi (qator — blok), lekin qidiruv tizimi va ekran o'quvchi so'zlarni qo'shib o'qimaydi.
function Qator({ j, children }) {
  return <span className="rk-qator" style={{ '--j': j }}><span>{children}{' '}</span></span>
}

// Imkoniyat kartalari: kursor ustida karta 3D'da egiladi. Pastida nomi teskari yozilgan — o'yin kartasi kabi.
// Yuklanish ekrani: foiz sanaladi, tugma bosilgach ekran tuman bo'lib erib ketadi.
function Yuklanish({ onUygon, onTayyor }) {
  const [foiz, setFoiz] = useState(0)
  const [ketmoqda, setKetmoqda] = useState(false)
  const video = useRef(null)
  const bosildi = useRef(false)
  useEffect(() => {
    // Foiz fon videosining vaqtiga bog'lanadi: osmon.mp4 da bulutlar tarqalib saroy
    // ~8.5 soniyada to'liq ko'rinadi — o'sha lahzagacha ekran «tayyor» bo'lmaydi.
    const REVEAL = 8.5
    const v = video.current
    let yakun = false, zaxira = null, taymer = null
    const bitir = () => {
      if (yakun) return
      yakun = true
      setFoiz(100); v?.pause()   // saroy kadrida qotib qoladi
      if (taymer) clearInterval(taymer)
      if (zaxira) clearTimeout(zaxira)
    }
    const surish = () => {
      if (yakun || !v?.duration) return
      const p = Math.min(1, v.currentTime / REVEAL)
      setFoiz(Math.round((1 - (1 - p) ** 3) * 100))
      if (p >= 1) bitir()
    }
    // Zaxira: video yuklanmasa/ishlamasa 2.5 s ichida eski usuldagi taymerga o'tib, sahifa osilib qolmaydi
    const taymerli = () => {
      if (yakun) return
      const bosh = performance.now()
      taymer = setInterval(() => {
        const p = Math.min(1, (performance.now() - bosh) / 1600)
        setFoiz(Math.round((1 - (1 - p) ** 3) * 100))
        if (p >= 1) bitir()
      }, 30)
    }
    v?.addEventListener('timeupdate', surish)
    v?.addEventListener('error', () => { if (zaxira) clearTimeout(zaxira); taymerli() })
    v?.play?.().catch(() => {})
    zaxira = setTimeout(taymerli, 2500)
    return () => {
      if (zaxira) clearTimeout(zaxira)
      if (taymer) clearInterval(taymer)
      v?.removeEventListener('timeupdate', surish)
      v?.removeEventListener('error', () => {})
    }
  }, [])
  // Avval sahifaning og'ir qismi quriladi (onUygon), tuman esa ikki kadrdan keyin tarqala boshlaydi —
  // qurilishdagi bir lahzalik tutilish tumanning silliq erishiga to'g'ri kelmaydi.
  const kir = () => {
    if (bosildi.current) return
    bosildi.current = true
    onUygon?.()
    requestAnimationFrame(() => requestAnimationFrame(() => { setKetmoqda(true); setTimeout(onTayyor, 1100) }))
  }
  return (
    <div className={`rk-yuklanish ${ketmoqda ? 'rk-ketmoqda' : ''}`}>
      {/* fon: tilla bulutli osmon (osmon.mp4) — «Xush kelibsiz» ekrani sarg'ish pardada; bulutlar tarqalib saroy ko'ringanda to'xtaydi */}
      <video ref={video} className="rk-yuklanish-video" src="/yakun/osmon.mp4" poster="/yakun/osmon.jpg" muted autoPlay playsInline preload="auto" aria-hidden="true" />
      <div className="rk-yuklanish-ichki">
        <Belgi />
        <p className="rk-foiz">{foiz}%</p>
        <span className="rk-foiz-chiziq"><i style={{ transform: `scaleX(${foiz / 100})` }} /></span>
        <p className="rk-foiz-matn">{foiz < 100 ? M.yuklanish.tayyorlanmoqda : M.yuklanish.tayyor}</p>
        <button className="rk-kirish-btn" disabled={foiz < 100} onClick={kir}>
          <b>{M.yuklanish.xush}</b><span>{M.yuklanish.ochish}</span>
        </button>
      </div>
    </div>
  )
}

// EZAZ malika belgisi; atrofidagi nuqtali halqa sekin aylanadi.
function Belgi() {
  return (
    <svg className="rk-belgi" viewBox="-60 -40 640 640" aria-hidden="true">
      <circle className="rk-belgi-halqa" cx="260" cy="280" r="300" fill="none" stroke="currentColor" strokeWidth="10" strokeDasharray="20 52" />
      <path d={BELGI_D} fill="currentColor" />
    </svg>
  )
}

// Ovoz (ixtiyoriy, standart o'chiq): WebAudio'da sintez qilingan yumshoq akkord va tugma ustidagi qisqa «chink».
function tovushYarat() {
  const Sinf = window.AudioContext || window.webkitAudioContext
  if (!Sinf) return null
  const c = new Sinf()
  const asosiy = c.createGain(); asosiy.gain.value = 0; asosiy.connect(c.destination)
  const filtr = c.createBiquadFilter(); filtr.type = 'lowpass'; filtr.frequency.value = 850; filtr.connect(asosiy)
  ;[110, 164.81, 220.4, 329.63].forEach((chastota, i) => {
    const o = c.createOscillator(); o.type = i % 2 ? 'triangle' : 'sine'; o.frequency.value = chastota
    const g = c.createGain(); g.gain.value = 0.05
    const tebr = c.createOscillator(); tebr.frequency.value = 0.07 + i * 0.03
    const tg = c.createGain(); tg.gain.value = 0.03
    tebr.connect(tg); tg.connect(g.gain); o.connect(g); g.connect(filtr); o.start(); tebr.start()
  })
  let yoniq = false
  return {
    yoq: (b) => { yoniq = b; if (b) c.resume(); asosiy.gain.setTargetAtTime(b ? 0.55 : 0, c.currentTime, 0.5) },
    chink: () => {
      if (!yoniq) return
      const o = c.createOscillator(), g = c.createGain(), t = c.currentTime
      o.type = 'sine'; o.frequency.setValueAtTime(1320, t); o.frequency.exponentialRampToValueAtTime(1980, t + 0.09)
      g.gain.setValueAtTime(0.045, t); g.gain.exponentialRampToValueAtTime(0.0001, t + 0.22)
      o.connect(g); g.connect(c.destination); o.start(t); o.stop(t + 0.24)
    },
    yop: () => { c.close().catch(() => {}) },
  }
}

// Kursor: nuqta, yulduzcha uchqun izi, magnitli tugmalar (faqat sichqoncha bor qurilmada).
function Iz({ tovush }) {
  const tuval = useRef(null)
  const nuqta = useRef(null)
  useEffect(() => {
    const c = tuval.current
    if (!c || !window.matchMedia('(pointer: fine)').matches) return undefined
    const x = c.getContext('2d')
    const uchqunlar = []
    let kadr = 0, w = 0, h = 0, mx = -100, my = -100, oldingi = null, magnit = null, ustida = null
    const olcham = () => {
      const d = Math.min(window.devicePixelRatio || 1, 2)
      w = window.innerWidth; h = window.innerHeight
      c.width = w * d; c.height = h * d; x.setTransform(d, 0, 0, d, 0, 0)
    }
    olcham()
    const yulduz = (u) => {
      const s = u.o * u.umr
      x.save(); x.translate(u.x, u.y); x.rotate(u.a); x.globalAlpha = u.umr; x.fillStyle = u.rang
      x.beginPath()
      for (let i = 0; i < 8; i++) { const rad = i % 2 ? s * 0.28 : s, th = (i / 8) * Math.PI * 2; x.lineTo(Math.cos(th) * rad, Math.sin(th) * rad) }
      x.closePath(); x.fill(); x.restore()
    }
    const chiz = () => {
      kadr = 0
      x.clearRect(0, 0, w, h)
      for (let i = uchqunlar.length - 1; i >= 0; i--) {
        const u = uchqunlar[i]
        u.umr -= 0.022; u.x += u.vx; u.y += u.vy; u.vy += 0.03; u.a += 0.05
        if (u.umr <= 0) uchqunlar.splice(i, 1); else yulduz(u)
      }
      if (uchqunlar.length) kadr = requestAnimationFrame(chiz)
    }
    const qoyib = () => { if (magnit) { magnit.style.transform = ''; magnit = null } }
    const surildi = (e) => {
      mx = e.clientX; my = e.clientY
      if (nuqta.current) { nuqta.current.style.transform = `translate3d(${mx}px, ${my}px, 0)`; nuqta.current.style.opacity = '1' }
      const nishon = e.target instanceof Element ? e.target : null
      // Magnit: tugma kursorga 14 px gacha tortiladi
      const m = nishon?.closest('[data-magnit]') || null
      if (m !== magnit) qoyib()
      if (m) {
        const r = m.getBoundingClientRect()
        const dx = chekla((mx - r.left - r.width / 2) * 0.32, -14, 14), dy = chekla((my - r.top - r.height / 2) * 0.32, -14, 14)
        m.style.transform = `translate(${dx.toFixed(1)}px, ${dy.toFixed(1)}px)`
        magnit = m
      }
      // Tugma ustiga kirgandagi ovoz
      const faol = nishon?.closest('a, button, [data-magnit], .rk-karta, input, textarea') || null
      if (faol !== ustida) { ustida = faol; if (faol?.matches('a, button')) tovush.current?.chink() }
      const yol = oldingi ? Math.hypot(mx - oldingi[0], my - oldingi[1]) : 0
      if (yol > 14 && uchqunlar.length < 70) {
        oldingi = [mx, my]
        uchqunlar.push({
          x: mx + (Math.random() - 0.5) * 14, y: my + (Math.random() - 0.5) * 14, vx: (Math.random() - 0.5) * 1.2, vy: -Math.random() * 1.1,
          o: 4 + Math.random() * 7, umr: 1, a: Math.random() * 3, rang: Math.random() < 0.6 ? '#e4c196' : '#fbf6ee',
        })
      } else if (!oldingi) oldingi = [mx, my]
      if (!kadr) kadr = requestAnimationFrame(chiz)
    }
    const chiqdi = () => { qoyib(); if (nuqta.current) nuqta.current.style.opacity = '0' }
    window.addEventListener('resize', olcham)
    window.addEventListener('pointermove', surildi, { passive: true })
    document.documentElement.addEventListener('pointerleave', chiqdi)
    return () => {
      cancelAnimationFrame(kadr); qoyib()
      window.removeEventListener('resize', olcham); window.removeEventListener('pointermove', surildi)
      document.documentElement.removeEventListener('pointerleave', chiqdi)
    }
  }, [tovush])
  return (
    <>
      <canvas className="rk-iz" ref={tuval} aria-hidden="true" />
      <span className="rk-nuqta" ref={nuqta} aria-hidden="true" />
    </>
  )
}

// Server xabarlari o'zbekcha: ruscha sahifada holat kodi bo'yicha ruscha matn (429 — shu raqamdan so'rov allaqachon bor)
const formaXatosi = (x) => {
  if (!M.forma.xatoTelefon) return xatoMatni(x, M.forma.xato)
  const kod = x?.response?.status
  // 400 faqat telefon maydoni xato bo'lganda «telefon» deyiladi (backend ArizaView), qolganida umumiy xabar
  return kod === 429 ? M.forma.xatoQabul : kod === 400 && x.response.data?.telefon ? M.forma.xatoTelefon : M.forma.xato
}

function ArizaForma({ tur }) {
  const azo = tur === 'azo'
  const [f, setF] = useState({ ism: '', telefon: '', salon_nomi: '', xabar: '', sayt: '' })
  const [holat, setHolat] = useState({ turi: '', matn: '' })
  const [yuborilmoqda, setYuborilmoqda] = useState(false)
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })
  const tayyor = f.ism.trim() && /^\+?[0-9 ()-]{7,20}$/.test(f.telefon.trim()) && (azo || f.xabar.trim())
  const yubor = async (e) => {
    e.preventDefault()
    setYuborilmoqda(true); setHolat({ turi: '', matn: '' })
    try {
      await arizaYubor({ ...f, tur, ism: f.ism.trim(), telefon: f.telefon.trim() })
      setHolat({ turi: 'ok', matn: azo ? M.forma.okAzo : M.forma.okXabar })
      setF({ ism: '', telefon: '', salon_nomi: '', xabar: '', sayt: '' })
    } catch (x) {
      setHolat({ turi: 'xato', matn: formaXatosi(x) })
    } finally { setYuborilmoqda(false) }
  }
  return (
    <form className="rk-forma rk-ochil" onSubmit={yubor} noValidate>
      <label>{M.forma.ism}<input value={f.ism} maxLength={200} autoComplete="name" onChange={set('ism')} /></label>
      <label>{M.forma.telefon}<input value={f.telefon} maxLength={20} inputMode="tel" autoComplete="tel" placeholder="+998 90 123 45 67" onChange={set('telefon')} /></label>
      {azo && <label>{M.forma.salon}<input value={f.salon_nomi} maxLength={200} onChange={set('salon_nomi')} /></label>}
      <label>{azo ? M.forma.qoshimcha : M.forma.xabar}
        <textarea value={f.xabar} maxLength={1000} rows={azo ? 2 : 4} onChange={set('xabar')} />
      </label>
      <input className="rk-tuzoq" tabIndex={-1} autoComplete="off" aria-hidden="true" value={f.sayt} onChange={set('sayt')} />
      <button className="rk-tugma" type="submit" disabled={!tayyor || yuborilmoqda}>
        <span>{yuborilmoqda ? M.forma.yuborilmoqda : azo ? M.forma.soroq : M.forma.yuborish}</span>
      </button>
      {holat.matn && <p className={`rk-forma-holat ${holat.turi}`} role="status">{holat.matn}</p>}
    </form>
  )
}
