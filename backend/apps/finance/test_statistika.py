from datetime import date, datetime, time, timedelta

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.bookings.tests import libos_yarat, salon_yarat
from apps.cash.models import Tolov
from apps.cash.services import smena_ochish, smena_yopish, tolov_qabul
from apps.catalog.models import Kategoriya
from apps.orders.changes import zakazni_bekor_qilish
from apps.orders.discounts import chegirma_qarori, chegirma_sorash
from apps.orders.models import Salonchi, Zakaz
from apps.orders.rental import libos_berish, libos_qaytarish
from apps.orders.services import zakaz_yaratish
from apps.tenants.auth import make_staff_token
from apps.tenants.models import Xodim

from . import statistika
from .services import xarajat_kiritish


def kun(n):
    return timezone.localdate() + timedelta(days=n)


class StatistikaTests(TestCase):
    """Bitta salon ssenariysi: 2 ta zakaz to'liq aylanadi, 1 tasi bekor qilinadi, xarajat va chegirma bor."""

    @classmethod
    def setUpTestData(cls):
        cls.salon, cls.malika, cls.kat = salon_yarat()
        cls.rahbar = Xodim.objects.create(salon=cls.salon, ism='Rahbar', rol=Xodim.Rol.RAHBAR)
        cls.pachka = Kategoriya.objects.create(salon=cls.salon, nomi='Pachka')
        cls.a = libos_yarat(cls.salon, cls.kat, 'A', ijara_narxi=2_000_000, tannarx=4_000_000)
        cls.b = libos_yarat(cls.salon, cls.pachka, 'B', ijara_narxi=1_000_000, tannarx=5_000_000)
        cls.c = libos_yarat(cls.salon, cls.kat, 'C', ijara_narxi=3_000_000, tannarx=6_000_000)
        cls.madina = Salonchi.objects.create(salon=cls.salon, ism='Madina', salon_nomi='Glam')
        smena_ochish(salon=cls.salon, xodim=cls.malika, boshlangich_qoldiq=1_000_000)
        t = lambda tur, summa, z=None: tolov_qabul(salon=cls.salon, xodim=cls.malika, tur=tur, summa=summa, zakaz=z)

        # 1) A: to'liq to'landi, berildi, kechikib va jarima bilan qaytdi (salonchi Madina)
        z1 = zakaz_yaratish(salon=cls.salon, xodim=cls.malika, telefon='+998901', fio='Dilnoza', olib_ketish=kun(0),
                            qaytarish=kun(0), libos_idlari=[cls.a.id], salonchi=cls.madina)
        t(Tolov.Tur.AVANS, 2_000_000, z1)
        libos_berish(salon=cls.salon, xodim=cls.malika, zakaz=z1, zaloglar=[{'turi': 'pul', 'summa': 500_000}])
        Zakaz.objects.filter(id=z1.id).update(qaytarish=kun(-2))
        libos_qaytarish(salon=cls.salon, xodim=cls.malika, zakaz=z1, jarima=100_000)
        # 2) B: chegirma 10% (rahbar tasdiqladi), to'liq to'landi, berildi (hujjat garovi), hali qaytmagan
        z2 = zakaz_yaratish(salon=cls.salon, xodim=cls.malika, telefon='+998902', fio='Nodira', olib_ketish=kun(0),
                            qaytarish=kun(3), libos_idlari=[cls.b.id], manba='instagram')
        s = chegirma_sorash(salon=cls.salon, xodim=cls.malika, zakaz=z2, sabab='doimiy_mijoz', foiz=10)
        chegirma_qarori(salon=cls.salon, rahbar=cls.rahbar, sorov=s, tasdiqlash=True)
        z2.refresh_from_db()
        t(Tolov.Tur.AVANS, 900_000, z2)
        libos_berish(salon=cls.salon, xodim=cls.malika, zakaz=z2,
                     zaloglar=[{'turi': 'hujjat', 'hujjat_turi': 'pasport', 'hujjat_raqami': 'AA1'}])
        # 3) C: avans olindi, keyin bekor qilindi (20 kun qolgan -> 50% qaytadi)
        z3 = zakaz_yaratish(salon=cls.salon, xodim=cls.malika, telefon='+998903', olib_ketish=kun(20), qaytarish=kun(22),
                            libos_idlari=[cls.c.id])
        t(Tolov.Tur.AVANS, 1_000_000, z3)
        zakazni_bekor_qilish(salon=cls.salon, xodim=cls.malika, zakaz=z3, sabab='fikri o\'zgardi')
        # 4) C: kelgusi bron (avans 500 000, qoldiq 2 500 000)
        z4 = zakaz_yaratish(salon=cls.salon, xodim=cls.malika, telefon='+998904', olib_ketish=kun(40), qaytarish=kun(41),
                            libos_idlari=[cls.c.id])
        t(Tolov.Tur.AVANS, 500_000, z4)
        # xarajatlar: rahbar (tasdiqlangan) va sotuvchi (kutmoqda)
        xarajat_kiritish(salon=cls.salon, xodim=cls.rahbar, modda='bino', summa=5_000_000)
        xarajat_kiritish(salon=cls.salon, xodim=cls.malika, modda='transport', summa=50_000)
        cls.dan, cls.gacha = kun(-5), kun(0)

    def h(self, nom):
        return statistika.HISOBOTLAR[nom](self.salon, self.dan, self.gacha)

    def qator(self, hisobot, birinchi):
        return next(q for q in hisobot['qatorlar'] if q[0] == birinchi)

    def test_libos_samaradorligi(self):
        h = self.h('libos')
        a = self.qator(h, 'A Libos A')
        self.assertEqual(a[2:6], [1, 2_000_000, 4_000_000, 50.0])  # 1 marta berilgan, tushum 2 mln, tannarx 4 mln, qoplash 2/4
        self.assertEqual(a[6], kun(0))
        self.assertEqual(self.qator(h, 'C Libos C')[2:4], [0, 0])  # bekor qilingan va kelgusi bron hisobga kirmaydi
        self.assertEqual(h['jami'][3], 3_000_000)
        # kanvas «Qaysi libos o'zini oqladi»: jami qatorida umumiy tannarx va umumiy qoplash (tannarxi bor liboslar)
        bor = [q for q in h['qatorlar'] if q[4]]
        self.assertEqual(h['jami'][4], sum(q[4] for q in bor))
        self.assertIsNotNone(h['jami'][5])

    def test_kategoriya_va_sotuvchi(self):
        k = self.h('kategoriya')
        self.assertEqual(self.qator(k, 'Milliy')[1:], [1, 2_000_000])
        self.assertEqual(self.qator(k, 'Pachka')[1:], [1, 1_000_000])
        s = self.qator(self.h('sotuvchi'), 'Malika')
        # 4 ta yangi — Dashboard ta'rifi: avansi davrda olingan (keyin bekor qilingani ham, avans olingan kuni sanaladi),
        # 2 tasi to'langan, tushum 2 000 000 + 900 000, 1 chegirma tasdiqlangan
        self.assertEqual(s[1:], [4, 2, 2_900_000, 1, 0])

    def test_salonchi_va_manba(self):
        self.assertEqual(self.qator(self.h('salonchi'), 'Madina')[2:], [1, 2_000_000])
        m = self.h('manba')
        self.assertEqual(self.qator(m, 'Salonchi')[1:], [1, 2_000_000])
        self.assertEqual(self.qator(m, 'Instagram')[1:], [1, 900_000])

    def test_zaloglar_birlashgan(self):
        """R2: reestr va statistika bitta hisobotda — salondagilar tepada, davrda qaytarilganlari ostida, turi bo'yicha qo'shimcha."""
        r = self.h('zalog')
        self.assertEqual([(q[1], q[2], q[6]) for q in r['qatorlar']], [('Hujjat', '#2', 'Saqlanmoqda'), ('Pul', '#1', 'Qaytarildi')])
        self.assertEqual((r['jami'][0], r['jami'][4]), ('Salonda 1 ta', 0))  # qaytarilgan pul garovi salondagi pulga kirmaydi
        st = r['qoshimcha']
        self.assertEqual(self.qator(st, 'Pul')[1:], [1, 1, 0, 0])
        self.assertEqual(self.qator(st, 'Hujjat')[1:], [1, 0, 0, 1])
        self.assertNotIn('zalog-statistika', statistika.HISOBOTLAR)

    def test_bekor_va_kechikish(self):
        b = self.h('bekor')
        self.assertEqual(b['qatorlar'][0][3:], ["fikri o'zgardi", 500_000, 500_000])
        k = self.h('kechikish')
        self.assertEqual(k['qatorlar'][0][4:], [2, 100_000, 100_000, 0])  # 2 kun kechikdi, jarima garovdan ushlandi

    def test_xarajat_va_pul_oqimi(self):
        x = self.h('xarajat')
        self.assertEqual(self.qator(x, 'Bino ijarasi')[1:], [5_000_000, 0])
        self.assertEqual(self.qator(x, 'Transport')[1:], [0, 50_000])  # tasdiq kutmoqda
        p = self.qator(self.h('pul-oqimi'), 'Naqd')
        # tushum: avanslar 2 000 000 + 900 000 + 1 000 000 + 500 000 + jarima 100 000
        self.assertEqual(p[1:], [4_500_000, 500_000, 500_000, 50_000, 500_000, 0, 0, 3_950_000])

    def test_kassa_bandlik_kelgusi_chegirma(self):
        smena_yopish(salon=self.salon, xodim=self.malika, fakt_qoldiq=4_940_000, izoh='10 ming yetmadi')
        k = self.h('kassa')
        self.assertEqual(k['qatorlar'][0][8:10], [4_950_000, 4_940_000])  # kerak edi, sanaldi
        self.assertEqual((k['qatorlar'][0][2], k['jami'][2]), (-10_000, -10_000))  # kamomad
        b = statistika.bandlik(self.salon, kun(0), kun(9))
        self.assertEqual(self.qator(b, 'B Libos B')[1:], [5, 50.0])  # 0..3 kun + 1 bufer = 5 kun / 10
        kel = self.h('kelgusi')
        self.assertEqual(kel['jami'][1:], [1, 500_000, 2_500_000])
        self.assertRegex(kel['qatorlar'][0][0], r'^[A-Z][a-z]+ \d{4}$')  # «Noyabr 2026», «2026-11» emas
        self.assertEqual(statistika.oy_nomi('2026-10'), 'Oktabr 2026')
        ch = self.h('chegirma')
        self.assertEqual(ch['qatorlar'][0][1:], ['Malika', '10%', 'Doimiy mijoz', 'Tasdiqlandi', 100_000, 'Rahbar'])

    def test_xodimlar_nazorati(self):
        smena_yopish(salon=self.salon, xodim=self.malika, fakt_qoldiq=4_940_000, izoh='10 ming yetmadi')
        n = self.h('nazorat')
        # 1 smena, kamomad 10 000, 4 yangi zakaz (tushum 3,9 mln), 1 bekor qilgan (50% — 500 000 qaytargan), 1 chegirma so'ragan
        # yangi zakazlar — 3 (bekor qilingani Sotuvchilar hisobotidagidek kirmaydi)
        self.assertEqual(self.qator(n, 'Malika')[1:], ['kamomad 1 marta', -10_000, 1, 4, 3_900_000, 1, 500_000, 1, 0])  # yangi = Sotuvchilardagi 4
        self.assertEqual([q[0] for q in n['qatorlar']], ['Malika'])  # amali yo'q rahbar ro'yxatda yo'q
        k = self.h('kassa')
        self.assertEqual(k['qatorlar'][0][4:8], [4_500_000, 0, 500_000, 50_000])  # naqd kirdi, naqdsiz, qaytarildi, kassadan xarajat

    def test_seyf_farqi_kunlik_kassa_va_nazoratda(self):
        """C-11: kechasi seyfdan kamaygan pul (oldingi yopishdagi seyf − ochishda sanalgan) hisobotlarda ko'rinadi."""
        smena_yopish(salon=self.salon, xodim=self.malika, fakt_qoldiq=4_950_000)  # seyfda 4 950 000 qoladi
        dilnoza = Xodim.objects.create(salon=self.salon, ism='Dilnoza')
        smena_ochish(salon=self.salon, xodim=dilnoza, boshlangich_qoldiq=4_900_000, izoh='rahbar 50 ming oldi')  # 50 000 kam
        k = self.h('kassa')
        nomlar = [u['nom'] for u in k['ustunlar']]
        ikkinchi = k['qatorlar'][-1]
        self.assertEqual(ikkinchi[nomlar.index('Seyf farqi')], -50_000)
        self.assertIn("Dilnoza ochishda 4 900 000 sanadi", ikkinchi[nomlar.index('Izoh')])
        self.assertIn('ochuvchi izohi: rahbar 50 ming oldi', ikkinchi[nomlar.index('Izoh')])
        self.assertIsNone(k['qatorlar'][0][nomlar.index('Seyf farqi')])  # birinchi smenaning oldingisi yo'q
        self.assertEqual(k['jami'][nomlar.index('Seyf farqi')], -50_000)
        n = self.h('nazorat')
        d = self.qator(n, 'Dilnoza')
        self.assertEqual(d[-1], -50_000)
        self.assertIn('smena ochishda seyfda farq 1 marta', d[1])
        self.assertEqual(d[2], 0)  # kassa farqiga qo'shilmaydi

    def test_bosh_liboslar(self):
        from apps.catalog.models import Libos
        Libos.objects.filter(id=self.c.id).update(yaratilgan=timezone.make_aware(datetime(2026, 1, 1)))
        h = self.h('bosh-liboslar')
        self.assertEqual([q[0] for q in h['qatorlar']], ['C Libos C'])  # A va B yaqinda berilgan

    def test_api_hammasi_ishlaydi_va_faqat_rahbarga(self):
        c = APIClient(); c.credentials(HTTP_AUTHORIZATION='Bearer ' + make_staff_token(self.rahbar))
        royxat = c.get('/api/hisobotlar/royxat/').json()
        self.assertEqual(len(royxat), 18)  # P&L + 17 («Xarajatlar» — alohida bo'lim; ikki garov hisoboti bitta; (316) xaridlar; (346) salonchi xizmatlari)
        self.assertNotIn('xarajat', [h['kalit'] for h in royxat])
        self.assertEqual({h['kalit'] for h in royxat if h.get('davrsiz')}, {'kelgusi', 'bosh-liboslar', 'xarid'})
        self.assertEqual(c.get('/api/hisobotlar/h/xarajat/').status_code, 200)  # API saqlanadi (Xarajatlar jamlanmasi)
        # B-01: «Tushum» nomli ustun hisobotlarda yo'q — rasmiy tushum faqat Foyda va zararda
        for h in royxat[1:]:
            nomlar = [u['nom'] for u in c.get(f"/api/hisobotlar/h/{h['kalit']}/").json()['ustunlar']]
            self.assertFalse([n for n in nomlar if 'tushum' in n.lower()], h['kalit'])
        for h in royxat[1:]:
            r = c.get(f"/api/hisobotlar/h/{h['kalit']}/")
            self.assertEqual(r.status_code, 200, h['kalit'])
            d = r.json()
            self.assertTrue(all(len(q) == len(d['ustunlar']) for q in d['qatorlar']), h['kalit'])
            if d['jami']:
                self.assertEqual(len(d['jami']), len(d['ustunlar']), h['kalit'])
        self.assertEqual(c.get('/api/hisobotlar/h/yoq/').status_code, 404)
        self.assertEqual(c.get('/api/hisobotlar/h/libos/?dan=2026-12-01&gacha=2026-01-01').status_code, 400)
        s = APIClient(); s.credentials(HTTP_AUTHORIZATION='Bearer ' + make_staff_token(self.malika))
        self.assertEqual(s.get('/api/hisobotlar/royxat/').status_code, 403)
        self.assertEqual(s.get('/api/hisobotlar/h/sotuvchi/').status_code, 403)

    def test_boshqa_salon_malumoti_aralashmaydi(self):
        b, xodim_b, _ = salon_yarat('b')
        for nom, fn in statistika.HISOBOTLAR.items():
            h = fn(b, self.dan, kun(60))
            raqamlar = [v for q in h['qatorlar'] for v in q if isinstance(v, int) and not isinstance(v, bool)]
            self.assertFalse(any(raqamlar), nom)


class HisobotTafsilotTests(StatistikaTests):
    """FT-18.2: statistik hisobot qatoridan uni tashkil qilgan zakazlarga."""

    def t(self, nom, kalit):
        return statistika.tafsilot(self.salon, nom, kalit, self.dan, self.gacha)

    def test_kalitlar_qatorlarga_mos(self):
        for nom in ('libos', 'kategoriya', 'sotuvchi', 'salonchi', 'manba'):
            h = self.h(nom)
            self.assertEqual(len(h['kalitlar']), len(h['qatorlar']), nom)

    def test_libos_va_kategoriya(self):
        t = self.t('libos', self.a.id)
        self.assertEqual([(q['raqam'], q['mijoz'], q['jami'], q['liboslar']) for q in t['qatorlar']],
                         [(1, 'Dilnoza', 2_000_000, ['Libos A'])])
        self.assertEqual(self.t('libos', self.c.id)['qatorlar'], [])  # bekor va hali to'lanmagan zakazlar kirmaydi
        self.assertEqual([q['raqam'] for q in self.t('kategoriya', self.pachka.id)['qatorlar']], [2])

    def test_sotuvchi_salonchi_manba(self):
        self.assertEqual((len(self.t('sotuvchi', self.malika.id)['qatorlar']), self.t('sotuvchi', self.malika.id)['jami']),
                         (2, 2_900_000))
        self.assertEqual([q['raqam'] for q in self.t('salonchi', self.madina.id)['qatorlar']], [1])
        self.assertEqual([q['raqam'] for q in self.t('manba', 'instagram')['qatorlar']], [2])

    def test_tafsilotsiz_hisobot_va_notogri_kalit(self):
        self.assertIsNone(self.t('kassa', 1))
        self.assertIsNone(self.t('libos', 'abc'))

    def test_api(self):
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION='Bearer ' + make_staff_token(self.rahbar))
        u = '/api/hisobotlar/h/libos/tafsilot/'
        j = c.get(u, {'kalit': self.a.id, 'dan': str(self.dan), 'gacha': str(self.gacha)})
        self.assertEqual((j.status_code, j.data['jami']), (200, 2_000_000))
        self.assertEqual(c.get('/api/hisobotlar/h/kassa/tafsilot/', {'kalit': 1}).status_code, 400)
        d = c.get('/api/hisobotlar/h/libos/', {'dan': str(self.dan), 'gacha': str(self.gacha)}).data
        self.assertIn('kalitlar', d)
        self.assertEqual(len(d['rasmlar']), len(d['kalitlar']))  # kanvas: har libos qatorida rasm (yo'q bo'lsa None)
        c.credentials(HTTP_AUTHORIZATION='Bearer ' + make_staff_token(self.malika))
        self.assertEqual(c.get(u, {'kalit': self.a.id}).status_code, 403)

    def test_boshqa_salon_zakazi_chiqmaydi(self):
        salon2, _, _ = salon_yarat('boshqa')
        self.assertEqual(statistika.tafsilot(salon2, 'libos', self.a.id, self.dan, self.gacha)['qatorlar'], [])


class FilialFiltrTests(StatistikaTests):
    """Hisobotlarda filial filtri: libos hisobotlari — libos filiali, zakaz hisobotlari — zakaz filiali, kassa — smena filiali."""

    def test_filtrlar(self):
        from apps.cash.models import Smena
        from apps.catalog.models import Libos
        from apps.tenants.models import Filial
        f1 = Filial.objects.create(salon=self.salon, nomi='Chilonzor')
        f2 = Filial.objects.create(salon=self.salon, nomi='Yunusobod')
        Libos.objects.filter(id=self.a.id).update(filial=f1)
        Zakaz.objects.filter(salon=self.salon, raqam=1).update(filial=f1)
        Zakaz.objects.filter(salon=self.salon, raqam=2).update(filial=f2)
        Smena.objects.filter(salon=self.salon).update(filial=f1)
        kw = dict(dan=self.dan, gacha=self.gacha)
        self.assertEqual(len(statistika.libos_samaradorligi(self.salon, filial=f1.id, **kw)['qatorlar']), 1)
        self.assertEqual(len(statistika.libos_samaradorligi(self.salon, **kw)['qatorlar']), 3)
        self.assertEqual(len(statistika.bandlik(self.salon, filial=f2.id, **kw)['qatorlar']), 0)
        self.assertEqual(statistika.kategoriyalar(self.salon, filial=f1.id, **kw)['jami'][1:], [1, 2_000_000])
        malika = lambda filial: [q for q in statistika.sotuvchilar(self.salon, filial=filial, **kw)['qatorlar'] if q[0] == 'Malika'][0]
        self.assertEqual((malika(f1.id)[3], malika(f2.id)[3], malika(None)[3]), (2_000_000, 900_000, 2_900_000))
        self.assertEqual((len(statistika.kassa(self.salon, filial=f1.id, **kw)['qatorlar']), len(statistika.kassa(self.salon, filial=f2.id, **kw)['qatorlar'])), (1, 0))

    def test_api_filtr_royxati(self):
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION='Bearer ' + make_staff_token(self.rahbar))
        j = c.get('/api/hisobotlar/h/libos/', {'dan': str(self.dan), 'gacha': str(self.gacha), 'filial': 999999})
        self.assertEqual((j.status_code, j.data['filtrlar'], j.data['qatorlar']), (200, ['kategoriya', 'filial'], []))


class LibosBoshKunTests(TestCase):
    def test_kelajakdagi_olib_ketish_manfiy_kun_bermaydi(self):
        """Libos olib ketish sanasidan oldin berilsa «Bo'sh turgan kun» manfiy bo'lmaydi."""
        salon, xodim, kat = salon_yarat()
        smena_ochish(salon=salon, xodim=xodim, boshlangich_qoldiq=0)
        libos = libos_yarat(salon, kat, 'A', ijara_narxi=2_000_000, tannarx=4_000_000)
        z = zakaz_yaratish(salon=salon, xodim=xodim, telefon='+998901', olib_ketish=kun(5), qaytarish=kun(6),
                           libos_idlari=[libos.id])
        tolov_qabul(salon=salon, xodim=xodim, tur=Tolov.Tur.AVANS, summa=1_000_000, zakaz=z)
        tolov_qabul(salon=salon, xodim=xodim, tur=Tolov.Tur.QOLDIQ, summa=1_000_000, zakaz=z)
        libos_berish(salon=salon, xodim=xodim, zakaz=z, zaloglar=[{'turi': 'pul', 'summa': 1_000_000}])
        qator = statistika.libos_samaradorligi(salon, kun(-30), kun(30))['qatorlar'][0]
        self.assertEqual((qator[6], qator[7]), (kun(0), 0))  # oxirgi marta — bugun, bo'sh kun — 0


class HisoblarMosligiTests(TestCase):
    """Bitta raqam har xil hisobotda bir xil chiqadi (2026-12-12 tekshiruvi)."""

    def setUp(self):
        self.salon, self.xodim, self.kat = salon_yarat()
        self.boshqa = Kategoriya.objects.create(salon=self.salon, nomi='Kechki')
        self.smena = smena_ochish(salon=self.salon, xodim=self.xodim, boshlangich_qoldiq=0)

    def test_kop_kunlik_smena_puli_tolov_kunida(self):
        """Smena bir necha kun yopilmasa: Kunlik kassa puli ochilgan kunga emas, to'lov kuniga — Pul oqimi bilan teng."""
        from apps.cash.models import Smena
        l1 = libos_yarat(self.salon, self.kat, 'A', ijara_narxi=1_000_000)
        z = zakaz_yaratish(salon=self.salon, xodim=self.xodim, telefon='+998901', olib_ketish=kun(5), qaytarish=kun(6),
                           libos_idlari=[l1.id])
        eski = tolov_qabul(salon=self.salon, xodim=self.xodim, tur=Tolov.Tur.AVANS, summa=400_000, zakaz=z)
        tolov_qabul(salon=self.salon, xodim=self.xodim, tur=Tolov.Tur.QOLDIQ, summa=600_000, zakaz=z)
        Smena.objects.filter(id=self.smena.id).update(sana=kun(-40))  # smena 40 kun oldin ochilgan, hali ochiq
        Tolov.objects.filter(id=eski.id).update(vaqt=timezone.now() - timedelta(days=40))
        dan, gacha = kun(-10), kun(0)
        k = statistika.kassa(self.salon, dan, gacha)
        oqim = statistika.pul_oqimi(self.salon, dan, gacha)
        self.assertEqual(k['jami'][4] + k['jami'][5], 600_000)  # faqat davrdagi to'lov
        self.assertEqual(k['jami'][4] + k['jami'][5], oqim['jami'][1])
        eski_davr = statistika.kassa(self.salon, kun(-45), kun(-35))
        self.assertEqual(eski_davr['jami'][4] + eski_davr['jami'][5], 400_000)

    def test_kategoriya_tafsiloti_qator_summasiga_teng(self):
        """Ikki kategoriyali zakaz: kategoriya tafsilotida zakazning to'liq summasi emas, shu kategoriya libosi narxi."""
        a = libos_yarat(self.salon, self.kat, 'A', ijara_narxi=2_000_000)
        b = libos_yarat(self.salon, self.boshqa, 'B', ijara_narxi=500_000)
        z = zakaz_yaratish(salon=self.salon, xodim=self.xodim, telefon='+998902', olib_ketish=kun(3), qaytarish=kun(4),
                           libos_idlari=[a.id, b.id])
        tolov_qabul(salon=self.salon, xodim=self.xodim, tur=Tolov.Tur.AVANS, summa=z.jami, zakaz=z)
        dan, gacha = kun(-1), kun(1)
        h = statistika.kategoriyalar(self.salon, dan, gacha)
        for k, q in zip(h['kalitlar'], h['qatorlar']):
            self.assertEqual(statistika.tafsilot(self.salon, 'kategoriya', str(k), dan, gacha)['jami'], q[2], q[0])
        self.assertEqual(statistika.tafsilot(self.salon, 'libos', str(b.id), dan, gacha)['jami'], 500_000)
        self.assertEqual(statistika.tafsilot(self.salon, 'sotuvchi', str(self.xodim.id), dan, gacha)['jami'], z.jami)

    def test_kelmagan_otkazma_kirgan_pulga_kirmaydi(self):
        """Oylik foyda «kirdi» (12 oylik qator) — Pul oqimidagi kirgan pul bilan teng: kelmagan o'tkazma ikkalasida ham yo'q."""
        from apps.cash.services import otkazma_tasdiqlash
        from . import reports
        rahbar = Xodim.objects.create(salon=self.salon, ism='Rahbar', rol=Xodim.Rol.RAHBAR)
        l1 = libos_yarat(self.salon, self.kat, 'A', ijara_narxi=1_000_000)
        z = zakaz_yaratish(salon=self.salon, xodim=self.xodim, telefon='+998903', olib_ketish=kun(5), qaytarish=kun(6),
                           libos_idlari=[l1.id])
        tolov_qabul(salon=self.salon, xodim=self.xodim, tur=Tolov.Tur.AVANS, summa=300_000, zakaz=z)
        o = tolov_qabul(salon=self.salon, xodim=self.xodim, tur=Tolov.Tur.QOLDIQ, summa=700_000, zakaz=z,
                        usul=Tolov.Usul.OTKAZMA)
        if o.tasdiq != Tolov.Tasdiq.KUTILMOQDA:  # salon sozlamasida o'tkazma tasdig'i o'chiq bo'lsa — kutishga qo'yamiz
            Tolov.objects.filter(id=o.id).update(tasdiq=Tolov.Tasdiq.KUTILMOQDA); o.refresh_from_db()
        otkazma_tasdiqlash(salon=self.salon, rahbar=rahbar, tolov=o, keldi=False)
        b = timezone.localdate()
        oy = next(x for x in reports.oylik_qator(self.salon, b.year, b.month, soni=1))
        dan, gacha = reports.oy_chegaralari(b.year, b.month)
        self.assertEqual(oy['kirdi'], 300_000)
        self.assertEqual(oy['kirdi'], statistika.pul_oqimi(self.salon, dan, gacha)['jami'][1])
        self.assertEqual(oy['kirdi'] - oy['chiqdi'], reports.foyda(self.salon, dan, gacha)['sof_foyda'])

    def test_libos_ijaralari_tushum_bilan_bir_asosda(self):
        """«Qaysi libos o'zini oqladi»: davrda to'langan, lekin olib ketish boshqa oyda — ijara soni ham, tushum ham shu davrda."""
        a = libos_yarat(self.salon, self.kat, 'A', ijara_narxi=2_000_000, tannarx=1_000_000)
        z = zakaz_yaratish(salon=self.salon, xodim=self.xodim, telefon='+998904', olib_ketish=kun(40), qaytarish=kun(41),
                           libos_idlari=[a.id])
        tolov_qabul(salon=self.salon, xodim=self.xodim, tur=Tolov.Tur.AVANS, summa=2_000_000, zakaz=z)
        q = statistika.libos_samaradorligi(self.salon, kun(-1), kun(1))['qatorlar'][0]
        self.assertEqual(q[2:4], [1, 2_000_000])
        self.assertEqual(len(statistika.tafsilot(self.salon, 'libos', str(a.id), kun(-1), kun(1))['qatorlar']), q[2])

    def test_manba_mijozlari_summa_bilan_bir_asosda(self):
        """Mijoz manbalari: oldin yaratilib shu davrda to'langan zakaz — mijoz ham, summa ham shu davrda («0 mijoz, 28 mln» emas)."""
        a = libos_yarat(self.salon, self.kat, 'A', ijara_narxi=1_000_000)
        z = zakaz_yaratish(salon=self.salon, xodim=self.xodim, telefon='+998905', olib_ketish=kun(5), qaytarish=kun(6),
                           libos_idlari=[a.id])
        Zakaz.objects.filter(id=z.id).update(yaratilgan=timezone.now() - timedelta(days=60))
        tolov_qabul(salon=self.salon, xodim=self.xodim, tur=Tolov.Tur.AVANS, summa=1_000_000, zakaz=z)
        m = statistika.mijoz_manbalari(self.salon, kun(-1), kun(1))
        self.assertEqual(m['jami'][1:], [1, 1_000_000])

    def test_yangi_zakazlar_hamma_joyda_teng(self):
        """«Yangi zakazlar»: Dashboard, Oylik foyda, Sotuvchilar, Xodimlar nazorati va haftalik xabar — bir ta'rif: birinchi
        to'lovi shu davrda (avval Dashboard 25, hisobot 21 chiqardi). To'lovsiz zakaz sanalmaydi; avansdan keyin bekor
        qilingani o'z kunida qoladi."""
        from apps.notify.haftalik import hafta_chegarasi, haftalik_matn
        from . import reports
        a, b, c = (libos_yarat(self.salon, self.kat, n, ijara_narxi=1_000_000) for n in 'ABC')
        z1 = zakaz_yaratish(salon=self.salon, xodim=self.xodim, telefon='+998906', olib_ketish=kun(5), qaytarish=kun(6),
                            libos_idlari=[a.id])
        z2 = zakaz_yaratish(salon=self.salon, xodim=self.xodim, telefon='+998907', olib_ketish=kun(5), qaytarish=kun(6),
                            libos_idlari=[b.id])
        zakaz_yaratish(salon=self.salon, xodim=self.xodim, telefon='+998908', olib_ketish=kun(5), qaytarish=kun(6),
                       libos_idlari=[c.id])  # to'lovsiz — yangi zakaz emas
        for z in (z1, z2):
            tolov_qabul(salon=self.salon, xodim=self.xodim, tur=Tolov.Tur.AVANS, summa=300_000, zakaz=z)
        Zakaz.objects.filter(id=z2.id).update(holat=Zakaz.Holat.BEKOR)
        dan, gacha = kun(-1), kun(1)
        so = {q[0]: q for q in statistika.sotuvchilar(self.salon, dan, gacha)['qatorlar']}[self.xodim.ism]
        nz = {q[0]: q for q in statistika.xodimlar_nazorati(self.salon, dan, gacha)['qatorlar']}[self.xodim.ism]
        self.assertEqual((so[1], nz[4], reports.foyda(self.salon, dan, gacha)['zakazlar_soni']), (2, 2, 2))
        # haftalik xabar: o'tgan haftaga to'lovlarni ko'chirib, bir xil son
        h_dan, _ = hafta_chegarasi(timezone.localdate())
        Tolov.objects.filter(salon=self.salon).update(vaqt=timezone.make_aware(datetime.combine(h_dan, time(12))))
        self.assertIn('Yangi zakazlar: 2', haftalik_matn(self.salon))

    def test_libos_ijaralari_hamma_joyda_bir_xil(self):
        """Libos necha marta ijaraga berilgan: pasport, Dashboard «Eng ko'p ijaraga ketgan» va Liboslar «Bu oy» — to'langan,
        bekor qilinmagan zakazlar (avval bitta libosga 3, 6 va 7 chiqardi). To'lanmagan bron sanalmaydi."""
        from apps.catalog.pasport import libos_pasporti
        from apps.catalog.views import ijara_korsatkichlari
        a = libos_yarat(self.salon, self.kat, 'A', ijara_narxi=1_000_000)
        z1 = zakaz_yaratish(salon=self.salon, xodim=self.xodim, telefon='+998909', olib_ketish=kun(5), qaytarish=kun(6),
                            libos_idlari=[a.id])
        tolov_qabul(salon=self.salon, xodim=self.xodim, tur=Tolov.Tur.AVANS, summa=z1.jami, zakaz=z1)
        z2 = zakaz_yaratish(salon=self.salon, xodim=self.xodim, telefon='+998910', olib_ketish=kun(9), qaytarish=kun(10),
                            libos_idlari=[a.id])
        tolov_qabul(salon=self.salon, xodim=self.xodim, tur=Tolov.Tur.AVANS, summa=200_000, zakaz=z2)  # qisman — sanalmaydi
        self.assertEqual(libos_pasporti(self.salon, a, rahbar=True)['samaradorlik']['berilgan'], 1)
        self.assertEqual(ijara_korsatkichlari(self.salon)[0].get(a.id), 1)
        rahbar = Xodim.objects.create(salon=self.salon, ism='Rahbar', rol=Xodim.Rol.RAHBAR)
        k = APIClient(); k.credentials(HTTP_AUTHORIZATION=f'Bearer {make_staff_token(rahbar)}')
        top = k.get('/api/dashbord/panel/').json().get('top_liboslar') or []
        self.assertEqual([t['ijara_soni'] for t in top if t['id'] == a.id], [1])

    def test_kunlik_hisobot_kassa_farqi_chiqib_ketgan_xodim_bilan(self):
        """Telegram kunlik hisobotidagi «Kassa farqi» — Kunlik kassa hisobotidagidek: kun o'rtasida pulini topshirib chiqqan
        xodimning kamomadi ham ichida."""
        from apps.cash.models import Smena, SmenaIshtirokchi
        from apps.notify.management.commands.kunlik_hisobot import kunlik_raqamlar
        Smena.objects.filter(id=self.smena.id).update(yopilgan=timezone.now(), farq=-10_000)
        SmenaIshtirokchi.objects.filter(smena=self.smena).update(farq=-5_000)
        if not SmenaIshtirokchi.objects.filter(smena=self.smena).exists():
            SmenaIshtirokchi.objects.create(smena=self.smena, xodim=self.xodim, farq=-5_000)
        self.assertEqual(kunlik_raqamlar(self.salon, timezone.localdate())['farq'], -15_000)

    def test_qarz_hamma_joyda_teng(self):
        """Qarz — Dashboard, Mijozlar, Qarzdorlar ro'yxati va qo'ng'iroqcha: to'lanmagan ijara qoldig'i ham (libos mijozda),
        jarima qarzi ham. Avval Mijozlar va qo'ng'iroqcha faqat jarimani sanardi. Bir mijozning ikki zakazi — bitta qarzdor."""
        from apps.orders.models import QaytarishAkti
        from apps.orders.views_bildirishnoma import bildirishnomalar
        rahbar = Xodim.objects.create(salon=self.salon, ism='Rahbar', rol=Xodim.Rol.RAHBAR)
        a, b = (libos_yarat(self.salon, self.kat, n, ijara_narxi=1_000_000) for n in 'AB')
        z1, z2 = (zakaz_yaratish(salon=self.salon, xodim=self.xodim, telefon='+998911', olib_ketish=kun(0), qaytarish=kun(1),
                                 libos_idlari=[x.id]) for x in (a, b))
        tolov_qabul(salon=self.salon, xodim=self.xodim, tur=Tolov.Tur.AVANS, summa=700_000, zakaz=z1)  # 300 ming qoldiq
        tolov_qabul(salon=self.salon, xodim=self.xodim, tur=Tolov.Tur.AVANS, summa=1_000_000, zakaz=z2)
        Zakaz.objects.filter(id=z1.id).update(holat=Zakaz.Holat.BERILDI)
        Zakaz.objects.filter(id=z2.id).update(holat=Zakaz.Holat.QAYTARILDI)
        QaytarishAkti.objects.create(salon=self.salon, zakaz=z2, xodim=self.xodim, sana=kun(0), jarima=50_000, qarz=50_000)
        k = APIClient(); k.credentials(HTTP_AUTHORIZATION=f'Bearer {make_staff_token(rahbar)}')
        d, m = k.get('/api/dashbord/').json()['qarz'], k.get('/api/mijozlar/sonlar/').json()
        self.assertEqual((d['jami'], m['qarz_jami'], k.get('/api/hisobotlar/qarzdorlar/').json()['qarz_jami']), (350_000,) * 3)
        self.assertEqual(k.get('/api/hisobotlar/qarzdorlar/').json()['soni'], 1)
        self.assertEqual((d['soni'], m['qarzdor'], k.get('/api/mijozlar/?tur=qarzdor&sahifa=1').json()['jami']), (1, 1, 1))
        self.assertEqual([x['soni'] for x in bildirishnomalar(self.salon, rahbar) if x['tur'] == 'qarzdor'], [1])

    def test_smena_kirimlari_ismdosh_va_kelmagan_otkazma(self):
        """Smena hisobotidagi «Kirimlar»: ismdosh xodimlar puli qo'shilmaydi, rahbar «kelmadi» degan o'tkazma kirmaydi.
        Smenadan chiqib qayta qo'shilgan xodim nazoratda bitta smena."""
        from apps.cash.models import SmenaIshtirokchi
        from apps.cash.services import kassa_hisobot, smenaga_qoshilish
        ismdosh = Xodim.objects.create(salon=self.salon, ism=self.xodim.ism)
        smenaga_qoshilish(salon=self.salon, xodim=ismdosh)
        a = libos_yarat(self.salon, self.kat, 'A', ijara_narxi=1_000_000)
        z = zakaz_yaratish(salon=self.salon, xodim=self.xodim, telefon='+998912', olib_ketish=kun(5), qaytarish=kun(6),
                           libos_idlari=[a.id])
        tolov_qabul(salon=self.salon, xodim=self.xodim, tur=Tolov.Tur.AVANS, summa=300_000, zakaz=z)
        tolov_qabul(salon=self.salon, xodim=ismdosh, tur=Tolov.Tur.QOLDIQ, summa=200_000, zakaz=z)
        o = tolov_qabul(salon=self.salon, xodim=ismdosh, tur=Tolov.Tur.QOLDIQ, summa=100_000, zakaz=z, usul=Tolov.Usul.OTKAZMA)
        Tolov.objects.filter(id=o.id).update(tasdiq=Tolov.Tasdiq.KELMADI, tasdiq_vaqti=timezone.now())
        self.assertEqual(sorted(kassa_hisobot(self.smena)['sotuvchilar'].values()), [200_000, 300_000])
        SmenaIshtirokchi.objects.filter(smena=self.smena, xodim=ismdosh).update(chiqqan=timezone.now(), farq=0)
        smenaga_qoshilish(salon=self.salon, xodim=ismdosh)
        n = statistika.xodimlar_nazorati(self.salon, kun(-1), kun(1))
        self.assertEqual([q[3] for q in n['qatorlar'] if q[0] == ismdosh.ism], [1, 1])

    def test_smena_kirimida_garov_yoq(self):
        """Mijozning pul garovi sotuvchi kirimi emas: 400 000 ijara va 200 000 garov — «Kirimlar» 400 000 (avval 600 000 edi)."""
        from apps.cash.services import kassa_hisobot
        a = libos_yarat(self.salon, self.kat, 'G', ijara_narxi=400_000)
        z = zakaz_yaratish(salon=self.salon, xodim=self.xodim, telefon='+998913', olib_ketish=kun(0), qaytarish=kun(1),
                           libos_idlari=[a.id])
        tolov_qabul(salon=self.salon, xodim=self.xodim, tur=Tolov.Tur.AVANS, summa=400_000, zakaz=z)
        libos_berish(salon=self.salon, xodim=self.xodim, zakaz=z, zaloglar=[{'turi': 'pul', 'summa': 200_000}])
        self.assertEqual(kassa_hisobot(self.smena)['sotuvchilar'], {self.xodim.ism: 400_000})

    def test_sotilgan_libos_tushumi_hisobotda_qoladi(self):
        """Libos sotilgach ham shu davrdagi ijarasi «Liboslar» jamisida qoladi va «Kategoriyalar»ga teng; tannarxi qo'shilmaydi."""
        from apps.catalog.models import Libos
        a = libos_yarat(self.salon, self.kat, 'S', ijara_narxi=700_000, tannarx=1_000_000)
        z = zakaz_yaratish(salon=self.salon, xodim=self.xodim, telefon='+998914', olib_ketish=kun(0), qaytarish=kun(1),
                           libos_idlari=[a.id])
        tolov_qabul(salon=self.salon, xodim=self.xodim, tur=Tolov.Tur.AVANS, summa=700_000, zakaz=z)
        Libos.objects.filter(id=a.id).update(holat=Libos.Holat.SOTILDI, sotilgan_narx=500_000)
        h, k = (statistika.HISOBOTLAR[n](self.salon, kun(-1), kun(1)) for n in ('libos', 'kategoriya'))
        q = h['qatorlar'][h['kalitlar'].index(a.id)]
        self.assertEqual((q[1], q[2:6]), (f'{self.kat.nomi} · Sotildi', [1, 700_000, None, None]))
        self.assertEqual(h['jami'][3], k['jami'][2])
        self.assertNotIn(a.id, statistika.HISOBOTLAR['libos'](self.salon, kun(-9), kun(-5))['kalitlar'])  # tushumi yo'q davrda ko'rinmaydi

    def test_bandlik_jami_yorligi(self):
        libos_yarat(self.salon, self.kat, 'A', ijara_narxi=1_000_000)
        self.assertEqual(statistika.bandlik(self.salon, kun(-1), kun(1))['jami'][0], 'Jami')


class XaridSanasiTests(TestCase):
    def test_eski_liboslar_xaridi_sanasi_liboslar_kelgan_kun(self):
        """Katalogda oldindan bor liboslar keyin xarid qilib yozilsa: sana — liboslar kelgan kun (tushum ham shundan)."""
        from apps.catalog.models import Libos
        from apps.catalog.xaridlar import xarid_qilish, xaridlar_holati
        salon, xodim, kat = salon_yarat()
        rahbar = Xodim.objects.create(salon=salon, ism='Rahbar', rol=Xodim.Rol.RAHBAR)
        l = libos_yarat(salon, kat, 'A', ijara_narxi=1_000_000)
        Libos.objects.filter(id=l.id).update(yaratilgan=timezone.now() - timedelta(days=90))
        xarid_qilish(salon=salon, rahbar=rahbar, idlar=[l.id], nomi='Eski liboslar', jami_summa=500_000)
        x = xaridlar_holati(salon)[0]
        self.assertEqual(x['sana'], kun(-90))
        self.assertEqual(x['xarid_sanasi'], kun(0))
