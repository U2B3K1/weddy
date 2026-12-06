"""s7.py — ruscha tarjima (apps/akademiya/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "Boshqa mijoz 20% chegirma so'rayapti — libosda kichik nuqson bor ekan. Tayyor chegirmalar ichida bunday yo'q. Nima qilasiz?":
        'Другой клиент просит скидку 20% — на платье небольшой дефект. Среди готовых скидок такой нет. Что сделаете?',
    "Narxni og'zaki kelishib, kassaga kamroq pul yozaman":
        'Договорюсь о цене на словах и запишу в кассу меньше денег',
    "Unda zakazdagi narx bilan olingan pul mos kelmaydi: qoldiq «to'lanmagan» bo'lib turadi va rahbar sababini so'raydi.":
        'Тогда цена в заказе не совпадёт с полученными деньгами: остаток будет висеть «неоплаченным», и руководитель спросит причину.',
    "«Boshqa chegirma» ga 20 yozib, sababini tanlayman va «Rahbardan so'rash» ni bosaman":
        'Впишу 20 в «Другая скидка», выберу причину и нажму «Запросить у руководителя»',
    "To'g'ri: so'rov rahbarga ilovada va Telegramda boradi. U tasdiqlasa, narx o'zi o'zgaradi.":
        'Верно: запрос уходит руководителю в приложении и в Telegram. Если он одобрит, цена изменится сама.',
    "«Chegirma yo'q» deb javob beraman":
        'Отвечу «скидки нет»',
    "Rad etishga shoshilmang: ro'yxatda yo'q chegirmani rahbardan so'rash mumkin — bir daqiqalik ish.":
        'Не спешите отказывать: скидку, которой нет в списке, можно запросить у руководителя — дело одной минуты.',
    "So'rov rahbarga ketdi. Mijoz esa hoziroq avans bermoqchi. Nima bo'ladi?":
        'Запрос ушёл руководителю. А клиент хочет внести аванс прямо сейчас. Что будет?',
    "Avansni olib qo'yaveraman":
        'Возьму аванс',
    'Tizim olmaydi: narx hali aniq emas. Rahbar qaror qilguncha avans qabul qilinmaydi.':
        'Система не примет: цена ещё не определена. Пока руководитель не решит, аванс не принимается.',
    'Rahbar qaror qilguncha avans olinmaydi — javob kelishi bilan olaman':
        'Пока руководитель не решит, аванс не берётся — возьму, как только придёт ответ',
    "To'g'ri: tasdiq yoki rad javobi sizga qo'ng'iroqchada va Telegramda keladi. Kutishni istamasangiz, so'rovni qaytarib olib, chegirmasiz narxda davom etish mumkin.":
        'Верно: одобрение или отказ придёт вам в колокольчик и в Telegram. Если не хотите ждать, запрос можно отозвать и продолжить по цене без скидки.',
    "Zakaz bekor bo'ladi":
        'Заказ отменится',
    "Zakaz bekor bo'lmaydi — u rahbar qarorini kutib turadi.":
        'Заказ не отменяется — он ждёт решения руководителя.',
    "{MIJOZ_FIO} — doimiy mijozingiz, bu uning ikkinchi zakazi (#{h['raqam']}). Salonda doimiy mijozlarga {FOIZ}% chegirma bor. Shu zakazga «{NOMI}» chegirmasini qo'llang.":
        "{MIJOZ_FIO} — ваш постоянный клиент, это её второй заказ (#{h['raqam']}). В салоне для постоянных клиентов есть скидка {FOIZ}%. Примените к этому заказу скидку «{NOMI}».",
    "Chegirma tayyor ro'yxatdan emas, so'rov qilib yuborilgan — endi rahbar qarorini kutadi. «Qayta boshlash» ni bosing.":
        'Скидка отправлена не из готового списка, а запросом — теперь она ждёт решения руководителя. Нажмите «Начать заново».',
    "«{NOMI}» chegirmasi hali qo'llanmagan.":
        'Скидка «{NOMI}» ещё не применена.',
    "Chegirma qo'llandi: {som(IJARA)} → {som(IJARA - CHEGIRMA)}.":
        'Скидка применена: {som(IJARA)} → {som(IJARA - CHEGIRMA)}.',
    'Kartada «Boshqa amallar» ni oching, ichidan «Chegirma» ni tanlang.':
        'Откройте в карточке «Другие действия» и выберите в них «Скидка».',
    "«{NOMI}: −{som(CHEGIRMA)}» tugmasini bosing va so'rovni tasdiqlang.":
        'Нажмите кнопку «{NOMI}: −{som(CHEGIRMA)}» и подтвердите запрос.',
    "Keyin ikkita savolga javob bering: ro'yxatda yo'q chegirma qanday so'raladi.":
        'Затем ответьте на два вопроса: как запрашивают скидку, которой нет в списке.',
    'Tepada — rahbar oldindan ruxsat bergan tayyor chegirmalar. «{NOMI}: −{som(CHEGIRMA)}» ni bosing.':
        'Вверху — готовые скидки, заранее разрешённые руководителем. Нажмите «{NOMI}: −{som(CHEGIRMA)}».',
    "Tizim yangi narxni ko'rsatyapti: {som(IJARA)} → {som(IJARA - CHEGIRMA)}. Rahbar tasdig'i kerak emas. «Ha, qo'llash» ni bosing.":
        'Система показывает новую цену: {som(IJARA)} → {som(IJARA - CHEGIRMA)}. Одобрение руководителя не нужно. Нажмите «Да, применить».',
    "Ro'yxatda yo'q chegirma shu bo'limning pastidan so'raladi: «Boshqa chegirma» ga foiz yoki summa, sabab va «Rahbardan so'rash». So'rov rahbarga ilovada va Telegramda boradi.":
        'Скидку, которой нет в списке, запрашивают внизу этого раздела: в «Другая скидка» — процент или сумма, причина и «Запросить у руководителя». Запрос уходит руководителю в приложении и в Telegram.',
    "Rahbar qaror qilguncha avans olinmaydi. Javob sizga qo'ng'iroqchada va Telegramda keladi; kutishni istamasangiz, so'rovni qaytarib olasiz.":
        'Пока руководитель не решит, аванс не берётся. Ответ придёт вам в колокольчик и в Telegram; если не хотите ждать — отзовите запрос.',
    "Chegirma so'rash":
        'Запрос скидки',
    "Mijoz chegirma so'radi. Narxni o'zingiz o'zgartira olmaysiz — bu to'g'ri: aks holda har kim har xil narx aytardi. Lekin ikki yo'l bor: rahbar oldindan ruxsat bergan tayyor chegirma va rahbardan so'raladigan chegirma.":
        'Клиент попросил скидку. Сами изменить цену вы не можете — и это правильно: иначе каждый называл бы свою цену. Но есть два пути: готовая скидка, заранее разрешённая руководителем, и скидка, которую запрашивают у руководителя.',
    "Tayyor chegirmani o'zingiz qo'llaysiz, ro'yxatda yo'g'ini esa rahbardan to'g'ri so'raysiz.":
        'Готовую скидку вы примените сами, а ту, которой нет в списке, правильно запросите у руководителя.',
    "Tayyor chegirma bir bosishda qo'llandi — rahbar uni oldindan ruxsat qilib qo'ygan. Ro'yxatda yo'q chegirma esa shu bo'limning pastidan so'raladi: foiz yoki summa, sabab va «Rahbardan so'rash». Ikkalasi ham faqat avans olinguncha mumkin — shuning uchun chegirmani avval hal qiling, keyin pul oling.":
        'Готовая скидка применилась одним нажатием — руководитель разрешил её заранее. А скидку, которой нет в списке, запрашивают внизу этого раздела: процент или сумма, причина и «Запросить у руководителя». И то и другое возможно только до получения аванса — поэтому сначала решите вопрос со скидкой, потом берите деньги.',
    "Chegirma zakaz kartasidagi «Boshqa amallar» ichida. Avval tayyor chegirmalar ro'yxatiga qarang.":
        'Скидка — в «Другие действия» в карточке заказа. Сначала посмотрите список готовых скидок.',
}
