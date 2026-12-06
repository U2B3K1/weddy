import { oyToliq } from './sana'
import { t } from '../../lugat'

export default function MonthNavigation({ oy, onOzgar }) {
  return (
    <div className="kuz-oy-nav">
      <button type="button" className="kuz-strelka" onClick={() => onOzgar(-1)} aria-label={t('Oldingi oy')}>‹</button>
      <div className="kuz-sarlavha">
        <h3 className="kuz-oy">{oyToliq(oy)}</h3>
      </div>
      <button type="button" className="kuz-strelka" onClick={() => onOzgar(1)} aria-label={t('Keyingi oy')}>›</button>
    </div>
  )
}
