"""Bir nechta filialli salonlarda filialsiz libos/dona/zakaz endi faqat rahbarga ko'rinadi (egasi, 2026-12-22) — deploy
kuni ishdagi zakazlar to'xtab qolmasin: shubhasiz holatlar o'zi biriktiriladi (apps/tenants/filial_biriktirish.py).
Qolganini rahbar «Sozlama → Filiallar» oynasida taqsimlaydi."""
from django.db import migrations
from django.db.models import Count


def biriktir(apps, schema_editor):
    from apps.tenants.filial_biriktirish import avtomatik_biriktir
    m = {nom: apps.get_model(app, nom) for app, nom in (
        ('tenants', 'Filial'), ('catalog', 'Libos'), ('catalog', 'AksessuarDona'), ('orders', 'Zakaz'),
        ('orders', 'ZakazPozitsiya'), ('bookings', 'AksessuarBron'))}
    salonlar = (m['Filial'].objects.filter(faol=True).values('salon_id').annotate(n=Count('id')).filter(n__gt=1)
                .values_list('salon_id', flat=True))
    for sid in salonlar:
        avtomatik_biriktir(sid, m)


class Migration(migrations.Migration):
    dependencies = [
        ('tenants', '0064_filial_logini'),
        ('catalog', '0020_filial_sanoqlari'),
        ('orders', '0021_salonchi_xizmati'),
        ('bookings', '0005_aksessuarbron_dona_aksessuarbron_salon_and_more'),
    ]
    operations = [migrations.RunPython(biriktir, migrations.RunPython.noop)]
