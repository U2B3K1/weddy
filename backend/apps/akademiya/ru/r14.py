"""r14.py — ruscha tarjima (apps/akademiya/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "Hisobotda tushunarsiz raqam chiqdi. Libosa yordamchisi: «Saloningiz ma'lumotini ko'rishim kerak», dedi. Nima qilasiz?":
        'В отчёте появилась непонятная цифра. Помощник Libosa сказал: «Мне нужно посмотреть данные вашего салона». Что сделаете?',
    'Salon paroli va PIN kodimni yuboraman':
        'Отправлю пароль салона и свой PIN-код',
    "Hech narsa — u baribir hammasini ko'ra oladi":
        'Ничего — он всё равно может всё видеть',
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
    "Muddat tugagan kunning ertasidan «faqat ko'rish»: yangi zakaz ochilmaydi, boshlanganlarini yakunlash mumkin":
        'Со следующего дня после окончания срока — «только просмотр»: новый заказ не открыть, начатые можно завершить',
    "To'g'ri: «faqat ko'rish» da to'lov, berish, qaytarish va smena ishlaydi — mijozlar oldida noqulay ahvolga tushmaysiz. Yangi zakaz, katalog va sozlamalar esa to'lovgacha yopiq.":
        'Верно: в «только просмотр» работают оплата, выдача, возврат и смена — перед клиентами вы не окажетесь в неловком положении. А новый заказ, каталог и настройки закрыты до оплаты.',
    "O'sha kuniyoq ilova butunlay yopiladi":
        'В тот же день приложение закроется полностью',
    "Butunlay yopilmaydi: «faqat ko'rish» da boshlangan zakazlarni yakunlash mumkin. Ogohlantirish esa muddatdan 3 kun oldin keladi.":
        'Полностью не закроется: в «только просмотр» начатые заказы можно завершить. А предупреждение приходит за 3 дня до окончания срока.',
    "Obuna muddati va necha kun qolgani — bot chatidagi «Libosa» tugmasi → «To'lov» da (eslatma xabarining o'zida ham tugma bor). Muddat yaqinlashganda ilova va bot o'zi eslatadi.":
        'Срок подписки и сколько дней осталось — в чате бота: кнопка «Libosa» → «Оплата» (кнопка есть и в самом сообщении-напоминании). Когда срок приближается, приложение и бот напоминают сами.',
    "Muddat o'tib, to'lov qilinmasa: tugagan kunning ertasidan salon «faqat ko'rish» ga o'tadi — yangi zakaz ochilmaydi, boshlanganlarini yakunlash mumkin. Ogohlantirish muddatdan 3 kun oldin keladi; to'lov qilingan kundan yangi muddat boshlanadi. Hech narsa o'chmaydi.":
        'Если срок истёк, а оплаты нет: со следующего дня салон переходит в «только просмотр» — новый заказ не открыть, начатые можно завершить. Предупреждение приходит за 3 дня до окончания; новый срок начинается со дня оплаты. Ничего не удаляется.',
    'Yordam va obuna':
        'Поддержка и подписка',
    "Ikki holat kam bo'ladi, lekin bo'lganda nima qilishni bilish kerak: tizimda tushunarsiz narsa chiqdi va yordam kerak; obuna muddati tugayapti. Ikkalasida ham salon ma'lumoti sizning nazoratingizda qoladi.":
        'Две ситуации бывают редко, но когда случаются, нужно знать, что делать: в системе появилось что-то непонятное и нужна помощь; срок подписки заканчивается. В обеих данные салона остаются под вашим контролем.',
    "Hech qachon: parol va PIN hech kimga berilmaydi — yordamchiga ham. Kerakli joyni o'zingiz yozib yoki rasmga olib yuborasiz.":
        'Никогда: пароль и PIN никому не передаются — даже помощнику. Нужное место вы сами описываете или отправляете снимком экрана.',
    "Menyudagi «Qo'llab-quvvatlash» orqali yozaman: nima chiqqanini tushuntiraman, kerak bo'lsa ekran rasmini yuboraman":
        'Напишу через «Поддержка» в меню: объясню, что появилось, при необходимости отправлю снимок экрана',
    "To'g'ri: xabar Telegram botda platforma egasiga boradi, javob ham shu yerga keladi. Parol va PIN esa hech kimga berilmaydi.":
        'Верно: сообщение уходит владельцу платформы в Telegram-боте, ответ приходит туда же. А пароль и PIN никому не передаются.',
    "Ko'ra olmaydi: platforma egasi salon ichidagi ma'lumotni ochmaydi. Nimani ko'rish kerakligini o'zingiz yuborasiz.":
        'Не может: владелец платформы не открывает данные внутри салона. Что нужно посмотреть, вы отправляете сами.',
    "Ekrandagi menyu va bot xabariga qarab, uchta savolga javob bering: biri yordam so'rash, ikkitasi obuna haqida.":
        'Глядя на меню и сообщение бота, ответьте на три вопроса: один — как попросить помощь, два — о подписке.',
    "Libosa · menyu (yuqori o'ngdagi ismingiz)":
        'Libosa · меню (ваше имя справа вверху)',
    "Nodira · Rahbar\nTil: O'zbekcha / Русский":
        "Нодира · Руководитель\nЯзык: O'zbekcha / Русский",
    'Akademiya':
        'Академия',
    "Qo'llab-quvvatlash":
        'Поддержка',
    'Chiqish':
        'Выйти',
    "Libosa bot · «Libosa» tugmasi → To'lov":
        'Libosa бот · кнопка «Libosa» → Оплата',
    'Tarif: Standart\nObuna tugaydi: 28-dekabr (18 kun qoldi)':
        'Тариф: Стандарт\nПодписка до: 28 декабря (осталось 18 дней)',
    'Chek yuborish':
        'Отправить чек',
    "Yordam kerak bo'lsa — yuqori o'ngdagi ismingizni bosing va menyudan «Qo'llab-quvvatlash» ni tanlang: Telegram bot ochiladi.":
        'Если нужна помощь — нажмите на своё имя справа вверху и выберите в меню «Поддержка»: откроется Telegram-бот.',
    "Muammoni so'z bilan yozing, kerak bo'lsa ekran rasmini yuboring. Parol va PIN hech kimga berilmaydi.":
        'Опишите проблему словами, при необходимости отправьте снимок экрана. Пароль и PIN никому не передаются.',
    "Obuna muddati — Telegramda, bot chatidagi «Libosa» tugmasi → «To'lov» da.":
        'Срок подписки — в Telegram, в чате бота: кнопка «Libosa» → «Оплата».',
    "Yordam kerak bo'lsa — menyudagi «Qo'llab-quvvatlash»: Telegram botda platforma egasiga yozasiz, javob ham shu yerga keladi.":
        'Если нужна помощь — «Поддержка» в меню: пишете владельцу платформы в Telegram-боте, ответ приходит туда же.',
    "Yordamchiga parol yoki PIN berilmaydi. Platforma egasi salon ichidagi ma'lumotni ko'rmaydi — kerakli joyni o'zingiz yozib yoki rasmga olib yuborasiz.":
        'Помощнику не дают пароль или PIN. Владелец платформы не видит данные внутри салона — нужное место вы сами описываете или отправляете снимком.',
    "Menyu → Qo'llab-quvvatlash · Telegram bot":
        'Меню → Поддержка · Telegram-бот',
    "Yordamni xavfsiz so'raysiz va obuna muddatini kuzatib, salonni uzilishsiz ishlatasiz.":
        'Вы безопасно попросите помощь и, следя за сроком подписки, будете вести салон без перерывов.',
    "Yordam kerak bo'lsa — menyudagi «Qo'llab-quvvatlash»: muammoni yozasiz, parol va PIN hech kimga berilmaydi. Obuna — bot chatidagi «Libosa» tugmasi → «To'lov» da: muddat, to'lov ma'lumoti va chek yuborish. Muddat o'tsa salon «faqat ko'rish» ga o'tadi, lekin hech narsa o'chmaydi. Shu bilan rahbar yo'li tugadi: salonni sozlash, nazorat qilish va natijani o'qish — hammasi qo'lingizda.":
        'Если нужна помощь — «Поддержка» в меню: описываете проблему, пароль и PIN никому не передаются. Подписка — в чате бота: кнопка «Libosa» → «Оплата»: срок, данные для оплаты и отправка чека. Если срок истёк, салон перейдёт в «только просмотр», но ничего не удалится. На этом путь руководителя завершён: настройка салона, контроль и чтение результатов — всё в ваших руках.',
    "Yordamchiga parol berilmaydi — muammoni «Qo'llab-quvvatlash» orqali yozasiz.":
        'Помощнику не дают пароль — проблему вы описываете через «Поддержка».',
}
