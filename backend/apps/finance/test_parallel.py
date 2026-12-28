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
from rest_framework.test import APIClient

from apps.bookings.models import AksessuarBron, Bron
from apps.bookings.tests import libos_yarat, salon_yarat
from apps.cash import pul_olish
from apps.cash.avtomatik import smenalarni_yop
from apps.cash.models import PulOlish, Smena, Tolov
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
from apps.orders.promo import promokod_qollash, promokod_yaratish
from apps.orders.rental import libos_berish, libos_qaytarish, tozalash_tugadi
from apps.orders.services import zakaz_yaratish
from apps.tenants import obuna
from apps.tenants.auth import make_platform_token, make_staff_token
from apps.tenants.models import ObunaTolovi, PlatformaAdmini, Xodim, sozlama
from apps.tenants.models import Salon as SalonModeli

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


class Boshqaruv(Salon):
    """Pul bo'lmagan boshqaruv amallari: salon yozuvi, obuna, xodimlar, sozlamalar, libos va dona holati, promokod limiti."""
    def __init__(self, n, holat):
        super().__init__(n, 'yangi')
        self.rahbar2 = Xodim.objects.create(salon=self.salon, ism='Rahbar2', rol=Xodim.Rol.RAHBAR)
        admin = PlatformaAdmini.objects.create(login=f'ega{n}', ism='Ega', parol='x')
        self.ega = APIClient()
        self.ega.credentials(HTTP_AUTHORIZATION='Bearer ' + make_platform_token(admin))
        self.r1, self.r2 = APIClient(), APIClient()
        for c, x in ((self.r1, self.rahbar), (self.r2, self.rahbar2)):
            c.credentials(HTTP_AUTHORIZATION='Bearer ' + make_staff_token(x))
        self.arzon.holat = 'tozalashda'
        self.arzon.save()
        kat = Kategoriya.objects.create(salon=self.salon, nomi='Fata', turi=Kategoriya.Turi.AKSESSUAR)
        self.aks = aksessuar_qoshish(salon=self.salon, xodim=self.rahbar, nomi='Fata', kod='FT', kategoriya=kat,
                                     ijara_narxi=10, tannarx=5, soni=1)
        self.dona = self.aks.donalar.get()
        promokod_yaratish(salon=self.salon, rahbar=self.rahbar, kod='BIR', qiymat=10, limit=1)
        self.z2 = zakaz_yaratish(salon=self.salon, xodim=self.x, telefon='+998907654321', olib_ketish=self.bugun,
                                 qaytarish=self.bugun + timedelta(days=2), libos_idlari=[self.qimmat.id])
        self.bajarildi = set()

    def sorov(self, javob, kutilgan=200):
        if javob.status_code >= 500:
            raise RuntimeError(f'server xatosi {javob.status_code}')
        return javob.status_code == kutilgan

    def belgi(self, nom, ok=True):
        if ok:
            self.bajarildi.add(nom)

    def rekvizit(self): self.belgi('rekvizit', self.sorov(self.r1.patch('/api/salon/', {'manzil': 'Yangi'}, format='json')))
    def ega_parol(self):
        self.belgi('ega_parol', self.sorov(self.ega.patch(f'/api/platforma/salonlar/{self.salon.id}/', {'parol': 'yangi-parol-1'}, format='json')))

    def obuna_tolov(self):
        obuna.tolov_qabul(self.salon.id, 1, 'ega', summa=5)
        self.belgi('obuna_tolov')

    def toladim(self): obuna.tolov_sorovi(self.salon, self.rahbar)
    def chek(self): obuna.tolov_sorovi(self.salon, self.rahbar, 'FAYL', 'photo')
    def r1_ketdi(self): self.sorov(self.r1.patch(f'/api/xodimlar-boshqaruv/{self.rahbar.id}/', {'faol': False}, format='json'))
    def r2_ketdi(self): self.sorov(self.r2.patch(f'/api/xodimlar-boshqaruv/{self.rahbar2.id}/', {'faol': False}, format='json'))
    def soz1(self): self.belgi('soz1', self.sorov(self.r1.patch('/api/sozlamalar/', {'bufer_kun': 7}, format='json')))
    def soz2(self): self.belgi('soz2', self.sorov(self.r2.patch('/api/sozlamalar/', {'oylik_reja': 777}, format='json')))
    def tozalandi(self): tozalash_tugadi(salon=self.salon, libos=self.arzon)
    def tamir(self): tamirga_berish(salon=self.salon, xodim=self.x, libos=self.arzon, ish_turi='x')
    def dona_yoq(self): self.sorov(self.r1.patch(f'/api/donalar/{self.dona.id}/', {'holat': 'yoqolgan'}, format='json'))
    def dona_tamir(self): donani_tamirga_berish(salon=self.salon, xodim=self.x, dona=self.dona, ish_turi='x')

    def dona_bron(self):
        zakaz_yaratish(salon=self.salon, xodim=self.x, telefon='+998901112233', olib_ketish=self.bugun + timedelta(days=20),
                       qaytarish=self.bugun + timedelta(days=21), libos_idlari=[self.a.id], aksessuar_idlari=[self.aks.id])

    def promo1(self): promokod_qollash(salon=self.salon, xodim=self.rahbar, zakaz=self.z, kod='BIR')
    def promo2(self): promokod_qollash(salon=self.salon, xodim=self.rahbar, zakaz=self.z2, kod='BIR')

    def xatolar(self):
        xato, s = [], SalonModeli.objects.get(id=self.salon.id)
        soz = sozlama(s)
        t = ObunaTolovi.objects.filter(salon=s, holat='qabul').order_by('-id').first()
        if t and s.obuna_tugaydi != t.yangi_obuna:
            xato.append(f"obuna to'langan ({t.yangi_obuna}), salonda {s.obuna_tugaydi}")
        if ObunaTolovi.objects.filter(salon=s, holat='kutilmoqda').count() > 1:
            xato.append("ikkita ochiq obuna so'rovi")
        if not Xodim.objects.filter(salon=s, rol='rahbar', faol=True).exists():
            xato.append('salon rahbarsiz qoldi')
        for nom, ok in (('rekvizit', s.manzil == 'Yangi'), ('ega_parol', s.check_parol('yangi-parol-1')),
                        ('soz1', soz.bufer_kun == 7), ('soz2', soz.oylik_reja == 777)):
            if nom in self.bajarildi and not ok:
                xato.append(f"{nom}: saqlangan o'zgarish yo'qoldi")
        self.arzon.refresh_from_db()
        self.dona.refresh_from_db()
        if self.arzon.tamirlar.filter(tugagan=None).exists() and self.arzon.holat != 'tamirda':
            xato.append(f"ta'mirdagi libos «{self.arzon.holat}» bo'lib qoldi")
        if self.dona.holat != 'bosh' and AksessuarBron.objects.filter(dona=self.dona).exists() and self.birinchi != 'dona_bron':
            xato.append(f'«{self.dona.holat}» donaga bron yozildi')
        if self.dona.holat == 'yoqolgan' and (AksessuarBron.objects.filter(dona=self.dona).exists()
                                              or self.dona.tamirlar.filter(tugagan=None).exists()):
            xato.append("yo'qolgan donada bron yoki ochiq ta'mir bor")
        if sum(Zakaz.objects.get(id=z.id).promokod_chegirma > 0 for z in (self.z, self.z2)) > 1:
            xato.append('promokod limitdan ortiq ishlatildi')
        return xato


BOSHQARUV = (['rekvizit', 'ega_parol', 'obuna_tolov'], ['toladim', 'chek', 'obuna_tolov'], ['r1_ketdi', 'r2_ketdi'],
             ['soz1', 'soz2'], ['tozalandi', 'tamir'], ['dona_yoq', 'dona_tamir', 'dona_bron'], ['promo1', 'promo2'])
CHEGIRMA = ['tasdiq', 'rad', 'qaytib_ol', 'zakaz_bekor']
KATALOG = (['arxiv', 'tamir', 'dona_tamir', 'bron', 'yangi_mijoz'], ['a_tamir', 'berish'])
KASSA = ['ink_kam', 'ham_kam', 'x_chiq', 'y_chiq', 'x_ber', 'x_ink', 'tuzat']
OY = ['oy_yop', 'otgan_xarajat']


class PulOlishi:
    """Rahbar kassadagi pulni olayotganda (336): ikkinchi rahbar, to'lov, smena ochilishi yoki yopilishi. Ekrandagi hisob eski."""
    def __init__(self, n, holat):
        self.salon, self.x, _ = salon_yarat(f'olish{n}')
        self.r1, self.r2 = (Xodim.objects.create(salon=self.salon, ism=i, rol=Xodim.Rol.RAHBAR) for i in ('R1', 'R2'))
        smena_ochish(salon=self.salon, xodim=self.x, boshlangich_qoldiq=1000)
        if holat == 'yopiq':
            self.yop()
        self.h = pul_olish.holat(self.salon)
        self.bajarildi = []

    def yop(self): smenalarni_yop(timezone.now() + timedelta(days=2))

    def _ol(self, kim, summa):
        pul_olish.pul_ol(salon=self.salon, rahbar=kim, filial=None, summa=summa, eski=self.h['eski'], oxirgi_id=0)
        self.bajarildi.append(summa)

    def ol1(self): self._ol(self.r1, 1000)
    def ol2(self): self._ol(self.r2, 700)
    def tolov(self): tolov_qabul(salon=self.salon, xodim=self.x, tur=T.JARIMA, summa=300)
    def ber(self): inkassatsiya(salon=self.salon, xodim=self.x, rahbar=self.r1, summa=600)
    def och(self): smena_ochish(salon=self.salon, xodim=self.x, boshlangich_qoldiq=1000)

    def xatolar(self):
        xato = []
        if len(self.bajarildi) > 1 or PulOlish.objects.filter(salon=self.salon).count() != len(self.bajarildi):
            xato.append(f'pul ikki marta olindi: {self.bajarildi}')
        oxirgi = Smena.objects.filter(salon=self.salon).order_by('-id').first()
        if oxirgi.seyfda_edi is not None:
            oldingi = Smena.objects.filter(salon=self.salon).order_by('id').first()
            if oldingi.seyfda != oxirgi.seyfda_edi:
                xato.append(f'ochishda seyf {oxirgi.seyfda_edi} deb o\'qilgan, aslida {oldingi.seyfda}')
        if oxirgi.yopilgan is None:
            kassada = kassa_hisobot(oxirgi)['hisobdagi_qoldiq']
            if kassada < 0 or kassada != xodim_qoldigi(oxirgi, self.x):
                xato.append(f'kassada {kassada}, xodimda {xodim_qoldigi(oxirgi, self.x)}')
        elif oxirgi.seyfda < 0 or oxirgi.seyfda > oxirgi.hisobdagi_qoldiq:
            xato.append(f'yopiq kassada {oxirgi.seyfda}, hisobda {oxirgi.hisobdagi_qoldiq}')
        return xato


PUL_OLISH = {'ochiq': ['ol1', 'ol2', 'tolov', 'ber', 'yop'], 'yopiq': ['ol1', 'ol2', 'och']}


class Kirish:
    """Rahbar kirish kodi ikki joydan bir vaqtda teriladi (337): kod bir martalik, xato urinishlarning har biri sanaladi."""
    def __init__(self, n, holat):
        from django.contrib.auth.hashers import make_password
        from apps.notify.models import KirishKodi
        self.salon, _, _ = salon_yarat(f'kirish{n}')
        self.r = Xodim.objects.create(salon=self.salon, ism='R', rol=Xodim.Rol.RAHBAR)
        KirishKodi.objects.create(xodim=self.r, kod=make_password('123456'), tugaydi=timezone.now() + timedelta(minutes=5))
        self.kirdi = []

    def _ter(self, kod):
        from apps.notify.services import kirish_kodini_tekshir
        if kirish_kodini_tekshir(self.r, kod):
            self.kirdi.append(kod)

    def togri(self): self._ter('123456')
    def xato(self): self._ter('000000')

    def xatolar(self):
        from apps.notify.models import KirishKodi
        if len(self.kirdi) > 1:
            return ['bitta kod bilan ikki marta kirildi']
        k = KirishKodi.objects.filter(xodim=self.r).first()
        return [f'ikki xato urinishdan {k.urinish} tasi sanaldi'] if k and k.urinish != 2 else []


class Filiallar:
    """Rahbar libosni boshqa filialga ko'chirayotgan paytda sotuvchi o'sha libosga zakaz yozadi (755): qaysi biri oldin saqlansa
    ham zakaz bir filialda, libos boshqasida qolmasin — aks holda zakaz filiali sotuvchisi zakazdagi libosni ko'rmay qoladi."""
    def __init__(self, n, holat):
        from apps.tenants.models import Filial, IshonchliQurilma
        self.salon, self.x, kat = salon_yarat(f'filial{n}')
        self.rahbar = Xodim.objects.create(salon=self.salon, ism='Rahbar', rol=Xodim.Rol.RAHBAR)
        self.f1 = Filial.objects.create(salon=self.salon, nomi='Chilonzor')
        self.f2 = Filial.objects.create(salon=self.salon, nomi='Yunusobod')
        self.x.filial = self.f1
        self.x.save(update_fields=['filial'])
        q = IshonchliQurilma.objects.create(salon=self.salon, nomi='P1', filial=self.f1)
        self.a = libos_yarat(self.salon, kat, 'A', ijara_narxi=1000, tannarx=1, filial=self.f1)
        self.r, self.s = APIClient(), APIClient()
        self.r.credentials(HTTP_AUTHORIZATION='Bearer ' + make_staff_token(self.rahbar))
        self.s.credentials(HTTP_AUTHORIZATION='Bearer ' + make_staff_token(self.x, q))
        self.kun = timezone.localdate() + timedelta(days=10)
        self.b = libos_yarat(self.salon, kat, 'B', ijara_narxi=1000, tannarx=1, filial=self.f1)
        akat = Kategoriya.objects.create(salon=self.salon, nomi='Fata', turi=Kategoriya.Turi.AKSESSUAR)
        self.aks = aksessuar_qoshish(salon=self.salon, xodim=self.rahbar, nomi='Fata', kod='FT', kategoriya=akat,
                                     ijara_narxi=10, tannarx=5, soni=1, filial=self.f1)
        self.dona = self.aks.donalar.get()

    def sorov(self, javob):
        if javob.status_code >= 500:
            raise RuntimeError(f'server xatosi {javob.status_code}')

    def dona_zakaz(self):
        self.sorov(self.s.post('/api/zakazlar/', {'telefon': '+998904445566', 'dan': str(self.kun), 'gacha': str(self.kun),
                                                  'liboslar': [self.b.id], 'aksessuarlar': [self.aks.id]}, format='json'))

    def dona_kochir(self): self.sorov(self.r.patch(f'/api/donalar/{self.dona.id}/', {'filial': self.f2.id}, format='json'))

    def zakaz(self):
        self.sorov(self.s.post('/api/zakazlar/', {'telefon': '+998901112233', 'dan': str(self.kun), 'gacha': str(self.kun),
                                                  'liboslar': [self.a.id]}, format='json'))

    def kochir(self): self.sorov(self.r.patch(f'/api/liboslar/{self.a.id}/', {'filial': self.f2.id}, format='json'))
    def kop_kochir(self):
        self.sorov(self.r.post('/api/liboslar/amal/', {'idlar': [self.a.id], 'amal': 'filial', 'qiymat': self.f2.id}, format='json'))

    def xatolar(self):
        self.a.refresh_from_db()
        return [f'zakaz {z.filial_id}-filialda, libos {self.a.filial_id}-filialda'
                for z in Zakaz.objects.filter(salon=self.salon, pozitsiyalar__libos=self.a) if z.filial_id != self.a.filial_id] + [
            f'zakaz {b.zakaz.filial_id}-filialda, dona {b.dona.filial_id}-filialda'
            for b in AksessuarBron.objects.filter(dona=self.dona).select_related('zakaz', 'dona') if b.zakaz.filial_id != b.dona.filial_id]


FILIAL = (['zakaz', 'kochir', 'kop_kochir'], ['dona_zakaz', 'dona_kochir'])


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

    def test_pul_olish(self):
        self.tekshir((PulOlishi, holat, a, b) for holat, amallar in PUL_OLISH.items() for a, b in itertools.product(amallar, amallar))

    def test_kirish_kodi(self):
        self.tekshir([(Kirish, '', 'togri', 'togri'), (Kirish, '', 'xato', 'xato')])

    def test_chegirma(self):
        self.tekshir((Chegirma, 'chegirma', a, b) for a, b in itertools.product(CHEGIRMA, CHEGIRMA))

    def test_katalog(self):
        self.tekshir((Katalog, 'katalog', a, b) for amallar in KATALOG for a, b in itertools.product(amallar, amallar))

    def test_filial(self):
        self.tekshir((Filiallar, 'filial', a, b) for amallar in FILIAL for a, b in itertools.product(amallar, amallar))

    def test_boshqaruv(self):
        self.tekshir((Boshqaruv, 'boshqaruv', a, b) for amallar in BOSHQARUV for a, b in itertools.product(amallar, amallar))
