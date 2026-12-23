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
    "Salonda filiallar bor: sotuvchi va kassirni filialga biriktiring (har kim faqat o'z filialida ishlaydi).":
        'В салоне есть филиалы: привяжите продавца и кассира к филиалу (каждый работает только в своём филиале).',
    "Tarif bo'yicha xodimlar limiti ({request.salon.tarif.xodim_limit}) to'lgan.":
        'Лимит сотрудников по тарифу ({request.salon.tarif.xodim_limit}) исчерпан.',
    'Bu ismli faol xodim bor — kirish ekranida adashtiriladi.':
        'Активный сотрудник с таким именем уже есть — на экране входа их перепутают.',
    'xodim {x.ism}':
        'сотрудник {x.ism}',
    "{x.ism} «{smena.filial.nomi}» kassasining ochiq smenasida. Avval smenadan chiqsin yoki smena yopilsin, keyin filialini o'zgartiring.":
        '{x.ism} — в открытой смене кассы «{smena.filial.nomi}». Пусть сначала выйдет из смены или смена будет закрыта, потом меняйте филиал.',
    "{x.ism} kassaning ochiq smenasida. Avval smenadan chiqsin (pulni topshirib) yoki smena yopilsin, keyin o'chiring.":
        '{x.ism} — в открытой смене кассы. Пусть сначала выйдет из смены (сдав деньги) или смена будет закрыта, потом отключайте.',
    "{x.ism} o'ziga topshirilgan pulni hali qabul qilmagan ({kutgan} ta). Avval Kassa'da qabul qilsin, keyin o'chiring.":
        '{x.ism} ещё не принял(а) переданные ему деньги ({kutgan} шт.). Пусть сначала примет их в Кассе, потом отключайте.',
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
