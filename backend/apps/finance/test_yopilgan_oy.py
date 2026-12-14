"""Yopilgan oy qotgan bo'lishi kerak (327): salon hayoti davom etganda (o'tkazma «kelmadi», bekor, almashtirish, to'lovni
tuzatish...) yopilgan oyning foyda hisoboti va hisobotlari yopilgan paytdagidek qoladi."""
import os
from datetime import date, timedelta
from unittest import mock

from django.db import transaction
from django.test import TestCase

from . import reports, statistika
from .models import Xarajat, YopilganOy
from .services import oyni_yopish, tuzatish_kiritish, xarajat_qarori
from .test_moslik import KengHayot, SalonHayoti, Solishtir

URUGLAR = tuple(int(u) for u in os.environ.get('MOSLIK_URUG', '23').split(','))
OYLAR = ((2026, 10), (2026, 11))
QATORLAR = ('kirim', 'qaytarilgan', 'kelmadi', 'jarimalar', 'tushum', 'xarajatlar', 'sotuvchi_bonusi', 'sof_foyda')


def yopiladigan(tur):
    class Hayot(tur):
        surat = None

        def smena(self):
            k = self.kun()
            for yil, oy in OYLAR:
                oxiri = reports.oy_chegaralari(yil, oy)[1]
                if k > oxiri + timedelta(days=1) and not YopilganOy.objects.filter(salon=self.salon, yil=yil, oy=oy).exists():
                    kutgan = list(Xarajat.objects.filter(salon=self.salon, holat='kutilmoqda', sana__lte=oxiri))
                    oyni_yopish(salon=self.salon, yil=yil, oy=oy)
                    for x in kutgan:  # (335) oy kutmaydi: keyin tasdiqlangani bugungi sanaga o'tadi
                        xarajat_qarori(salon=self.salon, rahbar=self.rahbar, xarajat=x, tasdiqlash=True)
                    for summa in (-130_000, 45_000):
                        tuzatish_kiritish(salon=self.salon, rahbar=self.rahbar, yil=yil, oy=oy, summa=summa, sabab='xato')
                    self.surat = {**(self.surat or {}), (yil, oy): self.hisobotlar(yil, oy)}
            return super().smena()

        def hisobotlar(self, yil, oy):
            dan, gacha = date(yil, oy, 1), reports.oy_chegaralari(yil, oy)[1]
            r = {n: statistika.HISOBOTLAR[n](self.salon, dan, gacha)['jami'] for n in ('sotuvchi', 'kategoriya', 'salonchi', 'xarajat')}
            r['kategoriya'] = r['kategoriya'][:2]  # summasi — libosning ijara narxi: libos almashsa, yangisiniki ko'rinadi (ataylab)
            return r
    Hayot.__name__ = f'Yopiq{tur.__name__}'
    return Hayot


class YopilganOyTests(TestCase):
    def test_ozgarmaydi(self):
        for tur, urug in [(t, u) for u in URUGLAR for t in (SalonHayoti, KengHayot)]:
            with self.subTest(tur=tur.__name__, urug=urug), transaction.atomic():
                h = yopiladigan(tur)(urug)
                with mock.patch('django.utils.timezone.now', h.vaqt):
                    h.yasha()
                h.hozir -= timedelta(days=1)  # oxirgi ish kuni kechqurun
                farq = []
                with mock.patch('django.utils.timezone.now', lambda: h.hozir):
                    for y in YopilganOy.objects.filter(salon=h.salon):
                        hozir = reports.foyda_zarar(h.salon, y.yil, y.oy)
                        farq += [(y.oy, k, y.hisobot[k], hozir[k]) for k in QATORLAR if y.hisobot[k] != hozir[k]]
                        for nom, jami in h.hisobotlar(y.yil, y.oy).items():
                            if jami != h.surat[(y.yil, y.oy)][nom]:
                                farq.append((y.oy, nom, h.surat[(y.yil, y.oy)][nom], jami))
                    self.assertGreater(YopilganOy.objects.filter(salon=h.salon).count(), 0)
                    boshqa = Solishtir(h).hammasi()  # oy yopilgan salonda ham hamma sahifa bir xil
                self.assertEqual(farq, [], '\n'.join(map(str, farq)))
                self.assertEqual(boshqa, [], '\n'.join(boshqa))
                transaction.set_rollback(True)


class BonusStavkasiTests(TestCase):
    """Bonus stavkasi yoki xodim roli o'zgarsa, o'tgan oylar foydasi o'zgarmaydi; yangi stavka joriy oydan ishlaydi."""

    def test_otgan_oy_qotadi(self):
        from rest_framework.test import APIClient

        from apps.tenants.auth import make_staff_token
        h = SalonHayoti(7)
        with mock.patch('django.utils.timezone.now', h.vaqt):
            h.yasha()
        h.hozir -= timedelta(days=1)
        k = APIClient()
        k.credentials(HTTP_AUTHORIZATION=f'Bearer {make_staff_token(h.rahbar)}')

        def oylar():
            return [(r['sotuvchi_bonusi'], r['sof_foyda']) for r in (reports.foyda_zarar(h.salon, 2026, o) for o in (10, 11, 12))]

        def sozla(**d):
            r = k.patch('/api/sozlamalar/', d, format='json')
            self.assertEqual(r.status_code, 200, r.content)

        with mock.patch('django.utils.timezone.now', lambda: h.hozir):
            oldin = oylar()
            self.assertTrue(all(b for b, _ in oldin[1:]), oldin)
            sozla(bonus_foiz='6')
            keyin = oylar()
            self.assertEqual(keyin[:2], oldin[:2])
            self.assertAlmostEqual(keyin[2][0], oldin[2][0] * 2, delta=50)  # 3% → 6%
            self.assertEqual(reports.sotuvchi_bonuslari(h.salon, 2026, 11)['foiz'], 3)
            sozla(sotuvchi_bonusi=False)
            self.assertEqual(oylar()[:2], oldin[:2])
            self.assertEqual(oylar()[2][0], 0)
            sozla(sotuvchi_bonusi=True)
            self.assertEqual(oylar(), keyin)
            for x in h.xodimlar:
                r = k.patch(f'/api/xodimlar-boshqaruv/{x.id}/', {'rol': 'rahbar'}, format='json')
                self.assertEqual(r.status_code, 200, r.content)
            self.assertEqual(oylar()[:2], oldin[:2])
            self.assertEqual(oylar()[2][0], 0)
