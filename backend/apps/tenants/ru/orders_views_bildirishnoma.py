"""orders/views_bildirishnoma.py — ruscha tarjima (apps/tenants/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    '{kim} — chegirma tasdiqlandi: {s}':
        '{kim} — скидка одобрена: {s}',
    '{kim} — promokod tasdiqlandi: {s}':
        '{kim} — промокод одобрен: {s}',
    '{kim} — chegirma tasdiqlandi':
        '{kim} — скидка одобрена',
    '{kim} — promokod tasdiqlandi':
        '{kim} — промокод одобрен',
    '{kim} — chegirma rad etildi: «{izoh}»':
        '{kim} — скидка отклонена: «{izoh}»',
    '{kim} — promokod rad etildi: «{izoh}»':
        '{kim} — промокод отклонён: «{izoh}»',
    '{kim} — chegirma rad etildi':
        '{kim} — скидка отклонена',
    '{kim} — promokod rad etildi':
        '{kim} — промокод отклонён',
    "#{t.zakaz.raqam} {mijoz} — {s} o'tkazma kelmadi: pulni mijozdan qayta oling":
        '#{t.zakaz.raqam} {mijoz} — {s}: перевод не пришёл — получите деньги с клиента заново',
    "{s} o'tkazma kelmadi: pulni mijozdan qayta oling":
        '{s}: перевод не пришёл — получите деньги с клиента заново',
    "Kassadan to'langan xarajatingiz ({x.sana:%d.%m}, {_som(x.summa)}) rad etildi — kamomad hisoblanadi":
        'Ваш расход из кассы ({x.sana:%d.%m}, {_som(x.summa)}) отклонён — считается недостачей',
    "Sizga {_som(t['s'])} topshirildi ({', '.join(kimdan)}) — sanab, qabul qiling":
        "Вам сдано {_som(t['s'])} ({', '.join(kimdan)}) — пересчитайте и примите",
    '{n} ta mijoz bugun libos olib ketadi — qoldiq va garovni oling':
        'Сегодня забирают платье клиентов: {n} — получите остаток и залог',
    '{n} ta zakazning libosi bugun qaytariladi':
        'Сегодня возвращают платья по заказам: {n}',
    "{n} ta kechikkan qaytarish — mijozga qo'ng'iroq qiling":
        'Просроченных возвратов: {n} — позвоните клиентам',
    "Bugun {qongiroq} ta mijozga qo'ng'iroq qilish kerak":
        'Сегодня нужно позвонить клиентам: {qongiroq}',
    "{qarzdor} ta mijozning qarzi bor: to'lanmagan qoldiq, jarima yoki zarar":
        'Клиентов с долгом (остаток, штраф или ущерб): {qarzdor}',
}
