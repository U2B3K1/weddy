"""s10.py — ruscha tarjima (apps/akademiya/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    'Mijoz {som(GAROV)} garov bergan edi. Qaytarish rasmiylashtirildi. Unga qancha pul qaytarasiz?':
        'Клиент дал залог {som(GAROV)}. Возврат оформлен. Сколько денег вы ему вернёте?',
    'Garovning hammasi qaytmaydi: {KUN} kun kechikkani uchun {som(JARIMA)} jarima undan ushlandi.':
        'Залог возвращается не весь: за просрочку (дней: {KUN}) из него удержан штраф {som(JARIMA)}.',
    "To'g'ri: {som(GAROV)} garov − {som(JARIMA)} jarima = {som(QAYTADI)}. Tizim buni o'zi hisoblab, ekranda ko'rsatdi.":
        'Верно: залог {som(GAROV)} − штраф {som(JARIMA)} = {som(QAYTADI)}. Система посчитала это сама и показала на экране.',
    'Hech narsa':
        'Ничего',
    'Jarima {som(JARIMA)}, garov esa {som(GAROV)} — farqi {som(QAYTADI)} mijozga qaytadi.':
        'Штраф {som(JARIMA)}, а залог {som(GAROV)} — разница {som(QAYTADI)} возвращается клиенту.',
    "Boshqa mijoz 3 kun kechikdi: jarima {som(3 * KUNLIK)}, garovi esa {som(GAROV)}. Yetmagan {som(3 * KUNLIK - GAROV)} nima bo'ladi?":
        'Другой клиент опоздал на 3 дня: штраф {som(3 * KUNLIK)}, а залог {som(GAROV)}. Что будет с недостающими {som(3 * KUNLIK - GAROV)}?',
    "Kechiriladi — garovdan ortig'i olinmaydi":
        'Прощается — сверх залога не берут',
    "Kechirilmaydi: garov yetmasa, qolganini mijoz qo'shimcha to'laydi.":
        'Не прощается: если залога не хватает, остальное клиент доплачивает.',
    "Mijoz hozir to'laydi; to'lamasa — tizim uni qarz deb yozadi":
        'Клиент платит сейчас; если не заплатит — система запишет это как долг',
    "To'g'ri: «hozir to'landi» belgilanmasa, summa mijozning qarzi bo'lib qoladi — zakaz yopilmaydi va u «Qarzdorlar» da turadi.":
        'Верно: если не отметить «оплачено сейчас», сумма остаётся долгом клиента — заказ не закрывается, и клиент числится в «Должники».',
    'Sotuvchining hisobidan ushlanadi':
        'Удерживается из денег продавца',
    'Sizdan ushlanmaydi: bu mijozning qarzi. Tizim uni mijoz nomiga yozadi.':
        'С вас не удерживают: это долг клиента. Система записывает его на имя клиента.',
    "{MIJOZ_FIO} libosni kecha qaytarishi kerak edi — bugun olib keldi (#{h['raqam']}-zakaz). Libos butun. Qaytarishni rasmiylashtiring: jarimani tizim o'zi hisoblaydi.":
        "{MIJOZ_FIO} должна была вернуть платье вчера — принесла сегодня (заказ #{h['raqam']}). Платье целое. Оформите возврат: штраф система посчитает сама.",
    "Kechikish {KUN} kun — jarima {som(JARIMA)}: tizim o'zi hisobladi.":
        'Просрочка — дней: {KUN}, штраф {som(JARIMA)}: система посчитала сама.',
    "Jarima {som(akt.jarima)} deb yozilgan. Libos butun edi — faqat kechikish jarimasi {som(JARIMA)} bo'lishi kerak. «Jarima» maydoniga qo'lda hech narsa yozilmaydi.":
        'Записан штраф {som(akt.jarima)}. Платье было целым — должен быть только штраф за просрочку {som(JARIMA)}. В поле «Штраф» вручную ничего не пишут.',
    'Jarima garovdan ushlandi, mijozga {som(QAYTADI)} qaytadi.':
        'Штраф удержан из залога, клиенту возвращается {som(QAYTADI)}.',
    "Jarima garovdan to'g'ri ushlanmagan.":
        'Штраф удержан из залога неправильно.',
    'Menyuda «Zakazlar» ni oching: kechikkan zakaz qizil «1 kun kechikdi» belgisi bilan turibdi. Uni oching.':
        'Откройте в меню «Заказы»: просроченный заказ стоит с красной отметкой «просрочено на 1 день». Откройте его.',
    "«Qaytarish» bo'limida tizim yozgan: «Kechikish: {KUN} kun · avtomatik jarima {som(JARIMA)}».":
        'В разделе «Возврат» система написала: «Просрочка: {KUN} дн. · автоштраф {som(JARIMA)}».',
    "«Holat tekshiruvi» — «Butun», «Jarima» maydoni bo'sh qoladi (u faqat libosga zarar yetganda to'ldiriladi).":
        '«Проверка состояния» — «Целое», поле «Штраф» остаётся пустым (его заполняют, только если платье повреждено).',
    '«Qaytarishni rasmiylashtirish» ni bosing.':
        'Нажмите «Оформить возврат».',
    "Kechikkan zakaz ro'yxatda qizil «{KUN} kun kechikdi» belgisi bilan turibdi — bu {MIJOZ_FIO}. Uni oching.":
        'Просроченный заказ стоит в списке с красной отметкой «просрочено на {KUN} дн.» — это {MIJOZ_FIO}. Откройте его.',
    "Tizim kechikishni o'zi sanadi: {KUN} kun · jarima {som(JARIMA)}. Libos butun — «Jarima» maydoniga hech narsa yozmaysiz. «Qaytarishni rasmiylashtirish» ni bosing.":
        'Система сама посчитала просрочку: {KUN} дн. · штраф {som(JARIMA)}. Платье целое — в поле «Штраф» ничего не пишете. Нажмите «Оформить возврат».',
    "Jarima garovdan ushlanadi: mijozga garov − jarima qaytariladi. Tizim summani o'zi hisoblab, ekranda ko'rsatadi.":
        'Штраф удерживается из залога: клиенту возвращают залог минус штраф. Система сама считает сумму и показывает её на экране.',
    "Jarima garovdan katta bo'lsa, yetmagan qismini mijoz hozir to'laydi. To'lamasa — tizim uni qarz deb yozadi va mijoz «Qarzdorlar» ro'yxatida turadi.":
        'Если штраф больше залога, недостающую часть клиент платит сейчас. Если не заплатит — система запишет это как долг, и клиент будет в списке «Должники».',
    'Kechikkan zakaz':
        'Просроченный заказ',
    'Libos kecha qaytishi kerak edi. Tizim buni unutmaydi: zakaz qizil belgi bilan turadi, sizga va rahbarga eslatma boradi. Mijoz keldi — endi jarima masalasi. Uni siz emas, salon qoidasi hal qiladi.':
        'Платье должны были вернуть вчера. Система об этом не забывает: заказ стоит с красной отметкой, вам и руководителю приходит напоминание. Клиент пришёл — теперь вопрос штрафа. Решаете его не вы, а правило салона.',
    'Kechikkan libosni qabul qilasiz va jarima qayerdan, qancha ushlanishini mijozga tushuntira olasiz.':
        'Вы примете просроченное платье и сможете объяснить клиенту, откуда и сколько удерживается штраф.',
    "Qaytarish rasmiylashtirildi: tizim kechikkan kunni o'zi sanadi, {som(JARIMA)} jarimani garovdan ushladi va mijozga {som(QAYTADI)} qaytarishni aytdi. Siz hech narsa hisoblamadingiz — shuning uchun mijoz bilan tortishuv ham yo'q: kunlik summa shartnomada yozilgan. Libos kechikayotgan kunlarda mijozga qo'ng'iroq qiling: bosh sahifadagi «Qo'ng'iroq qilish» ro'yxati shuni eslatadi. Agar salonda kechikish jarimasi o'chirilgan bo'lsa, tizim buni ochiq yozadi.":
        'Возврат оформлен: система сама посчитала дни просрочки, удержала из залога штраф {som(JARIMA)} и показала, что клиенту вернуть {som(QAYTADI)}. Вы ничего не считали — поэтому и спора с клиентом нет: сумма за день записана в договоре. Пока платье задерживается, звоните клиенту: об этом напомнит список «Позвонить» на главной. Если в салоне штраф за просрочку выключен, система прямо об этом напишет.',
    "Kechikkan zakaz ham oddiy qaytarish kabi rasmiylashtiriladi — jarimani tizim o'zi qo'shadi.":
        'Просроченный заказ оформляют так же, как обычный возврат, — штраф система добавит сама.',
}
