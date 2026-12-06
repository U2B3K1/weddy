// Ruscha lug'at (docs/TIL_TZ.md). Kalit — o'zbekcha ibora (koddagi t("…") bilan aynan bir xil), qiymat — ruscha tarjima.
// Ko'plik (tn): massiv — [1, 2–4, 5+] shakllari: «1 платье», «3 платья», «5 платьев».
// Ajratilgan bo'lak «*…*» (belgili) va parametrlar «{n}», «{ism}» tarjimada ham bo'lishi shart — scripts/lugat_tekshir.mjs tekshiradi.
// Atamalar bir xil bo'lsin: ATAMALAR.md.

// Kodda o'zgaruvchi orqali chaqiriladigan kalitlar (t(OYLAR[i])) — nazorat skripti ularni «ishlatilmayotgan» demasin
export const DINAMIK = ['yanvar', 'fevral', 'mart', 'aprel', 'may', 'iyun', 'iyul', 'avgust', 'sentabr', 'oktabr', 'noyabr', 'dekabr']

export default {
  // Oylar — sanada qaratqich kelishigida («6 декабря»)
  yanvar: 'января', fevral: 'февраля', mart: 'марта', aprel: 'апреля', may: 'мая', iyun: 'июня',
  iyul: 'июля', avgust: 'августа', sentabr: 'сентября', oktabr: 'октября', noyabr: 'ноября', dekabr: 'декабря',

  // ——— Kirish ekrani ———
  'Ilova tili': 'Язык приложения',
  'Salonga *kirish*': 'Вход *в салон*',
  'Salon logini': 'Логин салона',
  'Parol': 'Пароль',
  'Davom etish': 'Продолжить',
  "Internet yo'q. Kirish uchun aloqa kerak.": 'Нет интернета. Для входа нужно подключение.',
  "Keyinroq urinib ko'ring.": 'Попробуйте позже.',
  "Login yoki parol noto'g'ri.": 'Неверный логин или пароль.',
  'Kim *kirmoqda?*': 'Кто *входит?*',
  'Boshqa filial xodimi ({n})': 'Сотрудник другого филиала ({n})',
  'Chiqish': 'Выйти',
  '*{ism},* PIN kodingizni kiriting': '*{ism},* введите PIN-код',
  '{n} ta raqam kiritildi': ['Введена {n} цифра', 'Введено {n} цифры', 'Введено {n} цифр'],
  'Orqaga': 'Назад',
  "Oxirgi raqamni o'chirish": 'Стереть последнюю цифру',
  'Kirish': 'Войти',
  "PIN noto'g'ri.": 'Неверный PIN-код.',
  "PIN ko'p marta xato kiritildi. 15 daqiqadan keyin urinib ko'ring.": 'PIN-код много раз введён неверно. Попробуйте через 15 минут.',
  '*{ism},* Telegramda ruxsat bering': '*{ism},* подтвердите вход в Telegram',
  "Telegramga so'rov yuborildi. Undagi *«✅ Ruxsat berish»* tugmasini bosing — ilova o'zi kiradi.":
    'Запрос отправлен в Telegram. Нажмите в нём кнопку *«✅ Разрешить»* — приложение войдёт само.',
  'Ruxsat kutilmoqda…': 'Ждём подтверждения…',
  "Kodni qo'lda kiritish": 'Ввести код вручную',
  'Xabardagi 6 raqamli kod': '6-значный код из сообщения',
  "Telegram kod noto'g'ri.": 'Неверный код из Telegram.',
  "Telegram so'rovi muddati o'tdi. PIN kodni qayta kiriting.": 'Срок запроса в Telegram истёк. Введите PIN-код ещё раз.',
  // yangi qurilma — rahbar ruxsati
  'Qurilma *ruxsat kutmoqda*': 'Устройство *ждёт разрешения*',
  'Yuklanmoqda…': 'Загрузка…',
  "Rahbar Telegram orqali ruxsat beradi. Bu rahbarning telefoni bo'lsa — tugmani bosing, planshet yoki kompyuter bo'lsa — QR kodni rahbar telefonida skanerlang. Botda «Ha, bu men» ni bosing.":
    'Руководитель даёт разрешение через Telegram. Если это телефон руководителя — нажмите кнопку, если планшет или компьютер — отсканируйте QR-код телефоном руководителя. В боте нажмите «Да, это я».',
  'Telegram orqali tasdiqlash': 'Подтвердить через Telegram',
  'Telegram tasdiq havolasi QR kodi': 'QR-код ссылки подтверждения в Telegram',
  "Rahbar o'z qurilmasida «Sozlama → Qurilmalar» bo'limida ruxsat berishi kerak.":
    'Руководитель должен дать разрешение на своём устройстве в разделе «Настройки → Устройства».',
  'Siz rahbarmisiz? Shu yerda PIN kodingiz bilan ruxsat bering:': 'Вы руководитель? Разрешите здесь своим PIN-кодом:',
  "Ruxsat berilgach sahifa o'zi ochiladi.": 'После разрешения страница откроется сама.',
  'Bekor qilish': 'Отмена',
  '*{ism},* qurilmaga ruxsat bering': '*{ism},* разрешите это устройство',
  'Shaxsiy PIN kodingiz': 'Ваш личный PIN-код',
  'Ruxsat berish': 'Разрешить',
  'Rahbar topilmadi.': 'Руководитель не найден.',
  "Ruxsat berib bo'lmadi. Birozdan keyin urinib ko'ring.": 'Не удалось дать разрешение. Попробуйте чуть позже.',

  // ——— Ilova qobig'i: bo'limlar, shapka, panel ———
  'Bosh sahifa': 'Главная',
  'Akademiya ochilmoqda…': 'Открываем Академию…',
  "Asosiy mazmunga o'tish": 'Перейти к содержимому',
  'Dashboard': 'Дашборд',
  'Kassa': 'Касса',
  'Liboslar': 'Платья',
  'Zakazlar': 'Заказы',
  'Mijozlar': 'Клиенты',
  'Hisobotlar': 'Отчёты',
  'Sozlama': 'Настройки',
  'Bosh': 'Главная',
  'Profil': 'Профиль',
  'Asosiy': 'Меню',
  "Asosiy bo'limlar": 'Основные разделы',
  "Bo'limlar": 'Разделы',
  "{nom} bo'limlari": '{nom}: разделы',
  'Menyu': 'Меню',
  'Menyuni yopish': 'Закрыть меню',
  'Kelin liboslari ijarasi': 'Свадебный прокат',
  "Saqlangan ma'lumot": 'Сохранённые данные',
  // ichki bo'limlar
  "Ro'yxat": 'Список',
  'Bandlik kalendari': 'Календарь занятости',
  'Aksessuarlar': 'Аксессуары',
  'Sanoq': 'Инвентаризация',
  'Yetkazib beruvchilar': 'Поставщики',
  'Salonchilar': 'Партнёры',
  'Yangi zakaz': 'Новый заказ',
  "To'lov qabul": 'Приём оплаты',
  'Xarajat': 'Расход',
  'Xarajatlar': 'Расходы',
  'Inkassatsiya': 'Инкассация',
  'Garovlar': 'Залоги',
  'Smena hisoboti': 'Отчёт смены',
  'Smenalar tarixi': 'История смен',
  'Umumiy hisobot': 'Общий отчёт',
  'Oylik foyda': 'Прибыль за месяц',
  'Sotuvchi bonusi': 'Бонус продавца',
  'Bank solishtirish': 'Сверка с банком',
  // bo'lim sarlavhasi ostidagi izoh
  'Qaysi libos qachon band — bir qarashda': 'Какое платье когда занято — с одного взгляда',
  "Fata, toj, taqinchoq — har dona o'z yorlig'i bilan hisobda": 'Фата, корона, украшения — каждая единица учтена со своей биркой',
  "Libos sanog'i": 'Инвентаризация платьев',
  "Javondagini belgilang — yo'qolgan yoki zakazsiz berilgan buyum shu yerda ko'rinadi":
    'Отметьте то, что на вешалке, — потерянное или выданное без заказа будет видно здесь',
  'Libos va aksessuar kimdan olingan, kimga qancha qarz qoldi': 'У кого куплены платья и аксессуары и сколько кому осталось заплатить',
  "Kim qachon to'y qiladi, kimda qoldiq yoki qarz bor": 'У кого когда свадьба, у кого остаток или долг',
  'Mijoz olib keladigan makiyaj ustalari va salonlar': 'Визажисты и салоны, которые приводят клиентов',
  "Egasining savollari: qaysi libos o'zini oqladi, xodimlar qanday ishladi, kim qarzdor":
    'Вопросы владельца: какое платье окупилось, как работали сотрудники, кто должен',
  'Kassa usuli: pul kirgan kuni — tushum, qaytarilgan pul — qaytarilgan kuni ayiriladi':
    'Кассовый метод: выручка — в день поступления денег, возврат вычитается в день возврата',
  "Pul qayerga ketdi — moddalar bo'yicha": 'Куда ушли деньги — по статьям',
  'Sotuvchilarga zakazlardan hisoblangan foizli mukofot': 'Процентное вознаграждение продавцам с заказов',
  "Bankka tushgan pul tizimdagi to'lovlar bilan solishtiriladi": 'Поступления в банк сверяются с оплатами в системе',
  'Salon kassa va smena boshqaruvi': 'Касса салона и управление сменой',
  'Xarajat — kassadan chiqqan pul, modda va izoh bilan': 'Расход — деньги из кассы, со статьёй и комментарием',
  'Pul topshirish — kassadagi naqdni rahbarga yoki keyingi kassirga': 'Сдача денег — наличные из кассы руководителю или следующему кассиру',
  'Saqlanayotgan garovlar — smena yopilishidan oldin seyf bilan solishtiring': 'Залоги на хранении — сверьте с сейфом перед закрытием смены',
  'Smena hisoboti — naqd pul qayerdan keldi va qayerga ketdi': 'Отчёт смены — откуда пришли и куда ушли наличные',
  'Smenalar tarixi — har smenaning yakuni, farqlar va tuzatishlar': 'История смен — итоги каждой смены, расхождения и исправления',
  'Salon qoidalari bir marta sozlanadi — kassa, zakaz va hisobotlar shunga amal qiladi':
    'Правила салона настраиваются один раз — касса, заказы и отчёты работают по ним',
  // telefondagi Kassa sarlavhalari
  "To'lov qabul qilish": 'Приём оплаты',
  "Ijara to'lovini qabul qilish": 'Принять оплату за прокат',
  'Salon xarajatini kiritish': 'Внести расход салона',
  'Pul topshirish': 'Сдача денег',
  'Kassadan pul topshirish': 'Сдать деньги из кассы',
  'Zakazlar uchun olingan garovlar': 'Залоги, принятые по заказам',
  "Joriy smena bo'yicha qisqa hisobot": 'Краткий отчёт по текущей смене',
  'Smenalar yakuni va farqlar': 'Итоги смен и расхождения',
  'Yangi ijara zakazini yaratish': 'Создать новый заказ на прокат',
  // salom
  'Xayrli tong': 'Доброе утро',
  'Xayrli kun': 'Добрый день',
  'Xayrli kech': 'Добрый вечер',
  'Assalomu alaykum, {ism}!': 'Здравствуйте, {ism}!',
  'Salon biznesining bugungi holati': 'Состояние бизнеса салона на сегодня',
  // rollar
  'Rahbar': 'Руководитель',
  'Kassir': 'Кассир',
  'Sotuvchi': 'Продавец',
  // obuna va aloqa
  "Obuna muddati tugagan: yangi zakaz ochib bo'lmaydi": 'Срок подписки истёк: новый заказ открыть нельзя',
  "Obuna muddati tugagan: yangi zakaz, katalog va sozlamalar yopiq. Boshlangan zakazlarni yakunlash mumkin — to'lov, berish, qaytarish va smena ishlaydi.":
    'Срок подписки истёк: новые заказы, каталог и настройки закрыты. Начатые заказы можно завершить — оплата, выдача, возврат и смена работают.',
  'Obuna muddati bugun tugaydi.': 'Подписка заканчивается сегодня.',
  'Obuna muddati {n} kundan keyin tugaydi.': ['Подписка закончится через {n} день.', 'Подписка закончится через {n} дня.', 'Подписка закончится через {n} дней.'],
  'Salon uzilishsiz ishlashi uchun obunani uzaytiring.': 'Продлите подписку, чтобы салон работал без перерыва.',
  "Obuna to'lovi muddati o'tgan. {n} kundan keyin salon «faqat ko'rish» rejimiga o'tadi.": [
    'Срок оплаты подписки прошёл. Через {n} день салон перейдёт в режим «только просмотр».',
    'Срок оплаты подписки прошёл. Через {n} дня салон перейдёт в режим «только просмотр».',
    'Срок оплаты подписки прошёл. Через {n} дней салон перейдёт в режим «только просмотр».',
  ],
  "Internet yo'q: faqat ko'rish rejimi. Kiritilganlar sahifada qoladi — aloqa tiklangach davom eting.":
    'Нет интернета: режим только просмотра. Введённое останется на странице — продолжите, когда связь восстановится.',
  // harakatsizlik
  'Davom etyapsizmi?': 'Вы ещё здесь?',
  'Ha, davom etaman': 'Да, продолжаю',
  '*{n} soniyadan* keyin xavfsizlik uchun tizimdan chiqiladi.': [
    'Через *{n} секунду* система выйдет из учётной записи ради безопасности.',
    'Через *{n} секунды* система выйдет из учётной записи ради безопасности.',
    'Через *{n} секунд* система выйдет из учётной записи ради безопасности.',
  ],
  'Boshlangan yangi zakazning sanasi va mijozi siz uchun saqlanadi — qayta kirganingizda davom etasiz, libosni qayta tanlaysiz.':
    'Дата и клиент начатого заказа сохранятся — после входа продолжите, платье нужно будет выбрать заново.',
  // tasdiq oynasi
  'Tasdiqlash': 'Подтвердить',
  "Yo'q, qaytish": 'Нет, вернуться',

  // ——— Yuqori panel va bildirishnomalar ———
  'Zakaz qidirish': 'Поиск заказа',
  'Zakaz: raqam, telefon yoki ism': 'Заказ: номер, телефон или имя',
  'Bildirishnomalar': 'Уведомления',
  'Bildirishnomalar: {soni}': 'Уведомления: {soni}',
  'Salonni sozlash': 'Настройка салона',
  'Yashirish': 'Скрыть',
  'Qaroringiz kerak': 'Нужно ваше решение',
  'Hozircha hammasi joyida.': 'Пока всё в порядке.',
  "{n} ta o'tkazma: hisobingizga kelganini tasdiqlang": [
    '{n} перевод: подтвердите поступление на счёт',
    '{n} перевода: подтвердите поступление на счёт',
    '{n} переводов: подтвердите поступление на счёт',
  ],
  '{n} ta yangi qurilma ruxsat kutmoqda': ['{n} новое устройство ждёт разрешения', '{n} новых устройства ждут разрешения', '{n} новых устройств ждут разрешения'],
  "{n} ta libosning tannarxi kiritilmagan — foyda haqiqatdagidan yuqori ko'rinadi": [
    'У {n} платья не указана себестоимость — прибыль выглядит выше реальной',
    'У {n} платьев не указана себестоимость — прибыль выглядит выше реальной',
    'У {n} платьев не указана себестоимость — прибыль выглядит выше реальной',
  ],
  '{n} ta hujjat/tillo garov saqlanmoqda': [
    'На хранении {n} залог (документ или золото)',
    'На хранении {n} залога (документы или золото)',
    'На хранении {n} залогов (документы или золото)',
  ],
  '{n} ta promokod muddati 7 kun ichida tugaydi': [
    'У {n} промокода срок истекает в ближайшие 7 дней',
    'У {n} промокодов срок истекает в ближайшие 7 дней',
    'У {n} промокодов срок истекает в ближайшие 7 дней',
  ],
  '{n} xodim Telegramni ulamagan — xabarlar ularga bormaydi': [
    '{n} сотрудник не подключил Telegram — уведомления ему не приходят',
    '{n} сотрудника не подключили Telegram — уведомления им не приходят',
    '{n} сотрудников не подключили Telegram — уведомления им не приходят',
  ],
  // kassa farqi
  '{sana} smenasi': 'смена {sana}',
  '{ochilgan}da ochilib, {yopilgan}da yopilgan smena': 'смена, открытая {ochilgan} и закрытая {yopilgan}',
  'Kassa farqi: {summa} — {qaysi}': 'Расхождение кассы: {summa} — {qaysi}',
  'kamomad {summa}': 'недостача {summa}',
  'ortiqcha {summa}': 'излишек {summa}',
  'Oxirgi {kun} kunda {n} ta smenada kassa farqi: {qismlar}': [
    'За последние {kun} дн. расхождение кассы в {n} смене: {qismlar}',
    'За последние {kun} дн. расхождение кассы в {n} сменах: {qismlar}',
    'За последние {kun} дн. расхождение кассы в {n} сменах: {qismlar}',
  ],

  // ——— Xodim menyusi ———
  'Til': 'Язык',
  'Profil rasmini almashtirish': 'Сменить фото профиля',
  'Profil rasmini yuklash': 'Загрузить фото профиля',
  'Rasmni olib tashlash': 'Удалить фото',
  'Ochilmoqda…': 'Открываем…',
  'Akademiya': 'Академия',
  "Qo'llab-quvvatlash": 'Поддержка',
  'Ilovadan chiqish': 'Выйти из приложения',
  '{kim}: profil va chiqish': '{kim}: профиль и выход',
  'Siz hali smenadasiz': 'Вы ещё на смене',
  'Sizda *{summa}* naqd.': 'У вас *{summa}* наличными.',
  "Ish kuni tugagan bo'lsa, avval smenani yoping.": 'Если рабочий день закончен, сначала закройте смену.',
  "Ketayotgan bo'lsangiz, avval pulni topshirib chiqing — aks holda hamkasbingiz smenani yopa olmaydi.":
    'Если уходите, сначала сдайте деньги — иначе коллега не сможет закрыть смену.',
  'Baribir chiqish': 'Всё равно выйти',
  "Kassaga o'tish": 'Перейти в кассу',
  'Qolish': 'Остаться',

  // ——— Qurilma filiali (FilialTanlov) ———
  'Filialsiz': 'Без филиала',
  'umumiy kassa': 'общая касса',
  "Kassa, yangi zakaz va libos filiali shu tanlovga bog'liq.": 'Касса, новый заказ и филиал платья зависят от этого выбора.',
  'Filial: {nom}': 'Филиал: {nom}',
  'Filial tanlanmagan': 'Филиал не выбран',
  'Shu qurilma ishlayotgan filial': 'Филиал, в котором работает это устройство',
  'Shu qurilma ishlayotgan filial — almashtirish': 'Филиал этого устройства — сменить',
  'Filialni almashtirish': 'Сменить филиал',
  'Shu qurilma filiali': 'Филиал этого устройства',

  // ——— Telegram ulash (TelegramBlok) ———
  'Telegram ulangan — eslatmalar u yerga ham keladi': 'Telegram подключён — напоминания приходят и туда',
  'Eslatmalarni Telegramda ham olish': 'Получать напоминания и в Telegram',
  'Bot hali serverda sozlanmagan — xabarlar yuborilmaydi (bosh ekrandagi eslatmalar ishlayveradi).':
    'Бот ещё не настроен на сервере — сообщения не отправляются (напоминания на главном экране работают).',
  "Eslatmalar, chegirma so'rovlari, kassa farqi va kunlik hisobot shu Telegram akkauntingizga keladi. Kirishda PIN dan keyin Telegram kod so'raladi.":
    'Напоминания, запросы скидок, расхождения кассы и ежедневный отчёт приходят в этот Telegram. При входе после PIN-кода запрашивается код из Telegram.',
  'Eslatmalar shu Telegram akkauntingizga keladi.': 'Напоминания приходят в этот аккаунт Telegram.',
  'Telegramni uzish': 'Отключить Telegram',
  'Telegramda botni oching (*@{bot}*) va shu xabarni yuboring:': 'Откройте бота в Telegram (*@{bot}*) и отправьте это сообщение:',
  'Telegramda botni oching va shu xabarni yuboring:': 'Откройте бота в Telegram и отправьте это сообщение:',
  'Botni ochish': 'Открыть бота',
  "Kod 5 daqiqa amal qiladi. Ulangach bu oyna o'zi yangilanadi.": 'Код действует 5 минут. После подключения это окно обновится само.',
  'Telegramni ulash': 'Подключить Telegram',

  // ——— Zakaz holatlari va tarixi (nomlar.js) ———
  'Vaqtinchalik bron': 'Временная бронь',
  "Chegirma tasdig'i kutilmoqda": 'Ждёт одобрения скидки',
  'Bron': 'Бронь',
  'Berildi': 'Выдан',
  'Qaytarildi (qarz bor)': 'Возвращён (есть долг)',
  'Yopildi': 'Закрыт',
  'Bekor qilingan': 'Отменён',
  "Sana ko'chirildi": 'Дата перенесена',
  'Libos almashtirildi': 'Платье заменено',
  "Aksessuar qo'shildi": 'Аксессуар добавлен',
  'Aksessuar olib tashlandi': 'Аксессуар убран',
  'Moslash narxi': 'Стоимость подгонки',
  'Bekor qilindi': 'Отменён',
  'Avtomatik bekor qilindi': 'Отменён автоматически',
  "Mijoz bilan bog'lanildi": 'Связались с клиентом',
  "To'lov tuzatildi": 'Оплата исправлена',
}
