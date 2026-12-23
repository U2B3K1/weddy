"""Foyda/zarar (6.2) va hozirgi/kutilayotgan daromad (6.1).

Foyda **kassa usulida** (foydalanuvchi qarori 2026-10-31): daromad — pul kirgan kun. Avans ham, qoldiq ham o'sha kunning
tushumi; zakaz bekor qilinsa, mijozga qaytarilgan pul qaytarilgan kuni ayiriladi (ushlab qolingan qismi tushumda qoladi).
Garov daromad emas. Soliq hisoblanmaydi. Shu sabab o'tgan davr raqamlari keyin o'zgarmaydi — storno kerak emas.

`tushum_zakazlari`/`storno_zakazlari`/`farq_zakazlari` — zakaz to'liq to'langan kun bo'yicha; endi faqat zakazlar
tahlili (statistika hisobotlari: kategoriya, sotuvchi, salonchi...) uchun ishlatiladi.
"""
import calendar
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

from django.db.models import Count, Exists, F, Max, OuterRef, Q, Subquery, Sum
from django.db.models.functions import Coalesce
from django.utils import timezone

from apps.cash.models import Tolov
from apps.catalog.models import Libos
from apps.orders.models import TushumFarqi, Zakaz, ZakazPozitsiya

from .models import Tuzatish, Xarajat, YopilganOy

# Tannarx kuzatiladigan faol holatlar: tasdiqlanmagan, sotilgan, hisobdan chiqarilgan va arxiv liboslar chetda
FAOL_LIBOS_HOLATLARI = (Libos.Holat.BOSH, Libos.Holat.TOZALASHDA, Libos.Holat.TAMIRDA)


def _int(x):
    return int(Decimal(x).quantize(Decimal('1'), rounding=ROUND_HALF_UP))


def oy_chegaralari(yil, oy):
    return date(yil, oy, 1), date(yil, oy, calendar.monthrange(yil, oy)[1])


def sotuvchi_bonuslari(salon, yil, oy, filial=None):
    boshi, oxiri = oy_chegaralari(yil, oy)
    return {'oy': f'{yil}-{oy:02d}', **_bonuslar(salon, boshi, oxiri, filial)}


def _bonuslar(salon, boshi, oxiri, filial=None):
    """Sotuvchi bonusi (FT-15.1, foydalanuvchi qarori 2026-10-22): xizmat to'liq ko'rsatilgan — libos to'ydan keyin
    qaytarib olingan (qaytarish akti sanasi shu oyda) zakazlar summasidan rahbar belgilagan foiz.

    Qaytarilgan zakaz bekor qilinmaydi, shuning uchun bonus keyin kamaymaydi va manfiy bo'lmaydi (storno yo'q).
    Har bir zakaz bonusi alohida hisoblanib qo'shiladi — jadvalda har so'mning qaysi zakazdan kelgani ko'rinadi.
    Faqat sotuvchi rolidagi xodimlarga; funksiya o'chirilgan bo'lsa (standart) hammasi 0.
    Stavka yoki rol o'zgarsa, o'tgan oylar eski stavkada qoladi (`bonusni_qotir`) — sof foyda orqaga qarab o'zgarmaydi (327).
    """
    from apps.tenants.models import Xodim, sozlama

    soz = sozlama(salon)
    foiz = soz.bonus_foiz if soz.sotuvchi_bonusi else Decimal(0)
    zakazlar, foizlar = {}, set()
    for z in (Zakaz.objects.filter(salon=salon, qaytarish_akti__sana__range=(boshi, oxiri),
                                   holat__in=(Zakaz.Holat.QAYTARILDI, Zakaz.Holat.YOPILDI),
                                   **({'filial_id': filial} if filial else {}))
              .filter(Q(qaytarish_akti__bonus_foiz__gt=0) | Q(qaytarish_akti__bonus_foiz__isnull=True, sotuvchi__rol=Xodim.Rol.SOTUVCHI))
              .select_related('mijoz', 'qaytarish_akti').order_by('qaytarish_akti__sana', 'raqam')):
        stavka = foiz if z.qaytarish_akti.bonus_foiz is None else z.qaytarish_akti.bonus_foiz
        foizlar.add(stavka)
        zakazlar.setdefault(z.sotuvchi_id, []).append({
            'zakaz_id': z.id, 'raqam': z.raqam, 'mijoz': z.mijoz.fio or z.mijoz.telefon,
            'qaytarilgan': z.qaytarish_akti.sana, 'summa': z.jami - z.salonchi_xizmati, 'foiz': stavka,
            'bonus': _int(Decimal(z.jami - z.salonchi_xizmati) * stavka / 100)})  # salonchi xizmatidan bonus yo'q (346)
    qatorlar = []
    for x in Xodim.objects.filter(Q(rol=Xodim.Rol.SOTUVCHI) | Q(id__in=zakazlar), salon=salon).order_by('ism'):
        zz = zakazlar.get(x.id, [])
        if not zz and not x.faol:
            continue
        qatorlar.append({'id': x.id, 'ism': x.ism, 'zakazlar': len(zz), 'tushum': sum(q['summa'] for q in zz),
                         'bonus': sum(q['bonus'] for q in zz), 'zakaz_royxati': zz})
    if len(foizlar) == 1:  # shu davrda amal qilgan stavka (hozirgisi emas)
        foiz = foizlar.pop()
    return {'yoqilgan': soz.sotuvchi_bonusi or any(q['bonus'] for q in qatorlar), 'foiz': foiz, 'sotuvchilar': qatorlar,
            'jami': sum(q['bonus'] for q in qatorlar)}


def tolov_filiali(filial):
    """To'lovning filiali — zakaz rasmiylashtirilgan filial (tushum va ushlab qolingan avans bilan bir xil);
    zakazsiz to'lov — smena (kassa) filiali. Filial kassasi o'chiq bo'lsa (standart) smenalar filialsiz bo'ladi,
    shu sabab faqat smena bo'yicha filtr filial jarimalarini 0 qilib qo'yardi."""
    if not filial:
        return Q()
    return Q(zakaz__filial_id=filial) | Q(zakaz__isnull=True, smena__filial_id=filial)


def _farqlar(shart=Q()):
    """Zakazning narx farqlari (`TushumFarqi`) yig'indisi — subquery, join qatorlarni ko'paytirmasin."""
    return Coalesce(Subquery(TushumFarqi.objects.filter(shart, zakaz=OuterRef('pk')).values('zakaz')
                             .annotate(s=Sum('summa')).values('s')), 0)


def tan_olingan(zakazlar, kalit):
    """{kalit: summa} — to'liq to'langan, bekor qilinmagan zakazlar butun vaqt bo'yicha. Keyin oshgan narxning hali to'lanmagan
    farqi kirmaydi — hisobotdagidek (avval salonchi va promokod tushumi `jami` ni to'liq sanardi, 338)."""
    q = zakazlar.filter(tolangan_sana__isnull=False).exclude(holat=Zakaz.Holat.BEKOR)
    return dict(q.annotate(tan=F('jami') - _farqlar(Q(sana__isnull=True))).order_by().values_list(kalit).annotate(s=Sum('tan')))


def _bekor_qilinmagan(qs, oxiri):
    return qs.exclude(Q(holat=Zakaz.Holat.BEKOR) & (Q(bekor_vaqti__isnull=True) | Q(bekor_vaqti__date__lte=oxiri)))


# Har uch funksiya zakazlarni `tushum` annotatsiyasi bilan qaytaradi — davr tushumiga kiradigan (yoki storno) summa.
def yangi_zakazlar(salon, boshi, oxiri, f=None):
    """Yangi zakazlar — birinchi to'lovi (avans yoki qoldiq) shu davrda olingan zakazlar. Hamma joyda shu ta'rif: Dashboard,
    Oylik foyda, Sotuvchilar, Xodimlar nazorati, haftalik xabar (avval hisobotlarda yaratilgan sana bo'yicha sanalib,
    noyabrda Dashboard 25, hisobot 21 chiqardi, 2026-12-12). To'lovlar o'zgarmaydi — soni keyin ham o'zgarmaydi."""
    birinchi = (Tolov.objects.filter(zakaz=OuterRef('pk'), tur__in=[Tolov.Tur.AVANS, Tolov.Tur.QOLDIQ])
                .order_by('vaqt').values('vaqt')[:1])
    return (Zakaz.objects.filter(salon=salon, **(f or {})).annotate(birinchi=Subquery(birinchi))
            .filter(birinchi__date__range=(boshi, oxiri)))


def tushum_zakazlari(salon, boshi, oxiri, f):
    """Oyda to'liq to'langan va shu oy oxirigacha bekor qilinmagan zakazlar. `tushum` — shu kuni tan olingan summa:
    keyin yopilgan oy ustidan narx oshgan bo'lsa, farq bu yerga emas, `farq_zakazlari` ga kiradi."""
    return _bekor_qilinmagan(Zakaz.objects.filter(salon=salon, tolangan_sana__range=(boshi, oxiri), **f), oxiri)         .annotate(tushum=F('jami') - _farqlar())


def farq_zakazlari(salon, boshi, oxiri, f):
    """Daromadi yopilgan oyda tan olingan, keyin narxi o'zgargan zakazlar: oshgani — farq to'liq to'langan, pasaygani — pasaygan kuni."""
    davrda = Q(sana__range=(boshi, oxiri))
    return (_bekor_qilinmagan(Zakaz.objects.filter(
        Exists(TushumFarqi.objects.filter(davrda, zakaz=OuterRef('pk'))), salon=salon, **f), oxiri)
        .annotate(tushum=_farqlar(davrda), farq_sana=Subquery(
            TushumFarqi.objects.filter(davrda, zakaz=OuterRef('pk')).values('zakaz').annotate(m=Max('sana')).values('m'))))


def storno_zakazlari(salon, boshi, oxiri, f):
    """Oldingi oylarda daromadga kirgan, shu oyda bekor qilingan zakazlar — tushumdan ayiriladi
    (`tushum` — davrgacha tan olingan summa: to'lanmagan yoki keyin tan olingan narx farqisiz)."""
    return (Zakaz.objects.filter(salon=salon, holat=Zakaz.Holat.BEKOR, bekor_vaqti__date__range=(boshi, oxiri),
                                 tolangan_sana__lt=boshi, **f)
            .annotate(tushum=F('jami') - _farqlar(Q(sana__isnull=True) | Q(sana__gte=boshi))))


def pul_harakati(salon, boshi, oxiri, filial=None):
    """Davrda kassaga kirgan va mijozga qaytarilgan pul (barcha to'lov usullari): `kirim` — avans va qoldiq,
    `qaytarilgan` — bekor qilingan zakazlarga qaytarilgan pul, `jarimalar`, `kelmadi` — rahbar «kelmadi» degan
    o'tkazmalar. «Kelmadi» qaytarilgan pul kabi belgilangan kuni ayiriladi: to'lov kunining davri (yopilgan oy) o'zgarmaydi."""
    T = Tolov.Tur
    q = Tolov.objects.filter(tolov_filiali(filial), salon=salon)
    r = q.filter(vaqt__date__range=(boshi, oxiri)).aggregate(
        kirim=Sum('summa', filter=Q(tur__in=[T.AVANS, T.QOLDIQ])), qaytarilgan=Sum('summa', filter=Q(tur=T.VOZVRAT)),
        jarimalar=Sum('summa', filter=Q(tur=T.JARIMA)))
    r['kelmadi'] = q.filter(tasdiq=Tolov.Tasdiq.KELMADI, tur__in=[T.AVANS, T.QOLDIQ],
                            tasdiq_vaqti__date__range=(boshi, oxiri)).aggregate(s=Sum('summa'))['s']
    return {k: v or 0 for k, v in r.items()}


def kirim_boyicha(salon, boshi, oxiri, kalit, filial=None):
    """Davrda kirgan pul (avans + qoldiq + jarima − shu davrda «kelmadi» deb belgilangan o'tkazmalar) `kalit` maydoni bo'yicha:
    {'naqd': ..., 'karta': ...}. Jami `pul_harakati` dagi kirim + jarimalar − kelmadi ga teng: kunlik va haftalik xabar, «Bugun»,
    Pul oqimi va xodimlar kassasi Dashboard bilan bir xil chiqadi. Mijozga qaytarilgan pul bu yerda ayirilmaydi."""
    T = Tolov.Tur
    q = Tolov.objects.filter(tolov_filiali(filial), salon=salon).order_by()
    natija = dict(q.filter(vaqt__date__range=(boshi, oxiri), tur__in=[T.AVANS, T.QOLDIQ, T.JARIMA])
                  .values_list(kalit).annotate(s=Sum('summa')))
    for k, s in (q.filter(tasdiq=Tolov.Tasdiq.KELMADI, tur__in=[T.AVANS, T.QOLDIQ], tasdiq_vaqti__date__range=(boshi, oxiri))
                 .values_list(kalit).annotate(s=Sum('summa'))):
        natija[k] = natija.get(k, 0) - s
    return {k: s for k, s in natija.items() if s}


def tuzatishlar_jami(salon, boshi, oxiri, filial=None):
    """Davrda yozilgan tuzatishlar (335) — yopilgan oylardagi xato farqi. Butun salonniki, filial ko'rinishiga kirmaydi."""
    if filial:
        return 0
    return Tuzatish.objects.filter(salon=salon, sana__range=(boshi, oxiri)).aggregate(s=Sum('summa'))['s'] or 0


def foyda(salon, boshi, oxiri, filial=None):
    """Davr foydasi (kassa usuli) — P&L, dashbord va grafiklar uchun yagona ta'rif.

    `filial` berilsa — shu filial natijasi: uning zakazlari to'lovlari va unga yozilgan xarajatlar. Filialga
    biriktirilmagan (umumiy) xarajatlar filial ko'rinishiga kirmaydi.
    """
    f = {'filial_id': filial} if filial else {}
    pul = pul_harakati(salon, boshi, oxiri, filial)
    tushum = pul['kirim'] - pul['qaytarilgan'] - pul['kelmadi']

    xarajatlar = Xarajat.objects.filter(salon=salon, holat=Xarajat.Holat.TASDIQLANDI,
                                        sana__range=(boshi, oxiri), **f)

    def modda_boyicha(qs):
        return {r['modda']: r['s'] for r in qs.values('modda').annotate(s=Sum('summa')).order_by('-s', 'modda')}  # tartib barqaror: kattasi birinchi

    from .moddalar import togridan_kodlar
    tk = togridan_kodlar(salon)  # standart va salonning o'z moddalari (FT-13.1)
    togridan = xarajatlar.filter(modda__in=tk)
    operatsion = xarajatlar.exclude(modda__in=tk)
    togridan_jami = togridan.aggregate(s=Sum('summa'))['s'] or 0
    operatsion_jami = operatsion.aggregate(s=Sum('summa'))['s'] or 0
    # Bonus yoqilgan bo'lsa xarajatga avtomatik qo'shiladi (Ilova B, 5-qator); qo'lda kiritilmaydi
    bonus = _bonuslar(salon, boshi, oxiri, filial)['jami']

    yalpi = tushum - togridan_jami
    operatsion_foyda = yalpi - operatsion_jami - bonus
    tuzatish = tuzatishlar_jami(salon, boshi, oxiri, filial)
    sof = operatsion_foyda + pul['jarimalar'] + tuzatish  # soliq hisoblanmaydi: salon to'lagan soliq oddiy xarajat sifatida kiritiladi

    yangi = yangi_zakazlar(salon, boshi, oxiri, f).aggregate(n=Count('id'), s=Sum('jami'))
    return {
        'tushum': tushum, 'kirim': pul['kirim'], 'qaytarilgan': pul['qaytarilgan'], 'kelmadi': pul['kelmadi'],
        'togridan_togri_xarajat': togridan_jami, 'togridan_togri_moddalar': modda_boyicha(togridan),
        'yalpi_foyda': yalpi,
        'operatsion_xarajat': operatsion_jami + bonus, 'operatsion_moddalar': modda_boyicha(operatsion),
        'sotuvchi_bonusi': bonus,
        'xarajatlar': togridan_jami + operatsion_jami,  # kiritilgan xarajatlar jami (bonussiz)
        'operatsion_foyda': operatsion_foyda,
        'jarimalar': pul['jarimalar'], 'boshqa_daromad': pul['jarimalar'], 'tuzatish': tuzatish,
        'sof_foyda': sof,
        'rentabellik': round(sof / tushum * 100, 1) if tushum > 0 else None,
        'zakazlar_soni': yangi['n'], 'ortacha_chek': (yangi['s'] or 0) // yangi['n'] if yangi['n'] else 0,
    }


def kelgusi_avanslar(salon, filial=None):
    """Libosi hali berilmagan zakazlar uchun olingan pul: tushumga kirgan, lekin zakaz bekor bo'lsa
    qoidaga ko'ra qaytarilishi mumkin. `tolangan_summa` ta'rifi: narx tushganda mijozga qaytarilgani (VOZVRAT) ayiriladi."""
    r = Tolov.objects.filter(
        Tolov.HAQIQIY, salon=salon, tur__in=[Tolov.Tur.AVANS, Tolov.Tur.QOLDIQ, Tolov.Tur.VOZVRAT],
        zakaz__holat__in=[Zakaz.Holat.BRON, Zakaz.Holat.CHEGIRMA_KUTILMOQDA, Zakaz.Holat.VAQTINCHALIK],
        **({'zakaz__filial_id': filial} if filial else {})).aggregate(
        kirim=Sum('summa', filter=~Q(tur=Tolov.Tur.VOZVRAT)), qaytim=Sum('summa', filter=Q(tur=Tolov.Tur.VOZVRAT)))
    return (r['kirim'] or 0) - (r['qaytim'] or 0)


def foyda_zarar(salon, yil, oy, filial=None):
    """Oylik foyda va zarar (Ilova B), kassa usulida — `foyda()` + oy holati."""
    boshi, oxiri = oy_chegaralari(yil, oy)
    fd = foyda(salon, boshi, oxiri, filial)
    from .moddalar import modda_nomlari
    nomlar = modda_nomlari(salon)
    # «Qayerga ketdi» (kanvas FoydaShisha): tasdiqlangan xarajatlar moddalar bo'yicha, kattasi oldin
    moddalar = {**fd['togridan_togri_moddalar']}
    for k, v in fd['operatsion_moddalar'].items():
        moddalar[k] = moddalar.get(k, 0) + v
    return {
        'oy': f'{yil}-{oy:02d}', 'filial': filial,
        **fd,
        'xarajat_moddalari': [{'kod': k, 'nomi': nomlar.get(k, k), 'summa': v}
                              for k, v in sorted(moddalar.items(), key=lambda x: -x[1])],
        **libos_investitsiyasi(salon, filial),
        **libos_xaridi_oy(salon, yil, oy, filial),
        'yetkazib_qarz': yetkazib_qarz(salon),
        'kelgusi_avanslar': kelgusi_avanslar(salon, filial),
        'tannarxsiz_liboslar': Libos.objects.filter(
            salon=salon, tannarx__isnull=True, holat__in=FAOL_LIBOS_HOLATLARI).count(),
        'tasdiqlanmagan_xarajatlar': Xarajat.objects.filter(
            salon=salon, holat=Xarajat.Holat.KUTILMOQDA, sana__range=(boshi, oxiri)).count(),
    }


def libos_investitsiyasi(salon, filial=None):
    """Faol liboslarning xarid tannarxi (investitsiya) va ular butun vaqt davomida qoplagan tushum.

    P&L foydasi libos xaridini xarajat sifatida hisoblamaydi, shuning uchun rentabellik yangi salonda juda yuqori
    chiqadi — haqiqiy rasm uchun investitsiya qanchasi qoplangani ham ko'rsatiladi (libos hisobotidagi «Qoplash» kabi).
    """
    liboslar = Libos.objects.filter(salon=salon, holat__in=FAOL_LIBOS_HOLATLARI, tannarx__isnull=False)
    if filial:
        liboslar = liboslar.filter(filial_id=filial)
    investitsiya = liboslar.aggregate(s=Sum('tannarx'))['s'] or 0
    qoplagan = ZakazPozitsiya.objects.filter(
        salon=salon, libos__in=liboslar, zakaz__tolangan_sana__isnull=False,
    ).exclude(zakaz__holat=Zakaz.Holat.BEKOR).aggregate(s=Sum('narx'))['s'] or 0
    return {'investitsiya': investitsiya, 'investitsiya_qoplagan': qoplagan,
            'qoplash_foiz': round(qoplagan / investitsiya * 100, 1) if investitsiya else None}


BOSHLANGICH_KATALOG_KUN = 30


def yetkazib_qarz(salon):
    from apps.catalog.yetkazib import jami_qarz
    return jami_qarz(salon)


def _yopilgan_xarid(salon, yil, oy, filial=None):
    """Yopilgan oy xaridi — yopish paytida saqlangan raqam (333): keyin tuzatilgan tannarx qoplashga ta'sir qiladi, lekin
    yopilgan oyning «Qo'lingizda qolgan pul»ini o'zgartirmaydi — farqi birinchi ochiq oyga o'tadi (335). Filial
    ko'rinishi saqlanmaydi, u doim joriy ma'lumotdan."""
    if filial:
        return None
    nusxa = YopilganOy.objects.filter(salon=salon, yil=yil, oy=oy).values_list('hisobot', flat=True).first() or {}
    if 'libos_xaridi' not in nusxa:  # bu qator paydo bo'lishidan oldin yopilgan oy
        return None
    return {'libos_xaridi': nusxa['libos_xaridi'], 'libos_xaridi_soni': nusxa.get('libos_xaridi_soni', 0)}


def birinchi_ochiq_oy(salon):
    """Oxirgi yopilgan oydan keyingi oy: yopilgan oylar xaridiga tegishli o'zgarishlar shu oyga yoziladi. Yopilgan oy
    bo'lmasa — None."""
    oxirgi = YopilganOy.objects.filter(salon=salon).order_by('-yil', '-oy').values_list('yil', 'oy').first()
    return _oy_siljit(*oxirgi, 1) if oxirgi else None


def _yopilganlar_farqi(salon):
    """Yopilgan oylar xaridi keyin qancha o'zgargan: hozirgi ma'lumotdagi jami − yopishda saqlangan jami (335). Keyin
    kiritilgan tannarx, bekor qilingan yetkazib beruvchi to'lovi, keyin biriktirilgan yetkazib beruvchi shu yerda chiqadi.
    Har yopilgan oy raqamiga o'sha paytdagi farq ham kirgan, shuning uchun hech bir pul ikki marta yoki umuman hisoblanmay qolmaydi."""
    saqlangan, oraliqlar = 0, []
    for y, m, h in (YopilganOy.objects.filter(salon=salon).order_by('yil', 'oy').values_list('yil', 'oy', 'hisobot')):
        if 'libos_xaridi' not in (h or {}):
            continue
        saqlangan += h['libos_xaridi']
        boshi, oxiri = oy_chegaralari(y, m)
        if oraliqlar and oraliqlar[-1][1] + timedelta(days=1) == boshi:  # ketma-ket oylar — bitta so'rov
            oraliqlar[-1][1] = oxiri
        else:
            oraliqlar.append([boshi, oxiri])
    return sum(libos_xaridi(salon, b, o)['libos_xaridi'] for b, o in oraliqlar) - saqlangan


def libos_xaridi_oy(salon, yil, oy, filial=None):
    """Oy xaridi: yopilgan oyda — saqlangan raqam; birinchi ochiq oyda — o'ziniki va yopilgan oylardan o'tgan farq
    (`xarid_otgan` — shu farq); qolgan ochiq oylarda — o'ziniki."""
    if (nusxa := _yopilgan_xarid(salon, yil, oy, filial)):
        return {**nusxa, 'xarid_otgan': 0}
    r = libos_xaridi(salon, *oy_chegaralari(yil, oy), filial)
    otgan = _yopilganlar_farqi(salon) if not filial and birinchi_ochiq_oy(salon) == (yil, oy) else 0
    return {**r, 'libos_xaridi': r['libos_xaridi'] + otgan, 'xarid_otgan': otgan}


def liboslar_xarid_oyi(salon, liboslar):
    """{libos_id: {'oy', 'yopilgan', 'xaridda'}} — yetkazib beruvchisiz bo'lsa, libos puli qaysi oyning `libos_xaridi`ga
    tushishi va u oy qotganmi (334). Rahbar tannarx yoki yetkazib beruvchini o'zgartirishdan oldin ekranda shu aytiladi.
    `oy` None — salon ochilgan paytdagi zaxira (hech bir oyga kirmaydi); `xaridda` — jami summasi bor xariddan."""
    dan = timezone.localdate(salon.yaratilgan) + timedelta(days=BOSHLANGICH_KATALOG_KUN)
    qotgan = {(y, m) for y, m, h in YopilganOy.objects.filter(salon=salon).values_list('yil', 'oy', 'hisobot')
              if 'libos_xaridi' in (h or {})}
    ochiq = birinchi_ochiq_oy(salon)  # yopilgan oydagi libos o'zgarsa, farq shu oyga yoziladi (335)
    natija = {}
    for l in liboslar:
        tp = l.toplam
        xaridda = bool(tp and tp.jami_summa is not None)
        sana = tp.sana if xaridda and tp.yetkazib_beruvchi_id is None else timezone.localdate(l.yaratilgan)
        bor = sana is not None and sana >= dan
        natija[l.id] = {'oy': f'{sana:%Y-%m}' if bor else None, 'yopilgan': bor and (sana.year, sana.month) in qotgan,
                        'farq_oyi': f'{ochiq[0]}-{ochiq[1]:02d}' if ochiq else None, 'xaridda': xaridda}
    return natija


def libos_xaridi(salon, boshi, oxiri, filial=None):
    """Davrda liboslarga ketgan pul — egasining «foyda bor, pul qani?» savoliga javob.

    Foyda libos xaridini xarajat deb hisoblamaydi (u investitsiya), lekin pul baribir ketgan: «qo'lda qolgan pul» =
    sof foyda − libos xaridi. Yetkazib beruvchisi yozilgan libos va aksessuar partiyasi uchun — unga davrda to'langan pul
    (qarzga olingani to'langanda ketadi), yozilmagani uchun — qo'shilgan kuni narxi (libos tannarxi, partiya soni × narx).
    Salon ochilgandan keyingi birinchi 30 kun — mavjud zaxirani tizimga kiritish (boshlang'ich katalog), xarid emas.
    """
    from apps.catalog.models import AksessuarPartiya, YetkazibBeruvchiTolov
    dan = max(boshi, timezone.localdate(salon.yaratilgan) + timedelta(days=BOSHLANGICH_KATALOG_KUN))
    # Yetkazib beruvchisiz xarid summasi (Xaridlar, ommaviy qo'shishdagi jami tannarx) — xarid sanasida: xaridga
    # avval qo'shilgan liboslar ham kiradi, ularning qo'shilgan kuni boshqa oyda bo'lishi mumkin
    xariddagi = Q(toplam__jami_summa__isnull=False, toplam__yetkazib_beruvchi__isnull=True, yetkazib_beruvchi__isnull=True)
    hammasi = Libos.objects.filter(salon=salon, tannarx__isnull=False)
    if filial:
        hammasi = hammasi.filter(filial_id=filial)
    q = hammasi.filter(yaratilgan__date__range=(dan, oxiri)).exclude(xariddagi)
    x = hammasi.filter(xariddagi, toplam__sana__range=(dan, oxiri))
    soni = q.count() + x.count()
    ozi = ((q.filter(yetkazib_beruvchi__isnull=True).aggregate(s=Sum('tannarx'))['s'] or 0)
           + (x.aggregate(s=Sum('tannarx'))['s'] or 0))
    # yetkazib beruvchi to'lovlari va aksessuar partiyalari filialga bog'lanmagan — filial ko'rinishida faqat liboslar
    if filial:
        return {'libos_xaridi': ozi, 'libos_xaridi_soni': soni}
    aksessuar = (AksessuarPartiya.objects.filter(salon=salon, yetkazib_beruvchi__isnull=True, sana__range=(dan, oxiri))
                 .aggregate(s=Sum(F('soni') * F('narx')))['s'] or 0)
    tolangan = YetkazibBeruvchiTolov.objects.filter(salon=salon, bekor_vaqti=None, sana__range=(dan, oxiri)).aggregate(s=Sum('summa'))['s'] or 0
    return {'libos_xaridi': ozi + aksessuar + tolangan, 'libos_xaridi_soni': soni}


PNL_QATORLARI = {'kirim': 'Kirgan pul (avans va qoldiq)', 'qaytarilgan': 'Mijozlarga qaytarilgan',
                 'kelmadi': "Kelmagan o'tkazmalar", 'jarima': 'Jarimalar',
                 'xarajat': 'Xarajatlar', 'bonus': 'Sotuvchi bonusi', 'tuzatish': "Yopilgan oylar bo'yicha tuzatishlar"}


def pnl_tafsilot(salon, yil, oy, qator, filial=None):
    """P&L qatorini tashkil qilgan to'lov va xarajatlar ro'yxati (FT-18.2). Jami foyda_zarar() dagi qatorga teng."""
    if qator not in PNL_QATORLARI:
        return None
    boshi, oxiri = oy_chegaralari(yil, oy)
    f = {'filial_id': filial} if filial else {}
    q = []

    def qosh(matn, summa, sana=None, zakaz=None):
        q.append({'matn': matn, 'summa': summa, 'sana': sana, 'zakaz_id': zakaz.id if zakaz else None})

    turlar = {'kirim': [Tolov.Tur.AVANS, Tolov.Tur.QOLDIQ], 'qaytarilgan': [Tolov.Tur.VOZVRAT],
              'jarima': [Tolov.Tur.JARIMA]}.get(qator)
    if turlar:
        for t in (Tolov.objects.filter(tolov_filiali(filial), salon=salon, tur__in=turlar, vaqt__date__range=(boshi, oxiri))
                  .select_related('zakaz__mijoz').order_by('vaqt')):
            z = t.zakaz
            # butun gap bitta f-satr — tarjimada andoza bo'lib mos kelsin (apps/tenants/tarjima.py)
            matn = (f'{t.get_tur_display()} · zakaz #{z.raqam} · {z.mijoz.fio or z.mijoz.telefon} · {t.get_usul_display()}'
                    if z else f'{t.get_tur_display()} · {t.get_usul_display()}')
            qosh(matn, t.summa, timezone.localtime(t.vaqt).date(), z)
    elif qator == 'kelmadi':
        for t in (Tolov.objects.filter(tolov_filiali(filial), salon=salon, tasdiq=Tolov.Tasdiq.KELMADI,
                                       tur__in=[Tolov.Tur.AVANS, Tolov.Tur.QOLDIQ], tasdiq_vaqti__date__range=(boshi, oxiri))
                  .select_related('zakaz__mijoz').order_by('tasdiq_vaqti')):
            z = t.zakaz
            qosh(f"{t.get_tur_display()} · zakaz #{z.raqam} · {z.mijoz.fio or z.mijoz.telefon} · {t.get_usul_display()} "
                 f"({timezone.localtime(t.vaqt):%d.%m} olingan)", t.summa, timezone.localtime(t.tasdiq_vaqti).date(), z)
    elif qator == 'xarajat':
        from .moddalar import modda_nomlari
        nomlar = modda_nomlari(salon)
        for x in (Xarajat.objects.filter(salon=salon, holat=Xarajat.Holat.TASDIQLANDI, sana__range=(boshi, oxiri), **f)
                  .order_by('sana', 'id')):
            qosh(f'{nomlar.get(x.modda, x.modda)}{" · " + x.izoh if x.izoh else ""}', x.summa, x.sana)
    elif qator == 'tuzatish':
        for t in [] if filial else Tuzatish.objects.filter(salon=salon, sana__range=(boshi, oxiri)).order_by('sana', 'id'):
            qosh(f'{t.yil}-{t.oy:02d} uchun · {t.sabab}', t.summa, t.sana)
    else:  # bonus
        for b in sotuvchi_bonuslari(salon, yil, oy, filial)['sotuvchilar']:
            if b['bonus']:
                qosh(f"Sotuvchi bonusi · {b['ism']}", b['bonus'], oxiri)
    jami = sum(r['summa'] for r in q)
    return {'oy': f'{yil}-{oy:02d}', 'qator': qator, 'sarlavha': PNL_QATORLARI[qator], 'qatorlar': q, 'jami': jami}


def kutilayotgan_daromad(salon, sana, filial=None):
    """Avans olingan, lekin `sana` kuniga qoldiq to'lanmagan faol zakazlar (6.1, FT-19.6).

    Kutilayotgan daromad P&L ga kirmaydi; qoldiq to'langach zakaz hozirgi daromadga o'tadi.
    """
    # O'tgan sana uchun: o'sha kuni hali faol bo'lgan zakazlar (keyinroq bekor qilingani ham kiradi). Bitta so'rov.
    zakazlar = (Zakaz.objects.filter(salon=salon, **({'filial_id': filial} if filial else {}))
                .exclude(Q(holat=Zakaz.Holat.BEKOR) & (Q(bekor_vaqti__isnull=True) | Q(bekor_vaqti__date__lte=sana)))
                # `tolangan_summa` ta'rifi: narx tushganda mijozga qaytarilgan pul (VOZVRAT) ayiriladi
                .annotate(avans=Coalesce(Sum('tolovlar__summa', filter=~Q(tolovlar__tasdiq='kelmadi') & Q(
                    tolovlar__tur__in=[Tolov.Tur.AVANS, Tolov.Tur.QOLDIQ], tolovlar__vaqt__date__lte=sana)), 0)
                    - Coalesce(Sum('tolovlar__summa', filter=Q(tolovlar__tur=Tolov.Tur.VOZVRAT,
                                                               tolovlar__vaqt__date__lte=sana)), 0))
                # to'liq to'langanlar chiqadi; daromadi yopilgan oyda tan olinib, narx farqi hali to'lanmagani yoki o'tkazmasi
                # keyin «kelmadi» bo'lgani (`tolangan_sana` saqlanadi, 327) qoladi. Narx — `sana` kunidagisi
                .exclude(Q(tolangan_sana__lte=sana) & Q(avans__gte=F('jami') - _farqlar(Q(yaratilgan__date__gt=sana)))
                         & ~Exists(TushumFarqi.objects.filter(
                             Q(sana__isnull=True) | Q(sana__gt=sana), zakaz=OuterRef('pk'), yaratilgan__date__lte=sana)))
                .filter(avans__gt=0).select_related('mijoz').order_by('olib_ketish', 'raqam'))
    natija = [{'zakaz': z.raqam, 'mijoz': z.mijoz.telefon, 'olib_ketish': z.olib_ketish,
               'avans': z.avans, 'qolgan': z.jami - z.avans, 'jami': z.jami} for z in zakazlar]
    return {
        'sana': sana, 'zakazlar': natija,
        'jami': sum(r['jami'] for r in natija),
        'olingan_avans': sum(r['avans'] for r in natija),
        'qolgan_summa': sum(r['qolgan'] for r in natija),
    }


def _oy_siljit(yil, oy, n):
    i = yil * 12 + (oy - 1) + n
    return i // 12, i % 12 + 1


def taqqoslash(salon, yil, oy, filial=None, bugun=None):
    """O'tgan oy va o'tgan yilning shu oyi bilan taqqoslash (FT-18.1).

    Joriy (hali tugamagan) oy tanlansa, solishtiriladigan oy ham shu kungacha olinadi: 7-noyabrda noyabrning 7 kuni
    oktabrning 1–7 kunlari bilan solishtiriladi. Aks holda 7 kun 31 kun bilan taqqoslanib, «−63%» kabi yolg'on pasayish
    chiqardi. `gacha_kun` — solishtirilgan oxirgi kun (to'liq oyda None).
    """
    bugun = bugun or timezone.localdate()
    joriy = (yil, oy) == (bugun.year, bugun.month)

    def qisqa(y, m):
        boshi, oxiri = oy_chegaralari(y, m)
        if joriy:
            oxiri = boshi.replace(day=min(bugun.day, oxiri.day))  # 31-martda fevralning oxirgi kunigacha
        r = foyda(salon, boshi, oxiri, filial)  # oy holati (investitsiya, tasdiqlar) kerak emas
        return {'oy': f'{y}-{m:02d}', 'gacha_kun': oxiri.day if joriy else None,
                'tushum': r['tushum'], 'sof_foyda': r['sof_foyda'], 'zakazlar_soni': r['zakazlar_soni']}
    return {'otgan_oy': qisqa(*_oy_siljit(yil, oy, -1)), 'otgan_yil': qisqa(yil - 1, oy), 'qisman': joriy}


def oylik_qator(salon, yil, oy, soni=12, filial=None):
    """Oxirgi `soni` oy: tushum va sof foyda (dashborddagi 12 oylik grafik, 6.5); `kirdi` — haqiqatan kirgan pul
    (avans, qoldiq, jarima; rahbar «kelmadi» degan o'tkazma ayirilgan — u pul kelmagan, «chiqdi» ga ham yozilmaydi),
    `chiqdi` — qaytarilgan, xarajat va bonus (kirdi − chiqdi = sof foyda; «Oylik foyda» jadvali, Pul oqimi bilan bir xil)."""
    natija = []
    for n in range(-(soni - 1), 1):
        y, m = _oy_siljit(yil, oy, n)
        r = foyda(salon, *oy_chegaralari(y, m), filial)
        # tuzatish: foydaga qo'shilgani «kirdi»ga, ayirilgani «chiqdi»ga (335)
        kirdi = r['kirim'] + r['jarimalar'] - r['kelmadi'] + max(r['tuzatish'], 0)
        natija.append({'oy': f'{y}-{m:02d}', 'tushum': r['tushum'], 'sof_foyda': r['sof_foyda'],
                       'kirdi': kirdi, 'chiqdi': kirdi - r['sof_foyda']})
    return natija


def reja_holati(salon, bugun):
    """Oylik tushum rejasi (sozlamadagi `oylik_reja`): shu kalendar oyda butun salonga kirgan pul (Dashboard'dagi
    «Tushum» bilan bir xil ta'rif: avans + qoldiq + jarima − qaytarilgan) rejaning necha foizi. Reja 0 bo'lsa — None."""
    import calendar
    from apps.tenants.models import sozlama
    reja = sozlama(salon).oylik_reja
    if not reja:
        return None
    f = foyda(salon, bugun.replace(day=1), bugun)
    kirdi = f['tushum'] + f['jarimalar']
    oy_kunlari = calendar.monthrange(bugun.year, bugun.month)[1]
    # foiz yaxlitlanadi (9,75 mln / 10 mln — «97%» emas «98%»: yonidagi «9,8 mln» bilan mos), lekin reja bajarilmaguncha
    # 100% ko'rsatilmaydi (9,996 mln — «99%»)
    foiz = 0 if kirdi <= 0 else round(kirdi * 100 / reja) if kirdi >= reja else min(99, round(kirdi * 100 / reja))
    return {'reja': reja, 'kirdi': kirdi, 'foiz': foiz,
            'oy': bugun.month, 'qolgan_kun': oy_kunlari - bugun.day}
