import { Belgi } from './ZakazQatorlari'
import { HOLATLAR, KartaSarlavha } from './DashMaket'
import { useEffect, useState } from 'react'
import { bugunIso, haftaKuni, kunQosh, oyQisqa } from './kalendar/sana'
import { bandlikXulosa } from './kalendar/bandlik'
import { kalendar, som, zakazSonlari } from '../api'
import { t, tn } from '../lugat'

// Xodim bosh sahifasining grafiklari (egasi, 2026-12-08: Liboslar sahifasidagi 4 karta xodim dashboardiga o'tsin,
// «Hodimning chiroyli dashboard bo'lsin. Grafiklari bilan»). Ma'lumot — /bosh-ekran/ (`liboslar`, `hafta`, `mening`);
// pul summalari yo'q: sotuvchiga salon tushumi ko'rsatilmaydi. Rahbar Dashboard'ining kartalari (`dm-*`) ishlatiladi.

const mlnQisqa = (n) => (n >= 1e6 ? `${(n / 1e6).toLocaleString('uz-UZ', { maximumFractionDigits: 1 })} ${t('mln')}` : som(n))
const kunOy = (s) => (s ? String(s).slice(5, 10).split('-').reverse().join('.') : '')

// «Bugun» paneli — kunning 4 ko'rsatkichi bitta kartada, ingichka ajratgichlar bilan (alohida 4 karta emas).
// Katak bosilsa pastdagi «Bugungi ishlar» jadvaliga suriladi.
export function BugunPanel({ kataklar }) {
  const jadvalga = () => document.getElementById('ish-bugun')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  return (
    <section className="dm-k xd-bugun" aria-label={t("Bugungi ko'rsatkichlar")}>
      {kataklar.map((k) => (
        <button key={k.nom} type="button" className={`xd-bugun-katak${k.xavf ? ' xavf' : ''}`} onClick={jadvalga} aria-label={`${k.nom}: ${k.son}`}>
          <span className={`kpi-plitka ${k.xavf ? 'qizil' : k.rang}`}><Belgi nom={k.ikon} className="kpi-ikon" /></span>
          <span className="xd-bugun-matn">
            <span className="xd-bugun-nom">{k.nom}</span>
            <b>{k.son}</b>
            <small>{k.izoh}</small>
          </span>
        </button>
      ))}
    </section>
  )
}

// Liboslar — Liboslar sahifasidagi 4 ko'rsatkich bitta vidjetda: halqa markazida faol liboslar soni, yonida
// «Ijaraga tayyor», «Mijozda», «Ta'mir va tozalashda» qatorlari (ulush chizig'i bilan); har biri bosilsa Liboslar
// shu holat filtri bilan ochiladi, pastdagi tugma — hamma faol liboslar
export function LiboslarVidjet({ l, onBolim }) {
  const ol = 132, q = 16, r = (ol - q) / 2, C = 2 * Math.PI * r
  const qismlar = HOLATLAR.map(([k]) => (l.jami ? (l[k] / l.jami) * C : 0))
  const boshlar = qismlar.map((_, i) => qismlar.slice(0, i).reduce((x, y) => x + y, 0))
  const foiz = (n) => (l.jami ? Math.round((n * 100) / l.jami) : 0)
  const xizmatda = l.tamirda + l.tozalashda
  const qatorlar = [
    ['katalog:bosh', t('Ijaraga tayyor'), l.bosh, HOLATLAR[0][2], l.jami ? t('faollarning {p}%', { p: foiz(l.bosh) }) : t("hali libos yo'q")],
    ['katalog:mijozda', t('Mijozda'), l.mijozda, HOLATLAR[1][2], l.yaqin_qaytish ? t('eng yaqin qaytishi {sana}', { sana: kunOy(l.yaqin_qaytish) }) : t('hammasi salonda')],
    ['katalog:xizmatda', t("Ta'mir va tozalashda"), xizmatda, HOLATLAR[3][2], t("ta'mir {a} · tozalash {b}", { a: l.tamirda, b: l.tozalashda })],
  ]
  return (
    <section className="dm-k xd-libos" aria-label={t('Liboslar holati')}>
      <KartaSarlavha nom={t('Liboslar holati')} izoh={t("Faol liboslar hozir qayerda: bo'sh (ijaraga tayyor), mijozda, tozalashda, ta'mirda")} />
      <div className="xd-libos-ichi">
        <svg className="xd-halqa" viewBox={`0 0 ${ol} ${ol}`} role="img"
          aria-label={tn(l.jami, 'Liboslar holati, jami {n} ta: {qismlar}', { qismlar: HOLATLAR.map(([k, n]) => `${n} ${l[k]}`).join(', ') })}>
          <circle cx={ol / 2} cy={ol / 2} r={r} fill="none" strokeWidth={q} className="dm-halqa-iz" />
          {HOLATLAR.map(([k, , rang], i) => (qismlar[i] > 0 && (
            <circle key={k} cx={ol / 2} cy={ol / 2} r={r} fill="none" strokeWidth={q} style={{ stroke: rang, color: rang }} className="dm-halqa-qism"
              strokeDasharray={`${Math.max(0.5, qismlar[i] - 2)} ${C}`} strokeDashoffset={-boshlar[i]} transform={`rotate(-90 ${ol / 2} ${ol / 2})`} />
          )))}
          <text x="50%" y="50%" textAnchor="middle" className="xd-halqa-son">{l.jami}</text>
          <text x="50%" y="64%" textAnchor="middle" className="xd-halqa-izoh">{tn(l.jami, 'faol libos')}</text>
        </svg>
        <ul className="xd-libos-qatorlar">
          {qatorlar.map(([yol, nom, son, rang, izoh]) => (
            <li key={yol}>
              <button type="button" className="xd-libos-qator" onClick={() => onBolim?.(yol)} aria-label={`${nom}: ${son}`}>
                <span className="xd-libos-bosh"><i style={{ background: rang }} aria-hidden="true" /><span>{nom}</span><b>{son}</b></span>
                <span className="xd-ulush" aria-hidden="true"><span style={{ width: `${foiz(son)}%`, background: rang }} /></span>
                <small>{izoh}</small>
              </button>
            </li>
          ))}
        </ul>
      </div>
      <button type="button" className="xd-libos-hammasi" onClick={() => onBolim?.('katalog:liboslar')}>
        <span>{t('Faol liboslar')}: <b>{l.jami}</b></span>
        <span className="xd-libos-ijara">{t("o'rtacha ijara {s}", { s: mlnQisqa(l.ortacha_ijara) })}</span>
        <span aria-hidden="true" className="xd-strelka">›</span>
      </button>
    </section>
  )
}

// Bugundan 7 kun: har kuni nechta zakaz beriladi (tilla) va qaytadi (krem) — ish yukini oldindan ko'rish uchun
export function HaftalikIsh({ hafta }) {
  const maks = Math.max(1, ...hafta.flatMap((k) => [k.olib, k.qaytar]))
  const jamiOlib = hafta.reduce((s, k) => s + k.olib, 0)
  const jamiQaytar = hafta.reduce((s, k) => s + k.qaytar, 0)
  // ostida qisqa hafta kuni va sana raqami («Du 8»); bugun ajratilgan (rang va ramka), ekran o'quvchiga «Bugun» / «Ertaga»
  const kunNomi = (k, i) => (i === 0 ? t('Bugun') : i === 1 ? t('Ertaga') : haftaKuni((new Date(`${k.sana}T00:00:00`).getDay() + 6) % 7))
  const kunQisqa = (k) => haftaKuni((new Date(`${k.sana}T00:00:00`).getDay() + 6) % 7, true)
  const balandlik = (n) => ({ height: `calc((100% - 18px) * ${n / maks})` })
  return (
    <section className="dm-k xd-hafta" aria-label={t('7 kunlik ish')}>
      <KartaSarlavha nom={t('7 kunlik ish')} izoh={t("Bugundan boshlab har kuni nechta zakaz beriladi va qaytariladi — tayyorgarlikni oldindan rejalang")}>
        <span className="dm-jami">{t('Beriladi')}: <b>{jamiOlib}</b> · {t('Qaytadi')}: <b>{jamiQaytar}</b></span>
      </KartaSarlavha>
      <div className="xd-ustunlar" role="img"
        aria-label={hafta.map((k, i) => `${kunNomi(k, i)}: ${t('beriladi {a}, qaytadi {b}', { a: k.olib, b: k.qaytar })}`).join('; ')}>
        {hafta.map((k, i) => (
          <div key={k.sana} className={`xd-kun${i === 0 ? ' bugun' : ''}`} title={`${kunOy(k.sana)}: ${t('beriladi {a}, qaytadi {b}', { a: k.olib, b: k.qaytar })}`}>
            <span className="xd-juft">
              <span className="xd-ustun-joy"><span className="xd-son">{k.olib || ''}</span><span className="xd-ustun olib" style={balandlik(k.olib)} /></span>
              <span className="xd-ustun-joy"><span className="xd-son">{k.qaytar || ''}</span><span className="xd-ustun qaytar" style={balandlik(k.qaytar)} /></span>
            </span>
            <span className="xd-kun-nom" aria-hidden="true">{kunQisqa(k)}<b>{Number(k.sana.slice(8, 10))}</b></span>
          </div>
        ))}
      </div>
      <p className="xd-legenda"><span><i className="olib" aria-hidden="true" />{t('Beriladi')}</span><span><i className="qaytar" aria-hidden="true" />{t('Qaytadi')}</span></p>
    </section>
  )
}

// Shu xodim olgan zakazlar oyma-oy (6 oy): birinchi to'lovi shu oyda olingan zakaz. Chiziqli grafik (boshqa
// vidjetlardan farqli shakl); oxirgi nuqta — joriy, tugamagan oy (unga chiziq uzuq-uzuq)
export function MeningZakazlarim({ mening }) {
  const maks = Math.max(1, ...mening.map((m) => m.zakazlar))
  const buOy = mening[mening.length - 1]?.zakazlar || 0
  const otgan = mening[mening.length - 2]?.zakazlar || 0
  const oyNomi = (m) => oyQisqa(Number(m.oy.slice(5)) - 1)
  const E = 320, B = 150, chap = 16, ong = 16, tep = 22, past = 8
  const x = (i) => chap + (i * (E - chap - ong)) / Math.max(1, mening.length - 1)
  const y = (v) => tep + (1 - v / maks) * (B - tep - past)
  const nuqtalar = mening.map((m, i) => [x(i), y(m.zakazlar)])
  const n = nuqtalar.length
  const yol = (arr) => arr.map(([a, b], i) => `${i ? 'L' : 'M'}${a.toFixed(1)} ${b.toFixed(1)}`).join(' ')
  const toliq = nuqtalar.slice(0, Math.max(1, n - 1))
  const maydon = `${yol(nuqtalar)} L${x(n - 1).toFixed(1)} ${B} L${x(0).toFixed(1)} ${B} Z`
  return (
    <section className="dm-k xd-mening" aria-label={t('Mening zakazlarim')}>
      <KartaSarlavha nom={t('Mening zakazlarim')} izoh={t("Siz rasmiylashtirgan zakazlar: birinchi to'lovi (avans) olingan oy bo'yicha. Oxirgi ustun — joriy, hali tugamagan oy")} />
      <div className="xd-mening-bosh">
        <b>{buOy}</b>
        <span>{t('Bu oy')}<small>{t("o'tgan oy")}: {otgan}</small></span>
      </div>
      <div className="xd-chiziq">
        <svg viewBox={`0 0 ${E} ${B}`} role="img" aria-label={mening.map((m) => `${oyNomi(m)} ${tn(m.zakazlar, '{n} ta')}`).join(', ')}>
          <defs>
            <linearGradient id="xd-maydon" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0" stopColor="var(--tilla)" stopOpacity=".32" />
              <stop offset="1" stopColor="var(--tilla)" stopOpacity="0" />
            </linearGradient>
          </defs>
          {[0.5, 1].map((u) => <line key={u} x1={chap} x2={E - ong} y1={y(maks * u)} y2={y(maks * u)} className="xd-chiziq-tor" />)}
          <path d={maydon} fill="url(#xd-maydon)" />
          <path d={yol(toliq)} className="xd-chiziq-yol" />
          {n > 1 && <path d={yol(nuqtalar.slice(n - 2))} className="xd-chiziq-yol joriy" />}
          {mening.map((m, i) => (
            <g key={m.oy} className={i === n - 1 ? 'joriy' : ''}>
              <title>{`${m.oy}${i === n - 1 ? ` (${t('joriy oy, tugamagan')})` : ''}: ${tn(m.zakazlar, '{n} ta')}`}</title>
              <circle cx={nuqtalar[i][0]} cy={nuqtalar[i][1]} r="4.5" className="xd-nuqta" />
              <text x={nuqtalar[i][0]} y={nuqtalar[i][1] - 9} textAnchor="middle" className="xd-nuqta-son">{m.zakazlar}</text>
            </g>
          ))}
        </svg>
        <div className="xd-oylar" aria-hidden="true">
          {mening.map((m, i) => <span key={m.oy} className={i === n - 1 ? 'joriy' : ''}>{oyNomi(m)}</span>)}
        </div>
      </div>
    </section>
  )
}

// Bandlik (7 kun) — Bandlik kalendari tepasidagi 4 ko'rsatkich grafik bilan (egasi, 2026-12-09: «4 tani dashboardga qo'sh
// grafiklar bilan»): chapda yarim halqa (band ulushi) va 3 son, o'ngda har kun liboslar qanday bandligi — 100% ustun
// (avansli bron, vaqtinchalik, tozalash kuni, bo'sh). Ma'lumot — /bronlar/kalendar/ (bugundan 7 kun), 1 daqiqada yangilanadi
const BANDLIK_QISM = [['band', t('Bron'), 'var(--holat-bosh)'], ['vaqt', t('Vaqtinchalik'), 'var(--holat-mijozda)'], ['bufer', t('Tozalash kuni'), '#8E8378']]
// xodim: ustun — bo'sh liboslar (tilla), ustida band bo'lganlar (bron, vaqtinchalik, tozalash — kulrang)
const XODIM_QISM = [['bosh', t("Bo'sh — berish mumkin"), 'var(--holat-bosh)'], ['band_hammasi', t('Band'), '#6F665E']]
// `xodim` — sotuvchiga faqat ishiga keraklisi (egasi, 2026-12-09: «hodimga faqat keraklisini ber»): har kuni nechta libos
// bo'sh (berish mumkin) va avansi olinmagan vaqtinchalik bronlar; band foizi va libos-kunlar — rahbarniki,
// tozalash/ta'mir — «Liboslar holati»da bor
export function BandlikVidjet({ onBolim, xodim = false }) {
  const [x, setX] = useState(null)
  // xodim eslatmasi «N ta vaqtinchalik bron» bosilsa Zakazlar → «Vaqtinchalik» ochiladi: son o'sha yorliqniki (hamma
  // vaqtinchalik bron). Avval 7 kunlik kalendardagisi edi — keyingi haftadan keyingi bronlar sanalmay, ro'yxatda ko'proq chiqardi
  const [vaqtSoni, setVaqtSoni] = useState(0)
  useEffect(() => {
    let bekor = false
    const yukla = () => {
      const kunlar = Array.from({ length: 7 }, (_, i) => kunQosh(bugunIso(), i))
      kalendar(kunlar[0], kunlar[6]).then((rows) => { if (!bekor) setX(bandlikXulosa(rows, kunlar)) }).catch(() => {})
      if (xodim) zakazSonlari({}).then((s) => { if (!bekor) setVaqtSoni(s.vaqtinchalik || 0) }).catch(() => {})
    }
    yukla()
    const taymer = setInterval(yukla, 60000)
    return () => { bekor = true; clearInterval(taymer) }
  }, [xodim])
  if (!x) return null
  // yarim halqa: 180° yoy, band ulushi tilla
  const R = 54, yoy = Math.PI * R, qism = (x.foiz / 100) * yoy
  const kunQ = (s) => haftaKuni((new Date(`${s}T00:00:00`).getDay() + 6) % 7, true)
  const ulush = (n) => (x.libos ? (n * 100) / x.libos : 0)
  const sonlar = [
    ['bajarildi', t("Bo'sh libos-kunlar"), x.bosh, t('7 kunda berish mumkin'), 'yashil'],
    ['soat', t('Vaqtinchalik bron'), x.vaqt, t('avans hali olinmagan'), 'sariq'],
    ['tamir', t("Tozalash va ta'mir"), x.tozalash + x.tamir, t("tozalash {a} · ta'mir {b}", { a: x.tozalash, b: x.tamir }), 'kok'],
  ]
  const ustunlar = (
    <div className="xd-bandlik-ong">
      <div className="xd-bandlik-ustunlar" role="img"
        aria-label={x.kunbay.map((k) => t("{kun}: bron {a}, vaqtinchalik {b}, tozalash {c}, bo'sh {d}", { kun: kunOy(k.sana), a: k.band, b: k.vaqt, c: k.bufer, d: k.bosh })).join('; ')}>
        {x.kunbay.map((k, i) => (
          <div key={k.sana} className={`xd-bk${i === 0 ? ' bugun' : ''}`} title={`${kunOy(k.sana)}: ${t("bron {a}, vaqtinchalik {b}, tozalash {c}, bo'sh {d}", { a: k.band, b: k.vaqt, c: k.bufer, d: k.bosh })}`}>
            <span className="xd-son">{xodim ? k.bosh : x.libos ? `${Math.round(ulush(k.band + k.vaqt))}%` : ''}</span>
            <span className="xd-bk-ustun">
              {(xodim ? XODIM_QISM : BANDLIK_QISM).map(([kl, , rang]) => {
                const n = kl === 'band_hammasi' ? k.band + k.vaqt + k.bufer : k[kl]
                return n > 0 && <span key={kl} className={`xd-bk-qism ${kl}`} style={{ height: `${ulush(n)}%`, background: rang }} />
              })}
            </span>
            <span className="xd-kun-nom" aria-hidden="true">{kunQ(k.sana)}<b>{Number(k.sana.slice(8, 10))}</b></span>
          </div>
        ))}
      </div>
      <p className="xd-legenda">
        {(xodim ? XODIM_QISM : BANDLIK_QISM).map(([kl, nom, rang]) => <span key={kl}><i style={{ background: rang }} aria-hidden="true" />{nom}</span>)}
        {!xodim && <span><i className="bosh" aria-hidden="true" />{t("Bo'sh")}</span>}
      </p>
    </div>
  )
  const kalendarga = (
    <button type="button" className="xd-libos-hammasi" onClick={() => onBolim?.('kalendar')}>
      <span>{t('Bandlik kalendari')}</span>
      <span className="xd-libos-ijara">{t("qaysi libos qachon band")}</span>
      <span aria-hidden="true" className="xd-strelka">›</span>
    </button>
  )
  if (xodim) {
    return (
      <section className="dm-k xd-bandlik xodim" aria-label={t("Bo'sh liboslar · 7 kun")}>
        <KartaSarlavha nom={t("Bo'sh liboslar · 7 kun")} izoh={t("Bugundan 7 kun: har kuni nechta libos bo'sh — mijozga shu kunlarga berish mumkin. Ustun ustidagi son — bo'sh liboslar")} />
        {vaqtSoni > 0 && (
          <button type="button" className="xd-vaqt-eslatma" onClick={() => onBolim?.('zakazlar:vaqtinchalik')}>
            <span className="kpi-plitka sariq"><Belgi nom="soat" className="kpi-ikon" /></span>
            <span><b>{tn(vaqtSoni, '{n} ta vaqtinchalik bron')}</b><small>{t("avans hali olinmagan — mijozga eslating")}</small></span>
            <span aria-hidden="true" className="xd-strelka">›</span>
          </button>
        )}
        {ustunlar}
        {kalendarga}
      </section>
    )
  }
  return (
    <section className="dm-k xd-bandlik" aria-label={t('Bandlik')}>
      <KartaSarlavha nom={t('Bandlik · 7 kun')} izoh={t("Bugundan 7 kun: liboslarning necha foizi bron qilingan, nechta libos-kun bo'sh (berish mumkin), avansi olinmagan vaqtinchalik bronlar va hozir tozalash yoki ta'mirdagi liboslar")} />
      <div className="xd-bandlik-ichi">
        <div className="xd-bandlik-chap">
          <svg className="xd-yarim" viewBox="0 0 132 74" role="img" aria-label={t('Band: {p}%', { p: x.foiz })}>
            <path d="M12 66 A54 54 0 0 1 120 66" className="dm-halqa-iz" fill="none" strokeWidth="14" strokeLinecap="round" />
            {x.foiz > 0 && <path d="M12 66 A54 54 0 0 1 120 66" fill="none" strokeWidth="14" strokeLinecap="round" className="xd-yarim-qism"
              strokeDasharray={`${Math.max(1, qism)} ${yoy}`} />}
            <text x="66" y="56" textAnchor="middle" className="xd-yarim-son">{x.foiz}%</text>
          </svg>
          <p className="xd-yarim-nom"><b>{t('Band')}</b> {tn(x.libos, '{n} libosdan')}</p>
          <ul className="xd-bandlik-sonlar">
            {sonlar.map(([ikon, nom, son, izoh, rang]) => (
              <li key={nom}><span className={`kpi-plitka ${rang}`}><Belgi nom={ikon} className="kpi-ikon" /></span>
                <span><small>{nom}</small><b>{son}</b><em>{izoh}</em></span></li>
            ))}
          </ul>
        </div>
        {ustunlar}
      </div>
      {kalendarga}
    </section>
  )
}

export function XodimGrafiklar({ d, onBolim }) {
  if (!d?.liboslar) return null
  return (
    <div className="xd-grafiklar">
      <LiboslarVidjet l={d.liboslar} onBolim={onBolim} />
      <HaftalikIsh hafta={d.hafta} />
      <MeningZakazlarim mening={d.mening} />
      <BandlikVidjet onBolim={onBolim} xodim />
    </div>
  )
}
