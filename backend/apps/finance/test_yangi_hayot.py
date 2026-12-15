"""Tasodifiy salon hayoti, 2-qism (338): (329)–(337) da qo'shilgan amallar bilan — «Pulni olish», smena va oyning o'zi yopilishi,
«Tuzatish», ta'mir, rad etish, tannarx tuzatish, xarajatni tuzatish va bekor qilish, yetkazib beruvchi to'lovini bekor qilish.

Bu salonda pul doim to'g'ri sanaladi, shuning uchun har kuni tekshiriladi: «Sanashdagi farq» chiqmasin, kassadagi pul xodimlar
qo'lidagi pulga teng bo'lsin, har to'lov «Pulni olish» hisobotlarida aynan bir marta ko'rinsin, yopilgan oy o'zgarmasin.
Boshqa urug'lar: MOSLIK_URUG=1,2,3 manage.py test apps.finance.test_yangi_hayot
"""
import contextlib
import os
import sys
from collections import Counter
from datetime import timedelta
from unittest import mock

from django.db import transaction
from django.test import TestCase
from django.utils import timezone

from apps.cash import pul_olish
from apps.cash.avtomatik import smenalarni_yop
from apps.cash.models import KassaTopshirish, PulOlish, Smena, Tolov
from apps.cash.services import (kassa_hisobot, ochiq_smena, smena_chiqish, smena_ochish, smena_yopish, smenaga_qoshilish,
                                terminal_tizimda, topshiriqni_qabul, xodim_qoldigi)
from apps.catalog.models import Aksessuar, AksessuarDona, AksessuarPartiya, DonaTamiri, Kategoriya, Libos, LibosToplami, TamirYozuvi
from apps.catalog.models import YetkazibBeruvchiTolov
from apps.tenants.models import Xodim

from . import reports
from .avtomatik import salon_oylarini_yop
from .models import Tuzatish, Xarajat, YopilganOy
from .services import tuzatish_kiritish, xarajatni_bekor_qilish, xarajatni_tuzatish
from .test_moslik import KengHayot, Solishtir

URUGLAR = tuple(int(u) for u in os.environ.get('MOSLIK_URUG', '4,5').split(','))
PUL = ('tushum', 'jarimalar', 'xarajatlar', 'sof_foyda', 'libos_xaridi', 'qaytarilgan', 'kelmadi', 'sotuvchi_bonusi')


class YangiHayot(KengHayot):
    def __init__(self, urug):
        super().__init__(urug)
        self.urug, self.fil = urug, None  # fil — hozir qaysi kassada ish ketyapti (bitta kassali salonda None)
        self.login, self.buzildi, self.qotgan, self.kechagi = 'yangi', [], {}, 0

    YOPISH_SOATLARI = ((0, 0), (22, 0), (2, 0), (15, 0))  # 15:00 — kun o'rtasida yopiladi, keyin shu kuni yangi smena

    def qur(self):
        super().qur()
        import datetime as dt

        from apps.tenants.models import sozlama
        soz = sozlama(self.salon)
        soz.kun_yopish_vaqti = dt.time(*self.YOPISH_SOATLARI[self.urug % len(self.YOPISH_SOATLARI)])
        soz.save()

    def qoshimcha(self):
        return [*super().qoshimcha(), (self.pul_ol, 2), (self.tamir, 1), (self.dona_tamir, 1), (self.sotuvchi_libosi, 1), (self.tannarx, 1),
                (self.xarajat_tuzat, 1), (self.yb_bekor, 1), (self.oy_tuzat, 1), (self.partiya, 1), (self.avto_yop, 1)]

    def avto_yop(self):
        """Bot daqiqada bir tekshiradi: yopish soati kun ichida o'tgan bo'lsa smena shu payt yopiladi, keyingi amal yangisini ochadi."""
        n = smenalarni_yop(self.hozir)
        self.bajarildi['avto_smena'] = self.bajarildi.get('avto_smena', 0) + n
        if n:
            self.tekshir()
            self.smena()

    # --- pul to'g'ri sanaladi
    def smena(self):
        s = ochiq_smena(self.salon)
        if s:
            return self.urin('qoshilish', lambda: smenaga_qoshilish(salon=self.salon, xodim=self.r.choice(self.xodimlar)))
        oldingi = Smena.objects.filter(salon=self.salon, filial=self.fil, yopilgan__isnull=False).order_by('-yopilgan').first()
        self.urin('ochish', lambda: smena_ochish(salon=self.salon, xodim=self.r.choice(self.xodimlar),
                                                 boshlangich_qoldiq=oldingi.seyfda if oldingi else 300_000))

    def _musbat(self, s):
        """Qo'lida «manfiy» puli bor xodim (rahbar olgach garov qaytargan) kassaga yetmaganini qo'shadi — hayotda ham shunday."""
        from apps.cash.services import pul_qoshish
        for i in list(s.ishtirokchilar.filter(chiqqan=None).select_related('xodim').order_by('id')):
            if (q := xodim_qoldigi(s, i.xodim)) < 0:
                self.urin('yetmagan', lambda: pul_qoshish(salon=self.salon, xodim=i.xodim, summa=-q, izoh='yetmagani'))

    def chiqish(self):
        s, x = ochiq_smena(self.salon), self.kassir()
        if s and x:
            self._musbat(s)
            h = s.ishtirokchilar.filter(chiqqan=None).exclude(xodim=x).select_related('xodim').order_by('id').first()
            kimga = h.xodim if h and self.r.random() < .5 else self.rahbar
            self.urin('chiqish', lambda: smena_chiqish(salon=self.salon, xodim=x, sanalgan_summa=xodim_qoldigi(s, x), kimga=kimga))

    def yopish(self):
        s = ochiq_smena(self.salon)
        if not s:
            return
        self._musbat(s)
        for t in KassaTopshirish.objects.filter(smena=s, holat='kutilmoqda', rahbarga=False):
            self.urin('qabul', lambda t=t: topshiriqni_qabul(salon=self.salon, xodim=t.kimga, topshirish=t))
        faol = list(s.ishtirokchilar.filter(chiqqan=None).select_related('xodim').order_by('id'))
        for i in faol[1:]:
            self.urin('chiqish', lambda i=i: smena_chiqish(salon=self.salon, xodim=i.xodim, kimga=self.rahbar,
                                                           sanalgan_summa=xodim_qoldigi(s, i.xodim)))
        x = faol[0].xodim
        rahbar = self.rahbar if self.urug % 2 and self.r.random() < .1 else None
        self.urin('yopish_rahbarga' if rahbar else 'yopish', lambda: smena_yopish(
            salon=self.salon, xodim=x, fakt_qoldiq=xodim_qoldigi(s, x), rahbar=rahbar, terminal=terminal_tizimda(s)))

    def qabul(self):
        t = KassaTopshirish.objects.filter(salon=self.salon, holat='kutilmoqda').order_by('id').first()
        if t:
            self.urin('qabul', lambda: topshiriqni_qabul(salon=self.salon, xodim=t.kimga, topshirish=t))

    # --- yangi amallar
    def pul_ol(self):
        h = pul_olish.holat(self.salon, self.fil)
        if not h or not h['jami']:
            return
        n = self.r.random()
        summa = h['eski'] if n < .5 else h['jami'] if n < .7 else max(1, h['eski'] * self.r.randint(3, 9) // 10)
        if summa:
            self.urin('pul_ol', lambda: pul_olish.pul_ol(salon=self.salon, rahbar=self.rahbar, filial=self.fil, summa=summa, eski=h['eski'],
                                                        oxirgi_id=h['oxirgi'].id if h['oxirgi'] else 0))

    def tamir(self):
        from apps.catalog.tamir import tamirga_berish, tamirni_tugatish
        y, x = TamirYozuvi.objects.filter(salon=self.salon, tugagan=None).order_by('id').first(), self.kassir()
        if y and x:
            narx = self.r.choice([0, 30_000])
            self.urin('tamir', lambda: tamirni_tugatish(salon=self.salon, xodim=x, yozuv=y, narx=narx))
        else:
            l = self.r.choice(self.liboslar)
            self.urin('tamirga', lambda: tamirga_berish(salon=self.salon, xodim=self.xodimlar[0], libos=l, ish_turi='tugma'))

    def dona_tamir(self):
        from apps.catalog.dona_tamir import dona_tamirini_tugatish, donani_tamirga_berish
        y, x = DonaTamiri.objects.filter(salon=self.salon, tugagan=None).order_by('id').first(), self.kassir()
        if y and x:
            self.urin('dona_tamir', lambda: dona_tamirini_tugatish(salon=self.salon, xodim=x, yozuv=y, narx=self.r.choice([0, 20_000])))
        else:
            d = self.r.choice(list(AksessuarDona.objects.filter(salon=self.salon).order_by('id')))
            self.urin('dona_tamirga', lambda: donani_tamirga_berish(salon=self.salon, xodim=self.xodimlar[0], dona=d, ish_turi='tikish'))

    def sotuvchi_libosi(self):
        """Sotuvchi qo'shadi, rahbar tasdiqlaydi yoki rad etadi."""
        from apps.catalog.services import (aksessuar_qoshish, aksessuarni_rad_etish, aksessuarni_tasdiqlash, libos_qoshish, libosni_rad_etish,
                                           libosni_tasdiqlash)
        i, x = self.kun().toordinal() * 100 + self.r.randint(0, 99), self.xodimlar[1]
        if self.r.random() < .3:
            a = self.urin('aks_qosh', lambda: aksessuar_qoshish(
                salon=self.salon, xodim=x, nomi='Toj', kod=f'T{i}', kategoriya=Kategoriya.objects.get(salon=self.salon, turi='aksessuar'), soni=2))
            if a and self.r.random() < .5:
                self.urin('aks_rad', lambda: aksessuarni_rad_etish(salon=self.salon, rahbar=self.rahbar, aksessuar=a))
            elif a:
                self.urin('aks_tasdiq', lambda: aksessuarni_tasdiqlash(salon=self.salon, rahbar=self.rahbar, aksessuar=a, ijara_narxi=50_000,
                                                                       tannarx=90_000))
            return
        l = self.urin('libos_qosh', lambda: libos_qoshish(
            salon=self.salon, xodim=x, artikul=f'S{i}', nomi='Yangi', kategoriya=Kategoriya.objects.filter(salon=self.salon, turi='libos').first(),
            ijara_narxi=200_000))
        if l and self.r.random() < .4:
            self.urin('libos_rad', lambda: libosni_rad_etish(salon=self.salon, rahbar=self.rahbar, libos=l))
        elif l:
            self.urin('libos_tasdiq', lambda: libosni_tasdiqlash(salon=self.salon, rahbar=self.rahbar, libos=l, ijara_narxi=300_000,
                                                                 tannarx=1_100_000))

    def tannarx(self):
        from apps.catalog.services import libosni_ozgartirish
        from apps.catalog.xaridlar import ulushni_qayta_bolish
        tp = LibosToplami.objects.filter(salon=self.salon, jami_summa__isnull=False).order_by('-id').first()
        if tp and self.r.random() < .3:
            return self.urin('ulush', lambda: ulushni_qayta_bolish(salon=self.salon, rahbar=self.rahbar, toplam=tp))
        l = self.r.choice(list(Libos.objects.filter(salon=self.salon).order_by('id')))
        self.urin('tannarx', lambda: libosni_ozgartirish(salon=self.salon, rahbar=self.rahbar, libos=l,
                                                         tannarx=max(1, (l.tannarx or 900_000) + self.r.choice([-70_000, 130_000]))))

    def xarajat_tuzat(self):
        q = list(Xarajat.objects.filter(salon=self.salon).order_by('-id')[:8])
        if not q:
            return
        x = self.r.choice(q)
        if self.r.random() < .5:
            self.urin('xarajat_bekor', lambda: xarajatni_bekor_qilish(salon=self.salon, rahbar=self.rahbar, xarajat=x))
        else:
            self.urin('xarajat_tuzat', lambda: xarajatni_tuzatish(salon=self.salon, rahbar=self.rahbar, xarajat=x, summa=x.summa + 5_000,
                                                                  sana=self.kun() - timedelta(days=self.r.randint(0, 20))))

    def yb_bekor(self):
        from apps.catalog.yetkazib import tolovni_bekor_qilish
        t = YetkazibBeruvchiTolov.objects.filter(salon=self.salon, bekor_vaqti=None).order_by('-id').first()
        if t:
            self.urin('yb_bekor', lambda: tolovni_bekor_qilish(salon=self.salon, rahbar=self.rahbar, tolov=t, sabab='xato'))

    def partiya(self):
        from apps.catalog.services import donalar_qoshish
        from apps.catalog.yetkazib import partiyani_ozgartirish
        if AksessuarPartiya.objects.filter(salon=self.salon).count() < 8:
            self.urin('donalar', lambda: donalar_qoshish(salon=self.salon, aksessuar=self.r.choice(self.aks), soni=2, narx=80_000, xodim=self.rahbar))
        p = self.r.choice(list(AksessuarPartiya.objects.filter(salon=self.salon).order_by('id')))
        self.urin('partiya', lambda: partiyani_ozgartirish(salon=self.salon, rahbar=self.rahbar, partiya=p,
                                                           yetkazib_beruvchi=self.r.choice([self.yb, None])))

    def oy_tuzat(self):
        y = YopilganOy.objects.filter(salon=self.salon).order_by('-id').first()
        if y and Tuzatish.objects.filter(salon=self.salon).count() < 4:
            self.urin('oy_tuzat', lambda: tuzatish_kiritish(salon=self.salon, rahbar=self.rahbar, yil=y.yil, oy=y.oy,
                                                            summa=self.r.choice([-60_000, 90_000]), sabab='xato'))

    # --- har kuni
    def yasha(self):
        asl = self.yangi
        self.yangi = lambda: (self._kun_boshi(), asl())
        super().yasha()
        self.tekshir()

    def _kun_boshi(self):
        if self.kun() == self.kechagi:
            return
        self.kechagi = self.kun()
        n = smenalarni_yop(self.hozir)
        self.bajarildi['avto_smena'] = self.bajarildi.get('avto_smena', 0) + n
        self.bajarildi['avto_oy'] = self.bajarildi.get('avto_oy', 0) + salon_oylarini_yop(self.salon, self.hozir)
        self.tekshir()
        self.smena()

    def xato(self, matn):
        if len(self.buzildi) < 6:
            self.buzildi.append(f'{self.kun()}: {matn}')

    def tekshir(self):
        self.kassa_tekshir()
        for y in YopilganOy.objects.filter(salon=self.salon):
            hozir = reports.foyda_zarar(self.salon, y.yil, y.oy)
            farq = {k: (y.hisobot[k], hozir[k]) for k in PUL if y.hisobot[k] != hozir[k]}
            if farq:
                self.xato(f'yopilgan {y.yil}-{y.oy} o\'zgardi: {farq}')
        # yopilgan va ochiq oylar xaridi yig'indisi = butun davr xaridi: pul ikki marta yoki umuman sanalmay qolmasin
        oylar = [(2026, 10), (2026, 11), (2026, 12), (2027, 1)]
        qism = sum(reports.foyda_zarar(self.salon, *o)['libos_xaridi'] for o in oylar)
        butun = reports.libos_xaridi(self.salon, reports.oy_chegaralari(2026, 10)[0], reports.oy_chegaralari(2027, 1)[1])['libos_xaridi']
        if qism != butun:
            self.xato(f'libos xaridi: oylar yig\'indisi {qism}, butun davr {butun}')

    def kassa_tekshir(self):
        s = ochiq_smena(self.salon)
        if s:
            kassa = kassa_hisobot(s)['hisobdagi_qoldiq']
            yolda = sum(t.summa for t in s.topshiriqlar.filter(holat='kutilmoqda', rahbarga=False))
            qolda = sum(xodim_qoldigi(s, x) for x in {i.xodim for i in s.ishtirokchilar.select_related('xodim')}) + yolda
            if kassa != qolda:
                self.xato(f"kassada {kassa}, xodimlarda {qolda}")
        h = pul_olish.holat(self.salon, self.fil)
        if h:
            for nom in ('hisobot', 'bugun'):
                for q in (h[nom] or {}).get('qatorlar', []):
                    if q['nomi'] == pul_olish.FARQ:
                        self.xato(f"{nom}: sanashdagi farq {q} — {[(x['nomi'], x['naqd']) for x in h[nom]['qatorlar']]}")
            self.qamrov(h)

    def qamrov(self, h):
        """Birinchi olishdan keyingi har to'lov aynan bitta hisobotda (naqd va terminal; o'tkazma keyin «kelmadi» bo'lishi mumkin)."""
        olishlar = list(PulOlish.objects.filter(salon=self.salon, filial=self.fil).order_by('id'))
        if not olishlar or self.bajarildi.get('yopish_rahbarga'):  # hammasi rahbarga berilgan kun — yangi hisob boshi
            return
        ijara = (pul_olish.AVANS, pul_olish.QOLDIQ, pul_olish.TUZATILDI)  # olingandan keyin to'lov turi emas, usuli tuzatiladi
        for nom, tur in ((ijara, 'avans qoldiq'), (pul_olish.JARIMA, 'jarima'), (pul_olish.GAROV, 'zalog'),
                         (pul_olish.GAROV_QAYTDI, 'zalog_qaytarish'), (pul_olish.QAYTARILDI, 'vozvrat'), (pul_olish.XARAJAT, 'xarajat')):
            for usul in ('naqd', 'karta'):
                bloklar = [b for o in olishlar[1:] for b in (o.hisobot['eski'], o.hisobot['bugun'])] + [h['hisobot'], h['bugun']]
                korindi = abs(sum(q[usul] for b in bloklar if b for q in b['qatorlar'] if q['nomi'] in (nom if nom is ijara else (nom,))))
                bor = sum(t.summa for t in Tolov.objects.filter(salon=self.salon, smena__filial=self.fil, tur__in=tur.split(), usul=usul, vaqt__gt=olishlar[0].chegara))
                if nom is ijara:  # birinchi olishda sanalgan to'lov keyin tuzatilgan bo'lsa — farqi keyingi hisobotlarda
                    b = olishlar[0]
                    bor += pul_olish._olingan_tolovlar(b.smena, b.chegara)[usul] - b.hisobot['tolovlar'][usul]
                    bor = abs(bor)
                if korindi != bor:
                    self.xato(f'pul olish: {nom} ({usul}) hisobotlarda {korindi}, aslida {bor}')


class FilialHayot(YangiHayot):
    """Har filialda alohida kassa: amallar navbatma-navbat ikki kassada, xodim birida ishlaydi."""

    def qur(self):
        super().qur()
        from apps.tenants.models import sozlama
        soz = sozlama(self.salon)
        soz.filial_kassasi = True
        soz.save()
        self.fil = self.filiallar[0]

    def zakaz(self, *holatlar):  # har amal oldidan (zakaz tanlashda) kassa almashishi mumkin
        self.fil = self.r.choice(self.filiallar)
        return super().zakaz(*holatlar)

    def smena(self):
        for self.fil in self.filiallar:
            super().smena()

    def yopish(self):
        for self.fil in self.filiallar:
            if self.r.random() < .8:
                super().yopish()

    def kassa_tekshir(self):
        for self.fil in self.filiallar:
            super().kassa_tekshir()

    def patchlar(self):
        """Simulyatsiya «salonning ochiq smenasi» deganda joriy filialniki tushuniladi."""
        from . import test_moslik
        for modul in (test_moslik, sys.modules[__name__]):
            for nom, fn in (('ochiq_smena', ochiq_smena), ('smena_ochish', smena_ochish), ('smenaga_qoshilish', smenaga_qoshilish)):
                yield mock.patch.object(modul, nom, lambda *a, fn=fn, **k: fn(*a, **{'filial': self.fil, **k}))


class YangiHayotTests(TestCase):
    maxDiff = None

    def test_filiallar(self):
        self.test_hayot(FilialHayot, URUGLAR[:1])

    def test_hayot(self, tur=YangiHayot, uruglar=URUGLAR):
        jami = Counter()
        for urug in uruglar:
            with self.subTest(urug=urug), transaction.atomic(), contextlib.ExitStack() as q:
                h = tur(urug)
                for p in h.patchlar() if tur is FilialHayot else ():
                    q.enter_context(p)
                with mock.patch('django.utils.timezone.now', h.vaqt):
                    h.yasha()
                h.hozir -= timedelta(days=1)
                with mock.patch('django.utils.timezone.now', lambda: h.hozir):
                    jami.update(h.bajarildi)
                    if os.environ.get('MOSLIK_KORSAT'):
                        print(urug, sorted(h.bajarildi.items()))
                        print({k: v.most_common(2) for k, v in h.sabablar.items()})
                    xatolar = h.buzildi + Solishtir(h).hammasi()
                self.assertEqual(xatolar, [], '\n' + '\n'.join(xatolar))
                transaction.set_rollback(True)
        if tur is FilialHayot:
            return
        for nom in ('pul_ol', 'avto_smena', 'avto_oy', 'tamir', 'libos_rad', 'tannarx', 'xarajat_bekor', 'oy_tuzat'):
            self.assertGreater(jami[nom], 0, f'ssenariyda kam: {nom} {jami}')
