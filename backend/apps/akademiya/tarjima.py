"""Akademiya matnlari ruscha (docs/TIL_TZ.md, 6-bosqich).

Dars fayllari o'zbekcha yoziladi va tarjima uchun o'zgarmaydi: javob o'quvchiga ketishidan oldin shu yerda tarjima
qilinadi (`qil`). Kalit — o'zbekcha satrning o'zi. f-satr andozaga aylanadi: `f"{sana_matni(dan)} kuni keling"` →
kalit `"{sana_matni(dan)} kuni keling"`, ruschasida o'sha `{…}` joylar turadi (tartibi boshqa bo'lishi mumkin); joyga
tushgan qiymat ham tarjima qilinadi (sana, summa, ichki f-satr). Tarjimasi yo'q satr o'zbekcha qoladi — o'zbekcha
asosiy til va zaxira.

Lug'at — `ru/` papkasi: har dars o'z faylida (`ru/s1.py` → `RU = {...}`), umumiy matnlar `ru/umumiy.py` da.
Nazorat: `python manage.py akademiya_tarjima` — qaysi satrlar tarjima qilinmagani.
"""
import ast
import importlib
import pkgutil
import re
from functools import lru_cache
from pathlib import Path

PAPKA = Path(__file__).parent
TILLAR = ('uz', 'ru')
# Ekrandagi element ta'rifi (nishon) va kutilgan yozuv — ilova matni bilan solishtiriladi; ilova tilini frontend biladi
# (yoritgich.js o'zi tarjima qiladi), shuning uchun bu yerda tegilmaydi
TEGILMAYDI = {'nishon', 'muqobil', 'tayyor', 'kutilgan', 'kod', 'kalit', 'amal', 'id', 'token', 'rol', 'yonalish', 'tur',
              'kassa_rejimi', 'havola'}

OYLAR = ['yanvar', 'fevral', 'mart', 'aprel', 'may', 'iyun', 'iyul', 'avgust', 'sentabr', 'oktabr', 'noyabr', 'dekabr']
OYLAR_RU = ['января', 'февраля', 'марта', 'апреля', 'мая', 'июня', 'июля', 'августа', 'сентября', 'октября', 'ноября',
            'декабря']
HAFTA = ['dushanba', 'seshanba', 'chorshanba', 'payshanba', 'juma', 'shanba', 'yakshanba']
HAFTA_RU = ['понедельник', 'вторник', 'среда', 'четверг', 'пятница', 'суббота', 'воскресенье']
_SANA = re.compile(r'(\d{1,2})-(%s)(?: \((%s)\))?' % ('|'.join(OYLAR), '|'.join(HAFTA)))
_SOM = re.compile(r"^(-?[\d ]+) so'm$")
_JOY = re.compile(r'\{[^{}]+\}')
# (723) Xodim yozgan matn tushishi mumkin bo'lgan joylar (sabab, izoh): qiymati keng andozalarsiz o'giriladi. Keng andoza —
# bitta so'z + erkin joy (jurnal uchun: 'mijoz {m.telefon}', 'narx {eski}'): xodim matni shu so'z bilan boshlansa bo'lak-bo'lak
# buzilardi («mijoz so'radi» → «клиент so'radi»). Tizimning o'z izohi (««Kuz» xaridi (3 ta libos)», «… kassadan pulni oldi»)
# to'liq andozasi bilan avvalgidek o'giriladi
_ERKIN = re.compile(r'\{(?:[\w()]+\.)*(?:sabab|izoh|\w+_izohi)(?:\.strip\(\))?\}')
# Hech o'girilmaydigan joylar: odam ismi va salonning o'z nomlari (`{_xom(…)}` — orders/tarix_matni.py: libos, aksessuar,
# xizmat, promokod nomi): lug'at so'zi bo'lsa ham («Toj» aksessuari «Корона», «Rahbar» ismli xodim «Руководитель» bo'lmasin)
_ISM = re.compile(r'\{(?:[\w()]+\.)*(?:ism|fio)\}')
_XOM = re.compile(_ISM.pattern + r'|\{_xom\(.+\)\}')
_SOZ = re.compile(r"[^\W\d_][\w'‘ʻ]*")


@lru_cache(maxsize=None)
def keng(kalit):
    return len(_SOZ.findall(_JOY.sub(' ', kalit))) <= 1


def sorov_tili(request):
    """So'rov tili: frontend har so'rovga `X-Til` qo'yadi (ilova tili). Bo'lmasa — o'zbekcha."""
    til = (request.headers.get('X-Til') or '').strip().lower()
    return til if til in TILLAR else 'uz'


def manbalar():
    return sorted((PAPKA / 'darslar').glob('*.py')) + [PAPKA / 'services.py', PAPKA / 'views.py']


@lru_cache(maxsize=1)
def lugat():
    """`ru/` dagi barcha fayllarning `RU` lug'atlari bitta lug'atga."""
    from . import ru
    jami = {}
    for m in pkgutil.iter_modules(ru.__path__):
        jami.update(getattr(importlib.import_module(f'{ru.__name__}.{m.name}'), 'RU', {}))
    return jami


def andoza_kaliti(n):
    """f-satr (ast.JoinedStr) → kalit: matn bo'laklari o'z holicha, qiymatlar `{ifoda}` bo'lib. Ichida `{` yoki `}` belgisi
    bor matnli f-satr andoza bo'lmaydi (joy bilan adashadi) — None."""
    qism = []
    for v in n.values:
        if isinstance(v, ast.Constant):
            if '{' in v.value or '}' in v.value:
                return None
            qism.append(v.value)
        else:
            ifoda = ast.unparse(v.value)
            if v.format_spec is not None:
                ifoda += ':' + ''.join(x.value for x in v.format_spec.values if isinstance(x, ast.Constant))
            qism.append('{' + ifoda + '}')
    return ''.join(qism)


def andozalar_yasash(fayllar, ru):
    """Manba fayllaridagi tarjimasi bor f-satrlar: (regex, kalit, joylar) ro'yxati. Uzunroq (aniqroq) andoza oldin.
    Server xabarlari (apps/tenants/tarjima.py) ham shu yadrodan foydalanadi."""
    natija = {}
    for fayl in fayllar:
        for n in ast.walk(ast.parse(fayl.read_text(encoding='utf-8'))):
            if not isinstance(n, ast.JoinedStr):
                continue
            k = andoza_kaliti(n)
            if not k or k not in ru or k in natija:
                continue
            joylar = _JOY.findall(k)
            bolaklar = _JOY.split(k)
            if not any(re.search(r'[A-Za-z]', b) for b in bolaklar):
                continue  # faqat qiymatlardan iborat («{a} · {b}») — tarjimaga arzimaydi
            naqsh = '(.*?)'.join(re.escape(b) for b in bolaklar)
            natija[k] = (re.compile(r'\A' + naqsh + r'\Z', re.S), joylar)
    return sorted(((r, k, j) for k, (r, j) in natija.items()), key=lambda x: -len(x[1]))


@lru_cache(maxsize=1)
def andozalar():
    return andozalar_yasash(manbalar(), lugat())


def _sana(m):
    kun, oy, hafta = m.group(1), m.group(2), m.group(3)
    s = f'{kun} {OYLAR_RU[OYLAR.index(oy)]}'
    return f'{s} ({HAFTA_RU[HAFTA.index(hafta)]})' if hafta else s


def satr_tarjima(s, ru, andozalar_ruyxati, ichki, erkin=None, bolinmas=None):
    """Bitta satr: lug'atda — tarjimasi; andozaga tushsa — ruscha andoza qiymatlari bilan (qiymatlar `ichki` bilan
    o'giriladi); aks holda o'zgarmaydi. `erkin` — xodim matni tushishi mumkin bo'lgan joy (`_ERKIN`) qiymati uchun:
    keng andozalarsiz tarjima (berilmasa — faqat lug'atdagi aynan matn). `bolinmas` — ajratgich (« → »): andozaning o'zida
    bo'lmasa, uning qiymati ham shu ajratgichni yutmaydi (qator bo'laklarga bo'linib o'giriladi, notify/til.py `_qator`)."""
    if not s or not isinstance(s, str):
        return s
    if s in ru:
        return ru[s]
    m = _SOM.match(s)
    if m:
        return f'{m.group(1)} сум'
    if _SANA.fullmatch(s):
        return _SANA.sub(_sana, s)
    for naqsh, kalit, joylar in andozalar_ruyxati:
        m = naqsh.match(s)
        if m and bolinmas and bolinmas not in kalit and any(bolinmas in g for j, g in zip(joylar, m.groups())
                                                            if not _XOM.fullmatch(j)):
            continue
        # ismda «: » bo'lmaydi: qiymat bilan boshlanadigan andoza («{….ism} kassadan pulni oldi») oldidagi «Izoh: » ni ham ism
        # deb olib, uni o'girmay qoldirmasin — «Izoh: {…}» andozasi o'zi topiladi
        if m and any(': ' in g for j, g in zip(joylar, m.groups()) if _ISM.fullmatch(j)):
            continue
        if m:
            qiymat = {}
            for joy, q in zip(joylar, m.groups()):
                qiymat.setdefault(joy, q if _XOM.fullmatch(joy) else ((erkin or (lambda v: ru.get(v, v)))(q))
                                  if _ERKIN.fullmatch(joy) else ichki(q))
            return _JOY.sub(lambda x: qiymat.get(x.group(0), x.group(0)), ru[kalit])
    return s


def satr(s):
    """Bitta satr: lug'atda — tarjimasi; andozaga tushsa — ruscha andoza qiymatlari bilan; aks holda o'zgarmaydi."""
    if not s or not isinstance(s, str):
        return s
    return satr_tarjima(s, lugat(), andozalar(), satr)


def qil(data, til):
    """Javobdagi barcha matnlar (element ta'riflaridan tashqari) — so'ralgan tilda."""
    if til != 'ru':
        return data

    def yur(x):
        if isinstance(x, str):
            return satr(x)
        if isinstance(x, list):
            return [yur(i) for i in x]
        if isinstance(x, dict):
            return {k: (v if k in TEGILMAYDI else yur(v)) for k, v in x.items()}
        return x
    return yur(data)
