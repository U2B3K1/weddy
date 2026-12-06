"""s8.py — ruscha tarjima (apps/akademiya/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "{MIJOZ_FIO} libosni olib ketgani keldi (#{h['raqam']}-zakaz). Avans {som(AVANS)} olingan. Qolgan {som(QOLDIQ)} ni naqd qabul qiling, {som(GAROV)} pul garov oling va libosni bering.":
        "{MIJOZ_FIO} пришла забрать платье (заказ #{h['raqam']}). Аванс {som(AVANS)} получен. Примите остаток {som(QOLDIQ)} наличными, возьмите денежный залог {som(GAROV)} и выдайте платье.",
    "Ijara haqi to'liq olingan.":
        'Плата за прокат получена полностью.',
    "Ijara haqidan {som(z.jami - tolangan)} olinmagan — qoldiq to'lanmaguncha libos berilmaydi.":
        'Из платы за прокат не получено {som(z.jami - tolangan)} — пока остаток не оплачен, платье не выдаётся.',
    'Garov alohida olingan: {som(GAROV)}.':
        'Залог взят отдельно: {som(GAROV)}.',
    'Garov olinmagan.':
        'Залог не взят.',
    "Garov {som(GAROV)} pul bo'lishi kerak edi.":
        'Денежный залог должен был быть {som(GAROV)}.',
    'Libos berildi — zakaz «Berildi» holatida.':
        'Платье выдано — заказ в статусе «Выдан».',
    'Libos hali berilmagan.':
        'Платье ещё не выдано.',
    "Menyuda «Zakazlar» ni oching va ro'yxatdan mijozning zakazini bosing.":
        'Откройте в меню «Заказы» и нажмите в списке на заказ клиента.',
    "«Qoldiq to'lov» da summa {som(QOLDIQ)} turibdi, usul — naqd. «Qabul qilish» ni bosing.":
        'В «Оплата остатка» стоит сумма {som(QOLDIQ)}, способ — наличные. Нажмите «Принять».',
    'Endi «Libosni berish (garov)» chiqadi: garov turi — pul, summasi {som(GAROV)}.':
        'Теперь появится «Выдать платье (залог)»: вид залога — деньги, сумма {som(GAROV)}.',
    '«Garovni qabul qilib berish» ni bosing.':
        'Нажмите «Принять залог и выдать».',
    "Ro'yxatdan {MIJOZ_FIO}ning zakazini oching.":
        'Откройте в списке заказ клиента {MIJOZ_FIO}.',
    "Avval qoldiq: «Qoldiq to'lov» da {som(QOLDIQ)} va «Naqd» turibdi. «Qabul qilish» ni bosing.":
        'Сначала остаток: в «Оплата остатка» стоят {som(QOLDIQ)} и «Наличные». Нажмите «Принять».',
    'Endi garov: turi — pul, summasi {som(GAROV)}. Bu ijara haqi emas — libos qaytganda mijozga qaytariladi. «Garovni qabul qilib berish» ni bosing.':
        'Теперь залог: вид — деньги, сумма {som(GAROV)}. Это не плата за прокат — залог возвращают клиенту, когда платье вернётся. Нажмите «Принять залог и выдать».',
    'Libosni topshirish':
        'Выдача платья',
    "To'y kuni keldi — mijoz libosni olib ketadi. Libos qo'ldan chiqishidan oldin ikki narsa bo'lishi shart: ijara haqi to'liq to'langan va garov olingan.":
        'Настал день свадьбы — клиент забирает платье. Прежде чем платье уйдёт из рук, обязательно должны быть две вещи: плата за прокат оплачена полностью и взят залог.',
    "Qoldiqni olib, garovni alohida yozib, libosni to'g'ri topshira olasiz.":
        'Вы сможете принять остаток, отдельно записать залог и правильно выдать платье.',
    "Libos berildi. E'tibor bering: ikki xil pul oldingiz. Qoldiq — ijara haqi, salonning daromadi. Garov — mijozning puli: u seyfda turadi va libos butun qaytganda qaytariladi. Tizim ularni alohida yozadi; aralashtirsangiz, kun oxirida kassa to'g'ri kelmaydi.":
        'Платье выдано. Обратите внимание: вы получили два разных вида денег. Остаток — плата за прокат, доход салона. Залог — деньги клиента: он лежит в сейфе и возвращается, когда платье вернётся целым. Система записывает их отдельно; если смешать, в конце дня касса не сойдётся.',
    "Topshirish zakaz kartasida bajariladi. Tartib qat'iy: avval qoldiq to'lov, keyin garov — shundan keyin «berish» tugmasi chiqadi.":
        'Выдача делается в карточке заказа. Порядок строгий: сначала оплата остатка, потом залог — только после этого появится кнопка «выдать».',
}
