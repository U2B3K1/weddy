// Bosh kadr foni — Lusion uslubidagi "kamera orqaga chekinishi". Ikki alohida qatlamdan iborat:
//   1) VIDEO (qasr.mp4, Seedance 2.5): saroy zali, nur, gulbarg girdobi va kamera chekinishi — "suratga olingan" qism.
//      Sahifa tepasida qimirlamay turganda videoning gulbarglar zal ichida aylanadigan qismi (AYLANISH) takror
//      o'ynaydi; aylantirilganda video to'xtaydi va uning vaqti (currentTime) aylantirishga bog'lanadi — kamera chekinadi.
//      Takror ulanishi va aylantirishga o'tish yumshoq erish bilan (qasrGirdob.js: kadr WebGL tuvalda chiziladi).
//   2) WEBGL (gulbargSahna.js): video ustidagi shaffof tuvalda jonli gulbarglar — kursor ularni tarqatadi,
//      ular yana girdobga qaytadi. Bu qism videoda bo'lishi mumkin emas, chunki u foydalanuvchiga javob beradi.
//
// Qayerga: src/pages/QasrVideo.jsx (gulbargSahna.js shu papkada bo'lsin).
// Ishlatish: Reklama.jsx da  import { QasrVideo } from './QasrVideo'  va
//            <canvas className="rk-sahna" … /> dan KEYIN  <QasrVideo />  qo'yiladi.
import { useEffect, useRef } from 'react'
import { gulbargYarat } from './gulbargSahna'
import { girdobYarat } from './qasrGirdob'

// Takror qismi (ega, 2026-12-07: «videoni o'shanaqa aylangan joyini topib pavtor qilib qo'y», «maydalab ketmay,
// katta hajm vaqtida», «screen qilib tashlagan rasmlardagidek»): 4.3–5.5 s — gulbarg buluti katta, ustunlar va
// gumbaz ko'rinadi, gulbarglar faol aylanadi. Bu qismda kamera sekin chekinadi (bulut ~5% kichrayadi) —
// KATTALIK shu chekinishni kadrni kattalashtirib to'ldiradi, bulut rasmlardagi o'lchamida turadi.
// Sahifa ochilganda LIBOSA yozuvi shu kadr ustida; aylantirish 4.3 s dan davom etadi (undan oldingi girdob ichi
// ishlatilmaydi). Avval bosh kadr 4.3 s da qotib turardi.
const AYLANISH = [4.3, 5.5]
// Takror (2026-12-11): egasi bir marta o'chirtirib ko'rdi, keyin «aylanish effekti yaxshi edi» — qaytarildi.
// false qilinsa sahifa tepasida video 4.3 s kadrida qimirlamay turadi (faqat jonli gulbarglar qimirlaydi).
const TAKROR = true
const BOSHLANISH = AYLANISH[0]
// Kamera chekinishi: video vaqti -> 3.5 s ga nisbatan kichrayish (kadrlarni solishtirib o'lchangan, 0.5 s qadam)
const CHEKINISH = [[3.5, 1], [4, 1.010], [4.5, 1.024], [5, 1.041], [5.5, 1.066], [6, 1.098]]
const chekinish = (t) => {
  for (let i = 1; i < CHEKINISH.length; i++) {
    const [t1, k1] = CHEKINISH[i]
    if (t <= t1) { const [t0, k0] = CHEKINISH[i - 1]; return k0 + (k1 - k0) * Math.max(0, (t - t0) / (t1 - t0)) }
  }
  return CHEKINISH[CHEKINISH.length - 1][1]
}
const KATTALIK = (t) => chekinish(t) / chekinish(AYLANISH[0])

// Tiniq nusxa (2026-12-11, egasi: «videoni tiniqlashtirish», «loyqalik bor»): Kie Video Upscaler 1080p dan 1440 px ga
// siqilgan, 7.9 MB — HAMMA ekranda. Avval telefonga eski 856 px li fayl (3.4 MB) berilardi, lekin tik ekranda kadrning
// o'rtasi ~2.5 baravar cho'ziladi — aynan telefonda eng loyqa chiqardi. Eski fayl (qasr.mp4) zaxira sifatida turibdi.
const VIDEO_SRC = '/video/qasr-hd.mp4?v=1'

// faol — yuklanish ekrani yopila boshlagach true (Reklama.jsx dagi `uygon`). Ungacha faqat video fayli yuklanib turadi:
// gulbarg WebGL'i va har kadrda ishlaydigan sikl ko'rinmaydigan sahna uchun telefonni band qilmaydi.
export function QasrVideo({ faol = true }) {
  const qobiq = useRef(null)
  const video = useRef(null)
  const video2 = useRef(null)   // takror uchun ikkinchi nusxa (qasrGirdob.js) — ulanishda tasvir qotmasin
  const tuval = useRef(null)
  const girdob = useRef(null)

  useEffect(() => {
    const v = video.current, w = qobiq.current
    const bosh = document.querySelector('.rk-bosh')       // bosh kadr bloki — aylantirish shu blok bo'yicha o'lchanadi
    if (!v || !w || !bosh || !faol) return undefined

    // WebGL qatlam: harakat kamaytirilgan rejimda yoqilmaydi
    const tinch = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    const g = tinch ? null : gulbargYarat(tuval.current)
    // Girdob qatlami birinchi kadrni chizgach video yashiriladi (.rk-qasr-girdobli) — ungacha oddiy video ko'rinadi
    const q = tinch ? null : girdobYarat(girdob.current, [v, video2.current], {
      takror: AYLANISH, kattalik: KATTALIK, chek: CHEKINISH[CHEKINISH.length - 1][0] - 0.05,
      tayyor: () => w.classList.add('rk-qasr-girdobli'),
    })
    // ikkinchi nusxa faqat takror qatlami ishlasa yuklanadi (o'sha fayl — brauzer keshidan)
    if (TAKROR && q && video2.current && !video2.current.src) video2.current.src = v.currentSrc || v.src

    // Video fayli topilmasa (yoki brauzer o'qiy olmasa) qatlam yashiriladi — sayt eski WebGL bosh kadri bilan qoladi
    const xato = () => { w.style.display = 'none'; g?.yop(); q?.yop() }
    v.addEventListener('error', xato)

    let maqsad = 0, kadr, ijroYoq = false   // ijroYoq — brauzer videoni o'zi o'ynatishga ruxsat bermadi (qotgan kadr qoladi)
    const olch = () => {
      const H = window.innerHeight
      // 0 — sahifa tepasida (girdob ichida), 1 — video to'liq so'nadigan nuqta (zal uzoqdan, kelin nuqtadek).
      // Oxiri bosh kadr tugagan joyda emas, undan keyingi 0.8 ekranda: matnlar yuqoriga ketayotganda ham
      // kamera chekinishda davom etadi — aks holda so'zlar qimirlab, video qotib turgandek ko'rinadi.
      const oxir = bosh.offsetHeight - H + H * 0.8
      maqsad = Math.min(1, Math.max(0, window.scrollY / oxir))
      // gulbarglar ham video bilan birga "uzoqlashadi" — ular ham videoning BOSHLANISH nuqtasidan start oladi
      const d = v.duration || 15
      g?.sur(BOSHLANISH / d + maqsad * (1 - BOSHLANISH / d))
      // Bosh kadrdan chiqqanda saroy butunlay yo'qolmaydi: ko'k rangga bo'yalib (.rk-qasr-tus), xiralashib,
      // keyingi bo'limlar ortida yarim shaffof fon bo'lib qoladi. --chiq: 0 — bosh kadr ichida, 1 — undan keyin.
      const chiq = Math.min(1, Math.max(0, (window.scrollY - bosh.offsetHeight + H) / (H * 0.8)))
      w.style.setProperty('--chiq', chiq.toFixed(3))
      w.style.opacity = String(1 - chiq * 0.3)            // keyingi bo'limlarda saroy 70% ko'rinadi
      if (tuval.current) tuval.current.style.opacity = String(1 - chiq)   // jonli gulbarglar esa to'liq so'nadi
    }
    // Video vaqti aylantirishga qo'shimcha silliqlashsiz bog'lanadi: sahifa aylantirishining o'zi inersiyali
    // (Reklama.jsx), matnlar va qorayish ham aynan shu holatga ergashadi. Bu yerda yana silliqlansa, tez
    // aylantirganda video ulardan orqada qolib, to'xtagandan keyin ham yurib turardi.
    const sil = () => {
      const [A, B] = AYLANISH
      const takrorda = TAKROR && maqsad < 0.002 && !ijroYoq && !(q && q.ijroYoq())
      if (q) {
        // takrorni (ikki nusxa, uzilishsiz) qasrGirdob.js boshqaradi; aylantirilganda asosiy video bu yerda suriladi
        q.rejim(takrorda ? 'takror' : 'sur')
      } else if (v.duration && takrorda) {
        // WebGL yo'q: oddiy takror — oxiridan boshiga sakraydi
        if (v.paused && !v.seeking) {
          if (v.currentTime < A - 0.05 || v.currentTime > B) v.currentTime = A
          v.play()?.catch(() => { ijroYoq = true })
        } else if (!v.paused && v.currentTime >= B) v.currentTime = A
      } else if (!v.paused) v.pause()
      // Oldingi kadrga o'tish (seek) tugamaguncha yangisini so'ramaymiz — aks holda so'rovlar navbatga
      // yig'ilib, video sakrab-sakrab yuradi. Shu bitta shart harakatni silliq qiladi.
      if (v.duration && !v.seeking && v.paused && !takrorda) {
        const t = BOSHLANISH + maqsad * (v.duration - BOSHLANISH - 0.05)
        if (Math.abs(v.currentTime - t) > 0.03) v.currentTime = t
      }
      kadr = requestAnimationFrame(sil)
    }

    window.addEventListener('scroll', olch, { passive: true })
    window.addEventListener('resize', olch)
    olch(); kadr = requestAnimationFrame(sil)
    return () => {
      window.removeEventListener('scroll', olch)
      window.removeEventListener('resize', olch)
      cancelAnimationFrame(kadr)
      v.removeEventListener('error', xato)
      g?.yop()
      q?.yop()
      w.classList.remove('rk-qasr-girdobli')
    }
  }, [faol])

  return (
    <div ref={qobiq} className="rk-qasr" aria-hidden="true">
      <video ref={video} src={VIDEO_SRC} poster="/video/qasr-poster.jpg" muted playsInline preload="auto" />
      <video ref={video2} className="rk-qasr-ikkinchi" muted playsInline preload="auto" />
      <canvas ref={girdob} className="rk-qasr-girdob" />
      <i className="rk-qasr-vinyetka" />
      <canvas ref={tuval} className="rk-gulbarg" />
      {/* sarlavhalar chiqishidan oldin saroyni qoraytirib, blur beradigan parda (reklama-qasr.css) */}
      <i className="rk-qasr-xira" />
      {/* bosh kadrdan keyin saroyni EZAZ ko'k rangiga bo'yaydigan qatlam (reklama-qasr.css) */}
      <i className="rk-qasr-tus" />
      {/* gumbazdan tushayotgan tilla nur — fonni yoritadi */}
      <i className="rk-qasr-nur" />
    </div>
  )
}
