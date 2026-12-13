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



ELON_MEDIA = __import__('tempfile').mkdtemp(prefix='elon-test-')


def _rasm_data_url(olcham=(2400, 1200)):
    import base64
    import io

    from PIL import Image
    buf = io.BytesIO()
    Image.new('RGB', olcham, (200, 120, 160)).save(buf, 'PNG')
    return 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode()


@override_settings(TELEGRAM_BOT_TOKEN='', TELEGRAM_BOT_NAME='', MEDIA_ROOT=ELON_MEDIA)
class ElonRasmTests(ElonTests):
    """Rasmli e'lon (egasi, 2026-12-11): rasm kichraytirilib JPEG saqlanadi, Telegram xabari rasm bilan ketadi."""

    def test_rasmli_elon(self):
        from unittest import mock

        from django.core.files.storage import default_storage
        from PIL import Image

        from apps.notify import services
        r = self.c.post('/api/platforma/elonlar/', {'matn': 'Yangi bo\'lim', 'rasm': _rasm_data_url()}, format='json')
        self.assertEqual(r.status_code, 201, r.data)
        e = PlatformaElon.objects.get()
        self.assertTrue(e.rasm.name.endswith('.jpg'))
        with default_storage.open(e.rasm.name) as f:
            self.assertEqual(Image.open(f).size, (1600, 800))  # uzun tomoni 1600 px gacha
        self.assertTrue(r.data['rasm'].endswith(e.rasm.name))
        self.assertEqual(self.qongiroq(self.rahbar)[0]['rasm'], e.rasm.url)
        xabar = Xabar.objects.get(tur='platforma_elon')
        self.assertEqual(xabar.rasm, e.rasm.name)
        # yuborishda rasm bilan ketadi, maxfiy rejim ham to'xtatmaydi (platforma yangiligi — salon siri emas)
        with mock.patch.object(services.telegram, 'rasm_yubor') as rasm_yubor, \
                mock.patch.object(services.telegram, 'xabar_yubor') as xabar_yubor, \
                mock.patch.object(services, 'bot_soz', return_value={'maxfiy': True}):
            services._yubor(xabar.id)
        rasm_yubor.assert_called_once()
        self.assertEqual(rasm_yubor.call_args.args[:2], (111, e.rasm.name))
        self.assertIn("Yangi bo'lim", rasm_yubor.call_args.args[2])
        xabar_yubor.assert_not_called()
        # olib tashlanganda fayl ham o'chadi
        yol = e.rasm.name
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(self.c.delete(f'/api/platforma/elonlar/{e.id}/').status_code, 204)
        self.assertFalse(default_storage.exists(yol))

    def test_rasmli_elon_xatolari(self):
        uzun = self.c.post('/api/platforma/elonlar/', {'matn': 'x' * 901, 'rasm': _rasm_data_url((10, 10))}, format='json')
        self.assertEqual(uzun.status_code, 409)
        self.assertIn('900', uzun.data['detail'])
        buzuq = self.c.post('/api/platforma/elonlar/', {'matn': 'Salom', 'rasm': 'data:image/png;base64,QUJD'}, format='json')
        self.assertEqual(buzuq.status_code, 409)
        notogri = self.c.post('/api/platforma/elonlar/', {'matn': 'Salom', 'rasm': 'salom'}, format='json')
        self.assertEqual(notogri.status_code, 409)
        self.assertFalse(PlatformaElon.objects.exists())

    def test_rasm_bir_marta_yuklanadi(self):
        """Birinchi chatga fayl yuklanadi, keyingilariga Telegram bergan `file_id` ketadi."""
        from unittest import mock

        from apps.notify import telegram
        self.c.post('/api/platforma/elonlar/', {'matn': 'Salom', 'rasm': _rasm_data_url((20, 20))}, format='json')
        yol = PlatformaElon.objects.get().rasm.name
        telegram._rasm_idlari.pop(yol, None)
        with mock.patch.object(telegram, 'fayl_yubor', return_value={'photo': [{'file_id': 'kichik'}, {'file_id': 'katta'}]}) as fy, \
                mock.patch.object(telegram, 'api') as api:
            telegram.rasm_yubor(1, yol, 'izoh')
            telegram.rasm_yubor(2, yol, 'izoh')
        fy.assert_called_once()
        self.assertEqual(fy.call_args.kwargs['metod'], 'sendPhoto')
        api.assert_called_once_with('sendPhoto', chat_id=2, photo='katta', caption='izoh')
