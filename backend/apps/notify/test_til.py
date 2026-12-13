"""Telegram bot va Mini App — xodim profilidagi tilda (docs/TIL_TZ.md, 5-bosqich; apps/notify/til.py)."""
import json
from datetime import date
from unittest import mock

from django.test import TestCase, override_settings

from apps.bookings.tests import salon_yarat
from apps.tenants.models import Xodim, platforma_sozlama

from . import agent, bot_menyu, miniilova, services, telegram, til
from .models import Xabar

BOT = override_settings(TELEGRAM_BOT_TOKEN='123:TEST', TELEGRAM_BOT_NAME='weddy_test_bot')
RU_CHAT, UZ_CHAT, EGA_CHAT = 111, 333, 999


class MatnTest(TestCase):
    """Matn tarjimasi: butun xabar, qatorma-qator, andoza qiymatlari."""

    def test_ozbekcha_tegilmaydi(self):
        s = "Bekor qilinadigan narsa yo'q."
        self.assertEqual(til.matn(s, 'uz'), s)
        self.assertEqual(til.matn(s, 'ru'), 'Отменять нечего.')

    def test_kunlik_hisobot_qatorma_qator(self):
        s = ("Kunlik hisobot · 06.12.2026\nTushum: 1 500 000 so'm\n"
             "Dekabr rejasi: 25% (2 500 000 / 10 000 000 so'm), 11 kun qoldi\nYangi zakazlar: 3\nKassa: bugun smena ochilmagan")
        ru = til.matn(s, 'ru')
        self.assertEqual(ru.split('\n'), ['Ежедневный отчёт · 06.12.2026', 'Выручка: 1 500 000 сум',
                                          'План на декабрь: 25% (2 500 000 / 10 000 000 сум), осталось 11 дн.',
                                          'Новые заказы: 3', 'Касса: сегодня смена не открывалась'])

    def test_bir_qatorli_andoza_kop_qatorli_xabarni_yutmaydi(self):
        # «{nomlar} va yana {n} ta» butun haftalik xulosani bitta qiymat qilib olmasin
        s = "Yangi zakazlar: 4\nPushti (B-1), Ko'k (B-2) va yana 7 ta"
        self.assertEqual(til.matn(s, 'ru'), 'Новые заказы: 4\nPushti (B-1), Ko\'k (B-2) и ещё 7 шт.')

    def test_summalar_va_tolov_usuli(self):
        s = "  • Chilonzor — 1 500 000 so'm\nShundan naqdsiz: Terminal 300 000 so'm, Click 50 000 so'm"
        self.assertEqual(til.matn(s, 'ru'), "  • Chilonzor — 1 500 000 сум\n"
                                            "Из них безналичные: Терминал 300 000 сум, Click 50 000 сум")

    def test_ichma_ich_qiymat_va_yangi_qatorli_bolak(self):
        s = ("⏰ Zakaz #12 · Ali (+998901234567): L011 Atlas — 2 kun kechikmoqda, lekin «Qaytarildi» deb qabul "
             "qilinmagan.\nLibos qaytgan bo'lsa — tizimda qabul qiling; qaytmagan bo'lsa — mijoz bilan bog'laning.")
        ru = til.matn(s, 'ru')
        self.assertIn('L011 Atlas — просрочка 2 дн., но возврат не отмечен', ru)
        self.assertTrue(ru.endswith('свяжитесь с клиентом.'))
        self.assertEqual(til.matn("Qanday to'lash — pastdagi «💳 To'lov» tugmasida.", 'ru'),
                         'Как оплатить — кнопка «💳 Оплата» ниже.')

    def test_tugmalarda_faqat_yozuv(self):
        t = [[{'text': '✅ Keldi', 'callback_data': 'ot:5:k'}, {'text': '📋 Nusxa', 'copy_text': {'text': '8600'}}]]
        ru = til.tugmalar(t, 'ru')
        self.assertEqual(ru[0][0], {'text': '✅ Поступило', 'callback_data': 'ot:5:k'})
        self.assertEqual(ru[0][1]['copy_text'], {'text': '8600'})


@BOT
class XodimTiliTest(TestCase):
    def setUp(self):
        self.salon, self.sotuvchi, _ = salon_yarat()
        self.ru = Xodim.objects.create(salon=self.salon, ism='Rahbar RU', rol=Xodim.Rol.RAHBAR, telegram_id=RU_CHAT, til='ru')
        self.uz = Xodim.objects.create(salon=self.salon, ism='Rahbar UZ', rol=Xodim.Rol.RAHBAR, telegram_id=UZ_CHAT, til='uz')
        ps = platforma_sozlama()
        ps.telegram_chat_id = EGA_CHAT
        ps.save()
        self.ketgan = []  # (metod, params) — Bot API ga haqiqatda ketgan so'rovlar
        p = mock.patch.object(telegram, '_chaqir', side_effect=self._chaqir)
        p.start()
        self.addCleanup(p.stop)

    def _chaqir(self, req, timeout):
        self.ketgan.append((req.full_url.rsplit('/', 1)[1], json.loads(req.data)))
        return {'message_id': 1}

    def test_bitta_chaqiruv_har_rahbarga_oz_tilida(self):
        with mock.patch.object(services, '_yubor'):
            services.rahbarlarga(self.salon, 'kunlik_hisobot', "Yangi zakazlar: 3\nQaytarilgan: 1",
                                 [[{'text': '✅ Keldi', 'callback_data': 'ot:1:k'}]])
        ru, uz = Xabar.objects.get(xodim=self.ru), Xabar.objects.get(xodim=self.uz)
        self.assertEqual(ru.matn, 'Новые заказы: 3\nВозвращено: 1')
        self.assertEqual(ru.tugmalar, [[{'text': '✅ Поступило', 'callback_data': 'ot:1:k'}]])
        self.assertEqual(uz.matn, "Yangi zakazlar: 3\nQaytarilgan: 1")

    def test_suhbatda_faqat_shu_chatga_ketgan_matn_ogiriladi(self):
        with til.suhbatda(RU_CHAT):
            telegram.api('sendMessage', chat_id=RU_CHAT, text="Bekor qilinadigan narsa yo'q.")
            telegram.api('sendMessage', chat_id=EGA_CHAT, text="Bekor qilinadigan narsa yo'q.")
            telegram.api('answerCallbackQuery', callback_query_id='1', text='Saqlandi')
        self.assertEqual([p.get('text') for _, p in self.ketgan], ['Отменять нечего.', "Bekor qilinadigan narsa yo'q.",
                                                                   'Сохранено'])
        self.ketgan.clear()
        telegram.api('sendMessage', chat_id=RU_CHAT, text="Bekor qilinadigan narsa yo'q.")  # suhbatdan tashqari — tegilmaydi
        self.assertEqual(self.ketgan[0][1]['text'], "Bekor qilinadigan narsa yo'q.")

    def test_chat_tili(self):
        self.assertEqual(til.chat_tili(RU_CHAT), 'ru')
        self.assertEqual(til.chat_tili(UZ_CHAT), 'uz')
        self.assertEqual(til.chat_tili(EGA_CHAT), 'uz')  # platforma egasi — doim o'zbekcha
        self.assertEqual(til.chat_tili(555), 'uz')        # begona akkaunt

    def test_ruscha_chek_sorovi_taniladi(self):
        (uz, belgi), = bot_menyu.chek_tugma(RU_CHAT, f'tc:{self.ru.id}')
        ru = til.matn(uz, 'ru')
        self.assertTrue(ru.startswith('🧾 Отправьте чек'))
        self.assertIn(f'Салон: {self.salon.nomi}', ru)
        self.assertTrue(bot_menyu.chek_sorovimi(ru))
        self.assertTrue(bot_menyu.chek_sorovimi(uz))
        self.assertFalse(bot_menyu.chek_sorovimi('Salom'))

    def test_mini_app_javobi_va_holati(self):
        r = miniilova._javob({'javob': 'Chatga qayting va savolingizni yozing.', 'ok': 1}, 'ru')
        self.assertEqual(r.data, {'javob': 'Вернитесь в чат и напишите свой вопрос.', 'ok': 1})
        self.assertTrue(r.til_tayyor)
        r = miniilova._javob({'detail': 'Topilmadi', '_status': 404}, 'uz')
        self.assertEqual((r.status_code, r.data), (404, {'detail': 'Topilmadi'}))
        h = miniilova.xodim_holati(self.ru, 'ru')
        self.assertTrue(any(n != uz for (_, n, *_), (_, uz, *_) in zip(h['sozlama']['g'],
                                                                      miniilova.xodim_holati(self.uz)['sozlama']['g'])))

    def test_agent_tili_xabardan_aniqlanmasa_profildan(self):
        self.assertEqual(agent.chat_tili(RU_CHAT), 'ru')
        self.assertEqual(agent.chat_tili(UZ_CHAT), 'uz')
        self.assertIsNone(agent.chat_tili(555))  # profil tili yo'q — ikki tilda

    def test_kunlik_hisobot_matni_ozgarmadi(self):
        from .management.commands.kunlik_hisobot import kunlik_matn
        matn = kunlik_matn(self.salon, date(2026, 12, 6))
        self.assertTrue(matn.startswith("Kunlik hisobot · 06.12.2026\nTushum: 0 so'm\nYangi zakazlar: 0\n"))
        self.assertTrue(til.matn(matn, 'ru').startswith('Ежедневный отчёт · 06.12.2026\nВыручка: 0 сум\n'))
