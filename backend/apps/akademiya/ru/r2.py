"""r2.py — ruscha tarjima (apps/akademiya/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "Salonga yangi sotuvchi keldi — {YANGI_ISM}. Uni tizimga qo'shing: roli «Sotuvchi», PIN kodini 4 ta raqamdan o'zingiz o'ylab toping (masalan, 4826) va unga ayting.":
        'В салон пришла новая продавщица — {YANGI_ISM}. Добавьте её в систему: роль «Продавец», PIN-код из 4 цифр придумайте сами (например, 4826) и сообщите ей.',
    "Xodim boshqa ism bilan qo'shilgan. Ismi {YANGI_ISM} bo'lishi kerak.":
        'Сотрудник добавлен под другим именем. Имя должно быть {YANGI_ISM}.',
    "{YANGI_ISM} hali qo'shilmagan.":
        '{YANGI_ISM} ещё не добавлена.',
    "Roli to'g'ri: sotuvchi.":
        'Роль верная: продавец.',
    "Roli «{x.get_rol_display()}» qilib qo'yilgan. Sotuvchiga rahbar roli berilsa, u pul va sozlamalarni ham ko'radi.":
        'Роль выставлена «{x.get_rol_display()}». Если продавцу дать роль руководителя, он увидит и деньги, и настройки.',
    "Xodim faol — o'z PIN kodi bilan kira oladi.":
        'Сотрудник активен — может войти со своим PIN-кодом.',
    'Xodim faol emas.':
        'Сотрудник не активен.',
    "Menyuda «Sozlama» ni oching va «Xodimlar» bo'limiga kiring.":
        'Откройте в меню «Настройки» и перейдите в раздел «Сотрудники».',
    "Yuqoridagi «Xodim qo'shish» ni bosing.":
        'Нажмите вверху «Добавить сотрудника».',
    '«Ism» ga {YANGI_ISM} deb yozing, «Rol» — «Sotuvchi» turibdi.':
        'Впишите в «Имя» {YANGI_ISM}, в «Роль» уже стоит «Продавец».',
    "«PIN» ga 4–6 raqam kiriting va «Qo'shish» ni bosing.":
        'Введите в «PIN» 4–6 цифр и нажмите «Добавить».',
    "«Xodim qo'shish» ni bosing.":
        'Нажмите «Добавить сотрудника».',
    'Ismini yozing: {YANGI_ISM}.':
        'Впишите имя: {YANGI_ISM}.',
    "Rol «Sotuvchi» turibdi — o'zgartirmang. PIN kodini kiriting: 4 ta raqam, faqat u bilishi kerak.":
        'Роль «Продавец» уже стоит — не меняйте. Введите PIN-код: 4 цифры, знать их должна только она.',
    "«Qo'shish» ni bosing.":
        'Нажмите «Добавить».',
    'Sozlama → Xodimlar':
        'Настройки → Сотрудники',
    "Yangi sotuvchi ishga chiqdi. U sizning PIN kodingiz bilan ishlamasligi kerak: har bir xodimning o'z ismi va o'z PIN kodi bo'ladi — shunda kim nima qilgani doim ko'rinadi.":
        'Новая продавщица вышла на работу. Она не должна работать под вашим PIN-кодом: у каждого сотрудника своё имя и свой PIN — тогда всегда видно, кто что сделал.',
    "Yangi xodimni to'g'ri rol va PIN bilan qo'sha olasiz.":
        'Вы сможете добавить нового сотрудника с правильной ролью и PIN.',
    "Xodim qo'shildi: u kirish ekranida o'z ismini tanlab, PIN bilan kiradi. Rol — eng muhim tanlov: sotuvchi faqat zakaz va (kassa tartibiga qarab) pul bilan ishlaydi, kassir — faqat pul bilan, rahbar — hamma narsani ko'radi. Xodim ishdan ketsa, shu ro'yxatda uni o'chirib qo'yasiz — zakazlari tarixda qoladi.":
        'Сотрудник добавлен: на экране входа он выбирает своё имя и входит с PIN. Роль — самый важный выбор: продавец работает только с заказами и (в зависимости от порядка кассы) с деньгами, кассир — только с деньгами, руководитель видит всё. Если сотрудник уволился, отключите его в этом же списке — его заказы останутся в истории.',
    "Xodimlar «Sozlama» bo'limida, «Salon va xodimlar» guruhida boshqariladi.":
        'Сотрудниками управляют в разделе «Настройки», в группе «Салон и сотрудники».',
}
