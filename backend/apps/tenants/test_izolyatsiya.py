"""Salonlar ajratilganligi (327): A salon rahbari B salonning har bir obyektini barcha manzillar orqali o'qib, o'zgartirib va
o'chirib ko'radi; B ning id'lari A ning so'rov tanasiga ham qo'yiladi. Ikkala salon tasodifiy hayot bilan to'ldirilgan.
Yangi `<int:pk>` manzil qo'shilsa va MODELLAR da bo'lmasa — test yiqiladi: yangi yo'l tekshirilmay qolmasin."""
import os
import re
from datetime import date
from unittest import mock

from django.apps import apps
from django.db import connection, transaction
from django.db.models import F
from django.test import TestCase
from django.urls import URLPattern, get_resolver
from rest_framework.test import APIClient

from apps.finance.test_moslik import KengHayot

from .auth import make_staff_token

# manzil boshi (oxirgi id'dan oldingi qism) → id qaysi modelniki
MODELLAR = {
    'bronlar/qulf': 'catalog.Libos', 'kassa/tolovlar': 'cash.Tolov', 'kassa/topshiriqlar': 'cash.KassaTopshirish',
    'xaridlar': 'catalog.LibosToplami', 'liboslar': 'catalog.Libos', 'xizmat-turlari': 'orders.XizmatTuri', 'tamir': 'catalog.TamirYozuvi', 'rasmlar': 'catalog.Rasm',
    'aksessuarlar': 'catalog.Aksessuar', 'aksessuar-partiyalari': 'catalog.AksessuarPartiya', 'donalar': 'catalog.AksessuarDona',
    'dona-tamir': 'catalog.DonaTamiri', 'kategoriyalar': 'catalog.Kategoriya',
    'yetkazib-beruvchilar': 'catalog.YetkazibBeruvchi', 'yetkazib-tolovlari': 'catalog.YetkazibBeruvchiTolov',
    'xarajatlar': 'finance.Xarajat', 'xarajat-moddalari': 'finance.XarajatModdasi', 'doimiy-xarajatlar': 'finance.DoimiyXarajat',
    'mijozlar': 'orders.Mijoz', 'zakazlar': 'orders.Zakaz', 'chegirma-sorovlari': 'orders.ChegirmaSorovi',
    'tayyor-chegirmalar': 'orders.TayyorChegirma', 'salonchilar': 'orders.Salonchi', 'promokodlar': 'orders.Promokod',
    'mavsumiy-narxlar': 'orders.MavsumiyNarx', 'primerkalar': 'orders.Primerka', 'qurilmalar': 'tenants.IshonchliQurilma',
    'filiallar': 'tenants.Filial', 'xodimlar-boshqaruv': 'tenants.Xodim',
}
SALON_MODELLARI = [m for m in apps.get_models() if any(f.name == 'salon' for f in m._meta.fields)]


def manzillar(daraxt=None, old=''):
    for p in (daraxt or get_resolver()).url_patterns:
        yol = old + str(p.pattern)
        if isinstance(p, URLPattern):
            yield yol
        else:
            yield from manzillar(p, yol)


class IzolyatsiyaTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        def salon(login, urug):
            h = KengHayot(urug)
            h.login = login
            with mock.patch('django.utils.timezone.now', h.vaqt):
                h.yasha()
            return h
        cls.b = salon('begona', 7)
        # tasodifiy hayotda uchramaydigan yozuvlar ham bo'lsin — aks holda ularning manzillari bo'sh tekshirilardi
        s, kun = cls.b.salon, date(2026, 11, 1)
        def yoz(nom, **q):
            m = apps.get_model(nom)
            if not m.objects.filter(salon=s).exists():
                m.objects.create(salon=s, **q)
        libos = cls.b.liboslar[0]
        yoz('catalog.Rasm', libos=libos, asl='a.jpg', katta='b.jpg', kichik='c.jpg')
        yoz('catalog.TamirYozuvi', libos=libos, ish_turi='tikish', boshlangan=kun)
        yoz('catalog.DonaTamiri', dona=apps.get_model('catalog.AksessuarDona').objects.filter(salon=s).first(), ish_turi='tikish', boshlangan=kun)
        yoz('catalog.LibosToplami', nomi='Istanbul')
        yoz('finance.XarajatModdasi', nomi='Gul')
        yoz('finance.DoimiyXarajat', modda='ijara', summa=1000)
        yoz('tenants.IshonchliQurilma', nomi='Planshet')
        yoz('orders.XizmatTuri', nomi='Makiyaj', narx=500_000, tannarx=300_000)
        yoz('orders.Primerka', zakaz=apps.get_model('orders.Zakaz').objects.filter(salon=s).first(),
            vaqt=cls.b.hozir)
        with connection.cursor() as c:  # A ning id'lari B nikidan butunlay boshqa oraliqda — tasodifiy moslik bo'lmasin
            for m in SALON_MODELLARI:
                c.execute("SELECT setval(pg_get_serial_sequence(%s, 'id'), 1000000)", [m._meta.db_table])
        cls.a = salon('ozimiz', 23)

    def setUp(self):
        self.k = APIClient()
        self.k.credentials(HTTP_AUTHORIZATION=f'Bearer {make_staff_token(self.a.rahbar)}')

    def bid(self, nom):
        return apps.get_model(nom).objects.filter(salon=self.b.salon).order_by('-id').values_list('id', flat=True).first()

    def suratga_ol(self):
        return {m._meta.label: list(m.objects.filter(salon=self.b.salon).order_by('pk').values_list()) for m in SALON_MODELLARI}

    def test_manzildagi_begona_id(self):
        oldin, tekshirildi, yoq = self.suratga_ol(), 0, set()
        for yol in sorted(set(manzillar())):
            if not yol.startswith('api/') or yol.startswith('api/platforma/') or '<int:' not in yol:
                continue
            bosh = re.match(r'api/(.+?)/<int:', yol).group(1)
            self.assertIn(bosh, MODELLAR, f'yangi manzil: {yol}')
            i = self.bid(MODELLAR[bosh])
            if i is None:
                yoq.add(MODELLAR[bosh])
                continue
            url = '/' + re.sub(r'<int:\w+>', str(i), yol)
            for usul in ('get', 'post', 'patch', 'put', 'delete'):
                with transaction.atomic():
                    r = getattr(self.k, usul)(url, {'summa': 1000, 'sabab': 'x', 'amal': 'tasdiq', 'qaror': 'tasdiq'}, format='json')
                tekshirildi += 1
                if (bosh, usul) == ('bronlar/qulf', 'delete'):
                    continue  # faqat xodimning o'z qulfini bo'shatadi (bo'lmasa ham 204); B o'zgarmagani pastda tekshiriladi
                self.assertIn(r.status_code, (400, 403, 404, 405, 409, 415), (usul, url, r.status_code, r.content[:200]))
                if usul == 'get':
                    self.assertIn(r.status_code, (404, 405), (url, r.status_code, r.content[:200]))
        self.assertEqual(yoq, set())
        self.assertGreater(tekshirildi, 250)
        self.assertEqual(oldin, self.suratga_ol())
        if os.environ.get('MOSLIK_KORSAT'):
            print('begona id:', tekshirildi, "so'rov; ma'lumoti yo'q modellar:", sorted(yoq))

    def test_tanadagi_begona_id(self):
        a, b = self.a, self.b
        B = {'zakaz': self.bid('orders.Zakaz'), 'libos': self.bid('catalog.Libos'), 'yb': b.yb.id, 'filial': b.filiallar[0].id,
             'kat': self.bid('catalog.Kategoriya'), 'aks': b.aks[0].id, 'salonchi': b.salonchi.id, 'xodim': b.xodimlar[0].id,
             'mijoz': self.bid('orders.Mijoz'), 'tayyor': b.tayyor.id}
        kat = a.liboslar[0].kategoriya_id
        akat = a.aks[0].kategoriya_id
        z = apps.get_model('orders.Zakaz').objects.filter(salon=a.salon).order_by('-id').first().id
        l, x = a.liboslar[0].id, a.xodimlar[1].id
        zak = {'telefon': '+998901112233', 'fio': 'Sinov', 'dan': '2027-06-01', 'gacha': '2027-06-02', 'liboslar': [l]}
        libos = {'artikul': 'IZ-1', 'nomi': 'x', 'kategoriya': kat, 'ijara_narxi': 100000, 'tannarx': 100000}
        aks = {'nomi': 'x', 'kod': 'IZ', 'kategoriya': akat, 'ijara_narxi': 1000, 'tannarx': 1000, 'soni': 1}
        xar = {'modda': 'boshqa', 'summa': 1000, 'izoh': 'x'}
        promo = {'kod': 'IZOL', 'qiymat': 5, 'soni': 1}
        sorovlar = [
            ('post', '/api/zakazlar/', {**zak, 'liboslar': [B['libos']]}), ('post', '/api/zakazlar/', {**zak, 'aksessuarlar': [B['aks']]}),
            ('post', '/api/zakazlar/', {**zak, 'salonchi': B['salonchi']}), ('post', '/api/zakazlar/', {**zak, 'mijoz': B['mijoz']}),
            ('post', '/api/bronlar/qulf/', {'libos': B['libos'], 'dan': '2027-06-01', 'gacha': '2027-06-02'}),
            ('post', '/api/kassa/tolovlar/', {'zakaz': B['zakaz'], 'tur': 'avans', 'summa': 1000, 'usul': 'naqd'}),
            ('post', '/api/kassa/smena/ochish/', {'boshlangich_qoldiq': 0, 'filial': B['filial']}),
            ('post', '/api/kassa/smena/qoshilish/', {'filial': B['filial']}),
            ('post', '/api/kassa/topshirish/', {'summa': 1, 'kimga': B['xodim'], 'xodim': B['xodim']}),
            ('post', '/api/kassa/smena/chiqish/', {'sanalgan': 0, 'kimga': B['xodim']}),
            ('post', '/api/liboslar/', {**libos, 'kategoriya': B['kat']}), ('post', '/api/liboslar/', {**libos, 'filial': B['filial']}),
            ('post', '/api/liboslar/', {**libos, 'yetkazib_beruvchi': B['yb'], 'tolandi': 0}),
            ('patch', f'/api/liboslar/{l}/', {'kategoriya': B['kat']}), ('patch', f'/api/liboslar/{l}/', {'filial': B['filial']}),
            ('post', '/api/liboslar/amal/', {'idlar': [B['libos']], 'amal': 'filial', 'qiymat': B['filial']}),
            ('post', '/api/liboslar/amal/', {'idlar': [l], 'amal': 'filial', 'qiymat': B['filial']}),
            ('post', '/api/liboslar/amal/', {'idlar': [l], 'amal': 'yetkazib_beruvchi', 'qiymat': B['yb']}),
            ('post', '/api/xaridlar/', {'idlar': [B['libos']], 'nomi': 'x', 'jami_summa': 1000}),
            ('post', '/api/xaridlar/', {'idlar': [l], 'nomi': 'x', 'jami_summa': 1000, 'yetkazib_beruvchi': B['yb']}),
            ('post', '/api/aksessuarlar/', {**aks, 'kategoriya': B['kat']}), ('post', '/api/aksessuarlar/', {**aks, 'yetkazib_beruvchi': B['yb']}),
            ('patch', f'/api/aksessuarlar/{a.aks[0].id}/', {'filial': B['filial']}),
            ('post', f'/api/aksessuarlar/{a.aks[0].id}/donalar/', {'soni': 1, 'narx': 1000, 'yetkazib_beruvchi': B['yb'], 'tolandi': 0}),
            ('post', '/api/xarajatlar/', {**xar, 'filial': B['filial']}), ('post', '/api/doimiy-xarajatlar/', {**xar, 'kun': 1, 'filial': B['filial']}),
            ('post', f'/api/zakazlar/{z}/salonchi/', {'salonchi': B['salonchi']}), ('post', f'/api/zakazlar/{z}/aksessuar/', {'aksessuar': B['aks']}),
            ('post', f'/api/zakazlar/{z}/chegirma/', {'tayyor': B['tayyor'], 'sabab': 'boshqa'}),
            ('post', f'/api/zakazlar/{z}/libos-almashtirish/', {'eski': l, 'yangi': B['libos'], 'sabab': 'x'}),
            ('post', '/api/promokodlar/', {**promo, 'salonchi': B['salonchi']}), ('post', '/api/promokodlar/', {**promo, 'aksessuar': B['aks']}),
            ('post', '/api/promokodlar/', {**promo, 'kategoriyalar': [B['kat']]}),
            ('post', '/api/xodimlar-boshqaruv/', {'ism': 'x', 'rol': 'sotuvchi', 'pin': '9182', 'filial': B['filial']}),
            ('patch', f'/api/xodimlar-boshqaruv/{x}/', {'filial': B['filial']}),
            ('post', '/api/sanoq/', {'libos': B['libos'], 'filial': B['filial']}),
        ]
        oldin, holat = self.suratga_ol(), []
        for usul, url, tana in sorovlar:
            with transaction.atomic():
                r = getattr(self.k, usul)(url, tana, format='json')
            holat.append((r.status_code, usul, url, sorted(tana)[:4], r.content[:110].decode(errors='ignore')))
            self.assertLess(r.status_code, 500, holat[-1])
        self.assertEqual(oldin, self.suratga_ol())
        # bironta qator boshqa salonning qatoriga bog'lanmagan
        ulanish = []
        for m in SALON_MODELLARI:
            for f in m._meta.fields:
                if f.is_relation and f.related_model in SALON_MODELLARI:
                    n = m.objects.exclude(**{f'{f.name}__isnull': True}).exclude(**{f'{f.name}__salon': F('salon')}).count()
                    if n:
                        ulanish.append((m.__name__, f.name, n))
        if os.environ.get('MOSLIK_KORSAT'):
            print(*holat, sep='\n')
        self.assertEqual(ulanish, [])
