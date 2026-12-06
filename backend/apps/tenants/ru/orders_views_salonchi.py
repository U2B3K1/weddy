"""orders/views_salonchi.py — ruscha tarjima (apps/tenants/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "Instagram: foydalanuvchi nomi yoki instagram.com havolasi bo'lishi kerak.":
        'Instagram: укажите имя пользователя или ссылку instagram.com.',
    "«{x.ism}» salonchi bazada allaqachon bor{' (telefon bir xil)' if x.telefon else ''}.":
        "Партнёр «{x.ism}» уже есть в базе{' (telefon bir xil)' if x.telefon else ''}.",
    ' (telefon bir xil)':
        ' (тот же телефон)',
    "Salonchi statistikasi faqat rahbarga ko'rinadi.":
        'Статистика партнёров видна только руководителю.',
}
