"""Haftalik xulosa: har dushanba rahbarga o'tgan hafta (dushanba–yakshanba) yakuni.

Hamma raqam kunlik hisobotdagi bilan bir xil ta'rifda — yetti kun yig'indisi haftaga teng. Tushum — pul kirgan kun: avans +
qoldiq + jarima, «kelmadi» ayirilgan; mijozga qaytarilgan pul alohida qatorda (ayirilgani — Dashboard'dagi «Kirgan pul»).
«Ijaraga ketgan» — shu haftada haqiqatda berilgan liboslar (`berilgan_liboslar`).
«Bo'sh turgan» — salondagi (sotilmagan, chiqarilmagan), kamida 30 kundan beri bor, oxirgi 30 kunda mijozda bo'lmagan va
kelgusiga ham zakaz qilinmagan liboslar.
"""
import logging
from datetime import timedelta

from django.db.models import Count, Q
from django.utils import timezone

from apps.catalog.models import Libos
from apps.finance.reports import FAOL_LIBOS_HOLATLARI, kirim_boyicha, pul_harakati, yangi_zakazlar
from apps.orders.models import Zakaz, ZakazPozitsiya
from apps.orders.rental import berilgan_liboslar
from apps.tenants.models import Salon

from .management.commands.kunlik_hisobot import filial_tushumi
from .services import rahbarlarga, som

BOSH_KUN = 30
BOSH_ROYXAT = 5


def _tushum(salon, dan, gacha):
    return sum(kirim_boyicha(salon, dan, gacha, 'usul').values())


def hafta_chegarasi(bugun):
    """O'tgan to'liq hafta: (dushanba, yakshanba)."""
    shu_dushanba = bugun - timedelta(days=bugun.weekday())
    return shu_dushanba - timedelta(days=7), shu_dushanba - timedelta(days=1)


def haftalik_matn(salon, bugun=None):
    bugun = bugun or timezone.localdate()
    dan, gacha = hafta_chegarasi(bugun)
    tushum = _tushum(salon, dan, gacha)
    oldingi = _tushum(salon, dan - timedelta(days=7), dan - timedelta(days=1))
    if oldingi:
        farq = round((tushum - oldingi) * 100 / abs(oldingi))  # oldingi manfiy bo'lsa ham o'sish musbat foiz
        # butun bo'lak bitta f-satr — ruscha rahbarga andoza bilan o'giriladi (notify/til.py)
        yonalish = "ko'p" if farq > 0 else 'kam'
        solishtirish = (f'oldingi haftadan {abs(farq)}% {yonalish} ({som(oldingi)})' if farq
                        else f'oldingi hafta bilan teng ({som(oldingi)})')
    else:
        solishtirish = "oldingi haftada tushum bo'lmagan"
    qaytarilgan = pul_harakati(salon, dan, gacha)['qaytarilgan']
    yangi = yangi_zakazlar(salon, dan, gacha).count()  # Dashboard bilan bir ta'rif: birinchi to'lovi shu haftada
    hafta_poz = berilgan_liboslar(salon, dan, gacha)
    eng_kop = list(hafta_poz.values('libos__nomi', 'libos__artikul').annotate(n=Count('id')).order_by('-n', 'libos__artikul')[:3])
    # qaytarish sanasi bo'yicha: uzoq ijaradan yaqinda qaytgani ham, hali mijozdagisi (kechikkani ham) ham bo'sh turmagan (330)
    band = set(ZakazPozitsiya.objects.filter(Q(zakaz__qaytarish__gte=bugun - timedelta(days=BOSH_KUN)) | Q(zakaz__holat=Zakaz.Holat.BERILDI)
                                             | Q(zakaz__qaytarish_akti__sana__gte=bugun - timedelta(days=BOSH_KUN)),
                                             salon=salon).exclude(zakaz__holat=Zakaz.Holat.BEKOR).values_list('libos_id', flat=True))
    # sotilgan, hisobdan chiqarilgan va hali tasdiqlanmagan liboslar «bo'sh turgan» emas; yaqinda qo'shilgani ham 30 kun turmagan
    bosh = (Libos.objects.filter(salon=salon, holat__in=FAOL_LIBOS_HOLATLARI,
                                 yaratilgan__date__lte=bugun - timedelta(days=BOSH_KUN)).exclude(id__in=band).order_by('artikul'))
    bosh_soni = bosh.count()

    qatorlar = [f"📈 Haftalik xulosa · {dan:%d.%m}–{gacha:%d.%m.%Y}", f"{salon.nomi}", '',
                f"Tushum: {som(tushum)} — {solishtirish}",
                *[f'  • {nom} — {som(s)}' for nom, s in filial_tushumi(salon, dan, gacha)],
                *([f"Mijozlarga qaytarilgan pul: {som(qaytarilgan)}", f"Qaytarilgani ayirilganda: {som(tushum - qaytarilgan)}"]
                  if qaytarilgan else []),
                f"Yangi zakazlar: {yangi}",
                f"Olib ketilgan liboslar: {hafta_poz.count()}"]
    if eng_kop:
        qatorlar += ['', "Eng ko'p ijaraga ketgan:"] + [
            f"{i}. {q['libos__nomi']} ({q['libos__artikul']}) — {q['n']} marta" for i, q in enumerate(eng_kop, 1)]
    if bosh_soni:
        nomlar = ', '.join(f'{b.nomi} ({b.artikul})' for b in bosh[:BOSH_ROYXAT])
        qatorlar += ['', f"{BOSH_KUN} kundan beri zakazsiz: {bosh_soni} ta libos",
                     f'{nomlar} va yana {bosh_soni - BOSH_ROYXAT} ta' if bosh_soni > BOSH_ROYXAT else nomlar]
    return '\n'.join(qatorlar)


def haftalik_xulosalarni_yoz(bugun=None, hozir=None):
    """Dushanba kuni soat 9 dan keyin har salon rahbarlariga bir marta (soatlik cron ichida)."""
    bugun = bugun or timezone.localdate()
    hozir = hozir or timezone.localtime().time()
    if bugun.weekday() != 0 or hozir.hour < 9:
        return 0
    soni = 0
    for salon in Salon.objects.filter(chiqish_sanasi__isnull=True, oquv=False).exclude(holat=Salon.Holat.BLOKLANGAN):
        try:
            soni += sum(1 for x in rahbarlarga(salon, 'haftalik_xulosa', haftalik_matn(salon, bugun),
                                               kalit=f'haftalik:{bugun}', darhol=False) if x)
        except Exception:  # noqa: BLE001 — bir salondagi xato boshqalarini (va soatlik cronning keyingi qadamlarini) to'xtatmasin
            logging.getLogger(__name__).exception('Haftalik xulosada xato: %s', salon.id)
    return soni
