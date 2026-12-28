"""O'z brendi (premium): salon logosi, dastur ikonkasi va o'rnatiladigan dastur manifesti."""
import io
import shutil
import tempfile

from django.core.files.storage import default_storage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from PIL import Image, ImageDraw
from rest_framework.test import APIClient

from apps.bookings.tests import salon_yarat

from .auth import make_staff_token
from .models import Jurnal, Tarif, Xodim

MEDIA = tempfile.mkdtemp(prefix='weddy-test-brend-')


def logo_fayl(nom='logo.png'):
    img = Image.new('RGBA', (800, 400), (0, 0, 0, 0))
    ImageDraw.Draw(img).ellipse((200, 50, 600, 350), fill=(200, 150, 80, 255))
    buf = io.BytesIO()
    img.save(buf, 'PNG')
    return SimpleUploadedFile(nom, buf.getvalue(), content_type='image/png')


@override_settings(MEDIA_ROOT=MEDIA)
class BrendTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA, ignore_errors=True)

    def setUp(self):
        self.salon, self.malika, _ = salon_yarat('ezaz')
        self.rahbar = Xodim.objects.create(salon=self.salon, ism='Rahbar', rol=Xodim.Rol.RAHBAR)
        self.oddiy = Tarif.objects.create(nomi='Oddiy-test', oylik_narx=300_000)
        self.premium = Tarif.objects.create(nomi='Premium-test', oylik_narx=900_000, brending=True)

    def api(self, xodim):
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION='Bearer ' + make_staff_token(xodim))
        return c

    def tarif(self, t):
        self.salon.tarif = t
        self.salon.save(update_fields=['tarif'])

    def test_oddiy_tarifda_qulf(self):
        self.tarif(self.oddiy)
        c = self.api(self.rahbar)
        r = c.patch('/api/dastur-korinishi/', {'ilova_nomi': 'Ezaz'}, format='json')
        self.assertEqual((r.status_code, r.json()['kod']), (403, 'premium_kerak'))
        r = c.post('/api/dastur-korinishi/logo/', {'rasm': logo_fayl()}, format='multipart')
        self.assertEqual(r.status_code, 403)
        b = c.get('/api/dastur-korinishi/').json()
        self.assertFalse(b['premium'])
        self.assertEqual(b['nomi'], 'Libosa')
        self.assertIsNone(b['logo'])
        self.assertTrue(b['ikonka'].endswith('/ikonka/libosa-192.png'))

    def test_premium_logo_va_ikonkalar(self):
        self.tarif(self.premium)
        c = self.api(self.rahbar)
        b = c.post('/api/dastur-korinishi/logo/', {'rasm': logo_fayl()}, format='multipart').json()
        self.assertTrue(b['premium'])
        self.assertIsNotNone(b['logo'])
        self.salon.refresh_from_db()
        self.assertEqual(self.salon.brend_versiya, 1)
        for k in ('192', '512', 'maskable', 'apple'):
            self.assertTrue(default_storage.exists(f'brend/ikonka/{self.salon.ilova_kalit}/v1-{k}.png'), k)
        with default_storage.open(f'brend/ikonka/{self.salon.ilova_kalit}/v1-512.png') as f:
            self.assertEqual(Image.open(f).size, (512, 512))
        self.assertIn('/brend/ikonka/', b['ikonka'])
        self.assertTrue(Jurnal.objects.filter(harakat='salon_rekvizit_ozgardi').exists())

        # Nom va fon o'zgarsa — yangi versiya, eski fayllar o'chadi (on_commit)
        with self.captureOnCommitCallbacks(execute=True):
            b = c.patch('/api/dastur-korinishi/', {'ilova_nomi': '  Ezaz Lux ', 'ikonka_fon': 'tilla'},
                        format='json').json()
        self.assertEqual((b['nomi'], b['ikonka_fon']), ('Ezaz Lux', 'tilla'))
        self.salon.refresh_from_db()
        self.assertEqual(self.salon.brend_versiya, 2)
        self.assertFalse(default_storage.exists(f'brend/ikonka/{self.salon.ilova_kalit}/v1-192.png'))
        self.assertTrue(default_storage.exists(f'brend/ikonka/{self.salon.ilova_kalit}/v2-192.png'))

    def test_xodim_ozgartira_olmaydi_lekin_koradi(self):
        self.tarif(self.premium)
        c = self.api(self.malika)
        self.assertEqual(c.get('/api/dastur-korinishi/').status_code, 200)
        self.assertEqual(c.patch('/api/dastur-korinishi/', {'ilova_nomi': 'X'}, format='json').status_code, 403)

    def test_notogri_fon_va_rasm(self):
        self.tarif(self.premium)
        c = self.api(self.rahbar)
        self.assertEqual(c.patch('/api/dastur-korinishi/', {'ikonka_fon': 'qizil'}, format='json').status_code, 400)
        notogri = SimpleUploadedFile('a.png', b'rasm emas', content_type='image/png')
        self.assertEqual(c.post('/api/dastur-korinishi/logo/', {'rasm': notogri}, format='multipart').status_code, 400)
        self.assertEqual(c.post('/api/dastur-korinishi/logo/', {}, format='multipart').status_code, 400)

    def test_manifest(self):
        # Kalitsiz yoki noma'lum kalit — Libosa standarti
        for yol in ('/api/pwa/manifest/', '/api/pwa/manifest/00000000-0000-0000-0000-000000000000/'):
            r = APIClient().get(yol)
            self.assertEqual(r.status_code, 200)
            self.assertEqual(r['Content-Type'], 'application/manifest+json')
            m = r.json()
            self.assertEqual((m['name'], m['display'], m['start_url']), ('Libosa', 'standalone', '/#kirish'))
            self.assertEqual(m['icons'][0]['src'], '/ikonka/libosa-192.png')

        yol = f'/api/pwa/manifest/{self.salon.ilova_kalit}/'
        self.tarif(self.oddiy)
        oddiy = APIClient().get(yol).json()
        self.assertEqual(oddiy['name'], 'Libosa')
        self.tarif(self.premium)
        self.api(self.rahbar).post('/api/dastur-korinishi/logo/', {'rasm': logo_fayl()}, format='multipart')
        m = APIClient().get(yol).json()
        self.assertEqual(m['name'], 'EZAZ')
        self.assertIn(str(self.salon.ilova_kalit), m['id'])
        self.assertEqual(m['id'], oddiy['id'])      # tarif o'zgarsa ham o'sha dastur — brauzer uni yangilaydi
        self.assertEqual([i['purpose'] for i in m['icons']], ['any', 'any', 'maskable'])
        self.assertIn('/brend/ikonka/', m['icons'][0]['src'])

    def test_tarif_tushsa_brend_ochadi(self):
        self.tarif(self.premium)
        self.api(self.rahbar).post('/api/dastur-korinishi/logo/', {'rasm': logo_fayl()}, format='multipart')
        self.tarif(self.oddiy)
        b = self.api(self.rahbar).get('/api/dastur-korinishi/').json()
        self.assertFalse(b['premium'])
        self.assertIsNone(b['logo'])
        self.assertIsNotNone(b['yuklangan_logo'])          # saqlanadi — premiumga qaytsa yana chiqadi
        self.assertTrue(b['ikonka'].endswith('/ikonka/libosa-192.png'))

    def test_me_va_qurilma_brendi(self):
        self.tarif(self.premium)
        me = self.api(self.malika).get('/api/auth/me/').json()
        self.assertEqual(me['brend']['nomi'], 'EZAZ')
        self.assertTrue(me['brend']['manifest'].endswith(f'{self.salon.ilova_kalit}/'))
        token = APIClient().post('/api/auth/salon-login/', {'login': 'ezaz', 'parol': 'parol', 'qurilma_nomi': 'P'},
                                 format='json').json()['qurilma_token']
        r = APIClient().get('/api/auth/brend/', HTTP_X_DEVICE_TOKEN=token)
        self.assertEqual((r.status_code, r.json()['premium']), (200, True))
        self.assertEqual(APIClient().get('/api/auth/brend/').status_code, 401)

    def test_logo_ochirish(self):
        self.tarif(self.premium)
        c = self.api(self.rahbar)
        c.post('/api/dastur-korinishi/logo/', {'rasm': logo_fayl()}, format='multipart')
        b = c.delete('/api/dastur-korinishi/logo/').json()
        self.assertIsNone(b['logo'])
        self.assertTrue(b['ikonka'].endswith('/ikonka/libosa-192.png'))
        self.salon.refresh_from_db()
        self.assertFalse(self.salon.logo)

    def test_standart_rasm_va_fon(self):
        """Premium: standart libos rasmi va kirish foni yuklanadi (WebP, kichraytirilgan), brendda chiqadi, o'chiriladi."""
        c = self.api(self.rahbar)
        katta = lambda: logo_fayl('rasm.png')   # 800×400
        self.assertEqual(c.post('/api/dastur-korinishi/fon/', {'rasm': katta()}, format='multipart').status_code, 403)
        self.tarif(self.premium)
        for turi, kalit in (('standart-rasm', 'standart_rasm'), ('fon', 'fon')):
            r = c.post(f'/api/dastur-korinishi/{turi}/', {'rasm': katta()}, format='multipart')
            self.assertEqual(r.status_code, 200, r.content)
            self.assertTrue(r.json()[kalit].endswith('.webp'))
        self.salon.refresh_from_db()
        with self.salon.kirish_fon.open('rb') as f:
            self.assertEqual(Image.open(f).format, 'WEBP')
        b = self.api(self.malika).get('/api/auth/me/').json()['brend']
        self.assertTrue(b['standart_rasm'] and b['fon'])
        # sotuvchi o'zgartira olmaydi
        self.assertEqual(self.api(self.malika).delete('/api/dastur-korinishi/fon/').status_code, 403)
        # tarif tushsa — ko'rsatilmaydi, fayl qoladi
        self.tarif(self.oddiy)
        self.assertIsNone(c.get('/api/dastur-korinishi/').json()['fon'])
        self.tarif(self.premium)
        eski = self.salon.kirish_fon.name
        with self.captureOnCommitCallbacks(execute=True):
            b = c.delete('/api/dastur-korinishi/fon/').json()
        self.assertIsNone(b['fon'])
        self.assertIsNotNone(b['standart_rasm'])
        self.salon.refresh_from_db()
        self.assertFalse(self.salon.kirish_fon)
        self.assertFalse(default_storage.exists(eski))
        # rasm bo'lmagan fayl — 400
        yomon = SimpleUploadedFile('x.png', b'rasm emas', content_type='image/png')
        self.assertEqual(c.post('/api/dastur-korinishi/fon/', {'rasm': yomon}, format='multipart').status_code, 400)
        self.assertEqual(c.post('/api/dastur-korinishi/boshqa/', {'rasm': katta()}, format='multipart').status_code, 404)

    def test_platforma_tarifda_brending(self):
        from .auth import make_platform_token
        from .models import PlatformaAdmini
        admin = PlatformaAdmini.objects.create(login='ega')
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION='Bearer ' + make_platform_token(admin))
        r = c.post('/api/platforma/tariflar/', {'nomi': 'Lux-test', 'oylik_narx': 1_000_000, 'xodim_limit': 20, 'brending': True}, format='json')
        self.assertIn(r.status_code, (200, 201), r.content)
        t = Tarif.objects.get(nomi='Lux-test')
        self.assertTrue(t.brending)
        r = c.patch(f'/api/platforma/tariflar/{t.id}/', {'brending': False}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        t.refresh_from_db()
        self.assertFalse(t.brending)

    def test_brending_xabari_chiqqan_va_oquv_salonga_ketmaydi(self):
        # (630): platformadan chiqqan salon rahbariga «tarifingizga O'z brendi qo'shildi» ketardi
        from django.utils import timezone

        from apps.notify.models import Xabar

        from . import obuna
        boshqa, _, _ = salon_yarat('chiqqan')
        oquv, _, _ = salon_yarat('oquvchi')
        for i, s in enumerate((self.salon, boshqa, oquv)):
            Xodim.objects.filter(salon=s, rol=Xodim.Rol.RAHBAR).update(telegram_id=900_000 + i)
        Xodim.objects.create(salon=boshqa, ism='R2', rol=Xodim.Rol.RAHBAR, telegram_id=900_010)
        Xodim.objects.create(salon=oquv, ism='R3', rol=Xodim.Rol.RAHBAR, telegram_id=900_020)
        self.rahbar.telegram_id = 900_030
        self.rahbar.save(update_fields=['telegram_id'])
        for s in (self.salon, boshqa, oquv):
            s.tarif = self.oddiy
        boshqa.chiqish_sanasi = timezone.localdate()
        oquv.oquv = True
        for s in (self.salon, boshqa, oquv):
            s.save()
        self.oddiy.brending = True
        self.oddiy.save()
        with self.captureOnCommitCallbacks(execute=True):
            obuna.brending_ozgardi(self.oddiy)
        self.assertTrue(Xabar.objects.filter(xodim__salon=self.salon).exists())
        self.assertFalse(Xabar.objects.filter(xodim__salon__in=[boshqa, oquv]).exists())

    def test_rang_va_shrift(self):
        """(premium, 2026-12-11) brend rangi va sarlavha shrifti: tekshiriladi, ikonkaga tegmaydi, tarif tushsa ko'rinmaydi."""
        self.tarif(self.premium)
        c = self.api(self.rahbar)
        b = c.patch('/api/dastur-korinishi/', {'brend_rang': '#e9a6c0', 'brend_shrift': 'playfair'}, format='json').json()
        self.assertEqual((b['rang'], b['shrift'], b['brend_rang']), ('#E9A6C0', 'playfair', '#E9A6C0'))
        self.salon.refresh_from_db()
        self.assertEqual(self.salon.brend_versiya, 0)          # ikonka qayta yasalmadi — dasturga «yangilanish» chiqmaydi
        self.assertEqual(c.get('/api/auth/me/').json()['brend']['rang'], '#E9A6C0')
        for yomon in ({'brend_rang': 'red'}, {'brend_rang': '#12345'}, {'brend_rang': '#E9A6C0;x'}, {'brend_shrift': 'Arial'}):
            self.assertEqual(c.patch('/api/dastur-korinishi/', yomon, format='json').status_code, 400, yomon)
        self.assertEqual(self.api(self.malika).patch('/api/dastur-korinishi/', {'brend_rang': '#000000'}, format='json').status_code, 403)
        # standartga qaytarish
        b = c.patch('/api/dastur-korinishi/', {'brend_rang': '', 'brend_shrift': ''}, format='json').json()
        self.assertEqual((b['rang'], b['shrift']), (None, None))
        # tarif tushsa — saqlanadi, lekin ko'rsatilmaydi
        c.patch('/api/dastur-korinishi/', {'brend_rang': '#8EC5E8'}, format='json')
        self.tarif(self.oddiy)
        b = c.get('/api/dastur-korinishi/').json()
        self.assertEqual((b['rang'], b['brend_rang']), (None, '#8EC5E8'))
        self.assertEqual(c.patch('/api/dastur-korinishi/', {'brend_rang': '#000000'}, format='json').status_code, 403)
