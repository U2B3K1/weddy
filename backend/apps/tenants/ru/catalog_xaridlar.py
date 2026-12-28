"""catalog/xaridlar.py — ruscha tarjima (apps/tenants/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    'Xaridni faqat rahbar kiritadi.':
        'Закупку вносит только руководитель.',
    "Xarid sanasi kelajakda bo'lishi mumkin emas.":
        'Дата закупки не может быть в будущем.',
    "Xarid sanasi bir yildan eski bo'lishi mumkin emas.":
        'Дата закупки не может быть старше одного года.',
    'Bu oy yopilgan: boshqa sana tanlang.':
        'Этот месяц закрыт: выберите другую дату.',
    'Xarid nomini yozing (masalan, «Nodira salonining liboslari»).':
        'Напишите название закупки (например, «Платья салона Нодиры»).',
    'Libos tanlanmagan.':
        'Платья не выбраны.',
    "Bir xaridda ko'pi bilan {OMMAVIY_MAKS} ta libos.":
        'В одной закупке не более {OMMAVIY_MAKS} платьев.',
    'Xarid summasini kiriting.':
        'Введите сумму закупки.',
    "Ba'zi liboslar topilmadi. Sahifani yangilang.":
        'Некоторые платья не найдены. Обновите страницу.',
    "{l.artikul} «{l.toplam.korinadigan_nom()}» xaridiga kirgan — eski xarid o'zgartirilmaydi. Uni belgidan olib tashlang.":
        '{l.artikul} уже входит в закупку «{l.toplam.korinadigan_nom()}» — старая закупка не меняется. Снимите с него отметку.',
    '{l.artikul} boshqa yetkazib beruvchidan olingan, tannarxi uning qarziga yozilgan — bu xaridga kiritilmaydi. Uni belgidan olib tashlang.':
        '{l.artikul} куплено у другого поставщика, себестоимость записана в его долг — в эту закупку не включается. Снимите с него отметку.',
    '«{nomi}» xaridi ({len(qs)} ta libos)':
        'закупка «{nomi}» (платьев: {len(qs)})',
    "{len(qs)} ta libos, {jami_summa} so'm":
        'платьев: {len(qs)}, {jami_summa} сум',
    ", {yetkazib_beruvchi.nomi}, to'landi {tolangan}":
        ', {yetkazib_beruvchi.nomi}, оплачено {tolangan}',
    "Xarid nomi bo'sh bo'lmasin.":
        'Название закупки не должно быть пустым.',
    'xarid #{toplam.id}':
        'закупка #{toplam.id}',
    "Bu to'plamda xarid summasi yo'q — har libos tannarxi alohida kiritilgan.":
        'В этом комплекте нет суммы закупки — себестоимость каждого платья введена отдельно.',
    'Xaridda libos qolmagan.':
        'В закупке не осталось платьев.',
    '{len(qs)} ta libos':
        'платьев: {len(qs)}',
    'Bu oy yopilgan: avval oyni oching.':
        'Этот месяц закрыт: сначала откройте месяц.',
}
