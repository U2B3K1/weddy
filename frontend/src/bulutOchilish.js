import { useEffect, useRef, useState } from 'react'

// O'rnatilgan dasturning ochilish ekrani (DasturEkrani) uchun bulutli ochilish (egasi, 2026-12-08: «bulutlar ochilib birdan
// keyingisiga o'tib ketsa, 5 sekund animatsiya va kirish ochiladi»). Saytdagi «Xush kelibsiz» ekrani (Reklama.jsx → Yuklanish)
// o'zgarmagan — u tugmali va 8,5 soniya qoladi. Tugma yo'q: osmon.mp4 0,6 s dan boshlanadi va 5,6 s da — bulutlar
// ajralib, saroy hali ko'rinmagan kadrda qotadi (5 soniya; egasi: «bulutlar saroygacha ochilsin, saroyi ko'rinmasin» —
// videoda saroy uchi ~5,8 s dan pastda chiqadi). Foiz shu vaqtga bog'langan. Bulutlar ochilgach keyingi sahifa tuman
// ostida quriladi (onUygon), ikki kadrdan keyin tuman tarqaladi (.rk-ketmoqda, reklama.css) va oxirida onTugadi.
// Video sekin yuklansa yoki ishlamasa (avtoijro to'silgan, internet sust) — taymer 5 soniyada baribir o'tkazadi.
export const BOSH_S = 0.6
export const QOTISH_S = 5.6
export const OSMON = `/yakun/osmon.mp4#t=${BOSH_S}`
const ZAXIRA_MS = 5000
const TUMAN_MS = 1150   // .rk-ketmoqda o'tishi tugashi

// tayyorRef — keyingi sahifa kodi yuklanganmi (dasturda); yuklanmagan bo'lsa foiz 92% da kutadi
export function useBulutOchilish(video, { tayyorRef, onUygon, onTugadi }) {
  const [foiz, setFoiz] = useState(0)
  const [ketmoqda, setKetmoqda] = useState(false)
  const chaqiruv = useRef({ onUygon, onTugadi })
  chaqiruv.current = { onUygon, onTugadi }

  useEffect(() => {
    const v = video.current
    const bosh = performance.now()
    let kadr, taymer, ketdi = false
    const tayyor = () => !tayyorRef || tayyorRef.current
    const ket = () => {
      if (ketdi) return
      ketdi = true
      chaqiruv.current.onUygon?.()
      requestAnimationFrame(() => requestAnimationFrame(() => {
        setKetmoqda(true)
        taymer = setTimeout(() => chaqiruv.current.onTugadi?.(), TUMAN_MS)
      }))
    }
    const qadam = () => {
      // video yursa — uning vaqti, orqada qolsa yoki ishlamasa — taymer; qaysi biri oldinda bo'lsa o'sha
      const vaqtdan = v && v.currentTime >= BOSH_S ? (v.currentTime - BOSH_S) / (QOTISH_S - BOSH_S) : 0
      const p = Math.min(1, Math.max(vaqtdan, (performance.now() - bosh) / ZAXIRA_MS))
      setFoiz(Math.round(Math.min(tayyor() ? 1 : 0.92, 1 - (1 - p) ** 3) * 100))
      if (p >= 1 && tayyor()) ket()
      else kadr = requestAnimationFrame(qadam)
    }
    const boshla = () => { if (v.currentTime < BOSH_S) v.currentTime = BOSH_S }
    // qotish — foizdan alohida: taymer oldin tugab tuman boshlansa ham video QOTISH_S dan o'tmaydi (saroy ko'rinmaydi)
    const qotir = () => { if (v.currentTime >= QOTISH_S) { v.pause(); v.currentTime = QOTISH_S; v.removeEventListener('timeupdate', qotir) } }
    if (v) {
      v.addEventListener('timeupdate', qotir)
      if (v.readyState >= 1) boshla(); else v.addEventListener('loadedmetadata', boshla, { once: true })
      v.play?.()?.catch(() => {})
    }
    kadr = requestAnimationFrame(qadam)
    return () => {
      cancelAnimationFrame(kadr); clearTimeout(taymer)
      v?.removeEventListener('loadedmetadata', boshla); v?.removeEventListener('timeupdate', qotir)
    }
  }, [])   // eslint-disable-line react-hooks/exhaustive-deps

  return { foiz, ketmoqda }
}
