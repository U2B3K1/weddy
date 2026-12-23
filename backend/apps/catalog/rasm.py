"""Libos rasmini standartlashtirish (7.3): 2:3 tik kadr, WebP, hajm chegarasi.

Shaffof joy oq fonga o'tadi; 2:3 ga sig'magan rasmning bo'sh chetlari esa rasmning o'z fonidan olingan rang bilan
to'ldiriladi (2026-12-03 dan, avval oq edi — to'q fonli rasm ustida oq tasma ko'rinardi)."""
import io
from statistics import median

from django.conf import settings
from django.core.files.base import ContentFile
from django.db import transaction
from PIL import Image, ImageChops, ImageOps, ImageStat

from .models import Aksessuar, Libos, Rasm
from .services import KatalogXatosi

KATTA = (800, 1200)    # libos kartasi
KICHIK = (300, 450)    # galereya
KATTA_MAKS = 300 * 1024
KICHIK_MAKS = 50 * 1024
RUXSAT = {'JPEG', 'PNG', 'WEBP'}
KENGAYTMA = {'JPEG': 'jpg', 'PNG': 'png', 'WEBP': 'webp'}  # asl nusxa kengaytmasi — tekshirilgan formatdan
NISBAT = 2 / 3
NISBAT_TOLERANTLIK = 0.12   # 2:3 dan shuncha farq qilsa «standart emas»
MIN_PIKSEL = (400, 600)     # bundan kichik rasm sifatsiz hisoblanadi
# Tik rasm 2:3 dan biroz farq qilsa (telefon/planshet kamerasi: 3:4 yoki 9:16), ortiqcha tomoni kesib 2:3 ga keltiriladi:
# kamerada olingan rasm ham standartga tushadi (egasi, 2026-12-08). Uzun tomonning ko'pi bilan shuncha ulushi kesiladi —
# 3:4 da en 11 %, 9:16 da bo'y 15.6 %; undan ko'p kesish (yotiq yoki juda ensiz rasm) libosni kesib qo'yardi.
KESISH_MAKS = 0.16


def boshqa_rasm_formatimi(fayl):
    """Fayl boshi tanish, lekin ruxsat etilmagan rasm formatiga o'xshaydimi (GIF, BMP, TIFF, HEIC/AVIF). Dekoder ishga
    tushirilmaydi — faqat birinchi baytlar: foydalanuvchiga «rasm emas» o'rniga «faqat JPEG, PNG, WebP» deyish uchun."""
    fayl.seek(0)
    bosh = fayl.read(16)
    fayl.seek(0)
    return bosh[:4] in (b'GIF8', b'II*\x00', b'MM\x00*') or bosh[:2] == b'BM' or bosh[4:8] == b'ftyp'


def ochish(fayl):
    """Faylni xavfsiz ochadi: format, hajm va piksel soni tekshiriladi."""
    if fayl.size > settings.RASM_MAKS_BAYT:
        raise KatalogXatosi(f'Rasm {settings.RASM_MAKS_BAYT // 1024 // 1024} MB dan katta.')
    try:
        img = Image.open(fayl, formats=tuple(RUXSAT))  # boshqa format dekoderlari umuman ishga tushmaydi
        # Pillow chegaradan 2 baravargacha kattasida faqat ogohlantiradi — o'lcham ochishdan (dekodlashdan) oldin
        # o'zimiz tekshiramiz; global Image.MAX_IMAGE_PIXELS o'zgartirilmaydi
        if img.width * img.height > settings.RASM_MAKS_PIKSEL:
            raise KatalogXatosi('Rasm piksel soni juda katta.')
        img.verify()          # buzilgan fayllarni ushlaydi
        fayl.seek(0)
        img = Image.open(fayl, formats=tuple(RUXSAT))
        formati = img.format
        img.load()
    except (OSError, Image.DecompressionBombError, SyntaxError):
        if boshqa_rasm_formatimi(fayl):  # Image.open faqat ruxsat etilgan formatlarni taniydi
            raise KatalogXatosi('Faqat JPEG, PNG yoki WebP rasm qabul qilinadi.')
        raise KatalogXatosi('Fayl rasm emas yoki buzilgan.')
    if formati not in RUXSAT:
        raise KatalogXatosi('Faqat JPEG, PNG yoki WebP rasm qabul qilinadi.')
    return img


def _oq_fonda(img):
    """Shaffoflikni oq fonga o'tkazadi, EXIF burilishni qo'llaydi (telefon rasmi yon tomonga yotmasligi uchun)."""
    img = ImageOps.exif_transpose(img)
    if img.mode in ('RGBA', 'LA') or (img.mode == 'P' and 'transparency' in img.info):
        rgba = img.convert('RGBA')
        fon = Image.new('RGB', rgba.size, 'white')
        fon.paste(rgba, mask=rgba.split()[-1])
        return fon
    return img.convert('RGB')


def _sigdir(img, olcham):
    """Nisbatni saqlab `olcham` ichiga sig'diradi (kattalashtirmaydi) — nusxa qaytaradi."""
    img = img.copy()
    img.thumbnail(olcham, Image.LANCZOS)
    return img


def _chet(img, yon):
    """Rasm chetidagi ingichka tasma (~2 %)."""
    w, h = img.size
    q = max(1, min(w, h) // 50)
    return img.crop({'tepa': (0, 0, w, q), 'past': (0, h - q, w, h), 'chap': (0, 0, q, h), 'ong': (w - q, 0, w, h)}[yon])


def _uchlari(tasma):
    """Tasmaning ikki uchi (har biri ~10 %) bitta rasmda: rasm burchaklari odatda fon — libos o'rtada turadi."""
    w, h = tasma.size
    if w >= h:
        e = max(1, w // 10)
        u = Image.new('RGB', (2 * e, h))
        u.paste(tasma.crop((0, 0, e, h)), (0, 0))
        u.paste(tasma.crop((w - e, 0, w, h)), (e, 0))
    else:
        e = max(1, h // 10)
        u = Image.new('RGB', (w, 2 * e))
        u.paste(tasma.crop((0, 0, w, e)), (0, 0))
        u.paste(tasma.crop((0, h - e, w, h)), (0, e))
    return u


def _median(img):
    return tuple(int(v) for v in ImageStat.Stat(img).median)


def _bosh_joy_ranglari(img):
    """Har tomondagi bo'sh joy rangi. Chet bir xil bo'lsa (o'rtasi uchlari bilan bir rangda) — o'sha chet rangi. Chetga
    libos yoki bosh tegib tursa (o'rtasi boshqa rangda: qora pol ustida oq etak) — rasmning umumiy foni, ya'ni bir xil
    chetlar rangi; aks holda chetning o'rtacha rangi rasmda yo'q kulrang tasma bo'lib qolardi."""
    ranglar, bir_xil = {}, {}
    for yon in ('tepa', 'past', 'chap', 'ong'):
        tasma = _chet(img, yon)
        ranglar[yon] = _median(tasma)
        bir_xil[yon] = max(abs(a - b) for a, b in zip(ranglar[yon], _median(_uchlari(tasma)))) <= 40
    tayanch = [r for yon, r in ranglar.items() if bir_xil[yon]] or list(ranglar.values())
    fon = tuple(int(median(r[i] for r in tayanch)) for i in range(3))
    return {yon: ranglar[yon] if bir_xil[yon] else fon for yon in ranglar}


def _kadrlash(img, olcham):
    """Rasmni nisbatini saqlab sig'dirib, 2:3 kanvas markaziga qo'yadi. Ortiqcha joy (tepa-past yoki yonlar) rasmning
    o'sha tomondagi foni rangida: to'q fonli rasm ustida oq tasma qolmaydi (egasi, 2026-12-03 — Dashboard plitkasida
    rasm tepasida oq tasma ko'rinardi). Oq fonli rasmda — avvalgidek oq."""
    img = _sigdir(img, olcham)
    kw, kh = olcham
    x, y = (kw - img.width) // 2, (kh - img.height) // 2
    kanvas = Image.new('RGB', olcham, 'white')
    if img.size != olcham:
        rang = _bosh_joy_ranglari(img)
        # har chet alohida: toq farqda pastki/o'ng chet 1 px qalinroq, yaxlitlashdan x yoki y 0 bo'lsa ham
        # (masalan 1000×1501 → 799×1200) o'sha 1 px oq chiziq bo'lib qolmasin
        past, ong = kh - y - img.height, kw - x - img.width
        if y:       # tepa va past — butun en bo'ylab
            kanvas.paste(rang['tepa'], (0, 0, kw, y))
        if past:
            kanvas.paste(rang['past'], (0, y + img.height, kw, kh))
        if x:       # yonlar — rasm bo'yi oralig'ida (kichik rasmda burchaklar tepa-past rangida qoladi)
            kanvas.paste(rang['chap'], (0, y, x, y + img.height))
        if ong:
            kanvas.paste(rang['ong'], (x + img.width, y, kw, y + img.height))
    kanvas.paste(img, (x, y))
    return kanvas


def _mazmun_chegarasi(img):
    """Rasmdagi libos (fondan farqli qism) chegarasi — kichraytirilgan nusxada, asl o'lchamga qaytarib. Fon bir xil
    bo'lmasa (topib bo'lmasa) None."""
    kichik = _sigdir(img, (240, 240))
    fon = _bosh_joy_ranglari(kichik)
    ranglar = list(fon.values())
    asos = tuple(int(median(r[i] for r in ranglar)) for i in range(3))
    farq = ImageChops.difference(kichik, Image.new('RGB', kichik.size, asos)).convert('L').point(lambda v: 255 if v > 40 else 0)
    quti = farq.getbbox()
    if not quti:
        return None
    kx, ky = img.width / kichik.width, img.height / kichik.height
    return (quti[0] * kx, quti[1] * ky, quti[2] * kx, quti[3] * ky)


def _oyna_boshi(uzunlik, oyna, a, b):
    """[0, uzunlik] ichida `oyna` uzunlikdagi kesmaning boshi: mazmun [a, b] markazida, chegaradan chiqmaydi."""
    return int(round(min(max((a + b) / 2 - oyna / 2, 0), uzunlik - oyna)))


def ikki_uchga_kes(img):
    """Tik rasm 2:3 ga yaqin bo'lsa, ortiqcha tomonini kesib aniq 2:3 qiladi; kesish joyi libos turgan joyga qarab
    (libos o'rtada bo'lmasa ham kesilib qolmaydi). Yotiq, juda ensiz yoki allaqachon 2:3 rasm o'zgarmaydi."""
    w, h = img.size
    if w >= h:
        return img
    if w * 3 > h * 2:                       # 3:4 kabi — en ortiqcha
        yangi_w = h * 2 // 3
        if yangi_w == w or (w - yangi_w) / w > KESISH_MAKS:
            return img
        quti = _mazmun_chegarasi(img) or (0, 0, w, h)
        x = _oyna_boshi(w, yangi_w, quti[0], quti[2])
        return img.crop((x, 0, x + yangi_w, h))
    yangi_h = w * 3 // 2                     # 9:16 kabi — bo'y ortiqcha
    if yangi_h == h or (h - yangi_h) / h > KESISH_MAKS:
        return img
    quti = _mazmun_chegarasi(img) or (0, 0, w, h)
    y = _oyna_boshi(h, yangi_h, quti[1], quti[3])
    return img.crop((0, y, w, y + yangi_h))


def bosh_joyi_bor(img):
    """Kadrlashda bo'sh chet qoladimi (rasm 2:3 kanvasni to'liq egallamaydimi) — katta yoki kichik nusxada."""
    return any(_sigdir(img, o).size != o for o in (KATTA, KICHIK))


def _webp(img, maks_bayt):
    """Sifatni pasaytirib, maksimal hajmga tushiradi."""
    for sifat in (85, 78, 70, 62, 54, 46, 38, 30):
        buf = io.BytesIO()
        img.save(buf, 'WEBP', quality=sifat, method=6)
        if buf.tell() <= maks_bayt:
            return buf.getvalue()
    return buf.getvalue()


def standartmi(img):
    """Standart sharoitda olinganmi: tik 2:3 nisbat va yetarli piksel (7.3)."""
    w, h = img.size
    return (abs(w / h - NISBAT) / NISBAT <= NISBAT_TOLERANTLIK
            and w >= MIN_PIKSEL[0] and h >= MIN_PIKSEL[1])


def qayta_ishla(fayl):
    """(katta_bytes, kichik_bytes, standart) qaytaradi."""
    oq = ikki_uchga_kes(_oq_fonda(ochish(fayl)))   # _oq_fonda EXIF burilishni ham qo'llaydi
    standart = standartmi(oq)
    return (_webp(_kadrlash(oq, KATTA), KATTA_MAKS),
            _webp(_kadrlash(oq, KICHIK), KICHIK_MAKS), standart)


@transaction.atomic
def rasm_yuklash(*, salon, xodim, libos, fayl):
    libos = Libos.objects.select_for_update().get(id=libos.id, salon=salon)
    soni = libos.rasmlar.count()
    if soni >= settings.LIBOS_MAKS_RASM:
        raise KatalogXatosi(f'Bitta libosga {settings.LIBOS_MAKS_RASM} tadan ortiq rasm qo\'shib bo\'lmaydi.')
    katta, kichik, standart = qayta_ishla(fayl)
    # Kengaytma fayl nomidan emas, tekshirilgan formatdan olinadi: «rasm.html» deb nomlangan (ichida skript yashiringan)
    # rasm /media/ dan HTML sahifa bo'lib ochilmasin.
    fayl.seek(0)
    asl_kengaytma = KENGAYTMA[Image.open(fayl).format]
    fayl.seek(0)
    rasm = Rasm(salon=salon, libos=libos, standart=standart, tartib=soni, yuklagan=xodim)
    rasm.asl.save(f'asl.{asl_kengaytma}', ContentFile(fayl.read()), save=False)
    rasm.katta.save('katta.webp', ContentFile(katta), save=False)
    rasm.kichik.save('kichik.webp', ContentFile(kichik), save=False)
    rasm.save()
    return rasm


@transaction.atomic
def aksessuar_rasmi(*, salon, aksessuar, fayl):
    """Aksessuarning kartochka rasmi (libos rasmi kabi ishlov). Bitta rasm: yangisi eskisini almashtiradi."""
    a = Aksessuar.objects.select_for_update().get(id=aksessuar.id, salon=salon)
    katta, kichik, _ = qayta_ishla(fayl)
    eski = [f.name for f in (a.rasm, a.rasm_kichik) if f]
    a.rasm.save('katta.webp', ContentFile(katta), save=False)
    a.rasm_kichik.save('kichik.webp', ContentFile(kichik), save=False)
    a.save(update_fields=['rasm', 'rasm_kichik'])
    storage = a.rasm.storage
    transaction.on_commit(lambda: [storage.delete(n) for n in eski])  # faqat saqlangach eski fayllar o'chadi
    return a


@transaction.atomic
def aksessuar_rasmini_ochirish(*, salon, aksessuar):
    a = Aksessuar.objects.select_for_update().get(id=aksessuar.id, salon=salon)
    eski = [f.name for f in (a.rasm, a.rasm_kichik) if f]
    a.rasm, a.rasm_kichik = '', ''
    a.save(update_fields=['rasm', 'rasm_kichik'])
    storage = Aksessuar._meta.get_field('rasm').storage
    transaction.on_commit(lambda: [storage.delete(n) for n in eski])
    return a


def rasmni_ochirish(rasm):
    # fayllar diskdan ham olib tashlanadi (shaxsiy ma'lumot qolmasin), lekin faqat tranzaksiya saqlangach: keyingi qadam
    # (masalan, liboslarni ko'plab o'chirishda) yiqilsa yozuv qaytadi — fayli ham joyida qolishi kerak
    fayllar = [f.name for f in (rasm.asl, rasm.katta, rasm.kichik, rasm.fonsiz) if f]
    storage = Rasm._meta.get_field('asl').storage
    rasm.delete()
    transaction.on_commit(lambda: [storage.delete(n) for n in fayllar])
