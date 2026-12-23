import { useEffect, useId, useRef, useState } from 'react'
import { som } from '../api'
import { t, tn } from '../lugat'
import { oyQisqa } from './kalendar/sana'
import StandartRasm from './StandartRasm'
import ulushlar from '../ulushlar'

// Rahbar Dashboard'ining maket (2026-12-02, egasi yuborgan uch rasm: kompyuter, planshet, telefon) bloklari.
// Hamma raqam — haqiqiy ma'lumot (`/api/dashbord/panel/`): maketdagi tizimda yo'q ko'rsatkichlar (mijoz qoniqishi,
// «tayyorlanmoqda/yetkazilmoqda», tuman xaritasi) o'ylab topilmagan — o'rniga bor ma'lumot qo'yilgan.

export const qisqa = (n) => {
  const a = Math.abs(n || 0)
  // mlrd — bitta kasr («1.3 mlrd», mln dagidek): planshetda to'rt KPI bir qatorda, karta tor (2026-12-03). Hamma joyda shunday:
  // KPI, halqa markazi, reja qatori, filiallar ro'yxati
  if (a >= 1e9) return `${(n / 1e9).toLocaleString('uz-UZ', { maximumFractionDigits: 1 })} ${t('mlrd')}`
  if (a >= 1e6) return `${(n / 1e6).toLocaleString('uz-UZ', { maximumFractionDigits: a >= 1e8 ? 0 : 1 })} ${t('mln')}`
  if (a >= 1e3) return `${Math.round(n / 1e3)} ${t('ming')}`
  return String(n || 0)
}

const YOLLAR = {
  sumka: <><path d="M6 7h12l1 13H5L6 7Z" /><path d="M9 9V6a3 3 0 0 1 6 0v3" /></>,
  qatlam: <><path d="m12 3 9 5-9 5-9-5 9-5Z" /><path d="m3 13 9 5 9-5" /></>,
  foiz: <><path d="M19 5 5 19" /><circle cx="7" cy="7" r="2.5" /><circle cx="17" cy="17" r="2.5" /></>,
  odamlar: <><circle cx="9" cy="8" r="3.5" /><path d="M2 21a7 7 0 0 1 14 0" /><path d="M16 4.5a3.5 3.5 0 0 1 0 7M22 21a7 7 0 0 0-4-6.3" /></>,
  osish: <><path d="M22 7l-8.5 8.5-5-5L2 17" /><path d="M16 7h6v6" /></>,
  ustun: <><path d="M5 20V12M12 20V5M19 20v-9" /></>,
  bron: <><rect x="3" y="5" width="18" height="16" rx="2" /><path d="M3 10h18M8 3v4M16 3v4" /><path d="m9 15 2 2 4-4" /></>,
  libos: <><path d="M9 3c1 1.5 2 2 3 2s2-.5 3-2M9 3 8 6l2 6h4l2-6-1-3" /><path d="M10 12c-1 4-3 7-6 9 3 1 5 1.5 8 1.5s5-.5 8-1.5c-3-2-5-5-6-9" /></>,
  soat: <><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" /></>,
  qaytish: <><path d="M3 12a9 9 0 0 1 15.5-6.3L21 8" /><path d="M21 3v5h-5" /><path d="M21 12a9 9 0 0 1-15.5 6.3L3 16" /><path d="M3 21v-5h5" /></>,
  joy: <><path d="M12 21s7-6.2 7-11.5a7 7 0 0 0-14 0C5 14.8 12 21 12 21Z" /><circle cx="12" cy="9.5" r="2.5" /></>,
  bino: <><path d="M4 21V8l8-5 8 5v13" /><path d="M9 21v-6h6v6M3 21h18" /><path d="M9 10h.01M15 10h.01" /></>,
  kalendar: <><rect x="3" y="5" width="18" height="16" rx="2" /><path d="M3 10h18M8 3v4M16 3v4" /></>,
}
export const Belgi = ({ nom, className = 'dm-belgi' }) => (
  <svg className={className} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    {YOLLAR[nom]}
  </svg>
)

// O'zgarish belgisi (oldingi teng davrga nisbatan); oldingi 0 — foiz ma'nosiz
export function Ozgarish({ foiz, oldingi, birlik = '%', teskari = false, pill = false }) {
  const p = pill ? ' pill' : ''
  if (foiz == null) return oldingi === 0 ? <span className={`dm-oz${p}`}>{t('yangi')}</span> : null
  const yaxshi = teskari ? foiz < 0 : foiz > 0
  const tur = foiz === 0 ? '' : yaxshi ? ' osdi' : ' tushdi'
  // Oldingi davr juda kichik bo'lsa (masalan 100 000 → 12,5 mln) «+12350%» o'qib bo'lmaydi — «125 barobar» deb ko'rsatiladi
  const barobar = birlik === '%' && foiz >= 900
  // yo'nalishni strelka ko'rsatadi — son ishorasiz (avval «↓ -90%», «↑ +10 p.p.» ikki marta aytardi)
  const matn = barobar ? t('{n} barobar', { n: Math.round(foiz / 100 + 1) }) : `${Math.abs(foiz)}${birlik}`
  return <span className={`dm-oz${tur}${p}`} title={barobar ? t('Oldingi davrda juda kam edi: +{f}%', { f: foiz }) : undefined}>{foiz > 0 ? '↑' : foiz < 0 ? '↓' : '='} {matn}</span>
}

// Kichik chiziq (KPI kartasi o'ngida): davr boshidan yig'ilib boruvchi qiymat, tilla nur bilan; `oldingi` — oldingi
// davrning xuddi shunday chizig'i (xira, uzuq): pasaygan davrda ham chiziq ko'tariladi, oldingisidan pastligi ko'rinsin
function Uchqun({ qator, oldingi }) {
  const id = useId().replace(/:/g, '')
  const W = 96, H = 40
  const n = qator.length
  if (n < 2) return null
  const ikki = oldingi?.length === n && oldingi.some((v) => v > 0)
  const maks = Math.max(1, ...qator, ...(ikki ? oldingi : []))
  const nuqtalar = (a) => a.map((v, i) => [(i * W) / (n - 1), H - 4 - (Math.max(0, v) / maks) * (H - 8)])
  // har nuqtada gorizontal urinma — chiziq nuqtalardan oshib ketmaydi (monoton)
  const yol = (pts) => pts.map((p, i) => {
    if (i === 0) return `M${p[0].toFixed(1)},${p[1].toFixed(1)}`
    const o = pts[i - 1], mx = (o[0] + p[0]) / 2
    return `C${mx.toFixed(1)},${o[1].toFixed(1)} ${mx.toFixed(1)},${p[1].toFixed(1)} ${p[0].toFixed(1)},${p[1].toFixed(1)}`
  }).join(' ')
  const d = yol(nuqtalar(qator))
  return (
    <svg className="dm-uchqun" viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="none" aria-hidden="true">
      <defs>
        <linearGradient id={`u${id}`} x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="var(--tilla)" stopOpacity=".38" /><stop offset="100%" stopColor="var(--tilla)" stopOpacity="0" /></linearGradient>
      </defs>
      {ikki && <path d={yol(nuqtalar(oldingi))} fill="none" vectorEffect="non-scaling-stroke" className="dm-uchqun-oldingi" />}
      <path d={`${d} L${W},${H} L0,${H} Z`} fill={`url(#u${id})`} />
      <path d={d} fill="none" stroke="var(--tilla)" strokeWidth="2" vectorEffect="non-scaling-stroke" className="dm-uchqun-chiziq" />
    </svg>
  )
}

export function Kpi({ ikon, nom, qiymat, birlik, oz, qator, oldingi, izoh, title, onClick }) {
  const Teg = onClick ? 'button' : 'div'
  return (
    <Teg type={onClick ? 'button' : undefined} className="dm-k dm-kpi" title={title} onClick={onClick}>
      <span className="dm-kpi-ikon"><Belgi nom={ikon} /></span>
      <span className="dm-kpi-matn">
        <span className="dm-kpi-nom">{nom}</span>
        <b className="dm-kpi-son">{qiymat}{birlik && <small> {birlik}</small>}</b>
        {/* kichik grafik — o'zgarish yonida, o'ngda (maketdagidek); katta raqam bilan ustma-ust tushmaydi */}
        <span className="dm-kpi-pas">{oz}{izoh && <small>{izoh}</small>}{qator && <Uchqun qator={qator} oldingi={oldingi} />}</span>
      </span>
    </Teg>
  )
}

// Sarlavhadagi (i) — bosiladigan tugma. Avval faqat `title` edi: telefonda bosilganda hech narsa chiqmasdi (egasi,
// 2026-12-03). Endi bosilganda izoh ochiladi; boshqa istalgan joyga (izohning o'ziga ham) bosilsa yoki Esc — yopiladi;
// kompyuterda sichqoncha olib borilganda ham ko'rinadi. Izoh sarlavha ostida, karta ichida (suriladigan qatorda
// kesilmaydi); ekran o'quvchiga ochilganda o'qiladi (`role=status` doim joyida, ochilganda to'ladi).
function IzohBelgi({ matn, nom }) {
  const [ochiq, setOchiq] = useState(false)  // false | 'ustida' (sichqoncha ustida) | 'bosildi'
  const tugma = useRef(null)
  useEffect(() => {
    if (!ochiq) return undefined
    // izoh grafik tugmalarini yopib turadi — unga bosish ham yopadi, ostidagini ishlatish uchun ikkinchi bosish kerak
    const tashqari = (e) => { if (!tugma.current?.contains(e.target)) setOchiq(false) }
    const esc = (e) => { if (e.key === 'Escape') setOchiq(false) }
    document.addEventListener('pointerdown', tashqari)
    document.addEventListener('keydown', esc)
    return () => { document.removeEventListener('pointerdown', tashqari); document.removeEventListener('keydown', esc) }
  }, [ochiq])
  return (
    // ustiga kelish — faqat sichqoncha: iPhone'da bosish ham «ustiga kelish» hosil qiladi va u ko'rinishni o'zgartirsa
    // Safari bosishni yutib yuboradi (yopish uchun ikki marta bosish kerak bo'lardi)
    <span className="dm-i-joy" onPointerEnter={(e) => e.pointerType === 'mouse' && setOchiq((o) => o || 'ustida')}
      onPointerLeave={(e) => e.pointerType === 'mouse' && setOchiq((o) => (o === 'ustida' ? false : o))}>
      <button ref={tugma} type="button" className="dm-i" aria-label={nom ? t('Izoh: {nom}', { nom }) : t('Izoh')} aria-expanded={Boolean(ochiq)}
        onClick={() => setOchiq((o) => (o === 'bosildi' ? false : 'bosildi'))}>i</button>
      <span className="dm-i-matn" role="status">{ochiq && matn}</span>
    </span>
  )
}

// `nomMatn` — (i) tugmasining nomi ekran o'quvchi uchun, `nom` matn bo'lmasa (masalan, birlik qo'shilgan sarlavha)
export function KartaSarlavha({ nom, nomMatn, izoh, children }) {
  return (
    <div className="dm-sarlavha">
      <h3>{nom}{izoh && <IzohBelgi matn={izoh} nom={nomMatn || (typeof nom === 'string' ? nom : '')} />}</h3>
      {children}
    </div>
  )
}

// Kategoriyalar ranglari: tilla, kumush, to'q tilla, kulrang (qorong'i shisha ustida bir-biridan ajraladi; legendada nom va foiz ham bor)
const TUZILMA_RANG = ['#F3BF70', '#E9E6E0', '#B9833A', '#8E939D']
// Kategoriya nomiga qarab belgi (maketdagidek): to'y/oq — kelin libosi, kechki — kechki libos, milliy — naqsh, aksessuar — kamon
const KATEGORIYA_BELGI = {
  toy: <><path d="M9 3c1 1.4 2 2 3 2s2-.6 3-2" /><path d="M9 3 8.4 6.5 10 11h4l1.6-4.5L15 3" /><path d="M10 11c-1.5 4-4 7.5-6.5 10h17c-2.5-2.5-5-6-6.5-10" /></>,
  kechki: <><path d="M10 3h4l-.5 4 1.5 4H9l1.5-4L10 3Z" /><path d="M9 11c-.5 4-1.5 7.5-3.5 10h13c-2-2.5-3-6-3.5-10" /></>,
  milliy: <><circle cx="12" cy="12" r="3" /><path d="M12 3v3M12 18v3M3 12h3M18 12h3M5.6 5.6l2.1 2.1M16.3 16.3l2.1 2.1M5.6 18.4l2.1-2.1M16.3 7.7l2.1-2.1" /></>,
  aksessuar: <><path d="M12 12 4 7v10l8-5Z" /><path d="m12 12 8-5v10l-8-5Z" /><circle cx="12" cy="12" r="1.6" /></>,
}
const kategoriyaBelgisi = (nomi = '') => {
  const n = nomi.toLowerCase()
  if (/aksess|kamon|toj|fata/.test(n)) return KATEGORIYA_BELGI.aksessuar
  if (/milliy|atlas|adras/.test(n)) return KATEGORIYA_BELGI.milliy
  if (/kechki|vecher|ziyofat/.test(n)) return KATEGORIYA_BELGI.kechki
  return KATEGORIYA_BELGI.toy
}


export function Tuzilma({ t: tz, kun }) {
  const id = useId().replace(/:/g, '')
  const ulush = ulushlar(tz.qator.map((x) => x.summa), tz.jami)
  const ol = 168, q = 26, r = (ol - q) / 2, C = 2 * Math.PI * r
  // har qism uzunligi va boshlanishi (oldingilari yig'indisi) — oldindan hisoblanadi, chizishda o'zgaruvchi qayta yozilmaydi
  const uzlar = tz.qator.map((x) => (x.summa / tz.jami) * C)
  const boshlar = uzlar.map((_, i) => uzlar.slice(0, i).reduce((a, b) => a + b, 0))
  return (
    <section className="dm-k dm-tuzilma" aria-label={t('Ijara tuzilmasi')}>
      <KartaSarlavha nom={t('Ijara tuzilmasi')} izoh={tn(kun, "Oxirgi {n} kundagi yangi zakazlar (birinchi to'lovi shu davrda olingan) liboslari — kategoriyalar bo'yicha ijara narxi. Eski zakazning qoldiq to'lovi bu yerga kirmaydi; kassa tushumi emas: bitta to'lov kategoriyalarga bo'linmaydi")} />
      {tz.jami === 0 ? <p className="dm-bosh">{t("Bu davrda yangi zakaz yo'q.")}</p> : (
        <div className="dm-tuzilma-ichi">
          <svg className="dm-halqa" width={ol} height={ol} viewBox={`0 0 ${ol} ${ol}`} role="img"
            aria-label={t('Ijara tuzilmasi, jami {s}: {qismlar}', { s: som(tz.jami), qismlar: tz.qator.map((x, i) => `${x.nomi} ${ulush[i]}%`).join(', ') })}>
            <defs><filter id={`tn${id}`} x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="4" /></filter></defs>
            <circle cx={ol / 2} cy={ol / 2} r={r} fill="none" strokeWidth={q} className="dm-halqa-iz" />
            <circle cx={ol / 2} cy={ol / 2} r={r} fill="none" strokeWidth={q} stroke="var(--tilla)" opacity=".42" filter={`url(#tn${id})`} />
            {tz.qator.map((x, i) => (
              <circle key={x.nomi} cx={ol / 2} cy={ol / 2} r={r} fill="none" stroke={TUZILMA_RANG[i]} strokeWidth={q}
                strokeDasharray={`${Math.max(0.5, uzlar[i] - 2.5)} ${C}`} strokeDashoffset={-boshlar[i]} transform={`rotate(-90 ${ol / 2} ${ol / 2})`}
                className="dm-halqa-qism" />
            ))}
            <text x="50%" y="46%" textAnchor="middle" className="dm-halqa-son">{qisqa(tz.jami)}</text>
            <text x="50%" y="60%" textAnchor="middle" className="dm-halqa-izoh">{t("so'm")}</text>
          </svg>
          {/* bir qatorda: belgi, nom, summa (foiz) — maketdagidek */}
          <ul className="dm-legenda">
            {tz.qator.map((x, i) => (
              <li key={x.nomi} title={`${x.nomi}: ${som(x.summa)}`}>
                <svg className="dm-kat-belgi" viewBox="0 0 24 24" fill="none" stroke={TUZILMA_RANG[i]} strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                  {kategoriyaBelgisi(x.nomi)}
                </svg>
                <span className="dm-leg-nom">{x.nomi}</span>
                <b>{qisqa(x.summa)}</b>
                <small>({ulush[i]}%)</small>
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  )
}

// Liboslar holati (egasining yangi maketi, 2026-12-02: «Bugungi nazorat» dan yuqori bloklarga): halqa, markazda faol liboslar
// soni, legendada holat, soni va ulushi. `children` — ostidagi oxirgi sanoq qatori.
// Ranglar — maketdagidek (egasi, 2026-12-03): bo'sh — tilla, mijozda — krem, tozalashda — kulrang, ta'mirda — qizil. Faqat shu
// halqa uchun: boshqa sahifalardagi holat belgilari (`--h-*` tokenlari) o'zgarmaydi. Maketdan o'lchangan va dataviz
// tekshiruvidan o'tgan (qorong'i karta foni #1E1712): qo'shni qismlar oddiy ko'zda ΔE ≥ 17, rang ajratolmaslikda ≥ 12, fonga
// kontrast ≥ 3:1; krem va kulrang ataylab xira (asosiy urg'u — tilla). Holat rang bilan yolg'iz emas — legendada nom va son bor.
export const HOLATLAR = [['bosh', t("Bo'sh"), 'var(--holat-bosh)'], ['mijozda', t('Mijozda'), 'var(--holat-mijozda)'],
  ['tozalashda', t('Tozalashda'), '#B8AFA6'], ['tamirda', t("Ta'mirda"), '#E4604E']]
export function LiboslarHolati({ l, children }) {
  const ol = 140, q = 20, r = (ol - q) / 2, C = 2 * Math.PI * r
  const qismlar = HOLATLAR.map(([k]) => (l.jami ? (l[k] / l.jami) * C : 0))
  const boshlar = qismlar.map((_, i) => qismlar.slice(0, i).reduce((a, b) => a + b, 0))
  const ul = ulushlar(HOLATLAR.map(([k]) => l[k]), l.jami)  // yig'indi 100%
  return (
    <section className="dm-k dm-holat" aria-label={t('Liboslar holati')}>
      <KartaSarlavha nom={t('Liboslar holati')} izoh={t("Faol liboslar hozir qayerda: bo'sh (ijaraga tayyor), mijozda, tozalashda, ta'mirda")} />
      <div className="dm-tuzilma-ichi">
        <svg className="dm-halqa" width={ol} height={ol} viewBox={`0 0 ${ol} ${ol}`} role="img"
          aria-label={tn(l.jami, 'Liboslar holati, jami {n} ta: {qismlar}', { qismlar: HOLATLAR.map(([k, n]) => `${n} ${l[k]}`).join(', ') })}>
          <circle cx={ol / 2} cy={ol / 2} r={r} fill="none" strokeWidth={q} className="dm-halqa-iz" />
          {HOLATLAR.map(([k, , rang], i) => (qismlar[i] > 0 && (
            <circle key={k} cx={ol / 2} cy={ol / 2} r={r} fill="none" strokeWidth={q} style={{ stroke: rang, color: rang }} className="dm-halqa-qism"
              strokeDasharray={`${Math.max(0.5, qismlar[i] - 2)} ${C}`} strokeDashoffset={-boshlar[i]} transform={`rotate(-90 ${ol / 2} ${ol / 2})`} />
          )))}
          <text x="50%" y="50%" textAnchor="middle" className="dm-halqa-son">{tn(l.jami, '{n} ta')}</text>
          <text x="50%" y="63%" textAnchor="middle" className="dm-halqa-izoh">{tn(l.jami, 'faol libos')}</text>
        </svg>
        <ul className="dm-legenda">
          {HOLATLAR.map(([k, n, rang], i) => (
            <li key={k} className="dm-holat-qator">
              <i style={{ background: rang }} aria-hidden="true" />
              <span className="dm-leg-nom">{n}</span>
              <b>{tn(l[k], '{n} ta')}</b>
              <small>({ul[i]}%)</small>
            </li>
          ))}
        </ul>
      </div>
      {children}
    </section>
  )
}

export function Bosqichlar({ b, dan, onBolim }) {
  const jami = b.bron + b.mijozda + b.kechikkan + b.qaytdi
  // telefonda yorliq qisqa («Bron») — ikki qatorga bo'linib karta cho'zilmasin
  const qadamlar = [
    // ro'yxat filtri kartadagi son bilan bir xil ta'rifda (views_royxat BUGUN_FILTRLARI, `qaytdi_<sana>`): avval «Bron»
    // vaqtinchaliklarsiz, «Mijozda» kechikkanlari bilan, «Qaytdi» hamma vaqtdagi yopilganlar bilan ochilardi
    ['bron', <>{t('Bron')}<span className="dm-uzun">{t(' qilingan')}</span></>, b.bron, 'zakazlar:bron_qilingan'],
    ['libos', t('Mijozda'), b.mijozda, 'zakazlar:muddatida'],
    ['qaytish', t('Qaytdi'), b.qaytdi, dan ? `zakazlar:qaytdi_${dan}` : 'zakazlar:yopildi'],
    ['soat', t('Kechikkan'), b.kechikkan, 'zakazlar:kechikkan'],
  ]
  const ul = ulushlar(qadamlar.map((q) => q[2]), jami)  // yig'indi 100% (alohida yaxlitlansa 99 yoki 101 chiqardi)
  return (
    <section className="dm-k dm-bosqich" aria-label={t('Zakazlar bosqichi')}>
      <KartaSarlavha nom={t('Zakazlar bosqichi')} izoh={t('Hozir bron qilingan va mijozdagi zakazlar; «Qaytdi» — shu davrda qaytarilganlar')}>
        <span className="dm-jami">{t('Jami')}: <b>{jami}</b></span>
      </KartaSarlavha>
      <ol className="dm-bosqich-qator">
        {qadamlar.map(([ikon, nom, son, bolim], i) => (
          <li key={ikon} className={ikon === 'soat' && son > 0 ? 'xavf' : undefined}>
            <button type="button" onClick={() => onBolim?.(bolim)}>
              <Belgi nom={ikon} className="dm-bosqich-ikon" />
              <b>{son}</b>
              <span>{nom}</span>
              <small>({ul[i]}%)</small>
            </button>
            {i < 2 && <span className="dm-strelka" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round"><path d="m9 6 6 6-6 6" /></svg></span>}
          </li>
        ))}
      </ol>
    </section>
  )
}

// Oylik ustunlar (egasining yangi maketi): o'q yo'q — summa ustun ustida, oy nomi ostida; oxirgi ustun — joriy, tugamagan oy
// (shtrixli). HTML bilan chizilgan: yozuvlar karta eniga qarab kichraymaydi (telefonda ham 12 px). Ostida — shu oyning tushum
// rejasi (sozlamadagi; avval alohida yoy edi): foiz, kirgan / reja va qolgan kun. Reja qo'yilmagan bo'lsa — «Reja qo'yish»
// (`onRejaQoy`; filial ko'rinishida berilmaydi — reja butun salonga).
export function OylikUstunlar({ qator, oz, oldin, reja, onRejaQoy }) {
  // sarlavhadagi belgi (↑ 98 barobar) to'liq oy bilan emas, o'tgan oyning shu kunigacha bo'lgan puli bilan solishtiradi —
  // ustunda esa o'tgan oyning to'liq summasi turadi; shu son ko'rinmasa «9,8 va 2,8 — 98 barobar?» degan savol tug'iladi
  const oldinMatn = oldin != null && <span className="dm-oldin">{t("O'tgan oy shu kungacha: {s}", { s: qisqa(oldin) })}</span>
  const maks = Math.max(1, ...qator.map((q) => q.tushum))
  const oyNomi = (q) => oyQisqa(Number(q.oy.slice(5)) - 1)
  // ustun ustida faqat son («79,3»), birligi bir marta sarlavhada — «79,3 mln» tor ustunlarda bir-biriga tegardi
  const [bolu, birlik] = maks >= 1e9 ? [1e9, t('mlrd')] : maks >= 1e6 ? [1e6, t('mln')] : maks >= 1e3 ? [1e3, t('ming')] : [1, '']
  const son = (v) => (v / bolu).toLocaleString('uz-UZ', { maximumFractionDigits: Math.abs(v / bolu) >= 100 ? 0 : 1 })
  return (
    <section className="dm-k dm-oylik" aria-label={t('Oylik taqqoslash')}>
      <KartaSarlavha nom={<>{t('Oylik taqqoslash')} <small className="dm-birlik">{birlik} {t("so'm")}</small></>} nomMatn={t('Oylik taqqoslash')}
        izoh={t('Har oy kirgan pul: avans, qoldiq va jarima, qaytarilgani ayirilgan — yuqoridagi tushum bilan bir xil hisob. Oxirgi ustun — joriy, hali tugamagan oy')}>{oz}</KartaSarlavha>
      <div className="dm-ustunlar" role="img" aria-label={t('Oylik tushum: {qismlar}', { qismlar: qator.map((q) => `${oyNomi(q)} ${som(q.tushum)}`).join(', ') })}>
        {qator.map((q, i) => {
          const joriy = i === qator.length - 1
          return (
            <div key={q.oy} className={`dm-ustun-joy${joriy ? ' joriy' : ''}`} title={`${q.oy}${joriy ? ` (${t('joriy oy, tugamagan')})` : ''}: ${som(q.tushum)}`}>
              <span className="dm-ustun-quvur">
                <span className="dm-ustun-son">{son(q.tushum)}</span>
                <span className="dm-ustun" style={{ height: `calc((100% - 20px) * ${Math.max(0, q.tushum) / maks})` }} />
              </span>
              <span className="dm-ustun-oy">{oyNomi(q)}</span>
            </div>
          )
        })}
      </div>
      {reja ? (
        <div className="dm-reja" title={t('Sozlamadagi oylik tushum rejasi: shu kalendar oyda kirgan pul')}>
          <span>{t('Bu oy rejasi')}: <b>{reja.foiz}%</b> — {qisqa(reja.kirdi)} / {qisqa(reja.reja)}{reja.qolgan_kun ? `, ${tn(reja.qolgan_kun, '{n} kun qoldi')}` : ''}</span>
          {oldinMatn}
          <span className="dm-chiziq" aria-hidden="true"><span style={{ width: `${Math.min(100, reja.foiz)}%` }} /></span>
        </div>
      ) : onRejaQoy ? (
        <div className="dm-reja"><span>{t("Oylik reja qo'yilmagan")}</span><button type="button" className="dm-havola" onClick={onRejaQoy}>{t("Reja qo'yish")}</button>{oldinMatn}</div>
      ) : oldinMatn ? <div className="dm-reja">{oldinMatn}</div> : null}
    </section>
  )
}

// `royxat` oxirida «Filialsiz» qatori bo'lishi mumkin (id: null) — hech bir filialga tushmagan pul; jami shu bilan
// KPI'dagi «Jami tushum» ga teng. Filial soniga kirmaydi.
export function Filiallar({ royxat, kun }) {
  const eng = Math.max(1, ...royxat.map((f) => f.tushum))
  const jami = royxat.reduce((s, f) => s + f.tushum, 0)
  const soni = royxat.filter((f) => f.id != null).length
  return (
    <section className="dm-k dm-filial" aria-label={t("Filiallar bo'yicha tushum")}>
      <KartaSarlavha nom={t("Filiallar bo'yicha tushum")}><span className="dm-jami">{tn(kun, '{n} kun')}</span></KartaSarlavha>
      <div className="dm-filial-jami"><b>{som(jami)}</b><small>{tn(soni, '{n} ta filial')}</small></div>
      <ul className="dm-filial-royxat">
        {royxat.map((f) => (
          <li key={f.id ?? 'filialsiz'} className={f.id == null ? 'filialsiz' : undefined}
            title={f.id == null ? t("Filiali belgilanmagan zakazlar to'lovlari va filialsiz kassadagi to'lovlar") : undefined}>
            <Belgi nom="joy" className="dm-filial-ikon" />
            <span className="dm-filial-nom"><b>{f.id == null ? t('Filialsiz') : f.nomi}</b><small>{qisqa(f.tushum)} · {tn(f.zakazlar, '{n} yangi zakaz')}</small></span>
            <Ozgarish foiz={f.ozgarish_foiz} oldingi={null} />
            <span className="dm-chiziq" aria-hidden="true"><span style={{ width: `${Math.round((f.tushum * 100) / eng)}%` }} /></span>
          </li>
        ))}
      </ul>
    </section>
  )
}

// Eng ko'p ijaraga berilgan 3 libos — rasm plitkalari, ostida nom, artikul va necha marta (egasining yangi maketi)
export function TopLiboslar({ royxat, onBolim }) {
  return (
    <section className="dm-k dm-top" aria-label={t("Eng ko'p ijaraga berilgan liboslar")}>
      {/* butun vaqt bo'yicha — davr tanlovi bu kartaga ta'sir qilmaydi, izohsiz «30 kun» deb o'qilardi */}
      <KartaSarlavha nom={t("Eng ko'p ijaraga berilgan")} izoh={t("Butun vaqt bo'yicha: libos nechta to'liq to'langan zakazda ijaraga berilgan (Hisobotlardagi «Ijaralar» bilan bir xil). Davr tanlovi bu kartaga ta'sir qilmaydi.")}>
        <button type="button" className="dm-havola" onClick={() => onBolim?.('katalog')}>{t('Barchasi')} →</button>
      </KartaSarlavha>
      {royxat.length === 0 ? <p className="dm-bosh">{t("Hali ijaraga berilgan libos yo'q.")}</p> : (
        <ol className="dm-top-plitkalar">
          {royxat.slice(0, 3).map((l) => (
            <li key={l.id} title={`${l.nomi}${l.artikul ? ` #${l.artikul}` : ''}: ${tn(l.ijara_soni, '{n} marta ijaraga berilgan')}`}>
              <span className="dm-top-rasm">{l.rasm ? <img src={l.rasm} alt="" loading="lazy" /> : <StandartRasm />}</span>
              <b>{l.nomi}{l.artikul && <small> #{l.artikul}</small>}</b>
              <span className="dm-top-son">{tn(l.ijara_soni, '{n} marta')}</span>
            </li>
          ))}
        </ol>
      )}
    </section>
  )
}
