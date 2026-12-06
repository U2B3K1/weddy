"""r8c.py — ruscha tarjima (apps/akademiya/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    'Libosni yuvish':
        'Стирка платья',
    "Mijoz libosni o'zi yuvmaydi va dazmollamaydi — buni salon qiladi.":
        'Клиент не стирает и не гладит платье сам — это делает салон.',
    "Kechikish jarimasini kuniga 50 000 so'm qildingiz. Buni shartnomaga alohida band qilib yozish kerakmi?":
        'Вы сделали штраф за просрочку 50 000 сум в день. Нужно ли вписывать это в договор отдельным пунктом?',
    'Ha — aks holda shartnomada chiqmaydi':
        'Да — иначе в договоре его не будет',
    "Shart emas: ijara muddati, to'lov, garov, jarima va avans qaytarish bandlari sozlamalardan o'zi yoziladi.":
        'Не нужно: пункты о сроке проката, оплате, залоге, штрафе и возврате аванса пишутся из настроек сами.',
    "Yo'q — jarima, garov va avans qaytarish bandlari sozlamadan o'zi yoziladi":
        'Нет — пункты о штрафе, залоге и возврате аванса пишутся из настроек сами',
    "To'g'ri: bu yerga faqat salonning o'z qo'shimcha qoidalari yoziladi. Ikki marta yozilsa, ular bir-biriga zid qolishi mumkin.":
        'Верно: сюда пишут только собственные дополнительные правила салона. Если написать дважды, пункты могут противоречить друг другу.',
    "Bir mijoz libosni uyda yuvib, buzib qo'ydi. Endi bu shartnomada aniq yozilsin. Yangi band qo'shing: sarlavha — «{SARLAVHA}», matn — «{MATN}»":
        'Один клиент постирал платье дома и испортил его. Теперь это должно быть чётко прописано в договоре. Добавьте новый пункт: заголовок — «{SARLAVHA}», текст — «{MATN}»',
    "Band saqlandi: «{bandlar[0]['sarlavha'] if bandlar else ''}». U har yangi shartnomada chiqadi.":
        "Пункт сохранён: «{bandlar[0]['sarlavha'] if bandlar else ''}». Он будет в каждом новом договоре.",
    'Band hali saqlanmagan: sarlavha va matnni yozib, «Tayyor» va pastdagi «Saqlash» ni bosing.':
        'Пункт ещё не сохранён: впишите заголовок и текст, нажмите «Готово» и «Сохранить» внизу.',
    "Menyuda «Sozlama» ni oching va «Shartnoma bandlari» bo'limiga kiring.":
        'Откройте в меню «Настройки» и перейдите в раздел «Пункты договора».',
    "«Band qo'shish» ni bosing, sarlavha va matnni yozing.":
        'Нажмите «Добавить пункт», впишите заголовок и текст.',
    '«Tayyor» ni, keyin pastdagi «Saqlash» ni bosing.':
        'Нажмите «Готово», затем «Сохранить» внизу.',
    "«Band qo'shish» ni bosing.":
        'Нажмите «Добавить пункт».',
    'Sarlavhani yozing: {SARLAVHA}.':
        'Впишите заголовок: {SARLAVHA}.',
    'Band matnini yozing: {MATN}':
        'Впишите текст пункта: {MATN}',
    "«Tayyor» ni bosing — band ro'yxatga tushadi.":
        'Нажмите «Готово» — пункт попадёт в список.',
    "Jarima, garov va avans qaytarish bandlari shartnomaga sozlamadan o'zi yoziladi. Bu yerga faqat salonning qo'shimcha qoidalari qo'shiladi — bir narsa ikki marta yozilsa, bandlar bir-biriga zid qolishi mumkin.":
        'Пункты о штрафе, залоге и возврате аванса пишутся в договор из настроек сами. Сюда добавляют только дополнительные правила салона — если написать одно и то же дважды, пункты могут противоречить друг другу.',
    'Sozlama → Shartnoma bandlari':
        'Настройки → Пункты договора',
    "Mijoz imzolaydigan shartnoma — tortishuvda sizning himoyangiz. Asosiy bandlarni tizim o'zi yozadi, salonning o'z qoidalarini esa siz qo'shasiz: ular har bir zakaz shartnomasida chiqadi.":
        'Договор, который подписывает клиент, — ваша защита в споре. Основные пункты система пишет сама, а собственные правила салона добавляете вы: они будут в договоре каждого заказа.',
    "Shartnomaga salonning o'z bandini qo'shasiz va qaysi bandlar avtomatik yozilishini bilasiz.":
        'Вы добавите в договор собственный пункт салона и будете знать, какие пункты пишутся автоматически.',
    "Band saqlandi: endi u har bir yangi shartnomada, avtomatik bandlardan keyin chiqadi. Shartnomani zakaz kartasidagi «Chop etish» bilan ko'rib tekshirishingiz mumkin. 15 tagacha band qo'shiladi; keraksizini «Tahrirlash» → «Bandni olib tashlash» bilan o'chirasiz. Rekvizitlar (salon nomi, manzil) — Sozlama → «Rekvizitlar» da.":
        'Пункт сохранён: теперь он будет в каждом новом договоре, после автоматических пунктов. Договор можно посмотреть и проверить кнопкой «Печать» в карточке заказа. Можно добавить до 15 пунктов; ненужный удаляют через «Редактировать» → «Удалить пункт». Реквизиты (название салона, адрес) — в Настройки → «Реквизиты».',
    'Shartnoma bandlari «Zakaz qoidalari» guruhining oxirida. Band avval «Tayyor», keyin «Saqlash» bilan saqlanadi.':
        'Пункты договора — в конце группы «Правила заказов». Пункт сохраняется сначала кнопкой «Готово», потом «Сохранить».',
}
