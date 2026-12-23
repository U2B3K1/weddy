"""Rahbar dashbordining ko'rsatkichlar paneli: kunlik tushum dinamikasi, eng ko'p ijaraga berilgan liboslar, yaqin bronlar,
liboslar holati va filiallar — bitta so'rovda (sahifa bir martada chiziladi).

Raqamlarning ta'rifi hisobotlar bilan bir xil: tushum — kassa usuli (`reports.foyda` dagi kabi: avans + qoldiq − mijozga
qaytarilgan − «kelmadi» o'tkazma), «yangi zakaz» — birinchi to'lovi davrda olingan zakaz. Taqqoslash halol: tanlangan davr
undan oldingi xuddi shuncha kun bilan solishtiriladi (oyning 7 kuni o'tgan oyning to'liq oyi bilan emas).
"""
from datetime import date, timedelta

from django.db.models import Count, Min, OuterRef, Q, Subquery, Sum
from django.db.models.functions import TruncDate
from django.utils import timezone
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.cash.models import Tolov
from apps.catalog.models import Libos
from apps.finance import reports
from apps.finance.models import Tuzatish, Xarajat
from apps.tenants.permissions import IsRahbar

from .models import Mijoz, Zakaz, ZakazPozitsiya
from .views_royxat import TOLANGAN, _libos_rasmi

KUNLAR = (7, 30, 90, 365)  # Hafta, Oy, Chorak, Yil
# Ijara hisoblanadigan zakazlar: bron qilingan va undan keyingi holatlar (vaqtinchalik va bekor qilingan — yo'q)
IJARA_HOLATLARI = (Zakaz.Holat.BRON, Zakaz.Holat.BERILDI, Zakaz.Holat.QAYTARILDI, Zakaz.Holat.YOPILDI)
YAQIN_HOLATLAR = (Zakaz.Holat.VAQTINCHALIK, Zakaz.Holat.CHEGIRMA_KUTILMOQDA, Zakaz.Holat.BRON)


def _kunlik_tushum(salon, boshi, oxiri, filial):
    """Har kun uchun kirgan pul (kassa usuli): avans, qoldiq va jarimalar — kunlar yig'indisi
    `reports.foyda(...)['tushum'] + ['jarimalar']` ga teng. Jarima ham kiradi: «Bu oy qancha ishladim», «Bugun kirdi»
    va «Oylik foyda» dagi «Kirgan pul» ham uni o'z ichiga oladi — grafik ular bilan bir xil raqam ko'rsatsin."""
    T = Tolov.Tur
    q = Tolov.objects.filter(reports.tolov_filiali(filial), salon=salon)
    kun = {}
    for r in (q.filter(vaqt__date__range=(boshi, oxiri)).annotate(k=TruncDate('vaqt')).values('k')
              .annotate(kirim=Sum('summa', filter=Q(tur__in=[T.AVANS, T.QOLDIQ, T.JARIMA])),
                        vozvrat=Sum('summa', filter=Q(tur=T.VOZVRAT)))):
        kun[r['k']] = (r['kirim'] or 0) - (r['vozvrat'] or 0)
    for r in (q.filter(tasdiq=Tolov.Tasdiq.KELMADI, tur__in=[T.AVANS, T.QOLDIQ], tasdiq_vaqti__date__range=(boshi, oxiri))
              .annotate(k=TruncDate('tasdiq_vaqti')).values('k').annotate(s=Sum('summa'))):
        kun[r['k']] = kun.get(r['k'], 0) - (r['s'] or 0)
    n = (oxiri - boshi).days + 1
    return [kun.get(boshi + timedelta(days=i), 0) for i in range(n)]


def _foiz(hozir, oldin):
    """O'zgarish foizi; oldingi davr 0 bo'lsa — None (foiz ma'nosiz, «yangi» deb ko'rsatiladi).
    Maxraj — moduli: oldingi tushum manfiy bo'lsa (qaytarilgan pul kirganidan ko'p), −100 000 → +500 000 «↓ −600%»
    bo'lib ko'rinardi (Hisobotlardagi `Taqqos` ham `Math.abs` bilan hisoblaydi)."""
    return round((hozir - oldin) * 100 / abs(oldin)) if oldin else None


def _yangi_mijozlar(salon, boshi, oxiri, filial):
    """Birinchi zakazi shu davrda ochilgan mijozlar soni. Mijoz har filialda alohida yozuv (2026-12-22) — odam telefon
    bo'yicha sanaladi: «Barcha filiallar»da ikki filialda zakaz qilgan bitta odam ikki «yangi» bo'lib chiqmasin."""
    zf = Q(zakazlar__filial_id=filial) if filial else Q()
    return (Mijoz.objects.filter(zf, salon=salon).values('telefon').annotate(birinchi=Min('zakazlar__yaratilgan'))
            .filter(birinchi__date__range=(boshi, oxiri)).count())


def _kunlar(boshi, oxiri, vaqtlar):
    """Vaqtlar ro'yxatini kunlar bo'yicha sanaydi (mahalliy sana) — davrning har kuni uchun son."""
    son = {}
    for v in vaqtlar:
        if v is None:
            continue
        k = timezone.localtime(v).date()
        son[k] = son.get(k, 0) + 1
    return [son.get(boshi + timedelta(days=i), 0) for i in range((oxiri - boshi).days + 1)]


def _kunlik_zakazlar(salon, boshi, oxiri, filial):
    """Har kungi yangi zakazlar — `reports.foyda` dagi ta'rif: birinchi to'lovi shu kuni olingan zakaz (jami `zakazlar_soni`)."""
    q = reports.yangi_zakazlar(salon, boshi, oxiri, {'filial_id': filial} if filial else None)
    return _kunlar(boshi, oxiri, q.values_list('birinchi', flat=True))


def _kunlik_mijozlar(salon, boshi, oxiri, filial):
    """Har kungi yangi mijozlar (birinchi zakazi shu kuni ochilgan) — jami `_yangi_mijozlar` ga teng."""
    zf = Q(zakazlar__filial_id=filial) if filial else Q()
    q = (Mijoz.objects.filter(zf, salon=salon).values('telefon').annotate(birinchi=Min('zakazlar__yaratilgan'))
         .filter(birinchi__date__range=(boshi, oxiri)))
    return _kunlar(boshi, oxiri, q.values_list('birinchi', flat=True))


def _kunlik_faol(salon, boshi, oxiri, zf):
    """Har kuni qo'shilgan faol mijozlar: davrdagi birinchi ijara zakazi shu kuni ochilgan mijozlar soni. Kunlar yig'indisi
    `_faol_mijozlar` dagi faol soniga teng — «Faol mijozlar» kartasidagi kichik grafik (yig'ilib boradi) shu raqamga keladi."""
    q = (Zakaz.objects.filter(salon=salon, holat__in=IJARA_HOLATLARI, yaratilgan__date__range=(boshi, oxiri), **zf)
         .values('mijoz__telefon').annotate(b=Min('yaratilgan')))  # odam — telefon bo'yicha (`_yangi_mijozlar`)
    return _kunlar(boshi, oxiri, [r['b'] for r in q])


def _kunlik_foyda(salon, boshi, oxiri, filial, kirgan):
    """Har kungi sof foyda (kassa usuli): kirgan pul − tasdiqlangan xarajatlar − sotuvchi bonusi (qaytarish akti kuni) ± tuzatishlar.
    Kunlar yig'indisi `reports.foyda(...)['sof_foyda']` ga teng — «Daromadlilik» kartasidagi kichik grafik (yig'ilib boradi)
    izohdagi «sof foyda» raqamiga keladi. `kirgan` — shu davrning `_kunlik_tushum` natijasi (qayta so'ralmaydi)."""
    kun = list(kirgan)
    for r in (Xarajat.objects.filter(salon=salon, holat=Xarajat.Holat.TASDIQLANDI, sana__range=(boshi, oxiri),
                                     **({'filial_id': filial} if filial else {}))
              .values('sana').annotate(s=Sum('summa'))):
        kun[(r['sana'] - boshi).days] -= r['s'] or 0
    for t in [] if filial else Tuzatish.objects.filter(salon=salon, sana__range=(boshi, oxiri)):
        kun[(t.sana - boshi).days] += t.summa
    for s in reports._bonuslar(salon, boshi, oxiri, filial)['sotuvchilar']:
        for z in s['zakaz_royxati']:
            kun[(z['qaytarilgan'] - boshi).days] -= z['bonus']
    return kun


def _faol_mijozlar(salon, boshi, oxiri, zf):
    """Davrda ijara zakazi ochgan mijozlar (faol) va ulardan davr boshlanishidan OLDIN ham ijaraga olganlari (qaytgan).
    Qolgani — shu davrda birinchi marta ijaraga olganlar (faol − qaytgan): «14 faol — 6 yangi, 8 qaytgan» bir-biriga teng
    bo'ladi. Avval «2 va undan ko'p zakaz» edi — shu davrda ikki marta kelgan yangi mijoz ham yangi, ham qaytgan bo'lib
    qolardi (sinov saloni, 2026-12-02: 9 yangi + 8 qaytgan > 14 faol). «Oldin» — butun salon bo'yicha (filial ko'rinishida ham)."""
    ids = set(Zakaz.objects.filter(salon=salon, holat__in=IJARA_HOLATLARI, yaratilgan__date__range=(boshi, oxiri), **zf)
              .values_list('mijoz__telefon', flat=True))  # odam — telefon bo'yicha (mijoz har filialda alohida yozuv)
    qaytgan = (Zakaz.objects.filter(salon=salon, holat__in=IJARA_HOLATLARI, mijoz__telefon__in=ids, yaratilgan__date__lt=boshi)
               .values('mijoz__telefon').distinct().count()) if ids else 0
    return len(ids), qaytgan


def _tuzilma(salon, boshi, oxiri, filial):
    """Davrdagi yangi zakazlar (birinchi to'lovi davrda) liboslarining kategoriyalar bo'yicha ijara summasi.
    Asos — zakazdagi libos narxi (kassa tushumi emas): bir zakazning puli kategoriyalarga bo'linmaydi."""
    birinchi = (Tolov.objects.filter(zakaz=OuterRef('zakaz'), tur__in=[Tolov.Tur.AVANS, Tolov.Tur.QOLDIQ])
                .order_by('vaqt').values('vaqt')[:1])
    q = (ZakazPozitsiya.objects.filter(salon=salon, **({'zakaz__filial_id': filial} if filial else {}))
         .exclude(zakaz__holat=Zakaz.Holat.BEKOR)
         .annotate(birinchi=Subquery(birinchi)).filter(birinchi__date__range=(boshi, oxiri))
         .values('libos__kategoriya__nomi').annotate(s=Sum('narx'), n=Count('id')).order_by('-s'))
    qator = [{'nomi': r['libos__kategoriya__nomi'], 'summa': r['s'] or 0, 'soni': r['n']} for r in q]
    if len(qator) > 4:  # 4 tadan ortig'i «Boshqa» ga
        qolgan = qator[3:]
        qator = qator[:3] + [{'nomi': 'Boshqa', 'summa': sum(x['summa'] for x in qolgan), 'soni': sum(x['soni'] for x in qolgan)}]
    return {'jami': sum(x['summa'] for x in qator), 'qator': qator}


def _kirdi(salon, boshi, oxiri, filial):
    """Davrda kirgan pul — panelning yagona ta'rifi: avans + qoldiq + jarima − qaytarilgan − «kelmadi» (KPI, grafik,
    oylik ustunlar va o'sish shu bilan hisoblanadi; `reports.foyda` dagi `tushum + jarimalar` ga teng)."""
    return sum(_kunlik_tushum(salon, boshi, oxiri, filial)) if boshi <= oxiri else 0


def _osish(salon, bugun, filial):
    """Shu oy kirgan pul (oyning shu kunigacha) — o'tgan oyning va o'tgan yilning xuddi shu kunlari bilan
    (`reports.taqqoslash` dagi qoida: 31-martda fevralning oxirgi kunigacha)."""
    def qismi(y, m):
        boshi, oxiri = reports.oy_chegaralari(y, m)
        return boshi, boshi.replace(day=min(bugun.day, oxiri.day))
    joriy = _kirdi(salon, bugun.replace(day=1), bugun, filial)
    oy = _kirdi(salon, *qismi(*reports._oy_siljit(bugun.year, bugun.month, -1)), filial)
    yil = _kirdi(salon, *qismi(bugun.year - 1, bugun.month), filial)
    return {'joriy': joriy, 'oy': {'oldin': oy, 'foiz': _foiz(joriy, oy)}, 'yil': {'oldin': yil, 'foiz': _foiz(joriy, yil)}}


def _oylar(salon, bugun, filial, soni=25):
    """Oxirgi `soni` kalendar oy (joriy, tugamagani ham): kirgan pul va yangi zakazlar. Kunlik qatorlardan yig'iladi —
    oylik ustunlar, «Yil» grafigi (12 to'liq oy va bir yil oldingisi) va KPI bir xil raqam ko'rsatadi."""
    y, m = reports._oy_siljit(bugun.year, bugun.month, -(soni - 1))
    boshi = date(y, m, 1)
    oylar = {}
    for i, (s, z) in enumerate(zip(_kunlik_tushum(salon, boshi, bugun, filial), _kunlik_zakazlar(salon, boshi, bugun, filial))):
        k = boshi + timedelta(days=i)
        o = oylar.setdefault(f'{k.year}-{k.month:02d}', {'oy': f'{k.year}-{k.month:02d}', 'tushum': 0, 'zakazlar': 0})
        o['tushum'] += s
        o['zakazlar'] += z
    return list(oylar.values())


class DashbordPanelView(APIView):
    """GET /api/dashbord/panel/?kun=7|30|90|365&filial= — rahbar bosh sahifasidagi ko'rsatkichlar va kartalar."""
    permission_classes = [IsRahbar]

    def get(self, request):
        salon, bugun = request.salon, timezone.localdate()
        try:
            kun = int(request.query_params.get('kun', 30))
        except ValueError:
            kun = 0
        if kun not in KUNLAR:
            raise ValidationError({'kun': "7, 30, 90 yoki 365 bo'lishi kerak."})
        from .views_royxat import _tanlangan_filial
        filial = _tanlangan_filial(request)
        zf = {'filial_id': filial} if filial else {}

        boshi = bugun - timedelta(days=kun - 1)
        oldin_oxiri = boshi - timedelta(days=1)
        oldin_boshi = oldin_oxiri - timedelta(days=kun - 1)
        hozir_kunlar = _kunlik_tushum(salon, boshi, bugun, filial)
        oldin_kunlar = _kunlik_tushum(salon, oldin_boshi, oldin_oxiri, filial)
        hozir_f = reports.foyda(salon, boshi, bugun, filial)
        oldin_f = reports.foyda(salon, oldin_boshi, oldin_oxiri, filial)
        hozir_kirdi = hozir_f['tushum'] + hozir_f['jarimalar']  # grafik bilan bir xil: avans, qoldiq va jarimalar
        oldin_kirdi = oldin_f['tushum'] + oldin_f['jarimalar']

        # Liboslar holati (faol liboslar): mijozda — berilgan zakazdagi, bo'sh — qolgan «bo'sh» holatdagilar
        from apps.catalog.views import mijozdagi_liboslar
        faol = Libos.objects.filter(salon=salon, holat__in=reports.FAOL_LIBOS_HOLATLARI, **zf)
        holatlar = dict(faol.values_list('holat').annotate(n=Count('id')))
        mijozda = len(mijozdagi_liboslar(salon.id, list(faol.values_list('id', flat=True))))
        tozalashda = holatlar.get(Libos.Holat.TOZALASHDA, 0)
        tamirda = holatlar.get(Libos.Holat.TAMIRDA, 0)
        bosh = max(0, holatlar.get(Libos.Holat.BOSH, 0) - mijozda)

        # Eng ko'p ijaraga berilgan liboslar (butun vaqt): to'liq to'langan, bekor qilinmagan zakazlar — libos kartasi va
        # «Qaysi libos o'zini oqladi» bilan bir ta'rif (avval to'lanmagan kelgusi bron ham sanalib, «7 marta» chiqardi, kartada 6)
        top = list(ZakazPozitsiya.objects.filter(salon=salon, zakaz__holat__in=IJARA_HOLATLARI, zakaz__tolangan_sana__isnull=False,
                                                 **({'zakaz__filial_id': filial} if filial else {}))
                   .values('libos').annotate(n=Count('zakaz', distinct=True), s=Sum('narx')).order_by('-n', '-s')[:5])
        liboslar = {l.id: l for l in Libos.objects.filter(id__in=[t['libos'] for t in top]).prefetch_related('rasmlar')}
        top_liboslar = [{'id': t['libos'], 'artikul': liboslar[t['libos']].artikul, 'nomi': liboslar[t['libos']].nomi,
                         'ijara_narxi': liboslar[t['libos']].ijara_narxi, 'ijara_soni': t['n'], 'tushum': t['s'] or 0,
                         'rasm': _libos_rasmi(request, liboslar[t['libos']])} for t in top if t['libos'] in liboslar]

        # Yaqin bronlar: olib ketish bugundan boshlab, eng yaqini birinchi
        yaqin = (Zakaz.objects.filter(salon=salon, holat__in=YAQIN_HOLATLAR, olib_ketish__gte=bugun, **zf)
                 .select_related('mijoz').prefetch_related('pozitsiyalar__libos__rasmlar')
                 .annotate(tolangan_s=TOLANGAN).order_by('olib_ketish', 'raqam'))  # mijozga qaytarilgani ayirilgan
        jami_yaqin = yaqin.count()
        bronlar = []
        for z in yaqin[:6]:
            poz = next(iter(z.pozitsiyalar.all()), None)
            bronlar.append({'id': z.id, 'raqam': z.raqam, 'holat': z.holat, 'mijoz': z.mijoz.fio or z.mijoz.telefon,
                            'olib_ketish': z.olib_ketish, 'qaytarish': z.qaytarish, 'jami': z.jami,
                            'qoldiq': max(0, z.jami - (z.tolangan_s or 0)),
                            'libos': poz.libos.nomi if poz else None, 'rasm': _libos_rasmi(request, poz.libos) if poz else None})

        # Filiallar (faqat salon filiallarga bo'lingan bo'lsa va butun salon ko'rinishida)
        filiallar = []
        if not filial:
            from apps.tenants.models import Filial
            oldin_filiallarda = 0
            for f in Filial.objects.filter(salon=salon, faol=True).order_by('nomi'):
                h, o = reports.foyda(salon, boshi, bugun, f.id), reports.foyda(salon, oldin_boshi, oldin_oxiri, f.id)
                # kirgan pul — KPI bilan bir xil ta'rif (jarima ham kiradi)
                hk, ok = h['tushum'] + h['jarimalar'], o['tushum'] + o['jarimalar']
                oldin_filiallarda += ok
                filiallar.append({'id': f.id, 'nomi': f.nomi, 'zakazlar': h['zakazlar_soni'], 'tushum': hk,
                                  'ozgarish_foiz': _foiz(hk, ok)})
            # «Filialsiz» — hech bir filialga tushmagan pul: filiali yo'q zakazlar to'lovlari va filialsiz smenadagi zakazsiz
            # to'lovlar (`reports.tolov_filiali` bo'linishi), o'chirilgan filiallarniki ham shu yerda. Shusiz karta jami
            # KPI'dagi «Jami tushum» dan kam chiqardi (sinov saloni, 2026-12-02: filiallarda 0, KPI 59,1 mln)
            if filiallar:
                qk = hozir_kirdi - sum(x['tushum'] for x in filiallar)
                qz = hozir_f['zakazlar_soni'] - sum(x['zakazlar'] for x in filiallar)
                if qk or qz:
                    filiallar.append({'id': None, 'nomi': 'Filialsiz', 'zakazlar': qz, 'tushum': qk,
                                      'ozgarish_foiz': _foiz(qk, oldin_kirdi - oldin_filiallarda)})

        mijoz_q = (Mijoz.objects.filter(salon=salon, **({'zakazlar__filial_id': filial} if filial else {}))
                   .values('telefon').distinct())  # odam — telefon bo'yicha
        yangi_m, oldin_m = (_yangi_mijozlar(salon, boshi, bugun, filial),
                            _yangi_mijozlar(salon, oldin_boshi, oldin_oxiri, filial))
        # Zakazlar bosqichi (hozirgi holat): bron qilingan → mijozda → kechikkan; qaytgani — davrda qaytarilganlar
        zq = Zakaz.objects.filter(salon=salon, **zf)
        bosqich = {
            'bron': zq.filter(holat__in=YAQIN_HOLATLAR).count(),
            'mijozda': zq.filter(holat=Zakaz.Holat.BERILDI, qaytarish__gte=bugun).count(),
            'kechikkan': zq.filter(holat=Zakaz.Holat.BERILDI, qaytarish__lt=bugun).count(),
            # haqiqatda qaytarilgan kuni (qaytarish akti) — reja sanasi emas: kech yoki erta qaytgani ham o'z davrida
            'qaytdi': zq.filter(qaytarish_akti__sana__range=(boshi, bugun)).count(),
        }
        faol_m, qaytgan_m = _faol_mijozlar(salon, boshi, bugun, zf)
        faol_old, _ = _faol_mijozlar(salon, oldin_boshi, oldin_oxiri, zf)
        return Response({
            'kun': kun, 'dan': boshi, 'gacha': bugun, 'oldingi': {'dan': oldin_boshi, 'gacha': oldin_oxiri},
            # oylik reja butun salonga qo'yiladi — filial ko'rinishida chiqmaydi
            'reja': None if filial else reports.reja_holati(salon, bugun),
            'tushum': {'kunlar': [{'sana': boshi + timedelta(days=i), 'summa': s, 'oldingi': oldin_kunlar[i]}
                                  for i, s in enumerate(hozir_kunlar)],
                       'jami': hozir_kirdi, 'oldingi_jami': oldin_kirdi,
                       'ozgarish_foiz': _foiz(hozir_kirdi, oldin_kirdi)},
            'zakazlar': {'soni': hozir_f['zakazlar_soni'], 'oldingi': oldin_f['zakazlar_soni'],
                         'kunlar': _kunlik_zakazlar(salon, boshi, bugun, filial),
                         'oldingi_kunlar': _kunlik_zakazlar(salon, oldin_boshi, oldin_oxiri, filial),
                         'ozgarish_foiz': _foiz(hozir_f['zakazlar_soni'], oldin_f['zakazlar_soni'])},
            'mijozlar': {'jami': mijoz_q.count(), 'yangi': yangi_m, 'oldingi_yangi': oldin_m,
                         'kunlar': _kunlik_mijozlar(salon, boshi, bugun, filial),
                         'faol': faol_m, 'faol_oldingi': faol_old, 'faol_foiz': _foiz(faol_m, faol_old), 'qaytgan': qaytgan_m,
                         'faol_yangi': faol_m - qaytgan_m,  # faol mijozlardan shu davrda birinchi marta ijaraga olganlar
                         # kartadagi kichik grafik uchun: har kuni qo'shilgan faol mijozlar (yig'indisi — `faol`)
                         'faol_kunlar': _kunlik_faol(salon, boshi, bugun, zf),
                         'faol_oldingi_kunlar': _kunlik_faol(salon, oldin_boshi, oldin_oxiri, zf),
                         'ozgarish_foiz': _foiz(yangi_m, oldin_m)},
            'liboslar': {'jami': bosh + mijozda + tozalashda + tamirda, 'bosh': bosh, 'mijozda': mijozda,
                         'tozalashda': tozalashda, 'tamirda': tamirda},
            'top_liboslar': top_liboslar,
            'yaqin_bronlar': {'jami': jami_yaqin, 'royxat': bronlar},
            'filiallar': filiallar,
            # «Daromadlilik»: sof foyda kirgan pulning necha foizi. Maxraj — KPI'dagi kirgan pul (jarima bilan): sof foyda
            # jarimani o'z ichiga oladi, `reports.foyda['rentabellik']` esa jarimasiz tushumga bo'ladi — 100% dan oshib ketardi
            'foyda': {'sof': hozir_f['sof_foyda'], 'oldingi': oldin_f['sof_foyda'],
                      # kartadagi kichik grafik uchun: har kungi sof foyda (yig'indisi — `sof`)
                      'kunlar': _kunlik_foyda(salon, boshi, bugun, filial, hozir_kunlar),
                      'oldingi_kunlar': _kunlik_foyda(salon, oldin_boshi, oldin_oxiri, filial, oldin_kunlar),
                      'rentabellik': round(hozir_f['sof_foyda'] * 100 / hozir_kirdi, 1) if hozir_kirdi > 0 else None,
                      'oldingi_rentabellik': round(oldin_f['sof_foyda'] * 100 / oldin_kirdi, 1) if oldin_kirdi > 0 else None},
            'tuzilma': _tuzilma(salon, boshi, bugun, filial),
            'bosqich': bosqich,
            'osish': _osish(salon, bugun, filial),
            'oylar': _oylar(salon, bugun, filial),
        })
