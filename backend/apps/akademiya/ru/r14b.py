"""r14b.py — ruscha tarjima (apps/akademiya/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    'Atlas libosining ijara narxini 300 000 dan 200 000 ga kim tushirgan?':
        'Кто снизил цену проката платья Atlas с 300 000 до 200 000?',
    "Madina yangi libos qo'shgan — narxni o'zgartirgan u emas. Jurnaldagi qatorni qayta o'qing.":
        'Madina добавила новое платье — цену меняла не она. Перечитайте строку в журнале.',
    "To'g'ri: jurnalda «{KAMOLA} · ijara narxi o'zgardi — M-001 Atlas: 300 000 so'm → 200 000 so'm». Endi uning o'zidan sababini so'raysiz.":
        'Верно: в журнале «{KAMOLA} · цена проката изменена — M-001 Atlas: 300 000 сум → 200 000 сум». Теперь спросите причину у неё самой.',
    "Tizim o'zi tushirgan":
        'Снизила сама система',
    "Tizim narxni o'zi o'zgartirmaydi — har o'zgarishning muallifi jurnalda yoziladi.":
        'Система сама цену не меняет — автор каждого изменения записывается в журнал.',
    "Xodim jurnaldagi o'z yozuvini o'chirib yuborishi mumkinmi?":
        'Может ли сотрудник удалить свою запись в журнале?',
    'Ha, rahbar ruxsat bersa':
        'Да, если разрешит руководитель',
    "Jurnalni hech kim o'zgartira olmaydi — rahbar ham. U faqat o'qish uchun.":
        'Журнал никто не может изменить — даже руководитель. Он только для чтения.',
    "Yo'q — jurnal faqat o'qish uchun, uni hech kim o'zgartira olmaydi":
        'Нет — журнал только для чтения, его никто не может изменить',
    "To'g'ri: shuning uchun unga ishonsa bo'ladi. Ekranda oxirgi 200 ta yozuv ko'rinadi.":
        'Верно: поэтому ему можно доверять. На экране видны последние 200 записей.',
    'Bir kuni «Telegram xabarlari» blokida shunday yozuv chiqdi: «Xodim Telegram ulamagan — 12 ta xabar · Madina». Nima qilasiz?':
        'Однажды в блоке «Сообщения Telegram» появилась запись: «Сотрудник не подключил Telegram — 12 сообщений · Madina». Что сделаете?',
    "Botni qayta ishga tushirishni so'rayman":
        'Попрошу перезапустить бота',
    'Bot ishlayapti — xabar Madinaga yetmagan, chunki uning Telegrami ulanmagan.':
        'Бот работает — сообщение не дошло до Madina, потому что её Telegram не подключён.',
    'Madinaga Telegramni ulashni aytaman (yoki Sozlama → Xodimlar dan kod beraman)':
        'Скажу Madina подключить Telegram (или дам код в Настройки → Сотрудники)',
    "To'g'ri: ulanmaguncha unga topshirilgan pul tasdig'i va eslatmalar bormaydi.":
        'Верно: пока не подключит, ей не будут приходить подтверждения переданных денег и напоминания.',
    'bufer 1 kun':
        'буфер 1 дн.',
    'bufer 2 kun':
        'буфер 2 дн.',
    "Atlas libosining ijara narxi 200 000 so'mga tushib qolibdi — siz bunday qaror qilmagansiz. Jurnaldan kim va qachon o'zgartirganini toping.":
        'Цена проката платья Atlas упала до 200 000 сум — вы такого решения не принимали. Найдите в журнале, кто и когда её изменил.',
    "Menyuda «Sozlama» ni oching va «Jurnal» bo'limiga kiring («Xavfsizlik» guruhida).":
        'Откройте в меню «Настройки» и перейдите в раздел «Журнал» (в группе «Безопасность»).',
    'Jurnal qidiruviga «Atlas» deb yozing.':
        'Впишите в поиск журнала «Atlas».',
    'Chiqqan qatorda — kim, qachon, eski va yangi qiymat.':
        'В найденной строке — кто, когда, старое и новое значение.',
    "Avval jurnal ostidagi blokka qarang — «Telegram xabarlari»: bot xodimlarga yuborgan xabarlar. Biror xodimga xabar yetib bormasa, sababi bilan shu yerda yoziladi. O'quv salonida bot ulanmagan — shuning uchun bo'sh.":
        'Сначала посмотрите на блок под журналом — «Сообщения Telegram»: сообщения, которые бот отправлял сотрудникам. Если сообщение какому-то сотруднику не дошло, здесь пишется с причиной. В учебном салоне бот не подключён — поэтому пусто.',
    "Endi narxni kim o'zgartirganini topamiz. Jurnal qidiruviga libos nomini yozing: Atlas.":
        'Теперь найдём, кто изменил цену. Впишите в поиск журнала название платья: Atlas.',
    "Har qatorda: qachon, kim va nima o'zgardi (eski → yangi). Qarab chiqing va savollarga javob bering.":
        'В каждой строке: когда, кто и что изменилось (старое → новое). Посмотрите и ответьте на вопросы.',
    "Jurnal faqat o'qish uchun: undagi yozuvni hech kim — xodim ham, rahbar ham — o'chira yoki o'zgartira olmaydi.":
        'Журнал только для чтения: запись в нём никто — ни сотрудник, ни руководитель — не может удалить или изменить.',
    "«Telegram xabarlari» blokida «Xodim Telegram ulamagan» yozuvi chiqsa — o'sha xodim Telegramni ulashi kerak (yoki Sozlama → Xodimlar dan kod berasiz). Ulanmaguncha unga xabarlar bormaydi.":
        'Если в блоке «Сообщения Telegram» появилась запись «Сотрудник не подключил Telegram» — этому сотруднику нужно подключить Telegram (или вы даёте код в Настройки → Сотрудники). Пока не подключит, сообщения ему не приходят.',
    'Sozlama → Jurnal':
        'Настройки → Журнал',
    "Narx o'zgarib qolibdi, libos holati boshqa bo'libdi — kim qildi? Taxmin qilish va xodimlarni so'roqqa tutish shart emas: tizim har bir muhim o'zgarishni kim va qachon qilganini yozib boradi.":
        'Цена изменилась, статус платья стал другим — кто это сделал? Гадать и допрашивать сотрудников не нужно: система записывает, кто и когда сделал каждое важное изменение.',
    "Jurnaldan kim, qachon, nimani o'zgartirganini topasiz va Telegram xabarlari kimga yetmaganini ko'rasiz.":
        'Вы найдёте в журнале, кто, когда и что изменил, и увидите, кому не дошли сообщения Telegram.',
    "Jurnal — salonning qora qutisi: narx, tannarx, libos holati, sozlamalar, sanoq va qurilma o'zgarishlari, ularning muallifi va vaqti. Uni hech kim o'zgartira olmaydi. Zakaz bo'yicha o'zgarishlar esa zakaz kartasidagi «O'zgarishlar tarixi» da. Shu bilan Sozlama bo'limlarining hammasi o'tildi.":
        'Журнал — чёрный ящик салона: изменения цен, себестоимости, статуса платьев, настроек, инвентаризаций и устройств, их автор и время. Изменить его никто не может. А изменения по заказу — в карточке заказа, в «История изменений». На этом все разделы Настроек пройдены.',
    "Jurnal «Xavfsizlik» guruhining oxirida. Qidiruvga ism, libos yoki so'z yozish mumkin.":
        'Журнал — в конце группы «Безопасность». В поиск можно вписать имя, платье или слово.',
}
