"""r6.py — ruscha tarjima (apps/akademiya/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "Kimyoviy tozalash liboslarni {KERAK} kunda qaytaryapti, tizimda esa 1 kun turibdi — tozalashdan chiqmagan libos yangi mijozga bron bo'lib qolyapti. Tozalash buferini {KERAK} kunga o'zgartiring.":
        'Химчистка возвращает платья через {KERAK} дн., а в системе стоит 1 день — платье, ещё не вернувшееся из чистки, бронируют новому клиенту. Измените буфер на чистку на {KERAK} дн.',
    'Tozalash buferi {KERAK} kun qilib saqlandi.':
        'Буфер на чистку сохранён: {KERAK} дн.',
    'Tozalash buferi hozir {kun} kun. {KERAK} kun qilib, pastdagi «Saqlash» ni bosing.':
        'Буфер на чистку сейчас {kun} дн. Сделайте {KERAK} дн. и нажмите «Сохранить» внизу.',
    "Menyuda «Sozlama» ni oching va «Bron va garov» bo'limiga kiring.":
        'Откройте в меню «Настройки» и перейдите в раздел «Бронь и залог».',
    '«Tozalash buferi» yonidagi «+» ni bosib, {KERAK} kun qiling.':
        'Нажмите «+» рядом с «Буфер на чистку», чтобы стало {KERAK} дн.',
    '«Tozalash buferi» ni {KERAK} kun qiling: «+» ni bosing.':
        'Сделайте «Буфер на чистку» {KERAK} дн.: нажмите «+».',
    'Bron va tozalash qoidalari':
        'Правила брони и чистки',
    'Sozlama → Bron va garov':
        'Настройки → Бронь и залог',
    "Shanba kuni libos qaytdi, yakshanbaga esa boshqa mijozga bron qilingan ekan — libos hali tozalashda. Bunday holat sozlamadagi bitta raqamga bog'liq.":
        'В субботу платье вернулось, а на воскресенье его, оказывается, забронировали другому клиенту — платье ещё в чистке. Такая ситуация зависит от одной цифры в настройках.',
    "Bron qoidalarini o'zgartira olasiz va har biri bandlikka qanday ta'sir qilishini bilasiz.":
        'Вы сможете менять правила брони и будете знать, как каждое из них влияет на занятость.',
    "Endi har bir libos qaytgandan keyin {KERAK} kun band turadi — sotuvchilar bu kunlarga uni bron qila olmaydi. Shu bo'limdagi qolgan ikki raqam: «Avanssiz bron» — avans to'lanmagan bron necha soatdan keyin o'zi bekor bo'lishi; «Libosni qulflash» — sotuvchi tanlagan libos boshqa sotuvchidan necha daqiqa yashirilishi. Qoida yangi zakazlarga ta'sir qiladi; mavjud bronlar o'zgarmaydi.":
        'Теперь после возврата каждое платье занято ещё {KERAK} дн. — продавцы не смогут забронировать его на эти дни. Две другие цифры этого раздела: «Бронь без аванса» — через сколько часов отменяется бронь без аванса; «Блокировка платья» — на сколько минут платье, выбранное продавцом, скрыто от других продавцов. Правило действует на новые заказы; существующие брони не меняются.',
    'Liboslarning band turishi «Sozlama → Bron va garov» da belgilanadi.':
        'Занятость платьев задаётся в «Настройки → Бронь и залог».',
}
