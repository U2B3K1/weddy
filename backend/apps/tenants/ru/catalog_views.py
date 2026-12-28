"""catalog/views.py — ruscha tarjima (apps/tenants/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "Belgilangan liboslarda boshqa filialning {n} ta kelgusi zakazi bor — ular o'sha filialda qoladi. Zakazlar yopilgandan keyin ko'chiring yoki ularni belgidan olib tashlang.":
        'В отмеченных платьях {n} будущих заказа(ов) другого филиала — они остаются в том филиале. Переместите после закрытия заказов или снимите с них отметку.',
    "Bu libosda boshqa filialning {n} ta kelgusi zakazi bor — libos o'sha filialda qoladi. Zakazlar yopilgandan keyin ko'chiring.":
        'У этого платья {n} будущих заказа(ов) другого филиала — платье остаётся в том филиале. Переместите после закрытия заказов.',
    "Bu donada boshqa filialning {n} ta kelgusi zakazi bor — dona o'sha filialda qoladi. Zakazlar yopilgandan keyin ko'chiring.":
        'У этой единицы {n} будущих заказа(ов) другого филиала — она остаётся в том филиале. Переместите после закрытия заказов.',
    'Libos topilmadi.':
        'Платье не найдено.',
    'Ijara narxini kiriting.':
        'Введите цену проката.',
    "Tannarxni kiriting — libos qanchaga olingan. Busiz foyda noto'g'ri hisoblanadi.":
        'Введите себестоимость — за сколько куплено платье. Без неё прибыль считается неверно.',
    "Tannarxdan ko'p bo'lishi mumkin emas.":
        'Не может быть больше себестоимости.',
    "Liboslar qaysi filialga qo'shilsin? Filialni tanlang.":
        'В какой филиал добавить платья? Выберите филиал.',
    'Bunday kategoriya bor.':
        'Такая категория уже есть.',
    'kategoriya {k.nomi}':
        'категория {k.nomi}',
    "Kategoriyada {soni} ta mahsulot bor (arxivdagilar ham hisobda) — o'chirib bo'lmaydi.":
        'В категории {soni} товаров (с учётом архивных) — удалить нельзя.',
    "Kategoriya promokod chegarasida: {kodlar} — o'chirilsa, kod (arxivdan qayta yoqilganda ham) hamma liboslarga amal qilardi. Kategoriyani o'chirmay qoldiring yoki uni bo'sh qoldirib boshqa nom bering.":
        'Категория ограничивает промокод: {kodlar} — если её удалить, код (в том числе после включения из архива) '
        'будет действовать на все платья. Оставьте категорию или переименуйте её, оставив пустой.',
    "Siz hech qaysi filialga biriktirilmagansiz — sanoqni rahbar boshlaydi.":
        'Вы не привязаны ни к одному филиалу — инвентаризацию начинает руководитель.',
    "Ochiq sanoq yo'q.":
        'Нет открытой инвентаризации.',
    'Artikul yoki yorliqni kiriting.':
        'Введите артикул или ярлык.',
    'Aksessuar donasi topilmadi.':
        'Единица аксессуара не найдена.',
    'Rasm faylini yuboring.':
        'Отправьте файл фото.',
    'Rasm topilmadi.':
        'Фото не найдено.',
    "Rasmni faqat rahbar yoki yuklagan xodim o'chiradi.":
        'Фото удаляет только руководитель или сотрудник, который его загрузил.',
    "Ta'mir yozuvi topilmadi.":
        'Запись о ремонте не найдена.',
    "{a}: ijara narxi son bo'lsin.":
        '{a}: цена аренды должна быть числом.',
    "{a}: tannarx son bo'lsin.":
        '{a}: себестоимость должна быть числом.',
    "{a}: ijara narxi manfiy bo'lmasin.":
        '{a}: цена аренды не может быть отрицательной.',
    "{a}: tannarx manfiy bo'lmasin.":
        '{a}: себестоимость не может быть отрицательной.',
    "Manfiy bo'lmasin.":
        'Не может быть отрицательным.',
    "Bu holatga o'tkazib bo'lmaydi.":
        'В этот статус перевести нельзя.',
    "Xaridda libos yo'q.":
        'В закупке нет платьев.',
    "{a}: o'lcham 20 belgidan oshmasin.":
        '{a}: размер — не более 20 символов.',
    "{a}: rang 50 belgidan oshmasin.":
        '{a}: цвет — не более 50 символов.',
}
