"""Rahbar kassadagi yig'ilgan pulni oladi (336): yopilgan kunlar va bugungi pul aralashmaydi, hisobot yig'indisi mos."""
import datetime
from unittest import mock

from django.db import transaction
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from apps.bookings.tests import salon_yarat
from apps.finance.models import Xarajat
from apps.finance.services import xarajat_kiritish
from apps.finance import statistika
from apps.notify import bot_pul, telegram
from apps.notify.management.commands.telegram_bot import yangilanishni_ishla
from apps.notify.models import Xabar
from apps.tenants.auth import make_staff_token
from apps.tenants.models import Filial, SalonSozlamalari, Xodim

from . import pul_olish
from .avtomatik import smenalarni_yop
from .models import PulOlish, Smena, Tolov
from .services import (KassaXatosi, inkassatsiya, kassa_hisobot, smena_ochish, smena_yopish, smenaga_qoshilish, tolov_qabul,
                       xodim_qoldigi)

T, U = Tolov.Tur, Tolov.Usul


class PulOlishTests(TestCase):
    def setUp(self):
        self.salon, self.malika, _ = salon_yarat()
        Xodim.objects.filter(id=self.malika.id).update(telegram_id=222)
        self.dilnoza = Xodim.objects.create(salon=self.salon, ism='Dilnoza')
        self.nodira = Xodim.objects.create(salon=self.salon, ism='Nodira', rol=Xodim.Rol.RAHBAR, telegram_id=111)
        self.soat = None
        p = mock.patch.object(timezone, 'now', lambda: self.soat)
        p.start()
        self.addCleanup(p.stop)
        self.vaqt(27, 9)

    def vaqt(self, kun, soat=12, daq=0):
        self.soat = timezone.make_aware(datetime.datetime(2026, 10, 1, soat, daq) + datetime.timedelta(days=kun - 1))

    def pul(self, tur, summa, usul=U.NAQD, xodim=None):
        """Zakazsiz yozuv (avans va qoldiq zakaz talab qiladi — bu yerda faqat kassa hisobi tekshiriladi)."""
        if tur in (T.AVANS, T.QOLDIQ):
            x = xodim or self.malika
            return Tolov.objects.create(salon=self.salon, smena=Smena.objects.get(yopilgan=None, ishtirokchilar__xodim=x),
                                        xodim=x, tur=tur, usul=usul, summa=summa)
        return tolov_qabul(salon=self.salon, xodim=xodim or self.malika, tur=tur, summa=summa, usul=usul)

    def kun(self, kun, boshi, *pullar, yop=True):
        self.vaqt(kun, 9)
        smena_ochish(salon=self.salon, xodim=self.malika, boshlangich_qoldiq=boshi)
        self.vaqt(kun, 12)
        for q in pullar:
            self.pul(*q)
        if yop:
            self.vaqt(kun + 1, 0)
            self.assertEqual(smenalarni_yop(), 1)

    def uch_kun(self):
        self.kun(27, 0, (T.AVANS, 3_000_000), (T.ZALOG, 1_000_000), (T.QOLDIQ, 4_000_000, U.KARTA))
        self.kun(28, 4_000_000, (T.JARIMA, 200_000), (T.VOZVRAT, 400_000), (T.AVANS, 1_500_000, U.OTKAZMA))
        self.kun(29, 3_800_000, (T.QOLDIQ, 5_000_000), (T.ZALOG_QAYTARISH, 300_000), yop=False)
        xarajat_kiritish(salon=self.salon, xodim=self.malika, modda='tozalash', summa=500_000, kassadan=True)
        self.vaqt(30, 0)
        smenalarni_yop()                                   # 8 000 000 qoldi
        self.kun(30, 8_000_000, (T.AVANS, 1_300_000), (T.QOLDIQ, 700_000, U.KARTA), yop=False)

    def holat(self, filial=None):
        h = pul_olish.holat(self.salon, filial)
        for r in (h['hisobot'], h['bugun']):  # har ustun yig'indisi sarlavhadagi summaga teng
            if r:
                for u in pul_olish.USTUNLAR:
                    self.assertEqual(sum(q[u] for q in r['qatorlar']), r[u])
        self.assertEqual(h['hisobot']['naqd'], h['eski'])
        if h['bugun']:
            self.assertEqual(h['bugun']['naqd'], h['jami'] - h['eski'])
        return h

    def qator(self, r, nomi, ustun='naqd'):
        return next((q[ustun] for q in r['qatorlar'] if q['nomi'] == nomi), 0)

    def ol(self, summa=None, h=None, rahbar=None, filial=None):
        h = h or self.holat(filial)
        return pul_olish.pul_ol(salon=self.salon, rahbar=rahbar or self.nodira, filial=filial, eski=h['eski'],
                                summa=h['eski'] if summa is None else summa, oxirgi_id=h['oxirgi'].id if h['oxirgi'] else 0)

    def mos(self):
        """Kassadagi naqd doim xodimlar hisobidagi naqd yig'indisiga teng."""
        s = Smena.objects.get(yopilgan=None)
        naqd = kassa_hisobot(s)['hisobdagi_qoldiq']
        self.assertEqual(naqd, sum(xodim_qoldigi(s, i.xodim) for i in s.ishtirokchilar.filter(chiqqan=None)))
        return naqd

    def test_uch_kunlik_hisobot_va_tortinchi_kun_aralashmaydi(self):
        self.uch_kun()
        h = self.holat()
        r = h['hisobot']
        self.assertEqual((h['eski'], h['jami'], h['kun'], h['dan'].day, h['gacha'].day), (8_000_000, 9_300_000, 3, 27, 29))
        self.assertEqual([self.qator(r, n) for n in (pul_olish.AVANS, pul_olish.QOLDIQ, pul_olish.JARIMA, pul_olish.GAROV, pul_olish.GAROV_QAYTDI,
                                                    pul_olish.QAYTARILDI, pul_olish.XARAJAT, pul_olish.AVVALGI, pul_olish.FARQ)],
                         [3_000_000, 5_000_000, 200_000, 1_000_000, -300_000, -400_000, -500_000, 0, 0])
        self.assertEqual((r['karta'], r['otkazma'], [s for _, s in r['xarajatlar']]), (4_000_000, 1_500_000, [500_000]))
        self.assertEqual((h['bugun']['naqd'], h['bugun']['karta']), (1_300_000, 700_000))
        self.vaqt(30, 14)
        o = self.ol()
        self.assertEqual((o.summa, o.bugungi, o.qoldi, self.mos()), (8_000_000, False, 0, 1_300_000))
        h = self.holat()
        self.assertEqual((h['eski'], h['jami'], h['kun'], h['hisobot']['qatorlar']), (0, 1_300_000, 0, []))
        self.vaqt(31, 0)                                   # 4-kun yopildi: endi shu kun puli (terminal ham)
        smenalarni_yop()
        h = self.holat()
        self.assertEqual((h['eski'], h['kun'], h['gacha'].day, h['hisobot']['karta'], self.qator(h['hisobot'], pul_olish.FARQ)),
                         (1_300_000, 1, 30, 700_000, 0))

    def test_bugungisi_bilan_va_keyingi_hisob_smena_ichidan(self):
        self.uch_kun()
        self.vaqt(30, 14)
        o = self.ol(9_300_000)
        self.assertEqual((o.bugungi, o.eski, o.hisobot['bugun']['naqd'], self.mos()), (True, 8_000_000, 1_300_000, 0))
        self.vaqt(30, 16)
        self.pul(T.AVANS, 250_000)
        self.assertEqual((self.holat()['eski'], self.holat()['jami']), (0, 250_000))
        self.vaqt(31, 0)
        smenalarni_yop()
        h = self.holat()                                   # 14:00 gacha olingan pul qayta sanalmaydi
        self.assertEqual((h['eski'], h['hisobot']['karta'], self.qator(h['hisobot'], pul_olish.AVANS)), (250_000, 0, 250_000))

    def test_qisman_olish_qoldigi_keyingisiga(self):
        self.uch_kun()
        self.vaqt(30, 14)
        self.ol(7_800_000)
        h = self.holat()
        self.assertEqual((h['eski'], self.qator(h['hisobot'], pul_olish.AVVALGI), self.mos()), (200_000, 200_000, 1_500_000))
        self.ol(1_000_000)                                 # 200 000 eski + 800 000 bugungi
        h = self.holat()
        self.assertEqual((h['eski'], h['jami'], self.qator(h['bugun'], pul_olish.AVVALGI)), (0, 500_000, 500_000))

    def test_eski_pul_bugun_ishlatilgan(self):
        self.kun(27, 0, (T.AVANS, 1_000_000))
        self.kun(28, 1_000_000, (T.VOZVRAT, 300_000), yop=False)
        h = self.holat()
        self.assertEqual((h['eski'], h['jami'], self.qator(h['hisobot'], pul_olish.ISHLATILDI)), (700_000, 700_000, -300_000))

    def test_eski_pul_ishlatilgan_kunda_bugungisi_ham_olindi(self):
        """Avval ishlatilgan summa yangi hisobda qayta ayirilib, yolg'on «Sanashdagi farq» chiqardi (338)."""
        self.kun(28, 1_000_000, yop=False)
        xarajat_kiritish(salon=self.salon, xodim=self.malika, modda='tozalash', summa=40_000, kassadan=True)
        h = self.holat()
        self.assertEqual((h['eski'], h['jami']), (960_000, 960_000))
        self.vaqt(28, 13)
        self.pul(T.JARIMA, 200_000)
        self.vaqt(28, 14)
        h = self.holat()
        pul_olish.pul_ol(salon=self.salon, rahbar=self.nodira, filial=None, summa=h['jami'], eski=h['eski'], oxirgi_id=0)
        self.assertEqual(self.holat()['bugun']['qatorlar'], [])
        self.vaqt(28, 15)
        self.pul(T.JARIMA, 70_000)
        h = self.holat()
        self.assertEqual((h['eski'], h['jami']), (0, 70_000))
        self.assertEqual([(q['nomi'], q['naqd']) for q in h['bugun']['qatorlar']], [(pul_olish.JARIMA, 70_000)])
        self.assertEqual(h['hisobot']['qatorlar'], [])

    def test_olingandan_keyin_tolov_tuzatildi(self):
        """(338) Naqd deb yozilgan to'lov olingandan keyin terminalga tuzatildi: «Sanashdagi farq» emas, o'z qatorida."""
        self.kun(28, 0, (T.AVANS, 500_000), yop=False)
        self.vaqt(28, 13)
        pul_olish.pul_ol(salon=self.salon, rahbar=self.nodira, filial=None, summa=500_000, eski=0, oxirgi_id=0)
        Tolov.objects.filter(tur=T.AVANS).update(usul=U.KARTA, summa=450_000)  # tolov_tuzatish shu maydonlarni yozadi
        for yopiq in (False, True):
            if yopiq:
                self.vaqt(29, 0)
                self.assertEqual(smenalarni_yop(), 1)
            h = self.holat()
            q = {x['nomi']: (x['naqd'], x['karta']) for b in (h['hisobot'], h['bugun']) if b for x in b['qatorlar']}
            self.assertEqual(q, {pul_olish.TUZATILDI: (-500_000, 450_000), pul_olish.YETMAGAN: (500_000, 0)})

    def test_hamkasbga_berilgan_pul_yolda(self):
        """(338) Hamkasb hali qabul qilmagan pul kassada: «ishlatilgan» ham, «Sanashdagi farq» ham emas."""
        from .services import hamkasbga_berish, topshiriqni_qabul
        for bugungi in (False, True):
            with self.subTest(bugungi=bugungi), transaction.atomic():
                self.kun(28, 1_000_000, (T.JARIMA, 200_000), yop=False)
                smenaga_qoshilish(salon=self.salon, xodim=self.dilnoza)
                t = hamkasbga_berish(salon=self.salon, xodim=self.malika, kimga=self.dilnoza, summa=400_000)
                h = self.holat()
                nomlar = {q['nomi']: q['naqd'] for b in (h['hisobot'], h['bugun']) for q in b['qatorlar']}
                self.assertEqual((h['jami'], nomlar.get(pul_olish.YOLDA)), (800_000, -200_000))
                self.assertNotIn(pul_olish.FARQ, nomlar)
                self.assertNotIn(pul_olish.ISHLATILDI, nomlar)
                self.vaqt(28, 13)
                if bugungi:  # bugungisi ham olindi; qabul qilinmagan pul keyingi hisobda «Avvalgi qoldiq»
                    self.pul(T.JARIMA, 500_000)
                    h = self.holat()
                    self.vaqt(28, 14)
                    pul_olish.pul_ol(salon=self.salon, rahbar=self.nodira, filial=None, summa=h['jami'], eski=h['eski'], oxirgi_id=0)
                    self.assertEqual(self.holat()['jami'], 0)
                topshiriqni_qabul(salon=self.salon, xodim=self.dilnoza, topshirish=t)
                h = self.holat()
                self.assertEqual(h['jami'], 400_000 if bugungi else 1_200_000)
                self.assertNotIn(pul_olish.FARQ, [q['nomi'] for b in (h['hisobot'], h['bugun']) for q in b['qatorlar']])
                transaction.set_rollback(True)

    def test_xodim_bergan_pul_ayiriladi(self):
        self.kun(27, 0, (T.AVANS, 1_000_000))
        self.kun(28, 1_000_000, (T.AVANS, 200_000), yop=False)
        inkassatsiya(salon=self.salon, xodim=self.malika, rahbar=self.nodira, summa=600_000)
        h = self.holat()
        self.assertEqual((h['eski'], h['jami'], h['kutmoqda'], self.qator(h['hisobot'], pul_olish.BERILGAN)),
                         (400_000, 600_000, 600_000, -600_000))
        self.ol()
        self.vaqt(29, 0)
        smenalarni_yop()
        h = self.holat()
        self.assertEqual((h['eski'], self.qator(h['hisobot'], pul_olish.FARQ)), (200_000, 0))

    def test_hammasi_olingach_garov_qaytarildi(self):
        """Garov ajratilmaydi: keyin tushgan puldan qaytariladi, yetmasa hisob minusga tushadi — sabab va qator to'g'ri aytiladi."""
        self.kun(27, 0, (T.ZALOG, 1_000_000))
        self.kun(28, 1_000_000, (T.AVANS, 300_000), yop=False)
        self.ol(1_300_000)
        self.vaqt(28, 15)
        self.pul(T.ZALOG_QAYTARISH, 500_000)
        h = self.holat()
        self.assertEqual((h['eski'], h['jami'], self.qator(h['bugun'], pul_olish.FARQ), self.qator(h['bugun'], pul_olish.YETMAGAN),
                          self.qator(h['bugun'], pul_olish.GAROV_QAYTDI)), (0, 0, 0, 500_000, -500_000))
        self.assertIn('rahbar kassadagi pulni olgan', Xabar.objects.get(tur='manfiy_hisob', xodim=self.nodira).matn)
        with self.assertRaises(KassaXatosi):
            self.ol(1)
        self.vaqt(29, 0)
        smenalarni_yop()
        h = self.holat()
        self.assertEqual((h['eski'], self.qator(h['hisobot'], pul_olish.FARQ), self.qator(h['hisobot'], pul_olish.YETMAGAN)), (0, 0, 500_000))
        self.assertFalse(Xabar.objects.filter(tur='kassa_farqi').exists())
        self.kun(29, 0, (T.AVANS, 2_000_000))              # keyingi tushum: garov shu puldan qaytarilgan bo'lardi
        h = self.holat()
        self.assertEqual((h['eski'], self.qator(h['hisobot'], pul_olish.FARQ)), (2_000_000, 0))
        self.assertFalse(Xabar.objects.filter(tur='kassa_farqi').exists())   # ertasi «ortiqcha pul» deyilmaydi

    def test_sanab_yopilgan_smenadan_olish_boshqa_sahifalarni_buzmaydi(self):
        self.kun(27, 0, (T.AVANS, 1_000_000), yop=False)
        self.vaqt(27, 20)
        smena_yopish(salon=self.salon, xodim=self.malika, fakt_qoldiq=950_000, izoh='kam')
        kun = datetime.date(2026, 10, 27)

        def sahifalar():
            from apps.cash import nazorat
            with mock.patch.object(timezone, 'now', timezone.now):
                tarix = self.c(self.nodira).get('/api/kassa/smenalar/').json()[0]
            tarix.pop('olingan')
            return statistika.HISOBOTLAR['kassa'](self.salon, kun, kun)['qatorlar'], statistika.HISOBOTLAR['nazorat'](self.salon, kun, kun)['qatorlar'], tarix
        oldin = sahifalar()
        self.vaqt(28, 8)
        self.assertEqual(self.holat()['eski'], 950_000)
        self.ol()
        self.assertEqual(sahifalar(), oldin)
        self.kun(28, 0, yop=False)
        self.assertEqual(Smena.objects.order_by('-id').first().seyf_farq, 0)

    def test_ikki_marta_bosish_va_ikkinchi_rahbar(self):
        self.uch_kun()
        h = self.holat()
        ikkinchi = Xodim.objects.create(salon=self.salon, ism='Aziz', rol=Xodim.Rol.RAHBAR)
        self.ol(h=h)
        for kim in (self.nodira, ikkinchi):
            with self.assertRaisesMessage(KassaXatosi, 'allaqachon olingan: Nodira'):
                self.ol(8_000_000, h=h, rahbar=kim)
        self.assertEqual(PulOlish.objects.count(), 1)
        with self.assertRaises(KassaXatosi):
            self.ol(1_300_001)                             # kassada bundan kam
        with self.assertRaises(KassaXatosi):
            self.ol(100, rahbar=self.malika)
        self.assertTrue(Xabar.objects.filter(xodim=self.malika, tur='pul_olindi').exists())
        self.assertEqual(list(Xabar.objects.filter(tur='pul_olindi', xodim__rol='rahbar').values_list('xodim', flat=True)), [ikkinchi.id])

    def test_korilgan_hisob_yarim_tunda_ozgardi(self):
        self.uch_kun()
        h = self.holat()
        self.vaqt(31, 0)
        smenalarni_yop()
        with self.assertRaisesMessage(KassaXatosi, "o'zgardi"):
            self.ol(h=h)
        self.assertFalse(PulOlish.objects.exists())

    def test_smena_yopiq_ertasi_kamomad_yoq(self):
        self.kun(27, 0, (T.AVANS, 1_000_000))
        h = self.holat()
        self.assertEqual((h['eski'], h['ochiq'], h['sanalmagan']), (1_000_000, False, True))
        self.vaqt(28, 8)
        self.ol(900_000)
        self.assertEqual((self.holat()['eski'], Smena.objects.get().hisobdagi_qoldiq), (100_000, 1_000_000))
        self.kun(28, 100_000, (T.AVANS, 50_000), yop=False)
        self.assertEqual(Smena.objects.order_by('-id').first().seyf_farq, 0)
        with mock.patch.object(timezone, 'now', timezone.now):
            q = self.c(self.nodira).get('/api/kassa/smenalar/').json()[1]
        self.assertEqual((q['olingan'], q['hisobdagi_qoldiq'], q['keyin']['sanaldi'], q['keyin']['farq']), (900_000, 1_000_000, 100_000, 0))
        h = self.holat()
        self.assertEqual((h['eski'], self.qator(h['hisobot'], pul_olish.AVVALGI), self.qator(h['hisobot'], pul_olish.FARQ)), (100_000, 100_000, 0))

    def test_pul_kam_chiqsa_keyingi_sanoqda_farq(self):
        self.kun(27, 0, (T.AVANS, 1_000_000))
        self.vaqt(28, 8)
        self.ol(900_000)
        self.kun(28, 0, yop=False)                         # seyf bo'sh ekan: 100 000 yetishmaydi
        self.assertEqual(Smena.objects.order_by('-id').first().seyf_farq, -100_000)
        self.assertTrue(Xabar.objects.filter(tur='kassa_farqi', xodim=self.nodira).exists())
        self.assertEqual(self.qator(self.holat()['hisobot'], pul_olish.FARQ), -100_000)

    def test_bir_necha_xodim_qolidan(self):
        self.kun(27, 0, (T.AVANS, 1_000_000))
        self.kun(28, 1_000_000, yop=False)
        smenaga_qoshilish(salon=self.salon, xodim=self.dilnoza)
        self.pul(T.AVANS, 400_000, xodim=self.dilnoza)
        self.ol(1_200_000)
        self.assertEqual(self.mos(), 200_000)
        s = Smena.objects.get(yopilgan=None)
        self.assertEqual((xodim_qoldigi(s, self.malika), xodim_qoldigi(s, self.dilnoza)), (0, 200_000))

    def test_yopishda_rahbarga_berilgan_yangi_hisob(self):
        self.kun(27, 0, (T.AVANS, 1_000_000), yop=False)
        self.vaqt(27, 20)
        smena_yopish(salon=self.salon, xodim=self.malika, fakt_qoldiq=1_000_000, rahbar=self.nodira)
        self.kun(28, 0, (T.AVANS, 300_000))
        h = self.holat()
        self.assertEqual((h['eski'], h['kun'], self.qator(h['hisobot'], pul_olish.AVANS)), (300_000, 1, 300_000))

    def test_foydaga_tasir_qilmaydi_pul_oqimida_korinadi(self):
        self.uch_kun()
        self.ol()
        self.assertEqual(Xarajat.objects.count(), 1)
        r = statistika.HISOBOTLAR['pul-oqimi'](self.salon, datetime.date(2026, 10, 27), datetime.date(2026, 10, 30))
        self.assertEqual((r['qatorlar'][0][6], r['qatorlar'][0][8]), (8_000_000, 1_300_000))

    def test_filial_kassalari_alohida(self):
        f = [Filial.objects.create(salon=self.salon, nomi=n) for n in ('Chilonzor', 'Yunusobod')]
        SalonSozlamalari.objects.update_or_create(salon=self.salon, defaults={'filial_kassasi': True})
        for filial, x, summa in ((f[0], self.malika, 100_000), (f[1], self.dilnoza, 250_000)):
            smena_ochish(salon=self.salon, xodim=x, boshlangich_qoldiq=0, filial=filial)
            self.vaqt(27, 10)
            self.pul(T.AVANS, summa, xodim=x)
            self.vaqt(27, 9)
        self.vaqt(28, 0)
        smenalarni_yop()
        self.assertEqual([k.id for k in pul_olish.kassalar(self.salon)], [x.id for x in f])
        # eski sozlama o'chirilsa ham kassalar filialniki qoladi (2026-12-22: kassa doim alohida)
        SalonSozlamalari.objects.filter(salon=self.salon).update(filial_kassasi=False)
        self.assertEqual([k.id for k in pul_olish.kassalar(self.salon)], [x.id for x in f])
        self.ol(filial=f[0])
        self.assertEqual([k.id for k in pul_olish.kassalar(self.salon)], [x.id for x in f])  # bo'sh filial kassasi ham turadi
        self.assertEqual((self.holat(f[0])['eski'], self.holat(f[1])['eski']), (0, 250_000))

    def test_salon_ochirilganda_tosqinlik_qilmaydi(self):
        from apps.tenants.arxiv import salon_arxivi, salon_qatorlarini_ochir
        self.uch_kun()
        self.ol()
        self.salon.chiqish_sanasi = datetime.date(2026, 10, 30)  # arxiv faqat chiqqan salonga beriladi
        self.assertEqual(len(salon_arxivi(self.salon)['jadvallar']['cash.PulOlish']), 1)
        salon_qatorlarini_ochir(self.salon)
        self.assertFalse(PulOlish.objects.exists() or Smena.objects.exists())

    # ---------- API ----------

    def c(self, x):
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION='Bearer ' + make_staff_token(x))
        return c

    def test_api(self):
        self.uch_kun()
        with mock.patch.object(timezone, 'now', timezone.now):
            self.assertEqual(self.c(self.malika).get('/api/kassa/pul-olish/').status_code, 403)
            k = self.c(self.nodira).get('/api/kassa/pul-olish/').json()['kassalar'][0]
            tana = {'filial': None, 'summa': k['eski'], 'eski': k['eski'], 'oxirgi_id': k['oxirgi_id']}
            self.assertEqual(self.c(self.malika).post('/api/kassa/pul-olish/', tana, format='json').status_code, 403)
            self.assertEqual(self.c(self.nodira).post('/api/kassa/pul-olish/', tana, format='json').status_code, 201)
            r = self.c(self.nodira).post('/api/kassa/pul-olish/', {**tana, 'summa': 1}, format='json')
            self.assertEqual((r.status_code, r.json()['kod']), (409, 'ozgardi'))
            t = self.c(self.nodira).get('/api/kassa/pul-olish/').json()['tarix']
            self.assertEqual((len(t), t[0]['summa'], t[0]['hisobot']['eski']['naqd']), (1, 8_000_000, 8_000_000))

    # ---------- Telegram ----------

    @override_settings(TELEGRAM_BOT_TOKEN='123:TEST')
    def test_telegram(self):
        self.uch_kun()
        yuborilgan = []
        with mock.patch.object(telegram, 'api', side_effect=lambda m, **p: yuborilgan.append((m, p)) or {'message_id': 5}):
            def yoz(matn, kim=111, javobga=''):
                yuborilgan.clear()
                return yangilanishni_ishla({'message': {'message_id': 1, 'text': matn, 'chat': {'id': kim, 'type': 'private'},
                                                        **({'reply_to_message': {'text': javobga}} if javobga else {})}})

            def bos(data, kim=111):
                yuborilgan.clear()
                return yangilanishni_ishla({'callback_query': {'id': '1', 'data': data, 'from': {'id': kim},
                                                               'message': {'message_id': 5, 'chat': {'id': kim}, 'text': 'x'}}})

            def tugmalar():
                p = next(p for m, p in yuborilgan if p.get('reply_markup'))
                return [t['callback_data'] for q in p['reply_markup']['inline_keyboard'] for t in q]
            self.assertIn('faqat', yoz('/pul', kim=222))
            matn = yoz('/pul')
            for q in ('yopilgan kunlar: 3', 'Olinadigan naqd: 8 000 000', 'Garov olindi: 1 000 000', 'Avans (bron uchun zaklad): 3 000 000', "Ijara qolgan to'lovi: 5 000 000", 'Jarima: 200 000',
                      'Xarajatlar: -500 000', "Terminal: 4 000 000", "O'tkazma: 1 500 000", 'Naqd: 1 300 000'):
                self.assertIn(q, matn)
            eski, hammasi, boshqa, bekor = tugmalar()
            self.assertTrue(all(len(x) <= 64 for x in (eski, hammasi, boshqa, bekor)))
            self.assertIn('faqat', bos(eski, kim=222))     # xodim tugmani bosa olmaydi
            sorov = bos(boshqa)
            self.assertIn('9 300 000', yoz('9 900 000 000', javobga=sorov))
            from apps.notify import til
            self.assertTrue(bot_pul.sorovimi(til.matn(sorov, 'ru')))   # ruscha so'rovga javob ham shu yerga keladi
            self.assertNotIn('Olgan', til.matn(sorov, 'ru'))
            self.assertFalse(PulOlish.objects.exists())
            self.assertIn("Olinadi: 7 900 000 so'm.", yoz('7 900 000.00', javobga=sorov))  # bank/SMS ko'rinishi: kasr raqamga qo'shilmaydi
            javob = yoz('7 900 000', javobga=sorov)
            self.assertIn('100 000', javob)
            self.assertFalse(PulOlish.objects.exists())    # yozishning o'zi pul yozmaydi
            self.assertIn('Olindi: 7 900 000', bos(tugmalar()[0]))
            self.assertIn('allaqachon olingan', bos(eski))  # eski xabardagi tugma: yangi hisob ko'rsatiladi
            self.assertEqual(PulOlish.objects.count(), 1)
            self.assertIn('bekor', bos(bekor))
            yoz('/pul')
            ru = til.matn(matn, 'ru') + til.matn(next(p['text'] for m, p in yuborilgan if m == 'sendMessage'), 'ru')
            for soz in ('Ijara', 'Garov', 'Olinadigan', 'kunlar', "so'm", 'smena', 'Pulni', 'olingan', 'qoldiq'):
                self.assertNotIn(soz, ru)
