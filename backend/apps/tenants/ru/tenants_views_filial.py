"""tenants/views_filial.py — ruscha tarjima (apps/tenants/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    'Filial topilmadi.':
        'Филиал не найден.',
    "Tarif bo'yicha {salon.tarif.filial_limit} tadan ortiq filial ochib bo'lmaydi.":
        'По тарифу нельзя открыть больше {salon.tarif.filial_limit} филиалов.',
    'Bunday nomli filial bor.':
        'Филиал с таким названием уже есть.',
    "Bu qurilma ro'yxatda yo'q — filialni Sozlama → Qurilmalar orqali biriktiring.":
        'Этого устройства нет в списке — привяжите филиал через Настройки → Устройства.',
    "«{f.nomi}» kassasida smena ochiq. Avval smenani yoping, keyin filialni o'chiring.":
        '«{f.nomi}»: в кассе открыта смена. Сначала закройте смену, потом отключайте филиал.',
    "«{f.nomi}» kassasida pul qolgan. Avval pulni oling (Kassa → Pul olish), keyin filialni o'chiring.":
        '«{f.nomi}»: в кассе остались деньги. Сначала заберите их (Касса → Забрать деньги), потом отключайте филиал.',
}
