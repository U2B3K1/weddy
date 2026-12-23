"""Rahbar kassadagi yig'ilgan pulni oladi (egasi, 2026-12-14: «rahbar bir necha kunda bir borib pullarni olishi mumkin»).

Oxirgi olishdan keyin yig'ilgan pul: naqd (olinadi), terminal va o'tkazma (kassada yotmaydi — ma'lumot). Tasdiqlangach yangi
hisob boshlanadi. Telegramda («💰 Pulni olish») va ilovada (Kassa → Pul olish) bir xil hisob.

Yopilgan kunlar puli bugungisiga aralashmaydi: chegara — smena. Ochiq smenada yopilgan kunlar puli — boshlang'ich qoldiq
(ochuvchi sanagan) minus undan shu smenada olingani; ochiq smenaning qolgan naqdi — bugungi pul, alohida so'raladi.
Summa kassadagi haqiqiy hisobdan olinadi (`kassa_hisobot`, `Smena.seyfda`), turlar bo'yicha hisobot uni tushuntiradi.

Garov ajratilmaydi (egasi: «galochka ham shart emas, oxirida beradigan pulidan qaytariladi»): hamma naqd olinadi, garov keyin
kassaga tushgan puldan qaytariladi. Hisobotda garov alohida qatorda ko'rinadi.
"""
from collections import defaultdict

from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from apps.tenants.models import Filial, Xodim, jurnalga_yoz

from .models import KassaTopshirish, PulOlish, Smena, SmenaIshtirokchi, Tolov
from .services import KassaXatosi, kassa_hisobot, ochiq_smena, oxirgi_yopilgan, xodim_qoldigi

T, U = Tolov.Tur, Tolov.Usul
USTUNLAR = ('naqd', 'karta', 'otkazma')  # Click/Payme (hozir ishlatilmaydi) ham bank puli — o'tkazmaga qo'shiladi
AVANS, QOLDIQ, JARIMA, GAROV, GAROV_QAYTDI, QAYTARILDI, XARAJAT, QOSHILDI, BERILGAN, AVVALGI, ISHLATILDI, FARQ, YETMAGAN, YOLDA, TUZATILDI = (
    'Avans (bron uchun zaklad)', "Ijara qolgan to'lovi", 'Jarima', 'Garov olindi', 'Garov qaytarildi', 'Mijozga qaytarilgan pul', 'Xarajatlar',
    "Kassaga qo'shilgan pul", 'Rahbarga berilgan', 'Avvalgi qoldiq', 'Bugun shu puldan ishlatilgan', 'Sanashdagi farq',
    'Kassada yetmagan naqd', 'Hamkasbga berilgan, hali qabul qilinmagan',
    "Olingandan keyin tuzatilgan to'lov")
BUGUN_OLINDI = 'Yopilgan kunlar pulidan olindi'
# Zaklad (avans) alohida qator: egasi uni «garov» deydi — oxirgi to'lovdan ayiriladi (2026-12-14). GAROV — libos berilganda olinadigani
QATORLAR = ((AVANS, (T.AVANS,), 1), (QOLDIQ, (T.QOLDIQ,), 1), (JARIMA, (T.JARIMA,), 1), (GAROV, (T.ZALOG,), 1),
            (GAROV_QAYTDI, (T.ZALOG_QAYTARISH,), -1), (QAYTARILDI, (T.VOZVRAT,), -1), (XARAJAT, (T.XARAJAT,), -1),
            (QOSHILDI, (T.KIRITISH,), 1), (BERILGAN, (T.INKASSATSIYA,), -1))


class PulOzgardi(KassaXatosi):
    """Ko'rsatilgandan keyin kassa o'zgargan (boshqa rahbar olgan, kun yopilgan, pul ishlatilgan): yangi hisob ko'rsatiladi."""


def kassa_holati(salon, filial_id):
    """Kassa (filial yoki None — umumiy) bo'shmi: 'ochiq' — smenasi ochiq, 'pul' — oxirgi smena seyfda pul qoldirgan, None — bo'sh.
    `kassalar` va filialni o'chirish (`FilialView`) shu bitta ta'rifdan foydalanadi."""
    oxirgi = Smena.objects.filter(salon=salon, filial_id=filial_id).order_by('-ochilgan', '-id').first()
    if not oxirgi:
        return None
    if oxirgi.yopilgan is None:
        return 'ochiq'
    return 'pul' if (oxirgi.seyfda or 0) > 0 else None


def kassalar(salon):
    """Pul turishi mumkin bo'lgan kassalar: filial yoki None (umumiy). Faol filial bo'lsa — filiallar (kassa doim alohida,
    2026-12-22), aks holda umumiy. Smenasi ochiq yoki puli qolgan eski kassa ham (pul ko'rinmay qolmasin)."""
    from .services import filialli_kassa
    filialli = filialli_kassa(salon)
    idlar = set() if filialli else {None}
    for fid in set(Smena.objects.filter(salon=salon).values_list('filial_id', flat=True)):
        if (fid is not None) == filialli or kassa_holati(salon, fid):
            idlar.add(fid)
    filiallar = {f.id: f for f in Filial.objects.filter(salon=salon, id__in=[i for i in idlar if i])}
    return ([None] if None in idlar else []) + [filiallar[i] for i in sorted(filiallar)]


def _joriy_smena(salon, filial, qulf):
    """Kassaning ochiq, bo'lmasa oxirgi yopilgan smenasi. Qulf bilan: shu orada ochilgan yoki yopilgan bo'lsa — yangisi."""
    for _ in range(4):
        smena = ochiq_smena(salon, filial) or oxirgi_yopilgan(salon, filial)
        if not smena or not qulf:
            return smena
        smena = Smena.objects.select_for_update(of=('self',)).get(id=smena.id)
        yangi = ochiq_smena(salon, filial) or oxirgi_yopilgan(salon, filial)
        if yangi.id == smena.id:
            return smena
    raise PulOzgardi("Kassa hozir band. Birozdan keyin qayta urinib ko'ring.", kod='ozgardi')


def _chegara(salon, filial, oxirgi):
    """(vaqt, avvalgi qoldiq | None): qaysi paytdan keyingi pul hisoblanadi. Smena yopilganda hamma naqd rahbarga berilgan
    bo'lsa — o'sha ham yangi hisob boshi. Hech qachon olinmagan bo'lsa — rahbarga oxirgi berilgan payt yoki boshidan."""
    berilgan = KassaTopshirish.objects.filter(salon=salon, smena__filial=filial, rahbarga=True, pul_olish__isnull=True)
    yopishda = (berilgan.filter(smena_yopishda=True, smena__yopilgan__isnull=False).order_by('-smena__yopilgan')
                .values_list('smena__yopilgan', flat=True).first())
    if oxirgi and (not yopishda or oxirgi.chegara >= yopishda):
        return oxirgi.chegara, oxirgi.qoldi
    if yopishda:
        return yopishda, 0
    # ochiq smenada bergani emas: u yopilgan kunlar hisobidan ayirilgan qator bo'lib ko'rinadi
    return (berilgan.filter(smena__yopilgan__isnull=False).order_by('-yaratilgan').values_list('yaratilgan', flat=True).first(), None)


def _harakatlar(salon, smenalar, chegara):
    """Turlar bo'yicha jadval: {nom: {'naqd', 'karta', 'otkazma'}} (chiqim manfiy), xarajat moddalari va tasdiqlanmagan o'tkazma."""
    q = Tolov.objects.filter(Tolov.HAQIQIY, salon=salon, smena__in=smenalar).exclude(topshirish__pul_olish__isnull=False)
    if chegara:
        q = q.filter(vaqt__gt=chegara)
    tur_jami = defaultdict(lambda: dict.fromkeys(USTUNLAR, 0))
    for r in q.values('tur', 'usul').annotate(s=Sum('summa')):
        tur_jami[r['tur']][r['usul'] if r['usul'] in USTUNLAR else 'otkazma'] += r['s']
    jadval = {nom: {u: belgi * sum(tur_jami[t][u] for t in turlar) for u in USTUNLAR} for nom, turlar, belgi in QATORLAR}
    from apps.finance.moddalar import modda_nomlari
    nomlar = modda_nomlari(salon)
    moddalar = [[nomlar.get(r['xarajat__modda'], r['xarajat__modda'] or 'Boshqa'), r['s']] for r in
                q.filter(tur=T.XARAJAT).values('xarajat__modda').annotate(s=Sum('summa')).order_by('-s')]
    kutmoqda = q.filter(tasdiq=Tolov.Tasdiq.KUTILMOQDA).aggregate(s=Sum('summa'))['s'] or 0
    return jadval, moddalar, kutmoqda


def _olingan_tolovlar(smena, chegara):
    """Smenaning chegaragacha bo'lgan avans va qoldiqlari ustunlar bo'yicha — olishda saqlanadi, keyin tuzatilgani bilinadi."""
    r = dict.fromkeys(USTUNLAR, 0)
    for usul, s in (smena.tolovlar.filter(tur__in=(T.AVANS, T.QOLDIQ), vaqt__lte=chegara).values_list('usul').annotate(s=Sum('summa'))):
        r[usul if usul in USTUNLAR else 'otkazma'] += s
    return r


def _tuzatilgan(harakat, oxirgi, chegara):
    """Rahbar pulni olgandan keyin o'sha to'lov tuzatilgan (naqd → terminal, summasi): farqi yangi hisobda o'z qatorida,
    avval «Sanashdagi farq» bo'lib chiqardi (338)."""
    edi = (oxirgi.hisobot or {}).get('tolovlar') if oxirgi and oxirgi.chegara == chegara else None
    if edi:
        hozir = _olingan_tolovlar(oxirgi.smena, chegara)
        harakat[0][TUZATILDI] = {u: hozir[u] - edi.get(u, 0) for u in USTUNLAR}
    return harakat


def _hisobot(harakat, naqd, avvalgi=None, **qoshimcha):
    """Ekran va xabar uchun hisobot. Naqd ustuni yig'indisi aynan `naqd` ga teng: harakatlarda yo'q qismi — «Avvalgi qoldiq»
    (birinchi marta) yoki «Sanashdagi farq» (kam yoki ortiq sanalgan pul)."""
    jadval, moddalar, kutmoqda = harakat
    for nom, summa in qoshimcha.pop('naqd_qatorlar', ()):
        jadval.setdefault(nom, dict.fromkeys(USTUNLAR, 0))['naqd'] += summa
    # Garov yoki pul kassada bor naqddan ko'p qaytarilgan (masalan, rahbar hamma pulni olgach): yetmagani sanash farqi emas
    if (yetmagan := qoshimcha.pop('yetmagan', 0)):
        jadval[YETMAGAN] = {**dict.fromkeys(USTUNLAR, 0), 'naqd': yetmagan}
    qolgan = naqd - sum(v['naqd'] for v in jadval.values())
    if avvalgi is None:
        jadval[AVVALGI] = {**dict.fromkeys(USTUNLAR, 0), 'naqd': qolgan}
    else:
        jadval[AVVALGI] = {**dict.fromkeys(USTUNLAR, 0), 'naqd': avvalgi}
        jadval[FARQ] = {**dict.fromkeys(USTUNLAR, 0), 'naqd': qolgan - avvalgi}
    qatorlar = [{'nomi': nom, **v} for nom, v in jadval.items() if any(v.values())]
    return {'qatorlar': qatorlar, 'xarajatlar': moddalar, 'tasdiqlanmagan': kutmoqda,
            **{u: sum(q[u] for q in qatorlar) for u in USTUNLAR}}


def holat(salon, filial=None, qulf=False):
    """Bitta kassa: olinadigan pul va uning hisoboti. Smena hech ochilmagan bo'lsa — None."""
    smena = _joriy_smena(salon, filial, qulf)
    if not smena:
        return None
    olishlar = PulOlish.objects.filter(salon=salon, filial=filial)
    oxirgi = olishlar.select_related('rahbar', 'smena').order_by('-id').first()
    chegara, avvalgi = _chegara(salon, filial, oxirgi)
    ochiq = smena.yopilgan is None
    yopilganlar = Smena.objects.filter(salon=salon, filial=filial, yopilgan__isnull=False)
    if chegara:
        yopilganlar = yopilganlar.filter(yopilgan__gt=chegara)
    yopilganlar = list(yopilganlar.order_by('yopilgan'))
    yetmagan = sum(max(0, -(s.hisobdagi_qoldiq or 0)) for s in yopilganlar)
    bugun = None
    yolda = 0
    qismlar = []  # ochiq smenada: kimning qo'lida qancha
    if ochiq:
        kassada = kassa_hisobot(smena)['hisobdagi_qoldiq']
        faol = [i.xodim for i in SmenaIshtirokchi.objects.filter(smena=smena, chiqqan=None).select_related('xodim').order_by('id')]
        faol.sort(key=lambda x: x.id != smena.ochgan_id)  # seyfdagi pul ochgan xodimda
        qismlar = [(x, q) for x in faol if (q := xodim_qoldigi(smena, x)) > 0]
        # hamkasbga berilib hali qabul qilinmagan pul kassada, lekin hech kimning hisobida emas: olinmaydi, o'z qatorida
        # ko'rinadi — avval «ishlatilgan» va «Sanashdagi farq» bo'lib chiqardi (338)
        yolda = smena.topshiriqlar.filter(holat=KassaTopshirish.Holat.KUTILMOQDA, rahbarga=False).aggregate(s=Sum('summa'))['s'] or 0
        kassada -= yolda
        jami = max(0, min(kassada, sum(q for _, q in qismlar)))
        bugun_olingan = bool(chegara and chegara > smena.ochilgan)  # bugungisi ham olingan: yangi hisob shu smenaning ichidan
        boshi = 0 if bugun_olingan else max(
            0, smena.boshlangich_qoldiq - (olishlar.filter(smena=smena).aggregate(s=Sum('eski'))['s'] or 0))
        # xodim shu smenada rahbarga bergani avval yopilgan kunlar pulidan hisoblanadi (rahbar o'shani olgani kelgan)
        berilgan = (Tolov.objects.filter(smena=smena, tur=T.INKASSATSIYA).exclude(topshirish__pul_olish__isnull=False)
                    .aggregate(s=Sum('summa'))['s'] or 0)
        berilgan = min(berilgan, boshi)
        eski = min(boshi - berilgan, jami)
        yolda_eski = min(yolda, boshi - berilgan - eski)
        ishlatildi = boshi - berilgan - eski - yolda_eski
        bugungi = _harakatlar(salon, [smena], chegara)
        if bugun_olingan:
            _tuzatilgan(bugungi, oxirgi, chegara)
        bugun = _hisobot(bugungi, jami - eski, (avvalgi or 0) if bugun_olingan else 0,
                         naqd_qatorlar=[(BERILGAN, berilgan), (BUGUN_OLINDI, ishlatildi), (YOLDA, yolda_eski - yolda)], yetmagan=max(0, -kassada))
        eskilar = _harakatlar(salon, yopilganlar, chegara)
        if not bugun_olingan:
            _tuzatilgan(eskilar, oxirgi, chegara)
        eski_hisobot = _hisobot(eskilar, eski, 0 if bugun_olingan else avvalgi,
                                naqd_qatorlar=[(BERILGAN, -berilgan), (ISHLATILDI, -ishlatildi), (YOLDA, -yolda_eski)], yetmagan=yetmagan)
    else:
        eski = jami = max(0, smena.seyfda if smena.seyfda is not None else smena.fakt_qoldiq or 0)
        boshi = jami
        eski_hisobot = _hisobot(_tuzatilgan(_harakatlar(salon, yopilganlar, chegara), oxirgi, chegara), eski, avvalgi, yetmagan=yetmagan)
    kunlar = sorted({s.sana for s in yopilganlar})
    kutmoqda = (KassaTopshirish.objects.filter(salon=salon, smena__filial=filial, rahbarga=True, holat=KassaTopshirish.Holat.KUTILMOQDA)
                .aggregate(s=Sum('summa'))['s'] or 0)
    from .services import filialli_kassa
    return {
        # filiallari bor salonda filialsiz kassa — «Umumiy kassa» (filiallardan oldingi): ekranda va botda shu nom bilan
        'umumiy': filial is None and filialli_kassa(salon),
        'filial': filial, 'smena': smena, 'ochiq': ochiq, 'eski': eski, 'jami': jami, 'boshi': boshi, 'yolda': yolda, 'qismlar': qismlar,
        'dan': kunlar[0] if kunlar else None, 'gacha': kunlar[-1] if kunlar else None, 'kun': len(kunlar),
        'oxirgi': oxirgi, 'hisobot': eski_hisobot, 'bugun': bugun, 'kutmoqda': kutmoqda,
        # o'zi yopilgan oxirgi kun puli hali hech kim tomonidan sanalmagan
        'sanalmagan': bool(not ochiq and smena.avtomatik and eski), 'yopilgan': yopilganlar[-1].yopilgan if yopilganlar else chegara,
    }


@transaction.atomic
def pul_ol(*, salon, rahbar, filial, summa, eski, oxirgi_id):
    """Rahbar pulni sanab oldi. `eski` va `oxirgi_id` — unga ko'rsatilgan hisob: o'zgargan bo'lsa yozilmaydi (ikki marta bosish,
    ikki rahbar, yarim tunda kun yopilishi). `summa` yopilgan kunlar pulidan ko'p bo'lsa — ortig'i bugungi puldan."""
    if rahbar.salon_id != salon.id or rahbar.rol != Xodim.Rol.RAHBAR or not rahbar.faol:
        raise KassaXatosi('Kassadan pulni faqat rahbar oladi.')
    if summa <= 0:
        raise KassaXatosi("Summa musbat bo'lishi kerak.")
    h = holat(salon, filial, qulf=True)
    if not h:
        raise KassaXatosi("Kassada olinadigan naqd yo'q.")
    oxirgi = h['oxirgi']
    if (oxirgi.id if oxirgi else 0) != (oxirgi_id or 0):
        from apps.notify.services import som
        raise PulOzgardi(f"Pul allaqachon olingan: {oxirgi.rahbar.ism}, {timezone.localtime(oxirgi.vaqt):%d.%m.%Y %H:%M}, "
                         f"{som(oxirgi.summa)}." if oxirgi else "Kassa hisobi o'zgardi.", kod='ozgardi')
    if h['eski'] != eski:
        raise PulOzgardi("Kassa hisobi o'zgardi. Yangi summani ko'rib, qaytadan tasdiqlang.", kod='ozgardi')
    if summa > h['jami']:
        from apps.notify.services import som
        raise KassaXatosi(f"Kassada hisob bo'yicha {som(h['jami'])} bor — bundan ko'p olib bo'lmaydi.")
    smena, hozir = h['smena'], timezone.now()
    eskidan = min(summa, h['eski'])
    bugungi = summa > h['eski']
    olish = PulOlish(salon=salon, filial=filial, smena=smena, rahbar=rahbar, vaqt=hozir, summa=summa, eski=eskidan,
                     kutilgan=h['jami'] if bugungi else h['eski'], dan=h['dan'], gacha=h['gacha'], kun=h['kun'], bugungi=bugungi,
                     chegara=hozir if bugungi else h['yopilgan'] or smena.ochilgan,
                     hisobot={'eski': h['hisobot'], 'bugun': h['bugun'] if bugungi else None})
    # Keyingi hisob shu puldan boshlanadi: yopilgan kunlardan qolgani yoki (bugungisi ham olinsa) kassada qolgan hammasi
    olish.qoldi = h['jami'] + h['yolda'] - summa if bugungi else h['boshi'] - eskidan
    olish.hisobot['tolovlar'] = _olingan_tolovlar(smena, olish.chegara)
    olish.save()
    if h['ochiq']:
        berganlar, qoldi = [], summa
        for x, bor in h['qismlar']:
            q = min(bor, qoldi)
            if q > 0:
                _yoz(olish, smena, x, q)
                berganlar.append((x, q))
                qoldi -= q
    else:
        _yoz(olish, smena, rahbar, summa, yopiq=True)
        # ertaga ochuvchi sanog'i shunga solishtiriladi — olingan pul kamomad bo'lib chiqmaydi
        smena.seyfda = h['jami'] - summa
        smena.save(update_fields=['seyfda'])
        berganlar = [(i.xodim, 0) for i in smena.ishtirokchilar.filter(chiqqan=smena.yopilgan).select_related('xodim')]
    jurnalga_yoz(salon, rahbar, 'pul_olindi', filial.nomi if filial else ('Umumiy kassa' if h['umumiy'] else 'kassa'),
                 f"kassada {h['jami']}", f'olindi {summa}')
    _xabarlar(olish, berganlar, h['jami'] - summa)
    return olish


def _yoz(olish, smena, kimdan, summa, yopiq=False):
    """Pul kassadan chiqadi — xarajat emas, foydaga ta'sir qilmaydi. Tasdiq kerak emas: sanagan rahbarning o'zi."""
    t = Tolov.objects.create(salon=smena.salon, smena=smena, tur=T.INKASSATSIYA, summa=summa, xodim=kimdan,
                             izoh=f'{olish.rahbar.ism} kassadan pulni oldi')
    KassaTopshirish.objects.create(
        salon=smena.salon, smena=smena, kimdan=kimdan, kimga=olish.rahbar, rahbarga=True, toliq=False, smena_yopishda=yopiq,
        tolov=t, hisobdagi=summa, summa=summa, qabul_summa=summa, holat=KassaTopshirish.Holat.QABUL, qabul_vaqti=olish.vaqt,
        pul_olish=olish)


def _xabarlar(olish, berganlar, qoldi):
    from apps.notify.services import rahbarlarga, som, xabar_yoz
    from .services import filialli_kassa
    joy = f' · {olish.filial.nomi}' if olish.filial_id else ''
    if not olish.filial_id and filialli_kassa(olish.salon):  # filiallari bor salonda filialsiz kassa — nomi bilan
        bosh = f'💰 {olish.rahbar.ism} kassadan {som(olish.summa)} naqd oldi · Umumiy kassa.'
    else:
        bosh = f'💰 {olish.rahbar.ism} kassadan {som(olish.summa)} naqd oldi{joy}.'
    qolgan = f'Kassada qoldi: {som(qoldi)}.'
    for x, q in berganlar:
        if x.rol == Xodim.Rol.RAHBAR:
            continue  # rahbarlar pastda
        qatorlar = [bosh] + ([f'Shundan sizning hisobingizdan: {som(q)}.'] if q else []) + [qolgan]
        xabar_yoz(x, 'pul_olindi', '\n'.join(qatorlar))
    rahbarlarga(olish.salon, 'pul_olindi', '\n'.join([bosh, qolgan]), ozidan_tashqari=olish.rahbar)


# ---------- ko'rinishlar ----------

def holat_json(h):
    o = h['oxirgi']
    return {'filial': h['filial'].id if h['filial'] else None, 'filial_nomi': h['filial'].nomi if h['filial'] else None,
            'umumiy': h['umumiy'], 'ochiq': h['ochiq'], 'eski': h['eski'], 'jami': h['jami'], 'dan': h['dan'], 'gacha': h['gacha'], 'kun': h['kun'],
            'smena_sana': h['smena'].sana, 'sanalmagan': h['sanalmagan'], 'kutmoqda': h['kutmoqda'],
            'hisobot': h['hisobot'], 'bugun': h['bugun'], 'oxirgi_id': o.id if o else 0,
            'oxirgi': {'vaqt': o.vaqt, 'rahbar': o.rahbar.ism, 'summa': o.summa} if o else None}


def olish_json(o, filialli=False):
    """`filialli` — salonda faol filial bor: filialsiz olish «Umumiy kassa» dan (ekranda nomsiz qolmasin)."""
    return {'id': o.id, 'vaqt': o.vaqt, 'rahbar': o.rahbar.ism, 'filial_nomi': o.filial.nomi if o.filial_id else None,
            'umumiy': filialli and not o.filial_id,
            'summa': o.summa, 'kutilgan': o.kutilgan, 'dan': o.dan, 'gacha': o.gacha, 'kun': o.kun, 'bugungi': o.bugungi,
            'hisobot': o.hisobot}


def _blok(h, ustun):
    """Xabar qatorlari: bitta pul turi (naqd, terminal, o'tkazma) nimalardan yig'ilgani."""
    from apps.notify.services import som
    qatorlar = []
    for q in h['qatorlar']:
        if q[ustun]:
            nomi, summa = q['nomi'], som(q[ustun])
            qatorlar.append(f'• {nomi}: {summa}')
            if nomi == XARAJAT and ustun == 'naqd':
                for modda, s in h['xarajatlar']:
                    qatorlar.append(f'   – {modda}: {som(s)}')
    return qatorlar


def matn(h):
    """Telegram xabari. Har qator alohida — ruscha rahbarga qatorma-qator o'giriladi."""
    from apps.notify.services import som
    r, o, b = h['hisobot'], h['oxirgi'], h['bugun']
    qatorlar = [f"💰 Kassadagi pul · {h['filial'].nomi}" if h['filial'] else
                "💰 Kassadagi pul · Umumiy kassa" if h['umumiy'] else '💰 Kassadagi pul']
    if h['kun'] == 1:
        qatorlar.append(f"{h['dan']:%d.%m.%Y} kuni uchun")
    elif h['kun']:
        qatorlar.append(f"{h['dan']:%d.%m} – {h['gacha']:%d.%m.%Y}, yopilgan kunlar: {h['kun']}")
    if o:
        qatorlar.append(f'Oxirgi marta olingan: {timezone.localtime(o.vaqt):%d.%m.%Y %H:%M}, {o.rahbar.ism}, {som(o.summa)}')
    qatorlar += ['', f"💵 Olinadigan naqd: {som(h['eski'])}", *_blok(r, 'naqd')]
    if r['karta'] or r['otkazma']:
        qatorlar += ['', "Kassada emas, bank orqali kelgan:"]
        if r['karta']:
            qatorlar += [f"💳 Terminal: {som(r['karta'])}", *_blok(r, 'karta')]
        if r['otkazma']:
            qatorlar += [f"📲 O'tkazma: {som(r['otkazma'])}", *_blok(r, 'otkazma')]
        if r['tasdiqlanmagan']:
            qatorlar.append(f"   shundan hali tasdiqlanmagan: {som(r['tasdiqlanmagan'])}")
    if b:
        qatorlar += ['', f"🕐 Ochiq smena ({h['smena'].sana:%d.%m}) hisobi alohida, yuqoridagiga qo'shilmagan:",
                     f"• Naqd: {som(b['naqd'])}"]
        if b['karta']:
            qatorlar.append(f"• Terminal: {som(b['karta'])}")
        if b['otkazma']:
            qatorlar.append(f"• O'tkazma: {som(b['otkazma'])}")
    if h['kutmoqda']:
        qatorlar += ['', f"⚠️ Sizga topshirilgan {som(h['kutmoqda'])} hali qabul qilinmagan — u bu hisobga kirmaydi."]
    if h['sanalmagan']:
        qatorlar += ['', "⚠️ Oxirgi smena o'zi yopilgan, pul sanalmagan. Olishdan oldin sanang."]
    qatorlar += ['', "Pulni xodim bilan sanab, tugmani bosing." if h['jami'] else "Hozir olinadigan naqd yo'q."]
    return '\n'.join(qatorlar)
