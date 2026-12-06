"""cash/chek.py — ruscha tarjima (apps/tenants/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "O'tkazma chekini (bank ilovasidagi skrinshot yoki rasm) biriktiring.":
        'Прикрепите чек перевода (скриншот из банковского приложения или фото).',
    'Chek rasmi {settings.RASM_MAKS_BAYT // 1024 // 1024} MB dan katta.':
        'Фото чека больше {settings.RASM_MAKS_BAYT // 1024 // 1024} МБ.',
    'Chek rasmi piksel soni juda katta.':
        'У фото чека слишком много пикселей.',
    'Chek fayli rasm emas yoki buzilgan.':
        'Файл чека не является изображением или повреждён.',
    'Chek uchun JPEG, PNG yoki WebP rasm yuboring (skrinshot).':
        'Отправьте чек как изображение JPEG, PNG или WebP (скриншот).',
}
