"""s6.py — ruscha tarjima (apps/akademiya/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "{MIJOZ_FIO} qo'ng'iroq qildi: libosga (#{h['raqam']}-zakaz) fata ham kerak ekan. Zakaziga bitta «{AKS_NOMI}» qo'shing.":
        "Звонила {MIJOZ_FIO}: к платью (заказ #{h['raqam']}) нужна ещё и фата. Добавьте в её заказ одну «{AKS_NOMI}».",
    'Zakaz bekor qilingan. «Qayta boshlash» ni bosing.':
        'Заказ отменён. Нажмите «Начать заново».',
    "Zakazga bitta «{AKS_NOMI}» qo'shildi — u shu kunlarga band.":
        'В заказ добавлена одна «{AKS_NOMI}» — на эти дни она занята.',
    "«{AKS_NOMI}» hali qo'shilmagan.":
        '«{AKS_NOMI}» ещё не добавлена.',
    'Zakazda {soni} ta aksessuar bor, mijozga bitta kerak edi.':
        'В заказе аксессуаров: {soni}, а клиенту нужен был один.',
    "Jami o'zi yangilandi: {som(IJARA)} + {som(AKS_NARX)} = {som(IJARA + AKS_NARX)}.":
        'Итог обновился сам: {som(IJARA)} + {som(AKS_NARX)} = {som(IJARA + AKS_NARX)}.',
    "Jami {som(z.jami)} — {som(IJARA + AKS_NARX)} bo'lishi kerak edi.":
        'Итог {som(z.jami)} — должно было быть {som(IJARA + AKS_NARX)}.',
    'Kartada «Boshqa amallar» ni oching, ichidan «Aksessuarlar» ni tanlang.':
        'Откройте в карточке «Другие действия» и выберите в них «Аксессуары».',
    "Ro'yxatda «{AKS_NOMI}» tanlangan turibdi — «Qo'shish» ni bosing.":
        'В списке уже выбрана «{AKS_NOMI}» — нажмите «Добавить».',
    "Ro'yxatda shu kunlarga bo'sh aksessuarlar chiqadi. «{AKS_NOMI}» tanlangan — «Qo'shish» ni bosing.":
        'В списке — аксессуары, свободные на эти дни. «{AKS_NOMI}» выбрана — нажмите «Добавить».',
    'Zakazlar → zakaz kartasi → Boshqa amallar':
        'Заказы → карточка заказа → Другие действия',
    "Fata, toj, taqinchoq — bular ham ijaraga beriladi va har bir donasi hisobda turadi. Mijoz libosga qo'shib so'rasa, uni og'zaki «qo'shib beraman» demang: zakazga yozing — shunda u band bo'ladi va narxi hisobga kiradi.":
        'Фата, корона, украшения — их тоже сдают в прокат, и каждая штука на учёте. Если клиент просит их к платью, не обещайте на словах «добавлю»: впишите в заказ — тогда вещь будет занята, а цена войдёт в расчёт.',
    "Zakazga aksessuar qo'shasiz: u band bo'ladi va narxi jamiga o'zi qo'shiladi.":
        'Вы добавите в заказ аксессуар: он будет занят, а его цена сама прибавится к итогу.',
    "«{AKS_NOMI}» zakazga yozildi: shu kunlarga band, narxi jamiga qo'shildi va shartnomada ham chiqadi. Aksessuarni xuddi shu joydan «Olib tashlash» ham mumkin. Yangi zakaz ochayotganda esa aksessuar libos tanlash qadamida — toifalar qatoridagi «Aksessuarlar» tabidan qo'shiladi. Libos qaytganda aksessuar ham tekshiriladi: qaytmasa, «Aksessuar yo'q» deb belgilanadi.":
        '«{AKS_NOMI}» записана в заказ: занята на эти дни, цена добавлена к итогу и появится в договоре. Аксессуар можно и «Убрать» — там же. А при создании нового заказа аксессуар добавляют на шаге выбора платья — во вкладке «Аксессуары» в ряду категорий. Когда платье возвращают, проверяют и аксессуар: если его нет, отмечают «Нет аксессуара».',
    "Saqlangan zakazga qo'shimchalar zakaz kartasidagi «Boshqa amallar» ichida.":
        'Дополнения к сохранённому заказу — в «Другие действия» в карточке заказа.',
}
