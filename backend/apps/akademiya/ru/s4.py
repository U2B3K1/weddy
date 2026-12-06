"""s4.py — ruscha tarjima (apps/akademiya/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "Mijoz {MIJOZ_FIO} (telefon {MIJOZ_TELEFON}) {sana_matni(dan)} kuni olib ketib, {sana_matni(gacha)} kuni qaytarish uchun 44-o'lchamdagi milliy libos so'rayapti. Shu kunlarga bo'sh libosni topib, zakaz yarating.":
        'Клиент {MIJOZ_FIO} (телефон {MIJOZ_TELEFON}) просит национальное платье 44-го размера: забрать {sana_matni(dan)}, вернуть {sana_matni(gacha)}. Найдите платье, свободное на эти дни, и создайте заказ.',
    'Zakaz boshqa telefon raqamiga yozilgan. Mijoz raqami: {MIJOZ_TELEFON}.':
        'Заказ записан на другой номер телефона. Номер клиента: {MIJOZ_TELEFON}.',
    '{MIJOZ_FIO} nomiga zakaz hali yaratilmagan.':
        'Заказ на имя {MIJOZ_FIO} ещё не создан.',
    "Tanlangan libos 46-o'lcham. Mijozga 44-o'lcham kerak.":
        'Выбранное платье 46-го размера. Клиенту нужен 44-й.',
    "Tanlangan libos oq ko'ylak. Mijoz milliy libos so'ragan.":
        'Выбрано белое платье. Клиент просил национальное.',
    'Sanalar mos emas: zakazda {sana_matni(z.olib_ketish)} – {sana_matni(z.qaytarish)}, kerak {sana_matni(dan)} – {sana_matni(gacha)}.':
        'Даты не совпадают: в заказе {sana_matni(z.olib_ketish)} – {sana_matni(z.qaytarish)}, нужно {sana_matni(dan)} – {sana_matni(gacha)}.',
    "Libos to'g'ri: 44-o'lcham, milliy, shu kunlarga bo'sh.":
        'Платье верное: 44-й размер, национальное, свободно на эти дни.',
    'Mijozning ismi yozilgan.':
        'Имя клиента записано.',
    "Mijozning ismi yozilmagan — keyin uni faqat telefon raqamidan tanib bo'lmaydi.":
        'Имя клиента не записано — потом его не узнать по одному номеру телефона.',
    "«Milliy» toifasida 44-o'lchamdagi libos kartasi ostidagi «Qo'shish» ni bosing. Libos qo'shilmaguncha «Davom etish» tugmasi ochilmaydi. Keyin «Davom etish» ni bosing.":
        'В категории «Milliy» нажмите «Добавить» под карточкой платья 44-го размера. Пока платье не добавлено, кнопка «Продолжить» не активна. Затем нажмите «Продолжить».',
    '«Mijoz telefoni» ga {MIJOZ_TELEFON}, «F.I.O.» ga {MIJOZ_FIO} deb yozing.':
        'Впишите в «Телефон клиента» {MIJOZ_TELEFON}, в «Ф.И.О.» — {MIJOZ_FIO}.',
    '«Zakazni saqlash» ni bosing.':
        'Нажмите «Сохранить заказ».',
    "Mijozga mos libosni toping (milliy, 44-o'lcham) va uning ostidagi «Qo'shish» ni bosing.":
        'Найдите подходящее платье (национальное, 44-й размер) и нажмите «Добавить» под ним.',
    "Libos zakazga qo'shildi. «Davom etish» ni bosing.":
        'Платье добавлено в заказ. Нажмите «Продолжить».',
    'Mijozning telefon raqamini yozing: {MIJOZ_TELEFON}.':
        'Впишите номер телефона клиента: {MIJOZ_TELEFON}.',
    'Mijoz yangi — ismini yozing: {MIJOZ_FIO}.':
        'Клиент новый — впишите имя: {MIJOZ_FIO}.',
    'Hammasi tayyor. «Zakazni saqlash» ni bosing.':
        'Всё готово. Нажмите «Сохранить заказ».',
    'Birinchi zakaz':
        'Первый заказ',
    "Mijoz qaror qildi: libosni oladi. Endi yo'lni oxirigacha o'tamiz: sana, libos va albatta mijozning o'zi — telefoni va ismi. Mijozsiz zakaz bo'lmaydi.":
        'Клиент решился: берёт платье. Теперь пройдём путь до конца: дата, платье и, конечно, сам клиент — телефон и имя. Без клиента заказа не бывает.',
    "Zakaz to'liq yo'l bilan yaratildi: sana → libos → mijoz. Har zakaz shu uch qadamdan iborat, mijoz ma'lumotisiz tizim saqlamaydi. Hozircha bu vaqtinchalik bron: avans olinmasa, 24 soatdan keyin o'zi bekor bo'ladi.":
        'Заказ создан полным путём: дата → платье → клиент. Каждый заказ состоит из этих трёх шагов, без данных клиента система не сохраняет. Пока это временная бронь: если не взять аванс, через 24 часа она отменится сама.',
    "Mijozga mos libosni topib, to'g'ri sanalar bilan zakaz yarata olasiz.":
        'Вы сможете найти клиенту подходящее платье и создать заказ с правильными датами.',
    "Zakaz uch qadamda yaratiladi: sana → libos → mijoz. Keyingi qadam tugmasi oldingisi to'ldirilgach ochiladi: libos tanlash qadamida avval libosni «Qo'shish» bilan zakazga qo'shing.":
        'Заказ создаётся в три шага: дата → платье → клиент. Кнопка следующего шага открывается, когда заполнен предыдущий: на шаге выбора платья сначала добавьте платье в заказ кнопкой «Добавить».',
}
