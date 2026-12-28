from datetime import timedelta

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.bookings.models import Bron
from apps.bookings.services import BandlikXatosi, bosh_liboslar, bron_qilish
from apps.bookings.tests import libos_yarat, salon_yarat
from apps.cash.models import Tolov
from apps.cash.services import KassaXatosi, kassa_hisobot, smena_ochish, tolov_qabul
from apps.tenants.auth import make_staff_token
from apps.tenants.models import Xodim

from .changes import (OzgartirishXatosi, libosni_almashtirish, qaytariladigan_foiz,
                      sanani_kochirish, zakazni_bekor_qilish)
from .discounts import (ChegirmaXatosi, chegirma_qarori, chegirma_sorash, chegirmani_olib_tashlash,
                        tayyor_chegirma_qollash)
from .models import ChegirmaSorovi, Primerka, TayyorChegirma, Zakaz
from .rental import libos_berish
from .services import zakaz_yaratish


def kun(n):
    return timezone.localdate() + timedelta(days=n)


class ChangeBase(TestCase):
    def setUp(self):
        self.salon, self.malika, self.kat = salon_yarat()
        self.rahbar = Xodim.objects.create(salon=self.salon, ism='Rahbar', rol=Xodim.Rol.RAHBAR)
        self.smena = smena_ochish(salon=self.salon, xodim=self.malika, boshlangich_qoldiq=0)
        self.a = libos_yarat(self.salon, self.kat, 'A', ijara_narxi=2_000_000)
        self.b = libos_yarat(self.salon, self.kat, 'B', ijara_narxi=2_500_000)
        self.c = libos_yarat(self.salon, self.kat, 'C', ijara_narxi=1_000_000)

    def zakaz(self, dan, gacha=None, avans=0, libos=None, telefon='+998901'):
        z = zakaz_yaratish(salon=self.salon, xodim=self.malika, telefon=telefon, olib_ketish=dan,
                           qaytarish=gacha or dan + timedelta(days=2),
                           libos_idlari=[(libos or self.a).id])
        if avans:
            tolov_qabul(salon=self.salon, xodim=self.malika, tur=Tolov.Tur.AVANS, summa=avans, zakaz=z)
            z.refresh_from_db()
        return z

    def bekor(self, z, xodim=None, **kw):
        return zakazni_bekor_qilish(salon=self.salon, xodim=xodim or self.malika, zakaz=z,
                                    sabab=kw.pop('sabab', 'mijoz o\'ylamadi'), **kw)


class QoidaTests(TestCase):
    def test_standart_qoida(self):
        self.assertEqual([qaytariladigan_foiz(k) for k in (45, 30, 29, 7, 6, 0, -3)],
                         [100, 100, 50, 50, 0, 0, 0])


class BekorQilishTests(ChangeBase):
    def test_s10_ilova_c4(self):
        """Avans 1 000 000, olib ketishga 20 kun: 500 000 qaytadi, 500 000 boshqa daromad."""
        z = self.zakaz(kun(20), avans=1_000_000)
        z = self.bekor(z)
        self.assertEqual((z.holat, z.qaytarilgan_avans, z.ushlab_qolingan_avans),
                         (Zakaz.Holat.BEKOR, 500_000, 500_000))
        self.assertEqual(kassa_hisobot(self.smena)['vozvrat_va_inkassatsiya'], 500_000)
        bosh = [l for l, _ in bosh_liboslar(self.salon, kun(20), kun(22))]
        self.assertIn(self.a, bosh)  # libos darhol bo'shadi
        self.assertFalse(Bron.objects.filter(zakaz=z).exists())

    def test_30_kun_va_undan_kop_toliq_qaytadi(self):
        z = self.bekor(self.zakaz(kun(40), avans=1_000_000))
        self.assertEqual((z.qaytarilgan_avans, z.ushlab_qolingan_avans), (1_000_000, 0))

    def test_7_kundan_kam_hech_narsa_qaytmaydi(self):
        z = self.bekor(self.zakaz(kun(3), avans=1_000_000))
        self.assertEqual((z.qaytarilgan_avans, z.ushlab_qolingan_avans), (0, 1_000_000))
        self.assertFalse(Tolov.objects.filter(tur=Tolov.Tur.VOZVRAT).exists())

    def test_avanssiz_vaqtinchalik_zakaz(self):
        z = self.bekor(self.zakaz(kun(20)))
        self.assertEqual((z.holat, z.qaytarilgan_avans, z.ushlab_qolingan_avans), ('bekor', 0, 0))

    def test_sabab_majburiy(self):
        with self.assertRaises(OzgartirishXatosi):
            self.bekor(self.zakaz(kun(20)), sabab='  ')

    def test_qoidadan_tashqari_faqat_rahbar(self):
        z = self.zakaz(kun(3), avans=1_000_000)
        with self.assertRaises(OzgartirishXatosi):
            self.bekor(z, qaytariladigan_foiz_override=100)
        # rahbar smenaga qo'shilgani uchun vozvratni yoza oladi
        from apps.cash.services import smenaga_qoshilish
        smenaga_qoshilish(salon=self.salon, xodim=self.rahbar)
        z = self.bekor(z, xodim=self.rahbar, qaytariladigan_foiz_override=100)
        self.assertEqual(z.qaytarilgan_avans, 1_000_000)

    def test_s10_bir_martalik_ikki_marta_bekor_qilib_bolmaydi(self):
        z = self.bekor(self.zakaz(kun(20)))
        with self.assertRaises(OzgartirishXatosi):
            self.bekor(z)

    def test_berildan_keyin_bekor_qilib_bolmaydi(self):
        z = self.zakaz(kun(20), avans=2_000_000)
        libos_berish(salon=self.salon, xodim=self.malika, zakaz=z,
                     zaloglar=[{'turi': 'pul', 'summa': 500_000}])
        with self.assertRaisesMessage(OzgartirishXatosi, 'Berildi'):
            self.bekor(z)

    def test_smenasiz_qaytarish_bekorni_yozmaydi(self):
        z = self.zakaz(kun(40), avans=1_000_000)
        from apps.cash.services import smena_yopish
        smena_yopish(salon=self.salon, xodim=self.malika, fakt_qoldiq=1_000_000)
        with self.assertRaises(KassaXatosi):
            self.bekor(z)
        z.refresh_from_db()
        self.assertEqual(z.holat, Zakaz.Holat.BRON)  # tranzaksiya qaytarildi
        self.assertTrue(Bron.objects.filter(zakaz=z).exists())

    def test_jurnalga_yoziladi(self):
        z = self.bekor(self.zakaz(kun(20), avans=1_000_000))
        t = z.tarix.get()
        self.assertEqual((t.harakat, t.xodim, t.sabab), ('bekor_qilindi', self.malika, "mijoz o'ylamadi"))
        self.assertIn('qaytarildi 500000', t.yangi)


class SanaKochirishTests(ChangeBase):
    def test_kochirish_tolovlar_saqlanadi(self):
        z = self.zakaz(kun(10), avans=500_000)
        z = sanani_kochirish(salon=self.salon, xodim=self.malika, zakaz=z, olib_ketish=kun(30),
                             qaytarish=kun(32), sabab='to\'y sanasi o\'zgardi')
        self.assertEqual((z.olib_ketish, z.holat), (kun(30), Zakaz.Holat.BRON))
        self.assertEqual(z.tolovlar.count(), 1)
        b = Bron.objects.get(zakaz=z)
        self.assertEqual(b.turi, Bron.Turi.MUSTAHKAM)
        # eski sanalar bo'shadi, yangilari band
        self.assertIn(self.a, [l for l, _ in bosh_liboslar(self.salon, kun(10), kun(12))])
        self.assertNotIn(self.a, [l for l, _ in bosh_liboslar(self.salon, kun(31), kun(31))])

    def test_band_sanaga_kochirib_bolmaydi_eski_bron_qoladi(self):
        z = self.zakaz(kun(10))
        self.zakaz(kun(30), libos=self.a, telefon='+998902')  # boshqa zakaz A ni 30-kunga band qilgan
        with self.assertRaises(BandlikXatosi):
            sanani_kochirish(salon=self.salon, xodim=self.malika, zakaz=z, olib_ketish=kun(31),
                             qaytarish=kun(33))
        z.refresh_from_db()
        self.assertEqual(z.olib_ketish, kun(10))
        self.assertEqual(Bron.objects.filter(zakaz=z).count(), 1)  # eski bron saqlanib qoldi

    def test_ozining_eski_sanasiga_yaqin_kochirish(self):
        z = self.zakaz(kun(10), kun(12))
        z = sanani_kochirish(salon=self.salon, xodim=self.malika, zakaz=z, olib_ketish=kun(11),
                             qaytarish=kun(13))
        self.assertEqual(z.qaytarish, kun(13))

    def test_otgan_sana_va_notogri_oraliq(self):
        z = self.zakaz(kun(10))
        with self.assertRaises(OzgartirishXatosi):
            sanani_kochirish(salon=self.salon, xodim=self.malika, zakaz=z, olib_ketish=kun(-1),
                             qaytarish=kun(1))
        with self.assertRaises(OzgartirishXatosi):
            sanani_kochirish(salon=self.salon, xodim=self.malika, zakaz=z, olib_ketish=kun(20),
                             qaytarish=kun(19))

    def test_ozgarmagan_sana_rad_etiladi_tarixga_yozilmaydi(self):
        z = self.zakaz(kun(10), kun(12))
        with self.assertRaises(OzgartirishXatosi):
            sanani_kochirish(salon=self.salon, xodim=self.malika, zakaz=z, olib_ketish=kun(10), qaytarish=kun(12))
        self.assertFalse(z.tarix.filter(harakat='sana_kochirildi').exists())

    def test_muddati_otgan_avanssiz_bron_kochirilmaydi(self):
        z = self.zakaz(kun(10))
        Bron.objects.filter(zakaz=z).update(muddati=timezone.now() - timedelta(hours=1))
        with self.assertRaises(OzgartirishXatosi):
            sanani_kochirish(salon=self.salon, xodim=self.malika, zakaz=z, olib_ketish=kun(20), qaytarish=kun(22))
        z.refresh_from_db()
        self.assertEqual(z.olib_ketish, kun(10))
        self.assertEqual(Bron.objects.filter(zakaz=z).count(), 1)  # eski bron joyida — avans bilan tiklanadi

    def test_kochirish_va_almashtirish_bron_muddatini_uzaytirmaydi(self):  # FT-2.5
        z = self.zakaz(kun(10))
        muddat = timezone.now() + timedelta(hours=1)
        Bron.objects.filter(zakaz=z).update(muddati=muddat)
        z = sanani_kochirish(salon=self.salon, xodim=self.malika, zakaz=z, olib_ketish=kun(20), qaytarish=kun(22))
        self.assertEqual(Bron.objects.get(zakaz=z).muddati, muddat)
        z = libosni_almashtirish(salon=self.salon, xodim=self.malika, zakaz=z, eski_libos=self.a, yangi_libos=self.c)
        self.assertEqual(Bron.objects.get(zakaz=z).muddati, muddat)

    def test_primerka_olib_ketishdan_kech_qololmaydi(self):
        z = self.zakaz(kun(10), kun(12))
        vaqt = timezone.make_aware(timezone.datetime.combine(kun(8), timezone.datetime.min.time().replace(hour=12)))
        Primerka.objects.create(salon=self.salon, zakaz=z, vaqt=vaqt)
        with self.assertRaises(OzgartirishXatosi):  # primerka 8-kunda, olib ketish 6-kunga surilmoqda
            sanani_kochirish(salon=self.salon, xodim=self.malika, zakaz=z, olib_ketish=kun(6), qaytarish=kun(7))
        z = sanani_kochirish(salon=self.salon, xodim=self.malika, zakaz=z, olib_ketish=kun(8), qaytarish=kun(9))
        self.assertEqual(z.olib_ketish, kun(8))  # primerka kuni olib ketish — ruxsat


class AlmashtirishTests(ChangeBase):
    def test_qimmatroq_libos_narx_farqi_qoldiqqa_qoshiladi(self):
        z = self.zakaz(kun(10), avans=1_000_000)
        z = libosni_almashtirish(salon=self.salon, xodim=self.malika, zakaz=z, eski_libos=self.a,
                                 yangi_libos=self.b, sabab='mijoz boshqasini tanladi')
        self.assertEqual(z.jami, 2_500_000)  # qoldiq 1 500 000
        self.assertEqual(Bron.objects.get(zakaz=z).libos, self.b)
        self.assertIn(self.a, [l for l, _ in bosh_liboslar(self.salon, kun(10), kun(12))])

    def test_arzonroq_libos_qoldiqdan_ayriladi(self):
        z = self.zakaz(kun(10), avans=500_000)
        z = libosni_almashtirish(salon=self.salon, xodim=self.malika, zakaz=z, eski_libos=self.a,
                                 yangi_libos=self.c)
        self.assertEqual(z.jami, 1_000_000)

    def test_tolangan_yangi_jamidan_oshsa_farq_qaytariladi(self):
        # C-07 (R3): avval rad etilib, bekor qilish tavsiya qilinardi (avansning bir qismi ushlanardi — mijozga zarar).
        # Endi almashtirish bajariladi va ortiqcha to'langan pul mijozga qaytariladi
        from apps.cash.services import tolangan_summa
        z = self.zakaz(kun(10), avans=1_500_000)
        z = libosni_almashtirish(salon=self.salon, xodim=self.malika, zakaz=z, eski_libos=self.a,
                                 yangi_libos=self.c)
        self.assertEqual((z.jami, tolangan_summa(z), z.qaytarildi_summa), (1_000_000, 1_000_000, 500_000))
        self.assertEqual(z.tolovlar.get(tur=Tolov.Tur.VOZVRAT).summa, 500_000)
        self.assertEqual(Bron.objects.get(zakaz=z).libos, self.c)

    def test_band_libosga_almashtirib_bolmaydi(self):
        z = self.zakaz(kun(10))
        self.zakaz(kun(10), libos=self.b, telefon='+998902')
        with self.assertRaises(BandlikXatosi):
            libosni_almashtirish(salon=self.salon, xodim=self.malika, zakaz=z, eski_libos=self.a,
                                 yangi_libos=self.b)
        self.assertEqual(Bron.objects.get(zakaz=z).libos, self.a)

    def test_chegirma_olib_tashlanadi(self):
        """Egasi, 2026-12-06: libos almashganda chegirma yo'qoladi (avval so'mda qotib qolardi: 100 000 saqlanardi)."""
        z = self.zakaz(kun(10))
        Zakaz.objects.filter(id=z.id).update(chegirma=100_000, jami=1_900_000)
        z.refresh_from_db()
        z = libosni_almashtirish(salon=self.salon, xodim=self.malika, zakaz=z, eski_libos=self.a,
                                 yangi_libos=self.b)
        self.assertEqual((z.chegirma, z.jami), (0, 2_500_000))
        self.assertIn('chegirma −100000', z.tarix.get(harakat='chegirma_olib_tashlandi').eski)


class AlmashtirishdaChegirmaTests(ChangeBase):
    """Libos almashganda chegirmalar olib tashlanadi; kerak bo'lsa qayta kiritiladi — to'lov olingan zakazda ham."""

    def setUp(self):
        super().setUp()
        self.t20 = TayyorChegirma.objects.create(salon=self.salon, nomi='20%', foiz=20)

    def tayyor(self, z, xodim=None):
        tayyor_chegirma_qollash(salon=self.salon, xodim=xodim or self.malika, zakaz=z, tayyor=self.t20)
        return Zakaz.objects.get(id=z.id)

    def almashtir(self, z, yangi, **kw):
        return libosni_almashtirish(salon=self.salon, xodim=self.malika, zakaz=z, eski_libos=self.a, yangi_libos=yangi, **kw)

    def tolovli(self, avans=500_000):
        """A libos (2 mln) 20% chegirma bilan 1,6 mln; avans olingan — bron."""
        z = self.tayyor(self.zakaz(kun(10)))
        tolov_qabul(salon=self.salon, xodim=self.malika, tur=Tolov.Tur.AVANS, summa=avans, zakaz=z)
        return Zakaz.objects.get(id=z.id)

    def test_foizli_chegirma_yangi_narxga_otib_ketmaydi(self):
        """2 mln libosga 20% (400 ming) berilgan zakaz 1 mln libosga o'tsa, chegirma 400 ming (40%) bo'lib qolmaydi."""
        z = self.tayyor(self.zakaz(kun(10)))
        self.assertEqual((z.chegirma, z.jami), (400_000, 1_600_000))
        z = self.almashtir(z, self.c)
        self.assertEqual((z.chegirma, z.jami, z.holat), (0, 1_000_000, Zakaz.Holat.VAQTINCHALIK))
        # qo'llangan tayyor chegirma hisobotda «qo'llangan» bo'lib qolmaydi
        self.assertEqual(ChegirmaSorovi.objects.get(zakaz=z).holat, ChegirmaSorovi.Holat.RAD)
        z = self.tayyor(z)  # qayta kiritilsa — yangi narxdan
        self.assertEqual((z.chegirma, z.jami), (200_000, 800_000))

    def test_tolovli_zakazda_qayta_kiritiladi_va_libos_beriladi(self):
        z = self.almashtir(self.tolovli(), self.b)
        self.assertEqual((z.chegirma, z.jami, z.holat), (0, 2_500_000, Zakaz.Holat.BRON))
        z = self.tayyor(z)  # avans olingan bo'lsa ham — libos almashgani uchun
        self.assertEqual((z.chegirma, z.jami, z.holat), (500_000, 2_000_000, Zakaz.Holat.BRON))
        tolov_qabul(salon=self.salon, xodim=self.malika, tur=Tolov.Tur.QOLDIQ, summa=1_500_000, zakaz=z)
        z.refresh_from_db()
        self.assertEqual(z.tolangan_sana, timezone.localdate())
        self.assertEqual(Bron.objects.get(zakaz=z).turi, Bron.Turi.MUSTAHKAM)
        libos_berish(salon=self.salon, xodim=self.malika, zakaz=z, zaloglar=[{'turi': 'pul', 'summa': 1_000_000}])
        self.assertEqual(Zakaz.objects.get(id=z.id).holat, Zakaz.Holat.BERILDI)

    def test_almashmagan_tolovli_zakazda_qoida_eski(self):
        z = self.zakaz(kun(10), avans=500_000)
        with self.assertRaises(ChegirmaXatosi):
            self.tayyor(z)

    def test_tolovli_zakazga_boshqa_chegirmani_rahbar_kiritadi(self):
        z = self.almashtir(self.tolovli(), self.b)
        with self.assertRaises(ChegirmaXatosi) as c:
            chegirma_sorash(salon=self.salon, xodim=self.malika, zakaz=z, sabab='boshqa', foiz=10)
        self.assertIn("rahbar o'zi kiritadi", str(c.exception))
        self.assertEqual(Zakaz.objects.get(id=z.id).holat, Zakaz.Holat.BRON)  # «tasdiq kutilmoqda»ga o'tib qolmaydi
        s = chegirma_sorash(salon=self.salon, xodim=self.rahbar, zakaz=z, sabab='boshqa', foiz=10)
        z.refresh_from_db()
        self.assertEqual((s.holat, z.chegirma, z.jami, z.holat),
                         (ChegirmaSorovi.Holat.TASDIQLANDI, 250_000, 2_250_000, Zakaz.Holat.BRON))

    def test_qayta_kiritilgan_tayyor_chegirma_olib_tashlanadi(self):
        z = self.tayyor(self.almashtir(self.tolovli(), self.b))
        z = chegirmani_olib_tashlash(salon=self.salon, xodim=self.malika, zakaz=z)
        self.assertEqual((z.chegirma, z.jami, z.holat), (0, 2_500_000, Zakaz.Holat.BRON))

    def test_chegirma_tolangan_summadan_oshsa_toxtatiladi(self):
        """To'liq to'langan zakaz arzon libosga o'tgan: farq almashtirishda qaytarilgan — chegirma ortiqcha pul qoldirardi."""
        z = self.almashtir(self.tolovli(avans=1_600_000), self.c, usul='naqd')
        self.assertEqual((z.jami, z.qaytarildi_summa), (1_000_000, 600_000))
        with self.assertRaises(ChegirmaXatosi) as c:
            self.tayyor(z)
        self.assertIn("to'langan summadan oshib ketadi", str(c.exception))
        z.refresh_from_db()
        self.assertEqual((z.chegirma, z.jami), (0, 1_000_000))

    def test_chegirma_toliq_tolangan_qilsa_daromad_sanasi_qoyiladi(self):
        z = self.almashtir(self.tolovli(avans=1_600_000), self.b)  # to'liq to'langan edi — endi qoldiq 900 000
        self.assertEqual((z.jami, z.tolangan_sana), (2_500_000, None))
        chegirma_sorash(salon=self.salon, xodim=self.rahbar, zakaz=z, sabab='boshqa', summa=900_000)
        z.refresh_from_db()
        self.assertEqual((z.jami, z.tolangan_sana, z.holat), (1_600_000, timezone.localdate(), Zakaz.Holat.BRON))

    def test_kutilayotgan_sorov_bekor_boladi(self):
        z = self.zakaz(kun(10))
        s = chegirma_sorash(salon=self.salon, xodim=self.malika, zakaz=z, sabab='boshqa', summa=300_000)
        z = self.almashtir(Zakaz.objects.get(id=z.id), self.b)
        s.refresh_from_db()
        self.assertEqual((z.holat, z.jami, s.holat), (Zakaz.Holat.VAQTINCHALIK, 2_500_000, ChegirmaSorovi.Holat.RAD))
        with self.assertRaises(ChegirmaXatosi):  # eski narxga so'ralgan summa yangi narxga tasdiqlanib ketmaydi
            chegirma_qarori(salon=self.salon, rahbar=self.rahbar, sorov=s, tasdiqlash=True)


class ChangeAPITests(ChangeBase):
    def api(self, xodim):
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION='Bearer ' + make_staff_token(xodim))
        return c

    def test_api(self):
        c = self.api(self.malika)
        z = self.zakaz(kun(20), avans=1_000_000)
        base = f'/api/zakazlar/{z.id}/'
        r = c.post(base + 'sana-kochirish/', {'dan': str(kun(25)), 'gacha': str(kun(27)),
                                              'sabab': 'sana'}, format='json')
        self.assertEqual((r.status_code, r.json()['olib_ketish']), (200, str(kun(25))))
        r = c.post(base + 'libos-almashtirish/', {'eski': self.a.id, 'yangi': self.b.id}, format='json')
        self.assertEqual((r.status_code, r.json()['jami']), (200, 2_500_000))
        self.assertEqual(c.post(base + 'bekor/', {}, format='json').status_code, 400)  # sabab yo'q
        r = c.post(base + 'bekor/', {'sabab': 'fikr o\'zgardi'}, format='json')
        self.assertEqual((r.status_code, r.json()['holat'], r.json()['qaytarilgan_avans']),
                         (200, 'bekor', 500_000))
        tarix = c.get(base + 'tarix/').json()
        self.assertEqual([t['harakat'] for t in tarix],
                         ['sana_kochirildi', 'libos_almashtirildi', 'bekor_qilindi'])

    def test_uzun_sabab_maydon_xatosi(self):
        """(734) Bekor qilish, sana ko'chirish va libos almashtirish sababi tarixga (300 belgi) yoziladi, lekin chegarasi yo'q
        edi: uzun sabab maydon xatosi emas, umumiy «Kiritilgan qiymat juda katta» bilan rad etilardi. Endi — «Sabab» maydoni xatosi."""
        c = self.api(self.malika)
        z = self.zakaz(kun(20))
        base = f'/api/zakazlar/{z.id}/'
        for yol, tana in (('bekor/', {}), ('sana-kochirish/', {'dan': str(kun(25)), 'gacha': str(kun(27))}),
                          ('libos-almashtirish/', {'eski': self.a.id, 'yangi': self.b.id})):
            r = c.post(base + yol, {**tana, 'sabab': 'x' * 301}, format='json')
            self.assertEqual(r.status_code, 400, yol)
            self.assertIn('sabab', r.json(), yol)
        r = c.post(base + 'bekor/', {'sabab': 'x' * 300}, format='json')  # chegarada — o'tadi
        self.assertEqual(r.status_code, 200)
        # chegirma so'rovi: ruxsat etilgan 300 belgilik izoh oldiga tanlov nomi qo'shiladi — so'rov rad etilmasin
        for xodim, libos in ((self.malika, self.b), (self.rahbar, self.c)):
            z = self.zakaz(kun(20), libos=libos, telefon=f'+99890{xodim.id}')
            r = self.api(xodim).post(f'/api/zakazlar/{z.id}/chegirma/', {'summa': 1000, 'sabab': 'doimiy_mijoz', 'izoh': 'y' * 300},
                                     format='json')
            self.assertIn(r.status_code, (200, 201), r.content)

    def test_uzun_matn_egizaklari(self):
        """(734) egizaklar: bazadagi chegaradan uzun matn maydon xatosi bilan rad etilsin («juda uzun» umumiy xatosi emas)."""
        from apps.catalog.views import LibosYaratSerializer, LiboslarOmmaviySerializer
        from .views import ZakazYaratishSerializer, ZalogSerializer
        for ser, tana, maydon in (
                (ZalogSerializer, {'turi': 'hujjat', 'hujjat_turi': 'x' * 51, 'hujjat_raqami': '1'}, 'hujjat_turi'),
                (ZalogSerializer, {'turi': 'hujjat', 'hujjat_turi': 'p', 'hujjat_raqami': '1' * 51}, 'hujjat_raqami'),
                (ZalogSerializer, {'turi': 'tillo', 'tavsif': 'x' * 301, 'ogirlik_gr': '1'}, 'tavsif'),
                (ZakazYaratishSerializer, {'telefon': '+998901', 'fio': 'x' * 201, 'dan': str(kun(5)), 'gacha': str(kun(6)),
                                           'liboslar': [self.a.id]}, 'fio'),
                (LibosYaratSerializer, {'nomi': 'L', 'kategoriya': self.kat.id, 'olcham': 'x' * 21}, 'olcham'),
                (LibosYaratSerializer, {'nomi': 'L', 'kategoriya': self.kat.id, 'rang': 'x' * 51}, 'rang'),
                (LiboslarOmmaviySerializer, {'dan': 1, 'gacha': 2, 'kategoriya': self.kat.id,
                                             'qatorlar': {'1': {'olcham': 'x' * 21}}}, 'qatorlar'),
                (LiboslarOmmaviySerializer, {'dan': 1, 'gacha': 2, 'kategoriya': self.kat.id,
                                             'qatorlar': {'1': {'rang': 'x' * 51}}}, 'qatorlar')):
            s = ser(data=tana)
            self.assertFalse(s.is_valid(), (ser.__name__, maydon))
            self.assertIn(maydon, s.errors, (ser.__name__, s.errors))

    def test_sotuvchi_qoidadan_tashqari_foiz_bera_olmaydi(self):
        z = self.zakaz(kun(3), avans=1_000_000)
        r = self.api(self.malika).post(f'/api/zakazlar/{z.id}/bekor/',
                                       {'sabab': 'x', 'qaytariladigan_foiz': 100}, format='json')
        self.assertEqual(r.status_code, 409)

    def test_boshqa_salon_zakazi_topilmaydi(self):
        z = self.zakaz(kun(20))
        _, xodim_b, _ = salon_yarat('b')
        r = self.api(xodim_b).post(f'/api/zakazlar/{z.id}/bekor/', {'sabab': 'x'}, format='json')
        self.assertEqual(r.status_code, 404)
