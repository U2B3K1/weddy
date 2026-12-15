import { useEffect, useMemo, useState } from 'react'
import { dasturKorinishiSaqla } from '../api'
import { SHRIFTLAR, TAYYOR_RANGLAR, TILLA, brendAsosi, shriftOilasi, togriRang } from '../brendRang'
import { t } from '../lugat'
import { SQator } from './SozlamaUI'

// Sozlama → «Dastur ko'rinishi» → «Rang va shrift» (premium, egasi 2026-12-11: «1a 2a 3a 4a»).
// Rang: tayyor ranglardan yoki o'zi tanlaydi — qolgan tuslar (chet, nur, tugma) shu rangdan hisoblanadi (brendRang.js).
// Shrift: tayyor ro'yxatdan, faqat sarlavha va salon nomiga. Saqlanmaguncha ilova o'zgarmaydi — namunada ko'rinadi.
const NAMUNA_MATN = "Abc ʻ' «» Аб Bugungi to'lovlar · Сегодняшние оплаты"

export default function BrendUslub({ d, premium, band, bajar }) {
  const [rang, setRang] = useState(d.brend_rang || '')
  const [shrift, setShrift] = useState(d.brend_shrift || '')
  useEffect(() => { setRang(d.brend_rang || ''); setShrift(d.brend_shrift || '') }, [d.brend_rang, d.brend_shrift])

  // ro'yxatdagi har bir shrift o'z nomi bilan ko'rinsin — faqat kerakli harflar yuklanadi (Google Fonts `text=`)
  useEffect(() => {
    const id = 'brend-shrift-namuna'
    if (document.getElementById(id)) return
    const matn = encodeURIComponent([d.salon, NAMUNA_MATN, ...SHRIFTLAR.map(([, o]) => o)].join(''))
    const oilalar = SHRIFTLAR.map(([, o]) => `family=${o.replace(/ /g, '+')}:wght@700`).join('&')
    document.head.appendChild(Object.assign(document.createElement('link'), {
      id, rel: 'stylesheet', href: `https://fonts.googleapis.com/css2?${oilalar}&text=${matn}&display=swap` }))
  }, [d.salon])

  const asos = useMemo(() => brendAsosi(togriRang(rang) ? rang : TILLA), [rang])
  const oila = shriftOilasi(shrift)
  const ozgardi = rang !== (d.brend_rang || '') || shrift !== (d.brend_shrift || '')
  const standart = !rang && !shrift
  const saqla = (r, s, ok) => bajar(() => dasturKorinishiSaqla({ brend_rang: r, brend_shrift: s }), ok)

  return (
    <>
      <SQator className="bu-ust" nomi={t('Asosiy rang')} izoh={t("Tilla o'rniga. Chet, nur va tugmalar shu rangdan hisoblanadi; qorong'i fon qoladi. Qizil (qarz) va yashil (to'landi) o'zgarmaydi.")}>
        <div className="bu-ranglar" role="radiogroup" aria-label={t('Asosiy rang')}>
          {TAYYOR_RANGLAR.map(([h, nom]) => {
            const tanlangan = (rang || TILLA).toUpperCase() === h
            return (
              <button key={h} type="button" role="radio" aria-checked={tanlangan} className={`bu-rang${tanlangan ? ' tanlangan' : ''}`}
                disabled={!premium || band} onClick={() => setRang(h === TILLA ? '' : h)} title={t(nom) /* lugat: dinamik */}>
                <span style={{ background: h }} aria-hidden="true" /><small>{t(nom) /* lugat: dinamik */}</small>
              </button>
            )
          })}
          <label className={`bu-rang bu-ozi${rang && !TAYYOR_RANGLAR.some(([h]) => h === rang.toUpperCase()) ? ' tanlangan' : ''}`}>
            <input type="color" value={togriRang(rang) ? rang : TILLA} disabled={!premium || band} aria-label={t("O'zingiz tanlang")}
              onChange={(e) => setRang(e.target.value.toUpperCase())} />
            <small>{t("O'zingiz")}</small>
          </label>
        </div>
        {(asos.ochartirildi || asos.surildi) && rang && (
          <p className="soz-izoh bu-ogoh">
            {asos.ochartirildi && t("To'q fonda o'qilishi uchun rang biroz ochartirildi.")}{' '}
            {asos.surildi && t("Qarz (qizil) yoki to'lov (yashil) bilan adashmasligi uchun tus biroz surildi.")}
          </p>
        )}
      </SQator>

      <SQator className="bu-ust" nomi={t('Sarlavha shrifti')} izoh={t("Faqat sarlavhalar va salon nomiga. Jadval, summa va formalar o'qilishi oson bo'lishi uchun Manrope'da qoladi.")}>
        <div className="bu-shriftlar" role="radiogroup" aria-label={t('Sarlavha shrifti')}>
          {[['', 'Manrope'], ...SHRIFTLAR].map(([k, o]) => (
            <button key={k || 'standart'} type="button" role="radio" aria-checked={shrift === k} disabled={!premium || band}
              className={`bu-shrift${shrift === k ? ' tanlangan' : ''}`} onClick={() => setShrift(k)}>
              <b style={{ fontFamily: `'${o}', var(--sans)` }}>{d.salon || o}</b>
              <small>{o}{!k && ` · ${t('standart')}`}</small>
            </button>
          ))}
        </div>
      </SQator>

      {/* namuna: saqlashdan oldin qanday chiqishi — sarlavha, tugma, tanlangan chip va ma'noli ranglar yonma-yon */}
      <div className="bu-namuna" style={{ '--bu': asos.hex }} aria-label={t('Namuna')} role="img">
        <b className="bu-namuna-nom" style={oila ? { fontFamily: `'${oila}', var(--sans)` } : undefined}>{d.salon}</b>
        {/* sahifa sarlavhasi ham shu shriftda — o'zbekcha tutuq belgisi va ruscha harflar qanday chiqishi ko'rinsin */}
        <span className="bu-namuna-sarlavha" style={oila ? { fontFamily: `'${oila}', var(--sans)` } : undefined}>{"Bugungi to'lovlar · Сегодняшние оплаты"}</span>
        <span className="bu-namuna-qator">
          {/* namunadagi tugma pastdagi haqiqiy «Saqlash» bilan adashtirilmasin */}
          <span className="bu-namuna-tugma">{t('Yangi zakaz')}</span>
          <span className="bu-namuna-chip">{t('Bugun')}</span>
          <span className="bu-namuna-son">1 250 000</span>
        </span>
        <span className="bu-namuna-qator">
          <span className="bu-namuna-pill qarz">{t('Qarz')}</span>
          <span className="bu-namuna-pill tolandi">{t("To'landi")}</span>
        </span>
      </div>

      <div className="bu-tugmalar">
        <button type="button" disabled={!premium || band || !ozgardi} aria-busy={band}
          onClick={() => saqla(rang, shrift, t('Rang va shrift saqlandi.'))}>{t('Saqlash')}</button>
        {!standart && (
          <button type="button" className="ikkinchi" disabled={!premium || band}
            onClick={() => saqla('', '', t('Libosa standartiga qaytarildi.'))}>{t('Standartga qaytarish')}</button>
        )}
        {ozgardi && <span className="soz-izoh bu-ogoh" role="status">{t("Tanlov hali saqlanmadi — ilovada «Saqlash» dan keyin o'zgaradi.")}</span>}
      </div>
    </>
  )
}
