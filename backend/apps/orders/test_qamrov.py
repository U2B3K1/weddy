"""Coverage o'lchovi (2026-10-30) ko'rsatgan, hech bir test tegmagan pul va zakaz yo'llari uchun testlar."""
from datetime import timedelta
from io import StringIO

from django.core.management import call_command
from django.utils import timezone
from rest_framework.test import APIClient

from apps.bookings.models import Bron, LibosQulfi
from apps.cash.services import KassaXatosi, smena_chiqish, smena_yopish, smenaga_qoshilish
from apps.catalog.models import Kategoriya, Libos
from apps.catalog.services import aksessuar_qoshish
from apps.finance.models import YopilganOy
from apps.tenants.auth import make_staff_token
from apps.tenants.models import Xodim

from .changes import libosni_almashtirish, zakazdan_aksessuarni_olish, zakazni_bekor_qilish
from .models import PromokodIshlatilishi, Zakaz
from .test_promo import PromoBase
from .discounts import chegirma_qarori, chegirma_sorash
from .test_promo import DAN, GACHA
from .test_tuzatishlar import Base


def api(xodim):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION='Bearer ' + make_staff_token(xodim))
    return c


class TushumFarqiQaytaHisobTests(Base):
    """Yopilgan oyda to'langan zakaz narxi bir necha marta o'zgarsa, kutilayotgan farq bitta yozuvda yangilanadi."""

    def test_ikkinchi_ozgarish_farqni_yangilaydi_narx_qaytsa_farq_ochadi(self):
        z = self.zakaz()
        boshlangich = z.jami
        self.tola(z, boshlangich)
        otgan = timezone.localdate().replace(day=1) - timedelta(days=1)
        Zakaz.objects.filter(id=z.id).update(tolangan_sana=otgan)
        YopilganOy.objects.create(salon=self.salon, yil=otgan.year, oy=otgan.month)
        q = Libos.objects.create(salon=self.salon, kategoriya=self.kat, artikul='Q', nomi='Q', ijara_narxi=2_000_000)
        r = Libos.objects.create(salon=self.salon, kategoriya=self.kat, artikul='R', nomi='R', ijara_narxi=2_500_000)

        z = libosni_almashtirish(salon=self.salon, xodim=self.xodim, zakaz=Zakaz.objects.get(id=z.id),
                                 eski_libos=self.libos, yangi_libos=q)
        z = libosni_almashtirish(salon=self.salon, xodim=self.xodim, zakaz=z, eski_libos=q, yangi_libos=r)
        self.assertEqual(list(z.tushum_farqlari.values_list('summa', 'sana')), [(z.jami - boshlangich, None)])

        z = libosni_almashtirish(salon=self.salon, xodim=self.xodim, zakaz=z, eski_libos=r, yangi_libos=self.libos)
        self.assertEqual(z.jami, boshlangich)
        self.assertFalse(z.tushum_farqlari.exists())  # narx tan olingan summaga qaytdi — kutilgan farq qolmaydi
        self.assertEqual(z.tolangan_sana, otgan)  # yopilgan oy o'zgarmaydi

    def yopiq(self, otkazma=0):
        from apps.cash.services import tolov_qabul
        z = self.zakaz()
        self.tola(z, z.jami - otkazma)
        t = otkazma and tolov_qabul(salon=self.salon, xodim=self.xodim, tur='qoldiq', summa=otkazma, zakaz=z, usul='otkazma')
        otgan = timezone.localdate().replace(day=1) - timedelta(days=1)
        Zakaz.objects.filter(id=z.id).update(tolangan_sana=otgan)
        YopilganOy.objects.create(salon=self.salon, yil=otgan.year, oy=otgan.month)
        return Zakaz.objects.get(id=z.id), t, otgan

    def tushum(self, z, kun):
        from apps.finance import reports
        return (sum(q.tushum for q in reports.tushum_zakazlari(z.salon, kun, kun, {}))
                + sum(q.tushum for q in reports.farq_zakazlari(z.salon, kun, kun, {})))

    def test_narx_pasaysa_yopilgan_oy_ozgarmaydi(self):
        from .changes import _qayta_hisobla
        z, _, otgan = self.yopiq()
        boshi, bugun = z.jami, timezone.localdate()
        arzon = [Libos.objects.create(salon=self.salon, kategoriya=self.kat, artikul=f'A{i}', nomi='A', ijara_narxi=boshi - i * 100_000)
                 for i in (1, 2)]
        eski = self.libos
        for yangi in arzon:
            z = libosni_almashtirish(salon=self.salon, xodim=self.xodim, zakaz=Zakaz.objects.get(id=z.id), eski_libos=eski,
                                     yangi_libos=yangi, usul='naqd')
            eski = yangi
            for _ in range(2):  # hech narsa o'zgarmagan qayta hisob farqni takrorlamaydi
                z = Zakaz.objects.get(id=z.id)
                _qayta_hisobla(z)
                z.save()
            self.assertEqual((self.tushum(z, otgan), self.tushum(z, bugun)), (boshi, z.jami - boshi))
        self.assertEqual(z.jami, boshi - 200_000)
        z = libosni_almashtirish(salon=self.salon, xodim=self.xodim, zakaz=z, eski_libos=eski, yangi_libos=self.libos)
        self.assertEqual((z.jami, self.tushum(z, otgan), self.tushum(z, bugun)), (boshi, boshi, -200_000))  # farq hali to'lanmagan
        self.tola(z, 200_000)
        self.assertEqual((self.tushum(z, otgan), self.tushum(z, bugun)), (boshi, 0))

    def test_yopilgan_oydagi_otkazma_kelmasa_qarz_korinadi(self):
        from apps.cash.services import otkazma_tasdiqlash
        from apps.finance.reports import kutilayotgan_daromad
        from apps.tenants.models import sozlama
        s = sozlama(self.salon)
        s.otkazma_tasdigi = True
        s.save()
        z, t, otgan = self.yopiq(otkazma=100_000)
        otkazma_tasdiqlash(salon=self.salon, rahbar=self.rahbar, tolov=t, keldi=False)
        z = Zakaz.objects.get(id=z.id)
        bugun = timezone.localdate()
        self.assertEqual((z.tolangan_sana, self.tushum(z, otgan), self.tushum(z, bugun)), (otgan, z.jami, 0))
        k = kutilayotgan_daromad(self.salon, bugun)
        self.assertEqual([(q['zakaz'], q['qolgan']) for q in k['zakazlar']], [(z.raqam, 100_000)])
        self.tola(z, 100_000)
        z = Zakaz.objects.get(id=z.id)
        self.assertEqual((z.tolangan_sana, self.tushum(z, otgan), self.tushum(z, bugun)), (otgan, z.jami, 0))
        self.assertEqual(kutilayotgan_daromad(self.salon, bugun)['zakazlar'], [])


class BepulAksessuarOlinsaTests(PromoBase):
    def test_promokod_aksessuari_olinsa_chegirma_ham_olinadi(self):
        akat = Kategoriya.objects.create(salon=self.salon, nomi='Fata', turi='aksessuar')
        fata = aksessuar_qoshish(salon=self.salon, xodim=self.rahbar, nomi='Fata', kod='ft', kategoriya=akat,
                                 ijara_narxi=300_000, tannarx=900_000, soni=2)
        self.kod('FATA', chegirma_turi='aksessuar', qiymat=0, aksessuar=fata)
        b = Libos.objects.create(salon=self.salon, kategoriya=self.kat, artikul='B', nomi='B', ijara_narxi=1_000_000)
        z = self.qolla('FATA', self.yangi_zakaz('+998902', b, ustama=0, aksessuar_idlari=[fata.id]))
        self.assertEqual(z.jami, 1_000_000)

        z = zakazdan_aksessuarni_olish(salon=self.salon, xodim=self.malika, zakaz=z, qator_id=z.aksessuarlar.get().id)
        # chegirma qolsa mijoz libos narxidan 300 000 kam to'lardi
        self.assertEqual((z.jami, z.chegirma, z.promokod_chegirma, z.promokod), (1_000_000, 0, 0, None))
        self.assertTrue(PromokodIshlatilishi.objects.get(zakaz=z).bekor)


class AksessuarOzgarsaChegirmaTests(PromoBase):
    """(331) Foizli chegirma aksessuar qo'shilganda/olinganda yangi summaga moslanadi — eski so'mda qotib, foizdan oshib ketmaydi."""

    def setUp(self):
        super().setUp()
        akat = Kategoriya.objects.create(salon=self.salon, nomi='Fata', turi='aksessuar')
        self.fata = aksessuar_qoshish(salon=self.salon, xodim=self.rahbar, nomi='Fata', kod='ft', kategoriya=akat,
                                      ijara_narxi=1_000_000, tannarx=900_000, soni=3)
        b = Libos.objects.create(salon=self.salon, kategoriya=self.kat, artikul='B', nomi='B', ijara_narxi=2_000_000)
        self.z = self.yangi_zakaz('+998902', b, ustama=0, aksessuar_idlari=[self.fata.id])

    def ol(self, z=None):
        z = Zakaz.objects.get(id=(z or self.z).id)
        return zakazdan_aksessuarni_olish(salon=self.salon, xodim=self.malika, zakaz=z, qator_id=z.aksessuarlar.first().id)

    def qosh(self):
        from .changes import zakazga_aksessuar_qoshish
        return zakazga_aksessuar_qoshish(salon=self.salon, xodim=self.malika, zakaz=Zakaz.objects.get(id=self.z.id), aksessuar=self.fata)

    def test_foizli_promokod_moslanadi(self):
        self.kod(qiymat=50)
        self.assertEqual(self.qolla(zakaz=self.z).jami, 1_500_000)
        z = self.ol()
        self.assertEqual((z.jami, z.chegirma, z.promokod_chegirma), (1_000_000, 1_000_000, 1_000_000))
        self.assertEqual(PromokodIshlatilishi.objects.get(zakaz=z).summa, 1_000_000)
        z = self.qosh()
        self.assertEqual((z.jami, z.promokod_chegirma), (1_500_000, 1_500_000))

    def test_minimal_summadan_tushsa_promokod_olinadi(self):
        self.kod(qiymat=10, min_summa=2_500_000)
        self.qolla(zakaz=self.z)
        z = self.ol()
        self.assertEqual((z.jami, z.chegirma, z.promokod), (2_000_000, 0, None))
        self.assertTrue(PromokodIshlatilishi.objects.get(zakaz=z).bekor)

    def test_tasdiq_kutayotgan_promokod_ham_moslanadi(self):
        from apps.tenants.models import sozlama
        soz = sozlama(self.salon); soz.promokod_tasdiqsiz = False; soz.save()
        self.kod(qiymat=50)
        self.qolla(zakaz=self.z)
        self.ol()
        s = self.z.chegirma_sorovlari.get()
        self.assertEqual(s.summa, 1_000_000)
        chegirma_qarori(salon=self.salon, rahbar=self.rahbar, sorov=s, tasdiqlash=True)
        z = Zakaz.objects.get(id=self.z.id)
        self.assertEqual((z.jami, z.promokod_chegirma), (1_000_000, 1_000_000))

    def test_ozi_qaytarib_olgan_sorov_rad_etildi_deb_kelmaydi(self):
        from .discounts import chegirmani_olib_tashlash
        from .views_bildirishnoma import bildirishnomalar
        turlar = lambda: [x['tur'] for x in bildirishnomalar(self.salon, self.malika) if x['tur'].startswith('chegirma')]
        chegirma_sorash(salon=self.salon, xodim=self.malika, zakaz=self.z, sabab='boshqa', foiz=30)
        chegirmani_olib_tashlash(salon=self.salon, xodim=self.malika, zakaz=self.z)
        self.assertEqual(turlar(), [])
        s = chegirma_sorash(salon=self.salon, xodim=self.malika, zakaz=self.z, sabab='boshqa', foiz=30)
        chegirma_qarori(salon=self.salon, rahbar=self.rahbar, sorov=s, tasdiqlash=False)
        self.assertEqual(turlar(), ['chegirma_rad'])

    def test_foizli_chegirma_kamayadi_sommadagisi_qoladi(self):
        chegirma_sorash(salon=self.salon, xodim=self.rahbar, zakaz=self.z, sabab='boshqa', foiz=30)
        z = self.ol()
        self.assertEqual((z.jami, z.chegirma), (1_400_000, 600_000))
        self.assertEqual(z.chegirma_sorovlari.get().tasdiqlangan_summa, 600_000)
        # chegirmadan keyin qo'shilgan buyum qaytarib olinsa — chegirma o'zgarmaydi
        self.assertEqual((self.qosh().chegirma, self.ol().chegirma), (600_000, 600_000))
        b = self.yangi_zakaz('+998903', ustama=0, dan=DAN + timedelta(days=10), gacha=GACHA + timedelta(days=10),
                             aksessuar_idlari=[self.fata.id])
        chegirma_sorash(salon=self.salon, xodim=self.rahbar, zakaz=b, sabab='boshqa', summa=300_000)
        self.assertEqual(self.ol(b).chegirma, 300_000)  # so'mda kelishilgan chegirma o'zgarmaydi

    def test_sana_kochgach_ham_chegirmadan_oldingi_aksessuar_olinsa_kamayadi(self):
        """Sana ko'chirilganda aksessuar donalari qayta band qilinadi — bron yozuvi yangi vaqt bilan yaratiladi. Shu vaqt
        «chegirmadan keyin qo'shilgan» deb o'qilib, chegirma bilan birga kelgan fata olinsa 30% chegirma so'mda qotardi
        (900 000 — 2 mln libosga 45%)."""
        from .changes import sanani_kochirish
        chegirma_sorash(salon=self.salon, xodim=self.rahbar, zakaz=self.z, sabab='boshqa', foiz=30)
        sanani_kochirish(salon=self.salon, xodim=self.malika, zakaz=Zakaz.objects.get(id=self.z.id),
                         olib_ketish=DAN + timedelta(days=1), qaytarish=GACHA + timedelta(days=1))
        z = self.ol()
        self.assertEqual((z.jami, z.chegirma), (1_400_000, 600_000))


class KassaChegaralariTests(Base):
    def test_bekor_qilingan_zakazga_tolov_olinmaydi(self):
        z = self.zakaz()
        self.tola(z, 100_000)
        z = zakazni_bekor_qilish(salon=self.salon, xodim=self.xodim, zakaz=z, sabab='x', qoida=[(0, 0)])
        with self.assertRaisesMessage(KassaXatosi, "qabul qilib bo'lmaydi"):
            self.tola(z, 100_000)

    def test_smenani_faqat_oxirgi_sotuvchi_yopadi(self):
        dilnoza = Xodim.objects.create(salon=self.salon, ism='Dilnoza')
        smenaga_qoshilish(salon=self.salon, xodim=dilnoza)
        with self.assertRaisesMessage(KassaXatosi, 'oxirgi qolgan'):
            smena_yopish(salon=self.salon, xodim=self.xodim, fakt_qoldiq=0)
        smena_chiqish(salon=self.salon, xodim=self.xodim, sanalgan_summa=0)
        self.assertEqual(smena_yopish(salon=self.salon, xodim=dilnoza, fakt_qoldiq=0).farq, 0)

    def test_api_smenadan_chiqish(self):
        dilnoza = Xodim.objects.create(salon=self.salon, ism='Dilnoza')
        smenaga_qoshilish(salon=self.salon, xodim=dilnoza)
        self.assertEqual(api(dilnoza).post('/api/kassa/smena/chiqish/', {'summa': -1}, format='json').status_code, 400)
        r = api(dilnoza).post('/api/kassa/smena/chiqish/', {'summa': 0}, format='json')
        self.assertEqual((r.status_code, r.json()), (200, {'farq': 0, 'kimga': self.xodim.ism, 'ozi': False}))
        # endi oxirgi sotuvchi — chiqa olmaydi, smenani yopishi kerak
        r = api(self.xodim).post('/api/kassa/smena/chiqish/', {'summa': 0}, format='json')
        self.assertEqual(r.status_code, 409)


class QulfAPITests(Base):
    def test_qulf_oqimi(self):
        dan, gacha = str(self.dan), str(self.dan + timedelta(days=2))
        r = api(self.xodim).post('/api/bronlar/qulf/', {'libos': self.libos.id, 'dan': dan, 'gacha': gacha}, format='json')
        self.assertEqual(r.status_code, 201)
        self.assertTrue(LibosQulfi.objects.filter(libos=self.libos, xodim=self.xodim).exists())

        boshqa = Xodim.objects.create(salon=self.salon, ism='Dilnoza')
        r = api(boshqa).post('/api/bronlar/qulf/', {'libos': self.libos.id, 'dan': dan, 'gacha': gacha}, format='json')
        self.assertEqual(r.status_code, 409)  # boshqa sotuvchi rasmiylashtiryapti
        r = api(boshqa).post('/api/bronlar/qulf/', {'libos': 999_999, 'dan': dan, 'gacha': gacha}, format='json')
        self.assertEqual(r.status_code, 400)

        self.assertEqual(api(self.xodim).delete(f'/api/bronlar/qulf/{self.libos.id}/').status_code, 204)
        r = api(boshqa).post('/api/bronlar/qulf/', {'libos': self.libos.id, 'dan': dan, 'gacha': gacha}, format='json')
        self.assertEqual(r.status_code, 201)


class CronBuyruqlariTests(Base):
    """Serverda cron ishga tushiradigan buyruqlar (deploy/crontab.txt) — import yoki chaqiruv xatosi jim qolmasin."""

    def buyruq(self, nom):
        out = StringIO()
        call_command(nom, stdout=out)
        return out.getvalue().strip()

    def test_bronlarni_tozalash(self):
        z = self.zakaz()
        Bron.objects.filter(zakaz=z).update(muddati=timezone.now() - timedelta(hours=1))
        self.assertEqual(self.buyruq('bronlarni_tozalash'), 'Bekor qilingan zakazlar: 1')
        z.refresh_from_db()
        self.assertEqual(z.holat, Zakaz.Holat.BEKOR)

    def test_tozalashni_yakunlash(self):
        Libos.objects.filter(id=self.libos.id).update(holat=Libos.Holat.TOZALASHDA)
        # qaytarish akti yo'q — bufer boshi noma'lum, libos tegilmaydi (mantiq TozalashAvtoTests da)
        self.assertEqual(self.buyruq('tozalashni_yakunlash'), "Bo'sh qilingan liboslar: 0")
        self.assertEqual(Libos.objects.get(id=self.libos.id).holat, Libos.Holat.TOZALASHDA)
