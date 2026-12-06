"""__init__.py — ruscha tarjima (apps/akademiya/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    'Birinchi kun':
        'Первый день',
    'salon bilan tanishasiz':
        'знакомитесь с салоном',
    "Tizimga kirasiz, bugungi ishlarni topasiz va pulning to'rt turini ajratasiz.":
        'Входите в систему, находите дела на сегодня и различаете четыре вида денег.',
    "Madinaning birinchi ish kuni. Nodira opa unga kalitni berdi va dedi: «Avval tizimga kirishni va bugun nima qilish kerakligini topishni o'rgan — qolgani shundan boshlanadi».":
        'Madina впервые выходит на работу. Nodira-opa отдала ей ключ и сказала: «Сначала научись входить в систему и находить, что нужно сделать сегодня, — с этого начинается всё остальное».',
    'Mijoz keldi':
        'Пришёл клиент',
    'birinchi zakazni yozasiz':
        'оформляете первый заказ',
    "Mijozga bo'sh libos topasiz va zakazni boshidan oxirigacha o'zingiz yaratasiz.":
        'Находите клиенту свободное платье и сами создаёте заказ от начала до конца.',
    "Eshik ochildi: Nilufar onasi bilan to'y libosini izlab keldi. Sana aniq, vaqt oz — Madina bo'sh libosni topib, birinchi zakazini yozishi kerak.":
        'Дверь открылась: Nilufar с мамой пришли за свадебным платьем. Дата известна, времени мало — Madina должна найти свободное платье и оформить свой первый заказ.',
    'Tanlov':
        'Выбор',
    'bron, aksessuar va chegirma':
        'бронь, аксессуары и скидка',
    "Sanani band qilasiz, aksessuar qo'shasiz va chegirmani to'g'ri so'raysiz.":
        'Бронируете дату, добавляете аксессуары и правильно запрашиваете скидку.',
    "Nilufar libosni tanladi, lekin hali o'ylab ko'rmoqchi. Fata va toj ham kerak, onasi esa chegirma so'rayapti. Madina hammasini qoida bo'yicha qilishi kerak.":
        'Nilufar выбрала платье, но ещё хочет подумать. Нужны фата и корона, а мама просит скидку. Madina должна сделать всё по правилам.',
    'libosni topshirasiz va qaytarib olasiz':
        'выдаёте платье и принимаете его обратно',
    "Libosni berasiz, qaytarib olasiz, kechikkan va o'zgargan zakazni yakunlaysiz.":
        'Выдаёте платье, принимаете обратно, завершаете просроченный и изменённый заказ.',
    "To'y kuni yetib keldi: libos tayyor, mijoz eshik oldida. Topshirish, qaytarib olish, kechikkanlar — bu yerda bitta unutilgan qadam salonga qimmatga tushadi.":
        'Настал день свадьбы: платье готово, клиент у дверей. Выдача, возврат, просрочки — здесь один забытый шаг дорого обходится салону.',
    'pulni xatosiz sanaysiz':
        'считаете деньги без ошибок',
    "Smenani ochasiz, to'lov qabul qilasiz, xarajat yozasiz va kunni yopasiz.":
        'Открываете смену, принимаете оплату, записываете расход и закрываете день.',
    "Kech kirdi, salon bo'shadi. Endi pul sanaladi: har so'm qayerdan kelgani va qayerga ketgani aniq bo'lmaguncha kun yopilmaydi.":
        'Наступил вечер, салон опустел. Теперь считают деньги: день не закроется, пока не ясно, откуда пришёл и куда ушёл каждый сум.',
    'Salon sizniki':
        'Салон ваш',
    "salonni yo'lga qo'yasiz":
        'налаживаете работу салона',
    'Xodimlar, qurilmalar, kassa tartibi va filiallarni sozlaysiz.':
        'Настраиваете сотрудников, устройства, порядок кассы и филиалы.',
    "Nodira tizimni salonga o'zi olib keldi. Avval tartib: kim kiradi, qaysi qurilmadan, pulni kim oladi. Bir marta to'g'ri sozlansa, keyin tizim uning o'rniga kuzatadi.":
        'Nodira сама привела систему в салон. Сначала порядок: кто входит, с какого устройства, кто принимает деньги. Если один раз настроить правильно, дальше система следит за этим вместо неё.',
    'libos va narxni belgilaysiz':
        'задаёте платья и цены',
    "Libos qo'shasiz, bron va garov qoidalarini, chegirma va ustamalarni o'rnatasiz.":
        'Добавляете платья, задаёте правила брони и залога, скидки и надбавки.',
    'Yangi kolleksiya keldi. Har libosning narxi, garovi va tozalash kuni bor — ularni rahbar belgilaydi, sotuvchi esa faqat tanlaydi.':
        'Пришла новая коллекция. У каждого платья есть цена, залог и дни чистки — их задаёт руководитель, а продавец только выбирает.',
    'Kelishuv':
        'Договорённость',
    "qoidalarni yozib qo'yasiz":
        'записываете правила',
    'Kechikish jarimasi, avans qaytarish va shartnoma bandlari — tortishuv chiqmasligi uchun.':
        'Штраф за просрочку, возврат аванса и пункты договора — чтобы не было споров.',
    "Bir mijoz zakazni bekor qilib, avansni to'liq qaytarishni talab qildi. Qoida oldindan yozib qo'yilgan bo'lsa, tortishuvga o'rin qolmaydi.":
        'Клиент отменил заказ и потребовал вернуть весь аванс. Если правило записано заранее, спорить не о чем.',
    'pul va libosni tekshirasiz':
        'проверяете деньги и платья',
    "Smena farqini topasiz, pul topshirishni qabul qilasiz, sanoq va hisobotlarni ko'rasiz.":
        'Находите разницу смены, принимаете сдачу денег, смотрите пересчёт и отчёты.',
    "Kecha kassada ellik ming so'm yetmadi. Kim xato qildi? Taxmin qilish shart emas — tizim hammasini ko'rsatadi.":
        'Вчера в кассе не хватило пятидесяти тысяч сумов. Кто ошибся? Гадать не нужно — система покажет всё.',
    'Hammasi nazoratda':
        'Всё под контролем',
    'xabarlar va xavfsizlik':
        'уведомления и безопасность',
    "Bot, SMS, yordam va jurnal: salon siz yo'g'ingizda ham ko'z ostida.":
        'Бот, SMS, помощь и журнал: салон под присмотром, даже когда вас нет.',
    "Nodira bir hafta salonda bo'lmaydi. Telefoniga keladigan xabarlar va jurnal bilan u hamma narsadan xabardor.":
        'Nodira неделю не будет в салоне. Благодаря сообщениям на телефон и журналу она в курсе всего.',
}
