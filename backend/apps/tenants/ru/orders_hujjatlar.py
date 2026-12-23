"""orders/hujjatlar.py — ruscha tarjima (apps/tenants/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    'Salon:':
        'Салон:',
    'Filial:':
        'Филиал:',
    'Mijoz:':
        'Клиент:',
    'STIR:':
        'ИНН:',
    'Tel.:':
        'Тел.:',
    'Olib ketish:':
        'Выдача:',
    'Qaytarish:':
        'Возврат:',
    'Buyum':
        'Предмет',
    'Ijara narxi':
        'Цена проката',
    'Usul':
        'Способ',
    'Summa':
        'Сумма',
    'Qabul qildi':
        'Принял(а)',
    'kelmadi — hisobga olinmagan':
        'не пришёл — не учтён',
    'Mavsumiy ustama':
        'Сезонная надбавка',
    'Salonchi xizmati':
        'Услуга партнёра',
    'Narx':
        'Цена',
    "To'langan":
        'Оплачено',
    'Ushlab qolindi':
        'Удержано',
    'Qoldiq':
        'Остаток',
    'Tavsif':
        'Описание',
    'Qaytarish: {sana}. Holat tekshiruvi: {tekshiruv}.':
        'Возврат: {sana}. Проверка состояния: {tekshiruv}.',
    ' Kechikish: {kun} kun.':
        ' Просрочка: {kun} дн.',
    ' Jarima: {jarima} (garovdan ushlandi: {ushlandi}, qarz: {qarz}).':
        ' Штраф: {jarima} (удержано из залога: {ushlandi}, долг: {qarz}).',
    ' Tillo buyum qayta tortildi: {gr} g — {mos}.':
        ' Золотое изделие перевзвешено: {gr} г — {mos}.',
    'mos keldi':
        'совпал',
    'mos kelmadi':
        'не совпал',
    'Zakazni rasmiylashtirdi: {ism}':
        'Заказ оформил(а): {ism}',
    "Garov ijara haqi emas va libos shartnomada ko'rsatilgan holatda qaytarilganda to'liq qaytariladi; jarima yoki zarar bo'lsa, summasi garovdan ushlab qolinadi.":
        'Залог не является платой за прокат и возвращается полностью, если платье возвращено в состоянии, указанном в договоре; при штрафе или ущербе их сумма удерживается из залога.',
    'Mijoz garov sifatida pul qoldiradi. ':
        'Клиент оставляет в залог деньги. ',
    "Mijoz garov sifatida hujjat qoldiradi. Hujjat salonda seyfda saqlanadi va libos qaytarilganda qaytariladi; jarima yoki zarar bo'lsa, u to'lanmaguncha hujjat qaytarilmaydi.":
        'Клиент оставляет в залог документ. Документ хранится в сейфе салона и возвращается при возврате платья; при штрафе или ущербе документ не возвращается до их оплаты.',
    "Mijoz garov sifatida tillo buyum qoldiradi. Buyum tavsifi va og'irligi dalolatnomada yoziladi, qaytarishda qayta tortiladi; jarima yoki zarar bo'lsa, u to'lanmaguncha buyum qaytarilmaydi.":
        'Клиент оставляет в залог золотое изделие. Описание и вес изделия записываются в акт, при возврате оно перевзвешивается; при штрафе или ущербе изделие не возвращается до их оплаты.',
    'Mijoz garov sifatida pul qoldiradi ({_som(summa)}).':
        'Клиент оставляет в залог деньги ({_som(summa)}).',
    'Mijoz garov sifatida pul qoldiradi.':
        'Клиент оставляет в залог деньги.',
    'Chegirma tasdiqlanmaguncha shartnoma va kvitansiya chop etilmaydi.':
        'Пока скидка не одобрена, договор и квитанция не печатаются.',
    'Bekor qilingan zakazga shartnoma chop etilmaydi.':
        'Для отменённого заказа договор не печатается.',
    'Ijara predmeti va muddati':
        'Предмет и срок проката',
    "Salon quyida ko'rsatilgan libos va aksessuarlarni {zakaz.olib_ketish:%d.%m.%Y} dan {zakaz.qaytarish:%d.%m.%Y} gacha vaqtincha foydalanishga (ijaraga) beradi. Buyumlar sotilmaydi va mijozning mulkiga o'tmaydi.":
        'Салон передаёт указанные ниже платья и аксессуары во временное пользование (в прокат) с {zakaz.olib_ketish:%d.%m.%Y} по {zakaz.qaytarish:%d.%m.%Y}. Вещи не продаются и не переходят в собственность клиента.',
    "Ijara haqi jami {_som(zakaz.jami)}. Shundan {_som(tolangan)} to'langan, qoldiq {_som(zakaz.jami - tolangan)}. Qoldiq libos berilgunga qadar to'liq to'lanadi; qoldiq to'lanmaguncha libos berilmaydi.":
        'Плата за прокат составляет {_som(zakaz.jami)}. Из них оплачено {_som(tolangan)}, остаток {_som(zakaz.jami - tolangan)}. Остаток оплачивается полностью до выдачи платья; пока остаток не оплачен, платье не выдаётся.',
    'summasi pul garovidan ushlab qolinadi':
        'их сумма удерживается из денежного залога',
    ' yoki ':
        ' или ',
    "{buyumlar} jarima to'lanmaguncha qaytarilmaydi":
        '{buyumlar} не возвращается до оплаты штрафа',
    "Libos berilayotganda mijoz garov qoldiradi ({nomlar}). Garov ijara haqi emas va libos shartnomadagi holatda qaytarilganda to'liq qaytariladi; jarima yoki zarar bo'lsa, ":
        'При выдаче платья клиент оставляет залог ({nomlar}). Залог не является платой за прокат и возвращается полностью, если платье возвращено в состоянии, указанном в договоре; при штрафе или ущербе ',
    'Qaytarish va zarar uchun javobgarlik':
        'Возврат и ответственность за ущерб',
    "Mijoz buyumlarni {zakaz.qaytarish:%d.%m.%Y} kuni toza va butun holda qaytaradi. Qaytarishda buyum holati tekshiriladi (dog', yirtiq, yo'qolgan aksessuar). Mijoz aybi bilan yetkazilgan zarar uchun salon belgilagan summani to'laydi.":
        'Клиент возвращает вещи {zakaz.qaytarish:%d.%m.%Y} чистыми и целыми. При возврате проверяется состояние вещей (пятна, разрывы, утерянные аксессуары). За ущерб, причинённый по вине клиента, клиент оплачивает сумму, установленную салоном.',
    "Buyumlar belgilangan kundan kech qaytarilsa, har bir kechikkan kun uchun {_som(soz.kechikish_kunlik_summa)} jarima to'lanadi.":
        'Если вещи возвращены позже установленного дня, за каждый день просрочки оплачивается штраф {_som(soz.kechikish_kunlik_summa)}.',
    ' ({qoida[i - 1][0] - 1} kungacha)':
        ' (до {qoida[i - 1][0] - 1} дн.)',
    "{kun} kun va undan ko'p{yuqori} qolganda — {foiz}%":
        'при {kun} дн. и более{yuqori} — {foiz}%',
    '{oldingi} kundan kam qolganda — {foiz}%':
        'при менее чем {oldingi} дн. — {foiz}%',
    'istalgan vaqtda — {foiz}%':
        'в любое время — {foiz}%',
    'Bekor qilish va avansni qaytarish':
        'Отмена заказа и возврат аванса',
    "Shaxsiy ma'lumotlar":
        'Персональные данные',
    "Mijoz ushbu shartnomani bajarish maqsadida o'zining shaxsiy ma'lumotlari (F.I.O., telefon, garov ma'lumotlari) salon tomonidan qayta ishlanishiga va O'zbekiston hududida saqlanishiga rozilik beradi.":
        'Клиент даёт согласие на обработку салоном своих персональных данных (Ф.И.О., телефон, данные залога) в целях исполнения настоящего договора и на их хранение на территории Республики Узбекистан.',
    'Ijara shartnomasi № {zakaz.raqam}':
        'Договор проката № {zakaz.raqam}',
    'Zakaz libos berilgunga qadar bekor qilinishi mumkin. ':
        'Заказ можно отменить до выдачи платья. ',
    '. Libos berilgandan keyin zakaz bekor qilinmaydi, faqat muddatidan oldin qaytariladi.':
        '. После выдачи платья заказ не отменяется, возможен только досрочный возврат.',
    "To'langan summaning qaytariladigan qismi olib ketish sanasigacha qolgan kunga bog'liq: ":
        'Возвращаемая часть оплаченной суммы зависит от количества дней, оставшихся до даты выдачи: ',
    "Avans — zakaz summasining {avans_foizi}% i (bu zakazda {_som(zakaz.jami)} dan {_som(avans)}). Avansning qaytariladigan qismi olib ketish sanasigacha qolgan kunga bog'liq: ":
        'Аванс — {avans_foizi}% суммы заказа (в этом заказе {_som(avans)} от {_som(zakaz.jami)}). Возвращаемая часть аванса зависит от количества дней, оставшихся до даты выдачи: ',
    ". Avansdan ortiq oldindan to'langan summa to'liq qaytariladi":
        '. Сумма, оплаченная сверх аванса, возвращается полностью',
    "Avansning qaytariladigan qismi olib ketish sanasigacha qolgan kunga bog'liq: ":
        'Возвращаемая часть аванса зависит от количества дней, оставшихся до даты выдачи: ',
    ". Avans — bron qilishda avans sifatida to'langan summa; avansdan tashqari oldindan to'langan summa to'liq qaytariladi":
        '. Аванс — сумма, оплаченная при бронировании в качестве аванса; сумма, оплаченная заранее сверх аванса, возвращается полностью',
    "Zakazda hali to'lov yo'q.":
        'По заказу ещё нет оплат.',
    "To'lov kvitansiyasi (zakaz № {zakaz.raqam})":
        'Квитанция об оплате (заказ № {zakaz.raqam})',
    "Zakazda garov yo'q.":
        'В заказе нет залога.',
    'Jarimaga ushlab qolindi':
        'Удержан в счёт штрафа',
    '{_som(z.summa - ushlandi)} qaytarildi, {_som(ushlandi)} jarimaga ushlab qolindi':
        'возвращено {_som(z.summa - ushlandi)}, удержано в счёт штрафа {_som(ushlandi)}',
    '{z.tavsif}, {z.ogirlik_gr} g, taxminiy qiymati {_som(z.summa)}':
        '{z.tavsif}, {z.ogirlik_gr} г, ориентировочная стоимость {_som(z.summa)}',
    "Garov qabul qilish{' va qaytarish' if akt else ''} dalolatnomasi (zakaz № {zakaz.raqam})":
        "Акт приёма{' va qaytarish' if akt else ''} залога (заказ № {zakaz.raqam})",
    ' va qaytarish':
        ' и возврата',
    # ilova lug'atida «Qaytarildi» — zakaz holati (Возвращён); hujjatda — qaytarilgan pul
    'Qaytarildi':
        'Возвращено',
    # pul birligi (Hujjat.jsx summalar yonida) — kichik harfli bitta so'z, satr yig'uvchi olmaydi
    "so'm":
        'сум',
}
