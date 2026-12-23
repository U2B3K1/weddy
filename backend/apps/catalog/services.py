import re

from django.db import IntegrityError, transaction
from django.db.models import F, Max, Min
from django.db.models.functions import Greatest
from django.utils import timezone

from apps.tenants.models import Xodim, jurnalga_yoz, sozlama
from apps.tenants.models import jurnalga_yoz as _jurnal

from .models import Aksessuar, AksessuarDona, AksessuarPartiya, Libos, LibosToplami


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
def toplamni_tasdiqlash(*, salon, rahbar, tur, dan_id, gacha_id, xodim_id, tannarx, ijara_narxi=None, jami=False):
    """To'plamni Telegram'dan tasdiqlaydi: `tannarx` — bittasiniki (hammasiga bir xil) yoki `jami=True` bo'lsa butun
    to'plamniki (ijara narxiga qarab bo'linadi, ilovadagi kabi). Ijara narxi — sotuvchi kiritgani; `ijara_narxi` faqat
    narxi yo'qlariga (bunda majburiy). Tasdiqlanganlar sonini qaytaradi (boshqa yo'l bilan hal bo'lganlar kirmaydi)."""
    if not _rahbar(rahbar):
        raise KatalogXatosi('Faqat rahbar tasdiqlaydi.')
    if not tannarx or tannarx <= 0:
        raise KatalogXatosi('Tannarxni kiriting.')
    toplam = tasdiq_toplami(tur, dan_id, gacha_id, xodim_id, salon.id)
    narxlar = [obj.ijara_narxi or ijara_narxi for obj in toplam]  # sotuvchi yozgan narx ustidan yozilmaydi (331)
    if any(not n or n <= 0 for n in narxlar):
        raise KatalogXatosi('Ijara narxi kiritilmagan.')
    tannarxlar = bolib_chiq(tannarx, narxlar) if jami and toplam else [tannarx] * len(toplam)
    for obj, narx, tn in zip(toplam, narxlar, tannarxlar):
        if tur == 'l':
            libosni_tasdiqlash(salon=salon, rahbar=rahbar, libos=obj, ijara_narxi=narx, tannarx=tn, jurnal=len(toplam) == 1)
        else:
            aksessuarni_tasdiqlash(salon=salon, rahbar=rahbar, aksessuar=obj, ijara_narxi=narx, tannarx=tn)
    if tur == 'l' and len(toplam) > 1:  # 100 ta libos — jurnalda 100 qator emas, bitta (ilovadagi kabi)
        jurnalga_yoz(salon, rahbar, 'libos_tasdiqlandi', f'{len(toplam)} ta libos (Telegram)', '',
                     f'{_oraliq(toplam)}, tannarx jami {sum(tannarxlar)}'[:300])
        if jami:
            tp_id = {o.toplam_id for o in toplam if o.toplam_id}
            if len(tp_id) == 1:
                LibosToplami.objects.filter(id=tp_id.pop(), jami_summa__isnull=True).update(jami_summa=tannarx)
    return len(toplam)


OMMAVIY_MAKS = 500  # bir safarda qo'shiladigan liboslar: «100 dan 20000 gacha» kabi xato terishga qarshi
ARTIKUL_MAKS = 50   # Libos.artikul maydoni uzunligi


def oraliq_artikullari(prefiks, dan, gacha, xona=0):
    """Prefiks va raqamlar oralig'i (ikkala chegara ham kiradi) → artikullar: «LB», 100, 200 → LB100 … LB200.
    `xona` — raqam kamida necha xonali bo'lsin (boshi nol bilan): «001» dan boshlansa 3 → LB001, LB002 …"""
    return [f'{prefiks}{n:0{xona}d}' for n in range(dan, gacha + 1)]


def _xarid_tolovi(*, salon, rahbar, yb, xarid, tolandi, izoh):
    """Ko'plab xarid uchun to'lov (egasi, 2026-12-11: «qarzsiz naqdga olinishi ham mumkin»): `tolandi` — hozir to'langan
    summa (xarid summasi — naqd, to'liq; 0 — hammasi qarzga; oradagi — qisman). Berilmasa (None) — avvalgidek hammasi qarz.
    Pul kassadan chiqmaydi (rahbar o'zi to'laydi), shuning uchun faqat yetkazib beruvchi to'lovi yoziladi."""
    from .models import YetkazibBeruvchiTolov
    summa = 0 if tolandi is None else tolandi
    if summa < 0:
        raise KatalogXatosi("To'langan summa manfiy bo'lishi mumkin emas.")
    # ortig'i yozilmaydi: ekran «to'liq» uchun o'zi hisoblagan summani yuboradi — avval bor artikullar o'tkazilsa,
    # haqiqiy xarid kichikroq bo'ladi (oldindan to'lov yetkazib beruvchilar bo'limida alohida kiritiladi)
    summa = min(summa, xarid)
    if yb is not None and summa:
        YetkazibBeruvchiTolov.objects.create(salon=salon, yetkazib_beruvchi=yb, sana=timezone.localdate(), summa=summa,
                                             izoh=izoh[:300], kiritgan=rahbar)
    return summa


def jamini_bolish(jami, n):
    """Jami tannarxni n ta libosga teng bo'ladi: qoldiq so'mlar birinchilariga 1 so'mdan — yig'indi aynan `jami`
    (yetkazib beruvchi qarzi kiritilgan summaga teng chiqadi). 303 000 000 / 101 → 3 000 000 dan."""
    asos, qoldiq = divmod(jami, n)
    return [asos + (1 if i < qoldiq else 0) for i in range(n)]



def narxga_bolish(jami, narxlar):
    """Jami summani ijara narxiga mutanosib bo'ladi (egasi, 2026-12-11: qimmat libos xariddan ko'proq ulush oladi):
    3 mln'lik libos 1.5 mln'likdan 2 baravar. Yig'indi aynan `jami` (qoldiq — kasr qismi kattalariga 1 so'mdan).
    Biror libosning narxi hali yo'q (0) bo'lsa — mutanosiblik ma'nosiz, teng bo'linadi."""
    n = len(narxlar)
    if not n:
        return []
    if any(not x or x <= 0 for x in narxlar):
        return jamini_bolish(jami, n)
    umumiy = sum(narxlar)
    asos = [jami * x // umumiy for x in narxlar]
    qoldiq = jami - sum(asos)
    tartib = sorted(range(n), key=lambda i: (-(jami * narxlar[i] % umumiy), i))
    for i in tartib[:qoldiq]:
        asos[i] += 1
    return asos


def bolib_chiq(jami, narxlar, bolish='narx'):
    return narxga_bolish(jami, narxlar) if bolish == 'narx' else jamini_bolish(jami, len(narxlar))


@transaction.atomic
def liboslarni_ommaviy_qoshish(*, salon, xodim, kategoriya, prefiks, dan, gacha, xona=0, nomi='',
                               ijara_narxi=0, zalog=0, tannarx=None, jami_tannarx=None, filial=None,
                               yetkazib_beruvchi=None, qatorlar=None, tolandi=None, toplam_nomi='', izoh='',
                               bolish='narx'):
    """Bir nechta libosni bir safarda qo'shish: prefiks + raqamlar oralig'i, bitta kategoriya (masalan, LB100–LB200).

    Qoidalar bittalab qo'shish bilan bir xil (`_qoshish_ruxsati`). Umumiy qiymatlar (nom, ijara narxi, garov, tannarx)
    hammasiga; `qatorlar` — {artikul: {olcham, rang, ijara_narxi, tannarx}} — shu libos uchun alohida qiymat
    (egasi, 2026-12-11: «bir to'plamda liboslar har xil»). Tannarx bittasiniki (`tannarx`) yoki butun to'plamniki
    (`jami_tannarx`, teng bo'linadi). Ijara narxi va tannarxi bor libos (rahbar qo'shganda) darhol katalogga chiqadi,
    qolgani — «Tasdiq kutilmoqda». Yetkazib beruvchi (faqat rahbar) — hammasiga: tannarxlar uning qarziga qo'shiladi.
    Salonda bor artikullar o'tkazib yuboriladi. Hammasi bitta `LibosToplami` ga yoziladi; jurnalga bitta yozuv,
    sotuvchi qo'shgan bo'lsa rahbarga bitta xabar.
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
    if not rahbar:  # sotuvchi tannarx kirita olmaydi va yetkazib beruvchini ko'rmaydi
        tannarx = jami_tannarx = yetkazib_beruvchi = tolandi = None
        qatorlar = {a: {k: v for k, v in q.items() if k != 'tannarx'} for a, q in (qatorlar or {}).items()}
    if tannarx is not None and jami_tannarx is not None:
        raise KatalogXatosi("Tannarxni bittasiniki yoki to'plamniki deb kiriting — ikkalasini emas.")
    if yetkazib_beruvchi is not None and yetkazib_beruvchi.salon_id != salon.id:
        raise KatalogXatosi('Yetkazib beruvchi topilmadi.')
    qatorlar = qatorlar or {}
    # katta-kichik harf farq qilmaydi: «a12» bor bo'lsa «A12» o'tkazib yuboriladi
    mavjud = {a.lower() for a in Libos.objects.filter(salon=salon).values_list('artikul', flat=True)}
    bor = {a for a in artikullar if a.lower() in mavjud}
    yangi = [a for a in artikullar if a not in bor]
    if not yangi:
        raise KatalogXatosi(f"{artikullar[0]}–{artikullar[-1]} oralig'idagi hamma artikul salonda allaqachon bor.")
    if jami_tannarx is not None and bor:
        # to'plam summasi qolganlariga jimgina bo'linib, har birining tannarxi oshib ketardi (4 ta libos 4 mln, biri bor —
        # qolgan 3 tasi 1,33 mln dan): qaysi libos xaridda ekanini rahbar o'zi hal qiladi
        royxat = ', '.join(sorted(bor, key=artikullar.index)[:10]) + (' …' if len(bor) > 10 else '')
        raise KatalogXatosi(f"Salonda allaqachon bor: {royxat}. Jami tannarx qolgan liboslarga bo'linib, har birining "
                            "tannarxi oshib ketadi. Oraliqni tuzating yoki tannarxni har libosga alohida kiriting.")
    if jami_tannarx is not None:
        if any(qatorlar.get(a, {}).get('tannarx') is not None for a in yangi):
            raise KatalogXatosi("To'plam uchun jami tannarx kiritilganda har libosga alohida tannarx yozilmaydi.")
        narxlar = [qatorlar.get(a, {}).get('ijara_narxi') if qatorlar.get(a, {}).get('ijara_narxi') is not None
                   else ijara_narxi for a in yangi]
        tannarxlar = dict(zip(yangi, bolib_chiq(jami_tannarx, narxlar, bolish)))
    else:
        tannarxlar = {a: qatorlar.get(a, {}).get('tannarx', tannarx) for a in yangi}
    nomi = (nomi or '').strip() or kategoriya.nomi
    toplam = LibosToplami.objects.create(salon=salon, qoshgan=xodim, kategoriya=kategoriya,
                                         yetkazib_beruvchi=yetkazib_beruvchi, birinchi=yangi[0], oxirgi=yangi[-1],
                                         soni=len(yangi), nomi=(toplam_nomi or '').strip()[:120],
                                         izoh=(izoh or '').strip()[:500], sana=timezone.localdate(),
                                         jami_summa=jami_tannarx)
    obyektlar = []
    for a in yangi:
        q = qatorlar.get(a, {})
        narx = q.get('ijara_narxi') if q.get('ijara_narxi') is not None else ijara_narxi
        tn = tannarxlar[a]
        holat = Libos.Holat.BOSH if rahbar and narx > 0 and tn is not None else Libos.Holat.TASDIQ_KUTILMOQDA
        obyektlar.append(Libos(salon=salon, artikul=a, nomi=nomi, kategoriya=kategoriya, ijara_narxi=narx, zalog=zalog,
                               tannarx=tn, qoshgan=xodim, holat=holat, filial=filial, toplam=toplam,
                               olcham=(q.get('olcham') or '').strip()[:20], rang=(q.get('rang') or '').strip()[:50],
                               yetkazib_beruvchi=yetkazib_beruvchi))
    try:
        with transaction.atomic():
            Libos.objects.bulk_create(obyektlar)
    except IntegrityError:  # shu daqiqada boshqa xodim ham shu oraliqdan qo'shgan
        raise KatalogXatosi("Shu oraliqdagi ba'zi artikullar hozirgina qo'shildi. Qayta urinib ko'ring.")
    katalogda = sum(1 for o in obyektlar if o.holat == Libos.Holat.BOSH)
    kutmoqda = len(obyektlar) - katalogda
    holat = (Libos.Holat.BOSH if not kutmoqda else Libos.Holat.TASDIQ_KUTILMOQDA if not katalogda else 'aralash')
    otkazildi = [a for a in artikullar if a in bor]
    tolangan = 0
    if yetkazib_beruvchi is not None:
        tolangan = _xarid_tolovi(salon=salon, rahbar=xodim, yb=yetkazib_beruvchi,
                                 xarid=sum(t for t in tannarxlar.values() if t is not None), tolandi=tolandi,
                                 izoh=f"liboslar {yangi[0]}–{yangi[-1]} xaridi ({len(yangi)} ta)")
        if tolangan:
            LibosToplami.objects.filter(id=toplam.id).update(tolandi=tolangan)
    # oraliq `yangi` maydonida (300 belgi): ikki artikul (50 tadan) `obyekt` ning 100 belgisiga sig'masligi mumkin
    jami_tn = sum(t for t in tannarxlar.values() if t is not None)
    jurnalga_yoz(salon, xodim, 'libos_qoshildi', f'{len(yangi)} ta libos (ommaviy)', '',
                 (f'{yangi[0]}–{yangi[-1]}, {kategoriya.nomi}, narx {ijara_narxi}, holat {holat}'
                  + (f', tannarx jami {jami_tn}' if rahbar and jami_tn else '')
                  + (f', yetkazib beruvchi {yetkazib_beruvchi.nomi}, to\'landi {tolangan}' if yetkazib_beruvchi else '')
                  + (f', {len(otkazildi)} tasi avval bor edi' if otkazildi else ''))[:300])
    if not rahbar:  # FT-3.6: rahbarga bitta xabar (har libos uchun alohida emas)
        from apps.notify.services import rahbarlarga
        ids = Libos.objects.filter(salon=salon, qoshgan=xodim, artikul__in=yangi).aggregate(dan=Min('id'), gacha=Max('id'))
        rahbarlarga(salon, 'yangi_libos',
                    f"{xodim.ism} {len(yangi)} ta libos qo'shdi: {yangi[0]}–{yangi[-1]} ({kategoriya.nomi}).\n"
                    "Narx va tannarxni kiritib tasdiqlang.",
                    tasdiq_tugmalari('l', ids['dan'], ids['gacha'], xodim.id))
    return {'qoshildi': len(yangi), 'birinchi': yangi[0], 'oxirgi': yangi[-1], 'otkazildi': otkazildi,
            'holat': holat, 'katalogda': katalogda, 'kutmoqda': kutmoqda, 'kategoriya': kategoriya.nomi,
            'toplam': toplam.id, 'tolandi': tolangan}


@transaction.atomic
def libosni_tasdiqlash(*, salon, rahbar, libos, ijara_narxi, tannarx, zalog=None, jurnal=True):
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
    if jurnal:
        jurnalga_yoz(salon, rahbar, 'libos_tasdiqlandi', f'libos {libos.artikul}', f'narx {eski}',
                     f'narx {ijara_narxi}, tannarx {tannarx}')
    return libos


@transaction.atomic
def libosni_rad_etish(*, salon, rahbar, libos, sabab='', jurnal=True):
    """C-25: sotuvchi qo'shgan (tasdiq kutayotgan) libosni rahbar rad etadi — xato yoki takror yozuv katalogga chiqmaydi.
    Libos arxivga o'tadi (o'chirilmaydi: rasm va jurnal izi qoladi), sabab jurnalga yoziladi."""
    if not _rahbar(rahbar):
        raise KatalogXatosi('Libosni faqat rahbar rad etadi.')
    libos = Libos.objects.select_for_update().get(id=libos.id, salon=salon)
    if libos.holat != Libos.Holat.TASDIQ_KUTILMOQDA:
        raise KatalogXatosi('Libos tasdiq kutmayapti.')
    # rad etilgan — xato yozuv: yetkazib beruvchi qarziga ham, «liboslarga ketgan pul»ga ham, xarid summasiga ham
    # kirmaydi (337: avval tannarxi qolib, yetkazib beruvchisiz sotib olingan libosdek hisoblanardi)
    tannarx, toplam = libos.tannarx, libos.toplam_id
    libos.holat, libos.yetkazib_beruvchi, libos.tannarx, libos.toplam = Libos.Holat.ARXIV, None, None, None
    libos.save(update_fields=['holat', 'yetkazib_beruvchi', 'tannarx', 'toplam'])
    if toplam and tannarx:
        LibosToplami.objects.filter(id=toplam, jami_summa__isnull=False).update(
            jami_summa=Greatest(F('jami_summa') - tannarx, 0))
    if jurnal:
        jurnalga_yoz(salon, rahbar, 'libos_rad_etildi', f'libos {libos.artikul}',
                     f"qo'shgan: {libos.qoshgan.ism if libos.qoshgan else '—'}" + (f', tannarx {tannarx}' if tannarx else ''),
                     (sabab or '').strip()[:300] or 'sabab yozilmagan')
    return libos


def _kutayotganlar(salon, idlar):
    if not idlar:
        raise KatalogXatosi('Libos tanlanmagan.')
    if len(idlar) > OMMAVIY_MAKS:
        raise KatalogXatosi(f"Bir safarda ko'pi bilan {OMMAVIY_MAKS} ta libos.")
    qs = list(Libos.objects.select_for_update().filter(salon=salon, id__in=idlar).order_by('artikul'))
    if len(qs) != len(set(idlar)):
        raise KatalogXatosi('Ba\'zi liboslar topilmadi.')
    hal = [l.artikul for l in qs if l.holat != Libos.Holat.TASDIQ_KUTILMOQDA]
    if hal:
        raise KatalogXatosi(f"Bu liboslar endi tasdiq kutmayapti: {', '.join(hal[:10])}. Sahifani yangilang.")
    return qs


def _oraliq(qs):
    return qs[0].artikul if len(qs) == 1 else f'{qs[0].artikul}–{qs[-1].artikul}'


@transaction.atomic
def liboslarni_kop_tasdiqlash(*, salon, rahbar, qatorlar, jami_tannarx=None, yetkazib_beruvchi=None, tolandi=None,
                              bolish='narx'):
    """Belgilangan liboslarni birdan tasdiqlash (egasi, 2026-12-11): `qatorlar` — [{id, ijara_narxi, tannarx?}].
    Tannarx har qatorda yoki butun tanlov uchun jami (`jami_tannarx`, teng bo'linadi). Yetkazib beruvchi berilsa —
    hammasiga biriktiriladi (tannarxlar uning qarziga qo'shiladi). Hammasi yoki hech biri; jurnalga bitta yozuv."""
    if not _rahbar(rahbar):
        raise KatalogXatosi('Libosni faqat rahbar tasdiqlaydi.')
    if yetkazib_beruvchi is not None and yetkazib_beruvchi.salon_id != salon.id:
        raise KatalogXatosi('Yetkazib beruvchi topilmadi.')
    qiymat = {q['id']: q for q in qatorlar}
    qs = _kutayotganlar(salon, list(qiymat))
    if jami_tannarx is not None:
        tannarxlar = dict(zip([l.id for l in qs], bolib_chiq(jami_tannarx, [qiymat[l.id]['ijara_narxi'] for l in qs], bolish)))
    else:
        tannarxlar = {l.id: qiymat[l.id].get('tannarx') for l in qs}
        yoq = [l.artikul for l in qs if tannarxlar[l.id] is None]
        if yoq:
            raise KatalogXatosi(f"Tannarx kiritilmagan: {', '.join(yoq[:10])}.")
    narxsiz = [l.artikul for l in qs if not qiymat[l.id].get('ijara_narxi')]
    if narxsiz:
        raise KatalogXatosi(f"Ijara narxi kiritilmagan: {', '.join(narxsiz[:10])}.")
    # yangi xarid — qo'shishda shu yetkazib beruvchiga tannarxi bilan yozilmaganlar (u yerda to'lovi allaqachon kiritilgan)
    yangi_xarid = sum(tannarxlar[l.id] for l in qs if yetkazib_beruvchi is not None
                      and (l.tannarx is None or l.yetkazib_beruvchi_id != yetkazib_beruvchi.id))
    for l in qs:
        libosni_tasdiqlash(salon=salon, rahbar=rahbar, libos=l, ijara_narxi=qiymat[l.id]['ijara_narxi'],
                           tannarx=tannarxlar[l.id], jurnal=False)
    tolangan = 0
    if yetkazib_beruvchi is not None:
        Libos.objects.filter(id__in=[l.id for l in qs]).update(yetkazib_beruvchi=yetkazib_beruvchi)
        tolangan = _xarid_tolovi(salon=salon, rahbar=rahbar, yb=yetkazib_beruvchi, xarid=yangi_xarid, tolandi=tolandi,
                                 izoh=f"liboslar {_oraliq(qs)} xaridi ({len(qs)} ta)")
    # Sotuvchi qo'shgan to'plam yetkazib beruvchisiz va to'lovsiz yaratiladi — rahbar tasdiqda kiritganlari «Xaridlar»da
    # ham ko'rinsin (avval liboslarga yozilib, xarid «yetkazib beruvchi yo'q, to'langan 0» bo'lib qolardi)
    toplamlar = {l.toplam_id for l in qs if l.toplam_id}
    if len(toplamlar) == 1:
        tp = LibosToplami.objects.select_for_update().get(id=toplamlar.pop())
        if yetkazib_beruvchi is not None and tp.yetkazib_beruvchi_id is None:
            tp.yetkazib_beruvchi = yetkazib_beruvchi
        if tp.yetkazib_beruvchi_id == getattr(yetkazib_beruvchi, 'id', None):
            tp.tolandi += tolangan
        if jami_tannarx is not None and tp.jami_summa is None:  # belgi: xarid jami summa bilan kiritilgan
            tp.jami_summa = jami_tannarx
        tp.save(update_fields=['yetkazib_beruvchi', 'tolandi', 'jami_summa'])
    jurnalga_yoz(salon, rahbar, 'libos_tasdiqlandi', f'{len(qs)} ta libos (birdan)', '',
                 (f'{_oraliq(qs)}, tannarx jami {sum(tannarxlar.values())}'
                  + (f', yetkazib beruvchi {yetkazib_beruvchi.nomi}' if yetkazib_beruvchi else ''))[:300])
    return len(qs)


@transaction.atomic
def liboslarni_kop_rad_etish(*, salon, rahbar, idlar, sabab=''):
    """Belgilangan (masalan, xato oraliq bilan qo'shilgan) liboslarni birdan rad etish — arxivga; jurnalga bitta yozuv."""
    if not _rahbar(rahbar):
        raise KatalogXatosi('Libosni faqat rahbar rad etadi.')
    qs = _kutayotganlar(salon, idlar)
    for l in qs:
        libosni_rad_etish(salon=salon, rahbar=rahbar, libos=l, jurnal=False)
    jurnalga_yoz(salon, rahbar, 'libos_rad_etildi', f'{len(qs)} ta libos (birdan)', _oraliq(qs),
                 (sabab or '').strip()[:300] or 'sabab yozilmagan')
    return len(qs)


@transaction.atomic
def liboslarni_kop_ochirish(*, salon, rahbar, idlar):
    """Ortiqcha yoki xato qo'shilgan liboslarni butunlay o'chirish (egasi, 2026-12-15): artikul bo'shaydi.
    Faqat izi yo'q libos: zakaz, bron, ta'mir, sanoq bo'lmagan, sotilmagan. Tannarxi yopilgan oyga yozilgan
    bo'lsa ham o'chmaydi — yopilgan oy hisobi o'zgarmasin (o'rniga «Arxiv»). Hammasi yoki hech biri; jurnalga bitta yozuv."""
    from apps.bookings.models import Bron
    from apps.finance.services import oy_yopilgan
    from apps.orders.models import ZakazPozitsiya

    from .models import Rasm, SanoqQatori, TamirYozuvi
    from .rasm import rasmni_ochirish
    if not _rahbar(rahbar):
        raise KatalogXatosi("Libosni faqat rahbar o'chiradi.")
    if not idlar:
        raise KatalogXatosi('Libos tanlanmagan.')
    if len(idlar) > OMMAVIY_MAKS:
        raise KatalogXatosi(f"Bir safarda ko'pi bilan {OMMAVIY_MAKS} ta libos.")
    qs = list(Libos.objects.select_for_update(of=('self',)).filter(salon=salon, id__in=idlar).select_related('toplam').order_by('artikul'))
    if len(qs) != len(set(idlar)):
        raise KatalogXatosi("Ba'zi liboslar topilmadi.")
    ids = [l.id for l in qs]
    izli = (set(ZakazPozitsiya.objects.filter(libos_id__in=ids).values_list('libos_id', flat=True))
            | set(Bron.objects.filter(libos_id__in=ids).values_list('libos_id', flat=True))
            | set(TamirYozuvi.objects.filter(libos_id__in=ids).values_list('libos_id', flat=True))
            | set(SanoqQatori.objects.filter(libos_id__in=ids).values_list('libos_id', flat=True))
            | {l.id for l in qs if l.holat == Libos.Holat.SOTILDI})
    if izli:
        nomlar = [l.artikul for l in qs if l.id in izli]
        raise KatalogXatosi(f"Bu liboslarning tarixi bor (zakaz, bron, ta'mir yoki sanoq): {', '.join(nomlar[:10])}. "
                            "Ularni o'chirib bo'lmaydi — holatini «Arxiv» qiling.")

    def xarid_oyi(l):
        if l.toplam_id and l.toplam.jami_summa is not None and l.toplam.sana:
            return l.toplam.sana
        return timezone.localtime(l.yaratilgan).date()
    yopiq = [l.artikul for l in qs if l.tannarx and oy_yopilgan(salon, xarid_oyi(l).year, xarid_oyi(l).month)]
    if yopiq:
        raise KatalogXatosi(f"Bu liboslarning tannarxi yopilgan oy hisobida: {', '.join(yopiq[:10])}. "
                            "O'chirilsa o'sha oy o'zgarardi — holatini «Arxiv» qiling.")
    for l in qs:  # xarid summasi o'chirilgan liboslar tannarxiga kamayadi (rad etishdagi kabi)
        if l.toplam_id and l.tannarx:
            LibosToplami.objects.filter(id=l.toplam_id, jami_summa__isnull=False).update(
                jami_summa=Greatest(F('jami_summa') - l.tannarx, 0))
    for r in Rasm.objects.filter(libos_id__in=ids):
        rasmni_ochirish(r)
    jami = sum(l.tannarx or 0 for l in qs)
    Libos.objects.filter(id__in=ids).delete()
    jurnalga_yoz(salon, rahbar, 'libos_ochirildi', f"{len(qs)} ta libos o'chirildi", _oraliq(qs),
                 (f"{', '.join(l.artikul for l in qs)}" + (f'; tannarx jami {jami}' if jami else ''))[:300])
    return len(qs)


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
def libosni_ozgartirish(*, salon, rahbar, libos, jurnal=True, **maydonlar):
    """Rahbar narx, tannarx, garov yoki holatni o'zgartiradi; narx o'zgarishi jurnalga (FT-3.7).
    `jurnal=False` — ko'plab o'zgartirishda: har libos uchun emas, chaqiruvchi bitta umumiy yozuv qoldiradi."""
    jurnalga_yoz = _jurnal if jurnal else (lambda *a, **k: None)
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
            if nom in ('ijara_narxi', 'tannarx', 'zalog', 'sotilgan_narx'):
                jurnalga_yoz(salon, rahbar, f'{nom}_ozgardi', f'libos {libos.artikul}', eski, qiymat)
    if holat and holat != libos.holat:
        if holat not in QOLDA_HOLATLAR:
            raise KatalogXatosi("Bu holatga qo'lda o'tkazib bo'lmaydi.")
        if libos.tamirlar.filter(tugagan__isnull=True).exists():
            raise KatalogXatosi("Libosda tugallanmagan ta'mir bor: avval ta'mirni tugating.")
        from apps.bookings.models import Bron
        from apps.orders.models import Zakaz
        if holat != Libos.Holat.BOSH and Zakaz.objects.filter(salon=salon, holat=Zakaz.Holat.BERILDI, pozitsiyalar__libos=libos).exists():
            raise KatalogXatosi('Libos hozir mijozda.')
        if holat != Libos.Holat.BOSH and Bron.kelgusi().filter(libos=libos).exists():
            # aks holda mijozning zakazi sotilgan/arxivdagi libosga bog'liq qolib ketardi
            raise KatalogXatosi("Libosning kelgusi bronlari bor: avval zakazlarni boshqa libosga o'tkazing yoki bekor qiling.")
        jurnalga_yoz(salon, rahbar, 'libos_holati', f'libos {libos.artikul}', libos.holat, holat)
        libos.holat = holat
    libos.save()
    return libos


# --- Aksessuarlar (4.4) ---

@transaction.atomic
def aksessuar_qoshish(*, salon, xodim, nomi, kod, kategoriya, ijara_narxi=0, tannarx=None, soni=1, filial=None):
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
    donalar_qoshish(salon=salon, aksessuar=a, soni=soni, xodim=xodim, filial=filial)
    jurnalga_yoz(salon, xodim, 'aksessuar_qoshildi', f'aksessuar {kod}', '',
                 f'{a.nomi}, {soni} dona, narx {ijara_narxi}, holat {a.holat}')
    if not rahbar:  # libos kabi: tasdiq kutayotgan aksessuar haqida rahbar biladi (aks holda jimgina kutib qolardi)
        from apps.notify.services import rahbarlarga
        rahbarlarga(salon, 'yangi_libos',
                    f"{xodim.ism} yangi aksessuar qo'shdi: {a.kod} {a.nomi} ({soni} dona).\nNarx va tannarxni kiritib tasdiqlang.",
                    tasdiq_tugmalari('a', a.id, a.id, xodim.id))
    return a


@transaction.atomic
def donalar_qoshish(*, salon, aksessuar, soni, narx=None, xodim=None, filial=None):
    """`soni` ta yangi dona; yorliqlar ketma-ket (FT-01, FT-02 ...), salon ichida noyob (FT-4.2). `filial` — donalar
    qo'shilgan filial (libos kabi: qo'shgan qurilma/xodim filiali; filialsiz — bitta filialli salonda hammaniki, aks holda rahbar taqsimlaydi).

    Donalar bitta partiya sifatida yoziladi: bir donasi `narx` (berilmasa — aksessuar tannarxi). Qaysi yetkazib
    beruvchidan olingani partiyaga keyin biriktiriladi (`yetkazib.aksessuar_xaridi_yoz`).
    """
    if not 1 <= soni <= 200:
        raise KatalogXatosi("Dona soni 1 dan 200 gacha bo'lishi kerak.")
    aksessuar = Aksessuar.objects.select_for_update().get(id=aksessuar.id, salon=salon)
    mavjud = aksessuar.donalar.count()
    yangi = [AksessuarDona(salon=salon, aksessuar=aksessuar, yorliq=f'{aksessuar.kod}-{mavjud + i:02d}', filial=filial)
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
def aksessuarni_rad_etish(*, salon, rahbar, aksessuar, sabab=''):
    """Sotuvchi xato yoki takror qo'shgan aksessuarni rahbar rad etadi (337; liboslardagi kabi): arxivga o'tadi, partiyasi
    xarid va qarz hisobiga kirmaydi. Avval rad etib bo'lmasdi — faqat tannarx yozib tasdiqlash mumkin edi."""
    if not _rahbar(rahbar):
        raise KatalogXatosi('Aksessuarni faqat rahbar rad etadi.')
    a = Aksessuar.objects.select_for_update().get(id=aksessuar.id, salon=salon)
    if a.holat != Aksessuar.Holat.TASDIQ_KUTILMOQDA:
        raise KatalogXatosi('Aksessuar tasdiq kutmayapti.')
    a.holat = Aksessuar.Holat.ARXIV
    a.save(update_fields=['holat'])
    a.partiyalar.update(narx=None, yetkazib_beruvchi=None)
    jurnalga_yoz(salon, rahbar, 'aksessuar_rad_etildi', f'aksessuar {a.kod}',
                 f"qo'shgan: {a.qoshgan.ism if a.qoshgan else '—'}", (sabab or '').strip()[:300] or 'sabab yozilmagan')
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


# --- Ko'plab liboslarga bitta amal (egasi, 2026-12-11: «ko'p liboslar bilan ishlashda belgilab umumiy bir amal qilish») ---
KOP_AMALLAR = ('ijara_narxi', 'ijara_foiz', 'zalog', 'kategoriya', 'holat', 'filial', 'yetkazib_beruvchi')


def _yaxlitla(n, qadam=1000):
    return int((n + qadam // 2) // qadam * qadam)


@transaction.atomic
def liboslarga_amal(*, salon, rahbar, idlar, amal, qiymat, tolandi=None):
    """Belgilangan liboslarga bitta amal: hammasi yoki hech biri (bittasida xato bo'lsa — hech narsa o'zgarmaydi).
    `ijara_foiz` — narxni foizga o'zgartirish (+10 / −15), natija 1 000 so'mga yaxlitlanadi. Har libos `libosni_ozgartirish`
    qoidalaridan o'tadi (kelgusi broni bor libos arxivga o'tmaydi va h.k.); jurnalga bitta yozuv."""
    if not _rahbar(rahbar):
        raise KatalogXatosi("Liboslarni faqat rahbar o'zgartiradi.")
    if amal not in KOP_AMALLAR:
        raise KatalogXatosi("Noma'lum amal.")
    if not idlar:
        raise KatalogXatosi('Libos tanlanmagan.')
    if len(idlar) > OMMAVIY_MAKS:
        raise KatalogXatosi(f"Bir safarda ko'pi bilan {OMMAVIY_MAKS} ta libos.")
    qs = list(Libos.objects.select_for_update().filter(salon=salon, id__in=set(idlar)).order_by('artikul'))
    if len(qs) != len(set(idlar)):
        raise KatalogXatosi("Ba'zi liboslar topilmadi. Sahifani yangilang.")
    kutayotgan = [l.artikul for l in qs if l.holat == Libos.Holat.TASDIQ_KUTILMOQDA]
    if kutayotgan:
        raise KatalogXatosi(f"Tasdiq kutayotgan liboslar belgilangan: {', '.join(kutayotgan[:10])}. Avval ularni tasdiqlang.")
    ozgardi, xarid = 0, 0
    for l in qs:
        try:
            if amal == 'ijara_foiz':
                if not -90 <= qiymat <= 500:
                    raise KatalogXatosi("Foiz −90 dan +500 gacha bo'lsin.")
                yangi = max(_yaxlitla(l.ijara_narxi * (100 + qiymat) / 100), 0)
                if yangi != l.ijara_narxi:
                    libosni_ozgartirish(salon=salon, rahbar=rahbar, libos=l, jurnal=False, ijara_narxi=yangi)
                    ozgardi += 1
            elif amal in ('filial', 'yetkazib_beruvchi'):
                if getattr(l, f'{amal}_id') != (qiymat.id if qiymat else None):
                    if amal == 'yetkazib_beruvchi' and qiymat is not None:
                        xarid += l.tannarx or 0
                    setattr(l, amal, qiymat)
                    l.save(update_fields=[amal])
                    ozgardi += 1
            else:
                eski = getattr(l, amal)
                if eski != qiymat:
                    libosni_ozgartirish(salon=salon, rahbar=rahbar, libos=l, jurnal=False, **{amal: qiymat})
                    ozgardi += 1
        except KatalogXatosi as e:
            raise KatalogXatosi(f'{l.artikul}: {e} Hech bir libos o\'zgarmadi.')
    tolangan = 0
    if amal == 'yetkazib_beruvchi' and qiymat is not None and ozgardi:
        # keyin biriktirilganda ham: naqd olingan bo'lsa — to'liq to'langan, qarzga olingan bo'lsa — 0, yoki qisman
        tolangan = _xarid_tolovi(salon=salon, rahbar=rahbar, yb=qiymat, xarid=xarid, tolandi=tolandi,
                                 izoh=f"liboslar ({ozgardi} ta) xaridi — keyin biriktirildi")
    if ozgardi:
        q = getattr(qiymat, 'nomi', qiymat)
        jurnalga_yoz(salon, rahbar, f'liboslar_{amal}', f'{ozgardi} ta libos (birdan)',
                     f"{qs[0].artikul}–{qs[-1].artikul}" if len(qs) > 1 else qs[0].artikul,
                     ('—' if q is None else f'{q:+d}%' if amal == 'ijara_foiz' else str(q))[:300])
    return {'belgilangan': len(qs), 'ozgardi': ozgardi, 'tolandi': tolangan}

