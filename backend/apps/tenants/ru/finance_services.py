"""finance/services.py — ruscha tarjima (apps/tenants/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "Bu oy yopilgan va o'zgarmaydi. Xatoni Hisobotlar → Oylik foyda → «Tuzatish» orqali yozing.":
        'Этот месяц закрыт и не меняется. Запишите ошибку через Отчёты → Прибыль за месяц → «Исправить».',
    "Xarajat moddasi noto'g'ri.":
        'Неверная статья расхода.',
    "Xarajat sanasi kelajakda bo'lishi mumkin emas.":
        'Дата расхода не может быть в будущем.',
    "Xarajat sanasi bir yildan eski bo'lishi mumkin emas.":
        'Дата расхода не может быть старше одного года.',
    'Bu oy yopilgan: xarajatni bugungi sana bilan yozing.':
        'Этот месяц закрыт: запишите расход сегодняшней датой.',
    'Xarajatni faqat rahbar tasdiqlaydi.':
        'Расход подтверждает только руководитель.',
    'Qaror allaqachon qabul qilingan.':
        'Решение уже принято.',
    "Kassadan to'langan xarajat summasini o'zgartirib bo'lmaydi.":
        'Сумму расхода, оплаченного из кассы, изменить нельзя.',
    '(asl sanasi {eski:%d.%m.%Y})':
        '(исходная дата {eski:%d.%m.%Y})',
    'xarajat #{xarajat.id}':
        'расход #{xarajat.id}',
    'Kassadan yozgan xarajatingiz ({xarajat.sana:%d.%m}, {som(xarajat.summa)}) rahbar tomonidan rad etildi — bu summa sizning kamomadingiz sifatida hisoblanadi.':
        'Ваш расход из кассы ({xarajat.sana:%d.%m}, {som(xarajat.summa)}) отклонён руководителем — эта сумма считается вашей недостачей.',
    "Bank komissiyasi bank solishtiruvi orqali o'zgartiriladi.":
        'Банковская комиссия меняется через банковскую сверку.',
    'Xarajatni faqat rahbar tuzatadi.':
        'Расход исправляет только руководитель.',
    'Rad etilgan xarajat tuzatilmaydi.':
        'Отклонённый расход не исправляется.',
    "Kassadan to'langan xarajatning summasi va sanasini o'zgartirib bo'lmaydi.":
        'Сумму и дату расхода, оплаченного из кассы, изменить нельзя.',
    "Yangi sana yopilgan oyga to'g'ri keladi.":
        'Новая дата попадает в закрытый месяц.',
    'Xarajatni faqat rahbar bekor qiladi.':
        'Расход отменяет только руководитель.',
    'Xarajat allaqachon bekor qilingan.':
        'Расход уже отменён.',
    "Kassadan to'langan xarajat bekor qilinmaydi: pul kassadan chiqqan.":
        'Расход, оплаченный из кассы, не отменяется: деньги уже вышли из кассы.',
    "Tugamagan oyni yopib bo'lmaydi.":
        'Незавершённый месяц закрыть нельзя.',
    "sof foyda {hisobot['sof_foyda']}":
        "чистая прибыль {hisobot['sof_foyda']}",
    'Tuzatishni faqat rahbar kiritadi.':
        'Корректировку вносит только руководитель.',
    "Bu oy hali yopilmagan: xatoni o'sha yozuvning o'zida tuzating.":
        'Этот месяц ещё не закрыт: исправьте ошибку в самой записи.',
    'Bank solishtiruvini faqat rahbar kiritadi.':
        'Банковскую сверку вносит только руководитель.',
    "Komissiya manfiy bo'lishi mumkin emas.":
        'Комиссия не может быть отрицательной.',
    'Kelgusi oy uchun bank solishtiruvi kiritilmaydi.':
        'Банковскую сверку за будущий месяц вносить нельзя.',
    'Bir yildan eski oy uchun bank solishtiruvi kiritilmaydi.':
        'Банковскую сверку за месяц старше одного года вносить нельзя.',
    'xarajat #{eski.id}':
        'расход #{eski.id}',
    'komissiya 0':
        'комиссия 0',
    'Bank komissiyasi ({usul}), {yil}-{oy:02d}':
        'Банковская комиссия ({usul}), {yil}-{oy:02d}',
    "ko'chirma {kochirma_summa}, komissiya {komissiya}":
        'выписка {kochirma_summa}, комиссия {komissiya}',
    'Bu oy yopilgan: avval oyni oching.':
        'Этот месяц закрыт: сначала откройте месяц.',
    "Bu oy yopilgan: uni faqat rahbar o'zgartira oladi.":
        'Этот месяц закрыт: изменить его может только руководитель.',
    'Oyni faqat rahbar yopadi.':
        'Месяц закрывает только руководитель.',
    'Bu oy allaqachon yopilgan.':
        'Этот месяц уже закрыт.',
    "{hisobot['tannarxsiz_liboslar']} ta libosning tannarxi kiritilmagan: barcha tannarxlar kiritilmaguncha oyni yopib bo'lmaydi.":
        "У {hisobot['tannarxsiz_liboslar']} платьев не указана себестоимость: пока не указаны все себестоимости, месяц закрыть нельзя.",
    "{hisobot['tasdiqlanmagan_xarajatlar']} ta xarajat tasdiq kutmoqda: avval ularni tasdiqlang yoki rad eting.":
        "{hisobot['tasdiqlanmagan_xarajatlar']} расходов ожидают подтверждения: сначала подтвердите или отклоните их.",
    'Oyni faqat rahbar qayta ochadi.':
        'Месяц заново открывает только руководитель.',
    'Bu oy yopilmagan.':
        'Этот месяц не закрыт.',
    "🧾 {x.kiritgan.ism if x.kiritgan_id else 'Xodim'} xarajat kiritdi: {modda_nomlari(x.salon).get(x.modda, x.modda)} — {summa} · «{x.izoh}».":
        "🧾 {x.kiritgan.ism if x.kiritgan_id else 'Xodim'} внес(ла) расход: {modda_nomlari(x.salon).get(x.modda, x.modda)} — {summa} · «{x.izoh}».",
    "🧾 {x.kiritgan.ism if x.kiritgan_id else 'Xodim'} xarajat kiritdi: {modda_nomlari(x.salon).get(x.modda, x.modda)} — {summa}.":
        "🧾 {x.kiritgan.ism if x.kiritgan_id else 'Xodim'} внес(ла) расход: {modda_nomlari(x.salon).get(x.modda, x.modda)} — {summa}.",
    '{som(x.summa)} (kassadan)':
        '{som(x.summa)} (из кассы)',
    "Kassadan to'langan xarajat bugungi sana bilan yoziladi.":
        'Расход, оплаченный из кассы, записывается сегодняшней датой.',
}
