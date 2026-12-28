"""Kunlik garov tekshiruvi (FT-12.5) va smenalar tarixi. Yopilgan smena o'zgartirilmaydi (2026-12-10, egasi qarori)."""
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from apps.orders.models import Zalog

from .models import Smena, ZalogTekshiruvi
from .services import KassaXatosi, _faol_ishtirokchi

SAQLANADI = (Zalog.Holat.SAQLANMOQDA, Zalog.Holat.USHLAB_QOLINDI)


def _filial_kassasi(qs, smena):
    """Filial kassasida — shu filial zakazlarining garovlari. (708) Bitta faol filialli salonda filialsiz zakaz ham salonniki
    (`filial_sharti` bilan bir xil): kassa yagona filialga bog'lanadi, zakaz esa filialsiz yozilishi mumkin — aks holda
    sotuvchi o'zi bergan garovni kassada ko'rmasdi. Ikki va undan ko'p filialda filialsiz garov filial kassasiga kirmaydi."""
    if not smena.filial_id:
        return qs
    from apps.tenants.filial_biriktirish import bir_nechta_filial
    if bir_nechta_filial(smena.salon):
        return qs.filter(zakaz__filial_id=smena.filial_id)
    return qs.filter(Q(zakaz__filial_id=smena.filial_id) | Q(zakaz__filial__isnull=True))


def _zaloglar(smena):
    """Salonda saqlanayotgan hujjat va tillo garovlar (filial kassasida — `_filial_kassasi`)."""
    qs = (Zalog.objects.filter(salon=smena.salon, holat__in=SAQLANADI).exclude(turi=Zalog.Turi.PUL)
          .select_related('zakaz__mijoz', 'zakaz__qaytarish_akti').prefetch_related('zakaz__pozitsiyalar__libos')
          .order_by('yorliq', 'id'))
    return _filial_kassasi(qs, smena)


def zalog_royxati(smena):
    """[{garov, ..., joyida: True/False/None}] — None: hali tekshirilmagan."""
    belgilar = dict(ZalogTekshiruvi.objects.filter(smena=smena).values_list('zalog_id', 'joyida'))
    natija = []
    for z in _zaloglar(smena):
        qarz, nomlar = shart_qismlari(z.zakaz)
        tavsif = f'{z.hujjat_turi} № {z.hujjat_raqami}' if z.turi == Zalog.Turi.HUJJAT else f'{z.tavsif}, {z.ogirlik_gr} g'
        natija.append({'id': z.id, 'yorliq': z.yorliq, 'turi': z.turi, 'turi_nomi': z.get_turi_display(), 'tavsif': tavsif,
                       'zakaz_id': z.zakaz_id, 'zakaz_raqami': z.zakaz.raqam, 'mijoz': z.zakaz.mijoz.fio or z.zakaz.mijoz.telefon,
                       'olingan': z.olingan, 'shart': qaytarish_sharti(z.zakaz), 'shart_qarz': qarz, 'shart_liboslar': nomlar, 'joyida': belgilar.get(z.id)})
    return natija


def shart_qismlari(zakaz):
    """(qarz, libos nomlari): qarz > 0 — qarz to'langanda qaytadi; aks holda — liboslar qaytarilganda. Ilova shartni shu
    qismlardan o'z tilida yig'adi (676): tayyor matn muvaffaqiyatli javobda o'girilmaydi, ichida esa libos nomi (salon ma'lumoti)."""
    from apps.orders.models import Zakaz
    akt = getattr(zakaz, 'qaytarish_akti', None) if zakaz.holat == Zakaz.Holat.QAYTARILDI else None
    if akt is not None and akt.qarz:
        return akt.qarz, []
    return 0, [p.libos.nomi for p in zakaz.pozitsiyalar.all()]


def qaytarish_sharti(zakaz):
    """Kanvas «Qaytarish sharti»: libos qaytgach yoki qarz to'langach garov mijozga qaytariladi."""
    qarz, nomlar = shart_qismlari(zakaz)
    if qarz:
        return f"qarz {qarz:,} to'langanda".replace(',', ' ')
    return f"{', '.join(nomlar) or 'libos'} qaytarilganda"


def pul_zaloglar(smena):
    """Kanvas «Pul garovlar» ko'rsatkichi: salonda (seyfda) saqlanayotgan pul garovlar soni va jami."""
    from django.db.models import Count, Sum
    qs = _filial_kassasi(Zalog.objects.filter(salon=smena.salon, holat__in=SAQLANADI, turi=Zalog.Turi.PUL), smena)
    r = qs.aggregate(soni=Count('id'), jami=Sum('summa'))
    return {'soni': r['soni'], 'jami': r['jami'] or 0}


def tekshirilmaganlar_soni(smena):
    belgilangan = set(ZalogTekshiruvi.objects.filter(smena=smena).values_list('zalog_id', flat=True))
    return sum(1 for z in _zaloglar(smena) if z.id not in belgilangan)


@transaction.atomic
def zalogni_belgilash(*, salon, xodim, smena, zalog, joyida, izoh=''):
    """Sotuvchi garovni «joyida» yoki «yo'q» deb belgilaydi. «Yo'q» bo'lsa rahbarga darhol xabar ketadi."""
    if smena.yopilgan or not _faol_ishtirokchi(smena, xodim):
        raise KassaXatosi("Garovlarni ochiq smenadagi sotuvchi tekshiradi.")
    if zalog.salon_id != salon.id or zalog.holat not in SAQLANADI or zalog.turi == Zalog.Turi.PUL:
        raise KassaXatosi('Bu garov salonda saqlanmayapti.')
    # (749) ro'yxat bilan bir xil chegara: boshqa filial kassasi garovi shu smenaga belgilanmaydi (rahbar hamma filialni ko'radi)
    if not _filial_kassasi(Zalog.objects.filter(id=zalog.id), smena).exists():
        raise KassaXatosi('Bu garov boshqa filial kassasida saqlanadi.')
    if not joyida and not izoh.strip():
        raise KassaXatosi("Garov joyida bo'lmasa izoh majburiy.")
    t, _ = ZalogTekshiruvi.objects.update_or_create(
        smena=smena, zalog=zalog, defaults={'salon': salon, 'joyida': joyida, 'izoh': izoh.strip(), 'xodim': xodim})
    if not joyida:
        from apps.notify.services import rahbarlarga
        rahbarlarga(salon, 'zalog_yoq',
                    f"Garov joyida emas: {zalog.yorliq} ({zalog.get_turi_display()}), zakaz #{zalog.zakaz.raqam}.\n"
                    f"Belgiladi: {xodim.ism}. Izoh: {izoh.strip()}", kalit=f'zalog_yoq:{smena.id}:{zalog.id}',
                    ozidan_tashqari=xodim)
    return t


def smena_json(s, keyin=None):
    """`keyin` — o'zi yopilgan smenada keyingi ochishdagi sanoq (avtomatik.keyingi_sanoqlar)."""
    # kun o'rtasida pulini topshirib chiqqanlar farqi — Kunlik kassa hisoboti bilan bir xil (avval tarixda ko'rinmasdi)
    chiqqanlar = [{'xodim': i.xodim.ism, 'farq': i.farq} for i in s.ishtirokchilar.all() if i.farq]
    return {'id': s.id, 'sana': s.sana, 'ochgan': s.ochgan.ism, 'filial': s.filial.nomi if s.filial_id else None,
            'ochilgan': s.ochilgan,  # kanvas «Vaqt» ustuni: 09:02 – 20:15 (yopilgan — vaqt)
            'boshlangich_qoldiq': s.boshlangich_qoldiq, 'hisobdagi_qoldiq': s.hisobdagi_qoldiq, 'fakt_qoldiq': s.fakt_qoldiq,
            'farq': s.farq, 'izoh': s.izoh, 'yopilgan': s.yopilgan,
            'chiqqanlar': chiqqanlar, 'avtomatik': s.avtomatik, 'keyin': keyin,
            # rahbar shu smena kassasidan olgan pul (336): smena yopilgach olinsa, ertasi sanoq shuncha kam chiqadi
            'olingan': sum(o.summa for o in s.pul_olishlar.all()),
            # o'zi yopilgan smenada pul sanalmagan: 0 emas, noma'lum (335)
            'jami_farq': None if s.avtomatik and not chiqqanlar else (s.farq or 0) + sum(c['farq'] for c in chiqqanlar),
            'zalog_tekshirilmagan': s.zalog_tekshirilmagan, 'zalog_yoq': s.zalog_yoq,
            'terminal_tizimda': s.terminal_tizimda, 'terminal_sverka': s.terminal_sverka, 'terminal_farq': s.terminal_farq,
            # C-11: ochishdagi seyf sanog'i (oldingi smena seyfda qoldirgani, farq, ochuvchi izohi)
            'seyfda_edi': s.seyfda_edi, 'seyf_farq': s.seyf_farq, 'ochish_izohi': s.ochish_izohi}


def yopishda_zalog_hisobi(smena):
    """Smena yopilayotganda garov tekshiruvi natijasini smenaga yozadi; kamchilik bo'lsa rahbarga xabar matnini qaytaradi."""
    smena.zalog_tekshirilmagan = tekshirilmaganlar_soni(smena)
    smena.zalog_yoq = ZalogTekshiruvi.objects.filter(smena=smena, joyida=False).count()
    if smena.zalog_tekshirilmagan:
        return f"Smena {smena.sana:%d.%m.%Y} yopildi, lekin {smena.zalog_tekshirilmagan} ta hujjat/tillo garov tekshirilmadi."
    return ''


__all__ = ['zalog_royxati', 'pul_zaloglar', 'qaytarish_sharti', 'zalogni_belgilash', 'smena_json', 'yopishda_zalog_hisobi', 'timezone']
