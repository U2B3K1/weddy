import { useState } from 'react'
import { oflaynKesh, som, telefonMatni } from '../api'
import { t } from '../lugat'
import { serverNomi } from '../nomlar'

const HOLAT = {
  vaqtinchalik: t('vaqtinchalik bron'), chegirma_kutilmoqda: t('chegirma kutilmoqda'), bron: t('bron'), berildi: t('mijozda'),
}

// «07.11.2026 10:24» — brauzer tilidan qat'i nazar (C-22)
const ikki = (n) => String(n).padStart(2, '0')
const vaqtMatni = (s) => { const d = new Date(s); return `${ikki(d.getDate())}.${ikki(d.getMonth() + 1)}.${d.getFullYear()} ${ikki(d.getHours())}:${ikki(d.getMinutes())}` }

// 7-bo'lim, S28: internet uzilganda faqat ko'rish rejimi. Yangi zakaz yaratilmaydi (ikki marta bron xavfi) —
// buning uchun qog'oz blanka va mobil internet zaxirasi ishlatiladi.
export default function Oflayn() {
  const [n] = useState(() => new Date())  // sahifa ochilgan payt (render ichida soat o'qilmaydi)
  const d = oflaynKesh.oqi()
  if (!d) {
    return <p className="ogohlantirish">{t("Internet yo'q va qurilmada saqlangan ma'lumot topilmadi. Aloqa tiklangach sahifa o'zi yangilanadi.")}</p>
  }
  // `qoldiq` — olib ketishda olinadigan pul (qog'oz kvitansiya uchun); eski keshda bo'lmasa ko'rsatilmaydi
  const guruh = (sarlavha, royxat, qoldiqBilan = false) => (
    <section className="blok">
      <h3>{sarlavha} ({royxat.length})</h3>
      {royxat.length === 0 && <p className="malumot">{t("Yo'q")}</p>}
      {royxat.map((b) => (
        <p key={`${sarlavha}-${b.raqam}`} className="qator-matn">
          <b>{t('#{n}', { n: b.raqam })}</b> {b.mijoz || '—'} · <a href={`tel:${b.telefon}`}>{telefonMatni(b.telefon)}</a><br />
          {b.liboslar.join(', ')}{b.aksessuarlar.length > 0 ? ` + ${b.aksessuarlar.join(', ')}` : ''} · {HOLAT[b.holat] || b.holat}
          {qoldiqBilan && b.qoldiq != null && <> · <b>{b.qoldiq > 0 ? t('qoldiq {s}', { s: som(b.qoldiq) }) : t("to'langan")}</b></>}
        </p>
      ))}
    </section>
  )
  const b = d.bronlar
  // (726) «bugun» — qurilma soatidan: kesh kechqurun olinib, ertasi kuni ochilsa keshdagi «bugun» kechagi kun edi —
  // kechagi bronlar «Bugun» bo'lib, bugungilari «Ertaga» bo'lib, kecha qaytishi kerak bo'lgan libos kechikkanlarsiz chiqardi
  // (731) faqat oldinga: qurilma soati keshdagi kundan orqada bo'lsa (boshqa vaqt zonasi yarim tundan keyin, noto'g'ri
  // soat) — keshdagi «bugun»; aks holda yangi kesh ham «eski» deb bugungi ro'yxatni yashirardi
  const qurilma = `${n.getFullYear()}-${ikki(n.getMonth() + 1)}-${ikki(n.getDate())}`
  const bugun = d.bugun && qurilma < d.bugun ? d.bugun : qurilma
  const ertaga = bugun === d.bugun ? d.ertaga : null  // keshdan keyingi kun ro'yxati keshda yo'q
  const bugunBor = bugun === d.bugun || bugun === d.ertaga
  return (
    <div className="stack">
      <p className="malumot">{t("Ma'lumot {v} holatiga ko'ra. Yangi zakaz uchun qog'oz blankadan foydalaning.", { v: vaqtMatni(d.olingan) })}</p>
      {!bugunBor && <p className="ogohlantirish">{t("Saqlangan ma'lumot eski — bugungi bronlar unda yo'q. Faqat kechikkan qaytarishlar va garovlar ko'rsatildi.")}</p>}
      {guruh(t('Kechikkan qaytarishlar'), b.filter((x) => x.holat === 'berildi' && x.qaytarish < bugun))}
      {bugunBor && guruh(t('Bugun olib ketiladi'), b.filter((x) => x.olib_ketish === bugun && x.holat !== 'berildi'), true)}
      {bugunBor && guruh(t('Bugun qaytariladi'), b.filter((x) => x.qaytarish === bugun && x.holat === 'berildi'))}
      {ertaga && guruh(t('Ertaga olib ketiladi'), b.filter((x) => x.olib_ketish === ertaga && x.holat !== 'berildi'), true)}
      {ertaga && guruh(t('Ertaga qaytariladi'), b.filter((x) => x.qaytarish === ertaga && x.holat === 'berildi'))}
      {bugunBor && !ertaga && <p className="malumot">{t("Ertangi ro'yxat saqlangan ma'lumotda yo'q — aloqa tiklangach yangilanadi.")}</p>}
      <section className="blok">
        <h3>{t('Saqlanayotgan garovlar')} ({d.zaloglar.length})</h3>
        {d.zaloglar.length === 0 && <p className="malumot">{t("Yo'q")}</p>}
        {d.zaloglar.map((g) => (
          <p key={g.yorliq} className="qator-matn">
            <b>{g.yorliq}</b> {serverNomi(g.turi)} · {t('zakaz')} {t('#{n}', { n: g.zakaz })} · {g.mijoz || '—'} · <a href={`tel:${g.telefon}`}>{telefonMatni(g.telefon)}</a>
          </p>
        ))}
      </section>
    </div>
  )
}
