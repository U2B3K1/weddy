import { BELGI_D } from '../pages/ezazBelgi'
import { t } from '../lugat'

// Ilova shapkasi. Telefonda (699px gacha) bosh sahifadagidek: chapda «menyu» tugmasi va logo, o'ngda — children;
// menyu tugmasi chapdan chiqadigan navni (.pastki) ochadi. Keng ekranda nav doim chap panelda turadi, shuning uchun
// tugma va logo yashirin — faqat children ko'rinadi.
// `tugmaJoy` (ixtiyoriy, ref) — telefonda yuqori panelning qidiruv va qo'ng'iroqcha tugmalari shu joyga chiziladi (UstkiPanel
// portal bilan): logo bilan bir qatorda, xodim belgisidan oldin (egasining maketi, 2026-12-03)
export default function Shapka({ ochiq, onMenyu, tugmaJoy, children }) {
  return (
    <header className="yuqori">
      <button type="button" className="shapka-menyu" aria-label={ochiq ? t('Menyuni yopish') : t('Menyu')} aria-expanded={ochiq} onClick={onMenyu}>
        <i /><i /><i />
      </button>
      <span className="ilova-logo">
        <svg viewBox="-60 -40 640 640" aria-hidden="true"><path d={BELGI_D} fill="currentColor" /></svg>
        <span className="ilova-logo-matn"><b><span className="logo-keng">LIBOSA</span><span className="logo-tor">Libosa</span></b><small>{t('Kelin liboslari ijarasi')}</small></span>
      </span>
      <div className="shapka-ong">{tugmaJoy && <div className="shapka-tugmalar" ref={tugmaJoy} />}{children}</div>
    </header>
  )
}
