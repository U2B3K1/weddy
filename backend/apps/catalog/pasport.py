"""Libos pasporti (R2): libos tafsilotida bir qarashda — hozir kimda va qachon qaytadi, kelgusi bronlar, samaradorlik.

Hammasi faqat o'qish: bronlar `bookings`, zakazlar `orders` modelidan so'raladi, hech narsa yozilmaydi.
Samaradorlik (necha marta berilgan, ijara narxi bo'yicha jami, tannarxni qoplash) faqat rahbarga — tannarx kabi.
«Ijara narxi bo'yicha» — «Libos samaradorligi» hisobotidagi «Qoplash (jami)» bilan bir xil ta'rif (to'liq to'langan,
bekor qilinmagan zakazlardagi pozitsiya narxi); salonning rasmiy tushumi emas (u faqat «Oylik foyda»da).
"""
from django.db.models import Max, Sum
from django.utils import timezone

BERILGAN = ('berildi', 'qaytarildi', 'yopildi')
KELGUSI = ('vaqtinchalik', 'chegirma_kutilmoqda', 'bron')


def _zakaz(z, filial_id=None, qattiq=False):
    from apps.tenants.filial_biriktirish import korinadimi
    if not korinadimi(z.filial_id, filial_id, qattiq):  # libos sotuvchiga ko'rinmaydigan zakazda: faqat sanalar
        return {'zakaz_id': None, 'raqam': None, 'mijoz': None, 'telefon': None, 'olib_ketish': z.olib_ketish,
                'qaytarish': z.qaytarish, 'holat': z.holat, 'holat_nomi': z.get_holat_display(), 'boshqa_filial': True}
    return {'zakaz_id': z.id, 'raqam': z.raqam, 'mijoz': z.mijoz.fio or z.mijoz.telefon, 'telefon': z.mijoz.telefon,
            'olib_ketish': z.olib_ketish, 'qaytarish': z.qaytarish, 'holat': z.holat, 'holat_nomi': z.get_holat_display()}


def libos_pasporti(salon, libos, rahbar=False, filial_id=None, qattiq=False):
    from apps.bookings.models import Bron  # faqat o'qish
    from apps.orders.models import Zakaz, ZakazPozitsiya

    bugun = timezone.localdate()
    hozir = (Zakaz.objects.filter(salon=salon, holat=Zakaz.Holat.BERILDI, pozitsiyalar__libos=libos)
             .select_related('mijoz').order_by('qaytarish').first())
    # Kelgusi bronlar: hali berilmagan zakazlar (vaqtinchalik bron muddati o'tganlari `Bron.kelgusi` da yo'q)
    zakaz_idlar = (Bron.kelgusi().filter(salon=salon, libos=libos, zakaz__isnull=False, zakaz__holat__in=KELGUSI)
                   .values_list('zakaz_id', flat=True))
    kelgusi = (Zakaz.objects.filter(id__in=list(zakaz_idlar)).select_related('mijoz').order_by('olib_ketish', 'raqam'))
    d = {
        'hozir': {**_zakaz(hozir, filial_id, qattiq), 'kechikkan': hozir.qaytarish < bugun} if hozir else None,
        'kelgusi': [_zakaz(z, filial_id, qattiq) for z in kelgusi],
    }
    if rahbar:
        poz = ZakazPozitsiya.objects.filter(salon=salon, libos=libos)
        berilgan = poz.filter(zakaz__holat__in=BERILGAN)
        tolangan = poz.filter(zakaz__tolangan_sana__isnull=False).exclude(zakaz__holat=Zakaz.Holat.BEKOR)
        jami = tolangan.aggregate(s=Sum('narx'))['s'] or 0
        oxirgi = berilgan.aggregate(s=Max('zakaz__olib_ketish'))['s']
        d['samaradorlik'] = {
            # ijaralar soni — yonidagi jami summa bilan bir asosda (to'langan zakazlar). Avval qo'lga berilganlari sanalib,
            # «3 marta berilgan» yonida 6 ta zakazning 9 mln jami turardi (2026-12-12)
            'berilgan': tolangan.values('zakaz').distinct().count(),
            'kiyilgan': kiyilgan_soni(salon, [libos.id]).get(libos.id, 0),
            'oxirgi_berilgan': min(oxirgi, bugun) if oxirgi else None,
            'ijara_jami': jami, 'tannarx': libos.tannarx,
            'qoplash_foiz': round(jami / libos.tannarx * 100, 1) if libos.tannarx else None,
        }
    return d


def kiyilgan_soni(salon, libos_idlari=None):
    """{libos_id: necha marta kiyilgan} — mijozga haqiqatan berilgan zakazlar (berildi, qaytarildi, yopildi); bron va bekor
    qilingani sanalmaydi (egasi, 2026-12-28: «ko'ylak necha marta kiyilgani rahbarga ko'rinsin»). To'lovga bog'liq emas —
    «O'zini oqlashi»dagi ijaralar soni (to'langan zakazlar) bilan farq qilishi mumkin."""
    from django.db.models import Count

    from apps.orders.models import ZakazPozitsiya
    qs = ZakazPozitsiya.objects.filter(salon=salon, zakaz__holat__in=BERILGAN)
    if libos_idlari is not None:
        qs = qs.filter(libos_id__in=libos_idlari)
    return dict(qs.values_list('libos_id').annotate(n=Count('zakaz', distinct=True)))


TARIX_MAKS = 200


def _artikul_davrlari(salon, libos):
    """[(artikul, gacha)] — libos qaysi artikullar bilan yurgan: hozirgisi (gacha=None) va o'zgartirishdan oldingilari
    (gacha — o'zgartirilgan vaqt). Eski artikulni keyin boshqa libos olsa, uning yozuvlari aralashmaydi."""
    from apps.tenants.models import Jurnal
    davrlar, joriy, gacha = [], libos.artikul, None
    for _ in range(20):
        davrlar.append((joriy, gacha))
        q = Jurnal.objects.filter(salon=salon, harakat='libos_artikul_ozgardi', yangi=joriy, vaqt__gte=libos.yaratilgan)
        if gacha is not None:
            q = q.filter(vaqt__lte=gacha)
        oldingi = q.order_by('-vaqt', '-id').first()
        if not oldingi or not oldingi.eski:
            break
        joriy, gacha = oldingi.eski, oldingi.vaqt
    return davrlar


def libos_tarixi(salon, libos):
    """Ko'ylak tarixi (egasi, 2026-12-28) — rahbarga: zakazlar (bron va berilganlar, holati bilan, yangisi birinchi —
    to'langan, lekin olib ketilmagan bron ham ko'rinsin), ta'mirlar va libos jurnali (qo'shilgan, narx, filial,
    holat o'zgarishlari). «kiyilgan» — faqat mijozga berilganlari (`kiyilgan_soni` bilan bir xil). Hammasi faqat o'qish."""
    from django.db.models import Q

    from apps.orders.models import Zakaz, ZakazPozitsiya
    from apps.tenants.models import Jurnal
    # vaqtinchalik / chegirma kutayotgan — hali zakaz emas, bekor — bo'lmagan ijara: tarixga kirmaydi
    poz = (ZakazPozitsiya.objects.filter(salon=salon, libos=libos, zakaz__holat__in=(Zakaz.Holat.BRON, *BERILGAN))
           .select_related('zakaz__mijoz').order_by('-zakaz__olib_ketish', '-zakaz__raqam'))
    ijaralar, korilgan = [], set()
    for p in poz:
        if p.zakaz_id in korilgan:  # bitta zakazda bir libos ikki marta bo'lmaydi, lekin baribir
            continue
        korilgan.add(p.zakaz_id)
        ijaralar.append({**_zakaz(p.zakaz), 'narx': p.narx})
    tamirlar = [{'boshlangan': t.boshlangan, 'tugagan': t.tugagan, 'ish_turi': t.ish_turi, 'kim': t.kim, 'narx': t.narx}
                for t in libos.tamirlar.all()[:TARIX_MAKS]]
    shart = Q()
    for artikul, gacha in _artikul_davrlari(salon, libos):
        # yalang artikul faqat libos harakatlarida (filial, yetkazib beruvchi) — promokod kodi ham yalang yoziladi
        q = Q(obyekt=f'libos {artikul}') | Q(obyekt=artikul, harakat__startswith='libos_')
        if gacha is not None:
            q &= Q(vaqt__lte=gacha)
        shart |= q
    # ta'mir yozuvlari yuqorida alohida — jurnaldagi nusxasi takrorlanmaydi
    jurnal = (Jurnal.objects.filter(shart, salon=salon, vaqt__gte=libos.yaratilgan).select_related('xodim')
              .exclude(harakat__in=['tamirga_berildi', 'tamir_tugadi'])[:TARIX_MAKS])
    return {
        'qoshilgan': timezone.localdate(libos.yaratilgan), 'qoshgan': libos.qoshgan.ism if libos.qoshgan else None,
        'kiyilgan': sum(1 for x in ijaralar if x['holat'] in BERILGAN), 'ijaralar': ijaralar[:TARIX_MAKS],
        'ijaralar_jami': len(ijaralar), 'tamirlar': tamirlar,
        'jurnal': [{'vaqt': j.vaqt, 'harakat': j.harakat, 'eski': j.eski, 'yangi': j.yangi,
                    'xodim': j.xodim.ism if j.xodim else None} for j in jurnal],
    }
