// Ulushlar (foizlar) «eng katta qoldiq» usulida: qismlar musbat va jami ular yig'indisiga teng bo'lsa — yig'indi doim 100%.
// Oddiy yaxlitlashda 33,3 + 33,3 + 33,3 → 33 + 33 + 33 = 99% yoki 87,5 + 12,5 → 88 + 13 = 101% chiqardi.
// Jami qismlardan katta bo'lsa (masalan, chiqim kirimdan oshgan) — har biri jamiga nisbatan, yig'indi 100 ga majburlanmaydi.
export default function ulushlar(qiymatlar, jami) {
  if (!jami || jami <= 0) return qiymatlar.map(() => 0)
  const xom = qiymatlar.map((v) => (Math.max(v || 0, 0) * 100) / jami)
  const butun = xom.map(Math.floor)
  const yigindi = qiymatlar.reduce((a, v) => a + Math.max(v || 0, 0), 0)
  if (yigindi !== jami) return xom.map(Math.round)
  let qoldi = 100 - butun.reduce((a, b) => a + b, 0)
  xom.map((v, i) => [v - butun[i], i]).sort((a, b) => b[0] - a[0]).forEach(([, i]) => { if (qoldi > 0) { butun[i] += 1; qoldi -= 1 } })
  return butun
}
