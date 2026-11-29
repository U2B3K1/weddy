from django.db import migrations

# Botning pastki menyusi olib tashlandi (egasi, 2026-11-29: «Olib tashla. Hammasidan») — bo'limlar bot chatidagi «Libosa»
# tugmasida (Telegram ichidagi ilova). «⚙️ Sozlamalar», «💰 Kassa», «💬 Yordam» tugmalarini tilga olgan maqolalar
# yangilanadi. Ega o'zi tahrir qilgan maqolaga (matni boshqacha) tegilmaydi.
BUTUN = [
    [
        "Eslatmalar qachon keladi, vaqtini qanday o'zgartiraman?",
        "«⚙️ Sozlamalar» → «⏰ Eslatma vaqti»: 08:00, 09:00, 10:00 yoki 12:00 ni tanlang. Shu yerda primerkadan 1 soat oldin eslatishni ham yoqish mumkin.",
        "Eslatmalar qachon keladi, vaqtini qanday o'zgartiraman?",
        "Bot chatidagi «Libosa» tugmasi → «Sozlamalar» → «Eslatma vaqti»: 08:00, 09:00, 10:00 yoki 12:00 ni tanlang. Shu yerda primerkadan 1 soat oldin eslatishni ham yoqish mumkin."
    ],
    [
        "Ba'zi xabarlar menga kelmasin, qanday o'chiraman?",
        "«⚙️ Sozlamalar» → «🔔 Bildirishnoma turlari» — keraksiz turini bosib o'chiring. Yangi zakaz, qaror va pul bilan bog'liq xabarlar doim keladi.",
        "Ba'zi xabarlar menga kelmasin, qanday o'chiraman?",
        "Bot chatidagi «Libosa» tugmasi → «Sozlamalar» → «Qaysi xabarlar kelsin» — keraksiz turini o'chiring. Yangi zakaz, qaror va pul bilan bog'liq xabarlar doim keladi."
    ],
    [
        "Xabar mazmuni telefon ekranida ko'rinmasin",
        "«⚙️ Sozlamalar» → «🙈 Maxfiylik» → «Yashirin». Shunda chatda faqat «yangi xabar» chiqadi, mazmuni «👁 Ko'rsatish» bosilganda ochiladi.",
        "Xabar mazmuni telefon ekranida ko'rinmasin",
        "Bot chatidagi «Libosa» tugmasi → «Sozlamalar» → «Maxfiylik» → «Yashirin». Shunda chatda faqat «yangi xabar» chiqadi, mazmuni «👁 Ko'rsatish» bosilganda ochiladi."
    ],
    [
        "Obunani qanday to'layman?",
        "Botda «⚙️ Sozlamalar» → «💳 To'lov» (yoki «Libosa» ilovasi → To'lov) bo'limidagi kartaga to'lang, keyin «🧾 Chek yuborish» tugmasi bilan chek rasmini yuboring. Platforma egasi tekshirgach obuna uzaytiriladi va sizga «🧾 To'lov cheki» xabari keladi.",
        "Obunani qanday to'layman?",
        "Bot chatidagi «Libosa» tugmasi → «To'lov» bo'limidagi kartaga to'lang, keyin «Chek yuborish» ni bosib, chatda chek rasmini yuboring. Platforma egasi tekshirgach obuna uzaytiriladi va sizga «🧾 To'lov cheki» xabari keladi."
    ],
    [
        "Qo'llab-quvvatlashga qanday yozaman?",
        "Botda «💬 Yordam» tugmasini bosing (yoki «Libosa» ilovasi → Yordam) va savolingizni yozing — matn, skrinshot yoki ovozli xabar. Javob shu chatga keladi. Tugatish: /bekor.",
        "Qo'llab-quvvatlashga qanday yozaman?",
        "Bot chatidagi «Libosa» tugmasi → «Yordam» → «Savol yozish» ni bosing va chatda savolingizni yuboring — matn, skrinshot yoki ovozli xabar. Javob shu chatga keladi. Tugatish: /bekor."
    ],
    [
        "Botda nimalar bor? Rahbar menyusi",
        "Rahbar menyusi: «💰 Kassa» — ochiq smenadagi naqd, bugungi naqd tushum, naqdsiz to'lovlar va xarajat. «⚙️ Sozlamalar» — bildirishnoma turlari, eslatma vaqti, maxfiylik va to'lov. «💬 Yordam» — qo'llab-quvvatlashga savol yozish. Kunlik hisobot belgilangan vaqtda o'zi keladi. Qaror so'rovlari (chegirma, xarajat, o'tkazma) kelgan paytda o'z tugmasi bilan chiqadi; qaror ilovada ham, botda ham qabul qilinadi — qaysi birida birinchi bossangiz, o'sha hisoblanadi. Bot zakaz va liboslarni qidirmaydi: savol yozsangiz, nimani ilovaning qayeridan ko'rishni tushuntiradi.",
        "Botda nimalar bor?",
        "Botda menyu yo'q — u xabarchi. Kunlik hisobot va eslatmalar belgilangan vaqtda o'zi keladi. Qaror so'rovlari (chegirma, xarajat, o'tkazma) kelgan paytda o'z tugmasi bilan chiqadi; qaror ilovada ham, botda ham qabul qilinadi — qaysi birida birinchi bossangiz, o'sha hisoblanadi. Sozlamalar (qaysi xabarlar kelsin, eslatma vaqti, maxfiylik), to'lov va yordam — bot chatidagi «Libosa» tugmasida; rahbar u yerda kun raqamlarini ham ko'radi («Bugun»). Bot zakaz va liboslarni qidirmaydi: savol yozsangiz, nimani ilovaning qayeridan ko'rishni tushuntiradi."
    ],
    [
        "Vaziyat: obuna uchun to'ladim, lekin salon hali «faqat ko'rish» rejimida",
        "Qayta to'lamang. To'lov o'zi aniqlanmaydi — u chek orqali bildiriladi va platforma egasi tasdiqlagach obuna uzayadi. Rahbar botda: «⚙️ Sozlamalar» → «💳 To'lov» → «🧾 Chek yuborish» → chek rasmi yoki PDF ni shu xabarga javob qilib yuboradi. Chek yuborilgan bo'lsa, o'sha «💳 To'lov» xabarida «⏳ To'lovingiz tekshirilmoqda — platforma egasi tasdiqlagach xabar keladi» deb turadi. Chekni faqat salon rahbari yubora oladi; kuniga 5 tagacha chek qabul qilinadi.",
        "Vaziyat: obuna uchun to'ladim, lekin salon hali «faqat ko'rish» rejimida",
        "Qayta to'lamang. To'lov o'zi aniqlanmaydi — u chek orqali bildiriladi va platforma egasi tasdiqlagach obuna uzayadi. Rahbar bot chatidagi «Libosa» tugmasi → «To'lov» → «Chek yuborish» ni bosadi va chatda bot so'ragan xabarga chek rasmi yoki PDF ni javob qilib yuboradi. Chek yuborilgan bo'lsa, «To'lov» bo'limida «To'lovingiz tekshirilmoqda — tasdiqlangach xabar keladi» deb turadi. Chekni faqat salon rahbari yubora oladi; kuniga 5 tagacha chek qabul qilinadi."
    ]
]
BOLAK = [
    [
        "Obuna tugasa nima bo'ladi?",
        "Muddat, tarif va to'lov ma'lumoti — botdagi «⚙️ Sozlamalar» → «💳 To'lov».",
        "Muddat, tarif va to'lov ma'lumoti — bot chatidagi «Libosa» tugmasi → «To'lov»."
    ],
    [
        "Kunlik hisobot vaqtini qanday o'zgartiraman?",
        " Kun davomida kassadagi holatni botdagi «💰 Kassa» ko'rsatadi.",
        " Kun davomida bugungi tushumni bot chatidagi «Libosa» tugmasi → «Bugun» ko'rsatadi; kassadagi naqd — ilovada, «Kassa» bo'limida."
    ]
]


def yangila(apps, schema_editor):
    BilimMaqola = apps.get_model('notify', 'BilimMaqola')
    for savol, javob, yangi_savol, yangi_javob in BUTUN:
        if yangi_savol != savol and BilimMaqola.objects.filter(savol=yangi_savol).exists():
            continue  # shu nomli maqola allaqachon bor — ustiga yozilmaydi
        BilimMaqola.objects.filter(savol=savol, javob=javob).update(savol=yangi_savol, javob=yangi_javob)
    for savol, eski, yangi in BOLAK:
        for m in BilimMaqola.objects.filter(savol=savol, javob__contains=eski):
            m.javob = m.javob.replace(eski, yangi)
            m.save(update_fields=['javob'])


class Migration(migrations.Migration):
    dependencies = [('notify', '0020_kunlik_hisobot_tugmasiz')]
    operations = [migrations.RunPython(yangila, migrations.RunPython.noop)]
