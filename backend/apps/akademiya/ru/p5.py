"""p5.py — ruscha tarjima (apps/akademiya/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "Kassada {som(KASSADA)} naqd bor. Ikki ish: 1) libosni kimyoviy tozalashga berdingiz va kassadan {som(XARAJAT)} to'ladingiz — xarajat qilib yozing; 2) kassada ko'p pul turmasin — {som(TOPSHIRISH)} ni rahbar {h['rahbar']}ga topshiring.":
        "В кассе {som(KASSADA)} наличными. Два дела: 1) вы отдали платье в химчистку и заплатили из кассы {som(XARAJAT)} — запишите это расходом; 2) чтобы в кассе не лежало много денег, сдайте {som(TOPSHIRISH)} руководителю {h['rahbar']}.",
    'Xarajat kassadan yozildi: {som(XARAJAT)}.':
        'Расход записан из кассы: {som(XARAJAT)}.',
    'Xarajat hali yozilmagan.':
        'Расход ещё не записан.',
    "Xarajat {som(x.summa)} deb yozilgan, to'langani — {som(XARAJAT)}.":
        'Расход записан как {som(x.summa)}, а заплачено {som(XARAJAT)}.',
    "Moddasi va izohi bor — rahbar nima uchunligini ko'radi.":
        'Есть статья и комментарий — руководитель видит, на что.',
    "Xarajat moddasi «Tozalash» bo'lishi va izoh yozilishi kerak: rahbar pul nimaga ketganini shundan biladi.":
        'Статья расхода должна быть «Чистка», и нужен комментарий: по нему руководитель понимает, на что ушли деньги.',
    '{som(TOPSHIRISH)} rahbarga topshirildi — u sanab tasdiqlaydi.':
        '{som(TOPSHIRISH)} сдано руководителю — он пересчитает и подтвердит.',
    'Pul hali topshirilmagan.':
        'Деньги ещё не сданы.',
    '{som(t.summa)} topshirilgan, kerak — {som(TOPSHIRISH)} rahbarga.':
        'Сдано {som(t.summa)}, а нужно {som(TOPSHIRISH)} руководителю.',
    "Menyuda «Kassa» ni oching va «Xarajat» bo'limiga o'ting.":
        'Откройте в меню «Касса» и перейдите в раздел «Расход».',
    '«Tozalash» moddasini tanlang, izoh yozing, klaviaturadan {som(XARAJAT)[:-5]} terib, «xarajatni yozish» ni bosing.':
        'Выберите статью «Чистка», напишите комментарий, наберите на клавиатуре {som(XARAJAT)[:-5]} и нажмите «Записать расход».',
    "«Inkassatsiya» bo'limiga o'ting: qabul qiluvchi — rahbar.":
        'Перейдите в раздел «Инкассация»: получатель — руководитель.',
    "Klaviaturadan {som(TOPSHIRISH)[:-5]} terib, «topshirish so'rovini yuborish» ni bosing.":
        'Наберите на клавиатуре {som(TOPSHIRISH)[:-5]} и нажмите «Отправить запрос на сдачу».',
    'Pul nimaga ketdi? Modda tanlang: «Tozalash».':
        'На что ушли деньги? Выберите статью: «Чистка».',
    "Izoh yozing — rahbar aynan shuni o'qiydi. Masalan: Zarbof ximchistkaga berildi.":
        'Напишите комментарий — именно его прочитает руководитель. Например: Zarbof отдали в химчистку.',
    'Summani tering: {x}.':
        'Наберите сумму: {x}.',
    "Pastda ko'rinib turibdi: kassada {som(KASSADA)} edi, yozilgach {som(KASSADA - XARAJAT)} qoladi. «xarajatni yozish» tugmasini bosing.":
        'Внизу видно: в кассе было {som(KASSADA)}, после записи останется {som(KASSADA - XARAJAT)}. Нажмите кнопку «Записать расход».',
    "Qabul qiluvchi — rahbar {h['rahbar']}, u tanlangan. Topshiriladigan summani tering: {t}.":
        "Получатель — руководитель {h['rahbar']}, он уже выбран. Наберите сумму к сдаче: {t}.",
    "Sizda {som(KASSADA - XARAJAT)} bor, topshirilgach {som(QOLADI)} qoladi. «topshirish so'rovini yuborish» ni bosing.":
        'У вас {som(KASSADA - XARAJAT)}, после сдачи останется {som(QOLADI)}. Нажмите «Отправить запрос на сдачу».',
    'Xarajat va pul topshirish':
        'Расход и сдача денег',
    'Kassa → Xarajat · Inkassatsiya':
        'Касса → Расход · Инкассация',
    "Kassadan pul faqat mijozga garov qaytarish uchun chiqmaydi: ximchistkaga to'lanadi, taksi olinadi, rahbar kunduzgi naqdni olib ketadi. Har bir chiqim yozilmasa, kechqurun kassa kam chiqadi — va bu sizning kamomadingiz bo'ladi.":
        'Деньги уходят из кассы не только на возврат залога клиенту: платят химчистке, берут такси, руководитель забирает дневную наличность. Если каждый расход не записать, вечером в кассе окажется недостача — и это будет ваша недостача.',
    'Kassadan chiqqan pulni xarajat qilib yozasiz va naqdni rahbarga rasmiy topshirasiz.':
        'Вы запишете деньги, ушедшие из кассы, расходом и официально сдадите наличные руководителю.',
    "Ikkala chiqim ham yozildi, kassada {som(QOLADI)} qoldi — tizim ham shuni ko'rsatadi. Xarajat rahbar tasdiqlaguncha «kutilmoqda» turadi: u rad etsa, summa sizning kamomadingiz hisoblanadi — shuning uchun izohni aniq yozing va chekni saqlang. Topshirilgan pulni rahbar sanab «qabul qildim» deydi: shundan keyin u pulga rahbar javob beradi. Smenadagi hamkasbga pul berish ham shu bo'limda.":
        'Оба расхода записаны, в кассе осталось {som(QOLADI)} — система показывает то же. Пока руководитель не подтвердит, расход стоит «ожидается»: если он отклонит, сумма считается вашей недостачей — поэтому пишите комментарий точно и сохраняйте чек. Сданные деньги руководитель пересчитывает и отмечает «принял»: после этого за них отвечает он. Передать деньги коллеге по смене — тоже в этом разделе.',
    "Ikkalasi ham «Kassa» bo'limida: «Xarajat» — pul sarflandi, «Inkassatsiya» — pul rahbarga berildi.":
        'Оба — в разделе «Касса»: «Расход» — деньги потрачены, «Инкассация» — деньги отданы руководителю.',
}
