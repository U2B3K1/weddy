import { createContext } from 'react'

// Bo'lim boshidagi joylar (App beradi): sarlavha ostidagi xulosa va tablar qatorining o'ngidagi tugma — BoshJoy.jsx;
// sozlamaYon — keng ekranda chap paneldagi Sozlama bo'limlari ro'yxati joyi; nomAmal — sarlavha (salom) ostidagi
// boshqaruvlar; asbob — yuqori qatordagi boshqaruvlar (qo'ng'iroqcha va xodim orasida). Dashboard'ning filial va davr
// tanlovlari: kompyuterda (≥1024) yuqori qatorda, kichikroq ekranda salom ostida
// qidir — sahifaning o'z qidiruvi lupasi (Sozlama), qo'ng'iroqcha oldida (308)
export const BoshJoyi = createContext({ xulosa: null, amal: null, sozlamaYon: null, nomAmal: null, asbob: null, qidir: null })
