"""Xaridlar (egasi, 2026-12-11): liboslar to'plami bitta narxga sotib olinadi — masalan, bir salonning hamma liboslari.

Qaysi libos qanchaligi noma'lum: jami summa liboslarga ijara narxiga qarab bo'linadi (`narxga_bolish`) va tannarx sifatida
yoziladi — mavjud «Qaysi libos o'zini oqladi» hisobotlari shu bilan ishlaydi. Xarid ma'lumoti `LibosToplami` da (nomi, izoh,
sana, jami summa, to'langani). Xarid yopiq: keyin keltirilgan liboslar yangi xarid yoki bittalab qo'shiladi.

«Xarid o'zini oqladimi»: liboslarning butun vaqtdagi ijara tushumi (to'langan, bekor qilinmagan zakazlardagi libos ijara narxi —
«Qaysi libos o'zini oqladi» bilan bir xil) + sotilgan liboslar puli, xarid summasiga nisbatan.
"""
from django.db import transaction
from django.db.models import Count, Sum
from django.utils import timezone

from apps.tenants.models import jurnalga_yoz

from .models import Libos, LibosToplami
from .services import OMMAVIY_MAKS, KatalogXatosi, _rahbar, _xarid_tolovi, bolib_chiq


def _ruxsat(rahbar):
    if not _rahbar(rahbar):
        raise KatalogXatosi("Xaridni faqat rahbar kiritadi.")


def _sana_tekshir(salon, sana, yetkazib_beruvchi):
    """Xarid sanasi kelajakda bo'lmaydi; yetkazib beruvchisiz xarid puli shu sananing oyiga yoziladi (`libos_xaridi`), shuning
    uchun u oy yopilgan bo'lmasin (332). Yetkazib beruvchilisida pul to'lov sanasida — yopilgan oyga ta'sir qilmaydi."""
    from apps.finance.services import juda_eski_sana, oy_yopilgan
    if sana > timezone.localdate():
        raise KatalogXatosi("Xarid sanasi kelajakda bo'lishi mumkin emas.")
    if juda_eski_sana(sana):  # (736) xarid puli hech bir hisobotda ko'rinmaydigan oyga tushardi
        raise KatalogXatosi("Xarid sanasi bir yildan eski bo'lishi mumkin emas.")
    if yetkazib_beruvchi is None and oy_yopilgan(salon, sana.year, sana.month):
        raise KatalogXatosi("Bu oy yopilgan: boshqa sana tanlang.")


@transaction.atomic
def xarid_qilish(*, salon, rahbar, idlar, nomi, jami_summa, sana=None, izoh='', yetkazib_beruvchi=None, tolandi=None,
                 bolish='narx'):
    """Katalogdagi belgilangan liboslarni bitta xarid qilib yozish: jami summa bo'linib tannarx bo'ladi, yetkazib beruvchi
    biriktiriladi, to'lovi yoziladi. Boshqa (nomli) xaridga kirgan libos olinmaydi — eski xaridga tegilmaydi."""
    _ruxsat(rahbar)
    nomi = (nomi or '').strip()
    if not nomi:
        raise KatalogXatosi('Xarid nomini yozing (masalan, «Nodira salonining liboslari»).')
    if not idlar:
        raise KatalogXatosi('Libos tanlanmagan.')
    if len(set(idlar)) > OMMAVIY_MAKS:
        raise KatalogXatosi(f"Bir xaridda ko'pi bilan {OMMAVIY_MAKS} ta libos.")
    if jami_summa is None or jami_summa < 0:
        raise KatalogXatosi('Xarid summasini kiriting.')
    if yetkazib_beruvchi is not None and yetkazib_beruvchi.salon_id != salon.id:
        raise KatalogXatosi('Yetkazib beruvchi topilmadi.')
    if sana is not None:
        _sana_tekshir(salon, sana, yetkazib_beruvchi)
    qs = list(Libos.objects.select_for_update(of=('self',)).filter(salon=salon, id__in=set(idlar)).select_related('toplam')
              .order_by('artikul'))
    if len(qs) != len(set(idlar)):
        raise KatalogXatosi("Ba'zi liboslar topilmadi. Sahifani yangilang.")
    # Xarid summasi yozilgan to'plamdagi libos (nomli xarid yoki jami tannarx bilan qo'shilgan to'plam) olinmaydi:
    # olinsa eski to'plam summasi qoladi-yu, libosi kamayadi — «o'zini oqladimi» noto'g'ri chiqardi
    band = [l for l in qs if l.toplam_id and l.toplam.jami_summa is not None]
    if band:
        l = band[0]
        raise KatalogXatosi(f"{l.artikul} «{l.toplam.korinadigan_nom()}» xaridiga kirgan — eski xarid o'zgartirilmaydi. "
                            "Uni belgidan olib tashlang.")
    # Boshqa yetkazib beruvchidan tannarxi bilan yozilgan libos: tannarxi uning qarzida — almashtirilsa, o'sha qarz
    # jimgina o'zgarib ketardi
    yid = yetkazib_beruvchi.id if yetkazib_beruvchi is not None else None
    begona = [l for l in qs if l.yetkazib_beruvchi_id and l.tannarx is not None and l.yetkazib_beruvchi_id != yid]
    if begona:
        l = begona[0]
        raise KatalogXatosi(f"{l.artikul} boshqa yetkazib beruvchidan olingan, tannarxi uning qarziga yozilgan — "
                            "bu xaridga kiritilmaydi. Uni belgidan olib tashlang.")
    toplam = LibosToplami.objects.create(
        salon=salon, qoshgan=rahbar, yetkazib_beruvchi=yetkazib_beruvchi, nomi=nomi[:120], izoh=(izoh or '').strip()[:500],
        sana=sana or timezone.localdate(), jami_summa=jami_summa, soni=len(qs), birinchi=qs[0].artikul, oxirgi=qs[-1].artikul,
        kategoriya=qs[0].kategoriya if len({l.kategoriya_id for l in qs}) == 1 else None)
    ulushlar = bolib_chiq(jami_summa, [l.ijara_narxi for l in qs], bolish)
    for l, tn in zip(qs, ulushlar):
        l.tannarx, l.toplam = tn, toplam
        if yetkazib_beruvchi is not None:
            l.yetkazib_beruvchi = yetkazib_beruvchi
    Libos.objects.bulk_update(qs, ['tannarx', 'toplam', 'yetkazib_beruvchi'])
    tolangan = 0
    if yetkazib_beruvchi is not None:
        tolangan = _xarid_tolovi(salon=salon, rahbar=rahbar, yb=yetkazib_beruvchi, xarid=jami_summa, tolandi=tolandi,
                                 izoh=f"«{nomi}» xaridi ({len(qs)} ta libos)")
        toplam.tolandi = tolangan
        toplam.save(update_fields=['tolandi'])
    jurnalga_yoz(salon, rahbar, 'xarid_yozildi', f'«{nomi}»'[:100], '',
                 (f'{len(qs)} ta libos, {jami_summa} so\'m'
                  + (f', {yetkazib_beruvchi.nomi}, to\'landi {tolangan}' if yetkazib_beruvchi else ''))[:300])
    return toplam


@transaction.atomic
def xaridni_ozgartirish(*, salon, rahbar, toplam, nomi=None, izoh=None, sana=None):
    """Xarid nomi, izohi va sanasi o'zgaradi. Summa va liboslar o'zgarmaydi (xarid yopiq)."""
    _ruxsat(rahbar)
    eski = toplam.korinadigan_nom()
    if nomi is not None:
        if not nomi.strip():
            raise KatalogXatosi("Xarid nomi bo'sh bo'lmasin.")
        toplam.nomi = nomi.strip()[:120]
    if izoh is not None:
        toplam.izoh = izoh.strip()[:500]
    if sana is not None and sana != toplam.sana:
        _sana_tekshir(salon, sana, toplam.yetkazib_beruvchi)
        if toplam.sana is not None and toplam.jami_summa is not None:  # eski oydan ham olib chiqilmaydi
            _sana_tekshir(salon, min(toplam.sana, timezone.localdate()), toplam.yetkazib_beruvchi)
        toplam.sana = sana
    toplam.save(update_fields=['nomi', 'izoh', 'sana'])
    if toplam.korinadigan_nom() != eski:
        jurnalga_yoz(salon, rahbar, 'xarid_nomi', f'xarid #{toplam.id}', eski, toplam.korinadigan_nom())
    return toplam


@transaction.atomic
def ulushni_qayta_bolish(*, salon, rahbar, toplam):
    """Xarid summasini liboslarning hozirgi ijara narxiga qarab qayta bo'lish (masalan, narxsiz qo'shilganlar keyin
    narx olganda). Bo'linadigani — liboslarning hozirgi tannarxi yig'indisi: keyin tuzatilgan yoki rad etilgani hisobda (338).
    Jami tannarx o'zgarmaydi — yetkazib beruvchi qarzi ham o'zgarmaydi."""
    _ruxsat(rahbar)
    if toplam.jami_summa is None:
        raise KatalogXatosi("Bu to'plamda xarid summasi yo'q — har libos tannarxi alohida kiritilgan.")
    qs = list(Libos.objects.select_for_update().filter(salon=salon, toplam=toplam).order_by('artikul'))
    if not qs:
        raise KatalogXatosi('Xaridda libos qolmagan.')
    for l, tn in zip(qs, bolib_chiq(sum(l.tannarx or 0 for l in qs), [l.ijara_narxi for l in qs], 'narx')):
        l.tannarx = tn
    Libos.objects.bulk_update(qs, ['tannarx'])
    jurnalga_yoz(salon, rahbar, 'xarid_qayta_bolindi', f'«{toplam.korinadigan_nom()}»'[:100], '', f'{len(qs)} ta libos')
    return len(qs)


def _tushumlar(salon, libos_idlari):
    """{libos_id: (ijara tushumi, necha marta berilgan)} — butun vaqt, to'langan va bekor qilinmagan zakazlar."""
    from apps.orders.models import Zakaz, ZakazPozitsiya
    natija = {}
    for lid, s, n in (ZakazPozitsiya.objects.filter(salon=salon, libos_id__in=libos_idlari, zakaz__tolangan_sana__isnull=False)
                      .exclude(zakaz__holat=Zakaz.Holat.BEKOR).values_list('libos_id').annotate(s=Sum('narx'), n=Count('id'))):
        natija[lid] = (s or 0, n)
    return natija


def _boshlandi(toplam, liboslar):
    """Xarid liboslari salonda ishlay boshlagan sana: xarid sanasi, lekin liboslar undan oldin katalogda bo'lsa (eski liboslar
    keyin «xarid» qilib yozilgan) — eng birinchisi kelgan sana. Tushum butun vaqt bo'yicha, shuning uchun sana ham shundan:
    avval 11-dekabr sanasi yonida sentabrdan beri topilgan ijara turib, «962% qoplandi» chiqardi (2026-12-12)."""
    sana = toplam.sana or timezone.localtime(toplam.yaratilgan).date()
    return min([sana, *(timezone.localtime(l.yaratilgan).date() for l in liboslar)])


def _oylik_surat(boshlandi, qaytdi, xarid):
    """Shu sur'atda xarid yana necha oyda qoplanadi (o'tgan oylardagi o'rtacha tushum bo'yicha); hisoblab bo'lmasa — None."""
    oylar = max((timezone.localdate() - boshlandi).days / 30.4, 1)
    if not qaytdi or qaytdi >= xarid:
        return None
    return round((xarid - qaytdi) / (qaytdi / oylar), 1)


def xaridlar_holati(salon, toplam_id=None):
    """Har xarid: summa, qaytgan pul (ijara + sotuv), foiz, berilmagan liboslar. `toplam_id` — bittasi, liboslari bilan."""
    toplamlar = LibosToplami.objects.filter(salon=salon).select_related('yetkazib_beruvchi')
    if toplam_id is not None:
        toplamlar = toplamlar.filter(id=toplam_id)
    liboslar = list(Libos.objects.filter(salon=salon, toplam__in=toplamlar).select_related('kategoriya').order_by('artikul'))
    tushum = _tushumlar(salon, [l.id for l in liboslar])
    guruh = {}
    for l in liboslar:
        guruh.setdefault(l.toplam_id, []).append(l)
    natija = []
    for tp in toplamlar:
        ls = guruh.get(tp.id, [])
        if not ls:
            continue
        # Yozilgan `jami_summa` emas: tannarx keyin tuzatilsa, qarz va oylik xarid o'zgaradi-yu, xarid eskicha qolardi (338)
        xarid = sum(l.tannarx or 0 for l in ls)
        ijara = sum(tushum.get(l.id, (0, 0))[0] for l in ls)
        sotuv = sum(l.sotilgan_narx or 0 for l in ls if l.holat == Libos.Holat.SOTILDI)
        qaytdi = ijara + sotuv
        boshlandi = _boshlandi(tp, ls)
        q = {
            'id': tp.id, 'nomi': tp.korinadigan_nom(), 'nomli': bool(tp.nomi), 'izoh': tp.izoh,
            'sana': boshlandi, 'xarid_sanasi': tp.sana or timezone.localtime(tp.yaratilgan).date(),
            'yetkazib_beruvchi': tp.yetkazib_beruvchi.nomi if tp.yetkazib_beruvchi else None,
            'soni': len(ls), 'xarid': xarid, 'jami_summa': xarid if tp.jami_summa is not None else None, 'tolandi': tp.tolandi,
            'ijara': ijara, 'sotuv': sotuv, 'qaytdi': qaytdi,
            'foiz': round(qaytdi / xarid * 100, 1) if xarid else None,
            'qoldi': max(xarid - qaytdi, 0), 'oy_qoldi': _oylik_surat(boshlandi, qaytdi, xarid),
            'berilmagan': sum(1 for l in ls if not tushum.get(l.id)),
            'kutmoqda': sum(1 for l in ls if l.holat == Libos.Holat.TASDIQ_KUTILMOQDA),
            'sotilgan': sum(1 for l in ls if l.holat == Libos.Holat.SOTILDI),
        }
        if toplam_id is not None:
            q['liboslar'] = [{
                'id': l.id, 'artikul': l.artikul, 'nomi': l.nomi, 'kategoriya': l.kategoriya.nomi, 'holat': l.holat,
                'ijara_narxi': l.ijara_narxi, 'tannarx': l.tannarx, 'sotilgan_narx': l.sotilgan_narx,
                'tushum': tushum.get(l.id, (0, 0))[0], 'berilgan': tushum.get(l.id, (0, 0))[1],
                'foiz': round(((tushum.get(l.id, (0, 0))[0]) + (l.sotilgan_narx or 0 if l.holat == Libos.Holat.SOTILDI else 0))
                              / l.tannarx * 100, 1) if l.tannarx else None,
            } for l in ls]
        natija.append(q)
    return natija
