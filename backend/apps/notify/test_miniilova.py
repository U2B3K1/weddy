"""Telegram ichidagi ilova (apps/notify/miniilova.py): imzo tekshiruvi, holat, sozlama va to'lov amallari."""
import hashlib
import hmac
import json
import time
from unittest import mock
from urllib.parse import urlencode

from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from apps.bookings.tests import salon_yarat
from apps.tenants.models import Xodim, platforma_sozlama

from . import miniilova, telegram

TOKEN = '123:TEST'
RAHBAR, SOTUVCHI, BEGONA = 111, 222, 333


def imzola(uid, token=TOKEN, vaqt=None, **qoshimcha):
    """Telegram qanday imzolasa, shunday: data-check-string → HMAC (kalit = HMAC('WebAppData', token))."""
    juft = {'auth_date': str(int(vaqt or time.time())), 'query_id': 'AAHdF6IQAAAAAN0XohDhrOrc',
            'user': json.dumps({'id': uid, 'first_name': 'Ali', 'language_code': 'uz'}), **qoshimcha}
    tekst = '\n'.join(f'{k}={v}' for k, v in sorted(juft.items()))
    kalit = hmac.new(b'WebAppData', token.encode(), hashlib.sha256).digest()
    juft['hash'] = hmac.new(kalit, tekst.encode(), hashlib.sha256).hexdigest()
    return urlencode(juft)


@override_settings(TELEGRAM_BOT_TOKEN=TOKEN)
class MiniIlovaTests(TestCase):
    def setUp(self):
        self.salon, self.sotuvchi, _ = salon_yarat()
        Xodim.objects.filter(id=self.sotuvchi.id).update(telegram_id=SOTUVCHI)
        self.rahbar = Xodim.objects.create(salon=self.salon, ism='Rahbar', rol=Xodim.Rol.RAHBAR, telegram_id=RAHBAR)
        p = mock.patch.object(telegram, 'api')
        self.api = p.start()
        self.addCleanup(p.stop)
        self.c = APIClient()

    def kim(self, uid, **kw):
        self.c.credentials(HTTP_AUTHORIZATION='tma ' + imzola(uid, **kw))

    # ---------- imzo ----------

    def test_imzo_tekshiruvi(self):
        self.assertEqual(miniilova.initdata_tekshir(imzola(RAHBAR), TOKEN), RAHBAR)
        self.assertIsNone(miniilova.initdata_tekshir(imzola(RAHBAR, token='999:BOSHQA'), TOKEN))  # boshqa bot imzosi
        self.assertIsNone(miniilova.initdata_tekshir(imzola(RAHBAR, vaqt=time.time() - 2 * 86400), TOKEN))  # eskirgan
        soxta = imzola(RAHBAR).replace(f'%22id%22%3A+{RAHBAR}', f'%22id%22%3A+{SOTUVCHI}')  # id almashtirilgan
        self.assertNotEqual(soxta, imzola(RAHBAR))
        self.assertIsNone(miniilova.initdata_tekshir(soxta, TOKEN))
        for yomon in ('', 'hash=abc', 'hash=%C3%A9', 'a=1&&b', 'x' * 5000):
            self.assertIsNone(miniilova.initdata_tekshir(yomon, TOKEN))

    def test_imzosiz_yoki_soxta_sorov_rad_etiladi(self):
        self.assertEqual(self.c.get('/api/tg/').status_code, 401)
        self.c.credentials(HTTP_AUTHORIZATION='tma ' + imzola(RAHBAR, token='999:BOSHQA'))
        self.assertEqual(self.c.get('/api/tg/').status_code, 401)
        self.c.credentials(HTTP_AUTHORIZATION='Bearer ' + imzola(RAHBAR))  # xodim tokeni o'rnida ishlamaydi
        self.assertEqual(self.c.get('/api/tg/').status_code, 401)

    @override_settings(AKADEMIYA_HOSTLAR=['academy.testserver'], ALLOWED_HOSTS=['*'])
    def test_akademiya_manzilida_yopiq(self):
        self.kim(RAHBAR)
        self.assertEqual(self.c.get('/api/tg/', HTTP_HOST='academy.testserver').status_code, 404)

    # ---------- holat ----------

    def test_rahbar_uchala_bolimni_oladi(self):
        s = platforma_sozlama()
        s.tolov_malumoti = '8600 1234 5678 9012\nSanjar Xushboqov\nClick ham mumkin'
        s.save()
        self.kim(RAHBAR)
        r = self.c.get('/api/tg/')
        self.assertEqual(r.status_code, 200)
        (x,) = r.data['xodimlar']
        self.assertEqual((x['id'], x['salon'], r.data['ega']), (self.rahbar.id, self.salon.nomi, False))
        self.assertEqual(x['bugun']['t'], 0)
        self.assertEqual(x['sozlama']['x'], self.rahbar.id)
        self.assertEqual((x['tolov']['k'], x['tolov']['i'], x['tolov']['bor']), ('8600123456789012', 'Sanjar Xushboqov', True))
        self.assertIn('Click', x['tolov']['z'])

    def test_sotuvchiga_bugun_va_sozlamalar_begonaga_hech_narsa(self):
        self.kim(SOTUVCHI)
        (x,) = self.c.get('/api/tg/').data['xodimlar']
        self.assertEqual((x['bugun'], x['tolov']), (None, None))
        self.assertTrue(x['sozlama']['g'])
        self.kim(BEGONA)
        self.assertEqual(self.c.get('/api/tg/').data, {'til': 'uz', 'xodimlar': [], 'ega': False, 'platforma': None})
        s = platforma_sozlama()
        s.telegram_chat_id = BEGONA
        s.save()
        self.assertTrue(self.c.get('/api/tg/').data['ega'])

    def test_tolov_malumoti_kiritilmagan(self):
        self.kim(RAHBAR)
        (x,) = self.c.get('/api/tg/').data['xodimlar']
        self.assertEqual((x['tolov']['bor'], x['tolov']['k']), (False, ''))

    # ---------- sozlama ----------

    def test_sozlama_saqlanadi_va_tekshiriladi(self):
        self.kim(RAHBAR)
        r = self.c.post('/api/tg/sozlama/', {'xodim': self.rahbar.id, 'bolim': 'esl', 'qiymat': '10'}, format='json')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data['sozlama']['e'], 10)
        self.rahbar.refresh_from_db()
        self.assertEqual(self.rahbar.bot_sozlama['eslatma'], 10)
        r = self.c.post('/api/tg/sozlama/', {'xodim': self.rahbar.id, 'bolim': 'tinch', 'qiymat': '22-8'}, format='json')
        self.assertEqual(r.data['sozlama']['t'], [22, 8])
        r = self.c.post('/api/tg/sozlama/', {'xodim': self.rahbar.id, 'bolim': 'tur', 'qiymat': 'haftalik'}, format='json')
        self.assertIn("o'chirildi", r.data['javob'])
        for yomon in ({'bolim': 'esl', 'qiymat': '3'}, {'bolim': 'esl', 'qiymat': '10:1'}, {'bolim': 'bosh', 'qiymat': '1'},
                      {'bolim': 'maxfiy', 'qiymat': ''}):
            r = self.c.post('/api/tg/sozlama/', {'xodim': self.rahbar.id, **yomon}, format='json')
            self.assertEqual(r.status_code, 403, yomon)

    def test_boshqaning_sozlamasini_ozgartira_olmaydi(self):
        self.kim(SOTUVCHI)
        r = self.c.post('/api/tg/sozlama/', {'xodim': self.rahbar.id, 'bolim': 'esl', 'qiymat': '10'}, format='json')
        self.assertEqual(r.status_code, 403)
        self.rahbar.refresh_from_db()
        self.assertNotIn('eslatma', self.rahbar.bot_sozlama)

    # ---------- to'lov ----------

    def test_chek_tugmasi_botda_chek_sorovini_yuboradi(self):
        self.kim(RAHBAR)
        r = self.c.post('/api/tg/tolov/', {'xodim': self.rahbar.id, 'amal': 'chek'}, format='json')
        self.assertEqual(r.status_code, 200)
        metod, kw = self.api.call_args[0][0], self.api.call_args[1]
        self.assertEqual((metod, kw['chat_id']), ('sendMessage', RAHBAR))
        self.assertTrue(kw['reply_markup']['force_reply'])
        self.assertIn(self.salon.nomi, kw['text'])

    def test_cheksiz_yoq_faqat_chek(self):
        self.kim(RAHBAR)
        for amal in ('toladim', 'boshqa'):  # «To'ladim (cheksiz)» olib tashlangan
            self.assertEqual(self.c.post('/api/tg/tolov/', {'xodim': self.rahbar.id, 'amal': amal}, format='json').status_code, 403)
        self.kim(SOTUVCHI)
        for x in (self.sotuvchi.id, self.rahbar.id):
            self.assertEqual(self.c.post('/api/tg/tolov/', {'xodim': x, 'amal': 'chek'}, format='json').status_code, 403)

    def test_yordam_rejimi_chatda_ochiladi(self):
        from .models import YordamRejimi
        s = platforma_sozlama()
        s.telegram_chat_id = BEGONA
        s.save()
        self.kim(SOTUVCHI)
        r = self.c.post('/api/tg/yordam/', {'xodim': self.sotuvchi.id}, format='json')
        self.assertEqual(r.status_code, 200)
        self.assertEqual((self.api.call_args[0][0], self.api.call_args[1]['chat_id']), ('sendMessage', SOTUVCHI))
        self.assertIn("Qo'llab-quvvatlash", self.api.call_args[1]['text'])
        self.assertTrue(YordamRejimi.objects.filter(chat_id=SOTUVCHI).exists())
        self.assertEqual(self.c.post('/api/tg/yordam/', {'xodim': self.rahbar.id}, format='json').status_code, 403)  # boshqaniki
        self.kim(BEGONA)  # eganing o'zi — murojaatlar unga keladi
        self.assertEqual(self.c.post('/api/tg/yordam/', {}, format='json').status_code, 403)

    # ---------- menyu tugmasi ----------

    def test_menyu_tugmasi_manzili(self):
        with override_settings(CORS_ALLOWED_ORIGINS=['http://localhost:5173']):
            self.assertIsNone(miniilova.menyu_tugmasi())
        with override_settings(CORS_ALLOWED_ORIGINS=['https://academy.libosa.uz', 'https://libosa.uz']):
            self.assertEqual(miniilova.menyu_tugmasi(),
                             {'type': 'web_app', 'text': 'Libosa', 'web_app': {'url': 'https://libosa.uz/tg'}})

    # ---------- platforma egasi ----------

    def ega_qil(self, uid=BEGONA):
        s = platforma_sozlama()
        s.telegram_chat_id = uid
        s.save()
        self.kim(uid)

    def test_sotuvchiga_bugun_matni(self):
        self.kim(SOTUVCHI)
        (x,) = self.c.get('/api/tg/').data['xodimlar']
        self.assertIn(self.salon.nomi, x['kun'])
        self.kim(RAHBAR)
        self.assertIsNone(self.c.get('/api/tg/').data['xodimlar'][0]['kun'])

    def test_ega_platforma_holatini_oladi(self):
        self.kim(RAHBAR)
        self.assertIsNone(self.c.get('/api/tg/').data['platforma'])
        self.ega_qil()
        p = self.c.get('/api/tg/').data['platforma']
        (s,) = [v for v in p['salonlar'] if v['id'] == self.salon.id]
        self.assertEqual(s['nomi'], self.salon.nomi)
        self.assertEqual([t['oy'] for t in s['takliflar']], [1, 3, 6, 12])
        self.assertEqual(s['rahbarlar'], [{'ism': 'Rahbar', 'tg': True}])
        for k in ('toxtagan', 'holat', 'yaqin', 'tugagan', 'kutayotgan', 'arizalar', 'tolov_malumoti'):
            self.assertIn(k, p)

    def test_ega_tolov_kiritadi_ikki_marta_emas(self):
        self.ega_qil()
        s = next(v for v in self.c.get('/api/tg/').data['platforma']['salonlar'] if v['id'] == self.salon.id)
        sorov = {'amal': 'tolov', 'salon': self.salon.id, 'oylar': 3, 'kod': s['kod']}
        r = self.c.post('/api/tg/ega/', sorov, format='json')
        self.assertEqual(r.status_code, 200)
        self.assertIn('kiritildi', r.data['javob'])
        from apps.tenants.models import ObunaTolovi
        self.assertEqual(ObunaTolovi.objects.filter(salon=self.salon, holat=ObunaTolovi.Holat.QABUL).count(), 1)
        r = self.c.post('/api/tg/ega/', sorov, format='json')  # eski kod bilan qayta bosildi
        self.assertIn('eskirgan', r.data['javob'])
        self.assertEqual(ObunaTolovi.objects.filter(salon=self.salon, holat=ObunaTolovi.Holat.QABUL).count(), 1)

    def test_ega_tarifni_almashtiradi(self):
        from apps.tenants.models import Tarif
        premium = Tarif.objects.create(nomi='Premium-mini', oylik_narx=900_000, brending=True)
        self.ega_qil()
        p = self.c.get('/api/tg/').data['platforma']
        self.assertIn({'id': premium.id, 'nomi': 'Premium-mini', 'narx': 900_000, 'premium': True,
                       'xodim_limit': 10, 'filial_limit': 1, 'salonlar': 0}, p['tariflar'])
        self.assertIn('filiallar', next(v for v in p['salonlar'] if v['id'] == self.salon.id))
        r = self.c.post('/api/tg/ega/', {'amal': 'tarif', 'salon': self.salon.id, 'tarif': premium.id}, format='json')
        self.assertEqual(r.status_code, 200)
        self.assertIn('«Premium-mini»', r.data['javob'])
        s = next(v for v in r.data['platforma']['salonlar'] if v['id'] == self.salon.id)
        self.assertEqual((s['tarif_id'], s['premium']), (premium.id, True))
        r = self.c.post('/api/tg/ega/', {'amal': 'tarif', 'salon': self.salon.id, 'tarif': premium.id}, format='json')
        self.assertIn('allaqachon', r.data['javob'])
        self.assertEqual(self.c.post('/api/tg/ega/', {'amal': 'tarif', 'salon': 'x'}, format='json').status_code, 403)
        self.kim(RAHBAR)   # rahbar o'z tarifini o'zgartira olmaydi
        self.assertEqual(self.c.post('/api/tg/ega/', {'amal': 'tarif', 'salon': self.salon.id, 'tarif': premium.id},
                                     format='json').status_code, 403)

    def test_ega_tarif_yaratadi_va_tahrirlaydi(self):
        from apps.tenants.models import Tarif
        self.ega_qil()
        tana = {'amal': 'tarif_yarat', 'nomi': 'Premium-yangi', 'oylik_narx': 500_000, 'xodim_limit': 15,
                'filial_limit': 2, 'brending': True}
        r = self.c.post('/api/tg/ega/', tana, format='json')
        self.assertIn("«Premium-yangi» tarifi qo'shildi", r.data['javob'])
        t = Tarif.objects.get(nomi='Premium-yangi')
        self.assertEqual((t.oylik_narx, t.xodim_limit, t.filial_limit, t.brending), (500_000, 15, 2, True))
        self.assertIn('Premium-yangi', [v['nomi'] for v in r.data['platforma']['tariflar']])
        self.assertIn('Bunday tarif bor', self.c.post('/api/tg/ega/', tana, format='json').data['javob'])
        self.assertIn('Maydonlarni tekshiring',
                      self.c.post('/api/tg/ega/', {**tana, 'nomi': 'Boshqa', 'xodim_limit': 0}, format='json').data['javob'])
        r = self.c.post('/api/tg/ega/', {'amal': 'tarif_saqla', 'id': t.id, 'oylik_narx': 600_000, 'brending': False},
                        format='json')
        self.assertIn('saqlandi', r.data['javob'])
        t.refresh_from_db()
        self.assertEqual((t.oylik_narx, t.brending, t.nomi), (600_000, False, 'Premium-yangi'))
        self.assertEqual(self.c.post('/api/tg/ega/', {'amal': 'tarif_saqla', 'id': 'x'}, format='json').status_code, 403)
        self.kim(RAHBAR)
        self.assertEqual(self.c.post('/api/tg/ega/', tana, format='json').status_code, 403)

    def test_ega_elon_yuboradi_va_olib_tashlaydi(self):
        from apps.tenants.models import PlatformaElon
        self.ega_qil()
        r = self.c.post('/api/tg/ega/', {'amal': 'elon_yubor', 'matn': 'Yangilik bor', 'kimga': 'hamma', 'telegram': False},
                        format='json')
        self.assertIn("E'lon yuborildi", r.data['javob'])
        e = PlatformaElon.objects.get()
        self.assertEqual((e.kimga, e.telegram, e.kim), ('hamma', False, 'Mini App'))
        self.assertEqual(r.data['platforma']['elonlar'][0]['matn'], 'Yangilik bor')
        self.assertIn('Matnni tekshiring', self.c.post('/api/tg/ega/', {'amal': 'elon_yubor', 'matn': ''},
                                                     format='json').data['javob'])
        r = self.c.post('/api/tg/ega/', {'amal': 'elon_ochir', 'id': e.id}, format='json')
        self.assertIn('olib tashlandi', r.data['javob'])
        self.assertFalse(PlatformaElon.objects.exists())
        self.kim(RAHBAR)
        self.assertEqual(self.c.post('/api/tg/ega/', {'amal': 'elon_yubor', 'matn': 'x'}, format='json').status_code, 403)

    def test_ega_amallari_faqat_egaga(self):
        for uid in (RAHBAR, SOTUVCHI, BEGONA):
            self.kim(uid)
            r = self.c.post('/api/tg/ega/', {'amal': 'tolov_malumoti', 'matn': '8600 0000 0000 0000'}, format='json')
            self.assertEqual(r.status_code, 403)
        self.assertEqual(platforma_sozlama().tolov_malumoti, '')

    def test_ega_tolov_malumoti_va_arizalar(self):
        from apps.tenants.models import Ariza
        self.ega_qil()
        r = self.c.post('/api/tg/ega/', {'amal': 'tolov_malumoti', 'matn': '8600 1234 5678 9012\nAli Valiyev'}, format='json')
        self.assertEqual((r.data['javob'], r.data['platforma']['tolov_malumoti']), ('Saqlandi', '8600 1234 5678 9012\nAli Valiyev'))
        r = self.c.post('/api/tg/ega/', {'amal': 'tolov_malumoti', 'matn': ''}, format='json')
        self.assertEqual(platforma_sozlama().tolov_malumoti, '')
        a = Ariza.objects.create(ism='Dilnoza', telefon='+998901112233')
        p = self.c.get('/api/tg/').data['platforma']
        self.assertEqual([v['ism'] for v in p['arizalar']], ['Dilnoza'])
        r = self.c.post('/api/tg/ega/', {'amal': 'ariza_ok', 'gacha': a.id}, format='json')
        self.assertEqual(r.data['platforma']['arizalar'], [])
        for yomon in ({'amal': 'ariza_ok', 'gacha': 'x'}, {'amal': 'tolov', 'salon': 'a'}, {'amal': 'nimadir'}):
            self.assertEqual(self.c.post('/api/tg/ega/', yomon, format='json').status_code, 403)

    def test_egaga_kunlik_tekshirish_eslatmasi(self):
        from datetime import time as soat

        from apps.tenants import obuna

        from .bot_menyu import obuna_ogohlantirishi
        s = platforma_sozlama()
        s.telegram_chat_id = BEGONA
        s.save()
        with mock.patch('apps.notify.egaga.egaga_xabar', return_value=True) as e:
            obuna_ogohlantirishi(hozir=soat(10, 0))
            e.assert_not_called()  # kutayotgan to'lov ham, muddati yaqin salon ham yo'q
            obuna.tolov_sorovi(self.salon, self.rahbar)
            obuna_ogohlantirishi(hozir=soat(10, 0))
            matn = e.call_args[0][0]
            self.assertIn("tekshirilishi kerak: 1", matn)
            self.assertIn(self.salon.nomi, matn)
            e.reset_mock()
            obuna_ogohlantirishi(hozir=soat(11, 0))  # shu kuni ikkinchi marta yuborilmaydi
            e.assert_not_called()

    def test_kunlik_hisobotda_faqat_pul_olish_tugmasi(self):
        # egasi, 2026-11-29: «ilovada ochish kerak emas»; 2026-12-14: kassadagi yig'ilgan pulni olish tugmasi
        from datetime import time
        from .management.commands import kunlik_hisobot
        from .models import Xabar
        with override_settings(CORS_ALLOWED_ORIGINS=['https://libosa.uz']):
            self.assertEqual(kunlik_hisobot.kunlik_hisobotlarni_yoz(hozir=time(23, 0)), 1)
        x = Xabar.objects.get(tur='kunlik_hisobot')
        self.assertEqual([t['callback_data'] for q in x.tugmalar for t in q], [f'po:{self.salon.id}:k'])
        self.assertFalse(hasattr(kunlik_hisobot, 'ilova_tugmasi'))

    def test_pul_olish_hisobi_chatga_yuboriladi(self):
        self.kim(SOTUVCHI)
        self.assertEqual(self.c.post('/api/tg/pul/', {'xodim': self.sotuvchi.id}, format='json').status_code, 403)
        self.api.assert_not_called()
        self.kim(RAHBAR)
        self.assertEqual(self.c.post('/api/tg/pul/', {'xodim': self.rahbar.id}, format='json').status_code, 200)
        self.assertIn('smena ochilmagan', self.api.call_args[1]['text'])

    def test_kunlik_hisobot_oddiy_matn_bolib_ketadi(self):
        from . import services
        x = services.xabar_yoz(self.rahbar, 'kunlik_hisobot', 'Kunlik hisobot · bugun', darhol=False)
        services._yubor(x.id)
        self.assertEqual(self.api.call_args[0][0], 'sendMessage')
        x.refresh_from_db()
        self.assertEqual(x.holat, x.Holat.YUBORILDI)
