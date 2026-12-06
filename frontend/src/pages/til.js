// Bosh sahifa tili manzildan olinadi: /ru/ — ruscha, qolgan hamma manzil — o'zbekcha. Til almashtirgich oddiy havola
// (sahifa qayta yuklanadi): bosh sahifaning ko'p qismi (sarlavha harflari, slaydlar, gologramma) fayl yuklanganda bir
// marta quriladi — joyida almashtirilsa, eski tildagi bo'laklar qolib ketishi mumkin edi. «Xush kelibsiz» ekrani shu
// sessiyada qayta chiqmaydi (Reklama.jsx dagi KORILDI), shuning uchun qayta yuklanish sezilmaydi.
// Ilova (kirish ekrani va ichki sahifalar) tili — src/lugat: bosh sahifadan «Kirish» bosilganda shu til qurilmada eslab qolinadi.
export const TIL = /^\/ru(\/|$)/.test(window.location.pathname) ? 'ru' : 'uz'
export const TIL_MANZIL = { uz: '/', ru: '/ru/' }
