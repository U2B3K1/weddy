"""r7b.py — ruscha tarjima (apps/akademiya/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    'Mijoz zakaz berayotib: «Menda {KOD} kodi bor», dedi. Sotuvchi uni qayerga kiritadi?':
        'Оформляя заказ, клиент сказал: «У меня есть код {KOD}». Куда продавец его вводит?',
    'Pul olayotganda kassada':
        'В кассе при приёме денег',
    "Kassada emas: promokod zakaz narxini o'zgartiradi, shuning uchun avans olinguncha zakaz kartasida kiritiladi.":
        'Не в кассе: промокод меняет цену заказа, поэтому его вводят в карточке заказа до получения аванса.',
    'Zakaz kartasida — «Boshqa amallar» → «Promokod», avans olinguncha':
        'В карточке заказа — «Другие действия» → «Промокод», до получения аванса',
    "To'g'ri: kod kiritilishi bilan tizim uni tekshiradi va narxni o'zi kamaytiradi. Avans olingach promokod qo'shilmaydi.":
        'Верно: как только код введён, система проверяет его и сама снижает цену. После аванса промокод не добавляется.',
    "Hech qayerga — narxni og'zaki kamaytiradi":
        'Никуда — снизит цену на словах',
    "Og'zaki kamaytirilsa, kod statistikasi ham, kassadagi pul ham to'g'ri chiqmaydi. Kod zakaz kartasida kiritiladi.":
        'Если снизить на словах, не сойдутся ни статистика кода, ни деньги в кассе. Код вводят в карточке заказа.',
    "O'sha mijoz ikki oydan keyin yana keldi va yana {KOD} ni aytdi. Nima bo'ladi?":
        'Через два месяца тот же клиент пришёл снова и снова назвал {KOD}. Что будет?',
    "Kod yana ishlaydi — ko'p martalik-ku":
        'Код снова сработает — он же многоразовый',
    "Ko'p martalik kodni ko'p mijoz ishlatadi, lekin standartda bitta mijoz — faqat bir marta («Bitta mijozga: 1»).":
        'Многоразовым кодом пользуются многие клиенты, но по умолчанию один клиент — только один раз («На одного клиента: 1»).',
    'Tizim rad etadi: bitta mijoz kodni bir marta ishlatadi':
        'Система откажет: один клиент использует код один раз',
    "To'g'ri: «Bitta mijozga» standartda 1. Kerak bo'lsa, kod yaratishda buni oshirish mumkin.":
        'Верно: «На одного клиента» по умолчанию 1. Если нужно, при создании кода это число можно увеличить.',
    'Instagram uchun aksiya: «{KOD}» kodi bilan kelgan mijozga {FOIZ}% chegirma, aksiya bir oy davom etadi. Shu promokodni yarating.':
        'Акция для Instagram: клиенту, пришедшему с кодом «{KOD}», скидка {FOIZ}%, акция длится месяц. Создайте этот промокод.',
    'Kod boshqa nom bilan yaratilgan: «{boshqa.kod}». Kerak — «{KOD}».':
        'Код создан под другим названием: «{boshqa.kod}». Нужно — «{KOD}».',
    '«{KOD}» kodi hali yaratilmagan.':
        'Код «{KOD}» ещё не создан.',
    'Chegirma — {FOIZ}%.':
        'Скидка — {FOIZ}%.',
    "Chegirma {p.qiymat}{BIRLIK.get(p.chegirma_turi, '')} — {FOIZ}% bo'lishi kerak.":
        "Скидка {p.qiymat}{BIRLIK.get(p.chegirma_turi, '')} — должна быть {FOIZ}%.",
    "Muddati bor: {p.tugash:%d.%m.%Y} gacha — keyin o'zi to'xtaydi.":
        'Есть срок: до {p.tugash:%d.%m.%Y} — потом остановится сам.',
    'Kod muddatsiz yaratilgan — aksiya tugagach ham ishlayveradi. Muddatini «1 oy» qiling.':
        'Код создан бессрочным — будет работать и после окончания акции. Сделайте срок «1 месяц».',
    "Menyuda «Sozlama» ni oching va «Promokodlar» bo'limiga kiring.":
        'Откройте в меню «Настройки» и перейдите в раздел «Промокоды».',
    '«Promokod yaratish» ni bosing.':
        'Нажмите «Создать промокод».',
    '«Kod» ga {KOD}, «Foiz» ga {FOIZ} yozing, muddatni «1 oy» qiling.':
        'Впишите в «Код» {KOD}, в «Процент» — {FOIZ}, срок сделайте «1 месяц».',
    '«Yaratish» ni bosing.':
        'Нажмите «Создать».',
    "Kodni yozing: {KOD}. Bo'sh qoldirsangiz, tizim o'zi tasodifiy kod yaratadi.":
        'Впишите код: {KOD}. Если оставить пустым, система сама создаст случайный код.',
    '«Foiz chegirma» tanlangan. «Foiz» ga yozing: {FOIZ}.':
        'Выбрана «Скидка в процентах». Впишите в «Процент»: {FOIZ}.',
    "Aksiya bir oy: muddat ro'yxatidan «1 oy» ni tanlang.":
        'Акция на месяц: выберите в списке сроков «1 месяц».',
    "Promokodni sotuvchi zakaz kartasida kiritadi: «Boshqa amallar» → «Promokod». Faqat avans olinguncha — keyin qo'shilmaydi.":
        'Промокод продавец вводит в карточке заказа: «Другие действия» → «Промокод». Только до получения аванса — потом не добавляется.',
    'Bitta mijoz kodni standartda bir marta ishlatadi: ikkinchi safar tizim rad etadi. Kod yaratishda bu sonni oshirish mumkin.':
        'Один клиент по умолчанию использует код один раз: во второй раз система откажет. При создании кода это число можно увеличить.',
    'Sozlama → Promokodlar':
        'Настройки → Промокоды',
    "Aksiya e'lon qilmoqchisiz: Instagram'da kod beriladi, u bilan kelgan mijoz chegirma oladi. Kod tizimda yaratilsa, sotuvchi narxni o'zi kamaytirmaydi va aksiya qancha mijoz olib kelgani ko'rinadi.":
        'Вы хотите объявить акцию: в Instagram дают код, и клиент, пришедший с ним, получает скидку. Если код создан в системе, продавец не снижает цену сам, и видно, сколько клиентов привела акция.',
    "Muddatli promokod yaratasiz va uni sotuvchi qayerda qo'llashini bilasiz.":
        'Вы создадите промокод со сроком и будете знать, где продавец его применяет.',
    "«{KOD}» kodi tayyor: bir oy davomida har mijozga bir marta {FOIZ}% chegirma beradi, muddat tugagach o'zi to'xtaydi. Kodni bossangiz, nechta zakazda ishlatilgani va qancha tushum olib kelgani ko'rinadi; kerak bo'lsa «To'xtatish» yoki muddatini uzaytirasiz. Kod yaratishda limit, minimal summa va hafta kunlarini ham qo'yish mumkin.":
        'Код «{KOD}» готов: в течение месяца даёт каждому клиенту один раз скидку {FOIZ}%, по окончании срока останавливается сам. Нажмёте на код — увидите, в скольких заказах он использован и сколько выручки принёс; при необходимости «Приостановить» или продлить срок. При создании кода можно задать и лимит, минимальную сумму и дни недели.',
    "Promokodlar «Narx va chegirma» guruhida. Muddat — «Boshlanish» dan keyingi ro'yxatda.":
        'Промокоды — в группе «Цены и скидки». Срок — в списке после «Начало».',
}
