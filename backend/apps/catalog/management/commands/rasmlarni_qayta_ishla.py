from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from PIL import Image

from apps.catalog.models import Rasm
from apps.catalog.rasm import (KATTA, KATTA_MAKS, KICHIK, KICHIK_MAKS, _kadrlash, _oq_fonda, _webp, bosh_joyi_bor,
                               ikki_uchga_kes, standartmi)


class Command(BaseCommand):
    help = ("Libos rasmlarining karta va galereya nusxalarini asl nusxadan qayta yasaydi (2026-12-03): 2:3 ga sig'magan "
            "rasmning bo'sh chetlari endi oq emas — rasm chetidagi rangda; 2026-12-08 dan 2:3 ga yaqin tik rasm (kamera: 3:4, "
            "9:16) kesib 2:3 qilinadi va «standart» bo'ladi. Faqat bo'sh cheti borlari yoki kesiladiganlari qayta yasaladi; "
            "asl nusxa o'zgarmaydi. Deploydan keyin bir marta ishga tushiriladi; qayta ishga tushirish xavfsiz.")

    def add_arguments(self, parser):
        parser.add_argument('--sinov', action='store_true', help="Hech narsa yozmaydi — nechta rasm qayta yasalishini aytadi")

    def handle(self, *args, sinov=False, **opts):
        jami = yasaldi = xato = 0
        for rasm in Rasm.objects.exclude(asl='').order_by('id').iterator():
            jami += 1
            try:
                with rasm.asl.open('rb') as f:
                    img = Image.open(f)
                    img.load()
                asl = _oq_fonda(img)
                oq = ikki_uchga_kes(asl)
                if oq.size == asl.size and not bosh_joyi_bor(oq):
                    continue
                if sinov:
                    yasaldi += 1
                    continue
                katta, kichik = _webp(_kadrlash(oq, KATTA), KATTA_MAKS), _webp(_kadrlash(oq, KICHIK), KICHIK_MAKS)
                eski = [rasm.katta.name, rasm.kichik.name]
                with transaction.atomic():
                    rasm.katta.save('katta.webp', ContentFile(katta), save=False)
                    rasm.kichik.save('kichik.webp', ContentFile(kichik), save=False)
                    rasm.standart = standartmi(oq)
                    rasm.save(update_fields=['katta', 'kichik', 'standart'])
                # eski fayllar faqat yangilari bazaga yozilgach o'chiriladi (yangi nom — brauzer keshida eskisi qolmaydi)
                for nom in eski:
                    if nom:
                        rasm.katta.storage.delete(nom)
                yasaldi += 1
            except Exception as e:  # bitta buzilgan fayl qolganlarini to'xtatmasin
                xato += 1
                self.stderr.write(f'Rasm #{rasm.id}: {e}')
        amal = 'qayta yasaladi' if not sinov else 'qayta yasalardi (--sinov)'
        self.stdout.write(f"Ko'rildi: {jami}, {amal}: {yasaldi}, xato: {xato}")
