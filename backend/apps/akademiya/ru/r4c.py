"""r4c.py — ruscha tarjima (apps/akademiya/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    'Chilonzordagi planshetda sotuvchi zakaz oldi. Zakaz qaysi filialga yoziladi?':
        'Продавец принял заказ на планшете в Chilonzor. В какой филиал запишется заказ?',
    "Sotuvchi har safar o'zi tanlaydi":
        'Продавец каждый раз выбирает сам',
    "Tanlamaydi: zakaz sotuvchi biriktirilgan filialga o'zi yoziladi — adashib boshqa filialga yozib qo'yish xavfi yo'q.":
        'Не выбирает: заказ сам записывается в филиал, к которому привязан продавец, — риска по ошибке записать в другой филиал нет.',
    "Sotuvchi qaysi filialga biriktirilgan bo'lsa — o'shanga":
        'В тот филиал, к которому привязан продавец',
    "To'g'ri: har sotuvchini Sozlama → «Xodimlar» → «Filial» bilan bir marta o'z filialiga biriktirasiz. Boshqa filial planshetida u ishlay olmaydi.":
        'Верно: каждого продавца один раз привязывают к его филиалу — Настройки → «Сотрудники» → «Филиал». На планшете другого филиала он работать не сможет.',
    'Har doim asosiy salonga':
        'Всегда в основной салон',
    "Yo'q: zakaz sotuvchi biriktirilgan filialga yoziladi.":
        'Нет: заказ записывается в филиал, к которому привязан продавец.',
    "Chilonzorda ikkinchi do'kon ochdingiz. Uni filial qilib qo'shing: nomi — {NOMI}, manzili — {MANZIL}. Keyin ikki savolga javob bering.":
        'Вы открыли второй магазин в Chilonzor. Добавьте его как филиал: название — {NOMI}, адрес — {MANZIL}. Затем ответьте на два вопроса.',
    "Siz Chilonzor filialining bugungi tushumi va zakazlarini alohida ko'rmoqchisiz. Qanday qilasiz?":
        'Вы хотите отдельно посмотреть сегодняшнюю выручку и заказы филиала Chilonzor. Как это сделать?',
    "Yuqori paneldagi filial tanlovidan «Chilonzor» ni tanlayman":
        'Выберу «Chilonzor» в выборе филиала на верхней панели',
    "To'g'ri: ro'yxatlar, kassa, Dashboard va hisobotlar shu filial bo'yicha ko'rinadi; «Barcha filiallar» — hammasi birga.":
        'Верно: списки, касса, Дашборд и отчёты показываются по этому филиалу; «Все филиалы» — всё вместе.',
    "Chilonzor uchun alohida rahbar akkaunti ochaman":
        'Открою отдельный аккаунт руководителя для Chilonzor',
    "Kerak emas: bitta akkauntdan har filialni tanlab ko'rasiz.":
        'Не нужно: из одного аккаунта вы выбираете и смотрите каждый филиал.',
    "Hisobotni Excelga olib, qo'lda ajrataman":
        'Выгружу отчёт в Excel и разделю вручную',
    "Shart emas: tizim o'zi ajratadi — yuqori panelda filialni tanlang.":
        'Не обязательно: система разделяет сама — выберите филиал на верхней панели.',
    "Filiallar mustaqil: har birining o'z kassasi, liboslari, zakazlari va mijozlari bor. Narx, kategoriya va sozlamalar — umumiy. Rahbar hammasini bitta akkauntdan, yuqori paneldagi filial tanlovi bilan kuzatadi.":
        'Филиалы независимы: у каждого своя касса, платья, заказы и клиенты. Цены, категории и настройки — общие. Руководитель следит за всем из одного аккаунта через выбор филиала на верхней панели.',
    "Filial qo'shildi: {f.nomi if f else ''}.":
        "Филиал добавлен: {f.nomi if f else ''}.",
    "Filial hali qo'shilmagan.":
        'Филиал ещё не добавлен.',
    "Menyuda «Sozlama» ni oching va «Filiallar» bo'limiga kiring.":
        'Откройте в меню «Настройки» и перейдите в раздел «Филиалы».',
    "«Filial qo'shish» ni bosing, nomi — {NOMI}, manzili — {MANZIL}. «Qo'shish» ni bosing.":
        'Нажмите «Добавить филиал», название — {NOMI}, адрес — {MANZIL}. Нажмите «Добавить».',
    "«Filial qo'shish» ni bosing.":
        'Нажмите «Добавить филиал».',
    'Filial nomini yozing: {NOMI}.':
        'Впишите название филиала: {NOMI}.',
    'Manzilini yozing: {MANZIL}. U shartnoma va hisobotlarda chiqadi.':
        'Впишите адрес: {MANZIL}. Он появится в договорах и отчётах.',
    "Zakaz qaysi filialga yozilishini sotuvchi tanlamaydi: u qaysi filialga biriktirilgan bo'lsa — o'shanga; boshqa filial planshetida u ishlay olmaydi. Biriktirish bir marta qilinadi: Sozlama → «Xodimlar» → «Filial».":
        'В какой филиал записать заказ, продавец не выбирает: в тот, к которому он привязан; на планшете другого филиала он работать не сможет. Привязывают один раз: Настройки → «Сотрудники» → «Филиал».',
    "Haqiqiy salonda yangi filialni platforma egasi qo'shadi va uning login-parolini beradi — shu login bilan kirgan planshet filialga qotiriladi. Akademiyada mashq uchun filialni o'zingiz qo'shasiz.":
        'В настоящем салоне новый филиал добавляет владелец платформы и выдаёт его логин и пароль — планшет, вошедший с этим логином, закрепляется за филиалом. В Академии для тренировки вы добавляете филиал сами.',
    'Sozlama → Filiallar':
        'Настройки → Филиалы',
    "Salon kengaydi — ikkinchi do'kon ochildi. Endi har zakaz, har libos va har so'm qaysi do'konniki ekanini bilish kerak. Buning uchun filial bir marta qo'shiladi, qolganini tizim o'zi ajratadi.":
        'Салон вырос — открылся второй магазин. Теперь нужно знать, к какому магазину относится каждый заказ, каждое платье и каждый сум. Для этого филиал добавляют один раз, остальное система разделит сама.',
    "Filial qo'shasiz, zakaz qaysi filialga yozilishini va filialni qanday alohida kuzatishni bilasiz.":
        'Вы добавите филиал и будете знать, в какой филиал записывается заказ и как следить за филиалом отдельно.',
    "Filial qo'shildi va har filialning o'z kassasi bor: smena har birida alohida ochiladi va yopiladi. Endi ikki ish qoladi: har sotuvchi va kassirni Sozlama → «Xodimlar» → «Filial» bilan o'z filialiga biriktirish va liboslarni filiallarga taqsimlash (libos kartasidagi «Filial»). Yuqori paneldagi filial tanlovi bilan har filialni alohida ko'rasiz. Haqiqiy salonda yangi filialni platforma egasi qo'shadi va login-parolini beradi; filiallar soni tarifga bog'liq.":
        'Филиал добавлен, и у каждого филиала своя касса: смену открывают и закрывают в каждом отдельно. Осталось два дела: привязать каждого продавца и кассира к своему филиалу через Настройки → «Сотрудники» → «Филиал» и распределить платья по филиалам («Филиал» в карточке платья). Через выбор филиала на верхней панели вы видите каждый филиал отдельно. В настоящем салоне новый филиал добавляет владелец платформы и выдаёт логин и пароль; число филиалов зависит от тарифа.',
    "Filiallar «Salon va xodimlar» guruhida. Filial qo'shilgach, yuqori panelda filial tanlovi paydo bo'ladi.":
        'Филиалы — в группе «Салон и сотрудники». После добавления филиала на верхней панели появляется выбор филиала.',
}
