"""Rahbar dashbordi paneli (`GET /api/dashbord/panel/`): kunlik tushum P&L ta'rifiga mos, halol taqqoslash (oldingi teng
davr), liboslar holati, eng ko'p ijaraga berilganlar, yaqin bronlar, ruxsat va parametrlar."""
from datetime import timedelta

from django.test import SimpleTestCase
from django.utils import timezone

from apps.bookings.tests import libos_yarat
from apps.cash.models import Tolov
from apps.cash.services import smena_ochish, tolov_qabul
from apps.catalog.models import Libos
from apps.finance import reports
from apps.finance.models import Xarajat

from .models import Zakaz
from .rental import libos_berish
from .services import zakaz_yaratish
from .test_r1_royxat import Asos, kun


class PanelTests(Asos):
    def setUp(self):
        super().setUp()
        smena_ochish(salon=self.salon, xodim=self.malika, boshlangich_qoldiq=0)
        self.a = libos_yarat(self.salon, self.kat, 'A', ijara_narxi=2_000_000)
        self.b = libos_yarat(self.salon, self.kat, 'B', ijara_narxi=1_000_000)

    def yangi(self, libos, olib, telefon, avans=None):
        z = zakaz_yaratish(salon=self.salon, xodim=self.malika, telefon=telefon, olib_ketish=kun(olib),
                           qaytarish=kun(olib + 1), libos_idlari=[libos.id])
        if avans:
            tolov_qabul(salon=self.salon, xodim=self.malika, tur=Tolov.Tur.AVANS, summa=avans, zakaz=z)
        return z

    def panel(self, **params):
        return self.api(self.rahbar).get('/api/dashbord/panel/', params)

    def test_kunlik_tushum_pnl_bilan_bir_xil(self):
        self.yangi(self.a, 5, '+998901110001', avans=700_000)
        z = self.yangi(self.b, 8, '+998901110002', avans=300_000)
        # o'tgan davrdagi to'lov: 40 kun oldin (30 kunlik oynadan oldingi 30 kunga tushadi)
        Tolov.objects.filter(zakaz=z).update(vaqt=timezone.now() - timedelta(days=40))
        r = self.panel(kun=30).json()
        t = r['tushum']
        self.assertEqual(len(t['kunlar']), 30)
        self.assertEqual(t['kunlar'][-1]['summa'], 700_000)  # bugun
        bugun = timezone.localdate()
        self.assertEqual(t['jami'], reports.foyda(self.salon, bugun - timedelta(days=29), bugun)['tushum'])
        self.assertEqual(sum(k['summa'] for k in t['kunlar']), t['jami'])
        self.assertEqual(t['oldingi_jami'], 300_000)
        self.assertEqual(sum(k['oldingi'] for k in t['kunlar']), 300_000)
        self.assertEqual(t['ozgarish_foiz'], 133)  # (700 000 − 300 000) / 300 000

    def test_tushum_jarimani_ham_oladi(self):
        # sinov saloni, 2026-11-30: «Bu oy» 2,8 mln, grafik 2,6 mln ko'rsatgan — grafik jarimani olmagan
        z = self.yangi(self.a, 5, '+998901110009', avans=700_000)
        tolov_qabul(salon=self.salon, xodim=self.malika, tur=Tolov.Tur.JARIMA, summa=200_000, zakaz=z)
        t = self.panel(kun=30).json()['tushum']
        bugun = timezone.localdate()
        f = reports.foyda(self.salon, bugun - timedelta(days=29), bugun)
        self.assertEqual(t['jami'], f['tushum'] + f['jarimalar'])
        self.assertEqual((t['jami'], t['kunlar'][-1]['summa'], sum(k['summa'] for k in t['kunlar'])), (900_000, 900_000, 900_000))

    def test_kelmadi_va_qaytarilgan_tushumdan_ayiriladi(self):
        z = self.yangi(self.a, 5, '+998901110003', avans=1_000_000)
        Tolov.objects.filter(zakaz=z).update(tasdiq=Tolov.Tasdiq.KELMADI, tasdiq_vaqti=timezone.now())
        self.assertEqual(self.panel(kun=7).json()['tushum']['kunlar'][-1]['summa'], 0)

    def test_liboslar_holati_va_eng_kop_ijara(self):
        z = self.yangi(self.a, 0, '+998901110004', avans=2_000_000)
        libos_berish(salon=self.salon, xodim=self.malika, zakaz=z,
                     zaloglar=[{'turi': 'hujjat', 'hujjat_turi': 'Pasport', 'hujjat_raqami': 'AA1234567'}])
        Libos.objects.filter(id=self.b.id).update(holat=Libos.Holat.TAMIRDA)
        r = self.panel().json()
        self.assertEqual(r['liboslar'], {'jami': 2, 'bosh': 0, 'mijozda': 1, 'tozalashda': 0, 'tamirda': 1})
        self.assertEqual([(t['nomi'], t['ijara_soni'], t['tushum']) for t in r['top_liboslar']],
                         [(self.a.nomi, 1, 2_000_000)])

    def test_yaqin_bronlar_tartibi_va_qoldiq(self):
        uzoq = self.yangi(self.a, 9, '+998901110005', avans=500_000)
        yaqin = self.yangi(self.b, 2, '+998901110006')  # vaqtinchalik ham kiradi
        bekor = self.oddiy(950, holat=Zakaz.Holat.BEKOR, olib=1)
        r = self.panel().json()['yaqin_bronlar']
        self.assertEqual([b['id'] for b in r['royxat']], [yaqin.id, uzoq.id])
        self.assertNotIn(bekor.id, [b['id'] for b in r['royxat']])
        self.assertEqual(r['royxat'][1]['qoldiq'], 1_500_000)
        self.assertEqual(r['jami'], 2)

    def test_yangi_zakaz_va_mijozlar(self):
        self.yangi(self.a, 5, '+998901110007', avans=100_000)
        r = self.panel(kun=7).json()
        self.assertEqual(r['zakazlar']['soni'], 1)
        self.assertEqual(r['mijozlar']['yangi'], 1)
        self.assertIsNone(r['mijozlar']['ozgarish_foiz'])  # oldingi davrda 0 — foiz ma'nosiz

    def test_karta_grafiklari_kartadagi_raqamga_teng(self):
        # «Daromadlilik» va «Faol mijozlar» kartalaridagi kichik grafik (egasi, 2026-12-05: «grafigi ishlamayabdi» — chizilmagan
        # edi): kunlik qatorlar yig'indisi kartadagi sof foyda va faol mijozlar soniga teng
        self.yangi(self.a, 5, '+998901110021', avans=900_000)
        z = self.yangi(self.b, 8, '+998901110022', avans=300_000)
        tolov_qabul(salon=self.salon, xodim=self.malika, tur=Tolov.Tur.JARIMA, summa=50_000, zakaz=z)
        bugun = timezone.localdate()
        Xarajat.objects.create(salon=self.salon, sana=bugun - timedelta(days=3), modda='reklama', summa=200_000,
                               holat=Xarajat.Holat.TASDIQLANDI)
        Xarajat.objects.create(salon=self.salon, sana=bugun, modda='bino', summa=999_000)  # tasdiqlanmagan — kirmaydi
        r = self.panel(kun=30).json()
        f, m = r['foyda'], r['mijozlar']
        self.assertEqual((len(f['kunlar']), len(f['oldingi_kunlar']), len(m['faol_kunlar'])), (30, 30, 30))
        self.assertEqual(sum(f['kunlar']), f['sof'])
        self.assertEqual(f['sof'], reports.foyda(self.salon, bugun - timedelta(days=29), bugun)['sof_foyda'])
        self.assertEqual((f['kunlar'][-1], f['kunlar'][-4]), (1_250_000, -200_000))
        self.assertEqual(sum(f['oldingi_kunlar']), f['oldingi'])
        self.assertEqual((sum(m['faol_kunlar']), m['faol'], m['faol_kunlar'][-1]), (2, 2, 2))
        self.assertEqual(sum(m['faol_oldingi_kunlar']), m['faol_oldingi'])

    def test_ruxsat_va_parametr(self):
        self.assertEqual(self.api().get('/api/dashbord/panel/').status_code, 403)  # sotuvchi
        self.assertEqual(self.panel(kun=10).status_code, 400)
        self.assertEqual(self.panel(filial=999).status_code, 400)
        self.assertEqual(self.panel(kun=90).status_code, 200)
        yil = self.panel(kun=365)
        self.assertEqual(yil.status_code, 200)
        self.assertEqual(len(yil.json()['tushum']['kunlar']), 365)

    def test_maket_maydonlari(self):
        """Dashboard maketi (2026-12-02): kunlik zakazlar va mijozlar jamiga teng, tuzilma, bosqich, faol mijozlar, o'sish."""
        z1 = self.yangi(self.a, 0, '+998901110011', avans=2_000_000)
        self.yangi(self.b, 6, '+998901110012', avans=200_000)
        libos_berish(salon=self.salon, xodim=self.malika, zakaz=z1,
                     zaloglar=[{'turi': 'hujjat', 'hujjat_turi': 'Pasport', 'hujjat_raqami': 'AA7654321'}])
        Zakaz.objects.filter(id=z1.id).update(qaytarish=kun(-1))  # kechikkan
        r = self.panel(kun=7).json()
        self.assertEqual(sum(r['zakazlar']['kunlar']), r['zakazlar']['soni'])
        self.assertEqual(len(r['zakazlar']['oldingi_kunlar']), 7)
        self.assertEqual(sum(r['mijozlar']['kunlar']), r['mijozlar']['yangi'])
        self.assertEqual((r['mijozlar']['faol'], r['mijozlar']['qaytgan'], r['mijozlar']['faol_yangi']), (2, 0, 2))
        self.assertEqual(r['tuzilma']['jami'], 3_000_000)  # A 2 mln + B 1 mln (zakazdagi narx)
        self.assertEqual(sum(x['summa'] for x in r['tuzilma']['qator']), r['tuzilma']['jami'])
        self.assertEqual(r['bosqich'], {'bron': 1, 'mijozda': 0, 'kechikkan': 1, 'qaytdi': 0})
        bugun = timezone.localdate()
        f = reports.foyda(self.salon, bugun.replace(day=1), bugun)
        self.assertEqual(r['osish']['joriy'], f['tushum'] + f['jarimalar'])  # kirgan pul — KPI bilan bir xil ta'rif
        self.assertIn('rentabellik', r['foyda'])

    def test_bosqich_kartasi_royxat_bilan_teng(self):
        """Dashboard «Zakazlar bosqichi» kartasi bosilsa ochiladigan ro'yxat (Zakazlar) kartadagi sonni ko'rsatadi — butun
        salonda ham, filial tanlanganda ham. Avval «Bron» vaqtinchaliklarsiz, «Mijozda» kechikkanlari bilan, «Qaytdi» hamma
        vaqtdagi yopilganlar bilan ochilardi."""
        from apps.tenants.models import Filial
        from .models import QaytarishAkti
        f1 = Filial.objects.create(salon=self.salon, nomi='Chilonzor')
        f2 = Filial.objects.create(salon=self.salon, nomi='Yunusobod')
        H = Zakaz.Holat
        for i, (holat, olib, filial) in enumerate([
                (H.VAQTINCHALIK, 3, f1), (H.BRON, 4, f1), (H.CHEGIRMA_KUTILMOQDA, 5, f2), (H.BRON, 6, f2),
                (H.BERILDI, -1, f1), (H.BERILDI, -5, f1), (H.BERILDI, -2, f2),  # qaytarish 0 — muddatida, -4 va -1 — kechikkan
                (H.YOPILDI, -3, f1), (H.YOPILDI, -60, f2), (H.QAYTARILDI, -2, f2)]):
            z = self.oddiy(100 + i, holat=holat, olib=olib)
            Zakaz.objects.filter(id=z.id).update(filial=filial)
            if holat in (H.YOPILDI, H.QAYTARILDI):
                QaytarishAkti.objects.create(salon=self.salon, zakaz=z, sana=kun(olib + 1))
        karta = {'bron': 'bron_qilingan', 'mijozda': 'muddatida', 'kechikkan': 'kechikkan', 'qaytdi': None}
        for filial in (None, f1.id, f2.id):
            r = self.panel(kun=30, **({'filial': filial} if filial else {})).json()
            for k, holat in karta.items():
                holat = holat or f"qaytdi_{r['dan']}"
                royxat = self.api(self.rahbar).get('/api/zakazlar/royxat/', {
                    'holat': holat, 'sahifa': 1, **({'filial': filial} if filial else {})}).json()
                self.assertEqual(royxat['jami'], r['bosqich'][k], (filial, k))
        self.assertEqual(self.panel(kun=30).json()['bosqich'], {'bron': 4, 'mijozda': 1, 'kechikkan': 2, 'qaytdi': 2})
        self.assertEqual(self.api(self.rahbar).get('/api/zakazlar/royxat/', {'holat': 'qaytdi_xato'}).status_code, 400)

    def test_bosh_salon(self):
        r = self.panel(kun=30).json()
        self.assertEqual(r['tuzilma'], {'jami': 0, 'qator': []})
        self.assertEqual(r['bosqich'], {'bron': 0, 'mijozda': 0, 'kechikkan': 0, 'qaytdi': 0})
        self.assertEqual(r['mijozlar']['faol'], 0)
        self.assertIsNone(r['osish']['oy']['foiz'])
        self.assertEqual(r['filiallar'], [])  # filiallarga bo'linmagan salon — «Filialsiz» qatori ham yo'q

    def test_qaytgan_faqat_davrdan_oldin_ijaraga_olgan(self):
        """Sinov saloni (2026-12-02): «14 faol — 9 tasi yangi», «qaytgan 8/14» — yig'indi faoldan oshib ketgan. Davrda ikki marta
        kelgan yangi mijoz qaytgan emas; qaytgan — davr boshlanishidan oldin ham ijaraga olgan. Yangi + qaytgan = faol."""
        self.yangi(self.a, 5, '+998901110031', avans=100_000)
        self.yangi(self.b, 8, '+998901110031', avans=100_000)  # o'sha yangi mijozning ikkinchi zakazi
        eski = self.yangi(self.a, 12, '+998901110032', avans=100_000)
        Zakaz.objects.filter(id=eski.id).update(yaratilgan=timezone.now() - timedelta(days=40))
        self.yangi(self.b, 15, '+998901110032', avans=100_000)  # 40 kun oldin ham olgan mijoz qaytib keldi
        m = self.panel(kun=30).json()['mijozlar']
        self.assertEqual((m['faol'], m['qaytgan'], m['faol_yangi']), (2, 1, 1))

    def test_filialsiz_qatori_jamini_kpi_ga_tenglaydi(self):
        """Filialga bog'lanmagan pul «Filialsiz» qatorida: filiallar kartasining jami «Jami tushum» ga teng (sinov saloni,
        2026-12-02: hamma zakaz filialsiz — kartada 0 so'm, KPI'da 59,1 mln)."""
        from apps.tenants.models import Filial
        chilonzor = Filial.objects.create(salon=self.salon, nomi='Chilonzor')
        Filial.objects.create(salon=self.salon, nomi='Yunusobod')
        z = self.yangi(self.a, 5, '+998901110041', avans=700_000)
        Zakaz.objects.filter(id=z.id).update(filial=chilonzor)
        self.yangi(self.b, 8, '+998901110042', avans=300_000)  # filialsiz zakaz
        r = self.panel(kun=30).json()
        self.assertEqual([(f['nomi'], f['tushum'], f['zakazlar']) for f in r['filiallar']],
                         [('Chilonzor', 700_000, 1), ('Yunusobod', 0, 0), ('Filialsiz', 300_000, 1)])
        self.assertIsNone(r['filiallar'][-1]['id'])
        self.assertEqual(sum(f['tushum'] for f in r['filiallar']), r['tushum']['jami'])
        self.assertEqual(sum(f['zakazlar'] for f in r['filiallar']), r['zakazlar']['soni'])

    def test_daromadlilik_jarima_bilan_100_dan_oshmaydi(self):
        """Sof foyda jarimani o'z ichiga oladi — maxraj ham jarimali kirgan pul (sinov saloni, 2026-12-02: «102%»)."""
        z = self.yangi(self.a, 5, '+998901110021', avans=1_000_000)
        tolov_qabul(salon=self.salon, xodim=self.malika, tur=Tolov.Tur.JARIMA, summa=200_000, zakaz=z)
        f = self.panel(kun=30).json()['foyda']
        self.assertIsNotNone(f['rentabellik'])
        self.assertLessEqual(f['rentabellik'], 100)
        self.assertGreater(f['rentabellik'], 0)

    def test_oylar_kirgan_pul_qaytarilgani_bilan(self):
        """Oylik qator (ustunlar va «Yil» grafigi) — kunlik grafik va KPI bilan bir xil: qaytarilgan pul ayiriladi."""
        z = self.yangi(self.a, 5, '+998901110022', avans=700_000)
        smena = Tolov.objects.filter(zakaz=z).first().smena
        Tolov.objects.create(salon=self.salon, smena=smena, xodim=self.malika, tur=Tolov.Tur.VOZVRAT, summa=200_000, zakaz=z)
        r = self.panel(kun=7).json()
        self.assertEqual(len(r['oylar']), 25)
        bugun = timezone.localdate()
        self.assertEqual(r['oylar'][-1]['oy'], f'{bugun.year}-{bugun.month:02d}')
        self.assertEqual(r['oylar'][-1]['tushum'], 500_000)
        self.assertEqual(r['tushum']['kunlar'][-1]['summa'], 500_000)
        self.assertEqual(r['tushum']['jami'], 500_000)
        self.assertEqual(r['oylar'][-1]['zakazlar'], 1)


class FoizTests(SimpleTestCase):
    """`_foiz`: oldingi davr 0 — None; manfiy oldingi tushumda belgi teskari chiqmaydi (2026-12-11)."""

    def test_foiz(self):
        from .views_panel import _foiz
        self.assertIsNone(_foiz(500_000, 0))
        self.assertEqual(_foiz(700_000, 300_000), 133)
        self.assertEqual(_foiz(500_000, -100_000), 600)   # avval −600 edi
        self.assertEqual(_foiz(-300_000, -100_000), -200)
