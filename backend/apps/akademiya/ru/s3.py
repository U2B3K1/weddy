"""s3.py — ruscha tarjima (apps/akademiya/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "{MIJOZ_FIO} ikki oy oldin sizdan libos olgan edi. Bugun singlisining to'yi uchun yana keldi: {sana_matni(dan)} – {sana_matni(gacha)}, yana 44-o'lchamdagi milliy libos. Uni «Mijozlar» dan toping va kartasidan yangi zakaz oching.":
        'Два месяца назад {MIJOZ_FIO} брала у вас платье. Сегодня снова пришла — на свадьбу сестры: {sana_matni(dan)} – {sana_matni(gacha)}, снова национальное платье 44-го размера. Найдите её в «Клиенты» и откройте новый заказ из её карточки.',
    '{MIJOZ_FIO} uchun yangi zakaz hali yaratilmagan.':
        'Новый заказ для {MIJOZ_FIO} ещё не создан.',
    'Zakaz mavjud mijozga yozildi — {ISM} tizimda bitta.':
        'Заказ записан на существующего клиента — {ISM} в системе одна.',
    "Zakaz boshqa telefon raqamiga yozilgan: tizimda endi ikkita «{ISM}» bor va uning tarixi ikkiga bo'lindi. «Qayta boshlash» ni bosib, mijozni kartasidan oching.":
        'Заказ записан на другой номер телефона: теперь в системе две «{ISM}», и её история разделилась надвое. Нажмите «Начать заново» и откройте клиента из её карточки.',
    "Sanalar to'g'ri.":
        'Даты верны.',
    'Sanalar mos emas: kerak {sana_matni(dan)} – {sana_matni(gacha)}.':
        'Даты не совпадают: нужно {sana_matni(dan)} – {sana_matni(gacha)}.',
    "Libos to'g'ri: milliy, 44-o'lcham.":
        'Платье верное: национальное, 44-й размер.',
    "Zakazda bitta libos bo'lishi kerak: 44-o'lchamdagi milliy libos.":
        'В заказе должно быть одно платье: национальное, 44-го размера.',
    'Menyuda «Mijozlar» ni oching va qidiruvga «Nilufar» deb yozing.':
        'Откройте в меню «Клиенты» и напишите в поиске «Nilufar».',
    'Chiqqan qatorni bosing — mijoz kartasi ochiladi: oldingi zakazi shu yerda.':
        'Нажмите на найденную строку — откроется карточка клиента: прежний заказ здесь.',
    "Kartaning tepasidagi «Yangi zakaz» ni bosing — telefon va ism yangi zakazga o'zi o'tadi.":
        'Нажмите вверху карточки «Новый заказ» — телефон и имя сами перейдут в новый заказ.',
    "Sanalarni tanlang: {sana_matni(dan)} va {sana_matni(gacha)}, keyin mos libosni qo'shing.":
        'Выберите даты: {sana_matni(dan)} и {sana_matni(gacha)}, затем добавьте подходящее платье.',
    "Oxirgi qadamda tizim «Mavjud mijoz» deb ko'rsatadi — «Zakazni saqlash» ni bosing.":
        'На последнем шаге система покажет «Постоянный клиент» — нажмите «Сохранить заказ».',
    'Qidiruvga mijozning ismini yozing: {ISM}.':
        'Напишите в поиске имя клиента: {ISM}.',
    '{MIJOZ_FIO} topildi. Qatorni bosib, kartasini oching.':
        '{MIJOZ_FIO} найдена. Нажмите на строку, чтобы открыть карточку.',
    "Bu — mijoz kartasi: oldingi zakazi va to'lovlari shu yerda. Tepadagi «Yangi zakaz» ni bosing — telefon va ism o'zi o'tadi.":
        'Это карточка клиента: здесь прежний заказ и оплаты. Нажмите вверху «Новый заказ» — телефон и имя перейдут сами.',
    "Mijozga mos libosni toping (milliy, 44-o'lcham) va «Qo'shish» ni bosing.":
        'Найдите подходящее платье (национальное, 44-й размер) и нажмите «Добавить».',
    "Libos qo'shildi. «Davom etish» ni bosing.":
        'Платье добавлено. Нажмите «Продолжить».',
    "Telefon va ism o'zi to'lgan, tizim uni «Mavjud mijoz» deb tanidi — hech narsa termaysiz. «Zakazni saqlash» ni bosing.":
        'Телефон и имя заполнены сами, система узнала клиента — «Постоянный клиент», ничего набирать не нужно. Нажмите «Сохранить заказ».',
    "Mijozni topish yoki qo'shish":
        'Найти или добавить клиента',
    'Mijozlar → mijoz kartasi → Yangi zakaz':
        'Клиенты → карточка клиента → Новый заказ',
    "Eshikdan tanish yuz kirdi — bu mijoz sizdan avval ham libos olgan. Uni yangi mijoz qilib qayta yozsangiz, tizimda ikkita «Nilufar» paydo bo'ladi: tarixi bo'linadi, «doimiy mijoz» ekani ko'rinmay qoladi.":
        'В дверь вошло знакомое лицо — эта клиентка уже брала у вас платье. Если записать её заново как нового клиента, в системе появятся две «Nilufar»: история разделится, и не будет видно, что она постоянный клиент.',
    'Qaytgan mijozni topib, uning kartasidan yangi zakaz ochasiz — takror yozuv yaratmaysiz.':
        'Вы найдёте вернувшегося клиента и откроете новый заказ из его карточки — без повторной записи.',
    "Mijoz tizimda telefon raqami bilan taniladi. Shuning uchun ikki yo'l ham to'g'ri: kartasidan «Yangi zakaz» ni bosish yoki yangi zakazda o'sha raqamni terish — tizim «Mavjud mijoz» deb ko'rsatadi. Yangi mijoz esa alohida qo'shilmaydi: yangi raqam terilganda tizim ismini so'raydi va zakaz bilan birga o'zi yaratadi. Mijoz raqamini almashtirgan bo'lsa — yangisini kartasidagi «Qo'shimcha telefon» ga yozing, yangi mijoz ochmang.":
        'Система узнаёт клиента по номеру телефона. Поэтому верны оба пути: нажать «Новый заказ» в карточке или набрать тот же номер в новом заказе — система покажет «Постоянный клиент». А нового клиента отдельно не добавляют: когда набран новый номер, система спросит имя и сама создаст клиента вместе с заказом. Если клиент сменил номер — запишите новый в «Дополнительный телефон» в карточке, не заводите нового клиента.',
    'Avval «Mijozlar» dan qidiring. Topilsa — zakazni uning kartasidan boshlang.':
        'Сначала поищите в «Клиенты». Нашёлся — начинайте заказ из его карточки.',
}
