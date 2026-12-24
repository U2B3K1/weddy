from datetime import date, datetime, timedelta
from unittest import mock

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.bookings.tests import libos_yarat, salon_yarat
from apps.cash.models import Tolov
from apps.cash.services import KassaXatosi, smena_ochish, smenaga_qoshilish, tolov_qabul
from apps.catalog.models import Libos
from apps.orders.models import Mijoz, QaytarishAkti, Zakaz
from apps.orders.services import zakaz_yaratish
from apps.tenants.auth import make_staff_token
from apps.tenants.models import Salon, Xodim

from . import reports
from .models import Xarajat, YopilganOy
from .services import XarajatXatosi, xarajat_kiritish, xarajat_qarori


def vaqt(y, m, d):
    return timezone.make_aware(datetime(y, m, d, 12, 0))


class FinanceBase(TestCase):
    def setUp(self):
        self.salon, self.malika, self.kat = salon_yarat()
        self.rahbar = Xodim.objects.create(salon=self.salon, ism='Rahbar', rol=Xodim.Rol.RAHBAR)


class PnlTests(FinanceBase):
    """Ilova C.1 (S14): oktabr, 60 libos (9 600 000, 24 oy), 45 zakaz, 3 sotuvchi."""

    def test_c1_foyda_zarar(self):
        s = self.salon
        Libos.objects.bulk_create([
            Libos(salon=s, kategoriya=self.kat, artikul=f'L{i}', nomi=f'L{i}', tannarx=9_600_000)
            for i in range(60)])
        Libos.objects.filter(salon=s).update(yaratilgan=vaqt(2026, 1, 1))

        smena = smena_ochish(salon=s, xodim=self.malika, boshlangich_qoldiq=0)
        mijoz = Mijoz.objects.create(salon=s, telefon='+998901')

        def tolov(tur, summa, sana, zakaz=None, usul=Tolov.Usul.NAQD):
            t = Tolov.objects.create(salon=s, smena=smena, xodim=self.malika, tur=tur, summa=summa, zakaz=zakaz, usul=usul)
            Tolov.objects.filter(id=t.id).update(vaqt=vaqt(*sana))

        # Kassa usuli: oktabrda kirgan avans va qoldiqlar — 105 000 000 (to'y sanasi va zakaz holatidan qat'i nazar)
        jamilar = [2_333_333] * 44 + [2_333_348]
        self.assertEqual(sum(jamilar), 105_000_000)
        for i, j in enumerate(jamilar, 1):
            z = Zakaz.objects.create(salon=s, raqam=i, mijoz=mijoz, olib_ketish=date(2026, 12, 20),
                                     qaytarish=date(2026, 12, 22), jami=j, holat=Zakaz.Holat.BRON)
            tolov(Tolov.Tur.AVANS, 1_000_000, (2026, 10, 1 + i % 28), z, Tolov.Usul.KARTA if i % 2 else Tolov.Usul.NAQD)
            tolov(Tolov.Tur.QOLDIQ, j - 1_000_000, (2026, 10, 2 + i % 28), z)
        tolov(Tolov.Tur.AVANS, 9_999_999, (2026, 11, 2))  # noyabr — oktabrga kirmaydi
        tolov(Tolov.Tur.AVANS, 7_000_000, (2026, 9, 30))  # sentabr — kirmaydi

        for modda, summa in [('tozalash', 6_750_000), ('tamir', 1_250_000), ('bino', 15_000_000),
                             ('oylik', 15_000_000), ('kommunal', 2_000_000), ('reklama', 6_000_000),
                             ('boshqa', 2_000_000)]:
            xarajat_kiritish(salon=s, xodim=self.rahbar, modda=modda, summa=summa,
                             sana=date(2026, 10, 5))
        # tasdiqlanmagan xarajat hisobga kirmaydi
        t = xarajat_kiritish(salon=s, xodim=self.malika, modda='transport', summa=500_000)
        Xarajat.objects.filter(id=t.id).update(sana=date(2026, 10, 6))  # 6-oktabrda kassadan kiritilgan

        tolov(Tolov.Tur.JARIMA, 1_200_000, (2026, 10, 10))
        # bekor qilingan zakaz: 3 000 000 avans olingan, 2 200 000 qaytarilgan — ushlab qolingan 800 000 tushumda qoladi
        b = Zakaz.objects.create(salon=s, raqam=101, mijoz=mijoz, olib_ketish=date(2026, 10, 30),
                                 qaytarish=date(2026, 11, 1), jami=3_000_000, holat=Zakaz.Holat.BEKOR,
                                 bekor_vaqti=vaqt(2026, 10, 12), ushlab_qolingan_avans=800_000)
        tolov(Tolov.Tur.AVANS, 3_000_000, (2026, 10, 3), b)
        tolov(Tolov.Tur.VOZVRAT, 2_200_000, (2026, 10, 12), b)
        # garov daromad emas
        tolov(Tolov.Tur.ZALOG, 5_000_000, (2026, 10, 14))

        r = reports.foyda_zarar(s, 2026, 10)
        self.assertEqual((r['kirim'], r['qaytarilgan'], r['tushum']), (108_000_000, 2_200_000, 105_800_000))
        self.assertEqual(r['togridan_togri_xarajat'], 8_000_000)
        self.assertEqual(r['yalpi_foyda'], 97_800_000)
        self.assertEqual(r['operatsion_xarajat'], 40_000_000)
        self.assertEqual(r['xarajatlar'], 48_000_000)
        self.assertEqual(r['operatsion_foyda'], 57_800_000)
        self.assertEqual(r['jarimalar'], 1_200_000)
        self.assertNotIn('soliq', r)  # soliq hisoblanmaydi
        self.assertEqual(r['sof_foyda'], 59_000_000)
        self.assertEqual(r['rentabellik'], 55.8)
        self.assertEqual(r['kelgusi_avanslar'], 105_000_000)  # 45 ta zakaz hali «bron» — libos berilmagan
        self.assertEqual(r['tasdiqlanmagan_xarajatlar'], 1)
        # kanvas «Qayerga ketdi»: moddalar nomi bilan, kattasi oldin; jami — kiritilgan xarajatlar
        m = r['xarajat_moddalari']
        self.assertEqual(sum(x['summa'] for x in m), r['xarajatlar'])
        self.assertEqual([x['summa'] for x in m], sorted((x['summa'] for x in m), reverse=True))
        self.assertTrue(all(x['nomi'] for x in m))
        # 12 oylik qator: kirdi − chiqdi = sof foyda
        oyq = next(o for o in reports.oylik_qator(s, 2026, 11) if o['oy'] == '2026-10')
        self.assertEqual((oyq['kirdi'], oyq['kirdi'] - oyq['chiqdi']), (108_000_000 + 1_200_000, r['sof_foyda']))

    def test_s13_tannarxsiz_libos_ogohlantirishi(self):
        libos_yarat(self.salon, self.kat, 'A')  # tannarx kiritilmagan
        libos_yarat(self.salon, self.kat, 'B', tannarx=2_400_000)
        r = reports.foyda_zarar(self.salon, timezone.localdate().year, timezone.localdate().month)
        self.assertEqual(r['tannarxsiz_liboslar'], 1)

    def test_bekor_qilingan_zakaz_tushumga_kirmaydi(self):
        mijoz = Mijoz.objects.create(salon=self.salon, telefon='+998901')
        Zakaz.objects.create(salon=self.salon, raqam=1, mijoz=mijoz, olib_ketish=date(2026, 10, 20),
                             qaytarish=date(2026, 10, 22), jami=1_000_000, holat=Zakaz.Holat.BEKOR,
                             tolangan_sana=date(2026, 10, 3))
        self.assertEqual(reports.foyda_zarar(self.salon, 2026, 10)['tushum'], 0)

    def test_boshqa_salon_ma_lumoti_aralashmaydi(self):
        b, _, kat_b = salon_yarat('b')
        mijoz = Mijoz.objects.create(salon=b, telefon='+998901')
        Zakaz.objects.create(salon=b, raqam=1, mijoz=mijoz, olib_ketish=date(2026, 10, 20),
                             qaytarish=date(2026, 10, 22), jami=5_000_000, tolangan_sana=date(2026, 10, 3))
        self.assertEqual(reports.foyda_zarar(self.salon, 2026, 10)['tushum'], 0)


class LibosXaridiTests(FinanceBase):
    """«Qo'lingizda qolgan pul»: davrda olingan liboslar tannarxi; boshlang'ich katalog (ochilgandan 30 kun) xarid emas."""

    def test_yangi_libos_xaridi_va_boshlangich_katalog(self):
        from apps.catalog.models import Kategoriya
        b = timezone.localdate()
        kat = Kategoriya.objects.create(salon=self.salon, nomi='Xarid')
        libos_yarat(self.salon, kat, 'X1', tannarx=9_000_000)
        libos_yarat(self.salon, kat, 'X2')  # tannarxsiz — hisoblanmaydi
        self.assertEqual(reports.foyda_zarar(self.salon, b.year, b.month)['libos_xaridi'], 0)  # salon yangi — boshlang'ich katalog
        Salon.objects.filter(id=self.salon.id).update(yaratilgan=timezone.now() - timedelta(days=90))
        self.salon.refresh_from_db()
        r = reports.foyda_zarar(self.salon, b.year, b.month)
        self.assertEqual((r['libos_xaridi'], r['libos_xaridi_soni']), (9_000_000, 1))

    def test_aksessuar_partiyasi_ham_xarid(self):
        from apps.catalog.models import Kategoriya, YetkazibBeruvchi
        from apps.catalog.services import aksessuar_qoshish
        from apps.catalog.yetkazib import aksessuar_xaridi_yoz
        b = timezone.localdate()
        Salon.objects.filter(id=self.salon.id).update(yaratilgan=timezone.now() - timedelta(days=90))
        self.salon.refresh_from_db()
        akat = Kategoriya.objects.create(salon=self.salon, nomi='Fata', turi=Kategoriya.Turi.AKSESSUAR)
        aksessuar_qoshish(salon=self.salon, xodim=self.rahbar, nomi='Fata', kod='FT', kategoriya=akat, tannarx=100_000, soni=3)
        toj = aksessuar_qoshish(salon=self.salon, xodim=self.rahbar, nomi='Toj', kod='TJ', kategoriya=akat, tannarx=200_000, soni=2)
        yb = YetkazibBeruvchi.objects.create(salon=self.salon, nomi='Optom')
        # yetkazib beruvchidan olingan partiya o'zi emas, unga to'langan pul hisoblanadi (150 000, qolgani qarz)
        aksessuar_xaridi_yoz(salon=self.salon, rahbar=self.rahbar, partiya=toj.partiyalar.get(), yb=yb, tolandi=150_000)
        self.assertEqual(reports.foyda_zarar(self.salon, b.year, b.month)['libos_xaridi'], 300_000 + 150_000)


class KutilayotganTests(FinanceBase):
    def test_c5_s22_hozirgi_va_kutilayotgan(self):
        """3 000 000 zakaz: 5-oktabrda avans 1 000 000, 20-noyabrda qoldiq 2 000 000."""
        s = self.salon
        a = libos_yarat(s, self.kat, 'A', ijara_narxi=3_000_000)
        smena_ochish(salon=s, xodim=self.malika, boshlangich_qoldiq=0)
        z = zakaz_yaratish(salon=s, xodim=self.malika, telefon='+998901', olib_ketish=date(2026, 11, 20),
                           qaytarish=date(2026, 11, 22), libos_idlari=[a.id])
        t1 = tolov_qabul(salon=s, xodim=self.malika, tur=Tolov.Tur.AVANS, summa=1_000_000, zakaz=z)
        t2 = tolov_qabul(salon=s, xodim=self.malika, tur=Tolov.Tur.QOLDIQ, summa=2_000_000, zakaz=z)
        Tolov.objects.filter(id=t1.id).update(vaqt=vaqt(2026, 10, 5))
        Tolov.objects.filter(id=t2.id).update(vaqt=vaqt(2026, 11, 20))
        Zakaz.objects.filter(id=z.id).update(tolangan_sana=date(2026, 11, 20))

        okt = reports.kutilayotgan_daromad(s, date(2026, 10, 31))
        self.assertEqual((okt['jami'], okt['olingan_avans'], okt['qolgan_summa']),
                         (3_000_000, 1_000_000, 2_000_000))
        # kassa usuli: avans olingan oyda tushum, qoldiq to'langan oyda tushum
        self.assertEqual(reports.foyda_zarar(s, 2026, 10)['tushum'], 1_000_000)

        noy = reports.kutilayotgan_daromad(s, date(2026, 11, 30))
        self.assertEqual(noy['jami'], 0)
        self.assertEqual(reports.foyda_zarar(s, 2026, 11)['tushum'], 2_000_000)

    def test_bekor_qilingan_kutilayotganga_kirmaydi(self):
        s = self.salon
        a = libos_yarat(s, self.kat, 'A', ijara_narxi=3_000_000)
        smena_ochish(salon=s, xodim=self.malika, boshlangich_qoldiq=0)
        z = zakaz_yaratish(salon=s, xodim=self.malika, telefon='+998901',
                           olib_ketish=timezone.localdate() + timedelta(days=40),
                           qaytarish=timezone.localdate() + timedelta(days=42), libos_idlari=[a.id])
        tolov_qabul(salon=s, xodim=self.malika, tur=Tolov.Tur.AVANS, summa=1_000_000, zakaz=z)
        self.assertEqual(len(reports.kutilayotgan_daromad(s, timezone.localdate())['zakazlar']), 1)
        from apps.orders.changes import zakazni_bekor_qilish
        zakazni_bekor_qilish(salon=s, xodim=self.malika, zakaz=z, sabab='x')
        self.assertEqual(reports.kutilayotgan_daromad(s, timezone.localdate())['zakazlar'], [])


class XarajatTests(FinanceBase):
    def test_sotuvchi_xarajati_kassadan_va_tasdiq_kutadi(self):
        with self.assertRaises(KassaXatosi):  # smenasiz kassadan chiqim yo'q
            xarajat_kiritish(salon=self.salon, xodim=self.malika, modda='transport', summa=50_000)
        smena_ochish(salon=self.salon, xodim=self.malika, boshlangich_qoldiq=0)
        x = xarajat_kiritish(salon=self.salon, xodim=self.malika, modda='transport', summa=50_000)
        self.assertEqual((x.holat, x.tolov.tur), ('kutilmoqda', Tolov.Tur.XARAJAT))
        x = xarajat_qarori(salon=self.salon, rahbar=self.rahbar, xarajat=x, tasdiqlash=True)
        self.assertEqual((x.holat, x.tasdiqlagan), ('tasdiqlandi', self.rahbar))
        with self.assertRaises(XarajatXatosi):
            xarajat_qarori(salon=self.salon, rahbar=self.rahbar, xarajat=x, tasdiqlash=False)

    def test_kassadan_xarajat_otgan_sana_bilan_yozilmaydi(self):
        # Pul bugungi kassadan chiqadi: xarajat o'tgan kunga yozilsa, o'sha kun foydasi kamayib, kassa bugun kamayardi —
        # kunlik hisob va kassa bir-biriga mos kelmasdi (tuzatishda ham kassadan xarajat sanasi o'zgarmaydi)
        smena_ochish(salon=self.salon, xodim=self.malika, boshlangich_qoldiq=0)
        kecha = timezone.localdate() - timedelta(days=1)
        with self.assertRaises(XarajatXatosi):
            xarajat_kiritish(salon=self.salon, xodim=self.malika, modda='transport', summa=50_000, sana=kecha)
        self.assertFalse(Tolov.objects.filter(tur=Tolov.Tur.XARAJAT).exists())
        x = xarajat_kiritish(salon=self.salon, xodim=self.malika, modda='transport', summa=50_000,
                             sana=timezone.localdate())
        self.assertEqual(x.sana, timezone.localdate())
        # kassadan bo'lmagan rahbar xarajati o'tgan kunga yozilaveradi
        x = xarajat_kiritish(salon=self.salon, xodim=self.rahbar, modda='transport', summa=10_000, sana=kecha)
        self.assertEqual((x.sana, x.tolov), (kecha, None))

    def test_sotuvchi_xarajati_rahbarga_telegram_xabari(self):
        """Rahbar qarori kerak bo'lgan xarajat — qo'ng'iroqchadan tashqari Telegram xabari ham (rahbar kiritgani — yo'q)."""
        from apps.notify.models import Xabar
        smena_ochish(salon=self.salon, xodim=self.malika, boshlangich_qoldiq=0)
        xarajat_kiritish(salon=self.salon, xodim=self.malika, modda='transport', summa=50_000, izoh='taksi')
        x = Xabar.objects.get(xodim=self.rahbar, tur='xarajat_tasdiq')
        self.assertIn("xarajat kiritdi", x.matn)
        self.assertIn("50 000 so'm (kassadan) · «taksi»", x.matn)
        xarajat_kiritish(salon=self.salon, xodim=self.rahbar, modda='transport', summa=10_000)
        self.assertEqual(Xabar.objects.filter(tur='xarajat_tasdiq').count(), 1)

    def test_sotuvchi_tasdiqlay_olmaydi(self):
        smena_ochish(salon=self.salon, xodim=self.malika, boshlangich_qoldiq=0)
        x = xarajat_kiritish(salon=self.salon, xodim=self.malika, modda='boshqa', summa=1000)
        with self.assertRaises(XarajatXatosi):
            xarajat_qarori(salon=self.salon, rahbar=self.malika, xarajat=x, tasdiqlash=True)

    def test_rahbar_xarajati_darhol_tasdiqlangan_kassasiz(self):
        x = xarajat_kiritish(salon=self.salon, xodim=self.rahbar, modda='bino', summa=15_000_000)
        self.assertEqual((x.holat, x.tolov), ('tasdiqlandi', None))

    def test_notogri_kiritish(self):
        with self.assertRaises(XarajatXatosi):
            xarajat_kiritish(salon=self.salon, xodim=self.rahbar, modda='yo\'q', summa=1)
        with self.assertRaises(XarajatXatosi):
            xarajat_kiritish(salon=self.salon, xodim=self.rahbar, modda='bino', summa=0)


class FinanceAPITests(FinanceBase):
    def api(self, xodim):
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION='Bearer ' + make_staff_token(xodim))
        return c

    def test_api_oqimi(self):
        smena_ochish(salon=self.salon, xodim=self.malika, boshlangich_qoldiq=0)
        sotuvchi, rahbar = self.api(self.malika), self.api(self.rahbar)
        r = sotuvchi.post('/api/xarajatlar/', {'modda': 'tozalash', 'summa': 100_000}, format='json')
        self.assertEqual((r.status_code, r.json()['holat']), (201, 'kutilmoqda'))
        xid = r.json()['id']
        rahbar.post('/api/xarajatlar/', {'modda': 'bino', 'summa': 5_000_000}, format='json')
        self.assertEqual(len(sotuvchi.get('/api/xarajatlar/').json()), 1)  # faqat o'zinikini
        self.assertEqual(len(rahbar.get('/api/xarajatlar/').json()), 2)
        self.assertEqual(sotuvchi.post(f'/api/xarajatlar/{xid}/qaror/', {'qaror': 'tasdiq'},
                                       format='json').status_code, 403)
        self.assertEqual(rahbar.post(f'/api/xarajatlar/{xid}/qaror/', {'qaror': 'tasdiq'},
                                     format='json').json()['holat'], 'tasdiqlandi')

    def test_hisobotlar_faqat_rahbarga(self):
        self.assertEqual(self.api(self.malika).get('/api/hisobotlar/pnl/').status_code, 403)
        self.assertEqual(self.api(self.malika).get('/api/hisobotlar/kutilayotgan/').status_code, 403)
        r = self.api(self.rahbar).get('/api/hisobotlar/pnl/?oy=2026-10')
        self.assertEqual((r.status_code, r.json()['sof_foyda']), (200, 0))
        self.assertEqual(self.api(self.rahbar).get('/api/hisobotlar/pnl/?oy=xato').status_code, 400)
        self.assertEqual(self.api(self.rahbar).get('/api/hisobotlar/kutilayotgan/').status_code, 200)



class OyniYopishTests(FinanceBase):
    """FT-18.4, FT-18.6 (S13), 335."""

    def api(self, xodim):
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION='Bearer ' + make_staff_token(xodim))
        return c

    def yop(self, yil, oy):
        from .services import oyni_yopish
        return oyni_yopish(salon=self.salon, yil=yil, oy=oy)

    def test_tannarxsiz_libos_yopishni_toxtatmaydi(self):
        """(335) Oyni tizim yopadi: tannarxsiz libos to'siq emas, keyin kiritilgan tannarx birinchi ochiq oyga yoziladi."""
        libos_yarat(self.salon, self.kat, 'A')
        c = self.api(self.rahbar)
        for usul in (c.post, c.delete):  # qo'lda yopish va qayta ochish yo'q
            self.assertEqual(usul('/api/hisobotlar/oyni-yopish/', {'oy': '2026-09'}, format='json').status_code, 405)
        r = c.get('/api/hisobotlar/pnl/?oy=2026-09').json()
        self.assertEqual((r['yopilgan'], bool(r['yopiladi'])), (False, True))
        self.yop(2026, 9)
        r = c.get('/api/hisobotlar/pnl/?oy=2026-09').json()
        self.assertEqual((r['yopilgan'], r['yopiladi']), (True, None))
        self.assertFalse(c.get('/api/hisobotlar/pnl/?oy=2026-08').json()['yopilgan'])

    def test_tannarx_tuzatilsa_yopilgan_oy_xaridi_ozgarmaydi(self):
        """(333, 335) Yopilgan oy raqami o'zgarmaydi, farq birinchi ochiq oyga bir marta o'tadi va u yopilganda ham qoladi."""
        from datetime import datetime, timedelta

        kun = timezone.make_aware(datetime(2026, 9, 10, 12))
        Salon.objects.filter(id=self.salon.id).update(yaratilgan=kun - timedelta(days=200))  # boshlang'ich katalog davri emas
        self.salon.refresh_from_db()
        libos = libos_yarat(self.salon, self.kat, 'A')
        Libos.objects.filter(id=libos.id).update(tannarx=2_400_000, yaratilgan=kun)
        c = self.api(self.rahbar)

        def holat(oy='2026-09'):
            return c.get(f'/api/hisobotlar/pnl/?oy={oy}').json()['libos_xaridi']
        self.assertEqual(holat(), 2_400_000)
        self.yop(2026, 9)
        self.assertEqual(holat('2026-10'), 0)
        r = c.patch(f'/api/liboslar/{libos.id}/', {'tannarx': 4_200_000}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        libos.refresh_from_db()
        self.assertEqual((libos.tannarx, holat()), (4_200_000, 2_400_000))
        # (334) o'zgartirishdan oldingi izoh: libos puli qaysi oyda va u yopilganmi; qayta ochilsa raqam qancha bo'ladi
        r = c.post('/api/liboslar/xarid-oylari/', {'idlar': [libos.id]}, format='json')
        self.assertEqual(r.json(), {str(libos.id): {'oy': '2026-09', 'yopilgan': True, 'farq_oyi': '2026-10', 'xaridda': False}})
        okt = c.get('/api/hisobotlar/pnl/?oy=2026-10').json()
        self.assertEqual((okt['libos_xaridi'], okt['xarid_otgan']), (1_800_000, 1_800_000))
        self.assertEqual(self.api(self.malika).post('/api/liboslar/xarid-oylari/', {'idlar': [libos.id]}, format='json').status_code, 403)
        with mock.patch('django.utils.timezone.now', lambda: timezone.make_aware(datetime(2026, 11, 7, 12))):
            self.yop(2026, 10)
            self.assertEqual((holat(), holat('2026-10'), holat('2026-11')), (2_400_000, 1_800_000, 0))
            c.patch(f'/api/liboslar/{libos.id}/', {'tannarx': 4_000_000}, format='json')  # kamaysa — manfiy farq
            self.assertEqual((holat(), holat('2026-10'), holat('2026-11')), (2_400_000, 1_800_000, -200_000))

    def test_tugamagan_oy_va_ikki_marta_yopish(self):
        from .services import oyni_yopish
        b = timezone.localdate()
        with self.assertRaisesMessage(XarajatXatosi, 'Tugamagan'):
            oyni_yopish(salon=self.salon, rahbar=self.rahbar, yil=b.year, oy=b.month)
        self.assertIsNotNone(oyni_yopish(salon=self.salon, yil=2026, oy=8))
        self.assertIsNone(oyni_yopish(salon=self.salon, yil=2026, oy=8))  # ikkinchi marta — hech narsa o'zgarmaydi
        self.assertEqual(YopilganOy.objects.filter(salon=self.salon).count(), 1)

    def test_yopilgandan_keyin_tasdiqlangan_xarajat_bugunga_yoziladi(self):
        """(335) Oy xarajat tasdig'ini kutmaydi: keyin tasdiqlansa, yopilgan oy emas, bugungi oy foydasi kamayadi."""
        from .reports import foyda_zarar
        smena_ochish(salon=self.salon, xodim=self.malika, boshlangich_qoldiq=0)
        x, rad = (xarajat_kiritish(salon=self.salon, xodim=self.malika, modda='transport', summa=s) for s in (1000, 700))
        # 5-avgustda kassadan kiritilgan va tasdiq kutib qolgan (kassadan xarajat faqat bugungi sana bilan yoziladi)
        Xarajat.objects.filter(id__in=(x.id, rad.id)).update(sana=date(2026, 8, 5))
        y = self.yop(2026, 8)
        xarajat_qarori(salon=self.salon, rahbar=self.rahbar, xarajat=x, tasdiqlash=True)
        xarajat_qarori(salon=self.salon, rahbar=self.rahbar, xarajat=rad, tasdiqlash=False)
        x.refresh_from_db(), rad.refresh_from_db()
        self.assertEqual((x.sana, rad.sana), (timezone.localdate(), date(2026, 8, 5)))
        self.assertIn('asl sanasi 05.08.2026', x.izoh)
        self.assertEqual((y.hisobot['xarajatlar'], foyda_zarar(self.salon, 2026, 8)['xarajatlar']), (0, 0))
        self.assertEqual(foyda_zarar(self.salon, 2026, 10)['xarajatlar'], 1000)

    def test_tuzatish(self):
        """(335) Yopilgan oydagi xato: summa va sabab bilan yoziladi, bugungi oyga kiradi, yopilgan oy o'zgarmaydi."""
        from . import reports
        c, yol = self.api(self.rahbar), '/api/hisobotlar/tuzatish/'
        d = {'oy': '2026-08', 'summa': -250_000, 'sabab': 'Ikki marta yozilgan avans'}
        r = c.post(yol, d, format='json')
        self.assertEqual((r.status_code, 'hali yopilmagan' in r.json()['detail']), (409, True))
        self.yop(2026, 8)
        self.assertEqual(self.api(self.malika).post(yol, d, format='json').status_code, 403)
        for xato in ({'summa': 0}, {'sabab': '   '}, {'sabab': ''}, {'oy': 'x'}):
            self.assertIn(c.post(yol, {**d, **xato}, format='json').status_code, (400, 409))
        self.assertEqual(c.post(yol, d, format='json').status_code, 201)
        self.assertEqual(c.post(yol, {**d, 'summa': 40_000, 'sabab': 'Yozilmagan jarima'}, format='json').status_code, 201)
        avg, okt = (c.get(f'/api/hisobotlar/pnl/?oy={o}').json() for o in ('2026-08', '2026-10'))
        self.assertEqual((avg['sof_foyda'], avg['tuzatish'], [t['summa'] for t in avg['keyingi_tuzatishlar']]), (0, 0, [40_000, -250_000]))
        self.assertEqual((okt['sof_foyda'], okt['tuzatish'], okt['keyingi_tuzatishlar']), (-210_000, -210_000, []))
        t = c.get('/api/hisobotlar/pnl/tafsilot/?oy=2026-10&qator=tuzatish').json()
        self.assertEqual((t['jami'], len(t['qatorlar'])), (-210_000, 2))
        q = {x['oy']: x for x in reports.oylik_qator(self.salon, 2026, 10, soni=1)}['2026-10']
        self.assertEqual((q['sof_foyda'], q['kirdi'] - q['chiqdi']), (-210_000, -210_000))

    def test_yopilgan_oyga_hech_kim_xarajat_kiritmaydi(self):
        from .services import oyni_yopish
        oyni_yopish(salon=self.salon, rahbar=self.rahbar, yil=2026, oy=8)
        smena_ochish(salon=self.salon, xodim=self.malika, boshlangich_qoldiq=0)
        with self.assertRaisesMessage(XarajatXatosi, 'yopilgan'):
            xarajat_kiritish(salon=self.salon, xodim=self.malika, modda='boshqa', summa=1, sana=date(2026, 8, 5))
        # rahbar ham: yopilgan oy o'zgarmaydi
        with self.assertRaisesMessage(XarajatXatosi, 'bugungi sana'):
            xarajat_kiritish(salon=self.salon, xodim=self.rahbar, modda='boshqa', summa=1, sana=date(2026, 8, 5))
        # ochiq oyga sotuvchi kirita oladi
        xarajat_kiritish(salon=self.salon, xodim=self.malika, modda='boshqa', summa=1)

    def test_yopilgan_oylar_royxati(self):
        self.yop(2026, 8)
        self.assertEqual(self.api(self.malika).get('/api/hisobotlar/oyni-yopish/').status_code, 403)
        r = self.api(self.rahbar).get('/api/hisobotlar/oyni-yopish/').json()
        self.assertEqual([(o['oy'], o['yopgan']) for o in r], [('2026-08', None)])

    def test_boshqa_salon_oyi_alohida(self):
        from .services import oy_yopilgan, oyni_yopish
        b, _, _ = salon_yarat('b')
        oyni_yopish(salon=self.salon, rahbar=self.rahbar, yil=2026, oy=8)
        self.assertFalse(oy_yopilgan(b, 2026, 8))


class PnlTafsilotTests(FinanceBase):
    """FT-18.2: P&L qatorini bosganda uni tashkil qilgan to'lov va xarajatlar."""

    def setUp(self):
        super().setUp()
        s = self.salon
        Libos.objects.create(salon=s, kategoriya=self.kat, artikul='L1', nomi='L1', tannarx=2_400_000)
        Libos.objects.filter(salon=s).update(yaratilgan=vaqt(2026, 1, 1))
        mijoz = Mijoz.objects.create(salon=s, telefon='+998901', fio='Nodira')
        smena = smena_ochish(salon=s, xodim=self.malika, boshlangich_qoldiq=0)

        def tolov(tur, summa, kun, zakaz=None, usul=Tolov.Usul.NAQD):
            t = Tolov.objects.create(salon=s, smena=smena, xodim=self.malika, tur=tur, summa=summa, zakaz=zakaz, usul=usul)
            Tolov.objects.filter(id=t.id).update(vaqt=vaqt(2026, 10, kun))

        zz = []
        for i, jami in enumerate((2_000_000, 3_000_000), 1):
            z = Zakaz.objects.create(salon=s, raqam=i, mijoz=mijoz, olib_ketish=date(2026, 10, 20), qaytarish=date(2026, 10, 22),
                                     jami=jami, holat=Zakaz.Holat.YOPILDI, tolangan_sana=date(2026, 10, i))
            QaytarishAkti.objects.create(salon=s, zakaz=z, sana=date(2026, 10, 22))
            zz.append(z)
        tolov(Tolov.Tur.AVANS, 2_000_000, 1, zz[0])
        tolov(Tolov.Tur.QOLDIQ, 3_000_000, 2, zz[1], Tolov.Usul.KARTA)
        b = Zakaz.objects.create(salon=s, raqam=3, mijoz=mijoz, olib_ketish=date(2026, 10, 30), qaytarish=date(2026, 11, 1),
                                 jami=1_000_000, holat=Zakaz.Holat.BEKOR, bekor_vaqti=vaqt(2026, 10, 12), ushlab_qolingan_avans=300_000)
        tolov(Tolov.Tur.AVANS, 1_000_000, 3, b)
        tolov(Tolov.Tur.VOZVRAT, 700_000, 12, b)
        tolov(Tolov.Tur.JARIMA, 50_000, 15)
        for modda, summa in (('tozalash', 200_000), ('bino', 1_000_000), ('reklama', 500_000)):
            xarajat_kiritish(salon=s, xodim=self.rahbar, modda=modda, summa=summa, sana=date(2026, 10, 5), izoh='izoh')
        # boshqa oydagi xarajat oktabr P&L ga kirmasligi kerak (kelajak sana endi rad etiladi — o'tgan oy olindi)
        xarajat_kiritish(salon=s, xodim=self.rahbar, modda='bino', summa=9_000_000, sana=date(2026, 9, 5))

    def test_har_qator_jami_pnl_ga_teng(self):
        r = reports.foyda_zarar(self.salon, 2026, 10)
        self.assertEqual((r['tushum'], r['sof_foyda']), (5_300_000, 5_300_000 + 50_000 - 1_700_000))
        for qator, kalit in (('kirim', 'kirim'), ('qaytarilgan', 'qaytarilgan'), ('jarima', 'jarimalar'),
                             ('xarajat', 'xarajatlar'), ('bonus', 'sotuvchi_bonusi')):
            t = reports.pnl_tafsilot(self.salon, 2026, 10, qator)
            self.assertEqual(t['jami'], r[kalit], qator)
            self.assertEqual(sum(q['summa'] for q in t['qatorlar']), r[kalit], qator)

    def test_kirim_tolovlari(self):
        t = reports.pnl_tafsilot(self.salon, 2026, 10, 'kirim')
        self.assertEqual([(q['matn'], q['summa']) for q in t['qatorlar']],
                         [('Avans · zakaz #1 · Nodira · Naqd', 2_000_000), ("Qoldiq to'lov · zakaz #2 · Nodira · Terminal", 3_000_000),
                          ('Avans · zakaz #3 · Nodira · Naqd', 1_000_000)])
        self.assertTrue(all(q['zakaz_id'] for q in t['qatorlar']))

    def test_bonus_qatori(self):
        from apps.tenants.models import sozlama
        soz = sozlama(self.salon)
        soz.sotuvchi_bonusi, soz.bonus_foiz = True, 5
        soz.save()
        Zakaz.objects.filter(salon=self.salon, raqam=1).update(sotuvchi=self.malika)
        t = reports.pnl_tafsilot(self.salon, 2026, 10, 'bonus')
        self.assertEqual([(q['matn'], q['summa']) for q in t['qatorlar']], [('Sotuvchi bonusi · Malika', 100_000)])
        r = reports.foyda_zarar(self.salon, 2026, 10)
        self.assertEqual((r['sotuvchi_bonusi'], r['sof_foyda']), (100_000, 5_300_000 + 50_000 - 1_700_000 - 100_000))

    def test_api(self):
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION='Bearer ' + make_staff_token(self.rahbar))
        j = c.get('/api/hisobotlar/pnl/tafsilot/', {'oy': '2026-10', 'qator': 'qaytarilgan'})
        self.assertEqual((j.status_code, j.data['jami'], j.data['qatorlar'][0]['matn']),
                         (200, 700_000, 'Pulni qaytarish · zakaz #3 · Nodira · Naqd'))
        self.assertEqual(c.get('/api/hisobotlar/pnl/tafsilot/', {'oy': '2026-10', 'qator': 'yoq'}).status_code, 400)
        c.credentials(HTTP_AUTHORIZATION='Bearer ' + make_staff_token(self.malika))
        self.assertEqual(c.get('/api/hisobotlar/pnl/tafsilot/', {'oy': '2026-10', 'qator': 'kirim'}).status_code, 403)
