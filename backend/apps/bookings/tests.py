from datetime import date

from django.db import IntegrityError, transaction
from django.test import TestCase
from rest_framework.test import APIClient

from apps.catalog.models import Kategoriya, Libos
from apps.tenants.auth import make_staff_token
from apps.tenants.models import Salon, Xodim

from .models import Bron
from .services import BandlikXatosi, bosh_liboslar, bron_oraliq, bron_qilish


def salon_yarat(login='ezaz'):
    salon = Salon.objects.create(nomi=login.upper(), login=login, holat=Salon.Holat.FAOL)
    salon.set_parol('parol'); salon.save()
    xodim = Xodim.objects.create(salon=salon, ism='Malika')
    xodim.set_pin('1234'); xodim.save()
    kat = Kategoriya.objects.create(salon=salon, nomi='Milliy')
    return salon, xodim, kat


def libos_yarat(salon, kat, artikul='A1', **kw):
    return Libos.objects.create(salon=salon, kategoriya=kat, artikul=artikul, nomi=f'Libos {artikul}', **kw)


class BandlikTests(TestCase):
    def setUp(self):
        self.salon, self.xodim, self.kat = salon_yarat()
        self.a = libos_yarat(self.salon, self.kat, 'A')

    def bron(self, dan, gacha, libos=None):
        return bron_qilish(salon=self.salon, libos=libos or self.a, olib_ketish=dan,
                           qaytarish=gacha, xodim=self.xodim)

    def test_s01_band_libos_royxatda_yoq(self):
        self.bron(date(2026, 11, 10), date(2026, 11, 12))
        bosh = [l for l, _ in bosh_liboslar(self.salon, date(2026, 11, 11), date(2026, 11, 11))]
        self.assertNotIn(self.a, bosh)

    def test_s02_bufer_kun(self):
        self.bron(date(2026, 11, 10), date(2026, 11, 12))
        r13 = [l for l, _ in bosh_liboslar(self.salon, date(2026, 11, 13), date(2026, 11, 13))]
        r14 = [l for l, _ in bosh_liboslar(self.salon, date(2026, 11, 14), date(2026, 11, 14))]
        self.assertNotIn(self.a, r13)
        self.assertIn(self.a, r14)

    def test_s27_bandlarni_korsatish(self):
        self.bron(date(2026, 11, 10), date(2026, 11, 12))
        res = bosh_liboslar(self.salon, date(2026, 11, 11), date(2026, 11, 11), bandlarni_korsat=True)
        self.assertEqual([(l.id, band) for l, band in res], [(self.a.id, True)])

    def test_qidiruv_tanlangan_libosni_chiqarmaydi_tanlov_qidiruvsiz_tekshiriladi(self):
        # (408) Yangi zakaz ekrani tanlovni shu natija bo'yicha tekshiradi: qidiruvda tanlangan libos yo'q bo'ladi,
        # shuning uchun ekran tanlovni qidiruvsiz ro'yxat bo'yicha tekshiradi — u yerda o'z qulfi bilan bo'sh chiqadi
        from .services import qulflash
        b = libos_yarat(self.salon, self.kat, 'B205')
        dan, gacha = date(2026, 12, 1), date(2026, 12, 2)
        qulflash(salon=self.salon, libos=self.a, olib_ketish=dan, qaytarish=gacha, xodim=self.xodim)
        qidiruv = [l.id for l, _ in bosh_liboslar(self.salon, dan, gacha, xodim=self.xodim, q='B205')]
        self.assertEqual(qidiruv, [b.id])
        toliq = {l.id: (band, l.qulflangan) for l, band in bosh_liboslar(self.salon, dan, gacha, xodim=self.xodim)}
        self.assertEqual(toliq[self.a.id], (False, False))

    def test_tozalashdagi_va_tamirdagi_libos_chiqmaydi(self):
        libos_yarat(self.salon, self.kat, 'T', holat=Libos.Holat.TOZALASHDA)
        libos_yarat(self.salon, self.kat, 'R', holat=Libos.Holat.TAMIRDA)
        bosh = [l.artikul for l, _ in bosh_liboslar(self.salon, date(2026, 12, 1), date(2026, 12, 2))]
        self.assertEqual(bosh, ['A'])

    def test_kategoriya_bufer_kuni(self):
        self.kat.bufer_kun = 3; self.kat.save()
        oraliq = bron_oraliq(Libos.objects.get(id=self.a.id), date(2026, 11, 10), date(2026, 11, 12))
        self.assertEqual(oraliq.upper, date(2026, 11, 15))  # 12-noyabr + 3 bufer kun, chegara kiradi

    def test_ikki_marta_bron_servisda_rad_etiladi(self):
        self.bron(date(2026, 11, 10), date(2026, 11, 12))
        with self.assertRaises(BandlikXatosi):
            self.bron(date(2026, 11, 12), date(2026, 11, 14))

    def test_ikki_marta_bron_bazada_ham_rad_etiladi(self):
        """Servisni chetlab o'tganda ham ExclusionConstraint to'xtatadi (S03 yakuniy himoya)."""
        oraliq = bron_oraliq(self.a, date(2026, 11, 10), date(2026, 11, 12))
        Bron.objects.create(salon=self.salon, libos=self.a, oraliq=oraliq)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Bron.objects.create(salon=self.salon, libos=self.a, oraliq=oraliq)

    def test_muddati_otgan_vaqtinchalik_bron_libosni_bosatadi(self):
        from datetime import timedelta
        from django.utils import timezone
        b = self.bron(date(2026, 11, 10), date(2026, 11, 12))
        Bron.objects.filter(id=b.id).update(muddati=timezone.now() - timedelta(minutes=1))
        bosh = [l for l, _ in bosh_liboslar(self.salon, date(2026, 11, 11), date(2026, 11, 11))]
        self.assertIn(self.a, bosh)
        self.bron(date(2026, 11, 11), date(2026, 11, 13))  # qayta bron qilsa bo'ladi

    def test_sorovlar_soni_libos_soniga_bogliq_emas(self):
        """Ro'yxat har libosga alohida so'rov yubormaydi (yuzlab libosda sekin edi)."""
        from django.db import connection
        from django.test.utils import CaptureQueriesContext

        def sana():
            with CaptureQueriesContext(connection) as c:
                bosh_liboslar(self.salon, date(2026, 11, 11), date(2026, 11, 11), True, self.xodim)
            return len(c)
        self.bron(date(2026, 11, 10), date(2026, 11, 12))
        oldin = sana()
        for i in range(5):
            l = libos_yarat(self.salon, self.kat, f'N{i}')
            self.bron(date(2026, 11, 10), date(2026, 11, 12), libos=l)
            self.bron(date(2026, 11, 14), date(2026, 11, 15), libos=l)
        self.assertEqual(sana(), oldin)

    def test_har_libos_oz_buferi_bilan(self):
        """Bir martada olingan bronlar har libosning o'z buferi bilan tekshiriladi."""
        b = libos_yarat(self.salon, self.kat, 'B', bufer_kun=0)
        self.bron(date(2026, 11, 10), date(2026, 11, 12))
        self.bron(date(2026, 11, 10), date(2026, 11, 12), libos=b)
        bosh = [l.artikul for l, _ in bosh_liboslar(self.salon, date(2026, 11, 13), date(2026, 11, 13))]
        self.assertEqual(bosh, ['B'])  # A ning buferi 1 kun, B niki 0

    def test_eng_yaqin_bosh_ketma_ket_bronlardan_keyin(self):
        self.bron(date(2026, 11, 10), date(2026, 11, 12))   # bufer bilan 13 gacha
        self.bron(date(2026, 11, 14), date(2026, 11, 15))   # 16 gacha
        res = bosh_liboslar(self.salon, date(2026, 11, 11), date(2026, 11, 11), bandlarni_korsat=True)
        self.assertEqual(res[0][0].eng_yaqin_bosh, date(2026, 11, 17))


class SalonlarAjratilganTests(TestCase):
    """S24: bir salon xodimi boshqa salon ma'lumotini ko'ra olmaydi."""

    def test_boshqa_salon_libosi_bron_qilinmaydi(self):
        salon_a, xodim_a, _ = salon_yarat('a')
        salon_b, _, kat_b = salon_yarat('b')
        libos_b = libos_yarat(salon_b, kat_b, 'B1')
        client = APIClient()
        client.credentials(HTTP_AUTHORIZATION='Bearer ' + make_staff_token(xodim_a))
        r = client.post('/api/bronlar/', {'libos': libos_b.id, 'dan': '2026-11-10', 'gacha': '2026-11-12'},
                        format='json')
        self.assertEqual(r.status_code, 400)
        self.assertFalse(Bron.objects.exists())

    def test_boshqa_salon_liboslari_royxatda_chiqmaydi(self):
        salon_a, xodim_a, _ = salon_yarat('a')
        salon_b, _, kat_b = salon_yarat('b')
        libos_yarat(salon_b, kat_b, 'B1')
        client = APIClient()
        client.credentials(HTTP_AUTHORIZATION='Bearer ' + make_staff_token(xodim_a))
        r = client.get('/api/bronlar/bosh/?dan=2026-11-10&gacha=2026-11-12')
        self.assertEqual(r.json(), [])


class KalendarTests(TestCase):
    """FT-2.6: bandlik kalendari."""

    def setUp(self):
        from apps.orders.services import zakaz_yaratish
        self.salon, self.xodim, self.kat = salon_yarat()
        self.a = libos_yarat(self.salon, self.kat, 'A')
        self.b = libos_yarat(self.salon, self.kat, 'B')
        self.z = zakaz_yaratish(salon=self.salon, xodim=self.xodim, telefon='+998901', fio='Dilnoza',
                                olib_ketish=date(2026, 11, 10), qaytarish=date(2026, 11, 12), libos_idlari=[self.a.id])
        self.c = APIClient()
        self.c.credentials(HTTP_AUTHORIZATION='Bearer ' + make_staff_token(self.xodim))

    def test_bron_zakaz_sanalari_va_bufer_bilan(self):
        r = self.c.get('/api/bronlar/kalendar/?dan=2026-11-01&gacha=2026-11-30').json()
        self.assertEqual([l['artikul'] for l in r], ['A', 'B'])
        self.assertTrue({'rasm', 'olcham'} <= set(r[0]))  # kanvas: libos qatorida surat va o'lcham
        bron = r[0]['bronlar'][0]
        self.assertEqual((bron['dan'], bron['gacha'], bron['band_gacha']), ('2026-11-10', '2026-11-12', '2026-11-13'))
        self.assertEqual((bron['zakaz_raqami'], bron['mijoz'], bron['turi']), (1, 'Dilnoza', 'vaqtinchalik'))
        self.assertEqual(r[1]['bronlar'], [])

    def test_oraliqdan_tashqari_bron_chiqmaydi(self):
        r = self.c.get('/api/bronlar/kalendar/?dan=2026-12-01&gacha=2026-12-31').json()
        self.assertEqual(r[0]['bronlar'], [])
        r = self.c.get('/api/bronlar/kalendar/?dan=2026-11-13&gacha=2026-11-13').json()  # bufer kuni ham band
        self.assertEqual(len(r[0]['bronlar']), 1)

    def test_muddati_otgan_vaqtinchalik_bron_chiqmaydi(self):
        from datetime import timedelta
        from django.utils import timezone
        Bron.objects.update(muddati=timezone.now() - timedelta(minutes=1))
        r = self.c.get('/api/bronlar/kalendar/?dan=2026-11-01&gacha=2026-11-30').json()
        self.assertEqual(r[0]['bronlar'], [])

    def test_kechikkan_libos_bosh_korinmaydi(self):
        """(330) Qaytarish kuni o'tgan, hali mijozdagi libos: kalendar, «Bandlik» hisoboti va bron qilish bir xil javob beradi."""
        from datetime import timedelta
        from django.utils import timezone
        from apps.finance.statistika import bandlik
        from apps.orders.models import Zakaz
        bugun = timezone.localdate()
        kun = lambda n: bugun + timedelta(days=n)
        Bron.objects.filter(zakaz=self.z).update(oraliq=(kun(-6), kun(-3)), turi='mustahkam', muddati=None)
        Zakaz.objects.filter(id=self.z.id).update(olib_ketish=kun(-6), qaytarish=kun(-5 + 1), holat='berildi')
        oraliq = f'/api/bronlar/kalendar/?dan={bugun}&gacha={kun(6)}'
        a = self.c.get(oraliq).json()[0]
        self.assertEqual([(b['gacha'], b['band_gacha'], b['kechikkan']) for b in a['bronlar']], [(str(bugun), str(kun(1)), True)])
        self.assertEqual(a['bufer'], 1)
        self.assertEqual(bandlik(self.salon, bugun, kun(6))['jami'][1], 2)  # bugun va tozalash kuni
        # kalendardagi birinchi bo'sh kun — haqiqatan bron qilinadigan birinchi kun
        with self.assertRaises(BandlikXatosi):
            bron_qilish(salon=self.salon, libos=self.a, olib_ketish=kun(1), qaytarish=kun(2), xodim=self.xodim)
        # (337) tanlashning o'zida ham aytiladi: avval libos qulflanib, xato faqat zakaz saqlanganda chiqardi
        tanla = lambda d, g: self.c.post('/api/bronlar/qulf/', {'libos': self.a.id, 'dan': str(d), 'gacha': str(g)}, format='json')
        r = tanla(kun(1), kun(2))
        self.assertEqual(r.status_code, 409)
        self.assertIn('hali mijozdan qaytmagan', r.json()['detail'])
        self.assertEqual(tanla(kun(2), kun(3)).status_code, 201)
        Libos.objects.filter(id=self.a.id).update(holat='sotildi')  # ro'yxat ochiq turganda sotilgan
        self.assertEqual(tanla(kun(20), kun(21)).status_code, 409)
        Libos.objects.filter(id=self.a.id).update(holat='bosh')
        bron_qilish(salon=self.salon, libos=self.a, olib_ketish=kun(2), qaytarish=kun(3), xodim=self.xodim)
        # keyingi mijozning kuni kechikkan zakazga qo'shilib ketmaydi
        Bron.objects.filter(zakaz=None).update(oraliq=(kun(1), kun(4)))
        a = self.c.get(oraliq).json()[0]
        self.assertEqual([(b['dan'], b['band_gacha']) for b in a['bronlar']], [(str(kun(-6)), str(bugun)), (str(kun(1)), str(kun(3)))])
        self.assertEqual(bandlik(self.salon, bugun, kun(6))['jami'][1], 4)

    def test_kechikkan_libos_va_dona_arxiv_sotuv_tamirga_otmaydi(self):
        """(331) Bron muddati tugagan bo'lsa ham libos va dona mijozda — ustidan boshqa holat yozilmaydi."""
        from datetime import timedelta
        from django.utils import timezone
        from apps.catalog.dona_tamir import donani_tamirga_berish
        from apps.catalog.services import KatalogXatosi, aksessuar_qoshish, aksessuarni_ozgartirish, libosni_ozgartirish
        from apps.catalog.views_aksessuar import dona_bandligi
        from apps.orders.models import Zakaz, ZakazAksessuar
        from .models import AksessuarBron
        Xodim.objects.filter(id=self.xodim.id).update(rol='rahbar'); self.xodim.refresh_from_db()
        akat = Kategoriya.objects.create(salon=self.salon, nomi='Fata', turi='aksessuar')
        fata = aksessuar_qoshish(salon=self.salon, xodim=self.xodim, nomi='Fata', kod='ft', kategoriya=akat, tannarx=1)
        dona = fata.donalar.get()
        kun = lambda n: timezone.localdate() + timedelta(days=n)
        ZakazAksessuar.objects.create(salon=self.salon, zakaz=self.z, dona=dona, narx=0)
        AksessuarBron.objects.create(salon=self.salon, zakaz=self.z, dona=dona, oraliq=(kun(-6), kun(-3)), turi='mustahkam')
        Bron.objects.filter(zakaz=self.z).update(oraliq=(kun(-6), kun(-3)), turi='mustahkam', muddati=None)
        Zakaz.objects.filter(id=self.z.id).update(olib_ketish=kun(-6), qaytarish=kun(-4), holat='berildi')
        for holat in ('sotildi', 'arxiv', 'hisobdan_chiqarildi'):
            with self.assertRaises(KatalogXatosi):
                libosni_ozgartirish(salon=self.salon, rahbar=self.xodim, libos=self.a, holat=holat)
        with self.assertRaises(KatalogXatosi):
            donani_tamirga_berish(salon=self.salon, xodim=self.xodim, dona=dona, ish_turi='x')
        with self.assertRaises(KatalogXatosi):
            aksessuarni_ozgartirish(salon=self.salon, rahbar=self.xodim, aksessuar=fata, holat='arxiv')
        self.assertEqual(self.c.patch(f'/api/donalar/{dona.id}/', {'holat': 'arxiv'}, format='json').status_code, 409)
        self.assertEqual(dona_bandligi([dona])[dona.id]['turi'], 'mijozda')  # ro'yxatda «bo'sh» emas
        Zakaz.objects.filter(id=self.z.id).update(holat='yopildi')  # qaytgach — mumkin
        libosni_ozgartirish(salon=self.salon, rahbar=self.xodim, libos=self.a, holat='arxiv')
        donani_tamirga_berish(salon=self.salon, xodim=self.xodim, dona=dona, ish_turi='x')

    def test_kech_qaytgan_kunlar_hisobotda_qoladi(self):
        from datetime import timedelta
        from django.utils import timezone
        from apps.finance.statistika import bandlik
        from apps.orders.models import QaytarishAkti, Zakaz
        bugun = timezone.localdate()
        kun = lambda n: bugun + timedelta(days=n)
        Bron.objects.filter(zakaz=self.z).update(oraliq=(kun(-10), kun(-7)), turi='mustahkam', muddati=None)
        Zakaz.objects.filter(id=self.z.id).update(olib_ketish=kun(-10), qaytarish=kun(-9 + 1), holat='yopildi')
        QaytarishAkti.objects.create(salon=self.salon, zakaz=self.z, sana=kun(-5), xodim=self.xodim)
        self.assertEqual(bandlik(self.salon, kun(-10), bugun)['jami'][1], 7)  # -10…-5 mijozda, -4 tozalash
        r = self.c.get(f'/api/bronlar/kalendar/?dan={kun(-5)}&gacha={bugun}').json()[0]['bronlar']
        self.assertEqual([(b['gacha'], b['band_gacha'], b['kechikkan']) for b in r], [(str(kun(-5)), str(kun(-4)), False)])

    def test_notogri_oraliq_va_boshqa_salon(self):
        self.assertEqual(self.c.get('/api/bronlar/kalendar/?dan=2026-11-30&gacha=2026-11-01').status_code, 400)
        self.assertEqual(self.c.get('/api/bronlar/kalendar/?dan=2026-01-01&gacha=2026-12-31').status_code, 400)
        _, xodim_b, _ = salon_yarat('b')
        c = APIClient(); c.credentials(HTTP_AUTHORIZATION='Bearer ' + make_staff_token(xodim_b))
        self.assertEqual(c.get('/api/bronlar/kalendar/?dan=2026-11-01&gacha=2026-11-30').json(), [])
