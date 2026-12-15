"""Hech bir API manzili kutilmagan qiymatdan yiqilmasin (338): har manzilga g'alati so'rovlar, javob 500 bo'lmasin.

Salonda hayot o'tgan (zakaz, kassa, xarid, xarajat...), id lar haqiqiy. Har so'rov savepoint ichida — ma'lumot buzilmaydi.
"""
import logging
import os
import random
import re
import traceback
from collections import Counter
from datetime import timedelta
from unittest import mock

from django.core.signals import got_request_exception
from django.db import connection, transaction
from django.test import TestCase, override_settings
from django.urls import URLPattern, URLResolver, get_resolver
from rest_framework import serializers
from rest_framework.test import APIClient

from apps.tenants.auth import make_staff_token

from .test_yangi_hayot import YangiHayot

QIYMATLAR = (None, '', 0, -1, 1, 5, 2 ** 31, 2 ** 63, 10 ** 30, 1.5, 'NaN', 'Infinity', True, [], [1], [None], ['a'], [{}], {}, {'a': 1}, 'x' * 400,
             'a\x00b', '2026-11-05', '0001-01-01', '9999-12-31', '2026-13-40', 'naqd', 'karta', '25:99', '<b>', '998901112233')
SOROVLAR = (None, '', '-1', '0', '1', 'abc', '99999999999999999999', '2026-11', '2026-11-05', '0001-01-01', '9999-12-31', '9999-12', '0001-01', '0000-00', '2026-99', 'a\x00b',
            'NaN', '²')


def manzillar(r=None, bosh=''):
    for p in (r or get_resolver()).url_patterns:
        yol = bosh + str(p.pattern)
        if isinstance(p, URLResolver):
            yield from manzillar(p, yol)
        elif isinstance(p, URLPattern) and yol.startswith('api/'):
            yield yol, p


def manba(p):
    """View faylining matni: undagi nomlar — so'rov maydonlari."""
    import inspect
    f = getattr(p.callback, 'cls', None) or getattr(p.callback, 'view_class', None) or p.callback
    try:
        s = inspect.getsource(f)
    except (OSError, TypeError):
        return ''
    return s + ''.join(inspect.getsource(v) for k, v in vars(inspect.getmodule(f)).items()
                       if isinstance(v, type) and issubclass(v, serializers.BaseSerializer) and v.__module__ == f.__module__ and k in s)


DUMMY = {'BACKEND': 'django.core.cache.backends.dummy.DummyCache'}


@override_settings(CACHES={'default': DUMMY, 'chegara': DUMMY})
class YiqilmaydiTests(TestCase):
    def test_galati_sorovlar(self):
        logging.disable(logging.CRITICAL)
        self.addCleanup(logging.disable, logging.NOTSET)
        h = YangiHayot(6)
        with mock.patch('django.utils.timezone.now', h.vaqt):
            h.yasha()
        r, xatolar, n, kodlar = random.Random(int(os.environ.get('URUG', '1'))), {}, 0, Counter()
        yiqildi, buzildi = [], []

        def ushla(sender, request=None, **kw):
            yiqildi.append(traceback.format_exc())
        got_request_exception.connect(ushla)
        self.addCleanup(got_request_exception.disconnect, ushla)
        c = APIClient(raise_request_exception=False)
        with mock.patch('django.utils.timezone.now', lambda: h.hozir), mock.patch('requests.sessions.Session.request', side_effect=OSError), \
                mock.patch('urllib.request.urlopen', side_effect=OSError):
            for yol, p in sorted(manzillar(), key=lambda x: x[0]):
                kod = manba(p)
                model = None
                sorov = sorted(set(re.findall(r"(?:query_params|GET)\.(?:get|getlist)\(\s*'(\w+)'", kod)))
                maydon = sorted(set(re.findall(r"(?:data|d)\.(?:get|getlist|pop)\(\s*'(\w+)'", kod) + re.findall(r"^\s+(\w+) = (?:serializers\.)?\w+Field\(", kod, re.M)
                                    + re.findall(r"\bd\['(\w+)'\]", kod)))
                for urinish in range(int(os.environ.get('SONI', '12'))):
                    def idish(m):
                        t = m.group(1) or 'str'
                        return str(r.choice([1, 2, 3, 5, 8, 2 ** 63, 10 ** 30, *self.idlar(h)])) if t == 'int' else r.choice(['1', 'abc', '2026-11', 'xarajat', 'libos'])
                    url = '/' + re.sub(r'<(?:(\w+):)?\w+>', idish, yol)
                    c.credentials(HTTP_AUTHORIZATION=f'Bearer {make_staff_token(r.choice([h.rahbar, h.rahbar, *h.xodimlar[:1]]))}')
                    f = getattr(p.callback, 'cls', None) or getattr(p.callback, 'view_class', None)
                    usul = r.choice([u for u in ('get', 'post', 'patch', 'put', 'delete') if not f or hasattr(f, u)] or ['get'])
                    if usul == 'get':
                        data = {k: v for k in sorov if (v := r.choice(SOROVLAR)) is not None}
                    else:
                        data = {k: self.yaxshi(k, h, r) if r.random() < .8 else r.choice(QIYMATLAR) for k in maydon if r.random() < .8}
                        if r.random() < .05:
                            data = r.choice([[], [1], 'x', 5])
                    n += 1
                    yiqildi.clear()
                    with transaction.atomic():
                        try:
                            with transaction.atomic():
                                j = getattr(c, usul)(url, data, **({} if usul == 'get' else {'format': 'json'}))
                                kodi = j.status_code
                                if os.environ.get('HISOB') and usul != 'get' and kodi < 300:
                                    h.buzildi = []
                                    h.tekshir()
                                    if h.buzildi:
                                        buzildi.append(f'{usul} {url} {str(data)[:300]}\n      {h.buzildi}')
                                if getattr(j, 'streaming', False):
                                    b''.join(j.streaming_content)
                        except Exception:  # noqa: BLE001 — javobdan tashqari yiqilgani ham xato
                            kodi = 500
                            yiqildi.append(traceback.format_exc())
                        if connection.needs_rollback:
                            connection.needs_rollback = False
                        transaction.set_rollback(True)
                    kodlar[kodi] += 1
                    if kodi >= 500 and yiqildi:
                        izi = yiqildi[-1].strip().splitlines()
                        joy = [q.strip() for q in izi if '\\apps\\' in q or '/apps/' in q]
                        xatolar.setdefault((joy[-1] if joy else '?', izi[-1][:160]), f'{usul.upper()} {url[:90]} {str(data)[:260]}')
        if os.environ.get('SONI'):
            print(n, sorted(kodlar.items()), *buzildi, sep='\n')
        self.assertEqual(xatolar, {}, '\n' + '\n'.join(f'{k[1]}\n    {k[0]}\n    {v}' for k, v in xatolar.items()))

    def yaxshi(self, k, h, r):
        """Maydon nomiga qarab haqiqatga yaqin qiymat — so'rov ichkariroq tekshiruvlarga yetib borsin."""
        if 'sana' in k or k in ('dan', 'gacha', 'kun', 'olib_ketish', 'qaytarish', 'toy_sanasi'):
            return str(h.kun() + timedelta(days=r.randint(-40, 40)))
        if k == 'vaqt' or k.endswith('_vaqti'):
            return r.choice(['10:00', f'{h.kun() + timedelta(days=3)}T10:00:00+05:00'])
        if 'telefon' in k:
            return f'99890{r.randint(1000000, 9999999)}'
        if any(x in k for x in ('summa', 'narx', 'qoldiq', 'qoldi', 'avans', 'zalog', 'tannarx', 'tolandi')):
            return r.choice([1000, 50_000, 300_000, 5_000_000])
        if k in ('ids', 'idlar', 'liboslar', 'aksessuarlar', 'donalar') or k.endswith('lar'):
            return r.choice([r.sample(self.idlar(h), 2), [{'id': i, 'libos': i, 'ijara_narxi': 100_000, 'soni': 1} for i in r.sample(self.idlar(h), 2)]])
        if k in ('usul', 'tolov_usuli'):
            return r.choice(['naqd', 'karta', 'otkazma'])
        if k in ('joyida', 'faol', 'tasdiqlash', 'tasdiq', 'topildi'):
            return r.choice([True, False])
        return r.choice([*self.idlar(h), *self.idlar(h), 1, 2, 'sinov', 'tozalash', 'rad', 'keldi', 'kelmadi', 'boshqa', 'teng'])

    def idlar(self, h):
        if not hasattr(self, '_idlar'):
            from apps.cash.models import Tolov
            from apps.catalog.models import Aksessuar, Libos, LibosToplami
            from apps.orders.models import Mijoz, Zakaz

            from .models import Xarajat
            self._idlar = [x for m in (Zakaz, Libos, Mijoz, Tolov, Aksessuar, LibosToplami, Xarajat) for x in
                           m.objects.filter(salon=h.salon).order_by('-id').values_list('id', flat=True)[:4]]
            self._idlar += [h.rahbar.id, h.xodimlar[0].id]
        return self._idlar
