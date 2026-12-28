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
    '{tur} eslatmasi: {izoh}':
        'Напоминание «{tur}»: {izoh}',
    "{miqdor} so'raldi":
        'запрошено {miqdor}',
    ' (jami {_som(jami)})':
        ' (итого {_som(jami)})',
    ' ({_summalar(eski)} edi)':
        ' (было {_summalar(eski)})',
    '{eski} olib tashlandi':
        '{eski} убран',
    'jami {_som(e_jami)} → {_som(y_jami)}':
        'итого {_som(e_jami)} → {_som(y_jami)}',
    "jami o'zgarmadi ({_som(y_jami)})":
        'итого не изменился ({_som(y_jami)})',
    # (730) bo'laklar — ruscha xodimga qator «; » va « → » bo'yicha bo'lib o'giriladi
    'mijozga qaytarildi {_som(qaytdi)}': 'возвращено клиенту {_som(qaytdi)}',
    'pul {_som(q[4:])}': 'деньги {_som(q[4:])}',
    'hujjat {_xom(q[7:])}': 'документ {_xom(q[7:])}',
    'tillo {_xom(q[6:])}': 'золото {_xom(q[6:])}',
    'garov: {bolaklar[0]}': 'залог: {bolaklar[0]}',
    "so'rov {_miqdor(m.group(1))}": 'запрос {_miqdor(m.group(1))}',
    "so'ralgan {_miqdor(m.group(1))} ({_xom(m.group(2))})": 'запрошено {_miqdor(m.group(1))} ({_xom(m.group(2))})',
    "so'ralgan {_miqdor(m.group(1))}": 'запрошено {_miqdor(m.group(1))}',
    'chegirma −{_som(m.group(1))}': 'скидка −{_som(m.group(1))}',
    'promokod {_xom(m.group(1))} −{_som(m.group(2))}': 'промокод {_xom(m.group(1))} −{_som(m.group(2))}',
    'tayyor chegirma «{_xom(m.group(1))}»: −{_som(m.group(2))}': 'готовая скидка «{_xom(m.group(1))}»: −{_som(m.group(2))}',
    'tasdiqlandi: −{_som(m.group(1))}, jami {_som(m.group(2))}': 'одобрено: −{_som(m.group(1))}, итого {_som(m.group(2))}',
    'jami {_som(m.group(1))}': 'итого {_som(m.group(1))}',
    'olib ketish {m.group(1)} edi — erta berildi': 'выдача была назначена на {m.group(1)} — выдано раньше',
    '{tur} ({usul}) {_som(m.group(2))} hisobdan chiqdi': '{tur} ({usul}) {_som(m.group(2))} списано со счёта',
    'qoldiq {_som(q.group(1))}': 'остаток {_som(q.group(1))}',
    '{_summalar(eski)} hisobdan chiqdi': '{_summalar(eski)} списано со счёта',
    '{_xom(eski)} olib tashlandi, jami {_som(m.group(1))}': '{_xom(eski)} удалён, итого {_som(m.group(1))}',
    '{_xom(m.group(1))}: −{_som(m.group(2))}, jami {_som(m.group(3))}': '{_xom(m.group(1))}: −{_som(m.group(2))}, итого {_som(m.group(3))}',
    "{_xom(m.group(1))}: −{_som(m.group(2))}, rahbar tasdig'iga yuborildi":
        '{_xom(m.group(1))}: −{_som(m.group(2))}, отправлено на одобрение руководителю',
    # nomli to'liq qatorlar (nomi o'girilmaydi)
    '{_xom(qism)}; jami {_som(e_jami)} → {_som(y_jami)}; mijozga qaytarildi {_som(qaytdi)}':
        '{_xom(qism)}; итого {_som(e_jami)} → {_som(y_jami)}; возвращено клиенту {_som(qaytdi)}',
    '{_xom(qism)}; jami {_som(e_jami)} → {_som(y_jami)}': '{_xom(qism)}; итого {_som(e_jami)} → {_som(y_jami)}',
    "{_xom(qism)}; jami o'zgarmadi ({_som(y_jami)})": '{_xom(qism)}; итого не изменился ({_som(y_jami)})',
    '{_xom(ism)}: {_som(narx)} → {_som(y_narx)}; jami {_som(j)} → {_som(y_j)}; mijozga qaytarildi {_som(qaytdi)}':
        '{_xom(ism)}: {_som(narx)} → {_som(y_narx)}; итого {_som(j)} → {_som(y_j)}; возвращено клиенту {_som(qaytdi)}',
    '{_xom(ism)}: {_som(narx)} → {_som(y_narx)}; jami {_som(j)} → {_som(y_j)}':
        '{_xom(ism)}: {_som(narx)} → {_som(y_narx)}; итого {_som(j)} → {_som(y_j)}',
    '{_xom(ism)} ({_som(narx)}); jami {_som(e_j)} → {_som(y_j)}; mijozga qaytarildi {_som(qaytdi)}':
        '{_xom(ism)} ({_som(narx)}); итого {_som(e_j)} → {_som(y_j)}; возвращено клиенту {_som(qaytdi)}',
    '{_xom(ism)} ({_som(narx)}); jami {_som(e_j)} → {_som(y_j)}': '{_xom(ism)} ({_som(narx)}); итого {_som(e_j)} → {_som(y_j)}',
    '{soralgan} → tasdiqlandi: −{_som(m.group(1))}, jami {_som(m.group(2))}':
        '{soralgan} → одобрено: −{_som(m.group(1))}, итого {_som(m.group(2))}',
}
