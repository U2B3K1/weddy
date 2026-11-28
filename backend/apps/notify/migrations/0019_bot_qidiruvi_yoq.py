from django.db import migrations

# Bot endi zakaz va liboslarni qidirmaydi, menyusida «📊 Bugun» va «✅ Qarorlar» yo'q (egasi, 2026-11-28) — shularni
# tilga olgan maqolalar yangilanadi. Ega o'zi tahrir qilgan maqolaga (matni boshqacha) tegilmaydi.
BUTUN = [
    [
        "Botda zakazni qanday topaman?",
        "Botga zakaz raqamini, mijoz telefonini yoki ismini yozing. Masalan: 125.",
        "Zakazni qanday topaman?",
        "Ilovaning tepasidagi qidiruvga (telefonda 🔍 belgisi) zakaz raqami, mijoz telefoni yoki ismini yozing. Bot zakazlarni qidirmaydi — u faqat qayerdan ko'rishni tushuntiradi."
    ],
    [
        "Libos ma'lum kunga bo'shmi, qanday bilaman?",
        "Botga libos kodi va sanani yozing. Masalan: A12 25.11.",
        "Libos ma'lum kunga bo'shmi, qanday bilaman?",
        "Ilovada: Kassa → «Yangi zakaz» da sanalarni tanlasangiz, faqat bo'sh liboslar chiqadi (hech narsa saqlanmaydi). Hamma liboslar — Zakazlar → «Bandlik kalendari». Bot buni ko'rsatmaydi — u salon ma'lumotini o'qimaydi."
    ],
    [
        "Botda nimalar bor? Rahbar menyusi",
        "Rahbar menyusi: «📊 Bugun» — bugungi tushum (terminal va o'tkazma alohida), kassadagi naqd va xarajat; ostidagi «💰 Kassa batafsil». «✅ Qarorlar» — javobsiz qolgan chegirma, xarajat va o'tkazma so'rovlari, har biri o'z tugmasi bilan. «⚙️ Sozlamalar» — bildirishnoma turlari, eslatma vaqti, maxfiylik va to'lov. Qaror ilovada ham, botda ham qabul qilinadi — qaysi birida birinchi bossangiz, o'sha hisoblanadi.",
        "Botda nimalar bor? Rahbar menyusi",
        "Rahbar menyusi: «💰 Kassa» — ochiq smenadagi naqd, bugungi naqd tushum, naqdsiz to'lovlar va xarajat. «⚙️ Sozlamalar» — bildirishnoma turlari, eslatma vaqti, maxfiylik va to'lov. «💬 Yordam» — qo'llab-quvvatlashga savol yozish. Kunlik hisobot belgilangan vaqtda o'zi keladi. Qaror so'rovlari (chegirma, xarajat, o'tkazma) kelgan paytda o'z tugmasi bilan chiqadi; qaror ilovada ham, botda ham qabul qilinadi — qaysi birida birinchi bossangiz, o'sha hisoblanadi. Bot zakaz va liboslarni qidirmaydi: savol yozsangiz, nimani ilovaning qayeridan ko'rishni tushuntiradi."
    ]
]
BOLAK = [
    [
        "Bugun kim keladi, kimdan qancha pul olinadi?",
        " Botdagi «📊 Bugun» ham shu kunni bitta xabarda ko'rsatadi.",
        ""
    ],
    [
        "Rahbar xarajat va pul topshirishni qayerda tasdiqlaydi?",
        "Ikkalasi Telegramda ham tugma bilan keladi; botdagi «✅ Qarorlar» javobsiz qolgan so'rovlarni qayta chiqaradi.",
        "Ikkalasi Telegramda ham tugma bilan keladi."
    ],
    [
        "Kunlik hisobot vaqtini qanday o'zgartiraman?",
        " Kunning istalgan paytida botdagi «📊 Bugun» shu hisobotni chiqaradi.",
        " Kun davomida kassadagi holatni botdagi «💰 Kassa» ko'rsatadi."
    ],
    [
        "Vaziyat: zakazni saqlayotganda internet uzildi — zakaz saqlandimi?",
        "bo'yicha qidiring (botda — raqam yoki telefonni yozing).",
        "bo'yicha qidiring."
    ],
    [
        "Qo'llab-quvvatlashga qanday yozaman?",
        "Botda /yordam ni bosing (yoki «Libosa» ilovasi → Yordam)",
        "Botda «💬 Yordam» tugmasini bosing (yoki «Libosa» ilovasi → Yordam)"
    ]
]


def yangila(apps, schema_editor):
    BilimMaqola = apps.get_model('notify', 'BilimMaqola')
    for savol, javob, yangi_savol, yangi_javob in BUTUN:
        BilimMaqola.objects.filter(savol=savol, javob=javob).update(savol=yangi_savol, javob=yangi_javob)
    for savol, eski, yangi in BOLAK:
        for m in BilimMaqola.objects.filter(savol=savol, javob__contains=eski):
            m.javob = m.javob.replace(eski, yangi)
            m.save(update_fields=['javob'])


class Migration(migrations.Migration):
    dependencies = [('notify', '0018_menyuxabari_xizmat')]
    operations = [migrations.RunPython(yangila, migrations.RunPython.noop)]
