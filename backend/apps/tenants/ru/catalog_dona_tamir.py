"""catalog/dona_tamir.py — ruscha tarjima (apps/tenants/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    'Nima qilinishini yozing.':
        'Напишите, что нужно сделать.',
    "Dona hozir «{dona.get_holat_display()}» holatida, ta'mirga berib bo'lmaydi.":
        'Единица сейчас в состоянии «{dona.get_holat_display()}», отдать в ремонт нельзя.',
    "Bu donada bronlar bor; avval bronlarni boshqa donaga o'tkazing.":
        'У этой единицы есть брони; сначала перенесите их на другую единицу.',
    "Bu donada tugallanmagan ta'mir bor.":
        'У этой единицы есть незавершённый ремонт.',
    'dona {dona.yorliq}':
        'единица {dona.yorliq}',
    "Bu ta'mir allaqachon tugatilgan.":
        'Этот ремонт уже завершён.',
    "Narx manfiy bo'lishi mumkin emas.":
        'Цена не может быть отрицательной.',
    '{yozuv.ish_turi}, narx {narx}':
        '{yozuv.ish_turi}, цена {narx}',
}
