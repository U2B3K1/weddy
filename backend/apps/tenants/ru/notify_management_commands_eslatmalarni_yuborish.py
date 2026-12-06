"""notify/management/commands/eslatmalarni_yuborish.py — ruscha tarjima (apps/tenants/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "Zakaz #{e['raqam']} · {e['mijoz'] or 'mijoz'} ({e['telefon']})\n{e['matn']}":
        "Заказ #{e['raqam']} · {e['mijoz'] or 'mijoz'} ({e['telefon']})\n{e['matn']}",
    "✅ Bog'landim":
        '✅ Связался',
    "⏰ Zakaz #{p.zakaz.raqam} · {p.zakaz.mijoz.fio or 'mijoz'} ({p.zakaz.mijoz.telefon})\nSoat {vaqt:%H:%M} da primerka — bir soatdan kam qoldi.":
        "⏰ Заказ #{p.zakaz.raqam} · {p.zakaz.mijoz.fio or 'mijoz'} ({p.zakaz.mijoz.telefon})\nПримерка в {vaqt:%H:%M} — осталось меньше часа.",
    'mijoz':
        'клиент',
}
