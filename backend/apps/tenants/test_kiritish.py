"""Kiritishni umumiy tozalash (kiritish.py), SMS shabloni tekshiruvi va katalog ro'yxati chegarasi."""
from django.test import TestCase
from rest_framework.test import APIClient

from apps.bookings.tests import libos_yarat, salon_yarat
from apps.catalog.models import Libos
from apps.notify import sms

from .auth import make_staff_token
from .kiritish import id_yoki_yoq
from .models import Xodim, integratsiya


class KiritishTests(TestCase):
    def setUp(self):
        self.salon, self.xodim, self.kat = salon_yarat()
        self.rahbar = Xodim.objects.create(salon=self.salon, ism='Rahbar', rol=Xodim.Rol.RAHBAR)
        self.c = APIClient()
        self.c.credentials(HTTP_AUTHORIZATION='Bearer ' + make_staff_token(self.rahbar))

    def test_id_yoki_yoq(self):
        self.assertEqual([id_yoki_yoq(v) for v in (5, '7', 'abc', '', None, True, -1, 0, [1], 1.5, 10 ** 30, '٣')],
                         [5, 7, None, None, None, None, None, None, None, None, None, None])

    def test_tana_lugat_bolmasa_400(self):
        for tana in ([], 'matn', 5):
            r = self.c.post('/api/auth/pin-tekshir/', tana, format='json')
            self.assertEqual(r.status_code, 400, tana)

    def test_nul_bayt_400(self):
        self.assertEqual(self.c.get('/api/liboslar/?q=a%00b').status_code, 400)
        self.assertEqual(self.c.post('/api/kategoriyalar/', {'nomi': 'a\x00b'}, format='json').status_code, 400)

    def test_juda_katta_son_500_emas(self):
        r = self.c.post('/api/kategoriyalar/', {'nomi': 'Yangi', 'bufer_kun': 5}, format='json')
        self.assertEqual(r.status_code, 201)
        r = self.c.post('/api/liboslar/', {'artikul': 'Z1', 'nomi': 'Z', 'kategoriya': self.kat.id,
                                           'ijara_narxi': 10 ** 12, 'tannarx': 1}, format='json')
        self.assertEqual(r.status_code, 400, r.content)
        self.assertIn('juda katta', r.json()['detail'])
        self.assertFalse(Libos.objects.filter(artikul='Z1').exists())

    def test_katalog_300_dan_ortiq_libosni_korsatadi(self):
        Libos.objects.bulk_create([Libos(salon=self.salon, kategoriya=self.kat, artikul=f'K{i:04d}', nomi='x',
                                         ijara_narxi=1, holat=Libos.Holat.BOSH) for i in range(320)])
        self.assertEqual(len(self.c.get('/api/liboslar/').json()), 320)
        self.assertEqual(self.c.get('/api/liboslar/?kategoriya=abc').status_code, 200)  # buzuq filtr e'tiborsiz


class SmsShablonTests(TestCase):
    def setUp(self):
        self.salon, self.xodim, self.kat = salon_yarat()
        self.rahbar = Xodim.objects.create(salon=self.salon, ism='Rahbar', rol=Xodim.Rol.RAHBAR)
        self.c = APIClient()
        self.c.credentials(HTTP_AUTHORIZATION='Bearer ' + make_staff_token(self.rahbar))

    def saqla(self, matn):
        return self.c.patch('/api/integratsiyalar/', {'sms_shablon_qaytarish': matn}, format='json').status_code

    def test_faqat_malum_ozgaruvchilar(self):
        self.assertEqual(self.saqla('{salon}: ertaga ({sana}) qaytarish. Tel: {tel}'), 200)
        for yomon in ('{salon:>999999999}', '{tel.__class__}', '{boshqa}', 'ochiq { qavs', 'yopiq } qavs', '{0}', '{{salon}}'):
            self.assertEqual(self.saqla(yomon), 400, yomon)

    def test_eski_buzuq_shablon_standartga_qaytadi(self):
        i = integratsiya(self.salon)
        i.sms_shablon_qaytarish = '{salon:>999999999}'  # qat'iy tekshiruvdan oldin saqlangan
        i.save()
        self.assertEqual(sms.shablon(self.salon, 'qaytarish_ertaga'), sms.SHABLONLAR['qaytarish_ertaga'])


class OzbekchaXatoTests(TestCase):
    """DRF standart rad javoblari xodimga inglizcha chiqmaydi."""

    def setUp(self):
        self.salon, self.xodim, self.kat = salon_yarat()
        self.rahbar = Xodim.objects.create(salon=self.salon, ism='Rahbar', rol=Xodim.Rol.RAHBAR)
        self.c = APIClient()
        self.c.credentials(HTTP_AUTHORIZATION='Bearer ' + make_staff_token(self.rahbar))

    def test_maydon_xatolari_ozbekcha(self):
        r = self.c.post('/api/liboslar/', {'ijara_narxi': 'abc', 'zalog': -5}, format='json')
        self.assertEqual(r.status_code, 400)
        d = r.json()
        # (725) Django katalogi «Ushbu maydon …» deb o'girardi — bu matnning ruschasi yo'q edi: ruscha xodimga o'zbekcha chiqardi
        self.assertEqual(d['nomi'], ["Bu maydon to'ldirilishi shart."])
        self.assertEqual(d['ijara_narxi'], ['Butun son kiriting.'])
        self.assertEqual(d['zalog'], ["Qiymat 0 dan kichik bo'lmasligi kerak."])

    def test_django_katalogi_xabarlari_ruscha_xodimga_ruscha(self):
        """(725) bo'sh POST — majburiy va bo'sh maydon xabarlari ruscha xodimga ruscha (avval o'zbekcha qolardi)."""
        Xodim.objects.filter(id=self.rahbar.id).update(til='ru')
        d = self.c.post('/api/liboslar/', {'nomi': ''}, format='json').json()
        self.assertEqual(d['kategoriya'], ['Это поле обязательно для заполнения.'])
        self.assertNotRegex(str(d['nomi']), "[a-z]{4}")

    def test_umumiy_javoblar_ozbekcha(self):
        self.assertEqual(self.c.put('/api/liboslar/', {}, format='json').json()['detail'], 'Bu amal mavjud emas.')
        self.assertEqual(APIClient().get('/api/liboslar/').json()['detail'], 'Sessiya tugagan, qayta kiring.')
        r = self.c.post('/api/kategoriyalar/', '{buzuq', content_type='application/json')
        self.assertEqual((r.status_code, r.json()['detail']), (400, "So'rov noto'g'ri yuborildi."))

    def test_ilova_matnlariga_tegilmaydi(self):
        r = self.c.post('/api/kategoriyalar/', {'nomi': self.kat.nomi, 'turi': self.kat.turi}, format='json')
        self.assertEqual((r.status_code, r.json()['detail']), (409, 'Bunday kategoriya bor.'))


class BirVaqtdaNoyobTests(TestCase):
    """Ikki qurilma bir vaqtda bir xil nomli yozuv qo'shsa: ikkinchisi bazaning noyoblik cheklovida yiqiladi —
    500 emas, tushunarli 409 (masalan, xizmat turini ikki marta tez bosish)."""

    def test_noyoblik_buzilishi_409(self):
        from unittest import mock

        from django.db import IntegrityError
        salon, malika, _ = salon_yarat()
        rahbar = Xodim.objects.create(salon=salon, ism='Nodira', rol=Xodim.Rol.RAHBAR)
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION='Bearer ' + make_staff_token(rahbar))
        xato = IntegrityError('duplicate key value violates unique constraint "xizmat_turi_nomi_noyob"')
        xato.__cause__ = type('UniqueViolation', (Exception,), {'sqlstate': '23505'})()
        with mock.patch('apps.orders.views_xizmat.xizmat_turi_saqlash', side_effect=xato):
            r = c.post('/api/xizmat-turlari/', {'nomi': 'Makiyaj', 'narx': 500000}, format='json')
        self.assertEqual(r.status_code, 409, r.content)
        self.assertIn('boshqa qurilmada', r.json()['detail'])


class BirVaqtdaOchirishTests(TestCase):
    """Rahbar kategoriyani o'chirayotgan paytda boshqa qurilmada unga libos qo'shildi: sanash o'tdi, lekin baza (PROTECT)
    o'chirishni to'xtatadi — 500 emas, tushunarli 409. Hech narsa o'chmaydi."""

    def test_bogliq_yozuv_paydo_bolsa_409(self):
        from unittest import mock

        from apps.catalog.models import Kategoriya
        salon, _, kat = salon_yarat()
        libos_yarat(salon, kat)
        rahbar = Xodim.objects.create(salon=salon, ism='Nodira', rol=Xodim.Rol.RAHBAR)
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION='Bearer ' + make_staff_token(rahbar))
        with mock.patch('apps.catalog.views.Libos.objects.filter') as f:  # sanash paytida libos hali yo'q edi
            f.return_value.count.return_value = 0
            r = c.delete(f'/api/kategoriyalar/{kat.id}/')
        self.assertEqual(r.status_code, 409, r.content)
        self.assertIn("bog'langan", r.json()['detail'])
        self.assertTrue(Kategoriya.objects.filter(id=kat.id).exists())
        from apps.tenants.models import Jurnal
        self.assertFalse(Jurnal.objects.filter(harakat='kategoriya_ochirildi').exists())  # o'chmagani «o'chirildi» deb yozilmaydi

    def test_nomi_bir_vaqtda_band_bolsa_jurnal_yozilmaydi(self):
        # ikki rahbar bir payt bir xil nomga o'zgartirdi: tekshiruv o'tdi, baza noyoblikda to'xtatdi — 409, jurnal toza
        from unittest import mock

        from django.db import IntegrityError

        from apps.catalog.models import Kategoriya
        from apps.tenants.models import Jurnal
        salon, _, kat = salon_yarat()
        rahbar = Xodim.objects.create(salon=salon, ism='Nodira', rol=Xodim.Rol.RAHBAR)
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION='Bearer ' + make_staff_token(rahbar))
        xato = IntegrityError('duplicate key value violates unique constraint "kategoriya_salonda_noyob"')
        xato.__cause__ = type('UniqueViolation', (Exception,), {'sqlstate': '23505'})()
        with mock.patch.object(Kategoriya, 'save', side_effect=xato):
            r = c.patch(f'/api/kategoriyalar/{kat.id}/', {'nomi': 'Yevropa'}, format='json')
        self.assertEqual(r.status_code, 409, r.content)
        self.assertFalse(Jurnal.objects.filter(harakat='kategoriya_ozgardi').exists())

    def test_bron_toqnashuvi_409(self):
        # tekshiruvdan keyin boshqa qurilma shu kunlarni band qildi: baza (ExclusionConstraint, 23P01) to'xtatadi — 500 emas
        from unittest import mock

        from django.db import IntegrityError
        salon, _, kat = salon_yarat()
        rahbar = Xodim.objects.create(salon=salon, ism='Nodira', rol=Xodim.Rol.RAHBAR)
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION='Bearer ' + make_staff_token(rahbar))
        xato = IntegrityError('conflicting key value violates exclusion constraint "ikki_marta_bron_yoq"')
        xato.__cause__ = type('ExclusionViolation', (Exception,), {'sqlstate': '23P01'})()
        with mock.patch('apps.catalog.views.Kategoriya.save', side_effect=xato):
            r = c.patch(f'/api/kategoriyalar/{kat.id}/', {'bufer_kun': 2}, format='json')
        self.assertEqual(r.status_code, 409, r.content)
        self.assertIn('band qilindi', r.json()['detail'])
