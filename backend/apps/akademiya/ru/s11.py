"""s11.py — ruscha tarjima (apps/akademiya/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "Mijoz to'ydan voz kechdi va zakazni bekor qilmoqchi. Bergan avansidan qanchasi qaytadi?":
        'Клиент отказался от свадьбы и хочет отменить заказ. Сколько из внесённого аванса вернётся?',
    "O'zim kelishaman — yarmini qaytarsam bo'ladi":
        'Договорюсь сама — можно вернуть половину',
    "Kelishish shart emas: salonning qaytarish qoidasi bor. «Zakazni bekor qilish» bo'limi aniq summani o'zi ko'rsatadi.":
        'Договариваться не нужно: у салона есть правило возврата. Раздел «Отменить заказ» сам покажет точную сумму.',
    "«Zakazni bekor qilish» ni ochaman — tizim qoida bo'yicha aniq summani ko'rsatadi":
        'Открою «Отменить заказ» — система покажет точную сумму по правилу',
    "To'g'ri: qoida (to'yga necha kun qolganiga qarab) va qaytadigan summa bekor qilishdan oldin ekranda turadi.":
        'Верно: правило (в зависимости от того, сколько дней осталось до свадьбы) и сумма к возврату видны на экране ещё до отмены.',
    'Avans hech qachon qaytmaydi':
        'Аванс никогда не возвращается',
    "Bu salon qoidasiga bog'liq: erta bekor qilinsa, avansning hammasi yoki bir qismi qaytadi. Tizim aniq summani ko'rsatadi.":
        'Это зависит от правила салона: при ранней отмене аванс возвращается полностью или частично. Система покажет точную сумму.',
    'Zakazni bekor qilishdan oldin nimani bilishingiz kerak?':
        'Что нужно знать до отмены заказа?',
    "Xato bo'lsa, keyin qayta tiklayman":
        'Если ошибусь, потом восстановлю',
    "Tiklab bo'lmaydi: bekor qilingan zakaz qaytmaydi, libos esa darhol bo'shaydi. Kerak bo'lsa, yangi zakaz ochiladi.":
        'Восстановить нельзя: отменённый заказ не возвращается, а платье сразу освобождается. Если нужно, открывают новый заказ.',
    'Sabab yoziladi va bekor qilingan zakaz qayta tiklanmaydi':
        'Пишется причина, и отменённый заказ не восстанавливается',
    "To'g'ri: sababsiz tizim bekor qilmaydi, amalning o'zi esa qaytarilmaydi — shuning uchun avval mijoz bilan aniqlashtiring.":
        'Верно: без причины система не отменяет, а саму отмену нельзя откатить — поэтому сначала уточните с клиентом.',
    'Faqat rahbar bekor qila oladi':
        'Отменить может только руководитель',
    "Sotuvchi ham bekor qila oladi. Faqat «alohida kassir» tartibida to'lov qilingan zakazni kassir bekor qiladi — pul qaytarish kassada.":
        'Продавец тоже может отменить. Только заказ, оплаченный в режиме «отдельный кассир», отменяет кассир — возврат денег в кассе.',
    "{MIJOZ_FIO} qo'ng'iroq qildi (#{h['raqam']}-zakaz): to'y bir haftaga surilibdi — yangi kunlar {sana_matni(d)} – {sana_matni(g)}. Yana bir o'zgarish: milliy libos o'rniga oq ko'ylak — {YANGI[0]} {YANGI[1]} ni olmoqchi. Zakazda avval sanani ko'chiring, keyin libosni almashtiring.":
        "Звонила {MIJOZ_FIO} (заказ #{h['raqam']}): свадьбу перенесли на неделю — новые дни {sana_matni(d)} – {sana_matni(g)}. И ещё изменение: вместо национального платья она хочет белое — {YANGI[0]} {YANGI[1]}. В заказе сначала перенесите даты, затем замените платье.",
    "Zakaz bekor qilingan — mijoz esa faqat sana va libosni o'zgartirmoqchi edi. «Qayta boshlash» ni bosing.":
        'Заказ отменён — а клиент хотел только поменять дату и платье. Нажмите «Начать заново».',
    "Sana ko'chirildi: {sana_matni(d)} – {sana_matni(g)}.":
        'Даты перенесены: {sana_matni(d)} – {sana_matni(g)}.',
    "Sana hali ko'chirilmagan: zakazda {sana_matni(z.olib_ketish)} – {sana_matni(z.qaytarish)}.":
        'Даты ещё не перенесены: в заказе {sana_matni(z.olib_ketish)} – {sana_matni(z.qaytarish)}.',
    'Libos almashtirildi: {YANGI[0]} {YANGI[1]}.':
        'Платье заменено: {YANGI[0]} {YANGI[1]}.',
    'Libos hali almashtirilmagan.':
        'Платье ещё не заменено.',
    'Zakazda boshqa libos turibdi — kerak {YANGI[0]} {YANGI[1]}.':
        'В заказе другое платье — нужно {YANGI[0]} {YANGI[1]}.',
    "Bandlik va narx o'zi yangilandi: eski libos bo'shadi, jami {som(IJARA)} → {som(YANGI_NARX)}, avans joyida.":
        'Занятость и цена обновились сами: старое платье освободилось, итог {som(IJARA)} → {som(YANGI_NARX)}, аванс на месте.',
    'Bandlik yoki narx hali yangilanmagan.':
        'Занятость или цена ещё не обновились.',
    "«Boshqa amallar» → «Sanani ko'chirish»: kalendarda {sana_matni(d)} va {sana_matni(g)} ni bosing, keyin «Ko'chirish» va tasdiq.":
        '«Другие действия» → «Перенести даты»: нажмите в календаре {sana_matni(d)} и {sana_matni(g)}, затем «Перенести» и подтверждение.',
    "«Libosni almashtirish»: «Yangi libos» ro'yxatidan {YANGI[0]} {YANGI[1]} ni tanlang va «Almashtirish» ni bosing.":
        '«Заменить платье»: выберите в списке «Новое платье» {YANGI[0]} {YANGI[1]} и нажмите «Заменить».',
    'Oxirida bekor qilish haqidagi ikkita savolga javob bering.':
        'В конце ответьте на два вопроса об отмене.',
    "Yangi kunlar tanlandi. «Ko'chirish» ni bosing.":
        'Новые дни выбраны. Нажмите «Перенести».',
    "Tizim eski va yangi sanalarni ko'rsatyapti. To'g'ri bo'lsa — «Ha, ko'chirish».":
        'Система показывает старые и новые даты. Если всё верно — «Да, перенести».',
    "Sana ko'chdi — libos yangi kunlarga band. Endi «Libosni almashtirish» ni oching.":
        'Даты перенесены — платье занято на новые дни. Теперь откройте «Заменить платье».',
    "«Yangi libos» ro'yxatida faqat shu kunlarga bo'sh liboslar turadi. {YANGI[0]} {YANGI[1]} ni tanlang.":
        'В списке «Новое платье» только платья, свободные на эти дни. Выберите {YANGI[0]} {YANGI[1]}.',
    "Tizim narx farqini ko'rsatdi: jami {som(IJARA)} → {som(YANGI_NARX)}. «Almashtirish» ni bosing.":
        'Система показала разницу в цене: итог {som(IJARA)} → {som(YANGI_NARX)}. Нажмите «Заменить».',
    "Bekor qilish ham «Boshqa amallar» ichida: «Zakazni bekor qilish». Avansdan qanchasi qaytishini siz emas, salon qoidasi hal qiladi — tizim aniq summani bekor qilishdan oldin ko'rsatadi.":
        'Отмена — тоже в «Другие действия»: «Отменить заказ». Сколько из аванса вернётся, решаете не вы, а правило салона — система покажет точную сумму до отмены.',
    'Bekor qilish uchun sabab yoziladi. Bekor qilingan zakaz qayta tiklanmaydi — shuning uchun avval mijoz bilan aniqlashtiring.':
        'Для отмены пишут причину. Отменённый заказ не восстанавливается — поэтому сначала уточните с клиентом.',
    'Sana yoki libosni almashtirish, bekor qilish':
        'Замена даты или платья, отмена',
    "To'y sanasi surildi, kelin boshqa libosni yoqtirib qoldi yoki umuman voz kechdi — bunday qo'ng'iroqlar har hafta bo'ladi. Zakazni o'chirib, qaytadan yozish kerak emas: mavjud zakazning o'zi o'zgartiriladi, to'langan avans joyida qoladi.":
        'Свадьбу перенесли, невесте понравилось другое платье или она вовсе передумала — такие звонки бывают каждую неделю. Удалять заказ и писать заново не нужно: меняется сам существующий заказ, внесённый аванс остаётся на месте.',
    "Zakazning sanasini ko'chirasiz, libosini almashtirasiz va bekor qilishda nima bo'lishini bilasiz.":
        'Вы перенесёте даты заказа, замените платье и будете знать, что происходит при отмене.',
    "Ikkala o'zgarishda ham tizim ishning og'ir qismini o'zi qildi: yangi kunlarga libos bo'shligini tekshirdi, eski kunlarni va eski libosni bo'shatdi, narxni qayta hisobladi. Avans yo'qolmadi — qoldiq yangi narxdan hisoblanadi. Yangi kunlarga libos band bo'lsa, tizim ko'chirmaydi va sababini aytadi. Bekor qilish ham shu yerda — lekin u qaytarilmaydigan amal.":
        'В обоих изменениях система сделала тяжёлую часть сама: проверила, что платье свободно на новые дни, освободила старые дни и старое платье, пересчитала цену. Аванс не пропал — остаток считается от новой цены. Если на новые дни платье занято, система не перенесёт и объяснит причину. Отмена — тоже здесь, но это действие нельзя откатить.',
    "Zakazni o'chirmang: sana ham, libos ham zakaz kartasidagi «Boshqa amallar» ichida o'zgartiriladi.":
        'Не удаляйте заказ: и дата, и платье меняются в «Другие действия» в карточке заказа.',
}
