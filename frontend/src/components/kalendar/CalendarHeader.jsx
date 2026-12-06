import MonthNavigation from './MonthNavigation'
import YearNavigation from './YearNavigation'
import { oyToliq } from './sana'

export default function CalendarHeader({ y, m, onOy, onYil }) {
  return (
    <header className="kuz-bosh">
      <MonthNavigation oy={m} onOzgar={onOy} />
      <YearNavigation yil={y} onOzgar={onYil} />
      <p className="kuz-yashirin" aria-live="polite">{oyToliq(m)} {y}</p>
    </header>
  )
}
