"""orders/views_royxat.py — ruscha tarjima (apps/tenants/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "Ertaga libosni olib ketadi, lekin chegirma hali tasdiqlanmagan — to'lov olinmaydi. Rahbardan qarorni so'rang yoki so'rovni qaytarib oling.":
        'Завтра забирает платье, но скидка ещё не подтверждена — оплата не принимается. Попросите руководителя принять решение или отзовите запрос.',
    'Ertaga libosni olib ketadi, avans hali olinmagan (jami {som(zk.jami)}). Mijozga eslating.':
        'Завтра забирает платье, аванс ещё не получен (итого {som(zk.jami)}). Напомните клиенту.',
    'Ertaga libosni olib ketadi. Qoldiq {som(qoldiq)} — mijozga eslating.':
        'Завтра забирает платье. Остаток {som(qoldiq)} — напомните клиенту.',
    "Ertaga libosni olib ketadi. To'lov to'liq — kelish vaqtini kelishib oling.":
        'Завтра забирает платье. Оплата полная — договоритесь о времени прихода.',
    "Bugun libos qaytarilishi kerak. Mijoz bilan bog'laning.":
        'Сегодня платье должно вернуться. Свяжитесь с клиентом.',
    "Libos {(bugun - zk.qaytarish).days} kun kechikdi. Mijoz bilan bog'laning.":
        'Платье опаздывает на {(bugun - zk.qaytarish).days} дн. Свяжитесь с клиентом.',
    'Bugun soat {mahalliy:%H:%M} da primerka.':
        'Сегодня в {mahalliy:%H:%M} примерка.',
    'Ertaga soat {mahalliy:%H:%M} da primerka. Mijozga eslating.':
        'Завтра в {mahalliy:%H:%M} примерка. Напомните клиенту.',
    "Bron tez orada bekor bo'ladi: chegirma hali tasdiqlanmagan. Rahbardan qarorni so'rang yoki so'rovni qaytarib oling.":
        'Бронь скоро будет отменена: скидка ещё не подтверждена. Попросите руководителя принять решение или отзовите запрос.',
    "Avans kiritilmadi. Mijoz bilan bog'laning yoki bron bekor bo'ladi.":
        'Аванс не внесён. Свяжитесь с клиентом, иначе бронь будет отменена.',
    "Sana noto'g'ri.":
        'Неверная дата.',
    "bugun, hafta, oy yoki yil bo'lishi kerak.":
        'Должно быть: bugun, hafta, oy или yil.',
    "Hujjat turi noto'g'ri.":
        'Неверный тип документа.',
    'Summa 0 dan katta va qoldiqdan oshmasligi kerak.':
        'Сумма должна быть больше 0 и не больше остатка.',
}
