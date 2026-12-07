"""R6 (2026-12-07, mantiqiy audit): kech qaytgan va yo'qolgan aksessuar donasi, yopilgan/bekor zakaz to'lovini tuzatish,
bekor zakazda «kelmadi» o'tkazma, hisobotlarda mijozga qaytarilgan pul."""
from psycopg.types.range import Range

from apps.bookings.models import AksessuarBron, Bron
from apps.bookings.services import bosh_aksessuarlar
from apps.bookings.tests import libos_yarat
from apps.cash.models import Tolov
from apps.cash.services import KassaXatosi, otkazma_tasdiqlash, tolangan_summa, tolov_tuzatish
from apps.catalog.models import Aksessuar, AksessuarDona, Kategoriya
from apps.finance import reports
from apps.notify.models import Xabar

from .changes import libosni_almashtirish, zakazga_aksessuar_qoshish, zakazni_bekor_qilish
from .models import Zakaz, ZakazAksessuar
from .rental import BerishXatosi, libos_berish, libos_qaytarish
from .test_r3 import PUL, Base, kun


class AksessuarBase(Base):
    def setUp(self):
        super().setUp()
        akat = Kategoriya.objects.create(salon=self.salon, nomi='Fata', turi=Kategoriya.Turi.AKSESSUAR)
        self.aks = Aksessuar.objects.create(salon=self.salon, nomi='Fata', kod='FT', kategoriya=akat, ijara_narxi=100_000)
        self.ft1 = AksessuarDona.objects.create(salon=self.salon, aksessuar=self.aks, yorliq='FT-01')
        self.b_libos = libos_yarat(self.salon, self.kat, 'B', ijara_narxi=3_000_000)

    def berilgan(self, libos=None, dan=0, gacha=1):
        z = self.zakaz(dan=kun(dan), gacha=kun(gacha), libos=libos, aksessuar_idlari=[self.aks.id])
        self.tolov(z, Tolov.Tur.AVANS, z.jami)
        libos_berish(salon=self.salon, xodim=self.xodim, zakaz=z, zaloglar=[PUL], erta=True)
        return z

    def kechiktir(self, z):
        """Zakaz 2 kun oldin qaytishi kerak edi — hali mijozda (bronlari o'tib ketgan)."""
        Zakaz.objects.filter(id=z.id).update(olib_ketish=kun(-4), qaytarish=kun(-2))
        for model in (Bron, AksessuarBron):
            model.objects.filter(zakaz=z).update(oraliq=Range(kun(-4), kun(-1), '[]'))

    def dona(self, z):
        return ZakazAksessuar.objects.get(zakaz=z).dona


class KechQaytganDonaTests(AksessuarBase):
    def test_kech_dona_yaqin_sanaga_berilmaydi(self):
        self.kechiktir(self.berilgan())
        self.assertEqual(bosh_aksessuarlar(self.salon, kun(0), kun(1)), [])
        # bufer kunlaridan keyin — dona qaytgan bo'lishi mumkin, bron qilinadi (libosdagi kabi)
        self.assertEqual(bosh_aksessuarlar(self.salon, kun(10), kun(11)), [(self.aks, 1)])
        ft2 = AksessuarDona.objects.create(salon=self.salon, aksessuar=self.aks, yorliq='FT-02')
        z = self.zakaz(dan=kun(0), gacha=kun(1), libos=self.b_libos, aksessuar_idlari=[self.aks.id])
        self.assertEqual(self.dona(z), ft2)

    def test_berishda_kech_dona_almashtiriladi(self):
        a = self.berilgan()
        b = self.zakaz(dan=kun(5), gacha=kun(6), libos=self.b_libos, aksessuar_idlari=[self.aks.id])
        self.assertEqual(self.dona(b), self.ft1)
        self.kechiktir(a)
        self.tolov(b, Tolov.Tur.AVANS, b.jami)
        with self.assertRaisesMessage(BerishXatosi, "o'rniga bo'sh dona yo'q"):
            libos_berish(salon=self.salon, xodim=self.xodim, zakaz=b, zaloglar=[PUL], erta=True)
        ft2 = AksessuarDona.objects.create(salon=self.salon, aksessuar=self.aks, yorliq='FT-02')
        libos_berish(salon=self.salon, xodim=self.xodim, zakaz=b, zaloglar=[PUL], erta=True)
        self.assertEqual(self.dona(b), ft2)
        self.assertEqual(list(AksessuarBron.objects.filter(zakaz=b).values_list('dona', flat=True)), [ft2.id])
        self.assertIn('dona_almashtirildi', self.harakatlar(b))


class YoqolganDonaTests(AksessuarBase):
    def test_kelgusi_bron_boshqa_donaga_otadi(self):
        a = self.berilgan()
        b = self.zakaz(dan=kun(10), gacha=kun(11), libos=self.b_libos, aksessuar_idlari=[self.aks.id])
        ft2 = AksessuarDona.objects.create(salon=self.salon, aksessuar=self.aks, yorliq='FT-02')
        libos_qaytarish(salon=self.salon, xodim=self.xodim, zakaz=a, tekshiruv='aksessuar_yoq',
                        yoqolgan_donalar=[self.ft1.id])
        self.assertEqual(self.dona(b), ft2)
        self.assertFalse(AksessuarBron.objects.filter(dona=self.ft1, zakaz=b).exists())
        self.assertIn('dona_almashtirildi', self.harakatlar(b))

    def test_bosh_dona_bolmasa_rahbarga_xabar(self):
        a = self.berilgan()
        b = self.zakaz(dan=kun(10), gacha=kun(11), libos=self.b_libos, aksessuar_idlari=[self.aks.id])
        libos_qaytarish(salon=self.salon, xodim=self.xodim, zakaz=a, tekshiruv='aksessuar_yoq',
                        yoqolgan_donalar=[self.ft1.id])
        self.assertEqual(self.dona(b), self.ft1)
        x = Xabar.objects.get(xodim=self.rahbar, tur='aksessuar_yoqoldi')
        self.assertIn(f'#{b.raqam}', x.matn)


class TolovTuzatishHolatTests(Base):
    def test_yopilgan_zakaz_qoldigi_ochiladi_va_olinadi(self):
        z = self.zakaz(dan=kun(0), gacha=kun(1))
        t = self.tolov(z, Tolov.Tur.AVANS, z.jami)
        libos_berish(salon=self.salon, xodim=self.xodim, zakaz=z, zaloglar=[PUL])
        libos_qaytarish(salon=self.salon, xodim=self.xodim, zakaz=z)
        z.refresh_from_db()
        self.assertEqual(z.holat, Zakaz.Holat.YOPILDI)
        tolov_tuzatish(salon=self.salon, rahbar=self.rahbar, tolov=t, summa=z.jami - 500_000, sabab='xato yozilgan')
        z.refresh_from_db()
        self.assertEqual(z.holat, Zakaz.Holat.QAYTARILDI)
        self.tolov(z, Tolov.Tur.QOLDIQ, 500_000)
        z.refresh_from_db()
        self.assertEqual(z.holat, Zakaz.Holat.YOPILDI)

    def test_bekor_zakaz_tolovi_tuzatilmaydi(self):
        z = self.zakaz()
        t = self.tolov(z, Tolov.Tur.AVANS, 1_000_000)
        zakazni_bekor_qilish(salon=self.salon, xodim=self.xodim, zakaz=z, sabab='mijoz voz kechdi')
        with self.assertRaisesMessage(KassaXatosi, 'bekor qilingan'):
            tolov_tuzatish(salon=self.salon, rahbar=self.rahbar, tolov=t, summa=100_000, sabab='xato')
        r = self.api().get(f'/api/zakazlar/{z.id}/')
        self.assertFalse(next(x for x in r.data['tolovlar'] if x['id'] == t.id)['tuzatsa_boladi'])


class BekorKelmadiTests(Base):
    def test_kelmagan_otkazma_ushlab_qolinganidan_ayiriladi(self):
        z = self.zakaz()
        t = self.tolov(z, Tolov.Tur.AVANS, 1_000_000, usul=Tolov.Usul.OTKAZMA)
        zakazni_bekor_qilish(salon=self.salon, xodim=self.rahbar, zakaz=z, sabab='voz kechdi',
                             qaytariladigan_foiz_override=0)
        z.refresh_from_db()
        self.assertEqual(z.ushlab_qolingan_avans, 1_000_000)
        otkazma_tasdiqlash(salon=self.salon, rahbar=self.rahbar, tolov=t, keldi=False)
        z.refresh_from_db()
        self.assertEqual(z.ushlab_qolingan_avans, 0)


class QaytarilganPulHisobotTests(Base):
    def setUp(self):
        super().setUp()
        self.arzon = libos_yarat(self.salon, self.kat, 'C', ijara_narxi=1_000_000)

    def test_kelgusi_avanslar_qaytarilganisiz(self):
        z = self.zakaz()
        self.tolov(z, Tolov.Tur.AVANS, z.jami)
        libosni_almashtirish(salon=self.salon, xodim=self.xodim, zakaz=z, eski_libos=self.libos, yangi_libos=self.arzon)
        z.refresh_from_db()
        self.assertEqual(tolangan_summa(z), 1_000_000)
        self.assertEqual(reports.kelgusi_avanslar(self.salon), 1_000_000)

    def test_kutilayotgan_daromad_qoldigi(self):
        akat = Kategoriya.objects.create(salon=self.salon, nomi='Fata', turi=Kategoriya.Turi.AKSESSUAR)
        aks = Aksessuar.objects.create(salon=self.salon, nomi='Fata', kod='FT', kategoriya=akat, ijara_narxi=100_000)
        AksessuarDona.objects.create(salon=self.salon, aksessuar=aks, yorliq='FT-01')
        z = self.zakaz()
        self.tolov(z, Tolov.Tur.AVANS, 2_000_000)
        libosni_almashtirish(salon=self.salon, xodim=self.xodim, zakaz=z, eski_libos=self.libos, yangi_libos=self.arzon)
        zakazga_aksessuar_qoshish(salon=self.salon, xodim=self.xodim, zakaz=z, aksessuar=aks)
        r = reports.kutilayotgan_daromad(self.salon, kun(0))
        self.assertEqual([(q['avans'], q['qolgan']) for q in r['zakazlar']], [(1_000_000, 100_000)])
