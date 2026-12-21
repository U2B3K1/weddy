import { t, TIL } from './lugat'

// Serverdan keladigan kodlarning ekrandagi nomlari — xom kod («sana_kochirildi») foydalanuvchiga ko'rinmasin.
// Fayl yuklanganda bir marta tarjima qilinadi — til ilova yuklanishidan oldin aniqlangan (lugat/index.js)
export const ZAKAZ_HOLATLARI = {
  vaqtinchalik: t('Vaqtinchalik bron'), chegirma_kutilmoqda: t("Chegirma tasdig'i kutilmoqda"), bron: t('Bron'),
  berildi: t('Berildi'), qaytarildi: t('Qaytarildi (qarz bor)'), yopildi: t('Yopildi'), bekor: t('Bekor qilingan'),
}

export const TARIX_HARAKATLARI = {
  sana_kochirildi: t("Sana ko'chirildi"), libos_almashtirildi: t('Libos almashtirildi'), aksessuar_qoshildi: t("Aksessuar qo'shildi"),
  xizmat_qoshildi: t("Salonchi xizmati qo'shildi"), xizmat_ozgardi: t("Xizmat narxi o'zgardi"), xizmat_olib_tashlandi: t('Salonchi xizmati olib tashlandi'),
  aksessuar_olib_tashlandi: t('Aksessuar olib tashlandi'), moslash_narxi: t('Moslash narxi'), bekor_qilindi: t('Bekor qilindi'),
  avtomatik_bekor: t('Avtomatik bekor qilindi'), boglandi: t("Mijoz bilan bog'lanildi"), tolov_tuzatildi: t("To'lov tuzatildi"),
}

// Planshetdagi ixcham chap panelda (80 px, nom belgi ostida — matn eni 64 px) sig'maydigan so'zlar bo'g'in chegarasida bo'linsin:
// yumshoq tire (U+00AD) faqat so'z qatorga sig'magandagina «Akses-/suarlar» bo'lib ko'rinadi; keng panelda, menyularda va ekran
// o'quvchida nom o'zgarmaydi (egasi, 2026-12-05: «Chap panel shunday ixchamligicha qolsin»). «|» — bo'linish joyi
const YUMSHOQ_TIRE = String.fromCharCode(0xad)
// Ruscha so'zlar uzunroq (docs/TIL_TZ.md): ular ham shu yerda — bir so'zda bir nechta «|» bo'lishi mumkin
const BOGINLAR = Object.fromEntries(['Integrat|siyalar', 'Akses|suarlar', 'Promo|kodlar', 'Inkas|satsiya', 'chegir|malar', 'beruv|chilar',
  'Shart|noma', 'solish|tirish',
  'Инвен|тари|зация', 'Постав|щики', 'Инкас|сация', 'Аксес|суары', 'Настрой|ки', 'Парт|нёры', 'Интегра|ции', 'Промо|коды']
  .map((s) => [s.replaceAll('|', ''), s.replaceAll('|', YUMSHOQ_TIRE)]))
export const bogin = (matn) => String(matn ?? '').replace(/\S+/g, (s) => BOGINLAR[s] || s)

// Serverdan o'zbekcha keladigan qat'iy nomlar (to'lov turi va usuli, standart xarajat moddasi, garov turi, holat) — ekranda
// ilova tilida. Salonning o'zi yozgan nom (o'z moddasi) lug'atda yo'q — o'zgarmay qoladi. Ro'yxat: ru.js → DINAMIK
export const serverNomi = (s) => (s ? t(s) : s)  // lugat: dinamik — ru.js DINAMIK da
// Akademiya mehmonining ismi serverda «Mehmon» (o'quv saloni xodimi) — ilova tilida ko'rsatiladi; boshqa ismlar o'zgarmaydi
export const xodimIsmi = (ism) => (ism === 'Mehmon' ? t('Mehmon') : ism)

// Kassa «Pul harakatlari» tavsifi: «Qoldiq to'lov · #96 Kamola», «Xarajat · Reklama», «Topshirildi · Malikaga»
export function harakatTavsifi(s) {
  const [bosh, ...qolgan] = String(s || '').split(' · ')
  if (!qolgan.length) return serverNomi(bosh)
  let dum = qolgan.join(' · ')
  if (bosh === 'Xarajat') dum = serverNomi(dum)
  else if (bosh === 'Topshirildi' && TIL === 'ru') dum = dum.replace(/ga$/, '')  // «Сдано · Malika»
  return `${serverNomi(bosh)} · ${dum}`
}
