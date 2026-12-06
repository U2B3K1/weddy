"""r12b.py — ruscha tarjima (apps/akademiya/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    'Kunlik hisobot qayerga keladi?':
        'Куда приходит ежедневный отчёт?',
    "SMS bo'lib telefonga":
        'SMS на телефон',
    "SMS emas: hisobot Telegram botga keladi — Telegramingiz ilovada ulangan bo'lishi kerak.":
        'Не SMS: отчёт приходит в Telegram-бот — ваш Telegram должен быть подключён в приложении.',
    "Telegram botga — Telegramim ilovada ulangan bo'lsa":
        'В Telegram-бот — если мой Telegram подключён в приложении',
    "To'g'ri: kassa, zakazlar va qarzlar bir xabarda. Kun davomida bugungi tushumni bot chatidagi «Libosa» tugmasi → «Bugun» dan ko'rasiz.":
        'Верно: касса, заказы и долги в одном сообщении. В течение дня сегодняшнюю выручку видно в чате бота: кнопка «Libosa» → «Сегодня».',
    'Faqat ilovada, Dashboardda':
        'Только в приложении, на Dashboard',
    'Dashboard — ilovada. Kunlik hisobot esa belgilangan vaqtda Telegram botga keladi.':
        'Dashboard — в приложении. А ежедневный отчёт приходит в Telegram-бот в назначенное время.',
    "Bir libos {KUN} kundan beri hech kimga berilmagan va hali o'zini oqlamagan. Uni qayerda ko'rasiz?":
        'Одно платье уже {KUN} дн. никому не выдавалось и ещё не окупилось. Где вы его увидите?',
    "Dashboard'da — uzoq bo'sh turgan liboslar ro'yxatida":
        'На Dashboard — в списке давно простаивающих платьев',
    "To'g'ri: bunday liboslar Dashboard'da chiqadi — narxini tushirish, reklama qilish yoki sotish haqida o'ylash vaqti.":
        'Верно: такие платья появляются на Dashboard — пора подумать о снижении цены, рекламе или продаже.',
    'Sanoq natijasida':
        'В результате инвентаризации',
    "Sanoq libos joyidami-yo'qmi ko'rsatadi. Uzoq berilmaganlari — Dashboard'da.":
        'Инвентаризация показывает, на месте ли платье. Давно не выдававшиеся — на Dashboard.',
    "Salon soat 20:00 da yopiladi — kunlik hisobot shu vaqtda kelsin. Dashboard'dagi «uzoq bo'sh turgan liboslar» ro'yxati esa {KUN} kundan beri berilmagan liboslarni ko'rsatsin.":
        'Салон закрывается в 20:00 — пусть ежедневный отчёт приходит в это время. А список «давно простаивающих платьев» на Dashboard пусть показывает платья, не выдававшиеся {KUN} дн.',
    'Kunlik hisobot soat 20:00 da keladi.':
        'Ежедневный отчёт приходит в 20:00.',
    'Hisobot vaqti hozir {s.kunlik_hisobot_vaqti:%H:%M} — 20:00 qilib, «Saqlash» ni bosing.':
        'Время отчёта сейчас {s.kunlik_hisobot_vaqti:%H:%M} — сделайте 20:00 и нажмите «Сохранить».',
    "Uzoq bo'sh turgan liboslar — {KUN} kundan.":
        'Давно простаивающие платья — от {KUN} дн.',
    'Hozir {s.qoplamagan_kun} kun — {KUN} qilib, «Saqlash» ni bosing.':
        'Сейчас {s.qoplamagan_kun} дн. — сделайте {KUN} и нажмите «Сохранить».',
    "Menyuda «Sozlama» ni oching va «Dashboard va hisobot» bo'limiga kiring.":
        'Откройте в меню «Настройки» и перейдите в раздел «Дашборд и отчёт».',
    '«Yuborish vaqti» ni 20:00 qiling.':
        'Сделайте «Время отправки» 20:00.',
    "«Necha kundan keyin ro'yxatga tushadi» ni {KUN} qiling va «Saqlash» ni bosing.":
        'Сделайте «Через сколько дней попадает в список» {KUN} и нажмите «Сохранить».',
    'Kunlik hisobot yoqilgan, soat 21:00 da keladi. «Yuborish vaqti» ni 20:00 qiling.':
        'Ежедневный отчёт включён и приходит в 21:00. Сделайте «Время отправки» 20:00.',
    "«Necha kundan keyin ro'yxatga tushadi» ga yozing: {KUN}.":
        'Впишите в «Через сколько дней попадает в список»: {KUN}.',
    "Kunlik hisobot Telegram botga keladi — buning uchun Telegramingiz ilovada ulangan bo'lishi kerak. Kun davomida bugungi tushumni bot chatidagi «Libosa» tugmasi → «Bugun» ko'rsatadi.":
        'Ежедневный отчёт приходит в Telegram-бот — для этого ваш Telegram должен быть подключён в приложении. В течение дня сегодняшнюю выручку показывает кнопка «Libosa» → «Сегодня» в чате бота.',
    "Siz belgilagan kundan beri hech kimga berilmagan va hali o'zini oqlamagan liboslar Dashboard'da — uzoq bo'sh turgan liboslar ro'yxatida chiqadi.":
        'Платья, которые с указанного вами дня никому не выдавались и ещё не окупились, появляются на Dashboard — в списке давно простаивающих платьев.',
    'Kunlik hisobot va Dashboard':
        'Ежедневный отчёт и Dashboard',
    'Sozlama → Dashboard va hisobot':
        'Настройки → Дашборд и отчёт',
    "Kun tugadi — salonga borib kassani tekshirish shart emas. Hisobot o'zi keladi: qancha kirdi, nechta zakaz, kim qarzdor. Faqat qachon kelishini va nimani ko'rishni xohlashingizni aytib qo'yasiz.":
        'День закончился — ехать в салон проверять кассу не нужно. Отчёт придёт сам: сколько поступило, сколько заказов, кто должен. Вы лишь указываете, когда он должен приходить и что вы хотите видеть.',
    "Kunlik hisobot vaqtini va Dashboard'dagi ogohlantirishni o'zingizga moslaysiz.":
        'Вы настроите под себя время ежедневного отчёта и предупреждение на Dashboard.',
    "Hisobot har kuni soat 20:00 da Telegram botga keladi. U kelishi uchun Telegramingiz ilovada ulangan bo'lishi kerak (qo'ng'iroqcha menyusi). Dashboard'da esa {KUN} kundan beri berilmagan va o'zini oqlamagan liboslar ro'yxati chiqadi. Hisobot kerak bo'lmasa — o'chirib qo'yasiz; bugungi tushumni baribir bot chatidagi «Libosa» tugmasi → «Bugun» dan ko'rasiz.":
        'Отчёт будет приходить в Telegram-бот каждый день в 20:00. Чтобы он приходил, ваш Telegram должен быть подключён в приложении (меню колокольчика). А на Dashboard появится список платьев, которые не выдавались {KUN} дн. и не окупились. Если отчёт не нужен — выключите его; сегодняшнюю выручку всё равно видно в чате бота: кнопка «Libosa» → «Сегодня».',
    "«Dashboard va hisobot» — «Ko'rinish va xabarlar» guruhida.":
        '«Дашборд и отчёт» — в группе «Отображение и уведомления».',
}
