"""r3b.py — ruscha tarjima (apps/akademiya/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "Dilnoza ishdan ketdi, telefonini ro'yxatdan chiqardingiz. Lekin u salon logini va parolini biladi. Yana nima qilasiz?":
        'Dilnoza уволилась, её телефон вы удалили из списка. Но она знает логин и пароль салона. Что ещё сделаете?',
    'Hech narsa — telefoni chiqarildi, shu yetarli':
        'Ничего — телефон удалён, этого достаточно',
    "Yetarli emas: u parolni biladi va boshqa telefondan kirishga so'rov yubora oladi. Ruxsatingizsiz kira olmaydi, lekin parolni almashtirib, uni xodimlar ro'yxatida ham o'chirib qo'yish kerak.":
        'Недостаточно: она знает пароль и может отправить запрос на вход с другого телефона. Без вашего разрешения не войдёт, но пароль нужно сменить, а её саму — отключить в списке сотрудников.',
    "Salon parolini almashtiraman va Dilnozani xodimlar ro'yxatida o'chirib qo'yaman":
        'Сменю пароль салона и отключу Dilnoza в списке сотрудников',
    "To'g'ri: eski parol bilan endi so'rov ham yuborib bo'lmaydi, PIN kodi esa ishlamaydi.":
        'Верно: со старым паролем теперь даже запрос не отправить, а её PIN-код не работает.',
    'Hamma qurilmalarni chiqarib, boshidan ulayman':
        'Удалю все устройства и подключу заново',
    "Shart emas: boshqa qurilmalar xavf ostida emas. Parolni almashtirish va xodimni o'chirish kifoya.":
        'Не нужно: другие устройства в безопасности. Достаточно сменить пароль и отключить сотрудника.',
    "Salon parolini almashtirdingiz. Kassadagi planshet va xodimlarning PIN kodlari bilan nima bo'ladi?":
        'Вы сменили пароль салона. Что будет с планшетом на кассе и PIN-кодами сотрудников?',
    'Hamma qurilmalar tizimdan chiqib ketadi':
        'Все устройства выйдут из системы',
    "Chiqmaydi: ruxsat berilgan qurilmalar ishlayveradi. Salon paroli faqat yangi qurilmani ulashda so'raladi.":
        'Не выйдут: разрешённые устройства продолжают работать. Пароль салона спрашивают только при подключении нового устройства.',
    "Hech narsa: ulangan qurilmalar ishlayveradi, PIN kodlar o'zgarmaydi":
        'Ничего: подключённые устройства работают, PIN-коды не меняются',
    "To'g'ri: salon paroli faqat yangi qurilmani ulash uchun. Uni xodimlarga aytish ham shart emas — yangi qurilmani o'zingiz ulaysiz.":
        'Верно: пароль салона — только для подключения нового устройства. Сообщать его сотрудникам не обязательно — новое устройство подключаете вы сами.',
    "Xodimlarning PIN kodlari ham bekor bo'ladi":
        'PIN-коды сотрудников тоже станут недействительны',
    "PIN — har xodimning o'ziniki, salon paroliga bog'liq emas. Ulangan qurilmalar ham ishlayveradi.":
        'PIN — у каждого сотрудника свой, он не зависит от пароля салона. Подключённые устройства тоже продолжают работать.',
    "Bugun salonga yangi planshet oldingiz va unga salon loginini kiritdingiz — u ruxsat kutyapti. Unga ruxsat bering. «{ESKI}» esa ishdan ketgan xodimniki — uni ro'yxatdan chiqaring.":
        'Сегодня вы купили в салон новый планшет и ввели на нём логин салона — он ждёт разрешения. Разрешите его. А «{ESKI}» принадлежит уволившейся сотруднице — удалите его из списка.',
    'Qurilmalar topilmadi. Darsni qayta boshlang.':
        'Устройства не найдены. Начните урок заново.',
    '«{YANGI}» ga ruxsat berildi — endi xodimlar undan PIN bilan kira oladi.':
        '«{YANGI}» разрешено — теперь сотрудники могут входить с него по PIN.',
    '«{YANGI}» rad etilgan. U sizning qurilmangiz edi — darsni qayta boshlab, «Ruxsat berish» ni bosing.':
        '«{YANGI}» отклонено. Это было ваше устройство — начните урок заново и нажмите «Разрешить».',
    '«{YANGI}» hali ruxsat kutyapti. «Ruxsat berish» ni bosing.':
        '«{YANGI}» ещё ждёт разрешения. Нажмите «Разрешить».',
    "«{ESKI}» ro'yxatdan chiqarildi — undan endi kirib bo'lmaydi.":
        '«{ESKI}» удалено из списка — с него больше не войти.',
    "«{ESKI}» hali ro'yxatda. Shu qatordagi «Chiqarish» ni bosing.":
        '«{ESKI}» ещё в списке. Нажмите «Удалить» в этой строке.',
    '«{ASOSIY}» ham chiqarib yuborilgan — u salonning ishlab turgan qurilmasi edi. Darsni qayta boshlang.':
        '«{ASOSIY}» тоже удалено — а это было рабочее устройство салона. Начните урок заново.',
    "Menyuda «Sozlama» ni oching va «Qurilmalar va parol» bo'limiga kiring.":
        'Откройте в меню «Настройки» и перейдите в раздел «Устройства и пароль».',
    '«{YANGI} — yangi qurilma» qatoridagi «Ruxsat berish» ni bosing.':
        'Нажмите «Разрешить» в строке «{YANGI} — новое устройство».',
    '«{ESKI}» qatoridagi «Chiqarish» ni bosing va «Ha, chiqarish» bilan tasdiqlang.':
        'Нажмите «Удалить» в строке «{ESKI}» и подтвердите кнопкой «Да, удалить».',
    'Pastdagi ikki savolga javob bering.':
        'Ответьте на два вопроса ниже.',
    "«{YANGI} — yangi qurilma» ruxsat kutyapti. Uni bugun o'zingiz ulagansiz — «Ruxsat berish» ni bosing.":
        '«{YANGI} — новое устройство» ждёт разрешения. Вы подключили его сегодня сами — нажмите «Разрешить».',
    '«{ESKI}» — ishdan ketgan xodimniki, 40 kundan beri kirilmagan. Shu qatordagi «Chiqarish» ni bosing.':
        '«{ESKI}» — устройство уволившейся сотрудницы, с него не входили 40 дней. Нажмите «Удалить» в этой строке.',
    "Tizim qayta so'raydi: bu qurilmadagi ochiq sessiyalar darhol yopiladi. «Ha, chiqarish» ni bosing.":
        'Система переспрашивает: открытые сеансы на этом устройстве сразу закроются. Нажмите «Да, удалить».',
    "Pastda «Salon paroli» turibdi: yangi qurilma salon logini va shu parol bilan so'rov yuboradi. Endi ikki savolga javob bering.":
        'Внизу — «Пароль салона»: новое устройство отправляет запрос с логином салона и этим паролем. Теперь ответьте на два вопроса.',
    "Salon paroli faqat yangi qurilmani ulash uchun kerak. U almashtirilsa, ulangan qurilmalar ishlayveradi va xodimlarning PIN kodlari o'zgarmaydi.":
        'Пароль салона нужен только для подключения нового устройства. Если его сменить, подключённые устройства продолжают работать, а PIN-коды сотрудников не меняются.',
    "Xodim ishdan ketsa, uch ish qilinadi: qurilmasi ro'yxatdan chiqariladi, salon paroli almashtiriladi (u parolni biladi) va o'zi xodimlar ro'yxatida o'chirib qo'yiladi — PIN kodi ishlamasin.":
        'Когда сотрудник уходит, делают три вещи: удаляют его устройство из списка, меняют пароль салона (он его знает) и отключают его самого в списке сотрудников — чтобы PIN-код не работал.',
    'Sozlama → Qurilmalar va parol':
        'Настройки → Устройства и пароль',
    "Saloningizga kim kira olishini PIN'dan ham oldin qurilma hal qiladi: ro'yxatda yo'q planshet yoki telefondan hech kim — hatto PIN'ni bilsa ham — kira olmaydi. Bu ro'yxatni faqat siz yuritasiz.":
        'Кто может войти в ваш салон, ещё до PIN решает устройство: с планшета или телефона, которого нет в списке, не войдёт никто — даже зная PIN. Этот список ведёте только вы.',
    'Yangi qurilmaga ruxsat bera olasiz, keraksizini chiqara olasiz va salon parolini qachon almashtirishni bilasiz.':
        'Вы сможете разрешить новое устройство, удалить ненужное и будете знать, когда менять пароль салона.',
    "Qoida uchta: yangi qurilma — faqat o'zingiz ulagan bo'lsangiz ruxsat; xodim ketdi yoki qurilma yo'qoldi — darhol ro'yxatdan chiqarish (undagi sessiyalar o'sha zahoti yopiladi); parolni begona bilib qoldi — «Salon paroli → O'zgartirish» (kamida 8 belgi). Parol almashsa, ulangan qurilmalar ishlayveradi. Oxirgi ishonchli qurilmani tizim chiqartirmaydi — aks holda salonga hech kim kira olmay qolardi.":
        'Правила три: новое устройство — разрешать, только если подключили вы сами; сотрудник ушёл или устройство потеряно — сразу удалить из списка (сеансы на нём закроются в ту же секунду); пароль узнал посторонний — «Пароль салона → Изменить» (не меньше 8 символов). При смене пароля подключённые устройства продолжают работать. Последнее доверенное устройство система удалить не даст — иначе в салон не смог бы войти никто.',
    "Qurilmalar ro'yxati «Sozlama» ning «Xavfsizlik» guruhida. Ruxsat kutayotgan qurilma ro'yxat boshida turadi.":
        'Список устройств — в группе «Безопасность» в «Настройки». Устройство, ждущее разрешения, стоит в начале списка.',
}
