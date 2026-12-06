"""cash/tekshiruv.py — ruscha tarjima (apps/tenants/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "qarz {akt.qarz:,} to'langanda":
        'при оплате долга {akt.qarz:,}',
    "{', '.join(nomlar) or 'libos'} qaytarilganda":
        "при возврате: {', '.join(nomlar) or 'libos'}",
    'Garovlarni ochiq smenadagi sotuvchi tekshiradi.':
        'Залоги проверяет продавец открытой смены.',
    'Bu garov salonda saqlanmayapti.':
        'Этот залог не хранится в салоне.',
    "Garov joyida bo'lmasa izoh majburiy.":
        'Если залога нет на месте, комментарий обязателен.',
    'Garov joyida emas: {zalog.yorliq} ({zalog.get_turi_display()}), zakaz #{zalog.zakaz.raqam}.\nBelgiladi: {xodim.ism}. Izoh: {izoh.strip()}':
        'Залог не на месте: {zalog.yorliq} ({zalog.get_turi_display()}), заказ #{zalog.zakaz.raqam}.\nОтметил(а): {xodim.ism}. Комментарий: {izoh.strip()}',
    "Yopilgan smenani faqat rahbar o'zgartiradi.":
        'Закрытую смену изменяет только руководитель.',
    'Smena hali ochiq: u odatdagi tartibda yopiladi.':
        'Смена ещё открыта: она закрывается в обычном порядке.',
    'fakt {smena.fakt_qoldiq}, farq {smena.farq}':
        'факт {smena.fakt_qoldiq}, разница {smena.farq}',
    "Qoldiq manfiy bo'lishi mumkin emas.":
        'Остаток не может быть отрицательным.',
    'smena {smena.sana:%d.%m.%Y}':
        'смена {smena.sana:%d.%m.%Y}',
    'Smena {smena.sana:%d.%m.%Y} yopildi, lekin {smena.zalog_tekshirilmagan} ta hujjat/tillo garov tekshirilmadi.':
        'Смена {smena.sana:%d.%m.%Y} закрыта, но не проверено залогов (документ/золото): {smena.zalog_tekshirilmagan}.',
}
