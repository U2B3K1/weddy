"""Statistika va hisobotlar (6.3, 6.6). Har bir hisobot bir xil ko'rinishda qaytadi:

    {'sarlavha', 'izoh', 'ustunlar': [{'nom', 'tur'}], 'qatorlar': [[...]], 'jami': [...] | None}

`tur`: 'matn' | 'son' | 'pul' | 'foiz' | 'sana'. Qatori zakaz bo'lgan hisobotlarda `zakazlar` — har qatorning zakaz id si
(sahifada «#44» zakaz kartasiga havola bo'ladi). Hisobotlar faqat sahifada ko'rsatiladi, fayl sifatida yuklab olinmaydi (FT-18.3).
Zakazlar tahlili (kategoriya, sotuvchi, salonchi...) da tushum — davrda TO'LIQ TO'LANGAN va davr oxirigacha bekor
qilinmagan zakazlar (6.1); davrdan keyin bekor qilingani o'tgan davrni o'zgartirmaydi — bekor qilingan davrda storno.
P&L va dashbord esa kassa usulida (pul kirgan kun, `reports.foyda`) — «Pul oqimi» va «Kunlik kassa» shunga mos.
"""
from collections import defaultdict
from datetime import date, timedelta

from django.db.models import Count, F, Q, Sum
from django.utils import timezone

from apps.cash.models import Smena, Tolov
from apps.catalog.models import Kategoriya, Libos
from apps.orders.models import (ChegirmaSorovi, Mijoz, QaytarishAkti, Salonchi, Zakaz, ZakazPozitsiya,
                                Zalog)
from apps.tenants.models import Xodim

from .models import Xarajat
from .reports import farq_zakazlari, kirim_boyicha, storno_zakazlari, tolov_filiali, tushum_zakazlari, yangi_zakazlar

BERILGAN = (Zakaz.Holat.BERILDI, Zakaz.Holat.QAYTARILDI, Zakaz.Holat.YOPILDI)
FAOL_LIBOS = (Libos.Holat.BOSH, Libos.Holat.TOZALASHDA, Libos.Holat.TAMIRDA)


OYLAR = ('Yanvar', 'Fevral', 'Mart', 'Aprel', 'May', 'Iyun', 'Iyul', 'Avgust', 'Sentabr', 'Oktabr', 'Noyabr', 'Dekabr')


def oy_nomi(oy):
    """'2026-11' → 'Noyabr 2026' (egasi uchun; «2026-11» ko'rinishi tushunarsiz)."""
    yil, m = oy.split('-')
    return f'{OYLAR[int(m) - 1]} {yil}'


def _u(*ustunlar):
    return [{'nom': n, 'tur': t} for n, t in ustunlar]


def _filtr(sotuvchi=None, filial=None):
    f = {'filial_id': filial} if filial else {}  # zakaz rasmiylashtirilgan filial
    return {**f, 'sotuvchi_id': sotuvchi} if sotuvchi else f


def _tolangan(salon, dan, gacha, sotuvchi=None, filial=None):
    return tushum_zakazlari(salon, dan, gacha, _filtr(sotuvchi, filial))


def _storno(salon, dan, gacha, sotuvchi=None, filial=None):
    return storno_zakazlari(salon, dan, gacha, _filtr(sotuvchi, filial))


def _farq(salon, dan, gacha, sotuvchi=None, filial=None):
    return farq_zakazlari(salon, dan, gacha, _filtr(sotuvchi, filial))


def _sof(tushum_qs, storno_qs, kalit, maydon='tushum', farq_qs=None):
    """Kalit bo'yicha davr tushumi narx farqlari qo'shilgan, storno ayirilgan holda: {kalit: summa}.
    Zakaz bo'yicha — `tushum` annotatsiyasi (reports), pozitsiya bo'yicha — libos ijara narxi (farqsiz)."""
    natija = defaultdict(int)
    for k, s in tushum_qs.values_list(kalit).annotate(s=Sum(maydon)):
        natija[k] += s or 0
    for k, s in (farq_qs.values_list(kalit).annotate(s=Sum(maydon)) if farq_qs is not None else ()):
        natija[k] += s or 0
    for k, s in storno_qs.values_list(kalit).annotate(s=Sum(maydon)):
        natija[k] -= s or 0
    return natija


def _liboslar(salon, kategoriya=None, filial=None, yana=()):
    """Faol liboslar; `yana` — holatidan qat'i nazar qo'shiladigan liboslar (masalan, davrda tushumi bor sotilgan libos)."""
    q = Libos.objects.filter(Q(holat__in=FAOL_LIBOS) | Q(id__in=yana), salon=salon)
    if filial:  # libos turgan filial
        q = q.filter(filial_id=filial)
    return q.filter(kategoriya_id=kategoriya) if kategoriya else q


def _bosh_turish(salon, bugun):
    """({libos: oxirgi berilgan sana}, {libos: bo'shagan sana}) — «Bo'sh turgan kun» qaytgan kundan sanaladi, hali mijozdagi
    libosniki bugun (0 kun). Avval berilgan kundan sanalardi: mijozda o'tgan kunlar ham «bo'sh» chiqardi (330)."""
    oxirgi, boshagan = {}, {}
    for lid, holat, olib, qaytar, akt in (
            ZakazPozitsiya.objects.filter(salon=salon, zakaz__holat__in=BERILGAN)
            .values_list('libos_id', 'zakaz__holat', 'zakaz__olib_ketish', 'zakaz__qaytarish', 'zakaz__qaytarish_akti__sana')):
        # olib ketish sanasidan oldin berilgan libos kelajak sanada «oxirgi marta» bo'lib qolmasin
        oxirgi[lid] = max(min(olib, bugun), oxirgi.get(lid, date.min))
        sana = bugun if holat == Zakaz.Holat.BERILDI else min(akt or qaytar, bugun)
        boshagan[lid] = max(sana, boshagan.get(lid, date.min))
    return oxirgi, boshagan


def libos_samaradorligi(salon, dan, gacha, kategoriya=None, filial=None, **_):
    # «Berilgan» — tushum ustuni bilan bir asosda: davrda to'liq to'langan zakazlar soni (tafsilot ro'yxati ham shu).
    # Avval olib ketish sanasi bo'yicha sanalardi — «0 marta berilgan, tushum 5 mln» chiqardi (2026-12-12)
    berilgan = dict(ZakazPozitsiya.objects.filter(zakaz__in=_tolangan(salon, dan, gacha))
                    .values_list('libos_id').annotate(n=Count('zakaz', distinct=True)))
    davr_tushum = _sof(ZakazPozitsiya.objects.filter(zakaz__in=_tolangan(salon, dan, gacha)),
                       ZakazPozitsiya.objects.filter(zakaz__in=_storno(salon, dan, gacha)), 'libos_id', 'narx')
    umumiy = dict(ZakazPozitsiya.objects.filter(salon=salon, zakaz__tolangan_sana__isnull=False)
                  .exclude(zakaz__holat=Zakaz.Holat.BEKOR).values_list('libos_id').annotate(s=Sum('narx')))
    bugun = timezone.localdate()
    oxirgi, boshagan = _bosh_turish(salon, bugun)
    qatorlar = []
    jami_umumiy = jami_tannarx = 0  # umumiy qoplash: tannarxi kiritilgan liboslar bo'yicha
    # Sotilgan, arxivdagi libosning shu davrdagi tushumi ham ko'rinadi — aks holda libos sotilishi bilan o'tgan davr «Jami»si
    # kamayib, «Kategoriyalar» hisobotidan farq qilardi (2026-12-13). Tannarx va qoplash — faqat hozir bor liboslarniki
    # (Foyda sahifasidagi qoplash bilan bir xil); sotilganining qoplashi — «Xaridlar»da, sotilgan puli bilan birga
    liboslar = list(_liboslar(salon, kategoriya, filial, yana={*berilgan, *davr_tushum})
                    .select_related('kategoriya').order_by('artikul'))
    for l in liboslar:
        jami, faol = umumiy.get(l.id, 0), l.holat in FAOL_LIBOS
        tannarx = (l.tannarx or None) if faol else None
        if tannarx:
            jami_umumiy += jami
            jami_tannarx += tannarx
        qatorlar.append([f'{l.artikul} {l.nomi}', l.kategoriya.nomi if faol else f'{l.kategoriya.nomi} · {l.get_holat_display()}',
                         berilgan.get(l.id, 0), davr_tushum.get(l.id, 0),
                         tannarx, round(jami / tannarx * 100, 1) if tannarx else None, oxirgi.get(l.id),
                         (bugun - boshagan[l.id]).days if faol and l.id in boshagan else None])
    kalitlar = [l.id for l in liboslar]
    return {'kalitlar': kalitlar, 'sarlavha': "Qaysi libos o'zini oqladi",
            'izoh': ("«Berilgan» va «Ijara narxi bo'yicha» — shu davr: to'liq to'langan zakazlardagi libos ijara narxi "
                     "(chegirma va ustamasiz). «Qoplash (jami)» — butun vaqtdagi ijara narxi / tannarx."),
            'ustunlar': _u(('Libos', 'matn'), ('Kategoriya', 'matn'), ('Berilgan', 'son'), ("Ijara narxi bo'yicha", 'pul'),
                           ('Tannarx', 'pul'), ('Qoplash (jami)', 'foiz'), ('Oxirgi berilgan', 'sana'),
                           ("Bo'sh turgan kun", 'son')),
            'qatorlar': qatorlar,
            'jami': ['Jami', '', sum(q[2] for q in qatorlar), sum(q[3] for q in qatorlar), jami_tannarx or None,
                     round(jami_umumiy / jami_tannarx * 100, 1) if jami_tannarx else None, None, None]}


def kategoriyalar(salon, dan, gacha, sotuvchi=None, filial=None, **_):
    tol = ZakazPozitsiya.objects.filter(zakaz__in=_tolangan(salon, dan, gacha, sotuvchi, filial))
    soni = dict(tol.values_list('libos__kategoriya_id').annotate(n=Count('zakaz', distinct=True)))
    summa = _sof(tol, ZakazPozitsiya.objects.filter(zakaz__in=_storno(salon, dan, gacha, sotuvchi, filial)),
                 'libos__kategoriya_id', 'narx')
    nomlar = dict(Kategoriya.objects.filter(id__in=summa).values_list('id', 'nomi'))
    q = sorted(summa, key=lambda k: -summa[k])
    qatorlar = [[nomlar.get(k), soni.get(k, 0), summa[k]] for k in q]
    return {'kalitlar': q, 'sarlavha': 'Kategoriyalar',
            'izoh': "To'liq to'langan zakazlar; summa libos ijara narxi bo'yicha, oldingi davrdan bekor qilingani ayirilgan. "
                    "Ikki kategoriyadan libosi bor zakaz ikkala qatorda sanaladi, «Jami»da — bitta.",
            'ustunlar': _u(('Kategoriya', 'matn'), ('Zakazlar', 'son'), ("Ijara narxi bo'yicha", 'pul')),
            'qatorlar': qatorlar,
            'jami': ['Jami', tol.values('zakaz').distinct().count(), sum(q[2] for q in qatorlar)]}


def sotuvchilar(salon, dan, gacha, filial=None, **_):
    tol = {r['sotuvchi_id']: r for r in _tolangan(salon, dan, gacha, filial=filial).values('sotuvchi_id')
           .annotate(n=Count('id'))}
    summa = _sof(_tolangan(salon, dan, gacha, filial=filial), _storno(salon, dan, gacha, filial=filial), 'sotuvchi_id',
                 farq_qs=_farq(salon, dan, gacha, filial=filial))
    zf = {'zakaz__filial_id': filial} if filial else {}  # filial filtri qatorning hamma ustuniga
    # «Yangi zakazlar» — Dashboard va Oylik foydadagi ta'rif (birinchi to'lovi shu davrda), `reports.yangi_zakazlar`
    yangi = dict(yangi_zakazlar(salon, dan, gacha, _filtr(filial=filial)).values_list('sotuvchi_id').annotate(n=Count('id')))
    cheg = defaultdict(lambda: [0, 0])
    for sid, holat, n in (ChegirmaSorovi.objects.filter(salon=salon, yaratilgan__date__range=(dan, gacha), **zf,
                                                        holat__in=[ChegirmaSorovi.Holat.TASDIQLANDI, ChegirmaSorovi.Holat.RAD])
                          # «rad» — faqat rahbar rad etgani: olib tashlangan yoki qaytarib olingan so'rov emas
                          .exclude(Q(holat=ChegirmaSorovi.Holat.RAD) & (Q(rahbar__isnull=True) | Q(tasdiqlangan_summa__isnull=False)))
                          .values_list('sotuvchi_id', 'holat').annotate(n=Count('id'))):
        cheg[sid][0 if holat == ChegirmaSorovi.Holat.TASDIQLANDI else 1] = n
    qatorlar, kalitlar = [], []
    for x in Xodim.objects.filter(salon=salon).order_by('ism'):
        t = tol.get(x.id, {})
        if not (x.faol or t or summa.get(x.id) or yangi.get(x.id)):
            continue
        kalitlar.append(x.id)
        qatorlar.append([x.ism, yangi.get(x.id, 0), t.get('n', 0), summa.get(x.id, 0), cheg[x.id][0], cheg[x.id][1]])
    return {'kalitlar': kalitlar, 'sarlavha': 'Sotuvchilar',
            'izoh': "«Yangi zakazlar» — birinchi to'lovi (avansi) shu davrda olingan zakazlar, Dashboard bilan bir xil.",
            'ustunlar': _u(('Sotuvchi', 'matn'), ('Yangi zakazlar', 'son'), ("To'langan zakazlar", 'son'), ('Zakazlar summasi', 'pul'),
                           ('Chegirma tasdiqlandi', 'son'), ('Chegirma rad', 'son')),
            'qatorlar': qatorlar,
            'jami': ['Jami', sum(q[1] for q in qatorlar), sum(q[2] for q in qatorlar), sum(q[3] for q in qatorlar), None, None]}


def salonchilar(salon, dan, gacha, sotuvchi=None, filial=None, **_):
    tol = _sof(_tolangan(salon, dan, gacha, sotuvchi, filial).filter(salonchi__isnull=False),
               _storno(salon, dan, gacha, sotuvchi, filial).filter(salonchi__isnull=False), 'salonchi_id',
               farq_qs=_farq(salon, dan, gacha, sotuvchi, filial).filter(salonchi__isnull=False))
    # mijozlar soni — summa bilan bir asosda: davrda to'liq to'langan zakazlar (avval yaratilgan sana bo'yicha edi —
    # «0 mijoz, 28 mln» kabi qator chiqardi, 2026-12-12)
    mij = dict(_tolangan(salon, dan, gacha, sotuvchi, filial).filter(salonchi__isnull=False)
               .values_list('salonchi_id').annotate(n=Count('mijoz__telefon', distinct=True)))
    royxat = [s for s in Salonchi.objects.filter(salon=salon).order_by('ism') if s.faol or s.id in mij or s.id in tol]
    qatorlar = [[s.ism, s.salon_nomi, mij.get(s.id, 0), tol.get(s.id, 0)] for s in royxat]
    return {'kalitlar': [s.id for s in royxat], 'sarlavha': 'Salonchilar', 'izoh': "Davrda to'liq to'langan zakazlar. Komissiya berilmaydi — faqat statistika.",
            'ustunlar': _u(('Salonchi', 'matn'), ('Salon', 'matn'), ("To'liq to'lagan mijozlar", 'son'), ('Zakazlar summasi', 'pul')),
            'qatorlar': qatorlar, 'jami': ['Jami', '', sum(q[2] for q in qatorlar), sum(q[3] for q in qatorlar)]}


def salonchi_xizmatlari(salon, dan, gacha, filial=None, **_):
    """Salonchi xizmatlari (346): xizmat ko'rsatilgan = libos to'ydan keyin qaytarib olingan (sotuvchi bonusidagi qoida).
    Har xizmat alohida qator; `tannarx` — salonchiga hisoblangan haq (pul hozircha berilmaydi), farqi — salon ulushi."""
    from apps.cash.services import tolangan_summa
    from apps.orders.models import ZakazXizmat

    qs = (ZakazXizmat.objects.filter(salon=salon, zakaz__qaytarish_akti__sana__range=(dan, gacha),
                                     zakaz__holat__in=(Zakaz.Holat.QAYTARILDI, Zakaz.Holat.YOPILDI),
                                     **({'zakaz__filial_id': filial} if filial else {}))
          .select_related('zakaz__mijoz', 'zakaz__qaytarish_akti', 'salonchi').order_by('zakaz__qaytarish_akti__sana', 'zakaz__raqam', 'id'))
    qatorlar, tolangan_cache = [], {}
    for x in qs:
        z = x.zakaz
        if z.id not in tolangan_cache:
            tolangan_cache[z.id] = tolangan_summa(z) >= z.jami
        qatorlar.append([x.salonchi.ism if x.salonchi_id else 'Salonchi belgilanmagan', x.nomi, f'#{z.raqam} {z.mijoz.fio or z.mijoz.telefon}',
                         z.qaytarish_akti.sana, x.narx, x.tannarx, x.narx - x.tannarx, "Ha" if tolangan_cache[z.id] else "Yo'q"])
    qatorlar.sort(key=lambda q: (q[0], q[3]))
    return {'sarlavha': 'Salonchi xizmatlari',
            'izoh': ("Xizmat ko'rsatilgan zakazlar — libos shu davrda qaytarib olingan. «Tannarx» — salonchiga hisoblangan haq "
                     "(pul hozircha berilmaydi), «Salon ulushi» — narx bilan tannarx farqi. «To'langan» — zakaz to'liq to'langanmi."),
            'ustunlar': _u(('Salonchi', 'matn'), ('Xizmat', 'matn'), ('Zakaz', 'matn'), ('Qaytarilgan', 'sana'),
                           ('Narx', 'pul'), ('Tannarx', 'pul'), ('Salon ulushi', 'pul'), ("To'langan", 'matn')),
            'qatorlar': qatorlar,
            'jami': ['Jami', f'{len(qatorlar)} ta', '', None, sum(q[4] for q in qatorlar), sum(q[5] for q in qatorlar),
                     sum(q[6] for q in qatorlar), '']}


def mijoz_manbalari(salon, dan, gacha, sotuvchi=None, filial=None, **_):
    tol = _sof(_tolangan(salon, dan, gacha, sotuvchi, filial), _storno(salon, dan, gacha, sotuvchi, filial), 'mijoz__manba',
               farq_qs=_farq(salon, dan, gacha, sotuvchi, filial))
    mij = dict(_tolangan(salon, dan, gacha, sotuvchi, filial).values_list('mijoz__manba')
               .annotate(n=Count('mijoz__telefon', distinct=True)))  # odam — telefon bo'yicha (mijoz filialda alohida)
    qatorlar = [[nom, mij.get(k, 0), tol.get(k) or 0] for k, nom in Mijoz.Manba.choices]
    return {'kalitlar': [k for k, _nom in Mijoz.Manba.choices], 'sarlavha': 'Mijoz manbalari',
            'izoh': "Davrda to'liq to'langan zakazlar: mijozlar soni va zakazlar summasi.",
            'ustunlar': _u(('Manba', 'matn'), ('Mijozlar', 'son'), ('Zakazlar summasi', 'pul')),
            'qatorlar': qatorlar, 'jami': ['Jami', sum(q[1] for q in qatorlar), sum(q[2] for q in qatorlar)]}


SALONDA = (Zalog.Holat.SAQLANMOQDA, Zalog.Holat.USHLAB_QOLINDI)


def zaloglar(salon, dan, gacha, filial=None, **_):
    """Garovlar (avvalgi «Garovlar reestri» va «Garov statistikasi» birlashgan): tepada hozir salonda turganlari (qachon
    olinganidan qat'i nazar), keyin davrda olinib qaytarilganlari; `qoshimcha` — davrda olinganlar turi bo'yicha."""
    royxat = list(Zalog.objects.filter(salon=salon, **({'zakaz__filial_id': filial} if filial else {}))
                  .filter(Q(holat__in=SALONDA) | Q(olingan__date__range=(dan, gacha))).select_related('zakaz__mijoz'))
    royxat.sort(key=lambda g: (g.holat not in SALONDA, g.olingan))
    qatorlar = [[g.yorliq, g.get_turi_display(), f'#{g.zakaz.raqam}', g.zakaz.mijoz.fio or g.zakaz.mijoz.telefon,
                 g.summa if g.turi == Zalog.Turi.PUL else None, timezone.localtime(g.olingan).date(), g.get_holat_display()]
                for g in royxat]
    salonda = [g for g in royxat if g.holat in SALONDA]
    pul = sum(g.summa or 0 for g in salonda if g.turi == Zalog.Turi.PUL)
    st = zalog_statistikasi(salon, dan, gacha, filial=filial)
    return {'zakazlar': [g.zakaz_id for g in royxat], 'sarlavha': 'Garovlar',
            'izoh': "Tepada — hozir salonda turgan garovlar (qachon olinganidan qat'i nazar), keyin davrda olinib qaytarilganlari. "
                    "Jami qatordagi pul — faqat salonda turgan pul garovlari.",
            'ustunlar': _u(('Yorliq', 'matn'), ('Turi', 'matn'), ('Zakaz', 'matn'), ('Mijoz', 'matn'), ('Pul summasi', 'pul'),
                           ('Olingan', 'sana'), ('Holat', 'matn')),
            'qatorlar': qatorlar, 'jami': [f'Salonda {len(salonda)} ta', '', '', '', pul, None, ''],
            'qoshimcha': {'sarlavha': "Davrda olinganlar — turi bo'yicha", 'ustunlar': st['ustunlar'], 'qatorlar': st['qatorlar']}}


def zalog_statistikasi(salon, dan, gacha, filial=None, **_):
    q = Zalog.objects.filter(salon=salon, olingan__date__range=(dan, gacha), **({'zakaz__filial_id': filial} if filial else {}))
    qatorlar = []
    for k, nom in Zalog.Turi.choices:
        t = q.filter(turi=k)
        qatorlar.append([nom, t.count(), t.filter(holat=Zalog.Holat.QAYTARILDI).count(),
                         t.filter(holat=Zalog.Holat.USHLAB_QOLINDI).count(), t.filter(holat=Zalog.Holat.SAQLANMOQDA).count()])
    return {'sarlavha': 'Garov statistikasi', 'izoh': 'Davrda olingan garovlar turi bo\'yicha.',
            'ustunlar': _u(('Turi', 'matn'), ('Olingan', 'son'), ('Qaytarilgan', 'son'), ('Ushlab qolingan', 'son'),
                           ('Saqlanmoqda', 'son')),
            'qatorlar': qatorlar, 'jami': None}


def bosh_liboslar(salon, dan, gacha, kun=None, kategoriya=None, filial=None, **_):
    """FT-15.3: tushumi tannarxidan kam va `kun` kundan beri berilmagan liboslar (kun — sozlamadan, standart 60)."""
    from apps.tenants.models import sozlama
    if kun is None:
        kun = sozlama(salon).qoplamagan_kun
    bugun = timezone.localdate()
    oxirgi, boshagan = _bosh_turish(salon, bugun)
    mijozda = set(ZakazPozitsiya.objects.filter(salon=salon, zakaz__holat=Zakaz.Holat.BERILDI).values_list('libos_id', flat=True))
    umumiy = dict(ZakazPozitsiya.objects.filter(salon=salon, zakaz__tolangan_sana__isnull=False)
                  .exclude(zakaz__holat=Zakaz.Holat.BEKOR).values_list('libos_id').annotate(s=Sum('narx')))
    qatorlar = []
    for l in _liboslar(salon, kategoriya, filial).order_by('artikul'):
        if l.id in mijozda:  # qaytarilmay turgan libos bo'sh emas (330)
            continue
        asos = boshagan.get(l.id) or timezone.localtime(l.yaratilgan).date()
        bosh_kun = (bugun - asos).days
        tushum = umumiy.get(l.id, 0)
        if bosh_kun >= kun and (l.tannarx is None or tushum < l.tannarx):
            qatorlar.append([f'{l.artikul} {l.nomi}', oxirgi.get(l.id), bosh_kun, tushum, l.tannarx])
    qatorlar.sort(key=lambda q: -q[2])
    return {'sarlavha': "O'zini oqlamagan bo'sh liboslar", 'izoh': f"{kun} kundan beri berilmagan va hali o'zini oqlamagan (tushumi tannarxidan kam) liboslar.",
            'ustunlar': _u(('Libos', 'matn'), ('Oxirgi berilgan', 'sana'), ("Bo'sh turgan kun", 'son'), ("Ijara narxi bo'yicha (jami)", 'pul'),
                           ('Tannarx', 'pul')),
            'qatorlar': qatorlar, 'jami': None}


def bekor_qilinganlar(salon, dan, gacha, sotuvchi=None, filial=None, **_):
    royxat = list(Zakaz.objects.filter(salon=salon, holat=Zakaz.Holat.BEKOR, bekor_vaqti__date__range=(dan, gacha),
                                       **_filtr(sotuvchi, filial))
                  .select_related('mijoz').order_by('bekor_vaqti'))
    qatorlar = [[f'#{z.raqam}', z.mijoz.fio or z.mijoz.telefon, timezone.localtime(z.bekor_vaqti).date(), z.bekor_sabab,
                 z.qaytarilgan_avans, z.ushlab_qolingan_avans] for z in royxat]
    return {'zakazlar': [z.id for z in royxat], 'sarlavha': 'Bekor qilingan zakazlar', 'izoh': "Ushlab qolingan avans salonda qoladi — u foydada hisobga olingan.",
            'ustunlar': _u(('Zakaz', 'matn'), ('Mijoz', 'matn'), ('Sana', 'sana'), ('Sabab', 'matn'),
                           ('Qaytarilgan avans', 'pul'), ('Ushlab qolingan', 'pul')),
            'qatorlar': qatorlar, 'jami': [f'{len(qatorlar)} ta', '', None, '', sum(q[4] for q in qatorlar), sum(q[5] for q in qatorlar)]}


def kechikish_va_jarimalar(salon, dan, gacha, sotuvchi=None, filial=None, **_):
    aktlar = (QaytarishAkti.objects.filter(salon=salon, sana__range=(dan, gacha),
                                           **{f'zakaz__{k}': v for k, v in _filtr(sotuvchi, filial).items()})
              .filter(Q(kechikish_kunlari__gt=0) | Q(jarima__gt=0)).select_related('zakaz__mijoz').order_by('sana'))
    qatorlar = [[f'#{a.zakaz.raqam}', a.zakaz.mijoz.fio or a.zakaz.mijoz.telefon, a.sana, a.get_tekshiruv_display(),
                 a.kechikish_kunlari, a.jarima, a.ushlab_qolingan, a.qarz] for a in aktlar]
    return {'zakazlar': [a.zakaz_id for a in aktlar], 'sarlavha': 'Kechikish va jarimalar', 'izoh': '',
            'ustunlar': _u(('Zakaz', 'matn'), ('Mijoz', 'matn'), ('Qaytarilgan', 'sana'), ('Holat', 'matn'), ('Kechikish, kun', 'son'),
                           ('Jarima', 'pul'), ('Garovdan ushlandi', 'pul'), ('Qarz', 'pul')),
            'qatorlar': qatorlar,
            'jami': ['Jami', '', None, '', sum(q[4] for q in qatorlar), sum(q[5] for q in qatorlar), sum(q[6] for q in qatorlar),
                     sum(q[7] for q in qatorlar)]}


def xarajatlar(salon, dan, gacha, filial=None, **_):
    # filial tanlangan bo'lsa — faqat shu filial xarajatlari (butun salonga umumiy xarajat «Oylik foyda»dagidek kirmaydi)
    q = Xarajat.objects.filter(salon=salon, sana__range=(dan, gacha), **({'filial_id': filial} if filial else {}))
    from .moddalar import modda_nomlari
    nomlar = modda_nomlari(salon)
    tasdiq = dict(q.filter(holat=Xarajat.Holat.TASDIQLANDI).values_list('modda').annotate(s=Sum('summa')))
    kutmoqda = dict(q.filter(holat=Xarajat.Holat.KUTILMOQDA).values_list('modda').annotate(s=Sum('summa')))
    # Xarajat turi bo'yicha (Hisobot → Xarajatlar ostidagi «bu oy / o'tgan oy» jamlanmasi shu hisobotdan)
    qatorlar = [[nomlar[m], tasdiq.get(m, 0), kutmoqda.get(m, 0)] for m in nomlar if tasdiq.get(m) or kutmoqda.get(m)]
    return {'turlar': [m for m in nomlar if tasdiq.get(m) or kutmoqda.get(m)],
            'sarlavha': 'Xarajatlar', 'izoh': 'Tasdiq kutayotgan xarajatlar foydaga kirmaydi.',
            'ustunlar': _u(('Xarajat turi', 'matn'), ('Tasdiqlangan', 'pul'), ('Tasdiq kutmoqda', 'pul')),
            'qatorlar': qatorlar, 'jami': ['Jami', sum(q[1] for q in qatorlar), sum(q[2] for q in qatorlar)]}


def pul_oqimi(salon, dan, gacha, filial=None, **_):
    """Haqiqatda kirgan va chiqqan pul, to'lov usullari bo'yicha (6.1). Garov daromad emas, lekin pul harakati.
    Filial tanlansa — shu filial puli: zakaz to'lovi zakaz filialiga, zakazsiz (xarajat, inkassatsiya) — smena filialiga
    (`tolov_filiali`, Oylik foyda bilan bir xil). Filiallar mustaqil (349) — filial yig'indisi butun salonga teng."""
    q = Tolov.objects.filter(tolov_filiali(filial), salon=salon, vaqt__date__range=(dan, gacha))
    kirim = kirim_boyicha(salon, dan, gacha, 'usul', filial)  # «kelmadi» belgilangan kuni ayiriladi — Oylik foyda bilan bir xil
    qatorlar = []
    for usul, nom in Tolov.Usul.choices:
        u = q.filter(usul=usul)
        s = lambda *turlar: u.filter(tur__in=turlar).aggregate(s=Sum('summa'))['s'] or 0  # noqa: E731
        tushum, zalog_in = kirim.get(usul, 0), s(Tolov.Tur.ZALOG)
        zalog_out, xarajat, vozvrat, inkass = (s(Tolov.Tur.ZALOG_QAYTARISH), s(Tolov.Tur.XARAJAT), s(Tolov.Tur.VOZVRAT),
                                               s(Tolov.Tur.INKASSATSIYA))
        qoshildi = s(Tolov.Tur.KIRITISH)
        if any((tushum, zalog_in, zalog_out, xarajat, vozvrat, inkass, qoshildi)):
            qatorlar.append([nom, tushum, zalog_in, zalog_out, xarajat, vozvrat, inkass, qoshildi,
                             tushum + zalog_in - zalog_out - xarajat - vozvrat - inkass + qoshildi])
    j = [sum(q[i] for q in qatorlar) for i in range(1, 9)]
    return {'sarlavha': 'Pul oqimi', 'izoh': 'Kassa orqali o\'tgan pul. Kassadan tashqari (rahbar kiritgan) xarajatlar bu yerda yo\'q.',
            'ustunlar': _u(("To'lov usuli", 'matn'), ('Kirgan pul', 'pul'), ('Garov olindi', 'pul'), ('Garov qaytarildi', 'pul'),
                           ('Xarajat', 'pul'), ('Pul qaytarildi', 'pul'), ('Inkassatsiya', 'pul'), ("Kassaga qo'shildi", 'pul'),
                           ('Qolgan pul', 'pul')),
            'qatorlar': qatorlar, 'jami': ['Jami', *j]}


def seyf_farqlari(salon, smenalar):
    """C-11: har smena uchun seyf farqi — ochishda sanalgan boshlang'ich qoldiq minus shu kassaning oldingi smenasi yopilganda
    seyfda qoldirilgan summa. Manfiy — smenalar orasida (kechasi) seyfdan pul kamaygan. Oldingi smena yoki uning seyf
    summasi ma'lum bo'lmasa — yo'q. Ochishda saqlangan farq bo'lsa (`Smena.seyf_farq`, `seyfda_edi` — D3) o'shasi olinadi;
    eski (maydonlardan oldingi) smenalar uchun yopilgan smenalardan hisoblanadi.
    Natija: {smena_id: (farq, oldingi_seyfda)}."""
    from bisect import bisect_left
    yopilganlar = defaultdict(list)  # filial_id → [(yopilgan, seyfda)] vaqt bo'yicha
    for sid, fid, yop, seyf in (Smena.objects.filter(salon=salon, yopilgan__isnull=False)
                                .values_list('id', 'filial_id', 'yopilgan', 'seyfda').order_by('yopilgan')):
        yopilganlar[fid].append((yop, seyf, sid))
    natija = {}
    for sm in smenalar:
        royxat = yopilganlar.get(sm.filial_id, [])
        i = bisect_left([x[0] for x in royxat], sm.ochilgan)
        oldingi = next((x for x in reversed(royxat[:i]) if x[2] != sm.id), None)
        saqlangan = getattr(sm, 'seyf_farq', None)
        if saqlangan is not None:
            edi = getattr(sm, 'seyfda_edi', None)
            natija[sm.id] = (saqlangan, edi if edi is not None else (oldingi[1] if oldingi else None))
        elif oldingi and oldingi[1] is not None:
            natija[sm.id] = (sm.boshlangich_qoldiq - oldingi[1], oldingi[1])
    return natija


def kassa(salon, dan, gacha, filial=None, **_):
    """Kunlik kassa (4.12): har smena bitta qator — kim ishladi, qancha pul kirdi, qaytarildi va kassadan chiqdi,
    kassada qancha naqd bo'lishi kerak edi va qancha sanaldi. Farq manfiy — kamomad."""
    from apps.cash.services import kassa_hisobot, topshirish_farqlari
    T = Tolov.Tur
    # Davrda ochilgan yoki davrda ham ochiq turgan smenalar: smena bir necha kun yopilmasa, uning keyingi kunlardagi
    # puli ochilgan kuniga (boshqa oyga) yozilib qolardi. Pul ustunlari — faqat davr ichidagi to'lovlar (Pul oqimi bilan bir xil).
    davrda = Q(sana__range=(dan, gacha)) | (Q(sana__lte=gacha) & (Q(yopilgan__isnull=True) | Q(yopilgan__date__gte=dan)))
    smenalar = list(Smena.objects.filter(davrda, salon=salon, **({'filial_id': filial} if filial else {}))
                    .select_related('ochgan').prefetch_related('ishtirokchilar__xodim').order_by('sana', 'id'))
    kirim = Q(tur__in=[T.AVANS, T.QOLDIQ, T.JARIMA])
    pul = {r['smena']: r for r in Tolov.objects.filter(Tolov.HAQIQIY, smena__in=smenalar, vaqt__date__range=(dan, gacha))
           .values('smena').annotate(
        naqd=Sum('summa', filter=kirim & Q(usul=Tolov.Usul.NAQD)), naqdsiz=Sum('summa', filter=kirim & ~Q(usul=Tolov.Usul.NAQD)),
        qaytarilgan=Sum('summa', filter=Q(tur=T.VOZVRAT)), xarajat=Sum('summa', filter=Q(tur=T.XARAJAT)))}
    # Farqlar chiqqan kuniga tegishli (Xodimlar nazorati, Dashboard va kunlik xabar bilan bir xil): topshirish farqi —
    # topshirilgan kun, seyf farqi — smena ochilgan kun. Avval ko'p kunlik smena farqi ikkala davrda ham to'liq chiqardi.
    seyf = seyf_farqlari(salon, [s for s in smenalar if s.sana >= dan])
    topshirgan = defaultdict(list)
    for i in topshirish_farqlari(salon, dan, gacha):
        if i.farq:
            topshirgan[i.smena_id].append(i)
    qatorlar = []
    for s in smenalar:
        p = pul.get(s.id, {})
        yopildi = bool(s.yopilgan) and dan <= timezone.localdate(s.yopilgan) <= gacha
        ishchilar = [i.xodim.ism for i in s.ishtirokchilar.all()] or [s.ochgan.ism]
        izoh = [f'{i.xodim.ism} topshirishda {i.farq:+,}'.replace(',', ' ') for i in topshirgan[s.id]]
        seyf_farq, seyfda = seyf.get(s.id, (None, None))
        if seyf_farq:
            izoh.insert(0, f'seyf: oldingi smena {seyfda:,} qoldirgan, {s.ochgan.ism} ochishda {s.boshlangich_qoldiq:,} sanadi'
                        .replace(',', ' '))
            if getattr(s, 'ochish_izohi', ''):
                izoh.insert(1, f'ochuvchi izohi: {s.ochish_izohi}')
        chiqqanlar_farqi = sum(i.farq for i in topshirgan[s.id])
        izoh.append("o'zi yopilgan, pul sanalmagan" if s.avtomatik else s.izoh if s.yopilgan else 'smena ochiq')
        sanaldi = yopildi and not s.avtomatik  # (335) sanalmagan smenada «farq 0» emas, bo'sh
        kutilgan = s.hisobdagi_qoldiq if s.yopilgan else kassa_hisobot(s)['hisobdagi_qoldiq']
        # Farq ustunlari Xodimdan keyin: egasi birinchi «kamomad bormi?» deb qaraydi (keng jadvalda o'ng chet ko'rinmaydi)
        qatorlar.append([s.sana, ', '.join(dict.fromkeys(ishchilar)),
                         ((s.farq or 0) if sanaldi else 0) + chiqqanlar_farqi if sanaldi or chiqqanlar_farqi else None,
                         s.terminal_farq if yopildi else None,
                         p.get('naqd') or 0, p.get('naqdsiz') or 0, p.get('qaytarilgan') or 0, p.get('xarajat') or 0,
                         kutilgan, s.fakt_qoldiq, seyf_farq, ' · '.join(x for x in izoh if x)])
    jami = (['Jami', '', sum(q[2] or 0 for q in qatorlar), sum(q[3] or 0 for q in qatorlar)]
            + [sum(q[i] for q in qatorlar) for i in range(4, 8)] + [None, None, sum(q[10] or 0 for q in qatorlar), ''])
    return {'sarlavha': 'Kunlik kassa',
            'izoh': "Har smena alohida. «Kassada bo'lishi kerak» — smenani yopgan xodim qo'lida bo'lishi kerak bo'lgan naqd "
                    "(o'zi olgani va unga topshirilgani). «Farq» — kun bo'yicha jami: yopgan xodim va kun o'rtasida pulini "
                    "topshirib chiqqanlar (kim qancha — izohda). Manfiy — kamomad, musbat — ortiqcha. "
                    "«Terminal farqi» — terminal sverkasi minus tizimdagi terminal to'lovlari (manfiy — naqd «karta» deb "
                    "yozilgan bo'lishi mumkin). Rahbar «kelmadi» degan o'tkazmalar kirmaydi. "
                    "Ijara, oylik kabi kassadan tashqari xarajatlar bu yerga kirmaydi. "
                    "«Seyf farqi» — smena ochishda sanalgan naqd minus oldingi smena yopilganda seyfda qoldirilgan summa: "
                    "manfiy bo'lsa, smenalar orasida seyfdan pul kamaygan (kim yopib, kim ochgani — izohda). "
                    "Oldingi smena o'zi yopilgan bo'lsa, bu farq — o'sha smenaning kassa farqi.",
            'ustunlar': _u(('Sana', 'sana'), ('Xodim', 'matn'), ('Farq', 'pul'), ('Terminal farqi', 'pul'),
                           ('Naqd kirdi', 'pul'), ("Terminal va o'tkazma", 'pul'), ('Mijozga qaytarildi', 'pul'),
                           ('Kassadan xarajat', 'pul'), ("Kassada bo'lishi kerak", 'pul'), ('Sanaldi', 'pul'), ('Seyf farqi', 'pul'),
                           ('Izoh', 'matn')),
            'qatorlar': qatorlar, 'jami': jami}


def bandlik(salon, dan, gacha, kategoriya=None, filial=None, **_):
    """Liboslar yuklanganligi: band kunlar (bufer bilan) / davrdagi kunlar."""
    kunlar = (gacha - dan).days + 1
    band = defaultdict(int)
    from apps.bookings.services import band_davrlar
    for libos_id, davrlar in band_davrlar(salon, dan, gacha).items():  # kalendar bilan bitta hisob: kechikkan kunlar ham band
        band[libos_id] = sum((min(d['band_gacha'], gacha) - max(d['dan'], dan)).days + 1 for d in davrlar)
    qatorlar = [[f'{l.artikul} {l.nomi}', min(band[l.id], kunlar), round(min(band[l.id], kunlar) / kunlar * 100, 1)]
                for l in _liboslar(salon, kategoriya, filial).order_by('artikul')]
    qatorlar.sort(key=lambda q: -q[1])
    jami_band = sum(q[1] for q in qatorlar)
    return {'sarlavha': 'Bandlik', 'izoh': f'Davr: {kunlar} kun. Band kunlarga tozalash (bufer) kunlari ham kiradi.',
            'ustunlar': _u(('Libos', 'matn'), ('Band kunlar', 'son'), ('Yuklanganlik', 'foiz')),
            'qatorlar': qatorlar,
            # band kunlar — yig'indi, yuklanganlik — o'rtacha (avval qator «O'rtacha» deb yozilib, yig'indi turardi)
            'jami': ['Jami', jami_band, round(jami_band / (kunlar * len(qatorlar)) * 100, 1) if qatorlar else None]}


def kelgusi_bronlar(salon, dan, gacha, filial=None, **_):
    """Kelgusi oylarga band qilingan zakazlar: avanslar portfeli (FT-18.5). Davr emas, bugundan keyingi bronlar."""
    from apps.cash.services import tolangan_summa
    bugun = timezone.localdate()
    oylar = defaultdict(lambda: [0, 0, 0])
    for z in Zakaz.objects.filter(salon=salon, olib_ketish__gte=bugun, **_filtr(filial=filial),
                                 holat__in=[Zakaz.Holat.BRON, Zakaz.Holat.CHEGIRMA_KUTILMOQDA, Zakaz.Holat.VAQTINCHALIK]):
        t = tolangan_summa(z)
        o = oylar[z.olib_ketish.strftime('%Y-%m')]
        o[0] += 1; o[1] += t; o[2] += z.jami - t
    qatorlar = [[oy_nomi(oy), *v] for oy, v in sorted(oylar.items())]
    return {'sarlavha': 'Kelgusi bronlar', 'izoh': 'Bugundan keyin olib ketiladigan zakazlar, oyma-oy.',
            'ustunlar': _u(('Oy', 'matn'), ('Zakazlar', 'son'), ('Olingan avans', 'pul'), ('Kutilayotgan (qoldiq)', 'pul')),
            'qatorlar': qatorlar, 'jami': ['Jami', sum(q[1] for q in qatorlar), sum(q[2] for q in qatorlar), sum(q[3] for q in qatorlar)]}


def chegirmalar(salon, dan, gacha, sotuvchi=None, filial=None, **_):
    qatorlar, zakazlar = [], []
    for s in (ChegirmaSorovi.objects.filter(salon=salon, yaratilgan__date__range=(dan, gacha),
                                            **({'sotuvchi_id': sotuvchi} if sotuvchi else {}),
                                            **({'zakaz__filial_id': filial} if filial else {}))
              .select_related('zakaz', 'sotuvchi', 'rahbar').order_by('yaratilgan')):
        soralgan = f'{float(s.foiz):g}%' if s.foiz is not None else (f'{s.summa:,}'.replace(',', ' ') if s.summa else '')
        zakazlar.append(s.zakaz_id)
        # berilgan, keyin olib tashlangan chegirma (libos almashgan yoki bekor qilingan) — mijozga berilmagan, jamiga kirmaydi
        olingan = s.olib_tashlangan
        qatorlar.append([f'#{s.zakaz.raqam}', s.sotuvchi.ism if s.sotuvchi else '', soralgan,
                         s.izoh if s.tayyor_id or s.holat == ChegirmaSorovi.Holat.TAYYOR else s.get_sabab_display(),
                         'Olib tashlandi' if olingan else s.get_holat_display(),
                         None if olingan else s.tasdiqlangan_summa, s.rahbar.ism if s.rahbar else ''])
    return {'zakazlar': zakazlar, 'sarlavha': 'Chegirmalar', 'izoh': '',
            'ustunlar': _u(('Zakaz', 'matn'), ('Sotuvchi', 'matn'), ("So'ralgan", 'matn'), ('Sabab', 'matn'), ('Qaror', 'matn'),
                           ('Berilgan chegirma', 'pul'), ('Rahbar', 'matn')),
            'qatorlar': qatorlar, 'jami': ['Jami', '', '', '', '', sum(q[5] or 0 for q in qatorlar), '']}


def xodimlar_nazorati(salon, dan, gacha, **_):
    """Rahbar uchun: har bir xodim kassani to'g'ri topshiryaptimi va pulga ta'sir qiladigan amallari odatdan
    tashqari ko'pmi. Kassa farqi smenani yopgan (yoki kun o'rtasida chiqqan) xodimga yoziladi."""
    from apps.cash.models import KassaTopshirish, SmenaIshtirokchi
    from apps.cash.services import topshirish_farqlari
    from apps.orders.models import ZakazTarixi
    # smenadan chiqib qayta qo'shilgan xodim — bitta smena
    smena = defaultdict(int, SmenaIshtirokchi.objects.filter(salon=salon, smena__sana__range=(dan, gacha))
                        .values_list('xodim_id').annotate(n=Count('smena', distinct=True)))
    farq = defaultdict(int)
    kamomad = defaultdict(int)
    for i in topshirish_farqlari(salon, dan, gacha):  # farq topshirilgan kunda — Kunlik kassa va Dashboard bilan bir xil
        if i.xodim_farqi:
            farq[i.xodim_id] += i.xodim_farqi
            kamomad[i.xodim_id] += i.xodim_farqi < 0
    # «Yangi zakazlar» — Sotuvchilar va Dashboard bilan bir ta'rif (`reports.yangi_zakazlar`; avval ikki hisobotda bir xodimga
    # 21 va 28 chiqardi); «bekor qilish ko'p» belgisi esa davrda yaratilgan hamma zakazlarga nisbatan
    yangi = dict(yangi_zakazlar(salon, dan, gacha).values_list('sotuvchi_id').annotate(n=Count('id')))
    hammasi = dict(Zakaz.objects.filter(salon=salon, yaratilgan__date__range=(dan, gacha))
                   .values_list('sotuvchi_id').annotate(n=Count('id')))
    bekor = dict(ZakazTarixi.objects.filter(salon=salon, harakat__in=('bekor_qilindi', 'avtomatik_bekor'), xodim__isnull=False,
                                            vaqt__date__range=(dan, gacha)).values_list('xodim_id').annotate(n=Count('id')))
    qaytargan = dict(Tolov.objects.filter(salon=salon, tur=Tolov.Tur.VOZVRAT, vaqt__date__range=(dan, gacha))
                     .values_list('xodim_id').annotate(s=Sum('summa')))
    cheg = dict(ChegirmaSorovi.objects.filter(salon=salon, yaratilgan__date__range=(dan, gacha))
                .values_list('sotuvchi_id').annotate(n=Count('id')))
    # Sotuvchi zakazlaridan kirgan pul (kim qabul qilganidan qat'i nazar — «alohida kassir» rejimida ham sotuvchiga)
    T = Tolov.Tur
    tushum = dict(Tolov.objects.filter(salon=salon, vaqt__date__range=(dan, gacha), tur__in=[T.AVANS, T.QOLDIQ, T.VOZVRAT],
                                       zakaz__sotuvchi__isnull=False).values_list('zakaz__sotuvchi_id').annotate(
        s=Sum('summa', filter=~Q(tur=T.VOZVRAT), default=0) - Sum('summa', filter=Q(tur=T.VOZVRAT), default=0)))
    # «kelmadi» — belgilangan kuni (Oylik foyda va Dashboard nazorati bilan bir xil)
    kelmaganlar = Tolov.objects.filter(salon=salon, tasdiq=Tolov.Tasdiq.KELMADI, tasdiq_vaqti__date__range=(dan, gacha))
    for sid, s in kelmaganlar.filter(zakaz__sotuvchi__isnull=False).values_list('zakaz__sotuvchi_id').annotate(s=Sum('summa')):
        tushum[sid] = tushum.get(sid, 0) - s
    kelmadi = dict(kelmaganlar.values_list('xodim_id').annotate(n=Count('id')))
    from .services import rad_xarajatlar
    rad = rad_xarajatlar(salon, dan, gacha)  # kassadan yozilib rad etilgan xarajat — xodim kamomadi
    for xid, (n, s) in rad.items():
        farq[xid] -= s
    # C-11: seyf farqi — smenani ochgan (sanagan) xodim qatorida; kim aybdorligi aniq emas, shuning uchun kassa farqiga
    # qo'shilmaydi, alohida ustun va «Diqqat»da
    seyf_xodim, seyf_soni = defaultdict(int), defaultdict(int)
    smenalar = list(Smena.objects.filter(salon=salon, sana__range=(dan, gacha)))
    sf = seyf_farqlari(salon, smenalar)
    for sm in smenalar:
        f = sf.get(sm.id, (None, None))[0]
        if f:
            seyf_xodim[sm.ochgan_id] += f
            seyf_soni[sm.ochgan_id] += 1
    kelishmovchilik = dict(KassaTopshirish.objects.filter(salon=salon, yaratilgan__date__range=(dan, gacha),
                                                          qabul_summa__isnull=False).exclude(qabul_summa=F('summa'))
                           .values_list('kimdan_id').annotate(n=Count('id')))
    qatorlar = []
    for x in Xodim.objects.filter(salon=salon).order_by('ism'):
        if not (smena[x.id] or yangi.get(x.id) or bekor.get(x.id) or qaytargan.get(x.id) or cheg.get(x.id) or tushum.get(x.id)
                or x.id in rad or seyf_soni[x.id] or farq[x.id] or kelmadi.get(x.id) or kelishmovchilik.get(x.id)):
            continue
        diqqat = []
        if kamomad[x.id]:
            diqqat.append(f'kamomad {kamomad[x.id]} marta')
        if x.id in rad:
            diqqat.append(f"xarajati rad etildi {rad[x.id][0]} marta")
        if kelmadi.get(x.id):
            diqqat.append(f"o'tkazma kelmadi {kelmadi[x.id]} marta")
        if kelishmovchilik.get(x.id):
            diqqat.append(f"pul topshirishda kelishmovchilik {kelishmovchilik[x.id]} marta")
        if seyf_soni[x.id]:
            diqqat.append(f"smena ochishda seyfda farq {seyf_soni[x.id]} marta")
        b, y = bekor.get(x.id, 0), yangi.get(x.id, 0)
        if b >= 2 and b * 5 >= max(hammasi.get(x.id, 0), 1):  # bekor qilganlari yangi zakazlarining 20% idan ko'p
            diqqat.append("bekor qilish ko'p")
        qatorlar.append([x.ism, ', '.join(diqqat), farq[x.id], smena[x.id], y, tushum.get(x.id, 0), b,
                         qaytargan.get(x.id, 0), cheg.get(x.id, 0), seyf_xodim[x.id]])
    return {'sarlavha': 'Xodimlar nazorati',
            'izoh': "Kassa farqi manfiy — kamomad: xodim o'z qo'lidagi naqdni topshirganda (smenadan chiqish yoki yopishda) "
                    "kerakligidan kam bo'lgan; har kim faqat o'z hisobiga javob beradi. «Zakazlaridan kirgan pul» — sotuvchi "
                    "olgan zakazlarga shu davrda kirgan pul (kassir qabul qilgan bo'lsa ham). «Diqqat» ustuni kamomad, "
                    "pul topshirishdagi kelishmovchilik va odatdan ko'p bekor qilishni belgilaydi. Kassadan yozilib rahbar "
                    "rad etgan xarajat ham kamomadga qo'shiladi. «Seyf farqi (ochganda)» — xodim smenani ochib sanaganda seyfda "
                    "oldingi yopishdagidan farq chiqqani (kim aybdorligi aniq emas — kassa farqiga qo'shilmaydi).",
            'ustunlar': _u(('Xodim', 'matn'), ('Diqqat', 'matn'), ('Kassa farqi', 'pul'), ('Smenalar', 'son'),
                           ('Yangi zakazlar', 'son'), ('Zakazlaridan kirgan pul', 'pul'), ('Bekor qilgan', 'son'),
                           ('Mijozga qaytargan pul', 'pul'), ("Chegirma so'ragan", 'son'), ('Seyf farqi (ochganda)', 'pul')),
            'qatorlar': qatorlar,
            'jami': ['Jami', ''] + [sum(q[i] for q in qatorlar) for i in range(2, 10)]}



def xaridlar(salon, dan=None, gacha=None, **_):
    """Xaridlar o'zini oqladimi (egasi, 2026-12-11): har to'plam bo'yicha — xarid summasi va qaytgan pul (butun vaqt)."""
    from apps.catalog.xaridlar import xaridlar_holati
    r = xaridlar_holati(salon)
    qatorlar = [[x['nomi'], x['sana'], x['yetkazib_beruvchi'] or '—', x['soni'], x['xarid'], x['ijara'], x['sotuv'],
                 x['foiz'], x['qoldi'], x['oy_qoldi'], x['berilmagan']] for x in r]
    jami_xarid, jami_qaytdi = sum(x['xarid'] for x in r), sum(x['qaytdi'] for x in r)
    return {'kalitlar': [x['id'] for x in r], 'sarlavha': "Xaridlar o'zini oqladimi",
            'izoh': ("Har xarid (ko'plab qo'shilgan to'plam) bo'yicha butun vaqt: liboslarning ijara tushumi (to'langan zakazlardagi "
                     "libos ijara narxi) va sotilgan liboslar puli, xarid summasiga nisbatan. «Yana oy» — shu sur'atda "
                     "qolgani necha oyda qaytadi."),
            'ustunlar': _u(('Xarid', 'matn'), ('Sana', 'sana'), ('Yetkazib beruvchi', 'matn'), ('Liboslar', 'son'),
                           ('Xarid summasi', 'pul'), ('Ijaradan', 'pul'), ('Sotuvdan', 'pul'), ('Qoplash', 'foiz'),
                           ('Qoldi', 'pul'), ('Yana oy', 'son'), ('Hech berilmagan', 'son')),
            'qatorlar': qatorlar,
            'jami': ['Jami', None, '', sum(q[3] for q in qatorlar), jami_xarid, sum(q[5] for q in qatorlar),
                     sum(q[6] for q in qatorlar), round(jami_qaytdi / jami_xarid * 100, 1) if jami_xarid else None,
                     sum(q[8] for q in qatorlar), None, sum(q[10] for q in qatorlar)]}

HISOBOTLAR = {
    'libos': libos_samaradorligi, 'kategoriya': kategoriyalar, 'sotuvchi': sotuvchilar, 'salonchi': salonchilar, 'salonchi-xizmat': salonchi_xizmatlari,
    'manba': mijoz_manbalari, 'zalog': zaloglar, 'bosh-liboslar': bosh_liboslar,
    'bekor': bekor_qilinganlar, 'kechikish': kechikish_va_jarimalar, 'xarajat': xarajatlar, 'pul-oqimi': pul_oqimi,
    'kassa': kassa, 'nazorat': xodimlar_nazorati, 'bandlik': bandlik, 'kelgusi': kelgusi_bronlar, 'chegirma': chegirmalar,
    'xarid': xaridlar,
}

# Ro'yxat uchun sarlavhalar — hisobotni hisoblamasdan (har bir funksiya javobidagi 'sarlavha' bilan bir xil)
SARLAVHALAR = {
    'libos': "Qaysi libos o'zini oqladi", 'kategoriya': 'Kategoriyalar', 'sotuvchi': 'Sotuvchilar', 'salonchi': 'Salonchilar', 'salonchi-xizmat': 'Salonchi xizmatlari',
    'manba': 'Mijoz manbalari', 'zalog': 'Garovlar',
    'bosh-liboslar': "O'zini oqlamagan bo'sh liboslar", 'bekor': 'Bekor qilingan zakazlar', 'kechikish': 'Kechikish va jarimalar',
    'xarajat': 'Xarajatlar', 'pul-oqimi': 'Pul oqimi', 'kassa': 'Kunlik kassa', 'nazorat': 'Xodimlar nazorati',
    'bandlik': 'Bandlik',
    'kelgusi': 'Kelgusi bronlar', 'chegirma': 'Chegirmalar', 'xarid': "Xaridlar o'zini oqladimi",
}

# Davrga bog'liq bo'lmagan hisobotlar: sahifada davr satri ko'rsatilmaydi (natijaga ta'sir qilmaydi)
DAVRSIZ = {'kelgusi', 'bosh-liboslar', 'xarid'}

# Hisobot ro'yxatidan olib tashlanganlar: «Xarajatlar» — Hisobot → Xarajatlar bo'limi bilan bir xil (API saqlanadi)
ROYXATDA_YOQ = {'xarajat'}

# Qaysi hisobotda qaysi filtr ishlaydi (FT-20.1); qolganlarida filtr ma'nosiz (masalan, kassa).
FILTRLAR = {
    'libos': ('kategoriya', 'filial'), 'bosh-liboslar': ('kategoriya', 'filial'), 'bandlik': ('kategoriya', 'filial'),
    'kategoriya': ('sotuvchi', 'filial'), 'sotuvchi': ('filial',), 'kassa': ('filial',),
    'salonchi': ('sotuvchi', 'filial'), 'salonchi-xizmat': ('filial',), 'manba': ('sotuvchi', 'filial'),
    'bekor': ('sotuvchi', 'filial'), 'kechikish': ('sotuvchi', 'filial'), 'chegirma': ('sotuvchi', 'filial'),
    'zalog': ('filial',), 'kelgusi': ('filial',), 'xarajat': ('filial',), 'pul-oqimi': ('filial',),
}


# FT-18.2: qatorni tashkil qilgan zakazlar — faqat qatori «to'liq to'langan zakazlar»dan yig'iladigan hisobotlar uchun
TAFSILOT_FILTRI = {
    'libos': lambda k: {'pozitsiyalar__libos_id': int(k)},
    'kategoriya': lambda k: {'pozitsiyalar__libos__kategoriya_id': int(k)},
    'sotuvchi': lambda k: {'sotuvchi_id': int(k)},
    'salonchi': lambda k: {'salonchi_id': int(k)},
    'manba': lambda k: {'mijoz__manba': k},
    'xarid': lambda k: {'pozitsiyalar__libos__toplam_id': int(k)},
}


def tafsilot(salon, nom, kalit, dan, gacha, **filtrlar):
    """Hisobot qatoriga kirgan, davrda to'liq to'langan zakazlar. Noma'lum hisobot yoki kalit — None.

    Hisobot ochilgan filtrlar (sotuvchi, filial) tafsilotga ham qo'llanadi — aks holda tafsilot jami u ochilgan
    filtrlangan qatordan katta chiqardi. «libos» hisobotida filtrlar libosga tegishli va qator o'zi bitta libos.
    """
    filtr = TAFSILOT_FILTRI.get(nom)
    if filtr is None:
        return None
    if nom in DAVRSIZ:  # qator butun vaqt bo'yicha — tafsilot ham (aks holda jami qatordan kichik chiqardi)
        dan, gacha = timezone.localdate(salon.yaratilgan), timezone.localdate()
    try:
        shart = filtr(kalit)
    except (TypeError, ValueError):
        return None
    zakaz_filtrlari = {k: v for k, v in filtrlar.items()
                       if v and k in ('sotuvchi', 'filial') and k in FILTRLAR.get(nom, ()) and nom != 'libos'}
    def royxat(qs, *tartib):
        return (qs.filter(**shart).distinct().select_related('mijoz', 'sotuvchi')
                .prefetch_related('pozitsiyalar__libos').order_by(*tartib))

    # Libos, kategoriya va xarid qatori — pozitsiyadagi libos narxi bo'yicha: tafsilotda ham zakazning shu qatorga tegishli
    # liboslari narxi (zakazning to'liq summasi emas) — ochilgan ro'yxat jami qatordagi summaga teng chiqsin
    pozitsiyali = nom in ('libos', 'kategoriya', 'xarid')
    tegishli = {'libos': lambda p: p.libos_id == int(kalit), 'kategoriya': lambda p: p.libos.kategoriya_id == int(kalit),
                'xarid': lambda p: p.libos.toplam_id == int(kalit)}.get(nom)

    def summa(z):
        return sum(p.narx for p in z.pozitsiyalar.all() if tegishli(p)) if pozitsiyali else z.tushum

    def qator(z, storno=False, farq=False):
        return {'zakaz_id': z.id, 'raqam': z.raqam, 'mijoz': z.mijoz.fio or z.mijoz.telefon,
                'sana': timezone.localtime(z.bekor_vaqti).date() if storno else z.farq_sana if farq else z.tolangan_sana,
                'sotuvchi': z.sotuvchi.ism if z.sotuvchi else None, 'storno': storno, 'farq': farq,
                'liboslar': [p.libos.nomi for p in z.pozitsiyalar.all()], 'jami': -summa(z) if storno else summa(z)}
    # Qator tushumidan ayirilgan storno zakazlar va yopilgan oy ustidan narx farqlari ham ko'rsatiladi (P&L tafsiloti kabi).
    # Zakaz summasi bilan — libos/kategoriya qatori esa pozitsiya narxi bilan, shu sabab ular farq qilishi mumkin (sahifada izoh bor).
    qatorlar = ([qator(z) for z in royxat(_tolangan(salon, dan, gacha, **zakaz_filtrlari), 'tolangan_sana', 'raqam')]
                + ([] if pozitsiyali else  # pozitsiya narxida narx farqi yo'q
                   [qator(z, farq=True) for z in royxat(_farq(salon, dan, gacha, **zakaz_filtrlari), 'farq_sana', 'raqam')])
                + [qator(z, True) for z in royxat(_storno(salon, dan, gacha, **zakaz_filtrlari), 'bekor_vaqti', 'raqam')])
    return {'qatorlar': qatorlar, 'jami': sum(q['jami'] for q in qatorlar)}
