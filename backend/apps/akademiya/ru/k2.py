"""k2.py — ruscha tarjima (apps/akademiya/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    'Bugun kim libosni olib ketadi?':
        'Кто сегодня забирает платье?',
    "To'g'ri: {MIJOZ_FIO} bugun olib ketadi — uning zakazi «bron» holatida.":
        'Верно: {MIJOZ_FIO} забирает сегодня — её заказ в статусе «бронь».',
    '{BAND_FIO} libosni allaqachon olgan — u bugun qaytaradi.':
        '{BAND_FIO} уже забрала платье — сегодня она его возвращает.',
    'Bugun hech kim olib ketmaydi':
        'Сегодня никто не забирает',
    'Ekranga qayta qarang: {MIJOZ_FIO} bugun olib ketadi.':
        'Посмотрите на экран ещё раз: {MIJOZ_FIO} забирает сегодня.',
    '{MIJOZ_FIO} kelganda undan ijara haqi uchun yana qancha olinadi?':
        'Сколько ещё взять с {MIJOZ_FIO} за прокат, когда она придёт?',
    '{som(AVANS)} — bu allaqachon olingan avans. Qolgani — {som(QOLDIQ)}.':
        '{som(AVANS)} — это уже полученный аванс. Осталось {som(QOLDIQ)}.',
    "To'g'ri: ijara {som(IJARA)}, avans {som(AVANS)} olingan — qoldiq {som(QOLDIQ)}.":
        'Верно: прокат {som(IJARA)}, аванс {som(AVANS)} получен — остаток {som(QOLDIQ)}.',
    '{som(IJARA)} — butun ijara haqi. Undan {som(AVANS)} avans olingan, qoldiq {som(QOLDIQ)}.':
        '{som(IJARA)} — вся плата за прокат. Из неё {som(AVANS)} получено авансом, остаток {som(QOLDIQ)}.',
    "Ekran tepasidagi qo'ng'iroqcha (🔔) yonida son chiqdi. Bu nima?":
        'Рядом с колокольчиком (🔔) вверху экрана появилось число. Что это?',
    "Tizim yangiliklari — o'qimasa ham bo'ladi":
        'Новости системы — можно не читать',
    "Yo'q: u yerda faqat ish — sizni kutayotgan zakaz, pul yoki qaror.":
        'Нет: там только работа — ждущие вас заказы, деньги или решения.',
    "Meni kutayotgan ishlar: bosilsa, kerakli joy o'zi ochiladi":
        'Дела, которые ждут меня: при нажатии нужное место откроется само',
    "To'g'ri: olib ketish, qaytarish, kechikkan zakaz, sizga topshirilgan pul — hammasi shu yerda va bosilsa o'sha joyga olib boradi.":
        'Верно: выдача, возврат, просроченный заказ, переданные вам деньги — всё здесь, и нажатие ведёт прямо туда.',
    'Tizimdagi xatolar soni':
        'Число ошибок в системе',
    'Xato emas — bu bugun sizdan kutilayotgan ishlar soni.':
        'Это не ошибки — это число дел, которых от вас ждут сегодня.',
    "Zakazlar ro'yxati va zakaz kartasiga":
        'в список заказов и карточку заказа',
    'Bosh sahifadagi «Bugungi ishlar» ga':
        'в «Дела на сегодня» на главной',
    'Ish kuni boshlandi. {qayerda} qarab, uchta savolga javob bering: bugun kim keladi va kimdan qancha pul olinadi.':
        'Рабочий день начался. Посмотрите {qayerda} и ответьте на три вопроса: кто сегодня придёт и с кого сколько взять.',
    'Menyuda «Zakazlar» ni oching.':
        'Откройте в меню «Заказы».',
    'Har zakazdagi belgiga qarang: «bugun olib ketadi», «bugun qaytaradi».':
        'Посмотрите на отметку в каждом заказе: «заберут сегодня», «вернут сегодня».',
    '{MIJOZ_FIO}ning zakazini oching: «Qoldiq» — libos berilayotganda olinadigan pul.':
        'Откройте заказ {MIJOZ_FIO}: «Остаток» — деньги, которые берут при выдаче платья.',
    'Menyuda «Dashboard» ni oching — bu sizning bosh sahifangiz.':
        'Откройте в меню «Дашборд» — это ваша главная страница.',
    '«Bugungi ishlar» jadvalida «Beriladi» va «Qaytadi» qatorlarini toping.':
        'Найдите в таблице «Дела на сегодня» строки «Выдача» и «Возврат».',
    "«Qoldiq» ustuni mijozdan yana qancha olinishini ko'rsatadi.":
        'Столбец «Остаток» показывает, сколько ещё взять с клиента.',
    "Avval tepaga qarang: qo'ng'iroqcha yonidagi son — sizni kutayotgan ishlar soni. Bosilsa, ro'yxati ochiladi va har biri kerakli joyga olib boradi.":
        'Сначала посмотрите наверх: число у колокольчика — количество ждущих вас дел. Нажмёте — откроется их список, и каждое ведёт в нужное место.',
    'Bu — faol zakazlar. Har birida belgi bor: «bugun olib ketadi» yoki «bugun qaytaradi» — bugun kim kelishi shundan bilinadi.':
        'Это активные заказы. У каждого есть отметка: «заберут сегодня» или «вернут сегодня» — по ней видно, кто сегодня придёт.',
    "Endi pulni ko'ramiz. {MIJOZ_FIO}ning zakazini oching.":
        'Теперь посмотрим деньги. Откройте заказ {MIJOZ_FIO}.',
    "Hisobga qarang: «To'langan» — olingan avans, «Qoldiq» — mijozdan yana olinadigan pul. Savollarga javob bering.":
        'Посмотрите на расчёт: «Оплачено» — полученный аванс, «Остаток» — деньги, которые ещё нужно взять с клиента. Ответьте на вопросы.',
    'Bu — bugungi ishlaringiz. «Beriladi» — mijoz libosni olib ketadi, «Qaytadi» — qaytaradi; yonidagi summa — mijozdan yana olinadigan qoldiq. Qarab chiqing va savollarga javob bering.':
        'Это ваши дела на сегодня. «Выдача» — клиент забирает платье, «Возврат» — возвращает; сумма рядом — остаток, который ещё нужно взять с клиента. Просмотрите и ответьте на вопросы.',
    'Bosh sahifa va bugungi ishlar':
        'Главная и дела на сегодня',
    'Bosh sahifa · Zakazlar':
        'Главная · Заказы',
    "Ertalab ilovani ochdingiz. Birinchi savol har doim bitta: bugun kim keladi? Kim libos olib ketadi, kim qaytaradi, kimdan pul olinadi — buni eslab yurish shart emas, tizim o'zi ko'rsatadi.":
        'Утром вы открыли приложение. Первый вопрос всегда один: кто сегодня придёт? Кто забирает платье, кто возвращает, с кого брать деньги — держать это в голове не нужно, система покажет сама.',
    "Ish kunini bugungi ishlar ro'yxatidan boshlaysiz: kim keladi va kimdan qancha olinishini bir qarashda aytasiz.":
        'Вы начнёте рабочий день со списка дел на сегодня: с одного взгляда скажете, кто придёт и с кого сколько взять.',
    "Kun shu ro'yxatdan boshlanadi. Sotuvchi va kassirda u bosh sahifada turadi, har qatorda keyingi amal tugmasi bor: «To'lov va berish», «Qabul qilish». Rahbar bosh sahifasida salon ko'rsatkichlarini ko'radi, bugungi ishlarni esa «Zakazlar» da. Ikkalasida ham qo'ng'iroqcha bir xil ishlaydi: son — sizni kutayotgan ishlar.":
        'День начинается с этого списка. У продавца и кассира он на главной, в каждой строке — кнопка следующего действия: «Оплата и выдача», «Принять». Руководитель на главной видит показатели салона, а дела на сегодня — в «Заказы». И там и там колокольчик работает одинаково: число — ждущие вас дела.',
    'Har zakazda uchta narsaga qarang: kim, bugun nima qiladi (oladi yoki qaytaradi) va qancha pul qolgan.':
        'В каждом заказе смотрите на три вещи: кто, что делает сегодня (забирает или возвращает) и сколько денег осталось.',
}
