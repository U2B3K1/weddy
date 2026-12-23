"""Filiallar mustaqil (egasi, 2026-12-22): rahbar bitta akkauntdan yuqori paneldagi filtr bilan filialni tanlab kuzatadi;
ro'yxat va hisobotlar shu filial bo'yicha, tafsilot esa hamma filialga ochiq; «Barcha filiallar»da yangi yozuv yo'q."""
from django.test import TestCase
from rest_framework.test import APIClient

from apps.bookings.tests import libos_yarat, salon_yarat

from .auth import make_staff_token
from .models import Filial, IshonchliQurilma, Xodim


def api(xodim, qurilma=None):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION='Bearer ' + make_staff_token(xodim, qurilma))
    return c


def artikullar(r):
    d = r.data['natija'] if isinstance(r.data, dict) else r.data
    return {x['artikul'] for x in d}


class RahbarFiltriTests(TestCase):
    def setUp(self):
        self.salon, self.malika, self.kat = salon_yarat()
        self.rahbar = Xodim.objects.create(salon=self.salon, ism='Rahbar', rol=Xodim.Rol.RAHBAR)
        self.f1 = Filial.objects.create(salon=self.salon, nomi='Chilonzor')
        self.f2 = Filial.objects.create(salon=self.salon, nomi='Yunusobod')
        self.malika.filial = self.f1
        self.malika.save()
        self.q1 = IshonchliQurilma.objects.create(salon=self.salon, nomi='P1', filial=self.f1)
        self.q2 = IshonchliQurilma.objects.create(salon=self.salon, nomi='P2', filial=self.f2)
        self.q0 = IshonchliQurilma.objects.create(salon=self.salon, nomi='P0')
        self.a = libos_yarat(self.salon, self.kat, 'A', ijara_narxi=1_000_000, filial=self.f1)
        self.b = libos_yarat(self.salon, self.kat, 'B', ijara_narxi=1_000_000, filial=self.f2)
        self.c = libos_yarat(self.salon, self.kat, 'C', ijara_narxi=1_000_000)  # filialsiz

    def test_rahbar_royxati_filtr_boyicha_tafsilot_hammaga(self):
        r1 = api(self.rahbar, self.q1)
        self.assertEqual(artikullar(r1.get('/api/liboslar/')), {'A'})
        self.assertEqual(artikullar(api(self.rahbar, self.q0).get('/api/liboslar/')), {'A', 'B', 'C'})  # barcha filiallar
        self.assertEqual(artikullar(r1.get('/api/liboslar/', {'filial': self.f2.id})), {'B'})
        self.assertEqual(artikullar(r1.get('/api/liboslar/', {'filial': ''})), {'A', 'B', 'C'})
        # filtr faqat ko'rinish uchun: boshqa filial libosi tafsilotda ochiladi (qo'ng'iroq, Telegram havolasi)
        self.assertEqual(r1.get(f'/api/liboslar/{self.b.id}/').status_code, 200)
        # kalendar ham shu filtr bo'yicha
        k = r1.get('/api/bronlar/kalendar/', {'dan': '2027-06-01', 'gacha': '2027-06-30'})
        self.assertEqual(k.status_code, 200, k.content)
        self.assertEqual({x['artikul'] for x in k.data}, {'A'})

    def test_rahbar_tanlovi_planshet_filialini_ozgartirmaydi(self):
        """Rahbar Chilonzor planshetida Yunusobodni tanlab hisobot ko'radi — planshet Chilonzorniki bo'lib qoladi, Malika
        (Chilonzor) unda ishlashda davom etadi."""
        r1 = api(self.rahbar, self.q1)
        r1.credentials(HTTP_AUTHORIZATION=r1._credentials['HTTP_AUTHORIZATION'], HTTP_X_FILIAL=str(self.f2.id))
        self.assertEqual(artikullar(r1.get('/api/liboslar/')), {'B'})
        self.assertEqual(r1.get('/api/filiallar/').data['joriy'], self.f2.id)
        self.q1.refresh_from_db()
        self.assertEqual(self.q1.filial_id, self.f1.id)
        m = api(self.malika, self.q1)
        self.assertEqual(m.get('/api/zakazlar/royxat/').status_code, 200)
        self.assertEqual(artikullar(m.get('/api/liboslar/')), {'A'})
        # sotuvchi sarlavhani o'zi yuborsa ham — faqat o'z filiali
        m.credentials(HTTP_AUTHORIZATION=m._credentials['HTTP_AUTHORIZATION'], HTTP_X_FILIAL=str(self.f2.id))
        self.assertEqual(artikullar(m.get('/api/liboslar/')), {'A'})
        # «Barcha filiallar» va yozish: rahbar Yunusobod tanlovida libos qo'shsa — Yunusobodga
        r1.credentials(HTTP_AUTHORIZATION=r1._credentials['HTTP_AUTHORIZATION'], HTTP_X_FILIAL='barcha')
        self.assertEqual(artikullar(r1.get('/api/liboslar/')), {'A', 'B', 'C'})
        r1.credentials(HTTP_AUTHORIZATION=r1._credentials['HTTP_AUTHORIZATION'], HTTP_X_FILIAL=str(self.f2.id))
        j = r1.post('/api/liboslar/', {'nomi': 'Yangi', 'artikul': 'Y', 'kategoriya': self.kat.id, 'ijara_narxi': 900_000,
                                       'tannarx': 3_000_000}, format='json')
        self.assertEqual((j.status_code, j.data.get('filial')), (201, self.f2.id), j.content)

    def test_filialsiz_eski_sotuvchi_hamma_filialni_kormaydi(self):
        eski = Xodim.objects.create(salon=self.salon, ism='Eski')  # filial majburiy bo'lgunga qadar yaratilgan
        self.assertEqual(artikullar(api(eski, self.q0).get('/api/liboslar/')), set())
        self.assertEqual(artikullar(api(eski, self.q2).get('/api/liboslar/')), {'B'})
        # «Barcha filiallar» tanlangan qurilmada yangi libos yozilmaydi — hech kimniki bo'lmasdi
        j = api(eski, self.q0).post('/api/liboslar/', {'nomi': 'Yangi', 'kategoriya': self.kat.id}, format='json')
        self.assertEqual((j.status_code, getattr(j.data, 'get', lambda k: None)('detail') is not None), (409, True))

    def test_barcha_filiallarda_yangi_libos_yozilmaydi(self):
        tana = {'nomi': 'Yangi', 'kategoriya': self.kat.id, 'ijara_narxi': 900_000, 'tannarx': 3_000_000}
        j = api(self.rahbar, self.q0).post('/api/liboslar/', {**tana, 'artikul': 'Y0'}, format='json')
        self.assertEqual(j.status_code, 409, j.content)
        self.assertIn('filialni tanlang', j.data['detail'])
        j = api(self.rahbar, self.q2).post('/api/liboslar/', {**tana, 'artikul': 'Y2'}, format='json')
        self.assertEqual((j.status_code, j.data.get('filial')), (201, self.f2.id), j.content)

    def test_filial_logini_qurilmasida_rahbar_faqat_shu_filialni_koradi(self):
        self.q1.filial_logini = True
        self.q1.save()
        r1 = api(self.rahbar, self.q1)
        self.assertEqual(artikullar(r1.get('/api/liboslar/')), {'A'})
        self.assertEqual(artikullar(r1.get('/api/liboslar/', {'filial': self.f2.id})), {'A'})  # ?filial= qotirilganni ochmaydi
        self.assertTrue(r1.get('/api/filiallar/').data['qotirilgan'])
        self.assertFalse(api(self.rahbar, self.q2).get('/api/filiallar/').data['qotirilgan'])

    def test_hisobot_filtr_boyicha_va_butun_salon_belgisi(self):
        r1 = api(self.rahbar, self.q1)
        h = r1.get('/api/hisobotlar/h/bekor/')
        self.assertEqual((h.status_code, h.data['butun_salon']), (200, False))
        self.assertIn('filial', h.data['filtrlar'])
        self.assertTrue(r1.get('/api/hisobotlar/h/nazorat/').data['butun_salon'])  # filial bo'yicha ajratilmaydi
        self.assertFalse(api(self.rahbar, self.q0).get('/api/hisobotlar/h/nazorat/').data['butun_salon'])


    def test_bugungi_nazorat_filtr_boyicha_qongiroqcha_butun_salon(self):
        """Chilonzor kassasidagi farq va sanoq Yunusobod tanlanganda Dashboard «Bugungi nazorat»ida chiqmaydi (avval butun salon
        raqami chiqardi); «Barcha filiallar»da — chiqadi. Qo'ng'iroqcha «X-Filial: barcha» bilan so'raydi."""
        from django.utils import timezone

        from apps.cash.models import Smena
        from apps.catalog.models import Sanoq
        hozir = timezone.now()
        Smena.objects.create(salon=self.salon, filial=self.f1, sana=hozir.date(), ochgan=self.malika, farq=-50_000,
                             yopilgan=hozir)
        Sanoq.objects.create(salon=self.salon, filial=self.f1, boshlagan=self.rahbar, yakunlangan=hozir, kutilgan=5, yoq=2)
        r = api(self.rahbar, self.q0)

        def nazorat(tanlov):
            r.credentials(HTTP_AUTHORIZATION=r._credentials['HTTP_AUTHORIZATION'], HTTP_X_FILIAL=tanlov)
            j = r.get('/api/dashbord/')
            self.assertEqual(j.status_code, 200, j.content)
            n = j.data['nazorat']
            return len(n['kassa_farqlari']), n['sanoq'] and n['sanoq']['yoq']

        self.assertEqual(nazorat(str(self.f1.id)), (1, 2))
        self.assertEqual(nazorat(str(self.f2.id)), (0, None))
        self.assertEqual(nazorat('barcha'), (1, 2))

    def test_xarajatlar_pul_oqimi_va_sanoq_tarixi_filtr_boyicha(self):
        """Xarajatlar sahifasi jami «Xarajat turlari» bilan bir xil — faqat tanlangan filialniki (avval ro'yxat butun salonniki
        edi, turlar esa filialniki); qo'ng'iroqchadagi tasdiq kutayotganlar — butun salon. Pul oqimi ham filial bo'yicha
        (avval filtrsiz edi), sanoq tarixi — rahbar filtri bo'yicha."""
        from django.utils import timezone

        from apps.cash.models import Smena, Tolov
        from apps.catalog.models import Sanoq
        from apps.finance.models import Xarajat
        hozir = timezone.now()
        bugun = timezone.localdate()
        s1 = Smena.objects.create(salon=self.salon, filial=self.f1, sana=bugun, ochgan=self.malika)
        s2 = Smena.objects.create(salon=self.salon, filial=self.f2, sana=bugun, ochgan=self.malika)
        for sm, summa in ((s1, 70_000), (s2, 30_000)):
            t = Tolov.objects.create(salon=self.salon, smena=sm, tur=Tolov.Tur.XARAJAT, summa=summa, xodim=self.malika)
            Xarajat.objects.create(salon=self.salon, modda='tozalash', summa=summa, sana=bugun, holat=Xarajat.Holat.TASDIQLANDI,
                                   kiritgan=self.malika, tolov=t, filial=sm.filial)
        Xarajat.objects.create(salon=self.salon, modda='boshqa', summa=5_000, sana=bugun, kiritgan=self.malika, filial=self.f2)
        Xarajat.objects.create(salon=self.salon, modda='bino', summa=1_000_000, sana=bugun, holat=Xarajat.Holat.TASDIQLANDI,
                               kiritgan=self.rahbar)  # umumiy (filialsiz)
        Sanoq.objects.create(salon=self.salon, filial=self.f1, boshlagan=self.rahbar, yakunlangan=hozir, kutilgan=5, yoq=0)
        r = api(self.rahbar, self.q0)

        def sorov(url, tanlov, **p):
            j = r.get(url, p, HTTP_X_FILIAL=tanlov)
            self.assertEqual(j.status_code, 200, j.content)
            return j.data

        def tasdiqlangan(tanlov):
            royxat = sorov('/api/xarajatlar/', tanlov)
            turlar = sorov('/api/hisobotlar/h/xarajat/', tanlov, dan=str(bugun), gacha=str(bugun))
            jami = sum(x['summa'] for x in royxat if x['holat'] == 'tasdiqlandi')
            self.assertEqual(jami, turlar['jami'][1])  # sahifa KPI = «Xarajat turlari»
            return jami

        self.assertEqual(tasdiqlangan(str(self.f1.id)), 70_000)
        self.assertEqual(tasdiqlangan(str(self.f2.id)), 30_000)
        self.assertEqual(tasdiqlangan('barcha'), 1_100_000)
        self.assertEqual(len(sorov('/api/xarajatlar/', 'barcha', holat='kutilmoqda')), 1)  # qo'ng'iroqcha — butun salon
        self.assertEqual(len(sorov('/api/xarajatlar/', str(self.f1.id), holat='kutilmoqda')), 0)

        def oqim(tanlov):
            h = sorov('/api/hisobotlar/h/pul-oqimi/', tanlov, dan=str(bugun), gacha=str(bugun))
            return h['jami'][4], h['butun_salon']  # «Xarajat» ustuni
        self.assertEqual(oqim(str(self.f1.id)), (70_000, False))
        self.assertEqual(oqim(str(self.f2.id)), (30_000, False))
        self.assertEqual(oqim('barcha'), (100_000, False))

        self.assertEqual(len(sorov('/api/sanoq/', str(self.f1.id))['tarix']), 1)
        self.assertEqual(len(sorov('/api/sanoq/', str(self.f2.id))['tarix']), 0)
        self.assertEqual(len(sorov('/api/sanoq/', 'barcha')['tarix']), 1)


class FilialsizSalonTests(TestCase):
    """Filial yo'q salon — hammasi avvalgidek: ro'yxat to'liq, yangi libos filialsiz yoziladi."""

    def test_hammasi_avvalgidek(self):
        salon, malika, kat = salon_yarat()
        rahbar = Xodim.objects.create(salon=salon, ism='Rahbar', rol=Xodim.Rol.RAHBAR)
        libos_yarat(salon, kat, 'A', ijara_narxi=1_000_000)
        self.assertEqual(artikullar(api(malika).get('/api/liboslar/')), {'A'})
        j = api(rahbar).post('/api/liboslar/', {'nomi': 'Yangi', 'artikul': 'Y', 'kategoriya': kat.id, 'ijara_narxi': 900_000,
                                                'tannarx': 3_000_000}, format='json')
        self.assertEqual((j.status_code, j.data.get('filial')), (201, None), j.content)
        self.assertEqual(artikullar(api(rahbar).get('/api/liboslar/')), {'A', 'Y'})


class MijozFilialdaTests(TestCase):
    """Mijoz — filialniki: bitta odam ikki filialda ikki yozuv; qora ro'yxat — butun salon bo'yicha."""

    def setUp(self):
        self.salon, self.malika, self.kat = salon_yarat()
        self.rahbar = Xodim.objects.create(salon=self.salon, ism='Rahbar', rol=Xodim.Rol.RAHBAR)
        self.f1 = Filial.objects.create(salon=self.salon, nomi='Chilonzor')
        self.f2 = Filial.objects.create(salon=self.salon, nomi='Yunusobod')
        self.malika.filial = self.f1
        self.malika.save()
        self.sevara = Xodim.objects.create(salon=self.salon, ism='Sevara', filial=self.f2)
        self.a = libos_yarat(self.salon, self.kat, 'A', ijara_narxi=1_000_000, filial=self.f1)
        self.b = libos_yarat(self.salon, self.kat, 'B', ijara_narxi=1_000_000, filial=self.f2)

    def zakaz(self, xodim, libos, kun, telefon='+998901112233', fio='Dilnoza'):
        return api(xodim).post('/api/zakazlar/', {'telefon': telefon, 'fio': fio, 'dan': f'2027-05-{kun:02d}',
                                                  'gacha': f'2027-05-{kun + 1:02d}', 'liboslar': [libos.id]}, format='json')

    def test_ikki_filialda_ikki_yozuv(self):
        from apps.orders.models import Mijoz
        self.assertEqual(self.zakaz(self.malika, self.a, 1).status_code, 201)
        self.assertEqual(self.zakaz(self.sevara, self.b, 5, fio='Dilnoza K.').status_code, 201)
        m1, m2 = Mijoz.objects.get(filial=self.f1), Mijoz.objects.get(filial=self.f2)
        self.assertEqual((m1.telefon, m1.fio, m2.fio), (m2.telefon, 'Dilnoza', 'Dilnoza K.'))
        # sotuvchi boshqa filial mijozini ko'rmaydi va ochmaydi
        s = api(self.malika)
        self.assertEqual([x['id'] for x in s.get('/api/mijozlar/', {'q': '1112233'}).data], [m1.id])
        self.assertEqual(s.get(f'/api/mijozlar/{m2.id}/').status_code, 404)
        self.assertEqual(api(self.sevara).get('/api/mijozlar/qidirish/', {'telefon': '+998901112233'}).data['id'], m2.id)
        # rahbar «Barcha filiallar»da: ikki yozuv, lekin sonlarda bitta odam
        r = api(self.rahbar)
        self.assertEqual(len(r.get('/api/mijozlar/').data), 2)
        self.assertEqual(r.get('/api/mijozlar/sonlar/').data['jami'], 1)

    def test_qora_royxat_butun_salon(self):
        from apps.orders.models import Mijoz
        self.assertEqual(self.zakaz(self.malika, self.a, 1).status_code, 201)
        m1 = Mijoz.objects.get(filial=self.f1)
        j = api(self.rahbar).post(f'/api/mijozlar/{m1.id}/qora-royxat/', {'qora_royxat': True, 'sabab': "Libosni qaytarmadi"},
                                  format='json')
        self.assertEqual(j.status_code, 200, j.content)
        q = api(self.sevara).get('/api/mijozlar/qidirish/', {'telefon': '+998901112233'}).data
        self.assertEqual((q['topildi'], q['qora_royxat']), (False, True))
        z = self.zakaz(self.sevara, self.b, 5)
        self.assertEqual(z.status_code, 409)
        self.assertIn('Libosni qaytarmadi', z.data['detail'])

    def test_eski_bitta_yozuv_filiallarga_ajraladi(self):
        """Migratsiya va `avtomatik_biriktir` dagi `mijozlarni_moslash`: avvalgi salon bo'yicha bitta yozuv."""
        from apps.orders.mijoz_filiali import mijozlarni_moslash
        from apps.orders.models import Mijoz, Zakaz
        self.assertEqual(self.zakaz(self.malika, self.a, 1).status_code, 201)
        self.assertEqual(self.zakaz(self.sevara, self.b, 5).status_code, 201)
        # eski holat: bitta filialsiz yozuv, ikkala zakaz unga bog'langan
        m1 = Mijoz.objects.get(filial=self.f1)
        m1.kokrak = 88
        m1.save()
        Zakaz.objects.update(mijoz=m1)
        Mijoz.objects.filter(filial=self.f2).delete()
        Mijoz.objects.filter(id=m1.id).update(filial=None)
        self.assertEqual(mijozlarni_moslash(self.salon.id), 2)
        self.assertEqual(mijozlarni_moslash(self.salon.id), 0)  # takror — hech narsa o'zgarmaydi
        for z in Zakaz.objects.select_related('mijoz'):
            self.assertEqual((z.mijoz.filial_id, z.mijoz.kokrak), (z.filial_id, 88))
        self.assertEqual(Mijoz.objects.count(), 2)

    def test_kondalang_yozuvlar_bir_chaqiruvda_moslanadi(self):
        """Bir telefonli ikki yozuv bir-biriga qarama-qarshi buzilgan: filialsiz A — Yunusobod zakazi bilan, Yunusobod
        yozuvi B — Chilonzor zakazi bilan. A B ga qo'shilgach B ning eski ro'yxati bilan ish ko'rilsa, B Chilonzorga ko'chib,
        Yunusobod zakazini ham o'zi bilan olib ketardi. Bitta chaqiruvdan keyin har zakaz mijozi — o'sha zakaz filialida."""
        from apps.orders.mijoz_filiali import mijozlarni_moslash
        from apps.orders.models import Mijoz, Zakaz
        self.assertEqual(self.zakaz(self.malika, self.a, 1).status_code, 201)   # Chilonzor
        self.assertEqual(self.zakaz(self.sevara, self.b, 5).status_code, 201)   # Yunusobod
        zc, zy = Zakaz.objects.get(filial=self.f1), Zakaz.objects.get(filial=self.f2)
        a, b = zc.mijoz, zy.mijoz                       # a — oldin yaratilgan (id kichik), b — Yunusobod yozuvi
        self.assertLess(a.id, b.id)
        Mijoz.objects.filter(id=a.id).update(filial=None)
        Zakaz.objects.filter(id=zy.id).update(mijoz=a)
        Zakaz.objects.filter(id=zc.id).update(mijoz=b)
        Mijoz.objects.filter(id=a.id).update(kokrak=88)
        mijozlarni_moslash(self.salon.id)
        for z in Zakaz.objects.select_related('mijoz'):
            self.assertEqual(z.mijoz.filial_id, z.filial_id, z.raqam)
        self.assertEqual(mijozlarni_moslash(self.salon.id), 0)
        self.assertEqual(Mijoz.objects.count(), 2)                       # har filialda bitta yozuv, zakazsiz nusxa yo'q
        self.assertEqual(Mijoz.objects.get(filial=self.f2).kokrak, 88)   # o'lchov yo'qolmadi

    def test_taqsimlangan_zakaz_mijozi_ergashadi(self):
        from apps.orders.models import Mijoz, Zakaz
        self.assertEqual(self.zakaz(self.malika, self.a, 1).status_code, 201)
        z = Zakaz.objects.get()
        Zakaz.objects.filter(id=z.id).update(filial=None)  # filialsiz (eski) zakaz, mijozi esa Chilonzorda
        self.a.filial = None
        self.a.save()
        j = api(self.rahbar).post('/api/filiallar/biriktirilmagan/', {'turi': 'zakaz', 'idlar': [z.id], 'filial': self.f2.id},
                                  format='json')
        self.assertEqual(j.status_code, 200, j.content)
        z.refresh_from_db()
        self.assertEqual((z.filial_id, z.mijoz.filial_id), (self.f2.id, self.f2.id))
        self.assertFalse(Mijoz.objects.filter(filial=self.f1).exists())  # zakazsiz qolgan nusxa yo'q
