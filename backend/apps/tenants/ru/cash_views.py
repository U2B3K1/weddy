"""cash/views.py — ruscha tarjima (apps/tenants/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    'Qaysi filial kassasi? Yuqori panelda filialni tanlang — «Barcha filiallar»da smena ochilmaydi.':
        'Касса какого филиала? Выберите филиал на верхней панели — в режиме «Все филиалы» смена не открывается.',
    "🏦 {request.user.ism} «{filial.nomi}» kassasida smena ocha olmadi: eski umumiy kassa bo'shatilmagan. Kassa → Pul olish → «Umumiy kassa» (smenasi ochiq bo'lsa — avval yoping).":
        '🏦 {request.user.ism} не смог(ла) открыть смену в кассе «{filial.nomi}»: старая общая касса не освобождена. Касса → Забрать деньги → «Общая касса» (если смена открыта — сначала закройте).',
    'Kimga topshirilishini tanlang.':
        'Выберите, кому сдать.',
    'Topshiriq topilmadi.':
        'Передача не найдена.',
    'Chek topilmadi.':
        'Чек не найден.',
    "Chekni faqat rahbar yoki to'lovni yozgan xodim ko'radi.":
        'Чек видят только руководитель или сотрудник, записавший платёж.',
    "Salon «faqat ko'rish» rejimida.":
        'Салон в режиме «только просмотр».',
    'Ochiq smena yoki garov topilmadi.':
        'Открытая смена или залог не найдены.',
    'Smena topilmadi.':
        'Смена не найдена.',
}
