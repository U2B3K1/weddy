"""notify/bot_menyu.py — ruscha tarjima (apps/tenants/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "Bu bo'lim botdan olib tashlandi.\n• Kunlik hisobot va eslatmalar o'z vaqtida o'zi keladi.\n• Qaror so'rovlari (chegirma, xarajat, o'tkazma) kelgan paytda o'z tugmasi bilan chiqadi; javobsiz qolgani — ilovada qo'ng'iroqcha (🔔) → «Qaroringiz kerak».\n• Bugungi va ertangi ishlar — ilovada.":
        'Этот раздел убран из бота.\n• Ежедневный отчёт и напоминания приходят сами в своё время.\n• Запросы на решение (скидка, расход, перевод) приходят сразу со своей кнопкой; оставшиеся без ответа — в приложении: колокольчик (🔔) → «Нужно ваше решение».\n• Дела на сегодня и завтра — в приложении.',
    "Bu bo'lim botdan olib tashlandi — hisobot o'z vaqtida o'zi keladi.":
        'Этот раздел убран из бота — отчёт приходит сам в своё время.',
    "💳 To'lov":
        '💳 Оплата',
    '«Libosa» ilovasida (yozish maydoni yonidagi «Libosa» tugmasi)':
        'в приложении «Libosa» (кнопка «Libosa» рядом с полем ввода)',
    "🔎 Men zakaz va liboslarni qidirmayman — ularni ilovada ko'rasiz:\n• Zakaz — ilovaning tepasidagi qidiruvga (telefonda 🔍 belgisi) zakaz raqami, mijoz telefoni yoki ismini yozing.\n• Libos shu kunlarga bo'shmi — Zakazlar → «Bandlik kalendari» yoki Kassa → «Yangi zakaz» da sanalarni tanlang.\nDastur bo'yicha savolingiz bo'lsa, shu yerga yozing.":
        '🔎 Я не ищу заказы и платья — их вы видите в приложении:\n• Заказ — введите номер заказа, телефон или имя клиента в поиск вверху приложения (на телефоне — значок 🔍).\n• Свободно ли платье на эти даты — выберите даты в Заказы → «Календарь занятости» или Касса → «Новый заказ».\nЕсли есть вопрос по программе — напишите сюда.',
    "Libosa boti. Eslatma, hisobot va qaror so'rovlari shu chatga o'zi keladi.":
        'Бот Libosa. Напоминания, отчёты и запросы на решение приходят в этот чат сами.',
    "Sozlamalar va boshqa bo'limlar — {ILOVA_QAYERDA}.":
        'Настройки и другие разделы — {ILOVA_QAYERDA}.',
    "Savolingiz bo'lsa, shu yerga yozing — dasturda nimani qayerdan topishni tushuntiraman.":
        'Если есть вопрос — напишите сюда, я объясню, где что найти в программе.',
    "Savol yoki muammo bo'lsa — /yordam.":
        'Если есть вопрос или проблема — /yordam.',
    'Pastki menyu olib tashlandi.\n':
        'Нижнее меню убрано.\n',
    "🧾 To'lov chekini shu xabarga javob qilib yuboring":
        '🧾 Отправьте чек об оплате ответом на это сообщение',
    'Libosa boti. Ulash uchun ilovada «Telegramni ulash» tugmasini bosing.':
        'Бот Libosa. Чтобы подключиться, нажмите в приложении «Подключить Telegram».',
    'Bu amal sizga ruxsat etilmagan.':
        'Это действие вам не разрешено.',
    '{sarlavha}🧾 Zakaz #{z.raqam} · {z.get_holat_display()}':
        '{sarlavha}🧾 Заказ #{z.raqam} · {z.get_holat_display()}',
    '💵 Jami {som(z.jami)}':
        '💵 Итого {som(z.jami)}',
    "💵 Jami {som(z.jami)} · to'langan {som(tolangan)} · qoldiq {som(z.jami - tolangan)}":
        '💵 Итого {som(z.jami)} · оплачено {som(tolangan)} · остаток {som(z.jami - tolangan)}',
    "💵 Jami {som(z.jami)} · to'langan {som(tolangan)}":
        '💵 Итого {som(z.jami)} · оплачено {som(tolangan)}',
    'Sotuvchi: {z.sotuvchi.ism}':
        'Продавец: {z.sotuvchi.ism}',
    "Kassa yopiq: ochiq smena yo'q.":
        'Касса закрыта: открытой смены нет.',
    '💰 Kassa · Umumiy kassa — smena ochiq{ochgan}':
        '💰 Касса · Общая касса — смена открыта{ochgan}',
    "💰 Kassa{' · ' + s.filial.nomi if s.filial_id else ''} — smena ochiq{ochgan}":
        "💰 Касса{' · ' + s.filial.nomi if s.filial_id else ''} — смена открыта{ochgan}",
    "Kassadagi naqd (hisob bo'yicha): {som(h['hisobdagi_qoldiq'])}":
        "Наличные в кассе (по учёту): {som(h['hisobdagi_qoldiq'])}",
    "Smenadagi naqd tushum: {som(h['tushum'])}":
        "Наличная выручка за сегодня: {som(h['tushum'])}",
    'Naqdsiz — {naqdsiz}':
        'Безналичные — {naqdsiz}',
    "Xarajat: {som(h['xarajatlar'])}":
        "Расход: {som(h['xarajatlar'])}",
    "{sarlavha}: yo'q":
        '{sarlavha}: нет',
    "… va yana (ilovada to'liq)":
        '… и ещё (полностью — в приложении)',
    'Bugun olib ketiladi':
        'Сегодня выдаются',
    'Bugun qaytariladi':
        'Сегодня возвращаются',
    '⚠️ Kechikkan':
        '⚠️ Просрочено',
    'Primerka:\n':
        'Примерка:\n',
    "🎁 Bonus ({bugun:%m.%Y}): hozircha yo'q — libos qaytarib olingach hisoblanadi":
        '🎁 Бонус ({bugun:%m.%Y}): пока нет — начисляется после возврата платья',
    "🎁 Bonus ({bugun:%m.%Y}): {som(men['bonus'])} — {men['zakazlar']} ta yopilgan zakaz":
        "🎁 Бонус ({bugun:%m.%Y}): {som(men['bonus'])} — закрытых заказов: {men['zakazlar']}",
    'Yangilandi: {hozir:%H:%M}':
        'Обновлено: {hozir:%H:%M}',
    '⏰ Eslatma vaqti':
        '⏰ Время напоминаний',
    '🙈 Maxfiylik':
        '🙈 Конфиденциальность',
    '‹ Sozlamalar':
        '‹ Настройки',
    "🔔 Bildirishnoma turlari · {x.salon.nomi}\nQaysi xabarlar kelib tursin? Bosib yoqing yoki o'chiring.\n✅ — keladi, 🔕 — kelmaydi.\n\nYangi zakaz va zakaz o'zgarishi doim keladi (ovozsiz) — chatda mijozlar arxivi bo'lib qoladi: ilova ishlamay qolsa ham ma'lumot shu yerda.\nQaror va pul bilan bog'liq xabarlar (chegirma, xarajat, o'tkazma, yangi qurilma, qaytmagan libos, obuna) ham doim keladi.":
        '🔔 Типы уведомлений · {x.salon.nomi}\nКакие сообщения присылать? Нажмите, чтобы включить или выключить.\n✅ — приходит, 🔕 — не приходит.\n\nНовый заказ и изменения заказа приходят всегда (без звука) — в чате остаётся архив клиентов: даже если приложение не работает, данные здесь.\nСообщения о решениях и деньгах (скидка, расход, перевод, новое устройство, невозвращённое платье, подписка) тоже приходят всегда.',
    '⏰ Eslatma vaqti\nKunlik eslatmalar (ertaga olib ketadi, bugun qaytaradi, kechikdi, primerka) ertalab soat nechada kelsin?\n\nPrimerkaga bir soat qolganda yana bir marta eslatishni ham yoqish mumkin.':
        '⏰ Время напоминаний\nВо сколько утром присылать ежедневные напоминания (завтра выдача, сегодня возврат, просрочка, примерка)?\n\nМожно также включить повторное напоминание за час до примерки.',
    'Primerkadan 1 soat oldin':
        'За 1 час до примерки',
    '\n\nMuhim xabarlar tinch vaqtda ham kelsinmi? ✅ — darhol keladi, 🌙 — ertalabgacha kutadi.':
        '\n\nПрисылать важные сообщения и в тихое время? ✅ — сразу, 🌙 — ждут до утра.',
    "🌙 Tinch vaqt\nShu oraliqda odatiy xabarlar yig'ilib turadi va tinch vaqt tugagach bitta xabar bo'lib keladi.\n\nXavfsizlik xabarlari (yangi qurilma, PIN bloklanishi) doim darhol keladi.":
        '🌙 Тихое время\nВ этот промежуток обычные сообщения копятся и приходят одним сообщением, когда тихое время закончится.\n\nСообщения безопасности (новое устройство, блокировка PIN) всегда приходят сразу.',
    "O'chiq":
        'Выключено',
    "🙈 Maxfiylik\nTo'liq matn — xabar chatda darhol o'qiladi.\nYashirin — chatda faqat «yangi xabar» deb chiqadi; mazmuni «👁 Ko'rsatish» bosilganda ochiladi (telefon ekranida va chat ro'yxatida mijoz ismi, summa ko'rinmaydi).\n\nKirish kodi va o'zingiz so'ragan ma'lumot har doim ochiq keladi.":
        '🙈 Конфиденциальность\nПолный текст — сообщение сразу читается в чате.\nСкрытый — в чате видно только «новое сообщение»; текст открывается по кнопке «👁 Показать» (на экране телефона и в списке чатов не видно имени клиента и суммы).\n\nКод входа и данные, которые вы запросили сами, всегда приходят открыто.',
    "To'liq matn":
        'Полный текст',
    'Yashirin':
        'Скрытый',
    "{s['eslatma']:02d}:00, primerkadan 1 soat oldin ham":
        "{s['eslatma']:02d}:00, а также за 1 час до примерки",
    '{tinch}, {kutadi} ta muhim xabar ertalabgacha kutadi':
        '{tinch}, важных сообщений ждут до утра: {kutadi}',
    "to'liq matn":
        'полный текст',
    "💬 Qo'llab-quvvatlash":
        '💬 Поддержка',
    '⚙️ Sozlamalar · {x.salon.nomi}\n\n':
        '⚙️ Настройки · {x.salon.nomi}\n\n',
    'Saqlandi':
        'Сохранено',
    "{nom}: o'chirildi":
        '{nom}: выключено',
    '{nom}: yoqildi':
        '{nom}: включено',
    'Muddat belgilanmagan':
        'Срок не задан',
    'Obuna':
        'Подписка',
    '{tur} {muddat:%d.%m.%Y} gacha — {qolgan} kun qoldi':
        '{tur}: до {muddat:%d.%m.%Y} — осталось {qolgan} дн.',
    '{tur} bugun tugaydi ({muddat:%d.%m.%Y})':
        '{tur}: заканчивается сегодня ({muddat:%d.%m.%Y})',
    '{tur} {muddat:%d.%m.%Y} da tugagan ({-qolgan} kun oldin)':
        '{tur}: закончилась {muddat:%d.%m.%Y} ({-qolgan} дн. назад)',
    "Oxirgi to'lov: {sana:%d.%m.%Y} — {oxirgi.oylar} oy, {som(oxirgi.summa)}":
        'Последняя оплата: {sana:%d.%m.%Y} — {oxirgi.oylar} мес., {som(oxirgi.summa)}',
    "Oxirgi to'lov: {sana:%d.%m.%Y} — {oxirgi.oylar} oy":
        'Последняя оплата: {sana:%d.%m.%Y} — {oxirgi.oylar} мес.',
    'Tarif: {tarif.nomi} — oyiga {som(tarif.oylik_narx)}':
        'Тариф: {tarif.nomi} — {som(tarif.oylik_narx)} в месяц',
    'Tarif: {tarif.nomi}':
        'Тариф: {tarif.nomi}',
    "💳 To'lov · {s.nomi}":
        '💳 Оплата · {s.nomi}',
    "Salon hozir «faqat ko'rish» rejimida — to'lovdan keyin to'liq ochiladi.":
        'Салон сейчас в режиме «только просмотр» — после оплаты откроется полностью.',
    "⏳ To'lovingiz tekshirilmoqda — platforma egasi tasdiqlagach xabar keladi.":
        '⏳ Ваш платёж проверяется — после подтверждения владельцем платформы придёт сообщение.',
    "To'lov ma'lumoti hali kiritilmagan. Platforma egasi bilan bog'laning.":
        'Реквизиты для оплаты ещё не указаны. Свяжитесь с владельцем платформы.',
    '📋 Karta raqamini nusxalash':
        '📋 Скопировать номер карты',
    "To'lov qilish:":
        'Как оплатить:',
    "To'lagach chekni yuboring — platforma egasiga boradi.":
        'После оплаты отправьте чек — он уйдёт владельцу платформы.',
    '🧾 Chek yuborish':
        '🧾 Отправить чек',
    '{CHEK_SORAV}.\nSalon: {x.salon.nomi}\nRasm (skrinshot) yoki PDF fayl.':
        '{CHEK_SORAV}.\nСалон: {x.salon.nomi}\nФото (скриншот) или PDF-файл.',
    'Chek rasmi':
        'Фото чека',
    '{CHEK_SORAV}.\nSalon: {x.salon.nomi}\nYangi tarif: {t.nomi}\nRasm (skrinshot) yoki PDF fayl.':
        '{CHEK_SORAV}.\nСалон: {x.salon.nomi}\nНовый тариф: {t.nomi}\nФото (скриншот) или PDF-файл.',
    "📦 Tarifni o'zgartirish":
        '📦 Сменить тариф',
    "⚠️ Hozirgi obunangizdan {kun} kun qoldi ({s.obuna_muddati():%d.%m.%Y} gacha). Yangi tarifga o'tsangiz, bu kunlar kuyadi — qaytarilmaydi: yangi tarif muddati to'lov tasdiqlangan kundan boshlanadi.":
        '⚠️ До конца текущей подписки осталось {kun} дн. (до {s.obuna_muddati():%d.%m.%Y}). При переходе на новый тариф эти дни сгорят — они не возвращаются: срок нового тарифа начинается со дня подтверждения оплаты.',
    '📦 {s.nomi}: hozirgi tarif — {hozir}.':
        '📦 {s.nomi}: текущий тариф — {hozir}.',
    "Qaysi tarifga o'tmoqchisiz? Yangi tarif to'lov bilan ochiladi.":
        'На какой тариф хотите перейти? Новый тариф открывается после оплаты.',
    "Boshqa tarif yo'q.":
        'Других тарифов нет.',
    "Tarif topilmadi. «To'lov» → «Tarifni o'zgartirish» ni qaytadan bosing.":
        'Тариф не найден. Нажмите «Оплата» → «Сменить тариф» ещё раз.',
    '📦 «{t.nomi}» tarifi':
        '📦 Тариф «{t.nomi}»',
    "Oylik to'lov: {som(t.oylik_narx)}":
        'Ежемесячная оплата: {som(t.oylik_narx)}',
    "Tarifda narx yo'q.":
        'У тарифа нет цены.',
    'Limit: {t.xodim_limit} xodim, {t.filial_limit} filial.':
        'Лимит: {t.xodim_limit} сотр., {t.filial_limit} филиал(ов).',
    "👑 Premium: o'z logongiz va dastur ikonkangiz.":
        '👑 Премиум: ваш логотип и значок приложения.',
    'Premium yopiladi: ilova yana Libosa logosi bilan ishlaydi.':
        'Премиум закроется: приложение снова будет с логотипом Libosa.',
    "To'lovni qiling va chekni yuboring — platforma egasi tasdiqlagach salon shu tarifga o'tadi.":
        'Оплатите и отправьте чек — после подтверждения владельцем платформы салон перейдёт на этот тариф.',
    '🧾 «{t.nomi}» uchun chek yuborish':
        '🧾 Отправить чек за «{t.nomi}»',
    "«{tarif_nomi}» tarifi topilmadi. «To'lov» → «Tarifni o'zgartirish» ni qaytadan bosing.":
        'Тариф «{tarif_nomi}» не найден. Нажмите «Оплата» → «Сменить тариф» ещё раз.',
    "✅ Chek platforma egasiga yuborildi. To'lov tekshirilgach salon «{tarif.nomi}» tarifiga o'tkaziladi.":
        '✅ Чек отправлен владельцу платформы. После проверки оплаты салон перейдёт на тариф «{tarif.nomi}».',
    ' · {t.xodim_limit} xodim':
        ' · {t.xodim_limit} сотр.',
    ' · {t.filial_limit} filial':
        ' · {t.filial_limit} филиал(ов)',
    'Bot rasm va fayllarni qabul qilmaydi.':
        'Бот не принимает фото и файлы.',
    "To'lov chekini yuborish uchun: «Libosa» tugmasi → «To'lov» → «Chek yuborish».":
        'Чтобы отправить чек об оплате: кнопка «Libosa» → «Оплата» → «Отправить чек».',
    "Salon aniqlanmadi. «Libosa» tugmasi → «To'lov» → «Chek yuborish» ni qaytadan bosing.":
        'Салон не определён. Снова нажмите кнопку «Libosa» → «Оплата» → «Отправить чек».',
    'Faqat rasm yoki PDF fayl qabul qilinadi.':
        'Принимаются только фото или PDF-файл.',
    "Bugun {CHEK_KUNLIK_MAKS} ta chek yuborilgan. Platforma egasi ularni ko'rib chiqadi.":
        'Сегодня уже отправлено чеков: {CHEK_KUNLIK_MAKS}. Владелец платформы их рассмотрит.',
    'Chek platforma egasiga yetmadi. Birozdan keyin qayta yuboring.':
        'Чек не дошёл до владельца платформы. Отправьте ещё раз чуть позже.',
    "✅ Chek platforma egasiga yuborildi. To'lov tekshirilgach obuna uzaytiriladi.":
        '✅ Чек отправлен владельцу платформы. После проверки оплаты подписка будет продлена.',
    "\nQanday to'lash — pastdagi «💳 To'lov» tugmasida.":
        '\nКак оплатить — кнопка «💳 Оплата» ниже.',
    '⏳ {salon.nomi}: {tur.lower()} muddati {muddat:%d.%m.%Y} da tugaydi — {qolgan} kun qoldi.\nSalon uzilishsiz ishlashi uchun obunani uzaytiring.{qanday}':
        '⏳ {salon.nomi}: срок {tur.lower()} истекает {muddat:%d.%m.%Y} — осталось {qolgan} дн.\nПродлите подписку, чтобы салон работал без перерывов.{qanday}',
    '⏳ {salon.nomi}: {tur.lower()} muddati bugun tugaydi.\nSalon uzilishsiz ishlashi uchun obunani uzaytiring.{qanday}':
        '⏳ {salon.nomi}: срок {tur.lower()} истекает сегодня.\nПродлите подписку, чтобы салон работал без перерывов.{qanday}',
    "⚠️ {salon.nomi}: {tur.lower()} muddati {muddat:%d.%m.%Y} da tugagan. Ertadan salon «faqat ko'rish» rejimiga o'tadi: yangi zakaz ochilmaydi, boshlangan zakazlarni yakunlash mumkin. Obunani bugun uzaytiring.{qanday}":
        '⚠️ {salon.nomi}: срок {tur.lower()} истёк {muddat:%d.%m.%Y}. С завтрашнего дня салон перейдёт в режим «только просмотр»: новые заказы открыть нельзя, начатые можно завершить. Продлите подписку сегодня.{qanday}',
    "⚠️ {salon.nomi}: {tur.lower()} muddati {muddat:%d.%m.%Y} da tugadi. Salon yana {kun} kun odatdagidek ishlaydi, keyin «faqat ko'rish» rejimiga o'tadi. Obunani uzaytiring.{qanday}":
        '⚠️ {salon.nomi}: срок {tur.lower()} истёк {muddat:%d.%m.%Y}. Салон ещё {kun} дн. работает как обычно, затем перейдёт в режим «только просмотр». Продлите подписку.{qanday}',
    'sinov':
        'пробного периода',
    'obuna':
        'подписки',
    "o'chiq":
        'выключено',
    'yashirin':
        'скрытый',
    '🔔 Bildirishnoma turlari':
        '🔔 Типы уведомлений',
    'Yangi zakaz':
        'Новый заказ',
    '✍️ Tasdiqlash uchun shu xabarga javob qilib yozing.':
        '✍️ Чтобы подтвердить, напишите ответом на это сообщение.',
    '{kod(toplam[0])}–{kod(toplam[-1])} ({len(toplam)} ta libos)':
        '{kod(toplam[0])}–{kod(toplam[-1])} ({len(toplam)} платьев)',
    '{kod(toplam[0])}–{kod(toplam[-1])} ({len(toplam)} ta aksessuar)':
        '{kod(toplam[0])}–{kod(toplam[-1])} ({len(toplam)} аксессуаров)',
    'Ijara narxi kiritilmagan. Ikkita son yozing: ijara narxi va tannarx (vergul bilan).':
        'Цена проката не указана. Напишите два числа: цену проката и себестоимость (через запятую).',
    'Masalan: 2500000, 1500000':
        'Например: 2500000, 1500000',
    "Narxi yo'q: {sum(not o.ijara_narxi for o in toplam)} ta, ijara narxi faqat shularga yoziladi.":
        'Без цены: {sum(not o.ijara_narxi for o in toplam)} шт., цена проката запишется только им.',
    'Ijara narxi, tannarx':
        'Цена проката, себестоимость',
    'Ijara narxi: {som(narxlar.pop())}.':
        'Цена проката: {som(narxlar.pop())}.',
    'Tannarxni yozing (bittasiniki, hammasiga bir xil).':
        'Напишите себестоимость (одной штуки, для всех одинаковая).',
    'Masalan: 1500000':
        'Например: 1500000',
    'Tannarx':
        'Себестоимость',
    "Bu so'rov allaqachon ko'rib chiqilgan: tasdiq kutayotgani qolmagan.":
        'Этот запрос уже рассмотрен: ожидающих подтверждения не осталось.',
    "So'rov topilmadi. Xabar ostidagi «✅ Tasdiqlash» tugmasini qaytadan bosing.":
        'Запрос не найден. Нажмите кнопку «✅ Подтвердить» под сообщением ещё раз.',
    "Son tushunilmadi. So'rovga yana javob qilib yozing. Masalan: {misol}":
        'Число не распознано. Напишите ещё раз ответом на запрос. Например: {misol}',
    "Son juda katta — ortiqcha nol yozilmadimi? So'rovga yana javob qilib yozing.":
        'Число слишком большое — не лишний ли ноль? Напишите ещё раз ответом на запрос.',
    'Ijara narxi: {som(narx)}, tannarx: {tn_matn}.':
        'Цена проката: {som(narx)}, себестоимость: {tn_matn}.',
    'Tannarx: {tn_matn}.':
        'Себестоимость: {tn_matn}.',
    "jami {som(tannarx)} (ijara narxiga qarab bo'lindi)":
        'всего {som(tannarx)} (разделено по цене проката)',
    "Butun to'plamga to'langan summa bo'lsa — oldiga «jami» yozing: jami 30000000. U ijara narxiga qarab liboslarga bo'linadi.":
        'Если сумма уплачена за всю партию — напишите перед ней «всего»: всего 30000000. Она разделится между платьями по цене проката.',
    '✅ Tasdiqlandi va katalogga chiqdi: {nomi}.':
        '✅ Подтверждено и добавлено в каталог: {nomi}.',
}
