import { useEffect, useRef, useState } from 'react'
import { BELGI_D } from '../pages/ezazBelgi'
import { brendRasmOchir, brendRasmYukla, dasturKorinishi, dasturKorinishiSaqla, salonLogoOchir, salonLogoYukla, xatoMatni } from '../api'
import { brendQoy } from '../brend'
import { belgili, t } from '../lugat'
import BrendUslub from './BrendUslub'
import OrnatishKarta from './OrnatishKarta'
import Yorliqlar, { useKeng } from './Yorliqlar'
import { SPanel, SQator, Yorliq } from './SozlamaUI'

// Sozlama → Ko'rinish va xabarlar → «Dastur ko'rinishi» (apps/tenants/brend.py).
// Premium tarifda: salon logosi, dastur nomi va telefon ekranidagi ikonka foni — saqlangach ilovadagi hamma logolar
// va o'rnatiladigan dastur salonniki bo'ladi. Oddiy tarifda bo'lim qulf bilan ko'rinadi: dastur Libosa logosi bilan ishlaydi.
const FONLAR = [['toq', t("To'q")], ['tilla', t('Tilla')], ['oq', t('Oq')], ['libosa', 'Libosa']]

// Yuklanadigan rasmlarga talablar — «i» belgisi bosilganda chiqadi. Majburiy: server shunga qarab rad etadi
// (apps/catalog/rasm.py → ochish: fayl turi, 10 MB, 50 mln piksel); tavsiya — chiroyli chiqishi uchun (brend.py → RASMLAR)
const MAJBURIY = [t('Fayl turi: PNG, JPG yoki WebP'), t('Hajmi 10 MB gacha')]
const TALABLAR = {
  logo: [t("Shaffof fonli PNG — ikonka foni ustida toza turadi"), t("Kvadratga yaqin shakl, kamida 512×512 piksel")],
  'standart-rasm': [t("Tik surat (2:3), kamida 800×1200 piksel"), t("Libos kartasida rasm katakni to'liq qoplaydi — chetlari biroz qirqilishi mumkin")],
  fon: [t("Yotiq surat (16:9), kamida 1920×1080 piksel"), t("Profillar o'qilishi uchun fon xiralashtirib, qoraytirib ko'rsatiladi")],
}

// «i» belgisi: bosilganda rasm talablari ochiladi (yana bosilsa yopiladi)
function Talab({ turi }) {
  const [ochiq, setOchiq] = useState(false)
  return (
    <>
      <button type="button" className="brend-talab-tugma" aria-expanded={ochiq} aria-label={t('Rasm talablari')} onClick={() => setOchiq(!ochiq)}>
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
          <circle cx="12" cy="12" r="9" /><path d="M12 11v5" /><path d="M12 7.5h.01" />
        </svg>
      </button>
      {ochiq && (
        <span className="brend-talab" role="note">
          <b>{t('Majburiy')}</b>
          <ul>{MAJBURIY.map((x) => <li key={x}>{x}</li>)}</ul>
          <b>{t('Tavsiya')}</b>
          <ul>{TALABLAR[turi].map((x) => <li key={x}>{x}</li>)}</ul>
        </span>
      )}
    </>
  )
}

export default function DasturKorinishi() {
  const [d, setD] = useState(null)
  const [nomi, setNomi] = useState('')
  const [xabar, setXabar] = useState({ turi: '', matn: '' })
  const [band, setBand] = useState(false)
  const fayl = useRef(null)
  // planshet va kompyuterda uch yorliq — har biri bitta ekranda (egasi, 2026-12-10, «A»); telefonda ketma-ket
  const keng = useKeng()
  const [yorliq, setYorliq] = useState('rasmlar')
  const kor = (k) => !keng || yorliq === k

  const qoy = (j) => { setD(j); setNomi(j.ilova_nomi || ''); brendQoy(j) }
  useEffect(() => { dasturKorinishi().then(qoy).catch((e) => setXabar({ turi: 'xato', matn: xatoMatni(e) })) }, [])

  const bajar = async (fn, ok) => {
    if (band) return
    setBand(true); setXabar({ turi: '', matn: '' })
    try { qoy(await fn()); setXabar({ turi: 'ok', matn: ok }) } catch (e) { setXabar({ turi: 'xato', matn: xatoMatni(e) }) } finally { setBand(false) }
  }

  if (!d) {
    return (
      <SPanel id="dastur" ikon="galereya" nomi={t("Dastur ko'rinishi")} izoh={t('Salon logosi, rangi, shrifti va telefon ekranidagi ikonka')}>
        <p className="soz-izoh">{xabar.matn || t('Yuklanmoqda…')}</p>
      </SPanel>
    )
  }
  const premium = d.premium
  const logo = d.yuklangan_logo
  // Logo hali yo'q bo'lsa — fon rangi va salon nomining bosh harfi (to'rttasi bir xil Libosa ikonkasi bo'lib qolmasin)
  const harf = (d.salon || '?').trim().charAt(0).toUpperCase()
  const ikonkaIchi = (fon) => {
    if (fon === 'libosa') return <img src="/ikonka/libosa-192.png" alt="" />
    return logo ? <img src={logo} alt="" /> : <b className="brend-ikonka-harf">{harf}</b>
  }

  return (
    <SPanel id="dastur" ikon="galereya" nomi={t("Dastur ko'rinishi")} izoh={t('Salon logosi, rangi, shrifti va telefon ekranidagi ikonka')}
      ong={premium ? <Yorliq tur="yashil">{t('Premium')}</Yorliq> : <Yorliq>{t('Libosa logosi')}</Yorliq>}>
      <div className="brend-sozlama">
        {!premium && (
          <div className="brend-qulf" role="note">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" aria-hidden="true">
              <rect x="5" y="11" width="14" height="10" rx="2" /><path d="M8 11V8a4 4 0 0 1 8 0v3" />
            </svg>
            <span>
              <b>{t("O'z logongiz, rangingiz va shriftingiz — Premium tarifda")}</b>
              <small className="soz-izoh">{t("Premiumda dastur ikonkasidan ichidagi hamma logolargacha salonniki bo'ladi — xodimlar o'z dasturingizdan foydalangandek. Tarifni o'zgartirish uchun platforma bilan bog'laning.")}</small>
            </span>
          </div>
        )}

        {keng && (
          <Yorliqlar nom={t("Dastur ko'rinishi bo'limlari")} joriy={yorliq} onTanla={setYorliq} className="soz-yorliqlar"
            royxat={[['rasmlar', t('Rasmlar')], ['uslub', t('Rang va shrift')], ['ikonka', t('Nom va ikonka')], ['ornatish', t("O'rnatish")]]} />
        )}

        {kor('rasmlar') && <>
        <SQator nomi={<>{t('Salon logosi')}<Talab turi="logo" /></>} izoh={t("PNG (shaffof fonli bo'lsa yaxshi), JPG yoki WebP. Kvadratga yaqin logo ikonkada chiroyli turadi.")}>
          <div className="brend-logo-joy">
            <span className="brend-logo-oldi">
              {logo ? <img src={logo} alt={t('Salon logosi')} /> : <svg viewBox="-60 -40 640 640" aria-hidden="true"><path d={BELGI_D} fill="currentColor" /></svg>}
            </span>
            <input ref={fayl} type="file" accept="image/png,image/jpeg,image/webp" hidden
              onChange={(e) => { const f = e.target.files?.[0]; e.target.value = ''; if (f) bajar(() => salonLogoYukla(f), t('Logo saqlandi.')) }} />
            <button type="button" className="kichik" disabled={!premium || band} aria-busy={band} onClick={() => fayl.current?.click()}>
              {logo ? t('Almashtirish') : t('Logo yuklash')}
            </button>
            {logo && premium && (
              <button type="button" className="ikkinchi kichik" disabled={band} onClick={() => bajar(salonLogoOchir, t('Logo olib tashlandi.'))}>{t('Olib tashlash')}</button>
            )}
          </div>
        </SQator>

        <RasmQator turi="standart-rasm" premium={premium} band={band} bajar={bajar} rasm={d.yuklangan_standart_rasm}
          nomi={t('Libos standart rasmi')} izoh={t("Rasmi yo'q libos va aksessuarlarda chiqadi. Yuklanmasa — logo oq fonda.")}
          ok={t('Standart rasm saqlandi.')} ochdi={t('Standart rasm olib tashlandi.')} />
        <RasmQator turi="fon" premium={premium} band={band} bajar={bajar} rasm={d.yuklangan_fon}
          nomi={t('Kirish oynasi foni')} izoh={t("«Kim kirmoqda?» va PIN oynasi orqasida. Yuklanmasa — saroy zali.")}
          ok={t('Fon saqlandi.')} ochdi={t('Fon olib tashlandi.')} />
        </>}

        {kor('uslub') && <BrendUslub d={d} premium={premium} band={band} bajar={bajar} />}

        {kor('ikonka') && <>
        <SQator nomi={t('Dastur nomi')} izoh={t("Telefon ekranida ikonka ostida chiqadi. Bo'sh bo'lsa — salon nomi.")}>
          <input className="soz-tanlov" maxLength={24} value={nomi} placeholder={d.salon} disabled={!premium} aria-label={t('Dastur nomi')}
            onChange={(e) => setNomi(e.target.value)} />
          {premium && nomi !== (d.ilova_nomi || '') && (
            <button type="button" className="kichik" disabled={band} onClick={() => bajar(() => dasturKorinishiSaqla({ ilova_nomi: nomi.trim() }), t('Dastur nomi saqlandi.'))}>{t('Saqlash')}</button>
          )}
        </SQator>

        <fieldset className="soz-qator brend-fon-qator" disabled={!premium || band}>
          <span className="soz-matn"><b>{t('Ikonka')}</b><small>{t("Telefon ekranida shunday ko'rinadi. iPhone'da ikonka o'rnatish paytida qotadi — o'zgartirsangiz, dasturni qayta o'rnating.")}</small></span>
          <div className="brend-fonlar" role="radiogroup" aria-label={t('Ikonka foni')}>
            {FONLAR.map(([k, nom]) => (
              <label key={k} className="brend-fon">
                <input type="radio" name="ikonka_fon" checked={d.ikonka_fon === k}
                  onChange={() => bajar(() => dasturKorinishiSaqla({ ikonka_fon: k }), t('Ikonka saqlandi.'))} />
                <span className={`brend-ikonka ${k}`}>{ikonkaIchi(k)}</span>
                <span>{nom}</span>
              </label>
            ))}
          </div>
        </fieldset>
        </>}

        {xabar.matn && <p role="status" className={`soz-xabar ${xabar.turi === 'xato' ? 'xato' : ''}`}>{xabar.matn}</p>}
        {kor('ornatish') && premium && <YangilashKorsatma />}
        {kor('ornatish') && <OrnatishKarta doim />}
      </div>
    </SPanel>
  )
}

// Standart libos rasmi va kirish foni: kichik ko'rinish, yuklash/almashtirish, olib tashlash
function RasmQator({ turi, nomi, izoh, rasm, premium, band, bajar, ok, ochdi }) {
  const fayl = useRef(null)
  return (
    <SQator nomi={<>{nomi}<Talab turi={turi} /></>} izoh={izoh}>
      <div className="brend-logo-joy">
        <span className={`brend-rasm-oldi ${turi}`}>{rasm ? <img src={rasm} alt={nomi} /> : <i aria-hidden="true">—</i>}</span>
        <input ref={fayl} type="file" accept="image/png,image/jpeg,image/webp" hidden
          onChange={(e) => { const f = e.target.files?.[0]; e.target.value = ''; if (f) bajar(() => brendRasmYukla(turi, f), ok) }} />
        <button type="button" className="kichik" disabled={!premium || band} aria-busy={band} onClick={() => fayl.current?.click()}>
          {rasm ? t('Almashtirish') : t('Rasm yuklash')}
        </button>
        {rasm && premium && (
          <button type="button" className="ikkinchi kichik" disabled={band} onClick={() => bajar(() => brendRasmOchir(turi), ochdi)}>{t('Olib tashlash')}</button>
        )}
      </div>
    </SQator>
  )
}

// Logo, nom yoki ikonka o'zgargach o'rnatilgan dastur qanday yangilanadi: kompyuter va Android'da brauzer o'zi
// «Ilova yangilanishi mavjud» deb so'raydi (yangi logo va nomni ko'rsatadi) — «Yangilash» bosiladi; iPhone'da qayta o'rnatiladi
function YangilashKorsatma() {
  return (
    <div className="ornatish brend-yangilash" role="note">
      <span className="ornatish-matn">
        <b>{t("O'rnatilgan dastur qanday yangilanadi")}</b>
        <small>{t("Logo, nom yoki ikonkani o'zgartirsangiz, o'rnatilgan dasturda ular darhol emas — bir kun ichida almashadi.")}</small>
      </span>
      <ol className="ornatish-qadamlar">
        <li><span className="ornatish-belgi" aria-hidden="true">1</span>
          {belgili(t("Kompyuter va Android: dastur oynasining tepasida *«Ilova yangilanishi mavjud»* tugmasi chiqadi — bosing"), 'b')}</li>
        <li><span className="ornatish-belgi" aria-hidden="true">2</span>
          {belgili(t("Eski va yangi logo ko'rsatiladi — *«Yangilash»* ni bosing. «O'tkazib yuborish» — eski ikonka qoladi, «O'chirish» — dastur o'chadi"), 'b')}</li>
        <li><span className="ornatish-belgi" aria-hidden="true">3</span>
          {belgili(t("iPhone: ikonka o'zi almashmaydi — dasturni o'chirib, Safari yoki Chrome orqali *qayta o'rnating*"), 'b')}</li>
      </ol>
    </div>
  )
}
