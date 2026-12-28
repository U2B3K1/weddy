from datetime import timedelta
from unittest import mock

from django.core.cache import cache
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from apps.bookings.tests import libos_yarat, salon_yarat
from apps.cash.models import Tolov
from apps.cash.services import smena_ochish, tolov_qabul
from apps.orders.models import Zakaz
from apps.orders.rental import libos_berish
from apps.orders.services import zakaz_yaratish
from apps.tenants.auth import make_staff_token
from apps.tenants.models import Xodim, sozlama

from . import sms
from .models import SmsXabar

ESKIZ = dict(ESKIZ_EMAIL='salon@example.uz', ESKIZ_PASSWORD='maxfiy', ESKIZ_FROM='4546')


class SmsBase(TestCase):
    def setUp(self):
        cache.clear()
        self.salon, self.malika, self.kat = salon_yarat()
        self.salon.telefon = '+998712000000'
        self.salon.save()
        self.rahbar = Xodim.objects.create(salon=self.salon, ism='Rahbar', rol=Xodim.Rol.RAHBAR)
        self.bugun = timezone.localdate()
        self.ertaga = self.bugun + timedelta(days=1)
        smena_ochish(salon=self.salon, xodim=self.malika, boshlangich_qoldiq=0)
        soz = sozlama(self.salon)
        soz.sms_eslatma = True
        soz.save()

    def zakaz(self, artikul, telefon, dan, gacha, avans=400_000):
        l = libos_yarat(self.salon, self.kat, artikul, ijara_narxi=1_000_000)
        z = zakaz_yaratish(salon=self.salon, xodim=self.malika, telefon=telefon, olib_ketish=dan, qaytarish=gacha, libos_idlari=[l.id])
        if avans:
            tolov_qabul(salon=self.salon, xodim=self.malika, tur=Tolov.Tur.AVANS, summa=avans, zakaz=z)
        return z


class TelefonTests(TestCase):
    def test_raqamni_meyorlash(self):
        for kirish, kutilgan in (('+998 90 123-45-67', '998901234567'), ('901234567', '998901234567'), ('998901234567', '998901234567'),
                                 ('+7 900 123 45 67', None), ('12345', None), ('', None),
                                 # (627) migratsiyada normallashmay qolgan eski yozuvlar — `telefon_normal` bilan bir xil qoida
                                 ('8 90 123 45 67', '998901234567'), ('00998 90 123 45 67', '998901234567')):
            self.assertEqual(sms.telefon_raqami(kirish), kutilgan, kirish)


class EslatmaTests(SmsBase):
    def test_ertangi_olib_ketish_va_qaytarish(self):
        self.zakaz('A', '+998901112233', self.ertaga, self.ertaga + timedelta(days=2))            # ertaga olib ketadi
        b = self.zakaz('B', '+998902223344', self.bugun, self.ertaga, avans=1_000_000)             # ertaga qaytaradi
        libos_berish(salon=self.salon, xodim=self.malika, zakaz=b, zaloglar=[{'turi': 'pul', 'summa': 100_000}])
        self.zakaz('C', '+998903334455', self.ertaga + timedelta(days=5), self.ertaga + timedelta(days=6))  # hali erta
        self.zakaz('D', '+998904445566', self.ertaga, self.ertaga + timedelta(days=1), avans=0)    # avanssiz — vaqtinchalik bron
        self.assertEqual(sms.eslatmalarni_yoz(), 2)
        x = SmsXabar.objects.get(tur='olib_ketish_ertaga')
        self.assertEqual(x.telefon, '+998901112233')
        self.assertIn("Qoldiq to'lov: 600 000 so'm", x.matn)
        self.assertIn(f'{self.ertaga:%d.%m}', x.matn)
        self.assertIn('+998712000000', x.matn)
        self.assertEqual(SmsXabar.objects.get(tur='qaytarish_ertaga').telefon, '+998902223344')
        self.assertEqual(sms.eslatmalarni_yoz(), 0)  # takrorlanmaydi

    def test_bir_salon_xatosi_boshqalarini_toxtatmaydi(self):
        # (70) kabi: bitta salondagi kutilmagan xato qolgan salonlar mijozlarini eslatmasiz qoldirmasin
        salon2, malika2, kat2 = salon_yarat('ikkinchi')
        smena_ochish(salon=salon2, xodim=malika2, boshlangich_qoldiq=0)
        soz = sozlama(salon2)
        soz.sms_eslatma = True
        soz.save()
        self.zakaz('A', '+998901112233', self.ertaga, self.ertaga + timedelta(days=2))
        l = libos_yarat(salon2, kat2, 'B', ijara_narxi=1_000_000)
        z2 = zakaz_yaratish(salon=salon2, xodim=malika2, telefon='+998905556677', olib_ketish=self.ertaga,
                            qaytarish=self.ertaga + timedelta(days=2), libos_idlari=[l.id])
        tolov_qabul(salon=salon2, xodim=malika2, tur=Tolov.Tur.AVANS, summa=400_000, zakaz=z2)
        asl = sms.shablon

        def shablon(salon, tur):
            if getattr(salon, 'id', salon) == self.salon.id:
                raise ValueError('sinov')
            return asl(salon, tur)
        with mock.patch.object(sms, 'shablon', shablon), self.assertLogs(level='ERROR'):
            self.assertEqual(sms.eslatmalarni_yoz(), 1)
        self.assertEqual(list(SmsXabar.objects.values_list('salon_id', flat=True)), [salon2.id])

    def test_ochirilgan_salonga_yozilmaydi(self):  # standart holat
        soz = sozlama(self.salon)
        soz.sms_eslatma = False
        soz.save()
        self.zakaz('A', '+998901112233', self.ertaga, self.ertaga + timedelta(days=2))
        self.assertEqual(sms.eslatmalarni_yoz(), 0)

    def test_sana_kochsa_yangi_eslatma(self):
        z = self.zakaz('A', '+998901112233', self.ertaga, self.ertaga + timedelta(days=2))
        self.assertEqual(sms.eslatmalarni_yoz(), 1)
        Zakaz.objects.filter(id=z.id).update(olib_ketish=self.ertaga + timedelta(days=1), qaytarish=self.ertaga + timedelta(days=3))
        self.assertEqual(sms.eslatmalarni_yoz(self.ertaga), 1)


class YuborishTests(SmsBase):
    def setUp(self):
        super().setUp()
        self.zakaz('A', '+998901112233', self.ertaga, self.ertaga + timedelta(days=2))
        sms.eslatmalarni_yoz()

    def test_sozlanmagan_bolsa_kutadi(self):
        self.assertFalse(sms.sozlangan())
        with mock.patch.object(sms, '_sorov') as s:
            self.assertEqual(sms.kutayotganlarni_yubor(), 0)
        s.assert_not_called()
        self.assertEqual(SmsXabar.objects.get().holat, 'kutilmoqda')

    @override_settings(**ESKIZ)
    def test_javob_kelmasa_qayta_yuborilmaydi(self):
        """Eskiz so'rovni olib, javobi kechiksa (o'qishda timeout) yoki buzuq kelsa — SMS ketgan bo'lishi mumkin: fon oqimi
        uni navbatda qoldirardi va soatlik cron qayta yuborib, mijozga ikkita SMS (va salonga ikki haq) ketardi.
        Ulanib bo'lmasa (URLError) — aniq ketmagan, navbatda qoladi."""
        x = SmsXabar.objects.get()
        yuborish = []

        def soxta(xato):
            def f(yol, maydonlar, token=None):
                if yol == '/auth/login':
                    return {'data': {'token': 'T1'}}
                yuborish.append(1)
                raise sms.SmsXatosi(xato)
            return f
        for xato in ('TimeoutError', 'ValueError', 'HTTP 502'):
            SmsXabar.objects.filter(id=x.id).update(holat='kutilmoqda', xato_matni='')
            with mock.patch.object(sms, '_sorov', side_effect=soxta(xato)):
                sms._bittasini_yubor(x.id)  # fon oqimi
            x.refresh_from_db()
            self.assertEqual(x.holat, 'xato', xato)
        SmsXabar.objects.filter(id=x.id).update(holat='kutilmoqda', xato_matni='')
        with mock.patch.object(sms, '_sorov', side_effect=soxta('URLError')):
            self.assertIsNone(sms._bittasini_yubor(x.id))
        x.refresh_from_db()
        self.assertEqual(x.holat, 'kutilmoqda')

    @override_settings(**ESKIZ)
    def test_yuborish(self):
        chaqiruvlar = []

        def soxta(yol, maydonlar, token=None):
            chaqiruvlar.append((yol, maydonlar, token))
            return {'data': {'token': 'T1'}} if yol == '/auth/login' else {'status': 'waiting'}

        with mock.patch.object(sms, '_sorov', side_effect=soxta):
            self.assertEqual(sms.kutayotganlarni_yubor(), 1)
            self.assertEqual(sms.kutayotganlarni_yubor(), 0)
        x = SmsXabar.objects.get()
        self.assertEqual((x.holat, x.yuborilgan is not None), ('yuborildi', True))
        self.assertEqual([c[0] for c in chaqiruvlar], ['/auth/login', '/message/sms/send'])
        yol, maydonlar, token = chaqiruvlar[1]
        self.assertEqual((maydonlar['mobile_phone'], maydonlar['from'], token), ('998901112233', '4546', 'T1'))

    @override_settings(**ESKIZ)
    def test_token_eskirsa_yangilanadi(self):
        cache.set(f'{sms.TOKEN_KESH}:salon@example.uz', 'ESKI')
        tokenlar = []

        def soxta(yol, maydonlar, token=None):
            if yol == '/auth/login':
                return {'data': {'token': 'YANGI'}}
            tokenlar.append(token)
            if token == 'ESKI':
                raise sms.SmsXatosi('401')
            return {'status': 'waiting'}

        with mock.patch.object(sms, '_sorov', side_effect=soxta):
            self.assertEqual(sms.kutayotganlarni_yubor(), 1)
        self.assertEqual(tokenlar, ['ESKI', 'YANGI'])

    @override_settings(**ESKIZ)
    def test_xato_va_notogri_raqam(self):
        SmsXabar.objects.update(telefon='+7 900 000 00 00')
        with mock.patch.object(sms, '_sorov', return_value={'data': {'token': 'T'}}):
            self.assertEqual(sms.kutayotganlarni_yubor(), 0)
        x = SmsXabar.objects.get()
        self.assertEqual((x.holat, x.xato_matni), ('xato', "Telefon raqami noto'g'ri."))

    @override_settings(**ESKIZ)
    def test_navbatda_kutganda_sana_kochsa_yoki_erta_qaytsa_eslatma_ketmaydi(self):
        # Shlyuz uzilib eslatma navbatda qolganda zakaz ko'chirildi: «ertaga olib ketasiz» degan SMS endi noto'g'ri
        x = SmsXabar.objects.get()
        Zakaz.objects.filter(id=x.zakaz_id).update(olib_ketish=self.ertaga + timedelta(days=5),
                                                    qaytarish=self.ertaga + timedelta(days=7))
        with mock.patch.object(sms, '_sorov', return_value={'data': {'token': 'T'}, 'status': 'waiting'}) as s:
            self.assertEqual(sms.kutayotganlarni_yubor(), 0)
        s.assert_not_called()
        self.assertEqual(SmsXabar.objects.get(id=x.id).holat, 'xato')
        # egizagi: «ertaga qaytarasiz» eslatmasi kutib turganda libos bugun erta qaytdi
        b = self.zakaz('B', '+998902223344', self.bugun, self.ertaga, avans=1_000_000)
        libos_berish(salon=self.salon, xodim=self.malika, zakaz=b, zaloglar=[{'turi': 'pul', 'summa': 100_000}])
        sms.eslatmalarni_yoz()
        q = SmsXabar.objects.get(tur='qaytarish_ertaga')
        Zakaz.objects.filter(id=b.id).update(holat=Zakaz.Holat.YOPILDI)
        with mock.patch.object(sms, '_sorov', return_value={'data': {'token': 'T'}, 'status': 'waiting'}) as s:
            self.assertEqual(sms.kutayotganlarni_yubor(), 0)
        s.assert_not_called()
        self.assertEqual(SmsXabar.objects.get(id=q.id).holat, 'xato')

    @override_settings(**ESKIZ)
    def test_navbatda_kutganda_qoldiq_tolansa_sms_yangi_qoldiqni_aytadi(self):
        # (252) egizagi: SMS da yozilgan paytdagi qoldiq (600 000) turardi, mijoz shu orada to'lagan bo'lsa ham
        x = SmsXabar.objects.get()
        self.assertIn("600 000", x.matn)
        tolov_qabul(salon=self.salon, xodim=self.malika, tur=Tolov.Tur.QOLDIQ, summa=600_000, zakaz=x.zakaz)
        ketdi = []

        def soxta(yol, maydonlar, token=None):
            if yol != '/auth/login':
                ketdi.append(maydonlar['message'])
            return {'data': {'token': 'T'}, 'status': 'waiting'}
        with mock.patch.object(sms, '_sorov', side_effect=soxta):
            self.assertEqual(sms.kutayotganlarni_yubor(), 1)
        self.assertEqual(len(ketdi), 1)
        self.assertIn("Qoldiq to'lov: 0 so'm", ketdi[0])
        self.assertNotIn('600 000', SmsXabar.objects.get(id=x.id).matn)

    def test_navbatdagi_kvitansiya_tolov_tuzatilsa_yangi_summani_aytadi(self):
        # (256) dagi kuzatuv: shlyuz uzilganda kvitansiya navbatda qoladi; shu orada rahbar summani tuzatsa
        # (100 000 o'rniga 1 000 000 yozilgan edi), mijozga eski — noto'g'ri — summa borardi
        from apps.cash.services import tolov_tuzatish
        soz = sozlama(self.salon)
        soz.sms_kvitansiya = True
        soz.save()
        z = self.zakaz('K', '+998905550011', self.ertaga + timedelta(days=3), self.ertaga + timedelta(days=4), avans=0)
        t = tolov_qabul(salon=self.salon, xodim=self.malika, tur=Tolov.Tur.AVANS, summa=1_000_000, zakaz=z)
        x = SmsXabar.objects.get(tur='tolov_kvitansiya')
        self.assertIn('1 000 000', x.matn)
        tolov_tuzatish(salon=self.salon, rahbar=self.rahbar, tolov=t, summa=100_000, sabab='bir nol ortiqcha')
        SmsXabar.objects.filter(id=x.id).update(yaratilgan=timezone.now() - timedelta(minutes=5))
        ketdi = []

        def soxta(yol, maydonlar, token=None):
            if yol != '/auth/login':
                ketdi.append(maydonlar['message'])
            return {'data': {'token': 'T'}, 'status': 'waiting'}
        with override_settings(**ESKIZ), mock.patch.object(sms, '_sorov', side_effect=soxta):
            sms.kutayotganlarni_yubor()
        kv = [m for m in ketdi if 'qabul qilindi' in m]
        self.assertEqual(len(kv), 1, ketdi)
        self.assertIn("uchun 100 000 so'm", kv[0])
        self.assertIn("To'langan: 100 000 / 1 000 000", kv[0])

    @override_settings(**ESKIZ)
    def test_eskirgan_eslatma_yuborilmaydi(self):
        SmsXabar.objects.update(yaratilgan=timezone.now() - timedelta(days=2))
        with mock.patch.object(sms, '_sorov') as s:
            self.assertEqual(sms.kutayotganlarni_yubor(), 0)
        s.assert_not_called()
        self.assertEqual(SmsXabar.objects.get().holat, 'xato')

    def test_buyruq_va_jurnal_api(self):
        call_command('sms_eslatmalar')
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION='Bearer ' + make_staff_token(self.rahbar))
        j = c.get('/api/sms/')
        self.assertEqual((j.status_code, j.data['sozlangan'], len(j.data['xabarlar']), j.data['xabarlar'][0]['holat']), (200, False, 1, 'kutilmoqda'))
        c.credentials(HTTP_AUTHORIZATION='Bearer ' + make_staff_token(self.malika))
        self.assertEqual(c.get('/api/sms/').status_code, 403)
        # boshqa salon jurnali ko'rinmaydi
        salon2, _, _ = salon_yarat('boshqa')
        r2 = Xodim.objects.create(salon=salon2, ism='R2', rol=Xodim.Rol.RAHBAR)
        c.credentials(HTTP_AUTHORIZATION='Bearer ' + make_staff_token(r2))
        self.assertEqual(c.get('/api/sms/').data['xabarlar'], [])
