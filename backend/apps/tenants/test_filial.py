from django.test import TestCase
from rest_framework.test import APIClient

from apps.bookings.tests import libos_yarat, salon_yarat
from apps.catalog.models import Libos
from apps.orders.models import Zakaz

from .auth import make_platform_token, make_staff_token
from .models import Filial, IshonchliQurilma, PlatformaAdmini, Tarif, Xodim


def platforma_mijozi():
    admin = PlatformaAdmini(login='egasi')
    admin.set_parol('juda-uzun-parol')
    admin.save()
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION='Bearer ' + make_platform_token(admin))
    return c


class FilialTests(TestCase):
    def setUp(self):
        self.salon, self.malika, self.kat = salon_yarat()
        self.rahbar = Xodim.objects.create(salon=self.salon, ism='Rahbar', rol=Xodim.Rol.RAHBAR)
        self.qurilma = IshonchliQurilma.objects.create(salon=self.salon, nomi='Planshet')
        self.r = self.api(self.rahbar)

    def api(self, xodim, qurilma=None):
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION='Bearer ' + make_staff_token(xodim, qurilma))
        return c

    def filial(self, nomi='Chilonzor'):
        return Filial.objects.create(salon=self.salon, nomi=nomi)

    def yangi(self, nomi, login=None):
        return self.p.post(f'/api/platforma/salonlar/{self.salon.id}/filiallar/',
                           {'nomi': nomi, 'login': login or nomi.strip().lower(), 'parol': 'filial-paroli'}, format='json')

    def test_qoshish_royxat_ozgartirish(self):
        """Filialni platforma egasi qo'shadi (egasi, 2026-12-21); rahbar ko'radi va tahrirlaydi, lekin qo'sha olmaydi."""
        self.p = platforma_mijozi()
        self.assertEqual(self.r.post('/api/filiallar/', {'nomi': 'X'}, format='json').status_code, 403)
        self.assertFalse(self.r.get('/api/filiallar/').data['qoshish_mumkin'])
        j = self.yangi(' Chilonzor ', 'chilonzor')
        self.assertEqual((j.status_code, j.data['nomi'], j.data['login']), (201, 'Chilonzor', 'chilonzor'))
        self.assertNotIn('parol', j.data)  # parol xeshi qaytmaydi
        self.assertTrue(j.data['parol_bor'])
        self.assertEqual(self.yangi('chilonzor', 'boshqa').status_code, 409)  # takror nom
        self.assertEqual(self.yangi('Yunusobod', 'chilonzor').status_code, 409)  # band login
        self.assertEqual(self.yangi('Yunusobod', self.salon.login).status_code, 409)  # salon logini ham band
        d = self.r.get('/api/filiallar/').data
        self.assertEqual((len(d['filiallar']), d['joriy']), (1, None))
        j2 = self.r.patch(f'/api/filiallar/{j.data["id"]}/', {'faol': False}, format='json')
        self.assertEqual(j2.data['faol'], False)
        self.assertEqual(self.r.get('/api/filiallar/').data['filiallar'], [])
        self.assertEqual(len(self.r.get('/api/filiallar/', {'hammasi': 1}).data['filiallar']), 1)

    def test_sotuvchi_boshqarmaydi(self):
        m = self.api(self.malika)
        self.assertEqual(m.get('/api/filiallar/').status_code, 200)
        self.assertEqual(m.post('/api/filiallar/', {'nomi': 'X'}, format='json').status_code, 403)

    def test_tarif_limiti(self):  # FT-22.8
        self.p = platforma_mijozi()
        self.salon.tarif = Tarif.objects.create(nomi='Kichik', filial_limit=1)
        self.salon.save()
        self.assertEqual(self.yangi('A', 'filial-a').status_code, 201)
        j = self.yangi('B', 'filial-b')
        self.assertEqual(j.status_code, 409)
        self.assertIn('1 tadan ortiq', j.data['detail'])
        # nofaol filial limitga kirmaydi; qayta faollashtirish ham limitni tekshiradi
        a = Filial.objects.get(nomi='A')
        self.r.patch(f'/api/filiallar/{a.id}/', {'faol': False}, format='json')
        self.assertEqual(self.yangi('B', 'filial-b').status_code, 201)
        self.assertEqual(self.r.patch(f'/api/filiallar/{a.id}/', {'faol': True}, format='json').status_code, 409)

    def test_joriy_filial_yuqori_paneldan(self):
        """Yuqori paneldagi tanlov: so'rov kelgan qurilmaning filiali almashadi; faqat rahbar; qurilmasiz — 409."""
        a, b = self.filial('Chilonzor'), self.filial('Yunusobod')
        r = self.api(self.rahbar, self.qurilma)
        self.assertEqual(r.get('/api/filiallar/').data['joriy'], None)
        j = r.patch('/api/filiallar/joriy/', {'filial': b.id}, format='json')
        self.assertEqual((j.status_code, j.data['joriy']), (200, b.id))
        self.qurilma.refresh_from_db()
        self.assertEqual(self.qurilma.filial_id, b.id)
        self.assertEqual(r.get('/api/filiallar/').data['joriy'], b.id)
        self.assertEqual(r.patch('/api/filiallar/joriy/', {'filial': None}, format='json').data['joriy'], None)  # filialsiz
        self.assertEqual(r.patch('/api/filiallar/joriy/', {'filial': 99999}, format='json').status_code, 404)
        a.faol = False
        a.save()
        self.assertEqual(r.patch('/api/filiallar/joriy/', {'filial': a.id}, format='json').status_code, 404)  # nofaol
        self.assertEqual(self.api(self.malika, self.qurilma).patch('/api/filiallar/joriy/', {'filial': b.id}, format='json').status_code, 403)
        self.assertEqual(self.r.patch('/api/filiallar/joriy/', {'filial': b.id}, format='json').status_code, 409)  # qurilma tokeni yo'q

    def test_qurilma_filiali_zakaz_va_libosga_yoziladi(self):
        f = self.filial()
        j = self.r.patch(f'/api/qurilmalar/{self.qurilma.id}/', {'filial': f.id}, format='json')
        self.assertEqual((j.status_code, j.data['filial']), (200, f.id))
        m = self.api(self.malika, self.qurilma)
        self.assertEqual(m.get('/api/filiallar/').data['joriy'], f.id)
        l = m.post('/api/liboslar/', {'artikul': 'N1', 'nomi': 'Yangi', 'kategoriya': self.kat.id}, format='json')
        self.assertEqual((l.status_code, l.data['filial']), (201, f.id))
        a = libos_yarat(self.salon, self.kat, 'A', ijara_narxi=1_000_000)
        z = m.post('/api/zakazlar/', {'telefon': '+998901', 'dan': '2027-05-01', 'gacha': '2027-05-02', 'liboslar': [a.id]}, format='json')
        self.assertEqual(z.status_code, 201, z.content)
        self.assertEqual(Zakaz.objects.get().filial, f)
        # qurilmasiz (yoki filialga biriktirilmagan qurilma) — filialsiz
        z2 = self.api(self.malika).post('/api/zakazlar/', {'telefon': '+998902', 'dan': '2027-06-01', 'gacha': '2027-06-02', 'liboslar': [a.id]}, format='json')
        self.assertEqual(z2.status_code, 201)
        self.assertIsNone(Zakaz.objects.get(mijoz__telefon='+998902').filial)
        # bitta filialli salonda sotuvchi filialsiz zakazni ham ko'radi; `?filial=` faqat rahbar filtri
        self.assertEqual(len(m.get('/api/zakazlar/royxat/', {'filial': f.id}).data), 2)

    def test_libosni_kochirish_va_filtrlar(self):
        f1, f2 = self.filial('Chilonzor'), self.filial('Yunusobod')
        a = libos_yarat(self.salon, self.kat, 'A', ijara_narxi=1_000_000)
        b = libos_yarat(self.salon, self.kat, 'B', ijara_narxi=1_000_000)
        libos_yarat(self.salon, self.kat, 'C', ijara_narxi=1_000_000)  # biriktirilmagan — ikki filialda faqat filtrsiz (rahbar)
        self.assertEqual(self.r.patch(f'/api/liboslar/{a.id}/', {'filial': f1.id}, format='json').data['filial'], f1.id)
        self.r.patch(f'/api/liboslar/{b.id}/', {'filial': f2.id}, format='json')
        self.assertEqual([l['artikul'] for l in self.r.get('/api/liboslar/', {'filial': f1.id}).data], ['A'])
        bosh = self.r.get('/api/bronlar/bosh/', {'dan': '2027-05-01', 'gacha': '2027-05-02', 'filial': f1.id}).data
        self.assertEqual(sorted(l['artikul'] for l in bosh), ['A'])
        self.assertEqual(len(self.r.get('/api/bronlar/bosh/', {'dan': '2027-05-01', 'gacha': '2027-05-02'}).data), 3)
        self.assertEqual(self.r.patch(f'/api/liboslar/{a.id}/', {'filial': None}, format='json').data['filial'], None)
        self.assertEqual(self.api(self.malika).patch(f'/api/liboslar/{a.id}/', {'filial': f2.id}, format='json').status_code, 403)

    def test_boshqa_salon_filiali(self):
        salon2, x2, _ = salon_yarat('boshqa')
        f2 = Filial.objects.create(salon=salon2, nomi='Begona')
        a = libos_yarat(self.salon, self.kat, 'A')
        self.assertEqual(self.r.patch(f'/api/liboslar/{a.id}/', {'filial': f2.id}, format='json').status_code, 404)
        self.assertEqual(self.r.patch(f'/api/qurilmalar/{self.qurilma.id}/', {'filial': f2.id}, format='json').status_code, 404)
        self.assertEqual(self.r.patch(f'/api/filiallar/{f2.id}/', {'nomi': 'X'}, format='json').status_code, 404)
        self.assertEqual(self.r.get('/api/filiallar/').data['filiallar'], [])
        self.assertEqual(Libos.objects.get(id=a.id).filial, None)


class FilialOchirishTests(TestCase):
    """Filial kassasi bo'sh bo'lmasa o'chirilmaydi — filial puli boshqa kassaga aralashmasin."""

    def setUp(self):
        FilialTests.setUp(self)
        from .models import sozlama
        soz = sozlama(self.salon)
        soz.filial_kassasi = True
        soz.save()
        self.f = self.filial()

    api, filial = FilialTests.api, FilialTests.filial

    def ochir(self):
        return self.r.patch(f'/api/filiallar/{self.f.id}/', {'faol': False}, format='json')

    def test_ochiq_smena_va_pul_qolgan_kassa(self):
        from apps.cash.models import Smena
        from apps.cash.services import smena_ochish
        s = smena_ochish(salon=self.salon, xodim=self.malika, boshlangich_qoldiq=0, filial=self.f)
        r = self.ochir()
        self.assertEqual(r.status_code, 409)
        self.assertIn('smena ochiq', r.data['detail'])
        Smena.objects.filter(id=s.id).update(yopilgan=s.ochilgan, seyfda=150_000)  # yopildi, seyfda pul qoldi
        r = self.ochir()
        self.assertEqual(r.status_code, 409)
        self.assertIn('pul qolgan', r.data['detail'])
        self.f.refresh_from_db()
        self.assertTrue(self.f.faol)
        Smena.objects.filter(id=s.id).update(seyfda=0)  # pul olindi
        self.assertEqual(self.ochir().status_code, 200)

    def test_kassasiz_filial_ochiriladi(self):
        self.assertEqual(self.ochir().status_code, 200)

    def test_nofaol_filial_xodimi_hammasini_koradi(self):
        from apps.notify.bot_menyu import oz_filiali
        x = Xodim.objects.create(salon=self.salon, ism='Sevara', filial=self.f)
        self.assertEqual((x.ish_filiali, oz_filiali(x)), (self.f.id, self.f.id))
        self.assertIsNone(self.rahbar.ish_filiali)
        self.f.faol = False
        self.f.save()
        x = Xodim.objects.get(id=x.id)
        self.assertEqual((x.ish_filiali, oz_filiali(x)), (None, None))  # kirish ekranidagidek — «barcha filiallarda»

    def test_juda_katta_filial_raqami_xato_bermaydi(self):
        katta = '9' * 25
        for url in (f'/api/zakazlar/royxat/?filial={katta}', f'/api/liboslar/?filial={katta}',
                    f'/api/hisobotlar/pnl/?filial={katta}', f'/api/hisobotlar/oylik/?filial={katta}'):
            self.assertLess(self.r.get(url).status_code, 500, url)
        self.assertEqual(self.r.get(f'/api/dashbord/?filial={katta}').status_code, 400)


class SotuvchiFiliali(TestCase):
    """Egasi (2026-12-21): sotuvchi faqat o'z filialini ko'rsin. Filialsiz yozuvlar — ikki filialli salonda faqat rahbarga
    (2026-12-22, u ularni taqsimlaydi); rahbarga — hammasi."""

    def setUp(self):
        from datetime import date
        from apps.orders.services import zakaz_yaratish
        self.salon, self.malika, self.kat = salon_yarat()
        self.rahbar = Xodim.objects.create(salon=self.salon, ism='Rahbar', rol=Xodim.Rol.RAHBAR)
        self.f1 = Filial.objects.create(salon=self.salon, nomi='Chilonzor')
        self.f2 = Filial.objects.create(salon=self.salon, nomi='Yunusobod')
        self.q1 = IshonchliQurilma.objects.create(salon=self.salon, nomi='Planshet 1', filial=self.f1)
        self.qx = IshonchliQurilma.objects.create(salon=self.salon, nomi='Biriktirilmagan')
        self.l = {}
        self.z = {}
        for i, (k, f) in enumerate((('a', self.f1), ('b', self.f2), ('c', None))):
            self.l[k] = libos_yarat(self.salon, self.kat, f'L{k}', ijara_narxi=1_000_000, filial=f)
            self.z[k] = zakaz_yaratish(salon=self.salon, xodim=self.rahbar, telefon=f'+99890100000{i}', olib_ketish=date(2027, 5, 1 + i * 3),
                                       qaytarish=date(2027, 5, 2 + i * 3), libos_idlari=[self.l[k].id], filial=f)

    def api(self, xodim, qurilma=None):
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION='Bearer ' + make_staff_token(xodim, qurilma))
        return c

    def raqamlar(self, c):
        return {z['id'] for z in c.get('/api/zakazlar/royxat/').json()}

    def test_sotuvchi_faqat_qurilma_filialini_koradi(self):
        s = self.api(self.malika, self.q1)
        self.assertEqual(self.raqamlar(s), {self.z['a'].id})
        self.assertEqual(s.get(f"/api/zakazlar/{self.z['b'].id}/").status_code, 404)
        self.assertEqual(s.get(f"/api/zakazlar/{self.z['b'].id}/hujjat/").status_code, 404)
        self.assertEqual(s.get(f"/api/zakazlar/{self.z['a'].id}/").status_code, 200)
        self.assertEqual({l['id'] for l in s.get('/api/liboslar/').json()}, {self.l['a'].id})
        self.assertEqual(s.get(f"/api/liboslar/{self.l['c'].id}/").status_code, 404)  # filialsiz — rahbar taqsimlaydi
        self.assertEqual(s.get(f"/api/liboslar/{self.l['b'].id}/").status_code, 404)
        self.assertNotIn(self.l['b'].id, {l['id'] for l in s.get('/api/bronlar/kalendar/?dan=2027-05-01&gacha=2027-05-31').json()})
        # boshqa filial libosi zakazga qo'shilmaydi, o'z filialiniki — qo'shiladi
        yangi = {'telefon': '+998901112233', 'dan': '2027-06-10', 'gacha': '2027-06-11'}
        self.assertEqual(s.post('/api/zakazlar/', {**yangi, 'liboslar': [self.l['b'].id]}, format='json').status_code, 409)
        r = s.post('/api/zakazlar/', {**yangi, 'liboslar': [self.l['a'].id]}, format='json')
        self.assertEqual(r.status_code, 201, r.content)

    def test_rahbar_hammasini_koradi(self):
        # ro'yxat — yuqori paneldagi filtr bo'yicha (planshet filiali); «Barcha filiallar» — hammasi; tafsilot — hammasi
        r = self.api(self.rahbar, self.q1)
        self.assertEqual(self.raqamlar(r), {self.z['a'].id})
        self.assertEqual(self.raqamlar(self.api(self.rahbar, self.qx)), {z.id for z in self.z.values()})
        self.assertEqual(r.get(f"/api/zakazlar/{self.z['b'].id}/").status_code, 200)

    def test_biriktirilmagan_qurilmada_xodim_filiali(self):
        self.malika.filial = self.f2
        self.malika.save()
        self.assertEqual(self.raqamlar(self.api(self.malika, self.qx)), {self.z['b'].id})
        # o'zi Yunusobodniki — Chilonzor planshetida ishlay olmaydi (egasi, 2026-12-21: har kim faqat o'z filialida)
        self.assertEqual(self.api(self.malika, self.q1).get('/api/zakazlar/royxat/').status_code, 401)
        # qurilma ham, xodim ham biriktirilmagan (filial majburiy bo'lgunga qadar yaratilgan eski xodim) — bir nechta
        # filialli salonda hech narsa (avval hammasini ko'rardi)
        self.malika.filial = None
        self.malika.save()
        self.assertEqual(self.raqamlar(self.api(self.malika, self.qx)), set())
