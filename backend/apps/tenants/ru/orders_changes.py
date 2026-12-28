"""orders/changes.py — ruscha tarjima (apps/tenants/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "sanasi ko'chirildi":
        'дата перенесена',
    'libosi almashtirildi':
        'платье заменено',
    'bekor qilindi':
        'отменён',
    "avtomatik bekor bo'ldi":
        'отменён автоматически',
    'Sabab: ':
        'Причина: ',
    'Zakaz #{zakaz.raqam} {RAHBARGA_XABAR[harakat]} ({xodim.ism}).':
        'Заказ #{zakaz.raqam}: {RAHBARGA_XABAR[harakat]} ({xodim.ism}).',
    'Zakaz #{zakaz.raqam} {RAHBARGA_XABAR[harakat]}.':
        'Заказ #{zakaz.raqam}: {RAHBARGA_XABAR[harakat]}.',
    'Sabab: {sabab}':
        'Причина: {sabab}',
    "«Berildi» holatidan keyin zakazni o'zgartirib yoki bekor qilib bo'lmaydi (faqat muddatidan oldin qaytarish mumkin).":
        'После статуса «Выдан» заказ нельзя изменить или отменить (можно только досрочный возврат).',
    "To'langan summa ({tolangan:,}) zakaz jamidan ({zakaz.jami:,}) oshib ketadi.":
        'Оплаченная сумма ({tolangan:,}) превышает итог заказа ({zakaz.jami:,}).',
    "Bu zakazda rahbar tasdig'ini kutayotgan o'tkazma bor: {amal} — avval rahbar «Keldi» yoki «Kelmadi» deb belgilasin.":
        'В этом заказе есть перевод, ожидающий подтверждения руководителя: {amal} — сначала руководитель должен отметить «Поступило» или «Не поступило».',
    "farqni qaytarib bo'lmaydi":
        'разницу вернуть нельзя',
    'Zakaz #{zakaz.raqam}: narx kamaydi — farq qaytarildi':
        'Заказ #{zakaz.raqam}: цена снизилась — разница возвращена',
    '«{zakaz.promokod.kod}» promokodi yangi sanaga amal qilmaydi: {e}.':
        'Промокод «{zakaz.promokod.kod}» не действует на новую дату: {e}.',
    "Rahbar tasdig'ini kutayotgan promokod yangi sanaga amal qilmaydi: {e}.":
        'Промокод, ожидающий подтверждения руководителя, не действует на новую дату: {e}.',
    "O'tgan sanaga ko'chirib bo'lmaydi.":
        'Нельзя перенести на прошедшую дату.',
    "Sanalar o'zgarmadi.":
        'Даты не изменились.',
    "Primerka {timezone.localtime(p.vaqt):%d.%m.%Y} ga belgilangan — yangi olib ketish kunidan kech. Avval primerkani ko'chiring yoki bekor qiling.":
        'Примерка назначена на {timezone.localtime(p.vaqt):%d.%m.%Y} — позже нового дня выдачи. Сначала перенесите или отмените примерку.',
    "Avanssiz bron muddati tugagan. Ko'chirishdan oldin avans qabul qiling (bron mustahkamlanadi) yoki zakazni qaytadan rasmiylashtiring.":
        'Срок брони без аванса истёк. Перед переносом примите аванс (бронь закрепится) или оформите заказ заново.',
    " (narx saqlandi: to'langan summa yangi narxdan katta)":
        ' (цена сохранена: оплаченная сумма больше новой цены)',
    "so'rov {s.foiz:g}%":
        'запрос {s.foiz:g}%',
    "so'rov {s.summa}":
        'запрос {s.summa}',
    'chegirma −{qolda}':
        'скидка −{qolda}',
    'promokod {zakaz.promokod.kod} −{zakaz.promokod_chegirma}':
        'промокод {zakaz.promokod.kod} −{zakaz.promokod_chegirma}',
    "libos almashtirildi — kerak bo'lsa qayta kiritiladi":
        'платье заменено — при необходимости введите заново',
    "Bu libos zakazda yo'q.":
        'Этого платья нет в заказе.',
    'Yangi libos topilmadi.':
        'Новое платье не найдено.',
    'Bu libos zakazda allaqachon bor.':
        'Это платье уже есть в заказе.',
    '{eski_libos.artikul} (jami {eski_jami})':
        '{eski_libos.artikul} (итого {eski_jami})',
    '{yangi.artikul} (jami {zakaz.jami})':
        '{yangi.artikul} (итого {zakaz.jami})',
    ', mijozga qaytarildi {qaytdi}':
        ', возвращено клиенту {qaytdi}',
    'Qoidadan tashqari qaytarishni faqat rahbar belgilaydi.':
        'Возврат вне правил отмечает только руководитель.',
    'Bekor qilish sababi majburiy.':
        'Причина отмены обязательна.',
    "pulni qaytarib bo'lmaydi":
        'деньги вернуть нельзя',
    'Zakaz #{zakaz.raqam} bekor qilindi':
        'Заказ #{zakaz.raqam} отменён',
    'Zakaz bekor qilindi':
        'Заказ отменён',
    "to'langan {tolangan} (qoida qo'llangan {avans}): qaytarildi {qaytariladi} ({foiz}%), ushlab qolindi {tolangan - qaytariladi}":
        'оплачено {tolangan} (по правилу {avans}): возвращено {qaytariladi} ({foiz}%), удержано {tolangan - qaytariladi}',
    'jami {eski_jami}':
        'итого {eski_jami}',
    '{aksessuar.nomi} × {soni} (jami {zakaz.jami})':
        '{aksessuar.nomi} × {soni} (итого {zakaz.jami})',
    "Bu aksessuar zakazda yo'q.":
        'Этого аксессуара нет в заказе.',
    '{nomi} (jami {eski_jami})':
        '{nomi} (итого {eski_jami})',
    'jami {zakaz.jami}':
        'итого {zakaz.jami}',
    'Avans kiritilmadi: vaqtinchalik bron muddati tugadi':
        'Аванс не внесён: срок временной брони истёк',
    'Bron muddati tugadi':
        'Срок брони истёк',
}
