"""catalog/rasm.py — ruscha tarjima (apps/tenants/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    'Rasm {settings.RASM_MAKS_BAYT // 1024 // 1024} MB dan katta.':
        'Фото больше {settings.RASM_MAKS_BAYT // 1024 // 1024} МБ.',
    'Rasm piksel soni juda katta.':
        'У фото слишком много пикселей.',
    'Fayl rasm emas yoki buzilgan.':
        'Файл не является изображением или повреждён.',
    'Faqat JPEG, PNG yoki WebP rasm qabul qilinadi.':
        'Принимаются только изображения JPEG, PNG или WebP.',
    "Bitta libosga {settings.LIBOS_MAKS_RASM} tadan ortiq rasm qo'shib bo'lmaydi.":
        'К одному платью нельзя добавить больше {settings.LIBOS_MAKS_RASM} фото.',
}
