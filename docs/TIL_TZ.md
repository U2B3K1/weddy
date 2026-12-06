# Ilova va Academy uchun til tanlash (o'zbekcha / ruscha) — TZ

Manba: egasi, 2026-12-06 — «rus tili tasir qilmabdi» (ruscha bosh sahifadan «Войти» — kirish ekrani o'zbekcha),
«ichki tizim uchun ham alohida til tanlash imkori kerak. Academy uchun ham». Egasining qarorlari (savolnoma, 2026-12-06):

| Savol | Qaror |
|---|---|
| Tilni kim tanlaydi | **Har kim o'zi** — xodimning tili o'z profilida saqlanadi (bir salonda rahbar o'zbekcha, sotuvchi ruscha) |
| Ichki tizimda qamrov | **Hammasi** — ekranlar, xato xabarlari, chop hujjatlari va Telegram bot |
| Academy qamrovi | **Hammasi** — interfeys, dars matni va ruscha ovozlar |

## Asosiy qoidalar

1. **O'zbekcha — asosiy til va zaxira.** Tarjimasi yo'q satr o'zbekcha chiqadi (ilova hech qachon bo'sh joy ko'rsatmaydi).
   Backend testlari va E2E o'zbekcha matnlarga qaraydi — ular o'zgarmasdan o'tishi kerak.
2. **Kalit — o'zbekcha iboraning o'zi.** `t("Kim *kirmoqda?*")` — ruscha lug'atda shu iboraga mos tarjima. Kod
   o'qilishi o'zgarmaydi, tarjimasi yo'q ibora o'z-o'zidan o'zbekcha chiqadi.
3. **Butun ibora tarjima qilinadi, bo'laklar emas.** «Kim | kirmoqda?» kabi belgilangan bo'lak `*…*` bilan ibora ichida
   ko'rsatiladi (ruschada so'z tartibi boshqa). Parametrlar — `{n}`, `{ism}`; ko'plik — `tn(n, …)` (ruscha 1 / 2–4 / 5+).
4. **Foydalanuvchi kiritgan ma'lumot tarjima qilinmaydi** (libos nomi, mijoz ismi, izohlar).
5. **Til qayerdan olinadi:** kirgan xodim — o'z profilidagi til (`Xodim.til`); kirishdan oldin — qurilmaning tanlovi
   (`localStorage`), u bosh sahifadan keladi: ruscha bosh sahifadan «Войти» — ruscha kirish ekrani. Bo'sh `Xodim.til` —
   qurilma tanlovi.
6. **Til ilova yuklanishidan oldin ma'lum bo'ladi** (ba'zi yozuvlar — `nomlar.js` — fayl yuklanayotganda yasaladi),
   ruscha lug'at faqat ruscha foydalanuvchiga yuklanadi. Tilni almashtirish — sahifani qayta yuklash (kirgan holat saqlanadi).
7. **Fon vazifalari (bot, eslatma, kunlik hisobot) matnni qabul qiluvchining tilida yozadi** — navbat (`notify`) tayyor
   matnni saqlaydi, shuning uchun til navbatga yozilayotganda har bir qabul qiluvchi uchun alohida tanlanadi.
8. **Har bosqich hisobotida qaysi bo'limlar ruschaga o'tgani aytiladi** — oxirigacha ilova aralash tilda bo'ladi.
9. **Ruscha bosh sahifadagi «интерфейс программы — на узбекском языке»** jumlasi ilova haqiqatan ruscha bo'lgandagina olib tashlanadi. **Bajarildi (244):** «язык программы — узбекский или русский, каждый сотрудник выбирает свой» (`reklamaMatn.js`).

## Bosqichlar

| # | Nima | Holat |
|---|---|---|
| 1 | Asos: `Xodim.til` (migratsiya), `me/` da til, frontend `t()`/`tn()` va lug'at, til tanlagich xodim menyusida (kirish ekranidagisi (241) da olib tashlandi — egasi: «bosh sahifada tanlagani yetadi»), kirish ekranlari, ilova qobig'i (shapka, menyu, navigatsiya), lug'at nazorati skripti | **bajarildi (240)** — sahifalar ichi hali o'zbekcha |
| 2 | Sahifalar — bittadan: Dashboard, Kalendar, Zakazlar/Yangi zakaz, Kassa, Katalog/Aksessuarlar, Mijozlar, Hisobotlar, Sozlamalar, Promokodlar, Yetkazib beruvchilar, Platforma | **bajarildi (242)** — ekran matnlari; serverdan keladigan nom va xabarlar 3-bosqichda |
| 3 | API xabarlari (backend xato va tasdiq matnlari) — xodimning profil tili (`Xodim.til`), bo'sh bo'lsa qurilma tili (`X-Til`) | **bajarildi (243)** — `apps/tenants/tarjima.py` (`TilliJSONRenderer`): xato javobi to'liq, muvaffaqiyatli javobda faqat xabar maydonlari (`detail`, `xabar`, `ogohlantirish`…); lug'atlar `apps/tenants/ru/`, nazorat — `manage.py server_tarjima`. Statistika va holat nomlari frontendda (`serverNomi`) |
| 4 | Chop hujjatlari (shartnoma, kvitansiya, chek) va mijozga SMS | **hujjatlar bajarildi (243)** — til zakazning o'zida (`Zakaz.hujjat_tili`, migratsiya `orders 0018`): «Yangi zakaz» da tanlanadi (asl qiymat — xodim tili), chop oynasida almashtirsa bo'ladi. Salonning o'z shartnoma bandlari yozilganidek qoladi. **SMS o'zbekcha qoladi** — egasining qarori (2026-12-06, quyida) |
| 5 | Telegram bot va Mini App — qabul qiluvchining tilida; AI agent javobi — xodim tilida | **bajarildi (244)** — `apps/notify/til.py`: til — xodim profili (`Xodim.til`; bo'sh — o'zbekcha, botda qurilma tanlovi yo'q). Navbatdagi xabar yozilayotganda har qabul qiluvchining tiliga o'giriladi (bitta `rahbarlarga` — har rahbarga o'z tilida); bot javoblari (tugma, buyruq, savol) — `suhbatda` ichida faqat o'sha chatga ketganlari; tugmalarda faqat yozuv, `callback_data` o'zgarmaydi. Mini App: server `til` qaytaradi, ilova shu tilga o'tadi. Platforma egasiga ketadigan matnlar o'zbekcha. AI agent — yozilgan tilda (2026-11-29 qoidasi), aniqlanmasa (ovoz, rasm) — profil tili. Lug'atlar — `apps/tenants/ru/notify_*.py` va xabar yuboradigan bo'limlarniki (kassa, katalog, moliya, obuna) |
| 6 | Academy — interfeys va dars matni | **bajarildi (242)** — interfeys `t()` bilan; dars matni serverda `apps/akademiya/tarjima.py` (`X-Til`), lug'atlar `apps/akademiya/ru/`, nazorat — `manage.py akademiya_tarjima`; ruscha rejimda o'zbekcha ovoz o'ynamaydi |
| 7 | Academy — ruscha ovozlar | **bajarildi (242)** — egasi namunani tinglab tasdiqladi: Narakeet «Sergey»; film 5 ta (`kino-N-ru.mp3`, 39 s) va 10 bob voqeasi (`bob-<kalit>-ru.mp3`); `manage.py akademiya_ovoz --til ru [--film]` |

## Ochiq qarorlar (vaqti kelganda so'raladi)

- **4-bosqich, SMS — qaror: o'zbekcha qoladi** (egasi, 2026-12-06). Mijozga boradigan uchala SMS (olib ketish va
  qaytarish eslatmasi, to'lov kvitansiyasi) zakazning hujjat tilidan qat'i nazar o'zbekcha (lotin) yuboriladi.
  Sabab: kirill harfli SMS bitta qismga kamroq sig'adi (70 belgi, lotin — 160) — kvitansiya 1 o'rniga 2 qism bo'lib,
  narxi ikki barobar oshadi; ruscha shablonlarni Eskiz'da alohida tasdiqlatish ham kerak bo'lardi. Qayta ochilmaydi,
  egasi o'zi so'ramasa.
- **7-bosqich (bajarildi, 242):** Academy ovozlari Narakeet'da (Narakeet'da ruscha ovoz 28 ta). Egasi «Sergey» namunasini
  tasdiqladi. Ruscha bob matni o'zgarsa — `akademiya_ovoz --til ru --bob <kalit> --qayta` (pullik so'rov).

## Nazorat

- `frontend/scripts/lugat_tekshir.mjs` — `t()` ga o'ralmagan o'zbekcha satrlar va ruscha lug'atda yo'q kalitlar ro'yxati.
- Har bo'lim ruschada 390, 711 va 1440 px da ko'riladi: ruscha so'zlar uzunroq — 80 px planshet paneli va telefon
  tab-bar'ida sig'ishi tekshiriladi.
- Lug'at atamalari — `frontend/src/lugat/ATAMALAR.md` (bosh sahifaning ruscha matnidagi atamalar asos).
