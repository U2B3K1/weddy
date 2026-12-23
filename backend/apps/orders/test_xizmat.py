"""Salonchi xizmatlari (346): narx hisobi, rahbar/sotuvchi huquqi, to'lov himoyasi, bonus va hisobot."""
from datetime import timedelta

from rest_framework.test import APIClient

from apps.cash.models import Tolov
from apps.cash.services import smenaga_qoshilish, tolov_qabul
from apps.tenants.auth import make_staff_token
from apps.tenants.models import Xodim

from .changes import OzgartirishXatosi, libosni_almashtirish
from .discounts import tayyor_chegirma_qollash
from .models import Salonchi, TayyorChegirma, XizmatTuri, ZakazXizmat
from .test_changes import ChangeBase, kun
from .xizmatlar import (xizmat_turi_saqlash, zakazdagi_xizmatni_ozgartirish, zakazdan_xizmatni_olish,
                        zakazga_xizmat_qoshish)


class XizmatBase(ChangeBase):
    def setUp(self):
        super().setUp()
        self.makiyaj = xizmat_turi_saqlash(salon=self.salon, xodim=self.rahbar, nomi='Makiyaj', narx=500_000, tannarx=300_000)
        self.salonchi = Salonchi.objects.create(salon=self.salon, ism='Dilfuza')

    def qosh(self, z, xodim=None, **kw):
        kw.setdefault('turi_id', self.makiyaj.id)
        return zakazga_xizmat_qoshish(salon=self.salon, xodim=xodim or self.malika, zakaz=z, **kw)


class NarxTests(XizmatBase):
    def test_libos_narxi_ozgarmaydi_xizmat_jamiga_qoshiladi(self):
        z = self.zakaz(kun(10))
        self.assertEqual(z.jami, 2_000_000)
        z = self.qosh(z, salonchi_id=self.salonchi.id)
        self.assertEqual((z.asosiy_narx, z.salonchi_xizmati, z.jami), (2_000_000, 500_000, 2_500_000))
        q = z.salonchi_xizmatlari.get()
        self.assertEqual((q.narx, q.tannarx, q.salonchi_id, q.nomi), (500_000, 300_000, self.salonchi.id, 'Makiyaj'))

    def test_chegirma_xizmatga_tushmaydi(self):
        z = self.qosh(self.zakaz(kun(10)))
        t = TayyorChegirma.objects.create(salon=self.salon, nomi='10%', foiz=10)
        tayyor_chegirma_qollash(salon=self.salon, xodim=self.malika, zakaz=z, tayyor=t)
        z.refresh_from_db()
        self.assertEqual((z.chegirma, z.jami), (200_000, 1_800_000 + 500_000))

    def test_ustama_xizmatga_tushmaydi(self):
        z = self.zakaz(kun(10))
        z.ustama_foiz = 10
        z.save()
        z = self.qosh(z)
        self.assertEqual((z.ustama, z.jami), (200_000, 2_000_000 + 200_000 + 500_000))

    def test_libos_almashganda_xizmat_qoladi(self):
        z = self.qosh(self.zakaz(kun(10)))
        z = libosni_almashtirish(salon=self.salon, xodim=self.malika, zakaz=z, eski_libos=self.a, yangi_libos=self.b)
        self.assertEqual((z.asosiy_narx, z.jami), (2_500_000, 3_000_000))

    def test_katalog_narxi_ozgarsa_eski_zakaz_ozgarmaydi(self):
        z = self.qosh(self.zakaz(kun(10)))
        xizmat_turi_saqlash(salon=self.salon, xodim=self.rahbar, id=self.makiyaj.id, narx=800_000)
        z.refresh_from_db()
        self.assertEqual(z.salonchi_xizmati, 500_000)
        z2 = self.qosh(self.zakaz(kun(20), libos=self.b, telefon='+998902'))
        self.assertEqual(z2.salonchi_xizmati, 800_000)


class HuquqTests(XizmatBase):
    def test_sotuvchi_narxni_ozgartira_olmaydi_rahbar_oladi(self):
        z = self.zakaz(kun(10))
        with self.assertRaises(OzgartirishXatosi):
            self.qosh(z, narx=400_000)
        z = self.qosh(z, xodim=self.rahbar, narx=400_000)
        self.assertEqual(z.salonchi_xizmati, 400_000)
        q = z.salonchi_xizmatlari.get()
        with self.assertRaises(OzgartirishXatosi):
            zakazdagi_xizmatni_ozgartirish(salon=self.salon, xodim=self.malika, zakaz=z, qator_id=q.id, narx=450_000)
        z = zakazdagi_xizmatni_ozgartirish(salon=self.salon, xodim=self.rahbar, zakaz=z, qator_id=q.id, narx=450_000)
        self.assertEqual(z.jami, 2_450_000)

    def test_xizmat_salonchisi_almashsa_tarixda_qoladi(self):
        # haq (tannarx) shu salonchiga yoziladi: qatorni boshqa salonchiga o'tkazish iz qoldirsin
        from .models import ZakazTarixi
        z = self.qosh(self.zakaz(kun(10)), salonchi_id=self.salonchi.id)
        q = z.salonchi_xizmatlari.get()
        s2 = Salonchi.objects.create(salon=self.salon, ism='Gulnora')
        zakazdagi_xizmatni_ozgartirish(salon=self.salon, xodim=self.malika, zakaz=z, qator_id=q.id, salonchi_id=s2.id)
        t = ZakazTarixi.objects.filter(zakaz=z, harakat='xizmat_salonchi').get()
        self.assertEqual((t.eski, t.yangi, t.xodim_id), ('Makiyaj: Dilfuza', 'Gulnora', self.malika.id))
        zakazdagi_xizmatni_ozgartirish(salon=self.salon, xodim=self.malika, zakaz=z, qator_id=q.id, salonchi_id=s2.id)  # o'zgarmadi
        self.assertEqual(ZakazTarixi.objects.filter(zakaz=z, harakat='xizmat_salonchi').count(), 1)

    def test_katalogni_faqat_rahbar_ozgartiradi(self):
        with self.assertRaises(OzgartirishXatosi):
            xizmat_turi_saqlash(salon=self.salon, xodim=self.malika, nomi='Soch', narx=100_000)
        with self.assertRaises(OzgartirishXatosi):
            xizmat_turi_saqlash(salon=self.salon, xodim=self.rahbar, nomi='makiyaj', narx=1)  # takror nom

    def test_ochirilgan_tur_zakazga_qoshilmaydi(self):
        xizmat_turi_saqlash(salon=self.salon, xodim=self.rahbar, id=self.makiyaj.id, faol=False)
        with self.assertRaises(OzgartirishXatosi):
            self.qosh(self.zakaz(kun(10)))

    def test_boshqa_salon_salonchisi_olinmaydi(self):
        from apps.bookings.tests import salon_yarat
        salon2, _, _ = salon_yarat('boshqa')
        s2 = Salonchi.objects.create(salon=salon2, ism='Begona')
        with self.assertRaises(OzgartirishXatosi):
            self.qosh(self.zakaz(kun(10)), salonchi_id=s2.id)


class TolovTests(XizmatBase):
    def test_xizmat_olinsa_ortiqcha_tolov_qaytariladi(self):
        z = self.qosh(self.zakaz(kun(10)))
        tolov_qabul(salon=self.salon, xodim=self.malika, tur=Tolov.Tur.AVANS, summa=2_500_000, zakaz=z)
        z.refresh_from_db()
        z = zakazdan_xizmatni_olish(salon=self.salon, xodim=self.malika, zakaz=z, qator_id=z.salonchi_xizmatlari.get().id)
        self.assertEqual((z.jami, z.salonchi_xizmati, z.qaytarildi_summa), (2_000_000, 0, 500_000))
        self.assertFalse(ZakazXizmat.objects.exists())

    def test_narx_tushsa_ortiqcha_qaytadi(self):
        z = self.qosh(self.zakaz(kun(10)))
        tolov_qabul(salon=self.salon, xodim=self.malika, tur=Tolov.Tur.AVANS, summa=2_500_000, zakaz=z)
        z.refresh_from_db()
        smenaga_qoshilish(salon=self.salon, xodim=self.rahbar)  # qaytarim ishtirok etgan xodim smenasidan chiqadi
        z = zakazdagi_xizmatni_ozgartirish(salon=self.salon, xodim=self.rahbar, zakaz=z,
                                           qator_id=z.salonchi_xizmatlari.get().id, narx=300_000)
        self.assertEqual((z.jami, z.qaytarildi_summa), (2_300_000, 200_000))

    def test_xizmat_qoshilsa_toliq_tolangan_zakaz_qoldiqli_boladi(self):
        z = self.zakaz(kun(10))
        tolov_qabul(salon=self.salon, xodim=self.malika, tur=Tolov.Tur.AVANS, summa=2_000_000, zakaz=z)
        z.refresh_from_db()
        self.assertIsNotNone(z.tolangan_sana)
        z = self.qosh(z)
        self.assertIsNone(z.tolangan_sana)  # qoldiq 500 000 — daromad qoldiq to'langach tan olinadi


class APITests(XizmatBase):
    def setUp(self):
        super().setUp()
        self.c1 = APIClient()
        self.c1.credentials(HTTP_AUTHORIZATION=f'Bearer {make_staff_token(self.malika)}')
        self.c2 = APIClient()
        self.c2.credentials(HTTP_AUTHORIZATION=f'Bearer {make_staff_token(self.rahbar)}')

    def test_zakaz_bilan_birga_xizmat(self):
        r = self.c1.post('/api/zakazlar/', {'telefon': '+998905550000', 'dan': str(kun(10)), 'gacha': str(kun(12)),
                                             'liboslar': [self.a.id], 'salonchi': self.salonchi.id,
                                             'xizmatlar': [{'tur': self.makiyaj.id}]}, format='json')
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual((r.json()['jami'], r.json()['salonchi_xizmati']), (2_500_000, 500_000))
        t = self.c1.get(f"/api/zakazlar/{r.json()['id']}/").json()
        self.assertEqual((t['jami_xizmatsiz'], t['jami']), (2_000_000, 2_500_000))
        self.assertEqual(t['salonchi_xizmatlari'][0]['salonchi_id'], self.salonchi.id)  # zakazning salonchisi

    def test_yaroqsiz_xizmat_qiymati_500_emas(self):
        # `xizmatlar` — DictField: ichidagi qiymatlar tekshirilmasdi, «tur»: «abc» ORM da ValueError → 500
        from .models import Zakaz
        for i, x in enumerate([{'tur': 'abc'}, {'tur': self.makiyaj.id, 'salonchi': 'x'}, {'tur': [1]},
                               {'tur': self.makiyaj.id, 'narx': 'abc'}, {}]):
            tel = f'+99890555100{i}'
            r = self.c1.post('/api/zakazlar/', {'telefon': tel, 'dan': str(kun(10)), 'gacha': str(kun(12)),
                                                 'liboslar': [self.a.id], 'xizmatlar': [x]}, format='json')
            self.assertIn(r.status_code, (400, 409), (x, r.status_code, r.content[:200]))
            self.assertFalse(Zakaz.objects.filter(mijoz__telefon=tel).exists(), x)
        # chegaradan katta narx — servisning aniq xabari (`detail` satr), ichma-ich maydon xatosi emas
        r = self.c2.post('/api/zakazlar/', {'telefon': '+998905551009', 'dan': str(kun(10)), 'gacha': str(kun(12)),
                                            'liboslar': [self.a.id], 'xizmatlar': [{'tur': self.makiyaj.id, 'narx': 200_000_000}]},
                         format='json')
        self.assertEqual(r.status_code, 409, r.content)
        self.assertIn('100 000 000', r.json()['detail'])

    def test_xato_xizmat_zakazni_ochmaydi(self):
        from .models import Zakaz
        r = self.c1.post('/api/zakazlar/', {'telefon': '+998905550001', 'dan': str(kun(10)), 'gacha': str(kun(12)),
                                             'liboslar': [self.a.id], 'xizmatlar': [{'tur': self.makiyaj.id, 'narx': 1}]},
                         format='json')
        self.assertEqual(r.status_code, 409)
        self.assertFalse(Zakaz.objects.filter(mijoz__telefon='+998905550001').exists())

    def test_katalog_va_qator_endpointlari(self):
        self.assertEqual([t['nomi'] for t in self.c1.get('/api/xizmat-turlari/').json()], ['Makiyaj'])
        r = self.c1.post('/api/xizmat-turlari/', {'nomi': 'Soch', 'narx': 100_000}, format='json')
        self.assertEqual(r.status_code, 409)  # sotuvchi katalogga yozmaydi
        r = self.c2.post('/api/xizmat-turlari/', {'nomi': 'Soch', 'narx': 100_000, 'tannarx': 60_000}, format='json')
        self.assertEqual(r.status_code, 201)
        z = self.zakaz(kun(10))
        r = self.c1.post(f'/api/zakazlar/{z.id}/xizmatlar/', {'tur': r.json()['id']}, format='json')
        self.assertEqual((r.status_code, r.json()['jami']), (200, 2_100_000))
        qid = z.salonchi_xizmatlari.get().id
        r = self.c1.patch(f'/api/zakazlar/{z.id}/xizmatlar/{qid}/', {'narx': 50_000}, format='json')
        self.assertEqual(r.status_code, 409)
        r = self.c1.delete(f'/api/zakazlar/{z.id}/xizmatlar/{qid}/')
        self.assertEqual((r.status_code, r.json()['jami']), (200, 2_000_000))

    def test_tannarx_faqat_rahbarga(self):
        # FT-3.5: tannarx faqat rahbarga — libos tannarxi kabi salonchi haqi (salon ulushi shundan ko'rinadi) ham
        z = self.qosh(self.zakaz(kun(10)))
        self.assertNotIn('tannarx', self.c1.get('/api/xizmat-turlari/').json()[0])
        self.assertEqual(self.c2.get('/api/xizmat-turlari/').json()[0]['tannarx'], 300_000)
        self.assertNotIn('tannarx', self.c1.get(f'/api/zakazlar/{z.id}/').json()['salonchi_xizmatlari'][0])
        self.assertEqual(self.c2.get(f'/api/zakazlar/{z.id}/').json()['salonchi_xizmatlari'][0]['tannarx'], 300_000)

    def test_hujjatda_alohida_qator(self):
        from .hujjatlar import shartnoma
        z = self.qosh(self.zakaz(kun(10)), salonchi_id=self.salonchi.id)
        h = shartnoma(z)
        self.assertEqual(h['salonchi_xizmatlari'], [{'nomi': 'Makiyaj — Dilfuza', 'narx': 500_000}])
        self.assertEqual((h['narx']['salonchi_xizmati'], h['narx']['jami']), (500_000, 2_500_000))


class HisobotTests(XizmatBase):
    def qaytarilgan(self):
        from .rental import libos_berish, libos_qaytarish
        z = self.qosh(self.zakaz(kun(0)), salonchi_id=self.salonchi.id)
        tolov_qabul(salon=self.salon, xodim=self.malika, tur=Tolov.Tur.AVANS, summa=z.jami, zakaz=z)
        z.refresh_from_db()
        libos_berish(salon=self.salon, xodim=self.malika, zakaz=z,
                     zaloglar=[{'turi': 'hujjat', 'hujjat_turi': 'pasport', 'hujjat_raqami': 'AA1234567'}])
        libos_qaytarish(salon=self.salon, xodim=self.malika, zakaz=z)
        z.refresh_from_db()
        return z

    def test_bonus_xizmatsiz_summadan(self):
        from apps.finance import reports
        from apps.tenants.models import sozlama
        soz = sozlama(self.salon)
        soz.sotuvchi_bonusi, soz.bonus_foiz = True, 10
        soz.save()
        z = self.qaytarilgan()
        self.malika.rol = Xodim.Rol.SOTUVCHI
        self.malika.save()
        sana = z.qaytarish_akti.sana
        b = next(q for q in reports.sotuvchi_bonuslari(self.salon, sana.year, sana.month)['sotuvchilar'] if q['id'] == self.malika.id)
        self.assertEqual((b['tushum'], b['bonus']), (2_000_000, 200_000))  # 2 500 000 emas: xizmatdan bonus yo'q

    def test_salonchi_xizmatlari_hisoboti(self):
        from apps.finance import statistika
        z = self.qaytarilgan()
        sana = z.qaytarish_akti.sana
        h = statistika.salonchi_xizmatlari(self.salon, sana, sana)
        self.assertEqual(len(h['qatorlar']), 1)
        q = h['qatorlar'][0]
        self.assertEqual((q[0], q[1], q[4], q[5], q[6], q[7]), ('Dilfuza', 'Makiyaj', 500_000, 300_000, 200_000, 'Ha'))
        self.assertEqual(h['jami'][4:7], [500_000, 300_000, 200_000])
        self.assertEqual(statistika.salonchi_xizmatlari(self.salon, sana - timedelta(days=5), sana - timedelta(days=1))['qatorlar'], [])


class SalonChegarasiTests(APITests):
    """Boshqa salonning xizmat turi, salonchisi, zakazi va xizmat qatori — ko'rinmaydi va o'zgarmaydi."""

    def setUp(self):
        super().setUp()
        from apps.bookings.tests import salon_yarat
        self.salon2, _, _ = salon_yarat('boshqa')
        self.rahbar2 = Xodim.objects.create(salon=self.salon2, ism='R2', rol=Xodim.Rol.RAHBAR)
        self.tur2 = xizmat_turi_saqlash(salon=self.salon2, xodim=self.rahbar2, nomi='Soch', narx=300_000, tannarx=100_000)
        self.salonchi2 = Salonchi.objects.create(salon=self.salon2, ism='Begona')
        self.c3 = APIClient()
        self.c3.credentials(HTTP_AUTHORIZATION=f'Bearer {make_staff_token(self.rahbar2)}')

    def test_begona_id_lar(self):
        self.assertNotIn(self.makiyaj.id, [t['id'] for t in self.c3.get('/api/xizmat-turlari/?hammasi=1').json()])
        self.assertEqual(self.c3.patch(f'/api/xizmat-turlari/{self.makiyaj.id}/', {'narx': 1}, format='json').status_code, 404)
        self.makiyaj.refresh_from_db()
        self.assertEqual(self.makiyaj.narx, 500_000)
        z = self.qosh(self.zakaz(kun(10)))
        qator = z.salonchi_xizmatlari.get()
        # begona salon rahbari bu zakazga va qatoriga tega olmaydi
        self.assertEqual(self.c3.post(f'/api/zakazlar/{z.id}/xizmatlar/', {'tur': self.tur2.id}, format='json').status_code, 404)
        self.assertEqual(self.c3.patch(f'/api/zakazlar/{z.id}/xizmatlar/{qator.id}/', {'narx': 1}, format='json').status_code, 404)
        self.assertEqual(self.c3.delete(f'/api/zakazlar/{z.id}/xizmatlar/{qator.id}/').status_code, 404)
        # o'z zakaziga begona salon turi va salonchisi qo'shilmaydi
        r = self.c2.post(f'/api/zakazlar/{z.id}/xizmatlar/', {'tur': self.tur2.id}, format='json')
        self.assertGreaterEqual(r.status_code, 400)
        r = self.c2.post(f'/api/zakazlar/{z.id}/xizmatlar/', {'tur': self.makiyaj.id, 'salonchi': self.salonchi2.id}, format='json')
        self.assertGreaterEqual(r.status_code, 400)
        self.assertEqual(z.salonchi_xizmatlari.count(), 1)
        r = self.c1.post('/api/zakazlar/', {'telefon': '+998905550009', 'dan': str(kun(20)), 'gacha': str(kun(22)),
                                            'liboslar': [self.a.id], 'xizmatlar': [{'tur': self.tur2.id}]}, format='json')
        self.assertGreaterEqual(r.status_code, 400)
