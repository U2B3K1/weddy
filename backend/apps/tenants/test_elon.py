"""Platforma egasining e'lonlari (apps/tenants/elon.py): qo'ng'iroqcha, Telegram navbati, olib tashlash, Mini App."""
from django.test import override_settings
from rest_framework.test import APIClient

from apps.bookings.tests import salon_yarat
from apps.notify.models import Xabar

from .auth import make_staff_token
from .models import PlatformaElon, Salon, Xodim
from .test_platforma import PlatformaBase


@override_settings(TELEGRAM_BOT_TOKEN='', TELEGRAM_BOT_NAME='')
class ElonTests(PlatformaBase):
    def setUp(self):
        super().setUp()
        self.salon, self.rahbar, _ = salon_yarat('elon1')
        self.rahbar.rol, self.rahbar.telegram_id = Xodim.Rol.RAHBAR, 111
        self.rahbar.save()
        self.sotuvchi = Xodim.objects.create(salon=self.salon, ism='Dilnoza', rol=Xodim.Rol.SOTUVCHI, telegram_id=222, til='ru')
        self.boshqa, self.boshqa_rahbar, _ = salon_yarat('elon2')
        self.boshqa_rahbar.rol = Xodim.Rol.RAHBAR  # Telegram ulamagan
        self.boshqa_rahbar.save()
        self.blok, self.blok_rahbar, _ = salon_yarat('elon3')
        self.blok.holat = Salon.Holat.BLOKLANGAN
        self.blok.save()
        self.blok_rahbar.rol, self.blok_rahbar.telegram_id = Xodim.Rol.RAHBAR, 333
        self.blok_rahbar.save()

    def qongiroq(self, xodim):
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION='Bearer ' + make_staff_token(xodim))
        return [x for x in c.get('/api/bildirishnomalar/').json()['xabarlar'] if x['tur'] == 'elon']

    def test_rahbarlarga_elon_qongiroqcha_va_telegram(self):
        r = self.c.post('/api/platforma/elonlar/', {'matn': 'Yangi: logo qo\'yish mumkin', 'kimga': 'rahbar'}, format='json')
        self.assertEqual(r.status_code, 201)
        self.assertEqual((r.data['oluvchilar'], r.data['telegram_soni']), (2, 1))  # bloklangan salon — yo'q
        xabar = Xabar.objects.get(tur='platforma_elon')
        self.assertEqual(xabar.xodim, self.rahbar)
        self.assertIn('📢 Libosa yangiligi', xabar.matn)
        self.assertIn("logo qo'yish", xabar.matn)
        self.assertEqual([x['matn'] for x in self.qongiroq(self.rahbar)], ["Yangi: logo qo'yish mumkin"])
        self.assertEqual(len(self.qongiroq(self.boshqa_rahbar)), 1)
        self.assertEqual(self.qongiroq(self.sotuvchi), [])  # faqat rahbarlarga
        # bloklangan salon xodimi ilovaga kira olmaydi — unga Telegram ham yozilmaydi
        self.assertFalse(Xabar.objects.filter(xodim=self.blok_rahbar).exists())

    def test_hamma_xodimga_bitta_salonga_ruscha(self):
        r = self.c.post('/api/platforma/elonlar/', {'matn': 'Salom', 'matn_ru': 'Привет', 'kimga': 'hamma',
                                                    'salon_id': self.salon.id, 'telegram': True}, format='json')
        self.assertEqual((r.data['oluvchilar'], r.data['telegram_soni']), (2, 2))
        self.assertEqual([x['matn'] for x in self.qongiroq(self.sotuvchi)], ['Привет'])
        self.assertIn('Новости Libosa', Xabar.objects.get(xodim=self.sotuvchi).matn)
        self.assertEqual(self.qongiroq(self.boshqa_rahbar), [])

    def test_telegramsiz_va_olib_tashlash(self):
        r = self.c.post('/api/platforma/elonlar/', {'matn': 'Faqat ilovada', 'telegram': False}, format='json')
        self.assertEqual(r.data['telegram_soni'], 0)
        self.assertFalse(Xabar.objects.filter(tur='platforma_elon').exists())
        r2 = self.c.post('/api/platforma/elonlar/', {'matn': 'Ikkinchi'}, format='json')
        self.assertEqual(Xabar.objects.filter(tur='platforma_elon', holat=Xabar.Holat.KUTILMOQDA).count(), 1)
        self.assertEqual(self.c.delete(f"/api/platforma/elonlar/{r2.data['id']}/").status_code, 204)
        self.assertFalse(Xabar.objects.filter(tur='platforma_elon').exists())  # ketmagan navbat ham o'chdi
        self.assertEqual([x['matn'] for x in self.qongiroq(self.rahbar)], ['Faqat ilovada'])
        self.assertEqual(self.c.delete(f"/api/platforma/elonlar/{r2.data['id']}/").status_code, 404)
        self.assertEqual(len(self.c.get('/api/platforma/elonlar/').json()), 1)

    def test_xato_holatlar(self):
        self.assertEqual(self.c.post('/api/platforma/elonlar/', {'matn': '   '}, format='json').status_code, 400)
        r = self.c.post('/api/platforma/elonlar/', {'matn': 'x', 'salon_id': self.blok.id}, format='json')
        self.assertEqual(r.status_code, 409)
        self.assertFalse(PlatformaElon.objects.exists())
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION='Bearer ' + make_staff_token(self.rahbar))
        self.assertIn(c.post('/api/platforma/elonlar/', {'matn': 'x'}, format='json').status_code, (401, 403))

    def test_eski_elon_korinmaydi(self):
        from datetime import timedelta

        from django.utils import timezone
        self.c.post('/api/platforma/elonlar/', {'matn': 'Eski'}, format='json')
        PlatformaElon.objects.update(yaratilgan=timezone.now() - timedelta(days=15))
        self.assertEqual(self.qongiroq(self.rahbar), [])

