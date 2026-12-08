// Platforma ichki sahifalarining orqa foni — "Kelinlar" bo'limidagi qasr rasmi va tepadan
// tushayotgan tilla harflar yomg'iri. Qatlam kontent ORTIDA qolishi uchun z-index: -1 bilan
// tushiriladi; kontentga z-index berilmaydi — ichidagi position:fixed modallar (vitrina,
// rasm-oyna, hujjat, manekin) o'z z-indexlari bilan ishlashda davom etadi.
import { useEffect, useRef } from 'react'
import { yomgirYarat } from './yomgir'
import './platforma-fon.css'

// bezak=false (ichki ish ekranlari): rasm va yomg'irsiz, faqat tun foni + tilla nur — matn kontrasti bir xil bo'ladi.
// nurli: siyoh fon ostida xira saroy rasmi va tepadan tushadigan nur (Kirish ekrani); yomg'ir yo'q.
// rasm — premium salonning kirish foni (Sozlama → «Dastur ko'rinishi»): saroy surati o'rnida, aksi ham shu suratdan
// toliq — kirish ekranlari: surilmaydigan bitta ekran, surat butun ekranni qoplaydi (aksi yo'q). Ilova ichida — tepada surat,
// ostida aksi (sahifa suriladi)
export default function PlatformaFon({ bezak = true, nurli = false, rasm = null, toliq = false }) {
  const yomgir = useRef(null)
  useEffect(() => (bezak && !nurli ? yomgirYarat(yomgir.current) : undefined), [bezak, nurli])
  if (nurli) {
    return (
      <div className={`platforma-fon nurli${toliq ? ' toliq' : ''}`} aria-hidden="true" style={rasm ? { '--zal-rasm': `url("${rasm}")` } : undefined}>
        <img src={rasm || '/kelinlar/saroy.jpg'} alt="" />
        <i className="pf-siyoh" />
        <i className="pf-nur" />
      </div>
    )
  }
  if (!bezak) return <div className="platforma-fon ichki" aria-hidden="true" />
  return (
    <div className="platforma-fon" aria-hidden="true">
      <img src="/kelinlar/saroy.jpg" alt="" />
      <i className="pf-aura" />
      <canvas ref={yomgir} />
    </div>
  )
}
