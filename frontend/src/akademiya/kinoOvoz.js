import { TIL } from '../lugat'

// Kirish filmi hikoyachisining ovozi (Kino.jsx). Ruscha filmda — ruscha fayllar (docs/TIL_TZ.md 7-bosqich).
const QOSHIMCHA = TIL === 'ru' ? '-ru' : ''
export const ovozManzil = (i) => `/akademiya/kino-${i + 1}${QOSHIMCHA}.mp3`

// Ovoz elementi foydalanuvchi bosishi ICHIDA ochiladi (akademiyaga kirish ekranidagi «Xush kelibsiz»): iPhone/Safari ovozga
// faqat bosish paytida o'ynatilgan elementda ruxsat beradi, film esa sarlavha yozilib bo'lgach (bir necha soniyadan keyin)
// boshlanadi. Element ovozsiz bir lahza o'ynatilib to'xtatiladi — keyin Kino uning manzilini almashtirib, ovoz bilan o'ynatadi.
export function ovozniOch() {
  try {
    const a = new Audio()
    a.preload = 'auto'
    a.muted = true
    a.src = ovozManzil(0)
    // sekin internetda bu o'ynatish film boshlangandan keyin tugashi mumkin — o'shanda hikoyani to'xtatib qo'ymasin
    a.play()?.then(() => { if (!a.dataset.kino) { a.pause(); a.currentTime = 0 } }).catch(() => {})
    return a
  } catch { return null }
}

// Ochilgan elementni i-sahnaga tayyorlaydi: ovoz yoqiladi, manzil o'sha sahnaniki bo'ladi
export function sahnaga(a, i) {
  a.dataset.kino = '1'
  a.muted = false
  if (!a.src.endsWith(ovozManzil(i))) a.src = ovozManzil(i)
}
