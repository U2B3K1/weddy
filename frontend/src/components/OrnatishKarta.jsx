import { useState } from 'react'
import { brend, iosBrauzer, ornat, useBrend, useOrnatish } from '../brend'
import { belgili, t } from '../lugat'

// «Kim kirmoqda?» oynasi va «Dastur ko'rinishi» sozlamasi: dasturni telefon (kompyuter) ekraniga o'rnatish.
// Android / kompyuter Chrome — bitta tugma (brauzerning o'z oynasi); iPhone — «Ulashish» menyusi orqali, 3 qadamli ko'rsatma
// (Safari, Chrome, Edge, Firefox — har biriga o'z birinchi qadami; Telegram ichida yoki eski iOS'da — qaysi brauzerda ochish kerakligi).
// Dastur ichida ochilgan bo'lsa yoki brauzer o'rnatishni qo'llamasa — hech narsa ko'rsatilmaydi.
const STANDART = '/ikonka/libosa-192.png'

export default function OrnatishKarta({ doim = false }) {
  useBrend()
  const holat = useOrnatish()
  const [korsatma, setKorsatma] = useState(false)
  const [rad, setRad] = useState(false)
  const qaysi = holat === 'ios' ? iosBrauzer() : 'safari'
  if (holat === 'ornatilgan' || (holat === 'yoq' && !doim)) return null
  const b = brend()
  const nomi = b?.premium ? b.nomi : 'Libosa'
  const ikonka = b?.ikonka || STANDART

  const bos = async () => {
    if (holat === 'ios') return setKorsatma(!korsatma)
    if (holat === 'mumkin') setRad(!(await ornat()))
  }
  return (
    <div className={`ornatish${korsatma ? ' ornatish-ochiq' : ''}`}>
      <div className="ornatish-qator">
        <img className="ornatish-ikonka" src={ikonka} alt="" width="52" height="52"
          onError={e => { if (!e.currentTarget.src.endsWith(STANDART)) e.currentTarget.src = STANDART }} />
        <span className="ornatish-matn">
          <b>{t("Dasturni o'rnating")}</b>
          <small>{holat === 'yoq'
            ? t("Chrome yoki Safari'da oching — dastur telefon ekraniga ikonka bo'lib tushadi.")
            : t("«{nomi}» — ekraningizda alohida dastur.", { nomi })}</small>
        </span>
        {holat !== 'yoq' && (
          <button type="button" className="ornatish-tugma" onClick={bos} aria-expanded={holat === 'ios' ? korsatma : undefined}>
            {holat === 'ios' ? (korsatma ? t('Yopish') : t('Qanday?')) : t("O'rnatish")}
          </button>
        )}
      </div>
      {rad && <p className="ornatish-izoh" role="status">{t("O'rnatish bekor qilindi. Istalgan payt qayta bosing.")}</p>}
      {korsatma && (TASHQARIDA[qaysi] ? <p className="ornatish-izoh" role="status">{belgili(TASHQARIDA[qaysi](), 'b')}</p> : (
        <ol className="ornatish-qadamlar">
          <li><span className="ornatish-belgi" aria-hidden="true"><UlashishBelgi /></span>{belgili(BIRINCHI[qaysi](), 'b')}</li>
          <li><span className="ornatish-belgi" aria-hidden="true">＋</span>{belgili(t("Ro'yxatdan *«Uy ekraniga qo'shish»* ni tanlang"), 'b')}</li>
          <li><span className="ornatish-belgi" aria-hidden="true">✓</span>{belgili(t("Yuqorida *«Qo'shish»* ni bosing — ikonka ekranda paydo bo'ladi"), 'b')}</li>
        </ol>
      ))}
    </div>
  )
}

const BIRINCHI = {
  safari: () => t("Safari pastidagi *«Ulashish»* tugmasini bosing (ko'rinmasa — *«···»* ichida)"),
  chrome: () => t("Chrome manzil qatoridagi *«Ulashish»* tugmasini bosing (ko'rinmasa — *«···»* ichida)"),
  edge: () => t("Brauzer menyusidagi *«Ulashish»* ni bosing"),
  firefox: () => t("Brauzer menyusidagi *«Ulashish»* ni bosing"),
}
const TASHQARIDA = {
  tashqi: () => t("Bu oynadan o'rnatib bo'lmaydi: havolani *Safari* yoki *Chrome*da oching."),
  safarida: () => t("Bu iOS versiyasida faqat *Safari* o'rnata oladi: havolani Safari'da oching."),
}

function UlashishBelgi() {
  return (
    <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <path d="M12 15V3M8 7l4-4 4 4" /><path d="M6 11H5a1 1 0 0 0-1 1v8a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-8a1 1 0 0 0-1-1h-1" />
    </svg>
  )
}
