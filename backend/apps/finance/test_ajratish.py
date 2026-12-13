"""Salonlar ajratilgani: ikkinchi salon yashagani birinchisining BIRORTA ekran raqamini o'zgartirmasligi va birovning ID'si bilan
hech qaysi manzil na ko'rsatishi, na o'zgartirishi kerak. Manzillar URL ro'yxatidan o'zi olinadi — yangi qo'shilgani ham tekshiriladi."""
import re
from datetime import date, timedelta
from unittest import mock

from django.apps import apps as django_apps
from django.db import connection
from django.test import TestCase
from django.urls import get_resolver
from django.utils import timezone
from rest_framework.test import APIClient

from apps.tenants.auth import make_staff_token

from .statistika import HISOBOTLAR
from .test_moslik import KengHayot

# platforma egasining ekranlari, ochiq (kirishsiz) manzillar va alohida foydalanuvchili Academy — salon xodimiga tegishli emas
TASHQARI = ('api/platforma/', 'api/pwa/', 'api/sogliq', 'api/akademiya/', 'api/tg/', 'adminaka/', 'media', '^media', 'api/auth/')


def manzillar(naqsh=None, bosh=''):
    """Hamma API manzili: (yo'l, view)."""
    for p in (naqsh or get_resolver().url_patterns):
        yol = bosh + str(p.pattern)
        if yol.startswith(TASHQARI):
            continue
        if hasattr(p, 'url_patterns'):
            yield from manzillar(p.url_patterns, yol)
        elif hasattr(p.callback, 'view_class') or hasattr(p.callback, 'cls'):
            yield yol, getattr(p.callback, 'view_class', None) or p.callback.cls


def tozala(qiymat):
    """Har so'rovda yangilanadigan imzo va vaqtlar solishtirilmaydi."""
    return re.sub(rb'([?&](token|imzo|sig|t|v)=)[\w:.\-]+', rb'\1', qiymat)


class AjratishTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        # A salon yashaydi, hamma hisoblagichlar 1 000 000 ga suriladi, keyin B salon shu kunlarning o'zida yashaydi:
        # 1 000 000 dan katta ID — albatta begonaniki
        cls.a = KengHayot(7)
        cls.a.login = 'ajratish-a'
        with mock.patch('django.utils.timezone.now', cls.a.vaqt):
            cls.a.yasha()
        cls.a.hozir -= timedelta(days=1)

    def b_yashasin(self):
        with connection.cursor() as c:
            c.execute("SELECT schemaname, sequencename FROM pg_sequences WHERE schemaname = 'public'")  # identity ustunlar ham
            for sx, nom in c.fetchall():
                c.execute(f'ALTER SEQUENCE "{sx}"."{nom}" RESTART WITH 1000000')
        b = KengHayot(23)
        b.login = 'ajratish-b'
        with mock.patch('django.utils.timezone.now', b.vaqt):
            b.yasha()
        return b

    def mijoz(self, xodim):
        k = APIClient(raise_request_exception=False)
        k.credentials(HTTP_AUTHORIZATION=f'Bearer {make_staff_token(xodim)}')
        return k

    def suratlar(self):
        """A salonining hamma (parametrsiz) ekranlari va hisobotlari."""
        k, oy = self.mijoz(self.a.rahbar), '?dan=2026-10-18&gacha=2026-12-31'
        natija = {}
        for yol, view in manzillar():
            if '<' in yol or '(?P' in yol or not hasattr(view, 'get'):
                continue
            for q in ('', oy, '?davr=yil', '?kun=90', '?sahifa=1&q=90', '?oy=2026-11', '?tur=qarzdor'):
                r = k.get('/' + yol + q)
                natija[yol + q] = (r.status_code, tozala(getattr(r, 'content', b'')))
        for nom in HISOBOTLAR:
            r = k.get(f'/api/hisobotlar/h/{nom}/{oy}')
            natija[f'h/{nom}'] = (r.status_code, r.content)
        return natija

    def test_boshqa_salon_raqamlarni_ozgartirmaydi(self):
        hozir = self.a.hozir
        with mock.patch('django.utils.timezone.now', lambda: hozir):
            self.suratlar()  # birinchi ochilish qoralama yaratishi mumkin
            oldin = self.suratlar()
            barqaror = self.suratlar()
        self.assertEqual([k for k in oldin if oldin[k] != barqaror[k]], [], 'bir xil so\'rov har xil javob berdi')
        yomon = {k: v[0] for k, v in oldin.items() if v[0] >= 500}
        self.assertEqual(yomon, {})
        self.assertGreater(sum(v[0] == 200 for v in oldin.values()), 200)
        self.b_yashasin()
        with mock.patch('django.utils.timezone.now', lambda: hozir):
            keyin = self.suratlar()
        farq = []
        for k in oldin:
            if oldin[k] != keyin[k]:
                x, y = oldin[k][1].decode('utf8', 'replace'), keyin[k][1].decode('utf8', 'replace')
                i = next((i for i, (p, q) in enumerate(zip(x, y)) if p != q), 0)
                farq.append(f'{k}: …{x[max(0, i - 80):i + 60]}… -> …{y[max(0, i - 80):i + 60]}…')
        self.assertEqual(farq, [], '\n' + '\n'.join(farq))

    # --- birovning ID'si
    def holat(self, salon):
        """Salonga tegishli hamma qatorlar (o'zgarganini bilish uchun)."""
        r = {}
        for m in django_apps.get_models():
            if m._meta.app_label in ('cash', 'catalog', 'orders', 'finance', 'bookings', 'tenants') and m._meta.managed:
                pk = m._meta.pk
                if pk.get_internal_type() in ('AutoField', 'BigAutoField'):
                    r[m._meta.label] = list(m._base_manager.filter(pk__gte=1_000_000).order_by('pk').values_list())
        return r

    def begona_idlar(self):
        """Har modeldan B ning bittadan-uchtadan ID'si (hamma ID 1 000 000 dan katta)."""
        idlar = set()
        for m in django_apps.get_models():
            if m._meta.app_label in ('cash', 'catalog', 'orders', 'finance', 'bookings', 'tenants') \
                    and m._meta.pk.get_internal_type() in ('AutoField', 'BigAutoField'):
                q = list(m._base_manager.filter(pk__gte=1_000_000).order_by('pk').values_list('pk', flat=True)[:400])
                idlar.update(q[:1] + q[len(q) // 2:len(q) // 2 + 1] + q[-1:])
        return sorted(idlar)

    def test_birovning_idsi_bilan_kirib_bolmaydi(self):
        b = self.b_yashasin()
        k, hozir = self.mijoz(self.a.rahbar), self.a.hozir
        # B da tekshiriladigan har tur bo'lishi shart — bo'lmasa 404 «yozuv yo'q»dan chiqadi, salon filtridan emas
        for m in ('orders.Promokod', 'catalog.LibosToplami', 'catalog.YetkazibBeruvchi', 'catalog.Libos', 'orders.Zakaz', 'orders.Mijoz', 'orders.Zalog', 'cash.Tolov'):
            self.assertTrue(django_apps.get_model(m)._base_manager.filter(pk__gte=1_000_000).exists(), m)
        idlar, ochiq, sinaldi = self.begona_idlar(), [], 0
        oldin = self.holat(b.salon)
        with mock.patch('django.utils.timezone.now', lambda: hozir):
            for yol, view in manzillar():
                if '<int:' not in yol:
                    continue
                for i in idlar:
                    manzil = '/' + re.sub(r'<int:\w+>', str(i), yol)
                    for usul in ('get', 'post', 'put', 'patch', 'delete'):
                        if not hasattr(view, usul):
                            continue
                        r = getattr(k, usul)(manzil, {}, format='json') if usul != 'get' else k.get(manzil)
                        sinaldi += 1
                        if usul == 'delete' and yol == 'api/bronlar/qulf/<int:libos>/' and r.status_code == 204:
                            continue  # faqat so'rovchining O'Z qulfini o'chiradi, yo'q bo'lsa ham 204 — pastda holat solishtiriladi
                        if r.status_code < 400 or r.status_code >= 500:
                            ochiq.append(f'{usul.upper()} {manzil}: {r.status_code} {getattr(r, "content", b"")[:160]}')
        self.assertGreater(sinaldi, 1000)
        self.assertEqual(ochiq, [], '\n' + '\n'.join(ochiq[:40]))
        keyin = self.holat(b.salon)
        self.assertEqual([n for n in oldin if oldin[n] != keyin[n]], [])
