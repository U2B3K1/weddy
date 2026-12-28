"""Mijozga SMS eslatma (7.1: SMS shlyuz — Eskiz.uz). Tashqi kutubxonasiz, oddiy HTTPS so'rov.

Hisob ma'lumoti (`ESKIZ_EMAIL`, `ESKIZ_PASSWORD`) kiritilmaguncha hech narsa yuborilmaydi: xabarlar jurnalga
«sozlanmagan» holatida yoziladi. Eskiz matn shablonini oldindan tasdiqlashni talab qiladi — shablonlar
`SHABLONLAR` da; ularni Eskiz kabinetida ro'yxatdan o'tkazish kerak.
"""
import json
import logging
import re
import threading
import urllib.error
import urllib.parse
import urllib.request
from datetime import timedelta

from django.conf import settings
from django.core.cache import cache
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.orders.models import Zakaz
from apps.tenants.models import Salon, sozlama

from .models import SmsXabar

log = logging.getLogger(__name__)

ASOS = 'https://notify.eskiz.uz/api'
TIMEOUT = 8
TOKEN_KESH = 'eskiz_token'

SHABLONLAR = {
    'olib_ketish_ertaga': "{salon}: ertaga ({sana}) libosingizni olib ketish kuni. Qoldiq to'lov: {qoldiq} so'm. Tel: {tel}",
    'qaytarish_ertaga': "{salon}: ertaga ({sana}) libosni qaytarish kuni. Tel: {tel}",
    'tolov_kvitansiya': "{salon}: zakaz #{raqam} uchun {summa} so'm qabul qilindi ({usul}). To'langan: {tolangan} / {jami} so'm. Tel: {tel}",
}
KVITANSIYA_TURLARI = ('avans', 'qoldiq', 'jarima', 'zalog')  # mijoz pul bergan to'lovlar


class SmsXatosi(Exception):
    pass


def hisob(salon=None):
    """(email, parol, from) — salonning o'z Eskiz hisobi («Integratsiyalar»), bo'lmasa platforma hisobi (.env); yo'q bo'lsa None."""
    if salon is not None:
        from apps.tenants.models import Integratsiya, Salon
        # O'quv salonidan hech qachon haqiqiy SMS ketmaydi (akademiya): shlyuz «sozlanmagan» deb ko'rinadi
        if Salon.objects.filter(id=getattr(salon, 'id', salon), oquv=True).exists():
            return None
        i = Integratsiya.objects.filter(salon_id=getattr(salon, 'id', salon)).first()
        if i and i.eskiz_email and i.eskiz_parol:
            return i.eskiz_email, i.eskiz_parol, i.eskiz_from or settings.ESKIZ_FROM
    if settings.ESKIZ_EMAIL and settings.ESKIZ_PASSWORD:
        return settings.ESKIZ_EMAIL, settings.ESKIZ_PASSWORD, settings.ESKIZ_FROM
    return None


def sozlangan(salon=None):
    return hisob(salon) is not None


def shablon(salon, tur):
    """Salon o'z shablonini kiritgan bo'lsa o'sha, aks holda standart."""
    from apps.tenants.models import Integratsiya
    i = Integratsiya.objects.filter(salon_id=getattr(salon, 'id', salon)).first()
    oz = i and {'olib_ketish_ertaga': i.sms_shablon_olib_ketish, 'qaytarish_ertaga': i.sms_shablon_qaytarish}[tur]
    # Eski (qat'iy tekshiruvdan oldin saqlangan) shablonda begona `{...}` bo'lsa — standart shablon: bitta salonning
    # buzuq shabloni hamma salonning SMS eslatmasini (cron) to'xtatib qo'ymasin.
    if oz and ('{' in re.sub(r'\{(salon|sana|tel|qoldiq)\}', '', oz) or '}' in re.sub(r'\{(salon|sana|tel|qoldiq)\}', '', oz)):
        oz = ''
    return oz or SHABLONLAR[tur]


def telefon_raqami(telefon):
    """'+998 90 123-45-67' → '998901234567'. O'zbekiston raqami bo'lmasa None."""
    # (627) mijoz raqami bilan bir xil qoida: eski «8 90 …» va «00998 …» yozuvlariga ham SMS ketsin
    from apps.orders.models import telefon_normal
    r = re.sub(r'\D', '', telefon_normal(telefon or ''))
    return r if len(r) == 12 and r.startswith('998') else None


def _sorov(yol, maydonlar, token=None):
    """Eskiz API ga form so'rovi; JSON javobni qaytaradi. Parol va token xato matniga chiqarilmaydi."""
    req = urllib.request.Request(f'{ASOS}{yol}', data=urllib.parse.urlencode(maydonlar).encode(),
                                 headers={'Authorization': f'Bearer {token}'} if token else {})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        if e.code == 401:
            raise SmsXatosi('401')
        raise SmsXatosi(f'HTTP {e.code}')
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as e:
        raise SmsXatosi(type(e).__name__)


def _token(email, parol, yangi=False):
    kalit = f'{TOKEN_KESH}:{email}'
    token = None if yangi else cache.get(kalit)
    if not token:
        javob = _sorov('/auth/login', {'email': email, 'password': parol})
        token = (javob.get('data') or {}).get('token')
        if not token:
            raise SmsXatosi('Eskiz token bermadi.')
        cache.set(kalit, token, 60 * 60 * 24 * 25)  # token 30 kun yashaydi
    return token


def yubor(telefon, matn, salon=None):
    """Bitta SMS yuboradi. Token eskirgan bo'lsa bir marta yangilab qayta urinadi."""
    h = hisob(salon)
    if not h:
        raise SmsXatosi('SMS shlyuz sozlanmagan.')
    email, parol, kimdan = h
    raqam = telefon_raqami(telefon)
    if not raqam:
        raise SmsXatosi("Telefon raqami noto'g'ri.")
    maydonlar = {'mobile_phone': raqam, 'message': matn, 'from': kimdan}
    token = _token(email, parol)
    try:
        return _yuborish_sorovi(maydonlar, token)
    except SmsXatosi as e:
        if str(e) != '401':
            raise
    return _yuborish_sorovi(maydonlar, _token(email, parol, yangi=True))


def _yuborish_sorovi(maydonlar, token):
    """SMS yuborish so'rovi. So'rov Eskiz'ga yetib, javob kelmasa (o'qishda timeout), buzuq yoki 5xx kelsa — SMS ketgan
    bo'lishi mumkin: `NOANIQ` (qayta yuborilmaydi, aks holda mijozga ikkita SMS va salonga ikki haq)."""
    try:
        return _sorov('/message/sms/send', maydonlar, token)
    except SmsXatosi as e:
        if str(e) in ('TimeoutError', 'ValueError') or str(e).startswith('HTTP 5'):
            raise SmsXatosi(NOANIQ) from e
        raise


def _yoz(salon, zakaz, tur, matn):
    """Jurnalga yozadi; shu zakazga shu turdagi SMS allaqachon yozilgan bo'lsa None (takror yuborilmaydi)."""
    try:
        with transaction.atomic():
            return SmsXabar.objects.create(salon=salon, zakaz=zakaz, telefon=zakaz.mijoz.telefon, tur=tur, matn=matn,
                                           kalit=f'{tur}:{zakaz.id}:{zakaz.olib_ketish}:{zakaz.qaytarish}')
    except IntegrityError:
        return None


def _pul(n):
    return f'{n:,}'.replace(',', ' ')


def _kvitansiya_matni(tolov):
    from apps.cash.services import tolangan_summa
    z, salon = tolov.zakaz, tolov.salon
    matn = SHABLONLAR['tolov_kvitansiya'].format(
        salon=salon.nomi, raqam=z.raqam, summa=_pul(tolov.summa), usul=tolov.get_usul_display().lower(),
        tolangan=_pul(tolangan_summa(z)), jami=_pul(z.jami), tel=salon.telefon or salon.rahbar_telefon)
    if tolov.tur == 'zalog':
        matn = matn.replace("so'm qabul qilindi", "so'm garov qabul qilindi")
    return matn[:400]


def kvitansiya_yoz(tolov):
    """Sozlamada yoqilgan bo'lsa, mijozga to'lov haqida SMS (navbatga yoziladi, shlyuz sozlangan bo'lsa darhol yuboriladi).
    Mijoz bergan summani o'zi tekshiradi — xodim kamroq yozsa yoki naqdni boshqa usul deb yozsa, mijoz biladi."""
    z = tolov.zakaz
    if not z or not tolov.summa or tolov.tur not in KVITANSIYA_TURLARI or not sozlama(tolov.salon_id).sms_kvitansiya:
        return None
    if tolov.tasdiq == 'kutilmoqda':  # o'tkazma rahbar «keldi» deganda (otkazma_tasdiqlash) kvitansiya boradi
        return None
    salon = tolov.salon
    matn = _kvitansiya_matni(tolov)
    try:
        with transaction.atomic():
            x = SmsXabar.objects.create(salon=salon, zakaz=z, telefon=z.mijoz.telefon, tur='tolov_kvitansiya',
                                        matn=matn[:400], kalit=f'tolov:{tolov.id}')
    except IntegrityError:
        return None
    if sozlangan(salon):  # to'lov so'rovi SMS shlyuzini kutmasin — fonda yuboriladi
        transaction.on_commit(lambda: threading.Thread(target=_fonda, args=(x.id,), daemon=True).start())
    return x


ALOQA_YOQ = 'URLError'  # Eskiz'ga ulanib bo'lmadi: SMS aniq ketmagan, qayta urinish xavfsiz (takror SMS bo'lmaydi)
NOANIQ = "Eskiz javob bermadi — SMS ketgan bo'lishi mumkin, qayta yuborilmadi."


def _bittasini_yubor(xabar_id, navbatda=True):
    """Bitta kutayotgan SMS. Qator qulflanadi: ikki jarayon (fon oqimi, kunlik va soatlik cron) bitta SMS ni ikki marta
    yubormasin. `navbatda` — har qanday xatoda navbatda qoladi; aks holda faqat aloqa yo'q bo'lganda. True — yuborildi, None — aloqa yo'q."""
    with transaction.atomic():
        x = SmsXabar.objects.select_for_update(skip_locked=True).filter(id=xabar_id, holat=SmsXabar.Holat.KUTILMOQDA).first()
        if not x:
            return False
        try:
            yubor(x.telefon, x.matn, x.salon_id)
            x.holat, x.yuborilgan = SmsXabar.Holat.YUBORILDI, timezone.now()
        except SmsXatosi as e:  # navbatda qolsa: kutayotganlarni_yubor keyin yana urinadi
            x.xato_matni = str(e)[:300]
            if str(e) == ALOQA_YOQ:
                x.save(update_fields=['xato_matni'])
                return None
            if not navbatda or str(e) == NOANIQ:  # ketgan bo'lishi mumkin — fon oqimida ham navbatga qaytmaydi
                x.holat = SmsXabar.Holat.XATO
        x.save(update_fields=['holat', 'xato_matni', 'yuborilgan'])
        return x.holat == SmsXabar.Holat.YUBORILDI


def _fonda(xabar_id):
    """Alohida oqimda: o'z baza ulanishini ishlatadi va oxirida yopadi."""
    from django.db import connection
    try:
        _bittasini_yubor(xabar_id)
    finally:
        connection.close()


def eslatmalarni_yoz(bugun=None):
    """SMS eslatma yoqilgan salonlar uchun ertangi olib ketish va qaytarish eslatmalarini jurnalga yozadi."""
    from apps.cash.services import tolangan_summa

    bugun = bugun or timezone.localdate()
    ertaga = bugun + timedelta(days=1)
    soni = 0
    for salon in Salon.objects.filter(oquv=False).exclude(holat=Salon.Holat.BLOKLANGAN):
        if not sozlama(salon).sms_eslatma:
            continue
        try:
            soni += _salon_eslatmalari(salon, ertaga, tolangan_summa)
        except Exception:  # noqa: BLE001 — bir salondagi xato qolgan salonlar SMS ini (va ketidan yuborishni) to'xtatmasin
            log.exception('SMS eslatmalarini yozishda xato: %s', salon.id)
    return soni


def _eslatma_matni(salon, z, tur, ertaga):
    """«Ertaga …» eslatmasi matni; olib ketishda qoldiq — hozirgi holat bo'yicha."""
    from apps.cash.services import tolangan_summa
    qoldiq = f'{max(0, z.jami - tolangan_summa(z)):,}'.replace(',', ' ') if tur == 'olib_ketish_ertaga' else '0'
    return shablon(salon, tur).format(qoldiq=qoldiq, salon=salon.nomi, sana=f'{ertaga:%d.%m}',
                                      tel=salon.telefon or salon.rahbar_telefon)


def _salon_eslatmalari(salon, ertaga, tolangan_summa):
    soni = 0
    for z in Zakaz.objects.filter(salon=salon, olib_ketish=ertaga, holat=Zakaz.Holat.BRON).select_related('mijoz'):
        soni += bool(_yoz(salon, z, 'olib_ketish_ertaga', _eslatma_matni(salon, z, 'olib_ketish_ertaga', ertaga)))
    for z in Zakaz.objects.filter(salon=salon, qaytarish=ertaga, holat=Zakaz.Holat.BERILDI).select_related('mijoz'):
        soni += bool(_yoz(salon, z, 'qaytarish_ertaga', _eslatma_matni(salon, z, 'qaytarish_ertaga', ertaga)))
    return soni


def _eslatma_dolzarb(x):
    """«Ertaga olib ketish/qaytarish» eslatmasi yozilgan payt sharti hali ham to'g'rimi (_salon_eslatmalari bilan bir xil)."""
    z, ertaga = x.zakaz, timezone.localdate(x.yaratilgan) + timedelta(days=1)
    if x.tur == 'olib_ketish_ertaga':
        return z.holat == Zakaz.Holat.BRON and z.olib_ketish == ertaga
    if x.tur == 'qaytarish_ertaga':
        return z.holat == Zakaz.Holat.BERILDI and z.qaytarish == ertaga
    return True


def _kvitansiya_holati(x):
    """Navbatdagi kvitansiya: True — yuborsa bo'ladi (matni to'lovning hozirgi summasi/usuli bilan yangilanadi),
    None — o'tkazma tasdig'ini kutadi, matn — yuborilmaydi (sabab). Shlyuz uzilib turganda rahbar to'lovni tuzatsa,
    mijozga eski summa bormasin."""
    from apps.cash.models import Tolov
    tid = x.kalit.split(':', 1)[1] if x.kalit.startswith('tolov:') else ''
    t = Tolov.objects.filter(id=tid, salon_id=x.salon_id).select_related('zakaz', 'salon').first() if tid.isdecimal() else None
    if t is None or not t.zakaz_id:
        return True  # eski yozuv (kalitsiz) — avvalgidek yuboriladi
    if t.tasdiq == Tolov.Tasdiq.KUTILMOQDA:
        return None
    if t.tasdiq == Tolov.Tasdiq.KELMADI:
        return "O'tkazma kelmadi — kvitansiya yuborilmaydi."
    matn = _kvitansiya_matni(t)
    if matn != x.matn:
        SmsXabar.objects.filter(id=x.id).update(matn=matn)
    return True


def kutayotganlarni_yubor(chegara=1000):
    """Kutayotgan SMS larni yuboradi. Shlyuz sozlanmagan bo'lsa hech narsa qilmaydi (keyin sozlansa yuboriladi)."""
    yuborildi = 0
    eskirgan = timezone.now() - timedelta(days=1)  # kechikkan eslatma endi keraksiz
    # endigina yozilgan kvitansiyani fon oqimi yuborayotgan bo'lishi mumkin — cron uni 2 daqiqadan keyin oladi
    yangi = timezone.now() - timedelta(minutes=2)
    # Hisobi yo'q salon SMS i kutib turadi. U navbat chegarasiga sanalmaydi (330): avval shunday xabarlar 200 taga yetsa,
    # hisobi bor salonlarning mijozlariga ham eslatma ketmay qolardi
    navbat = SmsXabar.objects.filter(holat=SmsXabar.Holat.KUTILMOQDA)
    tayyor = [s for s in navbat.order_by().values_list('salon_id', flat=True).distinct() if sozlangan(s)]
    for x in (navbat.filter(salon_id__in=tayyor).select_related('zakaz', 'zakaz__salon')
              .exclude(tur='tolov_kvitansiya', yaratilgan__gt=yangi).order_by('id')[:chegara]):
        # «Ertaga …» eslatmasi faqat yozilgan kuni to'g'ri: ertasiga ketsa, mijoz kunini adashtiradi (330)
        eslatma = x.tur != 'tolov_kvitansiya'
        if x.yaratilgan < eskirgan or (eslatma and timezone.localdate(x.yaratilgan) < timezone.localdate()):
            sabab = "Muddati o'tdi."
        elif eslatma and x.zakaz_id and x.zakaz.holat == Zakaz.Holat.BEKOR:  # kutib turganda zakaz bekor qilingan
            sabab = 'Zakaz bekor qilingan.'
        elif eslatma and x.zakaz_id and not _eslatma_dolzarb(x):
            # Shlyuz uzilib navbatda kutganda zakaz boshqa sanaga ko'chdi yoki libos erta qaytdi: «ertaga …» endi noto'g'ri
            sabab = "Zakaz o'zgargan — eslatma dolzarb emas."
        elif not eslatma and (kv := _kvitansiya_holati(x)) is not True:
            if kv is None:  # o'tkazma qayta tasdiqni kutyapti — «keldi» bo'lgach keyingi aylanishda ketadi
                continue
            sabab = kv
        else:
            if eslatma and x.zakaz_id and x.tur == 'olib_ketish_ertaga':
                # navbatda kutganda mijoz qoldiqni to'lagan bo'lishi mumkin — SMS dagi qoldiq hozirgisi bo'lsin ((252) egizagi)
                matn = _eslatma_matni(x.zakaz.salon, x.zakaz, x.tur, timezone.localdate(x.yaratilgan) + timedelta(days=1))
                if matn != x.matn:
                    navbat.filter(id=x.id).update(matn=matn[:400])
            natija = _bittasini_yubor(x.id, navbatda=False)
            if natija is None:  # shlyuzga ulanib bo'lmayapti: qolganlarini ham kutib o'tirmaydi, keyingi soatda
                break
            yuborildi += natija
            continue
        navbat.filter(id=x.id).update(holat=SmsXabar.Holat.XATO, xato_matni=sabab)
    return yuborildi


def qayta_urin():
    """Har soatda (eslatmalarni_yuborish cron'i): aloqa uzilib navbatda qolgan SMS lar. Avval kunlik cron bir marta urinib,
    bo'lmasa eslatma butunlay yo'qolardi (330). Kechasi mijozga SMS ketmaydi."""
    return kutayotganlarni_yubor() if 9 <= timezone.localtime().hour < 21 else 0
