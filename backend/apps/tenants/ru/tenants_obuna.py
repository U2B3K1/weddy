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
    '{oylar} oy, {som(summa)}':
        '{oylar} мес., {som(summa)}',
    '{oylar} oy':
        '{oylar} мес.',
    "🧾 To'lov cheki № {t.id}":
        '🧾 Чек об оплате № {t.id}',
    '✅ {s.nomi}: obuna {t.yangi_obuna:%d.%m.%Y} gacha uzaytirildi ({davr}).':
        '✅ {s.nomi}: подписка продлена до {t.yangi_obuna:%d.%m.%Y} ({davr}).',
    'Qabul qilindi: {timezone.localtime(t.qaror_vaqt):%d.%m.%Y %H:%M}':
        'Принято: {timezone.localtime(t.qaror_vaqt):%d.%m.%Y %H:%M}',
    'Oldingi muddat: {t.eski_obuna:%d.%m.%Y}':
        'Предыдущий срок: {t.eski_obuna:%d.%m.%Y}',
    "⚠️ {t.salon.nomi}: obuna to'lovi tasdiqlanmadi — pul kelgani ko'rinmadi. Platforma egasi bilan bog'laning.":
        '⚠️ {t.salon.nomi}: оплата подписки не подтверждена — поступление денег не видно. Свяжитесь с владельцем платформы.',
    "To'lov topilmadi.":
        'Платёж не найден.',
    "Faqat qabul qilingan to'lov bekor qilinadi.":
        'Отменить можно только принятый платёж.',
    "Faqat salonning oxirgi to'lovi bekor qilinadi.":
        'Отменить можно только последний платёж салона.',
    "Obuna sanasi shu to'lovdan keyin qo'lda o'zgartirilgan — sanani o'zingiz tuzating.":
        'Дата подписки после этого платежа была изменена вручную — исправьте дату сами.',
    "⚠️ {s.nomi}: obuna to'lovi bekor qilindi (xato kiritilgan edi). Muddat: {muddat:%d.%m.%Y}.":
        '⚠️ {s.nomi}: оплата подписки отменена (была внесена ошибочно). Срок: {muddat:%d.%m.%Y}.',
    "⚠️ {s.nomi}: obuna to'lovi bekor qilindi (xato kiritilgan edi).":
        '⚠️ {s.nomi}: оплата подписки отменена (была внесена ошибочно).',
    "Faqat qabul qilingan to'lov summasi o'zgartiriladi.":
        'Изменить можно только сумму принятого платежа.',
}
