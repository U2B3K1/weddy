"""notify/bot_pul.py — ruscha tarjima (apps/tenants/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    '✍️ Olgan naqd summangizni shu xabarga javob qilib yozing.':
        '✍️ Ответьте на это сообщение суммой наличных, которую вы забрали.',
    '💰 Pulni olish':
        '💰 Забрать деньги',
    "✅ {som(h['eski'])} oldim":
        "✅ Забрал(а) {som(h['eski'])}",
    "➕ Bugungisi bilan {som(h['jami'])} oldim":
        "➕ Вместе с сегодняшними: {som(h['jami'])}",
    'Bekor':
        'Отмена',
    'Kassada hali smena ochilmagan.':
        'В кассе ещё не открывали смену.',
    'Bekor qilindi.':
        'Отменено.',
    'Pul olinmadi: bekor qilindi.':
        'Деньги не забраны: отменено.',
    '✅ Olindi: {som(o.summa)}. Yangi hisob boshlandi.':
        '✅ Забрано: {som(o.summa)}. Начался новый расчёт.',
    "Kassada qoldi: {som(h['jami'])}.":
        "Осталось в кассе: {som(h['jami'])}.",
    'Olindi.':
        'Забрано.',
    "So'rov topilmadi. «💰 Pulni olish» ni qaytadan bosing.":
        'Запрос не найден. Нажмите «💰 Забрать деньги» ещё раз.',
    "⚠️ Kassa hisobi o'zgardi. Yangi hisob:\n":
        '⚠️ Расчёт кассы изменился. Новый расчёт:\n',
    "Son tushunilmadi. So'rovga yana javob qilib yozing. Masalan: 1500000":
        'Число не распознано. Ответьте на запрос ещё раз. Например: 1500000',
    "Kassada hisob bo'yicha {som(h['jami'])} bor. 1 so'mdan shu summagacha yozing.":
        "По учёту в кассе {som(h['jami'])}. Напишите сумму от 1 сума до этой.",
    'Olinadi: {som(summa)}.':
        'Будет забрано: {som(summa)}.',
    'Shundan ochiq smenaning bugungi pulidan: {som(summa - eski)}.':
        'Из них из сегодняшних денег открытой смены: {som(summa - eski)}.',
    "Hisobda {som(qoldi)} qoladi va keyingi olishga o'tadi.":
        'По учёту останется {som(qoldi)} и перейдёт в следующий расчёт.',
    "Pul kam chiqqan bo'lsa ham shu summani tasdiqlang: yetmagani xodim kassani sanaganda farq bo'lib chiqadi.":
        'Если денег не хватило, всё равно подтвердите эту сумму: недостача покажется разницей, когда сотрудник пересчитает кассу.',
    '✅ {som(summa)} oldim':
        '✅ Забрал(а) {som(summa)}',
}
