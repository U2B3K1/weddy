"""Libos sanog'i: rahbar yoki sotuvchi javondagi liboslar va aksessuar donalarini birma-bir belgilaydi
(artikul / yorliq — skaner yoki qo'lda, yoki ro'yxatdan).

Yakunda tizim kutgan joy bilan solishtiriladi:
- «yo'q» — tizim bo'yicha salonda bo'lishi kerak edi, lekin topilmadi (zakazsiz ijaraga berilgan yoki yo'qolgan);
- «ortiqcha» — tizim bo'yicha mijozda, lekin javonda turibdi (qaytarilgani tizimga kiritilmagan).
Ta'mirdagi va tozalashdagi narsalar faqat ma'lumot uchun: topilmasa ham xato emas.
"""
from django.db import IntegrityError, transaction
from django.utils import timezone

from .models import Aksessuar, AksessuarDona, Libos, Sanoq, SanoqQatori
from .services import KatalogXatosi

FAOL = (Libos.Holat.TASDIQ_KUTILMOQDA, Libos.Holat.BOSH, Libos.Holat.TOZALASHDA, Libos.Holat.TAMIRDA)
FAOL_DONA = (AksessuarDona.Holat.BOSH, AksessuarDona.Holat.TAMIRDA)  # yo'qolgan va arxivdagilar sanalmaydi


def _joylar(salon, liboslar, donalar=()):
    """Har libos va dona tizim bo'yicha hozir qayerda: mijozda (berilgan zakazda), ta'mirda, tozalashda yoki salonda.
    Kalit: ('l', id) yoki ('d', id)."""
    from apps.orders.models import Zakaz, ZakazAksessuar, ZakazPozitsiya  # orders katalogga bog'liq, shu sabab ichkarida import

    J = SanoqQatori.Joy
    mijozda = set(ZakazPozitsiya.objects.filter(salon=salon, zakaz__holat=Zakaz.Holat.BERILDI,
                                                libos__in=[l.id for l in liboslar]).values_list('libos_id', flat=True))
    joy = {('l', l.id): (J.MIJOZDA if l.id in mijozda else J.TAMIRDA if l.holat == Libos.Holat.TAMIRDA
                         else J.TOZALASHDA if l.holat == Libos.Holat.TOZALASHDA else J.SALONDA) for l in liboslar}
    mijozda = set(ZakazAksessuar.objects.filter(salon=salon, zakaz__holat=Zakaz.Holat.BERILDI,
                                                dona__in=[d.id for d in donalar]).values_list('dona_id', flat=True))
    joy.update({('d', d.id): (J.MIJOZDA if d.id in mijozda else J.TAMIRDA if d.holat == AksessuarDona.Holat.TAMIRDA
                              else J.SALONDA) for d in donalar})
    return joy


def _kalit(q):
    return ('l', q.libos_id) if q.libos_id else ('d', q.dona_id)


def _filial_sharti(salon, filial_id):
    """Filial sanog'iga kiradigan narsa: shu filialniki. (710) Bitta faol filialli salonda filialsiz narsa ham — u shu joyniki
    (`filial_sharti` bilan bir xil: katalogda ko'rinadi, demak sanaladi); ikki va undan ko'p filialda filialsiz — hech kimniki."""
    from django.db.models import Q

    from apps.tenants.filial_biriktirish import bir_nechta_filial
    if bir_nechta_filial(salon):
        return Q(filial_id=filial_id)
    return Q(filial_id=filial_id) | Q(filial__isnull=True)


def _sanoqdan_chiqdi(q, filial_id, filialsiz_ham=False):
    """Sanoq boshlangandan keyin sotilgan, arxivlangan, yo'qolgan deb yozilgan yoki boshqa filialga o'tgan narsa.
    `filialsiz_ham` — bitta filialli salon: filialsiz narsa filialdan ketgan emas (`_filial_sharti`)."""
    n = q.libos or q.dona
    if n.holat not in (FAOL if q.libos_id else FAOL_DONA):
        return True
    return bool(filial_id and n.filial_id != filial_id and not (filialsiz_ham and n.filial_id is None))


def ochiq_sanoq(salon, filial_id=False):
    """Ochiq sanoq. `filial_id` berilmasa — istalgan (rahbar); berilsa — aynan shu filialniki (None — butun salon sanog'i).
    Har filialda o'z sanog'i bir vaqtda ochiq bo'la oladi (egasi, 2026-12-21)."""
    qs = Sanoq.objects.filter(salon=salon, yakunlangan__isnull=True)
    if filial_id is not False:
        qs = qs.filter(filial_id=filial_id)
    return qs.select_related('filial', 'boshlagan').order_by('id').first()


@transaction.atomic
def sanoq_boshlash(*, salon, xodim, filial=None):
    """Ro'yxat shu paytdagi faol liboslar va aksessuar donalaridan tuziladi (filial berilsa — faqat shu filialdagilar).
    Filial sanoqlari bir vaqtda ochiq bo'la oladi; butun salon sanog'i esa boshqa hech qaysi sanoq bilan birga emas
    (bir libos ikki ochiq ro'yxatda bo'lmasin)."""
    from apps.tenants.models import Salon
    Salon.objects.select_for_update(no_key=True).filter(id=salon.id).first()  # ikki qurilma bir vaqtda boshlasa — navbat bilan
    ochiqlar = Sanoq.objects.filter(salon=salon, yakunlangan__isnull=True)
    if filial is None and ochiqlar.exclude(filial=None).exists():
        raise KatalogXatosi("Filial sanog'i ochiq: butun salon sanog'ini u yakunlangandan keyin boshlang.")
    if filial is not None and ochiqlar.filter(filial=None).exists():
        raise KatalogXatosi("Butun salon sanog'i ochiq: avval uni yakunlang.")
    try:
        with transaction.atomic():
            sanoq = Sanoq.objects.create(salon=salon, boshlagan=xodim, filial=filial)
    except IntegrityError:
        raise KatalogXatosi('Sanoq allaqachon boshlangan: uni davom ettiring yoki yakunlang.')
    lq = Libos.objects.filter(salon=salon, holat__in=FAOL)
    dq = AksessuarDona.objects.filter(salon=salon, holat__in=FAOL_DONA, aksessuar__holat__in=[
        Aksessuar.Holat.FAOL, Aksessuar.Holat.TASDIQ_KUTILMOQDA])
    if filial:
        shart = _filial_sharti(salon, filial.id)
        lq, dq = lq.filter(shart), dq.filter(shart)
    liboslar, donalar = list(lq.order_by('artikul')), list(dq.order_by('yorliq'))
    if not liboslar and not donalar:
        raise KatalogXatosi("Sanaladigan libos yoki aksessuar yo'q.")
    joylar = _joylar(salon, liboslar, donalar)
    SanoqQatori.objects.bulk_create(
        [SanoqQatori(salon=salon, sanoq=sanoq, libos=l, joy=joylar[('l', l.id)]) for l in liboslar]
        + [SanoqQatori(salon=salon, sanoq=sanoq, dona=d, joy=joylar[('d', d.id)]) for d in donalar])
    return sanoq


@transaction.atomic
def belgilash(*, salon, xodim, sanoq, topildi=True, libos=None, dona=None, artikul=''):
    """Libos yoki dona «topildi» (xato bosilgan bo'lsa — qaytadan «topilmadi») deb belgilanadi.
    Artikul yoki yorliq (FT-01) katta-kichik harfga qaramaydi."""
    sanoq = Sanoq.objects.select_for_update().get(id=sanoq.id, salon=salon)
    if sanoq.yakunlangan:
        raise KatalogXatosi('Sanoq yakunlangan.')
    artikul = artikul.strip()
    qs = sanoq.qatorlar.select_related('libos', 'dona__aksessuar')
    if libos:
        qator = qs.filter(libos=libos).first()
    elif dona:
        qator = qs.filter(dona=dona).first()
    else:
        qator = (qs.filter(libos__artikul__iexact=artikul).first() or qs.filter(dona__yorliq__iexact=artikul).first())
    if not qator:
        if artikul and (Libos.objects.filter(salon=salon, artikul__iexact=artikul).exists()
                        or AksessuarDona.objects.filter(salon=salon, yorliq__iexact=artikul).exists()):
            raise KatalogXatosi(f"{artikul} bu sanoq ro'yxatida yo'q (boshqa filialda, sotilgan, yo'qolgan yoki arxivda).")
        raise KatalogXatosi(f'«{artikul}» artikul yoki yorliq topilmadi.' if artikul else 'Topilmadi.')
    qator.topildi, qator.xodim, qator.vaqt = topildi, xodim, timezone.now()
    # joy belgilangan paytdagi holat bo'yicha: sanoq boshlangandan keyin qaytarilgan libos «mijozda» bo'lib qolmasin
    qator.joy = _joylar(salon, [qator.libos] if qator.libos_id else [], [qator.dona] if qator.dona_id else [])[_kalit(qator)]
    qator.save(update_fields=['topildi', 'xodim', 'vaqt', 'joy'])
    return qator


@transaction.atomic
def sanoq_yakunlash(*, salon, xodim, sanoq, izoh=''):
    """Joylar yakun paytidagi holat bo'yicha yangilanadi (sanoq paytida libos berilgan yoki qaytgan bo'lishi mumkin).
    Natija rahbarga Telegramda yuboriladi."""
    sanoq = Sanoq.objects.select_for_update().get(id=sanoq.id, salon=salon)
    if sanoq.yakunlangan:
        raise KatalogXatosi('Sanoq allaqachon yakunlangan.')
    J = SanoqQatori.Joy
    qatorlar = list(sanoq.qatorlar.select_related('libos', 'dona__aksessuar'))
    # Belgilanmagan, lekin sanoq orasida sotilgan / filialdan ketgan narsa «yo'q» emas — ro'yxatdan chiqadi (329)
    from apps.tenants.filial_biriktirish import bir_nechta_filial
    filialsiz_ham = not bir_nechta_filial(salon)
    ketgan = {q.id for q in qatorlar if not q.topildi and _sanoqdan_chiqdi(q, sanoq.filial_id, filialsiz_ham)}
    if ketgan:
        sanoq.qatorlar.filter(id__in=ketgan).delete()
        qatorlar = [q for q in qatorlar if q.id not in ketgan]
    joylar = _joylar(salon, [q.libos for q in qatorlar if q.libos_id], [q.dona for q in qatorlar if q.dona_id])
    for q in qatorlar:
        # Salonda (yoki qaytib, tozalashda) topilib, keyin mijozga berilgan narsa o'z joyida qoladi: topilgan paytda u javonda edi
        yangi = joylar[_kalit(q)]
        if q.joy != yangi and not (q.topildi and (q.joy == J.SALONDA or yangi == J.MIJOZDA)):
            q.joy = yangi
            q.save(update_fields=['joy'])
    salonda = [q for q in qatorlar if q.joy == J.SALONDA]
    yoq = [q for q in salonda if not q.topildi]
    ortiqcha = [q for q in qatorlar if q.joy == J.MIJOZDA and q.topildi]
    sanoq.kutilgan, sanoq.topilgan = len(salonda), len(salonda) - len(yoq)
    sanoq.yoq, sanoq.ortiqcha = len(yoq), len(ortiqcha)
    sanoq.yakunlagan, sanoq.yakunlangan, sanoq.izoh = xodim, timezone.now(), izoh.strip()
    sanoq.save()

    from apps.notify.services import rahbarlarga
    # har qator bitta f-satr — ruscha rahbarga navbatda qatorma-qator o'giriladi (notify/til.py)
    qatorlar = [f"Libos sanog'i{' · ' + sanoq.filial.nomi if sanoq.filial_id else ''}, sanadi: {xodim.ism}.",
                f"Salonda bo'lishi kerak: {sanoq.kutilgan}, joyida: {sanoq.topilgan}."]
    if yoq:
        nomlar = ', '.join(f'{q.belgi} {q.nomi}' for q in yoq[:20])
        qatorlar.append(f"❗ Yo'q ({len(yoq)}): {nomlar} va yana {len(yoq) - 20} ta" if len(yoq) > 20
                        else f"❗ Yo'q ({len(yoq)}): {nomlar}")
    if ortiqcha:
        belgilar = ', '.join(q.belgi for q in ortiqcha[:20])
        qatorlar.append(f"Mijozda bo'lishi kerak edi, lekin javonda ({len(ortiqcha)}): {belgilar}"
                        " — qaytarilgani tizimga kiritilmagan.")
    if not yoq and not ortiqcha:
        qatorlar.append('Hammasi joyida.')
    if sanoq.izoh:
        qatorlar.append(f'Izoh: {sanoq.izoh}')
    rahbarlarga(salon, 'libos_sanogi', '\n'.join(qatorlar))
    return sanoq


@transaction.atomic
def sanoq_bekor(*, salon, xodim, sanoq):
    """Ochiq sanoqni bekor qilish (tasodifan boshlangan yoki chala qolgan): qatorlari bilan o'chadi, tarixda qolmaydi va
    rahbarga Telegram xabari ketmaydi — aks holda yakunlanganda «34 ta yo'q» degan yolg'on signal borardi.
    Amal jurnalga yoziladi (kim, nechtasi belgilangan edi)."""
    from apps.tenants.models import jurnalga_yoz
    sanoq = Sanoq.objects.select_for_update().get(id=sanoq.id, salon=salon)
    if sanoq.yakunlangan:
        raise KatalogXatosi("Sanoq yakunlangan — uni bekor qilib bo'lmaydi.")
    jami = sanoq.qatorlar.count()
    belgilangan = sanoq.qatorlar.filter(topildi=True).count()
    jurnalga_yoz(salon, xodim, 'sanoq_bekor_qilindi', f'sanoq {timezone.localtime(sanoq.boshlangan):%d.%m.%Y %H:%M}',
                 f'boshladi: {sanoq.boshlagan.ism}', f'{belgilangan} / {jami} belgilangan edi')
    sanoq.delete()


def qator_json(q, request=None):
    """Kanvas sanog'i: `vaqt` — qachon belgilangani (Oxirgi belgilanganlar), `rasm` — libos eskizi (request berilsa)."""
    vaqt = timezone.localtime(q.vaqt) if q.vaqt else None
    if q.libos_id:
        rasm = None
        if request is not None:
            r = next(iter(q.libos.rasmlar.all()), None)
            rasm = request.build_absolute_uri(r.kichik.url) if r else None
        return {'tur': 'libos', 'libos': q.libos_id, 'dona': None, 'artikul': q.libos.artikul, 'nomi': q.libos.nomi,
                'kategoriya': q.libos.kategoriya.nomi, 'olcham': q.libos.olcham, 'joy': q.joy,
                'topildi': q.topildi, 'xodim': q.xodim.ism if q.xodim_id else None, 'vaqt': vaqt, 'rasm': rasm}
    return {'tur': 'aksessuar', 'libos': None, 'dona': q.dona_id, 'artikul': q.dona.yorliq, 'nomi': q.dona.aksessuar.nomi,
            'kategoriya': q.dona.aksessuar.kategoriya.nomi, 'olcham': '', 'joy': q.joy,
            'topildi': q.topildi, 'xodim': q.xodim.ism if q.xodim_id else None, 'vaqt': vaqt, 'rasm': None}


def sanoq_json(sanoq, qatorlar=False, request=None):
    # Vaqt mahalliy vaqtda: UTC da 07.11 02:10 dagi sanoq «06.11» bo'lib ko'rinardi (frontend sanani kesib oladi)
    d = {'id': sanoq.id, 'filial': sanoq.filial.nomi if sanoq.filial_id else None, 'filial_id': sanoq.filial_id,
         'boshlagan': sanoq.boshlagan.ism, 'boshlangan': timezone.localtime(sanoq.boshlangan),
         'yakunlagan': sanoq.yakunlagan.ism if sanoq.yakunlagan_id else None,
         'yakunlangan': timezone.localtime(sanoq.yakunlangan) if sanoq.yakunlangan else None,
         'izoh': sanoq.izoh, 'kutilgan': sanoq.kutilgan, 'topilgan': sanoq.topilgan, 'yoq': sanoq.yoq,
         'ortiqcha': sanoq.ortiqcha}
    if qatorlar:
        d['qatorlar'] = [qator_json(q, request) for q in sanoq.qatorlar.select_related(
            'libos__kategoriya', 'dona__aksessuar__kategoriya', 'xodim').prefetch_related('libos__rasmlar')]
    return d
