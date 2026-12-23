# 2/3: har zakazning mijozi o'sha zakaz filialiga — ikki filialda zakaz qilgan odam ikki yozuv bo'ladi (ism, o'lcham,
# izoh ikkalasiga ko'chiriladi). Qaytarib bo'lmaydi: nusxalar paydo bo'lgach eski «bitta yozuv» holati tiklanmaydi —
# deploy oldidan bazaning zaxira nusxasi olinadi.
from django.db import migrations


def ajrat(apps, schema_editor):
    from apps.orders.mijoz_filiali import mijozlarni_moslash
    Salon = apps.get_model('tenants', 'Salon')
    m = {'Filial': apps.get_model('tenants', 'Filial'), 'Mijoz': apps.get_model('orders', 'Mijoz'),
         'Zakaz': apps.get_model('orders', 'Zakaz'), 'PromokodIshlatilishi': apps.get_model('orders', 'PromokodIshlatilishi')}
    for sid in Salon.objects.values_list('id', flat=True):
        if m['Filial'].objects.filter(salon_id=sid).exists():  # filialsiz salonda hammasi filialsiz qoladi
            mijozlarni_moslash(sid, **m)


class Migration(migrations.Migration):

    dependencies = [
        ('orders', '0022_mijoz_filiali'),
    ]

    operations = [
        migrations.RunPython(ajrat, migrations.RunPython.noop, elidable=False),
    ]
