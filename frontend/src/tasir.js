// «Bu o'zgarish nimaga ta'sir qiladi» (egasi, 2026-12-14): rahbar saqlashdan oldin qaysi hisob o'zgarishi va qaysi biri
// o'zgarmasligini ko'rib qaror qiladi. Matnlar backend qoidalariga mos: finance/reports.libos_xaridi (yetkazib beruvchisiz
// libos puli — olingan oyga, yetkazib beruvchilisi — to'lov yozilgan oyga), yopilgan oy raqami qotgan,
// farqi birinchi ochiq oyga o'tadi (`farq_oyi`, 335).
// Har funksiya {ozgaradi, ozgarmaydi, ogoh} qaytaradi; `x` — serverdagi «xarid oyi» ({oy, yopilgan, farq_oyi, xaridda}) yoki null.
import { som } from './api'
import OyTanlash from './components/OyTanlash'
import { t } from './lugat'

const FOYDA = () => t('Sof foyda va kassadagi pul — libos narxi foydadan ayirilmaydi')
const oyNomi = (oy) => OyTanlash.nomi(oy)
const oylar = (r) => [...r].sort().map(oyNomi).join(', ')
const yopilganOy = (r) => t("{oylar} hisoboti — yopilgan, farq birinchi ochiq oyga yoziladi", { oylar: oylar(r) })
const oySumma = (oy, farq) => (farq > 0
  ? t("{oy}: «Shu oy libos va aksessuar xaridi» {s}ga ko'payadi, «Qo'lingizda qolgan pul» shuncha kamayadi", { oy: oyNomi(oy), s: som(farq) })
  : t("{oy}: «Shu oy libos va aksessuar xaridi» {s}ga kamayadi, «Qo'lingizda qolgan pul» shuncha ko'payadi", { oy: oyNomi(oy), s: som(-farq) }))
const qarzSumma = (nom, farq) => (farq > 0
  ? t("«{nom}»ga qarz {s}ga ko'payadi", { nom, s: som(farq) })
  : t('«{nom}»ga qarz {s}ga kamayadi', { nom, s: som(-farq) }))

export const birlashtir = (...r) => {
  const jam = (k) => [...new Set(r.flatMap((x) => x?.[k] || []))]
  return { ozgaradi: jam('ozgaradi'), ozgarmaydi: jam('ozgarmaydi'), ogoh: jam('ogoh') }
}

export function tannarxTasiri({ eski, yangi, toplam, yb, x }) {
  const farq = yangi - (eski || 0)
  const r = { ozgaradi: [t("Libosning o'zini oqlash («Qoplash») foizi — {s}dan hisoblanadi", { s: som(yangi) })], ozgarmaydi: [FOYDA()], ogoh: [] }
  if (toplam && x && !x.xaridda) r.ozgaradi.push(t("«Xaridlar» sahifasidagi shu to'plam summasi"))
  if (!farq) return r
  if (yb) {
    r.ozgaradi.push(qarzSumma(yb, farq))
    r.ozgarmaydi.push(t("Oylik «Qo'lingizda qolgan pul» — u yetkazib beruvchiga to'langan pulga qarab hisoblanadi"))
  } else if (x?.yopilgan) {
    r.ozgaradi.push(oySumma(x.farq_oyi, farq))
    r.ozgarmaydi.push(yopilganOy([x.oy]))
  } else if (x?.oy) r.ozgaradi.push(oySumma(x.oy, farq))
  else if (x) r.ozgarmaydi.push(t("Oylik xarid summasi — bu libos salon ochilgan paytdagi zaxiraga kiradi"))
  return r
}

export const narxTasiri = () => ({
  ozgaradi: [t('Yangi zakazlardagi ijara narxi')],
  ozgarmaydi: [t("Oldin yozilgan zakazlar summasi va qarzi, o'tgan tushum va foyda")],
})

export const garovTasiri = () => ({
  ozgaradi: [t("Libos berilayotganda taklif qilinadigan garov (hali berilmagan zakazlarda ham)")],
  ozgarmaydi: [t('Allaqachon olingan garovlar'), t('Foyda — garov daromad emas')],
})

export const kategoriyaTasiri = () => ({
  ozgaradi: [t("«Kategoriyalar» hisoboti: libosning o'tgan davrdagi tushumi ham yangi kategoriyaga o'tadi"),
    t("Tozalash kunlari — yangi kategoriyaniki bo'yicha (libosning o'ziniki belgilanmagan bo'lsa)")],
  ozgarmaydi: [t('Umumiy tushum va foyda')],
})

export const filialTasiri = () => ({
  ozgaradi: [t("Filial hisobotlari: libosning xaridi va qoplashi yangi filialga o'tadi — o'tgan oylarda ham")],
  ozgarmaydi: [t("Filiallar tushumi — u zakaz yozilgan filialda qoladi"), t('Butun salon hisoboti')],
})

export const holatTasiri = (holat) => (holat === 'bosh' ? {
  ozgaradi: [t("Libos yana ijaraga tanlanadi va Foyda sahifasidagi umumiy «Qoplash»ga qo'shiladi")],
  ozgarmaydi: [t("O'tgan tushum, foyda va yetkazib beruvchiga qarz")],
} : {
  ozgaradi: [t("Foyda sahifasidagi umumiy «Qoplash» — faqat bor liboslar hisoblanadi, bu libos undan chiqadi"),
    ...(holat === 'sotildi' ? [t("«Xaridlar» hisoboti: libos xaridga kirgan bo'lsa, sotuv puli qaytgan pulga qo'shiladi")] : [])],
  ozgarmaydi: [t("O'tgan tushum, foyda va yetkazib beruvchiga qarz"),
    ...(holat === 'sotildi' ? [t("Kassa va sof foyda — sotuv puli ularga o'zi qo'shilmaydi")] : [])],
})

export const bonusTasiri = () => ({
  ozgaradi: [t("Shu oyda (oy boshidan) qaytarilgan hamma zakazlar bonusi va shu oy sof foydasi")],
  ozgarmaydi: [t("O'tgan oylar bonusi va foydasi — ular eski foizda qoladi")],
})

// Bir yoki ko'p libosga yetkazib beruvchi biriktirish/olib tashlash. `ls` — faqat o'zgaradiganlari; `tolandi` — hozir yoziladigan to'lov
export function yetkazibTasiri({ ls, yangi, nomi, xmap, tolandi = 0, joriyOy }) {
  const r = { ozgaradi: [], ozgarmaydi: [FOYDA()], ogoh: [] }
  const jami = ls.reduce((s, l) => s + Number(l.tannarx || 0), 0)
  if (!jami) return { ...r, ozgaradi: [t("Yetkazib beruvchining liboslar ro'yxati (tannarx yo'q — qarz o'zgarmaydi)")] }
  const eskilar = new Map(), ochiq = new Map(), yopiq = new Set()
  const qosh = (m, k, s) => m.set(k, (m.get(k) || 0) + s)
  for (const l of ls) {
    const pul = Number(l.tannarx || 0), x = xmap?.[l.id]
    if (l.yetkazib_beruvchi) qosh(eskilar, l.yetkazib_beruvchi, pul)
    if (!pul || !x?.oy || (l.yetkazib_beruvchi && yangi)) continue   // biridan ikkinchisiga: oyga oldin ham to'lov kirgan
    if (x.yopilgan) yopiq.add(x.oy)
    qosh(ochiq, x.yopilgan ? x.farq_oyi : x.oy, l.yetkazib_beruvchi ? pul : -pul)
  }
  for (const [id, s] of eskilar) r.ozgaradi.push(qarzSumma(nomi(id), -s))
  if (eskilar.size) r.ozgarmaydi.push(t("Oldingi yetkazib beruvchiga yozilgan to'lovlar — kerak bo'lsa, uning sahifasida o'zingiz bekor qilasiz"))
  if (yangi) {
    if (jami > tolandi) r.ozgaradi.push(qarzSumma(nomi(yangi), jami - tolandi))
    if (tolandi) qosh(ochiq, joriyOy, tolandi)
  }
  for (const [oy, s] of ochiq) if (s) r.ozgaradi.push(oySumma(oy, s))
  if (yangi && !tolandi) r.ozgaradi.push(t("Pul endi yetkazib beruvchiga to'lov yozilgan oyda xarid bo'lib ko'rinadi"))
  if (yopiq.size) r.ozgarmaydi.push(yopilganOy(yopiq))
  return r
}

// Katalogdagi liboslarni bitta xarid qilib yozish: tannarxlar qaytadan yoziladi, puli bugungi oyga o'tadi
export function xaridTasiri({ ls, summa, yb, tolandi, xmap, joriyOy }) {
  const r = { ozgaradi: [t("Har libosning tannarxi va «Qoplash» foizi — oldingi tannarx o'rniga yangisi yoziladi")], ozgarmaydi: [FOYDA()], ogoh: [] }
  const ochiq = new Map([[joriyOy, yb ? tolandi : summa]]), yopiq = new Set()
  for (const l of ls) {
    const x = xmap?.[l.id]
    if (l.yetkazib_beruvchi || !Number(l.tannarx) || !x?.oy) continue
    if (x.yopilgan) yopiq.add(x.oy)
    const oy = x.yopilgan ? x.farq_oyi : x.oy
    ochiq.set(oy, (ochiq.get(oy) || 0) - Number(l.tannarx))
  }
  if (yb && summa > tolandi) r.ozgaradi.push(qarzSumma(yb, summa - tolandi))
  for (const [oy, s] of ochiq) if (s) r.ozgaradi.push(oySumma(oy, s))
  if (yopiq.size) r.ozgarmaydi.push(yopilganOy(yopiq))
  return r
}
