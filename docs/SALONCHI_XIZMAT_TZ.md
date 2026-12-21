# Salonchi xizmati (makiyaj va boshqa) — reja

Sana: 2026-12-15. Holat: **1-bosqich qurildi** (PROGRESS 346). Egasi qarorlari — pastda «Qarorlar».

## 1. Egasining talabi

- Libosning ijara narxi boshida aniq kiritiladi — **o'zgarmaydi**.
- Libos ijaraga berilayotganda salon makiyaj kabi xizmatlar ham taklif qiladi. Xizmat — **alohida narx**; uni kiritish va o'zgartirish imkoni kerak.
- Misol: libos 5 mln. Salonchi xizmati qo'shilsa — 5,5 mln. Mijozga ikkala narx aytiladi: «salonchi bilan 5,5 mln, usiz 5 mln».
- Salonchi xizmati uchun **alohida hisobot**.
- Salonchi orqali kelgan mijozni yozish **bor** (qayta qilinmaydi).
- Salonchiga pul berish **hozir yo'q** (keyingi bosqich).

## 2. Hozir tizimda nima bor (kodda tekshirilgan)

| Narsa | Holati |
|---|---|
| `Salonchi` (makiyaj ustasi): ism, telefon, instagram, salon nomi, manzil | bor, **narxi yo'q** |
| `Zakaz.salonchi` — «kim olib keldi» | bor, faqat statistika uchun (FT-6.5) |
| Yangi zakaz 3-qadam: «Salonchi (ixtiyoriy)» | bor |
| Hisobot «Salonchilar»: to'liq to'lagan mijozlar, zakazlar summasi | bor |
| `Zakaz.xizmatlar` (moslash) — jamiga qo'shiladi, shartnomada alohida qator | bor — **shu andoza bo'yicha** salonchi xizmati qo'shiladi |
| Salonchiga to'lov / qarz | yo'q |

Muhim farq: hozirgi `salonchi` — «kim keltirdi» (manba). Yangi talab — «kim xizmat ko'rsatadi va qancha turadi». Bular ikki xil narsa: mijoz salonchi orqali kelib, xizmat olmasligi mumkin; xizmatni boshqa salonchi ko'rsatishi ham mumkin. Shuning uchun **manba maydoni o'zgarmaydi**, xizmat alohida yoziladi.

## 3. Taklif etilgan tuzilma

### Ma'lumot
- `SalonchiXizmat` (katalog): salonchi, nomi («Makiyaj», «Soch turmagi»), standart narx, faol. Rahbar qo'shadi va o'zgartiradi («Salonchilar» sahifasida, salonchi kartasida).
- `ZakazXizmat` (zakazdagi qator): zakaz, salonchi, xizmat nomi, **narx** (katalogdan nusxa — keyin katalog narxi o'zgarsa, eski zakaz o'zgarmaydi), izoh/vaqt (ixtiyoriy).
- `Zakaz.salonchi_xizmati` — qatorlar yig'indisi (`xizmatlar` kabi, hisob uchun).

### Narx hisobi
`jami = (liboslar + aksessuarlar + moslash) + ustama − chegirma + salonchi xizmati`

Salonchi xizmatiga mavsumiy ustama, chegirma va promokod **tegmaydi** (libos narxi o'zgarmasin — talab shunday). `changes._narxni_hisobla` va `narx_hisobla` shunga moslanadi; mavjud himoyalar (to'langan summa jamidan oshsa to'xtatish, yopilgan oyda narx farqi `TushumFarqi`) o'zi ishlaydi.

### Ekranlar
1. **Yangi zakaz, 3-qadam**: salonchi tanlansa — «Salonchi xizmati kerakmi?» va xizmat tanlash (narx o'zi qo'yiladi, o'zgartirsa bo'ladi). Hisobda ikki qator: **«Libos: 5 000 000»** va **«Salonchi bilan: 5 500 000»** — sotuvchi mijozga shuni aytadi.
2. **Zakaz tafsiloti**: «Salonchi xizmati» bloki — keyin qo'shish, narxini o'zgartirish, olib tashlash (jurnalga yoziladi).
3. **Salonchilar sahifasi**: har salonchining xizmatlari va narxlari.
4. **Shartnoma/kvitansiya**: «Salonchi xizmati — {ism} ({nomi})» alohida qator (moslash kabi); ruscha ham.

### Hisobot «Salonchi xizmatlari» (Hisobotlar ichida)
Davr va filial bo'yicha, salonchi kesimida: nechta xizmat, jami summa, to'langan qismi, o'rtacha narx, xizmat turi bo'yicha; salonchi ustiga bosilsa — zakazlar ro'yxati (sana, zakaz, mijoz, xizmat, narx, zakaz holati). Hisobda «Salonchi orqali kelgan mijozlar» (hozirgi) alohida qoladi. Jadvalda **«Salonchiga hisoblangan»** ustuni bo'ladi, «berilgan» ustuni keyingi bosqichda.

## 4. Yetishmayotgan mantiq (topilgan kamchiliklar)

1. **Sotuvchi bonusi** `zakaz.jami` dan hisoblanadi (`reports._bonuslar`) — xizmat narxi bonusni oshirib yuborardi. Asos: `jami − salonchi xizmati` bo'lishi kerak.
2. **«Salonchilar» hisoboti** «Zakazlar summasi»ni `jami` dan oladi — xizmat bilan aralashib ketmasligi uchun libos va xizmat alohida ustun bo'ladi.
3. **Libosning o'zini oqlashi** (Xaridlar) pozitsiya narxidan hisoblanadi — xizmat unga kirmaydi (to'g'ri, o'zgartirish shart emas; testda tasdiqlanadi).
4. **Promokod «salonchi» turi** chegirmasi xizmatga tushmasligi kerak.
5. **Bekor qilish**: avans qaytarish qoidasi butun jamiga qo'llanadi; xizmat hali ko'rsatilmagan bo'lsa ham shu qoida. Alohida qoida kerakmi — savol 5.
6. **Xizmat keyin qo'shilsa/olib tashlansa** — jami qayta hisoblanadi, to'lov holati moslanadi (mavjud `tolov_holatini_mosla`).
7. **Salonchi o'chirilsa (faol emas)** — eski zakazlar xizmati qoladi, yangisiga tanlanmaydi.
8. **Xizmat sanasi** — to'y kuni; salonchi band bo'lishini tekshirish (kalendar) hozir **qilinmaydi** (murakkab), faqat ixtiyoriy izoh.
9. **Eski zakazlar** o'zgarmaydi (`salonchi_xizmati = 0`).
10. **Telegram xabarlari, Excel/PDF, zakaz ro'yxati** — jami o'zi to'g'ri chiqadi; yangi zakaz xabariga xizmat qatori qo'shiladi.
11. **Ruscha tarjima**, **Academy darslari** (S/R darslarida zakaz narxi yozilgan joylar) tekshiriladi.

## 5. Bosqichlar

**1-bosqich (shu reja):** modellar + migratsiya → narx hisobi → API → yangi zakaz va zakaz tafsiloti → Salonchilar sahifasi → shartnoma/kvitansiya → hisobot → bonus/hisobot tuzatishlari → testlar → ko'rikda tekshirish.
Taxminan 5–6 ish bosqichi; har birida ko'rinadigan natija.

**2-bosqich (keyin, egasi buyurganda):** salonchiga to'lov (qarz, to'lov yozuvi, kassadan chiqish), «xizmat bajarildi» belgisi, salonchi ulushi.

## 6. Savollar (egasi qarori)

1. **Xizmat puli kimniki?** Salon yig'ib oladi va keyin salonchiga beradimi (salonchi ulushi), yoki hammasi salonniki? 1-bosqichda faqat hisobotda ko'rinadi; 2-bosqichda shunga qarab to'lov quriladi.
2. **Bitta narx yoki ro'yxat?** Salonchining bitta «xizmat narxi» (masalan 500 000) yoki bir nechta xizmati (makiyaj, soch, ...)? *Tavsiya: ro'yxat.*
3. **Chegirma xizmatga tushsinmi?** *Tavsiya: yo'q* — chegirma va mavsumiy ustama faqat libosga.
4. **Zakazda xizmat narxini kim o'zgartiradi?** Faqat rahbar yoki sotuvchi ham (jurnalga yoziladi)? *Tavsiya: sotuvchi katalog narxini tanlaydi, o'zgartirishni faqat rahbar qiladi.*
5. **Bekor qilinsa xizmat puli?** Libos avansi kabi qoidami yoki xizmat uchun to'liq qaytariladimi? *Tavsiya: bir xil qoida.*
6. **Sotuvchi bonusi xizmatdan beriladimi?** *Tavsiya: yo'q.*


## 7. Egasi qarorlari (2026-12-15) va amalga oshirilgani

1. Tannarx ham kiritiladi (foyda ko'rinsin) — `XizmatTuri.tannarx`, hisobotda «Salon ulushi».
2. Standart narx + o'zgartirish imkoni; xizmat turlari katalogi — `XizmatTuri`; eski zakaz narxi o'zgarmaydi (nusxa).
3. Chegirma xizmatga tushmaydi.
4. Katalog narxini sotuvchi tanlaydi, o'zgartirishni faqat rahbar qiladi.
5. Bekor qilish libos qoidasi bo'yicha (butun jamiga); xizmat puli xizmat tugagach, qabul qilishda (qaytarish aktida) hisobotga o'tadi.
6. Sotuvchi bonusi xizmatdan yo'q.
7. Salonchiga pul berish — keyingi bosqich (hozir yo'q).
