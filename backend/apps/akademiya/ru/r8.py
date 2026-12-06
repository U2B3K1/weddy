"""r8.py — ruscha tarjima (apps/akademiya/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "Mijoz 1 000 000 so'm avans bergan. To'yiga 10 kun qolganda zakazni bekor qildi. Yuqoridagi qoida bo'yicha unga qancha qaytariladi?":
        'Клиент внёс аванс 1 000 000 сум. За 10 дней до свадьбы он отменил заказ. Сколько ему вернут по правилу выше?',
    "1 000 000 so'm — hammasi":
        '1 000 000 сум — всё',
    "To'liq qaytarish uchun kamida 30 kun qolgan bo'lishi kerak edi. 10 kun — «7–29 kun» qatoriga tushadi: 50%.":
        'Для полного возврата должно было оставаться не меньше 30 дней. 10 дней попадают в строку «7–29 дней»: 50%.',
    "500 000 so'm — yarmi":
        '500 000 сум — половину',
    "To'g'ri: 10 kun «7–29 kun» qatoriga tushadi — 50%. Qolgan 500 000 so'm salonda qoladi.":
        'Верно: 10 дней попадают в строку «7–29 дней» — 50%. Остальные 500 000 сум остаются в салоне.',
    "Hech narsa qaytmasligi uchun 7 kundan kam qolgan bo'lishi kerak. 10 kun — 50%.":
        'Чтобы не вернулось ничего, должно было остаться меньше 7 дней. 10 дней — 50%.',
    "Jarimani kuniga {som(SUMMA)} qilib yoqdingiz. Bir hafta o'tib, libos 2 kun kech qaytdi. Qaytarishda nima bo'ladi?":
        'Вы включили штраф {som(SUMMA)} в день. Через неделю платье вернули на 2 дня позже. Что будет при возврате?',
    "Tizim {som(2 * SUMMA)} jarimani o'zi hisoblaydi":
        'Система сама посчитает штраф {som(2 * SUMMA)}',
    "To'g'ri: kechikkan kun × kunlik summa — 2 × {som(SUMMA)}. Sotuvchi hisoblab o'tirmaydi.":
        'Верно: дни просрочки × сумма в день — 2 × {som(SUMMA)}. Продавцу считать не нужно.',
    "Sotuvchi summani o'zi o'ylab kiritadi":
        'Продавец сам придумает и введёт сумму',
    "Kiritmaydi: tizim kechikkan kunlarni o'zi sanaydi — 2 × {som(SUMMA)}.":
        'Не введёт: система сама считает дни просрочки — 2 × {som(SUMMA)}.',
    'Hech narsa — jarima faqat yangi zakazlarga tegishli':
        'Ничего — штраф касается только новых заказов',
    'Jarima qaytarish paytidagi sozlamaga qarab hisoblanadi: libos 2 kun kechikdi — jarima chiqadi.':
        'Штраф считается по настройке на момент возврата: платье опоздало на 2 дня — штраф будет.',
    "Bugun avans qaytarish qoidasini qattiqroq qildingiz. Kecha rasmiylashtirilgan zakaz ertaga bekor bo'lsa, unga qaysi qoida qo'llanadi?":
        'Сегодня вы ужесточили правило возврата аванса. Если заказ, оформленный вчера, отменят завтра, какое правило к нему применится?',
    "Yangi qoida — sozlama hamma zakazga birdan ta'sir qiladi":
        'Новое — настройка действует на все заказы сразу',
    "Yo'q: mijoz eski qoida yozilgan shartnomaga imzo qo'ygan. Zakazga yaratilgan kundagi qoida qo'llanadi.":
        'Нет: клиент подписал договор, где записано старое правило. К заказу применяется правило на день его создания.',
    'Eski qoida — zakaz yaratilgan kundagi':
        'Старое — на день создания заказа',
    "To'g'ri: qoida zakaz bilan birga saqlanadi va imzolangan shartnomaga mos qoladi. Yangi qoida — faqat yangi zakazlarga.":
        'Верно: правило сохраняется вместе с заказом и остаётся таким, как в подписанном договоре. Новое правило — только для новых заказов.',
    "Har safar o'zim qo'lda hal qilaman":
        'Каждый раз буду решать вручную',
    "Shart emas: tizim zakaz yaratilgan kundagi qoidani o'zi qo'llaydi.":
        'Не нужно: система сама применяет правило на день создания заказа.',
    'Liboslar tez-tez kech qaytyapti va keyingi mijozga ulgurmayapti. Kechikish jarimasini yoqing: kuniga {som(SUMMA)}.':
        'Платья часто возвращают с опозданием, и они не успевают к следующему клиенту. Включите штраф за просрочку: {som(SUMMA)} в день.',
    'Sozlama · Avans qaytarish (standart qoida)':
        'Настройки · Возврат аванса (стандартное правило)',
    "Olib ketishgacha 30 kun va undan ko'p qolgan — avansning 100% qaytadi\n7–29 kun qolgan — 50%\n7 kundan kam qolgan — 0% (avans salonda qoladi)":
        'До выдачи осталось 30 дней и больше — возвращается 100% аванса\nОсталось 7–29 дней — 50%\nОсталось меньше 7 дней — 0% (аванс остаётся в салоне)',
    'Kechikish jarimasi yoqildi va saqlandi.':
        'Штраф за просрочку включён и сохранён.',
    "Kechikish jarimasi hali o'chiq. Almashtirgichni yoqib, pastdagi «Saqlash» ni bosing.":
        'Штраф за просрочку ещё выключен. Включите переключатель и нажмите «Сохранить» внизу.',
    'Kunlik summa — {som(SUMMA)}.':
        'Сумма в день — {som(SUMMA)}.',
    'Kunlik summa hozir {som(s.kechikish_kunlik_summa)}. {som(SUMMA)} qilib, «Saqlash» ni bosing.':
        'Сумма в день сейчас {som(s.kechikish_kunlik_summa)}. Сделайте {som(SUMMA)} и нажмите «Сохранить».',
    "Menyuda «Sozlama» ni oching va «Kechikish jarimasi» bo'limiga kiring.":
        'Откройте в меню «Настройки» и перейдите в раздел «Штраф за просрочку».',
    '«Kunlik summa» ga {SUMMA} yozing va pastdagi «Saqlash» ni bosing.':
        'Впишите в «Сумма в день» {SUMMA} и нажмите «Сохранить» внизу.',
    "Avans qaytarish qoidasini o'qib, uchta savolga javob bering.":
        'Прочитайте правило возврата аванса и ответьте на три вопроса.',
    "Jarima hozir o'chiq. Sarlavha yonidagi almashtirgichni yoqing.":
        'Штраф сейчас выключен. Включите переключатель рядом с заголовком.',
    '«Kunlik summa» ga yozing: {SUMMA}. Bu — libos kechikkan har kun uchun.':
        'Впишите в «Сумма в день»: {SUMMA}. Это за каждый день просрочки платья.',
    "Jarima = kechikkan kun × kunlik summa. Tizim uni qaytarish paytida o'zi hisoblaydi; jarima yoqilgandan keyin kech qaytgan har bir libosga qo'llanadi.":
        'Штраф = дни просрочки × сумма в день. Система сама считает его при возврате; после включения штраф применяется к каждому платью, возвращённому с опозданием.',
    'Avans qaytarish qoidasi — jadval: olib ketishga necha kun qolganda bekor qilinsa, avansning necha foizi qaytadi. Kerakli qator kunlar soniga qarab topiladi.':
        'Правило возврата аванса — таблица: если отменить за столько-то дней до выдачи, возвращается такой-то процент аванса. Нужная строка находится по числу дней.',
    "Qaytarish qoidasi zakaz bilan birga saqlanadi: qoidani o'zgartirsangiz, eski zakazlar yaratilgan kundagi qoidasi bilan qoladi.":
        'Правило возврата сохраняется вместе с заказом: если правило изменить, старые заказы остаются с правилом на день их создания.',
    'Kechikish jarimasi va avans qaytarish':
        'Штраф за просрочку и возврат аванса',
    'Sozlama → Zakaz qoidalari':
        'Настройки → Правила заказов',
    "Ikki noxush vaziyat bor: mijoz libosni kech qaytaradi yoki zakazni bekor qiladi. Ikkalasida ham «qancha pul» degan savolga sotuvchi emas, oldindan yozilgan qoida javob berishi kerak — shunda tortishuv bo'lmaydi.":
        'Есть две неприятные ситуации: клиент возвращает платье с опозданием или отменяет заказ. В обеих на вопрос «сколько денег» должен отвечать не продавец, а заранее записанное правило — тогда не будет споров.',
    'Kechikish jarimasini sozlay olasiz va bekor qilingan zakazda avans qancha qaytishini ayta olasiz.':
        'Вы сможете настроить штраф за просрочку и сказать, сколько аванса вернётся при отмене заказа.',
    "Jarima yoqildi: libos kech qaytsa, tizim kechikkan kun × {som(SUMMA)} ni qaytarish paytida o'zi hisoblaydi va bu shartnomaga ham band bo'lib yoziladi. Avans qaytarish qoidasi yonidagi «Avans qaytarish» bo'limida: kunlar va foizlarni o'zingizga moslaysiz. Har ikki qoida mijoz imzolaydigan shartnomada chiqadi, qaytarish qoidasi esa zakaz yaratilgan kuni qanday bo'lsa, o'sha zakaz uchun shunday qoladi.":
        'Штраф включён: если платье вернут с опозданием, система при возврате сама посчитает дни просрочки × {som(SUMMA)}, и это же будет записано пунктом в договоре. Правило возврата аванса — в соседнем разделе «Возврат аванса»: дни и проценты настраиваете под себя. Оба правила попадают в договор, который подписывает клиент, а правило возврата для заказа остаётся таким, каким было в день его создания.',
    'Jarima «Sozlama → Kechikish jarimasi» da: avval almashtirgich yoqiladi, keyin summa yoziladi.':
        'Штраф — в «Настройки → Штраф за просрочку»: сначала включается переключатель, потом пишется сумма.',
}
