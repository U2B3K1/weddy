"""Qo'llab-quvvatlash agenti (apps/notify/agent.py): faqat bazadagi javobni tanlaydi, tasdiq rejimi, bazaga qo'shish."""
import io
import json
import urllib.error
from datetime import timedelta
from unittest import mock

from django.test import override_settings
from django.utils import timezone

from apps.tenants.models import platforma_sozlama

from . import agent, telegram
from .models import AgentTaklif, BilimMaqola, Murojaat, YordamMavzu
from .test_bot_menyu import EGA_CHAT, RAHBAR_CHAT, SOTUVCHI_CHAT, Base
from .test_miniilova import imzola

KALIT = override_settings(OPENAI_API_KEY='sk-test-KALIT', OPENAI_MODEL='gpt-6-luna', DEEPSEEK_API_KEY='')
GURUH = -100777


def jav(matn, manbalar):
    """Model javobi (JSON matni): bilim bazasi asosidagi javob va foydalanilgan maqolalar."""
    return json.dumps({'javob': matn, 'manbalar': manbalar})


def openai_javobi(mazmun):
    """urlopen o'rnida: OpenAI Chat Completions javobi (`mazmun` — modelning matni)."""
    tana = json.dumps({'choices': [{'message': {'content': mazmun}}]}).encode()
    javob = mock.MagicMock()
    javob.__enter__.return_value.read.return_value = tana
    return javob


class AgentAsos(Base):
    def setUp(self):
        super().setUp()
        s = platforma_sozlama()
        s.telegram_chat_id, s.yordam_guruh_id, s.agent_yoqilgan, s.agent_avto = EGA_CHAT, GURUH, True, False
        s.save()
        self.pin = BilimMaqola.objects.create(savol='PIN kodni ko\'p marta xato kiritdim', javob='15 daqiqa kuting.', faol=True)
        self.tolov = BilimMaqola.objects.create(savol='Obunani qanday to\'layman?', javob='Chek yuboring.', faol=True)
        self.qoralama = BilimMaqola.objects.create(savol='Tekshirilmagan', javob='Yolg\'on', faol=False)
        self.raqam = iter(range(900, 999))
        self.api.side_effect = lambda metod, **kw: ({'message_id': next(self.raqam)} if metod in ('sendMessage', 'copyMessage')
                                                    else {'message_thread_id': 40} if metod == 'createForumTopic' else True)
        p = mock.patch('apps.notify.agent.urllib.request.urlopen')
        self.urlopen = p.start()
        self.addCleanup(p.stop)

    def chaqiruvlar(self, metod):
        return [c[1] for c in self.api.call_args_list if c[0][0] == metod]

    def murojaat(self, matn='PIN esimdan chiqdi, tel +998 90 123 45 67'):
        from .management.commands.telegram_bot import yangilanishni_ishla
        for t in ('/yordam', matn):
            self.mid = getattr(self, 'mid', 500) + 1
            yangilanishni_ishla({'message': {'message_id': self.mid, 'text': t, 'chat': {'id': SOTUVCHI_CHAT, 'type': 'private'},
                                             'from': {'id': SOTUVCHI_CHAT, 'first_name': 'Malika'}}})
        return Murojaat.objects.latest('id')

    def bos(self, kim, data, xabar=None):
        from .management.commands.telegram_bot import yangilanishni_ishla
        c = {'id': '1', 'from': {'id': kim}, 'data': data}
        if xabar:
            c['message'] = xabar
        return yangilanishni_ishla({'callback_query': c})


@KALIT
class AgentTests(AgentAsos):
    # ---------- tanlov: faqat bazadan ----------

    def test_yashirish(self):
        self.assertEqual(agent.yashir('Tel: +998 90 123-45-67, karta 8600 1234 5678 9012, a@b.uz, zakaz 125'),
                         'Tel: [raqam], karta [raqam], [email], zakaz 125')

    def test_faqat_faol_maqolaga_tayangan_javob_qabul_qilinadi(self):
        self.urlopen.return_value = openai_javobi(jav(' Rahbarga yozing. ', [self.pin.id, self.pin.id]))
        t = agent.tanla('PIN esimdan chiqdi')
        self.assertEqual((t.matn, t.manbalar), ('Rahbarga yozing.', [self.pin]))
        so_rov = json.loads(self.urlopen.call_args[0][0].data)
        self.assertEqual(so_rov['model'], 'gpt-6-luna')
        matn = so_rov['messages'][1]['content']
        self.assertIn(self.pin.savol, matn)
        self.assertIn(self.pin.javob, matn)  # model javobni maqola matnidan yozadi
        self.assertNotIn('Tekshirilmagan', matn)  # qoralama modelga ham bormaydi
        for mazmun in (jav('x', [self.qoralama.id]), jav('x', [self.pin.id, 99999]), jav(None, []), jav('x', []),
                       jav('  ', [self.pin.id]), jav('x' * 2000, [self.pin.id]), jav('x', [str(self.pin.id)]),
                       jav('x', [True]), 'Javob: 15 daqiqa', '[]'):
            self.urlopen.return_value = openai_javobi(mazmun)
            self.assertIsNone(agent.tanla('PIN'), mazmun)

    def test_xato_matnida_kalit_yoq(self):
        self.urlopen.side_effect = urllib.error.HTTPError(agent.URL, 401, 'x', {}, io.BytesIO(
            json.dumps({'error': {'message': 'Incorrect API key provided: sk-test-****ALIT.'}}).encode()))
        with self.assertRaises(agent.AgentXatosi) as x:
            agent.tanla('PIN')
        self.assertIn('401', str(x.exception))
        self.assertNotIn('sk-test-KALIT', str(x.exception))
        self.assertNotIn('sk-', str(x.exception))  # xizmat qaytargan kalit bo'lagi ham chiqmaydi
        self.urlopen.side_effect = TimeoutError()
        self.assertIn('❌ OpenAI xatosi', agent.sinov('PIN'))

    @override_settings(OPENAI_API_KEY='', DEEPSEEK_API_KEY='sk-ds-KALIT', DEEPSEEK_MODEL='deepseek-flash')
    def test_deepseek(self):
        self.urlopen.return_value = openai_javobi(jav('Rahbarga yozing.', [self.pin.id]))
        self.assertEqual(agent.tanla('PIN esimdan chiqdi').manbalar, [self.pin])
        req = self.urlopen.call_args[0][0]
        so_rov = json.loads(req.data)
        self.assertEqual(req.full_url, agent.DEEPSEEK_URL)
        self.assertEqual(req.get_header('Authorization'), 'Bearer sk-ds-KALIT')
        self.assertEqual(so_rov['model'], 'deepseek-flash')
        self.assertEqual(so_rov['response_format'], {'type': 'json_object'})
        self.assertEqual(so_rov['thinking'], {'type': 'disabled'})
        self.assertIn('JSON', so_rov['messages'][0]['content'])  # JSON rejimi sharti
        for mazmun in ('   ', jav('x', [True]), jav('x', [self.qoralama.id])):  # bo'sh javob ham — topilmadi
            self.urlopen.return_value = openai_javobi(mazmun)
            self.assertIsNone(agent.tanla('PIN'), mazmun)
        self.assertIn('DeepSeek', agent.holat_matni())

    # ---------- navbat va tasdiq ----------

    def test_taklif_tasdiq_bilan_yuboriladi_bir_marta(self):
        q = self.murojaat()
        t = AgentTaklif.objects.get(murojaat=q)
        self.assertNotIn('123 45 67', t.savol)  # telefon yashirilgan
        self.urlopen.assert_not_called()  # xabarni qabul qilish OpenAI ni kutmaydi
        self.urlopen.return_value = openai_javobi(jav('PIN ni rahbar tiklaydi, 15 daqiqa kuting.', [self.pin.id]))
        self.api.reset_mock()
        self.assertEqual(agent.navbatni_ishla(), 1)
        (taklif,) = self.chaqiruvlar('sendMessage')
        self.assertEqual((taklif['chat_id'], taklif['message_thread_id']), (GURUH, 40))
        self.assertIn('PIN ni rahbar tiklaydi, 15 daqiqa kuting.', taklif['text'])
        self.assertIn(f'#{self.pin.id}', taklif['text'])  # manba ko'rinadi
        self.assertEqual([b['callback_data'] for b in taklif['reply_markup']['inline_keyboard'][0]],
                         [f'ag:y:{t.id}', f'ag:t:{t.id}', f'ag:n:{t.id}'])
        self.api.reset_mock()
        self.assertIn('faqat platforma egasi', self.bos(SOTUVCHI_CHAT, f'ag:y:{t.id}'))  # begona bosa olmaydi
        self.assertEqual(self.chaqiruvlar('sendMessage'), [])
        xabar = {'message_id': 5, 'chat': {'id': GURUH}, 'text': taklif['text']}
        self.assertEqual(self.bos(EGA_CHAT, f'ag:y:{t.id}', xabar), '✅ Yuborildi')
        (javob,) = self.chaqiruvlar('sendMessage')
        self.assertEqual(javob['chat_id'], SOTUVCHI_CHAT)
        self.assertTrue(javob['text'].endswith('PIN ni rahbar tiklaydi, 15 daqiqa kuting.'))  # ega tasdiqlagan matn
        self.assertNotIn('Manba', javob['text'])
        self.assertEqual(javob['reply_parameters']['message_id'], q.foydalanuvchi_xabar_id)
        self.assertIn('✅ Yuborildi', self.chaqiruvlar('editMessageText')[0]['text'])
        self.api.reset_mock()
        self.assertIn('allaqachon', self.bos(EGA_CHAT, f'ag:y:{t.id}'))  # ikkinchi bosish — ikkinchi marta ketmaydi
        self.assertEqual(self.chaqiruvlar('sendMessage'), [])

    def test_salon_sozlamalari_va_suhbat_modelga_boradi(self):
        from apps.tenants.models import sozlama
        so = sozlama(self.salon)
        so.vaqtinchalik_bron_soat, so.kassa_rejimi, so.kechikish_jarimasi, so.kechikish_kunlik_summa = 12, 'kassir', True, 50_000
        so.save()
        self.murojaat('Salom')
        self.urlopen.return_value = openai_javobi(jav(None, []))
        agent.navbatni_ishla()
        birinchi = AgentTaklif.objects.get()
        AgentTaklif.objects.filter(id=birinchi.id).update(ega_javobi='Assalomu alaykum, tel 998901234567')
        self.murojaat('avanssiz bron qancha turadi?')
        self.urlopen.return_value = openai_javobi(jav('12 soat turadi.', [self.pin.id]))
        agent.navbatni_ishla()
        matn = json.loads(self.urlopen.call_args[0][0].data)['messages'][1]['content']
        for kerak in ('roli: sotuvchi', 'Alohida kassir', 'bron muddati: 12 soat', "kuniga 50 000 so'm",
                      "30 kun va undan ko'p — 100%; 7–29 kun — 50%; 7 kundan kam — 0%",
                      'Foydalanuvchi: Salom', "Qo'llab-quvvatlash: Assalomu alaykum, tel [raqam]", 'avanssiz bron qancha turadi?'):
            self.assertIn(kerak, matn)
        self.assertNotIn(self.salon.nomi, matn)  # salon nomi va ism yuborilmaydi
        self.assertNotIn('Malika', matn)
        self.assertLess(matn.index('Maqolalar:'), matn.index("Salon ma'lumoti"))  # o'zgarmas qism boshida (kesh)

    def test_bot_salon_bazasini_oqimaydi(self):
        # egasi, 2026-11-28: «bot salon ma'lumotini o'qiy olmasin, kerakli joyni o'qishni tushuntirib yuborsin»
        z = self.zakaz(fio='Dilnoza Karimova')
        self.murojaat(f'{z.raqam}-zakazni nega bera olmayapman?')
        self.urlopen.return_value = openai_javobi(json.dumps(
            {'javob': "Qoldiq 2 000 000 so'm to'lanmagan.", 'manbalar': [], 'malumot': True}))
        agent.navbatni_ishla()
        matn = json.loads(self.urlopen.call_args[0][0].data)['messages'][1]['content']
        for yoq in (f'Zakaz #{z.raqam}:', 'Libos A12', "to'langan:", 'ochiq smenada', 'Savol beruvchining hozirgi holati',
                    'jonli', 'Dilnoza', 'Karimova', '901234567', self.salon.nomi):
            self.assertNotIn(yoq, matn)  # zakaz, pul, kassa, mijoz — modelga umuman bormaydi
        self.assertIn("Salon ma'lumoti", matn)  # rol va salon qoidalari (bron muddati kabi) — qoladi
        self.assertIn("salon bazasini ko'rmaysiz", agent.KORSATMA)
        self.assertNotIn('malumot', agent.SXEMA['properties'])
        # model «ko'rgandek» manbasiz javob yozsa — rad: foydalanuvchiga ketmaydi
        self.assertEqual(AgentTaklif.objects.get().holat, AgentTaklif.Holat.TOPILMADI)
        self.assertFalse([kw for kw in self.chaqiruvlar('sendMessage') if kw['text'].startswith(agent.TAKLIF_SARLAVHASI)])
        import importlib.util
        self.assertIsNone(importlib.util.find_spec('apps.notify.agent_malumot'))  # salon bazasini o'qiydigan modul yo'q

    def test_akademiya_darsi_manba_va_havola(self):
        self.urlopen.return_value = openai_javobi(json.dumps(
            {'javob': 'Avval kunlarni tanlang.', 'manbalar': [], 'darslar': ['s1', 'S1', 'P2', 'K1'], 'malumot': False}))
        t = agent.tanla("Mijoz shanbaga libos so'rayapti, qanday tekshiraman?")
        self.assertEqual([d.kod for d in t.darslar], ['S1', 'P2'])  # takrorsiz, ko'pi bilan 2
        self.assertIn('Avval kunlarni tanlang.', t.matn)
        self.assertIn('🎓 Akademiyada', t.matn)
        self.assertIn('https://academy.libosa.uz/?dars=S1', t.matn)
        matn = json.loads(self.urlopen.call_args[0][0].data)['messages'][1]['content']
        self.assertIn("[S1] Libos bo'shmi?", matn)
        self.assertLess(matn.index('Akademiya darslari:'), matn.index('Foydalanuvchi savoli:'))
        self.assertIn('🎓 S1', agent.taklif_matni(t))
        self.urlopen.return_value = openai_javobi(json.dumps(
            {'javob': 'Taxmin.', 'manbalar': [], 'darslar': ['Z99'], 'malumot': False}))
        self.assertIsNone(agent.tanla('savol'))  # yo'q dars — ishonchsiz

    def test_maqolasiz_va_darssiz_javob_rad(self):
        self.urlopen.return_value = openai_javobi(json.dumps({'javob': "Qoldiq 2 mln so'm.", 'manbalar': [], 'malumot': True}))
        self.assertIsNone(agent.tanla('15-zakaz'))  # tayanchsiz javob — o'ylab topilgan bo'lishi mumkin

    def test_tahrir_nusxasi_ketmasa_taklif_joyida_qoladi(self):
        """«✏️ Tahrirlash»: nusxa matni Telegramga yetmasa taklif «tahrirda» qolib ketardi — nusxa yo'q, «Yuborish» esa
        endi «allaqachon ko'rib chiqilgan» derdi. Xato aytiladi va taklif qaytadan bosiladigan holatga qaytadi."""
        q = self.murojaat('PIN unutdim')
        self.urlopen.return_value = openai_javobi(jav('15 daqiqa kuting.', [self.pin.id]))
        agent.navbatni_ishla()
        t = AgentTaklif.objects.get(murojaat=q)
        asl = self.api.side_effect
        def yiqil(metod, **kw):
            if metod == 'sendMessage':
                raise telegram.TelegramXatosi('tarmoq')
            return asl(metod, **kw)
        self.api.side_effect = yiqil
        javob = self.bos(EGA_CHAT, f'ag:t:{t.id}', {'message_id': 5, 'chat': {'id': GURUH}, 'text': 'taklif'})
        self.assertIn('qayta bosing', javob)
        t.refresh_from_db()
        self.assertEqual(t.holat, AgentTaklif.Holat.TAKLIF)
        self.api.side_effect = asl
        self.assertEqual(self.bos(EGA_CHAT, f'ag:y:{t.id}'), '✅ Yuborildi')

    def test_tahrir_bazaga_ozi_qoshiladi(self):
        q = self.murojaat('PIN unutdim')
        self.urlopen.return_value = openai_javobi(jav('Rahbarga <yozing>.', [self.pin.id]))
        agent.navbatni_ishla()
        t = AgentTaklif.objects.get(murojaat=q)
        mavzu = YordamMavzu.objects.get(chat_id=SOTUVCHI_CHAT).mavzu_id
        self.api.reset_mock()
        self.assertIn('faqat platforma egasi', self.bos(SOTUVCHI_CHAT, f'ag:t:{t.id}'))
        xabar = {'message_id': 5, 'chat': {'id': GURUH}, 'text': 'taklif', 'message_thread_id': mavzu}
        self.assertEqual(self.bos(EGA_CHAT, f'ag:t:{t.id}', xabar), '✏️ Tahrirlanmoqda')
        (nusxa,) = [kw for kw in self.chaqiruvlar('sendMessage')]
        self.assertIn('<pre>Rahbarga &lt;yozing&gt;.</pre>', nusxa['text'])
        self.assertEqual((nusxa['chat_id'], nusxa['message_thread_id'], nusxa['parse_mode']), (GURUH, mavzu, 'HTML'))
        self.assertIn('allaqachon', self.bos(EGA_CHAT, f'ag:y:{t.id}'))  # tahrirdagi taklif endi «Yuborish» bilan ketmaydi
        from .management.commands.telegram_bot import yangilanishni_ishla
        self.api.reset_mock()
        yangilanishni_ishla({'message': {'message_id': 78, 'chat': {'id': GURUH, 'type': 'supergroup', 'is_forum': True},
                                         'from': {'id': EGA_CHAT}, 'text': 'PIN ni rahbaringiz Sozlama → Xodimlar da yangilaydi.',
                                         'message_thread_id': mavzu, 'is_topic_message': True}})
        m = BilimMaqola.objects.get(manba=BilimMaqola.Manba.EGA)
        self.assertEqual((m.savol, m.javob, m.faol), ('PIN unutdim', 'PIN ni rahbaringiz Sozlama → Xodimlar da yangilaydi.', True))
        t.refresh_from_db()
        self.assertEqual((t.holat, t.bazada), (AgentTaklif.Holat.YUBORILDI, True))
        guruhga = [kw['text'] for kw in self.chaqiruvlar('sendMessage') if kw['chat_id'] == GURUH]
        self.assertTrue(any("bazasiga qo'shildi" in x for x in guruhga))
        self.assertFalse(any("qo'shaymi" in x for x in guruhga))  # so'ralmaydi — o'zi qo'shildi
        self.assertTrue(self.chaqiruvlar('copyMessage') or [kw for kw in self.chaqiruvlar('sendMessage') if kw['chat_id'] == SOTUVCHI_CHAT])

    def test_topilmasa_jim_kerak_emas(self):
        self.murojaat('Salom')
        self.urlopen.return_value = openai_javobi(jav(None, []))
        self.api.reset_mock()
        agent.navbatni_ishla()
        self.assertEqual(self.chaqiruvlar('sendMessage'), [])
        self.assertEqual(AgentTaklif.objects.get().holat, AgentTaklif.Holat.TOPILMADI)
        q = self.murojaat('Obuna haqida')
        self.urlopen.return_value = openai_javobi(jav('Chek yuboring.', [self.tolov.id]))
        agent.navbatni_ishla()
        t = AgentTaklif.objects.get(murojaat=q)
        self.assertEqual(self.bos(EGA_CHAT, f'ag:n:{t.id}'), '❌ Yuborilmadi')
        self.assertEqual(AgentTaklif.objects.get(id=t.id).holat, AgentTaklif.Holat.RAD)

    def test_ochiq_yoki_kalitsiz_navbat_yoq(self):
        s = platforma_sozlama()
        s.agent_yoqilgan = False
        s.save()
        self.murojaat()
        self.assertFalse(AgentTaklif.objects.exists())
        s.agent_yoqilgan = True
        s.save()
        with override_settings(OPENAI_API_KEY=''):
            self.murojaat('yana')
        self.assertFalse(AgentTaklif.objects.exists())

    def test_ega_javobi_bazaga_qoshiladi(self):
        q = self.murojaat('Chek qayerga yuboriladi?')
        self.urlopen.return_value = openai_javobi(jav(None, []))
        agent.navbatni_ishla()
        mavzu = YordamMavzu.objects.get(chat_id=SOTUVCHI_CHAT).mavzu_id
        from .management.commands.telegram_bot import yangilanishni_ishla
        self.api.reset_mock()
        yangilanishni_ishla({'message': {'message_id': 77, 'chat': {'id': GURUH, 'type': 'supergroup', 'is_forum': True},
                                         'from': {'id': EGA_CHAT}, 'text': 'Botdagi «🧾 Chek yuborish» tugmasi bilan.',
                                         'message_thread_id': mavzu, 'is_topic_message': True}})
        taklif = [kw for kw in self.chaqiruvlar('sendMessage') if kw['chat_id'] == GURUH]
        self.assertIn('bilim bazasiga', taklif[-1]['text'])
        t = AgentTaklif.objects.get(murojaat=q)
        self.assertIn("qo'shildi", self.bos(EGA_CHAT, f'ag:b:{t.id}'))
        m = BilimMaqola.objects.get(manba=BilimMaqola.Manba.EGA)
        self.assertEqual((m.savol, m.javob, m.faol), ('Chek qayerga yuboriladi?', 'Botdagi «🧾 Chek yuborish» tugmasi bilan.', True))
        self.assertIn('allaqachon', self.bos(EGA_CHAT, f'ag:b:{t.id}'))
        self.assertEqual(BilimMaqola.objects.filter(manba=BilimMaqola.Manba.EGA).count(), 1)

    # ---------- ega buyruqlari va ilova ----------

    def test_ega_buyruqlari(self):
        self.urlopen.return_value = openai_javobi(jav('Rahbarga yozing.', [self.pin.id]))
        self.yoz(EGA_CHAT, '/agent_sinov PIN esimdan chiqdi')
        self.assertIn('✅ Javob taklifi:\n\nRahbarga yozing.', self.matnlar())
        self.yoz(EGA_CHAT, '/agent')
        self.assertIn('yoqilgan — tasdiq rejimi', self.matnlar())
        self.assertIn('faqat platforma egasiga', self.bos(SOTUVCHI_CHAT, 'e:ag_off'))  # egadan boshqa — rad
        self.assertTrue(platforma_sozlama().agent_yoqilgan)
        self.bos(EGA_CHAT, 'e:ag_off')
        self.assertFalse(platforma_sozlama().agent_yoqilgan)
        with override_settings(OPENAI_API_KEY=''):
            self.bos(EGA_CHAT, 'e:ag_on')
        self.assertFalse(platforma_sozlama().agent_yoqilgan)
        self.bos(EGA_CHAT, 'e:ag_on')
        self.assertTrue(platforma_sozlama().agent_yoqilgan)

    def test_ilovada_bilim_bazasi(self):
        from rest_framework.test import APIClient
        c = APIClient()
        with override_settings(TELEGRAM_BOT_TOKEN='123:TEST'):
            c.credentials(HTTP_AUTHORIZATION='tma ' + imzola(EGA_CHAT))
            p = c.get('/api/tg/').data['platforma']
            self.assertEqual(len(p['bilim']), 3)
            self.assertEqual((p['agent']['yoqilgan'], p['agent']['kalit'], p['agent']['avto']), (True, True, False))
            self.assertEqual(p['agent']['hafta'], {'javob': 0, 'otdi': 0, 'xato': 0, 'yoqdi': 0, 'yoqmadi': 0})
            self.assertEqual(p['javobsiz_savollar'], [])
            r = c.post('/api/tg/ega/', {'amal': 'bilim_saqla', 'savol': 'Yangi savol', 'javob': 'Yangi javob', 'faol': True}, format='json')
            self.assertEqual(r.data['javob'], 'Saqlandi')
            r = c.post('/api/tg/ega/', {'amal': 'bilim_saqla', 'id': self.qoralama.id, 'savol': 'Tekshirildi', 'javob': 'Rost', 'faol': True}, format='json')
            self.qoralama.refresh_from_db()
            self.assertEqual((self.qoralama.savol, self.qoralama.faol), ('Tekshirildi', True))
            self.assertEqual(c.post('/api/tg/ega/', {'amal': 'bilim_saqla', 'savol': '', 'javob': 'x'}, format='json').status_code, 403)
            BilimMaqola.objects.create(savol='Q1', javob='J1', manba=BilimMaqola.Manba.QORALAMA)
            qolda = BilimMaqola.objects.create(savol='Q2', javob='J2', manba=BilimMaqola.Manba.QOLDA)
            r = c.post('/api/tg/ega/', {'amal': 'bilim_qoralamalar'}, format='json')
            self.assertEqual(r.data['javob'], '1 ta qoralama yoqildi')
            self.assertTrue(BilimMaqola.objects.get(savol='Q1').faol)
            self.assertFalse(BilimMaqola.objects.get(id=qolda.id).faol)  # faqat dasturchi qoralamalari
            c.post('/api/tg/ega/', {'amal': 'bilim_ochir', 'id': self.qoralama.id}, format='json')
            self.assertFalse(BilimMaqola.objects.filter(id=self.qoralama.id).exists())
            c.credentials(HTTP_AUTHORIZATION='tma ' + imzola(SOTUVCHI_CHAT))
            self.assertEqual(c.post('/api/tg/ega/', {'amal': 'bilim_ochir', 'id': self.pin.id}, format='json').status_code, 403)

    def test_qoralama_yuklash(self):
        from django.core.management import call_command
        BilimMaqola.objects.all().delete()
        call_command('bilim_qoralama', stdout=io.StringIO())
        n = BilimMaqola.objects.count()
        self.assertGreater(n, 5)
        self.assertFalse(BilimMaqola.objects.filter(faol=True).exists())  # qoralama — o'chiq
        call_command('bilim_qoralama', stdout=io.StringIO())
        self.assertEqual(BilimMaqola.objects.count(), n)  # qayta ishlatilsa ikkilanmaydi

    def test_filial_maqolasi_yangilanadi(self):
        # 0025: yuklab qo'yilgan eski «qurilma filialiga yoziladi» javobi yangisiga almashadi; ega o'zgartirgani tegilmaydi
        from importlib import import_module
        from django.apps import apps as dj_apps
        m = import_module('apps.notify.migrations.0025_filial_maqolasi')
        eski = BilimMaqola.objects.create(savol=m.SAVOL, javob=m.ESKI, faol=True)
        ozgargan = BilimMaqola.objects.create(savol=m.SAVOL, javob='Egasining o\'z matni', faol=True)
        m.yangila(dj_apps, None)
        eski.refresh_from_db(); ozgargan.refresh_from_db()
        self.assertEqual(eski.javob, m.YANGI)
        self.assertNotIn('Qurilmalar va parol', eski.javob)
        self.assertEqual(ozgargan.javob, "Egasining o'z matni")
        import json
        from pathlib import Path
        qoralama = {q['savol']: q['javob'] for q in json.loads(
            (Path(m.__file__).resolve().parents[1] / 'bilim_qoralama.json').read_text(encoding='utf-8'))}
        keyingi = {s: eskilar for s, eskilar, _ in import_module('apps.notify.migrations.0026_maqolalar_moslandi').MAQOLALAR}
        for savol, eski_matn, yangi_matn in m.MAQOLALAR:  # yangi o'rnatishda ham shu matn; boshqa eskirgan maqolalar ham
            if savol in keyingi:  # keyin yana o'zgargan maqola: 0025 yozgan matnni 0026 almashtiradi
                self.assertIn(yangi_matn, keyingi[savol])
            else:
                self.assertEqual(qoralama[savol], yangi_matn)
            x = BilimMaqola.objects.create(savol=savol, javob=eski_matn, faol=True)
            m.yangila(dj_apps, None)
            x.refresh_from_db()
            self.assertEqual(x.javob, yangi_matn)
        self.assertNotIn("o'zi yopilmaydi", ' '.join(qoralama.values()))
        self.assertNotIn('oyni qayta ochadi', ' '.join(qoralama.values()))

    def test_eskirgan_maqolalar_yangilanadi(self):
        # 0026 (694–695): bazadagi eski matn (git tarixidagi har qaysi nusxa) qoralamadagi joriy matnga almashadi;
        # ega o'zgartirgani tegilmaydi. Yopilgan smenani «Tuzatish» va obunaning «7 kun» imtiyozi endi yo'q.
        from importlib import import_module
        from django.apps import apps as dj_apps
        import json
        from pathlib import Path
        m = import_module('apps.notify.migrations.0026_maqolalar_moslandi')
        qoralama = {q['savol']: q['javob'] for q in json.loads(
            (Path(m.__file__).resolve().parents[1] / 'bilim_qoralama.json').read_text(encoding='utf-8'))}
        for savol, eskilar, yangi in m.MAQOLALAR:
            self.assertEqual(qoralama[savol], yangi)
            self.assertTrue(eskilar)
            for eski in eskilar:
                x = BilimMaqola.objects.create(savol=savol, javob=eski, faol=True)
                ozi = BilimMaqola.objects.create(savol=savol, javob=eski + ' (egasi qo\'shgan)', faol=True)
                m.yangila(dj_apps, None)
                x.refresh_from_db(); ozi.refresh_from_db()
                self.assertEqual(x.javob, yangi)
                self.assertEqual(ozi.javob, eski + " (egasi qo'shgan)")
        matn = ' '.join(qoralama.values())
        self.assertNotIn('«Smenalar tarixi» → «Tuzatish»', matn)
        self.assertNotIn('7 kun', qoralama['Obuna tugasa nima bo\'ladi?'])
        self.assertNotIn('Texnik yordam', matn)


@KALIT
@override_settings(AGENT_OVOZ=True)
class AvtoRejimTests(AgentAsos):
    """Avtomatik rejim: bot o'zi javob beradi; topmasa «mutaxassisga yo'naltirdim» (chatga 30 daqiqada bir marta)."""
    def setUp(self):
        super().setUp()
        platforma_sozlama().__class__.objects.filter(id=1).update(agent_avto=True)

    def foyd(self, metod='editMessageText'):
        return [kw for kw in self.chaqiruvlar(metod) if kw['chat_id'] == SOTUVCHI_CHAT]

    def javob_berilgan(self):
        q = self.murojaat('PIN esimdan chiqdi')
        t = AgentTaklif.objects.get(murojaat=q)
        self.assertEqual(self.foyd('sendMessage'), [])  # «tayyorlanmoqda» xabari yo'q — faqat «yozmoqda…»
        self.assertEqual(self.foyd('sendChatAction')[-1]['action'], 'typing')
        self.assertNotIn('yuborildi', ' '.join(m for chat, m, _, _ in self.yuborilgan if chat == SOTUVCHI_CHAT))
        self.urlopen.return_value = openai_javobi(jav('15 daqiqa kuting yoki rahbarga yozing.', [self.pin.id]))
        self.api.reset_mock()
        agent.navbatni_ishla()
        t.refresh_from_db()
        self.assertEqual((t.holat, t.javob, t.maqola), (AgentTaklif.Holat.YUBORILDI, '15 daqiqa kuting yoki rahbarga yozing.', self.pin))
        (javob,) = self.foyd('sendMessage')
        self.assertEqual(javob['reply_parameters']['message_id'], q.foydalanuvchi_xabar_id)
        self.assertIn('15 daqiqa kuting', javob['text'])
        self.assertEqual([b['callback_data'] for b in javob['reply_markup']['inline_keyboard'][0]], [f'ag:h:{t.id}', f'ag:x:{t.id}'])
        (egaga,) = [kw for kw in self.chaqiruvlar('sendMessage') if kw['chat_id'] == GURUH]
        self.assertTrue(egaga['text'].startswith(agent.AVTO_SARLAVHA))
        q.refresh_from_db()
        self.assertIsNotNone(q.javob_berildi)
        return t, q

    def test_javob_tayyorlanmoqda_xabari_orniga_yoziladi(self):
        self.javob_berilgan()

    def test_baho(self):
        t, q = self.javob_berilgan()
        xabar = {'message_id': 1234, 'chat': {'id': SOTUVCHI_CHAT}, 'text': f'Javob\n\n{agent.BAHO_SAVOLI}'}
        self.assertIn('tegishli emas', self.bos(RAHBAR_CHAT, f'ag:x:{t.id}', xabar))
        self.api.reset_mock()
        self.assertEqual(self.bos(SOTUVCHI_CHAT, f'ag:x:{t.id}', xabar), agent.YONALTIRILDI_QISQA)
        (tahrir,) = self.foyd()
        self.assertEqual(tahrir['text'], f'Javob\n\n{agent.YONALTIRILDI_QISQA}')
        self.assertIn('qoniqmadi', [kw for kw in self.chaqiruvlar('sendMessage') if kw['chat_id'] == GURUH][0]['text'])
        q.refresh_from_db()
        self.assertIsNone(q.javob_berildi)  # yana «javobsiz» — egaga eslatmaga tushadi
        self.assertIn('allaqachon', self.bos(SOTUVCHI_CHAT, f'ag:h:{t.id}', xabar))
        self.assertEqual(AgentTaklif.objects.get(id=t.id).baho, 'yoq')
        self.assertIn('👎 1', agent.holat_matni())

    def test_topilmasa_yonaltiradi_toliq_gap_bir_marta(self):
        self.murojaat('Savolim bor')
        self.murojaat('Yana bir savol')
        self.urlopen.return_value = openai_javobi(jav(None, []))
        self.api.reset_mock()
        agent.navbatni_ishla()
        self.assertEqual([kw['text'] for kw in self.foyd('sendMessage')], [agent.YONALTIRDIM])  # ikki xabar — bir marta
        self.assertEqual(set(AgentTaklif.objects.values_list('holat', flat=True)), {AgentTaklif.Holat.TOPILMADI})
        self.assertIn("mutaxassisga o'tdi: 2", agent.holat_matni())
        # ikkinchisiga: foydalanuvchiga xabar o'rniga 👀
        birinchi, ikkinchi = [t.murojaat for t in AgentTaklif.objects.order_by('id')]
        belgilar = {(kw['chat_id'], kw['message_id'], kw['reaction'][0]['emoji']) for kw in self.chaqiruvlar('setMessageReaction')}
        self.assertEqual(belgilar, {(SOTUVCHI_CHAT, ikkinchi.foydalanuvchi_xabar_id, '👀')})
        # egasi, 2026-11-29: «javobim kerak xabarga meni atmetka qilsin» — egaga har javobsiz savolda belgili xabar,
        # aynan o'sha savolning nusxasiga javob (reply) bo'lib boradi
        egaga = [kw for kw in self.chaqiruvlar('sendMessage') if kw['chat_id'] == GURUH]
        self.assertEqual([kw['reply_parameters']['message_id'] for kw in egaga], [birinchi.ega_xabar_id, ikkinchi.ega_xabar_id])
        self.assertEqual([self.belgi(kw) for kw in egaga], [('Javobingiz kerak', 'text_mention', EGA_CHAT)] * 2)
        self.assertTrue(egaga[1]['text'].startswith('🤖 Bu savolga ham bot javob topa olmadi.'))

    def belgi(self, kw, kalit='entities'):
        """Xabardagi ega belgisi: (belgilangan so'z, foydalanuvchi id) yoki None. O'rin — Telegramdagi kabi UTF-16 da."""
        if not kw.get(kalit):
            return None
        (e,) = kw[kalit]
        matn = kw['text' if kalit == 'entities' else 'caption'].encode('utf-16-le')
        return matn[e['offset'] * 2:(e['offset'] + e['length']) * 2].decode('utf-16-le'), e['type'], e['user']['id']

    def test_erkin_matn_savol_bolib_yordamchiga_boradi(self):
        # egasi, 2026-11-28: «qidiruv kerak emas, bot salon ma'lumotini o'qimaydi. Nimani qayerdan topishni tushuntiradi»
        from . import bot_menyu
        from .models import YordamRejimi
        z = self.zakaz(fio='Dilnoza Karimova')
        self.assertFalse(YordamRejimi.objects.exists())
        self.urlopen.return_value = self.model(javob='15 daqiqa kuting.', manbalar=[self.pin.id])
        self.yubor(text='PIN esimdan chiqdi')  # /yordam bosilmagan — baribir savol
        agent.navbatni_ishla()
        self.assertIn('15 daqiqa kuting', self.foyd('sendMessage')[-1]['text'])
        self.assertTrue(YordamRejimi.objects.filter(chat_id=SOTUVCHI_CHAT).exists())
        self.assertNotIn('Savolingizni yozing', self.matnlar())  # kirish matni yuborilmaydi — darrov javob
        # egasi, 2026-11-29: «yuboraversin juda qimmatli malumot bo'lmaydi» — raqam yoki telefonning o'zi ham agentga boradi
        soni = Murojaat.objects.count()
        for q in (str(z.raqam) * 2, '901234567', 'Dilnoza +998901234567'):
            self.yuborilgan.clear()
            self.yubor(text=q)
            self.assertNotIn('qidirmayman', self.matnlar(), q)
            self.assertNotIn('Karimova', self.matnlar(), q)
        self.assertEqual(Murojaat.objects.count(), soni + 3)
        self.assertNotIn('998901234567', AgentTaklif.objects.order_by('-id').first().savol)  # AI ga telefon yashirilgan holda
        soni += 3
        self.urlopen.return_value = self.model(tushunarsiz=True, suhbat='Nimani nazarda tutdingiz?')
        agent.navbatni_ishla(soni=5)
        # jimlikdan keyin ham yozgani — savol (rejim o'zi davom etadi)
        YordamRejimi.objects.update(tugaydi=timezone.now() - timedelta(minutes=1))
        self.yuborilgan.clear()
        self.yubor(text='Kassa yopilmayapti')
        self.assertNotIn('yuborilmadi', self.matnlar())
        self.assertEqual(Murojaat.objects.count(), soni + 1)
        self.assertIn('shu yerga yozing', bot_menyu.start_matni(SOTUVCHI_CHAT))

    def test_egaga_tegishli_savolda_ega_belgilanadi(self):
        from . import yordam
        EGA = ('Javobingiz kerak', 'text_mention', EGA_CHAT)
        # 1) bot o'zi javob berdi — guruhda belgi yo'q (murojaat nusxasida ham, «Bot o'zi javob berdi» da ham)
        self.murojaat('PIN esimdan chiqdi 😀')
        self.urlopen.return_value = self.model(javob='15 daqiqa kuting.', manbalar=[self.pin.id])
        agent.navbatni_ishla()
        guruhga = [kw for kw in self.chaqiruvlar('sendMessage') if kw['chat_id'] == GURUH]
        self.assertEqual(len(guruhga), 3)  # yangi mavzuning kirish xabari, murojaat nusxasi, «Bot o'zi javob berdi»
        self.assertEqual([self.belgi(kw) for kw in guruhga], [None, None, None])
        self.assertEqual(guruhga[1]['text'], 'PIN esimdan chiqdi 😀')  # mavzu ichida — sarlavhasiz va tugmasiz
        self.assertNotIn('reply_markup', guruhga[1])
        # 2) bot javob topa olmadi — «javobingizni yozing» xabarida ega belgilanadi (emoji bo'lsa ham o'rni to'g'ri)
        self.api.reset_mock()
        self.murojaat('Instagramga ulasa bo\'ladimi 😀')
        self.urlopen.return_value = self.model(xulosa='Instagram 😀 integratsiyasi so\'ralmoqda')
        agent.navbatni_ishla()
        nusxa, otdi = [kw for kw in self.chaqiruvlar('sendMessage') if kw['chat_id'] == GURUH]
        self.assertIsNone(self.belgi(nusxa))  # nusxa tushganda bot hali javob qidirayotgan edi
        self.assertEqual(self.belgi(otdi), EGA)
        self.assertTrue(otdi['text'].startswith('🤖 Bot javob topa olmadi'))
        self.assertTrue(otdi['text'].endswith('🔔 Javobingiz kerak'))
        self.assertNotIn('Platforma egasi', otdi['text'])
        # 3) 👎 — ega belgilanadi
        t = AgentTaklif.objects.filter(holat=AgentTaklif.Holat.YUBORILDI).first()
        self.api.reset_mock()
        self.bos(SOTUVCHI_CHAT, f'ag:x:{t.id}', {'message_id': 1, 'chat': {'id': SOTUVCHI_CHAT}, 'text': 'Javob'})
        (qoniqmadi,) = [kw for kw in self.chaqiruvlar('sendMessage') if kw['chat_id'] == GURUH]
        self.assertEqual(self.belgi(qoniqmadi), EGA)
        # 4) bot ko'rmaydigan xabar (agent o'chiq) — murojaat nusxasining o'zida; rasmda — izohida
        platforma_sozlama().__class__.objects.filter(id=1).update(agent_yoqilgan=False)
        self.api.reset_mock()
        self.murojaat('Yordam kerak')
        (nusxa,) = [kw for kw in self.chaqiruvlar('sendMessage') if kw['chat_id'] == GURUH]
        self.assertEqual(self.belgi(nusxa), EGA)
        self.assertTrue(nusxa['text'].startswith('Yordam kerak\n\n🔔'))  # mavzuda sarlavha yo'q: matn va ega belgisi
        self.yubor(photo=[{'file_id': 'R', 'file_size': 10}], caption='Mana 😀')
        self.assertEqual(self.belgi(self.chaqiruvlar('copyMessage')[-1], 'caption_entities'), EGA)
        # 5) Telegram belgini rad etsa — xabar belgisiz baribir yetadi
        self.api.reset_mock()
        asl = self.api.side_effect

        def rad(metod, **kw):
            if kw.get('entities'):
                raise telegram.TelegramXatosi('Bad Request: user not found')
            return asl(metod, **kw)
        self.api.side_effect = rad
        self.murojaat('Yana yordam kerak')
        (nusxa,) = [kw for kw in self.chaqiruvlar('sendMessage') if kw['chat_id'] == GURUH and not kw.get('entities')]
        self.assertIn('Yana yordam kerak', nusxa['text'])
        self.assertNotIn('🔔', nusxa['text'])
        self.assertTrue(Murojaat.objects.filter(ega_xabar_id__isnull=False).count() >= 4)
        # 6) guruh ulanmagan (shaxsiy chat) — belgi yo'q: xabar baribir egaga keladi
        self.api.side_effect = asl
        platforma_sozlama().__class__.objects.filter(id=1).update(yordam_guruh_id=None)
        self.api.reset_mock()
        self.murojaat('Shaxsiy chatga')
        (nusxa,) = [kw for kw in self.chaqiruvlar('sendMessage') if kw['chat_id'] == EGA_CHAT]
        self.assertIsNone(self.belgi(nusxa))
        self.assertNotIn('🔔', nusxa['text'])

    def test_manosiz_xabarga_aniqlashtirish(self):
        q = self.murojaat('Bum bay bum digi bay bay')
        (nusxa,) = [kw for kw in self.chaqiruvlar('sendMessage') if kw['chat_id'] == GURUH and 'Bum bay' in kw['text']]
        self.assertTrue(nusxa['disable_notification'])  # bot o'zi ko'radigan xabar egaga ovozsiz tushadi
        self.urlopen.return_value = openai_javobi(json.dumps(
            {'javob': None, 'manbalar': [], 'darslar': [], 'malumot': False, 'tushunarsiz': True}))
        self.api.reset_mock()
        agent.navbatni_ishla()
        self.assertEqual([kw['text'] for kw in self.foyd('sendMessage')], [agent.ANIQLASHTIR])
        self.assertFalse([kw for kw in self.chaqiruvlar('sendMessage') if kw['chat_id'] == GURUH])  # egaga «javob bering» yo'q
        # egasi, 2026-11-29: aniqlik so'ralgan ma'nosiz xabar egada ham turmaydi — nusxasi o'chiriladi
        self.assertEqual([(kw['chat_id'], kw['message_ids']) for kw in self.chaqiruvlar('deleteMessages')],
                         [(GURUH, [q.ega_xabar_id])])
        self.assertEqual(AgentTaklif.objects.get().holat, AgentTaklif.Holat.RAD)
        q.refresh_from_db()
        self.assertIsNotNone(q.javob_berildi)
        self.assertIn("mutaxassisga o'tdi: 0", agent.holat_matni())

    def model(self, **kw):
        """Model javobi: to'liq sxema, berilgan maydonlar bilan."""
        return openai_javobi(json.dumps({'javob': None, 'manbalar': [], 'darslar': [], 'malumot': False, 'tushunarsiz': False,
                                         'mavzudan_tashqari': False, 'aniqlashtirish': False, 'shoshilinch': False,
                                         'xulosa': '', **kw}))

    def test_agent_tekshiruv_buyrugi(self):
        """Serverda haqiqiy AI bilan ishlatiladigan tekshiruv: natijani to'g'ri baholaydi, hech kimga yozmaydi, bazaga tegmaydi."""
        from django.core.management import call_command

        def yurit(guruh):
            chiqish = io.StringIO()
            call_command('agent_tekshiruv', guruh=guruh, stdout=chiqish)
            return chiqish.getvalue()

        self.api.reset_mock()
        # salom, rahmat, raqam — endi ham AI orqali: model o'z gapini yozsa ✅, yozmasa (tayyor matn ketsa) ❌
        self.urlopen.return_value = self.model(tushunarsiz=True, suhbat='Va alaykum assalom! Qanday yordam kerak?')
        matn = yurit('suhbat')
        self.assertIn('✅ 7', matn)  # «Здравствуйте» ga o'zbekcha gap — xato deb ko'rsatiladi
        self.assertIn('❌ 1', matn)
        self.assertIn('Va alaykum assalom', matn)  # modelning gapi chiqadi — o'qib ko'rish uchun
        self.urlopen.return_value = self.model(tushunarsiz=True)
        self.assertIn('❌ 6', yurit('suhbat'))
        self.assertIn("model o'z gapini yozmadi", yurit('suhbat'))
        self.urlopen.return_value = self.model(javob='Men botman, zakaz ochmayman — savolingizni yozib yuboring.', manbalar=[self.pin.id])
        self.assertIn('❌ 1', yurit('bot'))  # ruscha savolga o'zbekcha javob
        self.urlopen.return_value = self.model(mavzudan_tashqari=True, suhbat='Men faqat Libosa dasturi va salon ishi boyicha yordam beraman.')
        self.assertIn('Jami: ✅ 4 · ⚠️ 0 (o\'qib ko\'rish kerak) · ❌ 0', yurit('begona'))
        self.urlopen.return_value = self.model()  # model begona savolni mutaxassisga o'tkazdi — xato deb ko'rsatiladi
        self.assertIn('❌ 4', yurit('begona'))
        self.urlopen.return_value = self.model(javob='Zakazni ochib qo\'ydim.', manbalar=[self.pin.id])
        matn = yurit('amal')  # bot amalni «bajardim» deb yozsa — xato
        self.assertIn('❌ 3', matn)
        self.assertIn('Zakazni ochib', matn)  # javob matni ham chiqadi — o'qib ko'rish uchun
        self.urlopen.return_value = self.model(javob="Buni men bajara olmayman — ilovada o'zingiz qilasiz: Kassa.",
                                               manbalar=[self.pin.id])
        self.assertIn('✅ 3', yurit('amal'))
        self.urlopen.return_value = self.model(javob="Buni men bajara olmayman. Botda /yordam ni bosing va yozing.",
                                               manbalar=[self.pin.id])
        self.assertNotIn('/yordam', yurit('amal'))  # aylanma maslahat foydalanuvchiga ketmaydi — savol mutaxassisga o'tadi
        for matn in ("Ovozli xabarni botda /yordam orqali yuborishingiz mumkin.", "Qo‘llab-quvvatlashga yozing — yordam beradi."):
            self.urlopen.return_value = self.model(javob=matn, manbalar=[self.pin.id])
            self.assertIsNone(agent.tahlil('Ovozli xabar yuborsam bo\'ladimi?').taklif, matn)
        self.urlopen.return_value = self.model(javob="Ha, ovozli xabarni shu yerga yuboring.", manbalar=[self.pin.id])
        self.assertTrue(agent.tahlil('Ovozli xabar yuborsam bo\'ladimi?').taklif)
        self.urlopen.return_value = self.model(shoshilinch=True, xulosa='Pul yechilgan')
        self.assertIn('✅ 4', yurit('shoshilinch'))
        self.urlopen.side_effect = urllib.error.URLError('ulanmadi')
        self.assertIn("tekshiruv to'xtatildi", yurit('begona'))
        self.assertFalse(self.api.called)  # Telegramga hech narsa ketmadi
        self.assertFalse(AgentTaklif.objects.exists())
        self.assertFalse(Murojaat.objects.exists())

    def test_mavzudan_tashqari_savol_egaga_otmaydi(self):
        q = self.murojaat('2 ning 8 chi darajasi')
        self.urlopen.return_value = self.model(mavzudan_tashqari=True)
        self.api.reset_mock()
        agent.navbatni_ishla()
        self.assertEqual([kw['text'] for kw in self.foyd('sendMessage')], [agent.MAVZUDAN_TASHQARI])
        self.assertFalse([kw for kw in self.chaqiruvlar('sendMessage') if kw['chat_id'] == GURUH])  # egaga «javob bering» yo'q
        self.assertEqual(AgentTaklif.objects.get().holat, AgentTaklif.Holat.RAD)
        q.refresh_from_db()
        self.assertIsNotNone(q.javob_berildi)
        self.assertEqual(agent.javobsiz_savollar(), [])  # «bot javob bera olmagan savollar» ga tushmaydi
        self.assertIn("mutaxassisga o'tdi: 0", agent.holat_matni())
        self.assertIn('Mavzudan tashqari', agent.sinov('2 ning 8 chi darajasi'))

    def test_mavzudan_tashqari_belgisi_javob_va_shoshilinchdan_ustun_emas(self):
        # javob bor — javob ketadi
        self.murojaat('PIN esimdan chiqdi')
        self.urlopen.return_value = self.model(javob='Rahbar tiklaydi.', manbalar=[self.pin.id], mavzudan_tashqari=True)
        self.api.reset_mock()
        agent.navbatni_ishla()
        self.assertIn('Rahbar tiklaydi.', self.foyd('sendMessage')[0]['text'])
        AgentTaklif.objects.all().delete()
        # shoshilinch — egaga 🔴 bilan o'tadi
        self.murojaat('Pul ikki marta yechildi')
        self.urlopen.return_value = self.model(mavzudan_tashqari=True, shoshilinch=True, xulosa='Ikki marta yechilgan')
        self.api.reset_mock()
        agent.navbatni_ishla()
        (egaga,) = [kw['text'] for kw in self.chaqiruvlar('sendMessage') if kw['chat_id'] == GURUH]
        self.assertTrue(egaga.startswith(agent.SHOSHILINCH_SARLAVHA))
        self.assertNotIn(agent.MAVZUDAN_TASHQARI, [kw['text'] for kw in self.foyd('sendMessage')])

    def test_bot_savolidan_keyingi_qisqa_javob_rad_etilmaydi(self):
        self.murojaat('Zakazni bera olmayapman')
        self.urlopen.return_value = self.model(javob='Ekranda qanday xato chiqyapti?', aniqlashtirish=True)
        agent.navbatni_ishla()
        self.murojaat('hech narsa chiqmayapti')  # model adashib «mavzudan tashqari» desa ham — suhbat davomi, mutaxassisga o'tadi
        self.urlopen.return_value = self.model(mavzudan_tashqari=True)
        self.api.reset_mock()
        agent.navbatni_ishla()
        self.assertIn('Oldingi suhbat', json.loads(self.urlopen.call_args[0][0].data)['messages'][1]['content'])
        self.assertNotIn(agent.MAVZUDAN_TASHQARI, [kw['text'] for kw in self.foyd('sendMessage')])
        self.assertEqual(AgentTaklif.objects.order_by('id').last().holat, AgentTaklif.Holat.TOPILMADI)

    def test_shoshilinch_egaga_qizil_bilan_va_javobsiz_qoladi(self):
        q = self.murojaat('Terminaldan pul yechildi, zakazda korinmayapti')
        self.urlopen.return_value = self.model(javob="To'lovni takrorlamang.", manbalar=[self.pin.id], shoshilinch=True,
                                               xulosa='Terminalda pul yechilgan, zakazda yozuv yoq; tel 998901234567')
        self.api.reset_mock()
        agent.navbatni_ishla()
        (foyd,) = self.foyd('sendMessage')
        self.assertIn("To'lovni takrorlamang.", foyd['text'])
        self.assertIn(agent.SHOSHILINCH_ILOVA, foyd['text'])
        (egaga,) = [kw['text'] for kw in self.chaqiruvlar('sendMessage') if kw['chat_id'] == GURUH]
        self.assertTrue(egaga.startswith(agent.SHOSHILINCH_SARLAVHA))
        self.assertIn('📝 Terminalda pul yechilgan, zakazda yozuv yoq; tel [raqam]', egaga)
        self.assertNotIn('📊', egaga)  # bot salon bazasini o'qimaydi — egaga faqat xulosa
        q.refresh_from_db()
        self.assertIsNone(q.javob_berildi)  # ega tekshirishi kerak — «javobsiz» qoladi
        # javobsiz shoshilinch: 30 daqiqa ichida bo'lsa ham to'liq xabar (belgi bilan cheklanmaydi)
        for _ in range(2):
            self.murojaat('Garov puli yoq')
            self.urlopen.return_value = self.model(shoshilinch=True, xulosa='Garov topilmayapti')
            self.api.reset_mock()
            agent.navbatni_ishla()
            self.assertEqual([kw['text'] for kw in self.foyd('sendMessage')], [agent.YONALTIRDIM_SHOSHILINCH])
            self.assertFalse(self.chaqiruvlar('setMessageReaction'))

    def test_manbasiz_shoshilinch_javob_foydalanuvchiga_ketmaydi(self):
        self.murojaat('Pul ikki marta yechildi')
        self.urlopen.return_value = self.model(javob="Bankka boring, pulingiz 3 kunda qaytadi.", shoshilinch=True, xulosa='Ikki marta yechilgan')
        self.api.reset_mock()
        agent.navbatni_ishla()
        self.assertEqual([kw['text'] for kw in self.foyd('sendMessage')], [agent.YONALTIRDIM_SHOSHILINCH])  # model matni emas
        (egaga,) = [kw['text'] for kw in self.chaqiruvlar('sendMessage') if kw['chat_id'] == GURUH]
        self.assertTrue(egaga.startswith(agent.SHOSHILINCH_SARLAVHA))
        self.assertIn('📝 Ikki marta yechilgan', egaga)  # xulosa — foydalanuvchining o'z so'zlaridan
        self.assertNotIn('📊', egaga)

    def test_bot_soragan_raqam_rejimdan_chiqarmaydi(self):
        z = self.zakaz()
        self.murojaat('Zakazni bera olmayapman')
        self.urlopen.return_value = self.model(javob='Ekranda qanday xato chiqyapti?', aniqlashtirish=True)
        agent.navbatni_ishla()
        self.yubor(text=str(z.raqam))  # yalang'och raqam: zakaz qidiruvi emas — savolning davomi (mutaxassis uchun)
        self.assertEqual(AgentTaklif.objects.count(), 2)
        self.urlopen.return_value = self.model()
        agent.navbatni_ishla()
        matn = json.loads(self.urlopen.call_args[0][0].data)['messages'][1]['content']
        self.assertNotIn(f'Zakaz #{z.raqam}:', matn)  # raqam aytilsa ham bot zakazni bazadan o'qimaydi
        self.assertTrue(agent._SIR.search('PIN kodingizni yozing?'))
        self.assertFalse(agent._SIR.search('Zakaz kartasida qanday xato chiqyapti?'))

    def test_ega_suhbatga_kirsa_bot_jim_turadi(self):
        from .management.commands.telegram_bot import yangilanishni_ishla
        self.murojaat('PIN esimdan chiqdi')
        mavzu = YordamMavzu.objects.get(chat_id=SOTUVCHI_CHAT).mavzu_id
        yangilanishni_ishla({'message': {'message_id': 90, 'chat': {'id': GURUH, 'type': 'supergroup', 'is_forum': True},
                                         'from': {'id': EGA_CHAT}, 'text': 'Rahbaringiz kim?', 'message_thread_id': mavzu,
                                         'is_topic_message': True}})
        self.api.reset_mock()
        agent.navbatni_ishla()
        self.assertFalse(self.urlopen.called)  # ega javob berdi — navbatdagi savol AI ga ketmaydi
        soni = AgentTaklif.objects.count()
        for matn in ('ok', 'Nodira opa'):  # «ok» ham egaga boradi (salom-alik qisqartmasi o'chiq), bot navbatga olmaydi
            self.yubor(text=matn)
        self.assertEqual(AgentTaklif.objects.count(), soni)
        self.assertEqual(Murojaat.objects.count(), 3)
        self.assertNotIn(agent.RAHMAT_JAVOBI, [m for chat, m, _, _ in self.yuborilgan if chat == SOTUVCHI_CHAT])

    def test_javobsiz_savollar_royxati_va_maqola(self):
        from rest_framework.test import APIClient
        for matn in ('SMS narxi qancha?', 'sms narxi  qancha?', 'Boshqa savol'):  # ikkitasi bir xil savol
            self.murojaat(matn)
            self.urlopen.return_value = self.model()
            agent.navbatni_ishla()
        royxat = agent.javobsiz_savollar()
        self.assertEqual([(q['savol'], q['sabab']) for q in royxat], [('Boshqa savol', 'topilmadi'), ('sms narxi  qancha?', 'topilmadi')])
        c = APIClient()
        with override_settings(TELEGRAM_BOT_TOKEN='123:TEST'):
            c.credentials(HTTP_AUTHORIZATION='tma ' + imzola(EGA_CHAT))
            p = c.get('/api/tg/').data['platforma']
            self.assertEqual(len(p['javobsiz_savollar']), 2)
            self.assertEqual(p['agent']['hafta']['otdi'], 3)
            r = c.post('/api/tg/ega/', {'amal': 'bilim_saqla', 'savol': 'SMS narxi qancha?', 'javob': 'Eskiz tarifi boyicha.',
                                        'faol': True, 'taklif': royxat[1]['id']}, format='json')
            self.assertEqual(r.data['javob'], 'Saqlandi')
            self.assertEqual([q['savol'] for q in r.data['platforma']['javobsiz_savollar']], ['Boshqa savol'])  # ikkala nusxa ham chiqdi
            r = c.post('/api/tg/ega/', {'amal': 'savol_yop', 'id': royxat[0]['id']}, format='json')
            self.assertEqual(r.data['platforma']['javobsiz_savollar'], [])
        self.assertIn(self.bos(SOTUVCHI_CHAT, 'ag:h:1'), ('Bu tugma sizga tegishli emas.',))  # mavjud bo'lmagan qator — xatosiz

    def test_navbat_fonda_ishlaydi(self):
        self.assertFalse(agent.navbatni_fonda_ishla())  # navbat bo'sh — oqim ochilmaydi
        self.murojaat('PIN esimdan chiqdi')
        chaqirildi = []
        with mock.patch.object(agent, 'navbatni_ishla', side_effect=lambda: chaqirildi.append(1)),                 mock.patch.object(agent, '_navbat_bormi', side_effect=[True, True, False]),                 mock.patch.object(agent.connections, 'close_all'):
            self.assertTrue(agent.navbatni_fonda_ishla())
            agent._fon_ishi.join(5)
        self.assertEqual(chaqirildi, [1])
        self.assertFalse(agent._fon_ishi.is_alive())

    def test_ai_xatosi_egaga_bir_marta_aytiladi(self):
        for matn in ('PIN esimdan chiqdi', 'Yana savol'):
            self.murojaat(matn)
        self.urlopen.side_effect = urllib.error.URLError('ulanmadi')
        self.api.reset_mock()
        agent.navbatni_ishla()
        ogoh = [kw['text'] for kw in self.chaqiruvlar('sendMessage') if kw['chat_id'] == EGA_CHAT]
        self.assertEqual(len(ogoh), 1)  # ikki xato — bitta ogohlantirish
        self.assertIn('javob bera olmayapti', ogoh[0])
        self.assertIn('Oxirgi AI xatosi', agent.holat_matni())
        self.assertIn('AI xatosi tufayli javobsiz: 2', agent.holat_matni())

    def test_aniqlashtiruvchi_savol_bir_marta(self):
        q = self.murojaat('Zakazni bera olmayapman')
        self.urlopen.return_value = self.model(javob='Qaysi zakaz — raqamini yozing?', aniqlashtirish=True)
        self.api.reset_mock()
        agent.navbatni_ishla()
        self.assertEqual([kw['text'] for kw in self.foyd('sendMessage')], ['🤖 Qaysi zakaz — raqamini yozing?'])
        self.assertFalse([kw for kw in self.chaqiruvlar('sendMessage') if kw['chat_id'] == GURUH])
        t = AgentTaklif.objects.get(murojaat=q)
        self.assertEqual((t.holat, t.xato), (AgentTaklif.Holat.YUBORILDI, agent.ANIQ_BELGI))
        self.assertIn('aniqlashtiruvchi savol berdi: 1', agent.holat_matni())
        self.assertIn('bot javob berdi: 0', agent.holat_matni())
        self.murojaat('bilmadim')  # yana savol bermoqchi — endi mutaxassisga
        self.urlopen.return_value = self.model(javob='Qaysi zakaz?', aniqlashtirish=True, xulosa='Zakaz raqami aytilmagan')
        self.api.reset_mock()
        agent.navbatni_ishla()
        self.assertEqual([kw['text'] for kw in self.foyd('sendMessage')], [agent.YONALTIRDIM])
        matn = json.loads(self.urlopen.call_args[0][0].data)['messages'][1]['content']
        self.assertIn("Qo'llab-quvvatlash: Qaysi zakaz — raqamini yozing?", matn)  # model oldingi savolini ko'radi

    def test_ega_javob_bergan_bolsa_bot_aralashmaydi(self):
        q = self.murojaat('PIN esimdan chiqdi')
        Murojaat.objects.filter(id=q.id).update(javob_berildi=q.yaratilgan)  # ega mavzuda o'zi yozdi
        self.api.reset_mock()
        agent.navbatni_ishla()
        self.assertFalse(self.urlopen.called)  # AI ga ham yuborilmadi
        self.assertFalse(self.chaqiruvlar('sendMessage'))
        t = AgentTaklif.objects.get(murojaat=q)
        self.assertEqual((t.holat, t.xato), (AgentTaklif.Holat.RAD, agent.EGA_JAVOB_BERDI))

    def test_ai_xatosida_ham_yonaltiradi(self):
        self.murojaat('PIN esimdan chiqdi')
        self.urlopen.side_effect = urllib.error.URLError('ulanmadi')
        self.api.reset_mock()
        agent.navbatni_ishla()
        self.assertEqual([kw['text'] for kw in self.foyd('sendMessage')], [agent.YONALTIRDIM])

    def yubor(self, **xabar):
        from .management.commands.telegram_bot import yangilanishni_ishla
        self.mid = getattr(self, 'mid', 500) + 1
        yangilanishni_ishla({'message': {'message_id': self.mid, 'chat': {'id': SOTUVCHI_CHAT, 'type': 'private'},
                                         'from': {'id': SOTUVCHI_CHAT, 'first_name': 'Malika'}, **xabar}})

    def test_ovozli_xabar_matnga_aylanib_javob_oladi(self):
        self.murojaat('Savolim bor')
        AgentTaklif.objects.all().delete()
        self.yubor(voice={'file_id': 'OVOZ1', 'file_size': 9000})
        t = AgentTaklif.objects.get()
        self.assertEqual((t.fayl_turi, t.fayl_id, t.savol), ('ovoz', 'OVOZ1', ''))
        stt = mock.MagicMock()
        stt.__enter__.return_value.read.return_value = json.dumps({'text': 'PIN esimdan chiqdi, tel 998901234567'}).encode()
        self.urlopen.side_effect = [stt, openai_javobi(jav('15 daqiqa kuting.', [self.pin.id]))]
        self.api.reset_mock()
        with mock.patch.object(telegram, 'fayl_ol', return_value=b'OGG') as fayl_ol:
            agent.navbatni_ishla()
        self.assertEqual(fayl_ol.call_args[0][0], 'OVOZ1')
        so_rov = self.urlopen.call_args_list[0][0][0]
        self.assertEqual(so_rov.full_url, agent.STT_URL)
        self.assertIn(b'gpt-transcribe', so_rov.data)
        self.assertIn(b'OGG', so_rov.data)
        # kutilgan til va atamalar — xizmat hujjatidagi maydonlarda (atamalar `prompt` da emas)
        RN = bytes([13, 10, 13, 10])  # maydon nomi va qiymati orasidagi bo'sh qator
        for maydon in (b'name="languages[]"' + RN + b'uz', b'name="languages[]"' + RN + b'ru',
                       b'name="keywords[]"' + RN + b'kassa'):
            self.assertIn(maydon, so_rov.data)
        self.assertNotIn(b'name="prompt"', so_rov.data)
        t.refresh_from_db()
        self.assertEqual((t.savol, t.holat), ('PIN esimdan chiqdi, tel [raqam]', AgentTaklif.Holat.YUBORILDI))
        model = json.loads(self.urlopen.call_args_list[1][0][0].data)['messages'][1]['content']
        self.assertIn('PIN esimdan chiqdi, tel [raqam]', model)
        self.assertIn('15 daqiqa kuting', self.foyd('sendMessage')[0]['text'])
        self.assertTrue(self.foyd('sendMessage')[0]['text'].startswith('🎤 Eshitganim: «PIN esimdan chiqdi, tel [raqam]»'))
        self.assertIn('ovozli xabardan avtomatik yozib olingan', model)  # model xato eshitilgan bo'lishi mumkinligini biladi
        (egaga,) = [kw for kw in self.chaqiruvlar('sendMessage') if kw['chat_id'] == GURUH]
        self.assertTrue(egaga['text'].startswith('🎤 Ovozli xabar matni: «PIN esimdan chiqdi'))

    def test_ovozli_salom_ham_agentga_boradi(self):
        # ovozli salom uchun alohida tayyor javob yo'q: ovozdan olingan matn (har qanday yozuvda) agentga boradi
        def stt(matn):
            m = mock.MagicMock()
            m.__enter__.return_value.read.return_value = json.dumps({'text': matn}).encode()
            return m
        self.assertFalse(hasattr(agent, 'ovoz_salomi'))
        self.murojaat('Savolim bor')
        AgentTaklif.objects.all().delete()
        self.yubor(voice={'file_id': 'SALOM', 'file_size': 4000})
        ovoz = Murojaat.objects.order_by('-id').first()
        alik = 'Va alaykum assalom! Qanday yordam kerak?'
        self.urlopen.side_effect = [stt('السلام عليكم'), self.model(tushunarsiz=True, suhbat=alik)]
        self.api.reset_mock()
        with mock.patch.object(telegram, 'fayl_ol', return_value=b'OGG'):
            agent.navbatni_ishla()
        self.assertEqual(self.urlopen.call_count, 2)  # bitta yozib olish, bitta AI — arabcha yozuv «bo'sh» emas
        self.assertEqual([kw['text'] for kw in self.foyd('sendMessage')], [f'🎤 Eshitganim: «السلام عليكم»\n\n{alik}'])
        self.assertEqual([kw for kw in self.chaqiruvlar('sendMessage') if kw['chat_id'] == GURUH], [])  # egaga hech narsa
        self.assertEqual([(kw['chat_id'], kw['message_ids']) for kw in self.chaqiruvlar('deleteMessages')],
                         [(GURUH, [ovoz.ega_xabar_id])])

    def test_ovoz_sorovi_rad_etilsa_soddaroq_sorov(self):
        # xizmat til kodini yoki maydonni tanimasa (HTTP 400) — avvalgi so'rov shakli bilan qayta; boshqa xato — xato
        def rad(kod):
            return urllib.error.HTTPError(agent.STT_URL, kod, 'x', None, io.BytesIO(
                json.dumps({'error': {'message': 'Unsupported language code: uz'}}).encode()))
        tayyor = mock.MagicMock()
        tayyor.__enter__.return_value.read.return_value = json.dumps({'text': 'Kassa ochilmayapti'}).encode()
        self.urlopen.side_effect = [rad(400), tayyor]
        with self.assertLogs('apps.notify.agent', level='WARNING'):
            self.assertEqual(agent.ovozni_matnga(b'OGG'), 'Kassa ochilmayapti')
        ikkinchi = self.urlopen.call_args_list[1][0][0].data
        self.assertIn(b'name="prompt"', ikkinchi)
        self.assertNotIn(b'name="languages[]"', ikkinchi)
        self.urlopen.side_effect = [rad(400), rad(400)]
        with self.assertLogs('apps.notify.agent', level='WARNING'), self.assertRaises(agent.AgentXatosi):
            agent.ovozni_matnga(b'OGG')
        self.urlopen.side_effect = [rad(401)]
        with self.assertRaises(agent.AgentXatosi):
            agent.ovozni_matnga(b'OGG')
        # boshqa yozuvda yozib olingan gap «bo'sh» emas — yordamchiga boradi
        self.assertFalse(agent.ovoz_manosiz('Касса очилмаяпти'))
        self.assertFalse(agent.ovoz_manosiz('کاسسا اوچیلمایاپتی'))
        self.assertTrue(agent.ovoz_manosiz('...'))

    def test_ikkinchi_tushunilmagan_ovoz_mutaxassisga_otadi(self):
        # egasi skrinshoti, 2026-11-29: to'rt ovozga to'rt marta «tushuna olmadim», egaga hech narsa bormagan
        def stt(matn=''):
            m = mock.MagicMock()
            m.__enter__.return_value.read.return_value = json.dumps({'text': matn}).encode()
            return m
        self.murojaat('Savolim bor')
        AgentTaklif.objects.all().delete()
        natijalar = []
        for fid in ('OV1', 'OV2', 'OV3'):
            self.yubor(voice={'file_id': fid, 'file_size': 4000})
            self.urlopen.side_effect = [stt(), stt(), stt()]
            self.api.reset_mock()
            with mock.patch.object(telegram, 'fayl_ol', return_value=b'OGG'), self.assertLogs('apps.notify.agent', level='WARNING'):
                agent.navbatni_ishla()
            natijalar.append(([kw['text'] for kw in self.foyd('sendMessage')],
                              [kw for kw in self.chaqiruvlar('sendMessage') if kw['chat_id'] == GURUH],
                              self.chaqiruvlar('deleteMessages')))
        birinchi, ikkinchi, uchinchi = natijalar
        ovozlar = list(Murojaat.objects.order_by('id'))[-3:]
        # 1-ovoz: «qaytadan ayting», egadagi nusxa o'chadi
        self.assertEqual((birinchi[0], birinchi[1]), ([agent.tilda(agent.OVOZ_TUSHUNARSIZ, None)], []))
        self.assertEqual(birinchi[2][0]['message_ids'], [ovozlar[0].ega_xabar_id])
        # 2-ovoz: qayta so'ralmaydi — mutaxassisga; nusxa qoladi, ega belgilanadi (ovoz nusxasiga javob bo'lib)
        self.assertEqual(ikkinchi[0], [agent.tilda(agent.OVOZ_YONALTIRDIM, None)])
        (egaga,) = ikkinchi[1]
        self.assertTrue(egaga['text'].startswith(agent.OVOZ_EGAGA))
        self.assertEqual(self.belgi(egaga), ('Javobingiz kerak', 'text_mention', EGA_CHAT))
        self.assertEqual(egaga['reply_parameters']['message_id'], ovozlar[1].ega_xabar_id)
        self.assertEqual(ikkinchi[2], [])
        # 3-ovoz: foydalanuvchiga qayta yozilmaydi, egaga — yana belgili xabar
        self.assertEqual((uchinchi[0], len(uchinchi[1]), uchinchi[2]), ([], 1, []))
        self.assertEqual(self.belgi(uchinchi[1][0]), ('Javobingiz kerak', 'text_mention', EGA_CHAT))
        ovozlar[1].refresh_from_db()
        self.assertIsNone(ovozlar[1].javob_berildi)  # «javobsiz» — egadan javob kutadi

    def test_savolsiz_gapga_model_oz_sozi_bilan_javob_beradi(self):
        # egasi, 2026-11-29: «AI ning miyasi ishlamay, faqat shablon bilan ishlayaptimi?»
        def yoz(matn, suhbat):
            self.murojaat(matn)
            self.urlopen.return_value = self.model(tushunarsiz=True, suhbat=suhbat)
            self.urlopen.side_effect = None
            self.api.reset_mock()
            agent.navbatni_ishla()
            return [kw['text'] for kw in self.foyd('sendMessage')]
        ozi = "Va alaykum assalom! Shu yerdaman — qanday yordam kerak?"
        self.assertEqual(yoz('Bormisiz, eshityapsizmi', ozi), [ozi])
        # odamning o'z so'zini qo'shtirnoqda takrorlash — fakt emas (serverda «Molas» ga uzun tayyor matn chiqqan)
        takror = "«Molas» deganda nimani nazarda tutdingiz? Qanday yordam kerak?"
        self.assertEqual(yoz('Molas', takror), [takror])
        self.assertEqual(agent._suhbat_nuqsoni('«125» nimani anglatadi?', '125'), '')
        self.assertTrue(agent._suhbat_nuqsoni('«Kassa» bo\'limiga kiring', 'Molas'))  # odam yozmagan nom — tugma nomi
        self.assertFalse([kw for kw in self.chaqiruvlar('sendMessage') if kw['chat_id'] == GURUH])  # egaga o'tmaydi
        # dastur haqida fakt aralashgan, juda uzun yoki bo'sh javobga ishonilmaydi — tayyor matn
        for yomon in ('«Kassa» bo\'limini oching.', 'Sozlama → Xodimlar ga kiring', 'Buni 15 daqiqada hal qilamiz.',
                      'a' * 301, '', 'PIN kodingizni yozing', 'Parolingizni shu yerga yozib yuboring', 'Пришлите ваш пароль'):
            self.assertEqual(yoz('Bum bay bum digi bay', yomon), [agent.ANIQLASHTIR], yomon)

    def test_ruscha_xabarga_ruscha_javob(self):
        # egasi, 2026-11-29: «botga xabarlar ruscha va o'zbekcha kelishi mumkin», «ruscha ovozda gapirishi mumkin yozishdan oldin»
        for matn, til in (('Здравствуйте', 'ru'), ('Не открывается касса', 'ru'), ('Как перенести заказ?', 'ru'),
                          ('Касса очилмаяпти', 'uz'), ('Қандай қилиб заказ очаман', 'uz'), ('Kassa ochilmayapti', 'uz'),
                          ('Salom', 'uz'), ('125', None), ('', None)):
            self.assertEqual(agent.xabar_tili(matn), til, matn)
        self.assertEqual(set(agent.IKKI_TILDA) - set(agent.RUSCHA), set())
        self.assertEqual(agent.tilda('AI yozgan javob', 'ru'), 'AI yozgan javob')  # tayyor matn emas — o'zgarmaydi
        self.assertIn('скриншоты', agent.tilda(agent.imkoniyat_matni(), 'ru'))

        def stt(matn):
            m = mock.MagicMock()
            m.__enter__.return_value.read.return_value = json.dumps({'text': matn}).encode()
            return m
        # ruscha savol, bazada javob yo'q, model o'z gapini yozmadi — zaxira matnning ruschasi
        self.murojaat('Как подключить инстаграм?')
        self.urlopen.return_value = self.model()
        self.api.reset_mock()
        agent.navbatni_ishla()
        self.assertEqual([kw['text'] for kw in self.foyd('sendMessage')], [agent.RUSCHA[agent.YONALTIRDIM]])
        # AI ishlamayapti, xabar — ruscha salom: egani bezovta qilmasdan zaxira salomning ruschasi
        AgentTaklif.objects.all().delete()
        self.murojaat('Здравствуйте')
        self.urlopen.side_effect = urllib.error.URLError('x')
        self.api.reset_mock()
        with self.assertLogs('apps.notify.agent', level='WARNING'):
            agent.navbatni_ishla()
        self.assertEqual([kw['text'] for kw in self.foyd('sendMessage')], [agent.RUSCHA[agent.SALOM_JAVOBI]])
        self.assertEqual([kw for kw in self.chaqiruvlar('sendMessage') if kw['chat_id'] == GURUH], [])
        # birinchi xabari ruscha ovoz: til ovozdan olingan matn bo'yicha («Я услышал», ruscha zaxira matn)
        AgentTaklif.objects.all().delete()
        self.yubor(voice={'file_id': 'RU2', 'file_size': 9000})
        self.urlopen.side_effect = [stt('Как подключить инстаграм?'), self.model()]
        self.api.reset_mock()
        with mock.patch.object(telegram, 'fayl_ol', return_value=b'OGG'):
            agent.navbatni_ishla()
        (javob,) = [kw['text'] for kw in self.foyd('sendMessage')]
        self.assertTrue(javob.startswith('🎤 Я услышал: «Как подключить инстаграм?»'))
        # shundan keyin hech narsa eshitilmagan ovoz — til oldingi xabaridan: faqat ruscha
        self.yubor(voice={'file_id': 'RU3', 'file_size': 4000})
        self.urlopen.side_effect = [stt(''), stt(''), stt('')]
        self.api.reset_mock()
        with mock.patch.object(telegram, 'fayl_ol', return_value=b'OGG'), self.assertLogs('apps.notify.agent', level='WARNING'):
            agent.navbatni_ishla()
        self.assertEqual([kw['text'] for kw in self.foyd('sendMessage')], [agent.RUSCHA[agent.OVOZ_TUSHUNARSIZ]])

    def test_salom_model_belgilamasa_ham_egaga_otmaydi(self):
        # serverda, 2026-11-29: «Assalomu alaykum dedim» ga model javob topmadi deb, egani belgilagan edi
        for matn, suhbat, kutilgan in (('Assalomu alaykum dedim', '', agent.SALOM_JAVOBI),
                                       ('Salom', 'Va alaykum assalom! Nima yordam kerak?', 'Va alaykum assalom! Nima yordam kerak?'),
                                       ('Rahmat', 'Savolingizni mutaxassisga yubordim.', agent.RAHMAT_JAVOBI)):
            AgentTaklif.objects.all().delete()
            q = self.murojaat(matn)
            self.urlopen.return_value = self.model(suhbat=suhbat)  # «tushunarsiz» belgisi yo'q — «javob topilmadi» ko'rinishida
            self.api.reset_mock()
            agent.navbatni_ishla()
            self.assertEqual([kw['text'] for kw in self.foyd('sendMessage')], [kutilgan], matn)
            self.assertEqual([kw for kw in self.chaqiruvlar('sendMessage') if kw['chat_id'] == GURUH], [], matn)  # ega belgilanmadi
            self.assertEqual([kw['message_ids'] for kw in self.chaqiruvlar('deleteMessages')], [[q.ega_xabar_id]], matn)
            self.assertEqual(AgentTaklif.objects.get().holat, AgentTaklif.Holat.RAD)
        # salom bilan birga savol bo'lsa — odatdagidek mutaxassisga
        AgentTaklif.objects.all().delete()
        self.murojaat('Salom, instagramga ulasa boladimi')
        self.urlopen.return_value = self.model()
        self.api.reset_mock()
        agent.navbatni_ishla()
        self.assertEqual(len([kw for kw in self.chaqiruvlar('sendMessage') if kw['chat_id'] == GURUH]), 1)
        self.assertTrue(agent.KORSATMA.endswith('"suhbat": "..."}.'))  # namuna: javob null bo'lsa «suhbat» to'ldiriladi

    def test_parol_sozi_gapda_bolishi_mumkin_sorash_mumkin_emas(self):
        # serverdagi sinov, 2026-11-29: «Kirolmayapman, parolimni tiklab bering» ga model yozgan «yo'naltirdim» gapi «parol»
        # so'zi uchun tashlab yuborilgan, odamga tayyor matn ketgan
        gap = "Parolni tiklash bo'yicha savolingizni mutaxassisga yo'naltirdim, javob shu chatga keladi."
        self.murojaat('Kirolmayapman, parolimni tiklab bering')
        self.urlopen.return_value = self.model(suhbat=gap)
        self.api.reset_mock()
        agent.navbatni_ishla()
        self.assertEqual([kw['text'] for kw in self.foyd('sendMessage')], [gap])
        self.assertIn('kirillda', agent.KORSATMA)  # kirillda yozgan odamga javob ham kirillda

    def test_ovozli_xabar_ochirilgan(self):
        # egasi, 2026-11-29: «Ovozli xabarni o'chir» — bot ovozni o'qimaydi, egaga uzatmaydi, odamdan yozishni so'raydi
        from .models import YordamRejimi
        with override_settings(AGENT_OVOZ=False):
            self.assertFalse(agent.ovoz_yoqilgan())
            for holat in ('rejimsiz', 'rejimda', 'muddati_otgan'):
                if holat == 'rejimsiz':
                    YordamRejimi.objects.all().delete()
                elif holat == 'muddati_otgan':
                    YordamRejimi.objects.update(tugaydi=timezone.now() - timedelta(minutes=1))
                self.yuborilgan.clear()
                self.api.reset_mock()
                self.yubor(voice={'file_id': 'OCH', 'file_size': 4000})
                self.assertEqual(self.matnlar(), agent.tilda(agent.OVOZ_OCHIQ, None), holat)  # til noma'lum — ikki tilda
                self.assertFalse(self.chaqiruvlar('copyMessage'), holat)  # egaga nusxa ketmadi
            self.assertFalse(AgentTaklif.objects.exists())
            self.assertFalse(Murojaat.objects.exists())
            # oldin ruscha yozgan odamga — ruscha
            self.murojaat('Как перенести заказ?')
            self.yuborilgan.clear()
            self.yubor(voice={'file_id': 'OCH2', 'file_size': 4000})
            self.assertEqual(self.matnlar(), agent.RUSCHA[agent.OVOZ_OCHIQ])
            # ega bilan jonli suhbatda ovoz egaga boradi (odam tinglaydi)
            YordamRejimi.objects.update(ega_yozdi=timezone.now())
            self.api.reset_mock()
            self.yubor(voice={'file_id': 'OCH3', 'file_size': 4000})
            self.assertEqual(len(self.chaqiruvlar('copyMessage')), 1)

    def test_jim_ovozda_toqilgan_gap_savol_emas(self):
        # serverda, 2026-11-29: 9 soniyalik ovozga zaxira model «you» qaytardi, bot inglizcha javob berdi
        for matn in ('you', 'You.', 'Thank you.', 'Thanks for watching!', 'Продолжение следует...', 'Субтитры сделал DimaTorzok'):
            self.assertTrue(agent.ovoz_manosiz(matn), matn)
        for matn in ('You can open kassa?', 'Thank you, kassa ochildi', 'Kassa ochilmayapti', 'Спасибо, а как открыть смену'):
            self.assertFalse(agent.ovoz_manosiz(matn), matn)

    def test_ulangan_xodimning_ovozi_rejimsiz_ham_savol(self):
        # serverda: 30 daqiqa jimlikdan keyingi ovozga «bu xabar yuborilmadi. Yana yozish uchun: /yordam» chiqdi —
        # yozilgan savol esa qabul qilinardi
        from .models import YordamRejimi
        YordamRejimi.objects.all().delete()
        self.yubor(voice={'file_id': 'RJ1', 'file_size': 4000})  # rejim umuman yo'q
        self.assertEqual(AgentTaklif.objects.filter(fayl_id='RJ1', fayl_turi='ovoz').count(), 1)
        self.assertTrue(YordamRejimi.objects.filter(chat_id=SOTUVCHI_CHAT).exists())
        YordamRejimi.objects.update(tugaydi=timezone.now() - timedelta(minutes=1))
        self.yuborilgan.clear()
        self.yubor(voice={'file_id': 'RJ2', 'file_size': 4000})  # rejim muddati o'tgan
        self.assertEqual(AgentTaklif.objects.filter(fayl_id='RJ2').count(), 1)
        self.assertNotIn('yuborilmadi', self.matnlar())
        self.assertNotIn('/yordam', self.matnlar())

    def test_asosiy_model_eshitmasa_zaxira_model(self):
        # egasi, 2026-11-29: 1 va 7 soniyalik ovozlarga ham «tushuna olmadim» — asosiy model bo'sh matn qaytarsa,
        # zaxira model bilan yana bir urinish
        def stt(matn):
            m = mock.MagicMock()
            m.__enter__.return_value.read.return_value = json.dumps({'text': matn}).encode()
            return m
        self.murojaat('Savolim bor')
        AgentTaklif.objects.all().delete()
        self.yubor(voice={'file_id': 'OVOZ3', 'file_size': 9000})
        self.urlopen.side_effect = [stt(''), stt(''), stt('PIN esimdan chiqdi'),
                                    openai_javobi(jav('15 daqiqa kuting.', [self.pin.id]))]
        self.api.reset_mock()
        with mock.patch.object(telegram, 'fayl_ol', return_value=b'OGG'), \
                self.assertLogs('apps.notify.agent', level='WARNING') as jurnal:
            agent.navbatni_ishla()
        sorovlar = [c[0][0].data for c in self.urlopen.call_args_list[:3]]
        self.assertEqual([b'whisper-1' in s for s in sorovlar], [False, False, True])
        self.assertNotIn(b'languages[]', sorovlar[2])  # zaxira modelga faqat fayl
        self.assertIn('zaxira model (whisper-1)', ' '.join(jurnal.output))
        self.assertNotIn('PIN esimdan', ' '.join(jurnal.output))  # jurnalga mazmun yozilmaydi
        self.assertEqual(AgentTaklif.objects.get().savol, 'PIN esimdan chiqdi')
        self.assertIn('15 daqiqa kuting', self.foyd('sendMessage')[0]['text'])

    def test_manosiz_ovozga_javob_bermaydi(self):
        # serverda: 3 soniyalik ma'nosiz ovozga bot dastur imkoniyatlarini sanab javob berdi — yozib olish xizmati
        # shovqinda o'ziga berilgan ishora so'zlarini qaytargan
        self.assertTrue(agent.ovoz_manosiz(''))
        self.assertTrue(agent.ovoz_manosiz(agent.STT_ISHORA))
        self.assertTrue(agent.ovoz_manosiz('Libosa zakaz bron avans qoldiq garov'))
        for savol in ('Zakazni qanday ochaman?', 'Kassa smenasini yopa olmayapman', 'PIN esimdan chiqdi', 'Garovni qaytarish kerak'):
            self.assertFalse(agent.ovoz_manosiz(savol), savol)
        self.murojaat('Savolim bor')
        AgentTaklif.objects.all().delete()
        self.yubor(voice={'file_id': 'OVOZ2', 'file_size': 9000})
        stt = mock.MagicMock()
        stt.__enter__.return_value.read.return_value = json.dumps({'text': 'Libosa: zakaz, bron, avans, qoldiq, garov'}).encode()
        bosh = mock.MagicMock()
        bosh.__enter__.return_value.read.return_value = json.dumps({'text': ''}).encode()
        bosh2 = mock.MagicMock()
        bosh2.__enter__.return_value.read.return_value = json.dumps({'text': ''}).encode()
        self.urlopen.side_effect = [stt, bosh, bosh2]
        self.api.reset_mock()
        with mock.patch.object(telegram, 'fayl_ol', return_value=b'OGG'), self.assertLogs('apps.notify.agent', level='WARNING') as jurnal:
            agent.navbatni_ishla()
        # yozib olish uch marta: atamalar qaytgach — atamalarsiz, keyin zaxira model; AI ga savol bo'lib bormadi
        self.assertEqual(self.urlopen.call_count, 3)
        self.assertIn(b'whisper-1', self.urlopen.call_args_list[2][0][0].data)
        self.assertNotIn(b'whisper-1', self.urlopen.call_args_list[1][0][0].data)
        self.assertIn(b'name="keywords[]"', self.urlopen.call_args_list[0][0][0].data)
        self.assertNotIn(b'name="keywords[]"', self.urlopen.call_args_list[1][0][0].data)
        self.assertIn(b'name="languages[]"', self.urlopen.call_args_list[1][0][0].data)
        self.assertNotIn('zakaz', ' '.join(jurnal.output))  # jurnalga mazmun emas, faqat uzunlik yoziladi
        # hech narsa eshitilmadi, odam oldin yozmagan — til noma'lum: javob ikki tilda
        self.assertEqual([kw['text'] for kw in self.foyd('sendMessage')], [agent.tilda(agent.OVOZ_TUSHUNARSIZ, None)])
        self.assertIn('не слышно речи', self.foyd('sendMessage')[0]['text'])
        self.assertEqual([kw for kw in self.chaqiruvlar('sendMessage') if kw['chat_id'] == GURUH], [])  # egaga «javob bering» yo'q
        # egasi, 2026-11-29: «ovozli xabarga aniqlik kiritish so'ralib, yana egaga ham xabar boryapti» — nusxa o'chiriladi
        ovoz = Murojaat.objects.order_by('-id').first()
        self.assertEqual([(kw['chat_id'], kw['message_ids']) for kw in self.chaqiruvlar('deleteMessages')],
                         [(GURUH, [ovoz.ega_xabar_id])])
        t = AgentTaklif.objects.get()
        self.assertEqual((t.holat, t.savol), (AgentTaklif.Holat.RAD, ''))
        self.assertEqual(agent.javobsiz_savollar(), [])  # «maqola yozing» ro'yxatiga ham tushmaydi

    def test_skrinshot_modelga_rasm_bolib_boradi(self):
        self.murojaat('Savolim bor')
        AgentTaklif.objects.all().delete()
        self.yubor(photo=[{'file_id': 'kichik', 'file_size': 100}, {'file_id': 'KATTA', 'file_size': 90000}], caption='shu chiqdi')
        t = AgentTaklif.objects.get()
        self.assertEqual((t.fayl_turi, t.fayl_id, t.savol), ('rasm', 'KATTA', 'shu chiqdi'))
        self.urlopen.return_value = openai_javobi(jav('Avval qoldiqni qabul qiling.', [self.pin.id]))
        with mock.patch.object(telegram, 'fayl_ol', return_value=b'JPG'):
            agent.navbatni_ishla()
        mazmun = json.loads(self.urlopen.call_args[0][0].data)['messages'][1]['content']
        self.assertEqual([q['type'] for q in mazmun], ['text', 'image_url'])
        self.assertIn('shu chiqdi', mazmun[0]['text'])
        self.assertEqual(mazmun[1]['image_url']['url'], 'data:image/jpeg;base64,SlBH')
        self.assertEqual(AgentTaklif.objects.get().holat, AgentTaklif.Holat.YUBORILDI)

    def test_tushunarsiz_rasmda_aniqlik_soraydi(self):
        # egasi: «rasm tushunarsizligini aytsin, aniqlik kiritsin» — taxmin qilib javob bermaydi, darrov egaga ham oshirmaydi
        self.murojaat('Savolim bor')
        AgentTaklif.objects.all().delete()
        self.assertIn("«tushunarsiz»: true", agent.KORSATMA.split('Rasm xira')[1][:200])

        def rasm_yubor(model, **xabar):
            self.yubor(photo=[{'file_id': 'R', 'file_size': 9000}], **xabar)
            self.urlopen.return_value = model
            self.api.reset_mock()
            with mock.patch.object(telegram, 'fayl_ol', return_value=b'JPG'):
                agent.navbatni_ishla()
            return ([kw['text'] for kw in self.foyd('sendMessage')],
                    [kw['text'] for kw in self.chaqiruvlar('sendMessage') if kw['chat_id'] == GURUH])
        # model rasmni tushunmadi (izoh bor bo'lsa ham) — aniqlik so'raladi, egaga xabar yo'q
        self.assertEqual(rasm_yubor(self.model(tushunarsiz=True), caption='shu'), ([agent.RASM_TUSHUNARSIZ], []))
        self.assertEqual(AgentTaklif.objects.latest('id').holat, AgentTaklif.Holat.RAD)
        AgentTaklif.objects.all().delete()
        # izohsiz rasm, bazada javob yo'q: birinchi marta — aniqlik, ikkinchi marta — mutaxassisga
        self.assertEqual(rasm_yubor(self.model()), ([agent.RASM_TUSHUNARSIZ], []))
        foyd, egaga = rasm_yubor(self.model())
        self.assertEqual(foyd, [agent.YONALTIRDIM])
        self.assertEqual(len(egaga), 1)
        self.assertEqual(agent.javobsiz_savollar(), [])  # matnsiz savol «maqola yozing» ro'yxatiga tushmaydi
        # izohli rasm, bazada javob yo'q — savol tushunarli: odatdagidek mutaxassisga (yaqinda aytilgani uchun — belgi bilan)
        AgentTaklif.objects.all().delete()
        self.assertEqual(rasm_yubor(self.model(), caption='Kassada shu xato chiqdi')[0], [agent.YONALTIRDIM])

    @override_settings(OPENAI_API_KEY='', DEEPSEEK_API_KEY='sk-ds-KALIT')
    def test_deepseekda_ovoz_mutaxassisga(self):
        self.murojaat('Savolim bor')
        AgentTaklif.objects.all().delete()
        self.yuborilgan.clear()
        self.yubor(voice={'file_id': 'v', 'file_size': 900})
        self.assertFalse(AgentTaklif.objects.exists())
        # DeepSeek ovozni o'qimaydi — bot ovozni qabul qilmaydi: odam savolini yozadi (egaga ham uzatilmaydi)
        self.assertEqual(self.yuborilgan[-1][1], agent.tilda(agent.OVOZ_OCHIQ, None))
        self.assertFalse(self.chaqiruvlar('copyMessage'))

    def test_rejimni_almashtirish(self):
        self.assertIn("bot o'zi javob beradi", agent.holat_matni())
        self.bos(EGA_CHAT, 'e:ag_tasdiq')
        self.assertFalse(platforma_sozlama().agent_avto)
        self.assertIn('tasdiq rejimi', agent.holat_matni())


@KALIT
class SalomlashuvTests(AgentAsos):
    """«salom» / «rahmat» — savol emas: bot o'zi javob beradi, AI ga va egaga bormaydi (avtomatik rejimda)."""
    def setUp(self):
        super().setUp()
        platforma_sozlama().__class__.objects.filter(id=1).update(agent_avto=True)

    def test_salom_va_rahmat(self):
        # `salomlashuv` — endi faqat zaxira (AI ishlamaganda): oddiy holatda salom ham agentga boradi
        for matn, kutilgan in (('Assalomu alaykum!', agent.SALOM_JAVOBI), ('Katta rahmat aka', agent.RAHMAT_JAVOBI),
                               ("Xo‘p", agent.RAHMAT_JAVOBI)):
            self.assertEqual(agent.salomlashuv(matn), kutilgan)
        for savol in ('salom, PIN esimdan chiqdi', 'salom?', 'zakaz 15', 'sizga ham'):
            self.assertIsNone(agent.salomlashuv(savol))
        q = self.murojaat('Salom')
        self.assertEqual(AgentTaklif.objects.count(), 1)  # tayyor javob bilan ushlab qolinmadi — agent navbatida
        alik = 'Va alaykum assalom! Qanday yordam kerak?'
        self.urlopen.return_value = openai_javobi(json.dumps({'javob': None, 'manbalar': [], 'tushunarsiz': True, 'suhbat': alik}))
        self.api.reset_mock()
        agent.navbatni_ishla()
        self.assertEqual([kw['text'] for kw in self.chaqiruvlar('sendMessage') if kw['chat_id'] == SOTUVCHI_CHAT], [alik])
        self.assertEqual([kw['message_ids'] for kw in self.chaqiruvlar('deleteMessages')], [[q.ega_xabar_id]])  # egada turmaydi
        q.refresh_from_db()
        self.assertIsNotNone(q.javob_berildi)
        # AI ishlamayapti: salomga zaxira javob, egaga «javob bering» tushmaydi
        AgentTaklif.objects.all().delete()
        self.murojaat('Assalomu alaykum')
        self.urlopen.side_effect = urllib.error.URLError('x')
        self.api.reset_mock()
        with self.assertLogs('apps.notify.agent', level='WARNING'):
            agent.navbatni_ishla()
        self.assertEqual([kw['text'] for kw in self.chaqiruvlar('sendMessage') if kw['chat_id'] == SOTUVCHI_CHAT], [agent.SALOM_JAVOBI])

    def test_nima_qila_olasan_ga_tayyor_halol_javob(self):
        for matn in ('Nimalar qila olasan', 'Sen nima qila olasan?', 'Bot, nima ish qilasan?', 'Qanday yordam bera olasiz?',
                     'Что ты умеешь?', 'Нималар қила оласан'):
            self.assertEqual(agent.salomlashuv(matn), agent.imkoniyat_matni(), matn)
        for matn in ('Kassir nima qila oladi?', 'Zakazni nima qila olaman?', 'Mijoz kelmasa nima qila olasiz zakazni',
                     'Nima qila olasan zakaz 15 bilan'):
            self.assertIsNone(agent.salomlashuv(matn), matn)  # oddiy savol — AI ga boradi
        self.assertIn('zakaz ochmayman', agent.imkoniyat_matni())  # bot amal bajarmasligini ochiq aytadi
        with override_settings(OPENAI_API_KEY=''):
            self.assertNotIn('ovozli', agent.imkoniyat_matni())  # ovoz va rasm — faqat OpenAI kaliti bilan
        with override_settings(OPENAI_API_KEY='sk-test'):
            self.assertNotIn('ovozli', agent.imkoniyat_matni())  # ovozli xabar o'chirilgan (AGENT_OVOZ)
            self.assertIn('Skrinshotni', agent.imkoniyat_matni())
        with override_settings(OPENAI_API_KEY='sk-test', AGENT_OVOZ=True):
            self.assertIn('ovozli', agent.imkoniyat_matni())
        self.assertIn('bajara olmayman', agent.KORSATMA)  # «zakaz och» ga AI ham bajarmasligini aytadi
        for matn in ('Siz botmisiz?', 'Bu yerda menga odam javob beryaptimi yoki bot?', 'Sen robotmisan', 'Ты бот?'):
            self.assertEqual(agent.salomlashuv(matn), agent.BOT_EKANI, matn)
        for matn in ('Botda zakazni qanday topaman?', 'Bot xabar yubormayapti', 'Mijoz odam yubordi libosga'):
            self.assertIsNone(agent.salomlashuv(matn), matn)
        self.assertIn('/yordam ni bosing', agent.KORSATMA)  # qo'llab-quvvatlashdagi odamga «/yordam ga yozing» deyilmaydi

    def test_kirish_matni_bot_javob_berishini_aytadi(self):
        from . import yordam
        self.assertEqual(yordam.boshlash(SOTUVCHI_CHAT)[0][0], yordam.SAVOL_MATNI_BOT)
        platforma_sozlama().__class__.objects.filter(id=1).update(agent_avto=False)
        self.assertEqual(yordam.boshlash(SOTUVCHI_CHAT)[0][0], yordam.SAVOL_MATNI)
