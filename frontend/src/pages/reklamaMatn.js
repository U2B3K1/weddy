// Bosh sahifa matnlari ikki tilda: o'zbekcha (asosiy) va ruscha (/ru/). Qaysi biri ko'rsatilishi — til.js dagi TIL.
// Ikkala tilda tuzilma bir xil bo'lishi shart (slaydlar soni, har slayddagi qatorlar soni, raqamlar) — sahifa
// joylashuvi va harakati shu sonlarga bog'langan. Libosa, Telegram, SMS, Click, Payme — tarjima qilinmaydi.
import { TIL } from './til'

const uz = {
  meta: null,   // o'zbekcha nom va tavsif index.html ning o'zida
  nav: {
    til: 'Til', ovozYoq: 'Ovozni yoqish', ovozOch: "Ovozni o'chirish", menyu: 'Menyu', yopish: 'Yopish',
  },
  menyu: {
    akademiya: 'Akademiya', imkoniyatlar: 'Imkoniyatlar', azo: "A'zo bo'lish", kirish: 'Kirish',
    yuklab: 'Ilovamiz',
    // «Yuklab olish» iPhone'da — Safari orqali qo'shish ko'rsatmasi
    ios: ["Safari pastidagi «Ulashish» tugmasini bosing (ko'rinmasa — «···» ichida)", "«Uy ekraniga qo'shish» ni tanlang", "«Qo'shish» ni bosing — Libosa ekranda paydo bo'ladi"],
    // iPhone'dagi boshqa brauzerlarda birinchi qadam (brend.iosBrauzer); tashqi/safarida — o'rnatib bo'lmaydi, bitta izoh
    iosBirinchi: { chrome: "Chrome manzil qatoridagi «Ulashish» tugmasini bosing (ko'rinmasa — «···» ichida)", edge: 'Brauzer menyusidagi «Ulashish» ni bosing',
      firefox: 'Brauzer menyusidagi «Ulashish» ni bosing' },
    iosIzoh: { tashqi: "Bu oynadan o'rnatib bo'lmaydi: havolani Safari yoki Chrome'da oching.", safarida: "Bu iOS versiyasida faqat Safari o'rnata oladi: havolani Safari'da oching." },
    oyoq: 'Libosa — nafislik tartibdan boshlanadi',
  },
  bosh: {
    ustki: ['Nafislik tartibdan', 'boshlanadi'],
    h1: ['Kelin liboslari', 'salonlari uchun', 'ijara tizimi'],
    azo: "A'zo bo'lish", kirish: 'Kirish',
    ong: ['Har bir libos qayerda,', 'kimda va qachon qaytadi'],
    pastga: 'Pastga aylantiring',
  },
  azo: {
    ustki: "A'zo bo'lish",
    h2: ['Saloningizni ', 'Libosada', " ko'ring"],
    lid: "So'rov qoldiring — siz bilan bog'lanib, salon uchun login ochib beramiz. Yangi salon 14 kun bepul sinov bilan ulanadi.",
    belgilar: ["Liboslaringizni o'zingiz kiritasiz", 'Planshet, telefon yoki kompyuterdan ishlaydi', 'Tizimga faqat siz ruxsat bergan qurilmadan kiriladi'],
  },
  haqida: {
    ustki: 'Libosa haqida',
    h2: ['', 'Kelin liboslari', ' saloni uchun dastur'],   // o'rtadagi — kursiv tilla (a'zo bo'lish sarlavhasidagidek)
    lid: "Libosa — kelin liboslari ijarasi (prokat) bilan ishlaydigan salonlar uchun tizim: bron va zakaz, zalog, kassa, mijozlar va oylik foyda bitta joyda. Planshet, telefon yoki kompyuterdan ishlaydi. Yangi salon 14 kun bepul sinov bilan ulanadi.",
  },
  oyoq: { kirish: 'Tizimga kirish', kursor: 'Kirish', tepaga: 'Tepaga' },
  yuklanish: { tayyorlanmoqda: 'Tayyorlanmoqda', tayyor: 'Tayyor', xush: 'Xush kelibsiz', ochish: 'Sahifani ochish' },
  forma: {
    ism: 'Ismingiz', telefon: 'Telefon', salon: 'Salon nomi', qoshimcha: "Qo'shimcha (ixtiyoriy)", xabar: 'Xabar',
    yuborilmoqda: 'Yuborilmoqda…', soroq: "So'rov qoldirish", yuborish: 'Yuborish',
    okAzo: "So'rovingiz qabul qilindi. Tez orada bog'lanamiz.", okXabar: 'Xabaringiz yuborildi. Rahmat!',
    xato: "Yuborib bo'lmadi. Keyinroq urinib ko'ring.",
    xatoTelefon: null, xatoQabul: null,   // o'zbekchada server xabari o'zi ko'rsatiladi
  },
  kelinlar: {
    sarlavha: 'Obrazlar', uslub: 'Libos uslubi', keyingi: 'Keyingi obraz',
    obrazlar: [
      ['Sirena', 'Atlas, ochiq yelka, tanaga yopishgan siluet'],
      ['Malika', 'Hajmli tyul etak, yaltiroq bezak'],
      ["Nafis to'r", "To'r bilan qoplangan A-siluet"],
      ['Zamonaviy', 'Minimal krep, uzun plash'],
      ['Orzu', "Shaffof to'r yeng, uzun fata"],
    ],
    matn: "Har bir libosning o'z obrazi bor. Libosa katalogida har biri rasmi, o'lchami, narxi va bandlik kalendari bilan saqlanadi — mijozga to'g'ri obrazni bir zumda topasiz.",
  },
  imkoniyat: {
    yorliq: 'Imkoniyatlar', bosing: "Surib o'zingiz aylantiring", aylanadi: 'surib aylantirish mumkin',
    oldingi: 'Oldingi imkoniyat', keyingi: 'Keyingi imkoniyat',
    slaydlar: [
      { nom: 'Bron', obraz: "Atlas ko'ylak va zarchopon", joy: 'Saroy zali', shior: 'Bitta libos — ikki kelin emas',
        qatorlar: ["Band libos ikkinchi marta bron bo'lmaydi — buni tizim o'zi tekshiradi", 'Kalendar va bandlik bir qarashda', 'Tozalash uchun bufer kunlar'] },
      { nom: 'Zakaz', obraz: "Buxoro zardo'zi libosi", joy: 'Saroy zinasi', shior: 'Garov kimda qolgani — yozilgan',
        qatorlar: ['Avans, qoldiq va qarz', 'Pul, hujjat yoki tillo garov — har biri yorliq bilan', 'Berish va qaytarish', 'Shartnoma va kvitansiya'] },
      { nom: 'Katalog', obraz: "Oq to'y libosi va do'ppi", joy: 'Primerka xonasi', shior: "Har libosning o'z pasporti",
        qatorlar: ["Rasm, o'lcham va narx", 'Aksessuarlar donalab', "Ta'mir jurnali", 'Raqamli manekin'] },
      { nom: 'Kassa', obraz: 'Xorazm libosi va taxya', joy: 'Gumbazli zal', shior: "Kun oxirida kassa to'g'ri chiqadi",
        qatorlar: ['Smena ochish va yopish', 'Naqd, karta, Click, Payme', 'Garov tekshiruvi: har biri «joyida» deb belgilanadi', 'Inkassatsiya'] },
      { nom: 'Foyda', obraz: "Atlas ko'ylak va kashtali nimcha", joy: 'Peshtoq', shior: 'Oy oxirida foyda qancha',
        qatorlar: ["Oylik foyda-zarar o'zi chiqadi: tushum va xarajat", '16 ta hisobot', 'Sotuvchi bonusi', "Kun va oy o'zi yopiladi"] },
      { nom: 'Mijozlar', obraz: 'Surxon libosi, kelin salom', joy: 'Madrasa hovlisi', shior: 'Har kelin — tanish mijoz',
        qatorlar: ["Mijoz kartasi va o'lchamlari", 'Salonchilar statistikasi', 'Promokod va chegirma', "Qora ro'yxat"] },
      { nom: 'Eslatmalar', obraz: "Farg'ona libosi va ko'zgu", joy: 'Sharqona ayvon', shior: 'Hech bir sana esdan chiqmaydi',
        qatorlar: ['Telegram orqali xabar', 'SMS eslatma', 'Rahbarga kunlik hisobot', "Tasdiq so'rovlari"] },
      { nom: 'Filiallar', obraz: "Toshkent libosi va zardo'zi yopinchiq", joy: 'Shahar ustida', shior: 'Bir nechta salon — bitta hisob',
        qatorlar: ['Bir hisobda bir nechta filial', "Har filialga o'z qurilmasi", 'Alohida kassa', "Filial bo'yicha foyda"] },
    ],
  },
  yakun: {
    kichik: ['Navbat', 'sizda.'],
    sarlavha: ['Saloningiz', 'Libosaga', 'tayyormi?'],
    izoh: "Bron, zakaz, kassa va hisobot bitta tizimda. 14 kun bepul sinab ko'ring.",
    azo: "A'zo bo'lish",
    yorliq: 'Libosa raqamlarda',
    raqamlar: [[8, "bo'lim bitta tizimda"], [16, 'tayyor hisobot'], [14, 'kun bepul sinov'], [3, 'bosqichli himoyalangan kirish']],
    lenta: ['BRON', 'ZAKAZ', 'ZALOG', 'KASSA', 'KATALOG', 'FOYDA', 'HISOBOT'],
  },
}

const ru = {
  meta: {
    nom: 'Libosa — программа для салона свадебных платьев · Изящество начинается с порядка',
    tavsif: 'Libosa — программа для салонов проката свадебных платьев: бронь, заказы, залог, касса, клиенты и прибыль за месяц в одной системе. 14 дней бесплатно.',
    ogNom: 'Libosa — программа для салона свадебных платьев',
    ogTavsif: 'Изящество начинается с порядка. Бронь, заказы, залог, касса и прибыль — в одной системе, 14 дней бесплатно.',
  },
  nav: {
    til: 'Язык', ovozYoq: 'Включить звук', ovozOch: 'Выключить звук', menyu: 'Меню', yopish: 'Закрыть',
  },
  menyu: {
    akademiya: 'Академия', imkoniyatlar: 'Возможности', azo: 'Подключиться', kirish: 'Войти',
    yuklab: 'Приложение',
    ios: ['Нажмите кнопку «Поделиться» внизу Safari (если её нет — в меню «···»)', 'Выберите «На экран «Домой»»', 'Нажмите «Добавить» — Libosa появится на экране'],
    iosBirinchi: { chrome: 'Нажмите «Поделиться» в адресной строке Chrome (если её нет — в меню «···»)', edge: 'Нажмите «Поделиться» в меню браузера',
      firefox: 'Нажмите «Поделиться» в меню браузера' },
    iosIzoh: { tashqi: 'В этом окне установить нельзя: откройте ссылку в Safari или Chrome.', safarida: 'В этой версии iOS установить может только Safari: откройте ссылку в Safari.' },
    oyoq: 'Libosa — изящество начинается с порядка',
  },
  bosh: {
    ustki: ['Изящество начинается', 'с порядка'],
    h1: ['Система проката', 'для салонов', 'свадебных платьев'],
    azo: 'Подключиться', kirish: 'Войти',
    ong: ['Где каждое платье,', 'у кого и когда вернётся'],
    pastga: 'Прокрутите вниз',
  },
  azo: {
    ustki: 'Подключение',
    h2: ['Ваш салон — ', 'в Libosa', ''],
    lid: 'Оставьте заявку — мы свяжемся с вами и откроем логин для салона. Новый салон подключается с бесплатным пробным периодом 14 дней.',
    belgilar: ['Платья вносите сами', 'Работает на планшете, телефоне или компьютере', 'Вход только с устройств, которые вы разрешили'],
  },
  haqida: {
    ustki: 'О Libosa',
    h2: ['Программа для салона ', 'свадебных платьев', ''],
    lid: 'Libosa — система для салонов проката свадебных платьев: бронь и заказы, залог, касса, клиенты и прибыль за месяц в одном месте. Работает на планшете, телефоне или компьютере; язык программы — узбекский или русский, каждый сотрудник выбирает свой. Новый салон подключается с бесплатным пробным периодом 14 дней.',
  },
  oyoq: { kirish: 'Войти в систему', kursor: 'Войти', tepaga: 'Наверх' },
  yuklanish: { tayyorlanmoqda: 'Загрузка', tayyor: 'Готово', xush: 'Добро пожаловать', ochish: 'Открыть страницу' },
  forma: {
    ism: 'Ваше имя', telefon: 'Телефон', salon: 'Название салона', qoshimcha: 'Комментарий (необязательно)', xabar: 'Сообщение',
    yuborilmoqda: 'Отправка…', soroq: 'Оставить заявку', yuborish: 'Отправить',
    okAzo: 'Заявка принята. Скоро мы с вами свяжемся.', okXabar: 'Сообщение отправлено. Спасибо!',
    xato: 'Не удалось отправить. Попробуйте позже.',
    xatoTelefon: 'Проверьте номер телефона.', xatoQabul: 'Ваша заявка уже принята — скоро мы свяжемся.',
  },
  kelinlar: {
    sarlavha: 'Образы', uslub: 'Стиль платья', keyingi: 'Следующий образ',
    obrazlar: [
      ['Русалка', 'Атлас, открытые плечи, облегающий силуэт'],
      ['Принцесса', 'Пышная юбка из фатина, сверкающий декор'],
      ['Нежное кружево', 'А-силуэт, покрытый кружевом'],
      ['Современный', 'Минималистичный креп, длинный плащ'],
      ['Мечта', 'Прозрачные кружевные рукава, длинная фата'],
    ],
    matn: 'У каждого платья свой образ. В каталоге Libosa каждое хранится с фото, размером, ценой и календарём занятости — нужный образ для невесты находится за секунду.',
  },
  imkoniyat: {
    yorliq: 'Возможности', bosing: 'Потяните, чтобы повернуть', aylanadi: 'можно повернуть, потянув',
    oldingi: 'Предыдущая возможность', keyingi: 'Следующая возможность',
    slaydlar: [
      { nom: 'Бронь', obraz: 'Атласное платье и золотой чапан', joy: 'Дворцовый зал', shior: 'Одно платье — не две невесты',
        qatorlar: ['Занятое платье не забронировать повторно — система проверяет сама', 'Календарь и занятость — с одного взгляда', 'Буферные дни на чистку'] },
      { nom: 'Заказ', obraz: 'Бухарское платье с золотым шитьём', joy: 'Дворцовая лестница', shior: 'Где залог — всегда записано',
        qatorlar: ['Аванс, остаток и долг', 'Залог деньгами, документом или золотом — у каждого своя метка', 'Выдача и возврат', 'Договор и квитанция'] },
      { nom: 'Каталог', obraz: 'Белое свадебное платье и тюбетейка', joy: 'Примерочная', shior: 'У каждого платья свой паспорт',
        qatorlar: ['Фото, размер и цена', 'Аксессуары поштучно', 'Журнал ремонта', 'Цифровой манекен'] },
      { nom: 'Касса', obraz: 'Хорезмское платье и тахья', joy: 'Купольный зал', shior: 'В конце дня касса сходится',
        qatorlar: ['Открытие и закрытие смены', 'Наличные, карта, Click, Payme', 'Проверка залогов: каждый отмечается «на месте»', 'Инкассация'] },
      { nom: 'Прибыль', obraz: 'Атласное платье и расшитый жилет', joy: 'Парадный портал', shior: 'Сколько прибыли в конце месяца',
        qatorlar: ['Прибыль и убыток за месяц считаются сами: выручка и расходы', '16 отчётов', 'Бонус продавца', 'Закрытие месяца'] },
      { nom: 'Клиенты', obraz: 'Сурхандарьинское платье, «келин салом»', joy: 'Двор медресе', shior: 'Каждая невеста — знакомая клиентка',
        qatorlar: ['Карта клиентки и её мерки', 'Статистика визажистов', 'Промокоды и скидки', 'Чёрный список'] },
      { nom: 'Напоминания', obraz: 'Ферганское платье и зеркало', joy: 'Восточный айван', shior: 'Ни одна дата не забудется',
        qatorlar: ['Сообщения в Telegram', 'SMS-напоминания', 'Ежедневный отчёт руководителю', 'Запросы на подтверждение'] },
      { nom: 'Филиалы', obraz: 'Ташкентское платье и накидка с золотым шитьём', joy: 'Над городом', shior: 'Несколько салонов — один аккаунт',
        qatorlar: ['Несколько филиалов в одном аккаунте', 'У каждого филиала свои устройства', 'Отдельная касса', 'Прибыль по филиалам'] },
    ],
  },
  yakun: {
    kichik: ['Ваша', 'очередь.'],
    sarlavha: ['Ваш салон', 'готов', 'к Libosa?'],
    izoh: 'Бронь, заказы, касса и отчёты в одной системе. Попробуйте 14 дней бесплатно.',
    azo: 'Подключиться',
    yorliq: 'Libosa в цифрах',
    raqamlar: [[8, 'разделов в одной системе'], [16, 'готовых отчётов'], [14, 'дней бесплатно'], [3, 'ступени защиты входа']],
    lenta: ['БРОНЬ', 'ЗАКАЗ', 'ЗАЛОГ', 'КАССА', 'КАТАЛОГ', 'ПРИБЫЛЬ', 'ОТЧЁТЫ'],
  },
}

export const MATNLAR = { uz, ru }
export const M = MATNLAR[TIL]
