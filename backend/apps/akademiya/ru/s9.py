"""s9.py — ruscha tarjima (apps/akademiya/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "{MIJOZ_FIO} libosni qaytarib keldi (#{h['raqam']}-zakaz). Libosni ko'zdan kechirdingiz — butun, dog' yo'q. Qaytarishni rasmiylashtiring va {som(GAROV)} garovni mijozga qaytaring.":
        "{MIJOZ_FIO} вернула платье (заказ #{h['raqam']}). Вы осмотрели платье — целое, пятен нет. Оформите возврат и верните клиенту залог {som(GAROV)}.",
    'Zakaz topilmadi. «Qayta boshlash» ni bosing.':
        'Заказ не найден. Нажмите «Начать заново».',
    'Qaytarish hali rasmiylashtirilmagan — libos tizimda hamon mijozda turibdi.':
        'Возврат ещё не оформлен — в системе платье всё ещё у клиента.',
    "Libos «butun» deb qabul qilindi, jarima yo'q.":
        'Платье принято как «целое», штрафа нет.',
    'Libos butun edi, lekin tizimga nuqson yoki jarima yozilgan — mijozdan ortiqcha pul ushlanadi.':
        'Платье было целым, но в систему записан дефект или штраф — с клиента удержат лишние деньги.',
    'Garov {som(GAROV)} mijozga bir marta qaytarildi.':
        'Залог {som(GAROV)} возвращён клиенту один раз.',
    "Garov to'liq qaytarilmagan.":
        'Залог возвращён не полностью.',
    'Zakaz yakunlandi.':
        'Заказ завершён.',
    'Zakaz yakunlanmagan.':
        'Заказ не завершён.',
    "«Qaytarish» bo'limida «Holat tekshiruvi» — «Butun» turibdi, «Jarima» bo'sh qoladi.":
        'В разделе «Возврат» в «Проверка состояния» стоит «Целое», «Штраф» остаётся пустым.',
    'Yuqorida «Pul garov {som(GAROV)} — mijozga qaytariladi» deb yozilganini tekshiring.':
        'Проверьте, что вверху написано «Денежный залог {som(GAROV)} — возвращается клиенту».',
    '«Qaytarishni rasmiylashtirish» ni bosing va garovni mijozga bering.':
        'Нажмите «Оформить возврат» и отдайте залог клиенту.',
    "Libos butun — «Holat tekshiruvi» «Butun» da qoladi, jarima yozilmaydi. Tizim {som(GAROV)} garov mijozga qaytishini ko'rsatyapti. «Qaytarishni rasmiylashtirish» ni bosing.":
        'Платье целое — в «Проверка состояния» остаётся «Целое», штраф не пишется. Система показывает, что залог {som(GAROV)} возвращается клиенту. Нажмите «Оформить возврат».',
    'Libosni qaytarib olish':
        'Приём платья обратно',
    "To'y o'tdi, mijoz libosni qaytarib keldi. Avval libosni ko'zdan kechiramiz, keyin garovini qaytaramiz. Tizimga yozilmaguncha libos hamon «mijozda» hisoblanadi.":
        'Свадьба прошла, клиент вернул платье. Сначала осматриваем платье, потом возвращаем залог. Пока возврат не записан в систему, платье по-прежнему считается «у клиента».',
    "Qaytgan libosni qabul qilib, garovni to'g'ri qaytara olasiz.":
        'Вы сможете принять вернувшееся платье и правильно вернуть залог.',
    "Qaytarish rasmiylashtirildi: garov kassadan chiqib mijozga qaytdi, libos tozalashga o'tdi va bir necha kundan keyin yana ijaraga chiqadi. Agar libosda dog' yoki yirtiq bo'lsa, «Holat tekshiruvi» da shuni tanlab, jarima yoziladi — u avval garovdan ushlanadi.":
        'Возврат оформлен: залог вышел из кассы и вернулся клиенту, платье ушло на чистку и через несколько дней снова пойдёт в прокат. Если на платье пятно или разрыв, это выбирают в «Проверка состояния» и пишут штраф — он сначала удерживается из залога.',
    "Qaytarish ham zakaz kartasida. Libos butun bo'lsa, hech narsa o'zgartirmasdan rasmiylashtiriladi — garov to'liq qaytadi.":
        'Возврат — тоже в карточке заказа. Если платье целое, его оформляют, ничего не меняя, — залог возвращается полностью.',
}
