from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('notify', '0017_sinov_savollarini_tozala')]
    operations = [migrations.AddField(model_name='menyuxabari', name='xizmat', field=models.BooleanField(default=False))]
