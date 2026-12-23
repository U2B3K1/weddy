"""Agent asboblari qobig'i — bot salon ma'lumotini o'qiydigan YAGONA eshik (docs/BOT_AGENT_TZ.md, 7–8-bo'limlar).

Tamoyil: AI ga ishonilmaydi, devor shu yerda. AI ni aldab qoidalarini «unuttirish» mumkin (prompt inyeksiya), shuning
uchun himoya uning «gapga kirishi»ga emas, qo'li yetadigan joyga qurilgan:

- **Salon AI tomonidan tanlanmaydi.** Asbobga salon raqami parametr bo'lib berilmaydi. Kimligi — xabar kelgan Telegram
  akkauntidan (`chat_xodimi`), `Murojaat` dan emas: `Murojaat.salon` ilova havolasidan kelgan (Telegrami ulanmagan) odamda
  ham to'ldiriladi, ko'p salonli akkauntda esa nomi bo'yicha birinchisi qo'yiladi.
- **Asbob xom `Xodim`ni emas, `Doira`ni oladi** — unda salon va filial sharti allaqachon qo'yilgan; asbob ichida salon
  shartini «unutib qo'yish» qiyin.
- **Faqat o'qiydi.** Asbob tranzaksiya ichida, «faqat o'qish» rejimida ishlaydi va tranzaksiya har doim bekor qilinadi —
  asbob (yoki u chaqirgan tayyor funksiya) adashib yozsa ham hech narsa saqlanmaydi.
- **Natija tozalanadi:** taqiqli maydon (PIN, parol, token, Telegram, hujjat) uchrasa — asbob rad etiladi; matnlar va
  ro'yxatlar qisqartiriladi (erkin matnli maydon — inyeksiya yo'li).
- **Har chaqiruv jurnalga yoziladi** — parametrsiz va natijasiz (qidiruv satri telefon yoki ism bo'lishi mumkin).
- **O'chirgich:** `PlatformaSozlama.agent_asboblar` o'chiq bo'lsa hech bir asbob ishlamaydi.

Holat: 2-bosqich — poydevor. `ASBOBLAR` bo'sh, kalit sukut bo'yicha o'chiq, agent hali hech narsa chaqirmaydi.
Asboblar 3-bosqichda qo'shiladi; ikki salonli test (`test_agent_asboblar.py`) ro'yxatdagi har asbob ustidan aylanadi.
"""
import datetime
import decimal
import logging

from django.db import connection, transaction
from django.db.models import Q

from apps.tenants.models import Salon, Xodim, platforma_sozlama

log = logging.getLogger(__name__)

CHAQIRUV_MAKS = 3   # bitta savolga ko'pi bilan shuncha asbob chaqiruvi
QATOR_MAKS = 10     # ro'yxat natijasida ko'pi bilan shuncha qator
MATN_MAKS = 200     # natijadagi har matn shundan oshmaydi (izoh kabi erkin maydonlar — inyeksiya yo'li)
CHUQURLIK_MAKS = 4
# Natija kalitlarida shu so'zlardan biri uchrasa (pastki chiziq bo'yicha bo'lingan) — asbob rad etiladi
TAQIQLI_KALITLAR = frozenset({'pin', 'parol', 'password', 'token', 'telegram', 'hujjat', 'pasport', 'kalit', 'secret'})

ASBOBLAR = {}  # nom → Asbob. 3-bosqichda to'ldiriladi.


class AsbobRad(Exception):
    """Asbob bajarilmadi. `sabab` — qisqa nom (jurnal va agent uchun); foydalanuvchiga ko'rsatiladigan matn emas."""
    def __init__(self, sabab):
        super().__init__(sabab)
        self.sabab = sabab


class Asbob:
    """`funksiya(doira, **parametrlar)` → JSON ga yoziladigan natija (lug'at yoki ro'yxat).
    `parametrlar`: nom → ('matn', maks_uzunlik) | ('son', min, max) | ('sana',); majburiy emaslari `ixtiyoriy` da."""
    def __init__(self, nom, tavsif, rollar, funksiya, parametrlar=None, ixtiyoriy=()):
        self.nom, self.tavsif, self.rollar, self.funksiya = nom, tavsif, tuple(rollar), funksiya
        self.parametrlar, self.ixtiyoriy = dict(parametrlar or {}), frozenset(ixtiyoriy)
        if 'salon' in self.parametrlar or 'xodim' in self.parametrlar:
            raise ValueError("Asbobga salon yoki xodim parametr bo'lib berilmaydi — ular Doira'dan olinadi.")


def asbob(nom, tavsif, rollar, parametrlar=None, ixtiyoriy=()):
    """Asbobni ro'yxatga oluvchi dekorator."""
    def bezak(funksiya):
        if nom in ASBOBLAR:
            raise ValueError(f'Asbob ikki marta e\'lon qilingan: {nom}')
        ASBOBLAR[nom] = Asbob(nom, tavsif, rollar, funksiya, parametrlar, ixtiyoriy)
        return funksiya
    return bezak


class Doira:
    """Asbobga beriladigan tutqich: kim so'rayotgani va uning chegarasi. Salon ma'lumoti faqat shu orqali olinadi."""
    def __init__(self, xodim):
        self.salon_id, self.xodim_id, self.rol = xodim.salon_id, xodim.id, xodim.rol
        self.rahbar = xodim.rol == Xodim.Rol.RAHBAR
        # filialga biriktirilgan sotuvchi/kassir — faqat o'z filiali; rahbar — hammasi; biriktirilmagani bir nechta filialli
        # salonda — hech qaysi (ilovadagidek, `xodim_filiali`)
        from apps.tenants.filial_biriktirish import bir_nechta_filial, xodim_filiali
        self.filial_id = xodim_filiali(xodim)
        self.qattiq = bool(self.filial_id) and bir_nechta_filial(xodim.salon_id)

    def qs(self, model):
        """Shu salonning qatorlari. Modelda `salon` maydoni bo'lmasa — xato (asbob muallifining xatosi)."""
        if getattr(model._meta.get_field('salon'), 'related_model', None) is not Salon:
            raise TypeError(f"{model._meta.label}: `salon` maydoni Salon'ga bog'lanmagan")
        return model.objects.filter(salon_id=self.salon_id)

    def filial_boyicha(self, qs, maydon='filial'):
        """Filialga biriktirilgan xodim uchun — o'z filiali; bitta filialli salonda filiali belgilanmagan (eski) qatorlar ham."""
        if not self.filial_id:
            return qs
        from apps.tenants.filial_biriktirish import oz_filial_sharti
        return qs.filter(oz_filial_sharti(None, self.filial_id, maydon, self.qattiq))

    def xodim(self):
        return Xodim.objects.select_related('salon').get(id=self.xodim_id, salon_id=self.salon_id)

    def salon(self):
        return Salon.objects.get(id=self.salon_id)


def chat_xodimi(chat_id):
    """Bu Telegram akkaunti nomidan asbob ishlatsa bo'ladigan xodim yoki None.

    Shartlar: Telegrami aynan shu chatga ulangan, faol, saloni bloklanmagan va o'quv emas; platforma egasining chati emas;
    AYNAN BITTA xodim (bir akkaunt bir necha salonga ulangan bo'lsa — None: salonni odam tugma bilan tanlashi kerak,
    AI tanlamaydi; tanlash 3-bosqichda). `Murojaat.xodim/salon` ataylab ishlatilmaydi (modul izohiga qarang)."""
    if not chat_id or platforma_sozlama().telegram_chat_id == chat_id:
        return None
    xx = list(Xodim.objects.filter(telegram_id=chat_id, faol=True).exclude(salon__holat=Salon.Holat.BLOKLANGAN)
              .select_related('salon')[:2])
    if len(xx) != 1 or xx[0].salon.oquv:
        return None
    return xx[0]


def telefon_oxiri(telefon):
    """Telefonning faqat oxirgi 4 raqami («…4567») — AI xizmatiga to'liq raqam ketmaydi (TZ 15.1)."""
    raqamlar = ''.join(c for c in str(telefon or '') if c.isdecimal())
    return f'…{raqamlar[-4:]}' if len(raqamlar) >= 4 else ''


def _parametrlar(asb, berilgan):
    """Model bergan parametrlar — faqat e'lon qilinganlari, turi va chegarasi tekshirilgan holda."""
    berilgan = berilgan or {}
    if not isinstance(berilgan, dict) or any(not isinstance(k, str) for k in berilgan):
        raise AsbobRad('parametr')
    if set(berilgan) - set(asb.parametrlar):
        raise AsbobRad('parametr')  # e'lon qilinmagan kalit (masalan «salon») — bajarilmaydi
    natija = {}
    for nom, (tur, *chegara) in asb.parametrlar.items():
        if nom not in berilgan or berilgan[nom] in (None, ''):
            if nom in asb.ixtiyoriy:
                continue
            raise AsbobRad('parametr')
        v = berilgan[nom]
        if tur == 'matn':
            if not isinstance(v, str) or not v.strip() or len(v) > chegara[0]:
                raise AsbobRad('parametr')
            natija[nom] = v.strip()
        elif tur == 'son':
            if isinstance(v, bool) or not isinstance(v, int) or not chegara[0] <= v <= chegara[1]:
                raise AsbobRad('parametr')
            natija[nom] = v
        elif tur == 'sana':
            try:
                natija[nom] = datetime.date.fromisoformat(v) if isinstance(v, str) else None
            except ValueError:
                natija[nom] = None
            if natija[nom] is None:
                raise AsbobRad('parametr')
        else:
            raise TypeError(f'{asb.nom}: noma\'lum parametr turi {tur}')
    return natija


def _tozala(v, chuqurlik=0):
    """Natijani AI ga berishdan oldin: faqat oddiy turlar, taqiqli kalit yo'q, matn va ro'yxatlar qisqartirilgan."""
    if chuqurlik > CHUQURLIK_MAKS:
        raise AsbobRad('natija')
    if v is None or isinstance(v, (bool, int)):
        return v
    if isinstance(v, float):
        return round(v, 2)
    if isinstance(v, decimal.Decimal):
        return int(v) if v == v.to_integral_value() else float(round(v, 2))
    if isinstance(v, (datetime.datetime, datetime.date, datetime.time)):
        return v.isoformat()
    if isinstance(v, str):
        return ' '.join(v.split())[:MATN_MAKS]
    if isinstance(v, (list, tuple)):
        return [_tozala(x, chuqurlik + 1) for x in list(v)[:QATOR_MAKS]]
    if isinstance(v, dict):
        toza = {}
        for k, x in v.items():
            if not isinstance(k, str) or set(k.lower().split('_')) & TAQIQLI_KALITLAR:
                raise AsbobRad('taqiqli maydon')
            toza[k] = _tozala(x, chuqurlik + 1)
        return toza
    raise AsbobRad('natija')  # model obyekti, QuerySet va h.k. — asbob oddiy lug'at qaytarishi kerak


def _qatorlar(natija):
    if isinstance(natija, list):
        return len(natija)
    if isinstance(natija, dict):
        royxatlar = [len(x) for x in natija.values() if isinstance(x, list)]
        return max(royxatlar) if royxatlar else 1
    return 0


def _jurnal(xodim, nom, holat, sabab='', qatorlar=0):
    """Chaqiruvni jurnalga yozadi (parametrsiz, natijasiz). Jurnal xatosi asbobni buzmaydi."""
    from .models import AgentAsbobJurnali
    if not isinstance(nom, str) or nom not in ASBOBLAR:
        nom = '?'  # ro'yxatda yo'q nomni model o'zi yozgan — jurnalga uning matni tushmaydi (TZ 8.6)
    try:
        AgentAsbobJurnali.objects.create(salon_id=xodim.salon_id, xodim_id=xodim.id, asbob=str(nom)[:40], holat=holat,
                                         sabab=str(sabab)[:40], qatorlar=min(qatorlar, 32000))
    except Exception:  # noqa: BLE001
        log.exception('Asbob jurnali yozilmadi')


def bajar(xodim, nom, parametrlar=None):
    """Asbobni shu xodim nomidan bajaradi → tozalangan natija. Bajarilmasa — `AsbobRad`.

    Bu funksiya «xodim kim» degan savolni hal qilmaydi — uni `chat_xodimi` hal qiladi (jonli suhbatda) yoki sinov
    buyrug'i o'quv salon xodimini o'zi beradi (TZ 8.8). Bu yerda: kalit, asbob, xodim hali faolligi, rol, parametrlar,
    faqat o'qish, natijani tozalash va jurnal."""
    from .models import AgentAsbobJurnali
    H = AgentAsbobJurnali.Holat
    asb = ASBOBLAR.get(nom) if isinstance(nom, str) else None
    try:
        if not platforma_sozlama().agent_asboblar:
            raise AsbobRad('ochirilgan')
        if asb is None:
            raise AsbobRad('nomalum asbob')
        # navbat keyinroq ishlaydi: xodim orada nofaol qilingan yoki saloni bloklangan bo'lishi mumkin — bazadan qayta
        x = (Xodim.objects.filter(id=xodim.id, salon_id=xodim.salon_id, faol=True)
             .exclude(salon__holat=Salon.Holat.BLOKLANGAN).select_related('salon').first())
        if x is None:
            raise AsbobRad('xodim')
        if x.rol not in asb.rollar:
            raise AsbobRad('rol')
        p = _parametrlar(asb, parametrlar)
    except AsbobRad as e:
        _jurnal(xodim, nom, H.RAD, e.sabab)
        raise
    try:
        with transaction.atomic():
            if connection.vendor == 'postgresql':  # yozishga urinish shu yerdayoq xato beradi
                with connection.cursor() as c:
                    c.execute('SET LOCAL transaction_read_only = on')
            natija = _tozala(asb.funksiya(Doira(x), **p))
            transaction.set_rollback(True)  # asbob faqat o'qiydi: tranzaksiya har doim bekor qilinadi
    except AsbobRad as e:
        _jurnal(x, nom, H.RAD, e.sabab)
        raise
    except Exception as e:  # noqa: BLE001 — asbob xatosi agentni to'xtatmaydi; mazmun jurnalga yozilmaydi
        log.warning('Asbob %s xato berdi: %s', nom, type(e).__name__)
        _jurnal(x, nom, H.XATO, type(e).__name__)
        raise AsbobRad('xato') from None
    _jurnal(x, nom, H.OK, qatorlar=_qatorlar(natija))
    return natija


class Sessiya:
    """Bitta savol doirasidagi chaqiruvlar: xodim o'zgarmaydi, chaqiruvlar soni cheklangan (`CHAQIRUV_MAKS`).
    `chaqirilgan` — muvaffaqiyatli asboblar nomi: javob «salon ma'lumotiga tayangan» deb e'lon qilinganda tekshiriladi."""
    def __init__(self, xodim):
        self.xodim, self.soni, self.chaqirilgan = xodim, 0, []

    def bajar(self, nom, parametrlar=None):
        if self.soni >= CHAQIRUV_MAKS:
            from .models import AgentAsbobJurnali
            _jurnal(self.xodim, nom, AgentAsbobJurnali.Holat.RAD, 'chegara')
            raise AsbobRad('chegara')
        self.soni += 1
        natija = bajar(self.xodim, nom, parametrlar)
        self.chaqirilgan.append(nom)
        return natija


def sessiya(chat_id):
    """Shu chat uchun asbob sessiyasi yoki None (asbob berilmaydi: ulanmagan, ko'p salonli, o'quv salon, ega,
    kalit o'chiq yoki hali birorta asbob yo'q)."""
    if not ASBOBLAR or not platforma_sozlama().agent_asboblar:
        return None
    x = chat_xodimi(chat_id)
    return Sessiya(x) if x else None


def royxat(xodim):
    """Shu xodim roliga ruxsat etilgan asboblar (modelga tavsif sifatida beriladi)."""
    return [a for a in ASBOBLAR.values() if xodim.rol in a.rollar]
