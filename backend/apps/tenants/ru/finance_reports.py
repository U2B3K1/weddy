"""finance/reports.py — ruscha tarjima (apps/tenants/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "Yopilgan oylar bo'yicha tuzatishlar":
        'Корректировки по закрытым месяцам',
    '{t.get_tur_display()} · zakaz #{z.raqam} · {z.mijoz.fio or z.mijoz.telefon} · {t.get_usul_display()}':
        '{t.get_tur_display()} · заказ #{z.raqam} · {z.mijoz.fio or z.mijoz.telefon} · {t.get_usul_display()}',
    '{t.get_tur_display()} · zakaz #{z.raqam} · {z.mijoz.fio or z.mijoz.telefon} · {t.get_usul_display()} ({timezone.localtime(t.vaqt):%d.%m} olingan)':
        '{t.get_tur_display()} · заказ #{z.raqam} · {z.mijoz.fio or z.mijoz.telefon} · {t.get_usul_display()} (получено {timezone.localtime(t.vaqt):%d.%m})',
    '{t.yil}-{t.oy:02d} uchun · {t.sabab}':
        'за {t.yil}-{t.oy:02d} · {t.sabab}',
    "Sotuvchi bonusi · {b['ism']}":
        "Бонус продавца · {b['ism']}",
}
