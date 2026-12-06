"""r9.py — ruscha tarjima (apps/akademiya/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "To'lov usuli tuzatildi. Endi tizim bo'yicha kassada qancha naqd bo'lishi kerak?":
        'Способ оплаты исправлен. Сколько наличных теперь должно быть в кассе по системе?',
    "Bu — tuzatishdan oldingi raqam. {som(XATO_SUMMA)} endi terminalga o'tdi: naqd {som(QOLDA)}.":
        'Это цифра до исправления. {som(XATO_SUMMA)} теперь перешло в терминал: наличных {som(QOLDA)}.',
    "To'g'ri: {som(TIZIMDA)} − {som(XATO_SUMMA)} = {som(QOLDA)} — sotuvchi sanagan pul bilan bir xil. Farq yo'qoldi.":
        'Верно: {som(TIZIMDA)} − {som(XATO_SUMMA)} = {som(QOLDA)} — столько же, сколько насчитал продавец. Расхождение исчезло.',
    "{som(XATO_SUMMA)} — terminalga o'tgan summa. Naqd esa {som(QOLDA)} qoldi.":
        '{som(XATO_SUMMA)} — сумма, перешедшая в терминал. А наличных осталось {som(QOLDA)}.',
    "Xuddi shunday xato ertasi kuni — smena yopilib bo'lgach — bilinsa-chi?":
        'А если такая же ошибка обнаружится на следующий день — когда смена уже закрыта?',
    "Endi hech narsa qilib bo'lmaydi":
        'Тогда уже ничего не сделать',
    "Qilsa bo'ladi: Kassa → «Smenalar tarixi» da smenani ochib, «Tuzatish» orqali sanalgan summa va izohni yozasiz.":
        'Можно: в Касса → «История смен» откройте смену и через «Исправить» впишите пересчитанную сумму и комментарий.',
    'Kassa → «Smenalar tarixi» → smena → «Tuzatish»: qayta sanalgan summa va izoh':
        'Касса → «История смен» → смена → «Исправить»: пересчитанная сумма и комментарий',
    "To'g'ri: yopilgan smenada to'lovning o'zi emas, smena natijasi tuzatiladi — sababi izohda, o'zgarish jurnalda qoladi.":
        'Верно: в закрытой смене исправляют не саму оплату, а итог смены — причина в комментарии, изменение остаётся в журнале.',
    "To'lovni o'chirib, qaytadan yozdiraman":
        'Удалю оплату и попрошу записать заново',
    "To'lov o'chirilmaydi — tizimda pul izsiz yo'qolmaydi. Yopilgan smena «Smenalar tarixi» da tuzatiladi.":
        'Оплата не удаляется — в системе деньги не исчезают бесследно. Закрытую смену исправляют в «История смен».',
    "{h['sotuvchi']} qo'ng'iroq qildi: «Kassada {som(QOLDA)} naqd bor, tizim esa {som(TIZIMDA)} deyapti. Terminal chekida {som(XATO_SUMMA)}lik to'lov turibdi — {BAND_FIO}, #{h['raqam']}-zakaz». Sababini toping va smena yopilmasidan tuzating.":
        "Звонит {h['sotuvchi']}: «В кассе {som(QOLDA)} наличными, а система показывает {som(TIZIMDA)}. На чеке терминала оплата на {som(XATO_SUMMA)} — {BAND_FIO}, заказ #{h['raqam']}». Найдите причину и исправьте до закрытия смены.",
    "To'lov topilmadi. «Qayta boshlash» ni bosing.":
        'Оплата не найдена. Нажмите «Начать заново».',
    "{som(XATO_SUMMA)}lik to'lov endi «Terminal» — summasi o'zgarmadi.":
        'Оплата на {som(XATO_SUMMA)} теперь «Терминал» — сумма не изменилась.',
    "To'lov usuli hali «Naqd» turibdi.":
        'Способ оплаты всё ещё «Наличные».',
    "To'lov noto'g'ri tuzatilgan: usul «Terminal», summa {som(XATO_SUMMA)} bo'lishi kerak.":
        'Оплата исправлена неверно: способ должен быть «Терминал», сумма {som(XATO_SUMMA)}.',
    'Tizimdagi naqd {som(QOLDA)} — kassadagi pul bilan teng.':
        'Наличные в системе — {som(QOLDA)}, равно деньгам в кассе.',
    "Tizim bo'yicha kassada hamon {som(naqd)}.":
        'По системе в кассе всё ещё {som(naqd)}.',
    "«Kassa» → «Smena hisoboti»: tizim bo'yicha naqd va terminal summalarini ko'ring.":
        '«Касса» → «Отчёт смены»: посмотрите суммы наличных и терминала по системе.',
    "«Pul harakatlari» da {som(XATO_SUMMA)}lik naqd to'lovni toping — u aslida terminaldan o'tgan.":
        'Найдите в «Движение денег» наличную оплату на {som(XATO_SUMMA)} — на самом деле она прошла через терминал.',
    "«Zakazlar» da {BAND_FIO}ning zakazini oching. «To'lovlar» dagi avans yonida «Tuzatish» ni bosing.":
        'Откройте в «Заказы» заказ клиента {BAND_FIO}. В «Оплаты» рядом с авансом нажмите «Исправить».',
    "To'lov usulini «Terminal» qiling, sababini yozing va «Tuzatishni saqlash» ni bosing.":
        'Сделайте способ оплаты «Терминал», напишите причину и нажмите «Сохранить исправление».',
    "Tizim bo'yicha: kassada naqd {som(TIZIMDA)}, terminal — 0. {h['sotuvchi']} esa {som(QOLDA)} naqd sanadi va terminal chekida {som(XATO_SUMMA)} bor. Demak {som(XATO_SUMMA)}lik to'lov noto'g'ri usul bilan yozilgan.":
        "По системе: наличных в кассе {som(TIZIMDA)}, терминал — 0. А {h['sotuvchi']} насчитала {som(QOLDA)} наличными, и на чеке терминала {som(XATO_SUMMA)}. Значит, оплата на {som(XATO_SUMMA)} записана не тем способом.",
    "«Pul harakatlari» da har bir to'lov usuli bilan turibdi. {som(XATO_SUMMA)} — «Naqd» deb yozilgan avans: aynan shu terminaldan o'tgan. Uni zakaz kartasida tuzatamiz.":
        'В «Движение денег» у каждой оплаты указан способ. {som(XATO_SUMMA)} — аванс, записанный как «Наличные»: именно он прошёл через терминал. Исправим его в карточке заказа.',
    "«To'lovlar» ro'yxatida avans {som(XATO_SUMMA)} — «Naqd». Yonidagi «Tuzatish» ni bosing.":
        'В списке «Оплаты» аванс {som(XATO_SUMMA)} — «Наличные». Нажмите рядом «Исправить».',
    "To'lov usulini «Terminal» ga o'zgartiring.":
        'Измените способ оплаты на «Терминал».',
    "Sababini yozing — u jurnalda qoladi va sotuvchiga ham boradi. Masalan: terminaldan o'tgan edi.":
        'Напишите причину — она останется в журнале и придёт продавцу. Например: прошло через терминал.',
    "Summa o'zgarmaydi. «Tuzatishni saqlash» ni bosing.":
        'Сумма не меняется. Нажмите «Сохранить исправление».',
    "To'lov usuli tuzatilgach, tizimdagi naqd shu summaga kamayadi, terminal esa shuncha ko'payadi — jami pul o'zgarmaydi.":
        'После исправления способа оплаты наличные в системе уменьшаются на эту сумму, а терминал увеличивается на столько же — общая сумма денег не меняется.',
    "Xato smena yopilgandan keyin bilinsa, to'lovning o'zi emas, smena natijasi tuzatiladi: Kassa → «Smenalar tarixi» → smena → «Tuzatish» — qayta sanalgan summa va izoh bilan.":
        'Если ошибка обнаружилась после закрытия смены, исправляют не саму оплату, а итог смены: Касса → «История смен» → смена → «Исправить» — с пересчитанной суммой и комментарием.',
    'Smena farqini tekshiramiz':
        'Проверяем расхождение смены',
    'Kassa → Smena hisoboti · zakaz kartasi':
        'Касса → Отчёт смены · карточка заказа',
    "Kassadagi pul tizimdagi raqam bilan to'g'ri kelmayapti. Bu har doim ham o'g'irlik emas — ko'pincha oddiy xato: to'lov boshqa usul bilan yozilgan yoki summa xato terilgan. Sababini topish uchun uchta raqam yetadi.":
        'Деньги в кассе не сходятся с цифрой в системе. Это не всегда кража — чаще обычная ошибка: оплата записана другим способом или сумма набрана неверно. Чтобы найти причину, хватит трёх цифр.',
    "Kassa farqining sababini topasiz va noto'g'ri yozilgan to'lovni tuzatasiz.":
        'Вы найдёте причину расхождения в кассе и исправите неправильно записанную оплату.',
    "Farq yo'qoldi, hech kim «kamomad» bilan qolmadi. Tartib doim bir xil: naqd, terminal va sotuvchi sanagan pulni solishtirasiz, «Pul harakatlari» dan shubhali to'lovni topasiz, zakaz kartasida tuzatasiz — sabab bilan. Tuzatish jurnalga yoziladi va sotuvchiga xabar boradi. Farq baribir qolsa — smena shu farq bilan yopiladi va u sotuvchining hisobida ko'rinadi.":
        'Расхождение исчезло, никто не остался с «недостачей». Порядок всегда один: сравниваете наличные, терминал и деньги, насчитанные продавцом, находите подозрительную оплату в «Движение денег», исправляете в карточке заказа — с причиной. Исправление пишется в журнал, продавцу приходит сообщение. Если расхождение всё же остаётся — смену закрывают с этим расхождением, и оно видно на счёте продавца.',
    "Naqd ko'p, terminal kam — demak qaysidir to'lov noto'g'ri usul bilan yozilgan. Uni «Pul harakatlari» dan toping.":
        'Наличных много, терминала мало — значит, какая-то оплата записана не тем способом. Найдите её в «Движение денег».',
}
