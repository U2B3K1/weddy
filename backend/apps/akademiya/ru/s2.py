"""s2.py — ruscha tarjima (apps/akademiya/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "Yangi mijoz {LIBOS}ni {sana_matni(dan)} kuniga so'rayapti. Libos hozir javonda osilib turibdi. Nima deysiz?":
        'Новый клиент спрашивает {LIBOS} на {sana_matni(dan)}. Платье сейчас висит на вешалке. Что скажете?',
    'Libos salonda-ku — yozaveraman':
        'Платье же в салоне — оформляю',
    "Javonda turgani bo'sh degani emas: «Kelgusi bronlar» da shu kunlar {BAND_FIO}ga yozilgan. Tizim ham ikkinchi bronni saqlamaydi.":
        'Висит на вешалке — не значит свободно: в «Будущие брони» эти дни записаны на {BAND_FIO}. Система и не сохранит вторую бронь.',
    "O'sha kunlarga band — boshqa libos yoki boshqa sana taklif qilaman":
        'На эти дни занято — предложу другое платье или другую дату',
    "To'g'ri: pasportdagi «Kelgusi bronlar» da {LIBOS} shu kunlarga {BAND_FIO} nomiga band.":
        'Верно: в паспорте в «Будущие брони» {LIBOS} на эти дни занято на имя {BAND_FIO}.',
    'Oldingi bronni bekor qilib, yangi mijozga beraman':
        'Отменю прежнюю бронь и отдам новому клиенту',
    'Birinchi mijoz avans bergan — uning broni mustahkam. Yangi mijozga boshqa libos yoki boshqa sana taklif qilinadi.':
        'Первый клиент внёс аванс — его бронь надёжна. Новому клиенту предлагают другое платье или другую дату.',
    '{LIBOS} {sana_matni(gacha)} kuni qaytadi. Uni eng erta qaysi kundan keyingi mijozga berish mumkin?':
        '{LIBOS} возвращается {sana_matni(gacha)}. С какого дня его можно отдать следующему клиенту?',
    '{sana_matni(gacha)} — qaytgan kuni kechqurun':
        '{sana_matni(gacha)} — вечером в день возврата',
    "Qaytgan libos avval tozalanadi: tizim qaytarish kunidan keyin tozalash kunini ham band qilib qo'yadi.":
        'Вернувшееся платье сначала чистят: после дня возврата система занимает ещё и день чистки.',
    "{sana_matni(ertasi)} — tozalash kuni: libos hali tayyor emas, tizim bu kunga bron qo'ymaydi.":
        '{sana_matni(ertasi)} — день чистки: платье ещё не готово, система не ставит бронь на этот день.',
    "To'g'ri: {sana_matni(ertasi)} — tozalash kuni, {sana_matni(bosh)} dan libos yana bo'sh.":
        'Верно: {sana_matni(ertasi)} — день чистки, с {sana_matni(bosh)} платье снова свободно.',
    "Mijoz: «Shanba kuniga qaysi liboslaringiz bo'sh?» deb so'radi. Hammasini bir qarashda qayerdan ko'rasiz?":
        'Клиент спросил: «Какие платья у вас свободны на субботу?» Где увидеть всё сразу?',
    'Har bir libos kartasini birma-bir ochib chiqaman':
        'Открою карточку каждого платья по очереди',
    'Bu juda uzoq. «Zakazlar → Bandlik kalendari» da hamma libos va hamma kun bitta jadvalda.':
        'Это слишком долго. В «Заказы → Календарь занятости» все платья и все дни в одной таблице.',
    '«Zakazlar» → «Bandlik kalendari»':
        '«Заказы» → «Календарь занятости»',
    "To'g'ri: u yerda har libos — bir qator, har kun — bir ustun. Bo'sh katakni bossangiz, o'sha libos va kunga yangi zakaz ochiladi.":
        'Верно: там каждое платье — строка, каждый день — столбец. Нажмёте на свободную клетку — откроется новый заказ на это платье и день.',
    "«Hisobotlar» bo'limidan":
        'Из раздела «Отчёты»',
    "Hisobotlar o'tgan ishlar haqida. Bandlik — «Zakazlar → Bandlik kalendari» da.":
        'Отчёты — о прошедшей работе. Занятость — в «Заказы → Календарь занятости».',
    "Mijozlar {LIBOS} libosini ko'p so'rashadi. Liboslar ro'yxatidan uning kartasini oching va «Kelgusi bronlar» ga qarab, uchta savolga javob bering.":
        'Клиенты часто спрашивают платье {LIBOS}. Откройте его карточку в списке платьев и, глядя на «Будущие брони», ответьте на три вопроса.',
    'Menyuda «Liboslar» ni oching.':
        'Откройте в меню «Платья».',
    "Ro'yxatdan «{LIBOS}» kartasini bosing — ostida libos pasporti ochiladi.":
        'Нажмите в списке карточку «{LIBOS}» — под ней откроется паспорт платья.',
    '«Hozir» — libos qayerda; «Kelgusi bronlar» — qaysi kunlarga kimga yozilgan.':
        '«Сейчас» — где платье; «Будущие брони» — на какие дни и за кем записано.',
    "Bron tugagan kunning ertasi — tozalash kuni: libos undan keyingi kundan bo'sh.":
        'Следующий день после окончания брони — день чистки: платье свободно со дня после него.',
    "Ro'yxatdan «{LIBOS}» kartasini bosing.":
        'Нажмите в списке карточку «{LIBOS}».',
    "Bu — libos pasporti. «Hozir» libos qayerdaligini, «Kelgusi bronlar» esa qaysi kunlarga kimga band ekanini ko'rsatadi. Bron tugagach libos yana {h['bufer']} kun tozalashda turadi — shundan keyingina bo'sh. Savollarga javob bering.":
        "Это паспорт платья. «Сейчас» показывает, где платье, а «Будущие брони» — на какие дни и за кем оно занято. После окончания брони платье ещё {h['bufer']} дн. на чистке — только потом свободно. Ответьте на вопросы.",
    "Libos javonda turgani bo'sh degani emas: «Kelgusi bronlar» dagi kunlarga u band, tizim ikkinchi bronni saqlamaydi. Mijozga boshqa libos yoki boshqa sana taklif qilinadi.":
        'Висит на вешалке — не значит свободно: в дни из «Будущие брони» платье занято, система не сохранит вторую бронь. Клиенту предлагают другое платье или другую дату.',
    "Qaytgan libos darhol berilmaydi: qaytarish kunidan keyin {h['bufer']} kun tozalashda turadi, shundan keyingi kundan yana bo'sh.":
        "Вернувшееся платье не выдают сразу: после дня возврата оно {h['bufer']} дн. на чистке и свободно только со следующего дня.",
    "Hamma libosni bir qarashda ko'rish uchun — «Zakazlar» → «Bandlik kalendari»: har libos bir qator, har kun bir ustun.":
        'Чтобы увидеть все платья сразу — «Заказы» → «Календарь занятости»: каждое платье — строка, каждый день — столбец.',
    'Libos kartasi va kalendar':
        'Карточка платья и календарь',
    'Liboslar → libos kartasi':
        'Платья → карточка платья',
    "Mijoz aniq bir libosni yoqtirib qoldi va so'rayapti: «Shu qachon bo'sh?» Libos javonda osilib turgan bo'lishi mumkin, lekin kelasi shanbaga boshqa kelinga yozilgan. Javob — libos kartasida.":
        'Клиенту понравилось конкретное платье, и он спрашивает: «Когда оно свободно?» Платье может висеть на вешалке, но на следующую субботу быть записано за другой невестой. Ответ — в карточке платья.',
    "Istalgan libosning qaysi kunlarga bandligini va qachondan bo'shligini ayta olasiz.":
        'Вы сможете сказать, на какие дни занято любое платье и с какого дня оно свободно.',
    "Libos kartasi ikki savolga javob beradi: hozir qayerda va qaysi kunlarga band. Bron tugagach yana bir kun tozalashga ketadi — shuning uchun libos qaytgan kunning ertasiga va'da bermang. Bir nechta libosni solishtirish kerak bo'lsa — «Zakazlar → Bandlik kalendari»: hamma libos bitta jadvalda.":
        'Карточка платья отвечает на два вопроса: где оно сейчас и на какие дни занято. После брони платье ещё день уходит на чистку — поэтому не обещайте его на следующий день после возврата. Если нужно сравнить несколько платьев — «Заказы → Календарь занятости»: все платья в одной таблице.',
    "Libos qayerda turgani emas, «Kelgusi bronlar» ro'yxati muhim.":
        'Важно не где висит платье, а список «Будущие брони».',
}
