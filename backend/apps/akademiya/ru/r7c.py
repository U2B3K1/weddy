"""r7c.py — ruscha tarjima (apps/akademiya/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    'Dam olish kunlari':
        'Выходные',
    'Libosning ijarasi {som(IJARA)}. Mijoz uni shanba kuni olib ketadi. Zakazda jami qancha chiqadi?':
        'Прокат платья {som(IJARA)}. Клиент забирает его в субботу. Сколько выйдет итого в заказе?',
    "Shanba — qoida kuni: {FOIZ}% ustama o'zi qo'shiladi. {som(IJARA)} + {som(IJARA * FOIZ // 100)}.":
        'Суббота — день правила: наценка {FOIZ}% добавляется сама. {som(IJARA)} + {som(IJARA * FOIZ // 100)}.',
    "To'g'ri: {som(IJARA)} + {FOIZ}% = {som(IJARA + IJARA * FOIZ // 100)}. Sotuvchi hech narsa qo'shmaydi — tizim o'zi.":
        'Верно: {som(IJARA)} + {FOIZ}% = {som(IJARA + IJARA * FOIZ // 100)}. Продавец ничего не добавляет — система сама.',
    "Boshqa mijoz libosni juma kuni olib ketib, dushanba qaytaradi — shanba va yakshanba ham uning qo'lida. Ustama bormi?":
        'Другой клиент забирает платье в пятницу и возвращает в понедельник — суббота и воскресенье тоже у него. Есть наценка?',
    'Bor — dam olish kunlari ham ijarada':
        'Есть — выходные тоже в прокате',
    "Yo'q: ustama olib ketish kuniga qarab qo'shiladi. Juma — qoida kuni emas.":
        'Нет: наценка добавляется по дню выдачи. Пятница — не день правила.',
    "Yo'q — ustama olib ketish kuniga qarab qo'shiladi":
        'Нет — наценка добавляется по дню выдачи',
    "To'g'ri: tizim olib ketish kunini qoidaga solishtiradi. Sana ko'chirilsa, ustama yangi kunga qarab qayta hisoblanadi.":
        'Верно: система сверяет с правилом день выдачи. Если дату перенести, наценка пересчитается по новому дню.',
    "Shanba va yakshanba — to'y kunlari, libos ham shu kunlarda ko'p so'raladi. Shu kunlarda olib ketiladigan liboslarga {FOIZ}% ustama qo'ying: mavsumiy narxni yoqing va «{NOMI}» qoidasini qo'shing.":
        'Суббота и воскресенье — свадебные дни, и платья в эти дни спрашивают чаще. Поставьте наценку {FOIZ}% на платья, которые забирают в эти дни: включите сезонную цену и добавьте правило «{NOMI}».',
    'Mavsumiy narx yoqildi.':
        'Сезонная цена включена.',
    "Mavsumiy narx o'chiq — qoida bo'lsa ham narxga qo'shilmaydi. Almashtirgichni yoqib, «Saqlash» ni bosing.":
        'Сезонная цена выключена — даже при наличии правила к цене ничего не добавится. Включите переключатель и нажмите «Сохранить».',
    "Qoida qo'shildi: {FOIZ}% ustama.":
        'Правило добавлено: наценка {FOIZ}%.',
    "Qoida hali qo'shilmagan.":
        'Правило ещё не добавлено.',
    "Ustama {q.foiz:g}% — {FOIZ}% bo'lishi kerak.":
        'Наценка {q.foiz:g}% — должна быть {FOIZ}%.',
    'Faqat shanba va yakshanbada ishlaydi.':
        'Работает только в субботу и воскресенье.',
    "Qoida shanba va yakshanbaga qo'yilishi kerak — hafta kunlaridan «Sh» va «Ya» ni belgilang.":
        'Правило нужно поставить на субботу и воскресенье — отметьте в днях недели «Сб» и «Вс».',
    "Menyuda «Sozlama» ni oching va «Mavsumiy narx» bo'limiga kiring.":
        'Откройте в меню «Настройки» и перейдите в раздел «Сезонная цена».',
    'Sarlavha yonidagi almashtirgichni yoqing va pastdagi «Saqlash» ni bosing.':
        'Включите переключатель рядом с заголовком и нажмите «Сохранить» внизу.',
    "«Qoida qo'shish» ni oching: nomi — {NOMI}, ustama — {FOIZ}, hafta kunlaridan «Sh» va «Ya».":
        'Откройте «Добавить правило»: название — {NOMI}, наценка — {FOIZ}, дни недели — «Сб» и «Вс».',
    "Mavsumiy narx o'chiq. Sarlavha yonidagi almashtirgichni yoqing.":
        'Сезонная цена выключена. Включите переключатель рядом с заголовком.',
    "Avval shu o'zgarishni saqlang: pastdagi «Saqlash» ni bosing.":
        'Сначала сохраните это изменение: нажмите «Сохранить» внизу.',
    "Endi qoida. «Qoida qo'shish» ni oching.":
        'Теперь правило. Откройте «Добавить правило».',
    'Qoida nomini yozing: {NOMI}.':
        'Впишите название правила: {NOMI}.',
    'Ustamani yozing: {FOIZ} (foizda).':
        'Впишите наценку: {FOIZ} (в процентах).',
    "Sanalarni bo'sh qoldiring — qoida butun yil ishlaydi. Hafta kunlaridan «Sh» (shanba) ni belgilang.":
        'Даты оставьте пустыми — правило работает весь год. Отметьте в днях недели «Сб» (суббота).',
    '«Ya» (yakshanba) ni ham belgilang.':
        'Отметьте и «Вс» (воскресенье).',
    "Ustama narxga foiz bo'lib qo'shiladi: masalan 200 000 so'mlik libos 10% ustama bilan 220 000 so'm. Sotuvchi hech narsa qo'shmaydi — tizim o'zi.":
        'Наценка добавляется к цене в процентах: например, платье за 200 000 сум с наценкой 10% — 220 000 сум. Продавец ничего не добавляет — система сама.',
    "Tizim faqat olib ketish kuniga qaraydi. Libos qoidaga tushmaydigan kuni olib ketilsa, keyingi kunlarda mijoz qo'lida tursa ham ustama yo'q.":
        'Система смотрит только на день выдачи. Если платье забрали в день, не попадающий под правило, наценки нет, даже если в следующие дни оно у клиента.',
    'Mavsumiy ustama':
        'Сезонная наценка',
    'Sozlama → Mavsumiy narx':
        'Настройки → Сезонная цена',
    "To'y mavsumida va dam olish kunlarida libos talabi oshadi. Narxni har safar qo'lda ko'tarmang: qoidani bir marta yozasiz, tizim kerakli kunlarda ustamani o'zi qo'shadi.":
        'В свадебный сезон и по выходным спрос на платья растёт. Не поднимайте цену каждый раз вручную: правило пишется один раз, и система сама добавляет наценку в нужные дни.',
    "Mavsumiy ustama qoidasini qo'shasiz va u qachon qo'llanishini bilasiz.":
        'Вы добавите правило сезонной наценки и будете знать, когда оно применяется.',
    "Endi shanba va yakshanba kuni olib ketiladigan har bir zakazga {FOIZ}% ustama o'zi qo'shiladi va zakaz kartasida alohida qator bo'lib ko'rinadi. To'y mavsumi uchun sanalar oralig'i bilan yana bir qoida qo'shish mumkin — bir kunga ikkita qoida to'g'ri kelsa, kattasi olinadi. Qoidani vaqtincha to'xtatish uchun uni o'chirib qo'yish yetarli.":
        'Теперь к каждому заказу с выдачей в субботу и воскресенье сама добавляется наценка {FOIZ}%, и в карточке заказа она видна отдельной строкой. Для свадебного сезона можно добавить ещё одно правило с диапазоном дат — если на один день приходятся два правила, берётся большее. Чтобы временно остановить правило, достаточно его выключить.',
    "Ikki narsa kerak: mavsumiy narx yoqilgan bo'lsin va kamida bitta qoida bo'lsin.":
        'Нужны две вещи: сезонная цена включена и есть хотя бы одно правило.',
}
