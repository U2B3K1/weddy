"""k3.py — ruscha tarjima (apps/akademiya/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    'Shu zakazdan salon qancha ishladi (daromad)?':
        'Сколько салон заработал на этом заказе (доход)?',
    "{som(AVANS)} — faqat avans. Ijara haqi to'liq: avans + qoldiq = {som(IJARA)}.":
        '{som(AVANS)} — только аванс. Плата за прокат полностью: аванс + остаток = {som(IJARA)}.',
    "To'g'ri: daromad — ijara haqi, ya'ni avans {som(AVANS)} + qoldiq {som(QOLDIQ)}.":
        'Верно: доход — плата за прокат, то есть аванс {som(AVANS)} + остаток {som(QOLDIQ)}.',
    'Garov {som(GAROV)} daromad emas — u mijozning puli va libos qaytganda qaytariladi. Daromad — {som(IJARA)}.':
        'Залог {som(GAROV)} — не доход: это деньги клиента, их возвращают, когда платье вернётся. Доход — {som(IJARA)}.',
    'Garov {som(GAROV)} — bu kimning puli?':
        'Залог {som(GAROV)} — чьи это деньги?',
    "Salonniki — libos uchun qo'shimcha to'lov":
        'Салона — доплата за платье',
    "Yo'q: garov to'lov emas. Libos butun qaytsa, mijozga to'liq qaytariladi.":
        'Нет: залог — не оплата. Если платье вернётся целым, его полностью возвращают клиенту.',
    'Mijozniki — libos butun qaytsa, qaytariladi':
        'Клиента — возвращается, если платье вернётся целым',
    "To'g'ri: garov seyfda saqlanadi. Faqat libosga zarar yetsa yoki kech qaytsa, jarima shundan ushlanadi.":
        'Верно: залог хранится в сейфе. Только если платье повреждено или возвращено с опозданием, из него удерживают штраф.',
    'Sotuvchiniki — xizmat haqi':
        'Продавца — плата за работу',
    'Garov hech kimning xizmat haqi emas — u mijozga qaytadigan pul.':
        'Залог — ничья не плата за работу, это деньги, которые вернутся клиенту.',
    'Avans nima?':
        'Что такое аванс?',
    'Garovning boshqa nomi':
        'Другое название залога',
    'Avans va garov — ikki xil pul. Avans — ijara haqining bir qismi, garov — kafolat (libos qaytganda qaytadi).':
        'Аванс и залог — два разных вида денег. Аванс — часть платы за прокат, залог — гарантия (возвращается, когда платье вернётся).',
    'Ijara haqining oldindan olingan qismi — bronni mustahkamlaydi':
        'Часть платы за прокат, взятая заранее, — закрепляет бронь',
    "To'g'ri: avans olingach libos shu mijozga band bo'ladi. Qolgani (qoldiq) libos berilayotganda olinadi.":
        'Верно: после аванса платье занято за этим клиентом. Остальное (остаток) берут при выдаче платья.',
    "Ijara haqi ustiga qo'shimcha to'lov":
        'Доплата сверх платы за прокат',
    "Avans qo'shimcha emas — u ijara haqining ichida: avans + qoldiq = ijara haqi.":
        'Аванс — не доплата, он внутри платы за прокат: аванс + остаток = плата за прокат.',
    "Libos mijozning qo'liga berilishidan oldin nima bo'lishi shart?":
        'Что обязательно должно быть до того, как платье отдадут клиенту в руки?',
    "Avans olingan bo'lsa yetarli":
        'Достаточно, что взят аванс',
    "Yetmaydi: tizim qoldiq to'lanmaguncha va garov olinmaguncha libosni berdirmaydi.":
        'Недостаточно: система не даст выдать платье, пока не оплачен остаток и не взят залог.',
    "Qoldiq to'liq to'langan va garov olingan":
        'Остаток оплачен полностью и взят залог',
    "To'g'ri: avval qoldiq, keyin garov — shundan keyingina libos beriladi.":
        'Верно: сначала остаток, потом залог — только после этого платье выдаётся.',
    'Faqat garov — qoldiqni qaytarganda oladi':
        'Только залог — остаток возьмёт при возврате',
    "Yo'q: ijara haqi libos berilguncha to'liq olinadi. Qaytarganda faqat garov bilan hisob-kitob qilinadi.":
        'Нет: плату за прокат берут полностью до выдачи платья. При возврате рассчитываются только по залогу.',
    "{MIJOZ_FIO}ning #{h['raqam']}-zakazini oching. Unda to'rt xil pul bor: ijara haqi, avans, qoldiq va garov. «To'lovlar» ro'yxatiga qarab, to'rtta savolga javob bering.":
        "Откройте заказ #{h['raqam']} клиента {MIJOZ_FIO}. В нём четыре вида денег: плата за прокат, аванс, остаток и залог. Посмотрите список «Оплаты» и ответьте на четыре вопроса.",
    "Varaqda «Jami» — ijara haqi. «To'lovlar» ro'yxatida avans va qoldiq alohida yozilgan — yig'indisi «Jami» ga teng.":
        '«Итого» в карточке — плата за прокат. В списке «Оплаты» аванс и остаток записаны отдельно — их сумма равна «Итого».',
    "Garov alohida qatorda va «saqlanmoqda» deb turibdi: u ijara haqiga qo'shilmaydi.":
        'Залог стоит отдельной строкой с пометкой «хранится»: к плате за прокат он не прибавляется.',
    "«To'lovlar» blokida uch qator bor. «Avans» {som(AVANS)} va «Qoldiq to'lov» {som(QOLDIQ)} — ikkalasi birga ijara haqi. «Garov» {som(GAROV)} alohida turibdi: «saqlanmoqda». Savollarga javob bering.":
        'В блоке «Оплаты» три строки. «Аванс» {som(AVANS)} и «Оплата остатка» {som(QOLDIQ)} — вместе это плата за прокат. «Залог» {som(GAROV)} стоит отдельно: «хранится». Ответьте на вопросы.',
    "Ijara haqi — libos uchun to'lov, salonning daromadi shu. Mijoz uni ikki bo'lib beradi: avans va qoldiq.":
        'Плата за прокат — оплата за платье, это и есть доход салона. Клиент вносит её в два приёма: аванс и остаток.',
    'Avans — ijara haqining oldindan olinadigan qismi. Avans olingach bron mustahkamlanadi: libos shu mijozga band.':
        'Аванс — часть платы за прокат, которую берут заранее. После аванса бронь закрепляется: платье занято за этим клиентом.',
    'Qoldiq — ijara haqining qolgan qismi. U libos berilayotgan kuni olinadi.':
        'Остаток — оставшаяся часть платы за прокат. Его берут в день выдачи платья.',
    "Garov — kafolat puli, u mijozniki: seyfda saqlanadi va libos butun qaytsa to'liq qaytariladi. Daromadga qo'shilmaydi; jarima bo'lsa, shundan ushlanadi.":
        'Залог — гарантийные деньги, они принадлежат клиенту: хранятся в сейфе и возвращаются полностью, если платье вернётся целым. В доход не входят; если есть штраф, его удерживают из залога.',
    "Berish tartibi: avval qoldiq to'liq to'lanadi, keyin garov olinadi — shundan keyingina libos beriladi. Tizim boshqacha berdirmaydi.":
        'Порядок выдачи: сначала полностью оплачивается остаток, потом берётся залог — только после этого платье выдают. Иначе система выдать не даст.',
    "To'rt xil pul: ijara, avans, qoldiq, garov":
        'Четыре вида денег: прокат, аванс, остаток, залог',
    "Bitta zakazda mijoz salonga uch marta pul beradi va bir marta qaytarib oladi. Bu pullarni aralashtirsangiz, kassa to'g'ri kelmaydi va mijoz bilan tortishuv chiqadi. Shuning uchun avval nomlarini aniq bilib olamiz.":
        'За один заказ клиент три раза даёт салону деньги и один раз получает обратно. Если перепутать эти деньги, касса не сойдётся и с клиентом выйдет спор. Поэтому сначала точно выучим их названия.',
    'Ijara haqi, avans, qoldiq va garovni bir-biridan ajratasiz va qaysi biri salon daromadi ekanini bilasiz.':
        'Вы будете различать плату за прокат, аванс, остаток и залог и знать, что из этого — доход салона.',
    "Formulasi oddiy: ijara haqi = avans + qoldiq — bu salon daromadi. Garov — alohida pul: mijozniki, seyfda turadi va libos butun qaytsa qaytariladi. Tizim garovni hech qachon tushumga qo'shmaydi — smena hisobotida ham, oylik foydada ham.":
        'Формула простая: плата за прокат = аванс + остаток — это доход салона. Залог — отдельные деньги: принадлежат клиенту, лежат в сейфе и возвращаются, если платье вернётся целым. Система никогда не добавляет залог к выручке — ни в отчёте смены, ни в месячной прибыли.',
    "Har bir pul haqida o'ylang: u salonda qoladimi yoki mijozga qaytadimi?":
        'Про каждые деньги думайте: они остаются в салоне или возвращаются клиенту?',
}
