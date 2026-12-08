// Bandlik hisoblari — Bandlik kalendari va Dashboard'dagi «Bandlik» vidjeti uchun umumiy

// Libosning bir kundagi holati: bron kunlari (band — avans olingan, yoki vaqtinchalik) yoki bron ortidagi tozalash kuni
export function kunHolati(l, k) {
  for (const b of l.bronlar) {
    if (k >= b.dan && k <= b.gacha) return { turi: b.turi === 'mustahkam' ? 'band' : 'vaqtinchalik', b }
    if (k > b.gacha && k <= b.band_gacha) return { turi: 'bufer', b }
  }
  return null
}

// Davr xulosasi: band ulushi, bo'sh libos-kunlar, vaqtinchalik bronlar (zakaz bo'yicha), hozir tozalash/ta'mirdagilar;
// `kunlar` — har kun uchun band (avansli), vaqtinchalik, tozalash kuni va bo'sh liboslar soni
export function bandlikXulosa(rows, kunlar) {
  let band = 0, bufer = 0
  const vaqt = new Set()
  const kunbay = kunlar.map((k) => {
    const s = { sana: k, band: 0, vaqt: 0, bufer: 0, bosh: 0 }
    for (const l of rows) {
      const h = kunHolati(l, k)
      if (!h) { s.bosh++; continue }
      if (h.turi === 'bufer') { s.bufer++; bufer++; continue }
      band++
      if (h.turi === 'vaqtinchalik') { s.vaqt++; vaqt.add(h.b.zakaz_id ?? `${l.id}-${h.b.dan}`) } else s.band++
    }
    return s
  })
  const jami = rows.length * kunlar.length
  return { foiz: jami ? Math.round((band * 100) / jami) : 0, bosh: jami - band - bufer, vaqt: vaqt.size, libos: rows.length,
    tozalash: rows.filter((l) => l.holat === 'tozalashda').length, tamir: rows.filter((l) => l.holat === 'tamirda').length, kunbay }
}
