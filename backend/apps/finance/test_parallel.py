"""Ikki qurilma bir vaqtda: birinchi amal hali saqlanmay turib ikkinchisi boshlanadi (planshetda kassir, telefonda rahbar).

Har juftlik yangi salonda, amal tranzaksiyasi ochiq turganda ikkinchisi boshqa ulanishdan ishga tushadi. Qulf qo'yilmagan
joyda ikkinchi amal eski holatni ko'rib yozadi — keyin zakaz va kassa hisobi bir-biriga mos kelmay qoladi.
"""
import itertools
import threading
import time
from datetime import timedelta

from django.db import connection, transaction
from django.db.models import Sum
from django.test import TransactionTestCase
from django.utils import timezone

from apps.bookings.models import AksessuarBron, Bron
from apps.bookings.tests import libos_yarat, salon_yarat
from apps.cash.models import Smena, Tolov
from apps.cash.services import (hamkasbga_berish, inkassatsiya, kassa_hisobot, otkazma_tasdiqlash, smena_chiqish, smena_ochish,
                                smena_yopish, smenaga_qoshilish, tolangan_summa, tolov_qabul, tolov_tuzatish,
                                topshiriqni_qabul, xodim_qoldigi)
from apps.catalog.dona_tamir import donani_tamirga_berish
from apps.catalog.models import Kategoriya
from apps.catalog.services import aksessuar_qoshish, libosni_ozgartirish
from apps.catalog.tamir import tamirga_berish
from apps.orders.changes import libosni_almashtirish, sanani_kochirish, zakazni_bekor_qilish
from apps.orders.discounts import chegirma_qarori, chegirma_sorash, chegirmani_olib_tashlash
from apps.orders.models import ChegirmaSorovi, Zakaz
from apps.orders.rental import libos_berish, libos_qaytarish
from apps.orders.services import zakaz_yaratish
from apps.tenants.models import Xodim, sozlama

from .models import YopilganOy
from .reports import foyda_zarar
from .services import oyni_yopish, xarajat_kiritish

T = Tolov.Tur


class Salon:
    """Bitta zakazli salon. `holat`: yangi | qisman (naqd + kutayotgan o'tkazma) | toliq | berildi."""
    def __init__(self, n, holat):
        self.salon, self.x, kat = salon_yarat(f'parallel{n}')
        soz = sozlama(self.salon)
        soz.otkazma_tasdigi = holat != 'berildi'
        soz.save()
        self.rahbar = Xodim.objects.create(salon=self.salon, ism='Rahbar', rol=Xodim.Rol.RAHBAR)
        self.a, self.arzon, self.qimmat = (libos_yarat(self.salon, kat, k, ijara_narxi=p, tannarx=1)
                                           for k, p in (('A', 1000), ('B', 600), ('C', 1500)))
        smena_ochish(salon=self.salon, xodim=self.x, boshlangich_qoldiq=5000)
        self.bugun = timezone.localdate()
        self.z = zakaz_yaratish(salon=self.salon, xodim=self.x, telefon='+998901234567', olib_ketish=self.bugun,
                                qaytarish=self.bugun + timedelta(days=2), libos_idlari=[self.a.id])
        self.naqd = self.otk = None
        if holat != 'yangi':
            self.naqd = self.pul(T.AVANS, 400)
        if holat in ('qisman', 'toliq'):
            self.otk = self.pul(T.QOLDIQ, 300 if holat == 'qisman' else 600, 'otkazma')
        if holat in ('tolangan', 'berildi'):
            self.pul(T.QOLDIQ, 600)
        if holat == 'berildi':
            self.berish()

    def pul(self, tur, summa, usul='naqd'):
        return tolov_qabul(salon=self.salon, xodim=self.x, tur=tur, summa=summa, usul=usul, zakaz=self.z)

    # --- amallar (zakaz obyekti ataylab eski: ekranda ochiq turgan holat kabi)
    def tolov(self):
        z = Zakaz.objects.get(id=self.z.id)
        self.pul(T.AVANS if z.holat == 'vaqtinchalik' else T.QOLDIQ, z.jami - tolangan_summa(z))

    def kelmadi(self): otkazma_tasdiqlash(salon=self.salon, rahbar=self.rahbar, tolov=self.otk, keldi=False)
    def keldi(self): otkazma_tasdiqlash(salon=self.salon, rahbar=self.rahbar, tolov=self.otk, keldi=True)

    def tuzat(self):
        tolov_tuzatish(salon=self.salon, rahbar=self.rahbar, tolov=self.naqd, summa=100, sabab='xato')

    def bekor(self): zakazni_bekor_qilish(salon=self.salon, xodim=self.x, zakaz=self.z, sabab='x')

    def arzonga(self):
        libosni_almashtirish(salon=self.salon, xodim=self.x, zakaz=self.z, eski_libos=self.a, yangi_libos=self.arzon)

    def qimmatga(self):
        libosni_almashtirish(salon=self.salon, xodim=self.x, zakaz=self.z, eski_libos=self.a, yangi_libos=self.qimmat)

    def sana(self):
        sanani_kochirish(salon=self.salon, xodim=self.x, zakaz=self.z, olib_ketish=self.bugun + timedelta(days=5),
                         qaytarish=self.bugun + timedelta(days=6))

    def chegirma(self):
        chegirma_sorash(salon=self.salon, xodim=self.rahbar, zakaz=self.z, sabab='doimiy_mijoz', foiz=10)

    def berish(self):
        libos_berish(salon=self.salon, xodim=self.x, zakaz=self.z, zaloglar=[{'turi': 'pul', 'summa': 200}])

    def qaytarish(self): libos_qaytarish(salon=self.salon, xodim=self.x, zakaz=self.z, jarima=50)
    def olish(self): inkassatsiya(salon=self.salon, xodim=self.x, rahbar=self.rahbar, summa=1000)

    def yopish(self):
        s = Smena.objects.filter(salon=self.salon, yopilgan=None).first()
        smena_yopish(salon=self.salon, xodim=self.x, fakt_qoldiq=xodim_qoldigi(s, self.x) if s else 0, izoh='x')

    def xatolar(self):
        """Yakuniy holatdagi nomuvofiqliklar."""
        z = Zakaz.objects.get(id=self.z.id)
        tolangan, xato = tolangan_summa(z), []
        if tolangan > z.jami:
            xato.append(f"to'langan {tolangan} > jami {z.jami}")
        if z.holat == 'bekor':
            if tolangan != z.ushlab_qolingan_avans:
                xato.append(f'bekor: ushlangan {z.ushlab_qolingan_avans}, aslida {tolangan}')
        elif bool(z.tolangan_sana) != (tolangan == z.jami):
            xato.append(f"to'langan {tolangan}/{z.jami}, tolangan_sana={z.tolangan_sana}")
        asosiy = sum(p.narx for p in z.pozitsiyalar.all())
        if z.holat != 'bekor' and z.asosiy_narx - z.chegirma != z.jami or z.asosiy_narx != asosiy:
            xato.append(f'narx: liboslar {asosiy}, asosiy {z.asosiy_narx}, chegirma {z.chegirma}, jami {z.jami}')
        kerak = 0 if z.holat == 'bekor' else z.pozitsiyalar.count()
        if Bron.objects.filter(zakaz=z).count() != kerak:
            xato.append(f'bron qatorlari {Bron.objects.filter(zakaz=z).count()}, kerak {kerak}')
        if z.holat in ('bron', 'berildi') and Bron.objects.filter(zakaz=z).exclude(turi=Bron.Turi.MUSTAHKAM).exists():
            xato.append('bron mustahkam emas')
        if z.holat == 'vaqtinchalik' and tolangan > 0:
            xato.append(f"to'lovi bor zakaz vaqtinchalik ({tolangan})")
        if z.holat == 'yopildi' and tolangan < z.jami:
            xato.append(f"yopildi, to'langan {tolangan}/{z.jami}")
        garov = {t: z.tolovlar.filter(tur=t).aggregate(s=Sum('summa'))['s'] or 0 for t in (T.ZALOG, T.ZALOG_QAYTARISH)}
        if garov[T.ZALOG] != (200 if z.holat in ('berildi', 'qaytarildi', 'yopildi') else 0):
            xato.append(f'garov olingan {garov[T.ZALOG]}')
        if garov[T.ZALOG_QAYTARISH] != (200 if z.holat in ('qaytarildi', 'yopildi') else 0):
            xato.append(f'garov qaytgan {garov[T.ZALOG_QAYTARISH]}')
        for s in Smena.objects.filter(salon=self.salon, yopilgan__isnull=False):
            if s.hisobdagi_qoldiq != xodim_qoldigi(s, self.x):
                xato.append(f'yopilgan smena hisobi {s.hisobdagi_qoldiq}, aslida {xodim_qoldigi(s, self.x)}')
        return xato


HOLATLAR = {
    'yangi': ['tolov', 'bekor', 'arzonga', 'sana', 'chegirma', 'yopish'],
    'qisman': ['tolov', 'kelmadi', 'keldi', 'tuzat', 'bekor', 'arzonga', 'qimmatga', 'sana', 'yopish', 'olish'],
    'toliq': ['kelmadi', 'keldi', 'tuzat', 'bekor', 'arzonga', 'qimmatga', 'berish', 'yopish'],
    'tolangan': ['tuzat', 'bekor', 'arzonga', 'berish'],
    'berildi': ['qaytarish', 'tuzat', 'yopish', 'olish'],
}


class Kassa(Salon):
    """Ikki kassirli smena: hamkasbga va rahbarga berilgan, hali qabul qilinmagan pul bor; o'tgan oyda bitta kutayotgan xarajat."""
    def __init__(self, n, holat):
        super().__init__(n, 'tolangan')
        self.y = Xodim.objects.create(salon=self.salon, ism='Nodira')
        smenaga_qoshilish(salon=self.salon, xodim=self.y)
        self.ink = inkassatsiya(salon=self.salon, xodim=self.x, rahbar=self.rahbar, summa=500)
        self.ham = hamkasbga_berish(salon=self.salon, xodim=self.x, kimga=self.y, summa=300)
        self.otgan = self.bugun.replace(day=1) - timedelta(days=1)

    def ink_kam(self): topshiriqni_qabul(salon=self.salon, xodim=self.rahbar, topshirish=self.ink, summa=450)
    def ham_kam(self): topshiriqni_qabul(salon=self.salon, xodim=self.y, topshirish=self.ham, summa=250)

    def x_chiq(self):
        s = Smena.objects.get(salon=self.salon)
        smena_chiqish(salon=self.salon, xodim=self.x, sanalgan_summa=xodim_qoldigi(s, self.x), kimga=self.y)

    def y_chiq(self):
        s = Smena.objects.get(salon=self.salon)
        smena_chiqish(salon=self.salon, xodim=self.y, sanalgan_summa=xodim_qoldigi(s, self.y), kimga=self.x)

    def x_ber(self): hamkasbga_berish(salon=self.salon, xodim=self.x, kimga=self.y, summa=5000)
    def x_ink(self): inkassatsiya(salon=self.salon, xodim=self.x, rahbar=self.rahbar, summa=5000)

    def oy_yop(self):
        oyni_yopish(salon=self.salon, rahbar=self.rahbar, yil=self.otgan.year, oy=self.otgan.month)

    def otgan_xarajat(self):
        xarajat_kiritish(salon=self.salon, xodim=self.rahbar, modda='bino', summa=70, sana=self.otgan)

    def xatolar(self):
        xato = super().xatolar()
        s = Smena.objects.get(salon=self.salon)
        for i in s.ishtirokchilar.exclude(chiqqan=None):
            if i.farq is not None and xodim_qoldigi(s, i.xodim) != 0:
                xato.append(f'{i.xodim.ism} chiqib ketgan, hisobida {xodim_qoldigi(s, i.xodim)} qolgan')
        jami = sum(xodim_qoldigi(s, x) for x in (self.x, self.y)) + (
            s.topshiriqlar.filter(rahbarga=False, holat='kutilmoqda').aggregate(s=Sum('summa'))['s'] or 0)
        if s.yopilgan is None and jami != kassa_hisobot(s)['hisobdagi_qoldiq']:
            xato.append(f"xodimlar qo'lida {jami}, kassada {kassa_hisobot(s)['hisobdagi_qoldiq']}")
        if s.ishtirokchilar.filter(chiqqan=None).count() == 0 and s.yopilgan is None:
            xato.append('ochiq smenada hech kim qolmadi')
        for x in (self.x, self.y):
            # -300: hamkasbga berilgan puldan keyin rahbar to'lovni 400 dan 100 ga tuzatgan — minus to'g'ri
            if s.yopilgan is None and xodim_qoldigi(s, x) < -300:
                xato.append(f'{x.ism} hisobi {xodim_qoldigi(s, x)}')
        for y in YopilganOy.objects.filter(salon=self.salon):
            hozir = foyda_zarar(self.salon, y.yil, y.oy)['sof_foyda']
            if y.hisobot['sof_foyda'] != hozir:
                xato.append(f"yopilgan oy foydasi {y.hisobot['sof_foyda']}, hozir {hozir}")
        return xato


class Katalog(Salon):
    """Bo'sh libos va bitta bo'sh dona: rahbar sotadi/ta'mirga beradi, sotuvchi shu payt bron qiladi yoki mijozga beradi."""
    def __init__(self, n, holat):
        super().__init__(n, 'tolangan')
        kat = Kategoriya.objects.create(salon=self.salon, nomi='Fata', turi=Kategoriya.Turi.AKSESSUAR)
        self.aks = aksessuar_qoshish(salon=self.salon, xodim=self.rahbar, nomi='Fata', kod='FT', kategoriya=kat,
                                     ijara_narxi=10, tannarx=5, soni=1)
        self.dona = self.aks.donalar.get()
        self.boshqa = libos_yarat(self.salon, self.a.kategoriya, 'D', ijara_narxi=900, tannarx=1)

    def arxiv(self): libosni_ozgartirish(salon=self.salon, rahbar=self.rahbar, libos=self.arzon, holat='arxiv')
    def tamir(self): tamirga_berish(salon=self.salon, xodim=self.x, libos=self.arzon, ish_turi='x')
    def dona_tamir(self): donani_tamirga_berish(salon=self.salon, xodim=self.x, dona=self.dona, ish_turi='x')
    def a_tamir(self): tamirga_berish(salon=self.salon, xodim=self.x, libos=self.a, ish_turi='x')

    def bron(self):
        zakaz_yaratish(salon=self.salon, xodim=self.x, telefon='+998901112233', olib_ketish=self.bugun,
                       qaytarish=self.bugun, libos_idlari=[self.arzon.id], aksessuar_idlari=[self.aks.id])

    def yangi_mijoz(self):
        """Boshqa libosga, hali bazada yo'q mijoz bilan zakaz — ikki sotuvchi bir vaqtda ishlayotgan oddiy holat."""
        zakaz_yaratish(salon=self.salon, xodim=self.rahbar, telefon=f'+9989{threading.get_ident() % 10 ** 8:08d}',
                       olib_ketish=self.bugun, qaytarish=self.bugun, libos_idlari=[self.boshqa.id if threading.current_thread().name == 'birinchi'
                                                                                   else self.qimmat.id])

    def xatolar(self):
        xato = super().xatolar()
        for b in Bron.objects.filter(salon=self.salon).select_related('libos', 'zakaz'):
            # bron avval yozilgan libosni ta'mirga berish mumkin (kelgusi bron saqlanadi), teskarisi — yo'q
            if b.libos.holat != 'bosh' and b.zakaz_id != self.z.id and (b.libos.holat, self.birinchi) != ('tamirda', 'bron'):
                xato.append(f'«{b.libos.holat}» libosga yangi bron yozildi')
        for b in AksessuarBron.objects.filter(salon=self.salon).select_related('dona'):
            if b.dona.holat != 'bosh':
                xato.append(f'«{b.dona.holat}» aksessuarga yangi bron yozildi')
        if Zakaz.objects.filter(salon=self.salon, holat='berildi', pozitsiyalar__libos__holat='tamirda').exists():
            xato.append("libos mijozda, lekin «ta'mirda» turibdi")
        if Bron.objects.filter(libos=self.arzon).count() > 1:
            xato.append('bitta libosga ikki bron')
        return xato


class Chegirma(Salon):
    """Sotuvchining chegirma so'rovi kutilmoqda: rahbar Telegramda qaror qiladi, sotuvchi shu payt zakazni o'zgartiradi."""
    def __init__(self, n, holat):
        super().__init__(n, 'yangi')
        self.sorov = chegirma_sorash(salon=self.salon, xodim=self.x, zakaz=self.z, summa=100,
                                     sabab=ChegirmaSorovi.Sabab.BOSHQA)

    def tasdiq(self): chegirma_qarori(salon=self.salon, rahbar=self.rahbar, sorov=self.sorov, tasdiqlash=True)
    def rad(self): chegirma_qarori(salon=self.salon, rahbar=self.rahbar, sorov=self.sorov, tasdiqlash=False)
    def qaytib_ol(self): chegirmani_olib_tashlash(salon=self.salon, xodim=self.x, zakaz=self.z)
    def zakaz_bekor(self): zakazni_bekor_qilish(salon=self.salon, xodim=self.rahbar, zakaz=self.z, sabab='x')

    def xatolar(self):
        xato = super().xatolar()
        z, s = Zakaz.objects.get(id=self.z.id), ChegirmaSorovi.objects.get(id=self.sorov.id)
        if (z.chegirma > 0) != (s.holat == 'tasdiqlandi') and z.holat != 'bekor':
            xato.append(f"so'rov «{s.holat}», zakazda chegirma {z.chegirma}")
        if z.holat == 'chegirma_kutilmoqda' and s.holat != 'kutilmoqda':
            xato.append("zakaz yo'q so'rovni kutib qoldi")
        return xato


CHEGIRMA = ['tasdiq', 'rad', 'qaytib_ol', 'zakaz_bekor']
KATALOG = (['arxiv', 'tamir', 'dona_tamir', 'bron', 'yangi_mijoz'], ['a_tamir', 'berish'])
KASSA = ['ink_kam', 'ham_kam', 'x_chiq', 'y_chiq', 'x_ber', 'x_ink', 'tuzat']
OY = ['oy_yop', 'otgan_xarajat']


class ParallelTests(TransactionTestCase):
    serialized_rollback = True

    def juft(self, s, birinchi, ikkinchi):
        """Birinchi amal bajarilib, saqlanmay turadi; ikkinchisi shu payt boshlanadi. Kutilmagan xatolar qaytadi."""
        tayyor, xato = threading.Event(), []

        def oqim(nom, ushla):
            try:
                if not ushla:
                    tayyor.wait(10)
                with transaction.atomic():
                    try:
                        getattr(s, nom)()
                    finally:
                        if ushla:
                            tayyor.set()
                    if ushla:
                        time.sleep(.25)
            except Exception as e:  # noqa: BLE001 — domen xatosi (rad etildi) kutilgan natija
                if not type(e).__module__.startswith('apps.'):
                    xato.append(f'{nom}: {type(e).__name__}: {str(e)[:120]}')
            finally:
                connection.close()
        oqimlar = [threading.Thread(target=oqim, args=a, name='birinchi' if a[1] else 'ikkinchi') for a in ((birinchi, True), (ikkinchi, False))]
        for o in oqimlar:
            o.start()
        for o in oqimlar:
            o.join(30)
        return xato

    def tekshir(self, ssenariylar):
        topildi = []
        for n, (sinf, holat, a, b) in enumerate(ssenariylar):
            s = sinf(n, holat)
            s.birinchi = a
            topildi += [f'{holat}: {a} + {b} → {x}' for x in self.juft(s, a, b) + s.xatolar()]
        self.assertEqual(topildi, [], '\n' + '\n'.join(topildi))

    def test_zakaz(self):
        self.tekshir((Salon, holat, a, b) for holat, amallar in HOLATLAR.items() for a, b in itertools.product(amallar, amallar))

    def test_kassa(self):
        self.tekshir((Kassa, 'kassa', a, b) for amallar in (KASSA, OY) for a, b in itertools.product(amallar, amallar))

    def test_chegirma(self):
        self.tekshir((Chegirma, 'chegirma', a, b) for a, b in itertools.product(CHEGIRMA, CHEGIRMA))

    def test_katalog(self):
        self.tekshir((Katalog, 'katalog', a, b) for amallar in KATALOG for a, b in itertools.product(amallar, amallar))
