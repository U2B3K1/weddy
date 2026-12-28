"""Oyning o'zi yopilishi (egasi, 2026-12-14): oy tugagach rahbarda `OY_TEKSHIRUV_KUNI` kungacha tekshirish vaqti bor, shu kun oxirida
(salonning yopish soatida) oy yopiladi va qayta ochilmaydi. Keyin chiqqan xato yopilgan oyni o'zgartirmaydi — «Tuzatish»
yoziladi (foyda) yoki farq birinchi ochiq oyga o'tadi (libos xaridi, `reports.libos_xaridi_oy`).

Soatlik cron chaqiradi. Ilgari yopilmay qolgan eski oylar birdan yopilmaydi: avval ro'yxati yuboriladi, `ESKI_OYLAR_KUN` kun beriladi.
"""
import datetime
import logging

from django.db.models import Min
from django.utils import timezone

from apps.tenants.models import Salon, SalonSozlamalari, sozlama

from . import reports
from .models import Xarajat, YopilganOy

log = logging.getLogger(__name__)

OY_TEKSHIRUV_KUNI = 5  # keyingi oyning shu kuni oxirida yopiladi
ESKI_OYLAR_KUN = 5
XABAR_SOATI = 9
OYLAR = ('Yanvar', 'Fevral', 'Mart', 'Aprel', 'May', 'Iyun', 'Iyul', 'Avgust', 'Sentabr', 'Oktabr', 'Noyabr', 'Dekabr')


def oxirgi_kun(soz, yil, oy, bugun=None):
    """Oy shu kunning oxirida yopiladi (oxirgi tekshiruv kuni)."""
    y, m = reports._oy_siljit(yil, oy, 1)
    boshlandi = soz.oy_yopish_boshlandi or bugun or timezone.localdate()
    kun = datetime.date(y, m, OY_TEKSHIRUV_KUNI)
    if datetime.date(y, m, 1) <= boshlandi:  # avtomatik yopish boshlanganida tugab bo'lgan oy: rahbarga kamida 5 kun
        kun = max(kun, boshlandi + datetime.timedelta(days=ESKI_OYLAR_KUN))
    return kun


def yopilish_vaqti(soz, yil, oy):
    """Yopilish lahzasi: oxirgi tekshiruv kunining yopish soati. Soat tushgacha bo'lsa (00:00, 02:00) — ish kuni ertasiga o'tadi."""
    kun = oxirgi_kun(soz, yil, oy)
    if soz.kun_yopish_vaqti < datetime.time(12, 0):
        kun += datetime.timedelta(days=1)
    return timezone.make_aware(datetime.datetime.combine(kun, soz.kun_yopish_vaqti))


def ochiq_oylar(salon, bugun):
    """Tugagan, lekin yopilmagan oylar, eskisi birinchi. Salon ochilganidan (yoki undan oldingi sana bilan yozilgan birinchi
    xarajatdan) boshlanadi."""
    boshi = timezone.localdate(salon.yaratilgan)
    xarajat = Xarajat.objects.filter(salon=salon).aggregate(m=Min('sana'))['m']
    if xarajat and xarajat < boshi:
        boshi = xarajat
    yopiq = set(YopilganOy.objects.filter(salon=salon).values_list('yil', 'oy'))
    natija, (y, m) = [], (boshi.year, boshi.month)
    while (y, m) < (bugun.year, bugun.month):
        if (y, m) not in yopiq:
            natija.append((y, m))
        y, m = reports._oy_siljit(y, m, 1)
    return natija


def _ogohlantir(salon, soz, oylar, bugun):
    """Rahbarga: qaysi oy qachon yopiladi va nimani tekshirish kerak. Har oy uchun bir marta."""
    from apps.notify.services import rahbarlarga, som
    soni = 0
    otgan = reports._oy_siljit(bugun.year, bugun.month, -1)
    eskilar = [o for o in oylar if o != otgan]
    if eskilar:
        kun = max(oxirgi_kun(soz, *o) for o in eskilar)
        nomlar = ', '.join(f'{m:02d}.{y}' for y, m in eskilar[-12:])
        # (672) ikki xil to'liq f-satr: «{nomlar}{boshqa}» yonma-yon qiymat umumiy «{n} ta» andozasiga tushib «3 шт..» berardi
        ortiq = len(eskilar) - 12
        # har qator — alohida to'liq f-satr (qatorma-qator o'giriladi)
        matn = '\n'.join([f"📅 Yopilmagan eski oylar: {nomlar} va yana {ortiq} ta." if ortiq > 0
                          else f"📅 Yopilmagan eski oylar: {nomlar}.",
                          f"{kun:%d.%m.%Y} kuni oxirida ular o'zi yopiladi va raqamlari boshqa o'zgarmaydi.",
                          "Xato bo'lsa, shu kungacha tuzating."])
        soni += len([x for x in rahbarlarga(salon, 'oy_yopilishi', matn, kalit=f'eski_oylar:{kun}') if x])
    if otgan in oylar:
        h = reports.foyda_zarar(salon, *otgan)
        if any(h[k] for k in ('kirim', 'xarajatlar', 'jarimalar', 'libos_xaridi', 'tasdiqlanmagan_xarajatlar')):
            qatorlar = [f"📅 {OYLAR[otgan[1] - 1]} tugadi. Sof foyda: {som(h['sof_foyda'])}.",
                        f"{oxirgi_kun(soz, *otgan):%d.%m.%Y} kuni oxirida oy o'zi yopiladi va raqamlari boshqa o'zgarmaydi."]
            if h['tasdiqlanmagan_xarajatlar']:
                qatorlar.append(f"{h['tasdiqlanmagan_xarajatlar']} ta xarajat tasdiqlanmagan: oy yopilgach tasdiqlansa, yangi oyga yoziladi.")
            if h['tannarxsiz_liboslar']:
                qatorlar.append(f"{h['tannarxsiz_liboslar']} ta libosning tannarxi kiritilmagan.")
            qatorlar.append("Xato bo'lsa, shu kungacha tuzating: Hisobotlar → Oylik foyda.")
            soni += len([x for x in rahbarlarga(salon, 'oy_yopilishi', '\n'.join(qatorlar),
                                                kalit=f'oy_yopiladi:{otgan[0]}-{otgan[1]:02d}') if x])
    return soni


def _pul_bor(salon, boshi, oxiri):
    from apps.cash.models import Tolov
    return (Xarajat.objects.filter(salon=salon, sana__range=(boshi, oxiri)).exists()
            or Tolov.objects.filter(salon=salon, vaqt__date__range=(boshi, oxiri)).exists())


def ilova_eslatmasi(salon):
    """Rahbarning qo'ng'iroqchasi uchun: {'kalit', 'matn'} yoki None. Telegram ulanmagan rahbar ham oy yopilishidan oldin biladi."""
    soz = sozlama(salon)
    if salon.oquv or soz.oy_yopish_boshlandi is None:
        return None
    oylar = [o for o in ochiq_oylar(salon, timezone.localdate())
             if _pul_bor(salon, *reports.oy_chegaralari(*o))]  # hisobot emas, yengil so'rov: qo'ng'iroqcha tez-tez yangilanadi
    if not oylar:
        return None
    kun = max(oxirgi_kun(soz, *o) for o in oylar)
    y, m = oylar[-1]
    matn = (f"{OYLAR[m - 1]} {kun:%d.%m.%Y} kuni oxirida o'zi yopiladi — raqamlarini tekshiring" if len(oylar) == 1
            else f"{len(oylar)} ta o'tgan oy {kun:%d.%m.%Y} kuni oxirida o'zi yopiladi — raqamlarini tekshiring")
    return {'kalit': f'oy-yopiladi-{y}-{m:02d}', 'matn': matn}


def salon_oylarini_yop(salon, hozir=None):
    """Muddati kelgan oylarni yopadi va kerak bo'lsa rahbarni ogohlantiradi. Yopilgan oylar soni."""
    from .services import oyni_yopish
    hozir = hozir or timezone.now()
    mahalliy = timezone.localtime(hozir)
    bugun = mahalliy.date()
    soz = sozlama(salon)
    oylar = ochiq_oylar(salon, bugun)
    if not oylar:
        if soz.oy_yopish_boshlandi is None:
            SalonSozlamalari.objects.filter(salon=salon).update(oy_yopish_boshlandi=bugun)
        return 0
    if mahalliy.hour >= XABAR_SOATI:
        if soz.oy_yopish_boshlandi is None:
            soz.oy_yopish_boshlandi = bugun
            SalonSozlamalari.objects.filter(salon=salon).update(oy_yopish_boshlandi=bugun)
        _ogohlantir(salon, soz, [o for o in oylar if hozir < yopilish_vaqti(soz, *o)], bugun)
    if soz.oy_yopish_boshlandi is None:  # hali aytilmagan — birdan yopilmaydi
        return 0
    soni = 0
    for y, m in oylar:
        if hozir >= yopilish_vaqti(soz, y, m):
            soni += bool(oyni_yopish(salon=salon, yil=y, oy=m))
    return soni


def oylarni_yop(hozir=None):
    soni = 0
    for salon in Salon.objects.filter(oquv=False).exclude(holat=Salon.Holat.BLOKLANGAN):
        try:
            soni += salon_oylarini_yop(salon, hozir)
        except Exception:  # noqa: BLE001 — bir salondagi xato boshqalarini to'xtatmasin
            log.exception('Oyni avtomatik yopishda xato: %s', salon.id)
    return soni
