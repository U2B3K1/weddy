"""notify/management/commands/kunlik_hisobot.py — ruscha tarjima (apps/tenants/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    'Filial belgilanmagan':
        'Филиал не указан',
    ", {r['qolgan_kun']} kun qoldi":
        ", осталось {r['qolgan_kun']} дн.",
    ', oyning oxirgi kuni':
        ', последний день месяца',
    "{OY_NOMLARI[r['oy'] - 1].capitalize()} rejasi: {r['foiz']}% ({som(r['kirdi'])[:-5]} / {som(r['reja'])}){qoldi}\n":
        "План на {OY_NOMLARI[r['oy'] - 1].capitalize()}: {r['foiz']}% ({som(r['kirdi'])[:-5]} / {som(r['reja'])}){qoldi}\n",
    'Kunlik hisobot':
        'Ежедневный отчёт',
    'Kassa farqi: {som(farq)}':
        'Разница в кассе: {som(farq)}',
    'Diqqat: smena hali ochiq.':
        'Внимание: смена ещё открыта.',
    'Kassa farqi: smena hali yopilmagan':
        'Разница в кассе: смена ещё не закрыта',
    "Kassa farqi: smena o'zi yopilgan, pul sanalmagan":
        'Разница в кассе: смена закрылась сама, деньги не пересчитаны',
    'Kassa: bugun smena ochilmagan':
        'Касса: сегодня смена не открывалась',
    'Kassa: shu kuni smena ochilmagan':
        'Касса: в этот день смена не открывалась',
    'Tushum: {som(tushum)}':
        'Выручка: {som(tushum)}',
    "Mijozlarga qaytarilgan pul: {som(r['qaytarilgan_pul'])}":
        "Возвращено клиентам: {som(r['qaytarilgan_pul'])}",
    "Qaytarilgani ayirilganda: {som(tushum - r['qaytarilgan_pul'])}":
        "За вычетом возвратов: {som(tushum - r['qaytarilgan_pul'])}",
    'Yangi zakazlar: {yangi}':
        'Новые заказы: {yangi}',
    'Shundan naqdsiz: {naqdsiz}\n':
        'Из них безналичные: {naqdsiz}\n',
    'Berilgan liboslar: {berilgan}':
        'Выдано платьев: {berilgan}',
    'Qaytarilgan: {qaytgan}':
        'Возвращено: {qaytgan}',
    "Bekor qilingan zakazlar: {r['bekor']}":
        "Отменённые заказы: {r['bekor']}",
    'Yanvar':
        'январь',
    'Fevral':
        'февраль',
    'Mart':
        'март',
    'Aprel':
        'апрель',
    'May':
        'май',
    'Iyun':
        'июнь',
    'Iyul':
        'июль',
    'Avgust':
        'август',
    'Sentabr':
        'сентябрь',
    'Oktabr':
        'октябрь',
    'Noyabr':
        'ноябрь',
    'Dekabr':
        'декабрь',
}
