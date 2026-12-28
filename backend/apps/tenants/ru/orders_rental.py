"""orders/rental.py — ruscha tarjima (apps/tenants/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    'Faqat bron holatidagi zakaz beriladi.':
        'Выдать можно только заказ в статусе брони.',
    "Qoldiq to'lanmaguncha libos berilmaydi.":
        'Пока остаток не оплачен, платье не выдаётся.',
    "O'tkazma hali tasdiqlanmagan: rahbar «Keldi» deb belgilagandan keyin libos beriladi.":
        'Перевод ещё не подтверждён: платье выдаётся после того, как руководитель отметит «Поступило».',
    'Garov olinmagan.':
        'Залог не принят.',
    'Olib ketish sanasi {zakaz.olib_ketish:%d.%m.%Y} — hali kelmagan. Libosni oldinroq berishni tasdiqlaysizmi?':
        'Дата выдачи {zakaz.olib_ketish:%d.%m.%Y} — ещё не наступила. Подтверждаете раннюю выдачу платья?',
    "«{p.libos.nomi}» hozir {p.libos.get_holat_display().lower()} — avval «bo'sh» qiling.":
        '«{p.libos.nomi}» сейчас {p.libos.get_holat_display().lower()} — сначала сделайте его «свободным».',
    '«{p.libos.nomi}» hali oldingi mijozdan qaytmagan.':
        '«{p.libos.nomi}» ещё не вернулось от прошлого клиента.',
    "Garov turi noto'g'ri.":
        'Неверный вид залога.',
    "«{Zalog.Turi(turi).label}» garovi salon sozlamalarida o'chirilgan.":
        'Залог «{Zalog.Turi(turi).label}» отключён в настройках салона.',
    'Garov summasi kerak.':
        'Нужна сумма залога.',
    'Hujjat turi va raqami kerak (FT-7.6).':
        'Нужны вид и номер документа (FT-7.6).',
    "Tillo buyum tavsifi va og'irligi (gramm) kerak.":
        'Нужны описание и вес (граммы) золотого изделия.',
    'olib ketish {eski_olib_ketish:%d.%m.%Y} edi — erta berildi':
        'выдача была {eski_olib_ketish:%d.%m.%Y} — выдано раньше',
    'garov: ':
        'залог: ',
    'hali oldingi mijozdan qaytmagan (zakaz #{oldingi.zakaz.raqam})':
        'ещё не вернулся от прошлого клиента (заказ #{oldingi.zakaz.raqam})',
    "«{eski.aksessuar.nomi}» ({eski.yorliq}) {sabab}, o'rniga bo'sh dona yo'q. Aksessuarni zakazdan olib tashlang yoki dona qaytgach bering.":
        '«{eski.aksessuar.nomi}» ({eski.yorliq}) {sabab}, свободной единицы на замену нет. Уберите аксессуар из заказа или выдайте, когда единица вернётся.',
    'zakaz #{b.zakaz.raqam} ({b.zakaz.olib_ketish:%d.%m.%Y}) — {eski.aksessuar.nomi} {eski.yorliq}':
        'заказ #{b.zakaz.raqam} ({b.zakaz.olib_ketish:%d.%m.%Y}) — {eski.aksessuar.nomi} {eski.yorliq}',
    "yo'qolgan (zakaz #{zakaz.raqam} qaytarishida)":
        'потерян (при возврате заказа #{zakaz.raqam})',
    "Aksessuar yo'qoldi, uning bronlari uchun bo'sh dona yo'q:":
        'Аксессуар потерян, для его броней нет свободной единицы:',
    "Boshqa dona qo'shing yoki zakazdan aksessuarni olib tashlang.":
        'Добавьте другую единицу или уберите аксессуар из заказа.',
    "pul {z.get('summa', 0)}":
        "деньги {z.get('summa', 0)}",
    "hujjat {z.get('hujjat_turi', '')} {z.get('hujjat_raqami', '')}":
        "документ {z.get('hujjat_turi', '')} {z.get('hujjat_raqami', '')}",
    "tillo {z.get('tavsif', '')} {z.get('ogirlik_gr', '')} g":
        "золото {z.get('tavsif', '')} {z.get('ogirlik_gr', '')} г",
    ' zakaz #{tosiq.zakaz.raqam} da':
        ' в заказе #{tosiq.zakaz.raqam}',
    "{nomi} {zakaz.olib_ketish:%d.%m.%Y} gacha{band} band — oldinroq berib bo'lmaydi. Olib ketish kuni ({zakaz.olib_ketish:%d.%m.%Y}) bering.":
        '{nomi} занято{band} до {zakaz.olib_ketish:%d.%m.%Y} — выдать раньше нельзя. Выдайте в день выдачи ({zakaz.olib_ketish:%d.%m.%Y}).',
    'Faqat berilgan zakaz qaytariladi.':
        'Вернуть можно только выданный заказ.',
    "Baho 1 dan 5 gacha bo'lishi kerak.":
        'Оценка должна быть от 1 до 5.',
    "Yo'qolgan deb belgilangan aksessuar bu zakazda yo'q.":
        'Аксессуара, отмеченного как утерянный, нет в этом заказе.',
    "Tillo buyum og'irligi qayta tortilmagan.":
        'Золотое изделие не перевзвешено.',
    "Og'irlik mos kelmadi — dalolatnomadagidan farq qiladi. Buyumni qayta torting; farq qolsa, garovni qaytarmang va rahbarga xabar bering.":
        'Вес не совпал — отличается от акта. Перевзвесьте изделие; если разница остаётся, не возвращайте залог и сообщите руководителю.',
    'Qaytarishda: {QaytarishAkti.Tekshiruv(tekshiruv).label.lower()} (zakaz #{zakaz.raqam})':
        'При возврате: {QaytarishAkti.Tekshiruv(tekshiruv).label.lower()} (заказ #{zakaz.raqam})',
    "«{p.libos.nomi}»ni ta'mirga o'tkazib bo'lmadi: {e}":
        'Не удалось отправить «{p.libos.nomi}» в ремонт: {e}',
    'jarima {jarima}, garovdan ushlandi {ushlab}, qarz {qarz}':
        'штраф {jarima}, удержано из залога {ushlab}, долг {qarz}',
    'kechikish {kechikish} kun':
        'просрочка {kechikish} дн.',
    "yo'qolgan: ":
        'утеряно: ',
    "libos ta'mirga o'tdi":
        'платье отправлено в ремонт',
    'Libos tozalashda emas.':
        'Платье не в чистке.',
    "To'lanadigan qarz yo'q.":
        'Нет долга к оплате.',
    'qarz {eski}':
        'долг {eski}',
    "to'landi {summa}, qoldi {akt.qarz}":
        'оплачено {summa}, осталось {akt.qarz}',
}
