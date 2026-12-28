import { useState } from 'react'
import Oyna from './Oyna'
import Tasdiq from './Tasdiq'
import SummaInput from './SummaInput'
import XaridTolovi, { TOLOV_BOSH, tolovQiymati } from './XaridTolovi'
import { narxgaBolinadi, jamiBolinadi } from './ToplamTasdiq'
import Tasir, { useXaridOylari } from './Tasir'
import OyTanlash from './OyTanlash'
import { filialTasiri, holatTasiri, kategoriyaTasiri, narxTasiri, xaridTasiri, yetkazibTasiri } from '../tasir'
import { guruhla, liboslarAmal, liboslarOchirKop, xaridYarat } from '../api'
import { t, tn } from '../lugat'

// Belgilangan liboslarga bitta amal (egasi, 2026-12-11: «ko'p liboslar bilan ishlashda belgilab umumiy bir amal qilish»).
// Server hammasini bitta tranzaksiyada bajaradi: bittasida xato bo'lsa (masalan, kelgusi broni bor libos arxivga
// o'tmaydi) — hech biri o'zgarmaydi va xato qaysi libosda ekanini aytadi.
const QOLDA = ['bosh', 'sotildi', 'hisobdan_chiqarildi', 'arxiv']
const OMMAVIY_MAKS = 500  // backend catalog/services.py bilan bir xil: bir amalda ko'pi bilan shuncha libos (601)

// `xato` — server rad etgan sabab (qaysi libos to'sqinlik qildi): oyna ochiq qoladi, sabab shu yerda ko'rinadi — telefonda oyna
// butun ekranni egallaydi va sahifadagi xabar ko'rinmasdi
export default function LibosKopAmal({ liboslar, kats = [], fil = [], ybs = [], holatNomi = {}, onYop, onBajar, xato = '' }) {
  const amallar = [
    ['ijara_narxi', t('Ijara narxi')],
    ['ijara_foiz', t('Narxni foizga')],
    ['kategoriya', t('Kategoriya')],
    ['holat', t('Holat')],
    ...(fil.length > 0 ? [['filial', t('Filial')]] : []),
    ...(ybs.length > 0 ? [['yetkazib_beruvchi', t('Qayerdan olingan')]] : []),
    ['xarid', t('Xarid qilib yozish')],
    ['ochirish', t("O'chirish")],
  ]
  const [amal, setAmal] = useState('ijara_narxi')
  const [qiymat, setQiymat] = useState('')
  const [ishora, setIshora] = useState('+')
  const [tolov, setTolov] = useState(TOLOV_BOSH)
  const [band, setBand] = useState(false)
  const [ochirSorov, setOchirSorov] = useState(false)
  // «Xarid qilib yozish» (egasi, 2026-12-11): belgilangan liboslar bitta narxga olingan — summa ijara narxiga qarab bo'linadi
  const [xf, setXf] = useState({ nomi: '', summa: '', yb: '', izoh: '', bolish: 'narx' })
  const n = liboslar.length
  const tanla = (k) => { setAmal(k); setQiymat('') }

  const yuborilgan = amal === 'ijara_foiz' ? (qiymat === '' ? null : Number(`${ishora}${qiymat}`))
    : amal === 'ijara_narxi' ? (qiymat === '' ? null : Number(qiymat))
      : ['filial', 'yetkazib_beruvchi'].includes(amal) ? (qiymat === '' ? null : Number(qiymat))
        : qiymat || null
  // filial va yetkazib beruvchini olib tashlash ham amal (bo'sh — «biriktirilmagan»); qolganlarida qiymat shart
  // yetkazib beruvchiga yangi biriktirilayotganlarning tannarxi — xarid (backend bilan bir xil)
  const xarid = amal === 'yetkazib_beruvchi' && qiymat
    ? liboslar.reduce((s, l) => s + (String(l.yetkazib_beruvchi || '') !== String(qiymat) ? Number(l.tannarx || 0) : 0), 0) : 0
  const tolovXato = xarid > 0 && tolov.tur === 'qisman' && Number(tolov.summa || 0) > xarid
  const xSumma = xf.summa === '' ? null : Number(xf.summa)
  const ulushlar = amal === 'xarid' && xSumma != null
    ? (xf.bolish === 'narx' ? narxgaBolinadi(xSumma, liboslar.map((l) => l.ijara_narxi)) : jamiBolinadi(xSumma, n)) : []
  const narxsizBor = liboslar.some((l) => !(l.ijara_narxi > 0))
  const xTolovXato = amal === 'xarid' && xf.yb && tolov.tur === 'qisman' && Number(tolov.summa || 0) > (xSumma || 0)
  const kop = n > OMMAVIY_MAKS  // «Ko'rinayotganlarning hammasi» 3000 tagacha belgilaydi — server 500 dan ko'pini rad etadi
  const tayyor = !band && !tolovXato && n > 0 && !kop && (amal === 'ochirish' || (amal === 'xarid' ? xf.nomi.trim() !== '' && xSumma != null && !xTolovXato
    : ['filial', 'yetkazib_beruvchi'].includes(amal) || yuborilgan !== null))
  const misol = amal === 'ijara_foiz' && yuborilgan !== null && liboslar[0]
    ? t('Masalan: {a} — {eski} → {yangi}', {
      a: liboslar[0].artikul, eski: guruhla(liboslar[0].ijara_narxi),
      yangi: guruhla(Math.max(Math.round((liboslar[0].ijara_narxi * (100 + yuborilgan)) / 100 / 1000) * 1000, 0)),
    }).replace(/(\d) (?=\d{3})/g, '$1\u00a0') : ''

  // Qo'llashdan oldingi izoh (334): qaysi hisob o'zgaradi
  const xmap = useXaridOylari(liboslar.map((l) => l.id), ['yetkazib_beruvchi', 'xarid'].includes(amal) && !kop)
  const ybNomi = (id) => ybs.find((y) => String(y.id) === String(id))?.nomi || ''
  const ybliklar = liboslar.filter((l) => String(l.yetkazib_beruvchi || '') !== String(qiymat))
  const izoh = amal === 'xarid' ? (xSumma > 0 && !xTolovXato ? xaridTasiri({
    ls: liboslar, summa: xSumma, yb: xf.yb && ybNomi(xf.yb), tolandi: xf.yb ? tolovQiymati(tolov, xSumma) : 0, xmap, joriyOy: OyTanlash.joriy(),
  }) : null)
    : amal === 'yetkazib_beruvchi' ? (ybliklar.length && !tolovXato ? yetkazibTasiri({
      ls: ybliklar, yangi: qiymat, nomi: ybNomi, xmap, tolandi: xarid > 0 ? tolovQiymati(tolov, xarid) : 0, joriyOy: OyTanlash.joriy(),
    }) : null)
      : amal === 'filial' ? (liboslar.some((l) => String(l.filial || '') !== String(qiymat)) ? filialTasiri() : null)
        : !qiymat ? null
          : amal === 'kategoriya' ? kategoriyaTasiri() : amal === 'holat' ? holatTasiri(qiymat) : narxTasiri()

  // Ortiqcha / xato qo'shilgan liboslar (egasi, 2026-12-15): izi yo'qlari butunlay o'chadi, artikul bo'shaydi
  const ochir = async () => {
    setOchirSorov(false)
    setBand(true)
    try {
      if (await onBajar(() => liboslarOchirKop(liboslar.map((l) => l.id)), tn(n, "{n} ta libos o'chirildi."))) onYop()
    } finally {
      setBand(false)
    }
  }

  const qolla = async () => {
    if (amal === 'ochirish') { setOchirSorov(true); return }
    setBand(true)
    try {
      if (amal === 'xarid') {
        const ok = await onBajar(() => xaridYarat({
          idlar: liboslar.map((l) => l.id), nomi: xf.nomi.trim(), jami_summa: xSumma, izoh: xf.izoh.trim(), bolish: xf.bolish,
          ...(xf.yb ? { yetkazib_beruvchi: Number(xf.yb), tolandi: tolovQiymati(tolov, xSumma) } : {}),
        }), tn(n, "«{nom}» xaridi yozildi: {n} ta libos. Hisobotini «Xaridlar» yorlig'ida ko'rasiz.", { nom: xf.nomi.trim() }))
        if (ok) onYop()
        return
      }
      let natija = null
      const ok = await onBajar(async () => { natija = await liboslarAmal(liboslar.map((l) => l.id), amal, yuborilgan, xarid > 0 ? tolovQiymati(tolov, xarid) : undefined) },
        () => (natija && natija.ozgardi < natija.belgilangan
          ? t("{a} ta libos o'zgartirildi ({b} tasida shu qiymat allaqachon bor edi).", { a: natija.ozgardi, b: natija.belgilangan - natija.ozgardi })
          : tn(natija?.ozgardi || 0, "{n} ta libos o'zgartirildi.")))
      if (ok) onYop()
    } finally {
      setBand(false)
    }
  }

  return (
    <Oyna sarlavha={tn(n, '{n} ta libosga amal')} onYop={onYop} yon ikon="katalog"
      izoh={liboslar.length <= 4 ? liboslar.map((l) => l.artikul).join(', ') : `${liboslar.slice(0, 3).map((l) => l.artikul).join(', ')} …`}>
      <div className="stack libos-forma">
        <div className="hisobot-chiplar" role="radiogroup" aria-label={t('Amal')}>
          {amallar.map(([k, nom]) => (
            <button key={k} type="button" role="radio" aria-checked={amal === k} className={amal === k ? 'faol' : ''} onClick={() => tanla(k)}>{nom}</button>
          ))}
        </div>
        {amal === 'ijara_narxi' && <label>{t('Yangi ijara narxi')}<SummaInput value={qiymat} onChange={(e) => setQiymat(e.target.value)} /></label>}
        {amal === 'ijara_foiz' && (
          <>
            <div className="hisobot-chiplar" role="radiogroup" aria-label={t('Oshirish yoki kamaytirish')}>
              {[['+', t('Oshirish')], ['-', t('Kamaytirish')]].map(([k, nom]) => (
                <button key={k} type="button" role="radio" aria-checked={ishora === k} className={ishora === k ? 'faol' : ''} onClick={() => setIshora(k)}>{nom}</button>
              ))}
            </div>
            <label className="kop-foiz">{t('Foiz')}<input inputMode="numeric" value={qiymat} placeholder="10" onChange={(e) => setQiymat(e.target.value.replace(/\D/g, '').slice(0, 3))} /></label>
            <p className="malumot">{t("Har libosning hozirgi narxi shu foizga o'zgaradi va 1 000 so'mga yaxlitlanadi.")} {misol}</p>
          </>
        )}
        {amal === 'kategoriya' && (
          <label>{t('Yangi kategoriya')}
            <select value={qiymat} onChange={(e) => setQiymat(e.target.value)}>
              <option value="">{t('Tanlang')}</option>
              {kats.map((k) => <option key={k.id} value={k.id}>{k.nomi}</option>)}
            </select>
          </label>
        )}
        {amal === 'holat' && (
          <>
            <label>{t('Yangi holat')}
              <select value={qiymat} onChange={(e) => setQiymat(e.target.value)}>
                <option value="">{t('Tanlang')}</option>
                {QOLDA.map((h) => <option key={h} value={h}>{holatNomi[h] || h}</option>)}
              </select>
            </label>
            {qiymat && qiymat !== 'bosh' && (
              <p className="malumot">{t("Bu liboslar katalogdan chiqadi va zakazda tanlanmaydi. Kelgusi broni yoki tugallanmagan ta'miri bor libos bo'lsa — hech biri o'zgarmaydi, qaysi libos to'sqinlik qilgani yoziladi.")}</p>
            )}
          </>
        )}
        {amal === 'filial' && (
          <label>{t('Qaysi filialda turadi')}
            <select value={qiymat} onChange={(e) => setQiymat(e.target.value)}>
              <option value="">{t('Biriktirilmagan')}</option>
              {fil.map((f) => <option key={f.id} value={f.id}>{f.nomi}</option>)}
            </select>
          </label>
        )}
        {amal === 'yetkazib_beruvchi' && (
          <>
            <label>{t('Qayerdan olingan')}
              <select value={qiymat} onChange={(e) => setQiymat(e.target.value)}>
                <option value="">{t("Ko'rsatilmagan")}</option>
                {ybs.map((y) => <option key={y.id} value={y.id}>{y.nomi}</option>)}
              </select>
            </label>
            {qiymat && xarid > 0 && <XaridTolovi xarid={xarid} value={tolov} onChange={setTolov} />}
          </>
        )}
        {amal === 'xarid' && (
          <>
            <p className="malumot">{t("Liboslar bitta narxga olingan bo'lsa (masalan, bir salonning hamma liboslari): jami summa ularga ijara narxiga qarab bo'linib, tannarx bo'lib yoziladi. Keyin «Xaridlar» yorlig'ida xarid o'zini qanchalik oqlaganini ko'rasiz.")}</p>
            <label>{t('Xarid nomi')} *<input maxLength={120} value={xf.nomi} placeholder={t('masalan: Nodira salonining liboslari')} onChange={(e) => setXf({ ...xf, nomi: e.target.value })} /></label>
            <label>{t('Jami summa (hammasi uchun)')} *<SummaInput value={xf.summa} onChange={(e) => setXf({ ...xf, summa: e.target.value })} /></label>
            <div className="hisobot-chiplar" role="radiogroup" aria-label={t("Qanday bo'linsin")}>
              {[['narx', t('Ijara narxiga qarab')], ['teng', t('Teng')]].map(([k, nom]) => (
                <button key={k} type="button" role="radio" aria-checked={xf.bolish === k} className={xf.bolish === k ? 'faol' : ''} onClick={() => setXf({ ...xf, bolish: k })}>{nom}</button>
              ))}
            </div>
            {ulushlar.length > 0 && (
              <p className="malumot">{xf.bolish === 'narx' && narxsizBor ? t("Ba'zi liboslarning ijara narxi yo'q — summa teng bo'linadi.") + ' ' : ''}
                {liboslar.slice(0, 3).map((l, i) => `${l.artikul} — ${guruhla(ulushlar[i])}`).join(' · ')}{n > 3 ? ' …' : ''}</p>
            )}
            {ybs.length > 0 && (
              <label>{t('Qayerdan olingan')}
                <select value={xf.yb} onChange={(e) => setXf({ ...xf, yb: e.target.value })}>
                  <option value="">{t("Ko'rsatilmagan")}</option>
                  {ybs.map((y) => <option key={y.id} value={y.id}>{y.nomi}</option>)}
                </select>
              </label>
            )}
            {xf.yb && xSumma > 0 && <XaridTolovi xarid={xSumma} value={tolov} onChange={setTolov} />}
            <label>{t('Izoh')}<input maxLength={500} value={xf.izoh} onChange={(e) => setXf({ ...xf, izoh: e.target.value })} /></label>
          </>
        )}
        {amal === 'ochirish' && (
          <p className="malumot">{t("Ortiqcha yoki xato qo'shilgan liboslar butunlay o'chadi, artikuli bo'shaydi. Zakaz, bron, ta'mir yoki sanoqqa tushgan, sotilgan libos o'chirilmaydi — unga «Holat → Arxiv». Tannarxi yopilgan oy hisobida bo'lsa ham o'chmaydi.")}</p>
        )}
        <Tasir r={izoh} />
        {kop && <p className="xato r2-sabab" role="alert">{t("Bir amalda ko'pi bilan {m} ta libos (belgilangani {n} ta). Belgini kamaytiring yoki kategoriya/holat bo'yicha saralab, qismlarga bo'lib bajaring.", { m: OMMAVIY_MAKS, n })}</p>}
        {xato && !band && <p className="xato r2-sabab" role="alert">{xato}</p>}
        <div className="lf-past">
          <div className="lf-tugmalar">
            <button type="button" className="ikkinchi" onClick={onYop}>{t('Bekor qilish')}</button>
            <button type="button" className={amal === 'ochirish' ? 'xavfli' : 'pos-tugma'} disabled={!tayyor} onClick={qolla}>
              {band ? t('Saqlanmoqda…') : amal === 'xarid' ? tn(n, '{n} ta libosni xarid qilib yozish')
                : amal === 'ochirish' ? tn(n, "{n} ta libosni o'chirish") : tn(n, "{n} ta libosga qo'llash")}
            </button>
          </div>
        </div>
      </div>
      {ochirSorov && (
        <Tasdiq sarlavha={tn(n, "{n} ta libos o'chirilsinmi?")} tugma={t("Ha, o'chirish")}
          matn={t("Qaytarib bo'lmaydi: libos, rasmlari va narxi o'chadi. Tarixi bor libos bo'lsa — hech biri o'chmaydi, qaysi biri to'sqinlik qilgani yoziladi.")}
          onYop={() => setOchirSorov(false)} onTasdiq={ochir} />
      )}
    </Oyna>
  )
}
