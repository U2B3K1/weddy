from django.db import migrations

# Kunlik hisobot ostidagi «📊 Ilovada ochish» tugmasi olib tashlandi (egasi, 2026-11-29) — bilim bazasidagi maqola ham
# tugmani tilga olmasin.
SAVOL = "Kunlik hisobot nima?"
ESKI = " Ostidagi «📊 Ilovada ochish» tugmasi batafsil ko'rinishni ochadi."


def yangila(apps, schema_editor):
    BilimMaqola = apps.get_model('notify', 'BilimMaqola')
    for m in BilimMaqola.objects.filter(savol=SAVOL, javob__contains=ESKI):
        m.javob = m.javob.replace(ESKI, '')
        m.save(update_fields=['javob'])


class Migration(migrations.Migration):
    dependencies = [('notify', '0019_bot_qidiruvi_yoq')]
    operations = [migrations.RunPython(yangila, migrations.RunPython.noop)]
