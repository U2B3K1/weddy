import { useEffect, useRef, useState } from 'react'
import { BELGI_D } from '../pages/ezazBelgi'
import { dasturKorinishi, dasturKorinishiSaqla, salonLogoOchir, salonLogoYukla, xatoMatni } from '../api'
import { brendQoy } from '../brend'
import { belgili, t } from '../lugat'
import OrnatishKarta from './OrnatishKarta'
import { SPanel, SQator, Yorliq } from './SozlamaUI'

// Sozlama → Ko'rinish va xabarlar → «Dastur ko'rinishi» (apps/tenants/brend.py).
// Premium tarifda: salon logosi, dastur nomi va telefon ekranidagi ikonka foni — saqlangach ilovadagi hamma logolar
// va o'rnatiladigan dastur salonniki bo'ladi. Oddiy tarifda bo'lim qulf bilan ko'rinadi: dastur Libosa logosi bilan ishlaydi.
const FONLAR = [['toq', t("To'q")], ['tilla', t('Tilla')], ['oq', t('Oq')], ['libosa', 'Libosa']]

export default function DasturKorinishi() {
  const [d, setD] = useState(null)
  const [nomi, setNomi] = useState('')
  const [xabar, setXabar] = useState({ turi: '', matn: '' })
  const [band, setBand] = useState(false)
  const fayl = useRef(null)

  const qoy = (j) => { setD(j); setNomi(j.ilova_nomi || ''); brendQoy(j) }
  useEffect(() => { dasturKorinishi().then(qoy).catch((e) => setXabar({ turi: 'xato', matn: xatoMatni(e) })) }, [])

  const bajar = async (fn, ok) => {
    if (band) return
    setBand(true); setXabar({ turi: '', matn: '' })
    try { qoy(await fn()); setXabar({ turi: 'ok', matn: ok }) } catch (e) { setXabar({ turi: 'xato', matn: xatoMatni(e) }) } finally { setBand(false) }
  }

  if (!d) {
    return (
      <SPanel id="dastur" ikon="galereya" nomi={t("Dastur ko'rinishi")} izoh={t('Salon logosi va telefon ekranidagi ikonka')}>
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
    <SPanel id="dastur" ikon="galereya" nomi={t("Dastur ko'rinishi")} izoh={t('Salon logosi va telefon ekranidagi ikonka')}
      ong={premium ? <Yorliq tur="yashil">{t('Premium')}</Yorliq> : <Yorliq>{t('Libosa logosi')}</Yorliq>}>
      <div className="brend-sozlama">
        {!premium && (
          <div className="brend-qulf" role="note">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" aria-hidden="true">
              <rect x="5" y="11" width="14" height="10" rx="2" /><path d="M8 11V8a4 4 0 0 1 8 0v3" />
            </svg>
            <span>
              <b>{t("O'z logongiz va ikonkangiz — Premium tarifda")}</b>
              <small className="soz-izoh">{t("Premiumda dastur ikonkasidan ichidagi hamma logolargacha salonniki bo'ladi — xodimlar o'z dasturingizdan foydalangandek. Tarifni o'zgartirish uchun platforma bilan bog'laning.")}</small>
            </span>
          </div>
        )}

        <SQator nomi={t('Salon logosi')} izoh={t("PNG (shaffof fonli bo'lsa yaxshi), JPG yoki WebP. Kvadratga yaqin logo ikonkada chiroyli turadi.")}>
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

        {xabar.matn && <p role="status" className={`soz-xabar ${xabar.turi === 'xato' ? 'xato' : ''}`}>{xabar.matn}</p>}
        {premium && <YangilashKorsatma />}
        <OrnatishKarta doim />
      </div>
    </SPanel>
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
          {belgili(t("iPhone: ikonka o'zi almashmaydi — dasturni o'chirib, Safari orqali *qayta o'rnating*"), 'b')}</li>
      </ol>
    </div>
  )
}
