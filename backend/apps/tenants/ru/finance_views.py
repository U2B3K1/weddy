"""finance/views.py — ruscha tarjima (apps/tenants/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    'Xarajat topilmadi.':
        'Расход не найден.',
    "«tasdiq» yoki «rad» bo'lishi kerak.":
        'Должно быть «tasdiq» или «rad».',
    "YYYY-OY ko'rinishida bo'lishi kerak.":
        'Должно быть в формате ГГГГ-ММ.',
    "Davr noto'g'ri yoki 1 yildan uzun.":
        'Неверный период или больше 1 года.',
    "Noto'g'ri qiymat.":
        'Неверное значение.',
    "Quyidagilardan biri: {', '.join(reports.PNL_QATORLARI)}.":
        "Одно из: {', '.join(reports.PNL_QATORLARI)}.",
    "YYYY-OY-KUN ko'rinishida bo'lishi kerak.":
        'Должно быть в формате ГГГГ-ММ-ДД.',
    "Bunday hisobot yo'q.":
        'Такого отчёта нет.',
    'Bunday modda bor.':
        'Такая статья уже есть.',
    'Modda topilmadi.':
        'Статья не найдена.',
    "Nom bo'sh bo'lmasin.":
        'Название не должно быть пустым.',
}
