"""r11.py — ruscha tarjima (apps/akademiya/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "Natijada «Yo'q (1)»: {YOQ[0]} {YOQ[1]}. Bu nimani anglatadi va birinchi navbatda nima qilasiz?":
        'В результате «Нет на месте (1)»: {YOQ[0]} {YOQ[1]}. Что это значит и что вы сделаете в первую очередь?',
    "Libos yo'qolgan — darhol hisobdan chiqaraman":
        'Платье утеряно — сразу спишу его',
    "Shoshilmang: «yo'q» — hali «yo'qolgan» degani emas. Avval sababini aniqlang, hisobdan chiqarish — oxirgi qadam.":
        'Не спешите: «нет на месте» — ещё не значит «утеряно». Сначала выясните причину, списание — последний шаг.',
    "Tizimda u salonda turishi kerak edi: xodimlardan so'rayman, oxirgi zakazini va ta'mir-tozalashni tekshiraman":
        'По системе оно должно быть в салоне: спрошу сотрудников, проверю последний заказ и ремонт-чистку',
    "To'g'ri: ko'pincha libos zakazsiz berib yuborilgan, tozalashga ketgan yoki boshqa javonda bo'ladi. Shuni aniqlash kerak.":
        'Верно: часто платье выдали без заказа, отправили в чистку или оно висит на другой полке. Это и нужно выяснить.',
    'Hech narsa — keyingi sanoqda topilib qolar':
        'Ничего — найдётся при следующей инвентаризации',
    "Kutgan sari izini topish qiyinlashadi. Sanoqning ma'nosi — yo'q libosni shu kunning o'zida surishtirish.":
        'Чем дольше ждёте, тем труднее найти след. Смысл инвентаризации — разобраться с отсутствующим платьем в тот же день.',
    'Boshqa sanoqda natija shunday chiqdi: «Tizimda mijozda, lekin javonda (1)». Bu nima?':
        'В другой инвентаризации вышел такой результат: «В системе у клиента, но на полке (1)». Что это?',
    "Salonda bitta ortiqcha libos paydo bo'lgan":
        'В салоне появилось одно лишнее платье',
    'Libos ortiqcha emas — u qaytgan, lekin qaytarish tizimga yozilmagan. Zakaz hamon «mijozda» turibdi.':
        'Платье не лишнее — оно вернулось, но возврат не записан в систему. Заказ всё ещё «у клиента».',
    'Libos qaytgan, lekin qaytarish tizimga kiritilmagan — zakazni ochib rasmiylashtirish kerak':
        'Платье вернулось, но возврат не внесён в систему — нужно открыть заказ и оформить возврат',
    "To'g'ri: garov qaytarilganmi, jarima bo'lganmi — bular ham yozilmagan. Zakazni ochib, qaytarishni rasmiylashtiring.":
        'Верно: вернули ли залог, был ли штраф — это тоже не записано. Откройте заказ и оформите возврат.',
    "Sanoqdagi xato — e'tibor bermasa ham bo'ladi":
        'Ошибка инвентаризации — можно не обращать внимания',
    'Bu xato emas, signal: libos javonda, tizim esa uni mijozda deb biladi — demak qaytarish yozilmagan.':
        'Это не ошибка, а сигнал: платье на полке, а система считает, что оно у клиента, — значит, возврат не записан.',
    "Oy oxiri — liboslarni sanaymiz. Sanoqni boshlang. Javonda uchta libos bor: {borlar}. Ularni belgilang. {YOQ[0]} {YOQ[1]} javonda yo'q — uni belgilamang. Keyin sanoqni yakunlang.":
        'Конец месяца — пересчитываем платья. Начните инвентаризацию. На полке три платья: {borlar}. Отметьте их. {YOQ[0]} {YOQ[1]} на полке нет — не отмечайте его. Затем завершите пересчёт.',
    'Sanoq hali boshlanmagan.':
        'Инвентаризация ещё не начата.',
    'Sanoq hali yakunlanmagan — natija faqat yakunlangach chiqadi.':
        'Инвентаризация ещё не завершена — результат появится только после завершения.',
    'Javondagi {len(BOR)} ta libos belgilandi.':
        'Отмечено платьев на полке: {len(BOR)}.',
    '{s.topilgan} ta libos belgilangan — javonda {len(BOR)} ta bor edi.':
        'Отмечено платьев: {s.topilgan}, а на полке было {len(BOR)}.',
    "Natija to'g'ri: yo'q — {YOQ[0]} {YOQ[1]}.":
        'Результат верный: нет на месте — {YOQ[0]} {YOQ[1]}.',
    "Natija noto'g'ri chiqdi: yo'q bo'lib faqat {YOQ[0]} {YOQ[1]} chiqishi kerak edi. Ko'rmagan libosni belgilamang, ko'rganini qoldirmang. «Qayta boshlash» ni bosing.":
        'Результат вышел неверный: «нет на месте» должно было быть только {YOQ[0]} {YOQ[1]}. Не отмечайте платье, которого не видели, и не пропускайте то, что видели. Нажмите «Начать заново».',
    "Menyuda «Liboslar» ni oching va «Sanoq» bo'limiga o'ting. «Sanoqni boshlash» ni bosing.":
        'Откройте в меню «Платья» и перейдите в раздел «Инвентаризация». Нажмите «Начать пересчёт».',
    "«Hali topilmaganlar» ro'yxatida javondagi uchta libosning har biri uchun «Topildi» ni bosing.":
        'В списке «Ещё не найденные» нажмите «Найдено» для каждого из трёх платьев на полке.',
    "{YOQ[0]} {YOQ[1]} ni belgilamang — u javonda yo'q.":
        'Не отмечайте {YOQ[0]} {YOQ[1]} — его нет на полке.',
    'Pastdagi «Sanoqni yakunlash» ni bosing va tasdiqlang.':
        'Нажмите внизу «Завершить пересчёт» и подтвердите.',
    '{artikul} {nomi} javonda bor — qatoridagi «Topildi» ni bosing.':
        '{artikul} {nomi} есть на полке — нажмите «Найдено» в его строке.',
    "«Sanoqni boshlash» ni bosing — tizim hozir salonda bo'lishi kerak bo'lgan liboslar ro'yxatini tuzadi.":
        'Нажмите «Начать пересчёт» — система составит список платьев, которые сейчас должны быть в салоне.',
    "{YOQ[0]} {YOQ[1]} javonda yo'q — uni belgilamaymiz. «Sanoqni yakunlash» ni bosing.":
        '{YOQ[0]} {YOQ[1]} на полке нет — его не отмечаем. Нажмите «Завершить пересчёт».',
    "Tizim ogohlantiryapti: 1 ta buyum topilmagan, yakunlangan sanoqqa qayta belgilab bo'lmaydi. «Ha, yakunlash» ni bosing.":
        'Система предупреждает: 1 вещь не найдена, в завершённой инвентаризации отметить её уже нельзя. Нажмите «Да, завершить».',
    "Natijadagi «Yo'q» — tizim bo'yicha salonda turishi kerak, lekin javonda topilmagan libos. Bu darhol «yo'qoldi» degani emas: ko'pincha u zakazsiz berilgan, tozalashga ketgan yoki boshqa javonda bo'ladi. Avval xodimlardan so'raladi, oxirgi zakazi va ta'mir-tozalash tekshiriladi.":
        '«Нет на месте» в результате — платье, которое по системе должно быть в салоне, но не найдено на полке. Это не значит сразу «утеряно»: часто его выдали без заказа, отправили в чистку или оно на другой полке. Сначала спрашивают сотрудников, проверяют последний заказ и ремонт-чистку.',
    '«Tizimda mijozda, lekin javonda» — buning aksi: libos qaytgan, lekin qaytarish tizimga kiritilmagan. Zakazni ochib, qaytarishni rasmiylashtirish kerak.':
        '«В системе у клиента, но на полке» — обратный случай: платье вернулось, но возврат не внесён в систему. Нужно открыть заказ и оформить возврат.',
    "Tizimda yigirmata libos «salonda» deb turibdi. Javonda ham yigirmatami? Libos zakazsiz berib yuborilgan, tozalashdan qaytmagan yoki shunchaki yo'qolgan bo'lishi mumkin — buni faqat sanoq ko'rsatadi.":
        'В системе двадцать платьев числятся «в салоне». А на полке тоже двадцать? Платье могли выдать без заказа, оно могло не вернуться из чистки или просто потеряться — это покажет только инвентаризация.',
    "Sanoqni boshlab, yakunlaysiz va natijadagi «yo'q» libos bilan nima qilishni bilasiz.":
        'Вы начнёте и завершите инвентаризацию и будете знать, что делать с платьем «нет на месте» в результате.',
    "Sanoq yakunlandi: {len(BOR)} ta libos joyida, {YOQ[0]} {YOQ[1]} — yo'q. Natija sizga Telegramda ham boradi va Dashboard'da «Oxirgi sanoq» qatorida ko'rinadi. Sanoqni xodimlar bilan birga o'tkazing — bir necha kishi bir vaqtda belgilay oladi; tasodifan boshlangan sanoqni «Bekor qilish» mumkin.":
        'Инвентаризация завершена: платьев на месте — {len(BOR)}, {YOQ[0]} {YOQ[1]} — нет на месте. Результат придёт вам и в Telegram и будет виден на Dashboard в строке «Последняя инвентаризация». Проводите инвентаризацию вместе с сотрудниками — отмечать могут несколько человек одновременно; случайно начатую инвентаризацию можно «Отмена».',
    "Sanoqda faqat qo'lingiz bilan ushlab ko'rgan libos belgilanadi. Belgilanmagani yakunda «yo'q» bo'lib chiqadi.":
        'В инвентаризации отмечается только платье, которое вы подержали в руках. Неотмеченное в конце окажется «нет на месте».',
}
