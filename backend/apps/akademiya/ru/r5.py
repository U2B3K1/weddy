"""r5.py — ruscha tarjima (apps/akademiya/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "Ikki ish. 1) Salonga yangi libos keldi — katalogga qo'shing: «{NOMI}», {TOIFA.lower()}, {OLCHAM}-o'lcham, ijarasi {som(NARX)}, sotib olingan narxi (tannarx) {som(TANNARX)}. 2) {h['sotuvchi']} qo'shgan {K_ARTIKUL} {K_NOMI} libosi tasdig'ingizni kutyapti: tannarxi {som(K_TANNARX)} — tasdiqlang.":
        "Два дела. 1) В салон пришло новое платье — добавьте его в каталог: «{NOMI}», {TOIFA.lower()}, размер {OLCHAM}, прокат {som(NARX)}, закупочная цена (себестоимость) {som(TANNARX)}. 2) Платье {K_ARTIKUL} {K_NOMI}, добавленное {h['sotuvchi']}, ждёт вашего подтверждения: себестоимость {som(K_TANNARX)} — подтвердите.",
    "Yangi libos katalogga qo'shildi — uni endi zakazga yozish mumkin.":
        'Новое платье добавлено в каталог — теперь его можно вписывать в заказ.',
    "Yangi libos hali qo'shilmagan.":
        'Новое платье ещё не добавлено.',
    "Narxlari to'g'ri: ijara {som(NARX)}, tannarx {som(TANNARX)}.":
        'Цены верные: прокат {som(NARX)}, себестоимость {som(TANNARX)}.',
    "Narxlar mos emas: ijara {som(NARX)}, tannarx {som(TANNARX)} bo'lishi kerak.":
        'Цены не совпадают: прокат должен быть {som(NARX)}, себестоимость {som(TANNARX)}.',
    'Narxlar hali kiritilmagan.':
        'Цены ещё не введены.',
    "Toifa va o'lcham to'g'ri: {TOIFA.lower()}, {OLCHAM}.":
        'Категория и размер верные: {TOIFA.lower()}, {OLCHAM}.',
    "Toifa «{TOIFA}», o'lcham {OLCHAM} bo'lishi kerak — sotuvchi libosni shular bo'yicha topadi.":
        'Категория должна быть «{TOIFA}», размер {OLCHAM} — по ним продавец находит платье.',
    "Toifa va o'lcham hali kiritilmagan.":
        'Категория и размер ещё не введены.',
    '{K_ARTIKUL} {K_NOMI} tasdiqlandi va katalogga chiqdi.':
        '{K_ARTIKUL} {K_NOMI} подтверждено и добавлено в каталог.',
    '{K_ARTIKUL} {K_NOMI} hali tasdiqlanmagan.':
        '{K_ARTIKUL} {K_NOMI} ещё не подтверждено.',
    "Tannarx {som(k.tannarx or 0)} deb yozilgan — {som(K_TANNARX)} bo'lishi kerak edi.":
        'Себестоимость записана как {som(k.tannarx or 0)} — должна была быть {som(K_TANNARX)}.',
    "Menyuda «Liboslar» ni oching va «Libos qo'shish» ni bosing.":
        'Откройте в меню «Платья» и нажмите «Добавить платье».',
    "Nomi — {NOMI}, kategoriya — {TOIFA}, o'lcham — {OLCHAM}, ijara narxi — {NARX}, tannarx — {TANNARX}. «Qo'shish» ni bosing.":
        'Название — {NOMI}, категория — {TOIFA}, размер — {OLCHAM}, цена проката — {NARX}, себестоимость — {TANNARX}. Нажмите «Добавить».',
    'Sahifa tepasidagi «Tasdiq kutmoqda» blokida {K_ARTIKUL} {K_NOMI} uchun tannarxga {K_TANNARX} yozing.':
        'В блоке «Ждут подтверждения» вверху страницы впишите себестоимость {K_TANNARX} для {K_ARTIKUL} {K_NOMI}.',
    '«Tasdiqlash» ni bosing.':
        'Нажмите «Подтвердить».',
    "«Libos qo'shish» ni bosing.":
        'Нажмите «Добавить платье».',
    "Nomini yozing: {NOMI}. Artikulni tizim o'zi beradi.":
        'Впишите название: {NOMI}. Артикул система даст сама.',
    'Kategoriyani tanlang: «{TOIFA}».':
        'Выберите категорию: «{TOIFA}».',
    "O'lchamini yozing: {OLCHAM}.":
        'Впишите размер: {OLCHAM}.',
    "Ijara narxi — mijoz to'laydigan summa: {NARX}.":
        'Цена проката — сумма, которую платит клиент: {NARX}.',
    "Tannarx — libosni o'zingiz qanchaga olgansiz: {TANNARX}. Uni faqat rahbar ko'radi.":
        'Себестоимость — за сколько вы сами купили платье: {TANNARX}. Её видит только руководитель.',
    "Tizim hisoblab berdi: libos taxminan 10 ta ijarada o'zini oqlaydi. «Qo'shish» ni bosing.":
        'Система посчитала: платье окупится примерно за 10 прокатов. Нажмите «Добавить».',
    "Endi ikkinchi ish. Tepada «Tasdiq kutmoqda»: {h['sotuvchi']} qo'shgan {K_ARTIKUL} {K_NOMI}. U ijara narxini yozgan, tannarxni esa faqat siz bilasiz. «Tannarx» ga yozing: {K_TANNARX}.":
        "Теперь второе дело. Вверху «Ждут подтверждения»: {K_ARTIKUL} {K_NOMI}, добавленное {h['sotuvchi']}. Цену проката указал продавец, а себестоимость знаете только вы. Впишите в «Себестоимость»: {K_TANNARX}.",
    '«Tasdiqlash» ni bosing — libos katalogga chiqadi.':
        'Нажмите «Подтвердить» — платье появится в каталоге.',
    "Libos qo'shish va tasdiqlash":
        'Добавление и подтверждение платья',
    "Liboslar → Libos qo'shish · Tasdiq kutmoqda":
        'Платья → Добавить платье · Ждут подтверждения',
    "Katalog — salonning asosiy mulki. Unga libos ikki yo'l bilan tushadi: o'zingiz qo'shasiz yoki sotuvchi qo'shadi, siz tasdiqlaysiz. Ikkalasida ham bitta raqam faqat sizniki: tannarx. U bo'lmasa, tizim foydani noto'g'ri ko'rsatadi.":
        'Каталог — главное имущество салона. Платье попадает в него двумя путями: вы добавляете сами или добавляет продавец, а вы подтверждаете. В обоих случаях одна цифра — только ваша: себестоимость. Без неё система покажет прибыль неправильно.',
    "Katalogga libosni narxi va tannarxi bilan qo'shasiz va sotuvchi qo'shgan libosni tasdiqlaysiz.":
        'Вы добавите платье в каталог с ценой и себестоимостью и подтвердите платье, добавленное продавцом.',
    "Ikkala libos ham katalogda. Tannarxni kiritganingiz uchun tizim endi har libos nechta ijarada o'zini oqlashini va oylik foydani to'g'ri hisoblaydi; tannarxsiz libos haqida qo'ng'iroqcha eslatib turadi. Haqiqiy ishda libosga 3–5 ta rasm ham qo'shing — mijozga planshetdan ko'rsatiladi. Sotuvchilar libos qo'sha olmasligi kerak bo'lsa — Sozlama → «Libos qo'shish va manekin».":
        'Оба платья в каталоге. Раз вы ввели себестоимость, система теперь правильно считает, за сколько прокатов окупается каждое платье, и месячную прибыль; о платье без себестоимости будет напоминать колокольчик. В реальной работе добавьте к платью и 3–5 фото — их показывают клиенту на планшете. Если продавцы не должны добавлять платья — Настройки → «Добавление платьев и манекен».',
    "Ikkalasi ham «Liboslar» bo'limida: «Libos qo'shish» tugmasi va sahifa tepasidagi «Tasdiq kutmoqda» bloki.":
        'Оба — в разделе «Платья»: кнопка «Добавить платье» и блок «Ждут подтверждения» вверху страницы.',
}
