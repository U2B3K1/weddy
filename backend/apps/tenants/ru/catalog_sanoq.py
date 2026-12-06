"""catalog/sanoq.py — ruscha tarjima (apps/tenants/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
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
    "Sanoq yakunlangan — uni bekor qilib bo'lmaydi.":
        'Инвентаризация завершена — отменить её нельзя.',
    'sanoq {timezone.localtime(sanoq.boshlangan):%d.%m.%Y %H:%M}':
        'инвентаризация {timezone.localtime(sanoq.boshlangan):%d.%m.%Y %H:%M}',
    'boshladi: {sanoq.boshlagan.ism}':
        'начал(а): {sanoq.boshlagan.ism}',
    '{belgilangan} / {jami} belgilangan edi':
        'было отмечено {belgilangan} / {jami}',
}
