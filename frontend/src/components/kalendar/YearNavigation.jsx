import { t } from '../../lugat'

export default function YearNavigation({ yil, onOzgar }) {
  return (
    <div className="kuz-yil-nav">
      <button type="button" className="kuz-strelka kuz-strelka-kichik" onClick={() => onOzgar(-1)} aria-label={t('Oldingi yil')}>‹</button>
      <span className="kuz-yil">{yil}</span>
      <button type="button" className="kuz-strelka kuz-strelka-kichik" onClick={() => onOzgar(1)} aria-label={t('Keyingi yil')}>›</button>
    </div>
  )
}
