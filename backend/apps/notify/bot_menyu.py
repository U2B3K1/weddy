"""Botning so'rovga javob beradigan qismi: xabar ostidagi tugmalar ortidagi bo'limlar.

Pastki menyu yo'q (egasi, 2026-11-29: «Olib tashla. Hammasidan. Xodim, rahbar, ega»): bo'limlar — Telegram ichidagi
«Libosa» ilovasida (yozish maydoni yonidagi tugma), bot esa xabar yuboradi va savolga javob beradi. Eski menyu
tugmalarining yorliqlari `ESKI_YORLIQLAR` da qoladi: telefonda qolib ketgan menyu bosilsa — tushuntirish va menyu o'chadi.

Zakaz qidiruvi va «libos bo'shmi» botdan olib tashlangan (egasi, 2026-11-28: «qidiruv kerak emas, bot salon
ma'lumotini o'qimaydi, nimani qayerdan topishni tushuntiradi»): erkin yozilgan matn — savol, unga yordamchi javob beradi.

Bot faqat **ko'rsatadi** va mavjud qarorlarni tugma bilan qabul qiladi; zakaz ochish yoki to'lov kiritish yo'q —
ular ilovada ishonchli qurilma va PIN bilan himoyalangan.

Holat saqlanmaydi: bitta Telegram akkaunti bir nechta salonga ulangan bo'lsa, bot salonni inline tugma bilan
so'raydi (`m:<xodim_id>:<amal>`), javob o'sha tugmaning o'zidan aniqlanadi.

Har bir funksiya javoblar ro'yxatini qaytaradi: `[(matn, inline_tugmalar yoki None), ...]`.
"""
import logging
import re
from datetime import timedelta

from django.db.models import Q, Sum
from django.utils import timezone

from apps.tenants.models import Ariza, Salon, Xodim, platforma_sozlama, sozlama

from .services import som

R, S, K = Xodim.Rol.RAHBAR, Xodim.Rol.SOTUVCHI, Xodim.Rol.KASSIR

# Xabar ostidagi tugmadan chaqiriladigan amallar (`m:<xodim_id>:<amal>`): amal → ruxsat etilgan rollar.
# «kassa» va «sozlama» ga pastki menyu olib tashlangach yangi xabar olib bormaydi — eski xabarlardagi tugmalar uchun.
AMALLAR = {'kassa': (R,), 'sozlama': (R, S, K), 'tolov': (R,)}
# Olib tashlangan bo'limlar: eski xabar ostidagi tugma bosilsa — tushuntirish.
OLINGAN_AMALLAR = ('bugun', 'ertaga', 'qaror')
OLINGAN_MATN = ("Bu bo'lim botdan olib tashlandi.\n"
                "• Kunlik hisobot va eslatmalar o'z vaqtida o'zi keladi.\n"
                "• Qaror so'rovlari (chegirma, xarajat, o'tkazma) kelgan paytda o'z tugmasi bilan chiqadi; javobsiz qolgani — "
                "ilovada qo'ng'iroqcha (🔔) → «Qaroringiz kerak».\n"
                "• Bugungi va ertangi ishlar — ilovada.")
OLINGAN_QISQA = "Bu bo'lim botdan olib tashlandi — hisobot o'z vaqtida o'zi keladi."
# Pastki menyuda qachondir turgan barcha yorliqlar (xodim, rahbar va platforma egasi menyulari). Ro'yxatdan chiqarilmaydi:
# telefonda qolib ketgan menyu bosilsa, matni savol bo'lib yordamchiga va egaga ketmasin — `menyu_yoq_matni` javobi.
ESKI_YORLIQLAR = frozenset({
    '💰 Kassa', '⚙️ Sozlamalar', '💬 Yordam',
    '📊 Bugun', '✅ Qarorlar', '✅ Qaror kutmoqda', '📅 Ertaga', '🗂 Bugungi ishlar', '🎁 Bonusim', "💳 To'lov",
    '🔍 Zakaz qidirish', "👗 Libos bo'shmi?",
    '🏪 Salonlar', '🩺 Holat', "📨 So'rovlar", '🧾 Tekshirish kerak', '⏳ Yaqin 7 kun', '⚠️ Muddati tugagan',
    "💳 To'lov ma'lumoti", '🏢 Platforma', '🏢 Salonlar', '💼 Obunalar'})
ILOVA_QAYERDA = "«Libosa» ilovasida (yozish maydoni yonidagi «Libosa» tugmasi)"
# Raqam, telefon yoki «A12 25.11» yozilganda: bot zakaz va liboslarni qidirmaydi — ilovada qayerdan ko'rishni aytadi
QIDIRUV_YOQ = ("🔎 Men zakaz va liboslarni qidirmayman — ularni ilovada ko'rasiz:\n"
               "• Zakaz — ilovaning tepasidagi qidiruvga (telefonda 🔍 belgisi) zakaz raqami, mijoz telefoni yoki ismini yozing.\n"
               "• Libos shu kunlarga bo'shmi — Zakazlar → «Bandlik kalendari» yoki Kassa → «Yangi zakaz» da sanalarni tanlang.\n"
               "Dastur bo'yicha savolingiz bo'lsa, shu yerga yozing.")


def menyu_tugmasimi(matn):
    """Eski pastki menyu tugmasining yorlig'i — savol emas (yordamchiga va egaga ketmaydi)."""
    return matn in ESKI_YORLIQLAR


def start_matni(chat_id):
    """/start va tushunilmagan buyruqqa javob: bot nima qiladi va bo'limlar qayerda."""
    if egami(chat_id):
        return ("Libosa boti. To'lov so'rovlari, yangi so'rovlar va ogohlantirishlar shu chatga o'zi keladi.\n"
                f"Salonlar, obunalar va platforma holati — {ILOVA_QAYERDA}.")
    from .agent import avto_faol
    return '\n'.join([  # qatorlar alohida — ruscha xodimga har biri o'giriladi (notify/til.py)
        "Libosa boti. Eslatma, hisobot va qaror so'rovlari shu chatga o'zi keladi.",
        f"Sozlamalar va boshqa bo'limlar — {ILOVA_QAYERDA}.",
        "Savolingiz bo'lsa, shu yerga yozing — dasturda nimani qayerdan topishni tushuntiraman." if avto_faol()
        else "Savol yoki muammo bo'lsa — /yordam."])


def menyu_yoq_matni(chat_id):
    """Telefonda qolib ketgan eski menyu tugmasi bosildi: menyu endi yo'q, bo'limlar qayerda."""
    return "Pastki menyu olib tashlandi.\n" + start_matni(chat_id).split('\n', 1)[1]
_KARTA = re.compile(r'(?<!\d)(?:\d[ -]?){15}\d(?!\d)')  # 16 raqamli karta — «nusxa olish» tugmasi uchun
# Ega shu xabarga javob (reply) qilib yozgan matn to'lov ma'lumoti bo'lib saqlanadi — holat saqlash shart emas
TOLOV_SORAV = "✍️ Yangi to'lov ma'lumotini shu xabarga javob qilib yozing"
TOLOV_MAKS = 1000
# Rahbar shu xabarga javob qilib yuborgan rasm/PDF — to'lov cheki (platforma egasiga uzatiladi)
CHEK_SORAV = "🧾 To'lov chekini shu xabarga javob qilib yuboring"
# So'rovdagi salon qatori boshi (javobdan salon shu qator bo'yicha topiladi): o'zbekcha va ruscha so'rovda
CHEK_SALON = ('Salon: ', 'Салон: ')
# Yangi tarif uchun chek: so'rovdagi tarif qatori (qabul qilinsa salon shu tarifga o'tadi)
CHEK_TARIF = ('Yangi tarif: ', 'Новый тариф: ')
CHEK_KUNLIK_MAKS = 5
ROYXAT_MAKS = 15

_SANA = re.compile(r'(\d{1,2})[./](\d{1,2})(?:[./](\d{2,4}))?')
_RAQAMLI = re.compile(r'[\d\s+()\-]{2,20}')


def qidiruv_shaklimi(matn):
    """Qidiruvga o'xshash matn: zakaz raqami, telefon yoki «A12 25.11» ning o'zi. Bunday matn savol emas: unga
    `QIDIRUV_YOQ` javobi beriladi va u AI ga ham, egaga ham ketmaydi (mijoz telefoni tashqariga chiqmaydi).
    Gap ichidagi raqam («Zakaz 125 ochilmayapti») — savol."""
    matn = (matn or '').strip()
    if not matn:
        return False
    if _RAQAMLI.fullmatch(matn) and any(c.isdecimal() for c in matn):
        return True
    if len(matn.split()) <= 4 and re.search(r'\d{7,}', re.sub(r'[\s()\-]', '', matn)):
        return True  # «Dilnoza +998901234567» — eski odat bo'yicha mijozni qidirish: savol emas, tashqariga ketmaydi
    return bool(_SANA.search(matn) and re.sub(_SANA, '', matn).strip(' -–—') and len(matn.split()) <= 4)


def xodimlar(chat_id):
    """Shu Telegram akkauntiga ulangan faol xodimlar (bloklangan salonlar tashqarida)."""
    return list(Xodim.objects.filter(telegram_id=chat_id, faol=True).exclude(salon__holat=Salon.Holat.BLOKLANGAN)
                .select_related('salon').order_by('salon__nomi'))


def egami(chat_id):
    return platforma_sozlama().telegram_chat_id == chat_id


def matn_ishla(chat_id, matn, javobga=''):
    """Oddiy xabar (buyruq, eski menyu tugmasi yoki erkin matn) → javoblar ro'yxati.

    `javobga` — foydalanuvchi javob (reply) qilgan xabar matni: ega to'lov ma'lumotini shu yo'l bilan kiritadi.
    """
    matn = (matn or '').strip()
    xx = xodimlar(chat_id)
    ega = egami(chat_id)
    if not xx and not ega:
        return [("Libosa boti. Ulash uchun ilovada «Telegramni ulash» tugmasini bosing.", None)]
    # Javob rejimi ochiq turganda menyu tugmasi bosilsa, Telegram uni ham «javob» qilib yuboradi — u saqlanmaydi
    menyu_tugmasi = menyu_tugmasimi(matn)
    if ega and (javobga or '').startswith(TOLOV_SORAV) and not menyu_tugmasi and not matn.startswith('/'):
        return tolov_malumotini_saqla(matn)
    if ega and matn.split()[0:1] == ['/agent_sinov']:  # AI ishlayaptimi va qaysi maqolani tanlaydi
        from . import agent
        return [(agent.sinov(matn[len('/agent_sinov'):]), None)]
    if ega and matn == '/agent':
        return [_agent_sozlamasi()]
    if ega and matn.startswith('/tolov'):  # zaxira yo'l: /tolov <matn>
        return tolov_malumotini_saqla(matn[6:].strip()) if matn[6:].strip() else _ega_amali('tolov_ega')
    if menyu_tugmasi:  # telefonda qolib ketgan eski menyu: tushuntirish, menyu shu xabar bilan o'chadi
        from .telegram import KLAVIATURASIZ
        hisobla('eski:menyu')
        return [(menyu_yoq_matni(chat_id), KLAVIATURASIZ)]
    if not xx or matn.startswith('/'):
        return [(start_matni(chat_id), None)]
    if qidiruv_shaklimi(matn):
        hisobla('yozish:qidiruv')
        return [(QIDIRUV_YOQ, None)]
    return [(start_matni(chat_id), None)]  # yordamchi o'chiq (aks holda erkin matn savol bo'lib ketadi — telegram_bot)


def hisobla(nom):
    """Tugma statistikasi (kunlik): qaysi tugma qancha bosilishini «🩺 Holat» da ko'rish uchun. Xato ishni to'xtatmaydi."""
    try:
        from django.db.models import F

        from .models import TugmaBosish
        bugun = timezone.localdate()
        if not TugmaBosish.objects.filter(nom=nom[:40], sana=bugun).update(soni=F('soni') + 1):
            TugmaBosish.objects.get_or_create(nom=nom[:40], sana=bugun)
    except Exception:  # noqa: BLE001
        pass


def tugma_ishla(chat_id, data):
    """`m:<xodim_id>:<amal>` — xabar ostidagi tugma. Tugma bosgan akkaunt o'sha xodimning o'zi bo'lishi shart."""
    q = (data or '').split(':')
    if len(q) == 3 and q[2] in OLINGAN_AMALLAR:  # eski «📊 Bugun» xabari ostidagi tugma
        return [(OLINGAN_MATN, None)]
    if len(q) != 3 or not q[1].isdecimal() or q[2] not in AMALLAR:
        return [("Noma'lum buyruq.", None)]
    x = next((x for x in xodimlar(chat_id) if x.id == int(q[1])), None)
    if not x or x.rol not in AMALLAR[q[2]]:
        return [("Bu amal sizga ruxsat etilmagan.", None)]
    hisobla('tugma:' + q[2])
    return amal_bajar(x, q[2])


def amal_bajar(x, amal):
    return {'kassa': _kassa, 'tolov': _tolov, 'sozlama': _sozlamalar}[amal](x)


# ---------- zakaz matni va qidiruv ----------

def kop_filialli(salon):
    """Salonda ikki va undan ko'p faol filial bormi — bo'lsa bot xabarlarida filial nomi ham ko'rsatiladi."""
    from apps.tenants.models import Filial
    return Filial.objects.filter(salon=salon, faol=True).count() > 1


def zakaz_matni(z, sarlavha=''):
    """Zakazning to'liq qisqa ko'rinishi: yangi zakaz xabari va boshqa xabarlar uchun bir xil."""
    from apps.cash.services import tolangan_summa
    tolangan = tolangan_summa(z)
    liboslar = ', '.join(f'{p.libos.nomi} ({p.libos.artikul})' for p in z.pozitsiyalar.select_related('libos'))
    aks = ', '.join(f'{a.dona.aksessuar.nomi} ({a.dona.yorliq})' for a in z.aksessuarlar.select_related('dona__aksessuar'))
    qatorlar = [f'{sarlavha}🧾 Zakaz #{z.raqam} · {z.get_holat_display()}',
                f'👤 {z.mijoz.fio or "mijoz"} · {z.mijoz.telefon}',
                f'👗 {liboslar or "—"}']
    if aks:
        qatorlar.append(f'💍 {aks}')
    qatorlar.append(f'📅 {z.olib_ketish:%d.%m.%Y} → {z.qaytarish:%d.%m.%Y}')
    if z.filial_id and kop_filialli(z.salon):
        qatorlar.append(f'🏬 {z.filial.nomi}')
    # Qator bitta f-satr: ruscha xodimga butunligicha o'giriladi (notify/til.py)
    if z.holat == z.Holat.BEKOR:
        pul = f'💵 Jami {som(z.jami)}'
    elif z.jami > tolangan:
        pul = f"💵 Jami {som(z.jami)} · to'langan {som(tolangan)} · qoldiq {som(z.jami - tolangan)}"
    else:
        pul = f"💵 Jami {som(z.jami)} · to'langan {som(tolangan)}"
    qatorlar.append(pul)
    if z.sotuvchi_id:
        qatorlar.append(f'Sotuvchi: {z.sotuvchi.ism}')
    return '\n'.join(qatorlar)


# ---------- menyu amallari ----------

def _kassa(x):
    from apps.cash.models import Smena
    from apps.cash.services import filialli_kassa, kassa_hisobot, smena_usullari, xodim_smenasi
    qs = Smena.objects.filter(salon=x.salon, yopilgan__isnull=True)
    if oz_filiali(x):  # kassir — ilovadagidek: o'z filiali kassasi va o'zi ishlayotgan smena (eski umumiy kassa hammaniki emas)
        ish = xodim_smenasi(x.salon, x)
        qs = qs.filter(Q(filial_id=oz_filiali(x)) | Q(id=ish.id if ish else None))
    smenalar = list(qs.select_related('ochgan', 'filial'))
    filialli = filialli_kassa(x.salon)  # filiallari bor salonda filialsiz (eski) kassa — «Umumiy kassa»
    if not smenalar:
        return [("Kassa yopiq: ochiq smena yo'q.", None)]
    javob = []
    for s in smenalar:
        h = kassa_hisobot(s)
        naqdsiz = ' · '.join(f'{nom}: {som(summa)}' for nom, summa in _usullar(smena_usullari(s)))
        ochgan = f' ({s.ochgan.ism})' if s.ochgan_id else ''
        javob.append(('\n'.join(q for q in [
            f"💰 Kassa · Umumiy kassa — smena ochiq{ochgan}" if filialli and not s.filial_id else
            f"💰 Kassa{' · ' + s.filial.nomi if s.filial_id else ''} — smena ochiq{ochgan}",
            f"Kassadagi naqd (hisob bo'yicha): {som(h['hisobdagi_qoldiq'])}",
            f"Smenadagi naqd tushum: {som(h['tushum'])}",  # smena bir necha kun ochiq turishi mumkin — «bugungi» emas
            f"Naqdsiz — {naqdsiz}" if naqdsiz else '',
            f"Xarajat: {som(h['xarajatlar'])}" if h['xarajatlar'] else '',
        ] if q), None))
    return javob


def _usullar(usullar):
    """`smena_usullari` natijasidan naqd bo'lmagan (nom, summa) juftlari."""
    from apps.cash.models import Tolov
    nomlar = dict(Tolov.Usul.choices)
    return [(nomlar.get(u, u), s) for u, s in dict(usullar).items() if u != Tolov.Usul.NAQD and s]


def _royxat(qs, sarlavha, filial=False):
    """`filial=True` — ko'p filialli salon: har qatorda zakaz qaysi filialda rasmiylashtirilgani ham."""
    zz = list(qs.select_related('mijoz', 'filial').order_by('raqam')[:ROYXAT_MAKS + 1])
    if not zz:
        return f"{sarlavha}: yo'q"
    qatorlar = [f"#{z.raqam} · {z.mijoz.fio or 'mijoz'} · {z.mijoz.telefon}"
                + (f' · {z.filial.nomi}' if filial and z.filial_id else '') for z in zz[:ROYXAT_MAKS]]
    if len(zz) > ROYXAT_MAKS:
        qatorlar.append('… va yana (ilovada to\'liq)')
    return f"{sarlavha} ({len(zz) if len(zz) <= ROYXAT_MAKS else str(ROYXAT_MAKS) + '+'}):\n" + '\n'.join(qatorlar)


def oz_filiali(x):
    """Filialga biriktirilgan sotuvchi/kassir — faqat o'z filiali ishlarini ko'radi; rahbar — hammasini. Biriktirilmagan
    xodim bir nechta filialli salonda hech qaysi filial ishini ko'rmaydi (`HECH_QAYSI`, ilovadagidek); bitta filialda — hammasini."""
    from apps.tenants.filial_biriktirish import xodim_filiali
    return xodim_filiali(x)


def _zakazlar(x):
    from django.db.models import Q

    from apps.orders.models import Zakaz
    qs = Zakaz.objects.filter(salon=x.salon)
    if oz_filiali(x):  # filialsiz (eski) zakaz — bitta filialli salonda hammaniki, bir nechta filialda faqat rahbarniki
        from apps.tenants.filial_biriktirish import oz_filial_sharti
        qs = qs.filter(oz_filial_sharti(x.salon, oz_filiali(x)))
    return qs


def _filial_yorligi(x):
    return f' · {x.filial.nomi}' if x.ish_filiali else ''


def _ishlar(x):
    """Bugungi ishlar: olib ketiladi, qaytariladi, kechikkan (sotuvchi va kassir «Bugun» xabari uchun)."""
    from apps.orders.views_royxat import BUGUN_FILTRLARI as F
    kf = kop_filialli(x.salon) and not oz_filiali(x)
    qismlar = [_royxat(F['bugun_olib'](_zakazlar(x)), 'Bugun olib ketiladi', kf),
               _royxat(F['bugun_qaytar'](_zakazlar(x)), 'Bugun qaytariladi', kf)]
    if F['kechikkan'](_zakazlar(x)).exists():
        qismlar.append(_royxat(F['kechikkan'](_zakazlar(x)), '⚠️ Kechikkan', kf))
    return '\n\n'.join(qismlar)


def _primerkalar(x):
    """Bugungi primerkalar (vaqti bilan); filialga biriktirilgan xodimga — faqat o'z filiali."""
    from apps.orders.models import PRIMERKA_HOLATLARI, Primerka
    qs = Primerka.objects.filter(salon=x.salon, vaqt__date=timezone.localdate(),
                                 holat=Primerka.Holat.REJALASHTIRILGAN,  # ilovadagi «Bugun» bilan bir xil shart
                                 zakaz__holat__in=PRIMERKA_HOLATLARI).select_related('zakaz__mijoz').order_by('vaqt')
    if oz_filiali(x):
        from apps.tenants.filial_biriktirish import oz_filial_sharti
        qs = qs.filter(oz_filial_sharti(x.salon, oz_filiali(x), 'zakaz__filial'))
    pp = list(qs[:ROYXAT_MAKS + 1])
    if not pp:
        return ''
    return ('Primerka:\n' + '\n'.join(f"{timezone.localtime(p.vaqt):%H:%M} · #{p.zakaz.raqam} · "
                                     f"{p.zakaz.mijoz.fio or 'mijoz'}" for p in pp[:ROYXAT_MAKS])
            + ("\n… va yana (ilovada to'liq)" if len(pp) > ROYXAT_MAKS else ''))


def _bonus_qatori(x):
    """Sotuvchining shu oydagi bonusi — bitta qator; salonda bonus o'chiq bo'lsa bo'sh."""
    from apps.finance.reports import sotuvchi_bonuslari
    bugun = timezone.localdate()
    r = sotuvchi_bonuslari(x.salon, bugun.year, bugun.month)
    if not r['yoqilgan']:
        return ''
    men = next((q for q in r['sotuvchilar'] if q['id'] == x.id), None)
    if not men or not men['zakazlar']:
        return f"🎁 Bonus ({bugun:%m.%Y}): hozircha yo'q — libos qaytarib olingach hisoblanadi"
    return f"🎁 Bonus ({bugun:%m.%Y}): {som(men['bonus'])} — {men['zakazlar']} ta yopilgan zakaz"


def bugun_matni(x):
    """Sotuvchi va kassirning bugungi ishlari bitta matnda — Telegram ichidagi «Libosa» ilovasining «Bugun» bo'limi uchun
    (botning o'zida «📊 Bugun» yo'q: egasi, 2026-11-28)."""
    salon, hozir = x.salon, timezone.localtime()
    qismlar = [f"📊 {salon.nomi} · {hozir:%d.%m.%Y}{_filial_yorligi(x)}"]
    if x.rol == K:
        qismlar += [m for m, _ in _kassa(x)]
    qismlar += [_ishlar(x), _primerkalar(x)]
    if x.rol == S:
        qismlar.append(_bonus_qatori(x))
    qismlar.append(f'Yangilandi: {hozir:%H:%M}')
    return '\n\n'.join(q for q in qismlar if q)


def bugun_tugma(chat_id, data):
    """`b:<xodim_id>` — eski «📊 Bugun» xabari ostidagi «🔄 Yangilash»: bo'lim olib tashlangan — qisqa javob, xabar o'zgarmaydi."""
    return OLINGAN_QISQA, None, None


# ---------- sozlamalar ----------
# Hammasi bitta xabar ichida: tugma bosilganda o'sha xabar yangilanadi (`s:<xodim_id>:<bo'lim>[:<qiymat>]`).

SOZLAMA_BOLIMLARI = {'tur': '🔔 Bildirishnoma turlari', 'esl': '⏰ Eslatma vaqti', 'maxfiy': '🙈 Maxfiylik'}
# «Tinch vaqt» menyudan olib tashlandi (egasi, 2026-11-27: salon 24/7 ishlamaydi — tunda bezovta qilinmaydi).
# Mantiq (services.yuborish_vaqti) va eski tugmalar joyida: kimdir avval yoqgan bo'lsa, eski xabardagi tugma bilan o'chira oladi.
# Minimalizm (2026-11-19): «Muhim xabarlar» — «Tinch vaqt» sahifasiga qo'shildi (faqat tinch vaqt yoqilganda kerak);
# «Til va vaqt mintaqasi» va «Ulangan hisob» olib tashlandi (tanlov yo'q, faqat ma'lumot edi).
# Eski xabarlardagi tugmalar uchun: muhim → tinch, til/hisob → bosh sahifa.
# «Yetkazish tartibi» (jamlanma) ham olib tashlandi: u faqat rahbarning ikki kam uchraydigan xabariga taalluqli edi,
# tunda bezovta qilmaslikni «Tinch vaqt» hal qiladi.
ESKI_BOLIMLAR = {'muhim': 'tinch', 'tinch': 'tinch', 'til': 'bosh', 'hisob': 'bosh', 'yet': 'bosh'}


def _kabinet_manzili():
    from django.conf import settings
    return next((o for o in settings.CORS_ALLOWED_ORIGINS if o.startswith('https://')), '')


def _belgi(tanlangan):
    return '🔘 ' if tanlangan else '⚪ '


def _sozlama_sahifasi(x, bolim='bosh'):
    """Bitta sahifa: (matn, inline tugmalar)."""
    from .services import ESLATMA_SOATLARI, MUHIM_TOIFALAR, TINCH_VAQTLAR, XABAR_GURUHLARI, bot_soz
    s = bot_soz(x)
    ochirilgan = set(x.bot_ochirilgan or [])
    guruhlar = {k: v for k, v in XABAR_GURUHLARI.items() if x.rol in v[2]}
    toifalar = {k: v for k, v in MUHIM_TOIFALAR.items() if x.rol in v[2]}
    tinch = f"{s['tinch'][0]}:00–{s['tinch'][1]:02d}:00" if s['tinch'] else "o'chiq"

    def t(matn, *qism):
        return {'text': matn, 'callback_data': ':'.join(['s', str(x.id), *map(str, qism)])}

    orqaga = [t('‹ Sozlamalar', 'bosh')]
    if bolim == 'tur':
        return (f"🔔 Bildirishnoma turlari · {x.salon.nomi}\nQaysi xabarlar kelib tursin? Bosib yoqing yoki o'chiring.\n"
                "✅ — keladi, 🔕 — kelmaydi.\n\nYangi zakaz va zakaz o'zgarishi doim keladi (ovozsiz) — chatda mijozlar "
                "arxivi bo'lib qoladi: ilova ishlamay qolsa ham ma'lumot shu yerda.\n"
                "Qaror va pul bilan bog'liq xabarlar (chegirma, xarajat, o'tkazma, yangi qurilma, qaytmagan libos, obuna) "
                "ham doim keladi.",
                [[t(('🔕 ' if k in ochirilgan else '✅ ') + nom, 'tur', k)] for k, (nom, _, _) in guruhlar.items()] + [orqaga])
    if bolim == 'esl':
        return ("⏰ Eslatma vaqti\nKunlik eslatmalar (ertaga olib ketadi, bugun qaytaradi, kechikdi, primerka) "
                "ertalab soat nechada kelsin?\n\nPrimerkaga bir soat qolganda yana bir marta eslatishni ham yoqish mumkin.",
                [[t(_belgi(s['eslatma'] == h) + f'{h:02d}:00', 'esl', h) for h in ESLATMA_SOATLARI],
                 [t(('✅ ' if s['primerka'] else '🔕 ') + 'Primerkadan 1 soat oldin', 'esl', 'p')], orqaga])
    if bolim == 'tinch':  # muhim xabarlar tanlovi ham shu yerda — faqat tinch vaqt yoqilganda ko'rinadi
        muhim = ("\n\nMuhim xabarlar tinch vaqtda ham kelsinmi? ✅ — darhol keladi, 🌙 — ertalabgacha kutadi."
                 if s['tinch'] else '')
        return ("🌙 Tinch vaqt\nShu oraliqda odatiy xabarlar yig'ilib turadi va tinch vaqt tugagach bitta xabar bo'lib keladi.\n\n"
                "Xavfsizlik xabarlari (yangi qurilma, PIN bloklanishi) doim darhol keladi." + muhim,
                [[t(_belgi(not s['tinch']) + "O'chiq", 'tinch', 0)]]
                + [[t(_belgi(s['tinch'] == (b, o)) + f'{b}:00–{o:02d}:00', 'tinch', f'{b}-{o}')] for b, o in TINCH_VAQTLAR]
                + ([[t(('🌙 ' if k in s['tinch_kutadi'] else '✅ ') + nom, 'muhim', k)] for k, (nom, _, _) in toifalar.items()]
                   if s['tinch'] else [])
                + [orqaga])
    if bolim == 'maxfiy':
        return ("🙈 Maxfiylik\nTo'liq matn — xabar chatda darhol o'qiladi.\n"
                "Yashirin — chatda faqat «yangi xabar» deb chiqadi; mazmuni «👁 Ko'rsatish» bosilganda ochiladi "
                "(telefon ekranida va chat ro'yxatida mijoz ismi, summa ko'rinmaydi).\n\n"
                "Kirish kodi va o'zingiz so'ragan ma'lumot har doim ochiq keladi.",
                [[t(_belgi(not s['maxfiy']) + "To'liq matn", 'maxfiy', 0)],
                 [t(_belgi(s['maxfiy']) + 'Yashirin', 'maxfiy', 1)], orqaga])
    yoqilgan = sum(1 for k in guruhlar if k not in ochirilgan)
    kutadi = len([k for k in toifalar if k in s['tinch_kutadi']])
    # Qiymatlar butun f-satr (qo'shib yig'ilmaydi): ruscha xodimga «Nom: qiymat» qatorining ikki tomoni o'giriladi
    holat = {'tur': f'{yoqilgan}/{len(guruhlar)} yoqilgan',
             'esl': (f"{s['eslatma']:02d}:00, primerkadan 1 soat oldin ham" if s['primerka']
                     else f"{s['eslatma']:02d}:00"),
             'tinch': (f'{tinch}, {kutadi} ta muhim xabar ertalabgacha kutadi' if s['tinch'] and kutadi else tinch),
             'maxfiy': 'yashirin' if s['maxfiy'] else "to'liq matn"}
    bolimlar = SOZLAMA_BOLIMLARI
    tugmalar = [[t(nom, k)] for k, nom in bolimlar.items()]
    if x.rol == R:  # obuna to'lovi (yangi xabar bo'lib ochiladi)
        tugmalar.append([{'text': "💳 To'lov", 'callback_data': f'm:{x.id}:tolov'}])
    tugmalar.append([{'text': "💬 Qo'llab-quvvatlash", 'callback_data': 'yd:1'}])  # savol — platforma egasiga
    return (f"⚙️ Sozlamalar · {x.salon.nomi}\n\n" + '\n'.join(f'{nom}: {holat[k]}' for k, nom in bolimlar.items()),
            tugmalar)


def _sozlamalar(x):
    return [_sozlama_sahifasi(x)]


def sozlama_tugma(chat_id, data):
    """`s:<xodim_id>:<bo'lim>[:<qiymat>]` — sahifani ochadi yoki qiymatni o'zgartiradi: (qisqa javob, matn, tugmalar).

    Har kim faqat o'z sozlamasini o'zgartiradi; rolga tegishli bo'lmagan guruh va ro'yxatda yo'q qiymat rad etiladi.
    """
    from .services import ESLATMA_SOATLARI, MUHIM_TOIFALAR, TINCH_VAQTLAR, XABAR_GURUHLARI
    RAD = ("Bu amal sizga ruxsat etilmagan.", None, None)
    q = (data or '').split(':')
    if len(q) not in (3, 4) or not q[1].isdecimal():
        return RAD
    x = next((x for x in xodimlar(chat_id) if x.id == int(q[1])), None)
    bolim, qiymat = q[2], (q[3] if len(q) == 4 else None)
    if not x or bolim not in ('bosh', *SOZLAMA_BOLIMLARI, *ESKI_BOLIMLAR):
        return RAD
    if qiymat is None:
        return ('', *_sozlama_sahifasi(x, ESKI_BOLIMLAR.get(bolim, bolim)))
    s = dict(x.bot_sozlama) if isinstance(x.bot_sozlama, dict) else {}
    son = int(qiymat) if qiymat.isdecimal() else None
    javob = 'Saqlandi'
    if bolim == 'tur' and qiymat in XABAR_GURUHLARI and x.rol in XABAR_GURUHLARI[qiymat][2]:
        ochirilgan = set(x.bot_ochirilgan or []) ^ {qiymat}
        x.bot_ochirilgan = sorted(ochirilgan & set(XABAR_GURUHLARI))
        nom = XABAR_GURUHLARI[qiymat][0]
        javob = f"{nom}: o'chirildi" if qiymat in ochirilgan else f'{nom}: yoqildi'
    elif bolim == 'esl' and son in ESLATMA_SOATLARI:
        s['eslatma'] = son
    elif bolim == 'esl' and qiymat == 'p':
        s['primerka'] = not s.get('primerka')
    elif bolim == 'tinch' and qiymat == '0':
        s['tinch'] = None
    elif bolim == 'tinch' and qiymat in {f'{b}-{o}' for b, o in TINCH_VAQTLAR}:
        s['tinch'] = [int(n) for n in qiymat.split('-')]
    elif bolim == 'muhim' and qiymat in MUHIM_TOIFALAR and x.rol in MUHIM_TOIFALAR[qiymat][2]:
        s['tinch_kutadi'] = sorted(set(s.get('tinch_kutadi') or []) ^ {qiymat})
    elif bolim == 'maxfiy' and qiymat in ('0', '1'):
        s['maxfiy'] = qiymat == '1'
    else:
        return RAD
    x.bot_sozlama = s
    x.save(update_fields=['bot_ochirilgan', 'bot_sozlama'])
    return (javob, *_sozlama_sahifasi(x, ESKI_BOLIMLAR.get(bolim, bolim)))


# ---------- obuna to'lovi ----------

def obuna_holati_matni(salon, bugun=None):
    """Bir qator: sinov/obuna qachongacha va necha kun qoldi (rahbar va ega xabarlari uchun bir xil)."""
    bugun = bugun or timezone.localdate()
    muddat = salon.obuna_muddati()
    if muddat is None:
        return 'Muddat belgilanmagan'
    tur = 'Sinov' if salon.obuna_tugaydi is None else 'Obuna'
    qolgan = (muddat - bugun).days
    if qolgan > 0:
        return f'{tur} {muddat:%d.%m.%Y} gacha — {qolgan} kun qoldi'
    if qolgan == 0:
        return f'{tur} bugun tugaydi ({muddat:%d.%m.%Y})'
    return f'{tur} {muddat:%d.%m.%Y} da tugagan ({-qolgan} kun oldin)'


def tolov_holati(salon):
    """(to'lov tekshirilmoqdami, «Oxirgi to'lov: …» qatori yoki '') — bot xabari va Telegram ilovasi uchun bir xil."""
    from apps.tenants.models import ObunaTolovi
    kutilmoqda = ObunaTolovi.objects.filter(salon=salon, holat=ObunaTolovi.Holat.KUTILMOQDA).exists()
    oxirgi = ObunaTolovi.objects.filter(salon=salon, holat=ObunaTolovi.Holat.QABUL).order_by('-qaror_vaqt').first()
    if not oxirgi:
        return kutilmoqda, ''
    sana = timezone.localtime(oxirgi.qaror_vaqt)
    return kutilmoqda, (f"Oxirgi to'lov: {sana:%d.%m.%Y} — {oxirgi.oylar} oy, {som(oxirgi.summa)}" if oxirgi.summa
                        else f"Oxirgi to'lov: {sana:%d.%m.%Y} — {oxirgi.oylar} oy")


def tarif_qatori(tarif):
    """«Tarif: Standart — oyiga 300 000 so'm» (bot va Telegram ilovasi; bitta f-satr — ruschaga butun o'giriladi)."""
    if tarif.oylik_narx:
        return f'Tarif: {tarif.nomi} — oyiga {som(tarif.oylik_narx)}'
    return f'Tarif: {tarif.nomi}'


def _tolov(x):
    """Rahbar: obuna holati, tarif narxi va ega kiritgan to'lov ma'lumoti; «To'ladim» egaga xabar beradi."""
    s = x.salon
    qatorlar = [f"💳 To'lov · {s.nomi}", obuna_holati_matni(s)]
    if s.obuna_holati()[0] == Salon.Holat.FAQAT_KORISH:  # sanadan: saqlangan holat ilovaga kirilmasa yangilanmaydi
        qatorlar.append("Salon hozir «faqat ko'rish» rejimida — to'lovdan keyin to'liq ochiladi.")
    if s.tarif_id:
        qatorlar.append(tarif_qatori(s.tarif))
    kutilmoqda, oxirgi_qator = tolov_holati(s)
    if kutilmoqda:
        qatorlar.append("⏳ To'lovingiz tekshirilmoqda — platforma egasi tasdiqlagach xabar keladi.")
    if oxirgi_qator:
        qatorlar.append(oxirgi_qator)
    malumot = platforma_sozlama().tolov_malumoti.strip()
    if not malumot:
        qatorlar += ['', "To'lov ma'lumoti hali kiritilmagan. Platforma egasi bilan bog'laning."]
        return [('\n'.join(qatorlar), None)]
    karta = _KARTA.search(malumot)
    nusxa = ([[{'text': '📋 Karta raqamini nusxalash', 'copy_text': {'text': re.sub(r'\D', '', karta.group())}}]]
             if karta else [])
    qatorlar += ['', "To'lov qilish:", malumot, '', "To'lagach chekni yuboring — platforma egasiga boradi."]
    # «To'ladim (cheksiz)» olib tashlandi (egasi, 2026-11-27): to'lov faqat chek bilan bildiriladi. Eski xabarlardagi
    # `tl:` tugmasi ishlashda davom etadi (services.toladim_tugma_ishla).
    amallar = [[{'text': '🧾 Chek yuborish', 'callback_data': f'tc:{x.id}'}]]
    if _boshqa_tariflar(s):
        amallar.append([{'text': "📦 Tarifni o'zgartirish", 'callback_data': f'tc:{x.id}:t'}])
    return [('\n'.join(qatorlar), nusxa + amallar)]


def _boshqa_tariflar(s):
    from apps.tenants.models import Tarif
    return list(Tarif.objects.filter(faol=True).exclude(id=s.tarif_id or 0).order_by('oylik_narx', 'nomi'))


def kuyish_ogohlantirishi(s):
    """Rahbarga: yangi tarifga hozir o'tsa joriy obunaning qolgan kunlari kuyadi (yangi muddat to'lov kunidan)."""
    from apps.tenants.obuna import kuyadigan_kun
    kun = kuyadigan_kun(s)
    if not kun:
        return ''
    return (f"⚠️ Hozirgi obunangizdan {kun} kun qoldi ({s.obuna_muddati():%d.%m.%Y} gacha). Yangi tarifga o'tsangiz, "
            "bu kunlar kuyadi — qaytarilmaydi: yangi tarif muddati to'lov tasdiqlangan kundan boshlanadi.")


def _rahbar_tarif_royxati(x):
    s = x.salon
    tariflar = _boshqa_tariflar(s)
    hozir = f'«{s.tarif.nomi}»' if s.tarif_id else 'belgilanmagan'
    qatorlar = [f"📦 {s.nomi}: hozirgi tarif — {hozir}.", "Qaysi tarifga o'tmoqchisiz? Yangi tarif to'lov bilan ochiladi."]
    if not tariflar:
        qatorlar.append("Boshqa tarif yo'q.")
    tugmalar = [[{'text': _tarif_yorligi(t), 'callback_data': f'tc:{x.id}:t:{t.id}'}] for t in tariflar]
    return [('\n'.join(qatorlar), tugmalar or None)]


def _rahbar_tarif_tanlov(x, tarif_id):
    from apps.tenants.models import Tarif
    from apps.tenants.obuna import limit_ogohlantirishi
    s = x.salon
    t = Tarif.objects.filter(id=tarif_id, faol=True).exclude(id=s.tarif_id or 0).first()
    if not t:
        return [("Tarif topilmadi. «To'lov» → «Tarifni o'zgartirish» ni qaytadan bosing.", None)]
    qatorlar = [f"📦 «{t.nomi}» tarifi", f"Oylik to'lov: {som(t.oylik_narx)}" if t.oylik_narx else "Tarifda narx yo'q.",
                f"Limit: {t.xodim_limit} xodim, {t.filial_limit} filial."]
    if t.brending:
        qatorlar.append("👑 Premium: o'z logongiz va dastur ikonkangiz.")
    elif s.tarif_id and s.tarif.brending:
        qatorlar.append("Premium yopiladi: ilova yana Libosa logosi bilan ishlaydi.")
    if ogoh := limit_ogohlantirishi(s, t):
        qatorlar.append(ogoh)
    if kuyish := kuyish_ogohlantirishi(s):
        qatorlar.append(kuyish)
    qatorlar.append("To'lovni qiling va chekni yuboring — platforma egasi tasdiqlagach salon shu tarifga o'tadi.")
    return [('\n'.join(qatorlar), [[{'text': f"🧾 «{t.nomi}» uchun chek yuborish", 'callback_data': f'tc:{x.id}:c:{t.id}'}],
                                   [{'text': '‹ Ortga', 'callback_data': f'tc:{x.id}:t'}]])]


def chek_tugma(chat_id, data):
    """`tc:<xodim_id>` — rahbar chek yubormoqchi: javob (reply) so'raladi, salon nomi so'rovning o'zida.
    `tc:<x>:t` — tariflar ro'yxati, `tc:<x>:t:<tarif>` — tarif va ogohlantirish, `tc:<x>:c:<tarif>` — yangi tarif cheki."""
    from apps.tenants.models import Tarif
    q = (data or '').split(':')
    x = next((x for x in xodimlar(chat_id) if len(q) >= 2 and q[1].isdecimal() and x.id == int(q[1]) and x.rol == R), None)
    if not x:
        return [("Bu amal faqat salon rahbariga ruxsat etilgan.", None)]
    if len(q) == 3 and q[2] == 't':
        return _rahbar_tarif_royxati(x)
    if len(q) == 4 and q[2] == 't' and q[3].isdecimal():
        return _rahbar_tarif_tanlov(x, int(q[3]))
    if len(q) == 4 and q[2] == 'c' and q[3].isdecimal():
        t = Tarif.objects.filter(id=int(q[3]), faol=True).exclude(id=x.salon.tarif_id or 0).first()
        if not t:
            return [("Tarif topilmadi. «To'lov» → «Tarifni o'zgartirish» ni qaytadan bosing.", None)]
        return [(f"{CHEK_SORAV}.\nSalon: {x.salon.nomi}\nYangi tarif: {t.nomi}\nRasm (skrinshot) yoki PDF fayl.",
                 {'force_reply': True, 'input_field_placeholder': 'Chek rasmi'})]
    if len(q) != 2:
        return [("Bu amal faqat salon rahbariga ruxsat etilgan.", None)]
    return [(f"{CHEK_SORAV}.\nSalon: {x.salon.nomi}\nRasm (skrinshot) yoki PDF fayl.",
             {'force_reply': True, 'input_field_placeholder': 'Chek rasmi'})]


def _ikki_tilda(s):
    """O'zbekcha satr va uning ruschasi: ruscha rahbarga so'rov ruscha ketadi (til.py), javobi ham ruscha so'rovga keladi."""
    from apps.tenants.tarjima import satr
    return (s, satr(s))


def chek_sorovimi(javobga):
    """Foydalanuvchi chek so'roviga (o'zbekcha yoki ruscha) javob qildimi."""
    return (javobga or '').startswith(_ikki_tilda(CHEK_SORAV))


def chek_ishla(chat_id, xabar, javobga=''):
    """Rasm yoki fayl keldi. Faqat rahbar va faqat chek so'roviga javob bo'lsa — egaga uzatiladi."""
    from django.core.cache import cache

    from .services import chek_egaga
    rahbarlar = [x for x in xodimlar(chat_id) if x.rol == R]
    if not rahbarlar:
        return [("Bot rasm va fayllarni qabul qilmaydi.", None)]
    if not chek_sorovimi(javobga):
        return [("To'lov chekini yuborish uchun: «Libosa» tugmasi → «To'lov» → «Chek yuborish».", None)]
    nom = next((q.split(':', 1)[1].strip() for q in javobga.split('\n') if q.startswith(CHEK_SALON)), '')
    x = next((x for x in rahbarlar if x.salon.nomi == nom), None) or (rahbarlar[0] if len(rahbarlar) == 1 else None)
    if not x:
        return [("Salon aniqlanmadi. «Libosa» tugmasi → «To'lov» → «Chek yuborish» ni qaytadan bosing.", None)]
    if xabar.get('photo'):
        tur, fayl = 'photo', xabar['photo'][-1]['file_id']  # oxirgisi — eng katta o'lcham
    else:
        hujjat = xabar.get('document') or {}
        mime = hujjat.get('mime_type') or ''
        if not (mime.startswith('image/') or mime == 'application/pdf'):
            return [("Faqat rasm yoki PDF fayl qabul qilinadi.", None)]
        tur, fayl = 'document', hujjat.get('file_id')
    tarif = None
    tarif_nomi = next((q.split(':', 1)[1].strip() for q in javobga.split('\n') if q.startswith(CHEK_TARIF)), '')
    if tarif_nomi:  # yangi tarif uchun chek (so'rovda tarif ruscha bo'lsa ham nomi o'zgarmaydi — salon nomidek)
        from apps.tenants.models import Tarif
        tarif = Tarif.objects.filter(nomi=tarif_nomi, faol=True).first()
        if not tarif:
            return [(f"«{tarif_nomi}» tarifi topilmadi. «To'lov» → «Tarifni o'zgartirish» ni qaytadan bosing.", None)]
    kalit = f'chek:{x.salon_id}:{timezone.localdate()}'
    if (cache.get(kalit) or 0) >= CHEK_KUNLIK_MAKS:
        return [(f"Bugun {CHEK_KUNLIK_MAKS} ta chek yuborilgan. Platforma egasi ularni ko'rib chiqadi.", None)]
    if not chek_egaga(x, tur, fayl, (xabar.get('caption') or '').strip(), tarif=tarif):
        return [("Chek platforma egasiga yetmadi. Birozdan keyin qayta yuboring.", None)]
    cache.set(kalit, (cache.get(kalit) or 0) + 1, 24 * 3600)
    cache.set(f'toladim:{x.salon_id}:{timezone.localdate()}', 1, 24 * 3600)  # chek — «to'ladim» degani
    if tarif:
        return [(f"✅ Chek platforma egasiga yuborildi. To'lov tekshirilgach salon «{tarif.nomi}» tarifiga o'tkaziladi.", None)]
    return [("✅ Chek platforma egasiga yuborildi. To'lov tekshirilgach obuna uzaytiriladi.", None)]


def tolov_malumotini_saqla(matn):
    matn = (matn or '').strip()
    if not matn:
        return [("Matn yuboring (rasm yoki fayl saqlanmaydi).", None)]
    if len(matn) > TOLOV_MAKS:
        return [(f"Matn juda uzun ({len(matn)} belgi). {TOLOV_MAKS} belgidan oshmasin.", None)]
    s = platforma_sozlama()
    s.tolov_malumoti = matn
    s.save(update_fields=['tolov_malumoti'])
    return [(f"✅ Saqlandi. Rahbarlar «Libosa» ilovasidagi «To'lov» bo'limida shuni ko'radi:\n\n{matn}", None)]


def ega_tugma(chat_id, data):
    """`e:<amal>` — platforma egasining inline tugmalari (faqat ega akkaunti)."""
    if not egami(chat_id):
        return [("Bu amal faqat platforma egasiga ruxsat etilgan.", None)]
    hisobla('ega:' + (data or '')[2:].split(':')[0])
    q = (data or '').split(':')
    if data == 'e:sl':
        return _salonlar_royxati()
    if data == 'e:ar':
        return _arizalar()
    if len(q) == 3 and q[1] == 'ar_ok' and q[2].isdecimal():  # ko'rsatilganlar (shu id gacha) ko'rildi
        n = Ariza.objects.filter(korilgan=False, id__lte=int(q[2])).update(korilgan=True)
        return [(f"✅ {n} ta so'rov ko'rildi deb belgilandi.", None)]
    if len(q) == 3 and q[1] == 's' and q[2].isdecimal():
        return _salon_kartasi(int(q[2]))
    if len(q) == 4 and q[1] == 'to' and q[2].isdecimal() and q[3].isdecimal():
        return _tolov_tasdiq(int(q[2]), int(q[3]))
    if len(q) == 5 and q[1] == 'tq' and q[2].isdecimal() and q[3].isdecimal() and q[4].isdecimal():
        return _tolov_kirit(int(q[2]), int(q[3]), int(q[4]))
    if len(q) == 3 and q[1] == 'tf' and q[2].isdecimal():  # tarifni almashtirish: ro'yxat → tasdiq → kiritish
        return _tarif_tanlov(int(q[2]))
    if len(q) == 4 and q[1] in ('tfq', 'tfk') and q[2].isdecimal() and q[3].isdecimal():
        return (_tarif_tasdiq if q[1] == 'tfq' else _tarif_kirit)(int(q[2]), int(q[3]))
    if data == 'e:tolov_yoz':
        return [(f"{TOLOV_SORAV}.\nMasalan: karta raqami, kimning nomida, aloqa telefoni. {TOLOV_MAKS} belgigacha.",
                 {'force_reply': True, 'input_field_placeholder': 'Karta, telefon, izoh'})]
    if data == 'e:holat':
        return [_holat_kartasi()]
    if data == 'e:tolov':
        return _ega_amali('tolov_ega')
    if data in ('e:ob_yaqin', 'e:ob_tugagan', 'e:ob_tekshir'):
        return _ega_obunalar(timezone.localdate(), data[5:])
    if data in ('e:ag_avto', 'e:ag_tasdiq'):
        s = platforma_sozlama()
        s.agent_avto = data == 'e:ag_avto'
        s.save(update_fields=['agent_avto'])
        return [_agent_sozlamasi()]
    if data in ('e:ag_on', 'e:ag_off'):
        from . import agent
        from .models import BilimMaqola
        s = platforma_sozlama()
        if data == 'e:ag_on' and not agent.sozlangan():
            return [("Avval serverdagi .env fayliga DEEPSEEK_API_KEY (yoki OPENAI_API_KEY) ni yozing va /agent_sinov bilan tekshiring.", None)]
        if data == 'e:ag_on' and not BilimMaqola.objects.filter(faol=True).exists():
            return [("Bilim bazasida faol maqola yo'q. «Libosa» ilovasi → Platforma → Bilim bo'limida maqolalarni yoqing.", None)]
        s.agent_yoqilgan = data == 'e:ag_on'
        s.save(update_fields=['agent_yoqilgan'])
        if not s.agent_yoqilgan:
            return [("🤖 Agent o'chirildi: murojaatlar avvalgidek faqat sizga keladi.", None)]
        return [("🤖 Agent yoqildi. " + ("Bot savolga o'zi javob beradi, nusxasi sizga chiqadi; javob topmasa foydalanuvchiga "
                 "«mutaxassisga yo'naltirdim» deydi." if s.agent_avto else "Tasdiq rejimi: mavzuda «✅ Yuborish» tugmasi "
                 "bilan taklif chiqadi — javob faqat siz bosgandan keyin ketadi."), None)]
    if data == 'e:tolov_och':
        s = platforma_sozlama()
        s.tolov_malumoti = ''
        s.save(update_fields=['tolov_malumoti'])
        return [("To'lov ma'lumoti o'chirildi. Rahbarlar «hali kiritilmagan» degan yozuvni ko'radi.", None)]
    return [("Noma'lum buyruq.", None)]


# ---------- platforma egasi ----------

def _agent_sozlamasi():
    from . import agent
    ps = platforma_sozlama()
    rejim = ({'text': "Tasdiq rejimiga o'tish", 'callback_data': 'e:ag_tasdiq'} if ps.agent_avto else
             {'text': "Bot o'zi javob bersin", 'callback_data': 'e:ag_avto'})
    return (agent.holat_matni(), [[{'text': "O'chirish", 'callback_data': 'e:ag_off'}] if ps.agent_yoqilgan else
                                  [{'text': 'Yoqish', 'callback_data': 'e:ag_on'}], [rejim]])


def _kutayotgan_tolovlar(bugun):
    """To'lov tasdig'ini kutayotgan so'rovlar — har biri o'z qaror tugmalari bilan."""
    from apps.tenants.models import ObunaTolovi

    from .services import obuna_tugmalari
    return [(f"⏳ {t.salon.nomi} — {timezone.localtime(t.yaratilgan):%d.%m %H:%M}, "
             + ('chek yuborilgan' if t.chek_fayl else 'cheksiz')
             + (f' · {t.xodim.ism}' if t.xodim_id else '') + f'\n{obuna_holati_matni(t.salon, bugun)}'
             + (f"\n📦 Yangi tarif uchun: «{t.tarif.nomi}» — qabul qilinsa muddat bugundan yangidan"
                if t.tarif_id and t.tarif_id != t.salon.tarif_id else ''), obuna_tugmalari(t))
            for t in ObunaTolovi.objects.filter(holat=ObunaTolovi.Holat.KUTILMOQDA)
            .select_related('salon__tarif', 'xodim', 'tarif').order_by('id')[:10]]


def _ega_obunalar(bugun, bolim=''):
    """«Obunalar»: jamlanma va uch ro'yxat — yaqin 7 kun, muddati tugagan, to'lovi tekshirilishi kerak."""
    from apps.tenants.models import ObunaTolovi
    yaqin = obuna_qatorlari(bugun, bugun, bugun + timedelta(days=7))
    tugagan = obuna_qatorlari(bugun, None, bugun - timedelta(days=1))
    if bolim == 'yaqin':
        return [("⏳ Yaqin 7 kunda tugaydi:\n" + '\n'.join(yaqin) if yaqin else "Yaqin 7 kunda muddati tugaydigan salon yo'q.", None)]
    if bolim == 'tugagan':
        return [("⚠️ Muddati tugagan:\n" + '\n'.join(tugagan) if tugagan else "Muddati tugagan salon yo'q.", None)]
    kutmoqda = _kutayotgan_tolovlar(bugun)
    if bolim == 'tekshir':
        return kutmoqda or [("Tekshirilishi kerak bo'lgan to'lov yo'q.", None)]
    qabul = ObunaTolovi.objects.filter(holat=ObunaTolovi.Holat.QABUL)
    oy = qabul.filter(qaror_vaqt__year=bugun.year, qaror_vaqt__month=bugun.month)
    qatorlar = ['💼 Obunalar', f"Yaqin 7 kunda tugaydi: {len(yaqin)}", f"Muddati tugagan: {len(tugagan)}",
                # ro'yxat 10 ta bilan kesilgan — son esa hammasi (avval 10 dan ko'p bo'lsa ham «10» chiqardi)
                f"To'lovi tekshirilishi kerak: {ObunaTolovi.objects.filter(holat=ObunaTolovi.Holat.KUTILMOQDA).count()}", '',
                f"Shu oy: {oy.count()} ta to'lov, {som(oy.aggregate(s=Sum('summa'))['s'] or 0)}"]
    oxirgilar = list(qabul.select_related('salon').order_by('-qaror_vaqt')[:5])
    if oxirgilar:
        qatorlar += ['', 'Oxirgi to\'lovlar:'] + [
            f"• {timezone.localtime(t.qaror_vaqt):%d.%m} {t.salon.nomi} — {t.oylar} oy" + (f', {som(t.summa)}' if t.summa else ', summa kiritilmagan')
            for t in oxirgilar]
    return [('\n'.join(qatorlar), [
        [{'text': f'Yaqin 7 kun · {len(yaqin)}', 'callback_data': 'e:ob_yaqin'},
         {'text': f'Muddati tugagan · {len(tugagan)}', 'callback_data': 'e:ob_tugagan'}],
        [{'text': f'Tekshirish kerak · {len(kutmoqda)}', 'callback_data': 'e:ob_tekshir'}]])]


ARIZA_MAKS = 10


def _arizalar():
    """Ega: saytdan qoldirilgan, hali ko'rilmagan so'rovlar (a'zo bo'lish / bog'lanish)."""
    royxat = list(Ariza.objects.filter(korilgan=False).order_by('id')[:ARIZA_MAKS])
    if not royxat:
        return [("Ko'rilmagan so'rov yo'q.", None)]
    qatorlar = [f"📨 Ko'rilmagan so'rovlar: {Ariza.objects.filter(korilgan=False).count()} ta", '']
    for a in royxat:
        qatorlar.append(f"• {timezone.localtime(a.yaratilgan):%d.%m %H:%M} · {a.get_tur_display()}\n"
                        f"  {a.ism} · {a.telefon}" + (f" · {a.salon_nomi}" if a.salon_nomi else '')
                        + (f"\n  {a.xabar[:300]}" if a.xabar else ''))
    return [('\n'.join(qatorlar)[:4000],
             [[{'text': "✅ Ko'rildi deb belgilash", 'callback_data': f'e:ar_ok:{royxat[-1].id}'}]])]


TOLOV_OYLARI = (1, 3, 6, 12)
SALON_ROYXAT_MAKS = 40


def _platforma_salonlari():
    return Salon.objects.filter(chiqish_sanasi__isnull=True, oquv=False).order_by('nomi')


def _salonlar_royxati():
    """Ega: har salon — tugma (bosilsa salon kartasi: obuna, rahbar, to'lov kiritish)."""
    bugun = timezone.localdate()
    salonlar = list(_platforma_salonlari().select_related('tarif')[:SALON_ROYXAT_MAKS])
    if not salonlar:
        return [("Hali salon yo'q.", None)]

    def yorliq(s):
        muddat = s.obuna_muddati()
        kun = f' · {(muddat - bugun).days} kun' if muddat and muddat >= bugun else (' · tugagan' if muddat else '')
        return f'{s.nomi[:30]} · {s.get_holat_display().lower()}{kun}'
    return [(f"🏪 Salonlar: {len(salonlar)} ta\nSalonni tanlang — obuna, rahbar va to'lov kiritish.",
             [[{'text': yorliq(s), 'callback_data': f'e:s:{s.id}'}] for s in salonlar])]


def _salon_kartasi(salon_id):
    """Ega: bitta salon — holat, obuna, tarif, rahbar, oxirgi to'lov; ostida to'lov kiritish tugmalari."""
    from apps.tenants.models import ObunaTolovi
    s = Salon.objects.select_related('tarif').filter(id=salon_id).first()
    if not s:
        return [("Salon topilmadi.", None)]
    qatorlar = [f'🏪 {s.nomi}', f'Holat: {s.get_holat_display()}', obuna_holati_matni(s)]
    narx = s.tarif.oylik_narx if s.tarif_id else 0
    qatorlar.append(f'Tarif: {s.tarif.nomi}' + (f' — oyiga {som(narx)}' if narx else '') if s.tarif_id
                    else 'Tarif: belgilanmagan')
    rahbarlar = list(Xodim.objects.filter(salon=s, rol=R, faol=True).order_by('id'))
    for x in rahbarlar[:3]:
        qatorlar.append(f"Rahbar: {x.ism}" + ('' if x.telegram_id else ' (Telegram ulanmagan)'))
    if s.rahbar_telefon:
        qatorlar.append(f'Tel: {s.rahbar_telefon}')
    qatorlar.append(f"Xodimlar: {Xodim.objects.filter(salon=s, faol=True).count()} ta")
    oxirgi = ObunaTolovi.objects.filter(salon=s, holat=ObunaTolovi.Holat.QABUL).order_by('-qaror_vaqt').first()
    if oxirgi:
        qatorlar.append(f"Oxirgi to'lov: {timezone.localtime(oxirgi.qaror_vaqt):%d.%m.%Y} — {oxirgi.oylar} oy"
                        + (f', {som(oxirgi.summa)}' if oxirgi.summa else ''))
    kutmoqda = ObunaTolovi.objects.filter(salon=s, holat=ObunaTolovi.Holat.KUTILMOQDA).exists()
    if kutmoqda:
        qatorlar.append("⏳ Rahbarning to'lov so'rovi kutmoqda — pastdagi «🧾 Tekshirish kerak» tugmasi.")
    qatorlar += ['', "💳 To'lov kiritish — necha oyga?"]
    tugmalar = [[{'text': f'{oy} oy' + (f' · {som(narx * oy)}' if narx else ''), 'callback_data': f'e:to:{s.id}:{oy}'}
                 for oy in TOLOV_OYLARI[i:i + 2]] for i in (0, 2)]
    if kutmoqda:
        tugmalar.append([{'text': '🧾 Tekshirish kerak', 'callback_data': 'e:ob_tekshir'}])
    tugmalar.append([{'text': '📦 Tarifni almashtirish', 'callback_data': f'e:tf:{s.id}'}])
    tugmalar.append([{'text': '🏪 Salonlar', 'callback_data': 'e:sl'}])
    return [('\n'.join(qatorlar), tugmalar)]


def _tarif_yorligi(t):
    return (f'{t.nomi}' + (f' · {som(t.oylik_narx)}' if t.oylik_narx else '') + f' · {t.xodim_limit} xodim'
            + (f' · {t.filial_limit} filial' if t.filial_limit > 1 else '') + (' · 👑' if t.brending else ''))


def _tarif_tanlov(salon_id):
    """Ega: salonga yangi tarif — faol tariflar ro'yxati (hozirgisi belgilangan). Bosilsa tasdiq so'raladi."""
    from apps.tenants.models import Tarif
    s = Salon.objects.select_related('tarif').filter(id=salon_id).first()
    if not s:
        return [("Salon topilmadi.", None)]
    tariflar = list(Tarif.objects.filter(faol=True).order_by('oylik_narx', 'nomi'))
    hozir = f'«{s.tarif.nomi}»' if s.tarif_id else 'belgilanmagan'
    tugmalar = [[{'text': ('✓ ' if t.id == s.tarif_id else '') + _tarif_yorligi(t), 'callback_data': f'e:tfq:{s.id}:{t.id}'}]
                for t in tariflar]
    tugmalar.append([{'text': '‹ Ortga', 'callback_data': f'e:s:{s.id}'}])
    return [(f"📦 {s.nomi}: hozirgi tarif — {hozir}.\nQaysi tarifga o'tkazamiz?"
             + ('' if tariflar else "\n\nFaol tarif yo'q — avval panelda tarif yarating."), tugmalar)]


def _tarif_tasdiq(salon_id, tarif_id):
    from apps.tenants.models import Tarif
    s = Salon.objects.select_related('tarif').filter(id=salon_id).first()
    t = Tarif.objects.filter(id=tarif_id, faol=True).first()
    if not s or not t:
        return [("Salon yoki tarif topilmadi.", None)]
    if s.tarif_id == t.id:
        return [(f"{s.nomi} allaqachon «{t.nomi}» tarifida.", [[{'text': '‹ Ortga', 'callback_data': f'e:tf:{s.id}'}]])]
    from apps.tenants.obuna import limit_ogohlantirishi
    qatorlar = [f"📦 {s.nomi}: «{s.tarif.nomi if s.tarif_id else 'belgilanmagan'}» → «{t.nomi}» o'tkazilsinmi?",
                f"Oylik narx: {som(t.oylik_narx)}" if t.oylik_narx else "Tarifda narx yo'q.",
                f"Limit: {t.xodim_limit} xodim, {t.filial_limit} filial.",
                "To'lovsiz o'tkazish: obuna muddati o'zgarmaydi. Odatda tarif rahbarning cheki orqali, to'lov bilan o'zgaradi."]
    if ogoh := limit_ogohlantirishi(s, t):
        qatorlar.append(ogoh)
    if t.brending:
        qatorlar.append("👑 Premium: salon o'z logosi va dastur ikonkasini qo'ya oladi.")
    elif s.tarif_id and s.tarif.brending:
        qatorlar.append("Premium yopiladi: ilova yana Libosa logosi bilan ishlaydi (salon logosi saqlanib qoladi).")
    return [('\n'.join(qatorlar),
             [[{'text': f'✅ Ha, «{t.nomi}» ga o\'tkazish', 'callback_data': f'e:tfk:{s.id}:{t.id}'}],
              [{'text': '‹ Ortga', 'callback_data': f'e:tf:{s.id}'}]])]


def _tarif_kirit(salon_id, tarif_id):
    from apps.tenants import obuna
    try:
        s = obuna.tarif_almashtir(salon_id, tarif_id, kim='bot')
    except obuna.ObunaXatosi as e:
        return [(str(e), [[{'text': '🏪 Salon kartasi', 'callback_data': f'e:s:{salon_id}'}]])]
    return [(f"✅ {s.nomi}: tarif endi «{s.tarif.nomi}». Rahbarga xabar boradi.",
             [[{'text': '🏪 Salon kartasi', 'callback_data': f'e:s:{s.id}'}]])]


def _muddat_kodi(s):
    """Salonning hozirgi obuna sanasi (tasdiq tugmasida): oradan to'lov kiritilgan bo'lsa — eski tugma ishlamaydi."""
    return s.obuna_tugaydi.toordinal() if s.obuna_tugaydi else 0


def _tolov_tasdiq(salon_id, oylar):
    from apps.tenants import obuna
    s = Salon.objects.select_related('tarif').filter(id=salon_id).first()
    if not s or oylar not in TOLOV_OYLARI:
        return [("Salon topilmadi.", None)]
    from apps.tenants.models import ObunaTolovi
    sorov = ObunaTolovi.objects.filter(salon=s, holat=ObunaTolovi.Holat.KUTILMOQDA).select_related('tarif').first()
    if sorov and obuna.yangi_tarifmi(sorov, s):  # qo'lda kiritish tarif so'roviga jimgina yozilmaydi (obuna.tolov_qabul)
        return [(f"💳 {s.nomi}: rahbar «{sorov.tarif.nomi}» tarifiga o'tish uchun chek yuborgan. "
                 "Avval shu so'rovni qabul qiling yoki rad eting.",
                 [[{'text': '🧾 Tekshirish kerak', 'callback_data': 'e:ob_tekshir'}],
                  [{'text': '‹ Ortga', 'callback_data': f'e:s:{s.id}'}]])]
    summa = obuna.standart_summa(s, oylar)
    yangi = obuna.keyingi_muddat(s, oylar)
    summa_matni = som(summa) if summa else "tarifda narx yo'q — keyin panelda kiritasiz"
    return [(f"💳 {s.nomi}: {oylar} oylik to'lov kiritilsinmi?\n"
             f"Summa: {summa_matni}\n"
             f"Obuna: {obuna_holati_matni(s)}\nKiritilgach: {yangi:%d.%m.%Y} gacha.\n\n"
             "Pul kelganini tekshirib oling. Xato kiritilsa — panelda «bekor qilish» bor.",
             [[{'text': f'✅ Ha, {oylar} oy kiritish', 'callback_data': f'e:tq:{s.id}:{oylar}:{_muddat_kodi(s)}'}],
              [{'text': '‹ Ortga', 'callback_data': f'e:s:{s.id}'}]])]


def _tolov_kirit(salon_id, oylar, kod):
    from apps.tenants import obuna
    from apps.tenants.models import ObunaTolovi
    s = Salon.objects.filter(id=salon_id).first()
    if not s or oylar not in TOLOV_OYLARI:
        return [("Salon topilmadi.", None)]
    if _muddat_kodi(s) != kod:  # ikkinchi bosish yoki eski xabar: muddat allaqachon o'zgargan
        return [(f"Bu tasdiq eskirgan — {s.nomi} obunasi o'zgargan ({obuna_holati_matni(s)}). "
                 "Kerak bo'lsa salon kartasidan qaytadan kiriting.", [[{'text': '🏪 Salon kartasi', 'callback_data': f'e:s:{s.id}'}]])]
    try:
        # kod qulf ostida ham tekshiriladi (740): yuqoridagi tekshiruv va qulf orasida panelda kiritilsa — ikki marta uzaymasin
        from datetime import date
        t = obuna.tolov_qabul(s.id, oylar, 'bot', manba=ObunaTolovi.Manba.BOT,
                              kutilgan_obuna=date.fromordinal(kod) if kod else None)
    except obuna.ObunaXatosi as e:
        return [(str(e), None)]
    return [(f"✅ {s.nomi}: {t.oylar} oy" + (f', {som(t.summa)}' if t.summa else '') + f" kiritildi. "
             f"Obuna {t.yangi_obuna:%d.%m.%Y} gacha. Rahbarga xabar boradi."
             + ('' if t.summa else " Tarifda narx yo'q — summani panelda kiriting."),
             [[{'text': '🏪 Salon kartasi', 'callback_data': f'e:s:{s.id}'}]])]


def _ega_amali(amal):
    bugun = timezone.localdate()
    if amal in ('platforma', 'salonlar', 'tolovlar'):  # «🏢 Platforma»: salonlar, holat, obunalar, to'lov ma'lumoti
        from . import yurak
        salonlar = list(Salon.objects.filter(chiqish_sanasi__isnull=True, oquv=False).order_by('nomi'))
        sonlar = {}
        for s in salonlar:
            sonlar[s.get_holat_display()] = sonlar.get(s.get_holat_display(), 0) + 1
        toxtagan = yurak.toxtaganlar()
        qatorlar = [f'🏢 Platforma · {timezone.localtime():%d.%m %H:%M}',
                    "🩺 Holat: hammasi joyida" if not toxtagan else
                    "🩺 Holat: ⚠️ to'xtagan — " + ', '.join(sarlavha for _, sarlavha, _, _ in toxtagan),
                    '', f'Salonlar: {len(salonlar)} ta'] + [f'{nom}: {n}' for nom, n in sonlar.items()]
        yangi = Ariza.objects.filter(korilgan=False).count()
        if yangi:
            qatorlar.append(f"Ko'rilmagan so'rovlar: {yangi}")
        from .yordam import javobsizlar
        if (javobsiz := javobsizlar()):
            qatorlar.append(f"💬 Javobsiz murojaatlar: {javobsiz} — javob: murojaat xabariga «reply»")
        (obuna, tugmalar), = _ega_obunalar(bugun)
        return [('\n'.join(qatorlar) + '\n\n' + obuna,
                 [[{'text': f'🏪 Salonlar · {len(salonlar)}', 'callback_data': 'e:sl'}],
                  [{'text': '🩺 Holat batafsil', 'callback_data': 'e:holat'}]]
                 + ([[{'text': f"📨 Ko'rilmagan so'rovlar · {yangi}", 'callback_data': 'e:ar'}]] if yangi else [])
                 + tugmalar
                 + [[{'text': "💳 To'lov ma'lumoti", 'callback_data': 'e:tolov'}]])]
    if amal == 'tolov_ega':
        malumot = platforma_sozlama().tolov_malumoti.strip()
        tugmalar = [[{'text': "✍️ O'zgartirish" if malumot else '✍️ Kiritish', 'callback_data': 'e:tolov_yoz'}]]
        if malumot:
            tugmalar.append([{'text': "🗑 O'chirish", 'callback_data': 'e:tolov_och'}])
        return [("💳 To'lov ma'lumoti\nSalon rahbarlari «Libosa» ilovasidagi «To'lov» bo'limida shu matnni ko'radi.\n\n"
                 + (malumot or 'Hali kiritilmagan.'), tugmalar)]
    return [_holat_kartasi()]


def holat_malumoti(hozir=None):
    """Platforma holati — ma'lumot sifatida (bot kartasi va Telegram ilovasidagi statistika paneli uchun bir xil)."""
    from django.db.models import Q

    from . import yurak
    from .models import TugmaBosish, Xabar
    from .services import ARXIV_KUN, ARXIV_TURLAR
    hozir = hozir or timezone.now()
    s = platforma_sozlama()
    kecha = hozir - timedelta(days=1)
    vazifalar = [{'nom': sarlavha, 'vaqt': vaqt, 'toxtagan': toxtagan} for _, sarlavha, vaqt, toxtagan in yurak.holatlar(hozir)]
    zaxira_eski = bool(s.oxirgi_zaxira and s.oxirgi_zaxira < hozir - timedelta(hours=36))
    navbat = (Xabar.objects.filter(holat=Xabar.Holat.KUTILMOQDA)  # navbat bilan bir xil oyna: arxiv 7 kungacha kutadi
              .filter(Q(yaratilgan__gt=kecha) | Q(tur__in=ARXIV_TURLAR, yaratilgan__gt=hozir - timedelta(days=ARXIV_KUN)))
              .exclude(keyin__gt=hozir).count())
    xato = Xabar.objects.filter(holat=Xabar.Holat.XATO, yaratilgan__gt=kecha).count()
    tugmalar = [(r['nom'], r['s']) for r in TugmaBosish.objects.filter(sana__gte=timezone.localdate() - timedelta(days=29))
                .values('nom').annotate(s=Sum('soni')).order_by('-s')[:10]]
    return {'hozir': hozir, 'vazifalar': vazifalar, 'zaxira': s.oxirgi_zaxira, 'zaxira_eski': zaxira_eski,
            'navbat': navbat, 'xato': xato, 'tugmalar': tugmalar,
            'muammo': sum(v['toxtagan'] for v in vazifalar) + zaxira_eski}


def _holat_kartasi(hozir=None):
    """Platforma holati: fon vazifalari va bot oxirgi marta qachon ishlagani, zaxira nusxa, xabar navbati."""
    h = holat_malumoti(hozir)
    qatorlar = ['🩺 Platforma holati', f"Tekshirildi · {timezone.localtime(h['hozir']):%H:%M}", '', 'Baza: ishlayapti']
    for v in h['vazifalar']:
        if v['vaqt'] is None:
            qatorlar.append(f"{v['nom']}: hali ma'lumot yo'q")
        elif v['toxtagan']:
            qatorlar.append(f"{v['nom']}: ⚠️ to'xtagan (oxirgi marta {timezone.localtime(v['vaqt']):%d.%m %H:%M})")
        else:
            qatorlar.append(f"{v['nom']}: ishlayapti ({timezone.localtime(v['vaqt']):%H:%M})")
    if not h['zaxira']:
        qatorlar.append("Zaxira nusxa: hali yuborilmagan")
    else:
        qatorlar.append(f"Zaxira nusxa: {timezone.localtime(h['zaxira']):%d.%m.%Y %H:%M}"
                        + (' ⚠️ 36 soatdan eski' if h['zaxira_eski'] else ''))
    qatorlar.append(f"Xabar navbati: {h['navbat']} ta kutmoqda"
                    + (f", 24 soatda {h['xato']} tasi yetib bormadi" if h['xato'] else ''))
    if h['tugmalar']:
        qatorlar += ['', 'Bot tugmalari (30 kun):'] + [f"• {nom} — {soni}" for nom, soni in h['tugmalar']]
    qatorlar += ['', f"⚠️ E'tibor talab qiladi: {h['muammo']}" if h['muammo'] else "Hammasi joyida."]
    tugmalar = [[{'text': '🔄 Yangilash', 'callback_data': 'e:holat'}]]
    if _kabinet_manzili():
        tugmalar.append([{'text': 'Panelni ochish', 'url': _kabinet_manzili() + '/#platforma'}])
    return '\n'.join(qatorlar), tugmalar


def obuna_qatorlari(bugun, dan, gacha):
    """Muddati [dan, gacha] oralig'iga tushgan salonlar, eng yaqini birinchi (`dan=None` — pastki chegara yo'q)."""
    qatorlar = []
    salonlar = [(s.obuna_muddati(), s) for s in
                Salon.objects.filter(chiqish_sanasi__isnull=True, oquv=False).exclude(holat=Salon.Holat.BLOKLANGAN).order_by('nomi')]
    for muddat, s in sorted(((m, s) for m, s in salonlar if m is not None), key=lambda q: q[0]):
        if muddat > gacha or (dan is not None and muddat < dan):
            continue
        tur = 'sinov' if s.obuna_tugaydi is None else 'obuna'
        qolgan = (muddat - bugun).days
        holat = 'bugun tugaydi' if qolgan == 0 else f'{qolgan} kun qoldi' if qolgan > 0 else f"{-qolgan} kun oldin tugagan"
        qatorlar.append(f'• {s.nomi} — {tur} {muddat:%d.%m}, {holat}' + (f' · {s.rahbar_telefon}' if s.rahbar_telefon else ''))
    return qatorlar


# Salon rahbarlariga eslatma kunlari: muddatgacha qolgan kun (manfiy — o'tganidan keyin). Egasi (2026-12-24): tugashdan
# 3 kun oldin boshlab har kuni; muddat tugagach qo'shimcha davr yo'q — ertasiga «faqat ko'rish»ga o'tgani aytiladi.
OBUNA_ESLATMA_KUNLARI = (3, 2, 1, 0, -1)


def obuna_xabar_matni(salon, muddat, qolgan):
    tur = 'Sinov' if salon.obuna_tugaydi is None else 'Obuna'
    # `qanday` — andoza ichida joy: ruscha rahbarga xabar butunligicha o'giriladi (notify/til.py)
    qanday = "\nQanday to'lash — pastdagi «💳 To'lov» tugmasida."
    if qolgan > 0:
        return (f"⏳ {salon.nomi}: {tur.lower()} muddati {muddat:%d.%m.%Y} da tugaydi — {qolgan} kun qoldi. Muddat tugagach "
                f"salon «faqat ko'rish» rejimiga o'tadi: yangi zakaz ochilmaydi.\nSalon uzilishsiz ishlashi uchun obunani "
                f"uzaytiring.{qanday}")
    if qolgan == 0:
        return (f"⏳ {salon.nomi}: {tur.lower()} muddati bugun tugaydi. Ertadan salon «faqat ko'rish» rejimiga o'tadi: "
                f"yangi zakaz ochilmaydi.\nObunani bugun uzaytiring.{qanday}")
    return (f"⚠️ {salon.nomi}: {tur.lower()} muddati {muddat:%d.%m.%Y} da tugadi — salon «faqat ko'rish» rejimiga o'tdi: "
            f"yangi zakaz ochilmaydi, boshlangan zakazlarni yakunlash mumkin. To'lov qilingan kundan yangi muddat "
            f"boshlanadi.{qanday}")


def obuna_ogohlantirishi(bugun=None, hozir=None):
    """Obuna/sinov muddati haqida avtomatik eslatma (soatlik cron, soat 9 dan keyin; har eslatma bir marta).

    Asosiy xabar **salon rahbarlariga** boradi (`OBUNA_ESLATMA_KUNLARI`: muddatdan 3, 2, 1 kun oldin, tugash kuni va
    «faqat ko'rish»ga o'tgan kuni) — platforma egasi hech kimga qo'lda yozmaydi. Egaga kuniga bitta xulosa:
    kimga eslatma ketdi va kimga yetib bormadi (rahbari Telegram ulamagan salon — faqat shular bilan o'zi bog'lanadi).
    Rahbarlarga yozilgan xabarlar sonini qaytaradi.
    """
    from .egaga import egaga_xabar
    from .services import xabar_yoz
    bugun = bugun or timezone.localdate()
    hozir = hozir or timezone.localtime().time()
    if hozir.hour < 9:
        return 0
    soni, xulosa = 0, []
    for s in Salon.objects.filter(chiqish_sanasi__isnull=True, oquv=False).exclude(holat=Salon.Holat.BLOKLANGAN).order_by('nomi'):
        muddat = s.obuna_muddati()
        if muddat is None or (muddat - bugun).days not in OBUNA_ESLATMA_KUNLARI:
            continue
        qolgan = (muddat - bugun).days
        matn = obuna_xabar_matni(s, muddat, qolgan)
        try:
            yozilgan = [x for x in (xabar_yoz(r, 'obuna_muddati', matn, kalit=f'obuna:{muddat}:{qolgan}', tugmalar=[[
                {'text': "💳 To'lov", 'callback_data': f'm:{r.id}:tolov'}]])  # to'lov menyuda yo'q — eslatmaning o'zida
                for r in Xodim.objects.filter(salon=s, rol=R, faol=True)) if x]
        except Exception:  # noqa: BLE001 — bitta salondagi xato qolgan salonlarning eslatmasini to'xtatmasin
            logging.getLogger(__name__).exception("Obuna eslatmasini yozib bo'lmadi")
            yozilgan = []
        soni += len(yozilgan)
        yetdi = Xodim.objects.filter(salon=s, rol=R, faol=True, telegram_id__isnull=False).exists()
        holat = 'bugun tugaydi' if qolgan == 0 else f'{qolgan} kun qoldi' if qolgan > 0 else f'{-qolgan} kun oldin tugagan'
        xulosa.append(f'• {s.nomi} — {muddat:%d.%m}, {holat}: ' + ('rahbarga eslatma yuborildi' if yetdi else
                      "⚠️ rahbar Telegramga ulanmagan — o'zingiz bog'laning" + (f' ({s.rahbar_telefon})' if s.rahbar_telefon else '')))
    # To'lovi tekshirilishi kerak bo'lgan salonlar — egaga har kuni (so'rov paytidagi bitta xabar ko'rilmay qolishi mumkin)
    from apps.tenants.models import ObunaTolovi
    kutmoqda = [f"• {t.salon.nomi} — {timezone.localtime(t.yaratilgan):%d.%m}, "
                + ('chek yuborilgan' if t.chek_fayl else "chek yo'q")
                for t in ObunaTolovi.objects.filter(holat=ObunaTolovi.Holat.KUTILMOQDA).select_related('salon').order_by('id')[:10]]
    qismlar = (['⏳ Obuna muddati:\n' + '\n'.join(xulosa)] if xulosa else []) + (
        [f"🧾 To'lovi tekshirilishi kerak: {len(kutmoqda)}\n" + '\n'.join(kutmoqda)
         + "\nPul kelganini tekshirib, «Libosa» ilovasida kiriting: Salonlar → «Tekshirish»."]
        if kutmoqda else [])
    ps = platforma_sozlama()
    if qismlar and ps.obuna_xabar_sana != bugun and egaga_xabar('\n\n'.join(qismlar)):
        ps.obuna_xabar_sana = bugun
        ps.save(update_fields=['obuna_xabar_sana'])
    return soni


# ---------- Libos va aksessuarni Telegramdan tasdiqlash (egasi, 2026-12-08) ----------
# «✅ Tasdiqlash» (`lt:<tur>:<dan>:<gacha>:<xodim>`, catalog.services.tasdiq_tugmalari) bosilsa — tannarx so'raladi
# (javob rejimi, force_reply); rahbar javob yozadi — to'plam tasdiqlanadi. Bot holat saqlamaydi: to'plam belgisi
# so'rov matnining o'zida («Belgi: l12-110-7»), u tarjima qilinmaydi — ruscha so'rovga javob ham shu yo'l bilan topiladi.
TASDIQ_SORAV = "✍️ Tasdiqlash uchun shu xabarga javob qilib yozing."
JAMI_SOZ = re.compile(r'\b(jami|всего)\b', re.IGNORECASE)
TASDIQ_BELGI = re.compile(r'Belgi: ([la])(\d+)-(\d+)-(\d+)')
TASDIQ_MAKS = 2_147_483_647  # bitta narx: bazadagi maydonga sig'adigan eng katta son (~2,1 mlrd so'm)


def tasdiq_sorovimi(javobga):
    """Foydalanuvchi tasdiq so'roviga javob qildimi (o'zbekcha yoki ruscha)."""
    return bool(TASDIQ_BELGI.search(javobga or ''))


def _tasdiq_toplami(chat_id, tur, dan, gacha, x):
    """(rahbar, to'plam) yoki (None, xato matni)."""
    from apps.catalog.services import tasdiq_toplami
    from apps.tenants.permissions import salon_yoza_oladimi

    from .services import _salon_rahbari
    toplam = tasdiq_toplami(tur, dan, gacha, x)
    if not toplam:
        return None, "Bu so'rov allaqachon ko'rib chiqilgan: tasdiq kutayotgani qolmagan."
    rahbar = _salon_rahbari(toplam[0].salon_id, chat_id)
    if not rahbar:
        return None, "Bu amal faqat shu salon rahbariga ruxsat etilgan."
    if not salon_yoza_oladimi(rahbar.salon):
        return None, "Salon «faqat ko'rish» holatida."
    return rahbar, toplam


def _toplam_nomi(tur, toplam):
    kod = (lambda o: o.artikul) if tur == 'l' else (lambda o: o.kod)
    if len(toplam) == 1:
        return f"{kod(toplam[0])} {toplam[0].nomi}"
    if tur == 'l':
        return f"{kod(toplam[0])}–{kod(toplam[-1])} ({len(toplam)} ta libos)"
    return f"{kod(toplam[0])}–{kod(toplam[-1])} ({len(toplam)} ta aksessuar)"


def tasdiq_tugma(chat_id, data):
    """`lt:...` bosildi: tannarx (ijara narxi kiritilmagan bo'lsa — u ham) so'raladi."""
    q = (data or '').split(':')
    if len(q) != 5 or q[1] not in ('l', 'a') or not all(p.isdecimal() for p in q[2:]):
        return [("Noma'lum buyruq.", None)]
    tur, dan, gacha, x = q[1], int(q[2]), int(q[3]), int(q[4])
    rahbar, toplam = _tasdiq_toplami(chat_id, tur, dan, gacha, x)
    if rahbar is None:
        return [(toplam, None)]
    narxlar = {o.ijara_narxi or 0 for o in toplam}
    qatorlar = [TASDIQ_SORAV, _toplam_nomi(tur, toplam)]
    if 0 in narxlar:
        if len(narxlar) > 1:  # qolganlarining narxi bor — u o'zgarmaydi
            qatorlar.append(f"Narxi yo'q: {sum(not o.ijara_narxi for o in toplam)} ta, ijara narxi faqat shularga yoziladi.")
        qatorlar += ["Ijara narxi kiritilmagan. Ikkita son yozing: ijara narxi va tannarx (vergul bilan).",
                     "Masalan: 2500000, 1500000"]
        ishora = 'Ijara narxi, tannarx'
    else:
        if len(narxlar) == 1:
            qatorlar.append(f"Ijara narxi: {som(narxlar.pop())}.")
        qatorlar += ["Tannarxni yozing (bittasiniki, hammasiga bir xil).", "Masalan: 1500000"]
        ishora = 'Tannarx'
    if tur == 'l' and len(toplam) > 1:  # butun to'plam bitta narxga olingan bo'lsa — bo'lib yozish shart emas
        qatorlar.append("Butun to'plamga to'langan summa bo'lsa — oldiga «jami» yozing: jami 30000000. "
                        "U ijara narxiga qarab liboslarga bo'linadi.")
    qatorlar.append(f"Belgi: {tur}{dan}-{gacha}-{x}")
    return [('\n'.join(qatorlar), {'force_reply': True, 'input_field_placeholder': ishora})]


def _sonlar(matn, nechta):
    """Javobdagi sonlar: «1 500 000», «1.500.000» — bitta son; ikkitasi vergul (yoki yangi qator) bilan ajraladi,
    «2500000 1500000» ham bo'ladi. Mos kelmasa — None."""
    qismlar = [q for q in re.split(r'[,;/\n]+', matn or '') if q.strip()]
    if nechta == 2 and len(qismlar) == 1:
        qismlar = qismlar[0].split()
    # «1 500 000.00» — kasr qismi tashlanadi: raqamlarga qo'shilib tannarx 100 baravar yozilardi (tasdiqsiz). Vergul bu yerda
    # ajratgich, shuning uchun faqat nuqtali kasr; «1.500.000» (3 xonali guruh) kasr emas
    # (629) faqat raqam, bo'shliq, nuqta, apostrof va «so'm»: «2 mln», «300 ming» dagi harf tashlanib 2 so'm / 300 so'm tannarx
    # tasdiqsiz yozilardi — endi «Son tushunilmadi», misol bilan
    if not all(re.fullmatch(r"\s*\d[\d\s.']*(so'm|som|сум|сўм)?\s*", q, re.I) for q in qismlar):
        return None
    sonlar = [int(r) for r in (re.sub(r'\D', '', re.sub(r'\.\d{1,2}(?=\D*$)', '', q)) for q in qismlar) if r]
    if len(sonlar) != nechta or len(qismlar) != nechta or any(s <= 0 for s in sonlar):
        return None
    return sonlar


def tasdiq_javobi(chat_id, matn, javobga):
    """Rahbar tasdiq so'roviga javob yozdi: sonlar o'qiladi va to'plam tasdiqlanadi."""
    from apps.catalog.services import KatalogXatosi, toplamni_tasdiqlash
    b = TASDIQ_BELGI.search(javobga or '')
    if not b:
        return [("So'rov topilmadi. Xabar ostidagi «✅ Tasdiqlash» tugmasini qaytadan bosing.", None)]
    tur, dan, gacha, x = b.group(1), int(b.group(2)), int(b.group(3)), int(b.group(4))
    rahbar, toplam = _tasdiq_toplami(chat_id, tur, dan, gacha, x)
    if rahbar is None:
        return [(toplam, None)]
    ikkita = any(not o.ijara_narxi for o in toplam)
    # «jami 30000000» — tannarx butun to'plamniki (faqat libos to'plamida)
    jami = tur == 'l' and len(toplam) > 1 and bool(JAMI_SOZ.search(matn or ''))
    sonlar = _sonlar(JAMI_SOZ.sub(' ', matn or ''), 2 if ikkita else 1)
    if sonlar is None:
        misol = "2500000, 1500000" if ikkita else "1500000"
        return [(f"Son tushunilmadi. So'rovga yana javob qilib yozing. Masalan: {misol}", None)]
    if any(s > TASDIQ_MAKS for s in sonlar):
        # ortiqcha nol: bazaga sig'maydi — avval xato jim yiqilardi va rahbarga hech qanday javob bormasdi
        return [("Son juda katta — ortiqcha nol yozilmadimi? So'rovga yana javob qilib yozing.", None)]
    narx, tannarx = (sonlar[0], sonlar[1]) if ikkita else (None, sonlar[0])
    nomi = _toplam_nomi(tur, toplam)
    try:
        n = toplamni_tasdiqlash(salon=rahbar.salon, rahbar=rahbar, tur=tur, dan_id=dan, gacha_id=gacha, xodim_id=x,
                                tannarx=tannarx, ijara_narxi=narx, jami=jami)
    except KatalogXatosi as e:
        return [(str(e), None)]
    if not n:
        return [("Bu so'rov allaqachon ko'rib chiqilgan: tasdiq kutayotgani qolmagan.", None)]
    tn_matn = f"jami {som(tannarx)} (ijara narxiga qarab bo'lindi)" if jami else som(tannarx)
    narx_qatori = f"Ijara narxi: {som(narx)}, tannarx: {tn_matn}." if narx else f"Tannarx: {tn_matn}."
    return [('\n'.join([f"✅ Tasdiqlandi va katalogga chiqdi: {nomi}.", narx_qatori]), None)]
