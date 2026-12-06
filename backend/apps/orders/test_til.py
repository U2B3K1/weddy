"""Server xabarlari xodim tilida (3-bosqich) va chop hujjatlari zakaz tilida (4-bosqich) — docs/TIL_TZ.md."""
from apps.cash.models import Tolov
from apps.tenants import tarjima
from apps.tenants.models import Xodim

from . import hujjatlar
from .models import Zakaz
from .services import zakaz_yaratish
from .test_hujjatlar import HujjatBase, kun


class ServerXabariTilTests(HujjatBase):
    def test_xato_xabari_xodim_tilida(self):
        Xodim.objects.filter(id=self.malika.id).update(til='ru')
        r = self.api(self.malika).get('/api/zakazlar/999999/hujjat/')
        self.assertEqual(r.status_code, 404)
        self.assertEqual(r.json()['detail'], 'Заказ не найден.')

    def test_ozbekcha_xodim_va_qurilma_tili(self):
        # profil tili bo'sh — qurilma tili (X-Til); profil tili o'zbekcha — qurilma ruscha bo'lsa ham o'zbekcha
        c = self.api(self.malika)
        self.assertEqual(c.get('/api/zakazlar/999999/hujjat/', HTTP_X_TIL='ru').json()['detail'], 'Заказ не найден.')
        Xodim.objects.filter(id=self.malika.id).update(til='uz')
        self.assertEqual(c.get('/api/zakazlar/999999/hujjat/', HTTP_X_TIL='ru').json()['detail'], 'Zakaz topilmadi.')

    def test_andoza_va_drf_xabari(self):
        self.assertEqual(tarjima.satr("Qiymat 5 dan kichik bo'lmasligi kerak."), 'Значение не должно быть меньше 5.')
        self.assertEqual(tarjima.satr('Libos 3 kun kechikdi. Mijoz bilan bog\'laning.'),
                         'Платье опаздывает на 3 дн. Свяжитесь с клиентом.')
        self.assertEqual(tarjima.satr('Mening izohim'), 'Mening izohim')  # lug'atda yo'q — o'zgarmaydi

    def test_muvaffaqiyatli_javobda_foydalanuvchi_malumoti_ozgarmaydi(self):
        # izoh/sabab — xodim yozgan matn: tahrir oynasida ruscha ko'rinib, saqlanganda bazaga ruscha yozilmasin
        d = tarjima.qil({'detail': 'Zakaz topilmadi.', 'nomi': 'Zakaz topilmadi.', 'x': [{'izoh': 'Smena yopilgan.'}],
                         'ogohlantirishlar': [{'izoh': 'Smena yopilgan.'}], 'sabab': 'Naqd'}, 'ru', hammasi=False)
        self.assertEqual(d, {'detail': 'Заказ не найден.', 'nomi': 'Zakaz topilmadi.', 'x': [{'izoh': 'Smena yopilgan.'}],
                             'ogohlantirishlar': [{'izoh': 'Смена закрыта.'}], 'sabab': 'Naqd'})

    def test_salon_shartnoma_bandlari_tarjima_qilinmaydi(self):
        # salonning o'z bandi standart band matni bilan bir xil bo'lsa ham — Sozlamada ruscha ko'rinib, saqlanib qolmasin
        band = {'sarlavha': 'Garov', 'matn': 'Zakaz topilmadi.'}
        d = tarjima.qil({'shartnoma_bandlari': [band], 'xabar': 'Zakaz topilmadi.'}, 'ru', hammasi=False)
        self.assertEqual(d, {'shartnoma_bandlari': [band], 'xabar': 'Заказ не найден.'})

    def test_lugat_joylari_mos(self):
        # har tarjimada o'zbekchadagi {joy} lar bor (aks holda qiymat yo'qolardi)
        for uz, ru in tarjima.lugat().items():
            self.assertEqual(set(tarjima.yadro._JOY.findall(uz)), set(tarjima.yadro._JOY.findall(ru)), uz)


class HujjatTiliTests(HujjatBase):
    def test_yangi_zakaz_tanlangan_til_bilan(self):
        z = zakaz_yaratish(salon=self.salon, xodim=self.malika, telefon='+998902', fio='Anna',
                           olib_ketish=kun(50), qaytarish=kun(52), libos_idlari=[self.libos.id], hujjat_tili='ru')
        self.assertEqual(z.hujjat_tili, 'ru')
        self.assertEqual(self.zakaz.hujjat_tili, 'uz')  # asl qiymat

    def test_ruscha_shartnoma_ozbekcha_xodimga_ham_ruscha(self):
        Zakaz.objects.filter(id=self.zakaz.id).update(hujjat_tili='ru')
        self.tolov(Tolov.Tur.AVANS, 1_000_000)
        d = self.api(self.malika).get(f'/api/zakazlar/{self.zakaz.id}/hujjat/?tur=shartnoma').json()
        self.assertEqual(d['til'], 'ru')
        self.assertEqual(d['sarlavha'], f'Договор проката № {self.zakaz.raqam}')
        self.assertEqual(d['imzolar'], ['Салон', 'Клиент'])
        self.assertEqual(d['yozuv']['Mijoz:'], 'Клиент:')
        self.assertEqual(d['mijoz']['fio'], 'Dilnoza Karimova')  # mijoz rekvizitlari o'zgarmaydi
        self.assertEqual(d['salon']['yuridik_nom'], '"EZAZ" MChJ')
        matn = ' '.join(b['matn'] for b in d['bandlar'])
        self.assertIn('Плата за прокат составляет 3 000 000 сум', matn)
        self.assertIn('Заказ можно отменить до выдачи платья.', matn)
        self.assertNotIn("so'm", matn)
        # garov bandi bo'laklardan yig'iladi — u ham to'liq ruscha
        garov = self.band(d, 'Залог')['matn']
        self.assertTrue(garov.startswith('При выдаче платья клиент оставляет залог ('), garov)

    def test_ozbekcha_shartnoma_ruscha_xodimga_ozbekcha(self):
        Xodim.objects.filter(id=self.malika.id).update(til='ru')
        d = self.api(self.malika).get(f'/api/zakazlar/{self.zakaz.id}/hujjat/?tur=shartnoma').json()
        self.assertEqual(d['til'], 'uz')
        self.assertEqual(d['sarlavha'], f'Ijara shartnomasi № {self.zakaz.raqam}')
        self.assertEqual(d['yozuv']['Mijoz:'], 'Mijoz:')

    def test_ozbekcha_matn_tr_bilan_ozgarmaydi(self):
        # bo'lak-bo'lak tarjima o'zbekcha chiqishni o'zgartirmagan (tr = o'zi)
        self.assertEqual(hujjatlar.shartnoma(self.zakaz), hujjatlar.shartnoma(self.zakaz, hujjatlar._ozi))

    def test_tilni_almashtirish(self):
        c = self.api(self.malika)
        self.assertEqual(c.patch(f'/api/zakazlar/{self.zakaz.id}/hujjat/', {'til': 'ru'}, format='json').status_code, 200)
        self.zakaz.refresh_from_db()
        self.assertEqual(self.zakaz.hujjat_tili, 'ru')
        self.assertEqual(c.patch(f'/api/zakazlar/{self.zakaz.id}/hujjat/', {'til': 'en'}, format='json').status_code, 400)

    def test_api_orqali_yaratishda_til(self):
        c = self.api(self.malika)
        r = c.post('/api/zakazlar/', {'telefon': '+998903', 'fio': 'Olga', 'dan': str(kun(60)), 'gacha': str(kun(62)),
                                      'liboslar': [self.libos.id], 'hujjat_tili': 'ru'}, format='json')
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(r.json()['hujjat_tili'], 'ru')
