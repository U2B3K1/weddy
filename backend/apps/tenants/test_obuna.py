"""Obuna to'lovlari tarixi (apps/tenants/obuna.py) va platforma paneli API."""
from datetime import date, timedelta
from unittest.mock import patch

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.bookings.tests import salon_yarat
from apps.notify.models import Xabar

from . import obuna
from .auth import make_platform_token
from .models import ObunaTolovi, PlatformaAdmini, Salon, Tarif, Xodim

H = ObunaTolovi.Holat


class ObunaBase(TestCase):
    def setUp(self):
        self.admin = PlatformaAdmini(login='egasi', ism='Egasi')
        self.admin.set_parol('juda-maxfiy-parol')
        self.admin.save()
        self.c = APIClient()
        self.c.credentials(HTTP_AUTHORIZATION='Bearer ' + make_platform_token(self.admin))
        self.salon, self.malika, _ = salon_yarat()
        self.rahbar = Xodim.objects.create(salon=self.salon, ism='Rahbar', rol=Xodim.Rol.RAHBAR, telegram_id=111)
        self.bugun = timezone.localdate()
        self.tarif = Tarif.objects.create(nomi='Standart-test', oylik_narx=300_000)
        Salon.objects.filter(id=self.salon.id).update(tarif=self.tarif, obuna_tugaydi=self.bugun + timedelta(days=5))
        self.salon.refresh_from_db()

    def muddat(self):
        return Salon.objects.get(id=self.salon.id).obuna_tugaydi

    def amal(self, t, **tana):
        return self.c.post(f'/api/platforma/obuna-tolovlari/{t if isinstance(t, int) else t.id}/', tana, format='json')

    def tarix(self):
        return self.c.get(f'/api/platforma/salonlar/{self.salon.id}/tolovlar/').data


class YangiTarifTolovTests(ObunaBase):
    def test_yangi_tarif_tolovi_muddatni_bugundan_boshlaydi_va_bekor_qilinsa_qaytadi(self):
        premium = Tarif.objects.create(nomi='Premium-o', oylik_narx=900_000, brending=True)
        self.assertEqual(obuna.kuyadigan_kun(self.salon), 5)
        sorov = obuna.tolov_sorovi(self.salon, self.rahbar, 'CHEK', 'photo', tarif=premium)
        t = obuna.tolov_qabul(self.salon.id, 1, 'egasi', tolov_id=sorov.id)
        s = Salon.objects.get(id=self.salon.id)
        self.assertEqual(s.tarif_id, premium.id)
        self.assertEqual(t.summa, 900_000)                                      # yangi tarif narxi
        self.assertEqual(t.yangi_obuna, obuna.keyingi_muddat(s, 1, yangidan=True))  # bugundan, eski 5 kun kuyadi
        self.assertLess(t.yangi_obuna, obuna.keyingi_muddat(self.salon, 1))
        self.assertEqual((t.tarif_almashdi, t.eski_tarif_id), (True, self.tarif.id))
        self.assertEqual(self.tarix()[0]['tarif'], 'Premium-o')
        obuna.tolov_bekor(t.id, 'egasi')
        s.refresh_from_db()
        self.assertEqual((s.tarif_id, s.obuna_tugaydi), (self.tarif.id, self.bugun + timedelta(days=5)))

    def test_shu_tarif_uchun_chek_oddiy_uzaytirish(self):
        sorov = obuna.tolov_sorovi(self.salon, self.rahbar, 'CHEK', 'photo', tarif=self.tarif)
        t = obuna.tolov_qabul(self.salon.id, 1, 'egasi', tolov_id=sorov.id)
        self.assertFalse(t.tarif_almashdi)
        self.assertEqual(t.yangi_obuna, obuna.keyingi_muddat(self.salon, 1))   # eski muddat ustiga

    def test_yopilgan_tarif_sorovi_qabul_qilinmaydi(self):
        yopiq = Tarif.objects.create(nomi='Yopiq-o', oylik_narx=1, faol=False)
        sorov = obuna.tolov_sorovi(self.salon, self.rahbar, 'CHEK', 'photo', tarif=yopiq)
        with self.assertRaisesMessage(obuna.ObunaXatosi, 'yopilgan'):
            obuna.tolov_qabul(self.salon.id, 1, 'egasi', tolov_id=sorov.id)


class XizmatTests(ObunaBase):
    def test_muddat_tugamagan_bolsa_undan_tugagan_bolsa_bugundan(self):
        self.assertEqual(obuna.keyingi_muddat(self.salon, 1, date(2026, 1, 10)), obuna.keyingi_muddat(self.salon, 1))
        self.salon.obuna_tugaydi = date(2026, 1, 31)
        self.assertEqual(obuna.keyingi_muddat(self.salon, 1, date(2026, 1, 10)), date(2026, 2, 28))  # oy oxiri
        self.assertEqual(obuna.keyingi_muddat(self.salon, 12, date(2026, 1, 10)), date(2027, 1, 31))
        self.assertEqual(obuna.keyingi_muddat(self.salon, 1, date(2026, 3, 15)), date(2026, 4, 15))   # tugagan — bugundan

    def test_oyma_oy_uzaytirishda_asl_kun_saqlanadi(self):
        # egasi (2026-12-24): 31.01 → 28.02 → 31.03 (oldin 28.03 ga «siljib» salon 3 kun yo'qotardi)
        from apps.tenants.models import Salon
        Salon.objects.filter(id=self.salon.id).update(obuna_tugaydi=date(2026, 1, 31), sinov_tugaydi=None)
        with patch('apps.tenants.obuna.timezone.localdate', return_value=date(2026, 1, 20)):
            obuna.tolov_qabul(self.salon.id, 1, 'egasi')
        s = Salon.objects.get(id=self.salon.id)
        self.assertEqual((s.obuna_tugaydi, s.obuna_kuni), (date(2026, 2, 28), 31))
        with patch('apps.tenants.obuna.timezone.localdate', return_value=date(2026, 2, 20)):
            self.assertEqual(obuna.keyingi_muddat(s, 1), date(2026, 3, 31))
            obuna.tolov_qabul(self.salon.id, 1, 'egasi')
        s = Salon.objects.get(id=self.salon.id)
        self.assertEqual(s.obuna_tugaydi, date(2026, 3, 31))
        # egasi sanani qo'lda o'zgartirsa — saqlangan kun emas, yangi sana kuni
        s.obuna_tugaydi = date(2026, 4, 15)
        self.assertEqual(obuna.keyingi_muddat(s, 1, date(2026, 4, 1)), date(2026, 5, 15))
        # tugagan bo'lsa — to'lov kunidan, kun ham yangidan
        # platforma egasi sanani 30.04 qilsa — keyingisi 30.05 (eslab qolingan 31 emas)
        r = self.c.patch(f'/api/platforma/salonlar/{self.salon.id}/', {'obuna_tugaydi': '2026-04-30'}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        s2 = Salon.objects.get(id=self.salon.id)
        self.assertIsNone(s2.obuna_kuni)
        self.assertEqual(obuna.keyingi_muddat(s2, 1, date(2026, 4, 1)), date(2026, 5, 30))
        self.assertEqual(obuna.keyingi_muddat(s, 1, date(2026, 5, 31)), date(2026, 6, 30))

    def test_bekor_qilinsa_asl_kun_ham_qaytadi(self):
        # 31-kunli salon, obuna 28.02 gacha; 20.02 da yangi tarifga o'tib to'ladi (muddat bugundan, kun 20) — bekor
        # qilinsa 28.02 bilan birga asl kun 31 ham qaytadi: keyingisi 31.03 (oldin 28.03 — 3 kun yo'qolardi)
        yangi = Tarif.objects.create(nomi='Premium-kun', oylik_narx=500_000)
        Salon.objects.filter(id=self.salon.id).update(obuna_tugaydi=date(2026, 2, 28), obuna_kuni=31, sinov_tugaydi=None)
        sorov = obuna.tolov_sorovi(Salon.objects.get(id=self.salon.id), self.rahbar, 'CHEK', 'photo', tarif=yangi)
        with patch('apps.tenants.obuna.timezone.localdate', return_value=date(2026, 2, 20)):
            t = obuna.tolov_qabul(self.salon.id, 1, 'egasi', tolov_id=sorov.id)
        s = Salon.objects.get(id=self.salon.id)
        self.assertEqual((s.obuna_tugaydi, s.obuna_kuni), (date(2026, 3, 20), 20))
        obuna.tolov_bekor(t.id, 'egasi')
        s = Salon.objects.get(id=self.salon.id)
        self.assertEqual((s.obuna_tugaydi, s.obuna_kuni), (date(2026, 2, 28), 31))
        self.assertEqual(obuna.keyingi_muddat(s, 1, date(2026, 2, 21)), date(2026, 3, 31))

    def test_qabul_tarixga_yozadi_va_rahbarga_xabar_beradi(self):
        eski = self.muddat()
        with self.captureOnCommitCallbacks(execute=True):
            t = obuna.tolov_qabul(self.salon.id, 3, 'egasi')
        self.assertEqual((t.holat, t.oylar, t.summa, t.eski_obuna, t.qaror_kim), (H.QABUL, 3, 900_000, eski, 'egasi'))
        self.assertEqual(self.muddat(), t.yangi_obuna)
        self.assertEqual(t.yangi_obuna, obuna.keyingi_muddat(Salon(obuna_tugaydi=eski), 3))
        x = Xabar.objects.get(tur='obuna_tolovi')
        self.assertEqual(x.xodim_id, self.rahbar.id)
        self.assertIn(f'obuna {t.yangi_obuna:%d.%m.%Y} gacha uzaytirildi (3 oy, 900 000', x.matn)

    def test_bitta_ochiq_sorov_chek_keyin_kelsa_oshanga_biriktiriladi(self):
        a = obuna.tolov_sorovi(self.salon, self.rahbar)
        b = obuna.tolov_sorovi(self.salon, self.rahbar, 'FAYL', 'photo', 'Noyabr')
        self.assertEqual(a.id, b.id)
        self.assertEqual((b.chek_fayl, b.izoh, ObunaTolovi.objects.count()), ('FAYL', 'Noyabr', 1))
        obuna.tolov_qabul(self.salon.id, 1, 'bot', tolov_id=a.id)
        with self.assertRaisesMessage(obuna.ObunaXatosi, 'qaror qabul qilingan'):
            obuna.tolov_qabul(self.salon.id, 1, 'bot', tolov_id=a.id)   # ikki marta bosilsa muddat ikki marta uzaymaydi
        with self.assertRaisesMessage(obuna.ObunaXatosi, 'qaror qabul qilingan'):
            obuna.tolov_rad(a.id, 'bot')
        self.assertNotEqual(obuna.tolov_sorovi(self.salon, self.rahbar).id, a.id)  # yangi to'lov — yangi so'rov

    def test_rad_muddatni_ozgartirmaydi(self):
        eski = self.muddat()
        t = obuna.tolov_sorovi(self.salon, self.rahbar)
        with self.captureOnCommitCallbacks(execute=True):
            obuna.tolov_rad(t.id, 'bot')
        self.assertEqual((ObunaTolovi.objects.get(id=t.id).holat, self.muddat()), (H.RAD, eski))
        self.assertIn('tasdiqlanmadi', Xabar.objects.get(tur='obuna_tolovi').matn)

    def test_bekor_muddatni_qaytaradi_faqat_oxirgi_tolov(self):
        eski = self.muddat()
        a = obuna.tolov_qabul(self.salon.id, 1, 'egasi')
        b = obuna.tolov_qabul(self.salon.id, 1, 'egasi')
        with self.assertRaisesMessage(obuna.ObunaXatosi, "oxirgi to'lovi"):
            obuna.tolov_bekor(a.id, 'egasi')
        obuna.tolov_bekor(b.id, 'egasi')
        self.assertEqual(self.muddat(), a.yangi_obuna)
        obuna.tolov_bekor(a.id, 'egasi')
        self.assertEqual(self.muddat(), eski)
        self.assertEqual(set(ObunaTolovi.objects.values_list('holat', flat=True)), {H.BEKOR})  # qatorlar o'chmaydi
        with self.assertRaisesMessage(obuna.ObunaXatosi, 'Faqat qabul qilingan'):
            obuna.tolov_bekor(a.id, 'egasi')

    def test_sana_qolda_ozgargan_bolsa_bekor_qilinmaydi(self):
        t = obuna.tolov_qabul(self.salon.id, 1, 'egasi')
        Salon.objects.filter(id=self.salon.id).update(obuna_tugaydi=self.bugun + timedelta(days=400))
        with self.assertRaisesMessage(obuna.ObunaXatosi, "qo'lda o'zgartirilgan"):
            obuna.tolov_bekor(t.id, 'egasi')

    def test_sinovdagi_salon_birinchi_tolov_va_bekor(self):
        Salon.objects.filter(id=self.salon.id).update(obuna_tugaydi=None, sinov_tugaydi=self.bugun + timedelta(days=2),
                                                      tarif=None)
        t = obuna.tolov_qabul(self.salon.id, 1, 'egasi')
        self.assertEqual((t.eski_obuna, t.summa), (None, 0))  # tarifsiz — summa keyin kiritiladi
        obuna.tolov_bekor(t.id, 'egasi')
        self.assertIsNone(self.muddat())


class PanelTests(ObunaBase):
    def test_tolov_tugmasi_tarixga_yozadi(self):
        r = self.c.post(f'/api/platforma/salonlar/{self.salon.id}/tolov/', {'oylar': 1}, format='json')
        self.assertEqual(r.status_code, 200)
        self.assertFalse(r.data['tolov_kutmoqda'])
        qator = self.tarix()[0]
        self.assertEqual((qator['holat'], qator['oylar'], qator['summa'], qator['manba'], qator['qaror_kim']),
                         ('qabul', 1, 300_000, 'panel', 'egasi'))
        r = self.c.post(f'/api/platforma/salonlar/{self.salon.id}/tolov/', {'oylar': 3, 'summa': 750_000}, format='json')
        self.assertEqual(self.tarix()[0]['summa'], 750_000)  # kelishilgan boshqa summa

    def test_tolov_tugmasi_ikki_marta_bosilsa_bir_marta_yoziladi(self):
        """(739) Panelda «To'lov: 1 oy» ikki marta bosilsa obuna 2 oyga uzayardi va tarixda ikkita to'lov qolardi (botdagi
        tasdiq muddat kodi bilan buni to'sadi). Tugma bosilgan paytda ko'ringan muddat yuboriladi — o'zgargan bo'lsa 409."""
        joriy = Salon.objects.get(id=self.salon.id).obuna_tugaydi
        u = f'/api/platforma/salonlar/{self.salon.id}/tolov/'
        r = self.c.post(u, {'oylar': 1, 'joriy': str(joriy) if joriy else None}, format='json')
        self.assertEqual(r.status_code, 200, r.data)
        yangi = Salon.objects.get(id=self.salon.id).obuna_tugaydi
        r = self.c.post(u, {'oylar': 1, 'joriy': str(joriy) if joriy else None}, format='json')  # ikkinchi bosish
        self.assertEqual(r.status_code, 409, r.data)
        self.assertIn("o'zgargan", r.data['detail'])
        self.assertEqual(Salon.objects.get(id=self.salon.id).obuna_tugaydi, yangi)
        self.assertEqual(len([q for q in self.tarix() if q['holat'] == 'qabul']), 1)
        # yangilangan sahifadan — yana kiritiladi
        self.assertEqual(self.c.post(u, {'oylar': 1, 'joriy': str(yangi)}, format='json').status_code, 200)

    def test_sinovdagi_salonga_ikki_bosish(self):
        Salon.objects.filter(id=self.salon.id).update(obuna_tugaydi=None, sinov_tugaydi=timezone.localdate() + timedelta(days=2))
        u = f'/api/platforma/salonlar/{self.salon.id}/tolov/'
        self.assertEqual(self.c.post(u, {'oylar': 1, 'joriy': None}, format='json').status_code, 200)
        self.assertEqual(self.c.post(u, {'oylar': 1, 'joriy': None}, format='json').status_code, 409)
        self.assertEqual(self.c.post(u, {'oylar': 1, 'joriy': 'sana-emas'}, format='json').status_code, 400)

    def test_sorov_ustida_amallar(self):
        t = obuna.tolov_sorovi(self.salon, self.rahbar, 'FAYL', 'photo')
        self.assertTrue(self.c.get('/api/platforma/salonlar/').data[0]['tolov_kutmoqda'])
        qator = self.tarix()[0]
        self.assertEqual((qator['holat'], qator['chek'], qator['xodim']), ('kutilmoqda', True, 'Rahbar'))
        self.assertEqual(self.amal(t, amal='qabul').status_code, 400)             # oy soni yo'q
        r = self.amal(t, amal='qabul', oylar=3)
        self.assertEqual((r.status_code, r.data['holat'], r.data['summa']), (200, 'qabul', 900_000))
        self.assertEqual(self.amal(t, amal='rad').status_code, 409)               # qaror qilingan
        self.assertEqual(self.amal(t, amal='summa', summa=850_000).data['summa'], 850_000)
        self.assertEqual(self.amal(t, amal='summa').status_code, 400)
        r = self.amal(t, amal='bekor')
        self.assertEqual((r.status_code, r.data['holat'], r.data['bekor_kim']), (200, 'bekor', 'egasi'))
        self.assertEqual(self.muddat(), self.bugun + timedelta(days=5))
        self.assertEqual(self.amal(t, amal='summa', summa=1).status_code, 409)    # bekor qilingan to'lov o'zgarmaydi
        yangi = obuna.tolov_sorovi(self.salon, self.rahbar)
        self.assertEqual(self.amal(yangi, amal='rad').data['holat'], 'rad')

    def test_notogri_sorovlar(self):
        t = obuna.tolov_sorovi(self.salon, self.rahbar)
        for tana in ({}, {'amal': 'yoq'}, {'amal': 'qabul', 'oylar': 0}, {'amal': 'qabul', 'oylar': 25},
                     {'amal': 'summa', 'summa': -1}, {'amal': 'qabul', 'oylar': 'x'}):
            self.assertEqual(self.amal(t, **tana).status_code, 400, tana)
        self.assertEqual(self.amal(999999, amal='rad').status_code, 404)
        self.assertEqual(self.c.get('/api/platforma/salonlar/999999/tolovlar/').status_code, 404)
        begona = APIClient()
        self.assertIn(begona.get(f'/api/platforma/salonlar/{self.salon.id}/tolovlar/').status_code, (401, 403))
        self.assertIn(begona.post(f'/api/platforma/obuna-tolovlari/{t.id}/', {'amal': 'qabul', 'oylar': 1},
                                  format='json').status_code, (401, 403))
        self.assertEqual(ObunaTolovi.objects.get(id=t.id).holat, H.KUTILMOQDA)
