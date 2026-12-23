"""Telegram ichidagi «Libosa» ilovasi ko'rsatadigan ma'lumot: rahbarning «Bugun» va «To'lov», har xodimning «Sozlamalar»
ekranlari (frontend/src/tg/TgIlova.jsx). Kalitlar bir harfli — ilova shularni o'qiydi, o'zgartirilsa ikkala tomonda.
"""
import re

from django.utils import timezone


def bugun_malumot(salon, xodim_id=0, bugun=None):
    """«Bugun» ekrani: kun raqamlari (kunlik hisobot bilan bir manbadan)."""
    from .management.commands.kunlik_hisobot import kunlik_raqamlar
    bugun = bugun or timezone.localdate()
    r = kunlik_raqamlar(salon, bugun)
    return {'x': xodim_id, 's': salon.nomi[:40], 'd': f'{bugun:%d.%m.%Y}', 'v': f'{timezone.localtime():%H:%M}',
            't': r['tushum'], 'n': r['naqd'], 'u': [[nom[:16], s] for nom, s in r['naqdsiz']][:4],
            'r': r['qaytarilgan_pul'], 'y': r['yangi'], 'b': r['berilgan'], 'q': r['qaytgan'], 'f': r['farq'], 'o': r['ochiq'],
            'z': r['sanalmagan']}  # smena o'zi yopilgan, pul sanalmagan (335)


def sozlama_malumot(x):
    """«Sozlamalar» ekrani: xodimning joriy tanlovlari va tanlash mumkin bo'lgan qiymatlar."""
    from .services import ESLATMA_SOATLARI, MUHIM_TOIFALAR, TINCH_VAQTLAR, XABAR_GURUHLARI, bot_soz
    s = bot_soz(x)
    ochirilgan = set(x.bot_ochirilgan or [])
    return {'x': x.id, 's': x.salon.nomi[:40], 'e': s['eslatma'], 'h': list(ESLATMA_SOATLARI), 'p': s['primerka'],
            't': list(s['tinch']) if s['tinch'] else 0, 'tv': [list(v) for v in TINCH_VAQTLAR],
            'g': [[k, nom, k not in ochirilgan] for k, (nom, _, rollar) in XABAR_GURUHLARI.items() if x.rol in rollar],
            'm': [[k, nom, k in s['tinch_kutadi']] for k, (nom, _, rollar) in MUHIM_TOIFALAR.items() if x.rol in rollar],
            'z': s['maxfiy']}


# ---------- «To'lov» (rahbar): bank kartasi ko'rinishida ----------

_KARTA = re.compile(r'(?<!\d)(?:\d[ -]?){15}\d(?!\d)')
_ISM = re.compile(r"[A-Za-zА-Яа-яЁёЎўҚқҒғҲҳʻʼ'’`‘\-.]+")
_ISM_EMAS = {'karta', 'karta:', 'uzcard', 'humo', 'visa', 'mastercard', 'bank', 'raqam', 'raqami'}


def karta_ajrat(matn):
    """Ega kiritgan erkin to'lov matnidan: (karta raqami — faqat raqamlar, egasining ism-familiyasi, qolgan izoh).

    Ism — 2–4 so'zli, raqamsiz qator. Tanlash tartibi: «Karta egasi: …» / «Ism: …» deb belgilangan qator; bo'lmasa
    karta raqami turgan yoki unga qo'shni qator; boshqa joydagi qator («Click orqali to'lang») ism deb olinmaydi.
    Topilmasa '' — ilova karta raqamini ismsiz ko'rsatadi.
    """
    matn = (matn or '').strip()
    m = _KARTA.search(matn)
    if not m:
        return '', '', matn
    raqam = re.sub(r'\D', '', m.group())
    karta_qatori = matn[:m.start()].count('\n')
    qatorlar = (matn[:m.start()] + matn[m.end():]).split('\n')  # karta raqami qatoridan olib tashlandi

    def toza(q):  # «Uzcard», «Karta» kabi so'zlarsiz
        return ' '.join(s for s in q.split() if s.lower().rstrip(':') not in _ISM_EMAS)

    def ismmi(q):
        sozlar = q.split()
        return 2 <= len(sozlar) <= 4 and all(_ISM.fullmatch(s) for s in sozlar)
    # ustuvorlik: belgilangan qator, karta qatori, keyingi qator, oldingi qator (bo'sh qatorlar o'tkazib yuboriladi —
    # ega ko'pincha karta raqami va ism orasiga bo'sh qator qo'yadi)
    keyingi = next((i for i in range(karta_qatori + 1, len(qatorlar)) if qatorlar[i].strip()), None)
    oldingi = next((i for i in range(karta_qatori - 1, -1, -1) if qatorlar[i].strip()), None)
    qoshni = {i: u for i, u in ((oldingi, 3), (keyingi, 2), (karta_qatori, 1)) if i is not None}
    tanlov = None  # (ustuvorlik, qator raqami, ism)
    for i, qator in enumerate(qatorlar):
        q = qator.strip(' ,;-—–')
        belgi, _, keyin = q.partition(':')
        if keyin and re.search(r'egasi|ism|f\.?i\.?sh|name', belgi, re.I) and ismmi(toza(keyin)):
            nomzod = (0, i, toza(keyin))
        elif i in qoshni and ismmi(toza(keyin if keyin else q)):
            nomzod = (qoshni[i], i, toza(keyin if keyin else q))
        else:
            continue
        if tanlov is None or nomzod[0] < tanlov[0]:
            tanlov = nomzod
    qolgan = []
    for i, qator in enumerate(qatorlar):
        q = qator.strip(' ,;-—–')
        if tanlov and i == tanlov[1]:
            continue
        if q and q.lower().rstrip(':') not in _ISM_EMAS:  # «Karta:», «Uzcard» — kartaning o'zida ko'rinadi
            qolgan.append(q)
    return raqam, tanlov[2] if tanlov else '', '\n'.join(qolgan)


def tolov_malumot(x, malumot, oxirgi='', kutilmoqda=False):
    """«To'lov» ekrani. `malumot` — ega kiritgan to'lov matni; karta topilmasa matnning o'zi ko'rsatiladi."""
    from apps.tenants.models import Salon

    from .bot_menyu import obuna_holati_matni, tarif_qatori
    s = x.salon
    raqam, ism, qolgan = karta_ajrat(malumot)
    tarif = tarif_qatori(s.tarif) if s.tarif_id else ''
    return {'x': x.id, 's': s.nomi[:40], 'o': obuna_holati_matni(s), 'r': s.obuna_holati()[0] == Salon.Holat.FAQAT_KORISH,
            'n': tarif[:80], 'k': raqam, 'i': ism[:40], 'z': qolgan[:300], 'w': kutilmoqda, 'l': oxirgi[:80],
            **tarif_tanlovi(s)}


def tarif_tanlovi(s):
    """«Tarifni o'zgartirish»: boshqa faol tariflar (narx, premium, limit ogohlantirishi) va kuyadigan kunlar haqida."""
    from apps.tenants.obuna import limit_ogohlantirishi

    from .bot_menyu import _boshqa_tariflar, kuyish_ogohlantirishi
    return {'tf': [{'id': t.id, 'nomi': t.nomi, 'narx': t.oylik_narx, 'premium': t.brending, 'xl': t.xodim_limit,
                    'fl': t.filial_limit, 'og': limit_ogohlantirishi(s, t)} for t in _boshqa_tariflar(s)],
            'pr': bool(s.tarif_id and s.tarif.brending), 'ku': kuyish_ogohlantirishi(s)}
