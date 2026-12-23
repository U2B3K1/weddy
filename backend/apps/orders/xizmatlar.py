"""Salonchi xizmatlari (makiyaj va boshqa): xizmat turlari katalogi va zakazdagi xizmat qatorlari (346).

Libosning ijara narxi o'zgarmaydi; xizmat alohida narx bilan jamiga qo'shiladi (ustama, chegirma, promokod unga tegmaydi).
Narxni katalogda faqat rahbar o'zgartiradi; zakazga sotuvchi katalog narxini tanlaydi, boshqa narxni faqat rahbar qo'yadi.
Pul salonchiga hozircha berilmaydi — `tannarx` faqat hisob-kitob uchun yoziladi.
"""
from django.db import transaction

from apps.tenants.models import Xodim

from .changes import OzgartirishXatosi, _log, _narxni_hisobla, _ochiq_zakaz, _ortiqchani_qaytar, _qayta_hisobla
from .models import Salonchi, XizmatTuri, ZakazXizmat

MAKS_NARX = 100_000_000


def _rahbar(xodim):
    return getattr(xodim, 'rol', None) == Xodim.Rol.RAHBAR


def _summa(qiymat, nomi):
    try:
        v = int(qiymat)
    except (TypeError, ValueError):
        raise OzgartirishXatosi(f'{nomi}: butun son kiriting.')
    if v < 0 or v > MAKS_NARX:
        raise OzgartirishXatosi(f"{nomi}: 0 dan {MAKS_NARX:,} gacha bo'lishi kerak.".replace(',', ' '))
    return v


@transaction.atomic
def xizmat_turi_saqlash(*, salon, xodim, id=None, nomi=None, narx=None, tannarx=None, faol=None):
    """Katalog: yangi tur yoki mavjudini o'zgartirish (faqat rahbar). Eski zakazlar narxi o'zgarmaydi."""
    if not _rahbar(xodim):
        raise OzgartirishXatosi("Xizmat narxini faqat rahbar o'zgartiradi.")
    if id:
        t = XizmatTuri.objects.select_for_update().filter(salon=salon, id=id).first()
        if not t:
            raise OzgartirishXatosi('Xizmat turi topilmadi.')
    else:
        t = XizmatTuri(salon=salon)
    if nomi is not None:
        nomi = ' '.join(str(nomi).split())
        if not nomi:
            raise OzgartirishXatosi('Xizmat nomini kiriting.')
        if XizmatTuri.objects.filter(salon=salon, nomi__iexact=nomi).exclude(id=t.id).exists():
            raise OzgartirishXatosi(f"«{nomi}» xizmati allaqachon bor.")
        t.nomi = nomi[:100]
    elif not t.id:
        raise OzgartirishXatosi('Xizmat nomini kiriting.')
    if narx is not None:
        t.narx = _summa(narx, 'Narx')
    if tannarx is not None:
        t.tannarx = _summa(tannarx, 'Tannarx')
    if faol is not None:
        t.faol = bool(faol)
    t.save()
    return t


def _salonchi(salon, salonchi_id):
    if not salonchi_id:
        return None
    s = Salonchi.objects.filter(salon=salon, id=salonchi_id).first()
    if not s:
        raise OzgartirishXatosi('Salonchi topilmadi.')
    return s


def xizmat_qatorini_yoz(*, salon, zakaz, xodim, turi_id=None, nomi='', salonchi_id=None, narx=None, tannarx=None, izoh=''):
    """Zakazga bitta xizmat qatori (jami hisoblanmaydi — chaqiruvchi `_qayta_hisobla` qiladi). Qator qaytadi."""
    turi = None
    if turi_id:
        turi = XizmatTuri.objects.filter(salon=salon, id=turi_id).first()
        if not turi:
            raise OzgartirishXatosi('Xizmat turi topilmadi.')
        if not turi.faol:
            raise OzgartirishXatosi(f"«{turi.nomi}» xizmati hozir o'chirilgan.")
    nomi = ' '.join(str(nomi or (turi.nomi if turi else '')).split())[:100]
    if not nomi:
        raise OzgartirishXatosi('Xizmat nomini kiriting.')
    standart = turi.narx if turi else 0
    if narx is None or narx == '':
        narx = standart
    narx = _summa(narx, 'Xizmat narxi')
    if narx != standart and not _rahbar(xodim):
        raise OzgartirishXatosi(f"Xizmat narxini o'zgartirish faqat rahbarga mumkin (katalogda {standart:,} so'm)."
                                .replace(',', ' '))
    tannarx = turi.tannarx if tannarx in (None, '') and turi else _summa(tannarx or 0, 'Tannarx')
    if tannarx != (turi.tannarx if turi else 0) and not _rahbar(xodim):
        tannarx = turi.tannarx if turi else 0
    return ZakazXizmat.objects.create(
        salon=salon, zakaz=zakaz, turi=turi, nomi=nomi, salonchi=_salonchi(salon, salonchi_id), narx=narx, tannarx=tannarx,
        izoh=(izoh or '')[:200])


@transaction.atomic
def zakazga_xizmat_qoshish(*, salon, xodim, zakaz, **kw):
    zakaz = _ochiq_zakaz(salon, zakaz)
    eski = zakaz.jami
    q = xizmat_qatorini_yoz(salon=salon, zakaz=zakaz, xodim=xodim, **kw)
    _qayta_hisobla(zakaz)
    zakaz.save()
    _log(zakaz, xodim, 'xizmat_qoshildi', f'jami {eski}', f'{q.nomi}: {q.narx} (jami {zakaz.jami})')
    return zakaz


@transaction.atomic
def zakazdagi_xizmatni_ozgartirish(*, salon, xodim, zakaz, qator_id, narx=None, salonchi_id=False, izoh=None, usul=None):
    """Narxni faqat rahbar o'zgartiradi; salonchi va izohni har kim. Narx kamaysa va ortiqcha to'langan bo'lsa — farq qaytariladi."""
    zakaz = _ochiq_zakaz(salon, zakaz)
    q = zakaz.salonchi_xizmatlari.select_for_update().filter(id=qator_id).first()
    if not q:
        raise OzgartirishXatosi("Bu xizmat zakazda yo'q.")
    eski_jami, eski_narx, eski_salonchi = zakaz.jami, q.narx, q.salonchi
    if narx is not None and _summa(narx, 'Xizmat narxi') != q.narx:
        if not _rahbar(xodim):
            raise OzgartirishXatosi("Xizmat narxini faqat rahbar o'zgartiradi.")
        q.narx = _summa(narx, 'Xizmat narxi')
    if salonchi_id is not False:
        q.salonchi = _salonchi(salon, salonchi_id)
    if izoh is not None:
        q.izoh = str(izoh)[:200]
    q.save()
    zakaz.__dict__.pop('_prefetched_objects_cache', None)
    _narxni_hisobla(zakaz)
    qaytdi = _ortiqchani_qaytar(zakaz, xodim, usul)
    _qayta_hisobla(zakaz)
    zakaz.save()
    if q.salonchi_id != (eski_salonchi.id if eski_salonchi else None):
        # haq (tannarx) shu salonchiga yoziladi — qatorni boshqasiga o'tkazish tarixda qolsin (narxdan farqli, har kim qila oladi)
        _log(zakaz, xodim, 'xizmat_salonchi', f"{q.nomi}: {eski_salonchi.ism if eski_salonchi else '—'}",
             q.salonchi.ism if q.salonchi else '—')
    if q.narx != eski_narx:
        _log(zakaz, xodim, 'xizmat_ozgardi', f'{q.nomi}: {eski_narx} (jami {eski_jami})',
             f'{q.narx} (jami {zakaz.jami})' + (f', mijozga qaytarildi {qaytdi}' if qaytdi else ''))
    return zakaz


@transaction.atomic
def zakazdan_xizmatni_olish(*, salon, xodim, zakaz, qator_id, sabab='', usul=None):
    zakaz = _ochiq_zakaz(salon, zakaz)
    q = zakaz.salonchi_xizmatlari.filter(id=qator_id).first()
    if not q:
        raise OzgartirishXatosi("Bu xizmat zakazda yo'q.")
    eski_jami, nomi, narx = zakaz.jami, q.nomi, q.narx
    q.delete()
    zakaz.__dict__.pop('_prefetched_objects_cache', None)
    _narxni_hisobla(zakaz)
    qaytdi = _ortiqchani_qaytar(zakaz, xodim, usul)
    _qayta_hisobla(zakaz)
    zakaz.save()
    _log(zakaz, xodim, 'xizmat_olib_tashlandi', f'{nomi}: {narx} (jami {eski_jami})',
         f'jami {zakaz.jami}' + (f', mijozga qaytarildi {qaytdi}' if qaytdi else ''), sabab)
    return zakaz
