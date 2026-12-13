import { useCallback, useRef } from 'react'

// Kechikkan eski javob yangisining ustiga yozilmasin (327): oy, filial yoki qidiruv tez almashtirilganda oldingi so'rov keyinroq
// qaytsa, tanlangan oy ostida boshqa oyning raqami qolardi. `oxirgi(so'rov, qo'y)` — `qo'y` faqat eng so'nggi so'rov uchun
// chaqiriladi; eskisining javobi ham, xatosi ham tashlanadi (kutib turgan `await` baribir tugaydi).
export default function useOxirgi() {
  const n = useRef(0)
  return useCallback((sorov, qoy) => {
    const k = ++n.current
    return sorov.then((r) => { if (k === n.current) qoy(r); return r },
      (e) => { if (k === n.current) throw e })
  }, [])
}
