"""r10.py — ruscha tarjima (apps/akademiya/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    'Boshqa kuni {ism} «{som(TOPSHIRISH)} topshirdim» dedi, siz esa sanaganda {som(KAM)} chiqdi. Nima qilasiz?':
        'В другой день {ism} сказала «сдала {som(TOPSHIRISH)}», а при пересчёте у вас вышло {som(KAM)}. Что сделаете?',
    '«{som(TOPSHIRISH)} qabul qildim» ni bosaman — keyin gaplashamiz':
        'Нажму «Принял(а) {som(TOPSHIRISH)}» — потом поговорим',
    "Bossangiz, {som(TOPSHIRISH)} uchun siz javob berasiz — yetmagan {som(TOPSHIRISH - KAM)} sizning zimmangizga o'tadi.":
        'Если нажмёте, за {som(TOPSHIRISH)} отвечаете вы — недостающие {som(TOPSHIRISH - KAM)} переходят на вас.',
    '«Boshqa summa» ni bosib, sanaganimni — {som(KAM)} ni kiritaman':
        'Нажму «Другая сумма» и введу пересчитанное — {som(KAM)}',
    "To'g'ri: siz faqat sanagan pulingizga javob berasiz. Farq {ism}ning hisobida qoladi va smena yopilishida ko'rinadi.":
        'Верно: вы отвечаете только за пересчитанные деньги. Разница остаётся на счёте {ism} и будет видна при закрытии смены.',
    "Hech narsa bosmayman — o'zi hal bo'lar":
        'Ничего не нажму — само решится',
    "Tasdiqlanmagan topshirish «kutilmoqda» bo'lib osilib turadi — bu pul uchun kim javob berishi noma'lum qoladi. Sanaganingizni «Boshqa summa» bilan kiriting.":
        'Неподтверждённая сдача висит «ожидается» — остаётся неясным, кто отвечает за эти деньги. Введите пересчитанное через «Другая сумма».',
    "Xarajatga cheki yo'q, izohi ham shubhali. «Rad etish» ni bossangiz nima bo'ladi?":
        'У расхода нет чека, и комментарий подозрительный. Что будет, если нажать «Отклонить»?',
    "Pul kassaga o'zi qaytadi":
        'Деньги сами вернутся в кассу',
    "Pul kassadan allaqachon chiqib bo'lgan — tizim uni qaytara olmaydi. Summa xarajatni yozgan xodimning kamomadi bo'ladi.":
        'Деньги уже ушли из кассы — система не может их вернуть. Сумма станет недостачей сотрудника, записавшего расход.',
    'Summa xarajatni yozgan xodimning kamomadi hisoblanadi va unga xabar boradi':
        'Сумма считается недостачей сотрудника, записавшего расход, и ему приходит сообщение',
    "To'g'ri: soxta xarajat bilan kassadagi kamni «yopib» bo'lmaydi. Shuning uchun rad etishdan oldin xodimdan so'rab ko'ring.":
        'Верно: фиктивным расходом недостачу в кассе не «закрыть». Поэтому перед отклонением спросите самого сотрудника.',
    "Xarajat o'chib ketadi, hech narsa o'zgarmaydi":
        'Расход удалится, ничего не изменится',
    "O'chmaydi: rad etilgan xarajat tarixda qoladi va summasi xodimning kamomadi bo'lib yoziladi.":
        'Не удалится: отклонённый расход остаётся в истории, а его сумма записывается недостачей сотрудника.',
    "{h['sotuvchi']}dan ikki narsa qaroringizni kutyapti. 1) U kassadan {som(XARAJAT)} xarajat yozgan: «{IZOH}» — cheki bor, tasdiqlang. 2) U sizga {som(TOPSHIRISH)} naqd topshirdi — sanadingiz, to'g'ri chiqdi: qabul qiling.":
        "Два вопроса от {h['sotuvchi']} ждут вашего решения. 1) Она записала расход из кассы {som(XARAJAT)}: «{IZOH}» — чек есть, подтвердите. 2) Она сдала вам {som(TOPSHIRISH)} наличными — вы пересчитали, всё верно: примите.",
    'Xarajat tasdiqlandi: {som(XARAJAT)} oylik hisobotga kiradi.':
        'Расход подтверждён: {som(XARAJAT)} войдёт в месячный отчёт.',
    'Xarajat rad etilgan — cheki bor edi, tasdiqlash kerak edi. «Qayta boshlash» ni bosing.':
        'Расход отклонён — а чек был, нужно было подтвердить. Нажмите «Начать заново».',
    'Xarajat hali tasdiqlanmagan.':
        'Расход ещё не подтверждён.',
    '{som(TOPSHIRISH)} qabul qilindi — endi bu pulga siz javob berasiz.':
        '{som(TOPSHIRISH)} принято — теперь за эти деньги отвечаете вы.',
    "Boshqa summa qabul qilingan — pul to'g'ri sanalgan edi: {som(TOPSHIRISH)}. «Qayta boshlash» ni bosing.":
        'Принята другая сумма — а деньги были пересчитаны верно: {som(TOPSHIRISH)}. Нажмите «Начать заново».',
    'Topshirilgan pul hali qabul qilinmagan.':
        'Сданные деньги ещё не приняты.',
    "Yuqori paneldagi qo'ng'iroqchani (🔔) bosing: «Qaroringiz kerak» ro'yxatida xarajat turibdi.":
        'Нажмите колокольчик (🔔) на верхней панели: в списке «Нужно ваше решение» стоит расход.',
    'Xarajat qatoridagi «Tasdiqlash» ni bosing.':
        'Нажмите «Подтвердить» в строке расхода.',
    'Menyuda «Kassa» ni oching: tepada «Sizga topshirilgan pul» chiqadi.':
        'Откройте в меню «Касса»: вверху появится «Переданные вам деньги».',
    '«{som(TOPSHIRISH)} qabul qildim» ni bosing.':
        'Нажмите «Принял(а) {som(TOPSHIRISH)}».',
    "Qo'ng'iroqchada son turibdi — sizni qaror kutyapti. Uni bosing.":
        'У колокольчика стоит число — вас ждёт решение. Нажмите его.',
    "«Qaroringiz kerak»: {h['sotuvchi']} kassadan {som(XARAJAT)} xarajat yozgan — moddasi va izohi shu yerda. Cheki bor — «Tasdiqlash» ni bosing.":
        "«Нужно ваше решение»: {h['sotuvchi']} записала расход из кассы {som(XARAJAT)} — статья и комментарий здесь. Чек есть — нажмите «Подтвердить».",
    'Endi pul. Menyudan «Kassa» ni oching.':
        'Теперь деньги. Откройте в меню «Касса».',
    "«Sizga topshirilgan pul»: {h['sotuvchi']} · {som(TOPSHIRISH)}. Pulni sanadingiz — to'g'ri. «{som(TOPSHIRISH)} qabul qildim» ni bosing.":
        "«Переданные вам деньги»: {h['sotuvchi']} · {som(TOPSHIRISH)}. Вы пересчитали — верно. Нажмите «Принял(а) {som(TOPSHIRISH)}».",
    "Pul sanaganingizdan boshqacha chiqsa — «Boshqa summa» ni bosib, o'zingiz sanagan summani kiritasiz. Siz faqat sanagan pulingizga javob berasiz; farq topshirgan xodimning hisobida qoladi.":
        'Если при пересчёте вышло иначе — нажмите «Другая сумма» и введите сумму, которую насчитали сами. Вы отвечаете только за пересчитанные деньги; разница остаётся на счёте сдавшего сотрудника.',
    "Xarajatni «Rad etish» ham mumkin. Unda summa xarajatni yozgan xodimning kamomadi hisoblanadi va unga xabar boradi — shuning uchun avval xodimning o'zidan so'rab ko'ring.":
        'Расход можно и «Отклонить». Тогда сумма считается недостачей сотрудника, записавшего расход, и ему приходит сообщение — поэтому сначала спросите самого сотрудника.',
    "Pul topshirish va xarajat tasdig'i":
        'Сдача денег и подтверждение расхода',
    "Qo'ng'iroqcha → Qaroringiz kerak · Kassa":
        'Колокольчик → Нужно ваше решение · Касса',
    "Kassadan pul ikki yo'l bilan chiqadi: xarajatga yoki sizning qo'lingizga. Ikkalasida ham oxirgi so'z sizniki: xarajatni tasdiqlaysiz, pulni sanab qabul qilasiz. Siz bosmaguningizcha tizim bularni «tugallanmagan» deb turadi.":
        'Деньги уходят из кассы двумя путями: на расход или вам в руки. В обоих последнее слово за вами: расход вы подтверждаете, деньги пересчитываете и принимаете. Пока вы не нажмёте, система считает это «незавершённым».',
    "Xodim yozgan xarajatni ko'rib chiqasiz va sizga topshirilgan pulni sanab qabul qilasiz.":
        'Вы рассмотрите расход, записанный сотрудником, и пересчитаете и примете переданные вам деньги.',
    "Ikkalasi ham yopildi: xarajat oylik hisobotga kirdi, pul esa sotuvchining hisobidan chiqib, sizning zimmangizga o'tdi. Bularni salonga kelmasdan ham qilsa bo'ladi: Telegram botda aynan shu so'rovlar «Tasdiqlash / Rad etish» va «Qabul qildim» tugmalari bilan keladi. Qoida bitta: sanamagan pulni qabul qilmang, chekini ko'rmagan xarajatni tasdiqlamang.":
        'Оба вопроса закрыты: расход вошёл в месячный отчёт, а деньги ушли со счёта продавца и перешли на вас. Это можно делать и не приходя в салон: в Telegram-боте приходят те же запросы с кнопками «Подтвердить / Отклонить» и «Принял(а)». Правило одно: не принимайте непересчитанные деньги и не подтверждайте расход, чек которого не видели.',
    "Qarorlar qo'ng'iroqchada, sizga topshirilgan pul — «Kassa» sahifasining tepasida.":
        'Решения — в колокольчике, переданные вам деньги — вверху страницы «Касса».',
}
