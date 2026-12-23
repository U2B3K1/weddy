import { useEffect, useState } from 'react'
import { amallarJurnali, som, telegramXabarlari, xatoMatni } from '../api'
import Sahifali from './Sahifalash'
import NavIkona from './NavIkona'
import Yorliqlar, { useKeng } from './Yorliqlar'
import { SPanel, Yorliq } from './SozlamaUI'
import { oyKunli } from './kalendar/sana'
import { t, tn } from '../lugat'

// planshet (yotiq va tik): jurnal sahifasi qisqaroq — panel bitta ekranga sig'adi (310)
const PAST_EKRAN = () => window.matchMedia('(min-width: 700px) and (max-height: 800px), (min-width: 700px) and (max-width: 1199px)').matches

// Kanvas jurnali (server vaqti UTC — mahalliy vaqtda): «bugun 11:20», «kecha 20:05», «7 noy, 17:40»
const qisqaVaqt = (s) => {
  const v = new Date(s), n = (x) => String(x).padStart(2, '0'), soat = `${n(v.getHours())}:${n(v.getMinutes())}`
  const kun = (d) => new Date(d.getFullYear(), d.getMonth(), d.getDate()).getTime()
  const farq = Math.round((kun(new Date()) - kun(v)) / 86_400_000)
  if (farq === 0) return t('bugun {s}', { s: soat })
  if (farq === 1) return t('kecha {s}', { s: soat })
  return `${v.getDate()} ${oyKunli(v.getMonth())}, ${soat}`
}
// Amal turi bo'yicha belgi (libos, sozlama, pul, qurilma, sanoq)
const jurnalBelgi = (h) => (/libos|aksessuar|dona|tannarx|ijara|zalog_oz/.test(h) ? 'katalog'
  : /sozlama/.test(h) ? 'sozlamalar' : /tolov|oy_|smena|kassa/.test(h) ? 'kassa' : /qurilma|platforma/.test(h) ? 'qurilma'
    : /sanoq/.test(h) ? 'raqam' : 'tarix')
// Amal nomlari odam tilida (B-39); lug'atda yo'q kod — «xarajat_tuzatildi» → «Xarajat tuzatildi», apostrof bilan
const HARAKAT = {
  libos_qoshildi: t("Libos qo'shildi"), libos_tasdiqlandi: t('Libos tasdiqlandi'), libos_holati: t("Libos holati o'zgardi"),
  libos_filiali: t("Libos filiali o'zgardi"), filialga_biriktirildi: t('Filialga biriktirildi'), libos_kategoriyasi: t("Libos kategoriyasi o'zgardi"),
  libos_yetkazib_beruvchisi: t("Libos yetkazib beruvchisi o'zgardi"), ijara_narxi_ozgardi: t("Ijara narxi o'zgardi"),
  tannarx_ozgardi: t("Tannarx o'zgardi"), zalog_ozgardi: t("Garov summasi o'zgardi"), aksessuar_qoshildi: t("Aksessuar qo'shildi"),
  dona_holati: t("Dona holati o'zgardi"), sozlama_ozgardi: t("Sozlama o'zgardi"), oy_yopildi: t('Oy yopildi'), oy_qayta_ochildi: t('Oy qayta ochildi'),
  sanoq_bekor_qilindi: t('Sanoq bekor qilindi'), yetkazib_beruvchiga_tolov: t("Yetkazib beruvchiga to'lov"),
  pul_olindi: t('Rahbar kassadan pul oldi'), smena_avtomatik_yopildi: t("Smena o'zi yopildi"), tuzatish_kiritildi: t('Yopilgan oy uchun tuzatish'),
  yetkazib_beruvchi_tolovi_bekor: t("Yetkazib beruvchiga to'lov bekor qilindi"),
  yetkazib_beruvchi_tolovi_ochirildi: t("Yetkazib beruvchiga to'lov o'chirildi"), qurilma_pin_xato: t('Qurilmada PIN xato terildi'),
  platforma_yordam_kirishi: t('Texnik yordam kirdi'), platforma_tarif_ozgardi: t("Tarif o'zgardi (platforma)"), qurilma_filiali: t("Qurilma filiali o'zgardi"),
  xodim_filial_ozgardi: t("Xodim filiali o'zgardi"),
}
const SOZ = [[/\bqoshildi\b/g, "qo'shildi"], [/\bozgardi\b/g, "o'zgardi"], [/\bochirildi\b/g, "o'chirildi"], [/\btolov/g, "to'lov"],
  [/\bozgartirildi\b/g, "o'zgartirildi"], [/\bruyxat/g, "ro'yxat"], [/\broyxat/g, "ro'yxat"]]
const harakatNomi = (h) => {
  if (HARAKAT[h]) return HARAKAT[h]
  let m = h.replaceAll('_', ' ')
  for (const [re, v] of SOZ) m = m.replace(re, v)
  return m.charAt(0).toUpperCase() + m.slice(1)
}
// Holat kodlari odam tilida (libos, aksessuar, dona, promokod)
const HOLAT_NOMI = {
  faol: t('faol'), nofaol: t('nofaol'), bosh: t("bo'sh"), tasdiq_kutilmoqda: t('tasdiq kutilmoqda'), tamirda: t("ta'mirda"), tozalashda: t('tozalashda'),
  sotildi: t('sotildi'), hisobdan_chiqarildi: t('hisobdan chiqarildi'), arxiv: t('arxiv'), yoqolgan: t("yo'qolgan"), toxtatilgan: t("to'xtatilgan"),
}
const holatNomi = (k) => HOLAT_NOMI[k] || k.replaceAll('_', ' ')
// Qiymat odam tilida (QA-09): butun son — summa («100000» → «100 000 so'm»); faqat holat kodi — nomi;
// matn ichida «narx 300000, holat faol» → «narx 300 000 so'm, holat: faol»
const qiymat = (v) => {
  if (v === null || v === undefined || v === '') return '—'
  const m = String(v)
  if (/^-?\d{4,}$/.test(m)) return som(m)
  if (HOLAT_NOMI[m]) return holatNomi(m)
  return m.replace(/\b(narx|tannarx|zalog|garov|summa|bonus|komissiya|chegirma)\s+(-?\d+)\b/g, (_, soz, n) => `${soz} ${som(n)}`)
    .replace(/\bholat\s+([a-z_]+)/g, (_, k) => `${t('holat')}: ${holatNomi(k)}`)
}
// Ilova B: rahbar kim nimani o'zgartirganini ko'radi (oxirgi 200 ta). Telegram xabarlari — bot ishlayaptimi,
// kimga yetib bormagan (oxirgi 100 ta). Ikkalasi ham faqat o'qish uchun.
export default function Jurnal() {
  const [amallar, setAmallar] = useState(null)
  const [xabarlar, setXabarlar] = useState(null)
  const [q, setQ] = useState('')
  const [xato, setXato] = useState('')
  // planshet va kompyuterda ikki yorliq — har biri bitta ekranda (egasi, 2026-12-10, «A»); telefonda ketma-ket
  const keng = useKeng()
  const [yorliq, setYorliq] = useState('jurnal')
  useEffect(() => {
    amallarJurnali().then(setAmallar).catch((e) => setXato(xatoMatni(e)))
    telegramXabarlari().then(setXabarlar).catch(() => setXabarlar([]))
  }, [])

  const s = q.trim().toLowerCase()
  const korinadi = (amallar || []).filter((j) => !s || [harakatNomi(j.harakat), j.harakat, j.obyekt, j.eski, j.yangi, j.xodim]
    .some((v) => String(v ?? '').toLowerCase().includes(s)))
  const yetmagan = (xabarlar || []).filter((x) => x.holat !== 'yuborildi')
  // Yetib bormaganlar sabab bo'yicha guruhlanadi: bir xil «Xodim Telegram ulamagan» qatori 100 marta takrorlanmasin (B-39)
  const sabablar = Object.values(yetmagan.reduce((g, x) => {
    const k = x.xato || x.holat_nomi
    g[k] = g[k] || { sabab: k, soni: 0, xodimlar: new Set() }
    g[k].soni += 1; g[k].xodimlar.add(x.xodim)
    return g
  }, {})).sort((a, b) => b.soni - a.soni)

  const yorliqlar = keng && (
    <Yorliqlar nom={t("Jurnal bo'limlari")} joriy={yorliq} onTanla={setYorliq} className="soz-yorliqlar"
      royxat={[['jurnal', t('Jurnal')], ['telegram', yetmagan.length ? t('Telegram xabarlari ({n})', { n: yetmagan.length }) : t('Telegram xabarlari')]]} />
  )
  return (
    <>
      {yorliqlar}
      {(!keng || yorliq === 'jurnal') && <SPanel id="jurnal" ikon="tarix" nomi={t('Jurnal')} izoh={t("Kim nimani qachon o'zgartirgan (oxirgi 200 ta)")}
        ong={<input type="search" className="soz-tanlov soz-jurnal-qidiruv" placeholder={t('Qidirish: Malika, narx, L001')} aria-label={t('Jurnaldan qidirish')}
          value={q} onChange={(e) => setQ(e.target.value)} />}>
        {xato && <p className="xato">{xato}</p>}
        {amallar === null && !xato && <p className="soz-izoh">{t('Yuklanmoqda…')}</p>}
        {amallar && korinadi.length === 0 && <p className="soz-izoh">{t('Yozuv topilmadi.')}</p>}
        {korinadi.length > 0 && (
          <Sahifali royxat={korinadi} hajm={PAST_EKRAN() ? 5 : 12} kalit={s} nomi="yozuv">{(qism) => qism.map((j, i) => (
            <div key={`${i}-${j.vaqt}`} className="soz-jurnal-q">
              <span className="soz-mute">{qisqaVaqt(j.vaqt)}</span>
              <span className="soz-j-belgi" aria-hidden="true"><NavIkona nom={jurnalBelgi(j.harakat)} className="tugma-ikon" /></span>
              <span className="soz-matn">
                <b>{j.xodim || '—'} · {harakatNomi(j.harakat).toLowerCase()}</b>
                <small>{j.obyekt}{(j.eski || j.yangi) && `: ${qiymat(j.eski)} → ${qiymat(j.yangi)}`}</small>
              </span>
            </div>
          ))}</Sahifali>
        )}
      </SPanel>}
      {(!keng || yorliq === 'telegram') && <SPanel ikon="xabar" nomi={t('Telegram xabarlari')} izoh={yetmagan.length > 0 ? t('Oxirgi {m} ta xabardan {n} tasi yetib bormagan — sababi pastda', { m: xabarlar.length, n: yetmagan.length }) : t('Bot xodimlarga yuborgan oxirgi xabarlar')}>
        {xabarlar === null && <p className="soz-izoh">{t('Yuklanmoqda…')}</p>}
        {xabarlar && xabarlar.length === 0 && <p className="soz-izoh">{t('Hali xabar yuborilmagan.')}</p>}
        {sabablar.length > 0 && (
          <ul className="soz-sabablar">
            {sabablar.map((g) => (
              <li key={g.sabab}>
                <b>{g.sabab}</b> — {tn(g.soni, '{n} ta xabar')} · {[...g.xodimlar].join(', ')}
              </li>
            ))}
            <li className="soz-mute">{t('Ulash: Salon va xodimlar → «Xodimlar» → xodim menyusi → «Telegram».')}</li>
          </ul>
        )}
        {xabarlar && xabarlar.length > 0 && (
          <Sahifali royxat={xabarlar} hajm={PAST_EKRAN() ? (window.matchMedia('(max-height: 800px)').matches ? 3 : 6) : 10} nomi="xabar">{(qism) => (
            <table className="soz-jadval soz-tg-jadval">
              <thead><tr><th>{t('Vaqt')}</th><th>{t('Xabar')}</th><th className="ong">{t('Holat')}</th></tr></thead>
              <tbody>
                {qism.map((x, i) => (
                  <tr key={`${x.vaqt}-${i}`}>
                    <td className="soz-mute">{qisqaVaqt(x.vaqt)}<br />{x.xodim}</td>
                    <td>{x.matn.length > 110 ? `${x.matn.slice(0, 110)}…` : x.matn}</td>
                    <td className="ong">
                      <Yorliq tur={x.holat === 'yuborildi' ? 'yashil' : 'qizil'} title={x.xato || undefined}>{x.holat === 'yuborildi' ? t('yetkazildi') : t('yetmadi')}</Yorliq>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}</Sahifali>
        )}
      </SPanel>}
    </>
  )
}
