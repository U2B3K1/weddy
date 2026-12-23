"""catalog/sanoq.py — ruscha tarjima (apps/tenants/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "Filial sanog'i ochiq: butun salon sanog'ini u yakunlangandan keyin boshlang.":
        'Открыт пересчёт филиала: пересчёт всего салона начните после его завершения.',
    "Butun salon sanog'i ochiq: avval uni yakunlang.":
        'Открыт пересчёт всего салона: сначала завершите его.',
    'Sanoq allaqachon boshlangan: uni davom ettiring yoki yakunlang.':
        'Инвентаризация уже начата: продолжите или завершите её.',
    "Sanaladigan libos yoki aksessuar yo'q.":
        'Нет платьев или аксессуаров для подсчёта.',
    'Sanoq yakunlangan.':
        'Инвентаризация завершена.',
    "{artikul} bu sanoq ro'yxatida yo'q (boshqa filialda, sotilgan, yo'qolgan yoki arxivda).":
        '{artikul} нет в списке этой инвентаризации (в другом филиале, продано, утеряно или в архиве).',
    '«{artikul}» artikul yoki yorliq topilmadi.':
        'Артикул или ярлык «{artikul}» не найден.',
    'Sanoq allaqachon yakunlangan.':
        'Инвентаризация уже завершена.',
    "Libos sanog'i{' · ' + sanoq.filial.nomi if sanoq.filial_id else ''}, sanadi: {xodim.ism}.":
        "Пересчёт платьев{' · ' + sanoq.filial.nomi if sanoq.filial_id else ''}, считал(а): {xodim.ism}.",
    "Salonda bo'lishi kerak: {sanoq.kutilgan}, joyida: {sanoq.topilgan}.":
        'Должно быть в салоне: {sanoq.kutilgan}, на месте: {sanoq.topilgan}.',
    "❗ Yo'q ({len(yoq)}): {nomlar} va yana {len(yoq) - 20} ta":
        '❗ Нет ({len(yoq)}): {nomlar} и ещё {len(yoq) - 20} шт.',
    "❗ Yo'q ({len(yoq)}): {nomlar}":
        '❗ Нет ({len(yoq)}): {nomlar}',
    "Mijozda bo'lishi kerak edi, lekin javonda ({len(ortiqcha)}): {belgilar} — qaytarilgani tizimga kiritilmagan.":
        'Должно быть у клиента, но на вешалке ({len(ortiqcha)}): {belgilar} — возврат не внесён в систему.',
    'Hammasi joyida.':
        'Всё на месте.',
    'Izoh: {sanoq.izoh}':
        'Комментарий: {sanoq.izoh}',
    "Sanoq yakunlangan — uni bekor qilib bo'lmaydi.":
        'Инвентаризация завершена — отменить её нельзя.',
    'sanoq {timezone.localtime(sanoq.boshlangan):%d.%m.%Y %H:%M}':
        'инвентаризация {timezone.localtime(sanoq.boshlangan):%d.%m.%Y %H:%M}',
    'boshladi: {sanoq.boshlagan.ism}':
        'начал(а): {sanoq.boshlagan.ism}',
    '{belgilangan} / {jami} belgilangan edi':
        'было отмечено {belgilangan} / {jami}',
}
