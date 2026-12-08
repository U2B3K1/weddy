from apps.finance import statistika

from .models import Tolov
from .services import KassaXatosi, kassa_hisobot, pul_qoshish, smena_harakatlari, smena_ochish, smena_yopish, xodim_qoldigi
from .test_topshirish import Base, api


class PulQoshishTests(Base):
    def test_rahbar_kassaga_pul_qoshadi(self):
        # Rahbar kassani 0 bilan ochdi — garov qaytarish uchun naqd qo'shadi (egasi, 2026-12-08)
        smena = smena_ochish(salon=self.salon, xodim=self.rahbar, boshlangich_qoldiq=0)
        with self.assertRaises(KassaXatosi):  # izohsiz bo'lmaydi
            pul_qoshish(salon=self.salon, xodim=self.rahbar, summa=500_000, izoh='  ')
        r = api(self.rahbar).post('/api/kassa/pul-qoshish/', {'summa': 500_000, 'izoh': 'Garov qaytarish uchun'}, format='json')
        self.assertEqual(r.status_code, 201, r.content)
        t = Tolov.objects.get(id=r.json()['id'])
        self.assertEqual((t.tur, t.usul, t.tasdiq, t.izoh), (Tolov.Tur.KIRITISH, Tolov.Usul.NAQD, '', 'Garov qaytarish uchun'))
        h = kassa_hisobot(smena)
        self.assertEqual((h['hisobdagi_qoldiq'], h['kassaga_qoshilgan'], h['tushum'], h['sotuvchilar']), (500_000, 500_000, 0, {}))
        self.assertEqual(xodim_qoldigi(smena, self.rahbar), 500_000)
        self.assertEqual(smena_harakatlari(smena)[0]['summa'], 500_000)
        # Yopishda kamomad chiqmaydi; tushum (foyda) ga kirmaydi, pul oqimida alohida ustun
        s = smena_yopish(salon=self.salon, xodim=self.rahbar, fakt_qoldiq=500_000)
        self.assertEqual(s.farq, 0)
        p = statistika.pul_oqimi(self.salon, s.sana, s.sana)
        self.assertEqual(p['jami'], ['Jami', 0, 0, 0, 0, 0, 0, 500_000, 500_000])

    def test_smenasiz_bolmaydi(self):
        r = api(self.malika).post('/api/kassa/pul-qoshish/', {'summa': 100_000, 'izoh': 'qaytim'}, format='json')
        self.assertEqual(r.status_code, 409)
