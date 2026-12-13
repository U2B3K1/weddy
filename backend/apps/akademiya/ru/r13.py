"""r13.py — ruscha tarjima (apps/akademiya/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    'Shahardan tashqaridasiz. Bugun salonga qancha pul kirganini va smena ochiq-yopiqligini bilmoqchisiz. Nima qilasiz?':
        'Вы за городом. Хотите узнать, сколько денег сегодня поступило в салон и открыта ли смена. Что сделаете?',
    "Sotuvchiga qo'ng'iroq qilib so'rayman":
        'Позвоню продавцу и спрошу',
    "Sotuvchini ishdan chalg'itish shart emas — va u aytgan raqam tizimdagi bilan bir xil bo'lmasligi mumkin. Bot chatidagi «Libosa» tugmasida «Bugun» bor.":
        'Отвлекать продавца от работы не нужно — и названная им цифра может не совпасть с системой. В чате бота есть кнопка «Libosa» → «Сегодня».',
    'Bot chatidagi «Libosa» tugmasini bosaman — «Bugun»':
        'Нажму в чате бота кнопку «Libosa» — «Сегодня»',
    "To'g'ri: bugungi tushum (naqd va naqdsiz alohida), yangi bronlar, berilgan va qaytgan liboslar, smena holati — bir ekranda. Kassadagi naqdning o'zi — ilovada, Kassa sahifasida. Kun yakuni hisoboti esa kechqurun o'zi keladi.":
        'Верно: сегодняшняя выручка (наличные и безналичные отдельно), новые брони, выданные и вернувшиеся платья, состояние смены — на одном экране. Сами наличные в кассе — в приложении, на странице «Касса». А итоговый отчёт дня придёт вечером сам.',
    'Kechqurungi hisobotni kutaman':
        'Дождусь вечернего отчёта',
    "Kutish shart emas: «Bugun» shu daqiqadagi holatni ko'rsatadi.":
        'Ждать не нужно: «Сегодня» показывает состояние на эту минуту.',
    "Botga yuqoridagi xabar keldi: sotuvchi kassadan xarajat yozgan. Chekining rasmini ko'rdingiz — hammasi to'g'ri. Nima qilasiz?":
        'В бот пришло сообщение выше: продавец записала расход из кассы. Вы видели фото чека — всё верно. Что сделаете?',
    'Salonga borib, ilovadan tasdiqlayman':
        'Поеду в салон и подтвержу в приложении',
    'Borish shart emas: xabarning ostidagi «Tasdiqlash» tugmasi ilovadagi bilan bir xil ishlaydi.':
        'Ехать не нужно: кнопка «Подтвердить» под сообщением работает так же, как в приложении.',
    'Xabar ostidagi «Tasdiqlash» ni bosaman':
        'Нажму «Подтвердить» под сообщением',
    "To'g'ri: qaror shu zahoti yoziladi. Ilovada ham, botda ham — qaysi birida birinchi bossangiz, o'sha hisoblanadi.":
        'Верно: решение записывается сразу. И в приложении, и в боте — засчитывается то, где вы нажали первым.',
    'Botga «ok, tasdiqlayman» deb yozaman':
        'Напишу боту «ок, подтверждаю»',
    'Bot matnli javobni qaror deb tushunmaydi. Qaror faqat xabar ostidagi tugma bilan beriladi.':
        'Бот не принимает текстовый ответ за решение. Решение принимается только кнопкой под сообщением.',
    "Kun davomida bir nechta so'rov keldi. Qaysi biriga javob berganingizni eslay olmayapsiz. Nima qilasiz?":
        'За день пришло несколько запросов. Вы не помните, на какие ответили. Что сделаете?',
    'Chatni yuqoriga varaqlab, har birini qidiraman':
        'Пролистаю чат вверх и найду каждый',
    "Varaqlash shart emas: javobsiz qolganlari ilovada bir joyda turadi — qo'ng'iroqcha (🔔) → «Qaroringiz kerak».":
        'Листать не нужно: неотвеченные собраны в одном месте приложения — колокольчик (🔔) → «Нужно ваше решение».',
    "Ilovada qo'ng'iroqchani (🔔) ochaman — «Qaroringiz kerak»":
        'Открою в приложении колокольчик (🔔) — «Нужно ваше решение»',
    "To'g'ri: javobsiz qolgan chegirma va xarajat so'rovlari shu yerda turadi, tasdiq kutayotgan o'tkazmalar — Kassa sahifasida. Botda esa har so'rov kelgan paytda o'z tugmasi bilan chiqadi.":
        'Верно: неотвеченные запросы на скидку и расход стоят здесь, переводы, ожидающие подтверждения, — на странице «Касса». А в боте каждый запрос приходит в момент поступления со своей кнопкой.',
    "Hech narsa — javobsiz qolgani o'zi tasdiqlanadi":
        'Ничего — неотвеченное подтвердится само',
    "O'zi tasdiqlanmaydi: chegirma so'rovi javobsiz qolsa, zakaz kutib turadi va oxiri bron bekor bo'ladi.":
        'Само не подтвердится: если запрос на скидку останется без ответа, заказ будет ждать, и в итоге бронь отменится.',
    "Tanishingiz qo'ng'iroq qildi: «A12 libosingiz 25-noyabrga bo'shmi?» Planshet yoningizda yo'q. Nima qilasiz?":
        'Звонит знакомая: «Ваше платье A12 свободно на 25 ноября?» Планшета рядом нет. Что сделаете?',
    '«Ertaga aytaman», deyman':
        'Скажу «отвечу завтра»',
    "Mijozni kuttirish shart emas: ilova telefonda ham ochiladi — Zakazlar → «Bandlik kalendari» da bir daqiqada ko'rasiz.":
        'Заставлять клиента ждать не нужно: приложение открывается и на телефоне — в Заказы → «Календарь занятости» увидите за минуту.',
    'Telefonda ilovani ochib, Zakazlar → «Bandlik kalendari» ga qarayman':
        'Открою приложение на телефоне и посмотрю Заказы → «Календарь занятости»',
    "To'g'ri: kalendarda har libos bir qator, har kun bir ustun. Bot buni aytmaydi — u zakaz va liboslarni qidirmaydi; savol yozsangiz, nimani qayerdan ko'rishni tushuntiradi.":
        'Верно: в календаре каждое платье — строка, каждый день — столбец. Бот этого не скажет — он не ищет заказы и платья; если написать ему вопрос, он объяснит, где что смотреть.',
    "«Bo'sh bo'lsa kerak», deyman":
        'Скажу «наверное, свободно»',
    "Taxmin bilan va'da bermang — libos band chiqsa, noqulay bo'ladi. Ilovadagi «Bandlik kalendari» ga qarang — aniq ko'rasiz.":
        'Не обещайте наугад — если платье окажется занято, выйдет неловко. Посмотрите «Календарь занятости» в приложении — увидите точно.',
    "Siz salonda emassiz, qo'lingizda faqat telefon. To'rtta vaziyat — har birida botdan qanday foydalanishingizni tanlang.":
        'Вы не в салоне, в руках только телефон. Четыре ситуации — в каждой выберите, как воспользуетесь ботом.',
    'Libosa bot · «Libosa» tugmasi → Bugun':
        'Бот Libosa · кнопка «Libosa» → Сегодня',
    "Bugungi tushum · 14:20 holatiga\n1 250 000 so'm\nNaqd 450 000 · O'tkazma 800 000\nYangi zakaz 2 · Berildi 1 · Qaytdi 1\nSmena ochiq":
        'Выручка за сегодня · на 14:20\n1 250 000 сум\nНаличные 450 000 · Перевод 800 000\nНовые заказы 2 · Выдано 1 · Вернулось 1\nСмена открыта',
    'Yangilash':
        'Обновить',
    'Libosa bot · yangi xabar':
        'Бот Libosa · новое сообщение',
    "🧾 Madina xarajat kiritdi: Tozalash (ximchistka) — 40 000 so'm (kassadan) · «Zarbof ximchistkaga berildi».":
        '🧾 Madina записала расход: Чистка (химчистка) — 40 000 сум (из кассы) · «Парчовое платье сдано в химчистку».',
    "Botda menyu yo'q — u xabarchi: kun yakuni hisoboti va so'rovlar o'zi keladi. Kun raqamlari — bot chatidagi «Libosa» tugmasi → «Bugun»: bugungi tushum (naqd va naqdsiz), yangi bronlar, berilgan va qaytgan liboslar, smena holati. Shu tugmada «Sozlamalar» (qaysi xabarlar kelsin), «To'lov» (obuna) va «Yordam» ham bor.":
        'У бота нет меню — он вестник: итоговый отчёт дня и запросы приходят сами. Цифры дня — кнопка «Libosa» → «Сегодня» в чате бота: сегодняшняя выручка (наличные и безналичные), новые брони, выданные и вернувшиеся платья, состояние смены. В этой же кнопке есть «Настройки» (какие сообщения получать), «Оплата» (подписка) и «Помощь».',
    "Qaror talab qiladigan xabar (xarajat, chegirma, o'tkazma) tugmasi bilan keladi: javob — xabar ostidagi tugmani bosish. Buning uchun salonga borish shart emas.":
        'Сообщение, требующее решения (расход, скидка, перевод), приходит с кнопкой: ответ — нажать кнопку под сообщением. Для этого не нужно ехать в салон.',
    "Javobsiz qolgan so'rovlar ilovada: qo'ng'iroqcha (🔔) → «Qaroringiz kerak»; tasdiq kutayotgan o'tkazmalar — Kassa sahifasida.":
        'Неотвеченные запросы — в приложении: колокольчик (🔔) → «Нужно ваше решение»; переводы, ожидающие подтверждения, — на странице «Касса».',
    "Libos bo'shmi yoki zakazni topish — ilovada: Zakazlar → «Bandlik kalendari» va tepadagi qidiruv. Bot zakaz va liboslarni qidirmaydi; unga savol yozsangiz, nimani qayerdan ko'rishni tushuntiradi.":
        'Свободно ли платье или где заказ — в приложении: Заказы → «Календарь занятости» и поиск вверху. Бот не ищет заказы и платья; если написать ему вопрос, он объяснит, где что смотреть.',
    'Bot rahbar uchun':
        'Бот для руководителя',
    'Telegram bot':
        'Telegram-бот',
    "Rahbar har doim ham salonda o'tirmaydi. Lekin salon to'xtamaydi: sotuvchi chegirma so'raydi, kassadan xarajat qiladi, mijoz o'tkazma yuboradi. Bularning hammasi telefoningizga keladi — va javobni ham o'sha yerdan berasiz.":
        'Руководитель не всегда сидит в салоне. Но салон не останавливается: продавец просит скидку, делает расход из кассы, клиент присылает перевод. Всё это приходит вам на телефон — и отвечаете вы оттуда же.',
    "Salonda bo'lmagan paytda ham kun raqamlarini ko'rasiz va qarorlarni Telegram botdan berasiz.":
        'Даже не находясь в салоне, вы будете видеть цифры дня и принимать решения в Telegram-боте.',
    "Bot — telefoningizdagi salon xabarchisi: kunlik hisobot va qaror so'rovlari o'z vaqtida o'zi keladi. Bot chatidagi «Libosa» tugmasida — «Bugun» (shu daqiqadagi tushum), «Sozlamalar» va «To'lov» (obuna). Zakaz va liboslarni bot qidirmaydi — ular ilovada. Qaror talab qiladigan xabarlar (chegirma, xarajat, o'tkazma, yangi qurilma) tugmasi bilan keladi va ularni o'chirib bo'lmaydi; qolganini «Sozlamalar» da o'zingizga moslaysiz. Bot ishlashi uchun Telegramni ilovada bir marta ulash kerak.":
        'Бот — вестник салона в вашем телефоне: ежедневный отчёт и запросы на решение приходят сами и вовремя. В кнопке «Libosa» в чате бота — «Сегодня» (выручка на эту минуту), «Настройки» и «Оплата» (подписка). Заказы и платья бот не ищет — они в приложении. Сообщения, требующие решения (скидка, расход, перевод, новое устройство), приходят с кнопкой, и их нельзя отключить; остальные настраиваете под себя в «Настройки». Чтобы бот работал, Telegram нужно один раз подключить в приложении.',
    "Har vaziyatda o'ylang: javob xabarning o'zidami, «Libosa» tugmasidami yoki ilovadami?":
        'В каждой ситуации подумайте: ответ в самом сообщении, в кнопке «Libosa» или в приложении?',
}
