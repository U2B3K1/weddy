# 3/3: telefon filial ichida noyob; filialsiz yozuvlar orasida — salonda noyob
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('orders', '0023_mijozlarni_filialga_ajratish'),
    ]

    operations = [
        migrations.AddConstraint(
            model_name='mijoz',
            constraint=models.UniqueConstraint(condition=models.Q(('filial__isnull', False)),
                                               fields=('salon', 'filial', 'telefon'), name='mijoz_telefoni_filialda_noyob'),
        ),
        migrations.AddConstraint(
            model_name='mijoz',
            constraint=models.UniqueConstraint(condition=models.Q(('filial__isnull', True)),
                                               fields=('salon', 'telefon'), name='filialsiz_mijoz_telefoni_noyob'),
        ),
    ]
