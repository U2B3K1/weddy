"""r12.py — ruscha tarjima (apps/akademiya/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    'Bu oy mijozlardan ijara uchun qancha pul kirdi?':
        'Сколько денег поступило в этом месяце от клиентов за прокат?',
    '{som(FOYDA)} — bu sof foyda (xarajat ayirilgandan keyin). Kirgan pul — {som(IJARA)}.':
        '{som(FOYDA)} — это чистая прибыль (после вычета расходов). Поступило — {som(IJARA)}.',
    "To'g'ri: «Kirdi» — {som(IJARA)}: avans va qoldiq.":
        'Верно: «Поступило» — {som(IJARA)}: аванс и остаток.',
    "Garov {som(GAROV)} bu yerga qo'shilmaydi — u mijozning puli edi va qaytarildi. Kirgan pul — {som(IJARA)}.":
        'Залог {som(GAROV)} сюда не входит — это были деньги клиента, и их вернули. Поступило — {som(IJARA)}.',
    'Sof foyda qancha va u qanday hisoblandi?':
        'Какая чистая прибыль и как она посчитана?',
    '{som(IJARA)} — kirgan pulning hammasi':
        '{som(IJARA)} — все поступившие деньги',
    'Kirgan pul hali foyda emas: undan xarajat ayiriladi. {som(IJARA)} − {som(XARAJAT)} = {som(FOYDA)}.':
        'Поступившие деньги — ещё не прибыль: из них вычитаются расходы. {som(IJARA)} − {som(XARAJAT)} = {som(FOYDA)}.',
    '{som(FOYDA)}: kirgan {som(IJARA)} − chiqqan {som(XARAJAT)}':
        '{som(FOYDA)}: поступило {som(IJARA)} − ушло {som(XARAJAT)}',
    "To'g'ri: kirdi − chiqdi. Chiqqan pul — tasdiqlangan xarajatlar, mijozga qaytarilgan pul va sotuvchi bonusi.":
        'Верно: поступило − ушло. Ушедшие деньги — подтверждённые расходы, деньги, возвращённые клиенту, и бонус продавца.',
    '{som(IJARA + XARAJAT)}: kirgan pul + xarajat':
        '{som(IJARA + XARAJAT)}: поступившие деньги + расходы',
    "Xarajat qo'shilmaydi, ayiriladi: kirdi − chiqdi.":
        'Расходы не прибавляются, а вычитаются: поступило − ушло.',
    "Shu oyda mijoz {som(GAROV)} garov bergan va qaytarib olgan. Nega bu pul hisobotda ko'rinmaydi?":
        'В этом месяце клиент дал залог {som(GAROV)} и забрал его обратно. Почему этих денег не видно в отчёте?',
    'Tizim xatosi — garov tushumga kirishi kerak edi':
        'Ошибка системы — залог должен был войти в выручку',
    "Xato emas: garov salonning daromadi emas. U faqat kassa (smena) hisobotida ko'rinadi — keldi va qaytib ketdi.":
        'Это не ошибка: залог — не доход салона. Он виден только в отчёте кассы (смены) — пришёл и ушёл обратно.',
    'Garov — mijozning puli: daromad ham, xarajat ham emas':
        'Залог — деньги клиента: ни доход, ни расход',
    "To'g'ri: sahifaning o'zida ham yozilgan — «Garov hisobga kirmaydi». Faqat undan ushlangan jarima daromad bo'ladi.":
        'Верно: это написано и на самой странице — «Залог не учитывается». Доходом становится только штраф, удержанный из него.',
    'Garov keyingi oyning hisobotida chiqadi':
        'Залог появится в отчёте следующего месяца',
    'Hech qaysi oyda chiqmaydi: garov foyda hisobiga umuman kirmaydi.':
        'Ни в каком месяце: залог вообще не входит в расчёт прибыли.',
    "Bugun mijoz keyingi oydagi to'yi uchun avans berdi. Bu pul qaysi oyning tushumiga kiradi?":
        'Сегодня клиент внёс аванс за свадьбу в следующем месяце. В выручку какого месяца войдут эти деньги?',
    'Shu oyning — pul kirgan kuni':
        'Этого месяца — в день поступления денег',
    "To'g'ri: hisob kassa usulida — pul qaysi kuni kirgan bo'lsa, o'sha kunning tushumi. Shuning uchun hisobot kassadagi pul bilan mos keladi.":
        'Верно: учёт кассовым методом — деньги считаются выручкой того дня, когда поступили. Поэтому отчёт сходится с деньгами в кассе.',
    "Keyingi oyning — to'y o'sha oyda":
        'Следующего месяца — свадьба в том месяце',
    "Yo'q: tizim to'y sanasiga emas, pul kirgan kuniga qaraydi. Avans bugun kirdi — shu oyning tushumi.":
        'Нет: система смотрит не на дату свадьбы, а на день поступления денег. Аванс поступил сегодня — это выручка этого месяца.',
    'Zakaz yopilgan oyning':
        'Месяца, когда закрыт заказ',
    'Zakaz yopilishini kutmaydi: pul kirgan kuni hisobga olinadi.':
        'Закрытия заказа не ждут: деньги учитываются в день поступления.',
    "Oy tugayapti. «Hisobotlar» → «Oylik foyda» ni oching va «Qayerdan keldi, qayerga ketdi» jadvaliga qarab, to'rtta savolga javob bering.":
        'Месяц заканчивается. Откройте «Отчёты» → «Прибыль за месяц» и, глядя на таблицу «Откуда пришло, куда ушло», ответьте на четыре вопроса.',
    "Menyuda «Hisobotlar» ni oching va «Oylik foyda» bo'limiga o'ting.":
        'Откройте в меню «Отчёты» и перейдите в раздел «Прибыль за месяц».',
    '«Kirdi» — mijozlardan kirgan pul; «Chiqdi» — xarajatlar va qaytarilgan pul; pastda — «Sof foyda».':
        '«Поступило» — деньги от клиентов; «Ушло» — расходы и возвращённые деньги; внизу — «Чистая прибыль».',
    "Jadval ostidagi izohni o'qing: garov hisobga kirmaydi.":
        'Прочитайте пояснение под таблицей: залог не учитывается.',
    "Bu — oyning asosiy jadvali: «Kirdi», «Chiqdi» va pastda «Sof foyda». Ostidagi izohni ham o'qing. Keyin savollarga javob bering.":
        'Это главная таблица месяца: «Поступило», «Ушло» и внизу «Чистая прибыль». Прочитайте и пояснение под ней. Затем ответьте на вопросы.',
    '«Kirdi» — mijozlardan ijara uchun kirgan pul: avans va qoldiq. «Chiqdi» — tasdiqlangan xarajatlar, mijozga qaytarilgan pul va sotuvchi bonusi. Sof foyda = kirdi − chiqdi.':
        '«Поступило» — деньги от клиентов за прокат: аванс и остаток. «Ушло» — подтверждённые расходы, деньги, возвращённые клиенту, и бонус продавца. Чистая прибыль = поступило − ушло.',
    "Garov hisobotga kirmaydi: u mijozning puli — daromad ham, xarajat ham emas. Faqat undan ushlangan jarima daromad bo'ladi.":
        'Залог не входит в отчёт: это деньги клиента — ни доход, ни расход. Доходом становится только штраф, удержанный из него.',
    "Hisob kassa usulida: pul qaysi kuni kirgan bo'lsa, o'sha oyning tushumi — to'y qaysi oyda bo'lishidan qat'i nazar.":
        'Учёт кассовым методом: деньги — выручка того месяца, в который они поступили, независимо от месяца свадьбы.',
    'Hisobotlar → Oylik foyda':
        'Отчёты → Прибыль за месяц',
    'Oy oxirida egasining bitta savoli bor: «Bu oy qancha ishladim?» Javob kassadagi pul emas — unda mijozlarning garovi ham turadi. Javob — «Oylik foyda» sahifasida, va u uch qatordan iborat: kirdi, chiqdi, qoldi.':
        'В конце месяца у владельца один вопрос: «Сколько я заработал в этом месяце?» Ответ — не деньги в кассе: там лежат и залоги клиентов. Ответ — на странице «Прибыль за месяц», и он состоит из трёх строк: поступило, ушло, осталось.',
    "Oylik foyda hisobotini o'qiysiz: qancha kirdi, qancha chiqdi, sof foyda qancha va nega garov unga kirmaydi.":
        'Вы прочитаете отчёт о прибыли за месяц: сколько поступило, сколько ушло, какая чистая прибыль и почему залог в неё не входит.',
    "Hisobot oddiy: kirgan pul − chiqqan pul = sof foyda. Har bir qatorning nomini bossangiz, uni tashkil qilgan yozuvlar ochiladi. Raqam to'g'ri chiqishi uchun ikki narsa sizga bog'liq: xarajatlar tasdiqlangan bo'lsin (kutayotgani hisobga kirmaydi) va liboslarning tannarxi kiritilgan bo'lsin. Qolgan hisobotlar ham shu bo'limda: qaysi libos o'zini oqladi, xodimlar qanday ishladi, kim qarzdor.":
        'Отчёт простой: поступившие деньги − ушедшие деньги = чистая прибыль. Если нажать на название строки, откроются записи, из которых она сложилась. Чтобы цифра была верной, от вас зависят две вещи: расходы должны быть подтверждены (ожидающие не учитываются), а себестоимость платьев — внесена. Остальные отчёты тоже в этом разделе: какое платье окупилось, как работали сотрудники, кто должен.',
    'Uchta qatorga qarang: «Kirdi», «Chiqdi», «Sof foyda». Javoblar shu jadvalda.':
        'Посмотрите на три строки: «Поступило», «Ушло», «Чистая прибыль». Ответы в этой таблице.',
}
