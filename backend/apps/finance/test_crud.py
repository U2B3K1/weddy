"""Tahrirlash va o'chirish amallari: xarajat, modda, kategoriya, tayyor chegirma, tarif, xodim ismi."""
from datetime import timedelta

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.bookings.tests import libos_yarat, salon_yarat
from apps.cash.services import smena_ochish
from apps.catalog.models import Kategoriya
from apps.orders.models import TayyorChegirma
from apps.tenants.auth import make_platform_token, make_staff_token
from apps.tenants.models import Jurnal, PlatformaAdmini, Tarif, Xodim

from . import reports
from .models import Xarajat, XarajatModdasi
from .services import XarajatXatosi, oyni_yopish, xarajat_kiritish


class Base(TestCase):
    def setUp(self):
        self.salon, self.malika, self.kat = salon_yarat()
        self.rahbar = Xodim.objects.create(salon=self.salon, ism='Rahbar', rol=Xodim.Rol.RAHBAR)
        self.m, self.r = self.api(self.malika), self.api(self.rahbar)

    def api(self, xodim):
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION='Bearer ' + make_staff_token(xodim))
        return c


class XarajatTuzatishTests(Base):
    def setUp(self):
        super().setUp()
        self.x = xarajat_kiritish(salon=self.salon, xodim=self.rahbar, modda='reklama', summa=500_000)

    def test_rahbar_tuzatadi_va_jurnalga_yoziladi(self):
        r = self.r.patch(f'/api/xarajatlar/{self.x.id}/', {'summa': 300_000, 'modda': 'transport', 'izoh': 'taksi'}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.x.refresh_from_db()
        self.assertEqual((self.x.summa, self.x.modda, self.x.izoh), (300_000, 'transport', 'taksi'))
        self.assertTrue(Jurnal.objects.filter(salon=self.salon, harakat='xarajat_tuzatildi').exists())

    def test_kelajak_sanali_xarajat_rad_etiladi(self):
        ertaga = timezone.localdate() + timedelta(days=1)
        with self.assertRaisesMessage(XarajatXatosi, 'kelajakda'):
            xarajat_kiritish(salon=self.salon, xodim=self.rahbar, modda='reklama', summa=1000, sana=ertaga)
        r = self.r.post('/api/xarajatlar/', {'modda': 'reklama', 'summa': 1000, 'sana': str(ertaga)}, format='json')
        self.assertEqual(r.status_code, 409)
        r = self.r.patch(f'/api/xarajatlar/{self.x.id}/', {'sana': str(ertaga)}, format='json')
        self.assertEqual(r.status_code, 409)
        bugun = timezone.localdate()
        r = self.r.post('/api/xarajatlar/', {'modda': 'reklama', 'summa': 1000, 'sana': str(bugun)}, format='json')
        self.assertEqual(r.status_code, 201, r.content)

    def test_bir_yildan_eski_sana_rad_etiladi(self):
        """(736) 2026 o'rniga 1026 terilsa: avtomatik yopish eng eski xarajatdan boshlab 12 000 oyni sanab, har birini
        hisobot bilan yopishga kirishardi (qo'ng'iroqcha har yangilanishda ham). Puli yoziladigan sana bir yildan eski bo'lmaydi."""
        from apps.catalog.models import YetkazibBeruvchi
        from apps.catalog.services import KatalogXatosi
        from apps.catalog.xaridlar import _sana_tekshir
        from apps.catalog.yetkazib import YetkazibXatosi, tolov_qilish
        from .services import bank_solishtirish
        eski = timezone.localdate() - timedelta(days=367)
        with self.assertRaisesMessage(XarajatXatosi, 'bir yildan eski'):
            xarajat_kiritish(salon=self.salon, xodim=self.rahbar, modda='reklama', summa=1000, sana=eski)
        for sana in ('1026-12-01', str(eski)):
            r = self.r.post('/api/xarajatlar/', {'modda': 'reklama', 'summa': 1000, 'sana': sana}, format='json')
            self.assertEqual(r.status_code, 409, r.content)
            r = self.r.patch(f'/api/xarajatlar/{self.x.id}/', {'sana': sana}, format='json')
            self.assertEqual(r.status_code, 409, r.content)
        with self.assertRaisesMessage(XarajatXatosi, 'Bir yildan eski oy'):
            bank_solishtirish(salon=self.salon, rahbar=self.rahbar, yil=1026, oy=12, usul='karta',
                              kochirma_summa=0, komissiya=5000)
        yb = YetkazibBeruvchi.objects.create(salon=self.salon, nomi='Tikuvchi')
        with self.assertRaisesMessage(YetkazibXatosi, 'bir yildan eski'):
            tolov_qilish(salon=self.salon, rahbar=self.rahbar, yb=yb, summa=1000, sana=eski)
        with self.assertRaisesMessage(KatalogXatosi, 'bir yildan eski'):
            _sana_tekshir(self.salon, eski, None)
        self.assertFalse(Xarajat.objects.filter(salon=self.salon, sana__lt=timezone.localdate() - timedelta(days=366)).exists())
        # bir yil ichidagi o'tgan sana (yopilmagan oy) — avvalgidek yoziladi
        yaqin = timezone.localdate() - timedelta(days=300)
        r = self.r.post('/api/xarajatlar/', {'modda': 'reklama', 'summa': 1000, 'sana': str(yaqin)}, format='json')
        self.assertEqual(r.status_code, 201, r.content)

    def test_sotuvchi_tuzata_olmaydi(self):
        self.assertEqual(self.m.patch(f'/api/xarajatlar/{self.x.id}/', {'summa': 1}, format='json').status_code, 403)
        self.assertEqual(self.m.delete(f'/api/xarajatlar/{self.x.id}/').status_code, 403)

    def test_notogri_modda_rad_etiladi(self):
        r = self.r.patch(f'/api/xarajatlar/{self.x.id}/', {'modda': 'yoq'}, format='json')
        self.assertEqual(r.status_code, 409)

    def test_bekor_qilingan_xarajat_hisobotdan_chiqadi(self):
        bugun = timezone.localdate()
        oldin = reports.foyda_zarar(self.salon, bugun.year, bugun.month)
        r = self.r.delete(f'/api/xarajatlar/{self.x.id}/')
        self.assertEqual(r.status_code, 200, r.content)
        self.x.refresh_from_db()
        self.assertEqual(self.x.holat, Xarajat.Holat.RAD)  # yozuv o'chmaydi
        keyin = reports.foyda_zarar(self.salon, bugun.year, bugun.month)
        self.assertNotEqual(oldin, keyin)
        self.assertEqual(self.r.delete(f'/api/xarajatlar/{self.x.id}/').status_code, 409)  # ikkinchi marta emas

    def test_kassadan_tolangan_xarajat_summasi_ozgarmaydi_va_bekor_qilinmaydi(self):
        smena_ochish(salon=self.salon, xodim=self.malika, boshlangich_qoldiq=1_000_000)
        k = xarajat_kiritish(salon=self.salon, xodim=self.malika, modda='transport', summa=50_000)
        self.assertIsNotNone(k.tolov_id)
        self.assertEqual(self.r.patch(f'/api/xarajatlar/{k.id}/', {'summa': 10_000}, format='json').status_code, 409)
        self.assertEqual(self.r.delete(f'/api/xarajatlar/{k.id}/').status_code, 409)
        # modda va izohni tuzatish mumkin
        self.assertEqual(self.r.patch(f'/api/xarajatlar/{k.id}/', {'izoh': 'benzin'}, format='json').status_code, 200)

    def test_yopilgan_oyda_tuzatilmaydi(self):
        otgan = timezone.localdate().replace(day=1) - timedelta(days=1)  # o'tgan oyning oxirgi kuni
        eski = xarajat_kiritish(salon=self.salon, xodim=self.rahbar, modda='reklama', summa=100_000, sana=otgan)
        oyni_yopish(salon=self.salon, rahbar=self.rahbar, yil=otgan.year, oy=otgan.month)
        self.assertEqual(self.r.patch(f'/api/xarajatlar/{eski.id}/', {'summa': 1}, format='json').status_code, 409)
        self.assertEqual(self.r.delete(f'/api/xarajatlar/{eski.id}/').status_code, 409)
        # ochiq oydagi xarajatni yopilgan oyga ko'chirib bo'lmaydi
        r = self.r.patch(f'/api/xarajatlar/{self.x.id}/', {'sana': otgan.isoformat()}, format='json')
        self.assertEqual(r.status_code, 409)

    def test_boshqa_salon_xarajati_topilmaydi(self):
        salon2, _x, _k = salon_yarat('boshqa')
        rahbar2 = Xodim.objects.create(salon=salon2, ism='R2', rol=Xodim.Rol.RAHBAR)
        self.assertEqual(self.api(rahbar2).patch(f'/api/xarajatlar/{self.x.id}/', {'summa': 1}, format='json').status_code, 404)


class ModdaNomiTests(Base):
    def test_nom_ozgaradi_va_takror_rad_etiladi(self):
        m = XarajatModdasi.objects.create(salon=self.salon, nomi='Gul')
        XarajatModdasi.objects.create(salon=self.salon, nomi='Suv')
        r = self.r.patch(f'/api/xarajat-moddalari/{m.id}/', {'nomi': 'Gullar'}, format='json')
        self.assertEqual((r.status_code, r.json()['nomi']), (200, 'Gullar'))
        self.assertEqual(self.r.patch(f'/api/xarajat-moddalari/{m.id}/', {'nomi': 'suv'}, format='json').status_code, 409)
        self.assertEqual(self.r.patch(f'/api/xarajat-moddalari/{m.id}/', {'nomi': 'Reklama'}, format='json').status_code, 409)

    def test_nom_rad_etilsa_faol_ham_ozgarmaydi(self):
        # Avval «faol» saqlanib, keyin nom rad etilardi: javob 409, lekin modda nofaol bo'lib qolardi
        m = XarajatModdasi.objects.create(salon=self.salon, nomi='Gul')
        XarajatModdasi.objects.create(salon=self.salon, nomi='Suv')
        for nomi, kod in (('suv', 409), ('   ', 400)):
            r = self.r.patch(f'/api/xarajat-moddalari/{m.id}/', {'faol': False, 'nomi': nomi}, format='json')
            self.assertEqual(r.status_code, kod)
            m.refresh_from_db()
            self.assertEqual((m.faol, m.nomi), (True, 'Gul'))


class KategoriyaTests(Base):
    def test_nom_ozgartirish(self):
        r = self.r.patch(f'/api/kategoriyalar/{self.kat.id}/', {'nomi': 'Yangi nom'}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.kat.refresh_from_db()
        self.assertEqual(self.kat.nomi, 'Yangi nom')
        self.assertEqual(self.m.patch(f'/api/kategoriyalar/{self.kat.id}/', {'nomi': 'X'}, format='json').status_code, 403)

    def test_takror_nom_rad_etiladi(self):
        Kategoriya.objects.create(salon=self.salon, nomi='Ikkinchi')
        self.assertEqual(self.r.patch(f'/api/kategoriyalar/{self.kat.id}/', {'nomi': 'Ikkinchi'}, format='json').status_code, 409)

    def test_bosh_kategoriya_ochadi_libosli_ochmaydi(self):
        bosh = Kategoriya.objects.create(salon=self.salon, nomi="Bo'sh")
        self.assertEqual(self.r.delete(f'/api/kategoriyalar/{bosh.id}/').status_code, 204)
        libos_yarat(self.salon, self.kat, 'A1')
        self.assertEqual(self.r.delete(f'/api/kategoriyalar/{self.kat.id}/').status_code, 409)
        self.assertTrue(Kategoriya.objects.filter(id=self.kat.id).exists())

    def test_promokod_cheklangan_kategoriya_ochmaydi(self):
        """Promokod faqat shu kategoriyaga cheklangan bo'lsa, kategoriya o'chganda cheklov ham yo'qolib, kod hamma
        liboslarga amal qilib qolardi. Faol (yoki to'xtatilgan) kod bor ekan — o'chmaydi. Arxivdagi kod ham «Yoqish» bilan
        qaytadi (536): faqat shu kategoriyaga cheklangan bo'lsa — o'chmaydi; boshqa kategoriyalar ham bo'lsa — cheklov
        torayadi, o'chadi."""
        from apps.orders.models import Promokod
        bosh = Kategoriya.objects.create(salon=self.salon, nomi='Kostyum')
        p = Promokod.objects.create(salon=self.salon, kod='KOSTYUM10', qiymat=10)
        p.kategoriyalar.set([bosh])
        r = self.r.delete(f'/api/kategoriyalar/{bosh.id}/')
        self.assertEqual(r.status_code, 409, r.content)
        self.assertIn('KOSTYUM10', r.json()['detail'])
        self.assertTrue(Kategoriya.objects.filter(id=bosh.id).exists())
        Promokod.objects.filter(id=p.id).update(holat=Promokod.Holat.ARXIV)
        r = self.r.delete(f'/api/kategoriyalar/{bosh.id}/')
        self.assertEqual(r.status_code, 409, r.content)
        self.assertIn('KOSTYUM10', r.json()['detail'])
        self.assertTrue(Kategoriya.objects.filter(id=bosh.id).exists())
        # arxivdagi kod yana bir kategoriyaga cheklangan — o'chirish cheklovni faqat toraytiradi
        p.kategoriyalar.add(self.kat)
        self.assertEqual(self.r.delete(f'/api/kategoriyalar/{bosh.id}/').status_code, 204)
        self.assertEqual(list(p.kategoriyalar.all()), [self.kat])


class TayyorChegirmaTests(Base):
    def test_qoshish_ozgartirish_nofaol_qilish(self):
        r = self.r.post('/api/tayyor-chegirmalar/', {'nomi': 'Doimiy mijoz', 'foiz': '10'}, format='json')
        self.assertEqual(r.status_code, 201, r.content)
        tid = r.json()['id']
        r = self.r.patch(f'/api/tayyor-chegirmalar/{tid}/', {'nomi': 'Doimiy', 'foiz': None, 'summa': 100_000}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        t = TayyorChegirma.objects.get(id=tid)
        self.assertEqual((t.nomi, t.foiz, t.summa), ('Doimiy', None, 100_000))
        self.assertEqual(self.r.patch(f'/api/tayyor-chegirmalar/{tid}/', {'faol': False}, format='json').status_code, 200)
        self.assertEqual(self.m.get('/api/tayyor-chegirmalar/').json(), [])            # sotuvchi nofaolni ko'rmaydi
        self.assertEqual(len(self.r.get('/api/tayyor-chegirmalar/?hammasi=1').json()), 1)

    def test_foiz_va_summa_birga_bolmaydi(self):
        t = TayyorChegirma.objects.create(salon=self.salon, nomi='A', foiz=5)
        self.assertEqual(self.r.patch(f'/api/tayyor-chegirmalar/{t.id}/', {'summa': 1000}, format='json').status_code, 409)
        self.assertEqual(self.m.patch(f'/api/tayyor-chegirmalar/{t.id}/', {'nomi': 'B'}, format='json').status_code, 403)


class XodimIsmiTests(Base):
    def test_ism_ozgaradi_takror_ism_rad_etiladi(self):
        r = self.r.patch(f'/api/xodimlar-boshqaruv/{self.malika.id}/', {'ism': ' Malika Karimova '}, format='json')
        self.assertEqual((r.status_code, r.json()['ism']), (200, 'Malika Karimova'))
        self.assertEqual(self.r.patch(f'/api/xodimlar-boshqaruv/{self.malika.id}/', {'ism': 'rahbar'}, format='json').status_code, 409)


class TarifTests(TestCase):
    def setUp(self):
        admin = PlatformaAdmini(login='egasi')
        admin.set_parol('juda-uzun-parol')
        admin.save()
        self.c = APIClient()
        self.c.credentials(HTTP_AUTHORIZATION='Bearer ' + make_platform_token(admin))
        self.t = Tarif.objects.create(nomi='Start', oylik_narx=100, xodim_limit=3)

    def test_ozgartirish(self):
        r = self.c.patch(f'/api/platforma/tariflar/{self.t.id}/', {'nomi': 'Start+', 'xodim_limit': 5}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.t.refresh_from_db()
        self.assertEqual((self.t.nomi, self.t.xodim_limit), ('Start+', 5))

    def test_salonli_tarif_yopilmaydi_bosh_tarif_yopiladi(self):
        salon, _x, _k = salon_yarat()
        salon.tarif = self.t
        salon.save(update_fields=['tarif'])
        self.assertEqual(self.c.patch(f'/api/platforma/tariflar/{self.t.id}/', {'faol': False}, format='json').status_code, 409)
        salon.tarif = None
        salon.save(update_fields=['tarif'])
        self.assertEqual(self.c.patch(f'/api/platforma/tariflar/{self.t.id}/', {'faol': False}, format='json').status_code, 200)
        self.assertEqual(self.c.get('/api/platforma/tariflar/').json(), [])

    def test_salon_xodimi_tarifni_ozgartira_olmaydi(self):
        salon, xodim, _k = salon_yarat()
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION='Bearer ' + make_staff_token(xodim))
        self.assertIn(c.patch(f'/api/platforma/tariflar/{self.t.id}/', {'nomi': 'X'}, format='json').status_code, (401, 403))


class PnlInvestitsiyaTests(Base):
    def test_investitsiya_va_qoplash(self):
        from apps.cash.models import Tolov
        from apps.cash.services import tolov_qabul
        from apps.orders.services import zakaz_yaratish
        a = libos_yarat(self.salon, self.kat, 'A', ijara_narxi=2_000_000, tannarx=8_000_000)
        libos_yarat(self.salon, self.kat, 'B', ijara_narxi=1_000_000, tannarx=2_000_000)
        libos_yarat(self.salon, self.kat, 'C', ijara_narxi=1_000_000)  # tannarxsiz — investitsiyaga kirmaydi
        bugun = timezone.localdate()
        smena_ochish(salon=self.salon, xodim=self.malika, boshlangich_qoldiq=0)
        z = zakaz_yaratish(salon=self.salon, xodim=self.malika, telefon='+998901', olib_ketish=bugun + timedelta(days=2),
                           qaytarish=bugun + timedelta(days=3), libos_idlari=[a.id])
        tolov_qabul(salon=self.salon, xodim=self.malika, tur=Tolov.Tur.AVANS, summa=1_000_000, zakaz=z)
        tolov_qabul(salon=self.salon, xodim=self.malika, tur=Tolov.Tur.QOLDIQ, summa=1_000_000, zakaz=z)  # to'liq to'langan
        r = reports.foyda_zarar(self.salon, bugun.year, bugun.month)
        self.assertEqual((r['investitsiya'], r['investitsiya_qoplagan'], r['qoplash_foiz']), (10_000_000, 2_000_000, 20.0))

    def test_liboslarsiz_salonda_foiz_bosh(self):
        bugun = timezone.localdate()
        r = reports.foyda_zarar(self.salon, bugun.year, bugun.month)
        self.assertEqual((r['investitsiya'], r['qoplash_foiz']), (0, None))
