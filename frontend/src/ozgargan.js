// Formadan faqat o'zgartirilgan maydonlar yuboriladi (329). Sahifa soatlab ochiq turishi mumkin: hamma maydon yuborilsa,
// shu orada boshqa qurilmada kiritilgan o'zgarish jimgina eski qiymatga qaytib qolardi.
const bir = (a, b) => JSON.stringify(a ?? null) === JSON.stringify(b ?? null)

export const faqatOzgargan = (yangi, eski) =>
  Object.fromEntries(Object.entries(yangi).filter(([k, v]) => !bir(v, eski?.[k])))
