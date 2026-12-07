import { useCallback, useEffect, useRef, useState } from 'react'
import { TIL, t } from '../lugat'
import { ovozManzil } from './kinoOvoz'

// Kirish filmi (ega talabi, 2026-11-14: akademiya hikoya bilan boshlansin). Besh sahna: har birida ovozsiz aylanadigan
// video, hikoyachi ovozi (Narakeet: o'zbekcha «Shavkat» — `kino-N.mp3`, ruscha «Sergey» — `kino-N-ru.mp3`;
// `manage.py akademiya_ovoz --film [--til ru]`) va subtitr. Ovoz faqat foydalanuvchi «Ko'rish» ni bosgandan keyin
// yoqiladi (brauzer avtomatik ovozga ruxsat bermaydi); salonda ovoz o'chiq bo'lsa ham subtitr bilan tushunarli.
// Matnlar ovoz fayllaridagi bilan so'zma-so'z bir xil (ovoz qayta yozilsa — shu yer ham yangilanadi).
const SAHNALAR = [
  { tasvir: 'kino-tong', matn: t("Bu — bizning salon. Har kuni bu yerga kimdir hayotidagi eng muhim kun uchun libos izlab keladi.") },
  { tasvir: 'bob-mijoz-keldi', matn: t("Madina bugun birinchi marta ishga keldi. Mijozlar ko'p, liboslar undan ham ko'p.") },
  { tasvir: 'kino-daftar', matn: t("Ilgari hammasi daftarda edi. Bitta chalkash yozuv — va bir libos ikki kelinga va'da qilinib qolardi.") },
  { tasvir: 'bob-birinchi-kun', matn: t("Endi unday emas. Kalit bilan birga Nodira opa Madinaga Libosa tizimini ham topshirdi: har bir libos, har bir sana va har bir so'm o'z joyida.") },
  { tasvir: 'hero-madina', matn: t("Endi navbat sizda. Birinchi kundan boshlab qadam-baqadam o'rganasiz. Xato qilishdan qo'rqmang.") },
]
const NOM = t('Nafislik tartibdan boshlanadi')   // film nomi — Libosa shiori
// Hikoyachi ovozi ilova tilida (docs/TIL_TZ.md 7-bosqich): ruscha filmda — ruscha fayllar, o'zbekcha ovoz yangramaydi
const OVOZ_BOR = true
const FILM_SONIYA = TIL === 'ru' ? 39 : 36  // ovoz fayllarining jami uzunligi
const OVOZSIZ_VAQT = 7000  // ovoz o'chiq bo'lsa sahna shuncha turadi (subtitrni o'qish uchun)
const HARAKATSIZ = typeof window !== 'undefined' && window.matchMedia?.('(prefers-reduced-motion: reduce)').matches

// onTugadi — oxirgi sahnadagi «Boshlash» (berilmasa — onYop): ochiq bosh sahifada film tugagach to'g'ri darslarga olib kiradi.
export default function Kino({ onYop, onTugadi }) {
  const [i, setI] = useState(-1)        // -1 — boshlash ekrani
  const [ovoz, setOvoz] = useState(OVOZ_BOR)
  const ichki = useRef(null)
  const bloklandi = useRef(false)   // brauzer ovozga ruxsat bermagani uchun ovoz o'chgan (foydalanuvchi o'chirmagan)
  const iRef = useRef(i)
  useEffect(() => { iRef.current = i }, [i])
  const oxirgi = i === SAHNALAR.length - 1
  const sahna = SAHNALAR[Math.max(i, 0)]

  const keyingi = useCallback(() => setI((x) => Math.min(x + 1, SAHNALAR.length - 1)), [])

  // Sahna almashganda uning ovozi boshlanadi; ovoz tugagach (yoki ovozsiz rejimda vaqt o'tgach) keyingi sahna.
  // Oxirgi sahna o'zi yopilmaydi — o'quvchi «Boshlash» ni bosadi.
  useEffect(() => {
    if (i < 0) return undefined
    const a = ichki.current
    let taymer
    const otish = () => { if (i < SAHNALAR.length - 1) taymer = setTimeout(keyingi, 700) }
    if (ovoz && a) {
      a.currentTime = 0
      a.addEventListener('ended', otish)
      // brauzer ovozga ruxsat bermadi (sahifa hali bosilmagan): ovoz «o'chiq» holatga o'tadi — film subtitr vaqti bilan ketadi,
      // «Ovozni yoqish» bir bosishda yoqadi
      a.play().catch(() => { bloklandi.current = true; setOvoz(false) })
    } else if (i < SAHNALAR.length - 1) {
      taymer = setTimeout(keyingi, OVOZSIZ_VAQT)
    }
    return () => { clearTimeout(taymer); a?.removeEventListener('ended', otish); a?.pause() }
  }, [i, ovoz, keyingi])

  // Afisha: film nomi harfma-harf «bosib» yoziladi, tugagach film o'zi boshlanadi (ega talabi, 2026-11-15; «ijro» tugmasi yo'q).
  // Brauzer ovozga ruxsat bermasa (sahifa bosilmagan bo'lsa) — film subtitr vaqti bilan ketadi.
  const [yozildi, setYozildi] = useState(HARAKATSIZ ? NOM.length : 0)
  useEffect(() => {
    if (i >= 0 || HARAKATSIZ) return undefined
    let n = 0, taymer
    const yoz = () => {
      n += 1; setYozildi(n)
      taymer = n < NOM.length ? setTimeout(yoz, NOM[n - 1] === ' ' ? 190 : 75) : setTimeout(() => setI(0), 1500)
    }
    taymer = setTimeout(yoz, 1000)
    return () => clearTimeout(taymer)
  }, [i])

  // Film tugmasiz, o'zi ochiladi — brauzer esa sahifaga tegilmaguncha ovozga ruxsat bermaydi. Ekranga (tugmadan boshqa
  // joyga) birinchi tegishda ovoz o'zi yoqiladi: afishada — ovoz elementi shu tegishning o'zida «ochib» qo'yiladi
  // (iPhone shuni talab qiladi), sahnada — ruxsat yo'qligi sababli o'chgan ovoz qayta yoqiladi.
  // «Ovozni o'chirish» ni foydalanuvchi o'zi bosgan bo'lsa, tegish ovozni qaytarmaydi.
  useEffect(() => {
    let ochildi = false
    const teg = (e) => {
      const a = ichki.current
      if (!a || e.target.closest?.('button')) return
      if (bloklandi.current) {
        bloklandi.current = false
        a.muted = false; a.play().catch(() => {}); setOvoz(true)
      } else if (iRef.current < 0 && !ochildi) {
        ochildi = true
        a.muted = true
        a.play()?.then(() => { if (iRef.current < 0) { a.pause(); a.currentTime = 0 } a.muted = false }).catch(() => { a.muted = false })
      }
    }
    window.addEventListener('pointerdown', teg, true)
    return () => window.removeEventListener('pointerdown', teg, true)
  }, [])

  useEffect(() => {
    const bos = (e) => { if (e.key === 'Escape') onYop() }
    window.addEventListener('keydown', bos)
    return () => window.removeEventListener('keydown', bos)
  }, [onYop])

  return (
    <div className={`ak-kino${i < 0 ? ' afisha' : ''}`} role="dialog" aria-modal="true" aria-label={t('Libosa Academy — kirish filmi')}>
      {/* tasvir: avval rasm (poster), ustida shu sahnaning videosi; video bo'lmasa rasmning o'zi qoladi */}
      <div key={sahna.tasvir} className="ak-kino-tasvir" style={{ backgroundImage: `url(/akademiya/${sahna.tasvir}.jpg)` }}>
        {/* afishada ham kadr jonli: film to'xtab turgan rasm emas, boshlanishga tayyor sahna */}
        {!HARAKATSIZ && (
          <video src={`/akademiya/${sahna.tasvir}.mp4`} muted loop playsInline autoPlay preload="auto" aria-hidden="true" tabIndex={-1}
            ref={(v) => { if (v) { v.muted = true; v.play?.().catch(() => {}) } }} />
        )}
      </div>
      {/* afishada ham turadi — birinchi tegishda ovozni «ochib» qo'yish uchun (yuqoridagi effekt) */}
      <audio ref={ichki} src={ovozManzil(Math.max(i, 0))} preload="auto" />

      {i < 0 ? (
        // Afisha: kino kabi — tepada-pastda qora tasmalar, o'rtada film nomi va katta «ijro» tugmasi (ega: «filmga o'xshamayapti»)
        <div className="ak-kino-boshi">
          <p className="ak-mono"><b>{t('Libosa Academy')}</b> {t('taqdim etadi')}</p>
          <h1 aria-label={NOM}><span aria-hidden="true">{NOM.slice(0, yozildi)}</span><i aria-hidden="true" /></h1>
          {/* harakat o'chirilgan qurilmada film o'zi boshlanmaydi — tugma bilan */}
          {HARAKATSIZ && <button type="button" className="ak-tugma" autoFocus onClick={() => setI(0)}>{t("Ko'rish →")}</button>}
          <p className="ak-mono">{OVOZ_BOR ? t('Kirish filmi · {n} sahna · {s} soniya · ovoz va subtitr bilan', { n: SAHNALAR.length, s: FILM_SONIYA })
            : t('Kirish filmi · {n} sahna · subtitr bilan', { n: SAHNALAR.length })}</p>
          <button type="button" className="ak-matn-tugma" onClick={onYop}>{t("O'tkazib yuborish →")}</button>
        </div>
      ) : (
        <div className="ak-kino-past">
          <div className="ak-kino-yol" role="img" aria-label={t('{n} sahnadan {i}-si', { n: SAHNALAR.length, i: i + 1 })}>
            {SAHNALAR.map((s, n) => <i key={s.tasvir} className={n < i ? 'otgan' : n === i ? 'hozir' : undefined} />)}
          </div>
          <p key={i} className="ak-kino-matn" aria-live="polite">{sahna.matn}</p>
          <div className="ak-kino-tugmalar">
            {OVOZ_BOR && (
              <button type="button" className="ak-tugma ikkinchi" aria-pressed={ovoz} onClick={() => setOvoz((x) => !x)}>
                {ovoz ? t("Ovozni o'chirish") : t('Ovozni yoqish')}
              </button>
            )}
            {oxirgi
              ? <button type="button" className="ak-tugma" onClick={onTugadi || onYop}>{t('Boshlash →')}</button>
              : <button type="button" className="ak-tugma" onClick={keyingi}>{t('Keyingi →')}</button>}
            {!oxirgi && <button type="button" className="ak-matn-tugma" onClick={onYop}>{t("O'tkazib yuborish")}</button>}
          </div>
        </div>
      )}
    </div>
  )
}
