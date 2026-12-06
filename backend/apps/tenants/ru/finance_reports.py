"""finance/reports.py — ruscha tarjima (apps/tenants/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    '{t.get_tur_display()} · zakaz #{z.raqam} · {z.mijoz.fio or z.mijoz.telefon} · {t.get_usul_display()}':
        '{t.get_tur_display()} · заказ #{z.raqam} · {z.mijoz.fio or z.mijoz.telefon} · {t.get_usul_display()}',
    '{t.get_tur_display()} · zakaz #{z.raqam} · {z.mijoz.fio or z.mijoz.telefon} · {t.get_usul_display()} ({timezone.localtime(t.vaqt):%d.%m} olingan)':
        '{t.get_tur_display()} · заказ #{z.raqam} · {z.mijoz.fio or z.mijoz.telefon} · {t.get_usul_display()} (получено {timezone.localtime(t.vaqt):%d.%m})',
    "Sotuvchi bonusi · {b['ism']}":
        "Бонус продавца · {b['ism']}",
}
