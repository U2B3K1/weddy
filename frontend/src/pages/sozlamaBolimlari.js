// Sozlama bo'limlari: chap paneldagi Sozlama menyusi (App) va telefondagi ochiladigan menyu (Sozlamalar) uchun yagona ro'yxat.
// Guruhlar mazmun bo'yicha (B-36): zakaz qoidalari, narx, liboslar, salon va xodimlar (kassa, filial, rekvizit), ko'rinish
// va xabarlar, xavfsizlik. Avval «Ko'rinish va xabarlar» ichida libos ruxsatlari va artikul, «Narx» ichida bonus turardi.
// «Bron va garov» — avvalgi «Bron va bandlik» va «Garov turlari» (1–3 maydonli ikki bo'lim) birlashgan.
// `izoh` — «Barcha sozlamalar» umumiy ko'rinishidagi qisqa tavsif.
// `sozlar` — sahifa tepasidagi qidiruv uchun kalit so'zlar (bo'lim nomida yo'q, lekin ichida bor narsalar).
import { t } from '../lugat'

export const SOZLAMA_BOLIMLAR = [
  { id: 'bandlik', izoh: t("Bron muddati, tozalash kunlari, garov turlari"), ikon: 'kalendar', nomi: t('Bron va garov'), guruh: 'Zakaz qoidalari', sozlar: 'bufer tozalash avanssiz bron soat qulf daqiqa garov zalog pul hujjat tillo' },
  { id: 'kechikish', izoh: t("Libosni kechiktirgan mijozga kunlik jarima"), ikon: 'soat', nomi: t('Kechikish jarimasi'), guruh: 'Zakaz qoidalari', sozlar: 'jarima kunlik qaytmagan eslatma vaqt' },
  { id: 'qaytarish', izoh: t("Bekor qilinganda avansning qancha qismi qaytadi"), ikon: 'qaytar', nomi: t('Avans qaytarish'), guruh: 'Zakaz qoidalari', sozlar: 'bekor qilish foiz qoida' },
  { id: 'shartnoma', izoh: t("Shartnomaga qo'shiladigan bandlar"), ikon: 'hujjat', nomi: t('Shartnoma bandlari'), guruh: 'Zakaz qoidalari', sozlar: 'band shart hujjat' },
  { id: 'mavsumiy', izoh: t("To'y mavsumida narxga ustama"), ikon: 'quyosh', nomi: t('Mavsumiy narx'), guruh: 'Narx va chegirma', sozlar: 'ustama mavsum hafta kunlari' },
  { id: 'chegirmalar', izoh: t("Sotuvchi bir bosishda beradigan chegirmalar"), ikon: 'foiz', nomi: t('Tayyor chegirmalar'), guruh: 'Narx va chegirma', sozlar: 'chegirma foiz' },
  { id: 'promokod', izoh: t("Salonchi va aksiya kodlari"), ikon: 'yorliq', nomi: t('Promokodlar'), guruh: 'Narx va chegirma', sozlar: 'kod salonchi kodi' },
  { id: 'katalog', izoh: t("Sotuvchi libos qo'sha oladimi, manekin"), ikon: 'katalog', nomi: t("Libos qo'shish va manekin"), guruh: 'Liboslar', sozlar: "tasdiq sotuvchi qo'shadi manekin aksessuar ruxsat" },
  { id: 'artikul', izoh: t("Libos artikulining prefiksi va raqami"), ikon: 'raqam', nomi: t('Libos artikuli'), guruh: 'Liboslar', sozlar: 'prefiks avtomatik raqam' },
  { id: 'xodimlar', izoh: t("PIN, rol va Telegram"), ikon: 'mijozlar', nomi: t('Xodimlar'), guruh: 'Salon va xodimlar', sozlar: 'pin rol telegram sotuvchi kassir rahbar' },
  { id: 'bonus', izoh: t("Sotuvchiga foizli mukofot"), ikon: 'sovga', nomi: t('Sotuvchi bonusi'), guruh: 'Salon va xodimlar', sozlar: 'foiz mukofot' },
  { id: 'kassa', izoh: t("Kim pul qabul qiladi, terminal va o'tkazma"), ikon: 'kassa', nomi: t('Kassa'), guruh: 'Salon va xodimlar', sozlar: "kassir o'tkazma terminal sverka naqdsiz" },
  { id: 'filiallar', izoh: t("Filial va alohida kassa"), ikon: 'joy', nomi: t('Filiallar'), guruh: 'Salon va xodimlar', sozlar: 'filial manzil alohida kassa' },
  { id: 'rekvizitlar', izoh: t("Yuridik nom, manzil, telefon"), ikon: 'bino', nomi: t('Rekvizitlar'), guruh: 'Salon va xodimlar', sozlar: 'stir yuridik nom manzil telefon' },
  { id: 'dastur', izoh: t("Salon logosi, dastur nomi va ikonkasi"), ikon: 'galereya', nomi: t("Dastur ko'rinishi"), guruh: "Ko'rinish va xabarlar", sozlar: "logo ikonka brend premium o'rnatish telefon ekrani pwa dastur nomi" },
  { id: 'dashbord', izoh: t("Dashboard ko'rsatkichlari va kunlik hisobot"), ikon: 'bosh', nomi: t('Dashboard va hisobot'), guruh: "Ko'rinish va xabarlar", sozlar: "kunlik hisobot telegram oylik reja plan qoplamagan oqlamagan bo'sh liboslar" },
  { id: 'sms', izoh: t("Mijozga SMS eslatma va kvitansiya"), ikon: 'xabar', nomi: t('SMS eslatma'), guruh: "Ko'rinish va xabarlar", sozlar: 'sms kvitansiya eskiz' },
  { id: 'integratsiyalar', izoh: t("Telegram bot, Eskiz, Click va Payme"), ikon: 'vilka', nomi: t('Integratsiyalar'), guruh: "Ko'rinish va xabarlar", sozlar: 'telegram bot token eskiz click payme' },
  { id: 'qurilmalar', izoh: t("Ruxsat berilgan qurilmalar va salon paroli"), ikon: 'qurilma', nomi: t('Qurilmalar va parol'), guruh: 'Xavfsizlik', sozlar: 'planshet ruxsat salon paroli login' },
  { id: 'yordam', izoh: t("Platforma egasiga muddatli ruxsat"), ikon: 'yordam', nomi: t('Texnik yordam'), guruh: 'Xavfsizlik', sozlar: 'platforma ruxsat' },
  { id: 'jurnal', izoh: t("Kim nimani qachon o'zgartirgan"), ikon: 'tarix', nomi: t('Jurnal'), guruh: 'Xavfsizlik', sozlar: "amallar kim o'zgartirdi telegram xabarlari" },
]
// Eski bo'lim nomlari (havolalar, «boshlash» ro'yxati) — birlashtirilgan bo'limga olib boradi
export const ESKI_BOLIM = { zalog: 'bandlik' }
// Guruh: nomi va chap paneldagi belgisi (tartib — ro'yxatdagi birinchi uchrashi bo'yicha)
const GURUH_IKON = { 'Zakaz qoidalari': 'zakazlar', 'Narx va chegirma': 'foiz', Liboslar: 'katalog', 'Salon va xodimlar': 'bino', "Ko'rinish va xabarlar": 'xabar', Xavfsizlik: 'qalqon' }
export const GURUHLAR = [...new Set(SOZLAMA_BOLIMLAR.map((b) => b.guruh))].map((nomi) => ({ nomi, ikon: GURUH_IKON[nomi] }))
// Guruh nomi ilova tilida (`guruh` o'zi kalit sifatida o'zbekcha qoladi)
const GURUH_NOMI = {
  'Zakaz qoidalari': t('Zakaz qoidalari'), 'Narx va chegirma': t('Narx va chegirma'), Liboslar: t('Liboslar'),
  'Salon va xodimlar': t('Salon va xodimlar'), "Ko'rinish va xabarlar": t("Ko'rinish va xabarlar"), Xavfsizlik: t('Xavfsizlik'),
}
export const guruhNomi = (g) => GURUH_NOMI[g] || g

// Qidiruv: apostrof shakllari (o' o‘ oʻ) farq qilmaydi, katta-kichik harf ham
const toza = (s) => String(s || '').toLowerCase().replace(/[‘’ʻʼ`´]/g, "'")
export const sozlamaQidir = (q) => {
  const qidir = toza(q).trim()
  if (!qidir) return []
  return SOZLAMA_BOLIMLAR.filter((b) => toza(`${b.nomi} ${b.guruh} ${guruhNomi(b.guruh)} ${b.sozlar}`).includes(qidir))
}
