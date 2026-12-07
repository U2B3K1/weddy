"""Platforma egasining e'lonlari (yangiliklar): salon xodimlarining qo'ng'iroqchasida va Telegram botida.

Egasi (2026-12-07): «adminga shunga o'xshagan yangiliklarni salon bildirishnomalariga va telegram botlarga yuborish
funksiyasi kerak». E'lon bir marta yoziladi:
- qo'ng'iroqcha (`/api/bildirishnomalar/`) uni `KORINADI_KUN` kun ko'rsatadi; xodim ochgach qurilmada «ko'rildi» bo'ladi;
- Telegram — bot ulangan har bir xodimga navbat orqali (`Xabar`, `darhol=False`): ko'p salonga birdan yuborilganda so'rov
  Telegramni kutmaydi, bot jarayoni limitga qarab yuboradi; xodimning tinch vaqti hurmat qilinadi.
Matn xodim profilidagi tilda: ruschasi kiritilmagan bo'lsa — o'zbekchasi.
"""
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from .models import PlatformaElon, Salon, Xodim

KORINADI_KUN = 14
TUR = 'platforma_elon'
SARLAVHA = {'uz': '📢 Libosa yangiligi', 'ru': '📢 Новости Libosa'}


class ElonXatosi(Exception):
    pass


def ishlayotgan_salonlar():
    """E'lon oladigan salonlar: o'quv (Academy) salonlari, bloklangan va platformadan chiqqanlar — yo'q."""
    return (Salon.objects.filter(oquv=False, chiqish_sanasi__isnull=True)
            .exclude(holat=Salon.Holat.BLOKLANGAN))


def _xodimlar(elon):
    qs = Xodim.objects.filter(faol=True, salon__in=ishlayotgan_salonlar())
    if elon.salon_id:
        qs = qs.filter(salon_id=elon.salon_id)
    if elon.kimga == PlatformaElon.Kimga.RAHBAR:
        qs = qs.filter(rol=Xodim.Rol.RAHBAR)
    return qs.select_related('salon')


def elon_matni(elon, til):
    return (elon.matn_ru or elon.matn) if til == 'ru' else elon.matn


def elon_json(e):
    return {'id': e.id, 'matn': e.matn, 'matn_ru': e.matn_ru, 'kimga': e.kimga, 'salon_id': e.salon_id,
            'salon_nomi': e.salon.nomi if e.salon_id else '', 'telegram': e.telegram, 'telegram_soni': e.telegram_soni,
            'yaratilgan': e.yaratilgan, 'kim': e.kim}


def elon_yubor(d, kim=''):
    """`d`: matn, matn_ru?, kimga, salon_id?, telegram. Qaytaradi: (e'lon, oluvchi xodimlar soni)."""
    from apps.notify import services, til

    matn = (d.get('matn') or '').strip()
    if not matn:
        raise ElonXatosi("E'lon matni bo'sh.")
    salon_id = d.get('salon_id') or None
    if salon_id and not ishlayotgan_salonlar().filter(id=salon_id).exists():
        raise ElonXatosi('Salon topilmadi yoki ishlamayapti.')
    with transaction.atomic():
        e = PlatformaElon.objects.create(matn=matn, matn_ru=(d.get('matn_ru') or '').strip(), kim=kim,
                                         kimga=d.get('kimga') or PlatformaElon.Kimga.RAHBAR, salon_id=salon_id,
                                         telegram=bool(d.get('telegram', True)))
        xodimlar = list(_xodimlar(e))
        soni = 0
        if e.telegram:
            for x in xodimlar:
                if not x.telegram_id:
                    continue  # bot ulanmagan — e'lon qo'ng'iroqchada baribir ko'rinadi
                t = til.xodim_tili(x)
                if services.xabar_yoz(x, TUR, f'{SARLAVHA[t]}\n\n{elon_matni(e, t)}', kalit=f'elon-{e.id}', darhol=False):
                    soni += 1
            e.telegram_soni = soni
            e.save(update_fields=['telegram_soni'])
    return e, len(xodimlar)


def elon_ochir(elon_id):
    """Qo'ng'iroqchadan olib tashlaydi; Telegramga hali ketmagan navbatdagi xabarlar ham o'chadi (ketganlari qoladi)."""
    from apps.notify.models import Xabar

    with transaction.atomic():
        n, _ = PlatformaElon.objects.filter(id=elon_id).delete()
        if not n:
            raise ElonXatosi("E'lon topilmadi.")
        Xabar.objects.filter(tur=TUR, kalit=f'elon-{elon_id}', holat=Xabar.Holat.KUTILMOQDA).delete()


def xodim_elonlari(xodim, hozir=None):
    """Qo'ng'iroqcha uchun: shu xodimga tegishli, oxirgi `KORINADI_KUN` kundagi e'lonlar."""
    from apps.notify import til

    hozir = hozir or timezone.now()
    if xodim.salon.oquv:
        return []
    qs = PlatformaElon.objects.filter(yaratilgan__gte=hozir - timedelta(days=KORINADI_KUN))
    qs = qs.filter(salon__isnull=True) | qs.filter(salon_id=xodim.salon_id)
    if xodim.rol != Xodim.Rol.RAHBAR:
        qs = qs.filter(kimga=PlatformaElon.Kimga.HAMMA)
    t = til.xodim_tili(xodim)
    return [{'kalit': f'elon-{e.id}', 'tur': 'elon', 'soni': 1, 'matn': elon_matni(e, t), 'vaqt': e.yaratilgan}
            for e in qs.order_by('-id')[:5]]
