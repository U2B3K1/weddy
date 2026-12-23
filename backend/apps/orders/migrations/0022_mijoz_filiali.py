# Filiallar mustaqil (egasi, 2026-12-22): mijoz yozuvi filialniki — 1/3: maydon; eski «telefon salonda noyob» cheklovi
# olib tashlanadi (2/3 bitta odamni ikki filialga ajratadi), yangilari 3/3 da qo'shiladi
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('orders', '0021_salonchi_xizmati'),
        ('tenants', '0065_filialsizlarni_biriktirish'),
    ]

    operations = [
        migrations.RemoveConstraint(model_name='mijoz', name='mijoz_telefoni_salonda_noyob'),
        migrations.AddField(
            model_name='mijoz',
            name='filial',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                                    related_name='+', to='tenants.filial'),
        ),
    ]
