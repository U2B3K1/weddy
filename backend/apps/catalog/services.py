import re

from django.db import IntegrityError, transaction
from django.db.models import Max, Min
from django.utils import timezone

from apps.tenants.models import Xodim, jurnalga_yoz, sozlama

from .models import Aksessuar, AksessuarDona, AksessuarPartiya, Libos


class KatalogXatosi(Exception):
    pass


def _rahbar(xodim):
    return xodim.rol == Xodim.Rol.RAHBAR


def keyingi_artikul(salon, soz=None):
    """Avto artikul: prefiks + (shu prefiksli eng katta raqam + 1), boshlang'ich raqamdan kam emas. L-0001, L-0002…

    Qo'lda kiritilgan «L-0057» ham hisobga olinadi — keyingisi L-0058 bo'ladi, takror chiqmaydi.
    """
    soz = soz or sozlama(salon)
    p = soz.artikul_prefiks
    naqsh = re.compile(re.escape(p) + r'(\d+)$')
    eng_katta = max((int(m.group(1)) for a in Libos.objects.filter(salon=salon, artikul__startswith=p)
                     .values_list('artikul', flat=True) if (m := naqsh.match(a))), default=None)
    n = soz.artikul_boshlanish if eng_katta is None else max(eng_katta + 1, soz.artikul_boshlanish)
    return f'{p}{n:0{soz.artikul_xona}d}'


def _qoshish_ruxsati(salon, xodim, kategoriya):
    """Libos qo'shishning umumiy qoidalari (bittalab va ommaviy): kategoriya shu salonniki va libos turida,
    sotuvchi faqat sozlamada ruxsat berilgan bo'lsa qo'shadi. (rahbarmi, sozlama) qaytaradi."""
    if kategoriya.salon_id != salon.id or kategoriya.turi != kategoriya.Turi.LIBOS:
        raise KatalogXatosi('Kategoriya topilmadi.')
    soz = sozlama(salon)
    if not _rahbar(xodim) and not soz.sotuvchi_libos_qoshadi:
        raise KatalogXatosi("Libosni faqat rahbar qo'shadi (sozlamalarda belgilangan).")
    return _rahbar(xodim), soz


@transaction.atomic
def libos_qoshish(*, salon, xodim, artikul, nomi, kategoriya, olcham='', rang='', ijara_narxi=0,
                  zalog=0, tannarx=None):
    """Libos qo'shish (FT-3.5, FT-3.6).

    Sotuvchi tannarxni kiritmaydi va ko'rmaydi; uning libosi doim «Tasdiq kutilmoqda» holatida bo'ladi va
    zakazda ko'rinmaydi — rahbar narx va tannarxni kiritib tasdiqlaydi (2026-11-10: tannarxsiz libos katalogga
    chiqmaydi, `libos_tasdigi` sozlamasi endi ta'sir qilmaydi). Rahbar qo'shgani darhol katalogga chiqadi
    (tannarx va ijara narxi API da majburiy).
    """
    rahbar, soz = _qoshish_ruxsati(salon, xodim, kategoriya)
    if not rahbar:
        tannarx = None  # sotuvchi tannarx kirita olmaydi
    artikul = artikul.strip()
    if not artikul:
        if not soz.artikul_avto:
            raise KatalogXatosi('Artikul kiriting.')
        # sozlama qatori qulflanadi: ikki xodim bir vaqtda qo'shsa ham bir xil raqam olmaydi
        artikul = keyingi_artikul(salon, type(soz).objects.select_for_update().get(id=soz.id))
    # katta-kichik harf farq qilmaydi (tahrirlashdagi kabi): «TEST-002» bor bo'lsa «test-002» ham qo'shilmaydi
    if Libos.objects.filter(salon=salon, artikul__iexact=artikul).exists():
        raise KatalogXatosi(f'«{artikul}» artikuli salonda allaqachon bor.')
    try:
        with transaction.atomic():
            libos = Libos.objects.create(
                salon=salon, artikul=artikul, nomi=nomi.strip(), kategoriya=kategoriya,
                olcham=olcham, rang=rang, ijara_narxi=ijara_narxi, zalog=zalog, tannarx=tannarx,
                qoshgan=xodim,
                holat=Libos.Holat.BOSH if rahbar else Libos.Holat.TASDIQ_KUTILMOQDA)
    except IntegrityError:
        raise KatalogXatosi(f'«{artikul}» artikuli salonda allaqachon bor.')
    jurnalga_yoz(salon, xodim, 'libos_qoshildi', f'libos {libos.artikul}', '',
                 f'{libos.nomi}, narx {ijara_narxi}, holat {libos.holat}')
    if not rahbar:  # FT-3.6: sotuvchi qo'shgan libos haqida rahbarga xabar
        from apps.notify.services import rahbarlarga
        rahbarlarga(salon, 'yangi_libos',
                    f"{xodim.ism} yangi libos qo'shdi: {libos.artikul} {libos.nomi}.\nNarx va tannarxni kiritib tasdiqlang.",
                    tasdiq_tugmalari('l', libos.id, libos.id, xodim.id))
    return libos


# --- Telegramdan tasdiqlash (egasi, 2026-12-08: «rahbar tasdig'i kerak bo'lgan qarorlar Telegramiga borsin, tasdiqlash
# tugmasi bilan»). Sotuvchi qo'shgan libos/aksessuar xabari ostida «✅ Tasdiqlash»: bosilsa bot tannarxni so'raydi
# (tannarxsiz katalogga chiqmaydi — sotuvchi uni kiritmaydi), rahbar javob yozadi — hammasi birdan tasdiqlanadi.
# To'plam uchun alohida model yo'q: bir safarda qo'shilganlar — shu xodim qo'shgan, id oralig'idagi, hali tasdiq kutayotganlar.

def tasdiq_tugmalari(tur, dan_id, gacha_id, xodim_id):
    """`tur`: 'l' — libos, 'a' — aksessuar. callback_data: `lt:<tur>:<dan>:<gacha>:<xodim>` (64 baytga sig'adi)."""
    return [[{'text': '✅ Tasdiqlash', 'callback_data': f'lt:{tur}:{dan_id}:{gacha_id}:{xodim_id}'}]]


def tasdiq_toplami(tur, dan_id, gacha_id, xodim_id, salon_id=None):
    """Hali tasdiq kutayotgan to'plam (libos yoki aksessuar) — id tartibida."""
    model = Libos if tur == 'l' else Aksessuar
    qs = model.objects.filter(id__gte=dan_id, id__lte=gacha_id, qoshgan_id=xodim_id, holat=model.Holat.TASDIQ_KUTILMOQDA)
    if salon_id is not None:
        qs = qs.filter(salon_id=salon_id)
    return list(qs.order_by('id'))


@transaction.atomic
def toplamni_tasdiqlash(*, salon, rahbar, tur, dan_id, gacha_id, xodim_id, tannarx, ijara_narxi=None):
    """To'plamni bitta tannarx bilan tasdiqlaydi; ijara narxi — sotuvchi kiritgani (0 bo'lsa `ijara_narxi` majburiy).
    Tasdiqlanganlar sonini qaytaradi (boshqa yo'l bilan allaqachon hal bo'lganlar kirmaydi)."""
    if not _rahbar(rahbar):
        raise KatalogXatosi('Faqat rahbar tasdiqlaydi.')
    if not tannarx or tannarx <= 0:
        raise KatalogXatosi('Tannarxni kiriting.')
    toplam = tasdiq_toplami(tur, dan_id, gacha_id, xodim_id, salon.id)
    for obj in toplam:
        narx = ijara_narxi or obj.ijara_narxi
        if not narx or narx <= 0:
            raise KatalogXatosi('Ijara narxi kiritilmagan.')
        if tur == 'l':
            libosni_tasdiqlash(salon=salon, rahbar=rahbar, libos=obj, ijara_narxi=narx, tannarx=tannarx)
        else:
            aksessuarni_tasdiqlash(salon=salon, rahbar=rahbar, aksessuar=obj, ijara_narxi=narx, tannarx=tannarx)
    return len(toplam)


OMMAVIY_MAKS = 500  # bir safarda qo'shiladigan liboslar: «100 dan 20000 gacha» kabi xato terishga qarshi
ARTIKUL_MAKS = 50   # Libos.artikul maydoni uzunligi


def oraliq_artikullari(prefiks, dan, gacha, xona=0):
    """Prefiks va raqamlar oralig'i (ikkala chegara ham kiradi) → artikullar: «LB», 100, 200 → LB100 … LB200.
    `xona` — raqam kamida necha xonali bo'lsin (boshi nol bilan): «001» dan boshlansa 3 → LB001, LB002 …"""
    return [f'{prefiks}{n:0{xona}d}' for n in range(dan, gacha + 1)]


@transaction.atomic
def liboslarni_ommaviy_qoshish(*, salon, xodim, kategoriya, prefiks, dan, gacha, xona=0, nomi='',
                               ijara_narxi=0, zalog=0, tannarx=None, filial=None):
    """Bir nechta libosni bir safarda qo'shish: prefiks + raqamlar oralig'i, bitta kategoriya (masalan, LB100–LB200).

    Qoidalar bittalab qo'shish bilan bir xil (`_qoshish_ruxsati`). Narx umumiy: rahbar ijara narxi va tannarxni
    kiritsa liboslar darhol katalogga chiqadi; kiritmasa (yoki sotuvchi qo'shsa) — «Tasdiq kutilmoqda», narx va
    tannarx har biriga keyin kiritiladi (tannarxsiz libos katalogga chiqmaydi). Nomi berilmasa — kategoriya nomi.
    Salonda allaqachon bor artikullar o'tkazib yuboriladi va ro'yxati qaytariladi. Jurnalga bitta yozuv, sotuvchi
    qo'shgan bo'lsa rahbarga bitta xabar ketadi.
    """
    rahbar, _ = _qoshish_ruxsati(salon, xodim, kategoriya)
    prefiks = (prefiks or '').strip()
    if dan > gacha:
        raise KatalogXatosi("«Gacha» raqami «Dan» raqamidan kichik bo'lmasin.")
    if gacha - dan + 1 > OMMAVIY_MAKS:
        raise KatalogXatosi(f"Bir safarda ko'pi bilan {OMMAVIY_MAKS} ta libos qo'shiladi (siz {gacha - dan + 1} ta kiritdingiz).")
    artikullar = oraliq_artikullari(prefiks, dan, gacha, xona)
    if len(artikullar[-1]) > ARTIKUL_MAKS:
        raise KatalogXatosi(f"Artikul juda uzun: {ARTIKUL_MAKS} belgidan oshmasin.")
    if not rahbar:
        tannarx = None  # sotuvchi tannarx kirita olmaydi
    darhol = rahbar and ijara_narxi > 0 and tannarx is not None
    holat = Libos.Holat.BOSH if darhol else Libos.Holat.TASDIQ_KUTILMOQDA
    # katta-kichik harf farq qilmaydi: «a12» bor bo'lsa «A12» o'tkazib yuboriladi
    mavjud = {a.lower() for a in Libos.objects.filter(salon=salon).values_list('artikul', flat=True)}
    bor = {a for a in artikullar if a.lower() in mavjud}
    yangi = [a for a in artikullar if a not in bor]
    if not yangi:
        raise KatalogXatosi(f"{artikullar[0]}–{artikullar[-1]} oralig'idagi hamma artikul salonda allaqachon bor.")
    nomi = (nomi or '').strip() or kategoriya.nomi
    try:
        with transaction.atomic():
            Libos.objects.bulk_create([
                Libos(salon=salon, artikul=a, nomi=nomi, kategoriya=kategoriya, ijara_narxi=ijara_narxi, zalog=zalog,
                      tannarx=tannarx, qoshgan=xodim, holat=holat, filial=filial) for a in yangi])
    except IntegrityError:  # shu daqiqada boshqa xodim ham shu oraliqdan qo'shgan
        raise KatalogXatosi("Shu oraliqdagi ba'zi artikullar hozirgina qo'shildi. Qayta urinib ko'ring.")
    otkazildi = [a for a in artikullar if a in bor]
    # oraliq `yangi` maydonida (300 belgi): ikki artikul (50 tadan) `obyekt` ning 100 belgisiga sig'masligi mumkin
    jurnalga_yoz(salon, xodim, 'libos_qoshildi', f'{len(yangi)} ta libos (ommaviy)', '',
                 f'{yangi[0]}–{yangi[-1]}, {kategoriya.nomi}, narx {ijara_narxi}, holat {holat}'
                 + (f', {len(otkazildi)} tasi avval bor edi' if otkazildi else ''))
    if not rahbar:  # FT-3.6: rahbarga bitta xabar (har libos uchun alohida emas)
        from apps.notify.services import rahbarlarga
        ids = Libos.objects.filter(salon=salon, qoshgan=xodim, artikul__in=yangi).aggregate(dan=Min('id'), gacha=Max('id'))
        rahbarlarga(salon, 'yangi_libos',
                    f"{xodim.ism} {len(yangi)} ta libos qo'shdi: {yangi[0]}–{yangi[-1]} ({kategoriya.nomi}).\n"
                    "Narx va tannarxni kiritib tasdiqlang.",
                    tasdiq_tugmalari('l', ids['dan'], ids['gacha'], xodim.id))
    return {'qoshildi': len(yangi), 'birinchi': yangi[0], 'oxirgi': yangi[-1], 'otkazildi': otkazildi,
            'holat': holat, 'kategoriya': kategoriya.nomi}


@transaction.atomic
def libosni_tasdiqlash(*, salon, rahbar, libos, ijara_narxi, tannarx, zalog=None):
    """Rahbar ijara narxi va tannarxni kiritib tasdiqlaydi; libos katalogga chiqadi (FT-3.6)."""
    if not _rahbar(rahbar):
        raise KatalogXatosi('Libosni faqat rahbar tasdiqlaydi.')
    libos = Libos.objects.select_for_update().get(id=libos.id, salon=salon)
    if libos.holat != Libos.Holat.TASDIQ_KUTILMOQDA:
        raise KatalogXatosi('Libos tasdiq kutmayapti.')
    if tannarx is None:
        raise KatalogXatosi('Tannarx majburiy.')
    eski = libos.ijara_narxi
    libos.ijara_narxi, libos.tannarx, libos.holat = ijara_narxi, tannarx, Libos.Holat.BOSH
    if zalog is not None:
        libos.zalog = zalog
    libos.save()
    jurnalga_yoz(salon, rahbar, 'libos_tasdiqlandi', f'libos {libos.artikul}', f'narx {eski}',
                 f'narx {ijara_narxi}, tannarx {tannarx}')
    return libos


@transaction.atomic
def libosni_rad_etish(*, salon, rahbar, libos, sabab=''):
    """C-25: sotuvchi qo'shgan (tasdiq kutayotgan) libosni rahbar rad etadi — xato yoki takror yozuv katalogga chiqmaydi.
    Libos arxivga o'tadi (o'chirilmaydi: rasm va jurnal izi qoladi), sabab jurnalga yoziladi."""
    if not _rahbar(rahbar):
        raise KatalogXatosi('Libosni faqat rahbar rad etadi.')
    libos = Libos.objects.select_for_update().get(id=libos.id, salon=salon)
    if libos.holat != Libos.Holat.TASDIQ_KUTILMOQDA:
        raise KatalogXatosi('Libos tasdiq kutmayapti.')
    libos.holat = Libos.Holat.ARXIV
    libos.save(update_fields=['holat'])
    jurnalga_yoz(salon, rahbar, 'libos_rad_etildi', f'libos {libos.artikul}',
                 f"qo'shgan: {libos.qoshgan.ism if libos.qoshgan else '—'}", (sabab or '').strip()[:300] or 'sabab yozilmagan')
    return libos


# Qo'lda o'tkaziladigan holatlar (FT-3.9); «bosh/tozalashda» zakaz jarayonida o'zi o'zgaradi
# «Ta'mirda» holati faqat ta'mir jurnali orqali (catalog/tamir.py), shunda sana, narx va kunlar yoziladi
def tozalashni_yakunla(salon=None):
    """Bufer kuni o'tgan «tozalashda» liboslarni avtomatik «bo'sh» qiladi (qo'lda «Tozalandi» bosish shart emas).

    Bufer: libos > kategoriya > salon sozlamasi (bronlardagi bilan bir xil). «Tozalashda» holatiga libos faqat
    qaytarish orqali tushadi, shuning uchun oxirgi qaytarish sanasi bufer hisobining boshi. Ro'yxatlar, yangi zakaz va
    berish oldidan, shuningdek `tozalashni_yakunlash` buyrug'i (cron) chaqiradi. O'zgargan liboslar sonini qaytaradi.
    """
    from datetime import timedelta

    from django.db.models import OuterRef, Subquery

    from apps.orders.models import QaytarishAkti
    bugun = timezone.localdate()
    # Oxirgi qaytarish sanasi shu so'rovning o'zida (har libos uchun alohida so'rov emas)
    oxirgi = (QaytarishAkti.objects.filter(salon_id=OuterRef('salon_id'), zakaz__pozitsiyalar__libos=OuterRef('pk'))
              .order_by('-sana').values('sana')[:1])
    qs = (Libos.objects.filter(holat=Libos.Holat.TOZALASHDA).select_related('kategoriya')
          .annotate(oxirgi_qaytarish=Subquery(oxirgi)))
    if salon is not None:
        qs = qs.filter(salon=salon)
    standart, soni = {}, 0
    for libos in qs:
        if libos.oxirgi_qaytarish is None:
            continue
        if libos.salon_id not in standart:
            standart[libos.salon_id] = sozlama(libos.salon_id).bufer_kun
        if libos.oxirgi_qaytarish + timedelta(days=libos.samarali_bufer_kun(standart[libos.salon_id])) <= bugun:
            # Shartli yangilash: shu orada boshqa so'rov libosni ta'mirga yuborgan bo'lsa, «bo'sh» uning ustidan yozilmaydi
            soni += Libos.objects.filter(pk=libos.pk, holat=Libos.Holat.TOZALASHDA).update(holat=Libos.Holat.BOSH)
    return soni


QOLDA_HOLATLAR = (Libos.Holat.BOSH, Libos.Holat.SOTILDI,
                  Libos.Holat.HISOBDAN_CHIQARILDI, Libos.Holat.ARXIV)


@transaction.atomic
def libosni_ozgartirish(*, salon, rahbar, libos, **maydonlar):
    """Rahbar narx, tannarx, garov yoki holatni o'zgartiradi; narx o'zgarishi jurnalga (FT-3.7)."""
    if not _rahbar(rahbar):
        raise KatalogXatosi("Narx va tannarxni faqat rahbar o'zgartiradi.")
    libos = Libos.objects.select_for_update().get(id=libos.id, salon=salon)
    if libos.holat == Libos.Holat.TASDIQ_KUTILMOQDA:
        raise KatalogXatosi('Avval libosni tasdiqlang.')
    holat = maydonlar.pop('holat', None)
    # B-05: ma'lumot (artikul, nomi, kategoriya, o'lcham, rang) — har o'zgarish jurnalga; artikul salonda noyob
    eski_artikul = libos.artikul
    for nom in ('artikul', 'nomi', 'olcham', 'rang', 'kategoriya'):
        if nom not in maydonlar:
            continue
        qiymat = maydonlar.pop(nom)
        if isinstance(qiymat, str):
            qiymat = qiymat.strip()
        if nom in ('artikul', 'nomi') and not qiymat:
            raise KatalogXatosi('Artikul va nomi bo\'sh bo\'lmasligi kerak.')
        if nom == 'artikul' and qiymat != libos.artikul and Libos.objects.filter(
                salon=salon, artikul__iexact=qiymat).exclude(id=libos.id).exists():
            raise KatalogXatosi(f'«{qiymat}» artikuli salonda allaqachon bor.')
        eski = getattr(libos, nom)
        if qiymat == eski:
            continue
        if nom == 'kategoriya':
            if qiymat.salon_id != salon.id or qiymat.turi != qiymat.Turi.LIBOS:
                raise KatalogXatosi('Kategoriya topilmadi.')
            jurnalga_yoz(salon, rahbar, 'libos_kategoriyasi', f'libos {eski_artikul}', eski.nomi, qiymat.nomi)
        else:
            jurnalga_yoz(salon, rahbar, f'libos_{nom}_ozgardi', f'libos {eski_artikul}', eski, qiymat)
        setattr(libos, nom, qiymat)
    for nom, qiymat in maydonlar.items():
        eski = getattr(libos, nom)
        if qiymat is not None and qiymat != eski:
            setattr(libos, nom, qiymat)
            if nom in ('ijara_narxi', 'tannarx', 'zalog'):
                jurnalga_yoz(salon, rahbar, f'{nom}_ozgardi', f'libos {libos.artikul}', eski, qiymat)
    if holat and holat != libos.holat:
        if holat not in QOLDA_HOLATLAR:
            raise KatalogXatosi("Bu holatga qo'lda o'tkazib bo'lmaydi.")
        if libos.tamirlar.filter(tugagan__isnull=True).exists():
            raise KatalogXatosi("Libosda tugallanmagan ta'mir bor: avval ta'mirni tugating.")
        from apps.bookings.models import Bron
        if holat != Libos.Holat.BOSH and Bron.kelgusi().filter(libos=libos).exists():
            # aks holda mijozning zakazi sotilgan/arxivdagi libosga bog'liq qolib ketardi
            raise KatalogXatosi("Libosning kelgusi bronlari bor: avval zakazlarni boshqa libosga o'tkazing yoki bekor qiling.")
        jurnalga_yoz(salon, rahbar, 'libos_holati', f'libos {libos.artikul}', libos.holat, holat)
        libos.holat = holat
    libos.save()
    return libos


# --- Aksessuarlar (4.4) ---

@transaction.atomic
def aksessuar_qoshish(*, salon, xodim, nomi, kod, kategoriya, ijara_narxi=0, tannarx=None, soni=1):
    """Aksessuar turini va uning donalarini qo'shadi. Sotuvchi tannarx kirita olmaydi; uning aksessuari
    rahbar tasdig'ini kutadi (libos kabi, FT-3.5, FT-3.6)."""
    if kategoriya.salon_id != salon.id or kategoriya.turi != kategoriya.Turi.AKSESSUAR:
        raise KatalogXatosi('Aksessuar kategoriyasi topilmadi.')
    rahbar = _rahbar(xodim)
    if not rahbar and not sozlama(salon).sotuvchi_libos_qoshadi:
        raise KatalogXatosi("Aksessuarni faqat rahbar qo'shadi (sozlamalarda belgilangan).")
    if not rahbar:
        tannarx = None
    kod = kod.strip().upper()
    try:
        with transaction.atomic():
            a = Aksessuar.objects.create(
                salon=salon, nomi=nomi.strip(), kod=kod, kategoriya=kategoriya, ijara_narxi=ijara_narxi,
                tannarx=tannarx, qoshgan=xodim,
                holat=Aksessuar.Holat.FAOL if rahbar else Aksessuar.Holat.TASDIQ_KUTILMOQDA)  # tannarxsiz katalogga chiqmaydi
    except IntegrityError:
        raise KatalogXatosi(f'«{kod}» kodi salonda allaqachon bor.')
    donalar_qoshish(salon=salon, aksessuar=a, soni=soni, xodim=xodim)
    jurnalga_yoz(salon, xodim, 'aksessuar_qoshildi', f'aksessuar {kod}', '',
                 f'{a.nomi}, {soni} dona, narx {ijara_narxi}, holat {a.holat}')
    if not rahbar:  # libos kabi: tasdiq kutayotgan aksessuar haqida rahbar biladi (aks holda jimgina kutib qolardi)
        from apps.notify.services import rahbarlarga
        rahbarlarga(salon, 'yangi_libos',
                    f"{xodim.ism} yangi aksessuar qo'shdi: {a.kod} {a.nomi} ({soni} dona).\nNarx va tannarxni kiritib tasdiqlang.",
                    tasdiq_tugmalari('a', a.id, a.id, xodim.id))
    return a


@transaction.atomic
def donalar_qoshish(*, salon, aksessuar, soni, narx=None, xodim=None):
    """`soni` ta yangi dona; yorliqlar ketma-ket (FT-01, FT-02 ...), salon ichida noyob (FT-4.2).

    Donalar bitta partiya sifatida yoziladi: bir donasi `narx` (berilmasa — aksessuar tannarxi). Qaysi yetkazib
    beruvchidan olingani partiyaga keyin biriktiriladi (`yetkazib.aksessuar_xaridi_yoz`).
    """
    if not 1 <= soni <= 200:
        raise KatalogXatosi("Dona soni 1 dan 200 gacha bo'lishi kerak.")
    aksessuar = Aksessuar.objects.select_for_update().get(id=aksessuar.id, salon=salon)
    mavjud = aksessuar.donalar.count()
    yangi = [AksessuarDona(salon=salon, aksessuar=aksessuar, yorliq=f'{aksessuar.kod}-{mavjud + i:02d}')
             for i in range(1, soni + 1)]
    AksessuarDona.objects.bulk_create(yangi)
    return AksessuarPartiya.objects.create(salon=salon, aksessuar=aksessuar, soni=soni,
                                           narx=aksessuar.tannarx if narx is None else narx,
                                           sana=timezone.localdate(), kiritgan=xodim)


@transaction.atomic
def aksessuarni_tasdiqlash(*, salon, rahbar, aksessuar, ijara_narxi, tannarx):
    if not _rahbar(rahbar):
        raise KatalogXatosi('Aksessuarni faqat rahbar tasdiqlaydi.')
    a = Aksessuar.objects.select_for_update().get(id=aksessuar.id, salon=salon)
    if a.holat != Aksessuar.Holat.TASDIQ_KUTILMOQDA:
        raise KatalogXatosi('Aksessuar tasdiq kutmayapti.')
    a.ijara_narxi, a.tannarx, a.holat = ijara_narxi, tannarx, Aksessuar.Holat.FAOL
    a.save()
    a.partiyalar.filter(narx__isnull=True).update(narx=tannarx)  # sotuvchi qo'shgan donalar narxi
    jurnalga_yoz(salon, rahbar, 'aksessuar_tasdiqlandi', f'aksessuar {a.kod}', '',
                 f'narx {ijara_narxi}, tannarx {tannarx}')
    return a


@transaction.atomic
def aksessuarni_ozgartirish(*, salon, rahbar, aksessuar, **maydonlar):
    if not _rahbar(rahbar):
        raise KatalogXatosi("Narx va tannarxni faqat rahbar o'zgartiradi.")
    a = Aksessuar.objects.select_for_update().get(id=aksessuar.id, salon=salon)
    if a.holat == Aksessuar.Holat.TASDIQ_KUTILMOQDA:
        raise KatalogXatosi('Avval aksessuarni tasdiqlang.')
    if maydonlar.get('holat') == Aksessuar.Holat.ARXIV and a.holat != Aksessuar.Holat.ARXIV:
        from apps.bookings.models import AksessuarBron
        if AksessuarBron.kelgusi().filter(dona__aksessuar=a).exists():
            raise KatalogXatosi("Aksessuarning kelgusi bronlari bor: avval zakazlardan olib tashlang.")
    for nom, qiymat in maydonlar.items():
        eski = getattr(a, nom)
        if qiymat is not None and qiymat != eski:
            setattr(a, nom, qiymat)
            jurnalga_yoz(salon, rahbar, f'aksessuar_{nom}_ozgardi', f'aksessuar {a.kod}', eski, qiymat)
    a.save()
    return a
