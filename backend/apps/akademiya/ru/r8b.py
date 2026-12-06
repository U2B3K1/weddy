"""r8b.py — ruscha tarjima (apps/akademiya/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "Yangi qoida bo'yicha: mijoz {som(AVANS)} avans bergan va to'yiga 3 kun qolganda zakazni bekor qildi. Unga qancha qaytadi?":
        'По новому правилу: клиент внёс аванс {som(AVANS)} и отменил заказ за 3 дня до свадьбы. Сколько ему вернётся?',
    'Bu eski qoida edi. Endi 7 kundan kam qolganda ham {YANGI}% qaytadi: {som(AVANS * YANGI // 100)}.':
        'Это было старое правило. Теперь и при меньше чем 7 днях возвращается {YANGI}%: {som(AVANS * YANGI // 100)}.',
    "To'g'ri: 3 kun — «7 kundan kam» qatori, {YANGI}%. Bekor qilishda tizim summani o'zi ko'rsatadi.":
        'Верно: 3 дня — строка «меньше 7 дн.», {YANGI}%. При отмене система сама показывает сумму.',
    '50% — 7–29 kun qolganda. 3 kun — oxirgi qator.':
        '50% — когда осталось 7–29 дней. 3 дня — последняя строка.',
    "Doimiy mijozingiz kasal bo'lib qoldi, to'y qoldirildi. Qoida bo'yicha 30% qaytadi, siz esa 80% qaytarmoqchisiz. Nima qilasiz?":
        'Ваш постоянный клиент заболел, свадьбу отложили. По правилу возвращается 30%, а вы хотите вернуть 80%. Что сделаете?',
    "Qoidani 80% ga o'zgartirib, keyin qaytaraman":
        'Изменю правило на 80% и потом верну',
    "Unda hamma mijozga 80% qaytib ketadi. Bitta zakaz uchun qoidani o'zgartirish shart emas.":
        'Тогда 80% будут возвращаться всем клиентам. Ради одного заказа менять правило не нужно.',
    "Zakazni o'zim bekor qilaman va «Qaytariladigan foiz» ga 80 yozaman":
        'Сама отменю заказ и впишу 80 в «Процент возврата»',
    "To'g'ri: rahbar bekor qilayotganda qoidadan boshqa foiz kirita oladi — faqat shu zakaz uchun. Sotuvchida bu maydon yo'q.":
        'Верно: руководитель при отмене может ввести процент, отличный от правила, — только для этого заказа. У продавца этого поля нет.',
    "Qoida bo'yicha qaytaraman, ustiga naqd qo'shib beraman":
        'Верну по правилу, а сверху добавлю наличными',
    "Kassadan yozilmagan pul chiqib ketadi va kassa farq qiladi. Foizni bekor qilishning o'zida qo'ying.":
        'Из кассы уйдут незаписанные деньги, и касса не сойдётся. Укажите процент прямо при отмене.',
    "Mijozlar shikoyat qilyapti: to'yga bir hafta qolmay bekor qilsa, avansning hammasi kuyib ketadi. Qaror qildingiz: 7 kundan kam qolganda ham avansning {YANGI}% qaytarilsin. Qoidani o'zgartiring.":
        'Клиенты жалуются: если отменить меньше чем за неделю до свадьбы, весь аванс сгорает. Вы решили: и при меньше чем 7 днях возвращать {YANGI}% аванса. Измените правило.',
    'Qoida saqlandi: 30+ kun — 100%, 7–29 kun — 50%, 7 kundan kam — {YANGI}%.':
        'Правило сохранено: 30+ дней — 100%, 7–29 дней — 50%, меньше 7 дней — {YANGI}%.',
    "Qoida hali o'zgarmagan yoki boshqacha: {q}. Faqat oxirgi qatorni {YANGI}% qiling va «Saqlash» ni bosing.":
        'Правило ещё не изменено или другое: {q}. Сделайте {YANGI}% только в последней строке и нажмите «Сохранить».',
    "Menyuda «Sozlama» ni oching va «Avans qaytarish» bo'limiga kiring.":
        'Откройте в меню «Настройки» и перейдите в раздел «Возврат аванса».',
    'Jadvalning oxirgi qatorida («7 kundan kam») foizni {YANGI} qiling.':
        'В последней строке таблицы («меньше 7 дн.») сделайте процент {YANGI}.',
    'Pastdagi «Saqlash» ni bosing.':
        'Нажмите «Сохранить» внизу.',
    'Jadval: olib ketishgacha qancha kun qolsa, avansning qancha foizi qaytadi. Oxirgi qatorda («7 kundan kam») 0% turibdi. Uni {YANGI} qiling.':
        'Таблица: сколько процентов аванса возвращается в зависимости от того, сколько дней осталось до выдачи. В последней строке («меньше 7 дн.») стоит 0%. Сделайте {YANGI}.',
    "Bekor qilishda tizim kerakli qatorni o'zi topadi va qaytadigan summani ko'rsatadi: avans × shu qatordagi foiz.":
        'При отмене система сама находит нужную строку и показывает сумму к возврату: аванс × процент этой строки.',
    "Alohida holat uchun qoidani o'zgartirish shart emas: zakazni rahbar o'zi bekor qilsa, «Qaytariladigan foiz» ga boshqa son yoza oladi — faqat shu zakaz uchun. Sotuvchida bu maydon yo'q.":
        'Для особого случая правило менять не нужно: если руководитель сам отменяет заказ, он может вписать другое число в «Процент возврата» — только для этого заказа. У продавца этого поля нет.',
    'Avans qaytarish qoidasi':
        'Правило возврата аванса',
    'Sozlama → Avans qaytarish':
        'Настройки → Возврат аванса',
    "Zakaz bekor bo'lsa, avansdan qanchasi qaytishini sotuvchi emas, qoida hal qiladi. Qoida — sizniki: uni salon siyosatiga qarab bir marta sozlaysiz, u shartnomada ham chiqadi.":
        'Сколько аванса вернётся при отмене заказа, решает не продавец, а правило. Правило — ваше: настраиваете его один раз под политику салона, и оно попадает в договор.',
    "Avans qaytarish qoidasini o'zgartirasiz va alohida holatda qoidadan chetga chiqishni bilasiz.":
        'Вы измените правило возврата аванса и будете знать, как отступить от него в особом случае.',
    "Yangi qoida faqat bundan keyin yaratiladigan zakazlarga qo'llanadi — eski zakazlar o'z qoidasi bilan qoladi. Shu bo'limda yana ikki tanlov bor: «Qoida nimaga qo'llanadi» (faqat avansga yoki hamma to'langan summaga) va «Avans miqdori» (avans — birinchi to'lov yoki zakazning foizi). Bekor qilishda tizim summani o'zi hisoblab ko'rsatadi.":
        'Новое правило применяется только к заказам, созданным после этого, — старые заказы остаются со своим правилом. В этом разделе ещё два выбора: «К чему применяется правило» (только к авансу или ко всей оплаченной сумме) и «Размер аванса» (аванс — первая оплата или процент от заказа). При отмене система сама считает и показывает сумму.',
    'Jadvalning har qatori: «kamida shuncha kun qolsa — shuncha foiz qaytadi». Oxirgi qator — qolgan hamma holat.':
        'Каждая строка таблицы: «если осталось не меньше стольких дней — возвращается такой процент». Последняя строка — все остальные случаи.',
}
