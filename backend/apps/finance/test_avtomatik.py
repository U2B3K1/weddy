"""Oyning o'zi yopilishi (335): rahbarda 5-sanagacha vaqt, keyin yopiladi; eski ochiq oylar — avval xabar, keyin 5 kun."""
import datetime
from unittest import mock

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.bookings.tests import salon_yarat
from apps.notify.models import Xabar
from apps.tenants.auth import make_staff_token
from apps.tenants.models import Salon, SalonSozlamalari, Xodim, sozlama

from .avtomatik import oxirgi_kun, oylarni_yop, salon_oylarini_yop
from .models import YopilganOy
from .services import xarajat_kiritish


def vaqt(y, m, d, h=10, mi=0):
    return timezone.make_aware(datetime.datetime(y, m, d, h, mi))


class OyAvtomatikTests(TestCase):
    def setUp(self):
        self.salon, _, _ = salon_yarat()
        self.rahbar = Xodim.objects.create(salon=self.salon, ism='R', rol=Xodim.Rol.RAHBAR, telegram_id=77)
        sozlama(self.salon)
        self.ochildi(vaqt(2026, 10, 2))

    def ochildi(self, v):
        Salon.objects.filter(id=self.salon.id).update(yaratilgan=v)
        self.salon.refresh_from_db()

    def boshlandi(self, kun):
        SalonSozlamalari.objects.filter(salon=self.salon).update(oy_yopish_boshlandi=kun)

    def yop(self, *v):
        with mock.patch.object(timezone, 'now', lambda: vaqt(*v)):  # haqiqiy cron'dagidek: soat ham o'sha paytda
            return salon_oylarini_yop(Salon.objects.get(id=self.salon.id))

    def test_tungi_soat_va_ilova_eslatmasi(self):
        """02:00 da yopiladigan salon: 5-sana tuni ham shu kunga kiradi. Qo'ng'iroqchada Telegram'siz ham ko'rinadi."""
        self.boshlandi(datetime.date(2026, 10, 2))  # avtomatik yopish oktabrda ishlab turgan
        SalonSozlamalari.objects.filter(salon=self.salon).update(kun_yopish_vaqti=datetime.time(2, 0))
        xarajat_kiritish(salon=self.salon, xodim=self.rahbar, modda='bino', summa=1000, kassadan=False)
        self.assertEqual(self.yop(2026, 11, 1, 10), 0)
        with mock.patch.object(timezone, 'now', lambda: vaqt(2026, 11, 3)):
            c = APIClient()
            c.credentials(HTTP_AUTHORIZATION='Bearer ' + make_staff_token(self.rahbar))
            x = [x for x in c.get('/api/bildirishnomalar/').json()['xabarlar'] if x['tur'] == 'oy_yopiladi']
        self.assertEqual([(i['kalit'], '05.11.2026' in i['matn']) for i in x], [('oy-yopiladi-2026-10', True)])
        self.assertEqual((self.yop(2026, 11, 6, 1, 59), self.yop(2026, 11, 6, 2, 0)), (0, 1))

    def oylar(self):
        return list(YopilganOy.objects.filter(salon=self.salon).order_by('yil', 'oy').values_list('yil', 'oy'))

    def xabarlar(self):
        return list(Xabar.objects.filter(salon=self.salon, matn__contains='yopiladi').order_by('id').values_list('matn', flat=True))

    def test_beshinchi_kun_oxirida_yopiladi(self):
        self.boshlandi(datetime.date(2026, 10, 2))
        xarajat_kiritish(salon=self.salon, xodim=self.rahbar, modda='bino', summa=5_000, sana=datetime.date(2026, 10, 10), kassadan=False)
        self.assertEqual((self.yop(2026, 11, 1, 8), self.xabarlar()), (0, []))  # tunda xabar yo'q
        for _ in range(2):  # har soat chaqiriladi, xabar bitta
            self.assertEqual(self.yop(2026, 11, 1, 9), 0)
        self.assertEqual(len(self.xabarlar()), 1)
        self.assertIn('05.11.2026', self.xabarlar()[0])
        self.assertEqual(self.yop(2026, 11, 5, 23, 59), 0)
        self.assertEqual(self.yop(2026, 11, 6, 0, 1), 1)
        self.assertEqual(self.yop(2026, 11, 6, 1), 0)
        self.assertEqual(self.oylar(), [(2026, 10)])
        self.assertIsNone(YopilganOy.objects.get().yopgan)

    def test_kechki_yopish_soati(self):
        self.boshlandi(datetime.date(2026, 10, 2))
        SalonSozlamalari.objects.filter(salon=self.salon).update(kun_yopish_vaqti=datetime.time(22, 0))
        self.assertEqual((self.yop(2026, 11, 5, 21, 59), self.yop(2026, 11, 5, 22, 0)), (0, 1))

    def test_bosh_oyda_xabar_yoq(self):
        self.boshlandi(datetime.date(2026, 10, 2))
        self.yop(2026, 11, 1, 10)
        self.assertEqual(self.xabarlar(), [])
        self.assertEqual(self.yop(2026, 11, 6, 1), 1)

    def test_eski_oylar_birdan_yopilmaydi(self):
        self.ochildi(vaqt(2026, 7, 10))
        self.assertEqual(self.yop(2026, 10, 20, 3), 0)  # tunda: xabar ham, yopish ham yo'q
        self.assertIsNone(sozlama(Salon.objects.get(id=self.salon.id)).oy_yopish_boshlandi)
        self.assertEqual(self.yop(2026, 10, 20, 9), 0)
        x = self.xabarlar()
        self.assertEqual(len(x), 1)
        self.assertIn('07.2026, 08.2026', x[0])
        self.assertIn('25.10.2026', x[0])
        soz = SalonSozlamalari.objects.get(salon=self.salon)
        self.assertEqual([oxirgi_kun(soz, 2026, m) for m in (9, 10)], [datetime.date(2026, 10, 25), datetime.date(2026, 11, 5)])
        self.assertEqual((self.yop(2026, 10, 25, 23), self.oylar()), (0, []))
        self.assertEqual(self.yop(2026, 10, 26, 0, 5), 3)
        self.assertEqual(self.oylar(), [(2026, 7), (2026, 8), (2026, 9)])

    def test_oquv_va_bloklangan_salon_chetda(self):
        self.boshlandi(datetime.date(2026, 10, 2))
        Salon.objects.filter(id=self.salon.id).update(oquv=True)
        self.assertEqual(oylarni_yop(vaqt(2026, 11, 10)), 0)
        Salon.objects.filter(id=self.salon.id).update(oquv=False, holat=Salon.Holat.BLOKLANGAN)
        self.assertEqual(oylarni_yop(vaqt(2026, 11, 10)), 0)
