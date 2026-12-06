import { TIL } from '../../lugat'
// Kalendar uchun sana yordamchilari. Hammasi mahalliy vaqtda: toISOString UTC ga o'tkazib, kunni siljitadi.
export const OYLAR = ['Yanvar', 'Fevral', 'Mart', 'Aprel', 'May', 'Iyun', 'Iyul', 'Avgust', 'Sentabr', 'Oktabr', 'Noyabr', 'Dekabr']
// Ilova tilidagi oy nomlari (docs/TIL_TZ.md). OYLAR — o'zbekcha (hujjatlar va kalitlar uchun) o'zgarmaydi.
const OY_RU = ['Январь', 'Февраль', 'Март', 'Апрель', 'Май', 'Июнь', 'Июль', 'Август', 'Сентябрь', 'Октябрь', 'Ноябрь', 'Декабрь']
const OY_BOSH_UZ = ['Yan', 'Fev', 'Mar', 'Apr', 'May', 'Iyun', 'Iyul', 'Avg', 'Sen', 'Okt', 'Noy', 'Dek']
const OY_BOSH_RU = ['Янв', 'Фев', 'Мар', 'Апр', 'Май', 'Июн', 'Июл', 'Авг', 'Сен', 'Окт', 'Ноя', 'Дек']
const OY_KUNLI_RU = ['янв', 'фев', 'мар', 'апр', 'мая', 'июн', 'июл', 'авг', 'сен', 'окт', 'ноя', 'дек']
// «Noyabr» / «Ноябрь» — to'liq nom (kalendar sarlavhasi, oy tanlovi)
export const oyToliq = (m) => (TIL === 'ru' ? OY_RU : OYLAR)[m]
// «Noy» / «Ноя» — ustun va o'q yorlig'i
export const oyQisqa = (m) => (TIL === 'ru' ? OY_BOSH_RU : OY_BOSH_UZ)[m]
// «7 noy» / «7 ноя» — kun bilan
export const oyKunli = (m) => (TIL === 'ru' ? OY_KUNLI_RU[m] : OYLAR[m].slice(0, 3).toLowerCase())
// «12 dekabr» / «12 декабря» — kun bilan to'liq nom (kichik harf)
const OY_KELISHIK_RU = ['января', 'февраля', 'марта', 'апреля', 'мая', 'июня', 'июля', 'августа', 'сентября', 'октября', 'ноября', 'декабря']
export const oyKunliToliq = (m) => (TIL === 'ru' ? OY_KELISHIK_RU[m] : OYLAR[m].toLowerCase())
// Hafta dushanbadan boshlanadi
export const HAFTA = [['Du', 'Dushanba'], ['Se', 'Seshanba'], ['Ch', 'Chorshanba'], ['Pa', 'Payshanba'], ['Ju', 'Juma'], ['Sh', 'Shanba'], ['Ya', 'Yakshanba']]
const HAFTA_RU = [['Пн', 'Понедельник'], ['Вт', 'Вторник'], ['Ср', 'Среда'], ['Чт', 'Четверг'], ['Пт', 'Пятница'], ['Сб', 'Суббота'], ['Вс', 'Воскресенье']]
// Ilova tilidagi hafta kuni: haftaKuni(0) — «Dushanba» / «Понедельник», haftaKuni(0, true) — «Du» / «Пн»
export const haftaKuni = (i, qisqa) => (TIL === 'ru' ? HAFTA_RU : HAFTA)[i][qisqa ? 0 : 1]
// Date.getDay(): 0 = yakshanba → dushanbadan boshlangan ustun raqami
export const ustun = (y, m, d) => (new Date(y, m, d).getDay() + 6) % 7

export const iso = (y, m, d) => `${y}-${String(m + 1).padStart(2, '0')}-${String(d).padStart(2, '0')}`
export const isoOch = (s) => { const [y, m, d] = s.split('-').map(Number); return { y, m: m - 1, d } }
const sanadan = (k) => iso(k.getFullYear(), k.getMonth(), k.getDate())
export const bugunIso = () => sanadan(new Date())

// new Date(y, m + 1, 0) — oyning oxirgi kuni; kabisa yilini Date o'zi hisobga oladi
export const oyKunlari = (y, m) => new Date(y, m + 1, 0).getDate()
export const kunQosh = (s, n) => { const { y, m, d } = isoOch(s); return sanadan(new Date(y, m, d + n)) }
export const oyQosh = ({ y, m }, n) => { const k = new Date(y, m + n, 1); return { y: k.getFullYear(), m: k.getMonth() } }
export const oylarFarqi = (a, b) => (b.y - a.y) * 12 + (b.m - a.m)
export const kunlarSoni = (a, b) => {
  const x = isoOch(a), y = isoOch(b)
  return Math.round((Date.UTC(y.y, y.m, y.d) - Date.UTC(x.y, x.m, x.d)) / 86400000)
}

// Oyning haftalari: har qator 7 katak, oy tashqarisidagi kataklar — null (4–6 qator chiqadi)
export const haftalar = (y, m) => {
  const katak = [...Array(ustun(y, m, 1)).fill(null), ...Array.from({ length: oyKunlari(y, m) }, (_, i) => iso(y, m, i + 1))]
  while (katak.length % 7) katak.push(null)
  return Array.from({ length: katak.length / 7 }, (_, i) => katak.slice(i * 7, i * 7 + 7))
}
