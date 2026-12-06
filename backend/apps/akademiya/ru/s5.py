"""s5.py — ruscha tarjima (apps/akademiya/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    'Mijoz: «Ertaga kelib avans beraman», deb ketdi. Zakaz qachongacha uning nomida turadi?':
        'Клиент ушёл со словами: «Завтра приду и внесу аванс». До какого времени заказ будет на её имя?',
    "To'y kunigacha — zakaz yozildi-ku":
        'До дня свадьбы — заказ ведь записан',
    "Yo'q: avanssiz zakaz faqat {soat} soat turadi. Aniq vaqti zakaz kartasining tepasida yozilgan.":
        'Нет: заказ без аванса держится только {soat} ч. Точное время написано вверху карточки заказа.',
    "Kartada yozilgan vaqtgacha — {soat} soat; keyin o'zi bekor bo'ladi":
        'До времени, указанного в карточке, — {soat} ч; потом отменится сам',
    "To'g'ri: avans olinmasa, {soat} soatdan keyin tizim zakazni o'zi bekor qiladi. Mijozga shu vaqtni aniq ayting.":
        'Верно: если аванс не взят, через {soat} ч система сама отменит заказ. Назовите клиенту это время точно.',
    "Men o'zim bekor qilmagunimcha":
        'Пока я сама не отменю',
    "Tizim kutmaydi: {soat} soat o'tgach zakaz o'zi bekor bo'ladi — siz hech narsa bosmasangiz ham.":
        'Система не ждёт: через {soat} ч заказ отменится сам — даже если вы ничего не нажмёте.',
    "Muddat o'tdi, mijoz kelmadi — zakaz o'zi bekor bo'ldi. Libos bilan nima bo'ladi?":
        'Срок прошёл, клиент не пришёл — заказ отменился сам. Что будет с платьем?',
    'Baribir shu mijozga band turadi':
        'Всё равно останется занятым за этим клиентом',
    "Yo'q: bron bekor bo'lishi bilan libos bo'shaydi. Mijoz keyinroq kelsa, libos boshqaga ketgan bo'lishi mumkin.":
        'Нет: как только бронь отменена, платье освобождается. Если клиент придёт позже, платье может уже уйти другому.',
    "Bo'shaydi — o'sha kunlarga boshqa mijoz olishi mumkin":
        'Освободится — на эти дни его может взять другой клиент',
    "To'g'ri: vaqtinchalik bronning ma'nosi shu — va'da berib kelmagan mijoz libosni to'sib turmaydi.":
        'Верно: в этом и смысл временной брони — клиент, который пообещал и не пришёл, не держит платье.',
    "Tozalashga o'tadi":
        'Уйдёт на чистку',
    "Libos salondan chiqmagan — tozalash kerak emas. U shunchaki bo'shaydi.":
        'Платье не покидало салон — чистка не нужна. Оно просто освобождается.',
    "Mijoz libosni aniq olmoqchi. Bron o'zi bekor bo'lmasligi uchun nima qilinadi?":
        'Клиент точно хочет взять платье. Что сделать, чтобы бронь не отменилась сама?',
    "Mijoz so'z bersa yetarli":
        'Достаточно слова клиента',
    "Tizim so'zni bilmaydi. Bronni faqat avans mustahkamlaydi.":
        'Система не знает о словах. Бронь закрепляет только аванс.',
    "Sanani har kuni ko'chirib, muddatni uzaytiraman":
        'Буду каждый день переносить дату, продлевая срок',
    "Ishlamaydi: sana ko'chirilganda ham muddat o'sha-o'sha qoladi. Bronni faqat avans mustahkamlaydi.":
        'Не сработает: при переносе даты срок остаётся прежним. Бронь закрепляет только аванс.',
    "Avans olinadi — zakaz «Bron» holatiga o'tadi":
        'Берётся аванс — заказ переходит в статус «Бронь»',
    "To'g'ri: avans yozilishi bilan bron mustahkam bo'ladi va endi o'zi bekor bo'lmaydi.":
        'Верно: как только аванс записан, бронь становится надёжной и больше не отменяется сама.',
    "{MIJOZ_FIO} libos tanladi, lekin avans bermadi (#{h['raqam']}-zakaz). Zakazini oching: tepasida bron qachongacha turishi yozilgan. Shunga qarab, uchta savolga javob bering.":
        "{MIJOZ_FIO} выбрала платье, но аванс не внесла (заказ #{h['raqam']}). Откройте её заказ: вверху написано, до какого времени держится бронь. Исходя из этого, ответьте на три вопроса.",
    'Menyuda «Zakazlar» ni oching va mijozning zakazini bosing.':
        'Откройте в меню «Заказы» и нажмите на заказ клиента.',
    "Sarlavha yonida holat — «Vaqtinchalik». Uning ostida: «… gacha avans olinmasa, bron o'zi bekor bo'ladi».":
        'Рядом с заголовком статус — «Временные». Под ним: «Если до … не взять аванс, бронь отменится сама».',
    'Shu vaqt — mijozga aytadigan muddatingiz.':
        'Это время — срок, который вы называете клиенту.',
    'Sarlavhaga qarang: holat — «Vaqtinchalik», ostida esa bron qachongacha turishi yozilgan. Savollarga javob bering.':
        'Посмотрите на заголовок: статус — «Временные», а под ним написано, до какого времени держится бронь. Ответьте на вопросы.',
    "Avanssiz zakaz — vaqtinchalik bron: kartada yozilgan vaqtgacha turadi, keyin tizim uni o'zi bekor qiladi.":
        'Заказ без аванса — временная бронь: держится до времени, указанного в карточке, потом система отменяет её сама.',
    "Bekor bo'lgach libos bo'shaydi — o'sha kunlarga boshqa mijoz olishi mumkin.":
        'После отмены платье освобождается — на эти дни его может взять другой клиент.',
    "Bronni mustahkam qilishning yo'li bitta — avans: u yozilishi bilan zakaz «Bron» holatiga o'tadi va o'zi bekor bo'lmaydi.":
        'Закрепить бронь можно только одним способом — авансом: как только он записан, заказ переходит в статус «Бронь» и сам не отменяется.',
    'Zakazlar → zakaz kartasi':
        'Заказы → карточка заказа',
    "Mijoz libosni tanladi-yu, puli yonida yo'q ekan: «Ertaga kelaman», deydi. Zakazni yozib qo'ysangiz, libos unga band bo'ladi. Lekin u kelmasa-chi? Libos bekorga turib qolmasligi uchun tizimda muddat bor.":
        'Клиент выбрал платье, а денег с собой нет: «Приду завтра», — говорит. Если записать заказ, платье будет занято за ним. А если он не придёт? Чтобы платье не простаивало зря, в системе есть срок.',
    'Avanssiz bron qancha turishini mijozga aniq aytasiz va uni qanday mustahkamlashni bilasiz.':
        'Вы точно скажете клиенту, сколько держится бронь без аванса, и будете знать, как её закрепить.',
    "Avanssiz zakaz — vaqtinchalik bron: muddat o'tsa, tizim uni o'zi bekor qiladi va libos bo'shaydi. Muddat zakaz kartasida va Zakazlar ro'yxatida («avans … gacha») ko'rinib turadi. Mijoz kech qolayotgan bo'lsa — qo'ng'iroq qiling. Avans olingan zahoti bron mustahkamlanadi.":
        'Заказ без аванса — временная бронь: когда срок истекает, система сама её отменяет и платье освобождается. Срок виден в карточке заказа и в списке заказов («аванс до …»). Если клиент опаздывает — позвоните ему. Как только аванс взят, бронь закрепляется.',
    "Zakaz kartasining eng tepasiga qarang — muddat o'sha yerda.":
        'Посмотрите на самый верх карточки заказа — срок там.',
}
