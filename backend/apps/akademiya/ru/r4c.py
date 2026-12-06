"""r4c.py — ruscha tarjima (apps/akademiya/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    'Chilonzordagi planshetda sotuvchi zakaz oldi. Zakaz qaysi filialga yoziladi?':
        'Продавец принял заказ на планшете в Chilonzor. В какой филиал запишется заказ?',
    "Sotuvchi har safar o'zi tanlaydi":
        'Продавец каждый раз выбирает сам',
    "Tanlamaydi: zakaz qurilmaga qarab yoziladi — adashib boshqa filialga yozib qo'yish xavfi yo'q.":
        'Не выбирает: заказ записывается по устройству — риска по ошибке записать в другой филиал нет.',
    "Planshet qaysi filialga biriktirilgan bo'lsa — o'shanga":
        'В тот филиал, к которому привязан планшет',
    "To'g'ri: planshetni filialga Sozlama → «Qurilmalar va parol» → «Filial» bilan bir marta biriktirasiz.":
        'Верно: планшет привязывают к филиалу один раз — Настройки → «Устройства и пароль» → «Филиал».',
    'Har doim asosiy salonga':
        'Всегда в основной салон',
    "Yo'q: zakaz planshet biriktirilgan filialga yoziladi.":
        'Нет: заказ записывается в филиал, к которому привязан планшет.',
    "Chilonzorda ikkinchi do'kon ochdingiz. Uni filial qilib qo'shing: nomi — {NOMI}, manzili — {MANZIL}. U yerda o'z kassasi bo'ladi: «Har filialda alohida kassa» ni yoqing.":
        'Вы открыли второй магазин в Chilonzor. Добавьте его как филиал: название — {NOMI}, адрес — {MANZIL}. Там будет своя касса: включите «Отдельная касса в каждом филиале».',
    "Filial qo'shildi: {f.nomi if f else ''}.":
        "Филиал добавлен: {f.nomi if f else ''}.",
    "Filial hali qo'shilmagan.":
        'Филиал ещё не добавлен.',
    "Har filialda alohida kassa yoqildi — har filial o'z smenasini ochadi.":
        'Отдельная касса в каждом филиале включена — каждый филиал открывает свою смену.',
    "«Har filialda alohida kassa» hali o'chiq. Uni yoqib, pastdagi «Saqlash» ni bosing.":
        '«Отдельная касса в каждом филиале» ещё выключена. Включите её и нажмите «Сохранить» внизу.',
    "Menyuda «Sozlama» ni oching va «Filiallar» bo'limiga kiring.":
        'Откройте в меню «Настройки» и перейдите в раздел «Филиалы».',
    "«Filial qo'shish» ni bosing, nomi — {NOMI}, manzili — {MANZIL}. «Qo'shish» ni bosing.":
        'Нажмите «Добавить филиал», название — {NOMI}, адрес — {MANZIL}. Нажмите «Добавить».',
    'Pastda chiqqan «Har filialda alohida kassa» ni yoqing va «Saqlash» ni bosing.':
        'Включите появившуюся внизу «Отдельная касса в каждом филиале» и нажмите «Сохранить».',
    "«Filial qo'shish» ni bosing.":
        'Нажмите «Добавить филиал».',
    'Filial nomini yozing: {NOMI}.':
        'Впишите название филиала: {NOMI}.',
    'Manzilini yozing: {MANZIL}. U shartnoma va hisobotlarda chiqadi.':
        'Впишите адрес: {MANZIL}. Он появится в договорах и отчётах.',
    "Filial paydo bo'ldi va pastda yangi tanlov chiqdi. «Har filialda alohida kassa» ni yoqing.":
        'Филиал появился, а внизу — новый выбор. Включите «Отдельная касса в каждом филиале».',
    "Zakaz qaysi filialga yozilishini sotuvchi tanlamaydi: planshet qaysi filialga biriktirilgan bo'lsa — o'shanga. Biriktirish bir marta qilinadi: Sozlama → «Qurilmalar va parol» → «Filial».":
        'В какой филиал записать заказ, продавец не выбирает: в тот, к которому привязан планшет. Привязывают один раз: Настройки → «Устройства и пароль» → «Филиал».',
    'Sozlama → Filiallar':
        'Настройки → Филиалы',
    "Salon kengaydi — ikkinchi do'kon ochildi. Endi har zakaz, har libos va har so'm qaysi do'konniki ekanini bilish kerak. Buning uchun filial bir marta qo'shiladi, qolganini tizim o'zi ajratadi.":
        'Салон вырос — открылся второй магазин. Теперь нужно знать, к какому магазину относится каждый заказ, каждое платье и каждый сум. Для этого филиал добавляют один раз, остальное система разделит сама.',
    "Filial qo'shasiz, unga alohida kassa ochasiz va zakaz qaysi filialga yozilishini bilasiz.":
        'Вы добавите филиал, откроете для него отдельную кассу и будете знать, в какой филиал записывается заказ.',
    "Filial qo'shildi va har filialning o'z kassasi bor: smena har birida alohida ochiladi va yopiladi. Endi ikki ish qoladi: filialdagi planshetni Sozlama → «Qurilmalar va parol» → «Filial» bilan unga biriktirish va liboslarni filiallarga taqsimlash (libos kartasidagi «Filial»). Hisobotlar va Dashboard filial bo'yicha ham ko'rsatadi. Filiallar soni tarifga bog'liq.":
        'Филиал добавлен, и у каждого филиала своя касса: смену открывают и закрывают в каждом отдельно. Осталось два дела: привязать планшет филиала через Настройки → «Устройства и пароль» → «Филиал» и распределить платья по филиалам («Филиал» в карточке платья). Отчёты и Дашборд показывают данные и по филиалам. Число филиалов зависит от тарифа.',
    "Filiallar «Salon va xodimlar» guruhida. Alohida kassa tanlovi filial qo'shilgandan keyin chiqadi.":
        'Филиалы — в группе «Салон и сотрудники». Выбор отдельной кассы появляется после добавления филиала.',
}
