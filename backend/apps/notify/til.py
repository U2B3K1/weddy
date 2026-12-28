"""Telegram bot va Mini App — qabul qiluvchining tilida (docs/TIL_TZ.md, 5-bosqich).

Kod o'zbekcha yoziladi va tarjima uchun o'zgarmaydi. Til — xodim profilidagi til (`Xodim.til`): 'ru' bo'lsa ruscha,
aks holda (bo'sh yoki 'uz') o'zbekcha — botda qurilma tanlovi yo'q, ulangan xodimning eski botdagi tili o'zgarmasin.
Lug'at va andozalar — server xabarlari bilan umumiy (`apps/tenants/tarjima.py`, `ru/notify_*.py`).

Uch yo'l:
- navbat (`services.xabar_yoz`) — matn yozilayotganda har bir qabul qiluvchining tiliga o'giriladi (TIL_TZ, 7-qoida):
  bitta `rahbarlarga` chaqiruvi ruscha rahbarga ruscha, o'zbekcha rahbarga o'zbekcha yozadi;
- bot javobi (tugma, buyruq, savol) — `suhbatda(chat_id)` ichida `telegram.api` o'sha chatga ketayotgan matnni (va
  tugma yozuvlarini) o'giradi; boshqa chatga (egaga, guruhga) ketayotganiga tegmaydi;
- to'g'ridan-to'g'ri yuborish (kirish kodi, Mini App) — `xodim_tili` / `chat_tili` bilan aniq.

Platforma egasi xodim emas — uning chati doim o'zbekcha. `callback_data` hech qachon o'zgarmaydi.
"""
import re
from contextlib import contextmanager
from contextvars import ContextVar
from functools import lru_cache

_SUHBAT = ContextVar('tg_suhbat', default=None)  # (chat_id, til) — bot shu chatning yangilanishini ishlayapti
# Matni o'giriladigan Bot API metodlari va maydonlari
MATNLI = {'sendMessage': 'text', 'editMessageText': 'text', 'editMessageCaption': 'caption',
          'answerCallbackQuery': 'text', 'sendPhoto': 'caption', 'sendDocument': 'caption'}


def xodim_tili(xodim):
    return 'ru' if getattr(xodim, 'til', '') == 'ru' else 'uz'


def profil_tili(chat_id):
    """Shu Telegram akkauntiga ulangan xodimning profilda tanlagan tili ('ru' / 'uz'); tanlamagan, ega yoki begona
    akkaunt — None. Bir necha salonga ulangan bo'lsa — tilini tanlagan birinchi xodimniki (salonlar nomi tartibida,
    `bot_menyu.xodimlar` bilan bir xil)."""
    if not chat_id:
        return None
    from apps.tenants.models import Salon, Xodim, platforma_sozlama
    if platforma_sozlama().telegram_chat_id == chat_id:
        return None
    tillar = (Xodim.objects.filter(telegram_id=chat_id, faol=True).exclude(salon__holat=Salon.Holat.BLOKLANGAN)
              .exclude(til='').order_by('salon__nomi').values_list('til', flat=True))
    t = next(iter(tillar), None)
    return None if t is None else ('ru' if t == 'ru' else 'uz')


def chat_tili(chat_id):
    """Shu Telegram akkauntining tili: profilda tanlagani, aks holda o'zbekcha (ega va begona akkaunt ham)."""
    return profil_tili(chat_id) or 'uz'


_BELGI = re.compile(r'(\W+?\s)(\S.*)', re.S)  # qator boshidagi belgi yoki emoji va bo'shliq: «✅ Kunlik hisobot»
_SONLI = re.compile(r'(.+?)( \(\d+\+?\):?)')  # ro'yxat sarlavhasi: «Bugun olib ketiladi (3):»


def _satr(s):
    """`tarjima.satr` ning o'zi, faqat andoza qiymatlari ham `_qator` bilan o'giriladi: «Shundan naqdsiz: {naqdsiz}»
    dagi «Terminal 300 000 so'm» kabi qiymat ham oxirgi choraga (`_somli`) yetib boradi."""
    from apps.akademiya import tarjima as yadro
    from apps.tenants import tarjima
    ru = tarjima.lugat()
    if s in ru:
        return ru[s]
    for naqsh, tarjimasi in tarjima._orqa_havolali():
        m = naqsh.match(s)
        if m:
            return tarjimasi.replace('\\1', m.group(1))
    bosh, ochiq = tarjima._andozalar()
    nomzod = sorted(bosh.get(s[:2], []) + ochiq, key=lambda x: x[0])
    return yadro.satr_tarjima(s, ru, [x[1:] for x in nomzod], _qator, erkin=tarjima._erkin, bolinmas=' → ')


_SUMMA = re.compile(r"(\d) so'm\b")
_NOMLI_SUMMA = re.compile(r"(.+?) (-?\d[\d ]* so'm)")


def _somli(q):
    """Oxirgi chora: qatordagi «N so'm» → «N сум»; «Terminal 300 000 so'm» kabi bo'lakda (vergul bilan ajratilgan) nom
    lug'atda bo'lsa — nom ham. Boshqa so'zlarga tegilmaydi (filial, libos nomi — salonning o'z ma'lumoti)."""
    def bolak(b):
        m = _NOMLI_SUMMA.fullmatch(b)
        if m and (nom := _satr(m.group(1))) != m.group(1):
            return f'{nom} {m.group(2)}'
        return b
    return _SUMMA.sub(r'\1 сум', ', '.join(bolak(b) for b in q.split(', ')))


def _qator(q):
    """Bitta qator: lug'atda yoki andozada — tarjimasi; aks holda bo'lak-bo'lak (faqat aniq kalitlar, so'z ichida emas):
    1) yig'ilgan xabar sarlavhasi («Yangi zakaz\\n» + …) — kalit oxirida (yoki boshida) yangi qator bilan;
    2) boshidagi belgi yoki emoji («✅ » + nom) — qolgani;
    3) «Nom: qiymat» yoki «Sarlavha · sana» — ikki tomoni alohida (sozlamalar ro'yxati, «Sotuvchi: Ali»);
    4) oxiri — summalar («N so'm» → «N сум»), `_somli`."""
    if not q.strip():
        return q
    t = _satr(q)
    if t != q:
        return t
    for oxiri in ('\n', '\n\n'):
        t = _satr(q + oxiri)
        if t != q + oxiri and t.endswith(oxiri):
            return t[:-len(oxiri)]
        t = _satr(oxiri + q)  # oldidan yangi qator bilan qo'shiladigan bo'lak: «{qanday}» = «\nQanday to'lash — …»
        if t != oxiri + q and t.startswith(oxiri):
            return t[len(oxiri):]
    m = _SONLI.fullmatch(q)
    if m:
        t = _qator(m.group(1))
        if t != m.group(1):
            return t + m.group(2)
    m = _BELGI.fullmatch(q)
    if m and re.search(r'[A-Za-z]', m.group(1)) is None:
        t = _qator(m.group(2))
        if t != m.group(2):
            return m.group(1) + t
    for ajratgich in ('; ', ' → '):  # (730) «A; B», «eski → yangi» (zakaz tarixi) — har bo'lak alohida
        if ajratgich in q:
            t = ajratgich.join(_qator(b) for b in q.split(ajratgich))
            if t != q:
                return t
    for ajratgich in (': ', ' · '):  # «Nom: qiymat», «Kunlik hisobot · 06.12.2026»
        if ajratgich in q:
            bosh, qolgan = q.split(ajratgich, 1)
            # (672) kalit ajratgich bilan boshlanishi mumkin: « · zakaz #{raqam} ({mijoz})» — avval shunday sinaladi
            qism = _satr(ajratgich + qolgan)
            t = (_qator(bosh) + qism if qism != ajratgich + qolgan
                 else f'{_qator(bosh)}{ajratgich}{_qator(qolgan)}')
            if t != q:
                return t
    # (672) yonma-yon ikki qiymat bitta bo'lakda: «500 000 so'm (zakaz #12)», «… (inkassatsiya)». Har chegarada faqat `_satr`
    # (rekursiyasiz) sinaladi, o'girilgan bo'lakdan keyin rekursiya faqat qolgan qismga — ko'p qavsli ro'yxatda (libos «Nomi (L-001)»,
    # 9 ta) har bo'linishni ikki tomonlama aylanib chiqish 16 soniya olardi. Ko'p qavsli qator (ro'yxat) — avvalgidek `_somli` ga
    for m in re.finditer(r' \(', q) if q.count(' (') <= 2 else ():
        if not m.start():
            continue
        bosh, dum = q[:m.start()], q[m.start():]
        if (t := _satr(bosh)) != bosh:
            return t + _qator(dum)
        if (t := _satr(dum)) != dum:
            return _somli(bosh) + t
    return _somli(q)


@lru_cache(maxsize=1)
def _kop_qatorli():
    """Ichida yangi qator bor andozalar (asl tartibda). Ko'p qatorli xabar butunligicha faqat shularga solishtiriladi:
    qiymat bilan boshlanadigan bir qatorli andoza («{nomlar} va yana {n} ta») butun xabarni bitta qiymat qilib yutib
    yubormasin (haftalik xulosa shunday buzilgan edi)."""
    from apps.tenants import tarjima
    bosh, ochiq = tarjima._andozalar()
    hammasi = sorted([x for guruh in bosh.values() for x in guruh] + ochiq, key=lambda x: x[0])
    return [x[1:] for x in hammasi if '\n' in x[2]]


def _butun(s):
    """Butun matn: bir qatorli — `_satr`; ko'p qatorli — lug'at kaliti yoki ko'p qatorli andoza. Andoza qiymatlari
    ham `matn` bilan (qatorma-qator) o'giriladi."""
    from apps.akademiya import tarjima as yadro
    from apps.tenants import tarjima
    if '\n' not in s.strip('\n'):
        return _satr(s)
    return yadro.satr_tarjima(s, tarjima.lugat(), _kop_qatorli(), lambda q: matn(q, 'ru'), erkin=tarjima._erkin)


def matn(s, til):
    """Xabar matni `til` da. Avval butun matn (bitta f-satr bo'lsa — andoza), bo'lmasa har qatori alohida: xabarlar
    ko'pincha qatorlardan yig'iladi ('\\n'.join). Tarjimasi yo'q qator o'zbekcha qoladi."""
    if til != 'ru' or not s or not isinstance(s, str):
        return s
    butun = _butun(s)
    if butun != s:
        return butun
    return '\n'.join(_qator(q) for q in s.split('\n'))


def tugmalar(t, til):
    """Inline tugmalar: faqat yozuvi (`text`) o'giriladi — `callback_data`, `url`, `copy_text` o'zgarmaydi."""
    if til != 'ru' or not t:
        return t
    return [[{**b, 'text': matn(b['text'], til)} if isinstance(b, dict) and 'text' in b else b for b in qator]
            for qator in t]


def parametrlar(metod, params, til):
    """Bot API so'rovi parametrlari `til` da: matn maydoni, inline tugmalar va javob maydonidagi ishora."""
    if til != 'ru':
        return params
    p = dict(params)
    maydon = MATNLI.get(metod)
    if maydon and isinstance(p.get(maydon), str):
        p[maydon] = matn(p[maydon], til)
    belgi = p.get('reply_markup')
    if isinstance(belgi, dict):
        belgi = dict(belgi)
        if belgi.get('inline_keyboard'):
            belgi['inline_keyboard'] = tugmalar(belgi['inline_keyboard'], til)
        if isinstance(belgi.get('input_field_placeholder'), str):
            belgi['input_field_placeholder'] = matn(belgi['input_field_placeholder'], til)
        p['reply_markup'] = belgi
    return p


def suhbat_tili(metod, params):
    """`suhbatda` ichida shu so'rov suhbatdagi odamga ketyaptimi — ha bo'lsa uning tili, aks holda None."""
    s = _SUHBAT.get()
    if not s or metod not in MATNLI:
        return None
    chat_id, til = s
    if metod == 'answerCallbackQuery' or str(params.get('chat_id')) == str(chat_id):
        return til
    return None


@contextmanager
def suhbatda(chat_id):
    """Bot bitta odamning yangilanishini (xabar, tugma) ishlayotganda: unga ketadigan javoblar uning tilida."""
    token = _SUHBAT.set((chat_id, chat_tili(chat_id)) if chat_id else None)
    try:
        yield
    finally:
        _SUHBAT.reset(token)
