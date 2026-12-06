"""r4b.py — ruscha tarjima (apps/akademiya/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "Madina {som(ZAKAZ)} lik zakaz oldi va avansni shu oy qabul qildi. To'y keyingi oyda, libos o'shanda qaytadi. Uning {som(ZAKAZ * FOIZ // 100)} bonusi qaysi oyda hisoblanadi?":
        'Madina оформила заказ на {som(ZAKAZ)} и приняла аванс в этом месяце. Свадьба в следующем месяце, тогда же вернётся платье. В каком месяце начисляется её бонус {som(ZAKAZ * FOIZ // 100)}?',
    'Shu oy — avans olingan oyda':
        'В этом — в месяц получения аванса',
    "Yo'q: bonus xizmat to'liq ko'rsatilganda — libos qaytarib olinganda hisoblanadi. Bekor bo'lgan zakazga bonus yozilib qolmaydi.":
        'Нет: бонус начисляется, когда услуга оказана полностью — когда платье принято обратно. За отменённый заказ бонус не остаётся.',
    'Keyingi oy — libos qaytarib olingan oyda':
        'В следующем — в месяц, когда платье принято обратно',
    "To'g'ri: bonus libos qaytarib olingan oyning hisobiga tushadi. Har sotuvchining summasi — Hisobotlar → «Sotuvchi bonusi».":
        'Верно: бонус идёт в счёт месяца, когда платье приняли обратно. Сумма каждого продавца — Отчёты → «Бонус продавца».',
    "Yil oxirida bir yo'la":
        'В конце года разом',
    'Bonus har oy hisoblanadi — libos qaytarib olingan oyda.':
        'Бонус начисляется каждый месяц — в месяц, когда платье принято обратно.',
    'Oy oxirida Madinaga bonusini naqd berdingiz. Buni xarajat qilib yozasizmi?':
        'В конце месяца вы выдали Madina бонус наличными. Запишете это расходом?',
    'Ha — «Boshqa» moddasi bilan xarajat qilaman':
        'Да — запишу расходом по статье «Другое»',
    "Shunda bonus ikki marta ayiriladi: tizim uni oylik foydadan allaqachon o'zi ayirgan.":
        'Тогда бонус вычтется дважды: система уже сама вычла его из месячной прибыли.',
    "Yo'q — tizim bonusni oylik foydadan o'zi ayiradi":
        'Нет — система сама вычитает бонус из месячной прибыли',
    "To'g'ri: «Oylik foyda» da «Sotuvchi bonusi» alohida chiqim qatori bo'lib turadi. Qayta yozilsa, foyda kam ko'rinadi.":
        'Верно: в «Прибыль за месяц» «Бонус продавца» стоит отдельной строкой расходов. Если записать повторно, прибыль будет занижена.',
    "Sotuvchilar ko'proq harakat qilsin deb bonus joriy qilmoqchisiz: har bir yopilgan zakaz summasidan {FOIZ}%. Sozlamada bonusni yoqing va foizini qo'ying.":
        'Вы хотите ввести бонус, чтобы продавцы старались больше: {FOIZ}% от суммы каждого закрытого заказа. Включите бонус в настройках и укажите процент.',
    'Sotuvchi bonusi yoqildi va saqlandi.':
        'Бонус продавца включён и сохранён.',
    "Bonus hali o'chiq. Almashtirgichni yoqib, pastdagi «Saqlash» ni bosing.":
        'Бонус ещё выключен. Включите переключатель и нажмите «Сохранить» внизу.',
    'Bonus foizi — {FOIZ}%.':
        'Процент бонуса — {FOIZ}%.',
    "Bonus foizi hozir {s.bonus_foiz:g}% — {FOIZ}% bo'lishi kerak.":
        'Процент бонуса сейчас {s.bonus_foiz:g}% — должно быть {FOIZ}%.',
    "Menyuda «Sozlama» ni oching va «Sotuvchi bonusi» bo'limiga kiring.":
        'Откройте в меню «Настройки» и перейдите в раздел «Бонус продавца».',
    'Sarlavha yonidagi almashtirgichni yoqing.':
        'Включите переключатель рядом с заголовком.',
    '«Bonus foizi» ga {FOIZ} yozing va pastdagi «Saqlash» ni bosing.':
        'Впишите в «Процент бонуса» {FOIZ} и нажмите «Сохранить» внизу.',
    "Bonus hozir o'chiq. «Sotuvchi bonusi» sarlavhasi yonidagi almashtirgichni yoqing.":
        'Бонус сейчас выключен. Включите переключатель рядом с заголовком «Бонус продавца».',
    '«Bonus foizi» ga yozing: {FOIZ}.':
        'Впишите в «Процент бонуса»: {FOIZ}.',
    'Bonus zakaz olingan kuni emas, libos qaytarib olingan oyda hisoblanadi. Har sotuvchining summasi — Hisobotlar → «Sotuvchi bonusi».':
        'Бонус начисляется не в день заказа, а в месяц, когда платье принято обратно. Сумма каждого продавца — Отчёты → «Бонус продавца».',
    "Bonusni xarajat qilib yozmaysiz: tizim uni «Oylik foyda» dan o'zi ayiradi. Qayta yozilsa, foyda kam ko'rinadi.":
        'Бонус не записывают расходом: система сама вычитает его из «Прибыль за месяц». Если записать повторно, прибыль будет занижена.',
    'Sozlama → Sotuvchi bonusi':
        'Настройки → Бонус продавца',
    "Sotuvchi yaxshi ishlasa, buni pulda sezishi kerak. Bonusni qo'lda hisoblab o'tirmang — foizni bir marta qo'ying, tizim har oy har sotuvchi uchun o'zi hisoblaydi.":
        'Если продавец работает хорошо, он должен почувствовать это в деньгах. Не считайте бонус вручную — укажите процент один раз, и система каждый месяц сама посчитает для каждого продавца.',
    'Sotuvchi bonusini yoqasiz va u qachon, nimadan hisoblanishini bilasiz.':
        'Вы включите бонус продавца и будете знать, когда и с чего он начисляется.',
    "Bonus yoqildi: endi libos qaytarib olingan har bir zakaz summasidan sotuvchiga {FOIZ}% hisoblanadi. Kim qancha olishini Hisobotlar → «Sotuvchi bonusi» da ko'rasiz, sotuvchi esa o'zinikini Telegramdagi «Libosa» ilovasining «Bugun» bo'limida. Bonus faqat sotuvchi rolidagi xodimlarga yoziladi va oylik foydadan o'zi ayiriladi.":
        'Бонус включён: теперь с суммы каждого заказа, по которому платье принято обратно, продавцу начисляется {FOIZ}%. Кто сколько получает, видно в Отчёты → «Бонус продавца», а продавец видит свой в приложении «Libosa» в Telegram, в разделе «Сегодня». Бонус начисляется только сотрудникам с ролью продавца и сам вычитается из месячной прибыли.',
    'Bonus «Salon va xodimlar» guruhida: avval almashtirgich, keyin foiz.':
        'Бонус — в группе «Салон и сотрудники»: сначала переключатель, потом процент.',
}
