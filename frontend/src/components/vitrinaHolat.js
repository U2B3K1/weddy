// «Mijozga ko'rsatish» rejimi tab sessiyasida saqlanadi (526) — xodim tokeni bilan bir joyda: sahifa yangilansa yoki
// «orqaga»/«oldinga» bilan qaytilsa qoladi, tab yopilsa ikkalasi birga o'chadi. Faqat ko'rsatiladigan maydonlar, egasi — xodim id.
const KALIT = 'weddy-vitrina'
export const vitrinaSaqlangan = () => { try { return JSON.parse(sessionStorage.getItem(KALIT)) } catch { return null } }
export const vitrinaOch = (egasi, liboslar) => {
  const qisqa = liboslar.map(({ id, nomi, olcham, ijara_narxi, kategoriya, rasm_katta, rasmlar }) =>
    ({ id, nomi, olcham, ijara_narxi, kategoriya, rasm_katta, rasmlar }))
  try { sessionStorage.setItem(KALIT, JSON.stringify({ egasi, liboslar: qisqa })) } catch { /* joy yo'q — rejim faqat shu sahifada */ }
  window.dispatchEvent(new CustomEvent('weddy-vitrina', { detail: { egasi, liboslar: qisqa } }))
}
export const vitrinaYop = () => {
  try { sessionStorage.removeItem(KALIT) } catch { /* bo'sh */ }
  window.dispatchEvent(new CustomEvent('weddy-vitrina', { detail: null }))
}
