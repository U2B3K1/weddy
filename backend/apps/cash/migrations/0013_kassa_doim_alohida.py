"""Kassa doim alohida (egasi, 2026-12-22): bitta faol filialli salonlarda eski umumiy kassa smenalari va pul olishlari
shu filial kassasiga o'tadi (`apps.tenants.filial_biriktirish.yagona_kassaga_ol`). Bir nechta filialli salonda eski umumiy
kassa o'z holicha qoladi: smenasi yopilib, puli olinguncha «Pulni olish»da ko'rinadi, yangi smena faqat filialda ochiladi."""
from django.db import migrations


def oldinga(apps, schema_editor):
    from apps.tenants.filial_biriktirish import yagona_kassaga_ol
    Filial, Smena, PulOlish = apps.get_model('tenants', 'Filial'), apps.get_model('cash', 'Smena'), apps.get_model('cash', 'PulOlish')
    for sid in set(Smena.objects.filter(filial__isnull=True).values_list('salon_id', flat=True)):
        yagona_kassaga_ol(sid, Filial, Smena, PulOlish)


class Migration(migrations.Migration):
    dependencies = [
        ('cash', '0012_pul_olish'),
        ('tenants', '0065_filialsizlarni_biriktirish'),
    ]

    operations = [migrations.RunPython(oldinga, migrations.RunPython.noop)]
