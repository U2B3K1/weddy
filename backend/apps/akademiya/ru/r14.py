"""r14.py — ruscha tarjima (apps/akademiya/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "Hisobotda tushunarsiz raqam chiqdi. Libosa yordamchisi: «Saloningiz ma'lumotini ko'rishim kerak», dedi. Nima qilasiz?":
        'В отчёте появилась непонятная цифра. Помощник Libosa сказал: «Мне нужно посмотреть данные вашего салона». Что сделаете?',
    'Salon paroli va PIN kodimni yuboraman':
        'Отправлю пароль салона и свой PIN-код',
    'Hech qachon: parol va PIN hech kimga berilmaydi — yordamchiga ham. Buning uchun «Texnik yordam» ruxsati bor.':
        'Никогда: пароль и PIN никому не передаются — даже помощнику. Для этого есть доступ «Техподдержка».',
    "Shu bo'limda 2 yoki 24 soatga ruxsat beraman":
        'Дам доступ в этом разделе на 2 или 24 часа',
    "To'g'ri: ruxsat muddatli, faqat ko'rish uchun va har kirish jurnalga yoziladi. Muddat tugagach o'zi yopiladi.":
        'Верно: доступ временный, только для просмотра, и каждый вход записывается в журнал. Когда срок истечёт, он закроется сам.',
    "Hech narsa — u baribir hammasini ko'ra oladi":
        'Ничего — он всё равно может всё видеть',
    "Ko'ra olmaydi: siz ruxsat bermaguningizcha platforma egasi salon ma'lumotini ochmaydi.":
        'Не может: пока вы не дадите доступ, владелец платформы не открывает данные салона.',
    "Ruxsat berdingiz, muammo 20 daqiqada hal bo'ldi. Ruxsat muddati esa hali tugamagan. Nima qilasiz?":
        'Вы дали доступ, проблема решилась за 20 минут. А срок доступа ещё не истёк. Что сделаете?',
    "Hech narsa — baribir o'zi tugaydi":
        'Ничего — он всё равно истечёт сам',
    "O'zi ham tugaydi, lekin kutish shart emas: ish bitgach «Ruxsatni bekor qilish» ni bosish — to'g'ri odat.":
        'Истечёт и сам, но ждать не нужно: когда работа закончена, нажать «Отменить доступ» — правильная привычка.',
    "Shu bo'limdagi «Ruxsatni bekor qilish» ni bosaman":
        'Нажму «Отменить доступ» в этом разделе',
    "To'g'ri: ruxsat shu zahoti yopiladi. Kim qachon kirgani esa Sozlama → «Jurnal» da qoladi.":
        'Верно: доступ закрывается сразу. А кто и когда входил, остаётся в Настройки → «Журнал».',
    'Salon parolini almashtiraman':
        'Сменю пароль салона',
    "Parolning bunga aloqasi yo'q — yordamchi parol bilan kirmagan. Ruxsatni shu bo'limdan bekor qilasiz.":
        'Пароль здесь ни при чём — помощник входил не по паролю. Доступ отменяется в этом разделе.',
    'Obuna qachon tugashini qayerdan bilasiz?':
        'Откуда вы узнаете, когда заканчивается подписка?',
    "Bilib bo'lmaydi — tugaganda ilova yopilib qoladi":
        'Узнать нельзя — когда закончится, приложение закроется',
    'Kutilmaganda yopilmaydi: tugashiga yaqin ilovada ogohlantirish chiqadi va botga xabar keladi.':
        'Неожиданно не закроется: ближе к окончанию в приложении появится предупреждение и придёт сообщение в бот.',
    "Bot chatidagi «Libosa» tugmasi → «To'lov» dan: muddat va necha kun qolgani; yaqinlashganda ilova va bot o'zi eslatadi":
        'В чате бота: кнопка «Libosa» → «Оплата» — срок и сколько дней осталось; ближе к сроку приложение и бот напомнят сами',
    "To'g'ri: «To'lov» da muddat, tarif va to'lov ma'lumoti bor; to'lagach «Chek yuborish» ni shu yerdan bosasiz.":
        'Верно: в «Оплата» есть срок, тариф и данные для оплаты; после оплаты здесь же нажимаете «Отправить чек».',
    'Sozlama → «Rekvizitlar» dan':
        'В Настройки → «Реквизиты»',
    "Rekvizitlar — salonning nomi va manzili. Obuna muddati — bot chatidagi «Libosa» tugmasi → «To'lov» da.":
        'Реквизиты — название и адрес салона. Срок подписки — в чате бота: кнопка «Libosa» → «Оплата».',
    "Obuna muddati o'tib ketdi va to'lov qilinmadi. Salon bilan nima bo'ladi?":
        'Срок подписки истёк, а оплаты не было. Что будет с салоном?',
    "Hamma ma'lumot o'chib ketadi":
        'Все данные удалятся',
    "Hech narsa o'chmaydi: zakazlar, mijozlar, liboslar joyida turadi. To'lovdan keyin salon to'liq ochiladi.":
        'Ничего не удалится: заказы, клиенты, платья остаются на месте. После оплаты салон полностью откроется.',
    "Yana bir hafta odatdagidek ishlaydi, keyin «faqat ko'rish»: yangi zakaz ochilmaydi, boshlanganlarini yakunlash mumkin":
        'Ещё неделю работает как обычно, потом «только просмотр»: новый заказ не открыть, начатые можно завершить',
    "To'g'ri: «faqat ko'rish» da to'lov, berish, qaytarish va smena ishlaydi — mijozlar oldida noqulay ahvolga tushmaysiz. Yangi zakaz, katalog va sozlamalar esa to'lovgacha yopiq.":
        'Верно: в «только просмотр» работают оплата, выдача, возврат и смена — перед клиентами вы не окажетесь в неловком положении. А новый заказ, каталог и настройки закрыты до оплаты.',
    "O'sha kuniyoq ilova butunlay yopiladi":
        'В тот же день приложение закроется полностью',
    'Darhol yopilmaydi: avval bir hafta ogohlantirish bilan ishlaydi, keyin ham boshlangan zakazlarni yakunlash mumkin.':
        'Сразу не закроется: сначала неделю работает с предупреждением, и даже потом начатые заказы можно завершить.',
    "Sozlamadagi «Texnik yordam» bo'limini oching va unga qarab, to'rtta savolga javob bering: ikkitasi yordam ruxsati, ikkitasi obuna haqida.":
        'Откройте в настройках раздел «Техподдержка» и, глядя на него, ответьте на четыре вопроса: два — о доступе для поддержки, два — о подписке.',
    "Menyuda «Sozlama» ni oching va «Texnik yordam» bo'limiga kiring («Xavfsizlik» guruhida).":
        'Откройте в меню «Настройки» и перейдите в раздел «Техподдержка» (в группе «Безопасность»).',
    "Bo'limda ikki tugma bor: «2 soat» va «24 soat» — ruxsat shu muddatga beriladi.":
        'В разделе две кнопки: «2 часа» и «24 часа» — доступ даётся на этот срок.',
    "Obuna muddati esa bu yerda emas — Telegramda, bot chatidagi «Libosa» tugmasi → «To'lov» da.":
        'А срок подписки не здесь — в Telegram, в чате бота: кнопка «Libosa» → «Оплата».',
    "Bu — yordam ruxsati: platforma egasi salon ma'lumotini faqat siz bergan muddatda va faqat o'qish uchun ko'radi. O'quv salonida tugmalar ishlamaydi — qarab chiqing va savollarga javob bering.":
        'Это доступ для поддержки: владелец платформы видит данные салона только в срок, который дали вы, и только для чтения. В учебном салоне кнопки не работают — посмотрите и ответьте на вопросы.',
    "Yordamchiga parol yoki PIN berilmaydi. Shu bo'limda muddatli ruxsat beriladi: 2 yoki 24 soat, faqat ko'rish uchun, har kirish jurnalga yoziladi.":
        'Помощнику не дают пароль или PIN. В этом разделе даётся временный доступ: 2 или 24 часа, только для просмотра, каждый вход пишется в журнал.',
    'Ish ertaroq bitsa — «Ruxsatni bekor qilish»: ruxsat shu zahoti yopiladi.':
        'Если работа закончилась раньше — «Отменить доступ»: доступ закрывается сразу.',
    "Obuna muddati va necha kun qolgani — bot chatidagi «Libosa» tugmasi → «To'lov» da (eslatma xabarining o'zida ham tugma bor). Muddat yaqinlashganda ilova va bot o'zi eslatadi.":
        'Срок подписки и сколько дней осталось — в чате бота: кнопка «Libosa» → «Оплата» (кнопка есть и в самом сообщении-напоминании). Когда срок приближается, приложение и бот напоминают сами.',
    "Muddat o'tib, to'lov qilinmasa: salon yana bir hafta odatdagidek ishlaydi, keyin «faqat ko'rish» ga o'tadi — yangi zakaz ochilmaydi, boshlanganlarini yakunlash mumkin. Hech narsa o'chmaydi.":
        'Если срок истёк, а оплаты нет: салон ещё неделю работает как обычно, потом переходит в «только просмотр» — новый заказ не открыть, начатые можно завершить. Ничего не удаляется.',
    'Yordam va obuna':
        'Поддержка и подписка',
    'Sozlama → Texnik yordam · Telegram bot':
        'Настройки → Техподдержка · Telegram-бот',
    "Ikki holat kam bo'ladi, lekin bo'lganda nima qilishni bilish kerak: tizimda tushunarsiz narsa chiqdi va yordam kerak; obuna muddati tugayapti. Ikkalasida ham salon ma'lumoti sizning nazoratingizda qoladi.":
        'Две ситуации бывают редко, но когда случаются, нужно знать, что делать: в системе появилось что-то непонятное и нужна помощь; срок подписки заканчивается. В обеих данные салона остаются под вашим контролем.',
    "Yordamchiga ma'lumotni xavfsiz ko'rsatasiz va obuna muddatini kuzatib, salonni uzilishsiz ishlatasiz.":
        'Вы безопасно покажете данные помощнику и, следя за сроком подписки, будете вести салон без перерывов.',
    "Yordam kerak bo'lsa — parol emas, muddatli ruxsat: 2 yoki 24 soat, faqat ko'rish, har kirish jurnalda, istalgan payt bekor qilasiz. Obuna — bot chatidagi «Libosa» tugmasi → «To'lov» da: muddat, to'lov ma'lumoti va chek yuborish. Muddat o'tsa ham salon birdan to'xtamaydi va hech narsa o'chmaydi. Shu bilan rahbar yo'li tugadi: salonni sozlash, nazorat qilish va natijani o'qish — hammasi qo'lingizda.":
        'Если нужна помощь — не пароль, а временный доступ: 2 или 24 часа, только просмотр, каждый вход в журнале, отменить можно в любой момент. Подписка — в чате бота: кнопка «Libosa» → «Оплата»: срок, данные для оплаты и отправка чека. Даже если срок истёк, салон не остановится внезапно и ничего не удалится. На этом путь руководителя завершён: настройка салона, контроль и чтение результатов — всё в ваших руках.',
    'Yordamchiga parol berilmaydi — unga muddatli ruxsat beriladi.':
        'Помощнику не дают пароль — ему дают временный доступ.',
}
