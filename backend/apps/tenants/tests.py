import io
import os
import shutil
import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from PIL import Image
from rest_framework.test import APIClient

from .models import Salon, Xodim


class KirishTests(TestCase):
    def setUp(self):
        self.salon = Salon.objects.create(nomi='EZAZ', login='ezaz', holat=Salon.Holat.FAOL)
        self.salon.set_parol('parol'); self.salon.save()
        self.xodim = Xodim.objects.create(salon=self.salon, ism='Malika')
        self.xodim.set_pin('1234'); self.xodim.save()
        self.client = APIClient()

    def qurilma_token(self):
        r = self.client.post('/api/auth/salon-login/', {'login': 'ezaz', 'parol': 'parol'}, format='json')
        self.assertEqual(r.status_code, 200)
        return r.json()['qurilma_token']

    def pin_login(self, token, pin):
        return self.client.post('/api/auth/pin-login/', {'xodim_id': self.xodim.id, 'pin': pin},
                                format='json', HTTP_X_DEVICE_TOKEN=token)

    def test_togri_kirish(self):
        token = self.qurilma_token()
        r = self.client.get('/api/auth/xodimlar/', HTTP_X_DEVICE_TOKEN=token)
        self.assertEqual([x['ism'] for x in r.json()], ['Malika'])
        r = self.pin_login(token, '1234')
        self.assertEqual(r.status_code, 200)
        me = self.client.get('/api/auth/me/', HTTP_AUTHORIZATION='Bearer ' + r.json()['token'])
        self.assertEqual(me.json()['ism'], 'Malika')

    def test_login_katta_harf_va_bosh_joy_bilan(self):
        """Loginlar faqat kichik harfda saqlanadi (`^[a-z0-9_-]+$`), lekin planshet/telefon klaviaturasi birinchi harfni
        o'zi katta qiladi va so'z oxiriga bo'sh joy qo'yadi: «Ezaz » — to'g'ri parol bilan ham «noto'g'ri» chiqardi."""
        r = self.client.post('/api/auth/salon-login/', {'login': ' Ezaz ', 'parol': 'parol'}, format='json')
        self.assertEqual(r.status_code, 200, r.content)

    def test_notogri_salon_paroli(self):
        r = self.client.post('/api/auth/salon-login/', {'login': 'ezaz', 'parol': 'x'}, format='json')
        self.assertEqual(r.status_code, 401)

    def test_pin_5_marta_xato_bloklaydi(self):
        token = self.qurilma_token()
        for _ in range(5):
            self.assertEqual(self.pin_login(token, '0000').status_code, 401)
        self.assertEqual(self.pin_login(token, '1234').status_code, 403)  # to'g'ri PIN ham o'tmaydi

    def test_tokensiz_kirish_yoq(self):
        self.assertEqual(self.client.get('/api/auth/me/').status_code, 401)

    def test_boshqa_salon_xodimi_pin_bilan_kira_olmaydi(self):
        boshqa = Salon.objects.create(nomi='B', login='b', holat=Salon.Holat.FAOL)
        boshqa.set_parol('p'); boshqa.save()
        token = self.client.post('/api/auth/salon-login/', {'login': 'b', 'parol': 'p'},
                                 format='json').json()['qurilma_token']
        self.assertEqual(self.pin_login(token, '1234').status_code, 404)


class CorsTests(TestCase):
    def test_qurilma_tokeni_sarlavhasiga_cors_ruxsat(self):
        """Brauzer preflight'da X-Device-Token ni ko'rmasa, xodimlar ro'yxatini bloklaydi."""
        r = APIClient().options('/api/auth/xodimlar/', HTTP_ORIGIN='http://localhost:5173',
                                HTTP_ACCESS_CONTROL_REQUEST_METHOD='GET',
                                HTTP_ACCESS_CONTROL_REQUEST_HEADERS='x-device-token')
        self.assertIn('x-device-token', r['Access-Control-Allow-Headers'])


class PinTekshirTests(TestCase):
    """FT-23.1: «Mijozga ko'rsatish» rejimidan chiqish PIN bilan."""

    def setUp(self):
        from .auth import make_staff_token
        self.salon = Salon.objects.create(nomi='EZAZ', login='ezaz', holat=Salon.Holat.FAOL)
        self.xodim = Xodim.objects.create(salon=self.salon, ism='Malika')
        self.xodim.set_pin('1234'); self.xodim.save()
        self.c = APIClient()
        self.c.credentials(HTTP_AUTHORIZATION='Bearer ' + make_staff_token(self.xodim))

    def test_togri_va_notogri_pin(self):
        self.assertEqual(self.c.post('/api/auth/pin-tekshir/', {'pin': '1234'}, format='json').status_code, 200)
        r = self.c.post('/api/auth/pin-tekshir/', {'pin': '0000'}, format='json')
        self.assertEqual(r.status_code, 400)  # 401 emas: sessiya tirik qoladi
        self.assertEqual(self.c.get('/api/auth/me/').status_code, 200)

    def test_5_xato_bloklaydi(self):
        for _ in range(5):
            self.c.post('/api/auth/pin-tekshir/', {'pin': '0000'}, format='json')
        self.assertEqual(self.c.post('/api/auth/pin-tekshir/', {'pin': '1234'}, format='json').status_code, 403)

    def test_tokensiz_rad(self):
        self.assertEqual(APIClient().post('/api/auth/pin-tekshir/', {'pin': '1234'}, format='json').status_code, 401)


class XodimTiliTests(TestCase):
    """Har bir xodim o'z ilova tilini tanlaydi (docs/TIL_TZ.md)."""

    def setUp(self):
        from .auth import make_staff_token
        self.salon = Salon.objects.create(nomi='EZAZ', login='ezaz', holat=Salon.Holat.FAOL)
        self.salon.set_parol('parol'); self.salon.save()
        self.xodim = Xodim.objects.create(salon=self.salon, ism='Malika')
        self.xodim.set_pin('1234'); self.xodim.save()
        self.c = APIClient()
        self.c.credentials(HTTP_AUTHORIZATION='Bearer ' + make_staff_token(self.xodim))

    def test_asl_til_bosh_va_tanlash(self):
        self.assertEqual(self.c.get('/api/auth/me/').json()['til'], '')  # bo'sh — qurilma tanlovi
        self.assertEqual(self.c.patch('/api/auth/me/', {'til': 'ru'}, format='json').status_code, 200)
        self.assertEqual(self.c.get('/api/auth/me/').json()['til'], 'ru')
        self.assertEqual(self.c.patch('/api/auth/me/', {'til': ''}, format='json').json(), {'til': ''})

    def test_notogri_til_rad(self):
        self.assertEqual(self.c.patch('/api/auth/me/', {'til': 'en'}, format='json').status_code, 400)
        self.assertEqual(Xodim.objects.get(id=self.xodim.id).til, '')

    def test_pin_kirish_javobida_til(self):
        Xodim.objects.filter(id=self.xodim.id).update(til='ru')
        c = APIClient()
        token = c.post('/api/auth/salon-login/', {'login': 'ezaz', 'parol': 'parol'}, format='json').json()['qurilma_token']
        r = c.post('/api/auth/pin-login/', {'xodim_id': self.xodim.id, 'pin': '1234'}, format='json',
                   HTTP_X_DEVICE_TOKEN=token)
        self.assertEqual(r.json()['xodim']['til'], 'ru')

    def test_faqat_korishda_ham_tanlanadi(self):
        Salon.objects.filter(id=self.salon.id).update(holat=Salon.Holat.FAQAT_KORISH)
        self.assertEqual(self.c.patch('/api/auth/me/', {'til': 'ru'}, format='json').status_code, 200)


MEDIA = tempfile.mkdtemp(prefix='weddy-test-avatar-')


@override_settings(MEDIA_ROOT=MEDIA)
class ProfilRasmTests(TestCase):
    """Profil rasmi: o'zi yuklaydi (kvadrat 256×256 WebP), kirish ekranidagi ro'yxatda va «men»da ko'rinadi, olib tashlanadi."""

    def setUp(self):
        from .auth import make_staff_token
        self.salon = Salon.objects.create(nomi='EZAZ', login='ezaz', holat=Salon.Holat.FAOL)
        self.salon.set_parol('parol'); self.salon.save()
        self.xodim = Xodim.objects.create(salon=self.salon, ism='Malika')
        self.c = APIClient()
        self.c.credentials(HTTP_AUTHORIZATION='Bearer ' + make_staff_token(self.xodim))

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA, ignore_errors=True)

    def rasm(self, olcham=(600, 900), turi='JPEG'):
        buf = io.BytesIO()
        Image.new('RGB', olcham, (180, 120, 90)).save(buf, turi)
        return SimpleUploadedFile(f'men.{turi.lower()}', buf.getvalue(), content_type=f'image/{turi.lower()}')

    def test_yuklash_korinish_va_olib_tashlash(self):
        r = self.c.post('/api/auth/me/rasm/', {'rasm': self.rasm()}, format='multipart')
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()['rasm'].endswith('.webp'))
        self.xodim.refresh_from_db()
        with Image.open(self.xodim.rasm.path) as img:
            self.assertEqual((img.size, img.format), ((256, 256), 'WEBP'))  # tik rasm ham kvadratga qirqiladi
        self.assertEqual(self.c.get('/api/auth/me/').json()['rasm'], r.json()['rasm'])
        token = APIClient().post('/api/auth/salon-login/', {'login': 'ezaz', 'parol': 'parol'}, format='json').json()['qurilma_token']
        royxat = APIClient().get('/api/auth/xodimlar/', HTTP_X_DEVICE_TOKEN=token).json()
        self.assertEqual(royxat[0]['rasm'], r.json()['rasm'])  # kirish ekranidagi kartochkada
        # almashtirilsa eski fayl o'chadi
        eski = self.xodim.rasm.path
        with self.captureOnCommitCallbacks(execute=True):
            self.c.post('/api/auth/me/rasm/', {'rasm': self.rasm((800, 800), 'PNG')}, format='multipart')
        self.assertFalse(os.path.exists(eski))
        self.assertEqual(self.c.delete('/api/auth/me/rasm/').json(), {'rasm': None})
        self.assertIsNone(self.c.get('/api/auth/me/').json()['rasm'])

    def test_rasm_emas_va_bosh_sorov(self):
        self.assertEqual(self.c.post('/api/auth/me/rasm/', {}, format='multipart').status_code, 400)
        r = self.c.post('/api/auth/me/rasm/', {'rasm': SimpleUploadedFile('x.jpg', b'rasm emas')}, format='multipart')
        self.assertEqual(r.status_code, 400)
        self.assertIn('rasm emas', r.json()['detail'])
