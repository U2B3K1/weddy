from django.db import migrations
from django.db.models import Exists, OuterRef
from django.utils import timezone


def yop(apps, schema_editor):
    """Rahbarning ochiq to'lov so'rovi turganda ega to'lovni alohida kiritgan: so'rov «tekshirilishi kerak» da qolib
    ketgan (endi to'lov shu so'rovning o'ziga yoziladi — obuna.tolov_qabul). Qolib ketganlari yopiladi."""
    ObunaTolovi = apps.get_model('tenants', 'ObunaTolovi')
    keyingi = ObunaTolovi.objects.filter(salon=OuterRef('salon'), holat='qabul', qaror_vaqt__gte=OuterRef('yaratilgan'))
    (ObunaTolovi.objects.filter(holat='kutilmoqda').filter(Exists(keyingi))
     .update(holat='rad', qaror_vaqt=timezone.now(), qaror_kim="tizim: to'lov alohida kiritilgan"))


class Migration(migrations.Migration):
    dependencies = [('tenants', '0051_agent_avto')]
    operations = [migrations.RunPython(yop, migrations.RunPython.noop)]
