"""notify/services.py — ruscha tarjima (apps/tenants/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "Mijoz bilan bog'lanildi (Telegram)":
        'Связались с клиентом (Telegram)',
    'Salon bloklangan: amal bajarilmaydi.':
        'Салон заблокирован: действие не выполняется.',
    "Kunlik eslatmalar (kimga qo'ng'iroq qilish)":
        'Ежедневные напоминания (кому позвонить)',
    'Kunlik hisobot':
        'Ежедневный отчёт',
    'Haftalik xulosa (dushanba)':
        'Недельная сводка (понедельник)',
    'Kassa farqlari va tuzatishlar':
        'Расхождения кассы и исправления',
    'Yangi libos va sanoq':
        'Новые платья и инвентаризация',
    "Qaror so'rovlari va javoblari":
        'Запросы на решение и ответы',
    'Qaytmagan libos, zalog va kassa ogohlantirishlari':
        'Невозвращённые платья, залог и предупреждения по кассе',
    "Obuna muddati va to'lovi":
        'Срок и оплата подписки',
    " so'm":
        ' сум',
    '🔔 {xabar.xodim.salon.nomi}: yangi xabar':
        '🔔 {xabar.xodim.salon.nomi}: новое сообщение',
    "👁 Ko'rsatish":
        '👁 Показать',
    '🗞 Jamlanma · {len(xabarlar)} ta xabar':
        '🗞 Сводка · сообщений: {len(xabarlar)}',
    'Xabar topilmadi.':
        'Сообщение не найдено.',
    "Kod noto'g'ri yoki muddati o'tgan. Ilovada «Telegramni ulash» tugmasini qayta bosing.":
        'Код неверный или устарел. В приложении снова нажмите «Подключить Telegram».',
    '{u.xodim.ism}, Telegram ulandi. Endi Libosa xabarlari shu yerga keladi.':
        '{u.xodim.ism}, Telegram подключён. Теперь сообщения Libosa будут приходить сюда.',
    "Chegirma so'rovi\nZakaz #{z.raqam}, jami {som(z.jami)}": "Запрос скидки\nЗаказ #{z.raqam}, итого {som(z.jami)}",
    "{sorov.sotuvchi.ism if sorov.sotuvchi else 'Sotuvchi'} {miqdor} chegirma so'radi.":
        "{sorov.sotuvchi.ism if sorov.sotuvchi else 'Sotuvchi'} просит скидку {miqdor}.",
    'Sabab: {nomi}. {sorov.izoh}': 'Причина: {nomi}. {sorov.izoh}',
    'Sabab: {nomi}': 'Причина: {nomi}',
    'Yangi zakaz\n':
        'Новый заказ\n',
    "Noma'lum buyruq.":
        'Неизвестная команда.',
    'Bu amal faqat shu salon rahbariga ruxsat etilgan.':
        'Это действие доступно только руководителю этого салона.',
    "Salon «faqat ko'rish» holatida.":
        'Салон в режиме «только просмотр».',
    'Tasdiqlandi: chegirma {som(s.tasdiqlangan_summa)}. Zakaz #{s.zakaz.raqam}, yangi jami {som(s.zakaz.jami)}.':
        'Одобрено: скидка {som(s.tasdiqlangan_summa)}. Заказ #{s.zakaz.raqam}, новая сумма {som(s.zakaz.jami)}.',
    'Rad etildi. Zakaz #{s.zakaz.raqam} chegirmasiz narxda davom etadi.':
        'Отклонено. Заказ #{s.zakaz.raqam} остаётся по цене без скидки.',
    'Tasdiqlandi: {som(x.summa)}.':
        'Одобрено: {som(x.summa)}.',
    'Rad etildi: {som(x.summa)}.':
        'Отклонено: {som(x.summa)}.',
    "{x.ism} bloklanmagan (muddat o'tgan yoki allaqachon ochilgan).":
        '{x.ism}: блокировки нет (срок истёк или уже снята).',
    '{x.ism} blokdan chiqarildi.':
        '{x.ism}: блокировка снята.',
    'Allaqachon belgilangan.':
        'Уже отмечено.',
    "Belgilandi: {x.ism} bog'landi.":
        'Отмечено: {x.ism} связался(-ась) с клиентом.',
    'Bu amal faqat platforma egasiga ruxsat etilgan.':
        'Это действие доступно только владельцу платформы.',
    'Sanagan summangizni ilovada kiriting: Kassa → «Sizga topshirilgan pul» → «Boshqa summa».':
        'Введите пересчитанную сумму в приложении: Касса → «Переданные вам деньги» → «Другая сумма».',
    'Qabul qilindi: {som(t.qabul_summa)}.':
        'Принято: {som(t.qabul_summa)}.',
    ' · zakaz #{t.zakaz.raqam}':
        ' · заказ #{t.zakaz.raqam}',
    '🧾 {t.get_usul_display()} cheki: {som(t.summa)}{z}':
        '🧾 Чек ({t.get_usul_display()}): {som(t.summa)}{z}',
    "Chekni yuborib bo'lmadi — ilovada Kassa → O'tkazmalar dan ko'ring.":
        'Не удалось отправить чек — посмотрите в приложении: Касса → «Переводы».',
    'Chek yuborildi.':
        'Чек отправлен.',
    'Keldi — tasdiqlandi.':
        'Поступили — подтверждено.',
    "Kelmadi — to'lov hisobdan chiqarildi, xodimga xabar berildi.":
        'Не поступили — оплата снята с учёта, сотрудник уведомлён.',
    'Bu amal faqat salon rahbariga ruxsat etilgan.':
        'Это действие доступно только руководителю салона.',
    "Bugun platforma egasiga xabar berilgan. To'lov tekshirilgach obuna uzaytiriladi.":
        'Владелец платформы сегодня уже уведомлён. После проверки оплаты подписка будет продлена.',
    "Platforma egasiga xabar yetmadi. Birozdan keyin qayta urinib ko'ring.":
        'Сообщение владельцу платформы не дошло. Попробуйте чуть позже.',
    "Platforma egasiga xabar berildi. To'lov tekshirilgach obuna uzaytiriladi.":
        'Владелец платформы уведомлён. После проверки оплаты подписка будет продлена.',
    '✅ Ruxsat':
        '✅ Разрешить',
    '❌ Rad':
        '❌ Отклонить',
    "Yangi qurilma ruxsat so'ramoqda:\n{_qurilma_tavsifi(qurilma)}":
        'Новое устройство запрашивает доступ:\n{_qurilma_tavsifi(qurilma)}',
    "Salon «faqat ko'rish» holatida: qurilmalarni o'zgartirib bo'lmaydi.":
        'Салон в режиме «только просмотр»: устройства изменить нельзя.',
    "Oxirgi ishonchli qurilmani chiqarib bo'lmaydi: hech kim kira olmay qoladi.":
        'Нельзя удалить последнее доверенное устройство: никто не сможет войти.',
    "Qurilma allaqachon ro'yxatdan chiqarilgan.":
        'Устройство уже удалено из списка.',
    'Havola eskirgan yoki allaqachon ishlatilgan. Qurilmada «Telegram orqali tasdiqlash» ni qayta bosing.':
        'Ссылка устарела или уже использована. На устройстве снова нажмите «Подтвердить через Telegram».',
    'Bu havola faqat shu salon rahbari uchun.':
        'Эта ссылка только для руководителя этого салона.',
    '{_qurilma_tavsifi(q)} allaqachon ishonchli.':
        '{_qurilma_tavsifi(q)} — уже доверенное устройство.',
    "Yangi qurilma kirmoqchi:\n{_qurilma_tavsifi(q)}\nSalon: {q.salon.nomi}\n\nBu qurilma hozir sizning qo'lingizdami? Aks holda «Yo'q» ni bosing.":
        'Новое устройство пытается войти:\n{_qurilma_tavsifi(q)}\nСалон: {q.salon.nomi}\n\nЭто устройство сейчас у вас в руках? Если нет — нажмите «Нет».',
    '✅ Ha, bu men':
        '✅ Да, это я',
    "❌ Yo'q":
        '❌ Нет',
    '«{q.nomi}» allaqachon ishonchli.':
        '«{q.nomi}» — уже доверенное устройство.',
    "Havola muddati o'tgan. Qurilmada «Telegram orqali tasdiqlash» ni qayta bosing.":
        'Срок ссылки истёк. На устройстве снова нажмите «Подтвердить через Telegram».',
    'Ruxsat berildi: «{q.nomi}».':
        'Доступ разрешён: «{q.nomi}».',
    "«{q.nomi}» rad etildi va ro'yxatdan chiqarildi.":
        '«{q.nomi}» отклонено и удалено из списка.',
    ' «{qurilma.nomi}» qurilmasidan':
        ' с устройства «{qurilma.nomi}»',
    "🔐 Libosa:{joy} {xodim.ism} nomidan kirish so'raldi.\nSiz bo'lsangiz — «Ruxsat berish»ni bosing, ilova o'zi kiradi.\n\nYoki ilovada kirish kodi: {kod}\n5 daqiqa amal qiladi. Hech kimga bermang.":
        '🔐 Libosa: запрошен вход от имени {xodim.ism}{joy}.\nЕсли это вы — нажмите «Разрешить вход», приложение войдёт само.\n\nИли код входа в приложении: {kod}\nДействует 5 минут. Никому не сообщайте.',
    '✅ Ruxsat berish':
        '✅ Разрешить вход',
    '❌ Bu men emas':
        '❌ Это не я',
    "So'rov topilmadi: kirish allaqachon bajarilgan yoki bekor qilingan.":
        'Запрос не найден: вход уже выполнен или отменён.',
    "Bu so'rov sizga tegishli emas.":
        'Этот запрос не относится к вам.',
    "So'rov muddati o'tgan. Ilovada PIN kodni qayta kiriting.":
        'Срок запроса истёк. Снова введите PIN-код в приложении.',
    "Kirish rad etildi. Agar bu siz bo'lmasangiz, PIN kodingizni almashtiring.":
        'Вход отклонён. Если это были не вы, смените PIN-код.',
    "✅ Ruxsat berildi — ilova o'zi kiradi.":
        '✅ Доступ разрешён — приложение войдёт само.',
    'Xodim':
        'Сотрудник',
}
