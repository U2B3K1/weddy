import { useEffect, useRef, useState } from 'react'
import { BoshQidir } from './BoshJoy'
import NavIkona from './NavIkona'

// Sahifaning o'z qidiruvi — yuqori qatorda qo'ng'iroqcha oldidagi lupa (308, egasi: «qidiruvni lupacha qilib
// qo'ng'iroqchaning oldiga qo'y»). Bosilganda ostida qidiruv maydoni va natijalar ochiladi; Esc, tashqariga bosish
// yoki natija tanlanganda yopiladi. `children(yop)` — natijalar (tanlanganda `yop()` chaqiriladi)
export default function SahifaQidiruv({ yorliq, placeholder, q, setQ, children }) {
  const [ochiq, setOchiq] = useState(false)
  const joy = useRef(null)
  const input = useRef(null)
  const yop = () => { setOchiq(false); setQ('') }
  useEffect(() => { if (ochiq) input.current?.focus() }, [ochiq])
  useEffect(() => {
    if (!ochiq) return undefined
    const tashqi = (e) => { if (!joy.current?.contains(e.target)) { setOchiq(false); setQ('') } }
    document.addEventListener('pointerdown', tashqi)
    return () => document.removeEventListener('pointerdown', tashqi)
  }, [ochiq, setQ])
  return (
    <BoshQidir>
      <div className="ustki-joy sahifa-qidir" ref={joy}>
        <button type="button" className="ustki-tugma" aria-label={yorliq} title={yorliq} aria-expanded={ochiq}
          onClick={() => (ochiq ? yop() : setOchiq(true))}>
          <NavIkona nom="qidiruv" className="tugma-ikon" />
        </button>
        {ochiq && (
          <div className="ustki-menyu sahifa-qidir-menyu" role="search">
            <label className="qidiruv-maydon">
              <NavIkona nom="qidiruv" className="tugma-ikon" />
              <input ref={input} type="search" enterKeyHint="search" className="jadval-qidiruv" aria-label={yorliq} placeholder={placeholder}
                value={q} onChange={(e) => setQ(e.target.value)} onKeyDown={(e) => { if (e.key === 'Escape') yop() }} />
            </label>
            {children(yop)}
          </div>
        )}
      </div>
    </BoshQidir>
  )
}
