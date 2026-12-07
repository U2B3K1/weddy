"""tenants/obuna.py — ruscha tarjima (apps/tenants/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "⚠️ Salonda {xodim} ta faol xodim bor, «{tarif.nomi}» limiti — {tarif.xodim_limit}. Mavjudlari ishlayveradi, yangi xodim qo'shib bo'lmaydi.":
        '⚠️ В салоне {xodim} активных сотрудников, лимит «{tarif.nomi}» — {tarif.xodim_limit}. Текущие продолжат работать, новых добавить нельзя.',
    "⚠️ Salonda {filial} ta faol filial bor, «{tarif.nomi}» limiti — {tarif.filial_limit}. Mavjudlari ishlayveradi, yangi filial ochib bo'lmaydi.":
        '⚠️ В салоне {filial} активных филиалов, лимит «{tarif.nomi}» — {tarif.filial_limit}. Текущие продолжат работать, новых открыть нельзя.',
    "✅ {s.nomi}: tarif — «{yangi.nomi}», obuna {t.yangi_obuna:%d.%m.%Y} gacha ({davr}).":
        '✅ {s.nomi}: тариф — «{yangi.nomi}», подписка до {t.yangi_obuna:%d.%m.%Y} ({davr}).',
    'Yangi tarif muddati bugundan boshlandi.':
        'Срок нового тарифа начался сегодня.',
    "Tarif yana «{s.tarif.nomi}».":
        'Тариф снова «{s.tarif.nomi}».',
    'Tarif belgilanmagan holatga qaytdi.':
        'Тариф снова не назначен.',
    'Tarif topilmadi.':
        'Тариф не найден.',
    "{s.nomi} allaqachon «{t.nomi}» tarifida.":
        '{s.nomi} уже на тарифе «{t.nomi}».',
    "📦 {salon.nomi}: tarif o'zgardi — «{t.nomi}».":
        '📦 {salon.nomi}: тариф изменён — «{t.nomi}».',
    "Telefonga o'rnatilgan dastur ikonkasi yangilanmasa, dasturni o'chirib, qayta o'rnating.":
        'Если значок установленного приложения на телефоне не обновился, удалите приложение и установите заново.',
    "👑 {salon.nomi}: tarifingizga «O'z brendi» qo'shildi.":
        '👑 {salon.nomi}: в ваш тариф добавлен «Свой бренд».',
    "📦 {salon.nomi}: tarifingizdan «O'z brendi» olib tashlandi.":
        '📦 {salon.nomi}: из вашего тарифа убран «Свой бренд».',
    "Oylik to'lov: {som(t.oylik_narx)}. Obuna muddati o'zgarmadi.":
        'Ежемесячная оплата: {som(t.oylik_narx)}. Срок подписки не изменился.',
    "Endi o'z logongiz va dastur ikonkangizni qo'yishingiz mumkin: Sozlama → «Dastur ko'rinishi».":
        'Теперь можно поставить свой логотип и значок приложения: Настройки → «Вид приложения».',
    "Ilova yana Libosa logosi bilan ishlaydi. Yuklangan logongiz saqlanib qoladi.":
        'Приложение снова работает с логотипом Libosa. Загруженный логотип сохранится.',
    "Oy soni 1 dan {MAKS_OY} gacha bo'lishi kerak.":
        'Количество месяцев должно быть от 1 до {MAKS_OY}.',
    'Salon topilmadi.':
        'Салон не найден.',
    "To'lov so'rovi topilmadi.":
        'Запрос на оплату не найден.',
    "Bu so'rov bo'yicha qaror qabul qilingan: {t.get_holat_display().lower()}.":
        'По этому запросу уже принято решение: {t.get_holat_display().lower()}.',
    "Summa noto'g'ri.":
        'Неверная сумма.',
    '{oylar} oy, {som(summa)}':
        '{oylar} мес., {som(summa)}',
    '{oylar} oy':
        '{oylar} мес.',
    "🧾 To'lov cheki № {t.id}":
        '🧾 Чек об оплате № {t.id}',
    '✅ {s.nomi}: obuna {t.yangi_obuna:%d.%m.%Y} gacha uzaytirildi ({davr}).':
        '✅ {s.nomi}: подписка продлена до {t.yangi_obuna:%d.%m.%Y} ({davr}).',
    'Qabul qilindi: {timezone.localtime(t.qaror_vaqt):%d.%m.%Y %H:%M}':
        'Принято: {timezone.localtime(t.qaror_vaqt):%d.%m.%Y %H:%M}',
    'Oldingi muddat: {t.eski_obuna:%d.%m.%Y}':
        'Предыдущий срок: {t.eski_obuna:%d.%m.%Y}',
    "⚠️ {t.salon.nomi}: obuna to'lovi tasdiqlanmadi — pul kelgani ko'rinmadi. Platforma egasi bilan bog'laning.":
        '⚠️ {t.salon.nomi}: оплата подписки не подтверждена — поступление денег не видно. Свяжитесь с владельцем платформы.',
    "To'lov topilmadi.":
        'Платёж не найден.',
    "Faqat qabul qilingan to'lov bekor qilinadi.":
        'Отменить можно только принятый платёж.',
    "Faqat salonning oxirgi to'lovi bekor qilinadi.":
        'Отменить можно только последний платёж салона.',
    "Obuna sanasi shu to'lovdan keyin qo'lda o'zgartirilgan — sanani o'zingiz tuzating.":
        'Дата подписки после этого платежа была изменена вручную — исправьте дату сами.',
    "⚠️ {s.nomi}: obuna to'lovi bekor qilindi (xato kiritilgan edi). Muddat: {muddat:%d.%m.%Y}.":
        '⚠️ {s.nomi}: оплата подписки отменена (была внесена ошибочно). Срок: {muddat:%d.%m.%Y}.',
    "⚠️ {s.nomi}: obuna to'lovi bekor qilindi (xato kiritilgan edi).":
        '⚠️ {s.nomi}: оплата подписки отменена (была внесена ошибочно).',
    "Faqat qabul qilingan to'lov summasi o'zgartiriladi.":
        'Изменить можно только сумму принятого платежа.',
}
