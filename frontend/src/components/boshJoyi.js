import { createContext } from 'react'

// Bo'lim boshidagi joylar (App beradi): sarlavha ostidagi xulosa va tablar qatorining o'ngidagi tugma — BoshJoy.jsx;
// sozlamaYon — keng ekranda chap paneldagi Sozlama bo'limlari ro'yxati joyi; nomAmal — sarlavha (salom) ostidagi
// boshqaruvlar; asbob — yuqori qatordagi boshqaruvlar (qo'ng'iroqcha va xodim orasida). Dashboard'ning filial va davr
// tanlovlari: kompyuterda (≥1024) yuqori qatorda, kichikroq ekranda salom ostida
export const BoshJoyi = createContext({ xulosa: null, amal: null, sozlamaYon: null, nomAmal: null, asbob: null })
