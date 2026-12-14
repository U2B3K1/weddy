"""(330) Xabar va ro'yxatlardagi raqamlar: SMS navbati, haftalik «zakazsiz» liboslar, kesilgan ro'yxatlar tartibi."""
from datetime import timedelta
from unittest import mock

from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from apps.bookings.tests import libos_yarat, salon_yarat
from apps.catalog.models import Libos
from apps.finance.statistika import bosh_liboslar, libos_samaradorligi
from apps.orders.models import QaytarishAkti, Zakaz
from apps.orders.rental import libos_berish
from apps.tenants.auth import make_staff_token
from apps.tenants.models import Integratsiya

from . import sms
from .haftalik import haftalik_matn
from .models import SmsXabar
from .test_sms import ESKIZ, SmsBase


class SmsNavbatiTests(SmsBase):
    def test_sozlanmagan_salon_boshqalarni_tosmaydi(self):
        """SMS hisobi yo'q salonning kutayotgan xabarlari hisobi bor salon SMS ini to'sib qo'ymasin."""
        boshqa, _, _ = salon_yarat('Boshqa')
        for i in range(5):
            SmsXabar.objects.create(salon=self.salon, telefon='+998901112233', tur='x', matn='a', kalit=f'a{i}')
        Integratsiya.objects.create(salon=boshqa, eskiz_email='b@example.uz', eskiz_parol='maxfiy')
        x = SmsXabar.objects.create(salon=boshqa, telefon='+998901112244', tur='x', matn='b', kalit='b')
        with override_settings(ESKIZ_EMAIL='', ESKIZ_PASSWORD=''), mock.patch.object(sms, 'yubor') as y:
            self.assertEqual(sms.kutayotganlarni_yubor(chegara=3), 1)
        self.assertEqual(y.call_count, 1)
        x.refresh_from_db()
        self.assertEqual(x.holat, SmsXabar.Holat.YUBORILDI)
        self.assertEqual(SmsXabar.objects.filter(salon=self.salon, holat=SmsXabar.Holat.KUTILMOQDA).count(), 5)

    @override_settings(**ESKIZ)
    def test_aloqa_uzilsa_keyin_yana_urinadi(self):
        """Eskiz'ga ulanib bo'lmasa eslatma yo'qolmaydi: shu kuni qayta yuboriladi; ertasiga «ertaga …» ketmaydi."""
        x = SmsXabar.objects.create(salon=self.salon, telefon='+998901112233', tur='olib_ketish_ertaga', matn='a', kalit='a')
        with mock.patch.object(sms, '_sorov', side_effect=sms.SmsXatosi('URLError')):
            self.assertEqual(sms.kutayotganlarni_yubor(), 0)
        x.refresh_from_db()
        self.assertEqual((x.holat, x.xato_matni), ('kutilmoqda', 'URLError'))
        with mock.patch.object(sms, '_sorov', return_value={'data': {'token': 'T'}}):
            self.assertEqual(sms.kutayotganlarni_yubor(), 1)
        kun_boshi = timezone.localtime().replace(hour=0, minute=0, second=0, microsecond=0)
        kecha = SmsXabar.objects.create(salon=self.salon, telefon='+998901112233', tur='olib_ketish_ertaga', matn='b', kalit='b')
        SmsXabar.objects.filter(id=kecha.id).update(yaratilgan=kun_boshi - timedelta(minutes=1))
        with mock.patch.object(sms, '_sorov') as s:
            self.assertEqual(sms.kutayotganlarni_yubor(), 0)
        s.assert_not_called()


class MijozdagiLibosTests(SmsBase):
    def berilgan(self, artikul, telefon, olib, qaytar):
        """`olib` kuni berilgan zakaz (sanalari orqaga suriladi)."""
        z = self.zakaz(artikul, telefon, self.bugun, self.ertaga, avans=1_000_000)
        libos_berish(salon=self.salon, xodim=self.malika, zakaz=z, zaloglar=[{'turi': 'pul', 'summa': 100_000}])
        Zakaz.objects.filter(id=z.id).update(olib_ketish=self.bugun - timedelta(days=olib), qaytarish=self.bugun - timedelta(days=qaytar))
        Libos.objects.filter(artikul=artikul, salon=self.salon).update(yaratilgan=z.yaratilgan - timedelta(days=200), tannarx=50_000_000)
        return z

    def test_mijozdagi_libos_zakazsiz_emas(self):
        self.berilgan('MIJ', '+998901112233', 70, 65)   # 65 kundan beri qaytarilmagan
        q = self.berilgan('QAY', '+998902223344', 35, 5)  # uzoq ijara: 5 kun oldin qaytgan
        Zakaz.objects.filter(id=q.id).update(holat=Zakaz.Holat.YOPILDI)
        l = libos_yarat(self.salon, self.kat, 'BOS', ijara_narxi=1_000_000)
        Libos.objects.filter(id=l.id).update(yaratilgan=l.yaratilgan - timedelta(days=200), tannarx=50_000_000)
        matn = haftalik_matn(self.salon, self.bugun)
        self.assertIn('30 kundan beri zakazsiz: 1 ta libos', matn)
        self.assertIn('(BOS)', matn.split('zakazsiz')[1])
        nomlar = [x[0].split()[0] for x in bosh_liboslar(self.salon, self.bugun, self.bugun, kun=60)['qatorlar']]
        self.assertEqual(nomlar, ['BOS'])

    def test_bosh_kun_qaytgan_kundan(self):
        """«Bo'sh turgan kun» berilgan kundan emas, qaytgan kundan sanaladi (kechikib qaytgani ham hisobda)."""
        z = self.berilgan('KEC', '+998901112233', 40, 38)
        Zakaz.objects.filter(id=z.id).update(holat=Zakaz.Holat.YOPILDI)
        QaytarishAkti.objects.create(salon=self.salon, zakaz=z, sana=self.bugun - timedelta(days=3))
        q = next(x for x in libos_samaradorligi(self.salon, self.bugun, self.bugun)['qatorlar'] if x[0].startswith('KEC'))
        self.assertEqual((q[6], q[7]), (self.bugun - timedelta(days=40), 3))
        self.assertEqual(bosh_liboslar(self.salon, self.bugun, self.bugun, kun=30)['qatorlar'], [])
        self.assertNotIn('(KEC)', haftalik_matn(self.salon, self.bugun))


class RoyxatTartibiTests(SmsBase):
    def test_diqqat_royxati_eng_muhimidan(self):
        """Dashboard faqat 3 ta kechikkanni so'raydi — ular eng ko'p kechikkanlari bo'lsin (raqami kattasi emas)."""
        idlar = []
        for i, kun in enumerate((10, 2, 1, 3)):
            z = self.zakaz(f'K{i}', f'+99890111223{i}', self.bugun, self.ertaga, avans=0)
            Zakaz.objects.filter(id=z.id).update(holat=Zakaz.Holat.BERILDI, olib_ketish=self.bugun - timedelta(days=kun + 1),
                                                 qaytarish=self.bugun - timedelta(days=kun))
            idlar.append(z.id)
        keyin = self.zakaz('K9', '+998901112239', self.bugun, self.ertaga, avans=0)
        Zakaz.objects.filter(id=keyin.id).update(holat=Zakaz.Holat.BERILDI)
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION=f'Bearer {make_staff_token(self.rahbar)}')

        def ol(**p):
            r = c.get('/api/zakazlar/royxat/', {'sahifa': 1, **p})
            self.assertEqual(r.status_code, 200, r.content)
            return [x['id'] for x in r.json()['natija']], r.json()['jami']
        self.assertEqual(ol(holat='kechikkan', tartib='qaytarish', limit=3), ([idlar[0], idlar[3], idlar[1]], 4))
        self.assertEqual(ol(holat='muddatida', tartib='qaytarish', limit=3), ([keyin.id], 1))  # kechikkanlar kirmaydi
        from apps.orders.models import Mijoz
        Mijoz.objects.filter(zakazlar__in=idlar).update(toy_sanasi=self.bugun + timedelta(days=20))
        Mijoz.objects.filter(zakazlar=idlar[0]).update(toy_sanasi=self.bugun + timedelta(days=2))
        toy = c.get('/api/mijozlar/', {'sahifa': 1, 'tur': 'toy', 'limit': 1}).json()  # «Yaqin to'ylar» — eng yaqini
        self.assertEqual((toy['natija'][0]['toy_sanasi'], toy['jami']), (str(self.bugun + timedelta(days=2)), 4))
        self.assertEqual(ol(holat='kechikkan', limit=1)[0], [idlar[3]])  # tartib so'ralmasa — avvalgidek, yangisi birinchi
