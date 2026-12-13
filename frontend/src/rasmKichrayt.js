// Tanlangan rasmni brauzerda kichraytiradi (uzun tomoni 1600 px, JPEG) va `data:` manzil qaytaradi.
// E'lon rasmi JSON ichida ketadi (veb panel ham, Telegram Mini App ham) — so'rov kichik bo'lsin; server yana tekshiradi.
export default function rasmKichrayt(fayl, olcham = 1600, sifat = 0.85) {
  return new Promise((hal, rad) => {
    if (!fayl || !/^image\//.test(fayl.type)) { rad(new Error('Faqat rasm tanlang (JPEG, PNG yoki WebP).')); return }
    const url = URL.createObjectURL(fayl)
    const img = new Image()
    img.onload = () => {
      const k = Math.min(1, olcham / Math.max(img.naturalWidth, img.naturalHeight))
      const c = document.createElement('canvas')
      c.width = Math.round(img.naturalWidth * k); c.height = Math.round(img.naturalHeight * k)
      const g = c.getContext('2d')
      g.fillStyle = '#fff'; g.fillRect(0, 0, c.width, c.height)  // shaffof PNG qora bo'lib qolmasin
      g.drawImage(img, 0, 0, c.width, c.height)
      URL.revokeObjectURL(url)
      hal(c.toDataURL('image/jpeg', sifat))
    }
    img.onerror = () => { URL.revokeObjectURL(url); rad(new Error("Rasm o'qilmadi — boshqasini tanlang.")) }
    img.src = url
  })
}
