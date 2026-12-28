from datetime import timedelta

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.utils import timezone
from psycopg.types.range import Range

from apps.catalog.models import Aksessuar, AksessuarDona, Libos
from apps.tenants.models import sozlama

from .models import AksessuarBron, Bron, LibosQulfi


class BandlikXatosi(Exception):
    """Libos shu sanalarga band yoki bron qilib bo'lmaydi."""


# Yangi zakazga faqat «bo'sh» libos (tozalashdagi va ta'mirdagi libos ro'yxatda chiqmaydi — talab).
# Lekin MAVJUD zakazni ko'chirishda libosning bugungi vaqtinchalik holati (tozalash, ta'mir) to'siq emas:
# ta'mir kelgusi bronlarni saqlaydi (tamir.py), ko'chirish ham o'sha bronni boshqa sanaga o'tkazadi xolos.
QAYTA_BRONLANADI = (Libos.Holat.BOSH, Libos.Holat.TOZALASHDA, Libos.Holat.TAMIRDA)


def bron_oraliq(libos, olib_ketish, qaytarish, standart_bufer=None):
    """Qaytarish kunidan keyin bufer kun ham band hisoblanadi (FT-2.4).

    Bufer: libos > kategoriya > salon sozlamasi. `standart_bufer` berilmasa sozlamadan o'qiladi
    (ro'yxat aylanayotganda bir marta o'qib uzatish kerak).
    """
    if standart_bufer is None:
        standart_bufer = sozlama(libos.salon_id).bufer_kun
    return Range(olib_ketish, qaytarish + timedelta(days=libos.samarali_bufer_kun(standart_bufer)), '[]')


def eng_yaqin_bosh_sana(libos, olib_ketish, qaytarish, bufer, bronlar):
    """Band libos shu davomiylikda eng erta qachon bo'sh bo'lishi (FT-2.2, S27). Topilmasa None.

    `bronlar` — libosning `olib_ketish` dan keyin tugaydigan faol bron oraliqlari (ro'yxat aylanayotganda
    bir martada olib uzatiladi).
    """
    davom = qaytarish - olib_ketish
    nomzod = olib_ketish
    for _ in range(60):
        oraliq = bron_oraliq(libos, nomzod, nomzod + davom, bufer)
        tosiqlar = [b for b in bronlar if _kesishadi(oraliq, b)]
        if not tosiqlar:
            return nomzod
        # yuqori chegara kirmaydi: bron va bufer tugagandan keyingi birinchi kun
        nomzod = max(_chegaralar(b)[1] for b in tosiqlar)
    return None


def _chegaralar(r):
    """Sana oralig'i `[boshi, oxiri)` ko'rinishida — chegaralar `[]` yoki `[)` bo'lishi mumkin."""
    return ((r.lower if r.lower_inc else r.lower + timedelta(days=1)),
            (r.upper + timedelta(days=1) if r.upper_inc else r.upper))


def _kesishadi(a, b):
    """Ikki sana oralig'i kesishadimi (PostgreSQL `&&` kabi)."""
    a1, a2 = _chegaralar(a)
    b1, b2 = _chegaralar(b)
    return a1 < b2 and b1 < a2


def bosh_liboslar(salon, olib_ketish, qaytarish, bandlarni_korsat=False, xodim=None, q=''):
    """Tanlangan oraliqda bo'sh liboslar (FT-2.2, FT-2.3).

    `bandlarni_korsat=True` bo'lsa, band liboslar ham `(libos, band)` ko'rinishida qaytadi.
    `q` — artikul yoki nom bo'yicha qidiruv: unda band libos har doim chiqadi (FT-2.2).
    Band libosga `eng_yaqin_bosh` (sana yoki None) qo'yiladi.
    """
    from apps.catalog.services import tozalashni_yakunla
    tozalashni_yakunla(salon)  # bufer kuni o'tgan «tozalashda» liboslar ro'yxatga qaytadi
    liboslar = (Libos.objects.filter(salon=salon, holat=Libos.Holat.BOSH)
                .select_related('kategoriya').prefetch_related('rasmlar'))
    q = (q or '').strip()
    if q:
        liboslar = liboslar.filter(Q(artikul__icontains=q) | Q(nomi__icontains=q))
        bandlarni_korsat = True
    natija = []
    bufer = sozlama(salon).bufer_kun
    liboslar = list(liboslar)
    if not liboslar:
        return natija
    # Har libosga alohida so'rov o'rniga (yuzlab libosda sekin edi): eng katta bufer bilan qamrovchi oraliqdagi
    # bronlar va qulflar bir martada olinadi, har libosning o'z oralig'i bilan kesishishi shu yerda tekshiriladi.
    qamrov = Range(olib_ketish, qaytarish + timedelta(days=max(l.samarali_bufer_kun(bufer) for l in liboslar)), '[]')
    bronlar, qulflar = {}, {}
    for libos_id, b_oraliq in (Bron.faol().filter(salon=salon, libos__in=liboslar, oraliq__overlap=qamrov)
                               .values_list('libos_id', 'oraliq')):
        bronlar.setdefault(libos_id, []).append(b_oraliq)
    if xodim is not None:
        for libos_id, q_oraliq in (LibosQulfi.objects.filter(libos__in=liboslar, oraliq__overlap=qamrov,
                                                             tugaydi__gt=timezone.now())
                                   .exclude(xodim=xodim).values_list('libos_id', 'oraliq')):
            qulflar.setdefault(libos_id, []).append(q_oraliq)
    keyingi = {}  # band liboslarning eng yaqin bo'sh sanasi uchun qamrovdan keyingi bronlar ham kerak
    if bandlarni_korsat and bronlar:
        for libos_id, b_oraliq in (Bron.faol().filter(salon=salon, libos_id__in=list(bronlar),
                                                      oraliq__endswith__gt=olib_ketish)
                                   .values_list('libos_id', 'oraliq')):
            keyingi.setdefault(libos_id, []).append(b_oraliq)
    qaytmagan = qaytmagan_liboslar(salon)
    for libos in liboslar:
        oraliq = bron_oraliq(libos, olib_ketish, qaytarish, bufer)
        band = (any(_kesishadi(oraliq, b) for b in bronlar.get(libos.id, ()))
                or (libos.id in qaytmagan and olib_ketish <= _qaytishi_mumkin(libos, bufer)))
        if not band or bandlarni_korsat:
            libos.qulflangan = not band and any(_kesishadi(oraliq, q) for q in qulflar.get(libos.id, ()))
            # kechikkan (hali qaytmagan) libos qachon bo'shashi noma'lum — taxmin qilinmaydi
            libos.eng_yaqin_bosh = (eng_yaqin_bosh_sana(libos, olib_ketish, qaytarish, bufer,
                                                        keyingi.get(libos.id, []))
                                    if band and libos.id not in qaytmagan else None)
            natija.append((libos, band))
    return natija


def qaytmagan_liboslar(salon, zakaz=None):
    """C-08: qaytarish kuni o'tgan, lekin hali mijozdan qaytmagan («Berildi») liboslar — {libos_id: zakaz}.

    Ularning broni tugagan, ammo libos salonda yo'q: bugungi (va bufer kunlaridagi) yangi bronga berilmaydi.
    """
    from apps.orders.models import Zakaz, ZakazPozitsiya
    qs = (ZakazPozitsiya.objects.filter(zakaz__salon=salon, zakaz__holat=Zakaz.Holat.BERILDI,
                                        zakaz__qaytarish__lt=timezone.localdate()).select_related('zakaz'))
    if zakaz is not None:
        qs = qs.exclude(zakaz=zakaz)
    return {p.libos_id: p.zakaz for p in qs}


def band_davrlar(salon, dan, gacha):
    """[dan, gacha] ga tushadigan bronlarning haqiqiy band kunlari (Bandlik kalendari va «Bandlik» hisoboti uchun bitta
    hisob): {libos_id: [{bron, dan, gacha, band_gacha, kechikkan}]}, sanasi bo'yicha. `band_gacha` — tozalash kuni bilan.

    Reja emas, haqiqat: kechikkan (hali mijozdagi) libos bugungacha va tozalash kunlarida band, kech qaytgani — qaytgan
    kunigacha, erta qaytgani — qaytgan kunida tugaydi. Cho'zilgan davr shu libosning keyingi broniga o'tmaydi.
    """
    from apps.orders.models import Zakaz
    bugun = timezone.localdate()
    standart = sozlama(salon).bufer_kun
    bronlar = (Bron.faol().filter(salon=salon, oraliq__startswith__lte=gacha)
               .filter(Q(oraliq__endswith__gt=dan) | Q(zakaz__qaytarish_akti__sana__gte=dan - timedelta(days=60))
                       | Q(zakaz__holat=Zakaz.Holat.BERILDI, zakaz__qaytarish__lt=bugun))
               .select_related('libos__kategoriya', 'zakaz__mijoz', 'zakaz__qaytarish_akti'))
    natija = {}
    for b in bronlar:
        z = b.zakaz
        akt = getattr(z, 'qaytarish_akti', None) if z else None
        band_oxiri = b.oraliq.upper - timedelta(days=1)
        oxiri = z.qaytarish if z else band_oxiri
        kechikkan = bool(z and not akt and z.holat == Zakaz.Holat.BERILDI and z.qaytarish < bugun)
        qaytgan = akt.sana if akt else bugun if kechikkan else None
        if qaytgan and qaytgan > oxiri:
            band_oxiri = max(band_oxiri, qaytgan + timedelta(days=b.libos.samarali_bufer_kun(standart)))
        natija.setdefault(b.libos_id, []).append({
            'bron': b, 'dan': z.olib_ketish if z else b.oraliq.lower, 'gacha': qaytgan or oxiri,
            'band_gacha': band_oxiri, 'reja': b.oraliq.upper - timedelta(days=1), 'kechikkan': kechikkan})
    for libos_id, davrlar in natija.items():
        davrlar.sort(key=lambda d: d['dan'])
        for d, keyingi in zip(davrlar, davrlar[1:]):
            chegara = max(keyingi['dan'] - timedelta(days=1), d['reja'])
            d['band_gacha'] = min(d['band_gacha'], chegara)
            d['gacha'] = min(d['gacha'], d['band_gacha'])
        natija[libos_id] = [d for d in davrlar if d['band_gacha'] >= dan and d['dan'] <= gacha]
    return natija


def _qaytishi_mumkin(libos, bufer):
    """Kechikkan libos eng erta qachon ijaraga chiqishi mumkin: bugun qaytsa ham tozalash (bufer) kunlari kerak."""
    return timezone.localdate() + timedelta(days=libos.samarali_bufer_kun(bufer))


def _qaytganini_tekshir(salon, libos, olib_ketish, zakaz=None):
    kech = qaytmagan_liboslar(salon, zakaz).get(libos.id)
    if kech and olib_ketish <= _qaytishi_mumkin(libos, sozlama(salon).bufer_kun):
        raise BandlikXatosi(f"«{libos.nomi}» hali mijozdan qaytmagan (zakaz #{kech.raqam}, qaytarish "
                            f"{kech.qaytarish:%d.%m.%Y} edi) — bu sanalarga berib bo'lmaydi.")


@transaction.atomic
def bron_qilish(*, salon, libos, olib_ketish, qaytarish, xodim, avans_bor=False, zakaz=None, qayta=False, muddati=None):
    """Libosni sanalarga band qiladi. Ikki marta bron bazadagi cheklov bilan ham to'xtatiladi.

    `qayta=True` — mavjud zakazning o'sha libosini yangi sanaga ko'chirish (QAYTA_BRONLANADI).
    `muddati` — avanssiz bronning eski muddati: ko'chirish/almashtirish uni uzaytirmasin (FT-2.5).
    """
    if qaytarish < olib_ketish:
        raise BandlikXatosi('Qaytarish sanasi olib ketishdan oldin bo\'lishi mumkin emas.')
    # Libos qulflanib, holati qayta o'qiladi (328): shu payt boshqa qurilmada sotilayotgan, arxivlanayotgan yoki ta'mirga
    # berilayotgan libosga eski holat bo'yicha bron yozilib qolmasin
    holat = (Libos.objects.select_for_update(no_key=True).filter(id=libos.id, salon=salon).values_list('holat', flat=True).first())
    if holat not in (QAYTA_BRONLANADI if qayta else (Libos.Holat.BOSH,)):
        raise BandlikXatosi('Libos mavjud emas yoki bron qilib bo\'lmaydi.')

    oraliq = bron_oraliq(libos, olib_ketish, qaytarish)
    if boshqa_qulf(libos, oraliq, xodim).exists():
        raise BandlikXatosi("Hozir boshqa sotuvchi rasmiylashtiryapti.")
    _qaytganini_tekshir(salon, libos, olib_ketish, zakaz)
    # Muddati o'tgan vaqtinchalik bronlar libosni band ushlab turmasligi uchun o'chiriladi (FT-2.5).
    _muddati_otganlarni_boshat(Bron.objects.filter(salon=salon, libos=libos, oraliq__overlap=oraliq,
                                                  turi=Bron.Turi.VAQTINCHALIK, muddati__lt=timezone.now()), zakaz)
    try:
        with transaction.atomic():
            return Bron.objects.create(
                salon=salon, libos=libos, oraliq=oraliq, yaratgan=xodim, zakaz=zakaz,
                turi=Bron.Turi.MUSTAHKAM if avans_bor else Bron.Turi.VAQTINCHALIK,
                muddati=None if avans_bor else muddati or _yangi_muddat(salon),
            )
    except IntegrityError:
        raise BandlikXatosi('Libos shu sanalarga band bo\'lib qoldi.')


def _yangi_muddat(salon):
    return timezone.now() + timedelta(hours=sozlama(salon).vaqtinchalik_bron_soat)


def _muddati_otganlarni_boshat(bronlar, zakaz=None):
    """Muddati o'tgan vaqtinchalik bronlarni bo'shatadi. Bron zakazga tegishli bo'lsa zakazning o'zi bekor qilinadi
    (cron kabi) — aks holda u bronsiz «vaqtinchalik» bo'lib qolar va keyin avans olib, band libosni ikkinchi marta bron qilardi."""
    from apps.orders.changes import muddati_otganlarni_bekor_qil
    zakaz_idlar = set(bronlar.exclude(zakaz__isnull=True).values_list('zakaz_id', flat=True)) - {getattr(zakaz, 'id', None)}
    if zakaz_idlar:
        muddati_otganlarni_bekor_qil(zakaz_idlar=zakaz_idlar)
    bronlar.delete()  # zakazsiz va (pul olingani uchun) bekor qilinmagan zakazlarning muddati o'tgan bronlari


def boshqa_qulf(libos, oraliq, xodim):
    """Boshqa xodim qo'ygan, muddati o'tmagan qulflar."""
    return (LibosQulfi.objects.filter(libos=libos, oraliq__overlap=oraliq, tugaydi__gt=timezone.now())
            .exclude(xodim=xodim))


@transaction.atomic
def qulflash(*, salon, libos, olib_ketish, qaytarish, xodim):
    """Libosni shu sanalar uchun xodimga qulflaydi. Band yoki boshqa xodimda qulf bo'lsa xato."""
    libos = Libos.objects.select_for_update().get(id=libos.id, salon=salon)  # qulflash poygasiga qarshi
    if libos.holat != Libos.Holat.BOSH:  # ro'yxat ochiq turganda sotilgan yoki ta'mirga berilgan (337)
        raise BandlikXatosi('Libos mavjud emas yoki bron qilib bo\'lmaydi.')
    oraliq = bron_oraliq(libos, olib_ketish, qaytarish)
    if Bron.faol().filter(salon=salon, libos=libos, oraliq__overlap=oraliq).exists():
        raise BandlikXatosi("Libos shu sanalarga band.")
    _qaytganini_tekshir(salon, libos, olib_ketish)
    if boshqa_qulf(libos, oraliq, xodim).exists():
        raise BandlikXatosi("Hozir boshqa sotuvchi rasmiylashtiryapti.")
    LibosQulfi.objects.filter(libos=libos, xodim=xodim).delete()
    return LibosQulfi.objects.create(
        salon=salon, libos=libos, oraliq=oraliq, xodim=xodim,
        tugaydi=timezone.now() + timedelta(minutes=sozlama(salon).qulf_daqiqa))


def qulfni_olish(libos, xodim):
    LibosQulfi.objects.filter(libos=libos, xodim=xodim).delete()


# --- Aksessuarlar (4.4): har bir dona alohida band qilinadi ---

def aksessuar_bufer(aksessuar, standart_bufer=None):
    """Aksessuar bufer kunlari: kategoriya > salon sozlamasi."""
    if aksessuar.kategoriya.bufer_kun is not None:
        return aksessuar.kategoriya.bufer_kun
    return sozlama(aksessuar.salon_id).bufer_kun if standart_bufer is None else standart_bufer


def aksessuar_oraliq(aksessuar, olib_ketish, qaytarish, standart_bufer=None):
    return Range(olib_ketish, qaytarish + timedelta(days=aksessuar_bufer(aksessuar, standart_bufer)), '[]')


# Libosdagi QAYTA_BRONLANADI kabi: mavjud zakazni ko'chirishda donaning bugungi ta'miri to'siq emas
QAYTA_BRONLANADI_DONA = (AksessuarDona.Holat.BOSH, AksessuarDona.Holat.TAMIRDA)


def qaytmagan_donalar(aksessuar):
    """C-08 aksessuarda: qaytarish kuni o'tgan, lekin hali mijozdan qaytmagan («Berildi») zakazdagi donalar id lari.
    Ularning broni tugagan, ammo dona salonda yo'q (`qaytmagan_liboslar` kabi)."""
    from apps.orders.models import Zakaz, ZakazAksessuar
    return set(ZakazAksessuar.objects.filter(dona__aksessuar=aksessuar, zakaz__holat=Zakaz.Holat.BERILDI,
                                             zakaz__qaytarish__lt=timezone.localdate()).values_list('dona_id', flat=True))


def bosh_donalar(aksessuar, oraliq, holatlar=(AksessuarDona.Holat.BOSH,), standart_bufer=None):
    """Oraliqda band bo'lmagan, ishlatishga yaroqli donalar (yorliq tartibida).

    Kech qolgan (hali qaytmagan) dona bugun qaytsa ham bufer kunlari kerak — shu kungacha boshlanadigan oraliqqa berilmaydi.
    """
    band = AksessuarBron.faol().filter(oraliq__overlap=oraliq).values('dona_id')
    donalar = list(aksessuar.donalar.filter(holat__in=holatlar).exclude(id__in=band))
    if donalar and _chegaralar(oraliq)[0] <= timezone.localdate() + timedelta(days=aksessuar_bufer(aksessuar, standart_bufer)):
        kech = qaytmagan_donalar(aksessuar)
        donalar = [d for d in donalar if d.id not in kech]
    return donalar


def _filial_donalari(donalar, filial_id, qattiq=None):
    """Filialdagi va filialga biriktirilmagan donalar (avval o'z filialiniki). Boshqa filial donasi olinmaydi — filiallar
    aralashmaydi (egasi, 2026-12-21); uni rahbar shu filialga ko'chiradi. `filial_id` yo'q — hammasi."""
    if not filial_id or not donalar:
        return donalar
    # bir nechta filialli salonda filialsiz dona hech qaysi filialniki emas — uni rahbar avval taqsimlaydi
    if qattiq is None:
        from apps.tenants.filial_biriktirish import bir_nechta_filial
        qattiq = bir_nechta_filial(donalar[0].salon_id)
    ruxsat = (filial_id,) if qattiq else (filial_id, None)
    return sorted([d for d in donalar if d.filial_id in ruxsat], key=lambda d: d.filial_id != filial_id)


def _filial_tartibi(donalar, zakaz):
    return _filial_donalari(donalar, zakaz.filial_id if zakaz is not None else None)


def bosh_aksessuarlar(salon, olib_ketish, qaytarish, filial_id=None):
    """[(aksessuar, bo'sh donalar soni)] — kamida bitta bo'sh donasi borlari (FT-4.2); `filial_id` — shu filialda."""
    natija = []
    bufer = sozlama(salon).bufer_kun
    from apps.tenants.filial_biriktirish import bir_nechta_filial
    qattiq = bir_nechta_filial(salon) if filial_id else False  # har aksessuar uchun qayta so'ramaslik
    for a in (Aksessuar.objects.filter(salon=salon, holat=Aksessuar.Holat.FAOL)
              .select_related('kategoriya').order_by('kategoriya__tartib', 'nomi')):
        soni = len(_filial_donalari(bosh_donalar(a, aksessuar_oraliq(a, olib_ketish, qaytarish, bufer), standart_bufer=bufer),
                                    filial_id, qattiq))
        if soni:
            natija.append((a, soni))
    return natija


@transaction.atomic
def aksessuar_bron_qilish(*, salon, aksessuar, soni, olib_ketish, qaytarish, avans_bor=False, zakaz=None,
                          qayta=False, avvalgi=(), muddati=None):
    """Aksessuardan `soni` dona band qiladi va band qilingan donalarni qaytaradi.

    Yetarli bo'sh dona bo'lmasa hech narsa band qilinmaydi. Poyga holatida bazadagi cheklov
    ushlagan donadan keyingisi sinab ko'riladi. `qayta=True` — mavjud zakazni ko'chirish: ta'mirdagi dona ham
    olinadi va zakazning `avvalgi` donalari birinchi sinaladi (mijoz o'sha donani ko'rgan bo'lishi mumkin).
    """
    # Aksessuar qulflanib, holati qayta o'qiladi — libosdagi kabi (328): shu payt rahbar arxivga o'tkazayotgan aksessuarga
    # eski obyektdagi «faol» bo'yicha kelgusi bron yozilib qolmasin (arxivlash ham shu qatorni qulflab bronlarni tekshiradi)
    holat = (Aksessuar.objects.select_for_update(no_key=True).filter(id=aksessuar.id, salon=salon)
             .values_list('holat', flat=True).first())
    if holat != Aksessuar.Holat.FAOL:
        raise BandlikXatosi('Aksessuar mavjud emas.')
    if soni < 1:
        raise BandlikXatosi("Aksessuar soni kamida 1 bo'lishi kerak.")
    if qaytarish < olib_ketish:
        raise BandlikXatosi("Qaytarish sanasi olib ketishdan oldin bo'lishi mumkin emas.")
    oraliq = aksessuar_oraliq(aksessuar, olib_ketish, qaytarish)
    _muddati_otganlarni_boshat(AksessuarBron.objects.filter(
        dona__aksessuar=aksessuar, oraliq__overlap=oraliq, turi=Bron.Turi.VAQTINCHALIK,
        muddati__lt=timezone.now()), zakaz)
    olingan = []
    avvalgi = {d.id for d in avvalgi}
    hammasi = bosh_donalar(aksessuar, oraliq, QAYTA_BRONLANADI_DONA if qayta else (AksessuarDona.Holat.BOSH,))
    # zakazning o'z donasi boshqa filialga ko'chirilgan bo'lsa ham (rahbar ogohlantirishga rozi bo'lgan) — o'zida qoladi
    donalar = [d for d in hammasi if d.id in avvalgi] + [d for d in _filial_tartibi(hammasi, zakaz) if d.id not in avvalgi]
    holatlar = QAYTA_BRONLANADI_DONA if qayta else (AksessuarDona.Holat.BOSH,)
    for dona in donalar:
        # libosdagi kabi: shu lahzada ta'mirga berilgan yoki yo'qolgan dona olinmaydi; (755) boshqa filialga ko'chirilgani ham —
        # filial tanlovi qulfsiz o'qilgan, ko'chirilgan dona zakaz bilan eski filialda band bo'lib qolardi
        holat, filial_id = (AksessuarDona.objects.select_for_update(no_key=True).filter(id=dona.id)
                            .values_list('holat', 'filial_id').first() or (None, None))
        if holat not in holatlar or (filial_id != dona.filial_id and dona.id not in avvalgi):
            continue
        try:
            with transaction.atomic():
                AksessuarBron.objects.create(
                    salon=salon, dona=dona, oraliq=oraliq, zakaz=zakaz,
                    turi=Bron.Turi.MUSTAHKAM if avans_bor else Bron.Turi.VAQTINCHALIK,
                    muddati=None if avans_bor else muddati or _yangi_muddat(salon))
            olingan.append(dona)
        except IntegrityError:
            continue
        if len(olingan) == soni:
            return olingan
    # Bo'sh donalar bor, lekin zakaz filialida emas (boshqa filialda yoki biriktirilmagan): «bo'sh emas» chalg'itardi.
    # Xabar betaraf — qayerda borligini aytmaydi (sotuvchiga ham chiqadi; filiallar bir-birini ko'rmaydi).
    if zakaz is not None and zakaz.filial_id and len(hammasi) >= soni:
        raise BandlikXatosi(f"«{aksessuar.nomi}» aksessuarining «{zakaz.filial.nomi}» filialida {soni} ta bo'sh donasi yo'q.")
    raise BandlikXatosi(f"«{aksessuar.nomi}» aksessuaridan {soni} dona bo'sh emas.")


@transaction.atomic
def donani_almashtir(qator, faqat_salonda=False):
    """Zakazdagi aksessuar donasini (`ZakazAksessuar`) shu aksessuarning boshqa bo'sh donasiga almashtiradi: bron yangi
    donaga o'tadi (oraliq, turi, muddati o'zgarmaydi), narx o'zgarmaydi. Bo'sh dona bo'lmasa — None.

    Dona salonda bo'lmaganda ishlatiladi: hali oldingi mijozdan qaytmagan, yo'qolgan yoki ta'mirda. `faqat_salonda` —
    hozir beriladi: boshqa mijozda turgan («Berildi») dona o'rniga olinmaydi (bron oraliqlari kesishmasa ham).
    """
    from apps.orders.models import Zakaz, ZakazAksessuar
    eski = qator.dona
    bron = AksessuarBron.objects.select_for_update().filter(zakaz=qator.zakaz, dona=eski).first()
    if bron is None:
        return None
    mijozda = (set(ZakazAksessuar.objects.filter(dona__aksessuar_id=eski.aksessuar_id, zakaz__holat=Zakaz.Holat.BERILDI)
                   .values_list('dona_id', flat=True)) if faqat_salonda else set())
    for dona in _filial_tartibi(bosh_donalar(eski.aksessuar, bron.oraliq), qator.zakaz):
        if dona.id == eski.id or dona.id in mijozda:
            continue
        try:
            with transaction.atomic():
                AksessuarBron.objects.create(salon_id=bron.salon_id, dona=dona, oraliq=bron.oraliq, zakaz=qator.zakaz,
                                             turi=bron.turi, muddati=bron.muddati)
            # zakazga qo'shilgan vaqti o'sha-o'sha: chegirma qaysi buyumga berilgani shundan bilinadi (331)
            AksessuarBron.objects.filter(dona=dona, zakaz=qator.zakaz).update(yaratilgan=bron.yaratilgan)
        except IntegrityError:
            continue  # poyga: shu orada boshqa zakaz olgan — keyingisi
        bron.delete()
        qator.dona = dona
        qator.save(update_fields=['dona'])
        return dona
    return None
