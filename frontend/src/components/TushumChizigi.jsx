import { useLayoutEffect, useRef, useState } from 'react'
import { som } from '../api'
import { isoOch, oyKunli } from './kalendar/sana'
import { t, tn } from '../lugat'

// Kunlik tushum chizig'i: tilla chiziq va ostida yumshoq nur — tanlangan davr; uzuq kulrang chiziq — undan oldingi
// xuddi shuncha kun (taqqoslash). Nuqta ustida (yoki ←/→ bilan) — o'sha kun summasi va o'tgan davrdagi juft kuni.
const ENG_PAST = 220  // grafik balandligi kamida; karta cho'zilsa grafik ham to'ldiradi
const CHAP = 52   // y o'qi yozuvlari
const PAST = 26   // x o'qi yozuvlari
const TEPA = 12

const qisqaSumma = (n) => {
  if (n >= 1e9) return `${(n / 1e9).toLocaleString('uz-UZ', { maximumFractionDigits: 2 })} ${t('mlrd')}`
  if (n >= 1e6) return `${(n / 1e6).toLocaleString('uz-UZ', { maximumFractionDigits: 1 })} ${t('mln')}`
  if (n >= 1e3) return `${Math.round(n / 1e3)} ${t('ming')}`
  return String(n)
}
const qisqaSana = (iso) => { const s = isoOch(iso); return `${s.d} ${oyKunli(s.m)}` }

// Y o'qi uchun «yumaloq» qadam: 1, 2, 2.5, 5 × 10^n
function qadam(maks) {
  const xom = maks / 4
  const daraja = 10 ** Math.floor(Math.log10(xom || 1))
  return [1, 2, 2.5, 5, 10].map((k) => k * daraja).find((q) => q >= xom) || daraja * 10
}

// Monoton egri (Fritsch–Carlson, d3 `curveMonotoneX` qoidasi): nuqtalar orasida chiziq ulardan oshib ketmaydi.
// Yig'ilib boruvchi qatorda kerak — Catmull-Rom zinapoyada «chayqalib», jami kamaygandek ko'rinardi.
function monoton(pts) {
  const n = pts.length
  const yoz = (p) => `${p[0].toFixed(1)},${p[1].toFixed(1)}`
  if (n < 3) return pts.map((p, i) => `${i ? 'L' : 'M'}${yoz(p)}`).join(' ')
  const h = [], s = []
  for (let i = 0; i < n - 1; i++) { h[i] = pts[i + 1][0] - pts[i][0]; s[i] = (pts[i + 1][1] - pts[i][1]) / (h[i] || 1) }
  const tg = new Array(n)
  for (let i = 1; i < n - 1; i++) {
    const p = (s[i - 1] * h[i] + s[i] * h[i - 1]) / (h[i - 1] + h[i])
    tg[i] = (Math.sign(s[i - 1]) + Math.sign(s[i])) * Math.min(Math.abs(s[i - 1]), Math.abs(s[i]), 0.5 * Math.abs(p)) || 0
  }
  tg[0] = (3 * s[0] - tg[1]) / 2
  tg[n - 1] = (3 * s[n - 2] - tg[n - 2]) / 2
  // chetki qiyalik ham qo'shni bo'lak bilan bir ishorada va 3 barobaridan oshmaydi (aks holda chetda chayqaladi)
  for (const [i, j] of [[0, 0], [n - 1, n - 2]]) {
    if (Math.sign(tg[i]) !== Math.sign(s[j])) tg[i] = 0
    else if (Math.abs(tg[i]) > 3 * Math.abs(s[j])) tg[i] = 3 * s[j]
  }
  return pts.map((p, i) => {
    if (i === 0) return `M${yoz(p)}`
    const o = pts[i - 1], d = h[i - 1] / 3
    return `C${yoz([o[0] + d, o[1] + d * tg[i - 1]])} ${yoz([p[0] - d, p[1] - d * tg[i]])} ${yoz(p)}`
  }).join(' ')
}

// `past` — eng kichik balandlik (telefon kartasida ixchamroq grafik)
// `birlik` — 'som' (tushum) yoki 'ta' (zakazlar soni: o'q butun sonlarda, izohda «3 ta»).
// `yorliq` — nuqta nomi (kun: «3 noy»; oylik qatorda: «Avg»), `oldingiNom` — izohdagi taqqoslash nomi,
// `oldingiYoq` — taqqoslash chizig'i chizilmaydi (o'sha davrda ma'lumot yo'q). Nuqtalar ≤13 bo'lsa — har biri o'qda yoziladi.
// `yigma` — qator davr boshidan yig'ilib boradi (har nuqtada `kunlik` — o'sha kunning o'zi): izohda oraliq, jami va
// o'sha kun summasi; egri — monoton.
export default function TushumChizigi({ kunlar, rang = 'rgb(var(--z-b9833a))', past = ENG_PAST, birlik = 'som', nom = t('Kunlik tushum'),
  yorliq = qisqaSana, oldingiNom = t('oldingi davr'), oldingiYoq = false, yigma = false }) {
  const f = birlik === 'ta' ? (v) => tn(v, '{n} ta') : som
  const ref = useRef(null)
  const [en, setEn] = useState(600)
  const [BALAND, setBaland] = useState(past)
  const [tanlangan, setTanlangan] = useState(null)
  // chizishdan oldin o'lchanadi: avval 600 px enda chizilib, telefonda birinchi kadrda sahifani yon tomonga kengaytirardi
  useLayoutEffect(() => {
    const el = ref.current
    if (!el || typeof ResizeObserver === 'undefined') return undefined
    const cs = getComputedStyle(el)
    const ichki = el.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight)  // contentRect bilan bir xil
    if (ichki > 0) setEn(Math.max(280, Math.round(ichki)))
    const k = new ResizeObserver(([e]) => {
      setEn(Math.max(280, Math.round(e.contentRect.width)))
      setBaland(Math.max(past, Math.round(e.contentRect.height)))
    })
    k.observe(el)
    return () => k.disconnect()
  }, [past])

  const n = kunlar.length
  const maks = Math.max(1, ...kunlar.map((k) => Math.max(k.summa, oldingiYoq ? 0 : k.oldingi)))
  const q = birlik === 'ta' ? Math.max(1, Math.ceil(qadam(maks))) : qadam(maks)
  const yuqori = Math.ceil(maks / q) * q
  const w = en - CHAP - 8
  const h = BALAND - TEPA - PAST
  const x = (i) => CHAP + (n > 1 ? (i * w) / (n - 1) : w / 2)
  const y = (v) => TEPA + h - (Math.max(0, v) / yuqori) * h
  // Silliq egri (Catmull-Rom → Bezier, shisha maketidagidek); boshqaruv nuqtalari asosdan pastga tushmaydi — chiziq 0 dan «sho'ng'imaydi»
  const asos = TEPA + h
  const silliq = (pts) => pts.map((p, i) => {
    if (i === 0) return `M${p[0].toFixed(1)},${p[1].toFixed(1)}`
    const p0 = pts[i - 2] || pts[i - 1], p1 = pts[i - 1], p3 = pts[i + 1] || p
    const c1 = [p1[0] + (p[0] - p0[0]) / 6, Math.min(asos, p1[1] + (p[1] - p0[1]) / 6)]
    const c2 = [p[0] - (p3[0] - p1[0]) / 6, Math.min(asos, p[1] - (p3[1] - p1[1]) / 6)]
    return `C${c1[0].toFixed(1)},${c1[1].toFixed(1)} ${c2[0].toFixed(1)},${c2[1].toFixed(1)} ${p[0].toFixed(1)},${p[1].toFixed(1)}`
  }).join(' ')
  const yol = (kalit) => (yigma ? monoton : silliq)(kunlar.map((k, i) => [x(i), y(k[kalit])]))
  const chiziq = yol('summa')
  const maydon = `${chiziq} L${x(n - 1).toFixed(1)},${TEPA + h} L${x(0).toFixed(1)},${TEPA + h} Z`
  const yBelgilar = Array.from({ length: Math.round(yuqori / q) + 1 }, (_, i) => i * q)
  const xBelgilar = n <= 1 ? [0] : n <= 13 && en / n >= 34 ? kunlar.map((_, i) => i)
    : [0, Math.round((n - 1) / 4), Math.round((n - 1) / 2), Math.round((3 * (n - 1)) / 4), n - 1]

  const tanla = (e) => {
    const r = e.currentTarget.getBoundingClientRect()
    const i = Math.round(((e.clientX - r.left - CHAP) / w) * (n - 1))
    setTanlangan(Math.min(n - 1, Math.max(0, i)))
  }
  const tugma = (e) => {
    if (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight') return
    e.preventDefault()
    setTanlangan((tg) => Math.min(n - 1, Math.max(0, (tg ?? n - 1) + (e.key === 'ArrowRight' ? 1 : -1))))
  }
  const k = tanlangan != null ? kunlar[tanlangan] : null
  // izoh nuqtaning yonida (sig'gan tomonida) — nuqtani o'zi yopib qo'ymasin; ikki tomonga ham sig'masa (tor grafik) — o'rtada.
  // Eni CSS'dagi `.ilova .tc-izoh` eni bilan bir xil (yangi-dizayn.css)
  const IZOH_ENI = 236
  const izohChap = (tx) => (tx + 14 + IZOH_ENI <= en ? tx + 14 : tx - 14 - IZOH_ENI >= 0 ? tx - 14 - IZOH_ENI
    : Math.min(en - IZOH_ENI, Math.max(0, tx - IZOH_ENI / 2)))
  const jami = yigma ? kunlar[n - 1].summa : kunlar.reduce((s, d) => s + d.summa, 0)
  const gradId = 'tushum-nur'
  const ishora = (v) => (v > 0 ? '+' : v < 0 ? '−' : '')

  return (
    <div className="tushum-chizigi" ref={ref}>
      {/* telefonda nuqtaga bosish (pointerdown) ham izohni ochadi; barmoq ko'tarilganda (pointerleave) yopilmaydi */}
      <svg width={en} height={BALAND} role="img" tabIndex={0} onPointerMove={tanla} onPointerDown={tanla}
        onPointerLeave={(e) => { if (e.pointerType !== 'touch') setTanlangan(null) }}
        onKeyDown={tugma} onBlur={() => setTanlangan(null)}
        aria-label={t("{nom}, {dan} – {gacha}: jami {jami}. Kunlarni ko'rish uchun ← va → tugmalari.", { nom, dan: yorliq(kunlar[0].sana), gacha: yorliq(kunlar[n - 1].sana), jami: f(jami) })}>
        <defs>
          <linearGradient id={gradId} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={rang} stopOpacity=".42" />
            <stop offset="100%" stopColor={rang} stopOpacity="0" />
          </linearGradient>
          <filter id="tushum-yorug" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="5" /></filter>
        </defs>
        {yBelgilar.map((v) => (
          <g key={v}>
            <line x1={CHAP} x2={CHAP + w} y1={y(v)} y2={y(v)} className="tc-tor" />
            <text x={CHAP - 8} y={y(v) + 4} textAnchor="end" className="tc-yozuv">{v ? qisqaSumma(v) : '0'}</text>
          </g>
        ))}
        {xBelgilar.map((i) => (
          <text key={i} x={x(i)} y={BALAND - 6} textAnchor={i === 0 ? 'start' : i === n - 1 ? 'end' : 'middle'} className="tc-yozuv">
            {yorliq(kunlar[i].sana)}
          </text>
        ))}
        {!oldingiYoq && <path d={yol('oldingi')} className="tc-oldingi" />}
        <path d={maydon} fill={`url(#${gradId})`} className="tc-maydon" />
        {/* chiziq ostida nur (reel'dagi kabi yorug' chiziq) va ochilishda chizilib chiqish (pathLength=1) */}
        <path d={chiziq} fill="none" stroke={rang} strokeWidth="9" strokeLinecap="round" opacity=".35" filter="url(#tushum-yorug)"
          pathLength="1" className="tc-asosiy" />
        <path d={chiziq} fill="none" stroke={rang} strokeWidth="3" strokeLinejoin="round" strokeLinecap="round"
          pathLength="1" className="tc-asosiy" />
        {/* har kunda halqa — kunlar kam bo'lsa (ko'p bo'lsa chiziq ustida to'r bo'lib qoladi); oxirgi kun — nurli nuqta */}
        {n <= 16 && kunlar.slice(0, -1).map((d, i) => (
          <circle key={d.sana} cx={x(i)} cy={y(d.summa)} r="4" className="tc-halqa" stroke={rang} />
        ))}
        <circle cx={x(n - 1)} cy={y(kunlar[n - 1].summa)} r="12" fill={rang} opacity=".55" filter="url(#tushum-yorug)" />
        <circle cx={x(n - 1)} cy={y(kunlar[n - 1].summa)} r="6" fill="#FFF3DC" stroke={rang} strokeWidth="2.5" />
        {k && (
          <g>
            <line x1={x(tanlangan)} x2={x(tanlangan)} y1={TEPA} y2={TEPA + h} className="tc-chiziq" />
            {!oldingiYoq && <circle cx={x(tanlangan)} cy={y(k.oldingi)} r="3.5" className="tc-nuqta-oldingi" />}
            <circle cx={x(tanlangan)} cy={y(k.summa)} r="5" fill={rang} className="tc-nuqta" />
          </g>
        )}
      </svg>
      {/* izoh: sana, so'ng qatorlar oldida grafik sarlavhasidagi legenda belgilari — tilla nuqta (joriy davr), uzuq chiziq
          (oldingi). Summa bo'linmaydi: sig'masa nomi ostiga butunligicha o'tadi */}
      {k && (
        <div className="tc-izoh" role="status" style={{ left: izohChap(x(tanlangan)) }}>
          <small>{yigma ? `${yorliq(kunlar[0].sana)} – ${yorliq(k.sana)}` : yorliq(k.sana)}</small>
          <i className="tc-belgi" aria-hidden="true" /><b>{f(k.summa)}</b>
          {yigma && k.kunlik != null && <span className="tc-q">{t('shu kuni')}: <span className="tc-qiymat">{ishora(k.kunlik)}{f(Math.abs(k.kunlik))}</span></span>}
          {!oldingiYoq && (
            <><i className="tc-belgi otgan" aria-hidden="true" /><span className="tc-q">{oldingiNom}: <span className="tc-qiymat">{f(k.oldingi)}</span></span></>
          )}
        </div>
      )}
    </div>
  )
}
