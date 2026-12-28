"""cash/services.py — ruscha tarjima (apps/tenants/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    'Salonda pulni kassir qabul qiladi: mijozni kassaga yuboring.':
        'В салоне деньги принимает кассир: направьте клиента в кассу.',
    'Eski umumiy kassada smena hali ochiq — filial smenasi undan keyin ochiladi. Rahbar uni yopadi (yuqori panelda «Barcha filiallar» → Kassa); rahbarga xabar berildi.':
        'В старой общей кассе ещё открыта смена — смена филиала откроется после неё. Руководитель её закроет (на верхней панели «Все филиалы» → Касса); руководителю отправлено уведомление.',
    'Eski umumiy kassada pul qolgan — filial smenasi undan keyin ochiladi. Rahbar uni oladi (Kassa → Pul olish → «Umumiy kassa»); rahbarga xabar berildi.':
        'В старой общей кассе остались деньги — смена филиала откроется после этого. Руководитель их заберёт (Касса → Забрать деньги → «Общая касса»); руководителю отправлено уведомление.',
    'Siz boshqa kassaning ochiq smenasidasiz: avval undan chiqing.':
        'Вы в открытой смене другой кассы: сначала выйдите из неё.',
    "Smena allaqachon ochiq. Unga qo'shiling.":
        'Смена уже открыта. Присоединитесь к ней.',
    '{chr(10)}Izoh: {smena.ochish_izohi}':
        '{chr(10)}Комментарий: {smena.ochish_izohi}',
    "Kassa farqi: {som(boshlangich_qoldiq - oldingi)}{joy}\nSmena {oldingi_smena.sana:%d.%m.%Y} o'zi yopilgan, pul sanalmagan edi.\nHisobda {som(oldingi)}, {xodim.ism} ochishda {som(boshlangich_qoldiq)} sanadi.\nO'sha smenada ishlagan: {ismlar}.{izohi}":
        'Разница в кассе: {som(boshlangich_qoldiq - oldingi)}{joy}\nСмена {oldingi_smena.sana:%d.%m.%Y} закрылась сама, деньги не были пересчитаны.\nПо учёту {som(oldingi)}, {xodim.ism} при открытии насчитал(а) {som(boshlangich_qoldiq)}.\nВ той смене работали: {ismlar}.{izohi}',
    "Seyf farqi{' · ' + filial.nomi if filial else ''}: oldingi smena yopilganda seyfda {som(oldingi)} qolgan, {xodim.ism} ochishda {som(boshlangich_qoldiq)} sanadi (farq {som(boshlangich_qoldiq - oldingi)}).":
        "Расхождение сейфа{' · ' + filial.nomi if filial else ''}: при закрытии прошлой смены в сейфе осталось {som(oldingi)}, {xodim.ism} при открытии насчитал(а) {som(boshlangich_qoldiq)} (разница {som(boshlangich_qoldiq - oldingi)}).",
    "Ochiq smena yo'q.":
        'Нет открытой смены.',
    'Smena yopilgan.':
        'Смена закрыта.',
    "Zakaz ko'rsatilmagan.":
        'Заказ не указан.',
    "Summa musbat bo'lishi kerak.":
        'Сумма должна быть положительной.',
    "Ochiq smena bo'lmasa to'lov qabul qilinmaydi.":
        'Без открытой смены оплата не принимается.',
    "Avval smenaga qo'shiling.":
        'Сначала присоединитесь к смене.',
    "Bu zakaz «{zakaz.filial.nomi}» filialiniki — puli o'sha filial kassasida qabul qilinadi (siz «{smena.filial.nomi}» smenasidasiz).":
        'Этот заказ филиала «{zakaz.filial.nomi}» — деньги по нему принимаются в кассе того филиала (вы в смене «{smena.filial.nomi}»).',
    "Bu zakazga to'lov qabul qilib bo'lmaydi.":
        'По этому заказу нельзя принять оплату.',
    "Chegirma tasdig'i kutilmoqda.":
        'Ожидается одобрение скидки.',
    'Avval avans kiritiladi.':
        'Сначала вносится аванс.',
    "To'lov zakaz summasidan oshib ketadi.":
        'Оплата превышает сумму заказа.',
    "Vaqtinchalik bron muddati o'tib, libos yoki aksessuar boshqa zakazga berilgan. Bu zakazni bekor qilib, qaytadan rasmiylashtiring.":
        'Срок временной брони истёк, и платье или аксессуар отданы в другой заказ. Отмените этот заказ и оформите заново.',
    'rahbar kassadagi pulni olgan, qaytariladigan pulga naqd yetmadi':
        'руководитель забрал деньги из кассы, наличных на возврат не хватило',
    "o'zida bo'lmagan naqdni bergan — boshqa xodim pulidan olgan bo'lishi mumkin":
        'отдал(а) наличные, которых у него(неё) не было — возможно, взяты из денег другого сотрудника',
    "kassada yozilganidan ko'p naqd bergan — kassaga tizimga yozilmagan pul qo'shilgan bo'lishi mumkin":
        'отдал(а) больше наличных, чем записано в кассе — возможно, в кассу добавлены деньги, не записанные в системе',
    '{xodim.ism} hisobi minusga tushdi ({som(qoldiq)}): {sabab}. Kassa → smena hisoboti.':
        'Счёт сотрудника {xodim.ism} ушёл в минус ({som(qoldiq)}): {sabab}. Касса → отчёт смены.',
    ' · zakaz #{tolov.zakaz.raqam} ({tolov.zakaz.mijoz.fio or tolov.zakaz.mijoz.telefon})':
        ' · заказ #{tolov.zakaz.raqam} ({tolov.zakaz.mijoz.fio or tolov.zakaz.mijoz.telefon})',
    '💳 {tolov.get_usul_display()}: {som(tolov.summa)}{z}\n{tolov.get_tur_display()}, qabul qildi: {tolov.xodim.ism}.\nHisobingizga tushdimi? Bank SMS ini tekshirib tasdiqlang.':
        '💳 {tolov.get_usul_display()}: {som(tolov.summa)}{z}\n{tolov.get_tur_display()}, принял(а): {tolov.xodim.ism}.\nПоступило на ваш счёт? Проверьте SMS банка и подтвердите.',
    '✅ Keldi':
        '✅ Поступило',
    '❌ Kelmadi':
        '❌ Не поступило',
    "🧾 Chekni ko'rish":
        '🧾 Посмотреть чек',
    "O'tkazmani faqat rahbar tasdiqlaydi.":
        'Перевод подтверждает только руководитель.',
    "Bu to'lov allaqachon tasdiqlangan.":
        'Этот платёж уже подтверждён.',
    "Bu to'lov tasdiq talab qilmaydi.":
        'Этот платёж не требует подтверждения.',
    ' (zakaz #{t.zakaz.raqam})':
        ' (заказ #{t.zakaz.raqam})',
    '✅ {t.get_usul_display()} {som(t.summa)}{zakazi} rahbar hisobiga keldi.':
        '✅ {t.get_usul_display()} {som(t.summa)}{zakazi} поступило на счёт руководителя.',
    ' (zakaz #{z.raqam})':
        ' (заказ #{z.raqam})',
    "❗ {t.get_usul_display()} {som(t.summa)}{zakazi} rahbar hisobiga kelmadi. To'lov hisobdan chiqarildi — mijoz bilan bog'laning.":
        '❗ {t.get_usul_display()} {som(t.summa)}{zakazi} не поступило на счёт руководителя. Оплата списана с учёта — свяжитесь с клиентом.',
    "To'lovni faqat rahbar tuzatadi.":
        'Платёж исправляет только руководитель.',
    'Tuzatish sababini yozing.':
        'Укажите причину исправления.',
    "Faqat zakazning avans yoki qoldiq to'lovi tuzatiladi.":
        'Исправить можно только авансовый или остаточный платёж заказа.',
    "Smena yopilgan: to'lov endi tuzatilmaydi. Farq sababi smena yopilgandagi izohda qoladi.":
        'Смена закрыта: платёж больше не исправить. Причина расхождения остаётся в комментарии при закрытии смены.',
    "{t.xodim.ism} pulini topshirib chiqqan: to'lov endi tuzatilmaydi.":
        '{t.xodim.ism} уже сдал(а) деньги и вышел(шла): платёж больше не исправить.',
    "O'tkazma allaqachon tasdiqlangan: tuzatilmaydi.":
        'Перевод уже подтверждён: исправить нельзя.',
    "To'lov usuli noto'g'ri.":
        'Неверный способ оплаты.',
    "Hech narsa o'zgarmadi.":
        'Ничего не изменилось.',
    "Zakaz bekor qilingan: uning to'lovi endi tuzatilmaydi.":
        'Заказ отменён: его оплату больше нельзя исправить.',
    "Bu to'lov yopilgan oyda: endi tuzatilmaydi. Xato bo'lsa, oyga «Tuzatish» kiriting.":
        'Этот платёж относится к закрытому месяцу: исправить его уже нельзя. Если есть ошибка, запишите корректировку: Отчёты → Прибыль за месяц → «Исправить».',
    "✏️ Zakaz #{zakaz.raqam} to'lovingizni rahbar tuzatdi: {eski} → {yangi}. Sabab: {sabab.strip()}":
        '✏️ Руководитель исправил вашу оплату по заказу #{zakaz.raqam}: {eski} → {yangi}. Причина: {sabab.strip()}',
    'Xarajat · {nomlar.get(x.modda, x.modda)}':
        'Расход · {nomlar.get(x.modda, x.modda)}',
    'Topshirildi · {tp.kimga.ism}ga':
        'Передано · {tp.kimga.ism}',
    "Avval {t.kimdan.ism} topshirgan pulni ({t.summa:,} so'm) qabul qiling.":
        'Сначала примите деньги, сданные {t.kimdan.ism} ({t.summa:,} сум).',
    'Pulni smenadagi xodimga yoki rahbarga topshirish mumkin.':
        'Деньги можно сдать сотруднику в смене или руководителю.',
    "💵 {t.kimdan.ism} sizga {som(t.summa)} naqd topshirdi{' (inkassatsiya)' if t.rahbarga else ''}{joy}.":
        "💵 {t.kimdan.ism} передал(а) вам {som(t.summa)} наличными{' (inkassatsiya)' if t.rahbarga else ''}{joy}.",
    ' (inkassatsiya)':
        ' (инкассация)',
    'Sanab, tasdiqlang.':
        'Пересчитайте и подтвердите.',
    'Izoh: {t.izoh}':
        'Комментарий: {t.izoh}',
    '✅ {som(t.summa)} qabul qildim':
        '✅ Принял(а) {som(t.summa)}',
    '✏️ Boshqa summa':
        '✏️ Другая сумма',
    "Rahbar kassadan o'zi oldi":
        'Руководитель сам забрал из кассы',
    '{kimga.ism}ga topshirildi':
        'Сдано: {kimga.ism}',
    'Siz oxirgi sotuvchisiz: smenani yoping.':
        'Вы последний продавец: закройте смену.',
    'Siz smenada emassiz.':
        'Вы не в смене.',
    'Pulni kimga topshirishingizni tanlang.':
        'Выберите, кому сдаёте деньги.',
    "Pulni o'zingizga topshirib bo'lmaydi.":
        'Нельзя сдать деньги самому себе.',
    'Smenani faqat oxirgi qolgan sotuvchi yopadi.':
        'Смену закрывает только последний оставшийся продавец.',
    "Pulni o'zingizga topshirib bo'lmaydi: seyfda qoldiring.":
        'Нельзя сдать деньги самому себе: оставьте их в сейфе.',
    'Kassa farqi bor: izoh majburiy.':
        'Есть расхождение кассы: комментарий обязателен.',
    'Terminal hisobotini (kun yakuni chekini) oling va undagi summani kiriting.':
        'Снимите отчёт терминала (чек закрытия дня) и введите сумму из него.',
    'Terminal hisoboti tizimdagidan farq qiladi: izoh majburiy.':
        'Отчёт терминала отличается от системы: комментарий обязателен.',
    "Kassa farqi: {som(farq)}{' · ' + smena.filial.nomi if smena.filial_id else ''}\nSmena {smena.sana:%d.%m.%Y}, yopdi: {xodim.ism}.\nHisobda {som(hisobdagi)}, sanaldi {som(fakt_qoldiq)}.\nIzoh: {izoh}":
        "Разница в кассе: {som(farq)}{' · ' + smena.filial.nomi if smena.filial_id else ''}\nСмена {smena.sana:%d.%m.%Y}, закрыл(а): {xodim.ism}.\nПо учёту {som(hisobdagi)}, пересчитано {som(fakt_qoldiq)}.\nКомментарий: {izoh}",
    "Terminal hisoboti farqi: {som(t_farq)}{' · ' + smena.filial.nomi if smena.filial_id else ''}\nSmena {smena.sana:%d.%m.%Y}, yopdi: {xodim.ism}.\nTizimda terminal orqali {som(t_tizim)}, terminal hisobotida {som(terminal)}.\nIzoh: {izoh}":
        "Разница с отчётом терминала: {som(t_farq)}{' · ' + smena.filial.nomi if smena.filial_id else ''}\nСмена {smena.sana:%d.%m.%Y}, закрыл(а): {xodim.ism}.\nВ системе через терминал {som(t_tizim)}, в отчёте терминала {som(terminal)}.\nКомментарий: {izoh}",
    "Hisobingizda buncha naqd yo'q.":
        'На вашем счёте нет столько наличных.',
    "Izoh yozing: pul nima uchun qo'shilyapti.":
        'Напишите комментарий: зачем добавляются деньги.',
    'Avval smenani oching.':
        'Сначала откройте смену.',
    '{kimga.ism} boshqa filial xodimi — pulni faqat shu filialdagi hamkasbga topshiring.':
        '{kimga.ism} — сотрудник другого филиала: передавайте деньги только коллеге из этого филиала.',
    '{kimga.ism} boshqa kassaning smenasida — avval u yerdan chiqsin.':
        '{kimga.ism} в смене другой кассы — пусть сначала выйдет оттуда.',
    'Bu pul sizga topshirilmagan.':
        'Эти деньги сданы не вам.',
    'Allaqachon qabul qilingan.':
        'Уже принято.',
    "Summa manfiy bo'lishi mumkin emas.":
        'Сумма не может быть отрицательной.',
    '✅ {xodim.ism} siz topshirgan {som(qabul)}ni qabul qildi ({timezone.localtime(t.qabul_vaqti):%d.%m %H:%M}).':
        '✅ {xodim.ism} принял(а) переданные вами {som(qabul)} ({timezone.localtime(t.qabul_vaqti):%d.%m %H:%M}).',
    'Topshirishda kelishmovchilik: {t.kimdan.ism} {som(t.summa)} topshirdim dedi, {xodim.ism} {som(qabul)} sanab qabul qildi (farq {som(qabul - t.summa)}).':
        'Расхождение при сдаче: {t.kimdan.ism} сообщил(а), что сдал(а) {som(t.summa)}, {xodim.ism} насчитал(а) и принял(а) {som(qabul)} (разница {som(qabul - t.summa)}).',
    "✅ {t.get_usul_display()} {som(t.summa)}{f' (zakaz #{t.zakaz.raqam})' if t.zakaz_id else ''} rahbar hisobiga keldi.":
        "✅ {t.get_usul_display()} {som(t.summa)}{f' (zakaz #{t.zakaz.raqam})' if t.zakaz_id else ''} поступило на счёт руководителя.",
    "❗ {t.get_usul_display()} {som(t.summa)}{f' (zakaz #{z.raqam})' if z else ''} rahbar hisobiga kelmadi. To'lov hisobdan chiqarildi — mijoz bilan bog'laning.":
        "❗ {t.get_usul_display()} {som(t.summa)}{f' (zakaz #{z.raqam})' if z else ''} не поступило на счёт руководителя. Оплата списана с учёта — свяжитесь с клиентом.",
    'qabul qilgan: {t.xodim.ism}':
        'принял(а): {t.xodim.ism}',
}
