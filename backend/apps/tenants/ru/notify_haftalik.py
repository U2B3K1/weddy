"""notify/haftalik.py — ruscha tarjima (apps/tenants/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    'oldingi haftadan {abs(farq)}% {yonalish} ({som(oldingi)})':
        'на {abs(farq)}% {yonalish}, чем на прошлой неделе ({som(oldingi)})',
    'oldingi hafta bilan teng ({som(oldingi)})':
        'столько же, сколько на прошлой неделе ({som(oldingi)})',
    "oldingi haftada tushum bo'lmagan":
        'на прошлой неделе выручки не было',
    '📈 Haftalik xulosa · {dan:%d.%m}–{gacha:%d.%m.%Y}':
        '📈 Итоги недели · {dan:%d.%m}–{gacha:%d.%m.%Y}',
    'Tushum: {som(tushum)} — {solishtirish}':
        'Выручка: {som(tushum)} — {solishtirish}',
    'Mijozlarga qaytarilgan pul: {som(qaytarilgan)}':
        'Возвращено клиентам: {som(qaytarilgan)}',
    'Qaytarilgani ayirilganda: {som(tushum - qaytarilgan)}':
        'За вычетом возвратов: {som(tushum - qaytarilgan)}',
    'Yangi zakazlar: {yangi}':
        'Новые заказы: {yangi}',
    'Olib ketilgan liboslar: {hafta_poz.count()}':
        'Выдано платьев: {hafta_poz.count()}',
    "Eng ko'p ijaraga ketgan:":
        'Чаще всего брали в аренду:',
    "{i}. {q['libos__nomi']} ({q['libos__artikul']}) — {q['n']} marta":
        "{i}. {q['libos__nomi']} ({q['libos__artikul']}) — {q['n']} раз(а)",
    '{BOSH_KUN} kundan beri zakazsiz: {bosh_soni} ta libos':
        'Без заказов уже {BOSH_KUN} дн.: {bosh_soni} шт. платьев',
    '{nomlar} va yana {bosh_soni - BOSH_ROYXAT} ta':
        '{nomlar} и ещё {bosh_soni - BOSH_ROYXAT} шт.',
    "ko'p":
        'больше',
    'kam':
        'меньше',
}
