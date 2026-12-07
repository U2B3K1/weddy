import uuid

from django.db import migrations, models


def kalit_ber(apps, schema_editor):
    """Mavjud salonlarning har biriga alohida ilova kaliti (AddField chaqiriladigan sukutni bir marta hisoblaydi)."""
    Salon = apps.get_model('tenants', 'Salon')
    for s in Salon.objects.only('id'):
        Salon.objects.filter(id=s.id).update(ilova_kalit=uuid.uuid4())


class Migration(migrations.Migration):

    dependencies = [
        ('tenants', '0056_xodim_til'),
    ]

    operations = [
        migrations.AddField(
            model_name='tarif',
            name='brending',
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name='salon',
            name='ilova_kalit',
            field=models.UUIDField(editable=False, null=True),
        ),
        migrations.RunPython(kalit_ber, migrations.RunPython.noop),
        migrations.AlterField(
            model_name='salon',
            name='ilova_kalit',
            field=models.UUIDField(default=uuid.uuid4, editable=False, unique=True),
        ),
        migrations.AddField(
            model_name='salon',
            name='logo',
            field=models.FileField(blank=True, upload_to='brend/logo/'),
        ),
        migrations.AddField(
            model_name='salon',
            name='ilova_nomi',
            field=models.CharField(blank=True, max_length=24),
        ),
        migrations.AddField(
            model_name='salon',
            name='ikonka_fon',
            field=models.CharField(default='toq', max_length=8),
        ),
        migrations.AddField(
            model_name='salon',
            name='brend_versiya',
            field=models.PositiveIntegerField(default=0),
        ),
    ]
