"""finance/statistika.py — ruscha tarjima (apps/tenants/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "«Berilgan» va «Ijara narxi bo'yicha» — shu davr: to'liq to'langan zakazlardagi libos ijara narxi (chegirma va ustamasiz). «Qoplash (jami)» — butun vaqtdagi ijara narxi / tannarx.":
        '«Выдачи» и «По цене аренды» — за этот период: цена аренды платьев в полностью оплаченных заказах (без скидок и наценок). «Окупаемость (всего)» — цена аренды за всё время / себестоимость.',
    "To'liq to'langan zakazlar; summa libos ijara narxi bo'yicha, oldingi davrdan bekor qilingani ayirilgan. Ikki kategoriyadan libosi bor zakaz ikkala qatorda sanaladi, «Jami»da — bitta.":
        'Полностью оплаченные заказы; сумма по цене аренды платья, за вычетом отменённых из прошлого периода. Заказ с платьями двух категорий считается в обеих строках, в «Итого» — один раз.',
    "«Yangi zakazlar» — birinchi to'lovi (avansi) shu davrda olingan zakazlar, Dashboard bilan bir xil.":
        '«Новые заказы» — заказы, первый платёж (аванс) по которым получен в этом периоде, так же, как на Dashboard.',
    'Salonda {len(salonda)} ta':
        'В салоне: {len(salonda)}',
    "{kun} kundan beri berilmagan va hali o'zini oqlamagan (tushumi tannarxidan kam) liboslar.":
        'Платья, которые не выдавались {kun} дн. и ещё не окупились (выручка меньше себестоимости).',
    '{len(qatorlar)} ta':
        '{len(qatorlar)} шт.',
    "Kassaga qo'shildi":
        'Внесено в кассу',
    '{i.xodim.ism} topshirishda {i.farq:+,}':
        '{i.xodim.ism} при сдаче {i.farq:+,}',
    'seyf: oldingi smena {seyfda:,} qoldirgan, {s.ochgan.ism} ochishda {s.boshlangich_qoldiq:,} sanadi':
        'сейф: прошлая смена оставила {seyfda:,}, {s.ochgan.ism} при открытии насчитал(а) {s.boshlangich_qoldiq:,}',
    'ochuvchi izohi: {s.ochish_izohi}':
        'примечание открывшего: {s.ochish_izohi}',
    "o'zi yopilgan, pul sanalmagan":
        'закрылась сама, деньги не пересчитаны',
    'Davr: {kunlar} kun. Band kunlarga tozalash (bufer) kunlari ham kiradi.':
        'Период: {kunlar} дн. В занятые дни входят и дни чистки (буфер).',
    'Olib tashlandi':
        'Убрана',
    'kamomad {kamomad[x.id]} marta':
        'недостача: {kamomad[x.id]} раз',
    'xarajati rad etildi {rad[x.id][0]} marta':
        'расход отклонён: {rad[x.id][0]} раз',
    "o'tkazma kelmadi {kelmadi[x.id]} marta":
        'перевод не пришёл: {kelmadi[x.id]} раз',
    'pul topshirishda kelishmovchilik {kelishmovchilik[x.id]} marta':
        'расхождение при сдаче денег: {kelishmovchilik[x.id]} раз',
    'smena ochishda seyfda farq {seyf_soni[x.id]} marta':
        'разница в сейфе при открытии смены: {seyf_soni[x.id]} раз',
}
