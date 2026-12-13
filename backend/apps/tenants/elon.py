"""Platforma egasining e'lonlari (yangiliklar): salon xodimlarining qo'ng'iroqchasida va Telegram botida.

Egasi (2026-12-07): «adminga shunga o'xshagan yangiliklarni salon bildirishnomalariga va telegram botlarga yuborish
funksiyasi kerak». E'lon bir marta yoziladi:
- qo'ng'iroqcha (`/api/bildirishnomalar/`) uni `KORINADI_KUN` kun ko'rsatadi; xodim ochgach qurilmada «ko'rildi» bo'ladi;
- Telegram — bot ulangan har bir xodimga navbat orqali (`Xabar`, `darhol=False`): ko'p salonga birdan yuborilganda so'rov
  Telegramni kutmaydi, bot jarayoni limitga qarab yuboradi; xodimning tinch vaqti hurmat qilinadi.
Matn xodim profilidagi tilda: ruschasi kiritilmagan bo'lsa — o'zbekchasi.
Rasm ixtiyoriy (egasi, 2026-12-11): Telegramda rasm, matn uning ostida; qo'ng'iroqchadagi oynada ham ko'rinadi.
"""
import base64
import binascii
import io
from datetime import timedelta

from django.core.files.base import ContentFile
from django.db import transaction
from django.utils import timezone
from PIL import Image, ImageOps

from .models import PlatformaElon, Salon, Xodim

KORINADI_KUN = 14
TUR = 'platforma_elon'
SARLAVHA = {'uz': '📢 Libosa yangiligi', 'ru': '📢 Новости Libosa'}
RASMLI_MATN = 900     # Telegram rasm izohi 1024 belgigacha: sarlavha bilan sig'sin
RASM_OLCHAM = 1600    # uzun tomoni, px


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


def rasm_manzili(e):
    return e.rasm.url if e.rasm else ''


def rasm_tayyorla(data_url):
    """Brauzerdan kelgan `data:image/...;base64,...` → tekshirilgan, kichraytirilgan JPEG (ContentFile)."""
    from apps.catalog.rasm import ochish
    from apps.catalog.services import KatalogXatosi

    sarlavha, _, b64 = (data_url or '').partition(',')
    if not sarlavha.startswith('data:image/') or ';base64' not in sarlavha:
        raise ElonXatosi("Rasm o'qilmadi — qaytadan tanlang.")
    try:
        mazmun = base64.b64decode(b64, validate=True)
    except (binascii.Error, ValueError) as x:
        raise ElonXatosi("Rasm o'qilmadi — qaytadan tanlang.") from x
    try:
        img = ImageOps.exif_transpose(ochish(ContentFile(mazmun))).convert('RGB')
    except KatalogXatosi as x:
        raise ElonXatosi(str(x)) from x
    img.thumbnail((RASM_OLCHAM, RASM_OLCHAM), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, 'JPEG', quality=85, optimize=True)
    return ContentFile(buf.getvalue(), name='elon.jpg')


def elon_json(e):
    return {'id': e.id, 'matn': e.matn, 'matn_ru': e.matn_ru, 'kimga': e.kimga, 'salon_id': e.salon_id,
            'salon_nomi': e.salon.nomi if e.salon_id else '', 'telegram': e.telegram, 'telegram_soni': e.telegram_soni,
            'rasm': rasm_manzili(e),
            'yaratilgan': e.yaratilgan, 'kim': e.kim}


def elon_yubor(d, kim=''):
    """`d`: matn, matn_ru?, kimga, salon_id?, telegram, rasm? (data URL). Qaytaradi: (e'lon, oluvchi xodimlar soni)."""
    from apps.notify import services, til

    matn = (d.get('matn') or '').strip()
    if not matn:
        raise ElonXatosi("E'lon matni bo'sh.")
    salon_id = d.get('salon_id') or None
    if salon_id and not ishlayotgan_salonlar().filter(id=salon_id).exists():
        raise ElonXatosi('Salon topilmadi yoki ishlamayapti.')
    rasm = rasm_tayyorla(d['rasm']) if d.get('rasm') else None
    if rasm and max(len(matn), len((d.get('matn_ru') or '').strip())) > RASMLI_MATN:
        raise ElonXatosi(f"Rasmli e'lon matni {RASMLI_MATN} belgidan oshmasin (Telegram rasm izohi chegarasi).")
    with transaction.atomic():
        e = PlatformaElon.objects.create(matn=matn, matn_ru=(d.get('matn_ru') or '').strip(), kim=kim,
                                         kimga=d.get('kimga') or PlatformaElon.Kimga.RAHBAR, salon_id=salon_id,
                                         telegram=bool(d.get('telegram', True)))
        if rasm:
            e.rasm.save(rasm.name, rasm, save=True)
        xodimlar = list(_xodimlar(e))
        soni = 0
        if e.telegram:
            for x in xodimlar:
                if not x.telegram_id:
                    continue  # bot ulanmagan — e'lon qo'ng'iroqchada baribir ko'rinadi
                t = til.xodim_tili(x)
                if services.xabar_yoz(x, TUR, f'{SARLAVHA[t]}\n\n{elon_matni(e, t)}', kalit=f'elon-{e.id}', darhol=False,
                                      rasm=e.rasm.name or ''):
                    soni += 1
            e.telegram_soni = soni
            e.save(update_fields=['telegram_soni'])
    return e, len(xodimlar)


def elon_ochir(elon_id):
    """Qo'ng'iroqchadan olib tashlaydi; Telegramga hali ketmagan navbatdagi xabarlar ham o'chadi (ketganlari qoladi)."""
    from apps.notify.models import Xabar

    with transaction.atomic():
        e = PlatformaElon.objects.filter(id=elon_id).first()
        if not e:
            raise ElonXatosi("E'lon topilmadi.")
        rasm = e.rasm.name
        e.delete()
        Xabar.objects.filter(tur=TUR, kalit=f'elon-{elon_id}', holat=Xabar.Holat.KUTILMOQDA).delete()
        if rasm:  # Telegramga ketganlari o'z nusxasini saqlaydi; navbatdagilari yuqorida o'chdi
            from django.core.files.storage import default_storage
            transaction.on_commit(lambda: default_storage.delete(rasm))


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
    return [{'kalit': f'elon-{e.id}', 'tur': 'elon', 'soni': 1, 'matn': elon_matni(e, t), 'vaqt': e.yaratilgan,
             'rasm': rasm_manzili(e)}
            for e in qs.order_by('-id')[:5]]
