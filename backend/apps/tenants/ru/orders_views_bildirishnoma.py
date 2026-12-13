"""orders/views_bildirishnoma.py — ruscha tarjima (apps/tenants/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    '{kim} — {nima} tasdiqlandi{miqdor}':
        '{kim} — {nima}: одобрено{miqdor}',
    '{kim} — {nima} rad etildi{sabab}':
        '{kim} — {nima}: отклонено{sabab}',
    "{kim}{_som(t.summa)} o'tkazma kelmadi: pulni mijozdan qayta oling":
        '{kim}{_som(t.summa)}: перевод не пришёл — получите деньги с клиента заново',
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
    "{kim} — {nima} rad etildi{f': «{c.rahbar_izohi}»' if c.rahbar_izohi else ''}":
        "{kim} — {nima}: отклонено{f': «{c.rahbar_izohi}»' if c.rahbar_izohi else ''}",
}
