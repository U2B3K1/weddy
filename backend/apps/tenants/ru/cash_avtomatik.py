"""cash/avtomatik.py — ruscha tarjima (apps/tenants/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "smena o'zi yopilganda yakunlandi":
        'завершено при автоматическом закрытии смены',
    'smena {smena.sana}':
        'смена {smena.sana}',
    'hisobda {smena.hisobdagi_qoldiq}':
        'по учёту {smena.hisobdagi_qoldiq}',
    "🔒 Smena {smena.sana:%d.%m.%Y}{joy} o'zi yopildi: xodim yopmagan, pul sanalmagan.":
        '🔒 Смена {smena.sana:%d.%m.%Y}{joy} закрылась сама: сотрудник её не закрыл, деньги не пересчитаны.',
    "Kassada qolgan: {', '.join(ismlar)}.":
        "В кассе оставались: {', '.join(ismlar)}.",
    "Hisobda {som(smena.hisobdagi_qoldiq)} bo'lishi kerak.":
        'По учёту должно быть {som(smena.hisobdagi_qoldiq)}.',
    "Keyingi smenani ochgan xodim seyfni sanaydi — farq bo'lsa, xabar beramiz.":
        'Сотрудник, который откроет следующую смену, пересчитает сейф — если будет разница, мы сообщим.',
    'Terminal hisoboti kiritilmagan (tizimda {som(terminal)}).':
        'Отчёт терминала не введён (в системе {som(terminal)}).',
    '{kutgan_soni} ta pul topshirish tasdiqlanmagan edi.':
        'Неподтверждённых передач денег было: {kutgan_soni}.',
    '{smena.zalog_tekshirilmagan} ta hujjat/tillo garov tekshirilmadi.':
        'Не проверено залогов (документы/золото): {smena.zalog_tekshirilmagan}.',
}
