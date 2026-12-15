"""Hisoblar mosligi: tasodifiy (lekin takrorlanadigan) salon hayoti va undan keyin bir xil nomli raqamlarni solishtirish.

Qo'lda yozilgan ssenariylar bilgan xatolarimiznigina ushlaydi. Bu yerda 75 kun davomida zakaz, to'lov, «kelmadi», bekor qilish,
almashtirish, berish, qaytarish (erta va kech), xarajat va bir necha kun yopilmagan smenalar aralashadi; keyin tekshiriladi:
bir nomli raqam hamma joyda teng, qatorlar yig'indisi jamiga teng, ikki yarim davr yig'indisi butun davrga teng.
"""
import os
import random
from collections import Counter
from datetime import date, datetime, time, timedelta
from unittest import mock

from django.db import transaction
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.bookings.tests import libos_yarat, salon_yarat
from apps.cash.models import Smena, Tolov
from apps.cash.services import (ochiq_smena, otkazma_tasdiqlash, smena_chiqish, smena_ochish, smena_yopish,
                                smenaga_qoshilish, terminal_tizimda, tolangan_summa, tolov_qabul, xodim_qoldigi)
from apps.catalog.models import Kategoriya, Libos
from apps.orders.changes import libosni_almashtirish, sanani_kochirish, zakazni_bekor_qilish
from apps.orders.discounts import chegirma_sorash, chegirmani_olib_tashlash, tayyor_chegirma_qollash
from apps.orders.models import Mijoz, Promokod, Salonchi, TayyorChegirma, Zakaz, ZakazPozitsiya
from apps.orders.rental import libos_berish, libos_qaytarish, tozalash_tugadi
from apps.orders.services import zakaz_yaratish
from apps.tenants.auth import make_staff_token
from apps.tenants.models import Filial, Xodim, sozlama

from . import reports, statistika
from .services import xarajat_kiritish, xarajat_qarori

BOSHI = date(2026, 10, 18)
KUNLAR = 75
T = Tolov.Tur


class SalonHayoti:
    """Bitta tasodifiy ssenariy. Rad etilgan amal (band libos, smena yo'q...) — savepoint bilan orqaga qaytadi."""
    SOAT = 9  # ish kuni boshlanishi

    def __init__(self, urug):
        self.r = random.Random(urug)
        # soat alohida tasodif oqimida: dastur `now()` ni necha marta chaqirishi amallar tartibini o'zgartirmasin
        self.soat = random.Random(urug)
        self.hozir = timezone.make_aware(datetime.combine(BOSHI, time(self.SOAT)))
        self.bajarildi, self.sabablar = {}, {}
        self.login = 'moslik'

    def vaqt(self):
        self.hozir += timedelta(seconds=self.soat.randint(20, 400))  # har amal o'z vaqtida
        return self.hozir

    def kun(self):
        return timezone.localtime(self.hozir).date()

    def urin(self, nom, fn):
        try:
            with transaction.atomic():
                natija = fn()
            self.bajarildi[nom] = self.bajarildi.get(nom, 0) + 1
            return natija
        except Exception as e:  # faqat domen xatolari: dastur xatosi yashirinib qolmasin
            if type(e).__module__.startswith('apps.'):
                self.bajarildi[f'rad:{nom}'] = self.bajarildi.get(f'rad:{nom}', 0) + 1
                self.sabablar.setdefault(nom, Counter())[str(e)] += 1
                return None
            raise

    def qur(self):
        self.salon, malika, kat = salon_yarat(self.login)
        soz = sozlama(self.salon)
        soz.otkazma_tasdigi, soz.sotuvchi_bonusi, soz.bonus_foiz = True, True, 3
        soz.save()
        self.filiallar = [Filial.objects.create(salon=self.salon, nomi=n) for n in ('Markaz', 'Chilonzor')]
        self.rahbar = Xodim.objects.create(salon=self.salon, ism='Rahbar', rol=Xodim.Rol.RAHBAR)
        # yetti sotuvchi, ikkitasi ismdosh
        self.xodimlar = [malika] + [Xodim.objects.create(salon=self.salon, ism=n)
                                    for n in ('Nodira', 'Dilnoza', 'Aziza', 'Kamola', 'Zilola', 'Nodira')]
        katlar = [kat] + [Kategoriya.objects.create(salon=self.salon, nomi=n) for n in ('Kechki', 'Pachka')]
        self.liboslar = [libos_yarat(self.salon, katlar[i % 3], f'L{i}', ijara_narxi=(3 + i % 5) * 100_000,
                                     tannarx=(i + 2) * 500_000, filial=self.filiallar[i % 2]) for i in range(16)]
        self.salonchi = Salonchi.objects.create(salon=self.salon, ism='Madina')
        self.tayyor = TayyorChegirma.objects.create(salon=self.salon, nomi='Bahor', foiz=10)

    def kassir(self):
        s = ochiq_smena(self.salon)
        if not s:
            return None
        return self.r.choice([i.xodim for i in s.ishtirokchilar.filter(chiqqan=None).select_related('xodim').order_by('id')])

    def zakaz(self, *holatlar):
        q = list(Zakaz.objects.filter(salon=self.salon, holat__in=holatlar).order_by('id'))
        return self.r.choice(q) if q else None

    # --- amallar
    def yangi(self):
        dan = self.kun() + timedelta(days=self.r.randint(0, 12))
        liboslar = self.r.sample(self.liboslar, self.r.choice([1, 1, 2]))
        sotuvchi = self.r.choice(self.xodimlar)
        z = self.urin('yangi', lambda: zakaz_yaratish(
            salon=self.salon, xodim=sotuvchi, telefon=f'+99890{self.r.randint(0, 45):07d}', fio='Mijoz', olib_ketish=dan,
            qaytarish=dan + timedelta(days=self.r.randint(0, 3)), libos_idlari=[l.id for l in liboslar],
            **self.r.choice([{}, {'salonchi': self.salonchi}, {'manba': 'instagram'}])))
        if not z:
            return
        Zakaz.objects.filter(id=z.id).update(filial=self.r.choice([*self.filiallar, None]))
        n = self.r.random()
        if n < .15:
            self.urin('tayyor', lambda: tayyor_chegirma_qollash(salon=self.salon, xodim=sotuvchi, zakaz=z, tayyor=self.tayyor))
            if self.r.random() < .5:
                self.urin('chegirma_olish', lambda: chegirmani_olib_tashlash(salon=self.salon, xodim=sotuvchi, zakaz=z))
        elif n < .3:
            self.urin('chegirma', lambda: chegirma_sorash(salon=self.salon, xodim=self.rahbar, zakaz=z, sabab='doimiy_mijoz',
                                                          foiz=self.r.choice([5, 10, 25])))

    def tolov(self, z=None):
        z, x = z or self.zakaz('vaqtinchalik', 'bron', 'berildi', 'qaytarildi'), self.kassir()
        if not z or not x:
            return
        z.refresh_from_db()
        qoldiq = z.jami - tolangan_summa(z)
        if qoldiq <= 0:
            return
        summa = qoldiq if self.r.random() < .5 else max(1, qoldiq * self.r.randint(2, 8) // 10)
        tur = T.AVANS if z.holat == 'vaqtinchalik' else T.QOLDIQ
        self.urin('tolov', lambda: tolov_qabul(salon=self.salon, xodim=x, tur=tur, summa=summa, zakaz=z,
                                               usul=self.r.choice(['naqd', 'naqd', 'karta', 'otkazma'])))

    def otkazma(self):
        t = Tolov.objects.filter(salon=self.salon, tasdiq='kutilmoqda').order_by('id').first()
        if t:
            keldi = self.r.random() < .5
            self.urin('keldi' if keldi else 'kelmadi',
                      lambda: otkazma_tasdiqlash(salon=self.salon, rahbar=self.rahbar, tolov=t, keldi=keldi))

    def bekor(self):
        z, x = self.zakaz('vaqtinchalik', 'bron'), self.kassir()
        if z and x:
            self.urin('bekor', lambda: zakazni_bekor_qilish(salon=self.salon, xodim=x, zakaz=z, sabab='fikri o\'zgardi'))

    def almashtir(self):
        z, x = self.zakaz('vaqtinchalik', 'bron'), self.kassir()
        if z and x:
            eski, yangi = z.pozitsiyalar.first().libos, self.r.choice(self.liboslar)
            self.urin('almashtir', lambda: libosni_almashtirish(salon=self.salon, xodim=x, zakaz=z, eski_libos=eski, yangi_libos=yangi))

    def kochir(self):
        z = self.zakaz('vaqtinchalik', 'bron')
        if z:
            dan = self.kun() + timedelta(days=self.r.randint(0, 9))
            self.urin('kochir', lambda: sanani_kochirish(salon=self.salon, xodim=self.xodimlar[0], zakaz=z, olib_ketish=dan,
                                                         qaytarish=dan + timedelta(days=self.r.randint(0, 3))))

    def ber(self):
        z, x = self.zakaz('bron'), self.kassir()
        if z and x:
            zalog = self.r.choice([{'turi': 'pul', 'summa': 200_000}, {'turi': 'hujjat', 'hujjat_turi': 'pasport', 'hujjat_raqami': 'AA1'}])
            self.urin('ber', lambda: libos_berish(salon=self.salon, xodim=x, zakaz=z, zaloglar=[zalog]))

    def qaytar(self):
        z, x = self.zakaz('berildi'), self.kassir()
        if z and x:
            self.urin('qaytar', lambda: libos_qaytarish(salon=self.salon, xodim=x, zakaz=z, jarima=self.r.choice([0, 0, 50_000, 300_000]),
                                                        jarima_tolandi=self.r.choice([0, 40_000])))

    def xarajat(self):
        x = self.r.choice([self.rahbar, self.kassir() or self.rahbar])
        kassadan = x is not self.rahbar
        y = self.urin('xarajat', lambda: xarajat_kiritish(
            salon=self.salon, xodim=x, modda=self.r.choice(['bino', 'transport', 'reklama']), summa=self.r.randint(2, 30) * 10_000,
            **({'kassadan': True} if kassadan else {})))
        if y and y.holat == 'kutilmoqda' and self.r.random() < .8:
            self.urin('xarajat_qarori', lambda: xarajat_qarori(salon=self.salon, rahbar=self.rahbar, xarajat=y, tasdiqlash=self.r.random() < .7))

    def smena(self):
        s = ochiq_smena(self.salon)
        if not s:
            x = self.r.choice(self.xodimlar)
            oldingi = Smena.objects.filter(salon=self.salon, yopilgan__isnull=False).order_by('-yopilgan').first()
            seyf = (oldingi.seyfda if oldingi else 300_000) + self.r.choice([0, 0, 0, -10_000])
            self.urin('ochish', lambda: smena_ochish(salon=self.salon, xodim=x, boshlangich_qoldiq=max(seyf, 0), izoh='sanaldi'))
        else:
            self.urin('qoshilish', lambda: smenaga_qoshilish(salon=self.salon, xodim=self.r.choice(self.xodimlar)))

    def chiqish(self):
        s, x = ochiq_smena(self.salon), self.kassir()
        if s and x:
            sana = max(0, xodim_qoldigi(s, x) + self.r.choice([0, 0, -5_000]))
            hamkasb = s.ishtirokchilar.filter(chiqqan=None).exclude(xodim=x).select_related('xodim').order_by('id').first()
            kimga = hamkasb.xodim if hamkasb and self.r.random() < .5 else self.rahbar
            self.urin('chiqish', lambda: smena_chiqish(salon=self.salon, xodim=x, sanalgan_summa=sana, kimga=kimga))

    def yopish(self):
        s = ochiq_smena(self.salon)
        if not s:
            return
        faol = list(s.ishtirokchilar.filter(chiqqan=None).select_related('xodim').order_by('id'))
        for i in faol[1:]:
            self.urin('chiqish', lambda i=i: smena_chiqish(salon=self.salon, xodim=i.xodim, kimga=self.rahbar,
                                                           sanalgan_summa=max(0, xodim_qoldigi(s, i.xodim))))
        x = faol[0].xodim
        self.urin('yopish', lambda: smena_yopish(
            salon=self.salon, xodim=x, fakt_qoldiq=max(0, xodim_qoldigi(s, x) + self.r.choice([0, 0, -20_000, 5_000])), izoh='farq',
            terminal=max(0, terminal_tizimda(s) + self.r.choice([0, 0, -7_000]))))

    def qoshimcha(self):
        return []

    def yasha(self):
        self.qur()
        amallar = [(self.yangi, 5), (self.tolov, 7), (self.otkazma, 2), (self.bekor, 1), (self.almashtir, 1), (self.kochir, 1),
                   (self.ber, 3), (self.qaytar, 3), (self.xarajat, 1), (self.smena, 2), (self.chiqish, 1), *self.qoshimcha()]
        for _ in range(KUNLAR):
            self.smena()
            for _ in range(self.r.randint(5, 11)):
                self.r.choices([a for a, _ in amallar], [v for _, v in amallar])[0]()
            for l in Libos.objects.filter(salon=self.salon, holat=Libos.Holat.TOZALASHDA):
                if self.r.random() < .7:
                    tozalash_tugadi(salon=self.salon, libos=l)
            if self.r.random() < .75:  # ba'zan smena bir necha kun yopilmaydi
                self.yopish()
            self.hozir = timezone.make_aware(datetime.combine(self.kun() + timedelta(days=1), time(self.SOAT)))


class KengHayot(SalonHayoti):
    """Oddiy kundan tashqari amallar ham: promokod, aksessuar, mavsumiy ustama, moslash narxi, to'lovni tuzatish, qarz to'lash,
    kassaga pul qo'shish va undan olish, topshiriqni boshqa summaga qabul qilish, yetkazib beruvchidan xarid, libos sotish."""
    KERAK = ('promokod', 'aksessuar', 'moslash', 'tuzatish', 'qarz', 'pul_qoshish', 'inkassatsiya', 'hamkasb', 'qabul', 'xarid', 'yb_tolov')

    def qur(self):
        super().qur()
        from apps.catalog.services import aksessuar_qoshish
        from apps.catalog.yetkazib import saqlash
        from apps.orders.models import MavsumiyNarx
        from apps.orders.promo import promokod_yaratish
        s, r = self.salon, self.rahbar
        with mock.patch('django.utils.timezone.now', lambda: self.hozir):
            soz = sozlama(s)
            soz.primerka = True
            soz.save()
            kat = Kategoriya.objects.create(salon=s, nomi='Fata', turi=Kategoriya.Turi.AKSESSUAR)
            self.yb = saqlash(salon=s, rahbar=r, nomi='Istanbul')
            self.aks = [aksessuar_qoshish(salon=s, xodim=r, nomi=f'Fata {i}', kod=f'F{i}', kategoriya=kat, ijara_narxi=(i + 1) * 30_000,
                                          tannarx=200_000, soni=4) for i in range(2)]
            MavsumiyNarx.objects.create(salon=s, nomi='Shanba', hafta_kunlari=[5, 6], foiz=15)
            self.kodlar = [k for f in (7, 20) for k in promokod_yaratish(salon=s, rahbar=r, kod=f'KOD{f}', qiymat=f, bir_mijozga=5)]

    def qoshimcha(self):
        return [(self.promokod, 1), (self.aksessuar, 1), (self.moslash, 1), (self.tuzatish, 1), (self.qarz, 1), (self.pul, 1),
                (self.qabul, 1), (self.xarid, 1)]

    def promokod(self):
        from apps.orders.promo import promokod_qollash, promokodni_olib_tashlash
        z = self.zakaz('vaqtinchalik')
        kodli = Zakaz.objects.filter(salon=self.salon, holat='vaqtinchalik', promokod__isnull=False).order_by('id').first()
        if not z:
            return
        if kodli and self.r.random() < .4:
            z = kodli
            self.urin('promokod_olish', lambda: promokodni_olib_tashlash(salon=self.salon, xodim=self.xodimlar[0], zakaz=z))
        else:
            self.urin('promokod', lambda: promokod_qollash(salon=self.salon, xodim=self.xodimlar[0], zakaz=z, kod=self.r.choice(self.kodlar).kod))

    def aksessuar(self):
        from apps.orders.changes import zakazdan_aksessuarni_olish, zakazga_aksessuar_qoshish
        z, x = self.zakaz('vaqtinchalik', 'bron'), self.kassir()
        if not z or not x:
            return
        q = z.aksessuarlar.first()
        if q and self.r.random() < .5:
            self.urin('aksessuar_olish', lambda: zakazdan_aksessuarni_olish(salon=self.salon, xodim=x, zakaz=z, qator_id=q.id, sabab='kerak emas'))
        else:
            self.urin('aksessuar', lambda: zakazga_aksessuar_qoshish(salon=self.salon, xodim=x, zakaz=z, aksessuar=self.r.choice(self.aks),
                                                                     soni=self.r.choice([1, 2])))

    def moslash(self):
        from apps.orders.primerka import primerka_belgilash, primerka_ozgartirish
        z = self.zakaz('vaqtinchalik', 'bron')
        if z:
            self.urin('moslash', lambda: primerka_ozgartirish(
                salon=self.salon, xodim=self.xodimlar[0], moslash_narxi=self.r.choice([25_000, 60_000]), natija='tikildi',
                primerka=primerka_belgilash(salon=self.salon, xodim=self.xodimlar[0], zakaz=z, vaqt=self.hozir + timedelta(hours=2))))

    def tuzatish(self):
        from apps.cash.services import tolov_tuzatish
        t = Tolov.objects.filter(salon=self.salon, tur__in=['avans', 'qoldiq'], smena__yopilgan__isnull=True).order_by('-id').first()
        if t:
            self.urin('tuzatish', lambda: tolov_tuzatish(salon=self.salon, rahbar=self.rahbar, tolov=t, sabab='xato yozilgan',
                                                         usul=self.r.choice(['naqd', 'karta', 'otkazma']),
                                                         summa=max(1, t.summa * self.r.choice([5, 8, 10, 12]) // 10)))

    def qarz(self):
        from apps.orders.rental import qarzni_tolash
        z = Zakaz.objects.filter(salon=self.salon, holat='qaytarildi', qaytarish_akti__qarz__gt=0).order_by('id').first()
        x = self.kassir()
        if z and x:
            self.urin('qarz', lambda: qarzni_tolash(salon=self.salon, xodim=x, zakaz=z, summa=self.r.choice([10_000, 1_000_000]),
                                                    usul=self.r.choice(['naqd', 'karta', 'otkazma'])))

    def pul(self):
        from apps.cash.services import hamkasbga_berish, inkassatsiya, pul_qoshish
        x = self.kassir()
        if x and self.r.random() < .3:
            self.urin('hamkasb', lambda: hamkasbga_berish(salon=self.salon, xodim=x, summa=40_000,
                                                          kimga=self.r.choice([k for k in self.xodimlar if k.id != x.id])))
        elif x and self.r.random() < .5:
            self.urin('pul_qoshish', lambda: pul_qoshish(salon=self.salon, xodim=x, summa=50_000, izoh='qaytim uchun'))
        elif x:
            self.urin('inkassatsiya', lambda: inkassatsiya(salon=self.salon, xodim=x, rahbar=self.rahbar, summa=70_000))

    def qabul(self):
        from apps.cash.models import KassaTopshirish
        from apps.cash.services import topshiriqni_qabul
        t = KassaTopshirish.objects.filter(salon=self.salon, holat='kutilmoqda').order_by('id').first()
        if t:
            self.urin('qabul', lambda: topshiriqni_qabul(salon=self.salon, xodim=t.kimga, topshirish=t,
                                                         summa=max(0, t.summa - self.r.choice([0, 0, 3_000]))))

    def xarid(self):
        from apps.catalog.services import libosni_ozgartirish, liboslarni_ommaviy_qoshish
        from apps.catalog.yetkazib import tolov_qilish
        n, i = self.r.random(), self.bajarildi.get('xarid', 0)
        if n < .4 and i < 5:
            q = self.urin('xarid', lambda: liboslarni_ommaviy_qoshish(
                salon=self.salon, xodim=self.rahbar, kategoriya=Kategoriya.objects.filter(salon=self.salon, turi='libos').first(), prefiks=f'X{i}-',
                dan=1, gacha=3, ijara_narxi=350_000, jami_tannarx=self.r.choice([4_000_001, 5_500_000]), toplam_nomi=f'Xarid {i}',
                yetkazib_beruvchi=self.r.choice([self.yb, None]), filial=self.filiallar[i % 2]))
            if q:
                self.liboslar += Libos.objects.filter(salon=self.salon, toplam_id=q['toplam']).order_by('id')
        elif n < .7:
            self.urin('yb_tolov', lambda: tolov_qilish(salon=self.salon, rahbar=self.rahbar, yb=self.yb, summa=500_000))
        elif self.bajarildi.get('sotish', 0) < 3:
            l = self.r.choice(self.liboslar)
            self.urin('sotish', lambda: libosni_ozgartirish(salon=self.salon, rahbar=self.rahbar, libos=l, holat='sotildi', sotilgan_narx=900_000))


class TungiHayot(KengHayot):
    """Ish 01:00 da boshlanadi: Toshkentda bugun, UTC da hali kecha. Kunni UTC dan oladigan joy bo'lsa, raqam mos kelmaydi."""
    SOAT = 1


class KattaRoyxatTests(TestCase):
    """(326) Sahifa jamini ro'yxatdan hisoblaydi — ro'yxat kesilsa, jami ham kam chiqadi. Tasodifiy salon kichik bo'lgani uchun
    buni sezmasdi: bu yerda har ro'yxat eski chegarasidan katta."""

    def test_jami_kesilmaydi(self):
        from apps.catalog.models import Aksessuar, AksessuarDona
        from apps.finance.models import Xarajat
        from apps.orders.models import Mijoz, Salonchi
        h = SalonHayoti(1)
        with mock.patch('django.utils.timezone.now', h.vaqt):
            h.qur()
            s, bugun = h.salon, timezone.localdate()
            mijoz, salonchi = Mijoz.objects.create(salon=s, telefon='+998900000001'), Salonchi.objects.create(salon=s, ism='Zilola')
            Zakaz.objects.bulk_create([Zakaz(salon=s, raqam=5000 + i, mijoz=mijoz, sotuvchi=h.rahbar, salonchi=salonchi, olib_ketish=bugun,
                                             qaytarish=bugun, asosiy_narx=100_000, jami=100_000, holat='bron') for i in range(45)])
            Xarajat.objects.bulk_create([Xarajat(salon=s, sana=bugun, modda='boshqa', summa=1_000, holat='tasdiqlandi', kiritgan=h.rahbar)
                                         for _ in range(230)])
            smena = Smena.objects.create(salon=s, sana=bugun, ochgan=h.rahbar)
            Tolov.objects.bulk_create([Tolov(salon=s, smena=smena, tur='kiritish', summa=1_000, xodim=h.rahbar) for _ in range(80)])
            a = Aksessuar.objects.create(salon=s, nomi='Toj', kod='T', ijara_narxi=1_000, holat='faol',
                                         kategoriya=Kategoriya.objects.create(salon=s, nomi='Toj', turi='aksessuar'))
            for i, holat in enumerate(('bosh', 'yoqolgan', 'arxiv')):
                AksessuarDona.objects.create(salon=s, aksessuar=a, yorliq=f'T-{i}', holat=holat)
            api = Solishtir(h).api
            self.assertEqual(sum(z['jami'] for z in api(f'/api/mijozlar/{mijoz.id}/')['tarix']), 4_500_000)
            self.assertEqual(len(api(f'/api/salonchilar/{salonchi.id}/')['zakazlar']), 45)
            for yol in (f'?oy={bugun:%Y-%m}', '?holat=tasdiqlandi', ''):
                self.assertEqual(sum(x['summa'] for x in api(f'/api/xarajatlar/{yol}')), 230_000, yol)
            from apps.cash.services import smena_harakatlari
            self.assertEqual(len(smena_harakatlari(smena)), 80)
            x = next(x for x in api('/api/aksessuarlar/') if x['id'] == a.id)
            self.assertEqual((x['donalar_soni'], len(x['dona_holatlari'])), (2, 2))


class TasodifiyHayotTests(TestCase):
    # boshqa urug'lar bilan sinash: MOSLIK_URUG=1,2,3 manage.py test apps.finance.test_moslik
    URUGLAR = tuple(int(u) for u in os.environ.get('MOSLIK_URUG', '7,23').split(','))

    def test_moslik(self):
        bajarildi = Counter()
        for tur, urug in [(t, u) for u in self.URUGLAR for t in (SalonHayoti, KengHayot, TungiHayot)]:
            with self.subTest(tur=tur.__name__, urug=urug), transaction.atomic():
                h = tur(urug)
                with mock.patch('django.utils.timezone.now', h.vaqt):
                    h.yasha()
                h.hozir -= timedelta(days=1)  # oxirgi ish kuni kechqurun
                with mock.patch('django.utils.timezone.now', lambda: h.hozir):
                    bajarildi.update(h.bajarildi)
                    if os.environ.get('MOSLIK_KORSAT'):
                        print(tur.__name__, urug, sorted(h.bajarildi.items()), h.sabablar.get('inkassatsiya'))
                    xatolar = Solishtir(h).hammasi()
                self.assertEqual(xatolar, [], '\n' + '\n'.join(xatolar))
                transaction.set_rollback(True)
        # qamrov hamma urug' bo'yicha: bitta salonda kam uchraydigan amal tushmay qolishi mumkin
        if len(self.URUGLAR) < 2:
            return
        for nom in ('tolov', 'kelmadi', 'bekor', 'almashtir', 'ber', 'qaytar', 'yopish', 'chiqish', 'xarajat', *KengHayot.KERAK):
            self.assertGreater(bajarildi[nom], 0, f'ssenariyda kam: {nom} {bajarildi}')


class Solishtir:
    def __init__(self, h):
        self.h, self.salon, self.xato, self.sanoq = h, h.salon, [], {}
        self.bugun = timezone.localdate()
        self.k = APIClient()
        self.k.credentials(HTTP_AUTHORIZATION=f'Bearer {make_staff_token(h.rahbar)}')

    def teng(self, nom, izoh, **q):
        if len(set(q.values())) > 1:
            self.sanoq[nom] = self.sanoq.get(nom, 0) + 1
            if self.sanoq[nom] <= 2:
                self.xato.append(f'{nom} [{izoh}]: ' + ', '.join(f'{k}={v}' for k, v in q.items()))

    def api(self, yol):
        r = self.k.get(yol)
        assert r.status_code == 200, (yol, r.status_code, r.content[:300])
        return r.json()

    def hammasi(self):
        davrlar = [(date(2026, 11, 1), date(2026, 11, 30)), (date(2026, 10, 18), date(2026, 10, 31)),
                   (self.bugun - timedelta(days=29), self.bugun), (self.bugun, self.bugun)]
        for dan, gacha in davrlar:
            self.davr(dan, gacha)
        self.bolinish(date(2026, 10, 18), self.bugun)
        self.holat()
        self.boshqa_ekranlar()
        self.xarid_va_promokod()
        self.panel()
        self.xabarlar()
        self.qolgan_ekranlar()
        return self.xato

    def davr(self, dan, gacha):
        from apps.orders import views_panel as vp
        s, izoh = self.salon, f'{dan}..{gacha}'
        H = {k: statistika.HISOBOTLAR[k](s, dan, gacha) for k in statistika.HISOBOTLAR}
        f = reports.foyda(s, dan, gacha)
        for fl in (None, *self.h.filiallar):
            fid = fl.id if fl else None
            ff = reports.foyda(s, dan, gacha, fid)
            kunlar = vp._kunlik_tushum(s, dan, gacha, fid)
            self.teng('tushum: foyda va kunlik grafik', f'{izoh} {fl}', foyda=ff['tushum'] + ff['jarimalar'], grafik=sum(kunlar))
            self.teng('sof foyda: foyda va kunlik grafik', f'{izoh} {fl}', foyda=ff['sof_foyda'],
                      grafik=sum(vp._kunlik_foyda(s, dan, gacha, fid, kunlar)))
            self.teng('yangi zakazlar', f'{izoh} {fl}', foyda=ff['zakazlar_soni'], grafik=sum(vp._kunlik_zakazlar(s, dan, gacha, fid)),
                      sotuvchilar=statistika.sotuvchilar(s, dan, gacha, filial=fid)['jami'][1])
        self.teng('yangi zakazlar: nazorat', izoh, foyda=f['zakazlar_soni'], nazorat=H['nazorat']['jami'][4])
        # zakazlar summasi: bitta davr — sotuvchi va manba bo'yicha bir xil
        self.teng('zakazlar summasi', izoh, sotuvchi=H['sotuvchi']['jami'][3], manba=H['manba']['jami'][2])
        self.teng("ijara narxi bo'yicha", izoh, libos=H['libos']['jami'][3], kategoriya=H['kategoriya']['jami'][2])
        self.teng("to'langan zakazlar soni", izoh, sotuvchi=H['sotuvchi']['jami'][2], kategoriya=H['kategoriya']['jami'][1])
        self.teng('berilgan liboslar', izoh, libos=H['libos']['jami'][2],
                  pozitsiya=sum(z.pozitsiyalar.count() for z in reports.tushum_zakazlari(s, dan, gacha, {})))
        # pul oqimi va kunlik kassa
        # «kelmadi»: Pul oqimi va foydada belgilangan kuni ayiriladi, smena qatorida — to'lovning o'zi ko'rinmaydi
        kelmadi = Tolov.objects.filter(salon=s, tasdiq='kelmadi')
        siljish = (sum(t.summa for t in kelmadi.filter(vaqt__date__range=(dan, gacha)))
                   - sum(t.summa for t in kelmadi.filter(tasdiq_vaqti__date__range=(dan, gacha))))
        self.teng('kirgan pul', izoh, oqim=H['pul-oqimi']['jami'][1], foyda=f['kirim'] + f['jarimalar'] - f['kelmadi'],
                  kassa=H['kassa']['jami'][4] + H['kassa']['jami'][5] + siljish)
        self.teng('zakazlardan kirgan pul', izoh, nazorat=H['nazorat']['jami'][5], foyda=f['tushum'])
        self.teng('qaytarilgan pul', izoh, foyda=f['qaytarilgan'], oqim=H['pul-oqimi']['jami'][5], kassa=H['kassa']['jami'][6],
                  nazorat=H['nazorat']['jami'][7])
        self.teng('xarajatlar', izoh, foyda=f['xarajatlar'], hisobot=H['xarajat']['jami'][1])
        self.teng("bekor: ushlab qolingan", izoh, hisobot=H['bekor']['jami'][5],
                  tolov=sum(tolangan_summa(z) for z in Zakaz.objects.filter(salon=s, holat='bekor', bekor_vaqti__date__range=(dan, gacha))))
        rad = -sum(v for _, v in __import__('apps.finance.services', fromlist=['x']).rad_xarajatlar(s, dan, gacha).values())
        self.teng('kassa farqi', izoh, kassa=H['kassa']['jami'][2], nazorat=H['nazorat']['jami'][2] - rad)
        self.teng('seyf farqi', izoh, kassa=H['kassa']['jami'][10], nazorat=H['nazorat']['jami'][9])
        # qator ochilganda chiqadigan ro'yxat — qatorning o'zi
        ustun = {'libos': 3, 'kategoriya': 2, 'sotuvchi': 3, 'salonchi': 3, 'manba': 2, 'xarid': 5}
        for nom, u in ustun.items():
            for kalit, q in zip(H[nom]['kalitlar'], H[nom]['qatorlar']):
                t = statistika.tafsilot(s, nom, str(kalit), dan, gacha)
                self.teng(f'tafsilot {nom}', f'{izoh} {q[0]}', qator=q[u], tafsilot=t['jami'])
        for nom, r in H.items():
            if not r.get('jami'):
                continue
            for i, u in enumerate(r['ustunlar']):
                if u['tur'] in ('son', 'pul') and isinstance(r['jami'][i], (int, float)) and nom not in ('zalog',) \
                        and not (nom == 'kategoriya' and i == 1) and not (nom == 'salonchi' and i == 2) and not (nom == 'manba' and i == 1):
                    self.teng(f'jami = qatorlar {nom}', f"{izoh} {u['nom']}", jami=r['jami'][i], qatorlar=sum(q[i] or 0 for q in r['qatorlar']))

    def bolinish(self, a, b):
        """Ikki yarim davr yig'indisi = butun davr: bitta voqea ikki davrga tushmasin va hech qaysisidan tushib qolmasin."""
        ustunlar = {'pul-oqimi': range(1, 9), 'kassa': [2, 3, 4, 5, 6, 7, 10], 'nazorat': [2, 4, 5, 6, 7, 8, 9], 'sotuvchi': [1, 3],
                    'xarajat': [1, 2], 'bekor': [4, 5], 'kechikish': [4, 5, 6, 7], 'chegirma': [5], 'libos': [3], 'kategoriya': [2]}
        for m in (date(2026, 10, 31), date(2026, 11, 13), date(2026, 11, 30), date(2026, 12, 10)):
            for nom, us in ustunlar.items():
                fn = statistika.HISOBOTLAR[nom]
                j, j1, j2 = (fn(self.salon, *d)['jami'] for d in ((a, b), (a, m), (m + timedelta(days=1), b)))
                for i in us:
                    self.teng(f'bo\'linish {nom}', f'{m} ustun {i}', butun=j[i] or 0, ikki_yarim=(j1[i] or 0) + (j2[i] or 0))
            # «To'langan zakazlar»/«Ijaralar» soni: birinchi davrda to'lanib, ikkinchisida bekor bo'lganlar birinchisida qoladi
            # (sonda storno yo'q, summada bor) — ayirma AYNAN shunchaga teng, ortig'i ikki marta sanalgani bo'ladi
            kech = reports.storno_zakazlari(self.salon, m + timedelta(days=1), b, {}).filter(tolangan_sana__range=(a, m))
            for nom, n in (('sotuvchi', kech.count()), ('libos', ZakazPozitsiya.objects.filter(zakaz__in=kech).count())):
                fn = statistika.HISOBOTLAR[nom]
                j, j1, j2 = (fn(self.salon, *d)['jami'][2] for d in ((a, b), (a, m), (m + timedelta(days=1), b)))
                self.teng(f"bo'linish {nom} soni", f'{m}', butun_va_keyin_bekor=j + n, ikki_yarim=j1 + j2)
            f, f1, f2 = (reports.foyda(self.salon, *d) for d in ((a, b), (a, m), (m + timedelta(days=1), b)))
            for k in ('tushum', 'jarimalar', 'xarajatlar', 'sof_foyda', 'zakazlar_soni'):
                self.teng("bo'linish foyda", f'{m} {k}', butun=f[k], ikki_yarim=f1[k] + f2[k])

    def holat(self):
        """Hozirgi holat raqamlari: qarz, qoldiq, chegirma."""
        d, q, m = self.api('/api/dashbord/?davr=yil'), self.api('/api/hisobotlar/qarzdorlar/'), self.api('/api/mijozlar/sonlar/')
        self.teng('qarz jami', 'hozir', dashboard=d['qarz']['jami'], qarzdorlar=q['qarz_jami'], mijozlar=m['qarz_jami'])
        self.teng('qarzdor mijozlar', 'hozir', qarzdorlar=q['soni'], dashboard=d['qarz']['soni'],
                  mijozlar=m['qarzdor'], royxat=self.api('/api/mijozlar/?tur=qarzdor&sahifa=1')['jami'])
        self.teng('bugungi tushum', 'hozir', dashboard=d['bugun']['tushum_jami'] - d['bugun']['qaytarilgan'],
                  foyda=(lambda f: f['tushum'] + f['jarimalar'])(reports.foyda(self.salon, self.bugun, self.bugun)))
        self.teng("xodimlar kassasi", 'yil', kartada=sum(x['summa'] for x in d['xodimlar_kassasi']),
                  oqim=statistika.pul_oqimi(self.salon, date(2026, 1, 1), self.bugun)['jami'][1])
        for z in Zakaz.objects.filter(salon=self.salon).exclude(holat='bekor'):
            s = sum(x.tasdiqlangan_summa or 0 for x in z.chegirma_sorovlari.filter(holat__in=['tayyor', 'tasdiqlandi']))
            self.teng('chegirma: zakaz va hisobot', f'#{z.raqam}', zakaz=z.chegirma - z.promokod_chegirma, hisobot=s)
        c = statistika.chegirmalar(self.salon, date(2026, 10, 1), self.bugun)
        self.teng('chegirmalar jami', 'hozir', jami=c['jami'][5],
                  zakazlar=sum(z.chegirma - z.promokod_chegirma for z in Zakaz.objects.filter(salon=self.salon)))

    def boshqa_ekranlar(self):
        """Sahifalararo: bitta nomli raqam zakaz, mijoz, libos, salonchi kartasida ham, ro'yxat va hisobotda ham bir xil."""
        s, hammasi = self.salon, '?dan=2026-01-01&gacha=' + str(self.bugun)
        self.api('/api/zakazlar/royxat/')  # muddati o'tgan avanssiz bronlar bekor bo'ladi (jonli tizimda — cron)
        d, p30, b = self.api('/api/dashbord/'), self.api('/api/dashbord/panel/?kun=30'), self.api('/api/bosh-ekran/')
        sonlar, ms = self.api('/api/zakazlar/sonlar/'), self.api('/api/mijozlar/sonlar/')
        # zakazlar: ro'yxat, karta, sonlar
        royxat = {z['id']: z for z in self.api('/api/zakazlar/royxat/?sahifa=1&limit=200')['natija']}
        self.teng('zakazlar soni', 'hozir', royxat=len(royxat), sonlar=sonlar[''])
        mijozda = {}
        for z in royxat.values():
            k = self.api(f"/api/zakazlar/{z['id']}/")
            for m in ('jami', 'tolangan', 'qoldiq', 'holat'):
                self.teng(f'zakaz karta va royxat: {m}', f"#{z['raqam']}", karta=k[m], royxat=z[m])
            kirgan = sum(t['summa'] * (-1 if t['tur'] == 'vozvrat' else 1) for t in k['tolovlar']
                         if t['tur'] in ('avans', 'qoldiq', 'vozvrat') and t.get('tasdiq') != 'kelmadi')
            self.teng("zakaz: to'lovlar ro'yxati", f"#{z['raqam']}", karta=k['tolangan'], royxat=kirgan)
            self.teng('zakaz narxi', f"#{z['raqam']}", jami=k['jami'],
                      qismlar=k['asosiy_narx'] + k['ustama'] - k['chegirma'])
            if z['holat'] != 'bekor':
                q = mijozda.setdefault(k['mijoz_id'], [0, 0, 0])
                q[0], q[1], q[2] = q[0] + 1, q[1] + z['jami'], q[2] + z['qoldiq']
        for m in self.api('/api/mijozlar/?sahifa=1&limit=200')['natija']:
            n, jami, qoldiq = mijozda.get(m['id'], (0, 0, 0))
            self.teng("mijoz: zakazlar soni", m['telefon'], royxat=m['zakazlar_soni'], zakazlar=n)
            self.teng('mijoz: jami ijara', m['telefon'], royxat=m['jami_summa'], zakazlar=jami)
            self.teng('mijoz: qoldiq', m['telefon'], royxat=m['qoldiq'], zakazlar=qoldiq,
                      karta=sum(z['qoldiq'] for z in self.api(f"/api/mijozlar/{m['id']}/")['tarix']))
        self.teng('yangi mijozlar (30 kun)', 'hozir', mijozlar=ms['yangi'], dashboard=p30['mijozlar']['yangi'],
                  royxat=self.api('/api/mijozlar/?tur=yangi&sahifa=1')['jami'])
        self.teng('mijozlar jami', 'hozir', mijozlar=ms['jami'], dashboard=p30['mijozlar']['jami'])
        self.teng('mijozda va kechikkan', 'hozir', panel=p30['bosqich']['mijozda'] + p30['bosqich']['kechikkan'], sonlar=sonlar.get('berildi', 0))
        self.teng('kechikkan', 'hozir', panel=p30['bosqich']['kechikkan'], sonlar=sonlar['kechikkan'], dashboard=d['bugun']['kechikkan'],
                  bosh_ekran=len(b['kechikkan']))
        self.teng('bugun olib ketiladi', 'hozir', sonlar=sonlar['bugun_olib'], dashboard=d['bugun']['olib_ketiladi'], bosh_ekran=len(b['olib_ketiladi']))
        self.teng('bugun qaytariladi', 'hozir', sonlar=sonlar['bugun_qaytar'], dashboard=d['bugun']['qaytariladi'], bosh_ekran=len(b['qaytariladi']))
        for k in ('jami', 'bosh', 'mijozda', 'tozalashda', 'tamirda'):
            self.teng(f'liboslar holati: {k}', 'hozir', panel=p30['liboslar'][k], bosh_ekran=b['liboslar'][k])
        # libos: pasport = hisobot
        h = statistika.HISOBOTLAR['libos'](s, date(2026, 1, 1), self.bugun)
        for kalit, q in zip(h['kalitlar'], h['qatorlar']):
            x = self.api(f'/api/liboslar/{kalit}/pasport/')['samaradorlik']
            self.teng('libos: ijara jami', q[0], pasport=x['ijara_jami'], hisobot=q[3])
            self.teng('libos: berilgan', q[0], pasport=x['berilgan'], hisobot=q[2])
            if q[4]:  # sotilgan libosda tannarx va qoplash ko'rsatilmaydi
                self.teng('libos: qoplash', q[0], pasport=x['qoplash_foiz'], hisobot=q[5])
            self.teng('libos: oxirgi berilgan', q[0], pasport=str(x['oxirgi_berilgan']), hisobot=str(q[6]))
        # salonchi: ro'yxat = karta = hisobot
        sh = self.api(f'/api/hisobotlar/h/salonchi/{hammasi}')
        for x in self.api('/api/salonchilar/'):
            k = self.api(f"/api/salonchilar/{x['id']}/")
            self.teng('salonchi: tushum', x['ism'], royxat=x['tushum'], karta=k['tushum'], hisobot=sh['qatorlar'][sh['kalitlar'].index(x['id'])][3])
            self.teng('salonchi: mijozlar', x['ism'], royxat=x['mijozlar_soni'], karta=k['mijozlar_soni'])
        # foyda: oylik jadval = Foyda sahifasi, qator bosilganda chiqadigan ro'yxat = qatorning o'zi
        oylar = {o['oy']: o for o in self.api(f'/api/hisobotlar/oylik/?oy={self.bugun:%Y-%m}')}
        for oy in ('2026-10', '2026-11', '2026-12'):
            f = self.api(f'/api/hisobotlar/pnl/?oy={oy}')
            self.teng('oylik jadval: sof foyda', oy, jadval=oylar[oy]['sof_foyda'], foyda=f['sof_foyda'],
                      ayirma=oylar[oy]['kirdi'] - oylar[oy]['chiqdi'])
            self.teng('oylik jadval: tushum', oy, jadval=oylar[oy]['tushum'], foyda=f['tushum'])
            self.teng('foyda: moddalar yigindisi', oy, moddalar=sum(m['summa'] for m in f['xarajat_moddalari']), xarajatlar=f['xarajatlar'],
                      royxat=sum(x['summa'] for x in self.api(f'/api/xarajatlar/?oy={oy}') if x['holat'] == 'tasdiqlandi'))
            self.teng('bonus', oy, foyda=f['sotuvchi_bonusi'], sahifa=self.api(f'/api/hisobotlar/bonus/?oy={oy}')['jami'])
            for qator, v in (('kirim', f['kirim']), ('qaytarilgan', f['qaytarilgan']), ('kelmadi', f['kelmadi']), ('jarima', f['jarimalar']),
                             ('xarajat', f['xarajatlar']), ('bonus', f['sotuvchi_bonusi'])):
                t = self.api(f'/api/hisobotlar/pnl/tafsilot/?oy={oy}&qator={qator}')
                self.teng(f'foyda tafsiloti: {qator}', oy, qator=v, tafsilot=t['jami'])
        ku = self.api('/api/hisobotlar/kutilayotgan/')
        self.teng('kutilayotgan', 'hozir', dashboard=d['shu_oy']['qolgan_summa'], sahifa=ku['qolgan_summa'])
        # smenalar: sotuvchilar kirimi = usullar bo'yicha kirim (garovsiz); smena farqlari = kassa hisoboti
        from apps.cash.services import kassa_hisobot
        for sm in Smena.objects.filter(salon=s):
            pul = sum(t.summa for t in sm.tolovlar.exclude(tasdiq='kelmadi') if t.tur in ('avans', 'qoldiq', 'jarima'))
            self.teng('smena: sotuvchilar kirimi', f'{sm.id}', sotuvchilar=sum(kassa_hisobot(sm)['sotuvchilar'].values()), tolovlar=pul)
        k = self.api('/api/kassa/smena/')
        if k['ochiq']:
            self.teng('smenadagi kirim', 'hozir', usullar=sum(k['usullar'].values()), sotuvchilar=sum(k['hisobot']['sotuvchilar'].values()))
        if k['ochiq']:  # yopiq smenada kassa garovlarni ko'rsatmaydi
            self.teng('garovlar', 'hozir', kassa=len(self.api('/api/kassa/zaloglar/')['zaloglar']), dashboard=d['ogohlantirishlar']['saqlanayotgan_zaloglar'])

    def xarid_va_promokod(self):
        from apps.catalog.models import LibosToplami, YetkazibBeruvchi
        s = self.salon
        tp = self.api('/api/xaridlar/')
        tp = tp if isinstance(tp, list) else tp.get('xaridlar') or tp.get('natija') or []
        h = statistika.HISOBOTLAR['libos'](s, date(2026, 1, 1), self.bugun)
        libosda = {k: q[3] for k, q in zip(h['kalitlar'], h['qatorlar'])}
        self.teng('xaridlar soni', 'hozir', sahifa=len(tp), bazada=LibosToplami.objects.filter(salon=s).count())
        for x in tp:
            k = self.api(f"/api/xaridlar/{x['id']}/")
            self.teng('xarid: ijara', x['nomi'], royxat=x['ijara'], karta=k['ijara'], liboslar=sum(l['tushum'] for l in k['liboslar']),
                      pozitsiya=sum(p.narx for p in ZakazPozitsiya.objects.filter(libos__toplam_id=x['id'], zakaz__tolangan_sana__isnull=False)
                                    .exclude(zakaz__holat='bekor')))
            self.teng('xarid: summa', x['nomi'], xarid=x['xarid'], tannarxlar=sum(l['tannarx'] or 0 for l in k['liboslar']))
            for l in k['liboslar']:
                if l['id'] in libosda:
                    self.teng('xariddagi libos', l['artikul'], xarid=l['tushum'], hisobot=libosda[l['id']])
        ybs = self.api('/api/yetkazib-beruvchilar/')
        ybs = ybs if isinstance(ybs, list) else ybs.get('royxat') or ybs.get('natija') or ybs.get('yetkazib_beruvchilar') or []
        self.teng('yetkazib beruvchilar', 'hozir', sahifa=len(ybs), bazada=YetkazibBeruvchi.objects.filter(salon=s).count())
        for y in ybs:
            k = self.api(f"/api/yetkazib-beruvchilar/{y['id']}/")
            self.teng('yetkazib: xarid', y['nomi'], royxat=y['xarid'], karta=k['xarid'],
                      qatorlar=sum(l['tannarx'] or 0 for l in k['liboslar']) + sum(p['jami'] for p in k['aksessuarlar']))
            self.teng('yetkazib: qarz', y['nomi'], royxat=y['qarz'], ayirma=y['xarid'] - y['tolangan'], karta=k['qarz'])
        self.teng('yetkazib qarzi', 'hozir', foyda=self.api(f'/api/hisobotlar/pnl/?oy={self.bugun:%Y-%m}')['yetkazib_qarz'],
                  sahifa=sum(max(0, y['qarz']) for y in ybs))
        pr = self.api('/api/promokodlar/')
        self.teng('promokodlar soni', 'hozir', sahifa=len(pr), baza=Promokod.objects.filter(salon=s).count())
        for p in pr:
            zz = Zakaz.objects.filter(salon=s, promokod_id=p['id']).exclude(holat='bekor')
            self.teng('promokod: chegirma', p['kod'], statistika=p['chegirma_jami'], zakazlar=sum(z.promokod_chegirma for z in zz))
            self.teng('promokod: ishlatilgan', p['kod'], statistika=p['ishlatilgan'], zakazlar=zz.count(), mijozlar=p['yangi_mijozlar'] + p['qaytgan_mijozlar'])
            self.teng('promokod: tushum', p['kod'], statistika=p['tushum'], zakazlar=sum(
                z.jami - sum(f.summa for f in z.tushum_farqlari.filter(sana=None)) for z in zz if z.tolangan_sana))  # to'lanmagan farqsiz

    def panel(self):
        from apps.orders.models import QaytarishAkti
        for kun in (7, 30, 90):
            p = self.api(f'/api/dashbord/panel/?kun={kun}')
            dan = self.bugun - timedelta(days=kun - 1)
            self.teng('panel: qaytdi', f'{kun}', panel=p['bosqich']['qaytdi'],
                      akt=QaytarishAkti.objects.filter(salon=self.salon, sana__range=(dan, self.bugun)).count())
            self.teng('panel: filiallar = jami', f'{kun}', jami=p['tushum']['jami'], filiallar=sum(x['tushum'] for x in p['filiallar']))
            self.teng('panel: mijozlar', f'{kun}', yangi=p['mijozlar']['yangi'], kunlar=sum(p['mijozlar']['kunlar']))
            self.teng('panel: faol mijozlar', f'{kun}', faol=p['mijozlar']['faol'], kunlar=sum(p['mijozlar']['faol_kunlar']))

    def qolgan_ekranlar(self):
        """(326) Raqam ko'rsatadigan, lekin avval hech narsa bilan solishtirilmagan ekranlar."""
        from apps.cash.models import KassaTopshirish
        from apps.cash.services import kassa_hisobot
        from apps.cash.tekshiruv import smena_json
        s = self.salon
        # kassadagi naqd = xodimlar qo'lidagi naqd + yo'ldagi (hali qabul qilinmagan) pul; yopilgan smenada — yopishdagi hisob
        smenalar = list(Smena.objects.filter(salon=s).select_related('ochgan', 'filial').prefetch_related('ishtirokchilar__xodim'))
        for sm in smenalar:
            kassa = kassa_hisobot(sm)['hisobdagi_qoldiq']
            if sm.yopilgan:
                berilgan = sum(t.summa for t in sm.topshiriqlar.filter(smena_yopishda=True))
                yolda = sum(t.summa for t in sm.topshiriqlar.filter(holat='kutilmoqda', rahbarga=False))
                self.teng('yopilgan smena: kassadagi naqd', f'{sm.id}', kassa=kassa + berilgan, yopishda=sm.hisobdagi_qoldiq + yolda)
            else:
                xodimlar = {i.xodim_id: i.xodim for i in sm.ishtirokchilar.all()}
                yolda = sum(t.summa for t in KassaTopshirish.objects.filter(smena=sm, holat='kutilmoqda', rahbarga=False))
                self.teng('ochiq smena: kassadagi naqd', f'{sm.id}', kassa=kassa,
                          xodimlar=sum(xodim_qoldigi(sm, x) for x in xodimlar.values()) + yolda)
        # smenalar tarixi = Kunlik kassa hisoboti
        farq = {sm.id: smena_json(sm)['jami_farq'] or 0 for sm in smenalar}  # o'zi yopilgan smena — «sanalmagan» (None)
        self.teng('smenalar tarixi: farq', 'hammasi', tarix=sum(farq.values()),
                  hisobot=statistika.kassa(s, date(2026, 1, 1), self.bugun)['jami'][2])
        korindi = {x['id'] for x in self.api('/api/kassa/smenalar/?farqli=1')}
        kerak = sorted((i for i, f in farq.items() if f), reverse=True)[:5]
        self.teng('smenalar tarixi: farqlilar', 'oxirgi 5', yoq=len([i for i in kerak if i not in korindi]), kutilgan=0)
        # bank: usul jami = ostidagi to'lovlar yig'indisi («kelmadi» kirmaydi)
        for oy in ('2026-10', '2026-11', '2026-12'):
            yil, o = map(int, oy.split('-'))
            for b in __import__('apps.finance.services', fromlist=['x']).bank_holati(s, yil, o):
                self.teng('bank', f"{oy} {b['usul']}", tizimda=b['tizimda'],
                          royxat=sum(t['summa'] for t in b['tolovlar'] if t.get('tasdiq') != 'kelmadi' and t.get('holat') != 'kelmadi'))
        # aksessuarlar: son = kataklar
        for a in self.api('/api/aksessuarlar/'):
            self.teng('aksessuar donalari', a['nomi'], son=a['donalar_soni'], kataklar=len(a['dona_holatlari']))
        # bandlik: kalendar = hisobot (tozalash kuni bilan)
        oxiri = self.bugun + timedelta(days=29)
        kunlar = [str(self.bugun + timedelta(days=i)) for i in range(30)]
        band = sum(any(b['dan'] <= k <= max(b['gacha'], b['band_gacha']) for b in l['bronlar'])
                   for l in self.api(f'/api/bronlar/kalendar/?dan={self.bugun}&gacha={oxiri}') for k in kunlar)
        self.teng('bandlik', '30 kun', kalendar=band, hisobot=statistika.bandlik(s, self.bugun, oxiri)['jami'][1])
        # bosh ekran: 7 kunlik ish = bugungi sonlar; qo'ng'iroqcha = qarzdorlar
        be, sonlar = self.api('/api/bosh-ekran/'), self.api('/api/zakazlar/sonlar/')
        self.teng('7 kunlik ish: bugun olib ketiladi', 'hozir', grafik=be['hafta'][0]['olib'], sonlar=sonlar['bugun_olib'])
        self.teng('7 kunlik ish: bugun qaytariladi', 'hozir', grafik=be['hafta'][0]['qaytar'], sonlar=sonlar['bugun_qaytar'])
        x = {x['tur']: x['soni'] for x in self.api('/api/bildirishnomalar/')['xabarlar']}
        self.teng("qo'ng'iroqcha: qarzdorlar", 'hozir', xabar=x.get('qarzdor', 0), sahifa=self.api('/api/hisobotlar/qarzdorlar/')['soni'])
        self.teng("qo'ng'iroqcha: kechikkan", 'hozir', xabar=x.get('kechikkan', 0), sonlar=sonlar['kechikkan'])

    def xabarlar(self):
        """Telegram: yetti kunlik hisobot = haftalik xulosa = Dashboard."""
        from apps.notify.haftalik import hafta_chegarasi, haftalik_matn
        from apps.notify.management.commands.kunlik_hisobot import kunlik_raqamlar
        from apps.notify.services import som
        for orqaga in (0, 7, 14, 21):
            bugun = self.bugun - timedelta(days=orqaga)
            dan, gacha = hafta_chegarasi(bugun)
            kunlar = [kunlik_raqamlar(self.salon, dan + timedelta(days=i)) for i in range(7)]
            f, matn = reports.foyda(self.salon, dan, gacha), haftalik_matn(self.salon, bugun)

            def qator(bosh):
                return next(q for q in matn.split('\n') if q.startswith(bosh))[len(bosh):]
            izoh = f'{dan}..{gacha}'
            self.teng('haftalik tushum', izoh, xabar=qator('Tushum: ').split(' — ')[0], kunlik=som(sum(k['tushum'] for k in kunlar)))
            ayirilgan = qator('Qaytarilgani ayirilganda: ') if f['qaytarilgan'] else qator('Tushum: ').split(' — ')[0]
            self.teng('haftalik kirgan pul', izoh, xabar=ayirilgan, dashboard=som(f['tushum'] + f['jarimalar']))
            for k in kunlar:
                self.teng("kunlik xabar: bo'laklar", izoh, tushum=k['tushum'], usullar=k['naqd'] + sum(s for _, s in k['naqdsiz']),
                          filiallar=sum(s for _, s in k['filiallar']))
            farqlar = statistika.kassa(self.salon, dan, gacha)['jami'][2]
            self.teng('kunlik kassa farqi', izoh, xabar=sum(k['farq'] or 0 for k in kunlar), hisobot=farqlar)
            self.teng('haftalik yangi', izoh, xabar=int(qator('Yangi zakazlar: ')), dashboard=f['zakazlar_soni'],
                      kunlik=sum(k['yangi'] for k in kunlar))
            self.teng('haftalik olib ketilgan', izoh, xabar=int(qator('Olib ketilgan liboslar: ')), kunlik=sum(k['berilgan'] for k in kunlar))
