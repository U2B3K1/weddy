"""p6.py — ruscha tarjima (apps/akademiya/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    'Ish kuni tugadi. Ertalab seyfda {som(BOSHLANGICH)} bor edi, kun davomida {som(AVANS)} avans oldingiz. Kassadagi naqdni sanadingiz: {som(KASSADA)}. Smenani yoping — pul seyfda qoladi.':
        'Рабочий день окончен. Утром в сейфе было {som(BOSHLANGICH)}, за день вы взяли аванс {som(AVANS)}. Вы пересчитали наличные в кассе: {som(KASSADA)}. Закройте смену — деньги остаются в сейфе.',
    'Smena hali yopilmagan.':
        'Смена ещё не закрыта.',
    "Sanalgan naqd to'g'ri kiritilgan.":
        'Пересчитанные наличные введены верно.',
    'Sanalgan naqd {som(s.fakt_qoldiq or 0)} deb kiritilgan, kassada esa {som(KASSADA)} bor edi.':
        'Пересчитанные наличные введены как {som(s.fakt_qoldiq or 0)}, а в кассе было {som(KASSADA)}.',
    "Farq yo'q: tizimdagi va sanalgan pul bir xil.":
        'Расхождения нет: деньги в системе и пересчитанные совпадают.',
    "Smena {som(s.farq or 0)} farq bilan yopildi — buni rahbar ko'radi va sababini so'raydi.":
        'Смена закрыта с расхождением {som(s.farq or 0)} — руководитель это увидит и спросит причину.',
    'Smena qatoridagi «Smenani yopish» ni bosing.':
        'Нажмите «Закрыть смену» в строке смены.',
    "Klaviaturadan sanalgan naqdni tering: {som(KASSADA)[:-5]}. «Farq yo'q» chiqishi kerak.":
        'Наберите на клавиатуре пересчитанные наличные: {som(KASSADA)[:-5]}. Должно появиться «Расхождения нет».',
    '«Pul qayerda qoladi?» — «Seyfda — ertangi smenaga» tanlangan holda qoladi.':
        'В «Где остаются деньги?» оставьте выбранным «В сейфе — для завтрашней смены».',
    "«Smenani yopish» ni bosing va so'rovni tasdiqlang.":
        'Нажмите «Закрыть смену» и подтвердите запрос.',
    'Telefonda smena «Smena hisoboti» sahifasida yopiladi. Avval yoritilgan «Smena hisoboti» ni bosing.':
        'На телефоне смену закрывают на странице «Отчёт смены». Сначала нажмите подсвеченный «Отчёт смены».',
    "Sanalgan naqdni kiriting: klaviaturadan {summa} tering. Tizim farqni o'zi ko'rsatadi.":
        'Введите пересчитанные наличные: наберите на клавиатуре {summa}. Система сама покажет расхождение.',
    "«Farq yo'q» chiqdi. Pul seyfda qoladi. «Smenani yopish» ni bosing.":
        'Появилось «Расхождения нет». Деньги остаются в сейфе. Нажмите «Закрыть смену».',
    "Yopilgan smenani o'zgartirib bo'lmaydi. Tasdiqlang: «Smenani yopish».":
        'Закрытую смену изменить нельзя. Подтвердите: «Закрыть смену».',
    'Kassa → Smenani yopish':
        'Касса → Закрыть смену',
    "Salon yopilyapti. Ketishdan oldin kassadagi naqdni sanaymiz va tizimdagi summa bilan solishtiramiz. Bir so'm ham farq qilmasligi kerak.":
        'Салон закрывается. Перед уходом пересчитаем наличные в кассе и сверим с суммой в системе. Расхождения не должно быть ни на сум.',
    'Kun oxirida naqdni sanab, smenani farqsiz yopa olasiz.':
        'Вы сможете в конце дня пересчитать наличные и закрыть смену без расхождения.',
    "Smena farqsiz yopildi: sanalgan pul tizimdagiga teng. Agar farq chiqsa, tizim sababini yozishni so'raydi va rahbar buni ko'radi — shuning uchun har to'lov o'sha zahoti va to'g'ri usul bilan yoziladi. Ertaga smenani ochgan xodim seyfdagi shu pulni sanab qabul qiladi.":
        'Смена закрыта без расхождения: пересчитанные деньги равны деньгам в системе. Если расхождение есть, система попросит указать причину, и руководитель это увидит — поэтому каждую оплату записывают сразу и правильным способом. Завтра сотрудник, открывающий смену, пересчитает эти деньги в сейфе и примет их.',
    "Smena «Kassa» bo'limida yopiladi. Tizim kassada qancha bo'lishi kerakligini biladi — siz faqat sanalganini kiritasiz.":
        'Смену закрывают в разделе «Касса». Система знает, сколько должно быть в кассе, — вы вводите только пересчитанное.',
}
