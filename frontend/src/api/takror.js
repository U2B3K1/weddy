import axios from 'axios'

// Ikki marta bosish himoyasi (327): aynan bir xil yozish so'rovi (usul + manzil + tana) birinchisi ketayotganda yoki
// u tugagandan keyingi OYNA ichida takrorlansa, serverga ikkinchi marta yuborilmaydi — o'sha javob qaytadi. Har tugmaga alohida
// `disabled` qo'yish o'rniga bitta joyda: avval «To'lov yozish» ikki marta bosilsa to'lov ikki marta yozilardi.
const OYNA = 700

const kalit = (cfg) => {
  const tana = cfg.data instanceof FormData
    ? [...cfg.data.entries()].map(([k, v]) => `${k}=${v instanceof Blob ? `${v.name}:${v.size}:${v.lastModified}` : v}`).join('&')
    : cfg.data ?? ''
  return [cfg.method, cfg.url, JSON.stringify(cfg.params ?? null), cfg.headers?.Authorization ?? '', tana].join('|')
}

export default function takrorHimoya(klient) {
  const yubor = axios.getAdapter(klient.defaults.adapter)
  const yolda = new Map()
  klient.defaults.adapter = (cfg) => {
    if (cfg.method === 'get') return yubor(cfg)
    const k = kalit(cfg)
    // orada boshqa yozish amali bo'lsa — tugagan javob eskirgan (masalan: band qildi → bo'shatdi → yana band qildi)
    for (const [b, y] of yolda) if (b !== k && y.tugadi) yolda.delete(b)
    const bor = yolda.get(k)
    if (bor) return bor.javob.then((r) => ({ ...r }))
    const y = { tugadi: false }
    y.javob = yubor(cfg)
    yolda.set(k, y)
    y.javob.then(() => {
      y.tugadi = true
      setTimeout(() => { if (yolda.get(k) === y) yolda.delete(k) }, OYNA)
    }, () => yolda.delete(k))  // xato bo'lsa darhol qayta urinish mumkin
    return y.javob.then((r) => ({ ...r }))
  }
}
