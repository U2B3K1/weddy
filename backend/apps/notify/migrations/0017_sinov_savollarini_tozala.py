from datetime import datetime, timezone

from django.db import migrations

# Mavzudan tashqari va ma'nosiz savollar 2026-11-28 dan boshlab «Bot javob bera olmagan savollar» ga tushmaydi
# (agent ularni o'zi rad etadi). Undan oldin tushib qolgan sinov savollari («2 ning 8 chi darajasi», «salom») shu
# ro'yxatda «maqola yozish» bilan turgan edi — bir marta tozalanadi.
CHEGARA = datetime(2026, 11, 28, 1, 0, tzinfo=timezone.utc)  # Toshkent vaqti bilan 06:00


def tozala(apps, schema_editor):
    AgentTaklif = apps.get_model('notify', 'AgentTaklif')
    AgentTaklif.objects.filter(korildi=False, holat__in=['topilmadi', 'xato'], baho='',
                               yaratilgan__lt=CHEGARA).update(korildi=True)


class Migration(migrations.Migration):
    dependencies = [('notify', '0016_ulash_kodi_5_daqiqa')]
    operations = [migrations.RunPython(tozala, migrations.RunPython.noop)]
