import { TIL } from '../lugat'

// Kirish filmi hikoyachisining ovozi (Kino.jsx). Ruscha filmda — ruscha fayllar (docs/TIL_TZ.md 7-bosqich).
const QOSHIMCHA = TIL === 'ru' ? '-ru' : ''
export const ovozManzil = (i) => `/akademiya/kino-${i + 1}${QOSHIMCHA}.mp3`
