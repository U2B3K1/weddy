"""catalog/services.py — ruscha tarjima (apps/tenants/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    'Kategoriya topilmadi.':
        'Категория не найдена.',
    "Libosni faqat rahbar qo'shadi (sozlamalarda belgilangan).":
        'Платья добавляет только руководитель (так указано в настройках).',
    'Artikul kiriting.':
        'Введите артикул.',
    '«{artikul}» artikuli salonda allaqachon bor.':
        'Артикул «{artikul}» в салоне уже есть.',
    'libos {libos.artikul}':
        'платье {libos.artikul}',
    '{libos.nomi}, narx {ijara_narxi}, holat {libos.holat}':
        '{libos.nomi}, цена {ijara_narxi}, состояние {libos.holat}',
    "{xodim.ism} yangi libos qo'shdi: {libos.artikul} {libos.nomi}.\nNarx va tannarxni kiritib tasdiqlang.":
        '{xodim.ism} добавил(а) новое платье: {libos.artikul} {libos.nomi}.\nУкажите цену и себестоимость и подтвердите.',
    "«Gacha» raqami «Dan» raqamidan kichik bo'lmasin.":
        'Номер «До» не должен быть меньше номера «От».',
    "Bir safarda ko'pi bilan {OMMAVIY_MAKS} ta libos qo'shiladi (siz {gacha - dan + 1} ta kiritdingiz).":
        'За один раз добавляется не больше {OMMAVIY_MAKS} платьев (вы ввели {gacha - dan + 1}).',
    'Artikul juda uzun: {ARTIKUL_MAKS} belgidan oshmasin.':
        'Артикул слишком длинный: не больше {ARTIKUL_MAKS} символов.',
    "{artikullar[0]}–{artikullar[-1]} oralig'idagi hamma artikul salonda allaqachon bor.":
        'Все артикулы в диапазоне {artikullar[0]}–{artikullar[-1]} в салоне уже есть.',
    "Salonda allaqachon bor: {royxat}. Jami tannarx qolgan liboslarga bo'linib, har birining tannarxi oshib ketadi. Oraliqni tuzating yoki tannarxni har libosga alohida kiriting.":
        'В салоне уже есть: {royxat}. Общая себестоимость разделится на остальные платья, и себестоимость каждого окажется завышенной. Исправьте диапазон или укажите себестоимость каждого платья отдельно.',
    "Shu oraliqdagi ba'zi artikullar hozirgina qo'shildi. Qayta urinib ko'ring.":
        'Некоторые артикулы из этого диапазона только что добавлены. Повторите попытку.',
    '{len(yangi)} ta libos (ommaviy)':
        '{len(yangi)} платьев (массово)',
    '{yangi[0]}–{yangi[-1]}, {kategoriya.nomi}, narx {ijara_narxi}, holat {holat}':
        '{yangi[0]}–{yangi[-1]}, {kategoriya.nomi}, цена {ijara_narxi}, состояние {holat}',
    ', {len(otkazildi)} tasi avval bor edi':
        ', {len(otkazildi)} из них уже были',
    "{xodim.ism} {len(yangi)} ta libos qo'shdi: {yangi[0]}–{yangi[-1]} ({kategoriya.nomi}).\nNarx va tannarxni kiritib tasdiqlang.":
        '{xodim.ism} добавил(а) платьев: {len(yangi)} — {yangi[0]}–{yangi[-1]} ({kategoriya.nomi}).\nУкажите цену и себестоимость и подтвердите.',
    'Libosni faqat rahbar tasdiqlaydi.':
        'Платье подтверждает только руководитель.',
    'Libos tasdiq kutmayapti.':
        'Платье не ожидает подтверждения.',
    'Tannarx majburiy.':
        'Себестоимость обязательна.',
    'narx {eski}':
        'цена {eski}',
    'narx {ijara_narxi}, tannarx {tannarx}':
        'цена {ijara_narxi}, себестоимость {tannarx}',
    'Aksessuarni faqat rahbar rad etadi.':
        'Отклонить аксессуар может только руководитель.',
    "Libosni faqat rahbar o'chiradi.":
        'Платье удаляет только руководитель.',
    "Bu liboslarning tarixi bor (zakaz, bron, ta'mir yoki sanoq): {', '.join(nomlar[:10])}. Ularni o'chirib bo'lmaydi — holatini «Arxiv» qiling.":
        "У этих платьев есть история (заказ, бронь, ремонт или пересчёт): {', '.join(nomlar[:10])}. Их нельзя удалить — переведите в «Архив».",
    "Bu liboslarning tannarxi yopilgan oy hisobida: {', '.join(yopiq[:10])}. O'chirilsa o'sha oy o'zgarardi — holatini «Arxiv» qiling.":
        "Себестоимость этих платьев в отчёте закрытого месяца: {', '.join(yopiq[:10])}. Удаление изменило бы тот месяц — переведите в «Архив».",
    'Libosni faqat rahbar rad etadi.':
        'Платье отклоняет только руководитель.',
    "qo'shgan: {libos.qoshgan.ism if libos.qoshgan else '—'}":
        "добавил(а): {libos.qoshgan.ism if libos.qoshgan else '—'}",
    'sabab yozilmagan':
        'причина не указана',
    "Narx va tannarxni faqat rahbar o'zgartiradi.":
        'Цену и себестоимость меняет только руководитель.',
    'Avval libosni tasdiqlang.':
        'Сначала подтвердите платье.',
    "Artikul va nomi bo'sh bo'lmasligi kerak.":
        'Артикул и название не должны быть пустыми.',
    '«{qiymat}» artikuli salonda allaqachon bor.':
        'Артикул «{qiymat}» в салоне уже есть.',
    'libos {eski_artikul}':
        'платье {eski_artikul}',
    "Bu holatga qo'lda o'tkazib bo'lmaydi.":
        'В это состояние нельзя перевести вручную.',
    "Libosda tugallanmagan ta'mir bor: avval ta'mirni tugating.":
        'У платья есть незавершённый ремонт: сначала завершите ремонт.',
    "Libosning kelgusi bronlari bor: avval zakazlarni boshqa libosga o'tkazing yoki bekor qiling.":
        'У платья есть будущие брони: сначала перенесите заказы на другое платье или отмените их.',
    'Aksessuar kategoriyasi topilmadi.':
        'Категория аксессуаров не найдена.',
    "Aksessuarni faqat rahbar qo'shadi (sozlamalarda belgilangan).":
        'Аксессуары добавляет только руководитель (так указано в настройках).',
    '«{kod}» kodi salonda allaqachon bor.':
        'Код «{kod}» в салоне уже есть.',
    'aksessuar {kod}':
        'аксессуар {kod}',
    '{a.nomi}, {soni} dona, narx {ijara_narxi}, holat {a.holat}':
        '{a.nomi}, {soni} шт., цена {ijara_narxi}, состояние {a.holat}',
    "{xodim.ism} yangi aksessuar qo'shdi: {a.kod} {a.nomi} ({soni} dona).\nNarx va tannarxni kiritib tasdiqlang.":
        '{xodim.ism} добавил(а) новый аксессуар: {a.kod} {a.nomi} ({soni} шт.).\nУкажите цену и себестоимость и подтвердите.',
    "Dona soni 1 dan 200 gacha bo'lishi kerak.":
        'Количество единиц должно быть от 1 до 200.',
    'Aksessuarni faqat rahbar tasdiqlaydi.':
        'Аксессуар подтверждает только руководитель.',
    'Aksessuar tasdiq kutmayapti.':
        'Аксессуар не ожидает подтверждения.',
    'aksessuar {a.kod}':
        'аксессуар {a.kod}',
    'Avval aksessuarni tasdiqlang.':
        'Сначала подтвердите аксессуар.',
    'Aksessuarning kelgusi bronlari bor: avval zakazlardan olib tashlang.':
        'У аксессуара есть будущие брони: сначала уберите его из заказов.',
    '✅ Tasdiqlash':
        '✅ Подтвердить',
    'Faqat rahbar tasdiqlaydi.':
        'Подтверждает только руководитель.',
    'Tannarxni kiriting.':
        'Введите себестоимость.',
    'Ijara narxi kiritilmagan.':
        'Цена проката не указана.',
    "Tannarxni bittasiniki yoki to'plamniki deb kiriting — ikkalasini emas.":
        'Укажите себестоимость либо одного платья, либо всего набора — не обе сразу.',
    "To'plam uchun jami tannarx kiritilganda har libosga alohida tannarx yozilmaydi.":
        'Если указана общая себестоимость набора, себестоимость каждого платья отдельно не пишется.',
    "Bir safarda ko'pi bilan {OMMAVIY_MAKS} ta libos.":
        'За один раз — не больше {OMMAVIY_MAKS} платьев.',
    "Ba'zi liboslar topilmadi.":
        'Некоторые платья не найдены.',
    "Bu liboslar endi tasdiq kutmayapti: {', '.join(hal[:10])}. Sahifani yangilang.":
        "Эти платья больше не ждут подтверждения: {', '.join(hal[:10])}. Обновите страницу.",
    "Tannarx kiritilmagan: {', '.join(yoq[:10])}.":
        "Не указана себестоимость: {', '.join(yoq[:10])}.",
    "Ijara narxi kiritilmagan: {', '.join(narxsiz[:10])}.":
        "Не указана цена аренды: {', '.join(narxsiz[:10])}.",
    "Liboslarni faqat rahbar o'zgartiradi.":
        'Платья изменяет только руководитель.',
    "Tasdiq kutayotgan liboslar belgilangan: {', '.join(kutayotgan[:10])}. Avval ularni tasdiqlang.":
        "Отмечены платья, ожидающие подтверждения: {', '.join(kutayotgan[:10])}. Сначала подтвердите их.",
    "Foiz −90 dan +500 gacha bo'lsin.":
        'Процент — от −90 до +500.',
    "{l.artikul}: {e} Hech bir libos o'zgarmadi.":
        '{l.artikul}: {e} Ни одно платье не изменено.',
}
