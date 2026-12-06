"""orders/promo.py — ruscha tarjima (apps/tenants/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    'Promokodni faqat rahbar yaratadi.':
        'Промокоды создаёт только руководитель.',
    "Foiz 1 dan 100 gacha bo'lishi kerak.":
        'Процент должен быть от 1 до 100.',
    "Chegirma summasi musbat bo'lishi kerak.":
        'Сумма скидки должна быть положительной.',
    'Bepul beriladigan aksessuarni tanlang.':
        'Выберите аксессуар, который выдаётся бесплатно.',
    'Salonchi topilmadi.':
        'Партнёр не найден.',
    "Hafta kunlari 0 (dushanba) dan 6 (yakshanba) gacha bo'lishi kerak.":
        'Дни недели должны быть от 0 (понедельник) до 6 (воскресенье).',
    "Tugash sanasi boshlanishdan oldin bo'lishi mumkin emas.":
        'Дата окончания не может быть раньше начала.',
    "Kodlar soni 1 dan 500 gacha bo'lishi kerak.":
        'Количество кодов должно быть от 1 до 500.',
    "Kod faqat harf, raqam, - va _ dan iborat bo'lsin (30 belgigacha).":
        'Код может содержать только буквы, цифры, - и _ (до 30 символов).',
    '«{k}» kodi allaqachon bor.':
        'Код «{k}» уже есть.',
    "Noyob kod yaratib bo'lmadi, qayta urinib ko'ring.":
        'Не удалось создать уникальный код, повторите попытку.',
    '{soni} ta kod':
        '{soni} кодов',
    'Bu kategoriyaga amal qilmaydi':
        'Не действует на эту категорию',
    "Bu kod bepul aksessuar uchun: avval zakazga shu aksessuarni qo'shing":
        'Этот код — на бесплатный аксессуар: сначала добавьте этот аксессуар в заказ',
    'Kod topilmadi':
        'Код не найден',
    "Kod to'xtatilgan":
        'Код приостановлен',
    'Kod {promokod.boshlanish:%d.%m.%Y} dan amal qiladi':
        'Код действует с {promokod.boshlanish:%d.%m.%Y}',
    'Kod allaqachon ishlatilgan':
        'Код уже использован',
    'Limit tugagan':
        'Лимит исчерпан',
    'Bu mijoz kodni allaqachon ishlatgan':
        'Этот клиент уже использовал код',
    'Minimal summa {_som(promokod.min_summa)}':
        'Минимальная сумма {_som(promokod.min_summa)}',
    'Bu kod tanlangan hafta kuniga amal qilmaydi':
        'Этот код не действует в выбранный день недели',
    "Promokodni faqat avans olinmagan zakazga qo'llash mumkin.":
        'Промокод можно применить только к заказу без аванса.',
    "Bitta zakazga bitta promokod qo'llanadi.":
        'К одному заказу применяется один промокод.',
    "Promokodlar bo'limi o'chirilgan.":
        'Раздел промокодов отключён.',
    "Chegirma berilgan zakazga promokod qo'llanmaydi.":
        'К заказу со скидкой промокод не применяется.',
    "To'lov olingan zakazga promokodni rahbar o'zi kiritadi.":
        'К заказу с оплатой промокод вводит сам руководитель.',
    "Chegirma to'langan summadan oshib ketadi: mijoz {_som(tolangan)} to'lagan, promokod bilan jami {_som(zakaz.jami)} bo'lardi.":
        'Скидка превышает оплаченную сумму: клиент оплатил {_som(tolangan)}, с промокодом итог был бы {_som(zakaz.jami)}.',
    '{promokod.kod}: −{chegirma}, jami {zakaz.jami}':
        '{promokod.kod}: −{chegirma}, итого {zakaz.jami}',
    'Promokod {promokod.kod}':
        'Промокод {promokod.kod}',
    "{promokod.kod}: −{chegirma}, rahbar tasdig'iga yuborildi":
        '{promokod.kod}: −{chegirma}, отправлен на одобрение руководителю',
    "Zakazda promokod yo'q.":
        'В заказе нет промокода.',
    "To'lov olingan zakazdan promokodni olib tashlab bo'lmaydi.":
        'Из заказа с оплатой промокод убрать нельзя.',
    'olib tashlandi, jami {zakaz.jami}':
        'убран, итого {zakaz.jami}',
    'Promokodni faqat rahbar boshqaradi.':
        'Промокодами управляет только руководитель.',
}
