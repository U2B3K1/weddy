import { TIL, TILLAR, qurilmaTiliniSaqla } from '../lugat'

// Akademiya tili (docs/TIL_TZ.md, 6-bosqich): panel ham, ichki oynadagi ilova ham shu tanlovda. Tanlov qurilmada
// saqlanadi; til sahifa yuklanishidan oldin aniqlanadi, shuning uchun almashtirish — qayta yuklash (kirgan holat qoladi).
export default function TilTugma({ className }) {
  const boshqa = TIL === 'ru' ? 'uz' : 'ru'
  return (
    <button type="button" className={className} lang={boshqa}
      onClick={() => { qurilmaTiliniSaqla(boshqa); window.location.reload() }}>{TILLAR[boshqa]}</button>
  )
}
