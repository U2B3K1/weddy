"""cash/nazorat.py — ruscha tarjima (apps/tenants/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    '✅ {som(t.summa)} qabul qildim':
        '✅ Принял(а) {som(t.summa)}',
    '✏️ Boshqa summa':
        '✏️ Другая сумма',
    '⏰ Eslatma: {t.kimdan.ism} sizga {som(t.summa)} topshirgan — hali tasdiqlamadingiz. Sanab, tasdiqlang.':
        '⏰ Напоминание: {t.kimdan.ism} передал(а) вам {som(t.summa)} — вы ещё не подтвердили. Пересчитайте и подтвердите.',
    '{t.kimdan.ism} {som(t.summa)}ni {t.kimga.ism}ga topshirgan, lekin {t.kimga.ism} 15 daqiqadan beri tasdiqlamayapti.':
        '{t.kimdan.ism} передал(а) {som(t.summa)} сотруднику {t.kimga.ism}, но {t.kimga.ism} не подтверждает уже 15 минут.',
    ' (zakaz #{t.zakaz.raqam})':
        ' (заказ #{t.zakaz.raqam})',
    '⏰ Eslatma: {t.get_usul_display()} {som(t.summa)}{z}, qabul qildi {t.xodim.ism} — hisobingizga keldimi? Hali tasdiqlanmagan.':
        '⏰ Напоминание: {t.get_usul_display()} {som(t.summa)}{z}, принял(а) {t.xodim.ism} — поступило на ваш счёт? Ещё не подтверждено.',
    '{kun} kun kechikmoqda':
        'просрочка {kun} дн.',
    'bugun qaytarilishi kerak edi':
        'должно было вернуться сегодня',
    'kecha qaytarilishi kerak edi':
        'должно было вернуться вчера',
    "⏰ Zakaz #{z.raqam} · {z.mijoz.fio or 'mijoz'} ({z.mijoz.telefon}): {liboslar} — {holat}, lekin «Qaytarildi» deb qabul qilinmagan.\nLibos qaytgan bo'lsa — tizimda qabul qiling; qaytmagan bo'lsa — mijoz bilan bog'laning.":
        "⏰ Заказ #{z.raqam} · {z.mijoz.fio or 'mijoz'} ({z.mijoz.telefon}): {liboslar} — {holat}, но возврат не отмечен в системе.\nЕсли платье вернули — примите его в системе; если нет — свяжитесь с клиентом.",
    "⏰ Zakaz #{z.raqam} · {z.mijoz.fio or 'mijoz'} ({z.mijoz.telefon}): {liboslar} {holat}, lekin «Qaytarildi» deb qabul qilinmagan.\nLibos qaytgan bo'lsa — tizimda qabul qiling; qaytmagan bo'lsa — mijoz bilan bog'laning.":
        "⏰ Заказ #{z.raqam} · {z.mijoz.fio or 'mijoz'} ({z.mijoz.telefon}): {liboslar} — {holat}, но возврат не отмечен в системе.\nЕсли платье вернули — примите его в системе; если нет — свяжитесь с клиентом.",
    "⏰ Zakaz #{z.raqam} · {z.mijoz.fio or 'mijoz'} ({z.mijoz.telefon}): {liboslar} {'bugun qaytarilishi kerak edi' if not kun else f'{kun} kun kechikmoqda'}, lekin «Qaytarildi» deb qabul qilinmagan.\nLibos qaytgan bo'lsa — tizimda qabul qiling; qaytmagan bo'lsa — mijoz bilan bog'laning.":
        "⏰ Заказ #{z.raqam} · {z.mijoz.fio or 'mijoz'} ({z.mijoz.telefon}): {liboslar} — {'bugun qaytarilishi kerak edi' if not kun else f'{kun} kun kechikmoqda'}, но возврат не отмечен в системе.\nЕсли платье вернули — примите его в системе; если нет — свяжитесь с клиентом.",
}
