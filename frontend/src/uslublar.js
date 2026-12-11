// Barcha uslub fayllari — bitta joyda va qat'iy tartibda.
//
// Nega kerak: ilova kodi bosh sahifadan ajratilgan (Ildiz.jsx) va faqat kerak bo'lganda yuklanadi. Uslublar esa
// ataylab ajratilmagan: ular bir-birining ustiga yozadi (masalan, ichki.css dagi umumiy `button`, `h1`, `label`
// qoidalari bosh sahifaga ham ta'sir qiladi), shuning uchun tartib o'zgarsa ko'rinish buziladi. Bu ro'yxat
// ajratishdan oldingi tartibni aynan saqlaydi — qurilgan CSS fayli avvalgisi bilan bayt-bayt bir xil.
//
// Yangi .css fayl qo'shilsa — shu ro'yxatga ham qo'shing (odatda oxiriga). Qo'shilmasa u kech yuklanadigan
// bo'lakka tushib, boshqalardan KEYIN ulanadi va tartib o'zgaradi.
import './brend-rang.css'   // tilla tuslarining standart qiymatlari (scripts/brend_rang.mjs)
import './index.css'
import './ichki.css'
import './yangi-dizayn.css'
import './pages/platforma-fon.css'
import './pages/reklama.css'
import './pages/reklama-qasr.css'
import './pages/kelinlar.css'
import './pages/tashvishlar.css'
import './pages/yakun.css'
import './components/kalendar/kalendar.css'
import './akademiya/akademiya.css'
import './tg/tg.css'
import './brend.css'
