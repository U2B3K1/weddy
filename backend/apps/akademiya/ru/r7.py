"""r7.py — ruscha tarjima (apps/akademiya/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "Sotuvchi mijozga ro'yxatda yo'q chegirma — 25% — bermoqchi. Nima bo'ladi?":
        'Продавец хочет дать клиенту скидку, которой нет в списке, — 25%. Что будет?',
    "Tizim chegirmani darhol qo'llaydi":
        'Система сразу применит скидку',
    "Darhol faqat siz oldindan qo'shgan tayyor chegirmalar qo'llanadi. Ro'yxatda yo'g'i sizning tasdig'ingizga keladi.":
        'Сразу применяются только готовые скидки, которые вы добавили заранее. Скидка не из списка придёт вам на подтверждение.',
    "So'rov menga tasdiqqa keladi":
        'Запрос придёт мне на подтверждение',
    "To'g'ri: ro'yxatdagi chegirmani sotuvchi bir bosishda beradi, boshqasini esa siz tasdiqlaysiz.":
        'Верно: скидку из списка продавец даёт одним нажатием, а другую подтверждаете вы.',
    "Tizim bunday chegirmaga umuman yo'l qo'ymaydi":
        'Система вообще не допустит такую скидку',
    "Yo'l qo'yadi, lekin tasdiq bilan: so'rov sizga keladi va siz hal qilasiz.":
        'Допустит, но с подтверждением: запрос придёт вам, и решите вы.',
    "Iyun–avgust — to'y mavsumi: shu kunlarga olinadigan liboslar 20% qimmat bo'lishi kerak. Qanday qilasiz?":
        'Июнь–август — свадебный сезон: платья, которые берут на эти дни, должны стоить на 20% дороже. Как это сделать?',
    'Har libosning narxini 20% oshirib chiqaman, kuzda qaytaraman':
        'Подниму цену каждого платья на 20%, осенью верну',
    "Buning keragi yo'q: «Mavsumiy narx» qoidasi ustamani zakazga o'zi qo'shadi, libos narxi o'zgarmaydi.":
        'Это не нужно: правило «Сезонная цена» само добавит наценку к заказу, цена платья не меняется.',
    "«Mavsumiy narx» ni yoqib, iyun–avgustga 20% ustama qoidasini qo'shaman":
        'Включу «Сезонная цена» и добавлю правило наценки 20% на июнь–август',
    "To'g'ri: ustama olib ketish kuniga qarab o'zi qo'shiladi. Bir kunga ikki qoida to'g'ri kelsa — kattasi olinadi.":
        'Верно: наценка добавляется сама по дню выдачи. Если на один день приходятся два правила — берётся большее.',
    "Sotuvchilarga aytaman: zakazda narxni qo'lda oshirsin":
        'Скажу продавцам вручную поднимать цену в заказе',
    "Odam unutadi yoki adashadi. «Mavsumiy narx» qoidasi buni har zakazda o'zi qiladi.":
        'Человек забудет или ошибётся. Правило «Сезонная цена» делает это само в каждом заказе.',
    "Mijoz «KELIN10» promokodi bilan keldi va ustiga «Doimiy mijoz» chegirmasini ham so'rayapti. Standart sozlamada nima bo'ladi?":
        'Клиент пришёл с промокодом «KELIN10» и просит сверху ещё скидку «Постоянный клиент». Что будет при стандартных настройках?',
    "Ikkalasi qo'shilib, 20% bo'ladi":
        'Они сложатся, будет 20%',
    "Standart holatda qo'shilmaydi: bittasi tanlanadi. Birga berish uchun «Promokod va qo'shimcha chegirma birga» ni yoqasiz.":
        'По умолчанию не складываются: выбирается одна. Чтобы давать вместе, включите «Промокод вместе с дополнительной скидкой».',
    'Bittasi tanlanadi — salon ikki marta chegirma bermaydi':
        'Выбирается одна — салон не даёт скидку дважды',
    "To'g'ri. Ikkalasini birga bermoqchi bo'lsangiz — Promokodlar bo'limida «Promokod va qo'shimcha chegirma birga» ni yoqasiz.":
        'Верно. Если хотите давать обе вместе — в разделе «Промокоды» включите «Промокод вместе с дополнительной скидкой».',
    'Tizim zakazni saqlamaydi':
        'Система не сохранит заказ',
    'Zakaz saqlanadi — faqat ikki chegirmadan bittasi tanlanadi.':
        'Заказ сохраняется — просто из двух скидок выбирается одна.',
    "Sotuvchilar doimiy mijozlarga chegirma berish uchun har safar sizga qo'ng'iroq qilyapti. Tayyor chegirma qo'shing: nomi «{NOM}», {FOIZ}% — shundan keyin ular uni o'zlari bera oladi.":
        'Продавцы каждый раз звонят вам, чтобы дать скидку постоянному клиенту. Добавьте готовую скидку: название «{NOM}», {FOIZ}% — после этого они смогут давать её сами.',
    "Tayyor chegirma qo'shildi: «{mos.nomi}» · {FOIZ}%.":
        'Готовая скидка добавлена: «{mos.nomi}» · {FOIZ}%.',
    "Chegirma qo'shilgan, lekin {FOIZ}% emas. Turi «Foiz, %», qiymati {FOIZ} bo'lishi kerak.":
        'Скидка добавлена, но не {FOIZ}%. Вид — «Процент, %», значение — {FOIZ}.',
    "Tayyor chegirma hali qo'shilmagan.":
        'Готовая скидка ещё не добавлена.',
    "Menyuda «Sozlama» ni oching va «Tayyor chegirmalar» bo'limiga kiring.":
        'Откройте в меню «Настройки» и перейдите в раздел «Готовые скидки».',
    "«Chegirma qo'shish» ni bosing.":
        'Нажмите «Добавить скидку».',
    "Nomiga «{NOM}» deb yozing, turi «Foiz, %» tursin, qiymatiga {FOIZ} yozing va «Qo'shish» ni bosing.":
        'В название впишите «{NOM}», вид оставьте «Процент, %», в значение впишите {FOIZ} и нажмите «Добавить».',
    'Pastdagi uchta savolga javob bering.':
        'Ответьте на три вопроса ниже.',
    "Nomini yozing: {NOM}. Sotuvchi zakazda aynan shu nomni ko'radi.":
        'Впишите название: {NOM}. Именно это название продавец увидит в заказе.',
    'Turi «Foiz, %» turibdi. Qiymatini yozing: {FOIZ}.':
        'Вид «Процент, %» уже стоит. Впишите значение: {FOIZ}.',
    "Ro'yxatdagi (tayyor) chegirmani sotuvchi tasdiqsiz, bir bosishda beradi. Ro'yxatda yo'q chegirmani ham so'rashi mumkin — lekin u sizga tasdiqqa keladi.":
        'Скидку из списка (готовую) продавец даёт без подтверждения, одним нажатием. Может запросить и скидку не из списка — но она придёт вам на подтверждение.',
    "Mavsumda narxlarni qo'lda oshirmaysiz: «Mavsumiy narx» da sanalar oralig'iga ustama qoidasi qo'shiladi. U zakazga olib ketish kuniga qarab o'zi qo'shiladi.":
        'В сезон вы не поднимаете цены вручную: в «Сезонная цена» добавляют правило наценки на диапазон дат. Оно само добавляется к заказу по дню выдачи.',
    "Promokod va chegirma standart holatda qo'shilmaydi: bittasi tanlanadi. Birga berish kerak bo'lsa — Promokodlar bo'limida alohida yoqiladi.":
        'Промокод и скидка по умолчанию не складываются: выбирается одна. Если нужно давать вместе — это отдельно включается в разделе «Промокоды».',
    'Narx: chegirma, promokod, mavsumiy ustama':
        'Цена: скидка, промокод, сезонная наценка',
    'Sozlama → Narx va chegirma':
        'Настройки → Цены и скидки',
    "Narxni kim o'zgartira oladi? Agar har chegirma uchun sizga qo'ng'iroq qilinsa — mijoz kutadi; agar sotuvchi xohlaganicha chegirma bersa — foyda ketadi. Tizimda buning o'rtasi bor: chegaralarni bir marta siz belgilaysiz.":
        'Кто может менять цену? Если ради каждой скидки звонят вам — клиент ждёт; если продавец даёт скидки как хочет — уходит прибыль. В системе есть середина: границы один раз задаёте вы.',
    "Tayyor chegirma qo'sha olasiz va narxni o'zgartiradigan uch vositani bir-biridan ajratasiz.":
        'Вы сможете добавить готовую скидку и будете различать три инструмента, меняющие цену.',
    "Uch vosita: «Tayyor chegirmalar» — sotuvchi tasdiqsiz beradi (hozir «{NOM}» ni qo'shdingiz), ro'yxatda yo'g'i sizga tasdiqqa keladi; «Promokodlar» — aksiya yoki salonchi kodi, standart holatda chegirma bilan qo'shilmaydi; «Mavsumiy narx» — to'y mavsumidagi ustama, zakazga olib ketish kuniga qarab o'zi qo'shiladi. Uchalasi ham «Sozlama → Narx va chegirma» da.":
        'Три инструмента: «Готовые скидки» — продавец даёт без подтверждения (сейчас вы добавили «{NOM}»), скидка не из списка приходит вам на подтверждение; «Промокоды» — код акции или свадебного агента, по умолчанию не складывается со скидкой; «Сезонная цена» — наценка в свадебный сезон, добавляется к заказу сама по дню выдачи. Все три — в «Настройки → Цены и скидки».',
    "Sotuvchi tasdiqsiz bera oladigan chegirmalar «Sozlama → Tayyor chegirmalar» da qo'shiladi.":
        'Скидки, которые продавец может давать без подтверждения, добавляют в «Настройки → Готовые скидки».',
}
