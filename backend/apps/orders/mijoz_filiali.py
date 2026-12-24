"""Mijoz — filialniki (egasi, 2026-12-22: «filiallar bir-biridan mustaqil tashkilot»).

Har filialda o'z mijoz yozuvi: bitta odam ikki filialda zakaz qilsa — ikki yozuv (ism, o'lcham, izoh har birida alohida).
Qoida: filialli zakazning mijozi o'sha zakaz filialiniki. Filialsiz zakaz mijozni hech qayerga sudramaydi — u mijozning
o'z yozuvida qoladi (aks holda filiallar soni o'zgarganda eski yopilgan zakazlar mijozni u yoqdan bu yoqqa ko'chirardi).
Bitta faol filialli salonda filialsiz yozuvlar shu filialniki bo'ladi; filial yo'q salonda hammasi filialsiz.

`mijozlarni_moslash` shu qoidani tiklaydi: zakaz filiali o'zgarishi mumkin bo'lgan har joydan (`avtomatik_biriktir` —
filial qo'shish/o'chirish, rahbarning taqsimlash oynasi, katalogdagi ko'chirish) va migratsiyadan chaqiriladi. Takror
chaqirilsa hech narsa o'zgarmaydi. Qora ro'yxat — rahbar qarori, butun salon bo'yicha (`qora_royxatdami`).
"""
from django.db.models import Q

# Yozuvlar birlashtirilganda (bir filialga ikki yozuv tushsa) bo'sh maydon ikkinchisidan to'ldiriladi
TOLDIRILADI = ('fio', 'qoshimcha_telefon', 'toy_sanasi', 'kokrak', 'bel', 'son', 'boy', 'oyoq_olchami', 'kiyim_olchami',
               'izoh')
NUSXA = (*TOLDIRILADI, 'manba', 'qora_royxat', 'qora_royxat_sabab')


def yagona_filial_id(salon_id, Filial=None):
    if Filial is None:
        from apps.tenants.models import Filial
    faol = list(Filial.objects.filter(salon_id=salon_id, faol=True).values_list('id', flat=True)[:2])
    return faol[0] if len(faol) == 1 else None


def mijoz_filiali_id(salon, filial):
    """Yangi zakaz mijozi qaysi filial yozuviga tushadi: zakaz filiali, u bo'lmasa — yagona faol filial."""
    if filial is not None:
        return filial.id if hasattr(filial, 'id') else filial
    return yagona_filial_id(salon.id if hasattr(salon, 'id') else salon)


def _toldir(nishon, manba):
    o = []
    for nom in TOLDIRILADI:
        if getattr(nishon, nom) in (None, '') and getattr(manba, nom) not in (None, ''):
            setattr(nishon, nom, getattr(manba, nom))
            o.append(nom)
    if manba.qora_royxat and not nishon.qora_royxat:
        nishon.qora_royxat, nishon.qora_royxat_sabab = True, manba.qora_royxat_sabab
        o += ['qora_royxat', 'qora_royxat_sabab']
    return o


def _qidir(Mijoz, salon_id, filial_id, telefon):
    return Mijoz.objects.filter(Q(filial__isnull=True) if filial_id is None else Q(filial_id=filial_id),
                                salon_id=salon_id, telefon=telefon).first()


def _birlashtir(m, nishon, Zakaz, PromokodIshlatilishi):
    """`m` ning hamma zakazi va promokod yozuvi `nishon` ga o'tadi, `m` o'chiriladi."""
    if (o := _toldir(nishon, m)):
        nishon.save(update_fields=o)
    Zakaz.objects.filter(mijoz_id=m.id).update(mijoz_id=nishon.id)
    PromokodIshlatilishi.objects.filter(mijoz_id=m.id).update(mijoz_id=nishon.id)
    m.delete()


def _kochir(m, fid, salon_id, Mijoz, Zakaz, PromokodIshlatilishi):
    """Yozuvning o'zi `fid` filialiga: u yerda shu telefon bo'lsa — o'shanga birlashadi."""
    nishon = _qidir(Mijoz, salon_id, fid, m.telefon)
    if nishon is None:
        m.filial_id = fid
        m.save(update_fields=['filial'])
    else:
        _birlashtir(m, nishon, Zakaz, PromokodIshlatilishi)


def mijozlarni_moslash(salon_id, *, Filial=None, Mijoz=None, Zakaz=None, PromokodIshlatilishi=None):
    """Salon zakazlari mijozlarini zakaz filialiga moslaydi; boshqa yozuvga o'tgan zakazlar sonini qaytaradi.
    Migratsiya o'z (tarixiy) modellarini beradi. Bir o'tishda bir yozuv boshqasiga qo'shilsa, ikkinchisining ro'yxati
    eskirib qoladi (bir telefonli ikki yozuv bir-biriga qarama-qarshi buzilgan bo'lsa) — o'zgarish qolmaguncha takrorlanadi."""
    if Mijoz is None:
        from .models import Mijoz, PromokodIshlatilishi, Zakaz
    jami = 0
    for _ in range(MOSLASH_OTISH):
        soni = _moslash_bir_marta(salon_id, Filial, Mijoz, Zakaz, PromokodIshlatilishi)
        jami += soni
        if not soni:
            break
    return jami


MOSLASH_OTISH = 5  # amalda 2 tadan oshmaydi; cheklov — cheksiz aylanishga qarshi


def _moslash_bir_marta(salon_id, Filial, Mijoz, Zakaz, PromokodIshlatilishi):
    yagona = yagona_filial_id(salon_id, Filial)
    guruhlar = {}  # mijoz_id -> {filial_id: [zakaz_id, ...]} — faqat qoidasi buzilgan mijozlar
    for zid, mid, fid, mfid in (Zakaz.objects.filter(salon_id=salon_id, filial__isnull=False)
                                .values_list('id', 'mijoz_id', 'filial_id', 'mijoz__filial_id')):
        guruhlar.setdefault(mid, {'buzilgan': False, 'f': {}})
        guruhlar[mid]['f'].setdefault(fid, []).append(zid)
        if fid != mfid:
            guruhlar[mid]['buzilgan'] = True
    soni = 0
    for m in Mijoz.objects.filter(id__in=[mid for mid, g in guruhlar.items() if g['buzilgan']]).order_by('id'):
        f = guruhlar[m.id]['f']
        uy = m.filial_id if m.filial_id in f else sorted(f)[0]  # yozuvning o'zi qoladigan filial
        for fid, idlar in f.items():
            if fid == uy:
                continue
            nishon = _qidir(Mijoz, salon_id, fid, m.telefon)
            if nishon is None:
                nishon = Mijoz.objects.create(salon_id=salon_id, filial_id=fid, telefon=m.telefon,
                                              **{n: getattr(m, n) for n in NUSXA})
            elif (o := _toldir(nishon, m)):
                nishon.save(update_fields=o)
            Zakaz.objects.filter(id__in=idlar).update(mijoz_id=nishon.id)
            PromokodIshlatilishi.objects.filter(zakaz_id__in=idlar, mijoz_id=m.id).update(mijoz_id=nishon.id)
            soni += len(idlar)
        if uy != m.filial_id:
            soni += len(f[uy])
            _kochir(m, uy, salon_id, Mijoz, Zakaz, PromokodIshlatilishi)
    if yagona is not None:
        # bitta faol filialli salon: filialsiz yozuvlar (zakazsiz yoki faqat filialsiz zakazli) shu filialniki
        for m in Mijoz.objects.filter(salon_id=salon_id, filial__isnull=True).order_by('id'):
            _kochir(m, yagona, salon_id, Mijoz, Zakaz, PromokodIshlatilishi)
    return soni


def qora_royxatdami(salon, telefon):
    """Butun salon bo'yicha: telefon biror filial yozuvida qora ro'yxatda bo'lsa — o'sha yozuv, aks holda None."""
    from functools import reduce
    from operator import or_

    from .models import Mijoz, telefon_sharti
    # har qanday yozilishi (kiritilgan, normallashtirilgan, eski yozuvniki): normallashtirilmay qolgan eski yozuv boshqa
    # filialdagi to'g'ri yozilgan qora ro'yxatni yashirmasin (yoki aksincha)
    telefonlar = [t for t in ([telefon] if isinstance(telefon, str) else telefon) if t]
    if not telefonlar:
        return None
    return Mijoz.objects.filter(reduce(or_, map(telefon_sharti, telefonlar)), salon=salon, qora_royxat=True).order_by('id').first()
