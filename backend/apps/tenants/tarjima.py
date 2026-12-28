"""Server xabarlari ruscha (docs/TIL_TZ.md, 3-bosqich) va chop hujjatlari (4-bosqich).

Kod o'zbekcha yoziladi va tarjima uchun o'zgarmaydi: javob ketishidan oldin `TilliJSONRenderer` matnlarni xodim
tiliga o'giradi. Til — xodim profilidagi til (`Xodim.til`), bo'sh bo'lsa qurilma tili (`X-Til` sarlavhasi), bo'lmasa
o'zbekcha. Yadro — Akademiya bilan umumiy (`apps/akademiya/tarjima.py`): kalit — o'zbekcha satrning o'zi, f-satr
andozaga aylanadi, tarjimasi yo'q satr o'zbekcha qoladi.

Qamrov: xato javoblari (4xx/5xx) — hamma matn; muvaffaqiyatli javob — faqat xabar kalitlari (`XABAR_KALITLARI`):
ro'yxatlardagi nom, izoh kabi foydalanuvchi kiritgan ma'lumot (`MALUMOT_KALITLARI` ham) o'zgarmaydi, kod qiymatlari va frontend o'zi o'giradigan
hisobot nomlari (Hisobotlar.jsx → `hMatn`) ham. Akademiya javoblari o'z tarjimasiga ega — bu yerda tegilmaydi.

Lug'at — `ru/` papkasi: har manba fayl o'z faylida (`ru/orders_rental.py` → `RU = {...}`).
Nazorat: `python manage.py server_tarjima` — qaysi satrlar tarjima qilinmagani.
"""
import importlib
import pkgutil
import re
from functools import lru_cache
from pathlib import Path

from rest_framework.renderers import JSONRenderer

from apps.akademiya import tarjima as yadro

TILLAR = yadro.TILLAR
ILOVALAR = Path(__file__).parents[1]  # apps/
# Tarjima qilinadigan ilovalar. notify dan — API, bot va Mini App matnlari (5-bosqich: qabul qiluvchining tilida,
# apps/notify/til.py). AI agent (`agent.py`) o'z tilini o'zi tanlaydi — ko'rsatmalari lug'atga kirmaydi; platforma
# egasiga boradigan matnlar (`egaga.py`, `yurak.py`) o'zbekcha qoladi.
ILOVA_NOMLARI = ('bookings', 'cash', 'catalog', 'finance', 'orders', 'tenants')
NOTIFY_FAYLLARI = ('views.py', 'sms.py', 'telegram.py', 'services.py', 'bot_menyu.py', 'bot_pul.py', 'haftalik.py', 'yordam.py',
                   'miniilova.py', 'ilova_malumot.py', 'management/commands/telegram_bot.py',
                   'management/commands/eslatmalarni_yuborish.py', 'management/commands/kunlik_hisobot.py')
# Muvaffaqiyatli javobda tarjima qilinadigan kalitlar — server yozgan xabarlar. `izoh` va `sabab` bu yerda yo'q: ular
# deyarli hamma joyda xodim yozgan matn (to'lov, xarajat, mijoz izohi) — tahrir oynasida ruschasi ko'rinib, saqlanganda
# bazaga ruscha yozilib qolardi (hisobot izohlarini frontend `hMatn` bilan o'zi o'giradi)
XABAR_KALITLARI = frozenset({'detail', 'xabar', 'ogohlantirish', 'ogohlantirishlar', 'matn', 'xatolar',
                             'non_field_errors'})
# Muvaffaqiyatli javobda ichiga umuman tegilmaydigan kalitlar: salon o'zi yozadigan va tahrirlaydigan matn (`matn` kaliti
# bo'lsa ham). Xato javobida (masalan, band to'ldirilmagan) — xabar sifatida o'giriladi.
MALUMOT_KALITLARI = frozenset({'shartnoma_bandlari'})


def _manba_mi(f):
    nom = f.name
    if nom.startswith('test') or nom in ('admin.py', 'apps.py', '__init__.py') or nom == 'tarjima.py':
        return False
    qismlar = f.relative_to(ILOVALAR).parts
    return not ({'migrations', 'management', 'ru', '__pycache__'} & set(qismlar))


def manbalar():
    fayllar = [f for nom in ILOVA_NOMLARI for f in sorted((ILOVALAR / nom).rglob('*.py')) if _manba_mi(f)]
    return fayllar + [ILOVALAR / 'notify' / n for n in NOTIFY_FAYLLARI]


def fayl_kaliti(f):
    """`apps/orders/rental.py` → `orders_rental` (lug'at fayli nomi)."""
    return '_'.join(f.relative_to(ILOVALAR).with_suffix('').parts)


@lru_cache(maxsize=1)
def lugat():
    from . import ru
    jami = {}
    for m in pkgutil.iter_modules(ru.__path__):
        jami.update(getattr(importlib.import_module(f'{ru.__name__}.{m.name}'), 'RU', {}))
    return jami


@lru_cache(maxsize=1)
def _andozalar():
    """Andozalar birinchi ikki harfi bo'yicha guruhlangan: har satr faqat o'ziga mos boshlanadigan (va qiymat bilan
    boshlanadigan) andozalar bilan solishtiriladi — ro'yxat javoblarida yuzlab andozani aylanib chiqmaslik uchun."""
    hammasi = yadro.andozalar_yasash(manbalar(), lugat())
    bosh, ochiq = {}, []
    for i, (naqsh, kalit, joylar) in enumerate(hammasi):
        birinchi = yadro._JOY.split(kalit)[0]
        if len(birinchi) >= 2:
            bosh.setdefault(birinchi[:2], []).append((i, naqsh, kalit, joylar))
        else:
            ochiq.append((i, naqsh, kalit, joylar))
    return bosh, ochiq


@lru_cache(maxsize=1)
def _orqa_havolali():
    """`re.sub` bilan yasalgan xabarlar (kiritish.py: «Qiymat \\1 dan …»): kalitda `\\1` — qiymat joyi."""
    natija = []
    for kalit, ru in lugat().items():
        if '\\1' in kalit:
            naqsh = '(.*?)'.join(re.escape(b) for b in kalit.split('\\1'))
            natija.append((re.compile(r'\A' + naqsh + r'\Z', re.S), ru))
    return natija


def satr(s, tor=False):
    """Bitta satr ruschaga: lug'atda — tarjimasi, andozaga tushsa — qiymatlari bilan, aks holda o'zgarmaydi.
    `tor` — keng andozalarsiz (bitta so'z + erkin joy): xodim yozgan sabab/izoh qiymati uchun (723)."""
    if not s or not isinstance(s, str):
        return s
    ru = lugat()
    if s in ru:
        return ru[s]
    for naqsh, tarjimasi in _orqa_havolali():
        m = naqsh.match(s)
        if m:
            return tarjimasi.replace('\\1', m.group(1))
    bosh, ochiq = _andozalar()
    nomzod = sorted(bosh.get(s[:2], []) + ochiq, key=lambda x: x[0])  # uzunroq andoza oldin (asl tartib)
    if tor:
        nomzod = [x for x in nomzod if not yadro.keng(x[2])]
    return yadro.satr_tarjima(s, ru, [x[1:] for x in nomzod], satr, erkin=_erkin)


def _erkin(q):
    return satr(q, tor=True)


def qil(data, til, hammasi=True, tegilmaydi=frozenset()):
    """Javob ma'lumoti so'ralgan tilda: `hammasi` — barcha matnlar, aks holda faqat `XABAR_KALITLARI` ostidagilar.
    `tegilmaydi` kalitlari ostidagi qism (masalan, hujjatdagi mijoz rekvizitlari) o'zgarmaydi."""
    if til != 'ru':
        return data

    def yur(x, ochiq):
        if isinstance(x, str):
            return satr(x) if ochiq else x
        if isinstance(x, list):
            return [yur(i, ochiq) for i in x]
        if isinstance(x, dict):
            return {k: v if k in tegilmaydi or (not hammasi and k in MALUMOT_KALITLARI)
                    else yur(v, ochiq or k in XABAR_KALITLARI) for k, v in x.items()}
        return x
    return yur(data, hammasi)


def javob_tili(request):
    """Xodim profilidagi til; bo'sh bo'lsa (yoki xodim kirmagan bo'lsa) — qurilma tili (`X-Til`), aks holda o'zbekcha."""
    foydalanuvchi = getattr(request, '_user', None)  # DRF autentifikatsiya qilgan bo'lsa; qayta tekshirtirmaymiz
    til = getattr(foydalanuvchi, 'til', '')
    return til if til in TILLAR else yadro.sorov_tili(request)


class TilliJSONRenderer(JSONRenderer):
    """JSON javobni xodim tiliga o'girib beradi (3-bosqich). View `javob.til_tayyor = True` qo'ysa (masalan, chop
    hujjati o'z tilida — zakaz tanlagan til) — tegilmaydi."""

    def render(self, data, accepted_media_type=None, renderer_context=None):
        ctx = renderer_context or {}
        request, javob = ctx.get('request'), ctx.get('response')
        if (data is not None and request is not None and javob is not None and not getattr(javob, 'til_tayyor', False)
                and not request.path.startswith('/api/akademiya/')):
            til = javob_tili(request)
            if til != 'uz':
                data = qil(data, til, hammasi=javob.status_code >= 400)
        return super().render(data, accepted_media_type, renderer_context)
