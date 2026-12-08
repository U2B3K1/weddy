from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('tenants', '0059_platforma_elon'),
    ]

    operations = [
        migrations.AddField(
            model_name='salon',
            name='standart_rasm',
            field=models.FileField(blank=True, upload_to='brend/standart/'),
        ),
        migrations.AddField(
            model_name='salon',
            name='kirish_fon',
            field=models.FileField(blank=True, upload_to='brend/fon/'),
        ),
    ]
