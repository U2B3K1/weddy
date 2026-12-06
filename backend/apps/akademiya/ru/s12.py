"""s12.py — ruscha tarjima (apps/akademiya/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "Rahbar sanoq boshladi va sizdan yordam so'radi. Javonda ikkita libosni topdingiz: yorlig'ida {A[0]} ({A[1]}) va {B[0]} ({B[1]}). Ikkalasini sanoqda «topildi» deb belgilang: birinchisini artikulini terib, ikkinchisini ro'yxatdan.":
        'Руководитель начал инвентаризацию и попросил вас помочь. На вешалке вы нашли два платья: на бирках {A[0]} ({A[1]}) и {B[0]} ({B[1]}). Отметьте оба в инвентаризации как «найдено»: первое — набрав артикул, второе — из списка.',
    '{A[0]} {A[1]} belgilandi.':
        '{A[0]} {A[1]} отмечено.',
    '{A[0]} {A[1]} hali belgilanmagan.':
        '{A[0]} {A[1]} ещё не отмечено.',
    '{B[0]} {B[1]} belgilandi.':
        '{B[0]} {B[1]} отмечено.',
    '{B[0]} {B[1]} hali belgilanmagan.':
        '{B[0]} {B[1]} ещё не отмечено.',
    "Faqat ko'rgan liboslaringiz belgilandi.":
        'Отмечены только платья, которые вы видели.',
    "Javonda ko'rmagan libosingiz ham «topildi» deb belgilangan. Sanoqda faqat qo'lingiz bilan ushlab ko'rganingiz belgilanadi — ro'yxatdagi «Bekor» bilan qaytaring.":
        'Платье, которого вы не видели на вешалке, тоже отмечено как «найдено». В инвентаризации отмечают только то, что держали в руках, — верните кнопкой «Отменить» в списке.',
    "Menyuda «Liboslar» ni oching va «Sanoq» bo'limiga o'ting.":
        'Откройте в меню «Платья» и перейдите в раздел «Инвентаризация».',
    '«Belgilash» maydoniga {A[0]} deb yozing va «Topildi» ni bosing.':
        'Напишите в поле «Отметка» {A[0]} и нажмите «Найдено».',
    "O'ngdagi «Hali topilmaganlar» ro'yxatida {B[0]} qatoridagi «Topildi» ni bosing.":
        'В списке справа «Ещё не найденные» нажмите «Найдено» в строке {B[0]}.',
    "Birinchi libosning yorlig'idagi raqamni tering: {A[0]}. (Skaner bo'lsa — skanerlash kifoya.)":
        'Наберите номер с бирки первого платья: {A[0]}. (Если есть сканер — достаточно отсканировать.)',
    '«Topildi» ni bosing.':
        'Нажмите «Найдено».',
    "Ikkinchisini ro'yxatdan belgilaymiz: «Hali topilmaganlar» da {B[0]} · {B[1]} qatoridagi «Topildi» ni bosing.":
        'Второе отметим из списка: в «Ещё не найденные» нажмите «Найдено» в строке {B[0]} · {B[1]}.',
    'Sanoqda qatnashish':
        'Участие в инвентаризации',
    'Liboslar → Sanoq':
        'Платья → Инвентаризация',
    'Vaqti-vaqti bilan salon javondagi liboslarni sanaydi: tizimda «salonda» deb turgan har bir libos haqiqatan ham joyidami? Sanoqni rahbar boshlaydi, belgilashda esa hamma yordam beradi — bir necha kishi birga sanasa, tez tugaydi.':
        'Время от времени салон пересчитывает платья на вешалках: каждое ли платье, которое в системе числится «в салоне», действительно на месте? Инвентаризацию начинает руководитель, а отмечать помогают все — если считать вместе, закончите быстро.',
    "Sanoq paytida javondagi libosni artikul bo'yicha yoki ro'yxatdan to'g'ri belgilaysiz.":
        'Во время инвентаризации вы правильно отметите платье с вешалки — по артикулу или из списка.',
    "Ikkala libos belgilandi — kim va qachon belgilagani ham yozildi. Qoida bitta: faqat ko'zingiz bilan ko'rgan buyumni belgilaysiz. Topilmagan libosni «bor bo'lsa kerak» deb belgilash — sanoqning butun ma'nosini yo'q qiladi. Sanoqni rahbar yakunlaydi: belgilanmay qolgan liboslar «yo'q» deb chiqadi va u sababini aniqlaydi.":
        'Оба платья отмечены — записано и кто, и когда отметил. Правило одно: отмечаете только вещь, которую видели своими глазами. Отметить ненайденное платье «наверное, есть» — значит лишить инвентаризацию смысла. Завершает инвентаризацию руководитель: неотмеченные платья выйдут как «нет», и он выяснит причину.',
    "Sanoq «Liboslar» bo'limining ichida. Libosni yorlig'idagi artikul bilan topasiz.":
        'Инвентаризация — внутри раздела «Платья». Платье находите по артикулу на бирке.',
}
