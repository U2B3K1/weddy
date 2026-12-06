"""s1.py — ruscha tarjima (apps/akademiya/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "Mijoz hozircha faqat so'rayapti: {sana_matni(dan)} kuni olib ketib, {sana_matni(gacha)} kuni qaytarish uchun 44-o'lchamdagi milliy libos bormi? Shu kunlarga bo'sh liboslarni ko'ring. Bu tekshiruv — zakaz hali yaratilmaydi.":
        'Клиент пока только спрашивает: есть ли национальное платье 44-го размера, чтобы забрать {sana_matni(dan)} и вернуть {sana_matni(gacha)}? Посмотрите, какие платья свободны на эти дни. Это проверка — заказ пока не создаётся.',
    'Mijozga qaysi libosni taklif qilasiz?':
        'Какое платье вы предложите клиенту?',
    "Atlas shu kunlarga band — uni boshqa mijoz bron qilgan. Shuning uchun u ro'yxatda yo'q.":
        'Atlas на эти дни занято — его забронировал другой клиент. Поэтому его нет в списке.',
    "Adras bo'sh, lekin 46-o'lcham. Mijozga 44-o'lcham kerak.":
        'Adras свободно, но это 46-й размер. Клиенту нужен 44-й.',
    'Avval liboslardan birini tanlang.':
        'Сначала выберите одно из платьев.',
    "To'g'ri: Zarbof — milliy, 44-o'lcham va shu kunlarga bo'sh.":
        'Верно: Zarbof — национальное, 44-й размер и свободно на эти дни.',
    "Menyuda «Kassa» ni oching va tepadagi bo'limlardan «Yangi zakaz» ni tanlang.":
        'В меню откройте «Касса» и выберите вверху раздел «Новый заказ».',
    'Kalendarda {sana_matni(dan)} va {sana_matni(gacha)} kunlarini bosing, keyin «Davom etish — liboslarni tanlash».':
        'В календаре нажмите {sana_matni(dan)} и {sana_matni(gacha)}, затем «Далее — выбор платьев».',
    "Tepadagi toifalardan «Milliy» ni, «O'lcham» ro'yxatidan 44 ni tanlang.":
        'Вверху выберите категорию «Milliy», а в списке «Размер» — 44.',
    "Ro'yxatda qolgan libos — shu kunlarga bo'sh va mijozga mos. Uning nomini shu yerda belgilang.":
        'Оставшееся в списке платье свободно на эти дни и подходит клиенту. Отметьте его название здесь.',
    "Zakazni saqlamang: mijoz hali qaror qilgani yo'q. Zakaz — keyingi darsda, mijoz ma'lumoti bilan.":
        'Не сохраняйте заказ: клиент ещё не решил. Заказ — в следующем уроке, с данными клиента.',
    'Sanalar tanlandi. «Davom etish — liboslarni tanlash» ni bosing.':
        'Даты выбраны. Нажмите «Далее — выбор платьев».',
    "Ro'yxatda faqat shu kunlarga bo'sh liboslar turibdi. Har birining toifasi va o'lchamiga qarang, keyin savolga javob bering.":
        'В списке только платья, свободные на эти дни. Посмотрите категорию и размер каждого, затем ответьте на вопрос.',
    "Ro'yxatda yo'q libos — shu kunlarga band. Bo'shlari ichidan mijoz so'ragan toifa va o'lchamga mos kelganini taklif qilasiz.":
        'Платья, которого нет в списке, на эти дни заняты. Из свободных вы предлагаете то, что подходит по категории и размеру, которые просит клиент.',
    "Libos bo'shmi?":
        'Платье свободно?',
    'Kassa → Yangi zakaz':
        'Касса → Новый заказ',
    "Salonga mijoz keldi: shanba kuni to'yi bor. Hali zakaz bermayapti — avval so'rayapti: o'sha kunlarga milliy libos bormi? Javob berish uchun bandlikni tekshiramiz.":
        'В салон пришёл клиент: в субботу свадьба. Заказ пока не делает — сначала спрашивает: есть ли на эти дни национальное платье? Чтобы ответить, проверим занятость.',
    "Mijoz so'ragan kunlarga qaysi libos bo'shligini bir daqiqada ayta olasiz.":
        'Вы за минуту скажете, какое платье свободно на дни, о которых спрашивает клиент.',
    "Siz faqat bandlikni tekshirdingiz: hech narsa saqlanmadi va libos hali band emas — boshqa sotuvchi uni olishi mumkin. Libos mijozga faqat zakaz bilan biriktiriladi, zakaz esa mijozning telefoni va ismisiz saqlanmaydi. Keyingi darsda shu yo'lni oxirigacha — mijoz ma'lumoti bilan — o'tamiz.":
        'Вы только проверили занятость: ничего не сохранено, и платье ещё не занято — его может взять другой продавец. Платье закрепляется за клиентом только заказом, а заказ без телефона и имени клиента не сохраняется. В следующем уроке пройдём этот путь до конца — с данными клиента.',
    "Liboslar ro'yxati sanaga bog'liq: avval kunlarni tanlang — tizim faqat shu kunlarga bo'sh liboslarni ko'rsatadi.":
        'Список платьев зависит от дат: сначала выберите дни — система покажет только платья, свободные на эти дни.',
}
