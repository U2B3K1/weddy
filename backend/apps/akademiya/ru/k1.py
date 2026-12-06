"""k1.py — ruscha tarjima (apps/akademiya/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    'Hamkasbingiz PIN kodini unutdi: «Bir marta sizniki bilan kirib turay», deyapti. Nima qilasiz?':
        'Коллега забыла PIN-код: «Дай разок войти под твоим», — просит. Что сделаете?',
    'PIN kodimni aytaman — bir marta-ku':
        'Скажу свой PIN — ведь один раз',
    "PIN — sizning imzoingiz. U bilan qilingan har bir zakaz, to'lov va kassadagi farq sizning nomingizga yoziladi.":
        'PIN — ваша подпись. Каждый заказ, оплата и разница в кассе, сделанные с ним, записываются на ваше имя.',
    "O'zim kirib, planshetni unga beraman":
        'Войду сама и отдам ей планшет',
    "Bu ham xuddi PIN berishdek: hamkasbingiz qilgan hamma ish tizimda sizniki bo'lib ko'rinadi.":
        'Это то же самое, что дать PIN: всё, что сделает коллега, в системе будет выглядеть как ваше.',
    "PIN bermayman — rahbar unga yangi PIN qo'yib beradi":
        'PIN не дам — руководитель поставит ей новый PIN',
    "To'g'ri: PIN hech kimga berilmaydi. Unutilgan PIN'ni rahbar Sozlama → Xodimlar bo'limida almashtiradi.":
        'Верно: PIN никому не дают. Забытый PIN руководитель меняет в Настройки → Сотрудники.',
    "PIN kodni ketma-ket 5 marta xato terdingiz. Nima bo'ladi?":
        'Вы 5 раз подряд неверно набрали PIN-код. Что будет?',
    "Hech narsa — to'g'risini topguncha teraveraman":
        'Ничего — буду набирать, пока не угадаю',
    "Yo'q: 5 ta xatodan keyin kirish 15 daqiqaga to'xtaydi — begona odam PIN'ni taxmin qila olmasligi uchun.":
        'Нет: после 5 ошибок вход блокируется на 15 минут — чтобы посторонний не смог подобрать PIN.',
    "Kirish 15 daqiqaga to'xtaydi va rahbarga xabar boradi":
        'Вход блокируется на 15 минут, руководителю приходит сообщение',
    "To'g'ri: 15 daqiqa kutasiz yoki rahbar Telegramdagi «Blokdan chiqarish» tugmasi bilan darhol ochadi.":
        'Верно: подождёте 15 минут, или руководитель сразу откроет кнопкой «Разблокировать» в Telegram.',
    "Hisobim butunlay o'chib ketadi":
        'Мой аккаунт удалится насовсем',
    "Hisob o'chmaydi: kirish faqat 15 daqiqaga to'xtaydi va rahbarga xabar boradi.":
        'Аккаунт не удаляется: вход блокируется только на 15 минут, и руководителю приходит сообщение.',
    'Salonga yangi planshet keldi. Salon logini kiritilgach ekranda «Qurilma rahbar ruxsatini kutmoqda» chiqdi. Nima qilasiz?':
        'В салон привезли новый планшет. После ввода логина салона на экране появилось «Устройство ждёт разрешения руководителя». Что сделаете?',
    'Planshet buzilgan — eskisida ishlayveraman':
        'Планшет сломан — буду работать на старом',
    "Planshet buzilmagan. Bu himoya: salon parolini bilgan begona odam o'z qurilmasidan kira olmasligi uchun.":
        'Планшет не сломан. Это защита: чтобы посторонний, знающий пароль салона, не смог войти со своего устройства.',
    "Rahbarga aytaman: unga Telegramda «Ruxsat / Rad» so'rovi borgan":
        'Скажу руководителю: ему в Telegram пришёл запрос «Разрешить / Отклонить»',
    "To'g'ri: har yangi qurilmani rahbar tasdiqlaydi. Ruxsat berilishi bilan ekran o'zi ochiladi.":
        'Верно: каждое новое устройство подтверждает руководитель. Как только разрешение дано, экран откроется сам.',
    "Parolni qayta-qayta kiritib ko'raman":
        'Буду вводить пароль снова и снова',
    "Foydasi yo'q: parol to'g'ri, qurilma esa rahbar ruxsatini kutyapti. Qayta kiritish rahbarga ortiqcha so'rov yuboradi.":
        'Бесполезно: пароль верный, а устройство ждёт разрешения руководителя. Повторный ввод только шлёт руководителю лишние запросы.',
    "Mijoz bilan gaplashib, 10 daqiqa planshetga tegmadingiz. Ekran yana PIN so'rayapti. Bu nima?":
        'Вы разговаривали с клиентом и 10 минут не трогали планшет. Экран снова просит PIN. Что это?',
    'Tizim xatosi — rahbarga xabar beraman':
        'Ошибка системы — сообщу руководителю',
    "Bu xato emas: tizim 10 daqiqa harakatsizlikdan keyin o'zi chiqadi.":
        'Это не ошибка: после 10 минут бездействия система выходит сама.',
    'Himoya: qarovsiz qolgan planshetda hech kim mening nomimdan ishlamasin':
        'Защита: чтобы на оставленном без присмотра планшете никто не работал от моего имени',
    "To'g'ri: PIN'ni qayta terasiz va ishni davom ettirasiz. Planshetdan uzoqlashsangiz, o'zingiz ham «Ilovadan chiqish» ni bosing.":
        'Верно: снова наберёте PIN и продолжите работу. Отходя от планшета, и сами нажимайте «Выйти из приложения».',
    'Smena yopilib qolgan':
        'Смена закрылась',
    'Smena yopilmagan — u faqat siz yopganingizda yopiladi. Bu shunchaki 10 daqiqalik harakatsizlik himoyasi.':
        'Смена не закрывалась — она закрывается, только когда закрываете вы. Это просто защита при 10 минутах бездействия.',
    "To'rtta vaziyat. Har birida o'zingiz nima qilishingizni tanlang.":
        'Четыре ситуации. В каждой выберите, что сделаете сами.',
    'Libosa · kirish ekrani':
        'Libosa · экран входа',
    "Kim kirmoqda?\nRo'yxatdan o'z ismingizni tanlaysiz va PIN kodingizni terasiz. Salon logini va paroli qurilmaga bir marta kiritiladi — uni har kuni terish shart emas.":
        'Кто входит?\nВы выбираете своё имя в списке и набираете PIN-код. Логин и пароль салона вводятся на устройстве один раз — набирать их каждый день не нужно.',
    "PIN — sizning imzoingiz: u bilan qilingan har bir ish sizning nomingizga yoziladi. Shuning uchun PIN hech kimga berilmaydi, o'z nomingizdan kirib planshetni boshqaga ham bermaysiz. Unutilgan PIN'ni rahbar almashtirib beradi.":
        'PIN — ваша подпись: всё, что сделано с ним, записывается на ваше имя. Поэтому PIN никому не дают и, войдя под своим именем, не отдают планшет другому. Забытый PIN меняет руководитель.',
    "PIN ketma-ket 5 marta xato terilsa, kirish 15 daqiqaga to'xtaydi va rahbarga xabar boradi. Rahbar uni Telegramdan darhol ocha oladi.":
        'Если 5 раз подряд неверно набрать PIN, вход блокируется на 15 минут и руководителю приходит сообщение. Руководитель может сразу открыть его из Telegram.',
    "Yangi planshet yoki telefon salonga faqat rahbar ruxsati bilan ulanadi: ekranda «Qurilma rahbar ruxsatini kutmoqda» chiqadi, rahbarga esa Telegramda «Ruxsat / Rad» so'rovi boradi.":
        'Новый планшет или телефон подключается к салону только с разрешения руководителя: на экране появляется «Устройство ждёт разрешения руководителя», а руководителю в Telegram приходит запрос «Разрешить / Отклонить».',
    "10 daqiqa hech narsa bosilmasa, ilova yana PIN so'raydi. Bu xato emas — himoya: qarovsiz planshetda hech kim sizning nomingizdan ishlamasin.":
        'Если 10 минут ничего не нажимать, приложение снова спросит PIN. Это не ошибка, а защита: чтобы на оставленном планшете никто не работал от вашего имени.',
    'Kirish va PIN':
        'Вход и PIN',
    'Kirish ekrani':
        'Экран входа',
    "Libosa'da har kim o'z ismi va PIN kodi bilan kiradi. PIN — sizning imzoingiz: tizim har bir zakaz va har bir so'mni kim yozganini biladi.":
        'В Libosa каждый входит под своим именем и PIN-кодом. PIN — ваша подпись: система знает, кто записал каждый заказ и каждый сум.',
    "O'z PIN kodingizni qanday himoyalashni va kirishda nima bo'lsa, nima qilishni bilasiz.":
        'Вы будете знать, как защитить свой PIN-код и что делать, если при входе что-то случится.',
    'Uch qoida: PIN hech kimga berilmaydi; planshetdan uzoqlashsangiz, ilovadan chiqasiz; yangi qurilmani faqat rahbar ochadi. Tizimda har bir amal uni bajargan odamning nomi bilan qoladi.':
        'Три правила: PIN никому не дают; отходя от планшета, выходите из приложения; новое устройство открывает только руководитель. В системе каждое действие остаётся с именем того, кто его сделал.',
    "Har savolda o'ylang: tizim shu amalni kimning nomiga yozadi?":
        'В каждом вопросе думайте: на чьё имя система запишет это действие?',
}
