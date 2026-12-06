"""orders/discounts.py — ruscha tarjima (apps/tenants/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "Chegirma to'langan summadan oshib ketadi: mijoz {tolangan:,} so'm to'lagan, chegirma bilan jami {zakaz.jami:,} so'm bo'lardi.":
        'Скидка превышает оплаченную сумму: клиент оплатил {tolangan:,} сум, со скидкой итог был бы {zakaz.jami:,} сум.',
    'Chegirmani faqat avans olinmagan zakazga berish mumkin.':
        'Скидку можно дать только заказу без аванса.',
    "Promokod qo'llangan zakazga qo'shimcha chegirma berilmaydi.":
        'К заказу с промокодом дополнительная скидка не даётся.',
    'Bu zakazda chegirma allaqachon bor yoki tasdiq kutilmoqda.':
        'В этом заказе уже есть скидка или она ожидает одобрения.',
    'Tayyor chegirma topilmadi.':
        'Готовая скидка не найдена.',
    'jami {eski_jami}':
        'итого {eski_jami}',
    'tayyor chegirma «{tayyor.nomi}»: −{miqdor}, jami {zakaz.jami}':
        'готовая скидка «{tayyor.nomi}»: −{miqdor}, итого {zakaz.jami}',
    'tayyor chegirma (tasdiqsiz)':
        'готовая скидка (без подтверждения)',
    'Foiz yoki summadan faqat bittasini kiriting.':
        'Укажите только процент или только сумму.',
    'Foiz 0 dan katta va 100 dan oshmasligi kerak.':
        'Процент должен быть больше 0 и не больше 100.',
    "To'lov olingan zakazga boshqa chegirmani rahbar o'zi kiritadi; sotuvchi tayyor chegirmani qo'llay oladi.":
        'Другую скидку для заказа с оплатой вводит сам руководитель; продавец может применить готовую скидку.',
    'jami {zakaz.jami}':
        'итого {zakaz.jami}',
    "Kutilayotgan chegirma so'rovi topilmadi.":
        'Ожидающий запрос на скидку не найден.',
    "So'rov qaytarib olindi":
        'Запрос отозван',
    "so'ralgan {soralgan}":
        'запрошено {soralgan}',
    "so'rov qaytarib olindi":
        'запрос отозван',
    'Chegirmani faqat avans olinmagan zakazdan olib tashlash mumkin.':
        'Убрать скидку можно только у заказа без аванса.',
    "Bu zakazda olib tashlanadigan tayyor chegirma yo'q.":
        'В этом заказе нет готовой скидки, которую можно убрать.',
    'Chegirma olib tashlandi':
        'Скидка убрана',
    'tayyor chegirma «{tayyor.izoh}»: −{eski}':
        'готовая скидка «{tayyor.izoh}»: −{eski}',
    'Chegirmani faqat rahbar tasdiqlaydi.':
        'Скидку одобряет только руководитель.',
    "Bu so'rovga qaror allaqachon qabul qilingan.":
        'По этому запросу решение уже принято.',
    'tasdiqlandi: −{sorov.tasdiqlangan_summa}, jami {zakaz.jami}':
        'одобрено: −{sorov.tasdiqlangan_summa}, итого {zakaz.jami}',
}
