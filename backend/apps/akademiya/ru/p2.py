"""p2.py — ruscha tarjima (apps/akademiya/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "{MIJOZ_FIO} #{h['raqam']}-zakaz uchun {som(AVANS)} avansni naqd berdi. Shu zakazga avansni qabul qiling. Smena ochiq.":
        "{MIJOZ_FIO} внесла наличными аванс {som(AVANS)} за заказ #{h['raqam']}. Примите аванс на этот заказ. Смена открыта.",
    "To'lov boshqa zakazga (#{boshqa.zakaz.raqam}) yozilgan. {MIJOZ_FIO}ning zakazi — #{z.raqam}. «Qayta boshlash» ni bosib, qaytadan urinib ko'ring.":
        'Оплата записана на другой заказ (#{boshqa.zakaz.raqam}). Заказ клиента {MIJOZ_FIO} — #{z.raqam}. Нажмите «Начать заново» и попробуйте ещё раз.',
    "Bu zakazga hali to'lov yozilmagan.":
        'На этот заказ оплата ещё не записана.',
    "Summa to'g'ri.":
        'Сумма верная.',
    'Zakazga {som(jami)} yozilgan, mijoz esa {som(AVANS)} bergan.':
        'На заказ записано {som(jami)}, а клиент дал {som(AVANS)}.',
    "To'lov usuli to'g'ri: naqd.":
        'Способ оплаты верный: наличные.',
    "To'lov usuli noto'g'ri: mijoz naqd bergan.":
        'Способ оплаты неверный: клиент платил наличными.',
    'Bron tasdiqlandi: libos endi shu mijozga band.':
        'Бронь подтверждена: платье теперь занято за этим клиентом.',
    'Zakaz hali vaqtinchalik bronda.':
        'Заказ всё ещё во временной брони.',
    "Menyuda «Kassa» ni oching va tepadan «To'lov qabul» bo'limini tanlang.":
        'Откройте в меню «Касса» и выберите вверху раздел «Приём оплаты».',
    "«To'lov kutayotgan zakazlar» ro'yxatidan #{h['raqam']}-zakazni ({MIJOZ_FIO}) tanlang.":
        "Выберите в списке «Заказы, ожидающие оплаты» заказ #{h['raqam']} ({MIJOZ_FIO}).",
    "Summa to'liq narx bilan to'lib turadi. «⌫» bilan o'chirib, klaviaturadan {som(AVANS)[:-5]} tering.":
        'Сумма заполнена полной ценой. Сотрите её клавишей «⌫» и наберите на клавиатуре {som(AVANS)[:-5]}.',
    "«To'lov usuli» da «Naqd» ni tanlang va «{som(AVANS)} qabul qilish» tugmasini bosing.":
        'В «Способ оплаты» выберите «Наличные» и нажмите кнопку «Принять {som(AVANS)}».',
    "«To'lov kutayotgan zakazlar» dan {MIJOZ_FIO}ning zakazini (#{h['raqam']}) tanlang.":
        "В «Заказы, ожидающие оплаты» выберите заказ клиента {MIJOZ_FIO} (#{h['raqam']}).",
    "Summa to'liq narx bilan to'lib turibdi. «⌫» bilan o'chirib, {summa[:-5]} tering.":
        'Сумма заполнена полной ценой. Сотрите её клавишей «⌫» и наберите {summa[:-5]}.',
    "To'lov usuli: «Naqd» ni tanlang.":
        'Способ оплаты: выберите «Наличные».',
    '«{summa} qabul qilish» tugmasini bosing.':
        'Нажмите кнопку «Принять {summa}».',
    'Avansni qabul qilish':
        'Приём аванса',
    "Kassa → To'lov qabul":
        'Касса → Приём оплаты',
    "Mijoz zakazni tasdiqlab, avans beryapti. Avans yozilmaguncha bron vaqtinchalik — 24 soatdan keyin o'zi bekor bo'ladi. Pulni olgan zahoti tizimga yozamiz.":
        'Клиент подтвердил заказ и вносит аванс. Пока аванс не записан, бронь временная — через 24 часа она отменится сама. Записываем деньги в систему сразу, как только их взяли.',
    "Avansni to'g'ri zakazga, to'g'ri summa va to'g'ri usul bilan yoza olasiz.":
        'Вы сможете записать аванс на правильный заказ, правильной суммой и правильным способом.',
    "Avans yozildi va bron tasdiqlandi: libos endi shu mijozga band. Qolgan summa libos topshirilayotganda olinadi. Garov — alohida pul: u avansga qo'shilmaydi va libos qaytganda qaytariladi.":
        'Аванс записан, бронь подтверждена: платье теперь занято за этим клиентом. Остаток берут при выдаче платья. Залог — отдельные деньги: к авансу не прибавляется и возвращается, когда платье вернётся.',
    "Avans — ijara haqining bir qismi. U Kassadagi «To'lov qabul» bo'limida, aynan shu zakaz tanlanib yoziladi.":
        'Аванс — часть платы за прокат. Его записывают в кассе в разделе «Приём оплаты», выбрав именно этот заказ.',
}
