"""bookings/views.py — ruscha tarjima (apps/tenants/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "Sana YYYY-OY-KUN ko'rinishida bo'lishi kerak.":
        'Дата должна быть в формате ГГГГ-ММ-ДД.',
    "Qaytarish sanasi olib ketishdan oldin bo'lishi mumkin emas.":
        'Дата возврата не может быть раньше даты выдачи.',
    'Topilmadi.':
        'Неверный период или больше 3 месяцев.',
    "Oraliq noto'g'ri yoki 3 oydan uzun.":
        'Неверный период или длиннее 3 месяцев.',
}
