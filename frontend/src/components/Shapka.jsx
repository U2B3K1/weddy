import { BELGI_D as BELGI_D_LIBOSA } from '../pages/ezazBelgi'
import { t } from '../lugat'
import BrendBelgi, { useBrendNomi } from './BrendBelgi'

// Ilova shapkasi. Telefonda (699px gacha) bosh sahifadagidek: chapda «menyu» tugmasi va logo, o'ngda — children;
// menyu tugmasi chapdan chiqadigan navni (.pastki) ochadi. Keng ekranda nav doim chap panelda turadi, shuning uchun
// tugma va logo yashirin — faqat children ko'rinadi.
// `tugmaJoy` (ixtiyoriy, ref) — telefonda yuqori panelning qidiruv va qo'ng'iroqcha tugmalari shu joyga chiziladi (UstkiPanel
// portal bilan): logo bilan bir qatorda, xodim belgisidan oldin (egasining maketi, 2026-12-03)
// Premium salonda (o'z brendi) logo va nom salonniki; `libosa` — doim Libosa (platforma paneli).
export default function Shapka({ ochiq, onMenyu, tugmaJoy, libosa = false, children }) {
  const salonNomi = useBrendNomi()
  const nomi = !libosa && salonNomi
  return (
    <header className="yuqori">
      <button type="button" className="shapka-menyu" aria-label={ochiq ? t('Menyuni yopish') : t('Menyu')} aria-expanded={ochiq} onClick={onMenyu}>
        <i /><i /><i />
      </button>
      <span className={`ilova-logo${nomi ? ' ilova-logo-salon' : ''}`}>
        {libosa ? <BrendBelgiLibosa /> : <BrendBelgi />}
        {nomi
          ? <span className="ilova-logo-matn"><b>{nomi}</b></span>
          : <span className="ilova-logo-matn"><b><span className="logo-keng">LIBOSA</span><span className="logo-tor">Libosa</span></b><small>{t('Kelin liboslari ijarasi')}</small></span>}
      </span>
      <div className="shapka-ong">{tugmaJoy && <div className="shapka-tugmalar" ref={tugmaJoy} />}{children}</div>
    </header>
  )
}

function BrendBelgiLibosa() {
  return <svg viewBox="-60 -40 640 640" aria-hidden="true"><path d={BELGI_D_LIBOSA} fill="currentColor" /></svg>
}
