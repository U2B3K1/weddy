"""Bot menyusi, zakaz qidiruvi, yangi zakaz xabari va yangi tugmalar (apps/notify/bot_menyu.py)."""
from datetime import time, timedelta
from unittest import mock

from django.test import TestCase, override_settings
from django.utils import timezone

from apps.bookings.tests import libos_yarat, salon_yarat
from apps.cash.models import Tolov
from apps.cash.services import smena_ochish, tolov_qabul
from apps.finance.models import Xarajat
from apps.finance.services import xarajat_kiritish
from apps.orders.models import ZakazTarixi
from apps.orders.services import zakaz_yaratish
from apps.orders.views_royxat import eslatmalar
from apps.tenants.models import (Ariza, ObunaTolovi, Salon, SalonSozlamalari, Tarif, Xodim, platforma_sozlama,
                                 sozlama)

from . import bot_menyu, services, telegram
from .management.commands.eslatmalarni_yuborish import eslatmalarni_yoz, primerka_eslatmalari
from .management.commands.telegram_bot import yangilanishni_ishla
from .models import Xabar

BOT = override_settings(TELEGRAM_BOT_TOKEN='123:TEST', TELEGRAM_BOT_NAME='weddy_test_bot')
RAHBAR_CHAT, SOTUVCHI_CHAT, EGA_CHAT = 111, 222, 999


@BOT
class Base(TestCase):
    def setUp(self):
        self.salon, self.malika, self.kat = salon_yarat()
        Xodim.objects.filter(id=self.malika.id).update(telegram_id=SOTUVCHI_CHAT)
        self.malika.refresh_from_db()
        self.rahbar = Xodim.objects.create(salon=self.salon, ism='Rahbar', rol=Xodim.Rol.RAHBAR, telegram_id=RAHBAR_CHAT)
        self.libos = libos_yarat(self.salon, self.kat, 'A12', ijara_narxi=2_000_000)
        self.yuborilgan = []  # (chat, matn, tugmalar, kw)
        p = mock.patch.object(telegram, 'xabar_yubor', side_effect=lambda chat, matn, tugmalar=None, **kw:
                              self.yuborilgan.append((chat, matn, tugmalar, kw)))
        p.start()
        self.addCleanup(p.stop)
        p = mock.patch.object(telegram, 'api')
        self.api = p.start()
        self.addCleanup(p.stop)
        self.dan = timezone.localdate() + timedelta(days=20)

    def zakaz(self, dan=None, telefon='+998901234567', fio='Dilnoza'):
        dan = dan or self.dan
        with self.captureOnCommitCallbacks(execute=True):
            return zakaz_yaratish(salon=self.salon, xodim=self.malika, telefon=telefon, fio=fio, olib_ketish=dan,
                                  qaytarish=dan + timedelta(days=2), libos_idlari=[self.libos.id])

    def yoz(self, chat, matn):
        self.yuborilgan.clear()
        return yangilanishni_ishla({'message': {'text': matn, 'chat': {'id': chat, 'type': 'private'}}})

    def bos(self, chat, data):
        self.yuborilgan.clear()
        return yangilanishni_ishla({'callback_query': {'id': '1', 'from': {'id': chat}, 'data': data}})

    def matnlar(self):
        return '\n---\n'.join(m for _, m, _, _ in self.yuborilgan)


class YangiZakazTests(Base):
    def test_sotuvchi_va_rahbarga_ovozsiz_toliq_malumot(self):
        z = self.zakaz()
        xabarlar = Xabar.objects.filter(tur='yangi_zakaz')
        self.assertEqual({x.xodim_id for x in xabarlar}, {self.malika.id, self.rahbar.id})
        m = xabarlar[0].matn
        for qism in ('Yangi zakaz', f'Zakaz #{z.raqam}', 'Dilnoza', '+998901234567', 'Libos A12 (A12)',
                     f'{self.dan:%d.%m.%Y}', "Jami 2 000 000 so'm", 'Sotuvchi: Malika'):
            self.assertIn(qism, m)
        services.kutayotganlarni_yubor()  # navbatdan — zakaz saqlash Telegramni kutmaydi
        self.assertEqual({c for c, *_ in self.yuborilgan}, {RAHBAR_CHAT, SOTUVCHI_CHAT})
        self.assertTrue(all(kw.get('jim') for *_, kw in self.yuborilgan))

    def test_rahbarning_ozi_olsa_bitta_xabar_va_xato_zakazni_buzmaydi(self):
        with self.captureOnCommitCallbacks(execute=True):
            zakaz_yaratish(salon=self.salon, xodim=self.rahbar, telefon='+998901', olib_ketish=self.dan,
                           qaytarish=self.dan, libos_idlari=[self.libos.id])
        self.assertEqual(set(Xabar.objects.filter(tur='yangi_zakaz').values_list('xodim_id', flat=True)),
                         {self.rahbar.id, self.malika.id})  # arxiv: rahbar va salonning barcha sotuvchilari
        boshqa = libos_yarat(self.salon, self.kat, 'B1', ijara_narxi=1_000_000)
        with mock.patch.object(bot_menyu, 'zakaz_matni', side_effect=RuntimeError('x')), self.assertLogs(level='ERROR'), \
                self.captureOnCommitCallbacks(execute=True):
            z = zakaz_yaratish(salon=self.salon, xodim=self.malika, telefon='+998902', olib_ketish=self.dan,
                               qaytarish=self.dan, libos_idlari=[boshqa.id])
        self.assertTrue(z.id)


class MenyuTests(Base):
    def test_rolga_qarab_klaviatura(self):
        # egasi, 2026-11-28: «Bugun» kerak emas (hisobot o'zi keladi), qarorlar o'z vaqtida xabar bo'lib keladi; kassa qoladi
        def nomlar(chat):
            kl = bot_menyu.klaviatura(chat)
            return [t['text'] for qator in kl['keyboard'] for t in qator] if kl else []
        self.assertEqual(nomlar(RAHBAR_CHAT), ['💰 Kassa', '⚙️ Sozlamalar', '💬 Yordam'])
        self.assertEqual(nomlar(SOTUVCHI_CHAT), ['⚙️ Sozlamalar', '💬 Yordam'])
        kassir = Xodim.objects.create(salon=self.salon, ism='Kassir', rol=Xodim.Rol.KASSIR, telegram_id=444)
        self.assertEqual(nomlar(kassir.telegram_id), ['⚙️ Sozlamalar', '💬 Yordam'])  # egasi: «kassirga kassa shart emas»
        self.yoz(kassir.telegram_id, '💰 Kassa')
        self.assertIn('rolingiz uchun emas', self.matnlar())
        self.assertIn('ruxsat etilmagan', self.bos(kassir.telegram_id, f'm:{kassir.id}:kassa'))
        self.assertEqual(nomlar(555), [])
        s = platforma_sozlama()
        s.telegram_chat_id = EGA_CHAT
        s.save()
        # egasi, 2026-11-28: «Platforma ni bosganda chiqadigan tugmalarni Platforma tugmasi o'rniga qo'y»; «Yordam» egada yo'q
        self.assertEqual(nomlar(EGA_CHAT), ['🏪 Salonlar', '🩺 Holat', "📨 So'rovlar", '🧾 Tekshirish kerak', '⏳ Yaqin 7 kun',
                                            '⚠️ Muddati tugagan', "💳 To'lov ma'lumoti"])

    def test_ega_menyusi_har_bolim_alohida_tugma(self):
        s = platforma_sozlama()
        s.telegram_chat_id = EGA_CHAT
        s.save()
        Ariza.objects.create(ism='Nodira', telefon='+998901112233', salon_nomi='Gulnoz')
        kutilgan = {'🏪 Salonlar': 'Salonni tanlang', '🩺 Holat': 'Tekshirildi', "📨 So'rovlar": 'Nodira · +998901112233',
                    '🧾 Tekshirish kerak': "Tekshirilishi kerak bo'lgan to'lov yo'q", '⏳ Yaqin 7 kun': 'Yaqin 7 kunda',
                    '⚠️ Muddati tugagan': 'Muddati tugagan', "💳 To'lov ma'lumoti": "💳 To'lov ma'lumoti"}
        self.assertEqual(list(kutilgan), list(bot_menyu.EGA_TUGMALARI))
        for yorliq, matn in kutilgan.items():
            self.assertTrue(bot_menyu.menyu_tugmasimi(yorliq), yorliq)
            self.yoz(EGA_CHAT, yorliq)
            self.assertIn(matn, self.matnlar(), yorliq)
            self.yoz(RAHBAR_CHAT, yorliq)  # ega bo'lmagan akkauntga platforma ma'lumoti chiqmaydi
            self.assertNotIn(matn, self.matnlar(), yorliq)
        self.yoz(EGA_CHAT, '🏢 Platforma')  # eski yagona tugma: umumiy xabar va yangi menyu
        self.assertIn('Salonlar: 1 ta', self.yuborilgan[0][1])
        self.assertIn('🏪 Salonlar', [t['text'] for q in self.yuborilgan[-1][3]['klaviatura']['keyboard'] for t in q])

    def test_yordam_tugmasi_yozishmani_ochadi(self):
        from . import yordam
        from .models import YordamRejimi
        s = platforma_sozlama()
        s.telegram_chat_id = EGA_CHAT
        s.save()
        self.assertTrue(bot_menyu.menyu_tugmasimi('💬 Yordam'))
        self.yoz(SOTUVCHI_CHAT, '💬 Yordam')
        self.assertIn(self.matnlar(), (yordam.SAVOL_MATNI, yordam.SAVOL_MATNI_BOT))  # /yordam bilan bir xil kirish matni
        self.assertTrue(YordamRejimi.objects.filter(chat_id=SOTUVCHI_CHAT).exists())
        self.yoz(SOTUVCHI_CHAT, '💬 Yordam')  # rejimda qayta bosilsa — rejim uzilmaydi
        self.assertNotIn('rejimi tugadi', self.matnlar())
        self.assertTrue(YordamRejimi.objects.filter(chat_id=SOTUVCHI_CHAT).exists())

    def test_start_menyuni_chiqaradi_begonaga_yoq(self):
        self.yoz(RAHBAR_CHAT, '/start')
        self.assertTrue(self.yuborilgan[0][3]['klaviatura'])
        self.yoz(555, '/start')
        self.assertIn('Telegramni ulash', self.yuborilgan[0][1])
        self.assertIsNone(self.yuborilgan[0][3]['klaviatura'])
        self.yoz(555, '125')  # begona zakaz qidira olmaydi
        self.assertIn('Telegramni ulash', self.matnlar())

    def test_sotuvchi_rahbar_bolimini_ola_olmaydi(self):
        self.yoz(SOTUVCHI_CHAT, '💰 Kassa')
        self.assertIn('rolingiz uchun emas', self.matnlar())
        self.assertIn('ruxsat etilmagan', self.bos(SOTUVCHI_CHAT, f'm:{self.rahbar.id}:kassa'))
        self.assertIn('ruxsat etilmagan', self.bos(SOTUVCHI_CHAT, f'm:{self.malika.id}:kassa'))
        self.assertIn('ruxsat etilmagan', self.bos(SOTUVCHI_CHAT, f'm:{self.malika.id}:tolov'))

    def test_kassa_tugmasi(self):
        self.yoz(RAHBAR_CHAT, '💰 Kassa')
        self.assertIn('Kassa yopiq', self.matnlar())
        smena_ochish(salon=self.salon, xodim=self.malika, boshlangich_qoldiq=50_000)
        bugun = timezone.localdate()
        z = self.zakaz(dan=bugun)
        tolov_qabul(salon=self.salon, xodim=self.malika, tur=Tolov.Tur.AVANS, summa=300_000, zakaz=z)
        tolov_qabul(salon=self.salon, xodim=self.malika, tur=Tolov.Tur.QOLDIQ, summa=700_000, zakaz=z, usul=Tolov.Usul.OTKAZMA)
        for chaqir in (lambda: self.yoz(RAHBAR_CHAT, '💰 Kassa'), lambda: self.bos(RAHBAR_CHAT, f'm:{self.rahbar.id}:kassa')):
            chaqir()
            m = self.matnlar()
            self.assertIn('smena ochiq (Malika)', m)
            self.assertIn("Kassadagi naqd (hisob bo'yicha): 350 000 so'm", m)
            self.assertIn("O'tkazma: 700 000 so'm", m)
            self.assertNotIn('Dilnoza', m)  # kassa — faqat pul; zakaz va mijoz ko'rsatilmaydi

    def test_olingan_bolimlar_tushuntirish_va_yangi_menyu(self):
        z = self.zakaz(dan=timezone.localdate())
        for chat, yorliq in ((RAHBAR_CHAT, '📊 Bugun'), (RAHBAR_CHAT, '✅ Qarorlar'), (RAHBAR_CHAT, '✅ Qaror kutmoqda'),
                             (RAHBAR_CHAT, '📅 Ertaga'), (SOTUVCHI_CHAT, '📊 Bugun'), (SOTUVCHI_CHAT, '🎁 Bonusim')):
            self.yoz(chat, yorliq)
            chat_id, m, _, kw = self.yuborilgan[-1]
            self.assertIn('olib tashlandi', m, yorliq)
            self.assertIn('Qaroringiz kerak', m)  # javobsiz qolgan so'rovlar qayerda — aytiladi
            for sir in ('Dilnoza', f'#{z.raqam}', 'Tushum', 'Kassada naqd'):
                self.assertNotIn(sir, m, yorliq)
            self.assertNotIn(yorliq, [t['text'] for q in kw['klaviatura']['keyboard'] for t in q])  # eski menyu almashadi
            self.assertTrue(bot_menyu.menyu_tugmasimi(yorliq))  # savol bo'lib yordamchiga ketmaydi
        for amal in ('bugun', 'ertaga', 'qaror'):  # eski «📊 Bugun» xabari ostidagi tugmalar
            self.assertIn('olib tashlandi', self.bos(RAHBAR_CHAT, f'm:{self.rahbar.id}:{amal}'), amal)
        for nom in ('_bugun', '_qaror', '_ertaga', 'bugun_xabari'):
            self.assertFalse(hasattr(bot_menyu, nom), nom)

    def test_ilovadagi_bugun_matni_va_bonus(self):
        # sotuvchi va kassirning bugungi ishlari — Telegram ichidagi «Libosa» ilovasida (botda emas)
        z = self.zakaz(dan=timezone.localdate())
        m = bot_menyu.bugun_matni(self.malika)
        self.assertIn(f'Bugun olib ketiladi (1):\n#{z.raqam} · Dilnoza · +998901234567', m)
        self.assertNotIn('Bonus', m)                                             # bonus o'chiq — qator yo'q
        sozlama(self.salon)
        SalonSozlamalari.objects.filter(salon=self.salon).update(sotuvchi_bonusi=True, bonus_foiz=5)
        self.assertIn("hozircha yo'q", bot_menyu.bugun_matni(self.malika))

    def test_bir_nechta_salon_tanlash(self):
        salon2, _, _ = salon_yarat('ikkinchi')
        r2 = Xodim.objects.create(salon=salon2, ism='Rahbar', rol=Xodim.Rol.RAHBAR, telegram_id=RAHBAR_CHAT)
        self.yoz(RAHBAR_CHAT, '💰 Kassa')                       # 4 tagacha salon — hammasi birdaniga, har biri o'z xabarida
        self.assertEqual(len(self.yuborilgan), 2)
        self.assertIn(f'{salon2.nomi}\nKassa yopiq', self.matnlar())            # qaysi salon kassasi ekani ko'rinadi
        self.assertIn(f'{self.salon.nomi}\nKassa yopiq', self.matnlar())
        self.assertIn('Kassa yopiq', self.bos(RAHBAR_CHAT, f'm:{r2.id}:kassa'))
        with mock.patch.object(bot_menyu, 'KOP_SALON_MAKS', 1):  # ko'p salon — «Qaysi salon?»
            self.yoz(RAHBAR_CHAT, '💰 Kassa')
        chat, matn, tugmalar, _ = self.yuborilgan[0]
        self.assertEqual(matn, 'Qaysi salon?')
        self.assertEqual({t[0]['callback_data'] for t in tugmalar}, {f'm:{self.rahbar.id}:kassa', f'm:{r2.id}:kassa'})
        # bloklangan salon menyuda yo'q
        Salon.objects.filter(id=salon2.id).update(holat=Salon.Holat.BLOKLANGAN)
        self.yoz(RAHBAR_CHAT, '💰 Kassa')
        self.assertEqual(len(self.yuborilgan), 1)


class QidiruvYoqTests(Base):
    """Bot zakaz va liboslarni qidirmaydi (egasi, 2026-11-28: «qidiruv kerak emas, bot salon ma'lumotini o'qimaydi,
    nimani qayerdan topishni tushuntiradi»): raqam, telefon yoki «A12 25.11» ga — ilovada qayerdan ko'rish."""
    def test_raqam_telefon_va_libos_kodiga_malumot_chiqmaydi(self):
        z = self.zakaz()
        for q in (str(z.raqam) * 2, '1234567', '+998 90 123-45-67', 'A12 25.11', f'A12 {self.dan:%d.%m.%Y}',
                  'Dilnoza +998901234567', "👗 Libos bo'shmi?", '🔍 Zakaz qidirish'):
            self.yoz(SOTUVCHI_CHAT, q)
            m = self.matnlar()
            self.assertIn('qidirmayman', m, q)
            self.assertIn('Bandlik kalendari', m, q)  # qayerdan ko'rish aytiladi
            for sir in ('Zakaz #', '+998901234567', 'Dilnoza ·', 'Libos A12', 'band', "bo'sh,"):
                self.assertNotIn(sir, m, q)  # salon ma'lumoti (zakaz, mijoz, libos bandligi) chiqmaydi
        for q in ('dilno', 'yoq-bunday', f'#{z.raqam}'):  # yordamchi o'chiq: erkin matnga — qisqa yo'l-yo'riq
            self.yoz(SOTUVCHI_CHAT, q)
            self.assertEqual(self.matnlar(), bot_menyu.ERKIN_MATN, q)
        self.assertFalse(hasattr(bot_menyu, 'zakaz_qidir') or hasattr(bot_menyu, 'libos_bandligi'))
        self.assertNotIn('raqamini', bot_menyu.START_MATNI)  # /start endi «zakaz raqamini yozing» demaydi

    def test_qidiruvga_oxshash_matn_shakli(self):
        for q in ('125', '901234567', '+998 (90) 123-45-67', 'A12 25.11', 'A12 25.11-27.11', 'Dilnoza +998901234567'):
            self.assertTrue(bot_menyu.qidiruv_shaklimi(q), q)
        for q in ('Zakaz 125 ochilmayapti', 'Mijoz 901234567 raqamiga SMS bormadi, nima qilay?', 'Madina', 'Kassa yopilmayapti', ''):
            self.assertFalse(bot_menyu.qidiruv_shaklimi(q), q)


class TugmaTests(Base):
    def setUp(self):
        super().setUp()
        smena_ochish(salon=self.salon, xodim=self.malika, boshlangich_qoldiq=500_000)  # sotuvchi xarajati kassadan

    def test_xarajat_tasdiqlash_va_rad(self):
        with self.captureOnCommitCallbacks(execute=True):
            x = xarajat_kiritish(salon=self.salon, xodim=self.malika, modda='boshqa', summa=40_000, izoh='choy')
        chat, matn, tugmalar, _ = self.yuborilgan[-1]
        self.assertEqual(chat, RAHBAR_CHAT)
        self.assertIn("Malika xarajat kiritdi", matn)
        self.assertIn("40 000 so'm", matn)
        self.assertEqual([t['callback_data'] for t in tugmalar[0]], [f'xr:{x.id}:t', f'xr:{x.id}:r'])
        self.assertIn('faqat shu salon rahbariga', self.bos(SOTUVCHI_CHAT, f'xr:{x.id}:t'))
        self.assertEqual(self.bos(RAHBAR_CHAT, f'xr:{x.id}:t'), "Tasdiqlandi: 40 000 so'm.")
        x.refresh_from_db()
        self.assertEqual((x.holat, x.tasdiqlagan_id), (Xarajat.Holat.TASDIQLANDI, self.rahbar.id))
        self.assertIn('allaqachon', self.bos(RAHBAR_CHAT, f'xr:{x.id}:r'))

    def test_qaror_sorovi_oz_vaqtida_keladi_royxat_yoq(self):
        # egasi, 2026-11-28: «Qarorlar ham o'z vaqtida xabar bo'lib kelsin» — so'rov yozilgan paytda tugmasi bilan boradi
        with self.captureOnCommitCallbacks(execute=True):
            x = xarajat_kiritish(salon=self.salon, xodim=self.malika, modda='boshqa', summa=40_000)
        chat, matn, tugmalar, _ = self.yuborilgan[-1]
        self.assertEqual((chat, tugmalar[0][0]['callback_data']), (RAHBAR_CHAT, f'xr:{x.id}:t'))
        self.yoz(RAHBAR_CHAT, '✅ Qaror kutmoqda')  # eski menyu tugmasi: ro'yxat qayta chiqmaydi — qayerdan ko'rish aytiladi
        self.assertIn('Qaroringiz kerak', self.matnlar())
        self.assertNotIn('xr:', str(self.yuborilgan))

    def test_pin_blokdan_chiqarish(self):
        self.malika.bloklangan_gacha = timezone.now() + timedelta(minutes=15)
        self.malika.save()
        self.assertIn('faqat shu salon rahbariga', self.bos(SOTUVCHI_CHAT, f'pb:{self.malika.id}'))
        self.assertEqual(self.bos(RAHBAR_CHAT, f'pb:{self.malika.id}'), 'Malika blokdan chiqarildi.')
        self.malika.refresh_from_db()
        self.assertFalse(self.malika.bloklangan)
        self.assertIn('bloklanmagan', self.bos(RAHBAR_CHAT, f'pb:{self.malika.id}'))

    def test_eslatma_boglandim(self):
        bugun = timezone.localdate()
        z = self.zakaz(dan=bugun + timedelta(days=1))
        self.assertGreater(eslatmalarni_yoz(bugun), 0)
        x = Xabar.objects.filter(tur='eslatma', xodim=self.malika).first()
        self.assertEqual(x.tugmalar[0][0]['callback_data'], f'bg:{z.id}:olib_ketish_ertaga')
        self.assertIn('Zakaz topilmadi', self.bos(555, f'bg:{z.id}:olib_ketish_ertaga'))
        self.assertIn("Malika bog'landi", self.bos(SOTUVCHI_CHAT, f'bg:{z.id}:olib_ketish_ertaga'))
        self.assertTrue(next(e for e in eslatmalar(self.salon, bugun) if e['zakaz_id'] == z.id)['boglangan'])
        self.assertIn('Allaqachon', self.bos(RAHBAR_CHAT, f'bg:{z.id}:olib_ketish_ertaga'))
        self.assertEqual(ZakazTarixi.objects.filter(zakaz=z, harakat='boglandi').count(), 1)


class EgaTests(Base):
    def setUp(self):
        super().setUp()
        s = platforma_sozlama()
        s.telegram_chat_id = EGA_CHAT
        s.save()

    def test_ariza_boglandim(self):
        a = Ariza.objects.create(ism='Ali', telefon='+998901112233', salon_nomi='Yangi salon')
        services.platforma_arizasi(a)
        chat, matn, tugmalar, _ = self.yuborilgan[-1]
        self.assertEqual((chat, tugmalar[0][0]['callback_data']), (EGA_CHAT, f'ar:{a.id}'))
        self.assertIn('faqat platforma egasiga', self.bos(RAHBAR_CHAT, f'ar:{a.id}'))
        self.assertIn("Bog'lanildi", self.bos(EGA_CHAT, f'ar:{a.id}'))
        a.refresh_from_db()
        self.assertTrue(a.korilgan)

    def test_salonlar_va_holat(self):
        bugun = timezone.localdate()
        Salon.objects.filter(id=self.salon.id).update(obuna_tugaydi=bugun + timedelta(days=2), rahbar_telefon='+998900000001')
        self.yoz(EGA_CHAT, '🏢 Platforma')
        m = self.matnlar()
        self.assertIn('Salonlar: 1 ta', m)
        self.assertIn('Holat: hammasi joyida', m)
        self.assertIn('Yaqin 7 kunda tugaydi: 1', m)
        self.bos(EGA_CHAT, 'e:ob_yaqin')
        self.assertIn('EZAZ — obuna', self.matnlar())
        self.assertIn('2 kun qoldi · +998900000001', self.matnlar())
        self.bos(EGA_CHAT, 'e:holat')
        self.assertIn('Zaxira nusxa: hali yuborilmagan', self.matnlar())
        self.assertIn("Bot jarayoni: hali ma'lumot yo'q", self.matnlar())
        self.assertEqual(self.yuborilgan[-1][2][0][0]['callback_data'], 'e:holat')
        self.yoz(RAHBAR_CHAT, '🏢 Platforma')  # ega bo'lmagan akkauntga — zakaz qidiruvi sifatida
        self.assertNotIn('Salonlar: 1 ta', self.matnlar())

    def test_obuna_eslatmasi_salon_rahbariga_avtomatik_boradi(self):
        bugun = timezone.localdate()
        self.assertEqual(bot_menyu.obuna_ogohlantirishi(bugun, time(10, 0)), 0)  # muddati yaqin salon yo'q
        Salon.objects.filter(id=self.salon.id).update(sinov_tugaydi=bugun + timedelta(days=3))
        self.assertEqual(bot_menyu.obuna_ogohlantirishi(bugun, time(8, 0)), 0)   # erta
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(bot_menyu.obuna_ogohlantirishi(bugun, time(10, 0)), 1)
        rahbarga = [m for c, m, *_ in self.yuborilgan if c == RAHBAR_CHAT]
        self.assertEqual(len(rahbarga), 1)
        self.assertIn('EZAZ: sinov muddati', rahbarga[0])
        self.assertIn('3 kun qoldi', rahbarga[0])
        self.assertFalse([m for c, m, *_ in self.yuborilgan if c == SOTUVCHI_CHAT])  # faqat rahbarga
        egaga = [m for c, m, *_ in self.yuborilgan if c == EGA_CHAT]
        self.assertEqual(len(egaga), 1)
        self.assertIn('rahbarga eslatma yuborildi', egaga[0])
        self.yuborilgan.clear()
        self.assertEqual(bot_menyu.obuna_ogohlantirishi(bugun, time(15, 0)), 0)  # shu kuni takrorlanmaydi
        self.assertEqual(bot_menyu.obuna_ogohlantirishi(bugun + timedelta(days=1), time(10, 0)), 0)  # 2 kun qolganda yo'q
        self.assertEqual(self.yuborilgan, [])

    def test_obuna_eslatma_kunlari_va_matnlari(self):
        bugun = timezone.localdate()
        kutilgan = {3: '3 kun qoldi', 1: '1 kun qoldi', 0: 'bugun tugaydi', -1: 'yana 6 kun odatdagidek', -7: "Ertadan salon «faqat ko'rish»"}
        for qolgan in (5, 3, 2, 1, 0, -1, -3, -7, -8):
            Salon.objects.filter(id=self.salon.id).update(obuna_tugaydi=bugun + timedelta(days=qolgan), sinov_tugaydi=None)
            self.yuborilgan.clear()
            with self.captureOnCommitCallbacks(execute=True):
                soni = bot_menyu.obuna_ogohlantirishi(bugun, time(10, 0))
            self.assertEqual(soni, 1 if qolgan in kutilgan else 0, qolgan)
            if qolgan in kutilgan:
                self.assertIn(kutilgan[qolgan], next(m for c, m, *_ in self.yuborilgan if c == RAHBAR_CHAT), qolgan)

    def test_rahbar_telegramsiz_bolsa_egaga_ozingiz_boglaning(self):
        bugun = timezone.localdate()
        Xodim.objects.filter(id=self.rahbar.id).update(telegram_id=None)
        Salon.objects.filter(id=self.salon.id).update(obuna_tugaydi=bugun + timedelta(days=1), rahbar_telefon='+998900000001')
        bot_menyu.obuna_ogohlantirishi(bugun, time(10, 0))
        egaga = [m for c, m, *_ in self.yuborilgan if c == EGA_CHAT]
        self.assertIn("rahbar Telegramga ulanmagan — o'zingiz bog'laning (+998900000001)", egaga[0])

    def test_me_obuna_qolgan_kun(self):
        from rest_framework.test import APIClient

        from apps.tenants.auth import make_staff_token
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION='Bearer ' + make_staff_token(self.rahbar))
        bugun = timezone.localdate()
        for kun, kutilgan in ((10, None), (3, 3), (0, 0), (-1, None)):
            Salon.objects.filter(id=self.salon.id).update(obuna_tugaydi=bugun + timedelta(days=kun))
            self.assertEqual(c.get('/api/auth/me/').data['obuna_qolgan_kun'], kutilgan, kun)


class TolovTests(Base):
    """Obuna to'lovi: ega botda to'lov ma'lumotini kiritadi, rahbar «To'lov» bo'limida ko'radi va «To'ladim» deydi."""

    def setUp(self):
        super().setUp()
        from django.core.cache import cache
        cache.clear()  # «To'ladim» kuniga bir marta — testlar bir-biriga ta'sir qilmasin
        s = platforma_sozlama()
        s.telegram_chat_id = EGA_CHAT
        s.save()
        self.bugun = timezone.localdate()
        tarif = Tarif.objects.create(nomi='Standart-test', oylik_narx=300_000)
        Salon.objects.filter(id=self.salon.id).update(obuna_tugaydi=self.bugun + timedelta(days=1), tarif=tarif,
                                                      rahbar_telefon='+998900000001')

    def javob_yoz(self, chat, matn, javobga):
        self.yuborilgan.clear()
        return yangilanishni_ishla({'message': {'text': matn, 'chat': {'id': chat, 'type': 'private'},
                                                'reply_to_message': {'text': javobga}}})

    def test_ega_kiritadi_ozgartiradi_ochiradi(self):
        self.bos(EGA_CHAT, 'e:tolov')
        chat, matn, tugmalar, _ = self.yuborilgan[-1]
        self.assertIn('Hali kiritilmagan', matn)
        self.assertEqual([t['callback_data'] for q in tugmalar for t in q], ['e:tolov_yoz'])
        self.bos(EGA_CHAT, 'e:tolov_yoz')
        chat, sorov, _, kw = self.yuborilgan[-1]  # javob so'rovi: force_reply bilan
        self.assertTrue(sorov.startswith(bot_menyu.TOLOV_SORAV))
        self.assertTrue(kw['klaviatura']['force_reply'])
        self.javob_yoz(EGA_CHAT, 'Karta: 8600 1234 5678 9012\nAliyev A.\nTel: +998901112233', sorov)
        self.assertIn('Saqlandi', self.matnlar())
        self.assertEqual(platforma_sozlama().tolov_malumoti, 'Karta: 8600 1234 5678 9012\nAliyev A.\nTel: +998901112233')
        self.bos(EGA_CHAT, 'e:tolov')
        chat, matn, tugmalar, _ = self.yuborilgan[-1]
        self.assertIn('8600 1234 5678 9012', matn)
        self.assertEqual([t['callback_data'] for q in tugmalar for t in q], ['e:tolov_yoz', 'e:tolov_och'])
        self.yoz(EGA_CHAT, '/tolov Yangi matn')  # zaxira yo'l
        self.assertEqual(platforma_sozlama().tolov_malumoti, 'Yangi matn')
        self.bos(EGA_CHAT, 'e:tolov_och')
        self.assertEqual(platforma_sozlama().tolov_malumoti, '')

    def test_notogri_kiritish_saqlanmaydi(self):
        sorov = bot_menyu.TOLOV_SORAV + '.'
        self.javob_yoz(EGA_CHAT, '🩺 Holat', sorov)  # javob rejimida menyu tugmasi bosildi — bu ma'lumot emas
        self.assertIn('Zaxira nusxa', self.matnlar())
        self.javob_yoz(EGA_CHAT, 'x' * (bot_menyu.TOLOV_MAKS + 1), sorov)
        self.assertIn('juda uzun', self.matnlar())
        self.javob_yoz(RAHBAR_CHAT, 'Karta: 1111', sorov)  # ega emas — oddiy qidiruv sifatida ketadi
        self.yoz(RAHBAR_CHAT, '/tolov Karta: 2222')
        self.assertIn('faqat platforma egasiga', self.bos(RAHBAR_CHAT, 'e:tolov_yoz'))
        self.bos(RAHBAR_CHAT, 'e:tolov_och')
        self.assertEqual(platforma_sozlama().tolov_malumoti, '')

    def test_rahbar_tolov_bolimi(self):
        self.bos(RAHBAR_CHAT, f'm:{self.rahbar.id}:tolov')
        chat, matn, tugmalar, _ = self.yuborilgan[-1]
        self.assertIn(f'Obuna {self.bugun + timedelta(days=1):%d.%m.%Y} gacha — 1 kun qoldi', matn)
        self.assertIn("Tarif: Standart-test — oyiga 300 000 so'm", matn)
        self.assertIn('hali kiritilmagan', matn)
        self.assertIsNone(tugmalar)  # qayerga to'lash noma'lum — «To'ladim» ham yo'q
        s = platforma_sozlama()
        s.tolov_malumoti = 'Karta: 8600 1234'
        s.save()
        self.bos(RAHBAR_CHAT, f'm:{self.rahbar.id}:tolov')
        chat, matn, tugmalar, _ = self.yuborilgan[-1]
        self.assertIn('Karta: 8600 1234', matn)
        self.assertEqual([t['callback_data'] for q in tugmalar for t in q], [f'tc:{self.rahbar.id}'])  # «To'ladim (cheksiz)» yo'q
        self.assertIn("rolingiz uchun emas", self.yoz(SOTUVCHI_CHAT, "💳 To'lov"))
        Salon.objects.filter(id=self.salon.id).update(obuna_tugaydi=self.bugun - timedelta(days=9),
                                                      holat=Salon.Holat.FAQAT_KORISH)
        self.bos(RAHBAR_CHAT, f'm:{self.rahbar.id}:tolov')
        self.assertIn('da tugagan (9 kun oldin)', self.matnlar())
        self.assertIn("faqat ko'rish", self.matnlar())

    def test_toladim_egaga_boradi_kuniga_bir_marta(self):
        javob = self.bos(RAHBAR_CHAT, f'tl:{self.rahbar.id}')
        self.assertIn('Platforma egasiga xabar berildi', javob)
        egaga = [m for c, m, *_ in self.yuborilgan if c == EGA_CHAT]
        self.assertEqual(len(egaga), 1)
        for qism in ("EZAZ: rahbar Rahbar obuna uchun to'lov qilganini bildirdi", '1 kun qoldi',
                     "Tarif: Standart-test — oyiga 300 000 so'm", 'Tel: +998900000001', 'qaror qiling'):
            self.assertIn(qism, egaga[0])
        self.assertIn('Bugun platforma egasiga xabar berilgan', self.bos(RAHBAR_CHAT, f'tl:{self.rahbar.id}'))
        self.assertEqual([c for c, *_ in self.yuborilgan if c == EGA_CHAT], [])
        # begona akkaunt va sotuvchi boshqa salon nomidan bildira olmaydi
        self.assertIn('faqat salon rahbariga', self.bos(SOTUVCHI_CHAT, f'tl:{self.rahbar.id}'))
        self.assertIn('faqat salon rahbariga', self.bos(RAHBAR_CHAT, f'tl:{self.malika.id}'))
        # obuna o'zi uzaymaydi — buni ega qiladi
        self.salon.refresh_from_db()
        self.assertEqual(self.salon.obuna_tugaydi, self.bugun + timedelta(days=1))

    def test_ega_ulanmagan_bolsa_qayta_urinish_mumkin(self):
        s = platforma_sozlama()
        s.telegram_chat_id = None
        s.save()
        self.assertIn('xabar yetmadi', self.bos(RAHBAR_CHAT, f'tl:{self.rahbar.id}'))
        s.telegram_chat_id = EGA_CHAT
        s.save()
        self.assertIn('xabar berildi', self.bos(RAHBAR_CHAT, f'tl:{self.rahbar.id}'))

    def test_obuna_eslatmasida_tolov_bolimiga_ishora(self):
        for qolgan in (3, 0, -1, -Salon.OGOHLANTIRISH_KUN):
            matn = bot_menyu.obuna_xabar_matni(self.salon, self.bugun + timedelta(days=qolgan), qolgan)
            self.assertIn("«💳 To'lov»", matn, qolgan)

    def chek(self, chat, javobga, **mazmun):
        self.yuborilgan.clear()
        self.api.reset_mock()
        return yangilanishni_ishla({'message': {'chat': {'id': chat, 'type': 'private'},
                                                'reply_to_message': {'text': javobga}, **mazmun}})

    def test_rahbar_chek_rasmini_yuboradi(self):
        self.bos(RAHBAR_CHAT, f'tc:{self.rahbar.id}')
        chat, sorov, _, kw = self.yuborilgan[-1]
        self.assertTrue(sorov.startswith(bot_menyu.CHEK_SORAV))
        self.assertIn('Salon: EZAZ', sorov)
        self.assertTrue(kw['klaviatura']['force_reply'])
        javob = self.chek(RAHBAR_CHAT, sorov, photo=[{'file_id': 'kichik'}, {'file_id': 'KATTA'}], caption='Noyabr uchun')
        self.assertIn('Chek platforma egasiga yuborildi', javob)
        (usul,), kw = self.api.call_args
        self.assertEqual((usul, kw['chat_id'], kw['photo']), ('sendPhoto', EGA_CHAT, 'KATTA'))
        for qism in ("EZAZ: rahbar Rahbar obuna to'lovi chekini yubordi", '1 kun qoldi', 'Tel: +998900000001',
                     'Izoh: Noyabr uchun'):
            self.assertIn(qism, kw['caption'])
        # chek yuborilgan — «To'ladim» qayta xabar bermaydi
        self.assertIn('Bugun platforma egasiga xabar berilgan', self.bos(RAHBAR_CHAT, f'tl:{self.rahbar.id}'))
        # PDF ham qabul qilinadi, boshqa fayl — yo'q
        self.assertIn('yuborildi', self.chek(RAHBAR_CHAT, sorov, document={'file_id': 'PDF1', 'mime_type': 'application/pdf'}))
        self.assertEqual(self.api.call_args[0][0], 'sendDocument')
        self.assertIn('Faqat rasm yoki PDF', self.chek(RAHBAR_CHAT, sorov, document={'file_id': 'X', 'mime_type': 'application/zip'}))
        self.api.assert_not_called()

    def test_chek_faqat_rahbardan_va_faqat_sorovga_javob_bolsa(self):
        sorov = f'{bot_menyu.CHEK_SORAV}.\nSalon: EZAZ'
        rasm = [{'file_id': 'R'}]
        self.assertIn('«🧾 Chek yuborish»', self.chek(RAHBAR_CHAT, '', photo=rasm))  # shunchaki rasm — uzatilmaydi
        self.assertIn('qabul qilmaydi', self.chek(SOTUVCHI_CHAT, sorov, photo=rasm))
        self.assertIn('qabul qilmaydi', self.chek(555, sorov, photo=rasm))
        self.api.assert_not_called()
        self.assertIn('faqat salon rahbariga', self.bos(SOTUVCHI_CHAT, f'tc:{self.rahbar.id}'))
        for _ in range(bot_menyu.CHEK_KUNLIK_MAKS):
            self.assertIn('yuborildi', self.chek(RAHBAR_CHAT, sorov, photo=rasm))
        self.assertIn('ta chek yuborilgan', self.chek(RAHBAR_CHAT, sorov, photo=rasm))  # kunlik chegara
        self.api.assert_not_called()

    def test_chek_ega_ulanmagan_yoki_telegram_xatosi(self):
        sorov = f'{bot_menyu.CHEK_SORAV}.\nSalon: EZAZ'
        self.api.side_effect = telegram.TelegramXatosi('HTTP 502')
        self.assertIn('yetmadi', self.chek(RAHBAR_CHAT, sorov, photo=[{'file_id': 'R'}]))
        self.api.side_effect = None
        self.assertIn('yuborildi', self.chek(RAHBAR_CHAT, sorov, photo=[{'file_id': 'R'}]))  # sanoq oshmagan edi

    def test_ikki_salonli_rahbar_chek_salonini_sorovdan_oladi(self):
        ikkinchi, *_ = salon_yarat('ikkinchi')
        Xodim.objects.create(salon=ikkinchi, ism='Rahbar', rol=Xodim.Rol.RAHBAR, telegram_id=RAHBAR_CHAT)
        self.chek(RAHBAR_CHAT, f'{bot_menyu.CHEK_SORAV}.\nSalon: {ikkinchi.nomi}', photo=[{'file_id': 'R'}])
        self.assertIn(f'{ikkinchi.nomi}: rahbar', self.api.call_args[1]['caption'])
        self.assertIn('Salon aniqlanmadi', self.chek(RAHBAR_CHAT, f'{bot_menyu.CHEK_SORAV}.', photo=[{'file_id': 'R'}]))

    def test_ega_chek_ostidagi_tugma_bilan_qabul_qiladi(self):
        sorov = f'{bot_menyu.CHEK_SORAV}.\nSalon: EZAZ'
        self.chek(RAHBAR_CHAT, sorov, photo=[{'file_id': 'CHEK1'}])
        tolov = ObunaTolovi.objects.get()
        self.assertEqual((tolov.holat, tolov.chek_fayl, tolov.xodim_id), ('kutilmoqda', 'CHEK1', self.rahbar.id))
        tugmalar = self.api.call_args[1]['reply_markup']['inline_keyboard']
        self.assertEqual([(t['text'], t['callback_data']) for q in tugmalar for t in q],
                         [("✅ 1 oy — 300 000 so'm", f'ob:{tolov.id}:1'), ("✅ 3 oy — 900 000 so'm", f'ob:{tolov.id}:3'),
                          ('❌ Rad etish', f'ob:{tolov.id}:r')])
        self.assertIn('faqat platforma egasiga', self.bos(RAHBAR_CHAT, f'ob:{tolov.id}:1'))  # rahbar o'zi tasdiqlay olmaydi
        self.api.reset_mock()
        with self.captureOnCommitCallbacks(execute=True):  # rasmli xabar: natija izohga yoziladi
            javob = yangilanishni_ishla({'callback_query': {
                'id': '1', 'from': {'id': EGA_CHAT}, 'data': f'ob:{tolov.id}:1',
                'message': {'message_id': 7, 'chat': {'id': EGA_CHAT}, 'caption': 'EZAZ: chek', 'photo': [{}]}}})
        self.assertIn("Qabul qilindi: 1 oy, 300 000 so'm", javob)
        tahrir = [c for c in self.api.call_args_list if c[0][0].startswith('editMessage')]
        self.assertEqual((tahrir[0][0][0], tahrir[0][1]['message_id']), ('editMessageCaption', 7))
        self.assertIn('EZAZ: chek\n\n— Qabul qilindi', tahrir[0][1]['caption'])
        self.salon.refresh_from_db()
        tolov.refresh_from_db()
        self.assertEqual((tolov.holat, tolov.manba, tolov.qaror_kim, self.salon.obuna_tugaydi),
                         ('qabul', 'bot', 'bot', tolov.yangi_obuna))
        self.assertGreater(tolov.yangi_obuna, self.bugun + timedelta(days=28))
        rahbarga = Xabar.objects.get(tur='obuna_tolovi', xodim=self.rahbar)
        self.assertIn('uzaytirildi (1 oy', rahbarga.matn)
        self.assertIn('qaror qabul qilingan', self.bos(EGA_CHAT, f'ob:{tolov.id}:3'))  # ikkinchi bosish uzaytirmaydi
        self.bos(RAHBAR_CHAT, f'm:{self.rahbar.id}:tolov')
        self.assertIn(f"Oxirgi to'lov: {self.bugun:%d.%m.%Y} — 1 oy, 300 000 so'm", self.matnlar())

    def test_ega_rad_etadi_va_tarifsiz_salon(self):
        self.bos(RAHBAR_CHAT, f'tl:{self.rahbar.id}')
        tolov = ObunaTolovi.objects.get()
        self.bos(RAHBAR_CHAT, f'm:{self.rahbar.id}:tolov')
        self.assertIn("To'lovingiz tekshirilmoqda", self.matnlar())
        with self.captureOnCommitCallbacks(execute=True):
            self.assertIn('Rad etildi', self.bos(EGA_CHAT, f'ob:{tolov.id}:r'))
        self.assertIn('tasdiqlanmadi', Xabar.objects.get(tur='obuna_tolovi').matn)
        self.salon.refresh_from_db()
        self.assertEqual(self.salon.obuna_tugaydi, self.bugun + timedelta(days=1))
        # tarifda narx yo'q — tugma summasiz, to'lov 0 so'm bilan yoziladi
        from django.core.cache import cache
        cache.clear()
        Salon.objects.filter(id=self.salon.id).update(tarif=None)
        self.bos(RAHBAR_CHAT, f'tl:{self.rahbar.id}')
        chat, _, tugmalar, _ = [y for y in self.yuborilgan if y[0] == EGA_CHAT][-1]
        self.assertEqual(tugmalar[0][0]['text'], '✅ 1 oy')
        yangi = ObunaTolovi.objects.exclude(id=tolov.id).get()
        self.assertIn('summani panelda kiriting', self.bos(EGA_CHAT, f'ob:{yangi.id}:1'))
        self.assertEqual(self.bos(EGA_CHAT, 'ob:999999:1'), "To'lov so'rovi topilmadi.")

    def test_ega_korilmagan_sorovlar(self):
        Ariza.objects.create(ism='Nodira', telefon='+998901112233', salon_nomi='Gulnoz', xabar='Ulamoqchimiz')
        self.yoz(EGA_CHAT, '🏢 Platforma')
        self.assertIn('e:ar', [t['callback_data'] for q in self.yuborilgan[0][2] for t in q])
        self.bos(EGA_CHAT, 'e:ar')
        _, matn, tugmalar, _ = self.yuborilgan[-1]
        self.assertIn('Nodira · +998901112233 · Gulnoz', matn)
        self.assertIn('Ulamoqchimiz', matn)
        self.bos(EGA_CHAT, tugmalar[0][0]['callback_data'])
        self.assertIn("1 ta so'rov ko'rildi", self.matnlar())
        self.assertFalse(Ariza.objects.filter(korilgan=False).exists())
        self.bos(EGA_CHAT, 'e:ar')
        self.assertIn("Ko'rilmagan so'rov yo'q", self.matnlar())

    def test_ega_salonlar_kartasi_va_tolov_kiritish(self):
        self.assertIn('faqat platforma egasiga', self.bos(RAHBAR_CHAT, 'e:sl'))
        self.bos(EGA_CHAT, 'e:sl')
        _, matn, tugmalar, _ = self.yuborilgan[-1]
        self.assertIn('Salonlar: 1 ta', matn)
        self.assertEqual(tugmalar[0][0]['callback_data'], f'e:s:{self.salon.id}')
        self.assertIn('EZAZ', tugmalar[0][0]['text'])
        self.bos(EGA_CHAT, f'e:s:{self.salon.id}')
        _, matn, tugmalar, _ = self.yuborilgan[-1]
        self.assertIn('Rahbar: Rahbar', matn)
        self.assertIn('Tel: +998900000001', matn)
        self.assertEqual([t['callback_data'] for q in tugmalar for t in q],
                         [f'e:to:{self.salon.id}:{oy}' for oy in (1, 3, 6, 12)] + ['e:sl'])
        self.bos(EGA_CHAT, f'e:to:{self.salon.id}:3')
        _, matn, tugmalar, _ = self.yuborilgan[-1]
        self.assertIn("900 000 so'm", matn)
        self.assertEqual(ObunaTolovi.objects.count(), 0)  # tasdiqsiz yozilmaydi
        tasdiq = tugmalar[0][0]['callback_data']
        with self.captureOnCommitCallbacks(execute=True):
            self.bos(EGA_CHAT, tasdiq)
        self.assertIn("3 oy, 900 000 so'm kiritildi", self.matnlar())
        t = ObunaTolovi.objects.get()
        self.assertEqual((t.holat, t.manba, t.oylar), ('qabul', 'bot', 3))
        self.salon.refresh_from_db()
        self.assertEqual(self.salon.obuna_tugaydi, t.yangi_obuna)
        self.assertIn('uzaytirildi (3 oy', Xabar.objects.get(tur='obuna_tolovi', xodim=self.rahbar).matn)
        self.bos(EGA_CHAT, tasdiq)  # ikkinchi bosish — obuna ikki marta uzaymaydi
        self.assertIn('tasdiq eskirgan', self.matnlar())
        self.assertEqual(ObunaTolovi.objects.count(), 1)
        self.assertIn('Salon topilmadi', self.bos(EGA_CHAT, 'e:s:999999') or self.matnlar())
        self.assertIn('Salon topilmadi', self.bos(EGA_CHAT, f'e:to:{self.salon.id}:5') or self.matnlar())

    def test_ega_tolov_kiritsa_rahbarning_ochiq_sorovi_yopiladi(self):
        # serverda: ega to'lovni salon kartasidan kiritdi, rahbarning so'rovi esa «Tekshirilishi kerak» da qolib ketdi
        from apps.tenants import obuna
        from apps.tenants.models import ObunaTolovi
        sorov = obuna.tolov_sorovi(self.salon, self.rahbar, 'F', 'photo')
        t = obuna.tolov_qabul(self.salon.id, 1, 'bot', manba=ObunaTolovi.Manba.BOT)
        self.assertEqual((t.id, t.holat, t.chek_fayl, t.xodim), (sorov.id, 'qabul', 'F', self.rahbar))
        self.assertFalse(ObunaTolovi.objects.filter(holat='kutilmoqda').exists())
        self.assertEqual(ObunaTolovi.objects.count(), 1)  # ikkinchi qator ochilmaydi — ikki marta qabul qilib bo'lmaydi
        self.yoz(EGA_CHAT, '🏢 Platforma')
        self.assertIn("To'lovi tekshirilishi kerak: 0", self.matnlar())

    def test_ega_tolovlar_bolimi_va_karta_nusxasi(self):
        from apps.tenants import obuna
        obuna.tolov_qabul(self.salon.id, 3, 'egasi')
        kutmoqda = obuna.tolov_sorovi(self.salon, self.rahbar, 'F', 'photo')
        self.yoz(EGA_CHAT, '🏢 Platforma')
        self.assertIn("Shu oy: 1 ta to'lov, 900 000 so'm", self.matnlar())
        self.assertIn("To'lovi tekshirilishi kerak: 1", self.matnlar())
        self.assertIn("EZAZ — 3 oy, 900 000 so'm", self.matnlar())
        self.assertEqual([t['callback_data'] for q in self.yuborilgan[0][2] for t in q],
                         ['e:sl', 'e:holat', 'e:ob_yaqin', 'e:ob_tugagan', 'e:ob_tekshir', 'e:tolov'])
        self.assertIn('faqat platforma egasiga', self.bos(RAHBAR_CHAT, 'e:ob_tekshir'))
        self.bos(EGA_CHAT, 'e:ob_tekshir')
        chat, matn, tugmalar, _ = self.yuborilgan[-1]  # kutayotgan so'rov — o'z tugmalari bilan
        self.assertIn('chek yuborilgan · Rahbar', matn)
        self.assertEqual(tugmalar[0][0]['callback_data'], f'ob:{kutmoqda.id}:1')
        self.yoz(RAHBAR_CHAT, '💼 Obunalar')  # rahbarga — bo'lim emas, oddiy qidiruv
        self.assertNotIn('Shu oy:', self.matnlar())
        s = platforma_sozlama()
        s.tolov_malumoti = 'Karta: 8600 1234 5678 9012\nAliyev A.'
        s.save()
        self.bos(RAHBAR_CHAT, f'm:{self.rahbar.id}:tolov')
        tugmalar = self.yuborilgan[-1][2]
        self.assertEqual(tugmalar[0][0]['copy_text'], {'text': '8600123456789012'})
        s.tolov_malumoti = "Naqd, ofisga keling. Tel: +998 90 111 22 33"
        s.save()
        self.bos(RAHBAR_CHAT, f'm:{self.rahbar.id}:tolov')
        self.assertFalse(any('copy_text' in t for q in self.yuborilgan[-1][2] for t in q))  # telefon — karta emas

    def test_nusxa_tugmasi_ishlamasa_xabar_usiz_ketadi(self):
        from .management.commands.telegram_bot import _javob_yubor
        urinishlar = []

        def yubor(chat, matn, tugmalar=None, **kw):
            urinishlar.append(tugmalar)
            if any('copy_text' in t for q in (tugmalar or []) for t in q):
                raise telegram.TelegramXatosi('HTTP 400')
        with mock.patch.object(telegram, 'xabar_yubor', side_effect=yubor):
            _javob_yubor(1, 'matn', [[{'text': 'n', 'copy_text': {'text': '1'}}], [{'text': 'a', 'callback_data': 'x'}]], {})
            with self.assertRaises(telegram.TelegramXatosi):  # boshqa xato yashirilmaydi
                with mock.patch.object(telegram, 'xabar_yubor', side_effect=telegram.TelegramXatosi('HTTP 500')):
                    _javob_yubor(1, 'matn', [[{'text': 'a', 'callback_data': 'x'}]], {})
        self.assertEqual(urinishlar[1], [[{'text': 'a', 'callback_data': 'x'}]])


class VidjetTests(Base):
    """«Bugun» vidjeti (sinov): standart o'chiq; ega `/vidjet` bilan namunani ko'rib yoqadi; rad etilsa — matn."""

    def setUp(self):
        super().setUp()
        s = platforma_sozlama()
        s.telegram_chat_id = EGA_CHAT
        s.save()

    def vidjetlar(self):
        return [c for c in self.api.call_args_list if c[0][0] == 'sendWidget']

    def test_vidjet_sinovi_faqat_egaga(self):
        self.api.reset_mock()
        self.yoz(EGA_CHAT, '/vidjet_sinov')
        sinovlar = self.vidjetlar()
        self.assertEqual(len(sinovlar), 3)
        for n in sinovlar:
            self.assertEqual(n[1]['chat_id'], EGA_CHAT)
            self.assertLess(len(n[1]['html'].encode()), 4096)
        self.assertIn('<script>', sinovlar[2][1]['html'])
        self.assertNotIn('<style>', sinovlar[0][1]['html'])
        self.api.reset_mock()
        self.yoz(RAHBAR_CHAT, '/vidjet_sinov')  # rahbarda — oddiy matn (zakaz qidiruvi), vidjet yo'q
        self.assertEqual(self.vidjetlar(), [])
        self.assertIn('dasturchiga', self.bos(EGA_CHAT, 'e:vs_rad'))
        # server rad etsa — sinov xabarida Telegram javobi ko'rinadi
        def rad(metod, **kw):
            if metod == 'sendWidget':
                raise telegram.TelegramXatosi('HTTP 404 Not Found')
            return {'message_id': 1}
        self.api.side_effect = rad
        self.yoz(EGA_CHAT, '/vidjet_sinov')
        self.assertIn('Telegram javobi: HTTP 404 Not Found', self.matnlar())

    def test_standart_ochiq_emas_matn_keladi(self):
        self.yoz(RAHBAR_CHAT, '⚙️ Sozlamalar')
        self.assertEqual(self.vidjetlar(), [])
        self.assertIn('⚙️ Sozlamalar', self.matnlar())

    def test_ega_namunani_koradi_va_yoqadi(self):
        self.api.reset_mock()
        self.yoz(EGA_CHAT, '/vidjet')
        namuna, sozlama_namuna, tolov_namuna = self.vidjetlar()  # Bugun, Sozlamalar, To'lov
        for n in (namuna, sozlama_namuna, tolov_namuna):
            self.assertEqual((n[1]['chat_id'], n[1]['allow_queries']), (EGA_CHAT, False))
        self.assertIn('8600000000000000', tolov_namuna[1]['chat_data'])  # to'lov ma'lumoti kiritilmagan — namuna karta
        self.assertIn('Namuna salon', namuna[1]['chat_data'])
        self.assertIn("o'chiq", self.matnlar())
        self.assertEqual(self.yuborilgan[-1][2][0][0]['callback_data'], 'e:vidjet_yoq')
        self.assertIn('faqat platforma egasiga', self.bos(RAHBAR_CHAT, 'e:vidjet_yoq'))
        self.assertFalse(platforma_sozlama().bot_vidjet)
        self.assertIn('yoqildi', self.bos(EGA_CHAT, 'e:vidjet_yoq'))
        self.assertTrue(platforma_sozlama().bot_vidjet)
        self.yoz(RAHBAR_CHAT, '/vidjet')  # ega emas — buyruq sifatida ishlamaydi
        self.assertNotIn('Namuna', self.matnlar())
        self.assertIn("o'chirildi", self.bos(EGA_CHAT, 'e:vidjet_och'))

    def test_rahbarga_vidjet_va_izohda_toliq_matn(self):
        import json
        import zlib

        from . import vidjet
        self.assertLessEqual(len(vidjet.BUGUN_HTML.encode()), 32768)
        self.assertLessEqual(len(zlib.compress(vidjet.BUGUN_HTML.encode(), 9)), 4096)
        s = platforma_sozlama()
        s.bot_vidjet = True
        s.save()
        smena = smena_ochish(salon=self.salon, xodim=self.malika, boshlangich_qoldiq=0)
        z = self.zakaz()
        tolov_qabul(salon=self.salon, xodim=self.malika, zakaz=z, summa=500_000, usul=Tolov.Usul.NAQD, tur=Tolov.Tur.AVANS)
        self.api.reset_mock()
        malumot = vidjet.bugun_malumot(self.salon, self.rahbar.id)  # kunlik hisobot vidjeti va ilovadagi «Bugun» shundan oladi
        d = json.loads(malumot)
        self.assertLessEqual(len(malumot.encode()), vidjet.MALUMOT_MAKS)
        self.assertEqual((d['x'], d['s'], d['t'], d['n'], d['y'], d['o']), (self.rahbar.id, 'EZAZ', 500_000, 500_000, 1, True))
        self.yoz(RAHBAR_CHAT, '📊 Bugun')  # botda «Bugun» bo'limi yo'q — vidjet ham chiqmaydi
        self.assertEqual(self.vidjetlar(), [])
        self.assertIsNotNone(smena)

    def test_telegram_vidjetni_rad_etsa_oddiy_matn(self):
        s = platforma_sozlama()
        s.bot_vidjet = True
        s.save()
        self.api.side_effect = telegram.TelegramXatosi('HTTP 400')
        self.yoz(RAHBAR_CHAT, '⚙️ Sozlamalar')
        self.assertIn('⚙️ Sozlamalar', self.matnlar())

    def test_yangilash_sorovi_faqat_oz_rahbaridan(self):
        import json

        from . import vidjet

        def sorov(chat, data):
            self.api.reset_mock()
            return yangilanishni_ishla({'widget_query': {'id': 'w1', 'from': {'id': chat}, 'data': data,
                                                         'chat': {'id': chat}, 'message_id': 9}})
        javob = sorov(RAHBAR_CHAT, f'b:{self.rahbar.id}')
        self.assertEqual(json.loads(javob)['s'], 'EZAZ')
        chaqiruvlar = {c[0][0]: c[1] for c in self.api.call_args_list}
        self.assertEqual(chaqiruvlar['answerWidgetQuery']['data'], javob)
        self.assertEqual((chaqiruvlar['editMessageWidgetData']['message_id'], chaqiruvlar['editMessageWidgetData']['chat_data']),
                         (9, javob))
        for chat, data in ((SOTUVCHI_CHAT, f'b:{self.rahbar.id}'), (RAHBAR_CHAT, f'b:{self.malika.id}'),
                           (RAHBAR_CHAT, 'b:x'), (RAHBAR_CHAT, 'boshqa')):
            self.assertIsNone(sorov(chat, data), (chat, data))
            self.assertEqual([c[0][0] for c in self.api.call_args_list], ['answerWidgetQuery'])  # ma'lumotsiz javob
            self.assertNotIn('data', self.api.call_args[1])
        # uzun nomlar 1024 baytga sig'masa — to'lov usullari bo'limisiz
        with mock.patch('apps.notify.management.commands.kunlik_hisobot.kunlik_raqamlar', return_value={
                'tushum': 1, 'naqd': 0, 'naqdsiz': [('x' * 16, 10 ** 12)] * 4, 'yangi': 0, 'berilgan': 0, 'qaytgan': 0,
                'farq': None, 'ochiq': False}):
            Salon.objects.filter(id=self.salon.id).update(nomi='Ю' * 200)
            self.salon.refresh_from_db()
            self.assertLessEqual(len(vidjet.bugun_malumot(self.salon, 1).encode()), vidjet.MALUMOT_MAKS)

    def yoqish(self, tolov=''):
        s = platforma_sozlama()
        s.bot_vidjet, s.tolov_malumoti = True, tolov
        s.save()

    def test_uchala_vidjet_telegram_chegarasida(self):
        import zlib

        from . import vidjet
        for nom in ('BUGUN_HTML', 'SOZLAMA_HTML', 'TOLOV_HTML'):
            h = getattr(vidjet, nom)
            self.assertLessEqual(len(h.encode()), 32768, nom)
            self.assertLessEqual(len(zlib.compress(h.encode(), 9)), 4096, nom)
            self.assertNotIn('@FON@', h)
            # Telegram olib tashlaydigan yoki vidjetni to'xtatadigan CSS ishlatilmaydi
            for taqiq in ('backdrop-filter', 'text-shadow', 'saturate(', '@font-face', 'Georgia', 'Manrope'):
                self.assertNotIn(taqiq, h, (nom, taqiq))
            self.assertNotRegex(h, r'\d(vh|svh|dvh)\b')  # balandlik birliklari olib tashlanadi
        for d in (vidjet.namuna_sozlama(), vidjet.namuna_tolov()):
            self.assertLessEqual(len(d['vidjet']['chat_data'].encode()), vidjet.MALUMOT_MAKS)

    def test_karta_ajratish(self):
        from .vidjet import karta_ajrat
        self.assertEqual(karta_ajrat('8600 1234 5678 9012\nSanjar Xushboqov\nTel: +998 90 123 45 67'),
                         ('8600123456789012', 'Sanjar Xushboqov', 'Tel: +998 90 123 45 67'))
        self.assertEqual(karta_ajrat('Karta: 9860-1234-5678-9012\nKarta egasi: Aliyev A.'),
                         ('9860123456789012', 'Aliyev A.', ''))
        self.assertEqual(karta_ajrat("Click orqali to'lang"), ('', '', "Click orqali to'lang"))
        # ism deb olinmasligi kerak bo'lgan qator karta va ismdan oldin turibdi
        self.assertEqual(karta_ajrat("Obuna uchun to'lov\nKarta: 8600 1234 5678 9012\nSanjar Xushboqov"),
                         ('8600123456789012', 'Sanjar Xushboqov', "Obuna uchun to'lov"))
        self.assertEqual(karta_ajrat("Click orqali to'lang\nUzcard 8600123456789012 Aliyev Vali"),
                         ('8600123456789012', 'Aliyev Vali', "Click orqali to'lang"))
        self.assertEqual(karta_ajrat("Ism: Sanjar Xushboqov\nIzoh qoldiring iltimos\n8600 1234 5678 9012"),
                         ('8600123456789012', 'Sanjar Xushboqov', 'Izoh qoldiring iltimos'))
        # karta raqami va ism orasida bo'sh qator (egasining haqiqiy kiritishi shunday edi)
        self.assertEqual(karta_ajrat('5440810315542893\n\nSanjar Xushboqov'), ('5440810315542893', 'Sanjar Xushboqov', ''))
        self.assertEqual(karta_ajrat('Sanjar Xushboqov\n\n\n5440 8103 1554 2893\n\nTel: +998 90 123 45 67'),
                         ('5440810315542893', 'Sanjar Xushboqov', 'Tel: +998 90 123 45 67'))
        self.assertEqual(karta_ajrat("8600 1234 5678 9012\nTel: +998 90 123 45 67\nObuna uchun to'lov"),
                         ('8600123456789012', '', "Tel: +998 90 123 45 67\nObuna uchun to'lov"))

    def test_sozlamalar_vidjet_va_tanlov_sorovi(self):
        import json

        from . import vidjet
        self.yoqish()
        self.api.reset_mock()
        self.bos(RAHBAR_CHAT, f'm:{self.rahbar.id}:sozlama')
        (v,) = self.vidjetlar()
        self.assertEqual((v[1]['html'], v[1]['allow_queries']), (vidjet.SOZLAMA_HTML, True))
        self.assertIn('Sozlamalar', v[1]['caption'])
        ostida = [t['callback_data'] for q in v[1]['reply_markup']['inline_keyboard'] for t in q]
        self.assertEqual(ostida, [f'm:{self.rahbar.id}:tolov', 'yd:1', f'm:{self.rahbar.id}:soz_matn'])
        # eski ilova uchun: oddiy (matnli) sozlamalar yangi xabar bo'lib keladi
        self.bos(RAHBAR_CHAT, f'm:{self.rahbar.id}:soz_matn')
        (_, matn, tugmalar, _), = self.yuborilgan
        self.assertIn('⚙️ Sozlamalar', matn)
        self.assertIn(f's:{self.rahbar.id}:esl', [q[0]['callback_data'] for q in tugmalar])
        self.api.reset_mock()
        d = json.loads(v[1]['chat_data'])
        self.assertEqual((d['x'], d['e'], d['t'], d['z']), (self.rahbar.id, services.ESLATMA_SOATI, 0, False))
        self.assertIn('kunlik', [g[0] for g in d['g']])

        def sorov(chat, data):
            self.api.reset_mock()
            return yangilanishni_ishla({'widget_query': {'id': 'w1', 'from': {'id': chat}, 'data': data,
                                                         'chat': {'id': chat}, 'message_id': 7}})
        javob = sorov(RAHBAR_CHAT, f's:{self.rahbar.id}:esl:10')
        self.assertEqual(json.loads(javob)['e'], 10)
        self.rahbar.refresh_from_db()
        self.assertEqual(services.bot_soz(self.rahbar)['eslatma'], 10)
        chaqiruvlar = {c[0][0]: c[1] for c in self.api.call_args_list}
        self.assertEqual(chaqiruvlar['answerWidgetQuery']['data'], javob)
        self.assertEqual(chaqiruvlar['editMessageWidgetData']['chat_data'], javob)
        self.assertEqual(json.loads(sorov(RAHBAR_CHAT, f's:{self.rahbar.id}:tur:kunlik'))['g'][1][2], False)
        self.assertEqual(json.loads(sorov(RAHBAR_CHAT, f's:{self.rahbar.id}:tinch:22-8'))['t'], [22, 8])
        # boshqaning sozlamasi, ro'yxatda yo'q qiymat, sotuvchiga tegishli bo'lmagan guruh — rad
        for chat, data in ((SOTUVCHI_CHAT, f's:{self.rahbar.id}:esl:8'), (RAHBAR_CHAT, f's:{self.rahbar.id}:esl:3'),
                           (SOTUVCHI_CHAT, f's:{self.malika.id}:tur:kunlik'), (RAHBAR_CHAT, f's:{self.rahbar.id}:esl')):
            self.assertIsNone(sorov(chat, data), (chat, data))
            self.assertNotIn('data', self.api.call_args[1])
        self.rahbar.refresh_from_db()
        self.assertEqual(services.bot_soz(self.rahbar)['eslatma'], 10)
        # sotuvchi: o'z sozlamasi, ostida «To'lov» yo'q
        self.api.reset_mock()
        self.bos(SOTUVCHI_CHAT, f'm:{self.malika.id}:sozlama')
        (v,) = self.vidjetlar()
        self.assertEqual([t['callback_data'] for q in v[1]['reply_markup']['inline_keyboard'] for t in q],
                         ['yd:1', f'm:{self.malika.id}:soz_matn'])

    def test_tolov_vidjeti_karta_bilan(self):
        import json

        from . import vidjet
        self.yoqish('8600 1234 5678 9012\nSanjar Xushboqov')
        self.api.reset_mock()
        self.bos(RAHBAR_CHAT, f'm:{self.rahbar.id}:tolov')
        (v,) = self.vidjetlar()
        self.assertEqual(v[1]['html'], vidjet.TOLOV_HTML)
        d = json.loads(v[1]['chat_data'])
        self.assertEqual((d['k'], d['i'], d['s']), ('8600123456789012', 'Sanjar Xushboqov', 'EZAZ'))
        self.assertEqual([t['callback_data'] for q in v[1]['reply_markup']['inline_keyboard'] for t in q],
                         [f'tc:{self.rahbar.id}'])  # «To'ladim (cheksiz)» yo'q
        self.assertIn('8600 1234 5678 9012', v[1]['caption'])  # vidjetni tanimaydigan Telegramda

    def test_vidjet_rad_etilsa_oddiy_tugmalar_bilan(self):
        self.yoqish('8600 1234 5678 9012\nSanjar Xushboqov')
        self.api.side_effect = telegram.TelegramXatosi('HTTP 400')
        self.bos(RAHBAR_CHAT, f'm:{self.rahbar.id}:tolov')
        (_, matn, tugmalar, _), = self.yuborilgan
        self.assertIn('8600 1234 5678 9012', matn)
        self.assertEqual(tugmalar[0][0]['copy_text'], {'text': '8600123456789012'})
        self.bos(RAHBAR_CHAT, f'm:{self.rahbar.id}:sozlama')
        (_, matn, tugmalar, _), = self.yuborilgan
        self.assertIn(f's:{self.rahbar.id}:esl', [q[0]['callback_data'] for q in tugmalar])

    def test_qabul_qilingan_tolov_rahbarga_chek_bolib_boradi(self):
        from apps.tenants import obuna
        with self.captureOnCommitCallbacks(execute=True):
            t = obuna.tolov_qabul(self.salon.id, 2, 'ega', summa=600_000)
        x = Xabar.objects.get(tur='obuna_tolovi', xodim=self.rahbar)
        self.assertIn(f"🧾 To'lov cheki № {t.id}", x.matn)
        self.assertIn("uzaytirildi (2 oy, 600 000 so'm)", x.matn)
        self.assertIn('Qabul qilindi:', x.matn)


class XabarSozlamaTests(Base):
    """Xodim botda qaysi xabarlar kelishini o'zi tanlaydi; qaror va pul xabarlari o'chirilmaydi."""

    def tugma(self, chat, data, message=True):
        self.api.reset_mock()
        u = {'callback_query': {'id': '1', 'from': {'id': chat}, 'data': data}}
        if message:
            u['callback_query']['message'] = {'message_id': 5, 'chat': {'id': chat}, 'text': 'eski'}
        return yangilanishni_ishla(u)

    def tahrir(self):
        return [c for c in self.api.call_args_list if c[0][0] == 'editMessageText'][-1][1]

    def soz(self, x, **kw):
        x.bot_sozlama = kw
        x.save()

    def test_rolga_qarab_guruhlar(self):
        self.yoz(RAHBAR_CHAT, '⚙️ Sozlamalar')
        chat, matn, tugmalar, _ = self.yuborilgan[-1]
        self.assertIn('Bildirishnoma turlari: 5/5 yoqilgan', matn)
        self.assertEqual([t['callback_data'].split(':')[-1] for q in tugmalar for t in q],
                         ['tur', 'esl', 'maxfiy', 'tolov', '1'])  # «Tinch vaqt» menyuda yo'q (eski tugmalar ishlaydi)  # tolov — m: tugma, 1 — yd:1 (qo'llab-quvvatlash)
        self.tugma(RAHBAR_CHAT, f's:{self.rahbar.id}:tur')
        sahifa = self.tahrir()
        self.assertIn('doim keladi', sahifa['text'])
        tugmalar = sahifa['reply_markup']['inline_keyboard'][:-1]   # oxirgisi — «‹ Sozlamalar»
        self.assertEqual([t['callback_data'].split(':')[3] for q in tugmalar for t in q],
                         ['eslatma', 'kunlik', 'haftalik', 'kassa', 'libos'])  # zakaz — arxiv, o'chirilmaydi
        self.assertTrue(all(t['text'].startswith('✅') for q in tugmalar for t in q))
        self.tugma(SOTUVCHI_CHAT, f's:{self.malika.id}:tur')
        self.assertEqual([t['callback_data'] for q in self.tahrir()['reply_markup']['inline_keyboard'][:-1] for t in q],
                         [f's:{self.malika.id}:tur:eslatma'])
        self.yoz(SOTUVCHI_CHAT, '⚙️ Sozlamalar')  # jamlanmaga kiradigan xabari yo'q — «Yetkazish tartibi» ham yo'q
        self.assertEqual([q[0]['callback_data'].split(':')[-1] for q in self.yuborilgan[-1][2]], ['tur', 'esl', 'maxfiy', '1'])
        self.assertEqual(self.tugma(RAHBAR_CHAT, f's:{self.rahbar.id}:yet:18'), 'Bu amal sizga ruxsat etilmagan.')

    def test_ochirilgan_guruh_kelmaydi_qayta_yoqilsa_keladi(self):
        javob = self.tugma(RAHBAR_CHAT, f's:{self.rahbar.id}:tur:kunlik')
        self.assertIn("o'chirildi", javob)
        tahrir = [c for c in self.api.call_args_list if c[0][0] == 'editMessageText'][0][1]
        self.assertEqual(tahrir['message_id'], 5)
        self.assertTrue(tahrir['reply_markup']['inline_keyboard'][1][0]['text'].startswith('🔕'))
        self.rahbar.refresh_from_db()
        self.assertEqual(self.rahbar.bot_ochirilgan, ['kunlik'])
        self.assertIsNone(services.xabar_yoz(self.rahbar, 'kunlik_hisobot', 'Hisobot'))
        self.assertIn('yoqildi', self.tugma(RAHBAR_CHAT, f's:{self.rahbar.id}:tur:kunlik'))
        self.rahbar.refresh_from_db()
        self.assertIsNotNone(services.xabar_yoz(self.rahbar, 'kunlik_hisobot', 'Hisobot'))

    def test_zakaz_arxivi_ochirilmaydi_yashirilmaydi_kutmaydi(self):
        # ilgari «zakaz» guruhini o'chirgan, yashirin rejim, jamlanma va tinch vaqt yoqilgan — arxiv baribir to'liq keladi
        Xodim.objects.filter(id=self.malika.id).update(bot_ochirilgan=['zakaz'])
        self.malika.refresh_from_db()
        self.soz(self.malika, maxfiy=True, jamlanma=18, tinch=[21, 9])
        self.assertEqual(self.tugma(SOTUVCHI_CHAT, f's:{self.malika.id}:tur:zakaz'), 'Bu amal sizga ruxsat etilmagan.')
        tun = timezone.localtime().replace(hour=23, minute=0)
        with mock.patch.object(services.timezone, 'localtime', return_value=tun):
            z = self.zakaz()
        x = Xabar.objects.get(tur='yangi_zakaz', xodim=self.malika)
        self.assertIsNone(x.keyin)
        self.yuborilgan.clear()
        services.kutayotganlarni_yubor()
        matn = next(m for c, m, _, kw in self.yuborilgan if c == SOTUVCHI_CHAT)
        self.assertIn(f'Zakaz #{z.raqam}', matn)
        self.assertIn('+998901234567', matn)
        self.assertTrue(all(kw.get('jim') for *_, kw in self.yuborilgan))

    def test_muhim_xabar_ochirilmaydi_va_begona_ozgartira_olmaydi(self):
        self.rahbar.bot_ochirilgan = ['zakaz', 'kunlik', 'haftalik', 'eslatma', 'kassa', 'libos']
        self.rahbar.save()
        self.assertIsNotNone(services.xabar_yoz(self.rahbar, 'chegirma_sorovi', 'Chegirma'))   # qaror — doim keladi
        self.assertIsNotNone(services.xabar_yoz(self.rahbar, 'obuna_muddati', 'Obuna'))
        self.assertIsNone(services.xabar_yoz(self.rahbar, 'kunlik_hisobot', 'Hisobot'))
        for chat, data in ((SOTUVCHI_CHAT, f's:{self.rahbar.id}:tur:zakaz'), (SOTUVCHI_CHAT, f's:{self.malika.id}:tur:kunlik'),
                           (RAHBAR_CHAT, f's:{self.rahbar.id}:yoq'), (555, f's:{self.rahbar.id}:tur:zakaz'),
                           (RAHBAR_CHAT, 's:x:tur:zakaz'), (RAHBAR_CHAT, f's:{self.rahbar.id}:yet:7'),
                           (RAHBAR_CHAT, f's:{self.rahbar.id}:tinch:1-2'), (SOTUVCHI_CHAT, f's:{self.malika.id}:muhim:obuna'),
                           (SOTUVCHI_CHAT, f's:{self.rahbar.id}:maxfiy:1')):
            self.assertIn('ruxsat etilmagan', self.tugma(chat, data), data)
            self.assertFalse([c for c in self.api.call_args_list if c[0][0] == 'editMessageText'])
        self.rahbar.refresh_from_db()
        self.assertEqual(len(self.rahbar.bot_ochirilgan), 6)

    def test_bolimlar_saqlanadi_va_sahifa_yangilanadi(self):
        r = self.rahbar.id
        for data, kalit, qiymat in ((f's:{r}:esl:10', 'eslatma', 10),
                                    (f's:{r}:esl:p', 'primerka', True), (f's:{r}:tinch:22-8', 'tinch', (22, 8)),
                                    (f's:{r}:muhim:nazorat', 'tinch_kutadi', ['nazorat']), (f's:{r}:maxfiy:1', 'maxfiy', True)):
            self.assertEqual(self.tugma(RAHBAR_CHAT, data), 'Saqlandi', data)
            self.rahbar.refresh_from_db()
            self.assertEqual(services.bot_soz(self.rahbar)[kalit], qiymat, data)
            self.assertEqual(self.tahrir()['message_id'], 5)
        self.tugma(RAHBAR_CHAT, f's:{r}:bosh')
        bosh = self.tahrir()['text']
        for qator in ('Eslatma vaqti: 10:00, primerkadan 1 soat oldin ham', 'Maxfiylik: yashirin'):
            self.assertIn(qator, bosh)
        self.assertNotIn('Tinch vaqt', bosh)  # menyudan olib tashlangan; eski tugmalar ishlaydi (pastda)
        self.tugma(RAHBAR_CHAT, f's:{r}:tinch')                       # muhim xabarlar tanlovi — tinch vaqt sahifasida
        self.assertIn(f's:{r}:muhim:nazorat', str(self.tahrir()['reply_markup']))
        self.tugma(RAHBAR_CHAT, f's:{r}:tinch:0')
        self.assertNotIn(':muhim:', str(self.tahrir()['reply_markup']))  # tinch vaqt o'chiq — tanlov ko'rinmaydi
        self.rahbar.refresh_from_db()
        self.assertIsNone(services.bot_soz(self.rahbar)['tinch'])
        for eski, sahifa in (('hisob', '⚙️ Sozlamalar'), ('til', '⚙️ Sozlamalar'), ('yet', '⚙️ Sozlamalar'),
                             ('muhim', '🌙 Tinch vaqt')):
            self.tugma(RAHBAR_CHAT, f's:{r}:{eski}')                  # eski xabardagi tugma
            self.assertTrue(self.tahrir()['text'].startswith(sahifa), eski)

    def test_yuborish_vaqti_jamlanma_va_tinch_vaqt(self):
        tz = timezone.get_current_timezone()
        kun = timezone.datetime(2026, 11, 12, 15, 30, tzinfo=tz)
        tun = timezone.datetime(2026, 11, 12, 23, 10, tzinfo=tz)
        erta = timezone.datetime(2026, 11, 13, 6, 0, tzinfo=tz)
        v = services.yuborish_vaqti
        self.assertIsNone(v(self.rahbar, 'yangi_libos', tun))                     # sozlama yo'q — darhol
        self.soz(self.rahbar, jamlanma=18)                                        # eski sozlama — endi e'tiborga olinmaydi
        self.assertIsNone(v(self.rahbar, 'yangi_libos', kun))
        self.assertIsNone(v(self.rahbar, 'yangi_zakaz', kun))                     # zakaz arxivi — doim darhol
        self.soz(self.rahbar, tinch=[22, 8], tinch_kutadi=['nazorat'])
        sakkiz = tun.replace(day=13, hour=8, minute=0)
        self.assertEqual(v(self.rahbar, 'yangi_libos', tun), sakkiz)              # odatiy xabar kutadi
        self.assertIsNone(v(self.rahbar, 'zakaz_ozgardi', tun))                   # zakaz arxivi — kutmaydi
        self.assertEqual(v(self.rahbar, 'kunlik_hisobot', erta), erta.replace(hour=8))
        self.assertEqual(v(self.rahbar, 'libos_qaytmadi', tun), sakkiz)           # o'zi «kutsin» degan muhim toifa
        self.assertIsNone(v(self.rahbar, 'chegirma_sorovi', tun))                 # qolgan muhimlar darhol
        self.assertIsNone(v(self.rahbar, 'qurilma_kutmoqda', tun))                # xavfsizlik — doim darhol
        self.assertIsNone(v(self.rahbar, 'yangi_libos', kun))                     # kunduzi — darhol

    def test_kutgan_xabarlar_vaqti_kelganda_bitta_jamlanma_bolib_ketadi(self):
        self.soz(self.rahbar, tinch=[22, 8])
        tun = timezone.localtime().replace(hour=23, minute=0)
        with mock.patch.object(services.timezone, 'localtime', return_value=tun), self.captureOnCommitCallbacks(execute=True):
            a = services.xabar_yoz(self.rahbar, 'yangi_libos', 'Yangi libos: Elsa')
            b = services.xabar_yoz(self.rahbar, 'kassa_farqi', 'Kassa farqi: -5 000')
            c = services.xabar_yoz(self.rahbar, 'eslatma', 'Eslatma', [[{'text': 'T', 'callback_data': 'bg:1:x'}]])
            d = services.xabar_yoz(self.rahbar, 'chegirma_sorovi', 'Chegirma')
        self.assertEqual([m for _, m, _, _ in self.yuborilgan], ['Chegirma'])     # faqat muhim xabar darhol ketdi
        self.assertIsNone(d.keyin)
        self.yuborilgan.clear()
        with mock.patch.object(services.time, 'sleep'):
            self.assertEqual(services.kutayotganlarni_yubor(), 0)                 # vaqti kelmagan
            Xabar.objects.filter(id__in=[a.id, b.id, c.id]).update(keyin=timezone.now() - timedelta(minutes=1))
            self.assertEqual(services.kutayotganlarni_yubor(), 2)                 # jamlanma + tugmali eslatma
        matnlar = sorted(m for _, m, _, _ in self.yuborilgan)
        self.assertEqual(matnlar[0], 'Eslatma')
        self.assertEqual(matnlar[1], "🗞 Jamlanma · 2 ta xabar\n\nYangi libos: Elsa\n\nKassa farqi: -5 000")
        self.assertEqual(set(Xabar.objects.filter(id__in=[a.id, b.id]).values_list('holat', 'xato_matni')),
                         {('yuborildi', 'jamlanmada')})
        with mock.patch.object(services.time, 'sleep'):
            self.assertEqual(services.kutayotganlarni_yubor(), 0)                 # ikkinchi marta ketmaydi

    def test_maxfiy_rejim_matnni_yashiradi_va_tugma_ochadi(self):
        self.soz(self.rahbar, maxfiy=True)
        tugmalar = [[{'text': '✅', 'callback_data': 'ch:1:t'}]]
        with self.captureOnCommitCallbacks(execute=True):
            x = services.xabar_yoz(self.rahbar, 'chegirma_sorovi', 'Dilnoza 500 000 chegirma', tugmalar)
        chat, matn, yashirin, _ = self.yuborilgan[-1]
        self.assertEqual(matn, f'🔔 {self.salon.nomi}: yangi xabar')
        self.assertEqual(yashirin, [[{'text': "👁 Ko'rsatish", 'callback_data': f'k:{x.id}'}]])
        self.assertEqual(self.tugma(SOTUVCHI_CHAT, f'k:{x.id}'), 'Xabar topilmadi.')   # begona ocha olmaydi
        self.assertFalse([c for c in self.api.call_args_list if c[0][0] == 'editMessageText'])
        self.tugma(RAHBAR_CHAT, f'k:{x.id}')
        self.assertEqual(self.tahrir()['text'], 'Dilnoza 500 000 chegirma')
        self.assertEqual(self.tahrir()['reply_markup'], {'inline_keyboard': tugmalar})
        self.assertEqual(self.tugma(RAHBAR_CHAT, 'k:abc'), 'Xabar topilmadi.')

    def test_eslatma_soati_va_primerkadan_bir_soat_oldin(self):
        from apps.orders.models import Primerka
        bugun = timezone.localdate()
        z = self.zakaz(dan=bugun + timedelta(days=1))                             # «ertaga olib ketadi» eslatmasi
        self.soz(self.rahbar, eslatma=10)
        self.assertEqual(eslatmalarni_yoz(bugun, soat=8), 0)                      # hech kimning vaqti kelmagan
        self.assertEqual(eslatmalarni_yoz(bugun, soat=9), 1)                      # sotuvchi — standart 9:00
        self.assertEqual(set(Xabar.objects.filter(tur='eslatma').values_list('xodim_id', flat=True)), {self.malika.id})
        self.assertEqual(eslatmalarni_yoz(bugun, soat=10), 1)                     # rahbar — o'zi tanlagan 10:00
        self.assertEqual(eslatmalarni_yoz(bugun, soat=11), 0)
        p = Primerka.objects.create(salon=self.salon, zakaz=z, vaqt=timezone.now() + timedelta(minutes=50))
        self.assertEqual(primerka_eslatmalari(), 0)                               # hech kim yoqmagan
        self.soz(self.malika, primerka=True)
        self.assertEqual(primerka_eslatmalari(), 1)
        self.assertEqual(primerka_eslatmalari(), 0)                               # takrorlanmaydi
        x = Xabar.objects.get(tur='primerka_yaqin')
        self.assertEqual(x.xodim_id, self.malika.id)
        self.assertIn('primerka — bir soatdan kam qoldi', x.matn)
        Primerka.objects.filter(id=p.id).update(vaqt=timezone.now() + timedelta(hours=3))
        self.assertEqual(primerka_eslatmalari(), 0)                               # hali erta


class HaftalikTests(Base):
    def setUp(self):
        super().setUp()
        from . import haftalik
        self.h = haftalik
        self.bugun = timezone.localdate()
        self.dushanba = self.bugun - timedelta(days=self.bugun.weekday())  # shu hafta dushanbasi

    def tolov(self, kun, summa):
        t = Tolov.objects.create(salon=self.salon, tur=Tolov.Tur.AVANS, usul=Tolov.Usul.NAQD, summa=summa, xodim=self.malika,
                                 smena=self.smena)
        Tolov.objects.filter(id=t.id).update(vaqt=timezone.make_aware(timezone.datetime.combine(kun, time(12, 0))))

    def test_matn_tushum_osish_eng_kop_va_bosh_liboslar(self):
        self.smena = smena_ochish(salon=self.salon, xodim=self.malika, boshlangich_qoldiq=0)
        bosh = libos_yarat(self.salon, self.kat, 'B77', ijara_narxi=1_000_000)
        otgan = self.dushanba - timedelta(days=5)
        z = self.zakaz()  # o'tgan sanaga zakaz ochilmaydi — ochib, sanasini o'tgan haftaga suramiz
        type(z).objects.filter(id=z.id).update(olib_ketish=otgan, qaytarish=otgan + timedelta(days=2))
        self.tolov(otgan, 1_500_000)
        self.tolov(self.dushanba - timedelta(days=10), 1_000_000)   # undan oldingi hafta
        self.tolov(self.dushanba, 9_000_000)                        # shu hafta — hisobga kirmaydi
        m = self.h.haftalik_matn(self.salon, self.dushanba)
        dan, gacha = self.h.hafta_chegarasi(self.dushanba)
        self.assertEqual((dan, gacha), (self.dushanba - timedelta(days=7), self.dushanba - timedelta(days=1)))
        self.assertIn(f'Haftalik xulosa · {dan:%d.%m}–{gacha:%d.%m.%Y}', m)
        self.assertIn("Tushum: 1 500 000 so'm — oldingi haftadan 50% ko'p (1 000 000 so'm)", m)
        self.assertIn('Olib ketilgan liboslar: 1', m)
        self.assertIn('1. Libos A12 (A12) — 1 marta', m)
        self.assertIn('30 kundan beri zakazsiz: 1 ta libos', m)
        self.assertIn(f'{bosh.nomi} (B77)', m)
        self.assertIsNotNone(z)

    def test_bosh_hafta(self):
        m = self.h.haftalik_matn(self.salon, self.dushanba)
        self.assertIn("Tushum: 0 so'm — oldingi haftada tushum bo'lmagan", m)
        self.assertNotIn("Eng ko'p", m)

    def test_faqat_dushanba_soat_9_dan_keyin_bir_marta(self):
        self.assertEqual(self.h.haftalik_xulosalarni_yoz(self.dushanba, time(8, 59)), 0)
        self.assertEqual(self.h.haftalik_xulosalarni_yoz(self.dushanba + timedelta(days=1), time(10, 0)), 0)
        self.assertEqual(self.h.haftalik_xulosalarni_yoz(self.dushanba, time(9, 5)), 1)
        self.assertEqual(self.h.haftalik_xulosalarni_yoz(self.dushanba, time(11, 0)), 0)   # takrorlanmaydi
        x = Xabar.objects.get(tur='haftalik_xulosa')
        self.assertEqual(x.xodim_id, self.rahbar.id)  # sotuvchiga bormaydi
        self.rahbar.bot_ochirilgan = ['haftalik']
        self.rahbar.save()
        self.assertEqual(self.h.haftalik_xulosalarni_yoz(self.dushanba + timedelta(days=7), time(9, 5)), 0)  # o'zi o'chirgan


class EgaNazoratTests(Base):
    """Platforma holati: fon vazifalari va bot bir-birini kuzatadi; «Obunalar» ro'yxatlari."""

    def setUp(self):
        super().setUp()
        s = platforma_sozlama()
        s.telegram_chat_id = EGA_CHAT
        s.save()

    def test_toxtagan_vazifa_egaga_bir_marta_yoziladi_va_sogliq_503(self):
        from . import yurak
        from .models import Yurak
        self.assertEqual(self.client.get('/api/sogliq/').status_code, 200)       # hali ma'lumot yo'q — baholanmaydi
        yurak.ur('bot')
        yurak.ur('eslatma')
        self.assertEqual(yurak.nazorat('eslatma'), 0)
        Yurak.objects.filter(nom='bot').update(vaqt=timezone.now() - timedelta(minutes=12))
        r = self.client.get('/api/sogliq/')
        self.assertEqual((r.status_code, r.json()), (503, {'holat': 'xato', 'baza': True, 'fon': False}))
        self.assertEqual(yurak.nazorat('bot'), 0)                                 # o'zi haqida o'zi yozmaydi
        self.assertEqual(yurak.nazorat('eslatma'), 1)
        self.assertEqual(self.yuborilgan[-1][0], EGA_CHAT)
        self.assertIn('Bot jarayoni 12 daqiqadan beri ishlamayapti', self.yuborilgan[-1][1])
        self.assertEqual(yurak.nazorat('eslatma'), 0)                             # takrorlanmaydi
        self.yoz(EGA_CHAT, '🩺 Holat')
        self.assertIn("Bot jarayoni: ⚠️ to'xtagan", self.matnlar())
        self.assertIn("E'tibor talab qiladi: 1", self.matnlar())
        self.assertIn('Eslatmalar: ishlayapti', self.matnlar())
        yurak.ur('bot')
        self.assertIn('Bot jarayoni yana ishlayapti', self.yuborilgan[-1][1])
        self.assertEqual(self.client.get('/api/sogliq/').status_code, 200)
        self.bos(EGA_CHAT, 'e:holat')
        self.assertIn('Hammasi joyida.', self.matnlar())

    def test_obunalar_uch_royxat(self):
        bugun = timezone.localdate()
        Salon.objects.filter(id=self.salon.id).update(obuna_tugaydi=bugun + timedelta(days=3))
        eski = Salon.objects.create(nomi='Eski salon', login='eski', obuna_tugaydi=bugun - timedelta(days=10))
        uzoq = Salon.objects.create(nomi='Uzoq salon', login='uzoq', obuna_tugaydi=bugun + timedelta(days=40))
        self.yoz(EGA_CHAT, '🏢 Salonlar')
        self.assertIn('Yaqin 7 kunda tugaydi: 1', self.matnlar())
        self.assertIn('Muddati tugagan: 1', self.matnlar())
        self.bos(EGA_CHAT, 'e:ob_yaqin')
        self.assertIn('3 kun qoldi', self.matnlar())
        self.assertNotIn(eski.nomi, self.matnlar())
        self.assertNotIn(uzoq.nomi, self.matnlar())
        self.bos(EGA_CHAT, 'e:ob_tugagan')
        self.assertIn('Eski salon — obuna', self.matnlar())
        self.assertIn('10 kun oldin tugagan', self.matnlar())
        self.bos(EGA_CHAT, 'e:ob_tekshir')
        self.assertIn("Tekshirilishi kerak bo'lgan to'lov yo'q.", self.matnlar())


class FilialTests(Base):
    """Ko'p filialli salon: xabarlarda filial nomi, tushum filiallar bo'yicha, sotuvchiga faqat o'z filiali."""

    def setUp(self):
        super().setUp()
        from apps.orders.models import Zakaz
        from apps.tenants.models import Filial
        self.f1 = Filial.objects.create(salon=self.salon, nomi='Chilonzor')
        self.f2 = Filial.objects.create(salon=self.salon, nomi='Yunusobod')
        self.bugun = timezone.localdate()
        self.z = self.zakaz(dan=self.bugun + timedelta(days=1))
        Zakaz.objects.filter(id=self.z.id).update(filial=self.f1)
        self.z.refresh_from_db()

    def test_zakaz_matni_va_royxatlarda_filial(self):
        self.assertIn('🏬 Chilonzor', bot_menyu.zakaz_matni(self.z))
        from apps.orders.models import Zakaz
        Zakaz.objects.filter(id=self.z.id).update(olib_ketish=self.bugun)        # bugungi ishlar ro'yxatiga tushsin

        def matn():
            return bot_menyu.bugun_matni(Xodim.objects.get(id=self.malika.id))   # ilovadagi «Bugun» (sotuvchi)
        self.assertIn(f'#{self.z.raqam} · Dilnoza · +998901234567 · Chilonzor', matn())  # filialsiz xodim — filial nomi bilan
        Xodim.objects.filter(id=self.malika.id).update(filial=self.f2)            # sotuvchi boshqa filialda
        self.assertIn('· Yunusobod', matn())
        self.assertNotIn(f'#{self.z.raqam}', matn())
        Xodim.objects.filter(id=self.malika.id).update(filial=self.f1)
        self.assertIn(f'#{self.z.raqam} · Dilnoza', matn())
        self.f2.faol = False                                                      # bitta filial qolsa — nom ko'rsatilmaydi
        self.f2.save()
        self.assertNotIn('🏬', bot_menyu.zakaz_matni(self.z))

    def test_eslatma_boshqa_filial_sotuvchisiga_bormaydi(self):
        Xodim.objects.filter(id=self.malika.id).update(filial=self.f2)
        self.assertEqual(eslatmalarni_yoz(self.bugun), 1)                         # faqat rahbarga
        self.assertEqual(set(Xabar.objects.filter(tur='eslatma').values_list('xodim_id', flat=True)), {self.rahbar.id})
        Xodim.objects.filter(id=self.malika.id).update(filial=self.f1)
        self.assertEqual(eslatmalarni_yoz(self.bugun), 1)                         # o'z filiali — keladi

    def test_kunlik_va_haftalik_tushum_filiallar_boyicha(self):
        from . import haftalik
        from .management.commands.kunlik_hisobot import kunlik_matn
        smena = smena_ochish(salon=self.salon, xodim=self.malika, boshlangich_qoldiq=0)
        t = Tolov.objects.create(salon=self.salon, tur=Tolov.Tur.AVANS, usul=Tolov.Usul.NAQD, summa=1_500_000,
                                 xodim=self.malika, smena=smena, zakaz=self.z)
        self.assertIn("Tushum: 1 500 000 so'm\n  • Chilonzor — 1 500 000 so'm\n", kunlik_matn(self.salon, self.bugun))
        dushanba = self.bugun - timedelta(days=self.bugun.weekday())
        Tolov.objects.filter(id=t.id).update(vaqt=timezone.make_aware(
            timezone.datetime.combine(dushanba - timedelta(days=3), time(12, 0))))
        self.assertIn("  • Chilonzor — 1 500 000 so'm", haftalik.haftalik_matn(self.salon, dushanba))
        self.f2.delete()
        self.assertNotIn('•', kunlik_matn(self.salon, self.bugun))


class MinimalMenyuTests(Base):
    """Menyudan olingan tugmalar (2026-11-19): eski klaviaturadan bosilsa ham ishlaydi va yangi menyu yuboriladi."""

    def test_eski_tugmalar_ishlaydi_va_yangi_menyu_keladi(self):
        self.yoz(SOTUVCHI_CHAT, '🔍 Zakaz qidirish')
        chat, matn, _, kw = self.yuborilgan[-1]
        self.assertIn('qidirmayman', matn)
        self.assertNotIn('🔍 Zakaz qidirish', [t['text'] for q in kw['klaviatura']['keyboard'] for t in q])
        self.yoz(RAHBAR_CHAT, "💳 To'lov")
        self.assertIn("💳 To'lov · EZAZ", self.yuborilgan[0][1])
        self.assertIn('Menyu yangilandi', self.yuborilgan[-1][1])
        self.assertTrue(self.yuborilgan[-1][3]['klaviatura']['keyboard'])
        # to'lov ma'lumotini kutayotganda eski tugma bosilsa — u to'lov ma'lumoti bo'lib saqlanmaydi
        s = platforma_sozlama()
        s.telegram_chat_id = EGA_CHAT
        s.save()
        yangilanishni_ishla({'message': {'text': '💼 Obunalar', 'chat': {'id': EGA_CHAT, 'type': 'private'},
                                         'reply_to_message': {'text': bot_menyu.TOLOV_SORAV + '.'}}})
        self.assertEqual(platforma_sozlama().tolov_malumoti, '')

    def test_tolov_sozlamalarda_va_obuna_eslatmasida(self):
        self.yoz(RAHBAR_CHAT, '⚙️ Sozlamalar')
        self.assertEqual(self.yuborilgan[-1][2][-2][0]['callback_data'], f'm:{self.rahbar.id}:tolov')  # oxirgisi — yd:1
        self.yoz(SOTUVCHI_CHAT, '⚙️ Sozlamalar')
        self.assertNotIn(':tolov', str(self.yuborilgan[-1][2]))
        bugun = timezone.localdate()
        Salon.objects.filter(id=self.salon.id).update(sinov_tugaydi=bugun + timedelta(days=3))
        bot_menyu.obuna_ogohlantirishi(bugun, time(10, 0))
        self.assertEqual(Xabar.objects.get(tur='obuna_muddati').tugmalar[0][0]['callback_data'], f'm:{self.rahbar.id}:tolov')
        self.assertIn("💳 To'lov · EZAZ", self.bos(RAHBAR_CHAT, f'm:{self.rahbar.id}:tolov'))


class QotishTests(Base):
    """Tugma eskirgan bo'lsa (bot band bo'lib qolgan) yoki tahrir rad etilsa ham javob baribir yetib boradi."""

    def setUp(self):
        super().setUp()

        def api(metod, **kw):
            if metod in ('answerCallbackQuery', 'editMessageText'):
                raise telegram.TelegramXatosi('HTTP 400 Bad Request: query is too old')
        self.api.side_effect = api

    def test_eskirgan_tugma_javobni_toxtatmaydi(self):
        self.bos(RAHBAR_CHAT, f'm:{self.rahbar.id}:kassa')
        self.assertIn('Kassa yopiq', self.matnlar())
        self.assertIn('Saqlandi', yangilanishni_ishla({'callback_query': {
            'id': '1', 'from': {'id': RAHBAR_CHAT}, 'data': f's:{self.rahbar.id}:maxfiy:1',
            'message': {'chat': {'id': RAHBAR_CHAT}, 'message_id': 5}}}))
        self.rahbar.refresh_from_db()
        self.assertTrue(self.rahbar.bot_sozlama['maxfiy'])

    def test_navbat_vaqt_chegarasida_toxtaydi(self):
        self.zakaz()
        self.zakaz(dan=self.dan + timedelta(days=5), telefon='+998907777777')
        self.assertEqual(Xabar.objects.filter(holat=Xabar.Holat.KUTILMOQDA).count(), 4)
        self.assertEqual(services.kutayotganlarni_yubor(muddat=1e-9), 1)  # bittasidan keyin to'xtadi
        self.assertEqual(services.kutayotganlarni_yubor(), 3)

    def test_bot_aylanishi_xatodan_keyin_davom_etadi(self):
        from io import StringIO

        from django.core.management import call_command

        from .management.commands import telegram_bot as tb
        offsetlar = []

        def api(metod, **kw):
            if metod != 'getUpdates':
                return None
            offsetlar.append(kw['offset'])
            if len(offsetlar) == 1:
                return [{'update_id': 7, 'message': {'text': '📅 Ertaga', 'chat': {'id': RAHBAR_CHAT, 'type': 'private'}}}]
            if len(offsetlar) == 2:
                raise RuntimeError('baza uzildi')  # kutilmagan xato aylanishni to'xtatmaydi
            raise KeyboardInterrupt
        self.api.side_effect = api
        xato = StringIO()
        with mock.patch.object(tb, 'close_old_connections'), mock.patch.object(tb.time, 'sleep'):
            call_command('telegram_bot', stdout=StringIO(), stderr=xato)
        self.assertEqual(offsetlar, [0, 8, 8])
        self.assertIn('olib tashlandi', self.matnlar())  # eski menyu tugmasi — tushuntirish
        self.assertTrue(self.yuborilgan[-1][3]['klaviatura']['keyboard'])  # javob bilan yangi menyu ham ketdi
        self.assertIn('Aylanishda xato: RuntimeError: baza uzildi', xato.getvalue())


class UchinchiVariantTests(Base):
    """Pastki menyu 3-variant (2026-11-19): «Bugun» xabari, yangilash, arxiv oluvchilar, tugma statistikasi."""

    def tugma(self, chat, data):
        self.api.reset_mock()
        return yangilanishni_ishla({'callback_query': {'id': '1', 'from': {'id': chat}, 'data': data,
                                                      'message': {'chat': {'id': chat}, 'message_id': 7}}})

    def test_eski_bugun_xabaridagi_yangilash_tugmasi(self):
        # eski «📊 Bugun» xabari ostidagi «🔄 Yangilash»: bo'lim olib tashlangan — qisqa javob, xabar o'zgartirilmaydi
        self.assertEqual(self.tugma(RAHBAR_CHAT, f'b:{self.rahbar.id}'), bot_menyu.OLINGAN_QISQA)
        metodlar = [c[0][0] for c in self.api.call_args_list]
        self.assertIn('answerCallbackQuery', metodlar)
        self.assertNotIn('editMessageText', metodlar)

    def test_sotuvchining_bugun_matni_primerka_bilan(self):
        from apps.orders.models import Primerka
        z = self.zakaz()
        vaqt = timezone.localtime().replace(hour=15, minute=30)
        Primerka.objects.create(salon=self.salon, zakaz=z, vaqt=vaqt)
        m = bot_menyu.bugun_matni(self.malika)
        self.assertIn(f'15:30 · #{z.raqam} · Dilnoza', m)
        self.assertIn('Bugun olib ketiladi', m)

    def test_arxiv_filialning_barcha_sotuvchilariga(self):
        from apps.orders.models import Zakaz
        from apps.tenants.models import Filial
        f1 = Filial.objects.create(salon=self.salon, nomi='Chilonzor')
        f2 = Filial.objects.create(salon=self.salon, nomi='Yunusobod')
        kamola = Xodim.objects.create(salon=self.salon, ism='Kamola', rol=Xodim.Rol.SOTUVCHI, filial=f1)
        nodir = Xodim.objects.create(salon=self.salon, ism='Nodir', rol=Xodim.Rol.SOTUVCHI, filial=f2)
        kassir = Xodim.objects.create(salon=self.salon, ism='Kassir', rol=Xodim.Rol.KASSIR, filial=f1)
        z = self.zakaz()
        Zakaz.objects.filter(id=z.id).update(filial=f1)
        z.refresh_from_db()
        self.assertEqual({x.id for x in services.arxiv_oluvchilar(z)},
                         {self.rahbar.id, self.malika.id, kamola.id})        # Nodir — boshqa filial, kassir — sotuvchi emas
        self.assertNotIn(nodir.id, {x.id for x in services.arxiv_oluvchilar(z)})
        self.assertNotIn(kassir.id, {x.id for x in services.arxiv_oluvchilar(z)})

    def test_tugma_statistikasi_holatda(self):
        s = platforma_sozlama()
        s.telegram_chat_id = EGA_CHAT
        s.save()
        self.yoz(RAHBAR_CHAT, '💰 Kassa')
        self.yoz(RAHBAR_CHAT, '💰 Kassa')
        self.yoz(RAHBAR_CHAT, '125')
        self.bos(EGA_CHAT, 'e:holat')
        m = self.matnlar()
        self.assertIn('Bot tugmalari (30 kun):', m)
        self.assertIn('• menyu:kassa — 2', m)
        self.assertIn('• yozish:qidiruv — 1', m)

    def test_kunlik_hisobotda_bekor_qilinganlar(self):
        from apps.orders.models import ZakazTarixi
        from .management.commands.kunlik_hisobot import kunlik_matn
        self.assertNotIn('Bekor qilingan', kunlik_matn(self.salon, timezone.localdate()))
        z = self.zakaz()
        ZakazTarixi.objects.create(salon=self.salon, zakaz=z, xodim=self.malika, harakat='bekor_qilindi')
        self.assertIn('Bekor qilingan zakazlar: 1', kunlik_matn(self.salon, timezone.localdate()))


class EkranTozalashTests(Base):
    """Tugma bosilganda oldingi menyu javobi va tugma xabari o'chadi; avtomatik xabarlar qoladi."""
    def setUp(self):
        super().setUp()
        self.raqam = iter(range(700, 800))
        telegram.xabar_yubor.side_effect = lambda chat, matn, tugmalar=None, **kw: (
            self.yuborilgan.append((chat, matn, tugmalar, kw)) or {'message_id': next(self.raqam)})

    def tugma(self, matn, mid):
        self.yuborilgan.clear()
        self.api.reset_mock()
        return yangilanishni_ishla({'message': {'message_id': mid, 'text': matn, 'chat': {'id': RAHBAR_CHAT, 'type': 'private'}}})

    def ochirilgan(self):
        return [kw['message_ids'] for metod, kw in ((c[0][0], c[1]) for c in self.api.call_args_list) if metod == 'deleteMessages']

    def test_oldingi_menyu_javobi_va_tugma_xabari_ochadi(self):
        from .models import MenyuXabari
        self.tugma('💰 Kassa', 50)
        (birinchi,) = MenyuXabari.objects.filter(chat_id=RAHBAR_CHAT).values_list('xabar_id', flat=True)
        self.assertEqual(self.ochirilgan(), [[50]])  # birinchi marta — faqat tugma xabari
        self.assertIsNone(self.yuborilgan[0][3].get('klaviatura'))  # menyu javobiga pastki menyu qayta qo'shilmaydi
        telegram.xabar_yubor(RAHBAR_CHAT, 'Avtomatik eslatma')  # ro'yxatga kirmaydi
        self.tugma('💰 Kassa', 51)
        self.assertEqual(self.ochirilgan(), [[birinchi, 51]])
        self.assertEqual(MenyuXabari.objects.filter(chat_id=RAHBAR_CHAT).count(), 1)
        # raqamning o'zi: «qidirmayman» javobi (xizmat xabari) — yozilgan raqam o'chadi, menyu ekrani joyida qoladi
        self.tugma('125', 52)
        self.assertIn('qidirmayman', self.yuborilgan[-1][1])
        self.assertEqual(self.ochirilgan(), [[52]])

    def test_xizmat_javoblari_chatda_yigilmaydi(self):
        # egasi, 2026-11-28: «botni ichida chat to'lib ketayotgani yoqmayapti»
        from .models import MenyuXabari
        self.tugma('/start', 80)
        (start1,) = MenyuXabari.objects.filter(chat_id=RAHBAR_CHAT, xizmat=True).values_list('xabar_id', flat=True)
        self.assertEqual(self.ochirilgan(), [[80]])  # buyruq xabari o'chadi; javob (menyu shu bilan kelgan) qoladi
        self.assertTrue(self.yuborilgan[-1][3].get('klaviatura'))
        self.tugma('/start', 81)
        self.assertEqual(self.ochirilgan(), [[start1, 81]])  # yangi javob yuborilgach eskisi o'chadi — bittasi qoladi
        self.assertEqual(MenyuXabari.objects.filter(chat_id=RAHBAR_CHAT, xizmat=True).count(), 1)
        # menyu tugmasi xizmat javobini o'chirmaydi (pastki menyu o'sha xabarga bog'langan)
        (start2,) = MenyuXabari.objects.filter(chat_id=RAHBAR_CHAT, xizmat=True).values_list('xabar_id', flat=True)
        self.tugma('💰 Kassa', 82)
        self.assertEqual(self.ochirilgan(), [[82]])
        (ekran,) = MenyuXabari.objects.filter(chat_id=RAHBAR_CHAT, xizmat=False).values_list('xabar_id', flat=True)
        # /yordam: menyu ekrani va buyruq o'chadi, kirish matni yangi ekran bo'ladi
        platforma_sozlama().__class__.objects.filter(id=1).update(telegram_chat_id=EGA_CHAT)
        self.tugma('/yordam', 83)
        self.assertEqual(self.ochirilgan(), [[ekran, 83]])
        (kirish,) = MenyuXabari.objects.filter(chat_id=RAHBAR_CHAT, xizmat=False).values_list('xabar_id', flat=True)
        # /bekor: «rejim tugadi» oldingi xizmat javobi (/start) o'rniga; kirish matni keyingi tugmada o'chadi
        self.tugma('/bekor', 84)
        self.assertIn('rejimi tugadi', self.yuborilgan[-1][1])
        self.assertEqual(self.ochirilgan(), [[start2, 84]])
        self.tugma('💰 Kassa', 85)
        self.assertEqual(self.ochirilgan(), [[kirish, 85]])

    def test_xabar_ostidagi_tugma_ham_ekranni_almashtiradi(self):
        from .models import MenyuXabari
        self.tugma('💰 Kassa', 60)
        eski = MenyuXabari.objects.get(chat_id=RAHBAR_CHAT).xabar_id
        self.api.reset_mock()
        yangilanishni_ishla({'callback_query': {'id': '1', 'from': {'id': RAHBAR_CHAT}, 'data': f'm:{self.rahbar.id}:kassa'}})
        self.assertEqual(self.ochirilgan(), [[eski]])
        self.assertNotEqual(MenyuXabari.objects.get(chat_id=RAHBAR_CHAT).xabar_id, eski)

    def test_48_soatdan_eski_xabar_ochirilmaydi(self):
        from .models import MenyuXabari
        self.tugma('💰 Kassa', 70)
        MenyuXabari.objects.update(yaratilgan=timezone.now() - timedelta(hours=50))
        self.tugma('💰 Kassa', 71)
        self.assertEqual(self.ochirilgan(), [[71]])
