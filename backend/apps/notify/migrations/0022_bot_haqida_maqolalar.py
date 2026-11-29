from django.db import migrations

# Bot — agent (docs/BOT_AGENT_TZ.md, 1-bosqich): «nima qila olasan», «odammisan» kabi savollarga tayyor matn emas, bilim
# bazasidagi maqola asosida javob beradi. Shu maqolalar ishlaydigan holda qo'shiladi (matni ilgari kod ichidagi tayyor
# javob edi — yangi da'vo yo'q). Ovozli xabar o'chirilgan (egasi, 2026-11-29) — maqolalar ham shuni aytadi.
YANGI = [
    [
        "Yordamchi bot nima qila oladi va nima qilmaydi?",
        "Yordamchi bot Libosa dasturidan qanday foydalanishni tushuntiradi: zakaz, to'lov va garov, libosni berish va qaytarish, kassa, sozlamalar. Kerakli ma'lumotni ilovaning qaysi bo'limidan ko'rishni ham aytadi. Ekran rasmini (skrinshot) ham tushunadi. Bot salon ma'lumotini (zakazlar, to'lovlar, kassa) o'zi ko'rmaydi va ilovada hech narsa bajarmaydi: zakaz ochmaydi, to'lov qabul qilmaydi, hech narsani o'zgartirmaydi — bularni xodim ilovada o'zi qiladi. Bilmagan savolini mutaxassisga yo'naltiradi."
    ],
    [
        "Menga bot javob beryaptimi yoki odam?",
        "Savollarga avval bot javob beradi — u Libosa bilim bazasi asosida ishlaydi. Bot bilmagan savolni mutaxassis (odam) ko'radi va javobini shu chatga yozadi."
    ],
    [
        "Botga ovozli xabar yuborsam bo'ladimi?",
        "Hozircha yo'q: bot ovozli xabarlarni qabul qilmaydi. Savolingizni yozib yuboring; ekran rasmini (skrinshot) ham yuborishingiz mumkin."
    ]
]
BOLAK = [
    [
        "Qo'llab-quvvatlashga qanday yozaman?",
        "chatda savolingizni yuboring — matn, skrinshot yoki ovozli xabar.",
        "chatda savolingizni yuboring — matn yoki skrinshot."
    ],
    [
        "Qo'llab-quvvatlash salon ma'lumotlarimni ko'ra oladimi?",
        "Savolingiz matni, yuborgan rasm va ovozli xabaringiz esa qo'llab-quvvatlashga boradi.",
        "Savolingiz matni va yuborgan rasmingiz esa qo'llab-quvvatlashga boradi."
    ]
]


def qosh(apps, schema_editor):
    BilimMaqola = apps.get_model('notify', 'BilimMaqola')
    if not BilimMaqola.objects.exists():
        return  # bo'sh baza (yangi o'rnatish, test): maqolalar `bilim_qoralama` buyrug'i bilan yuklanadi
    for savol, javob in YANGI:
        if not BilimMaqola.objects.filter(savol=savol).exists():
            BilimMaqola.objects.create(savol=savol, javob=javob, faol=True, manba='qoralama')
    for savol, eski, yangi in BOLAK:
        for m in BilimMaqola.objects.filter(savol=savol, javob__contains=eski):
            m.javob = m.javob.replace(eski, yangi)
            m.save(update_fields=['javob'])


class Migration(migrations.Migration):
    dependencies = [('notify', '0021_bot_menyusi_yoq')]
    operations = [migrations.RunPython(qosh, migrations.RunPython.noop)]
