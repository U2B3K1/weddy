import { useCallback, useEffect, useState } from 'react'
import { telegramHolat, telegramUlash, telegramUzish, xatoMatni } from '../api'
import { belgili, t } from '../lugat'

// 4.14: eslatmalar bosh ekranda majburiy chiqadi; Telegram — qo'shimcha kanal. Xodim o'z akkauntini bir martalik kod bilan ulaydi.
export default function TelegramBlok({ rahbar }) {
  const [h, setH] = useState(null)
  const [ulash, setUlash] = useState(null)
  const [xato, setXato] = useState('')

  const yukla = useCallback(() => telegramHolat().then(setH).catch(() => {}), [])
  useEffect(() => { yukla() }, [yukla])

  // Kod ko'rsatilgandan keyin bot ulaganini tekshirib turadi
  useEffect(() => {
    if (!ulash) return undefined
    const taymer = setInterval(async () => {
      const yangi = await telegramHolat().catch(() => null)
      if (yangi?.ulangan) { setH(yangi); setUlash(null) }
    }, 3000)
    return () => clearInterval(taymer)
  }, [ulash])

  if (!h) return null
  const bajar = (fn) => async () => { setXato(''); try { await fn() } catch (e) { setXato(xatoMatni(e)) } }

  return (
    <details className={`telegram-blok ${h.ulangan ? 'ulangan' : ''}`}>
      <summary>{h.ulangan ? t('Telegram ulangan — eslatmalar u yerga ham keladi') : t('Eslatmalarni Telegramda ham olish')}</summary>
      <div className="stack">
        {xato && <p className="xato">{xato}</p>}
        {!h.sozlangan && <p className="ogohlantirish">{t('Bot hali serverda sozlanmagan — xabarlar yuborilmaydi (bosh ekrandagi eslatmalar ishlayveradi).')}</p>}
        {h.ulangan ? (
          <>
            <p className="malumot">
              {rahbar
                ? t("Eslatmalar, chegirma so'rovlari, kassa farqi va kunlik hisobot shu Telegram akkauntingizga keladi. Kirishda PIN dan keyin Telegram kod so'raladi.")
                : t('Eslatmalar shu Telegram akkauntingizga keladi.')}
            </p>
            <button className="ikkinchi" onClick={bajar(async () => { await telegramUzish(); await yukla() })}>{t('Telegramni uzish')}</button>
          </>
        ) : ulash ? (
          <>
            <p>{ulash.bot
              ? belgili(t('Telegramda botni oching (*@{bot}*) va shu xabarni yuboring:', { bot: ulash.bot }), 'b')
              : t('Telegramda botni oching va shu xabarni yuboring:')}</p>
            <p className="kod">/start {ulash.kod}</p>
            {ulash.havola && <a className="tugma-havola" href={ulash.havola} target="_blank" rel="noreferrer">{t('Botni ochish')}</a>}
            <p className="malumot">{t("Kod 5 daqiqa amal qiladi. Ulangach bu oyna o'zi yangilanadi.")}</p>
          </>
        ) : (
          <button className="ikkinchi" onClick={bajar(async () => setUlash(await telegramUlash()))}>{t('Telegramni ulash')}</button>
        )}
      </div>
    </details>
  )
}
