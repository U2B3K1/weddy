"""catalog/tamir.py — ruscha tarjima (apps/tenants/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "Libos hozir «{libos.get_holat_display()}» holatida, ta'mirga berib bo'lmaydi.":
        'Платье сейчас в состоянии «{libos.get_holat_display()}», отдать в ремонт нельзя.',
    'Libos hozir mijozda.':
        'Платье сейчас у клиента.',
    "Kelajakdagi sanani kiritib bo'lmaydi.":
        'Нельзя указать будущую дату.',
    "Bu libosda tugallanmagan ta'mir bor.":
        'У этого платья есть незавершённый ремонт.',
    "Tugash sanasi boshlanishdan oldin yoki kelajakda bo'lishi mumkin emas.":
        'Дата окончания не может быть раньше начала или в будущем.',
    '{yozuv.ish_turi}, {yozuv.kunlar()} kun, narx {narx}':
        '{yozuv.ish_turi}, {yozuv.kunlar()} дн., цена {narx}',
}
