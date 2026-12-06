"""r3.py — ruscha tarjima (apps/akademiya/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    'Salondasiz, PIN kodni terdingiz — ilova kutyapti va Telegramga birinchi xabar keldi. Nima qilasiz?':
        'Вы в салоне, набрали PIN-код — приложение ждёт, а в Telegram пришло первое сообщение. Что сделаете?',
    '«Ruxsat berish» ni bosaman':
        'Нажму «Разрешить»',
    "To'g'ri: tugma bosilishi bilan ilova o'zi kiradi, kodni terish ham shart emas.":
        'Верно: как только нажата кнопка, приложение входит само, код набирать не нужно.',
    "Kodni sotuvchiga aytaman, u terib qo'yadi":
        'Скажу код продавцу, он наберёт',
    "Kod hech kimga berilmaydi — u sizning nomingizdan kirish kaliti. O'zingiz «Ruxsat berish» ni bosing.":
        'Код никому не дают — это ключ для входа от вашего имени. Нажмите «Разрешить» сами.',
    "Xabarga tegmayman, ilova o'zi kiradi":
        'Не трогаю сообщение, приложение войдёт само',
    "O'zi kirmaydi: so'rov 5 daqiqa kutadi va bekor bo'ladi. «Ruxsat berish» ni bosish kerak.":
        'Само не войдёт: запрос ждёт 5 минут и отменяется. Нужно нажать «Разрешить».',
    "Uydasiz, ilovaga kirmagansiz. Telegramga xuddi shu «kirish so'raldi» xabari keldi. Nima qilasiz?":
        'Вы дома, в приложение не входили. В Telegram пришло такое же сообщение «запрошен вход». Что сделаете?',
    '«Ruxsat berish» ni bosaman — balki xodimlardan biriga kerakdir':
        'Нажму «Разрешить» — может, кому-то из сотрудников нужно',
    "Bu eng xavfli tanlov: kimdir sizning PIN kodingiz bilan rahbar bo'lib kirmoqchi. Ruxsat bersangiz, u hamma narsani ko'radi va o'zgartira oladi.":
        'Это самый опасный выбор: кто-то хочет войти руководителем с вашим PIN-кодом. Если разрешить, он увидит всё и сможет всё изменить.',
    '«Bu men emas» ni bosaman va PIN kodimni almashtiraman':
        'Нажму «Это не я» и сменю PIN-код',
    "To'g'ri: kirish rad etiladi. So'rov kelganining o'zi kimdir PIN'ingizni bilishini anglatadi — uni darhol almashtiring.":
        'Верно: вход отклоняется. Сам факт запроса значит, что кто-то знает ваш PIN, — немедленно смените его.',
    "E'tibor bermayman — 5 daqiqada o'zi o'chadi":
        'Не обращу внимания — через 5 минут исчезнет само',
    "So'rov o'chadi, lekin muammo qoladi: kimdir PIN kodingizni biladi. «Bu men emas» ni bosib, PIN'ni almashtiring.":
        'Запрос исчезнет, но проблема останется: кто-то знает ваш PIN-код. Нажмите «Это не я» и смените PIN.',
    "Ikkinchi xabar keldi: yangi qurilma ruxsat so'rayapti. Salonga yangi planshet olinmagan, xodimlar ham so'ramagan. Nima qilasiz?":
        'Пришло второе сообщение: новое устройство просит разрешения. Новый планшет в салон не покупали, сотрудники тоже не просили. Что сделаете?',
    '«Ruxsat» ni bosaman':
        'Нажму «Разрешить»',
    'Ruxsat bersangiz, begona qurilma saloningizga kiradi. Notanish qurilmaga hech qachon ruxsat berilmaydi.':
        'Если разрешить, чужое устройство войдёт в ваш салон. Незнакомому устройству разрешение не дают никогда.',
    '«Rad» ni bosaman va salon parolini almashtiraman':
        'Нажму «Отклонить» и сменю пароль салона',
    "To'g'ri: so'rov kelgan bo'lsa, kimdir salon parolini biladi. Uni Sozlama → «Qurilmalar va parol» da almashtirasiz.":
        'Верно: раз пришёл запрос, кто-то знает пароль салона. Смените его в Настройки → «Устройства и пароль».',
    'Javob bermayman':
        'Не отвечу',
    "Qurilma kutishda qolaveradi va so'rov takrorlanadi. «Rad» ni bosing va salon parolini almashtiring.":
        'Устройство так и будет ждать, а запрос повторится. Нажмите «Отклонить» и смените пароль салона.',
    "Bugun odatdagi planshetdan kirdingiz — Telegram umuman so'ralmadi. Nega?":
        'Сегодня вы вошли с привычного планшета — Telegram вообще не спросили. Почему?',
    'Bot ishlamayapti':
        'Бот не работает',
    "Bot ishlayapti. Shu qurilmada oxirgi 3 kun ichida tasdiqlanib kirgan bo'lsangiz, tizim qayta so'ramaydi.":
        'Бот работает. Если на этом устройстве вы входили с подтверждением за последние 3 дня, система не спрашивает снова.',
    'Shu qurilmada oxirgi 3 kun ichida tasdiqlanib kirganman':
        'На этом устройстве я входил(а) с подтверждением за последние 3 дня',
    "To'g'ri: har kuni tasdiqlash shart emas. 3 kun kirmasangiz yoki boshqa qurilmadan kirsangiz — yana so'raladi.":
        'Верно: подтверждать каждый день не нужно. Если не входить 3 дня или войти с другого устройства — спросят снова.',
    "Himoya o'chirilgan":
        'Защита выключена',
    "Himoya o'chirilmagan: u faqat siz Telegramni uzganingizda o'chadi. Bu qurilma yaqinda tasdiqlangan, xolos.":
        'Защита не выключена: она выключается, только если вы отключите Telegram. Просто это устройство недавно подтверждено.',
    "Avval botdan keladigan ikki xabarni o'qing, keyin to'rtta vaziyatda nima qilishingizni tanlang.":
        'Сначала прочитайте два сообщения от бота, затем выберите, что сделаете в четырёх ситуациях.',
    "Libosa boti · kirish tasdig'i":
        'Бот Libosa · подтверждение входа',
    "🔐 Libosa: «Samsung planshet» qurilmasidan {h.get('ism') or 'rahbar'} nomidan kirish so'raldi.\nSiz bo'lsangiz — «Ruxsat berish»ni bosing, ilova o'zi kiradi.\n\nYoki ilovada kirish kodi: 483920\n5 daqiqa amal qiladi. Hech kimga bermang.":
        "🔐 Libosa: запрошен вход с устройства «Samsung планшет» от имени {h.get('ism') or 'rahbar'}.\nЕсли это вы — нажмите «Разрешить», приложение войдёт само.\n\nИли код входа в приложении: 483920\nДействует 5 минут. Никому не сообщайте.",
    '✅ Ruxsat berish':
        '✅ Разрешить',
    '❌ Bu men emas':
        '❌ Это не я',
    'Libosa boti · yangi qurilma':
        'Бот Libosa · новое устройство',
    "Yangi qurilma ruxsat so'ramoqda:\nChrome · Android · bugun 09:40":
        'Новое устройство просит разрешения:\nChrome · Android · сегодня 09:40',
    '✅ Ruxsat':
        '✅ Разрешить',
    '❌ Rad':
        '❌ Отклонить',
    "Rahbar kirishi ikki bosqichli: PIN'dan keyin Telegramga «kirish so'raldi» xabari keladi. Kirayotgan o'zingiz bo'lsangiz — «Ruxsat berish»: ilova o'zi kiradi.":
        'Вход руководителя — двухэтапный: после PIN в Telegram приходит сообщение «запрошен вход». Если входите вы сами — «Разрешить»: приложение войдёт само.',
    "O'zingiz kirmayotgan paytda shunday xabar kelsa — kimdir PIN kodingizni biladi. «Bu men emas» ni bosasiz va PIN'ni almashtirasiz.":
        'Если такое сообщение пришло, когда вы не входите, — кто-то знает ваш PIN-код. Нажимаете «Это не я» и меняете PIN.',
    "Yangi qurilma so'rovi ham shunday: o'zingiz ulamagan bo'lsangiz — «Rad» va salon parolini almashtirasiz (Sozlama → «Qurilmalar va parol»).":
        'С запросом нового устройства так же: если подключали не вы — «Отклонить» и смените пароль салона (Настройки → «Устройства и пароль»).',
    "Tasdiq har kuni so'ralmaydi: shu qurilmada oxirgi 3 kun ichida tasdiqlab kirgan bo'lsangiz, PIN yetarli.":
        'Подтверждение не спрашивают каждый день: если на этом устройстве вы входили с подтверждением за последние 3 дня, достаточно PIN.',
    'Kirishni Telegramda tasdiqlash':
        'Подтверждение входа в Telegram',
    'Telegram · Libosa boti':
        'Telegram · бот Libosa',
    "Rahbar hamma narsani ko'radi: pul, hisobotlar, sozlamalar. Shuning uchun rahbar kirishi ikki bosqichli — PIN'dan keyin Telegramda tasdiqlaysiz. Salonga yangi qurilma ham faqat sizning ruxsatingiz bilan kiradi.":
        'Руководитель видит всё: деньги, отчёты, настройки. Поэтому вход руководителя двухэтапный — после PIN подтверждаете в Telegram. И новое устройство попадает в салон только с вашего разрешения.',
    "Botdagi kirish so'rovlariga to'g'ri javob bera olasiz va begona kirishni to'xtata olasiz.":
        'Вы сможете правильно отвечать на запросы входа в боте и остановить чужой вход.',
    "Qoida oddiy: so'rovni o'zingiz boshlagan bo'lsangiz — ruxsat; boshlamagan bo'lsangiz — rad va parolni almashtirish (PIN — o'zingizniki, salon paroli — Sozlama → «Qurilmalar va parol»). Bu himoya faqat Telegram ulangan bo'lsa ishlaydi: ulanmagan rahbar faqat PIN bilan kiradi, yangi qurilmani esa o'sha qurilmada PIN bilan tasdiqlaydi.":
        'Правило простое: если запрос начали вы — разрешить; если не вы — отклонить и сменить пароль (PIN — ваш, пароль салона — Настройки → «Устройства и пароль»). Эта защита работает, только если подключён Telegram: руководитель без Telegram входит только по PIN, а новое устройство подтверждает PIN-ом на самом этом устройстве.',
    "Har safar o'zingizdan so'rang: bu kirishni hozir men boshladimmi?":
        'Каждый раз спрашивайте себя: этот вход сейчас начал я?',
}
