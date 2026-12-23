"""orders/views_royxat.py — ruscha tarjima (apps/tenants/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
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
    "Avans kiritilmadi. Mijoz bilan bog'laning yoki bron bekor bo'ladi.":
        'Аванс не внесён. Свяжитесь с клиентом, иначе бронь будет отменена.',
    "bugun, hafta, oy yoki yil bo'lishi kerak.":
        'Должно быть: bugun, hafta, oy или yil.',
    "Hujjat turi noto'g'ri.":
        'Неверный тип документа.',
    'Summa 0 dan katta va qoldiqdan oshmasligi kerak.':
        'Сумма должна быть больше 0 и не больше остатка.',
    "Sana noto'g'ri.":
        'Неверная дата.',
}
