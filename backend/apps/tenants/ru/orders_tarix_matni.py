"""orders/tarix_matni.py — ruscha tarjima (apps/tenants/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "O'zi bekor bo'ldi":
        'Отменён автоматически',
    "Chegirma so'raldi":
        'Запрошена скидка',
    'Libos berildi':
        'Платье выдано',
    'Libos qaytarildi':
        'Платье возвращено',
    "Qarz to'landi":
        'Долг оплачен',
    "O'tkazma kelmadi":
        'Перевод не пришёл',
    'Aksessuar donasi almashtirildi':
        'Заменена единица аксессуара',
    'ertaga olib ketish':
        'выдача завтра',
    'bugun qaytarish':
        'возврат сегодня',
    'kechikkan qaytarish':
        'просроченный возврат',
    'bugungi primerka':
        'примерка сегодня',
    'ertangi primerka':
        'примерка завтра',
    'bron tugayapti':
        'бронь истекает',
    "{_holat(eski)} edi; to'lov olinmagan":
        'статус был «{_holat(eski)}»; оплаты не было',
    '{_holat(eski)} edi; mijozga qaytarildi {_som(qaytdi)} ({foiz}%), ushlab qolindi {_som(ushlab)}':
        'статус был «{_holat(eski)}»; возвращено клиенту {_som(qaytdi)} ({foiz}%), удержано {_som(ushlab)}',
    '{_holat(eski)} edi':
        'статус был «{_holat(eski)}»',
    "Avans muddatida olinmadi — bron o'zi bekor bo'ldi":
        'Аванс не внесён в срок — бронь отменилась автоматически',
    "{yangi}{f' ({tur} eslatmasi)' if tur else ''}":
        "{yangi}{f' ({tur} eslatmasi)' if tur else ''}",
    ' ({tur} eslatmasi)':
        ' (напоминание: {tur})',
    "{miqdor} so'raldi":
        'запрошено {miqdor}',
    ' (jami {_som(jami)})':
        ' (итого {_som(jami)})',
    ' ({_summalar(eski)} edi)':
        ' (было {_summalar(eski)})',
    '{eski} olib tashlandi':
        '{eski} убран',
    '{_summalar(eski)} hisobdan chiqdi; {_summalar(yangi)}':
        '{_summalar(eski)} списано со счёта; {_summalar(yangi)}',
    'jami {_som(e_jami)} → {_som(y_jami)}':
        'итого {_som(e_jami)} → {_som(y_jami)}',
    "jami o'zgarmadi ({_som(y_jami)})":
        'итого не изменился ({_som(y_jami)})',
}
