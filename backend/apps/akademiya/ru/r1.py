"""r1.py — ruscha tarjima (apps/akademiya/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "Saloningiz Libosa'ga endi ulandi. Qo'ng'iroqchadagi «Salonni sozlash» ro'yxatidan birinchi qadamni bajaring: rekvizitlarni kiriting. Yuridik nom: {YURIDIK}. Manzil: {MANZIL}.":
        'Ваш салон только что подключён к Libosa. Выполните первый шаг из списка «Настройка салона» в колокольчике: введите реквизиты. Юридическое название: {YURIDIK}. Адрес: {MANZIL}.',
    'Yuridik nom kiritildi va saqlandi.':
        'Юридическое название введено и сохранено.',
    'Yuridik nom hali saqlanmagan. Yozib, pastdagi «Saqlash» ni bosing.':
        'Юридическое название ещё не сохранено. Впишите его и нажмите «Сохранить» внизу.',
    'Manzil kiritildi — shartnomada chiqadi.':
        'Адрес введён — он появится в договоре.',
    'Manzil hali saqlanmagan. Yozib, pastdagi «Saqlash» ni bosing.':
        'Адрес ещё не сохранён. Впишите его и нажмите «Сохранить» внизу.',
    "Yuqori paneldagi qo'ng'iroqchani (🔔) bosing: tepasida «Salonni sozlash» ro'yxati bor.":
        'Нажмите колокольчик (🔔) на верхней панели: вверху — список «Настройка салона».',
    "«Salon rekvizitlarini kiriting» qadamini bosing — Sozlama ochiladi. «Rekvizitlar» bo'limiga kiring.":
        'Нажмите шаг «Введите реквизиты салона» — откроются Настройки. Перейдите в раздел «Реквизиты».',
    '«Yuridik nom» ga {YURIDIK}, «Manzil» ga {MANZIL} deb yozing.':
        'Впишите в «Юридическое название» {YURIDIK}, в «Адрес» — {MANZIL}.',
    'Pastda chiqqan «Saqlash» ni bosing.':
        'Нажмите появившуюся внизу кнопку «Сохранить».',
    "Yuqori paneldagi qo'ng'iroqchani bosing — tizim sizga nima qilish kerakligini shu yerda aytadi.":
        'Нажмите колокольчик на верхней панели — здесь система подсказывает, что нужно сделать.',
    "«Salonni sozlash»: to'rt qadamdan bittasi bajarilgan. Birinchisini bosing: «Salon rekvizitlarini kiriting».":
        '«Настройка салона»: выполнен один шаг из четырёх. Нажмите первый: «Введите реквизиты салона».',
    '«Yuridik nom» ga yozing: {YURIDIK}.':
        'Впишите в «Юридическое название»: {YURIDIK}.',
    '«Manzil» ga yozing: {MANZIL}.':
        'Впишите в «Адрес»: {MANZIL}.',
    "Boshlash ro'yxati":
        'Список для старта',
    "Qo'ng'iroqcha → Salonni sozlash → Sozlama":
        'Колокольчик → Настройка салона → Настройки',
    "Yangi salonda birinchi zakazgacha to'rtta ish bor. Ularni eslab yurish shart emas — tizim qo'ng'iroqchada ro'yxat qilib beradi va har birini bosganingizda kerakli joyga olib boradi.":
        'В новом салоне до первого заказа — четыре дела. Держать их в голове не нужно: система даёт список в колокольчике, и каждый пункт ведёт в нужное место.',
    'Yangi salonni ishga tushirish uchun nima qilish kerakligini bilasiz va birinchi qadamni bajarasiz.':
        'Вы будете знать, что нужно для запуска нового салона, и выполните первый шаг.',
    "Rekvizitlar saqlandi: endi ular har bir shartnoma va kvitansiyada chiqadi. Ro'yxatda yana uchta qadam bor: sotuvchilarni qo'shish va PIN berish, kategoriyalarni tekshirish, birinchi liboslarni rasmi va tannarxi bilan qo'shish. Hammasi bajarilgach ro'yxat o'zi yo'qoladi; oldinroq kerak bo'lmasa — «Yashirish».":
        'Реквизиты сохранены: теперь они будут в каждом договоре и квитанции. В списке ещё три шага: добавить продавцов и выдать PIN, проверить категории, добавить первые платья с фото и себестоимостью. Когда всё выполнено, список исчезнет сам; если раньше не нужен — «Скрыть».',
    "Ro'yxat qo'ng'iroqcha menyusining eng tepasida. Rekvizitlar — Sozlamaning «Salon va xodimlar» guruhida.":
        'Список — в самом верху меню колокольчика. Реквизиты — в Настройках, в группе «Салон и сотрудники».',
}
