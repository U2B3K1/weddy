"""Filiallar ajratildi (egasi, 2026-12-21): filial logini, xodim faqat o'z filialida, filial sanog'i, kassa almashtirish
taqiqi, ko'chirishdan oldin ogohlantirish."""
from datetime import date

from django.test import TestCase
from rest_framework.test import APIClient

from apps.bookings.tests import libos_yarat, salon_yarat
from apps.catalog.models import Kategoriya, Libos
from apps.catalog.services import aksessuar_qoshish
from apps.orders.services import zakaz_yaratish

from .auth import make_staff_token
from .models import Filial, IshonchliQurilma, Xodim, sozlama
from .test_filial import platforma_mijozi


def api(xodim, qurilma=None):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION='Bearer ' + make_staff_token(xodim, qurilma))
    return c


class FilialLoginiTests(TestCase):
    def setUp(self):
        self.salon, self.malika, self.kat = salon_yarat()
        self.salon.qurilma_avto_tasdiq = True
        self.salon.save()
        self.rahbar = Xodim.objects.create(salon=self.salon, ism='Rahbar', rol=Xodim.Rol.RAHBAR)
        self.rahbar.set_pin('9999')
        self.rahbar.save()
        self.p = platforma_mijozi()
        r = self.p.post(f'/api/platforma/salonlar/{self.salon.id}/filiallar/',
                        {'nomi': 'Chilonzor', 'login': 'chilonzor', 'parol': 'filial-paroli'}, format='json')
        self.assertEqual(r.status_code, 201, r.content)
        self.f1 = Filial.objects.get(id=r.data['id'])
        self.f2 = Filial.objects.create(salon=self.salon, nomi='Yunusobod')
        self.malika.filial = self.f1
        self.malika.save()
        self.sevara = Xodim.objects.create(salon=self.salon, ism='Sevara', filial=self.f2)
        self.sevara.set_pin('5555')
        self.sevara.save()

    def kirish(self, login, parol):
        return APIClient().post('/api/auth/salon-login/', {'login': login, 'parol': parol}, format='json')

    def test_filial_logini_qurilmani_qotiradi(self):
        self.assertEqual(self.kirish('chilonzor', 'xato-parol').status_code, 401)
        r = self.kirish('chilonzor', 'filial-paroli')
        self.assertEqual((r.status_code, r.data['filial'], r.data['kutilmoqda']), (200, 'Chilonzor', False))
        q = IshonchliQurilma.objects.latest('id')
        self.assertEqual((q.filial_id, q.filial_logini), (self.f1.id, True))
        c = APIClient()
        c.credentials(HTTP_X_DEVICE_TOKEN=r.data['qurilma_token'])
        # ro'yxatda faqat shu filial xodimlari va rahbar; boshqa filial xodimi PIN bilan ham kira olmaydi
        self.assertEqual({x['ism'] for x in c.get('/api/auth/xodimlar/').data}, {'Malika', 'Rahbar'})
        self.assertEqual(c.post('/api/auth/pin-login/', {'xodim_id': self.sevara.id, 'pin': '5555'}, format='json').status_code, 403)
        self.assertEqual(c.post('/api/auth/pin-login/', {'xodim_id': self.malika.id, 'pin': '1234'}, format='json').status_code, 200)
        # boshqa filial xodimining eski tokeni ham shu qurilmada ishlamaydi
        self.assertEqual(api(self.sevara, q).get('/api/zakazlar/royxat/').status_code, 401)
        # filial logini bilan kirgan qurilmaning filiali o'zgarmaydi
        rh = api(self.rahbar, q)
        self.assertEqual(rh.patch('/api/filiallar/joriy/', {'filial': self.f2.id}, format='json').status_code, 409)
        self.assertEqual(rh.patch(f'/api/qurilmalar/{q.id}/', {'filial': self.f2.id}, format='json').status_code, 409)
        # nofaol filial logini bilan kirib bo'lmaydi
        self.f1.faol = False
        self.f1.save()
        self.assertEqual(self.kirish('chilonzor', 'filial-paroli').status_code, 401)

    def test_platformada_login_va_parol(self):
        f = self.p.patch(f'/api/platforma/filiallar/{self.f2.id}/', {'login': 'yunusobod'}, format='json')
        self.assertEqual(f.status_code, 400)  # login birinchi marta berilsa — parol ham
        f = self.p.patch(f'/api/platforma/filiallar/{self.f2.id}/', {'login': 'yunusobod', 'parol': 'yangi-parol1'}, format='json')
        self.assertEqual((f.status_code, f.data['login']), (200, 'yunusobod'))
        self.assertNotIn('parol', f.data)
        self.assertEqual(self.kirish('yunusobod', 'yangi-parol1').status_code, 200)
        self.assertEqual(self.p.patch(f'/api/platforma/filiallar/{self.f2.id}/', {'login': 'chilonzor'}, format='json').status_code, 409)
        royxat = self.p.get(f'/api/platforma/salonlar/{self.salon.id}/filiallar/').data
        self.assertEqual({x['nomi'] for x in royxat}, {'Chilonzor', 'Yunusobod'})
        self.assertTrue(all('parol' not in x for x in royxat))
        # xodim tokeni platforma API siga kira olmaydi
        self.assertIn(api(self.rahbar).get(f'/api/platforma/salonlar/{self.salon.id}/filiallar/').status_code, (401, 403))

    def test_xodim_filialsiz_yaratilmaydi(self):
        r = api(self.rahbar)
        j = r.post('/api/xodimlar-boshqaruv/', {'ism': 'Dilnoza', 'rol': 'sotuvchi', 'pin': '4321'}, format='json')
        self.assertEqual(j.status_code, 400)
        self.assertIn('filial', j.data)
        j = r.post('/api/xodimlar-boshqaruv/', {'ism': 'Dilnoza', 'rol': 'sotuvchi', 'pin': '4321', 'filial': self.f2.id},
                   format='json')
        self.assertEqual(j.status_code, 201, j.content)
        j = r.post('/api/xodimlar-boshqaruv/', {'ism': 'Ikkinchi rahbar', 'rol': 'rahbar', 'pin': '4322'}, format='json')
        self.assertEqual(j.status_code, 201, j.content)  # rahbar — hamma filialda


class FilialChegaralariTests(TestCase):
    def setUp(self):
        self.salon, self.malika, self.kat = salon_yarat()
        self.rahbar = Xodim.objects.create(salon=self.salon, ism='Rahbar', rol=Xodim.Rol.RAHBAR)
        self.f1 = Filial.objects.create(salon=self.salon, nomi='Chilonzor')
        self.f2 = Filial.objects.create(salon=self.salon, nomi='Yunusobod')
        self.malika.filial = self.f1
        self.malika.save()
        self.r = api(self.rahbar)

    def test_filialsiz_sotuvchi_butun_salon_sanogini_ochmaydi(self):
        """Bir nechta filialli salonda filialga biriktirilmagan sotuvchi (filialsiz qurilmada) hech narsa ko'rmaydi —
        sanoq boshlasa «butun salon» sanog'i ochilib, javobda hamma filiallarning liboslari chiqardi va filiallarning
        o'z sanog'ini to'sib qo'yardi."""
        from apps.catalog.models import Sanoq
        libos_yarat(self.salon, self.kat, 'S1', filial=self.f1)
        libos_yarat(self.salon, self.kat, 'S2', filial=self.f2)
        gulnora = Xodim.objects.create(salon=self.salon, ism='Gulnora')  # filialsiz
        q0 = IshonchliQurilma.objects.create(salon=self.salon, nomi='P0')
        j = api(gulnora, q0).post('/api/sanoq/', {}, format='json')
        self.assertEqual(j.status_code, 409, j.content)
        self.assertFalse(Sanoq.objects.exists())
        # filialga biriktirilgan sotuvchi — o'z filiali sanog'i
        j = api(self.malika, q0).post('/api/sanoq/', {}, format='json')
        self.assertEqual(j.status_code, 201, j.content)
        self.assertEqual(Sanoq.objects.get().filial_id, self.f1.id)

    def test_filialsiz_sotuvchiga_filialsiz_mijoz_kartasi_ochilmaydi(self):
        """Bir nechta filialli salonda filialsiz (eski) mijoz yozuvi — faqat rahbarniki; filialga biriktirilmagan sotuvchi
        telefon bilan qidirsa ismi, to'y sanasi va o'lchamlari unga chiqardi."""
        from apps.orders.models import Mijoz
        Mijoz.objects.create(salon=self.salon, telefon='+998907770000', fio='Eski mijoz', bel=70)
        gulnora = Xodim.objects.create(salon=self.salon, ism='Gulnora')  # filialsiz
        q0 = IshonchliQurilma.objects.create(salon=self.salon, nomi='P0')
        url = '/api/mijozlar/qidirish/?telefon=%2B998907770000'
        self.assertFalse(api(gulnora, q0).get(url).data['topildi'])
        self.assertFalse(api(self.malika, q0).get(url).data['topildi'])  # Chilonzor — o'z filiali yozuvi yo'q
        self.assertEqual(api(self.rahbar, q0).get(url).data.get('fio'), 'Eski mijoz')

    def test_kassa_doim_alohida(self):
        """Kassa doim filialniki (egasi, 2026-12-22): sozlama yo'q; «Barcha filiallar»da smena ochilmaydi; zakaz puli faqat
        o'z filiali kassasiga; eski umumiy kassada pul qolgan bo'lsa filial smenasi ochilmaydi."""
        from apps.cash.models import Smena
        from apps.cash.services import KassaXatosi, smena_ochish, smena_yopish, tolov_qabul
        from apps.cash.models import Tolov
        self.r.patch('/api/sozlamalar/', {'filial_kassasi': False}, format='json')  # endi e'tiborga olinmaydi
        q0 = IshonchliQurilma.objects.create(salon=self.salon, nomi='P0')
        rh0 = api(self.rahbar, q0)
        h = rh0.get('/api/kassa/smena/').data
        self.assertEqual((h['ochiq'], h['filial_kerak']), (False, True))
        j = rh0.post('/api/kassa/smena/ochish/', {'boshlangich_qoldiq': 0}, format='json')
        self.assertEqual((j.status_code, j.data.get('kod')), (409, 'filial_tanlanmagan'))
        # sotuvchi — o'z filiali kassasi, qurilma qayerda bo'lishidan qat'i nazar
        j = api(self.malika, q0).post('/api/kassa/smena/ochish/', {'boshlangich_qoldiq': 0}, format='json')
        self.assertEqual(j.status_code, 201, j.data)
        self.assertEqual(Smena.objects.get(id=j.data['id']).filial_id, self.f1.id)
        # boshqa filial zakazining puli bu kassaga tushmaydi
        b = libos_yarat(self.salon, self.kat, 'B', ijara_narxi=1_000_000, filial=self.f2)
        z = zakaz_yaratish(salon=self.salon, xodim=self.rahbar, telefon='+998901110000', olib_ketish=date(2027, 6, 1),
                           qaytarish=date(2027, 6, 2), libos_idlari=[b.id], filial=self.f2)
        with self.assertRaisesMessage(KassaXatosi, 'Yunusobod'):
            tolov_qabul(salon=self.salon, xodim=self.malika, tur=Tolov.Tur.AVANS, summa=100_000, zakaz=z)
        smena_yopish(salon=self.salon, xodim=self.malika, fakt_qoldiq=0, filial=self.f1)
        # eski umumiy kassada pul qolgan — filial smenasi ochilmaydi (pul ikki kassada sanalmasin)
        Smena.objects.create(salon=self.salon, sana=date(2026, 12, 1), ochgan=self.malika, boshlangich_qoldiq=0,
                             yopilgan='2026-12-01T20:00:00+05:00', seyfda=500_000)
        with self.assertRaisesMessage(KassaXatosi, 'Eski umumiy kassada pul qolgan'):
            smena_ochish(salon=self.salon, xodim=self.malika, boshlangich_qoldiq=0, filial=self.f1)
        from apps.cash import pul_olish
        self.assertIn(None, pul_olish.kassalar(self.salon))  # pul ko'rinib turadi, rahbar oladi

    def test_mijoz_kartasi_qoshganni_oz_filialidan_oladi(self):
        """«Qo'shilgan / kim qo'shgan» — tarix bilan bir xil chegarada: filialsiz (eski) zakaz sotuvchiga ko'rinmaydi (2026-12-22)."""
        from datetime import timedelta
        from apps.orders.models import Mijoz, Zakaz
        a = libos_yarat(self.salon, self.kat, 'A', ijara_narxi=1_000_000, filial=self.f1)
        b = libos_yarat(self.salon, self.kat, 'B', ijara_narxi=1_000_000, filial=self.f1)
        eski = zakaz_yaratish(salon=self.salon, xodim=self.rahbar, telefon='+998901112233', olib_ketish=date(2027, 5, 1),
                              qaytarish=date(2027, 5, 2), libos_idlari=[a.id], filial=self.f1)
        yangi = zakaz_yaratish(salon=self.salon, xodim=self.malika, telefon='+998901112233', olib_ketish=date(2027, 6, 1),
                               qaytarish=date(2027, 6, 2), libos_idlari=[b.id], filial=self.f1)
        self.assertEqual(eski.mijoz_id, yangi.mijoz_id)
        Zakaz.objects.filter(id=eski.id).update(filial=None, yaratilgan=yangi.yaratilgan - timedelta(days=30))  # eski, filialsiz
        m = Mijoz.objects.get(id=yangi.mijoz_id)
        q1 = IshonchliQurilma.objects.create(salon=self.salon, nomi='Q1', filial=self.f1)
        d = api(self.malika, q1).get(f'/api/mijozlar/{m.id}/').data
        self.assertEqual([z['raqam'] for z in d['tarix']], [yangi.raqam])
        self.assertEqual(d['qoshgan'], self.malika.ism)  # rahbarning filialsiz zakazi emas
        d = self.r.get(f'/api/mijozlar/{m.id}/').data  # rahbar — hammasi
        self.assertEqual(d['qoshgan'], self.rahbar.ism)

    def test_boshqa_filial_hamkasbiga_pul_berilmaydi(self):
        from apps.cash.services import KassaXatosi, hamkasbga_berish, smena_ochish
        sevara = Xodim.objects.create(salon=self.salon, ism='Sevara', filial=self.f2)
        smena_ochish(salon=self.salon, xodim=self.malika, boshlangich_qoldiq=0, filial=self.f1)
        with self.assertRaisesMessage(KassaXatosi, 'boshqa filial xodimi'):
            hamkasbga_berish(salon=self.salon, xodim=self.malika, kimga=sevara, summa=10_000)

    def test_kelgusi_zakazli_libos_kochirilmaydi(self):
        """Egasi, 2026-12-22: boshqa filialning kelgusi zakazi bor libos tasdiq bilan ham ko'chirilmaydi."""
        l = libos_yarat(self.salon, self.kat, 'A', ijara_narxi=1_000_000, filial=self.f1)
        bosh = libos_yarat(self.salon, self.kat, 'B', ijara_narxi=1_000_000, filial=self.f1)
        zakaz_yaratish(salon=self.salon, xodim=self.rahbar, telefon='+998901', olib_ketish=date(2027, 5, 1),
                       qaytarish=date(2027, 5, 2), libos_idlari=[l.id], filial=self.f1)
        j = self.r.patch(f'/api/liboslar/{l.id}/', {'filial': self.f2.id}, format='json')
        self.assertEqual((j.status_code, j.data['kod'], j.data['soni']), (409, 'kelgusi_zakaz', 1))
        self.assertIn('boshqa filialning 1 ta kelgusi zakazi bor', j.data['detail'])
        j = self.r.patch(f'/api/liboslar/{l.id}/', {'filial': self.f2.id, 'tasdiq': True}, format='json')
        self.assertEqual(j.status_code, 409)  # tasdiq ham ochmaydi
        l.refresh_from_db()
        self.assertEqual(l.filial_id, self.f1.id)
        # zakazsiz libos — erkin; ko'plab ko'chirishda zakazli libos bo'lsa — hammasi rad etiladi
        self.assertEqual(self.r.patch(f'/api/liboslar/{bosh.id}/', {'filial': self.f2.id}, format='json').status_code, 200)
        j = self.r.post('/api/liboslar/amal/', {'idlar': [l.id, bosh.id], 'amal': 'filial', 'qiymat': self.f2.id}, format='json')
        self.assertEqual(j.status_code, 409, j.content)
        j = self.r.post('/api/liboslar/amal/', {'idlar': [l.id, bosh.id], 'amal': 'filial', 'qiymat': self.f1.id}, format='json')
        self.assertEqual(j.status_code, 200, j.content)  # zakaz filialiga — hech kim hech narsa yo'qotmaydi
        # filialsiz libos va uning filialsiz zakazi: taqsimlashda ogohlantirish yo'q, zakaz libos bilan birga o'tadi
        c = libos_yarat(self.salon, self.kat, 'C', ijara_narxi=1_000_000)
        zc = zakaz_yaratish(salon=self.salon, xodim=self.rahbar, telefon='+998902', olib_ketish=date(2027, 6, 1),
                            qaytarish=date(2027, 6, 2), libos_idlari=[c.id])
        j = self.r.post('/api/liboslar/amal/', {'idlar': [c.id], 'amal': 'filial', 'qiymat': self.f2.id}, format='json')
        self.assertEqual(j.status_code, 200, j.content)
        zc.refresh_from_db()
        self.assertEqual(zc.filial_id, self.f2.id)

    def test_ochirilgan_filialga_koplab_kochirilmaydi(self):
        # bitta libos tahriri va aksessuar donasi kabi (`sorovdagi_filial`): o'chirilgan filialga libos o'tmaydi —
        # u yerda hech kim ko'rmasdi (filial tanlagichda yo'q, xodimlari boshqa filialda)
        l = libos_yarat(self.salon, self.kat, 'A', ijara_narxi=1_000_000, filial=self.f1)
        Filial.objects.filter(id=self.f2.id).update(faol=False)
        j = self.r.post('/api/liboslar/amal/', {'idlar': [l.id], 'amal': 'filial', 'qiymat': self.f2.id}, format='json')
        self.assertEqual(j.status_code, 400, j.content)
        self.assertEqual(self.r.patch(f'/api/liboslar/{l.id}/', {'filial': self.f2.id}, format='json').status_code, 404)
        l.refresh_from_db()
        self.assertEqual(l.filial_id, self.f1.id)

    def test_aksessuar_donasi_boshqa_filialdan_olinmaydi(self):
        akat = Kategoriya.objects.create(salon=self.salon, nomi='Fata', turi='aksessuar')
        fata = aksessuar_qoshish(salon=self.salon, xodim=self.rahbar, nomi='Fata', kod='ft', kategoriya=akat,
                                 ijara_narxi=100_000, tannarx=300_000, soni=2)
        d1, d2 = fata.donalar.order_by('yorliq')
        d1.filial = self.f1
        d1.save()
        d2.filial = self.f2
        d2.save()
        q1 = IshonchliQurilma.objects.create(salon=self.salon, nomi='P1', filial=self.f1)
        bosh = api(self.malika, q1).get('/api/bronlar/bosh-aksessuarlar/', {'dan': '2027-05-01', 'gacha': '2027-05-02'}).data
        self.assertEqual([(a['id'], a['bosh_soni']) for a in bosh], [(fata.id, 1)])
        # ko'chirish: kelgusi zakazdagi dona — ogohlantirish
        l = libos_yarat(self.salon, self.kat, 'A', ijara_narxi=1_000_000, filial=self.f1)
        zakaz_yaratish(salon=self.salon, xodim=self.rahbar, telefon='+998902', olib_ketish=date(2027, 5, 1),
                       qaytarish=date(2027, 5, 2), libos_idlari=[l.id], aksessuar_idlari=[fata.id], filial=self.f1)
        j = self.r.patch(f'/api/donalar/{d1.id}/', {'filial': self.f2.id}, format='json')
        self.assertEqual((j.status_code, j.data['kod']), (409, 'kelgusi_zakaz'))
        self.assertEqual(self.r.patch(f'/api/donalar/{d1.id}/', {'filial': self.f2.id, 'tasdiq': True}, format='json').status_code, 409)
        d1.refresh_from_db()
        self.assertEqual(d1.filial_id, self.f1.id)
        # zakaz sanasi o'zgarsa ham o'sha dona zakazda qoladi
        from apps.orders.changes import sanani_kochirish
        from apps.orders.models import Zakaz, ZakazAksessuar
        z = Zakaz.objects.get(mijoz__telefon='+998902')
        sanani_kochirish(salon=self.salon, xodim=self.rahbar, zakaz=z, olib_ketish=date(2027, 5, 10), qaytarish=date(2027, 5, 11))
        self.assertEqual(list(ZakazAksessuar.objects.filter(zakaz=z).values_list('dona_id', flat=True)), [d1.id])

    def test_aksessuar_kartasidagi_ijaralar_soni_oz_filialiniki(self):
        """«Bu yil necha marta berilgan» — kartadagi donalar bilan bir chegarada (aksessuar turi umumiy, donasi filialniki)."""
        from apps.orders.models import Zakaz
        akat = Kategoriya.objects.create(salon=self.salon, nomi='Fata', turi='aksessuar')
        fata = aksessuar_qoshish(salon=self.salon, xodim=self.rahbar, nomi='Fata', kod='ft', kategoriya=akat,
                                 ijara_narxi=100_000, tannarx=300_000, soni=2)
        d1, d2 = fata.donalar.order_by('yorliq')
        d1.filial, d2.filial = self.f1, self.f2
        d1.save()
        d2.save()
        b = libos_yarat(self.salon, self.kat, 'B', ijara_narxi=1_000_000, filial=self.f2)
        yil = date.today().year
        z = zakaz_yaratish(salon=self.salon, xodim=self.rahbar, telefon='+998903', olib_ketish=date(yil + 1, 1, 10),
                           qaytarish=date(yil + 1, 1, 11), libos_idlari=[b.id], aksessuar_idlari=[fata.id], filial=self.f2)
        Zakaz.objects.filter(id=z.id).update(holat=Zakaz.Holat.QAYTARILDI, olib_ketish=date(yil, 1, 10), qaytarish=date(yil, 1, 11))  # boshqa filialda berilib qaytgan
        q1 = IshonchliQurilma.objects.create(salon=self.salon, nomi='P1', filial=self.f1)
        d = api(self.malika, q1).get(f'/api/aksessuarlar/{fata.id}/').data
        self.assertEqual([x['id'] for x in d['donalar']], [d1.id])
        self.assertEqual(d['bu_yil_berildi'], 0)  # Yunusobod ijarasi Chilonzor kartasida sanalmaydi
        q2 = IshonchliQurilma.objects.create(salon=self.salon, nomi='P2', filial=self.f2)
        self.assertEqual(api(self.rahbar, q2).get(f'/api/aksessuarlar/{fata.id}/', {'filial': self.f2.id}).data['bu_yil_berildi'], 1)

    def test_rahbarga_aksessuar_libos_filiali_boyicha_sanaladi(self):
        """Rahbar «Barcha filiallar»da boshqa filial libosini tanlaydi: aksessuarlar zakaz yoziladigan (libos) filiali
        bo'yicha sanaladi; u yerda bo'sh dona bo'lmasa rad javobi «bo'sh emas» emas, filial haqida aytadi."""
        akat = Kategoriya.objects.create(salon=self.salon, nomi='Fata', turi='aksessuar')
        fata = aksessuar_qoshish(salon=self.salon, xodim=self.rahbar, nomi='Fata', kod='ft', kategoriya=akat,
                                 ijara_narxi=100_000, tannarx=300_000, soni=2)
        fata.donalar.update(filial=self.f1)
        l = libos_yarat(self.salon, self.kat, 'B', ijara_narxi=1_000_000, filial=self.f2)
        sana = {'dan': '2027-05-01', 'gacha': '2027-05-02'}
        self.assertEqual([a['bosh_soni'] for a in self.r.get('/api/bronlar/bosh-aksessuarlar/', sana).data], [2])
        self.assertEqual(self.r.get('/api/bronlar/bosh-aksessuarlar/', dict(sana, filial=self.f2.id)).data, [])
        self.assertEqual([a['bosh_soni'] for a in self.r.get('/api/bronlar/bosh-aksessuarlar/', dict(sana, filial=self.f1.id)).data], [2])
        # sotuvchi uchun `?filial=` e'tiborga olinmaydi — doim o'z filiali
        q1 = IshonchliQurilma.objects.create(salon=self.salon, nomi='P1', filial=self.f1)
        m = api(self.malika, q1).get('/api/bronlar/bosh-aksessuarlar/', dict(sana, filial=self.f2.id)).data
        self.assertEqual([a['bosh_soni'] for a in m], [2])
        j = self.r.post('/api/zakazlar/', {'telefon': '+998901112233', 'fio': 'Sinov', 'dan': sana['dan'], 'gacha': sana['gacha'],
                                           'liboslar': [l.id], 'aksessuarlar': [fata.id]}, format='json')
        self.assertEqual(j.status_code, 409, j.content)
        self.assertIn('Yunusobod', j.data['detail'])
        # sotuvchiga: xabar faqat o'z filialini aytadi — boshqa filialda bor-yo'qligini emas
        l1 = libos_yarat(self.salon, self.kat, 'C', ijara_narxi=1_000_000, filial=self.f1)
        fata.donalar.update(filial=self.f2)
        j = api(self.malika, q1).post('/api/zakazlar/', {'telefon': '+998901112234', 'fio': 'Sinov', 'dan': sana['dan'],
                                                         'gacha': sana['gacha'], 'liboslar': [l1.id], 'aksessuarlar': [fata.id]}, format='json')
        self.assertEqual(j.status_code, 409, j.content)
        self.assertIn('Chilonzor', j.data['detail'])
        self.assertNotIn('Yunusobod', j.data['detail'])
        self.assertNotIn('boshqa filial', j.data['detail'])
        # biriktirilmagan donalar (2 filialli salon) — ular ham hech qaysi filialniki emas
        fata.donalar.update(filial=None)
        j = self.r.post('/api/zakazlar/', {'telefon': '+998901112235', 'fio': 'Sinov', 'dan': sana['dan'], 'gacha': sana['gacha'],
                                           'liboslar': [l.id], 'aksessuarlar': [fata.id]}, format='json')
        self.assertEqual(j.status_code, 409, j.content)
        self.assertIn('Yunusobod', j.data['detail'])
        self.assertNotIn('boshqa filial', j.data['detail'])

    def test_filial_sanoqlari(self):
        libos_yarat(self.salon, self.kat, 'A', ijara_narxi=1_000_000, filial=self.f1)
        libos_yarat(self.salon, self.kat, 'B', ijara_narxi=1_000_000, filial=self.f2)
        q1 = IshonchliQurilma.objects.create(salon=self.salon, nomi='P1', filial=self.f1)
        m = api(self.malika, q1)
        j = m.post('/api/sanoq/', {}, format='json')
        self.assertIn(j.status_code, (200, 201), j.content)
        self.assertEqual(j.data['filial_id'], self.f1.id)
        # filial sanog'i ochiq — butun salon sanog'i boshlanmaydi, boshqa filialniki — boshlanadi
        self.assertEqual(self.r.post('/api/sanoq/', {}, format='json').status_code, 409)
        j2 = self.r.post('/api/sanoq/', {'filial': self.f2.id}, format='json')
        self.assertIn(j2.status_code, (200, 201), j2.content)
        self.assertEqual(j2.data['filial_id'], self.f2.id)
        # sotuvchi faqat o'z filiali sanog'ini ko'radi; rahbar — hammasini tanlab ko'radi
        self.assertEqual(m.get('/api/sanoq/').data['ochiq']['filial_id'], self.f1.id)
        self.assertEqual(m.get('/api/sanoq/').data['ochiqlar'], [])
        d = self.r.get('/api/sanoq/', {'sanoq': j2.data['id']}).data
        self.assertEqual(([o['filial'] for o in d['ochiqlar']], d['ochiq']['filial_id']), (['Chilonzor', 'Yunusobod'], self.f2.id))

    def test_bot_kassa_va_tozalandi_oz_filialida(self):
        from apps.cash.services import smena_ochish
        from apps.catalog.models import Libos
        from apps.notify.bot_menyu import _kassa
        soz = sozlama(self.salon)
        soz.filial_kassasi = True
        soz.save()
        sevara = Xodim.objects.create(salon=self.salon, ism='Sevara', filial=self.f2, rol=Xodim.Rol.KASSIR)
        smena_ochish(salon=self.salon, xodim=self.malika, boshlangich_qoldiq=0, filial=self.f1)
        smena_ochish(salon=self.salon, xodim=sevara, boshlangich_qoldiq=0, filial=self.f2)
        kassir = Xodim.objects.create(salon=self.salon, ism='Kassir', filial=self.f1, rol=Xodim.Rol.KASSIR)
        matn = ' '.join(m for m, _ in _kassa(kassir))
        self.assertIn('Chilonzor', matn)
        self.assertNotIn('Yunusobod', matn)
        self.assertEqual(len(_kassa(self.rahbar)), 2)  # rahbar — hamma kassani
        # boshqa filialdagi tozalashdagi libos — sotuvchiga ko'rinmaydi
        l = libos_yarat(self.salon, self.kat, 'T', ijara_narxi=1_000_000, filial=self.f2)
        Libos.objects.filter(id=l.id).update(holat=Libos.Holat.TOZALASHDA)
        q1 = IshonchliQurilma.objects.create(salon=self.salon, nomi='P1', filial=self.f1)
        self.assertEqual(api(self.malika, q1).post(f'/api/liboslar/{l.id}/tozalandi/').status_code, 404)

    def test_aksessuar_donalari_hamkasblar_va_bildirishnoma_oz_filialida(self):
        from apps.cash.services import smena_ochish
        akat = Kategoriya.objects.create(salon=self.salon, nomi='Fata', turi='aksessuar')
        fata = aksessuar_qoshish(salon=self.salon, xodim=self.rahbar, nomi='Fata', kod='ft', kategoriya=akat,
                                 ijara_narxi=100_000, tannarx=300_000, soni=3)
        d1, d2, d3 = fata.donalar.order_by('yorliq')
        d1.filial, d2.filial = self.f1, self.f2
        d1.save()
        d2.save()
        q1 = IshonchliQurilma.objects.create(salon=self.salon, nomi='P1', filial=self.f1)
        m = api(self.malika, q1)
        # sotuvchi faqat o'z filiali donalarini ko'radi (filialsiz d3 — rahbar taqsimlaydi); boshqasini ta'mirga bera olmaydi
        self.assertEqual({d['id'] for d in m.get(f'/api/aksessuarlar/{fata.id}/').data['donalar']}, {d1.id})
        self.assertEqual(m.get('/api/aksessuarlar/').data[0]['donalar_soni'], 1)
        self.assertEqual(len(self.r.get(f'/api/aksessuarlar/{fata.id}/').data['donalar']), 3)  # rahbar — hammasi
        self.assertEqual(m.post(f'/api/donalar/{d2.id}/tamir/', {'ish_turi': 'tikish'}, format='json').status_code, 404)
        # kassa: filial kassasida pul topshiriladigan hamkasblar — faqat shu filialniki
        soz = sozlama(self.salon)
        soz.filial_kassasi = True
        soz.save()
        Xodim.objects.create(salon=self.salon, ism='Sevara', filial=self.f2)
        Xodim.objects.create(salon=self.salon, ism='Gulnora', filial=self.f1)
        smena_ochish(salon=self.salon, xodim=self.malika, boshlangich_qoldiq=0, filial=self.f1)
        self.assertEqual([x['ism'] for x in m.get('/api/kassa/smena/').data['hamkasblar']], ['Gulnora'])
        # bildirishnoma: bugun olib ketiladiganlar faqat o'z filialidan sanaladi
        from django.utils import timezone
        bugun = timezone.localdate()
        for i, f in enumerate((self.f1, self.f2)):
            l = libos_yarat(self.salon, self.kat, f'B{i}', ijara_narxi=1_000_000, filial=f)
            zakaz_yaratish(salon=self.salon, xodim=self.rahbar, telefon=f'+99890300000{i}', olib_ketish=bugun,
                           qaytarish=bugun, libos_idlari=[l.id], filial=f)
        olib = [x for x in m.get('/api/bildirishnomalar/').data['xabarlar'] if x['tur'] == 'olib']
        self.assertEqual([x['soni'] for x in olib], [1])

    def test_yangi_aksessuar_donalari_qoshilgan_filialda(self):
        akat = Kategoriya.objects.create(salon=self.salon, nomi='Fata', turi='aksessuar')
        q1 = IshonchliQurilma.objects.create(salon=self.salon, nomi='P1', filial=self.f1)
        r = api(self.rahbar, q1)
        j = r.post('/api/aksessuarlar/', {'nomi': 'Fata', 'kod': 'FT', 'kategoriya': akat.id, 'ijara_narxi': 100_000,
                                          'tannarx': 300_000, 'soni': 2}, format='json')
        self.assertEqual(j.status_code, 201, j.content)
        self.assertEqual({d['filial'] for d in j.data['donalar']}, {self.f1.id})
        j = r.post(f"/api/aksessuarlar/{j.data['id']}/donalar/", {'soni': 1}, format='json')
        self.assertEqual({d['filial'] for d in j.data['donalar']}, {self.f1.id})
        # «Barcha filiallar»dagi rahbar yangi aksessuar yoza olmaydi — filialsiz dona hech kimniki bo'lmasdi (2026-12-22)
        j = self.r.post('/api/aksessuarlar/', {'nomi': 'Toj', 'kod': 'TJ', 'kategoriya': akat.id, 'ijara_narxi': 100_000,
                                               'tannarx': 300_000, 'soni': 1}, format='json')
        self.assertEqual((j.status_code, j.data['kod']), (409, 'filial_tanlanmagan'))

    def test_mijoz_royxatida_faqat_oz_filiali_zakazlari_sanaladi(self):
        for i, f in enumerate((self.f1, self.f2)):
            l = libos_yarat(self.salon, self.kat, f'M{i}', ijara_narxi=1_000_000, filial=f)
            zakaz_yaratish(salon=self.salon, xodim=self.rahbar, telefon='+998905556677', olib_ketish=date(2027, 6, 1 + i * 3),
                           qaytarish=date(2027, 6, 2 + i * 3), libos_idlari=[l.id], filial=f)
        q1 = IshonchliQurilma.objects.create(salon=self.salon, nomi='P1', filial=self.f1)
        (m,) = api(self.malika, q1).get('/api/mijozlar/', {'q': '5556677'}).data
        self.assertEqual((m['zakazlar_soni'], m['jami_summa']), (1, 1_000_000))
        # mijoz — filialniki (2026-12-22): rahbar «Barcha filiallar»da ikki yozuvni ko'radi, har birida o'z zakazi
        self.assertEqual([m['zakazlar_soni'] for m in self.r.get('/api/mijozlar/', {'q': '5556677'}).data], [1, 1])

    def test_boshqa_filial_mijozi_sotuvchiga_ochilmaydi(self):
        # (696) filial — mustaqil tashkilot: Yunusobod mijozini Chilonzor sotuvchisi id, telefon va qidiruv bilan ham ko'rmaydi
        from apps.orders.models import Mijoz
        l = libos_yarat(self.salon, self.kat, 'Y1', ijara_narxi=1_000_000, filial=self.f2)
        z = zakaz_yaratish(salon=self.salon, xodim=self.rahbar, telefon='+998907778899', fio='Yunusobod Mijozi',
                           olib_ketish=date(2027, 6, 1), qaytarish=date(2027, 6, 2), libos_idlari=[l.id], filial=self.f2)
        m = Mijoz.objects.get(id=z.mijoz_id)
        self.assertEqual(m.filial_id, self.f2.id)
        q1 = IshonchliQurilma.objects.create(salon=self.salon, nomi='P1', filial=self.f1)
        c = api(self.malika, q1)
        self.assertEqual(c.get(f'/api/mijozlar/{m.id}/').status_code, 404)
        self.assertEqual(c.patch(f'/api/mijozlar/{m.id}/', {'fio': 'Boshqa'}, format='json').status_code, 404)
        self.assertEqual(c.get('/api/mijozlar/', {'q': '7778899'}).data, [])
        self.assertEqual(c.get('/api/mijozlar/qidirish/', {'telefon': '+998907778899'}).data, {'topildi': False})
        m.refresh_from_db()
        self.assertEqual(m.fio, 'Yunusobod Mijozi')
        q2 = IshonchliQurilma.objects.create(salon=self.salon, nomi='P2', filial=self.f2)  # o'z filiali xodimi ko'radi
        sevara = Xodim.objects.create(salon=self.salon, ism='Sevara', filial=self.f2)
        self.assertEqual(api(sevara, q2).get(f'/api/mijozlar/{m.id}/').status_code, 200)

    def test_xodimi_bor_filial_ochirilmaydi(self):
        j = self.r.patch(f'/api/filiallar/{self.f1.id}/', {'faol': False}, format='json')
        self.assertEqual(j.status_code, 409)
        self.assertIn('1 ta xodim bor', j.data['detail'])
        self.malika.filial = self.f2
        self.malika.save()
        self.assertEqual(self.r.patch(f'/api/filiallar/{self.f1.id}/', {'faol': False}, format='json').status_code, 200)
        # oxirgi faol filial — xodimi bo'lsa ham o'chadi (salon bitta joyda ishlaydi)
        self.assertEqual(self.r.patch(f'/api/filiallar/{self.f2.id}/', {'faol': False}, format='json').status_code, 200)

    def test_rahbar_zakazi_libos_filialiga_yoziladi(self):
        from apps.orders.models import Zakaz
        q1 = IshonchliQurilma.objects.create(salon=self.salon, nomi='P1', filial=self.f1)
        r = api(self.rahbar, q1)
        a = libos_yarat(self.salon, self.kat, 'A', ijara_narxi=1_000_000, filial=self.f2)
        b = libos_yarat(self.salon, self.kat, 'B', ijara_narxi=1_000_000, filial=self.f1)
        c = libos_yarat(self.salon, self.kat, 'C', ijara_narxi=1_000_000)
        tana = {'telefon': '+998901112233', 'dan': '2027-06-10', 'gacha': '2027-06-11'}
        j = r.post('/api/zakazlar/', {**tana, 'liboslar': [a.id, c.id]}, format='json')
        self.assertEqual(j.status_code, 201, j.content)
        self.assertEqual(Zakaz.objects.get(id=j.data['id']).filial_id, self.f2.id)  # planshet Chilonzorda bo'lsa ham
        j = r.post('/api/zakazlar/', {**tana, 'telefon': '+998901112234', 'liboslar': [a.id, b.id], 'dan': '2027-07-10',
                                      'gacha': '2027-07-11'}, format='json')
        self.assertEqual(j.status_code, 409)
        self.assertIn('turli filiallarda', j.data['detail'])
        c.refresh_from_db()
        self.assertEqual(c.filial_id, self.f2.id)  # filialsiz libos zakaz bilan birga uning filialiga o'tdi
        d = libos_yarat(self.salon, self.kat, 'D', ijara_narxi=1_000_000)
        j = r.post('/api/zakazlar/', {**tana, 'telefon': '+998901112235', 'liboslar': [d.id], 'dan': '2027-08-10',
                                      'gacha': '2027-08-11'}, format='json')
        z = Zakaz.objects.get(id=j.data['id'])
        self.assertEqual(z.filial_id, self.f1.id)  # filialsiz libos — planshet filiali
        # almashtirish: boshqa filial libosiga almashtirib bo'lmaydi (rahbar ham)
        j = r.post(f'/api/zakazlar/{z.id}/libos-almashtirish/', {'eski': d.id, 'yangi': a.id}, format='json')
        self.assertEqual(j.status_code, 409)
        # rad etilgan almashtirish filialsiz libosni zakaz filialiga o'tkazib qo'ymaydi (o'tkazish va almashtirish birga)
        f = libos_yarat(self.salon, self.kat, 'F', ijara_narxi=1_000_000)
        zakaz_yaratish(salon=self.salon, xodim=self.rahbar, telefon='+998901112239', olib_ketish=date(2027, 8, 10),
                       qaytarish=date(2027, 8, 11), libos_idlari=[f.id])  # F shu kunlarda band
        Libos.objects.filter(id=f.id).update(filial=None)
        j = r.post(f'/api/zakazlar/{z.id}/libos-almashtirish/', {'eski': d.id, 'yangi': f.id}, format='json')
        self.assertEqual(j.status_code, 409, j.content)
        f.refresh_from_db()
        self.assertIsNone(f.filial_id)
        # filialsiz qurilmadagi rahbar filialsiz libosga zakaz yoza olmaydi — u hech qaysi sotuvchiga ko'rinmasdi
        e = libos_yarat(self.salon, self.kat, 'E', ijara_narxi=1_000_000)
        j = self.r.post('/api/zakazlar/', {**tana, 'telefon': '+998901112236', 'liboslar': [e.id]}, format='json')
        self.assertEqual(j.status_code, 409)
        self.assertIn('filialga biriktirilmagan', j.data['detail'])

    def test_smenadagi_xodim_filiali_ozgarmaydi(self):
        from apps.cash.services import smena_ochish
        soz = sozlama(self.salon)
        soz.filial_kassasi = True
        soz.save()
        smena_ochish(salon=self.salon, xodim=self.malika, boshlangich_qoldiq=0, filial=self.f1)
        j = self.r.patch(f'/api/xodimlar-boshqaruv/{self.malika.id}/', {'filial': self.f2.id}, format='json')
        self.assertEqual(j.status_code, 409)
        self.assertIn('ochiq smenasida', j.data['detail'])

    def test_kalendarda_boshqa_filial_zakazi_yashirin(self):
        # libos Yunusobod zakazi bilan Chilonzorga ko'chirilgan (taqiqdan oldin, 2026-12-21 — eski ma'lumot): Chilonzor
        # sotuvchisi libosni ko'radi, lekin Yunusobod mijozining ismi, telefoni va zakaz raqamini emas
        c = libos_yarat(self.salon, self.kat, 'C', ijara_narxi=1_000_000, filial=self.f2)
        zakaz_yaratish(salon=self.salon, xodim=self.rahbar, telefon='+998907778899', fio='Begona Mijoz',
                       olib_ketish=date(2027, 5, 3), qaytarish=date(2027, 5, 4), libos_idlari=[c.id], filial=self.f2)
        from apps.catalog.models import Libos
        Libos.objects.filter(id=c.id).update(filial=self.f1)
        q1 = IshonchliQurilma.objects.create(salon=self.salon, nomi='P1', filial=self.f1)
        (l,) = [x for x in api(self.malika, q1).get('/api/bronlar/kalendar/', {'dan': '2027-05-01', 'gacha': '2027-05-31'}).data
                if x['id'] == c.id]
        self.assertEqual([(b['mijoz'], b['zakaz_id']) for b in l['bronlar']], [(None, None)])  # faqat «band»
        p = api(self.malika, q1).get(f'/api/liboslar/{c.id}/pasport/').data
        self.assertEqual([(z['mijoz'], z['telefon'], z['boshqa_filial']) for z in p['kelgusi']], [(None, None, True)])
        self.assertEqual(self.r.get(f'/api/liboslar/{c.id}/pasport/').data['kelgusi'][0]['mijoz'], 'Begona Mijoz')
        (l,) = [x for x in self.r.get('/api/bronlar/kalendar/', {'dan': '2027-05-01', 'gacha': '2027-05-31'}).data
                if x['id'] == c.id]
        self.assertEqual(l['bronlar'][0]['mijoz'], 'Begona Mijoz')

    def test_filialsizlarni_rahbar_taqsimlaydi(self):
        from apps.tenants.filial_biriktirish import avtomatik_biriktir
        q1 = IshonchliQurilma.objects.create(salon=self.salon, nomi='P1', filial=self.f1)
        m = api(self.malika, q1)
        a = libos_yarat(self.salon, self.kat, 'A', ijara_narxi=1_000_000)
        b = libos_yarat(self.salon, self.kat, 'B', ijara_narxi=1_000_000, filial=self.f1)
        za = zakaz_yaratish(salon=self.salon, xodim=self.rahbar, telefon='+998901', olib_ketish=date(2027, 5, 1),
                            qaytarish=date(2027, 5, 2), libos_idlari=[a.id])
        zb = zakaz_yaratish(salon=self.salon, xodim=self.rahbar, telefon='+998902', olib_ketish=date(2027, 5, 5),
                            qaytarish=date(2027, 5, 6), libos_idlari=[b.id])  # filialsiz zakaz, libosi Chilonzorda
        self.assertEqual({l['id'] for l in m.get('/api/liboslar/').json()}, {b.id})  # filialsiz a — faqat rahbarga
        self.assertEqual(self.api_sotuvchi_oyna(m), 403)
        # shubhasizi o'zi: zb — libosi turgan Chilonzorga; a va za — noaniq, rahbarga qoladi
        self.assertEqual(avtomatik_biriktir(self.salon.id), {'zakaz': 1, 'libos': 0, 'dona': 0})
        d = self.r.get('/api/filiallar/biriktirilmagan/').data
        self.assertEqual((d['kerak'], [l['id'] for l in d['liboslar']], [z['id'] for z in d['zakazlar']]),
                         (True, [a.id], [za.id]))
        # rahbar libosni Yunusobodga biriktiradi — uning zakazi ham o'zi ergashadi
        j = self.r.post('/api/filiallar/biriktirilmagan/', {'turi': 'libos', 'idlar': [a.id], 'filial': self.f2.id}, format='json')
        self.assertEqual((j.status_code, j.data['biriktirildi'], j.data['liboslar'], j.data['zakazlar']), (200, 1, [], []))
        za.refresh_from_db()
        self.assertEqual(za.filial_id, self.f2.id)
        self.assertEqual(self.r.post('/api/filiallar/biriktirilmagan/', {'turi': 'libos', 'idlar': [a.id]},
                                     format='json').status_code, 400)
        # bitta filial qolsa — filialsiz yozuv yana hammaga (u o'sha yagona joyniki); o'chirilgan filialda qolganlar
        # esa qolgan filial sotuvchisiga ko'rinmaydi — oyna ularni ko'rsatadi
        c = libos_yarat(self.salon, self.kat, 'C', ijara_narxi=1_000_000)
        Filial.objects.filter(id=self.f2.id).update(faol=False)
        self.assertIn(c.id, {l['id'] for l in m.get('/api/liboslar/').json()})
        d = self.r.get('/api/filiallar/biriktirilmagan/').data
        self.assertEqual((d['kerak'], [l['id'] for l in d['liboslar']], [z['id'] for z in d['zakazlar']]),
                         (True, [a.id], [za.id]))
        j = self.r.post('/api/filiallar/biriktirilmagan/', {'turi': 'zakaz', 'idlar': [za.id], 'filial': self.f1.id}, format='json')
        self.assertEqual((j.status_code, j.data['biriktirildi']), (200, 1))
        # noto'g'ri turdagi qiymat — 400, 500 emas
        for yomon in ([], {}, [1]):
            self.assertEqual(self.r.post('/api/filiallar/biriktirilmagan/', {'turi': yomon, 'idlar': [a.id], 'filial': self.f1.id},
                                         format='json').status_code, 400)

    def api_sotuvchi_oyna(self, c):
        return c.get('/api/filiallar/biriktirilmagan/').status_code

    def test_obunasi_tugagan_salonda_ham_taqsimlanadi(self):
        from .models import Salon
        a = libos_yarat(self.salon, self.kat, 'A', ijara_narxi=1_000_000)
        Salon.objects.filter(id=self.salon.id).update(holat=Salon.Holat.FAQAT_KORISH)
        j = self.r.post('/api/filiallar/biriktirilmagan/', {'turi': 'libos', 'idlar': [a.id], 'filial': self.f1.id}, format='json')
        self.assertEqual(j.status_code, 200, j.content)
        b = libos_yarat(self.salon, self.kat, 'B', ijara_narxi=1_000_000)
        Salon.objects.filter(id=self.salon.id).update(holat=Salon.Holat.BLOKLANGAN)
        self.assertIn(self.r.post('/api/filiallar/biriktirilmagan/', {'turi': 'libos', 'idlar': [b.id], 'filial': self.f1.id},
                                  format='json').status_code, (401, 403))  # bloklangan salonda yozuv yo'q
        b.refresh_from_db()
        self.assertIsNone(b.filial_id)

    def test_sotuvchi_zakazi_uning_filialiga(self):
        from apps.tenants.filial_biriktirish import avtomatik_biriktir
        a = libos_yarat(self.salon, self.kat, 'A', ijara_narxi=1_000_000)
        z = zakaz_yaratish(salon=self.salon, xodim=self.malika, telefon='+998901', olib_ketish=date(2027, 5, 1),
                           qaytarish=date(2027, 5, 2), libos_idlari=[a.id])
        from apps.orders.models import Zakaz
        Zakaz.objects.filter(id=z.id).update(filial=None)  # filiallardan oldingi zakaz
        avtomatik_biriktir(self.salon.id)
        z.refresh_from_db()
        a.refresh_from_db()
        self.assertEqual((z.filial_id, a.filial_id), (self.f1.id, self.f1.id))


    def test_sotuvchi_qoidasi_libosni_ikki_filialga_bolmaydi(self):
        from apps.orders.models import Zakaz
        from apps.tenants.filial_biriktirish import avtomatik_biriktir
        sevara = Xodim.objects.create(salon=self.salon, ism='Sevara', filial=self.f2)
        a = libos_yarat(self.salon, self.kat, 'A', ijara_narxi=1_000_000)
        z1 = zakaz_yaratish(salon=self.salon, xodim=self.malika, telefon='+998901', olib_ketish=date(2027, 5, 1),
                            qaytarish=date(2027, 5, 2), libos_idlari=[a.id])
        z2 = zakaz_yaratish(salon=self.salon, xodim=sevara, telefon='+998902', olib_ketish=date(2027, 6, 1),
                            qaytarish=date(2027, 6, 2), libos_idlari=[a.id])
        Zakaz.objects.filter(id__in=[z1.id, z2.id]).update(filial=None)
        avtomatik_biriktir(self.salon.id)
        self.assertEqual(set(Zakaz.objects.filter(id__in=[z1.id, z2.id]).values_list('filial_id', flat=True)), {None})
        # rahbar bittasini qo'lda Yunusobodga yozgan: libosni Chilonzorga biriktirishda ogohlantiriladi
        Zakaz.objects.filter(id=z2.id).update(filial=self.f2)
        tana = {'turi': 'libos', 'idlar': [a.id], 'filial': self.f1.id}
        j = self.r.post('/api/filiallar/biriktirilmagan/', tana, format='json')
        self.assertEqual((j.status_code, j.data['kod'], j.data['soni']), (409, 'kelgusi_zakaz', 1))
        a.refresh_from_db()
        self.assertIsNone(a.filial_id)
        self.assertEqual(self.r.post('/api/filiallar/biriktirilmagan/', {**tana, 'tasdiq': True}, format='json').status_code, 409)
        # Yunusobodga — o'sha zakaz filialiga — biriktiriladi
        j = self.r.post('/api/filiallar/biriktirilmagan/', {**tana, 'filial': self.f2.id}, format='json')
        self.assertEqual((j.status_code, j.data['biriktirildi']), (200, 1))


class IkkinchiFilialTests(TestCase):
    """Bitta filialli salonda filialsiz yozuvlar hammaniki; ikkinchi filial qo'shilganda ular birinchisiniki bo'ladi —
    aks holda birinchi filial sotuvchilari butun katalog va ishdagi zakazlarni ko'rmay qolardi."""
    def setUp(self):
        self.salon, self.malika, self.kat = salon_yarat()
        self.rahbar = Xodim.objects.create(salon=self.salon, ism='Rahbar', rol=Xodim.Rol.RAHBAR)
        self.f1 = Filial.objects.create(salon=self.salon, nomi='Chilonzor')
        self.malika.filial = self.f1
        self.malika.save()
        self.a = libos_yarat(self.salon, self.kat, 'A', ijara_narxi=1_000_000)
        self.z = zakaz_yaratish(salon=self.salon, xodim=self.rahbar, telefon='+998901', olib_ketish=date(2027, 5, 1),
                                qaytarish=date(2027, 5, 2), libos_idlari=[self.a.id])
        self.m = api(self.malika)

    def test_platforma_ikkinchi_filial_qoshganda(self):
        self.assertEqual((self.a.filial_id, self.z.filial_id), (None, None))
        r = platforma_mijozi().post(f'/api/platforma/salonlar/{self.salon.id}/filiallar/',
                                    {'nomi': 'Yunusobod', 'login': 'yunusobod', 'parol': 'filial-paroli'}, format='json')
        self.assertEqual(r.status_code, 201, r.content)
        self.a.refresh_from_db()
        self.z.refresh_from_db()
        self.assertEqual((self.a.filial_id, self.z.filial_id), (self.f1.id, self.f1.id))
        self.assertEqual({l['id'] for l in self.m.get('/api/liboslar/').json()}, {self.a.id})
        self.assertEqual(api(self.rahbar).get('/api/filiallar/biriktirilmagan/').data['liboslar'], [])

    def test_filialsiz_boshlagan_salon_sotuvchisi_ikkinchi_filialdan_keyin_ham_ishlaydi(self):
        # odatiy yo'l: salon filialsiz boshlaydi (sotuvchilar filialsiz), keyin 1-filial, keyin 2-filial. Bitta filialda
        # filialsiz sotuvchi o'sha joyda ishlaydi — ikkinchi filial qo'shilganda u ham birinchisiga biriktiriladi
        Filial.objects.filter(id=self.f1.id).delete()
        Xodim.objects.filter(id=self.malika.id).update(filial=None)
        p = platforma_mijozi()
        for nomi, login in (('Chilonzor', 'chilonzor'), ('Yunusobod', 'yunusobod')):
            r = p.post(f'/api/platforma/salonlar/{self.salon.id}/filiallar/',
                       {'nomi': nomi, 'login': login, 'parol': 'filial-paroli'}, format='json')
            self.assertEqual(r.status_code, 201, r.content)
        f1 = Filial.objects.get(salon=self.salon, nomi='Chilonzor')
        self.malika.refresh_from_db()
        self.rahbar.refresh_from_db()
        self.assertEqual((self.malika.filial_id, self.rahbar.filial_id), (f1.id, None))
        self.assertEqual({l['id'] for l in api(self.malika).get('/api/liboslar/').json()}, {self.a.id})
        self.assertEqual(list(api(self.rahbar).get('/api/filiallar/biriktirilmagan/').data.get('xodimlar', [])), [])

    def test_faol_filial_qolmasa_eslatma_yoq(self):
        from apps.tenants.filial_biriktirish import filialsiz_soni
        Filial.objects.filter(id=self.f1.id).update(faol=False)
        self.assertEqual(filialsiz_soni(self.salon), 0)
        self.assertFalse(api(self.rahbar).get('/api/filiallar/biriktirilmagan/').data['kerak'])

    def test_filial_qayta_yoqilganda(self):
        f2 = Filial.objects.create(salon=self.salon, nomi='Yunusobod', faol=False)
        j = api(self.rahbar).patch(f'/api/filiallar/{f2.id}/', {'faol': True}, format='json')
        self.assertEqual(j.status_code, 200, j.content)
        self.a.refresh_from_db()
        self.assertEqual(self.a.filial_id, self.f1.id)
        self.assertEqual({l['id'] for l in self.m.get('/api/liboslar/').json()}, {self.a.id})
