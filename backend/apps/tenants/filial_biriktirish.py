"""Filialga biriktirilmagan liboslar, aksessuar donalari va zakazlar (egasi, 2026-12-22: «ikkalasi birga qil»).

Salonda ikki va undan ko'p faol filial bo'lsa, filialsiz yozuvni faqat rahbar ko'radi — sotuvchi/kassir faqat o'z filialini.
Rahbar ularni «Sozlama → Filiallar» dagi bir martalik oynada filiallarga taqsimlaydi. Bitta (yoki nol) filialli salonda
filialsiz yozuv avvalgidek hammaga ko'rinadi — u o'sha yagona joyniki.

Shubhasiz holatlar o'zi biriktiriladi (`avtomatik_biriktir`): filialsiz faol zakaz — liboslari va donalari turgan yagona
filialga (ular ham filialsiz bo'lsa — zakazni yozgan sotuvchining filialiga); filialsiz libos/dona — faol zakazlari yozilgan
yagona filialga. Bir nechta filial chiqsa — rahbar o'zi tanlaydi. Ikkinchi filial qo'shilishidan oldin esa hamma filialsiz
yozuv birinchi filialniki bo'ladi (`yagona_filialga_biriktir`).
Faqat faol zakazlar (bron, berilgan, qaytarilgan) tegiladi: yopilgan eski zakazlarning filial hisoboti o'zgarmaydi.
"""
from django.db.models import Q

FAOL_ZAKAZ = ('vaqtinchalik', 'chegirma_kutilmoqda', 'bron', 'berildi', 'qaytarildi')
OLIK_LIBOS = ('sotildi', 'hisobdan_chiqarildi', 'arxiv')  # taqsimlash shart emas


def faol_filiallar_soni(salon):
    from .models import Filial
    return Filial.objects.filter(salon=salon, faol=True).count()


def bir_nechta_filial(salon):
    """Ikki va undan ko'p faol filial — filialsiz yozuv sotuvchiga ko'rinmaydi."""
    return faol_filiallar_soni(salon) > 1


HECH_QAYSI = -1  # hech bir filialga mos kelmaydigan id: filialsiz sotuvchi bir nechta filialli salonda hech narsa ko'rmaydi


def xodim_filiali(xodim):
    """Qurilmasiz joylarda (Telegram bot, eslatmalar, zakaz arxivi xabari) xodim ko'radigan filial id si — ilovadagi
    `korish_filiali` bilan bir xil qoida: rahbar — None (hammasi); filialga biriktirilgan — o'sha; biriktirilmagan —
    bir nechta filialli salonda `HECH_QAYSI` (hech qaysi filial ishi unga ochilmaydi; rahbar uni «Filialga biriktirish»
    oynasida biriktiradi), bitta filialli salonda None (salon bitta joyda). Bitta xodim obyektida bir marta hisoblanadi."""
    if not hasattr(xodim, '_xodim_filiali'):
        if xodim.rol == xodim.Rol.RAHBAR:
            xodim._xodim_filiali = None
        else:
            xodim._xodim_filiali = xodim.ish_filiali or (HECH_QAYSI if bir_nechta_filial(xodim.salon_id) else None)
    return xodim._xodim_filiali


def oz_filial_sharti(salon, filial_id, yol='filial', qattiq=None):
    """Q: shu filial yozuvlari; bitta filialli salonda filialsizlari ham. `filial_id` yo'q — hammasi (Q())."""
    if not filial_id:
        return Q()
    q = Q(**{f'{yol}_id': filial_id})
    if qattiq is None:
        qattiq = bir_nechta_filial(salon)
    return q if qattiq else q | Q(**{f'{yol}__isnull': True})


def korinadimi(yozuv_filial_id, oz, qattiq):
    """Sotuvchi `oz` filialida shu filialdagi yozuvni ko'radimi (oz yo'q — rahbar yoki filialsiz salon: ha)."""
    return not oz or yozuv_filial_id == oz or (yozuv_filial_id is None and not qattiq)


def biriktirilmagan(yol='filial'):
    """Q: filialsiz yoki o'chirilgan filialdagi yozuv — rahbar taqsimlashi kerak."""
    return Q(**{f'{yol}__isnull': True}) | Q(**{f'{yol}__faol': False})


def taqsim_sharti(salon, yol='filial'):
    """Rahbar taqsimlashi kerak bo'lgan yozuv: bir nechta filialda — filialsiz yoki o'chirilgan filialdagi; bitta filialda
    filialsiz yozuv hammaga ko'rinadi — faqat o'chirilgan filialda qolganlari (ularni qolgan filial sotuvchisi ko'rmaydi);
    faol filial yo'q bo'lsa — hech narsa (salon bitta joyda, hamma hammasini ko'radi)."""
    n = faol_filiallar_soni(salon)
    if n > 1:
        return biriktirilmagan(yol)
    return Q(**{f'{yol}__faol': False}) if n == 1 else Q(pk__in=[])


def taqsimlanadiganlar(salon):
    """(liboslar, donalar, faol zakazlar) — rahbar taqsimlashi kerak bo'lganlar."""
    from apps.catalog.models import AksessuarDona, Libos
    from apps.orders.models import Zakaz
    shart = taqsim_sharti(salon)
    return (Libos.objects.filter(shart, salon=salon).exclude(holat__in=OLIK_LIBOS),
            AksessuarDona.objects.filter(shart, salon=salon).exclude(holat='arxiv'),
            Zakaz.objects.filter(shart, salon=salon, holat__in=FAOL_ZAKAZ))


def biriktirilmagan_xodimlar(salon):
    """Bir nechta filialli salonda filialga biriktirilmagan (yoki o'chirilgan filialda qolgan) sotuvchi/kassirlar —
    ilovada filialsiz qurilmada ham, Telegram'da ham hech qaysi filial ishini ko'rmaydi (`xodim_filiali`): rahbar biriktirsin."""
    from .models import Xodim
    if not bir_nechta_filial(salon):
        return Xodim.objects.none()
    return (Xodim.objects.filter(salon=salon, faol=True).exclude(rol=Xodim.Rol.RAHBAR)
            .filter(Q(filial__isnull=True) | Q(filial__faol=False)))


def filialsiz_soni(salon):
    """Rahbar taqsimlashi kerak bo'lgan yozuvlar soni (qo'ng'iroqchadagi eslatma)."""
    return sum(qs.count() for qs in taqsimlanadiganlar(salon))


def yagona_kassaga_ol(salon_id, Filial=None, Smena=None, PulOlish=None):
    """Kassa doim alohida (egasi, 2026-12-22): bitta faol filialli salonda eski umumiy kassa smenalari va pul olishlari shu
    filial kassasiniki bo'ladi — pul jismonan bitta joyda, seyf zanjiri (`oxirgi_yopilgan`) va «Pulni olish» uzilmasin.
    Faqat filialning o'z smenasi hali bo'lmasa: ikki tarix qo'shilsa, oxirgi smenaga qaraydigan `kassa_holati` eski
    kassada olinmagan pulni yashirib qo'yardi — unda eski kassa alohida qoladi, puli olinadi. Migratsiya modellarni beradi."""
    if Filial is None:
        from apps.cash.models import PulOlish, Smena
        from .models import Filial
    faol = list(Filial.objects.filter(salon_id=salon_id, faol=True).values_list('id', flat=True)[:2])
    if len(faol) != 1:
        return 0
    f = faol[0]
    if Smena.objects.filter(salon_id=salon_id, filial_id=f).exists():
        return 0
    n = Smena.objects.filter(salon_id=salon_id, filial__isnull=True).update(filial_id=f)
    PulOlish.objects.filter(salon_id=salon_id, filial__isnull=True,
                            smena__filial_id=f).update(filial_id=f)
    return n


def yagona_filialga_biriktir(salon_id):
    """Ikkinchi filial qo'shilishi (yoki qayta yoqilishi) oldidan: hozir bitta faol filial bo'lsa, filialsiz libos, dona, faol
    zakazlar va sotuvchi/kassirlar o'shanikiga yoziladi — bitta filialda ular shu joyniki edi. Aks holda yangi filial qo'shilgan zahoti eski
    filial sotuvchilari butun katalogni va ishdagi zakazlarni ko'rmay qolardi. Yangi filial bo'sh boshlanadi."""
    m = _modellar(None)
    faol = list(m['Filial'].objects.filter(salon_id=salon_id, faol=True).values_list('id', flat=True))
    if len(faol) != 1:
        return 0
    f = faol[0]
    yagona_kassaga_ol(salon_id)
    # filialsiz sotuvchi/kassir ham (salon filialsiz boshlagan, filial keyin qo'shilgan): bitta filialda u shu joyda ishlaydi;
    # biriktirilmasa ikkinchi filialdan keyin ilovada ham, Telegramda ham hech narsa ko'rmay qolardi (`xodim_filiali`)
    from .models import Xodim
    Xodim.objects.filter(salon_id=salon_id, faol=True, filial__isnull=True).exclude(rol=Xodim.Rol.RAHBAR).update(filial_id=f)
    return (m['Libos'].objects.filter(salon_id=salon_id, filial__isnull=True).exclude(holat__in=OLIK_LIBOS).update(filial_id=f)
            + m['AksessuarDona'].objects.filter(salon_id=salon_id, filial__isnull=True).exclude(holat='arxiv').update(filial_id=f)
            + m['Zakaz'].objects.filter(salon_id=salon_id, filial__isnull=True, holat__in=FAOL_ZAKAZ).update(filial_id=f))


def _modellar(m):
    if m:
        return m
    from apps.bookings.models import AksessuarBron
    from apps.catalog.models import AksessuarDona, Libos
    from apps.orders.models import Zakaz, ZakazPozitsiya

    from .models import Filial
    return {'Filial': Filial, 'Libos': Libos, 'AksessuarDona': AksessuarDona, 'Zakaz': Zakaz,
            'ZakazPozitsiya': ZakazPozitsiya, 'AksessuarBron': AksessuarBron}


def _sotuvchi_filiali(salon_id, m, faol, zakazlar=()):
    """(maqsad, bogliq): maqsad — faol zakaz qaysi filialniki bo'ladi (o'z filiali yoki uni yozgan sotuvchining faol
    filiali; rahbar yozgan filialsiz zakaz — noma'lum); bogliq — zakaz bilan bitta filialsiz libos/donani bo'lishgan zakazlar."""
    egalar = {}
    for yozuv, yol in ((m['ZakazPozitsiya'], 'libos'), (m['AksessuarBron'], 'dona')):
        for zid, oid in (yozuv.objects.filter(zakaz__salon_id=salon_id, zakaz__holat__in=FAOL_ZAKAZ)
                         .filter(Q(**{f'{yol}__filial__isnull': True}) | Q(**{f'{yol}__filial__faol': False}))
                         .values_list('zakaz_id', f'{yol}_id')):
            egalar.setdefault((yol, oid), set()).add(zid)
    bogliq = {}
    for zidlar in egalar.values():
        for z in zidlar:
            bogliq.setdefault(z, set()).update(zidlar)
    maqsad = {}
    for zid, fid, sfid, rol in (m['Zakaz'].objects.filter(id__in=list(set(bogliq) | set(zakazlar)) or [0])
                                .values_list('id', 'filial_id', 'sotuvchi__filial_id', 'sotuvchi__rol')):
        maqsad[zid] = fid if fid in faol else (sfid if sfid in faol and rol != 'rahbar' else None)
    return maqsad, bogliq


def zakazlarni_ergashtir(salon_id, m=None, zakaz_idlari=None):
    """Filialsiz faol zakaz — liboslari va donalari turgan yagona filialga. Nechta biriktirilgani qaytadi."""
    m = _modellar(m)
    faol = set(m['Filial'].objects.filter(salon_id=salon_id, faol=True).values_list('id', flat=True))
    qs = m['Zakaz'].objects.filter(biriktirilmagan(), salon_id=salon_id, holat__in=FAOL_ZAKAZ)
    if zakaz_idlari is not None:
        qs = qs.filter(id__in=list(zakaz_idlari))
    zakazlar = list(qs.values_list('id', flat=True))
    if not zakazlar:
        return 0
    joy = {}
    for zid, fid in m['ZakazPozitsiya'].objects.filter(zakaz_id__in=zakazlar).values_list('zakaz_id', 'libos__filial_id'):
        joy.setdefault(zid, set()).add(fid)
    for zid, fid in m['AksessuarBron'].objects.filter(zakaz_id__in=zakazlar).values_list('zakaz_id', 'dona__filial_id'):
        joy.setdefault(zid, set()).add(fid)
    maqsad, bogliq = _sotuvchi_filiali(salon_id, m, faol, zakazlar)
    soni = 0
    for zid in zakazlar:
        joyi = joy.get(zid, set())
        f = joyi & faol
        if len(f) == 1:  # liboslari/donalari bitta filialda (bir qismi filialsiz bo'lishi mumkin)
            fid = f.pop()
        elif not (joyi - {None}) and maqsad.get(zid) and all(maqsad.get(y) == maqsad[zid] for y in bogliq.get(zid, ())):
            # liboslari ham filialsiz — zakazni yozgan sotuvchining filiali; faqat shu libos/donalardan foydalanayotgan
            # boshqa faol zakazlar ham o'sha filialniki bo'lsa (aks holda bitta libos ikki filial o'rtasida bo'linib qolardi)
            fid = maqsad[zid]
        else:
            continue
        soni += m['Zakaz'].objects.filter(id=zid).update(filial_id=fid)
    return soni


def avtomatik_biriktir(salon_id, m=None):
    """Shubhasiz holatlarni o'zi biriktiradi: {'zakaz': n, 'libos': n, 'dona': n}."""
    migratsiyada = m is not None  # eski migratsiya (0065) tarixiy modellarni beradi — kassaga tegmaydi
    m = _modellar(m)
    faol = set(m['Filial'].objects.filter(salon_id=salon_id, faol=True).values_list('id', flat=True))
    natija = {'zakaz': zakazlarni_ergashtir(salon_id, m), 'libos': 0, 'dona': 0}
    for turi, model, yozuv, yol in (('libos', m['Libos'], m['ZakazPozitsiya'], 'libos_id'),
                                    ('dona', m['AksessuarDona'], m['AksessuarBron'], 'dona_id')):
        idlar = list(model.objects.filter(biriktirilmagan(), salon_id=salon_id).exclude(holat__in=OLIK_LIBOS)
                     .values_list('id', flat=True))
        joy = {}
        for oid, fid in (yozuv.objects.filter(**{f'{yol}__in': idlar}, zakaz__holat__in=FAOL_ZAKAZ)
                         .values_list(yol, 'zakaz__filial_id')):
            joy.setdefault(oid, set()).add(fid)
        for oid, f in joy.items():
            if None not in f and len(f & faol) == 1 and len(f) == 1:
                natija[turi] += model.objects.filter(id=oid).update(filial_id=f.pop())
    natija['zakaz'] += zakazlarni_ergashtir(salon_id, m)
    if not migratsiyada:
        yagona_kassaga_ol(salon_id)  # filiallar soni o'zgargan bo'lishi mumkin (0 → 1, 2 → 1)
        from apps.orders.mijoz_filiali import mijozlarni_moslash
        mijozlarni_moslash(salon_id)  # zakaz filiali o'zgargan bo'lsa, mijoz yozuvi ham o'sha filialga (mijoz — filialniki)
    return natija
