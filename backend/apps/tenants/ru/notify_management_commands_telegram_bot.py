"""notify/management/commands/telegram_bot.py — ruscha tarjima (apps/tenants/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    "💬 Qo'llab-quvvatlash yozish rejimi tugadi.":
        '💬 Режим написания в поддержку завершён.',
    "Bekor qilinadigan narsa yo'q.":
        'Отменять нечего.',
    "💬 Qo'llab-quvvatlash yozish rejimi 30 daqiqa jimlikdan keyin tugadi — bu xabar yuborilmadi. Yana yozish uchun: /yordam.":
        '💬 Режим написания в поддержку завершился после 30 минут тишины — это сообщение не отправлено. Чтобы написать снова: /yordam.',
    "Ovozli xabar va boshqa fayllarni qo'llab-quvvatlashga yuborish uchun avval /yordam ni bosing.":
        'Чтобы отправить голосовое сообщение или другой файл в поддержку, сначала нажмите /yordam.',
    "Libosa boti. Ulash uchun ilovada «Telegramni ulash» tugmasini bosing.\nSavol yoki muammo bo'lsa — /yordam (qo'llab-quvvatlash).":
        'Бот Libosa. Чтобы подключиться, нажмите в приложении «Подключить Telegram».\nЕсли есть вопрос или проблема — /yordam (поддержка).',
}
