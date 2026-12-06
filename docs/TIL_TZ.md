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
9. **Ruscha bosh sahifadagi «интерфейс программы — на узбекском языке»** jumlasi ilova haqiqatan ruscha bo'lgandagina olib tashlanadi.

## Bosqichlar

| # | Nima | Holat |
|---|---|---|
| 1 | Asos: `Xodim.til` (migratsiya), `me/` da til, frontend `t()`/`tn()` va lug'at, til tanlagich (kirish ekranida va xodim menyusida), kirish ekranlari, ilova qobig'i (shapka, menyu, navigatsiya), lug'at nazorati skripti | **bajarildi (240)** — sahifalar ichi hali o'zbekcha |
| 2 | Sahifalar — bittadan: Dashboard, Kalendar, Zakazlar/Yangi zakaz, Kassa, Katalog/Aksessuarlar, Mijozlar, Hisobotlar, Sozlamalar, Promokodlar, Yetkazib beruvchilar, Platforma | — |
| 3 | API xabarlari (backend xato va tasdiq matnlari) — so'rov tili (`Accept-Language` / xodim tili) | — |
| 4 | Chop hujjatlari (shartnoma, kvitansiya, chek) va mijozga SMS — **qaror kerak** (quyida) | — |
| 5 | Telegram bot va Mini App — qabul qiluvchining tilida; AI agent javobi — xodim tilida | — |
| 6 | Academy — interfeys va dars matni | — |
| 7 | Academy — ruscha ovozlar (VoiceLab) — **narx egasi tasdig'idan keyin** | — |

## Ochiq qarorlar (vaqti kelganda so'raladi)

- **4-bosqich:** mijozning til maydoni yo'q. Taklif: hujjat va SMS tilini zakaz ochilganda tanlash (asl qiymat — xodim
  tili). Kirill harfli SMS bitta qismga kamroq sig'adi (70 belgi, lotin — 160) — SMS qimmatlashadi.
- **7-bosqich:** VoiceLab hozir `uz` uchun sozlangan; ruscha ovozlar ro'yxati va narxi tekshirilib, egasiga aytiladi —
  tasdiqsiz hech narsa yaratilmaydi.

## Nazorat

- `frontend/scripts/lugat_tekshir.mjs` — `t()` ga o'ralmagan o'zbekcha satrlar va ruscha lug'atda yo'q kalitlar ro'yxati.
- Har bo'lim ruschada 390, 711 va 1440 px da ko'riladi: ruscha so'zlar uzunroq — 80 px planshet paneli va telefon
  tab-bar'ida sig'ishi tekshiriladi.
- Lug'at atamalari — `frontend/src/lugat/ATAMALAR.md` (bosh sahifaning ruscha matnidagi atamalar asos).
