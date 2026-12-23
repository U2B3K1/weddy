"""orders/xizmatlar.py, views_xizmat.py, tarix_matni.py va finance/statistika.py (salonchi xizmatlari) — ruscha tarjima.
Kalit — o'zbekcha satr (apps/tenants/tarjima.py). Salonchi — «Партнёр» (loyihadagi umumiy atama)."""

RU = {
    '{nomi}: butun son kiriting.':
        '{nomi}: введите целое число.',
    "{nomi}: 0 dan {MAKS_NARX:,} gacha bo'lishi kerak.":
        '{nomi}: должно быть от 0 до {MAKS_NARX:,}.',
    "Xizmat narxini faqat rahbar o'zgartiradi.":
        'Цену услуги меняет только руководитель.',
    'Xizmat turi topilmadi.':
        'Вид услуги не найден.',
    'Xizmat nomini kiriting.':
        'Введите название услуги.',
    '«{nomi}» xizmati allaqachon bor.':
        'Услуга «{nomi}» уже есть.',
    "«{turi.nomi}» xizmati hozir o'chirilgan.":
        'Услуга «{turi.nomi}» сейчас отключена.',
    'Xizmat narxi':
        'Цена услуги',
    "Xizmat narxini o'zgartirish faqat rahbarga mumkin (katalogda {standart:,} so'm).":
        'Менять цену услуги может только руководитель (в каталоге {standart:,} сум).',
    'jami {eski}':
        'итого {eski}',
    '{q.nomi}: {q.narx} (jami {zakaz.jami})':
        '{q.nomi}: {q.narx} (итого {zakaz.jami})',
    "Bu xizmat zakazda yo'q.":
        'Этой услуги нет в заказе.',
    '{q.nomi}: {eski_narx} (jami {eski_jami})':
        '{q.nomi}: {eski_narx} (итого {eski_jami})',
    '{q.narx} (jami {zakaz.jami})':
        '{q.narx} (итого {zakaz.jami})',
    '{nomi}: {narx} (jami {eski_jami})':
        '{nomi}: {narx} (итого {eski_jami})',
    "Salonchi xizmati qo'shildi":
        'Услуга партнёра добавлена',
    "Xizmat narxi o'zgardi":
        'Цена услуги изменена',
    "Xizmat salonchisi o'zgardi":
        'Партнёр услуги изменён',
    'Salonchi xizmati olib tashlandi':
        'Услуга партнёра убрана',
    'Salonchi belgilanmagan':
        'Партнёр не указан',
    'Ha':
        'Да',
    "Yo'q":
        'Нет',
    'Salonchi xizmatlari':
        'Услуги партнёров',
    "Xizmat ko'rsatilgan zakazlar — libos shu davrda qaytarib olingan. «Tannarx» — salonchiga hisoblangan haq (pul hozircha berilmaydi), «Salon ulushi» — narx bilan tannarx farqi. «To'langan» — zakaz to'liq to'langanmi.":
        'Заказы, где услуга оказана: платье возвращено в этом периоде. «Себестоимость» — плата, начисленная партнёру (выплат пока нет), «Доля салона» — разница цены и себестоимости. «Оплачено» — заказ оплачен полностью.',
    'Xizmat':
        'Услуга',
    'Salon ulushi':
        'Доля салона',
}
