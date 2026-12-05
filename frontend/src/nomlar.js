// Serverdan keladigan kodlarning ekrandagi nomlari — xom kod («sana_kochirildi») foydalanuvchiga ko'rinmasin.
export const ZAKAZ_HOLATLARI = {
  vaqtinchalik: 'Vaqtinchalik bron', chegirma_kutilmoqda: "Chegirma tasdig'i kutilmoqda", bron: 'Bron',
  berildi: 'Berildi', qaytarildi: 'Qaytarildi (qarz bor)', yopildi: 'Yopildi', bekor: 'Bekor qilingan',
}

export const TARIX_HARAKATLARI = {
  sana_kochirildi: "Sana ko'chirildi", libos_almashtirildi: 'Libos almashtirildi', aksessuar_qoshildi: "Aksessuar qo'shildi",
  aksessuar_olib_tashlandi: 'Aksessuar olib tashlandi', moslash_narxi: 'Moslash narxi', bekor_qilindi: 'Bekor qilindi',
  avtomatik_bekor: 'Avtomatik bekor qilindi', boglandi: "Mijoz bilan bog'lanildi", tolov_tuzatildi: "To'lov tuzatildi",
}

// Planshetdagi ixcham chap panelda (80 px, nom belgi ostida — matn eni 64 px) sig'maydigan so'zlar bo'g'in chegarasida bo'linsin:
// yumshoq tire (U+00AD) faqat so'z qatorga sig'magandagina «Akses-/suarlar» bo'lib ko'rinadi; keng panelda, menyularda va ekran
// o'quvchida nom o'zgarmaydi (egasi, 2026-12-05: «Chap panel shunday ixchamligicha qolsin»). «|» — bo'linish joyi
const YUMSHOQ_TIRE = String.fromCharCode(0xad)
const BOGINLAR = Object.fromEntries(['Integrat|siyalar', 'Akses|suarlar', 'Promo|kodlar', 'Inkas|satsiya', 'chegir|malar', 'beruv|chilar',
  'Shart|noma', 'solish|tirish'].map((s) => [s.replace('|', ''), s.replace('|', YUMSHOQ_TIRE)]))
export const bogin = (matn) => String(matn ?? '').replace(/\S+/g, (s) => BOGINLAR[s] || s)
