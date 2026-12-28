import { useCallback, useEffect, useState } from 'react'
import Tasdiq from '../components/Tasdiq'
import { boglandim, boshEkran, chegirmaMiqdori, chegirmaQaror, guruhla, qarzdorlar, sanaMatni, som, telefonMatni, xarajatQaror, xatoMatni, zakazlarRoyxat, zakazTafsilot } from '../api'
import SummaInput from '../components/SummaInput'
import { Belgi, Qatorlar } from '../components/ZakazQatorlari'
import { BugunPanel, XodimGrafiklar } from '../components/XodimGrafiklar'
import NavIkona from '../components/NavIkona'
import StandartRasm from '../components/StandartRasm'
import { BoshAmal, BoshXulosa } from '../components/BoshJoy'
import { oyKunli } from '../components/kalendar/sana'
import { t, tn } from '../lugat'
import { serverNomi } from '../nomlar'

// FT-1.2: bosh sahifa. «Bugungi ishlar» — har tur alohida karta (qarorlar, bugun olib ketadi, qaytaradi, kechikkan,
// qo'ng'iroq, qarzdorlar, qoldiq): faqat ish bor bo'lsa chiqadi; xuddi shu turlar qo'ng'iroqchada ham (A-08, A-09).
// `yuqori` — rahbar dashbordi: (bugungiIshlar) => <Dashbord orta={…} />, panel kun varaqasi va grafiklar orasiga qo'yiladi.
// `tab` — qo'ng'iroqchadan kelgan tur ({ tab, n }): o'sha karta belgilanadi va unga suriladi (A-09).
export default function BoshEkran({ onZakaz, onKassa, onBolim, rahbar, yuqori, tab: boshTab, pulOladi = true, yangiYopiq = null }) {
  const [d, setD] = useState(null)
  const [xato, setXato] = useState('')
  const [qarz, setQarz] = useState(null)
  const [qoldiqlar, setQoldiqlar] = useState([])

  // Rahbarga — qarorlar va qarzdorlar; xodimlarga — kundalik ishlar (olib ketish, qaytarish, qo'ng'iroq, qoldiq)
  const yukla = useCallback(() => {
    if (rahbar) {
      // (743) muvaffaqiyatli qayta yuklashda oldingi (masalan, internet uzilgandagi) xato yozuvi o'chadi
      qarzdorlar().then((q) => { setQarz(q); setD((eski) => eski || {}); setXato('') }).catch((e) => setXato(xatoMatni(e)))
    } else {
      boshEkran().then((r) => { setD(r); setXato('') }).catch((e) => setXato(xatoMatni(e)))
      // avans olingan, libos hali berilmagan — qolgan summa libos berilganda olinadi (Kassa «To'lov qabul» bilan bir xil manba)
      zakazlarRoyxat({ holat: 'tolov_kutmoqda' })
        .then((r) => setQoldiqlar(r.filter((z) => z.holat === 'bron' && z.qoldiq > 0))).catch(() => {})
    }
  }, [rahbar])
  useEffect(() => { yukla() }, [yukla])
  // Qo'ng'iroqchadan: kerakli tab (App komponentni key bilan qayta ochadi) va panel ko'z oldida — sahifa tepasida qolib ketmasin
  const tanlanganTur = boshTab?.tab || null
  useEffect(() => {
    if (!tanlanganTur) return undefined
    const taymer = setTimeout(() => (document.getElementById(`ish-${tanlanganTur}`) || document.querySelector('.bugungi-ishlar'))
      ?.scrollIntoView({ behavior: 'smooth', block: 'start' }), 400)
    return () => clearTimeout(taymer)
  }, [tanlanganTur])
  const [bugunMs] = useState(() => Date.now())  // kechikkan kunlarini sanash uchun (render ichida Date chaqirilmasin)

  if (!rahbar) {
    return <XodimBosh d={d} xato={xato} qoldiqlar={qoldiqlar} pulOladi={pulOladi} onZakaz={onZakaz} onKassa={onKassa} onBolim={onBolim} yangiYopiq={yangiYopiq}
      onYangila={yukla} boshTab={boshTab} bugunMs={bugunMs} />
  }

  // Bugungi ishlar — har tur alohida karta (faqat ish bor bo'lsa chiqadi). Qo'ng'iroqchadagi xabarlar ham shu turlar.
  const eslatmaSoni = d?.eslatmalar ? d.eslatmalar.filter((e) => !e.boglangan).length : 0
  const kun = (iso) => Math.max(1, Math.floor((bugunMs - new Date(`${iso}T00:00:00`).getTime()) / 864e5))
  const kartalar = (!d ? [] : rahbar ? [
    // rahbar qarorlari («Qaroringiz kerak») — dashboardda emas, qo'ng'iroqchada (UstkiPanel) va Telegramda
    (qarz?.qarzdorlar.length || 0) > 0 && {
      k: 'qarz', nom: t('Qarzdorlar'), ikon: 'hamyon', soni: qarz.soni, xavf: true,
      izoh: t("Libosi berilgan, lekin qoldiq, jarima yoki zarar summasi to'lanmagan zakazlar."),
      ichi: <Qatorlar royxat={qarz.qarzdorlar} onZakaz={onZakaz} ong={(z) => <b className="qizil">{som(z.qarz)}</b>} />,
    },
  ] : [
    d.olib_ketiladi.length > 0 && {
      k: 'olib', nom: t('Bugun olib ketadi'), ikon: 'chiqdi', soni: d.olib_ketiladi.length,
      izoh: t('Mijoz kelganda zakazni oching: qoldiqni oling, garov yozing va libosni bering.'),
      ichi: <Qatorlar royxat={d.olib_ketiladi} onZakaz={onZakaz}
        ong={(z) => (z.qoldiq > 0 ? <><b>{som(z.qoldiq)}</b><span className="holat-pill vaqt">{t('qoldiq')}</span></> : <span className="holat-pill bron">{t("To'langan")}</span>)} />,
    },
    d.qaytariladi.length > 0 && {
      k: 'qaytar', nom: t('Bugun qaytaradi'), ikon: 'qaytdi', soni: d.qaytariladi.length,
      izoh: t('Libos kelganda zakazni ochib, qaytarishni yozing.'),
      ichi: <Qatorlar royxat={d.qaytariladi} onZakaz={onZakaz} ong={() => <span className="holat-pill kok">{t('mijozda')}</span>} />,
    },
    d.kechikkan.length > 0 && {
      k: 'kech', nom: t('Kechikkan'), ikon: 'soat', soni: d.kechikkan.length, xavf: true,
      izoh: t("Qaytarish kuni o'tgan, libos hali mijozda. Mijozga qo'ng'iroq qiling."),
      ichi: <Qatorlar royxat={d.kechikkan} onZakaz={onZakaz} ong={(z) => <span className="holat-pill qarz">{tn(kun(z.qaytarish), '{n} kun')}</span>} />,
    },
    eslatmaSoni > 0 && {
      k: 'eslatma', nom: t("Qo'ng'iroq qilish"), ikon: 'telefon', soni: eslatmaSoni,
      izoh: t("Ertaga olib ketadiganlar (qoldiq), bugun qaytaradiganlar va kechikkanlar. Gaplashgach «Bog'landim»ni bosing."),
      ichi: <div className="eslatmalar">{d.eslatmalar.map((e) => <Eslatma key={`${e.tur}-${e.zakaz_id}`} e={e} onZakaz={onZakaz} onBajarildi={yukla} />)}</div>,
    },
    qoldiqlar.length > 0 && {
      k: 'qoldiq', nom: t("Qoldiq to'lanmagan"), ikon: 'kassa', soni: qoldiqlar.length,
      izoh: t('Avans olingan, libos hali berilmagan zakazlar — qolgan summa libos berilayotganda olinadi. Bu qarz emas.'),
      ichi: <Qatorlar royxat={qoldiqlar} onZakaz={onZakaz}
        ong={(z) => <><b>{som(z.qoldiq)}</b><small>{sanaQisqa(z.olib_ketish)}</small></>} />,
    },
  ]).filter(Boolean)

  // Rahbarda qaror ham, qarzdor ham bo'lmasa blok umuman chiqmaydi (dashboard toza qoladi)
  const bugungiIshlar = rahbar && kartalar.length === 0 ? null : (
    <>
      {d?.smena && !d.smena.ochiq && (
        <div className="ogohlantirish qator-ogoh">
          <span>{t("Smena ochiq emas — to'lov qabul qilib bo'lmaydi.")}</span>
          <button className="ikkinchi kichik" onClick={onKassa}>{t("Kassaga o'tish")}</button>
        </div>
      )}
      <section className="bugungi-ishlar" aria-label={t('Bugungi ishlar')}>
        {xato && <p className="xato">{xato}</p>}
        {!d && !xato && !rahbar && <div className="blok dash-karta ish-yuklanmoqda"><p className="malumot">{t('Yuklanmoqda…')}</p></div>}
        {d && !rahbar && kartalar.length === 0 && (
          <div className="blok ish-bosh"><Belgi nom="bajarildi" /><span><b>{t("Bugun shoshilinch ish yo'q.")}</b> {t("Olib ketish, qaytarish, qaror va qo'ng'iroqlar paydo bo'lsa shu yerda va qo'ng'iroqchada chiqadi.")}</span></div>
        )}
        {kartalar.length > 0 && (
          <div className="ishlar-tor">
            {kartalar.map((c) => (
              <section key={c.k} id={`ish-${c.k}`} className={`blok dash-karta ish-karta${c.xavf ? ' xavf' : ''}${boshTab?.tab === c.k ? ' belgilangan' : ''}`}
                aria-label={`${c.nom}: ${c.soni}`}>
                <div className="dash-karta-bosh" title={c.izoh}>
                  <h3><Belgi nom={c.ikon} />{c.nom}</h3>
                  <span className="ish-son">{c.soni}</span>
                </div>
                <p className="ish-izoh">{c.izoh}</p>
                {c.ichi}
              </section>
            ))}
          </div>
        )}
      </section>
    </>
  )

  return (
    <div className="bosh-sahifa">
      {yuqori ? yuqori(bugungiIshlar) : bugungiIshlar}
    </div>
  )
}

// Rahbar qarorini kutayotganlar: chegirma so'rovi va xarajat shu yerning o'zida hal qilinadi (A-31);
// yangi libos — katalogga havola (rasm va narxni ko'rish kerak).
export function Tasdiqlar({ sorovlar, xarajat, soni, onZakaz, onBolim, onOzgardi }) {
  const [xato, setXato] = useState('')
  const [band, setBand] = useState(null)
  const [radSorov, setRadSorov] = useState(null)  // kassadan to'langan xarajatni rad etish — tasdiq bilan
  const bajar = async (kalit, fn) => {
    setXato(''); setBand(kalit)
    try { await fn(); onOzgardi() } catch (e) { setXato(xatoMatni(e)) } finally { setBand(null) }
  }
  const xarajatRad = (x) => bajar(`x${x.id}`, () => xarajatQaror(x.id, 'rad'))
  const boshqa = [
    soni?.liboslar > 0 && [tn(soni.liboslar, "{n} ta yangi libos katalogga chiqishini kutmoqda — ko'rish"), 'katalog:liboslar'],
    soni?.aksessuarlar > 0 && [tn(soni.aksessuarlar, "{n} ta yangi aksessuar tasdiqni kutmoqda — ko'rish"), 'katalog:aksessuarlar'],
  ].filter(Boolean)
  if (sorovlar.length === 0 && xarajat.length === 0 && boshqa.length === 0) return <p className="malumot jadval-bosh">{t("Qaror kutayotgan narsa yo'q.")}</p>
  return (
    <div className="tasdiq-royxat">
      {xato && <p className="xato" role="alert">{xato}</p>}
      {sorovlar.map((c) => (
        <ChegirmaQarori key={`c${c.id}`} c={c} band={band === `c${c.id}`} onZakaz={onZakaz}
          onQaror={(tana) => bajar(`c${c.id}`, () => chegirmaQaror(c.id, tana))} />
      ))}
      {xarajat.map((x) => (
        <div key={`x${x.id}`} className="tasdiq-qator">
          <div className="tasdiq-matn">
            <b>{t('Xarajat')}: {x.modda_nomi} — {som(x.summa)}</b>
            <small>
              {sanaMatni(x.sana).slice(0, 5)}{x.kiritgan ? ` · ${t('kiritdi: {kim}', { kim: x.kiritgan })}` : ''}{x.kassadan ? ` · ${t('kassadan olingan')}` : ''}
              {x.doimiy ? ` · ${t('doimiy xarajat')}` : ''}{x.izoh ? ` · «${x.izoh}»` : ''}
            </small>
          </div>
          <div className="tasdiq-tugmalar">
            <button type="button" className="ikkinchi kichik" disabled={band === `x${x.id}`}
              onClick={() => (x.kassadan ? setRadSorov(x) : xarajatRad(x))}>{t('Rad etish')}</button>
            <button type="button" className="kichik" disabled={band === `x${x.id}`} onClick={() => bajar(`x${x.id}`, () => xarajatQaror(x.id, 'tasdiq'))}>{t('Tasdiqlash')}</button>
          </div>
        </div>
      ))}
      {boshqa.map(([matn, b]) => (
        <button key={matn} type="button" className="tasdiq-qator havola-qator" onClick={() => onBolim(b)}>{matn}</button>
      ))}
      {radSorov && (
        <Tasdiq sarlavha={t('Xarajat rad etilsinmi?')} tugma={t('Ha, rad etish')}
          matn={t('{modda}, {summa} — pul kassadan olingan. Rad etilsa, bu summa kamomad hisoblanadi: {kim}.', { modda: radSorov.modda_nomi, summa: som(radSorov.summa), kim: radSorov.kiritgan || t('kiritgan xodim') })}
          onYop={() => setRadSorov(null)} onTasdiq={() => { const x = radSorov; setRadSorov(null); xarajatRad(x) }} />
      )}
    </div>
  )
}

// C-16: chegirma so'rovi — summa va yangi jami tayyor hisoblangan; rad etishda sabab (sotuvchiga boradi),
// ikkinchi darajali «Boshqa summa» — so'ralganidan boshqa summada tasdiqlash (FT-11.4)
function ChegirmaQarori({ c, band, onZakaz, onQaror }) {
  const [z, setZ] = useState(null)
  const [rejim, setRejim] = useState(null)  // null | 'rad' | 'summa'
  const [izoh, setIzoh] = useState('')
  const [summa, setSumma] = useState('')
  useEffect(() => { zakazTafsilot(c.zakaz).then(setZ).catch(() => {}) }, [c.zakaz])
  // so'rov kutilayotganda zakazda boshqa chegirma yo'q: asos = asosiy narx + ustama − promokod
  const asos = z ? z.asosiy_narx + z.ustama - (z.promokod_chegirma || 0) : c.zakaz_jami
  const miqdor = z ? chegirmaMiqdori(z, c) : null
  const yangi = Number(summa) > 0 ? Math.min(Number(summa), asos) : 0
  return (
    <div className="tasdiq-qator chegirma-qaror">
      <div className="tasdiq-matn">
        <b><button type="button" className="havola" onClick={() => onZakaz(c.zakaz)}>#{c.zakaz_raqami}</button> {c.mijoz} — {t('chegirma')}{' '}
          {c.foiz ? `${Number(c.foiz)}%` : ''}{miqdor != null ? `${c.foiz ? ' = ' : ''}${som(miqdor)} → ${t('yangi jami {s}', { s: som(asos - miqdor) })}` : (c.foiz ? '' : som(c.summa))}</b>
        <small>{t('{s} dan', { s: som(asos) })} · {serverNomi(c.sabab_nomi)}{c.sotuvchi ? ` · ${t("so'radi: {kim}", { kim: c.sotuvchi })}` : ''}{c.izoh ? ` · «${c.izoh}»` : ''}</small>
        {rejim === 'rad' && (
          <label className="qaror-maydon">{t('Rad etish sababi (ixtiyoriy — sotuvchiga boradi)')}
            <input value={izoh} maxLength={300} onChange={(e) => setIzoh(e.target.value)} placeholder={t("masalan: bu libosga chegirma yo'q")} />
          </label>
        )}
        {rejim === 'summa' && (
          <label className="qaror-maydon">{t("Chegirma summasi, so'm")}
            <SummaInput value={summa} onChange={(e) => setSumma(e.target.value)} />
            {yangi > 0 && <small>{t('Yangi jami {s}', { s: som(asos - yangi) })}</small>}
          </label>
        )}
      </div>
      <div className="tasdiq-tugmalar">
        {rejim === null && (<>
          <button type="button" className="ikkinchi kichik" disabled={band} onClick={() => setRejim('rad')}>{t('Rad etish')}</button>
          <button type="button" className="havola" disabled={band} onClick={() => setRejim('summa')}>{t('Boshqa summa')}</button>
          <button type="button" className="kichik" disabled={band} onClick={() => onQaror({ qaror: 'tasdiq' })}>{t('Tasdiqlash')}</button>
        </>)}
        {rejim === 'rad' && (<>
          <button type="button" className="ikkinchi kichik" disabled={band} onClick={() => { setRejim(null); setIzoh('') }}>{t('Qaytish')}</button>
          <button type="button" className="kichik xavfli" disabled={band} onClick={() => onQaror({ qaror: 'rad', izoh: izoh.trim() })}>{t('Rad etish')}</button>
        </>)}
        {rejim === 'summa' && (<>
          <button type="button" className="ikkinchi kichik" disabled={band} onClick={() => { setRejim(null); setSumma('') }}>{t('Qaytish')}</button>
          <button type="button" className="kichik" disabled={band || !(yangi > 0)} onClick={() => onQaror({ qaror: 'tasdiq', summa: yangi })}>
            {yangi > 0 ? t('{s} bilan tasdiqlash', { s: som(yangi) }) : t('Tasdiqlash')}
          </button>
        </>)}
      </div>
    </div>
  )
}

// 4.14: eslatma sotuvchiga chiqadi; u mijoz bilan o'zi bog'lanadi va natijani yozadi (FT-14.2).
function Eslatma({ e, onZakaz, onBajarildi }) {
  const [izoh, setIzoh] = useState('')
  const [ochiq, setOchiq] = useState(false)
  return (
    <div className={`tasdiq-qator ${e.boglangan ? 'bajarilgan' : ''}`}>
      <div className="tasdiq-matn">
        <b><button className="havola" onClick={() => onZakaz(e.zakaz_id)}>#{e.raqam}</button> {e.mijoz || t('Mijoz')} · <a href={`tel:${e.telefon}`}>{telefonMatni(e.telefon)}</a></b>
        <small>{e.matn}</small>
      </div>
      <div className="tasdiq-tugmalar">
        {e.boglangan ? <span className="malumot">{t("Bog'lanildi")}</span> : ochiq ? (
          <>
            <input placeholder={t('Natija (ixtiyoriy)')} aria-label={t('Natija')} maxLength={300} value={izoh} onChange={(ev) => setIzoh(ev.target.value)} />
            <button className="kichik" onClick={() => boglandim(e.zakaz_id, e.tur, izoh).then(onBajarildi)}>{t('Saqlash')}</button>
          </>
        ) : <button className="ikkinchi kichik" onClick={() => setOchiq(true)}>{t("Bog'landim")}</button>}
      </div>
    </div>
  )
}

const sanaQisqa = (iso) => { const [, m, d] = String(iso).split('-').map(Number); return `${d} ${oyKunli(m - 1)}` }

// Xodim bosh sahifasi (kanvas SotuvchiShisha / SotuvchiKassirShisha): 4 ko'rsatkich; chapda «Bugungi ishlar» jadvali
// (beriladi, qaytadi, kechikdi — har qatorda keyingi amal), o'ngda «Ertaga» va «Qo'ng'iroq qilish».
// Alohida kassir rejimida sotuvchi pul olmaydi: qoldiqli zakazda «To'lov kutilmoqda» — mijoz kassaga boradi.
const KUNLAR = [t('Yakshanba'), t('Dushanba'), t('Seshanba'), t('Chorshanba'), t('Payshanba'), t('Juma'), t('Shanba')]
const OYLAR_T = ['yanvar', 'fevral', 'mart', 'aprel', 'may', 'iyun', 'iyul', 'avgust', 'sentabr', 'oktabr', 'noyabr', 'dekabr']
const HOLAT_RANG = { vaqtinchalik: ['ogoh', t('vaqtinchalik')], chegirma_kutilmoqda: ['ogoh', t('chegirma kutilmoqda')], bron: ['tilla', t('bron')], berildi: ['kok', t('mijozda')] }

function XodimBosh({ d, xato, qoldiqlar, pulOladi, onZakaz, onKassa, onBolim, onYangila, boshTab, bugunMs, yangiYopiq }) {
  const hozir = new Date(bugunMs)
  const kun = (iso) => Math.max(1, Math.floor((bugunMs - new Date(`${iso}T00:00:00`).getTime()) / 864e5))
  const ishlar = d ? [
    ...d.olib_ketiladi.map((z) => ({ z, tur: 'olib' })),
    ...d.qaytariladi.map((z) => ({ z, tur: 'qaytar' })),
    ...d.kechikkan.map((z) => ({ z, tur: 'kech' })),
  ] : []
  const ertaga = d ? [...(d.ertaga_olib || []).map((z) => ({ z, tur: 'olib' })), ...(d.ertaga_qaytar || []).map((z) => ({ z, tur: 'qaytar' }))] : []
  const eslatmaSoni = d?.eslatmalar ? d.eslatmalar.filter((e) => !e.boglangan).length : 0
  const qoldiqli = d ? d.olib_ketiladi.filter((z) => z.qoldiq > 0) : []
  const birinchi = (r) => r[0]?.mijoz || ''
  const amal = ({ z, tur }) => {
    if (tur === 'kech') return [t("Qo'ng'iroq"), false]
    if (tur === 'qaytar') return [t('Qabul qilish'), false]
    if (z.qoldiq > 0) return pulOladi ? (z.holat === 'bron' ? [t("To'lov va berish"), false] : [t('Avans olish'), false]) : [t("To'lov kutilmoqda"), true]
    // o'tkazma rahbar tasdig'ini kutmoqda — u «Keldi» demaguncha libos berilmaydi
    if (z.otkazma_kutadi) return [t("O'tkazma tasdig'i kutilmoqda"), true]
    return [t('Libosni berish'), false]
  }
  return (
    <div className="bosh-sahifa xodim-bosh">
      <BoshAmal>
        <button type="button" className="bosh-tugma" onClick={() => onBolim?.('yangi')} disabled={!!yangiYopiq} title={yangiYopiq || undefined}><NavIkona nom="qosh" className="tugma-ikon" />{t('Yangi zakaz')}</button>
      </BoshAmal>
      <BoshXulosa>{`${KUNLAR[hozir.getDay()]}, ${hozir.getDate()} ${t(OYLAR_T[hozir.getMonth()])}${d ? ` · ${tn(ishlar.length, 'bugun {n} ta ish')}` : ''}`}</BoshXulosa>{/* lugat: dinamik — oylar ru.js DINAMIK da */}
      {!pulOladi && (
        <p className="xodim-kassir-izoh"><NavIkona nom="yordam" className="tugma-ikon" /><span><b>{t('Bu salonda pulni kassir qabul qiladi.')}</b> {t("To'lov kerak bo'lgan zakazlar «To'lov kutilmoqda» deb turadi — mijozni kassaga yo'naltiring. To'lov tushgach, libosni bera olasiz.")}</span></p>
      )}
      {d?.smena && !d.smena.ochiq && pulOladi && (
        <div className="ogohlantirish qator-ogoh">
          <span>{t("Smena ochiq emas — to'lov qabul qilib bo'lmaydi.")}</span>
          <button className="ikkinchi kichik" onClick={onKassa}>{t("Kassaga o'tish")}</button>
        </div>
      )}
      {/* Bugun paneli (bitta karta) va grafiklar — kunning ishi tepada, ostida liboslar va grafiklar */}
      {d && (
        <BugunPanel kataklar={[
          { nom: t('Bugun beriladi'), son: d.olib_ketiladi.length, ikon: 'chiqdi', rang: 'tilla', izoh: d.olib_ketiladi.length ? t('birinchisi: {ism}', { ism: birinchi(d.olib_ketiladi) }) : t("bugun yo'q") },
          { nom: t('Bugun qaytadi'), son: d.qaytariladi.length, ikon: 'qaytdi', rang: 'kok', izoh: d.qaytariladi.length ? (d.qaytariladi[0].liboslar || [])[0] || birinchi(d.qaytariladi) : t("bugun yo'q") },
          { nom: t('Kechikkan'), son: d.kechikkan.length, ikon: 'soat', rang: 'pushti', xavf: d.kechikkan.length > 0, izoh: d.kechikkan.length ? t("qo'ng'iroq qiling") : t("kechikkan yo'q") },
          pulOladi
            ? { nom: t('Olinadigan qoldiq'), son: guruhla(qoldiqli.reduce((s, z) => s + z.qoldiq, 0)), ikon: 'kassa', rang: 'sariq', izoh: qoldiqli.length ? tn(qoldiqli.length, '{n} ta zakazda · bugun') : t("bugun qoldiq yo'q") }
            : { nom: t("To'lov kutilmoqda"), son: qoldiqli.length, ikon: 'kassa', rang: 'sariq', izoh: t('mijoz kassaga boradi') },
        ]} />
      )}
      <XodimGrafiklar d={d} onBolim={onBolim} />
      <section className="bugungi-ishlar xodim-ishlar" aria-label={t('Bugungi ishlar')}>
        {xato && <p className="xato">{xato}</p>}
        {!d && !xato && <div className="blok dash-karta ish-yuklanmoqda"><p className="malumot">{t('Yuklanmoqda…')}</p></div>}
        {d && ishlar.length === 0 && ertaga.length === 0 && eslatmaSoni === 0 && (
          <div className="blok ish-bosh"><Belgi nom="bajarildi" /><span><b>{t("Bugun shoshilinch ish yo'q.")}</b> {t("Olib ketish, qaytarish va qo'ng'iroqlar paydo bo'lsa shu yerda va qo'ng'iroqchada chiqadi.")}</span></div>
        )}
        {d && (ishlar.length > 0 || ertaga.length > 0 || eslatmaSoni > 0) && (
          <div className="xodim-tor">
            {ishlar.length > 0 ? (
              <section id="ish-bugun" className={`blok ish-karta xodim-jadval${['olib', 'qaytar', 'kech'].includes(boshTab?.tab) ? ' belgilangan' : ''}`} aria-label={t('Bugungi ishlar jadvali: {n}', { n: ishlar.length })}>
                <h3 className="sanoq-panel-nom"><Belgi nom="kun" className="tugma-ikon" />{t('Bugungi ishlar')}</h3>
                <table className="soz-jadval xodim-ish-jadval">
                  <thead><tr><th>{t('Ish')}</th><th>{t('Mijoz')}</th><th>{t('Libos')}</th><th className="ong">{t('Qoldiq')}</th><th className="ong">{t('Amal')}</th></tr></thead>
                  <tbody>
                    {ishlar.map((ish) => {
                      const { z, tur } = ish
                      const [hr, hn] = tur === 'kech' ? ['qizil', tn(kun(z.qaytarish), '{n} kun kechikdi')] : HOLAT_RANG[z.holat] || ['yopiq', serverNomi(z.holat_nomi) || z.holat]
                      const [tugma, kutish] = amal(ish)
                      return (
                        <tr key={`${tur}-${z.id}`} className={tur === 'kech' ? 'kech' : ''}>
                          <td>
                            <b className="xodim-vaqt">{tur === 'kech' ? kunOyQisqa(z.qaytarish) : t('Bugun')}</b>
                            <small className="xodim-tur"><Belgi nom={tur === 'olib' ? 'chiqdi' : tur === 'qaytar' ? 'qaytdi' : 'soat'} className="tugma-ikon" />{tur === 'olib' ? t('Beriladi') : tur === 'qaytar' ? t('Qaytadi') : t('Kechikdi')}</small>
                          </td>
                          <td><span className="soz-matn"><b>{z.mijoz}</b><small>#{z.raqam} · <span className={`xodim-holat ${hr}`}>{hn}</span></small></span></td>
                          <td>
                            <span className="xodim-libos">
                              {z.rasm ? <img src={z.rasm} alt="" loading="lazy" /> : <span className="sanoq-plitka" aria-hidden="true"><StandartRasm /></span>}
                              <span className="soz-matn"><b>{(z.liboslar || [])[0] || '—'}</b>{z.olcham && <small>{t("o'lcham {o}", { o: z.olcham })}</small>}</span>
                            </span>
                          </td>
                          <td className="ong">{z.qoldiq > 0 ? <b className={tur === 'kech' ? 'qizil' : 'tilla-matn'}>{guruhla(z.qoldiq)}</b> : <span className="soz-mute">{t("to'liq")}</span>}</td>
                          <td className="ong">{kutish
                            ? <span className="soz-holat ogoh">{tugma}</span>
                            : <button type="button" className="ikkinchi kichik xodim-amal" onClick={() => onZakaz(z.id)}>{tugma}</button>}</td>
                        </tr>
                      )
                    })}
                  </tbody>
                </table>
              </section>
            ) : <div className="blok ish-bosh"><Belgi nom="bajarildi" /><span><b>{t("Bugun berish va qaytarish yo'q.")}</b></span></div>}
            <div className="xodim-ong">
              {ertaga.length > 0 && (
                <section className="blok ish-karta xodim-panel" aria-label={t('Ertaga: {n}', { n: ertaga.length })}>
                  <div className="sanoq-panel-bosh"><h3 className="sanoq-panel-nom"><Belgi nom="kun" className="tugma-ikon" />{t('Ertaga')}</h3><small>{tn(ertaga.length, '{n} ta')}</small></div>
                  {ertaga.map(({ z, tur }) => (
                    <button key={`${tur}-${z.id}`} type="button" className="xodim-ertaga" onClick={() => onZakaz(z.id)}>
                      {z.rasm ? <img src={z.rasm} alt="" loading="lazy" /> : <span className="sanoq-plitka" aria-hidden="true"><StandartRasm /></span>}
                      <span className="soz-matn"><b>{z.mijoz}</b><small>{tur === 'olib' ? t('olib ketadi') : t('qaytaradi')} · {(z.liboslar || [])[0] || '—'}</small></span>
                      <span className="soz-holat yopiq">#{z.raqam}</span>
                    </button>
                  ))}
                </section>
              )}
              {eslatmaSoni > 0 && (
                <section id="ish-eslatma" className={`blok ish-karta xodim-panel${boshTab?.tab === 'eslatma' ? ' belgilangan' : ''}`} aria-label={t("Qo'ng'iroq qilish: {n}", { n: eslatmaSoni })}>
                  <div className="sanoq-panel-bosh"><h3 className="sanoq-panel-nom"><Belgi nom="telefon" className="tugma-ikon" />{t("Qo'ng'iroq qilish")}</h3><small>{tn(eslatmaSoni, '{n} ta')}</small></div>
                  <div className="eslatmalar">{d.eslatmalar.map((e) => <Eslatma key={`${e.tur}-${e.zakaz_id}`} e={e} onZakaz={onZakaz} onBajarildi={onYangila} />)}</div>
                </section>
              )}
              {qoldiqlar.length > 0 && pulOladi && (
                <p className="xodim-qoldiq-izoh">{tn(qoldiqlar.length, 'Yana {n} ta zakazda qoldiq bor — libos berilayotganda olinadi.')}{' '}
                  <button type="button" className="havola" onClick={() => onBolim?.('zakazlar')}>{t('Zakazlar')} →</button></p>
              )}
            </div>
          </div>
        )}
      </section>
    </div>
  )
}
const kunOyQisqa = (iso) => { const [, m, d] = String(iso).split('-').map(Number); return `${d} ${oyKunli(m - 1)}` }
