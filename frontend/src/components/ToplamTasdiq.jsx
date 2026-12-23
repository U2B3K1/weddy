import { useState } from 'react'
import Oyna from './Oyna'
import RasmBlok from './RasmBlok'
import SummaInput from './SummaInput'
import XaridTolovi, { TOLOV_BOSH, tolovQiymati } from './XaridTolovi'
import { guruhla, liboslarRadKop, liboslarTasdiqKop, som } from '../api'
import { t, tn } from '../lugat'

// Ko'plab qo'shilgan liboslar to'plamini birdan tasdiqlash (egasi, 2026-12-11). Avval har libosga alohida forma edi —
// 100 ta libos uchun 200 marta summa yozish kerak bo'lardi. Endi: jadval; «Hammasiga» qatori narx va tannarxni belgilangan
// qatorlarga qo'yadi; tannarx bittasiniki yoki butun tanlovniki (jami — teng bo'linadi); yetkazib beruvchi — hammasiga.
// Rasm majburiy emas (egasi: 3A) — rasmsizlar soni ogohlantirish sifatida ko'rinadi.

// jami summani n ga teng bo'lish (backend `jamini_bolish` bilan bir xil): qoldiq birinchilariga 1 so'mdan
export const jamiBolinadi = (jami, n) => {
  const asos = Math.floor(jami / n)
  const qoldiq = jami - asos * n
  return Array.from({ length: n }, (_, i) => asos + (i < qoldiq ? 1 : 0))
}

// ijara narxiga mutanosib bo'lish (backend `narxga_bolish` bilan bir xil); biror narx 0 bo'lsa — teng
export const narxgaBolinadi = (jami, narxlar) => {
  const n = narxlar.length
  if (!n) return []
  if (narxlar.some((x) => !(Number(x) > 0))) return jamiBolinadi(jami, n)
  const umumiy = narxlar.reduce((s, x) => s + Number(x), 0)
  const asos = narxlar.map((x) => Math.floor((jami * Number(x)) / umumiy))
  let qoldiq = jami - asos.reduce((s, x) => s + x, 0)
  const tartib = narxlar.map((x, i) => i).sort((a, b) => ((jami * narxlar[b]) % umumiy) - ((jami * narxlar[a]) % umumiy) || a - b)
  for (const i of tartib) { if (qoldiq <= 0) break; asos[i] += 1; qoldiq -= 1 }
  return asos
}

export default function ToplamTasdiq({ toplam, liboslar, ybs = [], onBajar, onRasm, xato = '' }) {
  const [ochiq, setOchiq] = useState(false)
  const [qiymat, setQiymat] = useState(() => Object.fromEntries(liboslar.map((l) => [l.id, { narx: l.ijara_narxi ? String(l.ijara_narxi) : '', tannarx: l.tannarx != null ? String(l.tannarx) : '' }])))
  const [belgi, setBelgi] = useState(() => new Set(liboslar.map((l) => l.id)))
  const [umumiy, setUmumiy] = useState({ narx: '', tannarx: '' })
  const [tnTur, setTnTur] = useState('bitta') // 'bitta' — har libosniki | 'jami' — tanlov uchun bitta summa
  const [jami, setJami] = useState('')
  const [yb, setYb] = useState(toplam?.yetkazib_beruvchi ? String(toplam.yetkazib_beruvchi) : '')
  const [tolov, setTolov] = useState(TOLOV_BOSH)
  const [radOyna, setRadOyna] = useState(false)
  const [sabab, setSabab] = useState('')
  const [rasmLibos, setRasmLibos] = useState(null)
  const [band, setBand] = useState(false)

  const qator = (id) => qiymat[id] || { narx: '', tannarx: '' }
  // bo'sh qatorga «belgilanganlarga» qiymati o'zi o'tadi: avval «Qo'llash» bosilmasa, yozilgan umumiy narx hisobga
  // kirmay, «To'ldiring: ijara narxi (100 ta)» chiqardi. «Qo'llash» — to'ldirilgan qatorlar ustidan ham yozish uchun
  const narxi = (id) => qator(id).narx || umumiy.narx
  const tannarxi = (id) => (qator(id).tannarx !== '' ? qator(id).tannarx : umumiy.tannarx)
  const ozgar = (id, k) => (e) => setQiymat((q) => ({ ...q, [id]: { ...qator(id), [k]: e.target.value } }))
  const tanlanganlar = liboslar.filter((l) => belgi.has(l.id))
  const hammasi = tanlanganlar.length === liboslar.length
  const almashtir = (id) => setBelgi((b) => { const n = new Set(b); if (n.has(id)) n.delete(id); else n.add(id); return n })
  const qolla = () => setQiymat((q) => {
    const n = { ...q }
    for (const l of tanlanganlar) {
      n[l.id] = { ...qator(l.id), ...(umumiy.narx !== '' ? { narx: umumiy.narx } : {}), ...(umumiy.tannarx !== '' && tnTur === 'bitta' ? { tannarx: umumiy.tannarx } : {}) }
    }
    return n
  })
  const narxsiz = tanlanganlar.filter((l) => !Number(narxi(l.id)))
  const tannarxsiz = tnTur === 'jami' ? [] : tanlanganlar.filter((l) => tannarxi(l.id) === '')
  const jamiYoq = tnTur === 'jami' && jami === ''
  const rasmsiz = tanlanganlar.filter((l) => !l.rasmlar_soni).length
  // yangi xarid: qo'shishda shu yetkazib beruvchiga tannarxi bilan yozilmaganlar (backend bilan bir xil)
  const tnlar = tnTur === 'jami' ? (jami !== '' && tanlanganlar.length ? narxgaBolinadi(Number(jami), tanlanganlar.map((l) => Number(narxi(l.id) || 0))) : tanlanganlar.map(() => 0))
    : tanlanganlar.map((l) => Number(tannarxi(l.id) || 0))
  const xarid = yb ? tanlanganlar.reduce((s, l, i) => s + (l.tannarx == null || String(l.yetkazib_beruvchi) !== yb ? tnlar[i] : 0), 0) : 0
  const tolovXato = yb && tolov.tur === 'qisman' && Number(tolov.summa || 0) > xarid
  const tayyor = tanlanganlar.length > 0 && !narxsiz.length && !tannarxsiz.length && !jamiYoq && !band && !tolovXato
  const birga = tnTur === 'jami' && jami !== '' && tanlanganlar.length ? jamiBolinadi(Number(jami), tanlanganlar.length)[0] : null

  const tasdiqla = async () => {
    setBand(true)
    try {
      await onBajar(() => liboslarTasdiqKop({
        qatorlar: tanlanganlar.map((l) => ({ id: l.id, ijara_narxi: Number(narxi(l.id)), ...(tnTur === 'bitta' ? { tannarx: Number(tannarxi(l.id)) } : {}) })),
        ...(tnTur === 'jami' ? { jami_tannarx: Number(jami) } : {}),
        ...(yb ? { yetkazib_beruvchi: Number(yb), ...(xarid > 0 ? { tolandi: tolovQiymati(tolov, xarid) } : {}) } : {}),
      }), tn(tanlanganlar.length, '{n} ta libos tasdiqlandi va katalogga chiqdi.'))
    } finally {
      setBand(false)
    }
  }
  const radEt = async () => {
    setBand(true)
    try {
      if (await onBajar(() => liboslarRadKop(tanlanganlar.map((l) => l.id), sabab), tn(tanlanganlar.length, "{n} ta libos rad etildi — arxivga o'tdi."))) setRadOyna(false)
    } finally {
      setBand(false)
    }
  }

  const sana = toplam?.yaratilgan ? new Date(toplam.yaratilgan).toLocaleDateString('ru-RU', { day: '2-digit', month: '2-digit' }) : ''
  const oraliq = liboslar.length > 1 ? `${liboslar[0].artikul}–${liboslar[liboslar.length - 1].artikul}` : liboslar[0]?.artikul

  return (
    <div className="tt-toplam">
      <div className="r3k-qator tt-bosh">
        <span className="tt-nom">
          <b>{oraliq}</b> · {tn(liboslar.length, '{n} ta')}
          <small className="malumot">{[toplam?.kategoriya, toplam?.qoshgan && t("qo'shdi: {ism}", { ism: toplam.qoshgan }), sana].filter(Boolean).join(' · ')}</small>
        </span>
        <button type="button" className="havola" aria-expanded={ochiq} onClick={() => setOchiq(!ochiq)}>{ochiq ? t('Yopish') : t("Ko'rib chiqish")}</button>
      </div>
      {ochiq && (
        <div className="stack tt-ichi">
          <div className="tt-hammasiga">
            <div className="hisobot-chiplar" role="radiogroup" aria-label={t('Tannarx qanday kiritiladi')}>
              {[['bitta', t('Tannarx — har libosniki')], ['jami', t("Tannarx — to'plamga jami")]].map(([k, nom]) => (
                <button key={k} type="button" role="radio" aria-checked={tnTur === k} className={tnTur === k ? 'faol' : ''} onClick={() => setTnTur(k)}>{nom}</button>
              ))}
            </div>
            <div className="libos-narxlar">
              <label>{t('Ijara narxi — belgilanganlarga')}<SummaInput value={umumiy.narx} onChange={(e) => setUmumiy({ ...umumiy, narx: e.target.value })} /></label>
              {tnTur === 'bitta' ? (
                <label>{t('Tannarx — belgilanganlarga')}<SummaInput value={umumiy.tannarx} onChange={(e) => setUmumiy({ ...umumiy, tannarx: e.target.value })} /></label>
              ) : (
                <label>{t('Jami tannarx ({n} ta libos)', { n: tanlanganlar.length })} *<SummaInput value={jami} onChange={(e) => setJami(e.target.value)} />
                  {birga != null && <small className="soz-mute">{new Set(tanlanganlar.map((l) => Number(narxi(l.id) || 0))).size > 1
                    ? t("ijara narxiga qarab bo'linadi") : t('har biriga ≈ {s}', { s: som(birga) })}</small>}
                </label>
              )}
              <button type="button" className="ikkinchi tt-qolla" disabled={umumiy.narx === '' && (tnTur === 'jami' || umumiy.tannarx === '')} onClick={qolla}>{t("Qo'llash")}</button>
            </div>
            {ybs.length > 0 && (
              <label className="tt-yb">{t('Qayerdan olingan')}
                <select value={yb} onChange={(e) => setYb(e.target.value)}>
                  <option value="">{t("Ko'rsatilmagan")}</option>
                  {ybs.map((y) => <option key={y.id} value={y.id}>{y.nomi}</option>)}
                </select>
              </label>
            )}
            {yb && xarid > 0 && <XaridTolovi xarid={xarid} value={tolov} onChange={setTolov} />}
          </div>
          <div className="tt-jadval-ora">
            <table className="jadval tt-jadval">
              <thead>
                <tr>
                  <th><input type="checkbox" aria-label={t('Hammasini belgilash')} checked={hammasi} onChange={() => setBelgi(hammasi ? new Set() : new Set(liboslar.map((l) => l.id)))} /></th>
                  <th>{t('Libos')}</th>
                  <th>{t('Rasm')}</th>
                  <th>{t('Ijara narxi')}</th>
                  {tnTur === 'bitta' && <th>{t('Tannarx')}</th>}
                </tr>
              </thead>
              <tbody>
                {liboslar.map((l) => (
                  <tr key={l.id} className={belgi.has(l.id) ? '' : 'tt-chetda'}>
                    <td><input type="checkbox" aria-label={l.artikul} checked={belgi.has(l.id)} onChange={() => almashtir(l.id)} /></td>
                    <td><b>{l.artikul}</b> <span className="malumot">{[l.nomi, l.olcham, l.rang].filter(Boolean).join(' · ')}</span></td>
                    <td>
                      <button type="button" className={`havola${l.rasmlar_soni ? '' : ' tt-rasmsiz'}`} onClick={() => setRasmLibos(l)}>
                        {l.rasmlar_soni ? tn(l.rasmlar_soni, '{n} ta') : t("Qo'shish")}
                      </button>
                    </td>
                    <td><SummaInput aria-label={t('{a} ijara narxi', { a: l.artikul })} value={qator(l.id).narx} placeholder={umumiy.narx ? guruhla(umumiy.narx) : ''} onChange={ozgar(l.id, 'narx')} /></td>
                    {tnTur === 'bitta' && <td><SummaInput aria-label={t('{a} tannarxi', { a: l.artikul })} value={qator(l.id).tannarx} placeholder={umumiy.tannarx ? guruhla(umumiy.tannarx) : ''} onChange={ozgar(l.id, 'tannarx')} /></td>}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {rasmsiz > 0 && <p className="malumot tt-ogoh">{tn(rasmsiz, "{n} ta libosning rasmi yo'q — tasdiqlash mumkin, rasmni keyin qo'shasiz.")}</p>}
          {(narxsiz.length > 0 || tannarxsiz.length > 0 || jamiYoq) && tanlanganlar.length > 0 && (
            <p className="malumot r2-sabab">{t("To'ldiring: {nima}", {
              nima: [narxsiz.length && tn(narxsiz.length, 'ijara narxi ({n} ta)'), tannarxsiz.length && tn(tannarxsiz.length, 'tannarx ({n} ta)'), jamiYoq && t('jami tannarx')].filter(Boolean).join(', '),
            })}</p>
          )}
          <div className="qator r3k-tugmalar">
            <button type="button" disabled={!tayyor} onClick={tasdiqla}>{band ? t('Saqlanmoqda…') : tn(tanlanganlar.length, 'Tasdiqlash ({n} ta)')}</button>
            <button type="button" className="ikkinchi" disabled={!tanlanganlar.length || band} onClick={() => setRadOyna(true)}>{tn(tanlanganlar.length, 'Rad etish ({n} ta)')}</button>
          </div>
        </div>
      )}
      {radOyna && (
        <Oyna sarlavha={tn(tanlanganlar.length, '{n} ta libos rad etilsinmi?')} onYop={() => setRadOyna(false)} xato={xato}>
          <div className="stack">
            <p className="malumot">{t("Xato yoki takror yozuvlar katalogga chiqmaydi: liboslar arxivga o'tadi, jurnalga yoziladi, yetkazib beruvchi qarziga kirmaydi.")}</p>
            <label>{t('Sabab (ixtiyoriy)')}<input value={sabab} maxLength={300} placeholder={t("masalan: oraliq xato terilgan")} onChange={(e) => setSabab(e.target.value)} /></label>
            <div className="qator">
              <button type="button" className="xavfli" disabled={band} onClick={radEt}>{t('Ha, rad etish')}</button>
              <button type="button" className="ikkinchi" onClick={() => setRadOyna(false)}>{t("Yo'q, qaytish")}</button>
            </div>
          </div>
        </Oyna>
      )}
      {rasmLibos && (
        <Oyna sarlavha={t('{a} — rasmlar', { a: rasmLibos.artikul })} onYop={() => setRasmLibos(null)}>
          <RasmBlok libosId={rasmLibos.id} rahbar onOzgardi={onRasm} izohsiz />
        </Oyna>
      )}
    </div>
  )
}
