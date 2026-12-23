"""Botda «💰 Pulni olish»: rahbar kassadagi yig'ilgan pulni ko'radi va olganini tasdiqlaydi (hisob — apps/cash/pul_olish.py).

Tugmalar (`po:<salon>:…`): `k` — hisobni ko'rsatish; `<filial>:<oxirgi>:<eski>:<summa>` — shuncha oldim; `…:b` — boshqa summa
(javob rejimi); `x` — bekor. Bot holat saqlamaydi: ko'rsatilgan hisob tugmaning o'zida (oxirgi olish va yopilgan kunlar puli) —
shu orada o'zgargan bo'lsa pul yozilmaydi, yangi hisob ko'rsatiladi. Filial `0` — umumiy kassa.
"""
import re

from apps.cash import pul_olish
from apps.cash.services import KassaXatosi
from apps.tenants.models import Filial, Salon, Xodim

from .services import SALON_BLOKLANGAN, _salon_rahbari, som

FAQAT_RAHBAR = "Bu amal faqat shu salon rahbariga ruxsat etilgan."
SORAV = "✍️ Olgan naqd summangizni shu xabarga javob qilib yozing."
BELGI = re.compile(r'Belgi: p(\d+)-(\d+)-(\d+)-(\d+)')
OCHISH_TUGMASI = '💰 Pulni olish'


def ochish_tugmasi(salon_id):
    return [[{'text': OCHISH_TUGMASI, 'callback_data': f'po:{salon_id}:k'}]]


def _tugmalar(h):
    asos = f"po:{h['smena'].salon_id}:{h['filial'].id if h['filial'] else 0}:{h['oxirgi'].id if h['oxirgi'] else 0}:{h['eski']}"
    qatorlar = []
    if h['eski']:
        qatorlar.append([{'text': f"✅ {som(h['eski'])} oldim", 'callback_data': f"{asos}:{h['eski']}"}])
    if h['jami'] > h['eski']:
        qatorlar.append([{'text': f"➕ Bugungisi bilan {som(h['jami'])} oldim", 'callback_data': f"{asos}:{h['jami']}"}])
    if qatorlar:
        qatorlar.append([{'text': '✏️ Boshqa summa', 'callback_data': f'{asos}:b'},
                         {'text': 'Bekor', 'callback_data': f"po:{h['smena'].salon_id}:x"}])
    return qatorlar


def korsat(rahbar):
    """Salonning har kassasi uchun bitta xabar: [(matn, tugmalar)]. Bir nechta kassada bo'shlari chiqmaydi."""
    if rahbar.salon.holat == Salon.Holat.BLOKLANGAN:
        return [(SALON_BLOKLANGAN, None)]
    hh = [h for f in pul_olish.kassalar(rahbar.salon) if (h := pul_olish.holat(rahbar.salon, f))]
    if len(hh) > 1:
        hh = [h for h in hh if h['jami'] or h['hisobot']['qatorlar']] or hh[:1]
    return [(pul_olish.matn(h), _tugmalar(h) or None) for h in hh] or [("Kassada hali smena ochilmagan.", None)]


def buyruq(chat_id):
    """`/pul`: shu akkaunt rahbar bo'lgan har salon uchun."""
    rahbarlar = list(Xodim.objects.filter(telegram_id=chat_id, faol=True, rol=Xodim.Rol.RAHBAR).select_related('salon').order_by('salon__nomi'))
    if not rahbarlar:
        return [(FAQAT_RAHBAR, None)]
    javob = []
    for r in rahbarlar:
        qismi = korsat(r)
        javob += [(f'{r.salon.nomi}\n{m}', t) for m, t in qismi] if len(rahbarlar) > 1 else qismi
    return javob


def _filial(salon, fid):
    """(topildimi, filial)."""
    if not fid:
        return True, None
    f = Filial.objects.filter(salon=salon, id=fid).first()
    return bool(f), f


def tugma(chat_id, data):
    """(qisqa javob, yangi xabarlar, eski xabar o'rniga matn | None, uning tugmalari)."""
    q = data.split(':')
    if len(q) < 3 or not q[1].isdecimal():
        return "Noma'lum buyruq.", [], None, None
    rahbar = _salon_rahbari(int(q[1]), chat_id)
    if not rahbar:
        return FAQAT_RAHBAR, [], None, None
    if rahbar.salon.holat == Salon.Holat.BLOKLANGAN:
        return SALON_BLOKLANGAN, [], None, None
    if q[2] == 'k':
        return '', korsat(rahbar), None, None
    if q[2] == 'x':
        return 'Bekor qilindi.', [], "Pul olinmadi: bekor qilindi.", None
    if len(q) != 6 or not all(p.isdecimal() for p in q[2:5]) or not (q[5] == 'b' or q[5].isdecimal()):
        return "Noma'lum buyruq.", [], None, None
    fid, oxirgi, eski = int(q[2]), int(q[3]), int(q[4])
    bor, filial = _filial(rahbar.salon, fid)
    if not bor:
        return "Filial topilmadi.", [], None, None
    if q[5] == 'b':
        sorov = '\n'.join([SORAV, "Masalan: 1500000", f'Belgi: p{rahbar.salon_id}-{fid}-{oxirgi}-{eski}'])
        return '', [(sorov, {'force_reply': True, 'input_field_placeholder': 'Summa'})], None, None
    try:
        o = pul_olish.pul_ol(salon=rahbar.salon, rahbar=rahbar, filial=filial, summa=int(q[5]), eski=eski, oxirgi_id=oxirgi)
    except KassaXatosi as e:
        if e.kod != 'ozgardi':
            return str(e), [], None, None
        h = pul_olish.holat(rahbar.salon, filial)
        return str(e), [], f'⚠️ {e}\n\n{pul_olish.matn(h)}', _tugmalar(h) or None
    h = pul_olish.holat(rahbar.salon, filial)
    qatorlar = [f'✅ Olindi: {som(o.summa)}. Yangi hisob boshlandi.', f"Kassada qoldi: {som(h['jami'])}."]
    return 'Olindi.', [], '\n'.join(qatorlar), None


def sorovimi(javobga):
    return bool(BELGI.search(javobga or ''))


def summa_javobi(chat_id, matn, javobga):
    """Rahbar «Boshqa summa» so'roviga yozdi: summa tekshiriladi va tasdiq tugmasi chiqadi (yozishning o'zi pul yozmaydi)."""
    b = BELGI.search(javobga or '')
    if not b:
        return [("So'rov topilmadi. «💰 Pulni olish» ni qaytadan bosing.", None)]
    sid, fid, oxirgi, eski = map(int, b.groups())
    rahbar = _salon_rahbari(sid, chat_id)
    if not rahbar:
        return [(FAQAT_RAHBAR, None)]
    bor, filial = _filial(rahbar.salon, fid)
    h = pul_olish.holat(rahbar.salon, filial) if bor else None
    if not h:
        return [("So'rov topilmadi. «💰 Pulni olish» ni qaytadan bosing.", None)]
    if (h['oxirgi'].id if h['oxirgi'] else 0) != oxirgi or h['eski'] != eski:
        return [("⚠️ Kassa hisobi o'zgardi. Yangi hisob:\n" + pul_olish.matn(h), _tugmalar(h) or None)]
    if not re.fullmatch(r"\s*\d[\d\s.,']*(so'm|som|сум)?\s*", matn or '', re.I):
        return [("Son tushunilmadi. So'rovga yana javob qilib yozing. Masalan: 1500000", None)]
    # «7 900 000.00» / «7900000,50» — kasr qismi tashlanadi (raqamlarga qo'shilib summa 100 baravar bo'lardi); 3 xonali guruh kasr emas
    summa = int(re.sub(r'\D', '', re.sub(r'[.,]\d{1,2}(?=\D*$)', '', matn)))
    if not 0 < summa <= h['jami']:
        return [(f"Kassada hisob bo'yicha {som(h['jami'])} bor. 1 so'mdan shu summagacha yozing.", None)]
    qatorlar = [f'Olinadi: {som(summa)}.']
    if summa > eski:
        qatorlar.append(f'Shundan ochiq smenaning bugungi pulidan: {som(summa - eski)}.')
        qoldi = h['jami'] - summa
    else:
        qoldi = eski - summa
    if qoldi:
        qatorlar += [f"Hisobda {som(qoldi)} qoladi va keyingi olishga o'tadi.",
                     "Pul kam chiqqan bo'lsa ham shu summani tasdiqlang: yetmagani xodim kassani sanaganda farq bo'lib chiqadi."]
    return [('\n'.join(qatorlar), [[{'text': f'✅ {som(summa)} oldim', 'callback_data': f'po:{sid}:{fid}:{oxirgi}:{eski}:{summa}'},
                                    {'text': 'Bekor', 'callback_data': f'po:{sid}:x'}]])]
