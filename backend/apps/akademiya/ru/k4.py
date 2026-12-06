"""k4.py — ruscha tarjima (apps/akademiya/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "Qo'ng'iroqcha menyusida «Telegramni ulash» ni bosdingiz. Ekranda «/start …» ko'rinishidagi xabar chiqdi. Endi nima qilasiz?":
        'В меню колокольчика вы нажали «Подключить Telegram». На экране появилось сообщение вида «/start …». Что делаете дальше?',
    'Telegramda Libosa botini ochib, shu xabarni yuboraman':
        'Открываю в Telegram бота Libosa и отправляю это сообщение',
    "To'g'ri: «Botni ochish» ni bossangiz, xabar tayyor turadi — yuborasiz, xolos. Ulangach ilovadagi oyna o'zi yangilanadi.":
        'Верно: если нажать «Открыть бота», сообщение уже будет готово — останется отправить. После подключения окно в приложении обновится само.',
    'Kodni rahbarga yuboraman — u ulab beradi':
        'Отправлю код руководителю — он подключит',
    "Kod sizning Telegramingizni sizning hisobingizga bog'laydi. Uni boshqa odam yuborsa, sizning xabarlaringiz unga boradi.":
        'Код привязывает ваш Telegram к вашему аккаунту. Если его отправит другой человек, ваши сообщения будут приходить ему.',
    "Hech narsa — o'zi ulanadi":
        'Ничего — подключится само',
    "O'zi ulanmaydi: kodni botga aynan siz yuborishingiz kerak. Kod 5 daqiqa amal qiladi.":
        'Само не подключится: код боту должны отправить именно вы. Код действует 5 минут.',
    "Telegramni ulamasangiz nima bo'ladi?":
        'Что будет, если не подключить Telegram?',
    'Ilovada ishlay olmayman':
        'Не смогу работать в приложении',
    "Ilova ishlayveradi: eslatmalar bosh sahifada va qo'ng'iroqchada chiqadi. Telegram — qo'shimcha kanal.":
        'Приложение работает: напоминания появляются на главной и в колокольчике. Telegram — дополнительный канал.',
    "Eslatmalar faqat ilovada qoladi — ilova yopiq paytda ularni ko'rmayman":
        'Напоминания останутся только в приложении — когда оно закрыто, я их не увижу',
    "To'g'ri: ertaga kim keladi, sizga pul topshirildi, chegirma tasdiqlandi — bularni ilovaga kirmaguncha bilmaysiz.":
        'Верно: кто придёт завтра, вам передали деньги, скидку одобрили — этого вы не узнаете, пока не зайдёте в приложение.',
    "Xabarlar SMS bo'lib keladi":
        'Сообщения будут приходить по SMS',
    'Xodimga SMS yuborilmaydi — xabarlar faqat ilovada va Telegramda.':
        'Сотрудникам SMS не отправляются — сообщения только в приложении и в Telegram.',
    "Botdan sizga kerak bo'lmagan xabarlar ham kelyapti, ertalabki eslatma esa juda erta keladi. Nima qilasiz?":
        'Бот присылает и ненужные вам сообщения, а утреннее напоминание приходит слишком рано. Что сделаете?',
    "Telegramni butunlay uzib qo'yaman":
        'Совсем отключу Telegram',
    'Unda kerakli xabarlar ham kelmaydi. Buning uchun bot chatidagi «Libosa» tugmasida «Sozlamalar» bor.':
        'Тогда не будут приходить и нужные сообщения. Для этого в чате бота у кнопки «Libosa» есть «Настройки».',
    'Bot chatidagi «Libosa» tugmasi → «Sozlamalar» da moslayman':
        'Настрою в чате бота: кнопка «Libosa» → «Настройки»',
    "To'g'ri: «Qaysi xabarlar kelsin» da keraksiz turini o'chirasiz, «Eslatma vaqti» da soatni tanlaysiz. Yangi zakaz, qaror va pul bilan bog'liq xabarlar doim keladi.":
        'Верно: в «Какие сообщения присылать» отключаете ненужный вид, в «Время напоминания» выбираете час. Сообщения о новых заказах, решениях и деньгах приходят всегда.',
    "Chidayman — boshqa yo'li yo'q":
        'Потерплю — другого пути нет',
    "Yo'li bor: bot chatidagi «Libosa» tugmasi → «Sozlamalar».":
        'Путь есть: в чате бота кнопка «Libosa» → «Настройки».',
    "Telefoningizni almashtirdingiz, Telegram akkauntingiz ham boshqa bo'ldi. Xabarlar hamon eski akkauntga boryapti. Nima qilasiz?":
        'Вы сменили телефон, и аккаунт Telegram теперь другой. Сообщения всё ещё идут на старый аккаунт. Что сделаете?',
    'Hech narsa — eskisi ham ishlayversin':
        'Ничего — пусть работает и старый',
    "Eski akkaunt endi sizniki bo'lmasligi mumkin: mijoz ismi va summalar begona odamga boradi.":
        'Старый аккаунт может уже не принадлежать вам: имена клиентов и суммы уйдут постороннему.',
    "Ilovada qo'ng'iroqcha menyusidan «Telegramni uzish» ni bosib, yangisini qaytadan ulayman":
        'В приложении в меню колокольчика нажму «Отключить Telegram» и подключу новый заново',
    "To'g'ri: uzish va boshqa Telegramga o'tkazish faqat ilovadan qilinadi — botning o'zidan emas.":
        'Верно: отключить и перенести на другой Telegram можно только из приложения — не из самого бота.',
    'Botga «uz» deb yozaman':
        'Напишу боту «отключить»',
    "Bot uzmaydi: uzish — ilovada, qo'ng'iroqcha menyusidagi «Telegramni uzish» tugmasi bilan.":
        'Бот не отключает: отключение — в приложении, кнопкой «Отключить Telegram» в меню колокольчика.',
    "Telegramni ulash haqida to'rtta vaziyat. Har birida o'zingiz nima qilishingizni tanlang.":
        'Четыре ситуации о подключении Telegram. В каждой выберите, что сделаете сами.',
    "Ilova · qo'ng'iroqcha (🔔) menyusining pastki qismi":
        'Приложение · нижняя часть меню колокольчика (🔔)',
    "Eslatmalarni Telegramda ham olish\nTelegramda botni oching va shu xabarni yuboring:\n/start 8f3k2a\nKod 5 daqiqa amal qiladi. Ulangach bu oyna o'zi yangilanadi.":
        'Получать напоминания и в Telegram\nОткройте бота в Telegram и отправьте это сообщение:\n/start 8f3k2a\nКод действует 5 минут. После подключения это окно обновится само.',
    'Libosa bot · «Libosa» tugmasi → Sozlamalar':
        'Бот Libosa · кнопка «Libosa» → Настройки',
    'Eslatma vaqti\nKunlik eslatmalar (olib ketadi, qaytaradi, kechikdi) ertalab soat nechada kelsin?':
        'Время напоминания\nВ котором часу утром присылать ежедневные напоминания (выдача, возврат, просрочка)?',
    "Ulash: ilovada qo'ng'iroqcha (🔔) menyusi → «Telegramni ulash». Ekranda «/start …» xabari chiqadi — «Botni ochish» ni bosib, uni Libosa botiga yuborasiz. Buni har kim o'z telefonida o'zi qiladi.":
        'Подключение: в приложении меню колокольчика (🔔) → «Подключить Telegram». На экране появится сообщение «/start …» — нажмите «Открыть бота» и отправьте его боту Libosa. Это каждый делает сам на своём телефоне.',
    "Ulanmasa ham ilova ishlayveradi, lekin eslatmalar faqat ilovada qoladi: ilova yopiq paytda ularni ko'rmaysiz.":
        'Без подключения приложение тоже работает, но напоминания остаются только в нём: когда приложение закрыто, вы их не видите.',
    "Xabarlarni o'zingizga moslash — bot chatidagi «Libosa» tugmasi → «Sozlamalar»: qaysi xabarlar kelsin, eslatma vaqti va maxfiylik. Yangi zakaz, qaror va pul bilan bog'liq xabarlar doim keladi.":
        'Настроить сообщения под себя — в чате бота кнопка «Libosa» → «Настройки»: какие сообщения присылать, время напоминания и конфиденциальность. Сообщения о новых заказах, решениях и деньгах приходят всегда.',
    "Telegram akkaunt almashsa: ilovada qo'ng'iroqcha menyusidan «Telegramni uzish», keyin yangisini qaytadan ulaysiz. Uzish faqat ilovadan qilinadi — botdan emas.":
        'Если сменился аккаунт Telegram: в приложении в меню колокольчика «Отключить Telegram», затем подключаете новый заново. Отключают только из приложения — не из бота.',
    "Qo'ng'iroqcha menyusi · Telegram bot":
        'Меню колокольчика · Telegram-бот',
    "Ilova doim ochiq turmaydi. Ertaga kim keladi, sizga pul topshirildi, rahbar chegirmani tasdiqladi — bu xabarlar Telegramga ham kelsa, hech narsa o'tib ketmaydi. Ulash bir daqiqalik ish.":
        'Приложение не всегда открыто. Кто придёт завтра, вам передали деньги, руководитель одобрил скидку — если такие сообщения приходят и в Telegram, ничего не пропадёт. Подключение — дело одной минуты.',
    "Telegramni o'z hisobingizga ulay olasiz, keraksiz xabarlarni o'chirasiz va kerak bo'lsa uzasiz.":
        'Вы подключите Telegram к своему аккаунту, отключите ненужные сообщения и при необходимости отвяжете его.',
    "Ulash: qo'ng'iroqcha (🔔) → «Eslatmalarni Telegramda ham olish» → «Telegramni ulash» → kodni botga yuborasiz. Bot chatidagi «Libosa» tugmasi → «Sozlamalar» da eslatma soati, maxfiylik va qaysi xabarlar kelishini o'zingiz tanlaysiz. O'quv salonida Telegram ulanmaydi — buni haqiqiy ilovada bir marta qilib qo'ying.":
        'Подключение: колокольчик (🔔) → «Получать напоминания и в Telegram» → «Подключить Telegram» → отправляете код боту. В чате бота кнопка «Libosa» → «Настройки»: час напоминания, конфиденциальность и какие сообщения присылать вы выбираете сами. В учебном салоне Telegram не подключается — сделайте это один раз в настоящем приложении.',
    "Kod sizning Telegramingizni sizning hisobingizga bog'laydi. Uni kim yuborsa, xabarlar o'shanga boradi.":
        'Код привязывает ваш Telegram к вашему аккаунту. Кто его отправит — тому и будут приходить сообщения.',
}
