"""tenants/obuna.py — ruscha tarjima (apps/tenants/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "Oy soni 1 dan {MAKS_OY} gacha bo'lishi kerak.":
        'Количество месяцев должно быть от 1 до {MAKS_OY}.',
    'Salon topilmadi.':
        'Салон не найден.',
    "To'lov so'rovi topilmadi.":
        'Запрос на оплату не найден.',
    "Bu so'rov bo'yicha qaror qabul qilingan: {t.get_holat_display().lower()}.":
        'По этому запросу уже принято решение: {t.get_holat_display().lower()}.',
    "Summa noto'g'ri.":
        'Неверная сумма.',
    "To'lov topilmadi.":
        'Платёж не найден.',
    "Faqat qabul qilingan to'lov bekor qilinadi.":
        'Отменить можно только принятый платёж.',
    "Faqat salonning oxirgi to'lovi bekor qilinadi.":
        'Отменить можно только последний платёж салона.',
    "Obuna sanasi shu to'lovdan keyin qo'lda o'zgartirilgan — sanani o'zingiz tuzating.":
        'Дата подписки после этого платежа была изменена вручную — исправьте дату сами.',
    "Faqat qabul qilingan to'lov summasi o'zgartiriladi.":
        'Изменить можно только сумму принятого платежа.',
}
