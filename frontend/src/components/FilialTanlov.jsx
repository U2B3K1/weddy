import { useEffect, useState } from 'react'
import { filiallar, joriyFilial, xatoMatni } from '../api'
import NavIkona from './NavIkona'
import { t } from '../lugat'

// Rahbar filtri (egasi, 2026-12-22: «filiallar mustaqil; rahbar bitta akkauntdan filtr bilan filiallarini kuzatadi»):
// tanlov shu tabda saqlanadi va har so'rovda `X-Filial` bilan ketadi (planshetning o'z filiali — Sozlama → Qurilmalar —
// o'zgarmaydi: rahbar hisobot ko'rib, o'sha planshetdagi sotuvchilarni chiqarib yubormasin). Ro'yxatlar, kalendar, kassa, Dashboard va hisobotlar shu filial bo'yicha, yangi
// zakaz, libos va smena ham shu filialga yoziladi; «Barcha filiallar» — hammasi birga. Sahifadagi filial tanlovlari ham
// shu bitta filtrni almashtiradi (`filialniTanla`): ilova sahifani qayta yuklaydi, yuqori paneldagi yozuv yangilanadi.
const HODISA = 'libosa:filial'

// Filial almashganda ilova sahifani qayta o'rnatadi (App `filialKalit`) — sahifadagi tanlovlar (hisobot turi, davr, katalog
// filtrlari) shu almashishdan keyin saqlanib qolsin. Faqat filial almashganda tiklanadi: sahifaga keyin qaytilsa — boshidan.
// Bu tinglovchi modul yuklanganda, App'nikidan oldin qo'yiladi — sahifa qayta o'rnatilganda `avlod` allaqachon oshgan.
const xotira = {}
let avlod = 0
window.addEventListener(HODISA, () => { avlod += 1 })
export function useFilialdaSaqla(nom, boshlangich) {
  const [v, setV] = useState(() => {
    const x = xotira[nom]
    // faqat sahifa filial almashgan paytda ochiq turgan bo'lsa (`tirik`) — boshqa sahifada filial almashib, keyin bu sahifa
    // Dashboard kartasidan (`boshHolat`) ochilsa, eski filtr kartadagi tanlovni bosib ketmasin
    return x && x.tirik && x.avlod === avlod - 1 ? x.v : typeof boshlangich === 'function' ? boshlangich() : boshlangich
  })
  useEffect(() => { xotira[nom] = { v, avlod, tirik: true } }, [nom, v])
  useEffect(() => () => { if (xotira[nom]) xotira[nom].tirik = false }, [nom])
  return [v, setV]
}
export async function filialniTanla(id) {
  const r = await joriyFilial(id === '' || id == null ? null : Number(id))
  window.dispatchEvent(new Event(HODISA))
  return r
}

// Sahifadagi filial tanlovi uchun: { fil, filial ('' — barchasi), tanla, xato }
export function useFilialFiltri() {
  const [d, setD] = useState(null)
  const [xato, setXato] = useState('')
  useEffect(() => { filiallar().then(setD).catch(() => {}) }, [])
  const tanla = async (v) => { setXato(''); try { await filialniTanla(v) } catch (e) { setXato(xatoMatni(e)) } }
  // filial logini bilan kirgan qurilmada tanlov yo'q — `fil` bo'sh, sahifa tanlovni ko'rsatmaydi
  return { fil: d?.qotirilgan ? [] : d?.filiallar || [], filial: d?.joriy == null ? '' : String(d.joriy), tanla, xato }
}

// Ko'rinayotgan filial: ro'yxat, joriy filial (rahbar tanlovi yoki qurilma filiali) va almashtirish.
// Yuqori paneldagi tugma ham, xodim menyusidagi bo'lim ham shundan foydalanadi.
function useQurilmaFiliali() {
  const [d, setD] = useState(null) // { filiallar, joriy }
  const [band, setBand] = useState(false)
  const [xato, setXato] = useState('')
  useEffect(() => {
    const yukla = () => filiallar().then(setD).catch(() => {})
    yukla()
    window.addEventListener(HODISA, yukla)
    return () => window.removeEventListener(HODISA, yukla)
  }, [])
  // true — filial almashdi (sahifa ma'lumoti qayta yuklanadi), false — o'sha filial tanlandi yoki xato
  const tanla = async (id) => {
    if (id === d.joriy) return false
    setBand(true); setXato('')
    try {
      const r = await joriyFilial(id)
      setD((x) => ({ ...x, joriy: r.joriy }))
      window.dispatchEvent(new Event(HODISA))  // ilova sahifani qayta yuklaydi, boshqa tanlovlar yangilanadi
      return true
    } catch (e) { setXato(xatoMatni(e)); return false } finally { setBand(false) }
  }
  const variantlar = d ? [[null, t('Barcha filiallar'), t("hammasini birga ko'rish")], ...d.filiallar.map((f) => [f.id, f.nomi, f.manzil])] : []
  return { d, band, xato, tanla, variantlar, joriy: d?.filiallar.find((f) => f.id === d.joriy) }
}

function Variantlar({ q, onTanla }) {
  return (
    <>
      {q.variantlar.map(([id, n, izoh]) => (
        <button key={id ?? 'yoq'} type="button" role="menuitemradio" aria-checked={id === q.d.joriy} disabled={q.band} onClick={() => onTanla(id)}>
          <span><b>{n}</b>{izoh && <small>{izoh}</small>}</span>
          {id === q.d.joriy && <NavIkona nom="bajarildi" className="tugma-ikon" />}
        </button>
      ))}
      <p className="malumot">{t("Ro'yxatlar, kassa va hisobotlar shu filial bo'yicha ko'rinadi; yangi zakaz, libos va smena shu filialga yoziladi.")}</p>
      {q.xato && <p className="xato" role="alert">{q.xato}</p>}
    </>
  )
}

// Yuqori paneldagi «Filial: …» (salon nomi o'rnida, foydalanuvchi so'rovi). Rahbar shu yerning o'zida almashtiradi, boshqa
// xodimga — faqat ko'rsatiladi. Salonda filial bo'lmasa — umuman chiqmaydi.
// `ochiq`/`onOch` — UstkiPanel'ning umumiy menyu holati (tashqariga bosish va Escape bilan yopiladi).
export default function FilialTanlov({ rahbar, ochiq, onOch, onOzgardi }) {
  const q = useQurilmaFiliali()
  if (!q.d || q.d.filiallar.length === 0) return null
  const yorliq = q.joriy ? t('Filial: {nom}', { nom: q.joriy.nomi }) : rahbar ? t('Barcha filiallar') : t('Filial tanlanmagan')
  if (!rahbar || q.d.qotirilgan) {  // filial logini bilan kirgan qurilma — filiali qotirilgan, faqat ko'rsatiladi
    return <span className="ustki-pill filial-pill" title={t('Shu qurilma ishlayotgan filial')}><NavIkona nom="joy" />{yorliq}</span>
  }
  const tanla = async (id) => { const ozgardi = await q.tanla(id); if (ozgardi || id === q.d.joriy) onOch(false); if (ozgardi) onOzgardi?.() }
  return (
    <div className="ustki-joy filial-joy">
      <button type="button" className="ustki-pill filial-pill" aria-haspopup="menu" aria-expanded={ochiq} onClick={() => onOch(!ochiq)}
        title={t("Qaysi filial ko'rinsin — almashtirish")}>
        <NavIkona nom="joy" />{yorliq}<NavIkona nom="ong" className="filial-belgi" />
      </button>
      {ochiq && (
        <div className="ustki-menyu filial-menyu" role="menu" aria-label={t('Filialni almashtirish')}>
          <b>{t('Qaysi filial')}</b>
          <Variantlar q={q} onTanla={tanla} />
        </div>
      )}
    </div>
  )
}

// Xodim menyusidagi bo'lim (rahbar Dashboard'ida yuqori panelda qurilma filiali tugmasi yo'q — egasining maketi, 2026-12-02).
// Salonda filial bo'lmasa — chiqmaydi.
export function QurilmaFilialiBolimi({ onOzgardi }) {
  const q = useQurilmaFiliali()
  if (!q.d || q.d.filiallar.length === 0 || q.d.qotirilgan) return null
  return (
    <div className="xodim-filial filial-menyu" role="group" aria-label={t('Shu qurilma filiali')}>
      <b>{t('Qaysi filial')}{q.joriy ? `: ${q.joriy.nomi}` : `: ${t('Barcha filiallar')}`}</b>
      <Variantlar q={q} onTanla={async (id) => { if (await q.tanla(id)) onOzgardi?.() }} />
    </div>
  )
}
