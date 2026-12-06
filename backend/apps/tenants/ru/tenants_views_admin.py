"""tenants/views_admin.py — ruscha tarjima (apps/tenants/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "Prefiksda faqat harf, raqam va - _ / . bo'ladi.":
        'В префиксе допустимы только буквы, цифры и - _ / .',
    'Kunlar takrorlanmasdan kamayib borishi va 0 bilan tugashi kerak.':
        'Дни должны убывать без повторов и заканчиваться на 0.',
    "Foiz 0 dan 100 gacha bo'lishi kerak.":
        'Процент должен быть от 0 до 100.',
    "To'yga yaqinlashgan sari qaytariladigan foiz oshmasligi kerak.":
        'По мере приближения свадьбы возвращаемый процент не должен расти.',
    "Kamida bitta garov turi yoqilgan bo'lishi kerak.":
        'Должен быть включён хотя бы один вид залога.',
    'Kechikish jarimasi yoqilsa, kunlik summa kiritilishi kerak.':
        'Если штраф за просрочку включён, укажите сумму за день.',
    "Kassa rejimini o'zgartirishdan oldin ochiq smenani yoping.":
        'Перед сменой режима кассы закройте открытую смену.',
    "PIN 4–6 ta raqam bo'lishi kerak.":
        'PIN должен состоять из 4–6 цифр.',
    'Filial topilmadi yoki nofaol.':
        'Филиал не найден или неактивен.',
    "Tarif bo'yicha xodimlar limiti ({request.salon.tarif.xodim_limit}) to'lgan.":
        'Лимит сотрудников по тарифу ({request.salon.tarif.xodim_limit}) исчерпан.',
    'Bu ismli faol xodim bor — kirish ekranida adashtiriladi.':
        'Активный сотрудник с таким именем уже есть — на экране входа их перепутают.',
    'xodim {x.ism}':
        'сотрудник {x.ism}',
    'Salonda kamida bitta faol rahbar qolishi kerak.':
        'В салоне должен остаться хотя бы один активный руководитель.',
    "Tarif bo'yicha xodimlar limiti to'lgan.":
        'Лимит сотрудников по тарифу исчерпан.',
    "STIR 9 ta raqam bo'lishi kerak.":
        'ИНН должен состоять из 9 цифр.',
    "Rang #RRGGBB ko'rinishida bo'lishi kerak.":
        'Цвет должен быть в формате #RRGGBB.',
    'Qurilma topilmadi.':
        'Устройство не найдено.',
    'platforma egasi':
        'владелец платформы',
    '{soat} soat':
        '{soat} ч',
}
