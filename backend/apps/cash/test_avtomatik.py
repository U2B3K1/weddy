"""Kunning o'zi yopilishi (335): yopilmagan smena salon belgilagan soatda yopiladi, pul «sanalmagan» bo'ladi, farq ertalab chiqadi."""
import datetime

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.bookings.tests import salon_yarat
from apps.finance import statistika
from apps.notify.models import Xabar
from apps.tenants.auth import make_staff_token
from apps.tenants.models import Jurnal, Salon, SalonSozlamalari, Xodim, sozlama

from .avtomatik import smenalarni_yop, yopish_vaqti
from .models import Smena, Tolov
from .services import KassaXatosi, hamkasbga_berish, smena_ochish, smena_yopish, smenaga_qoshilish, tolov_qabul


class SmenaAvtomatikTests(TestCase):
    def setUp(self):
        self.salon, self.malika, _ = salon_yarat()
        self.rahbar = Xodim.objects.create(salon=self.salon, ism='R', rol=Xodim.Rol.RAHBAR, telegram_id=77)
        self.nodira = Xodim.objects.create(salon=self.salon, ism='Nodira', rol=Xodim.Rol.SOTUVCHI)
        sozlama(self.salon)
        self.smena = smena_ochish(salon=self.salon, xodim=self.malika, boshlangich_qoldiq=100_000)
        tolov_qabul(salon=self.salon, xodim=self.malika, tur=Tolov.Tur.JARIMA, summa=50_000)
        self.kech = timezone.localtime().replace(hour=0, minute=0, second=0, microsecond=0)  # kechagi smena: 10:00 da ochilgan
        kecha = self.kech - datetime.timedelta(hours=14)
        Smena.objects.filter(id=self.smena.id).update(ochilgan=kecha, sana=kecha.date())
        Tolov.objects.filter(smena=self.smena).update(vaqt=kecha + datetime.timedelta(hours=2))
        self.smena.ishtirokchilar.update(qoshilgan=kecha)
        self.smena.refresh_from_db()

    def c(self, xodim=None):
        k = APIClient()
        k.credentials(HTTP_AUTHORIZATION='Bearer ' + make_staff_token(xodim or self.rahbar))
        return k

    def xabar(self, soz):
        return Xabar.objects.filter(salon=self.salon, matn__contains=soz).count()

    def nazorat(self, kalit):
        return self.c().get('/api/dashbord/').json()['nazorat'][kalit]

    def qator(self):
        return next(s for s in self.c().get('/api/kassa/smenalar/').json() if s['id'] == self.smena.id)

    def test_yopish_vaqti(self):
        def v(*a): return timezone.make_aware(datetime.datetime(2026, 10, *a))
        t = datetime.time
        self.assertEqual(yopish_vaqti(v(5, 9), t(0, 0)), v(6, 0))
        self.assertEqual(yopish_vaqti(v(5, 9), t(22, 30)), v(5, 22, 30))
        self.assertEqual(yopish_vaqti(v(5, 23), t(22, 30)), v(6, 22, 30))  # kech ochilgan — ertasiga
        self.assertEqual(yopish_vaqti(v(5, 0, 30), t(2, 0)), v(5, 2))

    def test_yopiladi_va_pul_sanalmagan(self):
        self.assertEqual(smenalarni_yop(self.kech - datetime.timedelta(minutes=1)), 0)
        self.assertEqual((smenalarni_yop(self.kech), smenalarni_yop(self.kech)), (1, 0))
        s = Smena.objects.get(id=self.smena.id)
        self.assertEqual((s.avtomatik, s.hisobdagi_qoldiq, s.seyfda, s.fakt_qoldiq, s.farq), (True, 150_000, 150_000, None, None))
        self.assertEqual(timezone.localtime(s.yopilgan).date(), s.sana)
        self.assertFalse(s.ishtirokchilar.filter(chiqqan=None).exists())
        self.assertTrue(Jurnal.objects.filter(harakat='smena_avtomatik_yopildi', xodim=None).exists())
        self.assertEqual(self.xabar("o'zi yopildi"), 1)
        q = self.qator()
        self.assertEqual((q['avtomatik'], q['jami_farq'], q['keyin']), (True, None, None))  # «farq yo'q» emas
        kun = s.sana
        r = statistika.HISOBOTLAR['kassa'](self.salon, kun, kun)
        self.assertIn('sanalmagan', str(r['qatorlar']))
        self.assertTrue(self.c(self.malika).get('/api/kassa/smena/').json()['oldingi_avtomatik'])
        self.assertEqual((self.nazorat('sanalmagan'), self.nazorat('kamomad')), (1, 0))

    def test_ertalab_farq_chiqadi(self):
        smenalarni_yop(self.kech)
        smena_ochish(salon=self.salon, xodim=self.nodira, boshlangich_qoldiq=130_000, izoh='kam chiqdi')
        self.assertEqual(self.xabar('130'), 1)
        q = self.qator()
        self.assertEqual((q['jami_farq'], q['keyin']['sanaldi'], q['keyin']['farq'], q['keyin']['kim']), (None, 130_000, -20_000, 'Nodira'))
        self.assertEqual([self.nazorat(k) for k in ('kamomad', 'avto_kamomad', 'sanalmagan', 'kamomad_xodimlar')], [-20_000, -20_000, 0, []])

    def test_ertalab_pul_joyida(self):
        smenalarni_yop(self.kech)
        smena_ochish(salon=self.salon, xodim=self.nodira, boshlangich_qoldiq=150_000)
        self.assertEqual(self.qator()['keyin']['farq'], 0)
        self.assertEqual(self.xabar('150'), 1)  # faqat «o'zi yopildi» xabari

    def test_tasdiqlanmagan_topshirish_yakunlanadi(self):
        smenaga_qoshilish(salon=self.salon, xodim=self.nodira)
        hamkasbga_berish(salon=self.salon, xodim=self.malika, kimga=self.nodira, summa=40_000)
        Smena.objects.filter(id=self.smena.id).update(ochilgan=self.smena.ochilgan)
        self.assertEqual(smenalarni_yop(timezone.now()), 1)
        s = Smena.objects.get(id=self.smena.id)
        self.assertEqual((s.hisobdagi_qoldiq, s.topshiriqlar.filter(holat='kutilmoqda').count()), (150_000, 0))

    def test_xodim_yopgan_smenaga_tegilmaydi(self):
        smena_yopish(salon=self.salon, xodim=self.malika, fakt_qoldiq=150_000)
        self.assertEqual(smenalarni_yop(timezone.now()), 0)
        self.assertFalse(Smena.objects.get(id=self.smena.id).avtomatik)
        self.assertFalse(self.c(self.malika).get('/api/kassa/smena/').json()['oldingi_avtomatik'])

    def test_yopilgach_tolov_yozilmaydi(self):
        smenalarni_yop(self.kech)
        with self.assertRaises(KassaXatosi):
            tolov_qabul(salon=self.salon, xodim=self.malika, tur=Tolov.Tur.JARIMA, summa=1)

    def test_soatini_rahbar_belgilaydi(self):
        r = self.c().get('/api/sozlamalar/').json()
        self.assertEqual(r['kun_yopish_vaqti'][:5], '00:00')
        self.assertEqual(self.c().patch('/api/sozlamalar/', {'kun_yopish_vaqti': '22:00'}, format='json').status_code, 200)
        self.assertEqual(self.c(self.malika).patch('/api/sozlamalar/', {'kun_yopish_vaqti': '20:00'}, format='json').status_code, 403)
        self.assertEqual(SalonSozlamalari.objects.get(salon=self.salon).kun_yopish_vaqti, datetime.time(22, 0))
        self.assertEqual(smenalarni_yop(self.kech - datetime.timedelta(hours=2)), 1)  # kecha 22:00

    def test_oquv_saloni_chetda(self):
        Salon.objects.filter(id=self.salon.id).update(oquv=True)
        self.assertEqual(smenalarni_yop(), 0)
