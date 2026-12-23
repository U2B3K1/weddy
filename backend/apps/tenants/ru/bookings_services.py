"""bookings/services.py — ruscha tarjima (apps/tenants/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "Qaytarish sanasi olib ketishdan oldin bo'lishi mumkin emas.":
        'Дата возврата не может быть раньше даты выдачи.',
    "Libos mavjud emas yoki bron qilib bo'lmaydi.":
        'Платье недоступно или его нельзя забронировать.',
    'Hozir boshqa sotuvchi rasmiylashtiryapti.':
        'Сейчас его оформляет другой продавец.',
    "«{libos.nomi}» hali mijozdan qaytmagan (zakaz #{kech.raqam}, qaytarish {kech.qaytarish:%d.%m.%Y} edi) — bu sanalarga berib bo'lmaydi.":
        '«{libos.nomi}» ещё не вернулось от клиента (заказ #{kech.raqam}, возврат был {kech.qaytarish:%d.%m.%Y}) — на эти даты выдать нельзя.',
    "Libos shu sanalarga band bo'lib qoldi.":
        'Платье только что заняли на эти даты.',
    'Libos shu sanalarga band.':
        'Платье занято на эти даты.',
    'Aksessuar mavjud emas.':
        'Аксессуар недоступен.',
    "Aksessuar soni kamida 1 bo'lishi kerak.":
        'Количество аксессуаров должно быть не меньше 1.',
    "«{aksessuar.nomi}» aksessuaridan {soni} dona bo'sh emas.":
        'Аксессуара «{aksessuar.nomi}» нет свободных {soni} шт.',
    "«{aksessuar.nomi}» aksessuarining «{zakaz.filial.nomi}» filialida {soni} ta bo'sh donasi yo'q.":
        'В филиале «{zakaz.filial.nomi}» нет {soni} свободных шт. аксессуара «{aksessuar.nomi}».',
}
