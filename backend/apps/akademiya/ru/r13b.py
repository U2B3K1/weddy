"""r13b.py — ruscha tarjima (apps/akademiya/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    'SMS kvitansiya nima uchun kerak?':
        'Зачем нужна SMS-квитанция?',
    'Mijozga reklama yuborish uchun':
        'Чтобы отправлять клиенту рекламу',
    'Reklama emas: kvitansiya — mijoz bergan pulni tasdiqlovchi xabar.':
        'Не реклама: квитанция — сообщение, подтверждающее деньги, которые дал клиент.',
    'Mijoz bergan summa va usul unga darhol keladi — xodim kamroq yozsa, mijoz biladi':
        'Сумма и способ оплаты сразу приходят клиенту — если сотрудник запишет меньше, клиент узнает',
    "To'g'ri: «Zakaz #123 uchun 2 000 000 so'm qabul qilindi (naqd)». Xodim boshqa summa yoki usul yozsa, mijoz darhol ko'radi.":
        'Верно: «По заказу №123 принято 2 000 000 сум (наличные)». Если сотрудник запишет другую сумму или способ, клиент сразу увидит.',
    "Fiskal chek o'rniga":
        'Вместо фискального чека',
    "Fiskal chekni almashtirmaydi — bu faqat mijozga ma'lumot.":
        'Фискальный чек она не заменяет — это только информация для клиента.',
    "Ikkala SMS ni yoqdingiz, lekin mijozlarga hech narsa kelmayapti. Sababi nima bo'lishi mumkin?":
        'Вы включили оба SMS, но клиентам ничего не приходит. В чём может быть причина?',
    'Eskiz.uz hisobi ulanmagan — «Integratsiyalar» da kiritiladi':
        'Аккаунт Eskiz.uz не подключён — он указывается в «Интеграции»',
    "To'g'ri: SMS Eskiz orqali, uning balansidan yuboriladi. Hisob kiritilmaguncha SMS lar faqat jurnalga yoziladi.":
        'Верно: SMS отправляются через Eskiz, с его баланса. Пока аккаунт не указан, SMS только пишутся в журнал.',
    'Mijozning Telegrami ulanmagan':
        'У клиента не подключён Telegram',
    "SMS Telegramga bog'liq emas — u Eskiz.uz orqali telefon raqamga boradi.":
        'SMS не зависит от Telegram — оно идёт на номер телефона через Eskiz.uz.',
    "Mijozlar olib ketish kunini unutib qo'yishyapti, ba'zan to'langan summa bo'yicha tortishuv chiqyapti. Ikkala SMS ni yoqing: ertangi eslatma va to'lovdan keyin kvitansiya. Keyin shu sahifadagi «Integratsiyalar» ni ko'rib chiqing.":
        'Клиенты забывают день выдачи, иногда возникают споры об оплаченной сумме. Включите оба SMS: напоминание накануне и квитанцию после оплаты. Затем посмотрите «Интеграции» на этой же странице.',
    'Ertangi eslatma SMS i yoqildi.':
        'SMS-напоминание накануне включено.',
    "«Ertaga olib ketish va qaytarish eslatmasi» hali o'chiq.":
        '«Напоминание о завтрашней выдаче и возврате» ещё выключено.',
    'SMS kvitansiya yoqildi.':
        'SMS-квитанция включена.',
    "«To'lovdan keyin SMS kvitansiya» hali o'chiq.":
        '«SMS-квитанция после оплаты» ещё выключена.',
    "Menyuda «Sozlama» ni oching va «SMS eslatma» bo'limiga kiring.":
        'Откройте в меню «Настройки» и перейдите в раздел «SMS-напоминание».',
    'Ikkala almashtirgichni yoqing va pastdagi «Saqlash» ni bosing.':
        'Включите оба переключателя и нажмите «Сохранить» внизу.',
    "Shu sahifaning tepasidagi «Integratsiyalar» ni ko'rib chiqing: SMS uchun «Eskiz SMS» ulangan bo'lishi kerak.":
        'Посмотрите «Интеграции» вверху этой страницы: для SMS должен быть подключён «Eskiz SMS».',
    'Birinchisi — ertangi eslatma: mijozga kechqurun «ertaga libosni olib ketasiz / qaytarasiz». Yoqing.':
        'Первое — напоминание накануне: клиенту вечером «завтра вы забираете / возвращаете платье». Включите.',
    "Ikkinchisi — to'lovdan keyin kvitansiya. Uni ham yoqing.":
        'Второе — квитанция после оплаты. Включите и её.',
    "Endi «Integratsiyalar»: Telegram bot, Eskiz SMS, Click va Payme shu yerda ulanadi. O'quv salonida ular faqat ko'rish uchun. Qarab chiqing va savollarga javob bering.":
        'Теперь «Интеграции»: здесь подключаются Telegram-бот, Eskiz SMS, Click и Payme. В учебном салоне они только для просмотра. Посмотрите и ответьте на вопросы.',
    "SMS kvitansiya — to'lov qabul qilingach mijozga boradigan xabar: summa va to'lov usuli. Xodim boshqa summa yoki usul yozsa, mijoz buni darhol ko'radi.":
        'SMS-квитанция — сообщение, которое уходит клиенту после приёма оплаты: сумма и способ оплаты. Если сотрудник запишет другую сумму или способ, клиент сразу это увидит.',
    "SMS lar Eskiz.uz orqali, uning balansidan yuboriladi. Eskiz hisobi «Integratsiyalar» da kiritilmagan bo'lsa, SMS ketmaydi — faqat jurnalga yoziladi.":
        'SMS отправляются через Eskiz.uz, с его баланса. Если аккаунт Eskiz не указан в «Интеграции», SMS не уходят — только пишутся в журнал.',
    'SMS va integratsiyalar':
        'SMS и интеграции',
    'Sozlama → SMS eslatma · Integratsiyalar':
        'Настройки → SMS-напоминание · Интеграции',
    "Ba'zi mijoz Telegramdan foydalanmaydi, lekin SMS ni hamma o'qiydi. Eslatma va kvitansiya SMS bilan ketsa, mijoz olib ketish kunini unutmaydi va bergan puli qanday yozilganini o'zi ko'radi.":
        'Некоторые клиенты не пользуются Telegram, но SMS читают все. Если напоминание и квитанция уходят по SMS, клиент не забудет день выдачи и сам увидит, как записаны его деньги.',
    'Mijozga SMS eslatma va kvitansiyani yoqasiz va ular ishlashi uchun nima kerakligini bilasiz.':
        'Вы включите клиенту SMS-напоминание и квитанцию и будете знать, что нужно для их работы.',
    "Ikkala SMS yoqildi. Ular haqiqatan ketishi uchun «Integratsiyalar» → «Eskiz SMS» da Eskiz.uz hisobi kiritilgan bo'lishi kerak — har SMS uning balansidan. Yuborilganlar shu bo'limning pastida ko'rinadi (yetkazildi / xato). O'quv salonidan SMS umuman yuborilmaydi — buni haqiqiy salonda bir marta sozlang.":
        'Оба SMS включены. Чтобы они действительно уходили, в «Интеграции» → «Eskiz SMS» должен быть указан аккаунт Eskiz.uz — каждое SMS с его баланса. Отправленные видны внизу этого раздела (доставлено / ошибка). Из учебного салона SMS не отправляются вообще — настройте это один раз в настоящем салоне.',
    "SMS va integratsiyalar «Ko'rinish va xabarlar» guruhida, bitta sahifada.":
        'SMS и интеграции — в группе «Отображение и уведомления», на одной странице.',
}
