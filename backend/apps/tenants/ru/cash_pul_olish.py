"""cash/pul_olish.py — ruscha tarjima (apps/tenants/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    'Avans (bron uchun zaklad)':
        'Аванс (задаток за бронь)',
    'Mijozga qaytarilgan pul':
        'Возвращено клиенту',
    "Kassaga qo'shilgan pul":
        'Добавлено в кассу',
    'Rahbarga berilgan':
        'Передано руководителю',
    'Avvalgi qoldiq':
        'Прежний остаток',
    'Bugun shu puldan ishlatilgan':
        'Потрачено из этих денег сегодня',
    'Sanashdagi farq':
        'Разница при пересчёте',
    'Yopilgan kunlar pulidan olindi':
        'Взято из денег закрытых дней',
    "Kassa hozir band. Birozdan keyin qayta urinib ko'ring.":
        'Касса сейчас занята. Попробуйте чуть позже.',
    'Kassadan pulni faqat rahbar oladi.':
        'Деньги из кассы забирает только руководитель.',
    "Kassada olinadigan naqd yo'q.":
        'В кассе нет наличных, которые можно забрать.',
    'Pul allaqachon olingan: {oxirgi.rahbar.ism}, {timezone.localtime(oxirgi.vaqt):%d.%m.%Y %H:%M}, {som(oxirgi.summa)}.':
        'Деньги уже забрали: {oxirgi.rahbar.ism}, {timezone.localtime(oxirgi.vaqt):%d.%m.%Y %H:%M}, {som(oxirgi.summa)}.',
    "Kassa hisobi o'zgardi.":
        'Расчёт кассы изменился.',
    "Kassa hisobi o'zgardi. Yangi summani ko'rib, qaytadan tasdiqlang.":
        'Расчёт кассы изменился. Посмотрите новую сумму и подтвердите ещё раз.',
    "Kassada hisob bo'yicha {som(h['jami'])} bor — bundan ko'p olib bo'lmaydi.":
        "По учёту в кассе {som(h['jami'])} — больше забрать нельзя.",
    "kassada {h['jami']}":
        "в кассе {h['jami']}",
    'olindi {summa}':
        'забрано {summa}',
    '{olish.rahbar.ism} kassadan pulni oldi':
        '{olish.rahbar.ism} забрал(а) деньги из кассы',
    '💰 {olish.rahbar.ism} kassadan {som(olish.summa)} naqd oldi · Umumiy kassa.':
        '💰 {olish.rahbar.ism} забрал(а) из кассы {som(olish.summa)} наличными · Общая касса.',
    '💰 {olish.rahbar.ism} kassadan {som(olish.summa)} naqd oldi{joy}.':
        '💰 {olish.rahbar.ism} забрал(а) из кассы {som(olish.summa)} наличными{joy}.',
    'Kassada qoldi: {som(qoldi)}.':
        'Осталось в кассе: {som(qoldi)}.',
    'Shundan sizning hisobingizdan: {som(q)}.':
        'Из них с вашего учёта: {som(q)}.',
    "💰 Kassadagi pul · {h['filial'].nomi}":
        "💰 Деньги в кассе · {h['filial'].nomi}",
    'Umumiy kassa':
        'Общая касса',
    '💰 Kassadagi pul · Umumiy kassa':
        '💰 Деньги в кассе · Общая касса',
    '💰 Kassadagi pul':
        '💰 Деньги в кассе',
    "{h['dan']:%d.%m.%Y} kuni uchun":
        "За {h['dan']:%d.%m.%Y}",
    "{h['dan']:%d.%m} – {h['gacha']:%d.%m.%Y}, yopilgan kunlar: {h['kun']}":
        "{h['dan']:%d.%m} – {h['gacha']:%d.%m.%Y}, закрытых дней: {h['kun']}",
    'Oxirgi marta olingan: {timezone.localtime(o.vaqt):%d.%m.%Y %H:%M}, {o.rahbar.ism}, {som(o.summa)}':
        'Последний раз забирали: {timezone.localtime(o.vaqt):%d.%m.%Y %H:%M}, {o.rahbar.ism}, {som(o.summa)}',
    "💵 Olinadigan naqd: {som(h['eski'])}":
        "💵 Наличные к получению: {som(h['eski'])}",
    'Kassada emas, bank orqali kelgan:':
        'Не в кассе, пришло через банк:',
    "💳 Terminal: {som(r['karta'])}":
        "💳 Терминал: {som(r['karta'])}",
    "📲 O'tkazma: {som(r['otkazma'])}":
        "📲 Перевод: {som(r['otkazma'])}",
    "   shundan hali tasdiqlanmagan: {som(r['tasdiqlanmagan'])}":
        "   из них ещё не подтверждено: {som(r['tasdiqlanmagan'])}",
    "🕐 Ochiq smena ({h['smena'].sana:%d.%m}) hisobi alohida, yuqoridagiga qo'shilmagan:":
        "🕐 Открытая смена ({h['smena'].sana:%d.%m}) считается отдельно и в сумму выше не входит:",
    "• Naqd: {som(b['naqd'])}":
        "• Наличные: {som(b['naqd'])}",
    "• Terminal: {som(b['karta'])}":
        "• Терминал: {som(b['karta'])}",
    "• O'tkazma: {som(b['otkazma'])}":
        "• Перевод: {som(b['otkazma'])}",
    "⚠️ Sizga topshirilgan {som(h['kutmoqda'])} hali qabul qilinmagan — u bu hisobga kirmaydi.":
        "⚠️ Переданные вам {som(h['kutmoqda'])} ещё не приняты — в этот расчёт они не входят.",
    "⚠️ Oxirgi smena o'zi yopilgan, pul sanalmagan. Olishdan oldin sanang.":
        '⚠️ Последняя смена закрылась сама, деньги не пересчитаны. Пересчитайте перед получением.',
    'Pulni xodim bilan sanab, tugmani bosing.':
        'Пересчитайте деньги вместе с сотрудником и нажмите кнопку.',
    "Hozir olinadigan naqd yo'q.":
        'Сейчас нет наличных к получению.',
    "Olingandan keyin tuzatilgan to'lov":
        'Платёж, исправленный после изъятия',
    'Hamkasbga berilgan, hali qabul qilinmagan':
        'Передано коллеге, ещё не принято',
    'Kassada yetmagan naqd':
        'Не хватило наличных в кассе',
    "Ijara qolgan to'lovi":
        'Остаток за аренду',
}
