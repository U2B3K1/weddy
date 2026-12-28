"""Kassadagi pulni olish — tasodifiy salon hayoti ichida (finance.test_moslik ssenariysi asosida).

Qo'lda yozilgan holatlar (test_pul_olish) bilgan oqimlarimizni tekshiradi. Bu yerda rahbar pulni tasodifiy paytda oladi: ochiq
smenada, yopilgan kundan keyin, bir necha kun olmay, ba'zan bir qismini; orada inkassatsiya, hamkasbga berish, garov, xarajat,
to'lovni tuzatish aralashadi. Xodimlar o'z hisobidagini sanaydi; hisobi minusga tushgan xodim 0 sanaydi — bu kassada farq bo'lib
yoziladi. Tekshiriladi: pulni olish hisobotidagi «Sanashdagi farq» = oxirgi olishdan keyin Smenalar tarixida yozilgan farqlar
(chiqish, yopish, ochishdagi seyf farqi) — bitta raqam ikki yo'l bilan; olingan pul kassadagidan oshmaydi; olingach shuncha kamayadi.
"""
import os
from collections import Counter
from datetime import timedelta
from unittest import mock

from django.db import transaction
from django.test import TestCase

from apps.cash import pul_olish
from apps.cash.models import Smena, SmenaIshtirokchi
from apps.cash.services import ochiq_smena, smena_chiqish, smena_ochish, smena_yopish, terminal_tizimda, xodim_qoldigi
from apps.finance.test_moslik import KengHayot


class AniqHayot(KengHayot):
    """Xodimlar hisobidagini sanaydi (ataylab xato yo'q), rahbar vaqti-vaqti bilan kassadagi pulni oladi."""

    def __init__(self, urug):
        super().__init__(urug)
        self.xatolar, self.olishlar = [], Counter()

    def qoshimcha(self):
        return [*super().qoshimcha(), (self.ol, 2)]

    def chiqish(self):
        s, x = ochiq_smena(self.salon), self.kassir()
        if s and x:
            hamkasb = s.ishtirokchilar.filter(chiqqan=None).exclude(xodim=x).select_related('xodim').order_by('id').first()
            kimga = hamkasb.xodim if hamkasb and self.r.random() < .5 else self.rahbar
            self.urin('chiqish', lambda: smena_chiqish(salon=self.salon, xodim=x, sanalgan_summa=max(0, xodim_qoldigi(s, x)), kimga=kimga))

    def qabul(self):
        from apps.cash.models import KassaTopshirish
        from apps.cash.services import topshiriqni_qabul
        t = KassaTopshirish.objects.filter(salon=self.salon, holat='kutilmoqda').order_by('id').first()
        if t:
            self.urin('qabul', lambda: topshiriqni_qabul(salon=self.salon, xodim=t.kimga, topshirish=t, summa=t.summa))

    def yopish(self):
        s = ochiq_smena(self.salon)
        if not s:
            return
        faol = list(s.ishtirokchilar.filter(chiqqan=None).select_related('xodim').order_by('id'))
        for i in faol[1:]:
            self.urin('chiqish', lambda i=i: smena_chiqish(salon=self.salon, xodim=i.xodim, kimga=self.rahbar,
                                                           sanalgan_summa=max(0, xodim_qoldigi(s, i.xodim))))
        x = faol[0].xodim
        self.urin('yopish', lambda: smena_yopish(salon=self.salon, xodim=x, fakt_qoldiq=max(0, xodim_qoldigi(s, x)),
                                                 terminal=terminal_tizimda(s)))
        if self.r.random() < .3:
            self.ol()

    def smena(self):
        if ochiq_smena(self.salon):
            return super().smena()
        oldingi = Smena.objects.filter(salon=self.salon, yopilgan__isnull=False).order_by('-yopilgan').first()
        x = self.r.choice(self.xodimlar)
        self.urin('ochish', lambda: smena_ochish(salon=self.salon, xodim=x, izoh='sanaldi',
                                                 boshlangich_qoldiq=oldingi.seyfda if oldingi else 300_000))

    def sanoq_farqlari(self, oxirgi):
        """Kassada yozilgan sanash farqlari (Smenalar tarixi): oxirgi olishdan keyin chiqqan, yopilgan va ochilgan smenalar."""
        if not oxirgi:
            return None
        c = oxirgi.chegara
        return (sum(i.farq or 0 for i in SmenaIshtirokchi.objects.filter(smena__salon=self.salon, chiqqan__gt=c))
                + sum(s.farq or 0 for s in Smena.objects.filter(salon=self.salon, yopilgan__gt=c))
                + sum(s.seyf_farq or 0 for s in Smena.objects.filter(salon=self.salon, ochilgan__gt=c)))

    def tekshir(self, h, qachon):
        if not h:
            return
        farq = sum(q['naqd'] for r in (h['hisobot'], h['bugun']) if r for q in r['qatorlar'] if q['nomi'] == pul_olish.FARQ)
        kutilgan = self.sanoq_farqlari(h['oxirgi'])
        if kutilgan is not None and farq != kutilgan:
            self.xatolar.append(f"{self.kun()} {qachon}: «Sanashdagi farq» {farq}, kassada yozilgan farqlar {kutilgan} "
                                f"{[(q['nomi'], q['naqd']) for r in (h['hisobot'], h['bugun']) if r for q in r['qatorlar']]}")
        if h['jami'] < 0 or h['eski'] < 0 or h['eski'] > h['jami']:
            self.xatolar.append(f"{self.kun()} {qachon}: jami={h['jami']} eski={h['eski']}")

    def ol(self):
        h = pul_olish.holat(self.salon)
        self.tekshir(h, 'olishdan oldin')
        if not h or h['jami'] <= 0:
            return
        summa = h['jami'] if self.r.random() < .7 else max(1, h['jami'] // 2)
        o = self.urin('pul_ol', lambda: pul_olish.pul_ol(salon=self.salon, rahbar=self.rahbar, filial=None, summa=summa, eski=h['eski'],
                                                         oxirgi_id=h['oxirgi'].id if h['oxirgi'] else None))
        if not o:
            return
        self.olishlar['olindi'] += 1
        keyin = pul_olish.holat(self.salon)
        self.tekshir(keyin, 'olgandan keyin')
        if keyin and keyin['jami'] != h['jami'] - summa:
            self.xatolar.append(f"{self.kun()}: {h['jami']} dan {summa} olindi, kassada {keyin['jami']} ko'rinadi")


class PulOlishHayotTests(TestCase):
    URUGLAR = tuple(int(u) for u in os.environ.get('MOSLIK_URUG', '7,23').split(','))

    def test_sanash_farqi_smenalar_tarixiga_teng(self):
        for urug in self.URUGLAR:
            with self.subTest(urug=urug), transaction.atomic():
                h = AniqHayot(urug)
                with mock.patch('django.utils.timezone.now', h.vaqt):
                    h.yasha()
                    h.hozir += timedelta(hours=1)
                    h.ol()
                self.assertGreater(h.olishlar['olindi'], 5, h.sabablar.get('pul_ol'))
                self.assertEqual(h.xatolar, [], '\n' + '\n'.join(h.xatolar[:15]))
                transaction.set_rollback(True)
