"""r5b.py — ruscha tarjima (apps/akademiya/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "Prefiks «{PREFIKS}», sanoq 1 dan, raqam 4 xonali. Salonda hali libos yo'q. Birinchi qo'shilgan libos artikuli qanday bo'ladi?":
        'Префикс «{PREFIKS}», отсчёт с 1, номер из 4 цифр. В салоне ещё нет платьев. Какой артикул будет у первого добавленного платья?',
    "Raqam 4 xonali qilib nol bilan to'ldiriladi: L-0001.":
        'Номер дополняется нулями до 4 цифр: L-0001.',
    "To'g'ri: prefiks + 4 xonali raqam. Keyingilari L-0002, L-0003… Ikki xodim bir vaqtda qo'shsa ham takrorlanmaydi.":
        'Верно: префикс + номер из 4 цифр. Следующие — L-0002, L-0003… Даже если два сотрудника добавят одновременно, номера не повторятся.',
    "Artikulni har safar o'zim yozaman":
        'Каждый раз пишу артикул сама',
    "Avtomatik raqam yoqilgan bo'lsa, artikul maydoni bo'sh qoldiriladi — tizim keyingisini o'zi beradi.":
        'Если включён автоматический номер, поле артикула оставляют пустым — система сама даст следующий.',
    "Katalog tartibsiz bo'lib ketdi: sotuvchilar har xil artikul yozyapti, ba'zan narxsiz libos qo'shishyapti. Ikki qaror: 1) bundan buyon libosni faqat siz qo'shasiz; 2) artikulni tizim o'zi beradi — «{PREFIKS}» bilan boshlanib.":
        'В каталоге беспорядок: продавцы пишут разные артикулы, иногда добавляют платья без цены. Два решения: 1) отныне платья добавляете только вы; 2) артикул даёт система — начиная с «{PREFIKS}».',
    "Endi libosni faqat rahbar qo'shadi.":
        'Теперь платья добавляет только руководитель.',
    "Sotuvchilar hali ham libos qo'sha oladi. Almashtirgichni o'chirib, «Saqlash» ni bosing.":
        'Продавцы всё ещё могут добавлять платья. Выключите переключатель и нажмите «Сохранить».',
    "Artikul raqami avtomatik qo'yiladi.":
        'Номер артикула ставится автоматически.',
    "Avtomatik artikul hali o'chiq. «Raqam avtomatik qo'yilsin» ni yoqib, «Saqlash» ni bosing.":
        'Автоматический артикул ещё выключен. Включите «Ставить номер автоматически» и нажмите «Сохранить».',
    'Prefiks — «{PREFIKS}».':
        'Префикс — «{PREFIKS}».',
    "Prefiks «{s.artikul_prefiks}» — «{PREFIKS}» bo'lishi kerak.":
        'Префикс «{s.artikul_prefiks}» — должен быть «{PREFIKS}».',
    "Menyuda «Sozlama» ni oching va «Libos qo'shish va manekin» bo'limiga kiring.":
        'Откройте в меню «Настройки» и перейдите в раздел «Добавление платьев и манекен».',
    "«Sotuvchi libos va aksessuar qo'sha oladi» ni o'chiring.":
        'Выключите «Продавец может добавлять платья и аксессуары».',
    "Pastdagi «Libos artikuli» da «Raqam avtomatik qo'yilsin» ni yoqing, «Prefiks» ga {PREFIKS} yozing.":
        'Внизу в «Артикул платья» включите «Ставить номер автоматически», в «Префикс» впишите {PREFIKS}.',
    '«Saqlash» ni bosing.':
        'Нажмите «Сохранить».',
    "«Sotuvchi libos va aksessuar qo'sha oladi» yoqilgan. Uni o'chiring — libosni faqat siz qo'shasiz.":
        '«Продавец может добавлять платья и аксессуары» включено. Выключите — платья будете добавлять только вы.',
    "Shu sahifaning pastida — «Libos artikuli». «Raqam avtomatik qo'yilsin» ni yoqing.":
        'Внизу этой страницы — «Артикул платья». Включите «Ставить номер автоматически».',
    '«Prefiks» ga yozing: {PREFIKS}. Har artikul shu bilan boshlanadi.':
        'Впишите в «Префикс»: {PREFIKS}. С него будет начинаться каждый артикул.',
    "Ikkala o'zgarish bitta «Saqlash» bilan kuchga kiradi. Pastdagi «Saqlash» ni bosing.":
        'Оба изменения вступают в силу одним «Сохранить». Нажмите «Сохранить» внизу.',
    "Artikul = prefiks + raqam. Raqam 4 xonali bo'lib, oldi nol bilan to'ldiriladi: masalan «A-» prefiksi bilan uchinchi libos — A-0003. Libos qo'shishda artikul maydoni bo'sh qoldiriladi — tizim o'zi beradi.":
        'Артикул = префикс + номер. Номер из 4 цифр, спереди дополняется нулями: например, третье платье с префиксом «A-» — A-0003. При добавлении платья поле артикула оставляют пустым — система даст сама.',
    "Kim libos qo'shadi va artikul":
        'Кто добавляет платья, и артикул',
    "Sozlama → Libos qo'shish va manekin · Libos artikuli":
        'Настройки → Добавление платьев и манекен · Артикул платья',
    "Artikul — libosning yorlig'idagi kod: sanoq, zakaz va hisobot shu bilan ishlaydi. Har kim o'zicha yozsa, ikkita «A12» paydo bo'ladi. Katalogga kim libos qo'shishini ham shu yerda hal qilasiz.":
        'Артикул — код на бирке платья: с ним работают инвентаризация, заказы и отчёты. Если каждый пишет по-своему, появятся два «A12». Здесь же решаете, кто добавляет платья в каталог.',
    "Katalogga kim libos qo'shishini belgilaysiz va artikul raqamlashni avtomatik qilasiz.":
        'Вы определите, кто добавляет платья в каталог, и сделаете нумерацию артикулов автоматической.',
    "Endi libosni faqat siz qo'shasiz, artikulni esa tizim beradi: {PREFIKS}0001, {PREFIKS}0002… Libos qo'shishda artikul maydonini bo'sh qoldirasiz. Sotuvchilarga qo'shishni qayta ochsangiz ham, ular qo'shgan libos siz narx va tannarxni tasdiqlamaguncha katalogga chiqmaydi. Shu bo'limdagi «Raqamli manekin» — libosni manekinda ko'rsatish; ixtiyoriy, oddiy rasm ham yetadi.":
        'Теперь платья добавляете только вы, а артикул даёт система: {PREFIKS}0001, {PREFIKS}0002… При добавлении платья поле артикула оставляете пустым. Даже если снова разрешить добавление продавцам, их платья не попадут в каталог, пока вы не подтвердите цену и себестоимость. «Цифровой манекен» в этом разделе — показ платья на манекене; это по желанию, достаточно и обычного фото.',
    'Ikkala sozlama «Liboslar» guruhida, bitta sahifada.':
        'Обе настройки — в группе «Платья», на одной странице.',
}
