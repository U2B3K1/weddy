"""finance/avtomatik.py — ruscha tarjima (apps/tenants/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    ' va yana {len(eskilar) - 12} ta':
        ' и ещё {len(eskilar) - 12}',
    "📅 Yopilmagan eski oylar: {nomlar}{boshqa}.\n{kun:%d.%m.%Y} kuni oxirida ular o'zi yopiladi va raqamlari boshqa o'zgarmaydi.\nXato bo'lsa, shu kungacha tuzating.":
        '📅 Незакрытые прошлые месяцы: {nomlar}{boshqa}.\nВ конце дня {kun:%d.%m.%Y} они закроются сами, и их цифры больше не изменятся.\nЕсли есть ошибки, исправьте их до этого дня.',
    "📅 {OYLAR[otgan[1] - 1]} tugadi. Sof foyda: {som(h['sof_foyda'])}.":
        "📅 Месяц завершён: {OYLAR[otgan[1] - 1]}. Чистая прибыль: {som(h['sof_foyda'])}.",
    "{oxirgi_kun(soz, *otgan):%d.%m.%Y} kuni oxirida oy o'zi yopiladi va raqamlari boshqa o'zgarmaydi.":
        'В конце дня {oxirgi_kun(soz, *otgan):%d.%m.%Y} месяц закроется сам, и его цифры больше не изменятся.',
    "{h['tasdiqlanmagan_xarajatlar']} ta xarajat tasdiqlanmagan: oy yopilgach tasdiqlansa, yangi oyga yoziladi.":
        "Неподтверждённых расходов: {h['tasdiqlanmagan_xarajatlar']}. Если подтвердить их после закрытия, они попадут в новый месяц.",
    "{h['tannarxsiz_liboslar']} ta libosning tannarxi kiritilmagan.":
        "Платьев без себестоимости: {h['tannarxsiz_liboslar']}.",
    "Xato bo'lsa, shu kungacha tuzating: Hisobotlar → Oylik foyda.":
        'Если есть ошибки, исправьте их до этого дня: Отчёты → Прибыль за месяц.',
    "{OYLAR[m - 1]} {kun:%d.%m.%Y} kuni oxirida o'zi yopiladi — raqamlarini tekshiring":
        'В конце дня {kun:%d.%m.%Y} закроется месяц: {OYLAR[m - 1]}. Проверьте его цифры',
    "{len(oylar)} ta o'tgan oy {kun:%d.%m.%Y} kuni oxirida o'zi yopiladi — raqamlarini tekshiring":
        'Прошлых месяцев закроется в конце дня {kun:%d.%m.%Y}: {len(oylar)}. Проверьте их цифры',
}
