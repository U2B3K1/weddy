"""Obuna to'lovlari tarixi: so'rov (rahbar «to'ladim» dedi yoki chek yubordi) → egasining qarori → muddat uzayadi.

Har to'lov bitta qator (`ObunaTolovi`). Qator o'chirilmaydi: xato kiritilgan to'lov «bekor qilingan» bo'lib qoladi
va muddat avvalgi sanaga qaytadi. Pul kelganini faqat platforma egasi tasdiqlaydi (panel yoki botdagi tugma).
"""
import calendar

from django.db import transaction
from django.utils import timezone

from .models import ObunaTolovi, Salon, Tarif

H = ObunaTolovi.Holat
MAKS_OY = 24
MAKS_SUMMA = 10 ** 10


class ObunaXatosi(Exception):
    pass


def keyingi_muddat_va_kun(salon, oylar, bugun=None, yangidan=False):
    """(yangi muddat, asl kun). Muddat hali tugamagan bo'lsa undan, tugagan bo'lsa bugundan boshlab `oylar` oyga.
    `yangidan` — yangi tarifga o'tish: muddat bugundan boshlanadi (eski tarifning qolgan kunlari kuyadi).
    Asl kun (egasi, 2026-12-24): 31.01 → 28.02 → 31.03 — `salon.obuna_kuni` qisqa oyda kesilgan sanani tiklaydi; muddat
    qo'lda o'zgartirilgan bo'lsa (sana saqlangan kunga mos emas) — sananing o'z kuni."""
    bugun = bugun or timezone.localdate()
    muddat = salon.obuna_muddati()
    if yangidan or not muddat or muddat < bugun:
        asos, kun = bugun, bugun.day
    else:
        asos, kun = muddat, salon.obuna_kuni or muddat.day
        if muddat.day != min(kun, calendar.monthrange(muddat.year, muddat.month)[1]):
            kun = muddat.day
    yil, oy = asos.year + (asos.month - 1 + oylar) // 12, (asos.month - 1 + oylar) % 12 + 1
    return asos.replace(year=yil, month=oy, day=min(kun, calendar.monthrange(yil, oy)[1])), kun


def keyingi_muddat(salon, oylar, bugun=None, yangidan=False):
    return keyingi_muddat_va_kun(salon, oylar, bugun, yangidan)[0]


def kuyadigan_kun(salon, bugun=None):
    """Yangi tarifga hozir o'tilsa joriy obuna (yoki sinov) dan kuyadigan kunlar soni."""
    bugun = bugun or timezone.localdate()
    muddat = salon.obuna_muddati()
    return max(0, (muddat - bugun).days) if muddat else 0


def limit_ogohlantirishi(salon, tarif):
    """Yangi tarif limiti salondagi faol xodim/filiallardan kam bo'lsa — ogohlantirish matni (aks holda bo'sh).
    Mavjud xodim va filiallar qoladi, faqat yangisini qo'shish (yoki o'chiqni yoqish) cheklanadi."""
    from .models import Filial, Xodim
    if not tarif:
        return ''
    qatorlar = []
    xodim = Xodim.objects.filter(salon=salon, faol=True).count()
    if xodim > tarif.xodim_limit:
        qatorlar.append(f"⚠️ Salonda {xodim} ta faol xodim bor, «{tarif.nomi}» limiti — {tarif.xodim_limit}. "
                        "Mavjudlari ishlayveradi, yangi xodim qo'shib bo'lmaydi.")
    filial = Filial.objects.filter(salon=salon, faol=True).count()
    if filial > tarif.filial_limit:
        qatorlar.append(f"⚠️ Salonda {filial} ta faol filial bor, «{tarif.nomi}» limiti — {tarif.filial_limit}. "
                        "Mavjudlari ishlayveradi, yangi filial ochib bo'lmaydi.")
    return '\n'.join(qatorlar)


def jurnal_tarif(salon, eski_tarif, kim=''):
    """Salon jurnaliga: tarif eski → yangi (kim yoki qayerdan)."""
    from .models import jurnalga_yoz
    t = salon.tarif
    jurnalga_yoz(salon, None, 'platforma_tarif_ozgardi', 'tarif',
                 eski_tarif.nomi if eski_tarif else '', (t.nomi if t else '') + (f' ({kim})' if kim else ''))


def tarif_ozgardi(salon, eski_tarif, kim=''):
    """Salon tarifi almashgandan keyin (bot, Mini App va veb panel — bitta joyda): salon jurnaliga yozuv va rahbarlarga
    xabar — yangi tarif, oylik narx; premiumga (o'z brendi) o'tsa — logo qayerda qo'yilishi, premiumdan tushsa — ilova
    yana Libosa logosida (salon logosi o'chmaydi, premiumga qaytsa yana chiqadi). Obuna muddati o'zgarmaydi."""
    t = salon.tarif
    jurnal_tarif(salon, eski_tarif, kim)
    if not t:
        return
    from apps.notify.services import som
    # qatorlar alohida f-satr — ruscha rahbarga navbatda qatorma-qator o'giriladi (notify/til.py)
    qatorlar = [f"📦 {salon.nomi}: tarif o'zgardi — «{t.nomi}»."]
    if t.oylik_narx:
        qatorlar.append(f"Oylik to'lov: {som(t.oylik_narx)}. Obuna muddati o'zgarmadi.")
    qatorlar += brend_maslahati(eski_tarif, t)
    _rahbarlarga(salon, '\n'.join(qatorlar), f'tarif:{salon.id}:{t.id}:{timezone.now():%Y%m%d%H%M%S}')


def brend_maslahati(eski_tarif, yangi_tarif):
    """Premium ochilsa/yopilsa rahbarga qo'shimcha qatorlar (tarif xabari va to'lov cheki uchun bir xil)."""
    eski_brend = bool(eski_tarif and eski_tarif.brending)
    if yangi_tarif.brending and not eski_brend:
        return ["Endi o'z logongiz va dastur ikonkangizni qo'yishingiz mumkin: Sozlama → «Dastur ko'rinishi».",
                "Telefonga o'rnatilgan dastur ikonkasi yangilanmasa, dasturni o'chirib, qayta o'rnating."]
    if eski_brend and not yangi_tarif.brending:
        return ["Ilova yana Libosa logosi bilan ishlaydi. Yuklangan logongiz saqlanib qoladi."]
    return []


def brending_ozgardi(tarif):
    """Platforma egasi tarifdagi «O'z brendi» belgisini almashtirdi — shu tarifdagi har bir salon rahbariga xabar."""
    # (630) platformadan chiqqan va o'quv (akademiya) salonlariga emas — boshqa salon tsikllari kabi
    for salon in tarif.salonlar.filter(chiqish_sanasi__isnull=True, oquv=False):
        if tarif.brending:
            matn = '\n'.join([f"👑 {salon.nomi}: tarifingizga «O'z brendi» qo'shildi.",
                              "Endi o'z logongiz va dastur ikonkangizni qo'yishingiz mumkin: Sozlama → «Dastur ko'rinishi»."])
        else:
            matn = '\n'.join([f"📦 {salon.nomi}: tarifingizdan «O'z brendi» olib tashlandi.",
                              "Ilova yana Libosa logosi bilan ishlaydi. Yuklangan logongiz saqlanib qoladi."])
        _rahbarlarga(salon, matn, f'brending:{salon.id}:{int(tarif.brending)}:{timezone.now():%Y%m%d%H%M%S}')


def tarif_yarat(d):
    """Yangi tarif (veb panel va Mini App). `d` — tekshirilgan maydonlar (views_platforma.TarifYaratS)."""
    if Tarif.objects.filter(nomi=d['nomi']).exists():
        raise ObunaXatosi('Bunday tarif bor.')
    return Tarif.objects.create(**d)


def tarif_tahrir(tarif_id, d):
    """Tarifni o'zgartirish yoki yopish. Salon ulangan tarif yopilmaydi; limit kamaysa mavjud xodim/filiallar
    qoladi, faqat yangisini qo'shish cheklanadi. «O'z brendi» o'zgarsa — shu tarifdagi rahbarlarga xabar."""
    t = Tarif.objects.filter(id=tarif_id).first()
    if not t:
        raise ObunaXatosi('Tarif topilmadi.')
    if 'nomi' in d and Tarif.objects.filter(nomi=d['nomi']).exclude(id=t.id).exists():
        raise ObunaXatosi('Bunday tarif bor.')
    if d.get('faol') is False and t.salonlar.exists():
        raise ObunaXatosi(f"Tarifda {t.salonlar.count()} ta salon bor — avval ularni boshqa tarifga o'tkazing.")
    brending_almashdi = 'brending' in d and d['brending'] != t.brending
    for nom, qiymat in d.items():
        setattr(t, nom, qiymat)
    t.save()
    if brending_almashdi:  # shu tarifdagi salonlar premiumni oladi/yo'qotadi — rahbarlar bilsin
        brending_ozgardi(t)
    return t


@transaction.atomic
def tarif_almashtir(salon_id, tarif_id, kim=''):
    """Platforma egasi salon tarifini almashtiradi (botdagi salon kartasi va Mini App)."""
    s = Salon.objects.select_for_update(of=('self',), no_key=True).select_related('tarif').filter(id=salon_id).first()
    if not s:
        raise ObunaXatosi('Salon topilmadi.')
    t = Tarif.objects.filter(id=tarif_id, faol=True).first()
    if not t:
        raise ObunaXatosi('Tarif topilmadi.')
    if s.tarif_id == t.id:
        raise ObunaXatosi(f"{s.nomi} allaqachon «{t.nomi}» tarifida.")
    eski = s.tarif
    s.tarif = t
    s.save(update_fields=['tarif'])
    s.obunani_yangila()
    tarif_ozgardi(s, eski, kim)
    return s


def standart_summa(salon, oylar, tarif=None):
    tarif = tarif or salon.tarif
    return (tarif.oylik_narx if tarif else 0) * oylar


def yangi_tarifmi(tolov, salon):
    """To'lov so'rovi boshqa tarifga o'tish uchunmi (so'ralgan tarif hozirgisidan farq qiladi)."""
    return bool(tolov.tarif_id and tolov.tarif_id != salon.tarif_id)


def _rahbarlarga(salon, matn, kalit):
    """Qaror haqida salon rahbarlariga Telegram xabar. Xabar xatosi to'lovni buzmaydi."""
    def yubor():
        try:
            from apps.notify.services import rahbarlarga
            rahbarlarga(salon, 'obuna_tolovi', matn, kalit=kalit)
        except Exception:  # noqa: BLE001
            pass
    transaction.on_commit(yubor)


@transaction.atomic
def tolov_sorovi(salon, xodim=None, chek_fayl='', chek_tur='', izoh='', tarif=None):
    """Rahbar to'laganini bildirdi. Salonda bitta ochiq so'rov bo'ladi: chek keyin kelsa — o'shanga biriktiriladi
    (ikki so'rov ikki marta qabul qilinib, muddat ikki marta uzayib ketmasin). `tarif` — rahbar yangi tarif uchun
    to'lagan bo'lsa (chek bilan keladi; oxirgi chek nima uchun ekanini belgilaydi)."""
    # Salon qulfi: «to'ladim» va chek bir vaqtda kelsa ikkita ochiq so'rov ochilib, muddat ikki marta uzayardi (329)
    Salon.objects.select_for_update(no_key=True).filter(id=salon.id).first()
    t = ObunaTolovi.objects.select_for_update().filter(salon=salon, holat=H.KUTILMOQDA).order_by('-id').first()
    if not t:
        return ObunaTolovi.objects.create(salon=salon, xodim=xodim, manba=ObunaTolovi.Manba.BOT, chek_fayl=chek_fayl,
                                          chek_tur=chek_tur, izoh=izoh[:300], tarif=tarif)
    if chek_fayl:
        t.chek_fayl, t.chek_tur, t.tarif = chek_fayl, chek_tur, tarif
    if izoh:
        t.izoh = izoh[:300]
    t.xodim = xodim or t.xodim
    t.save(update_fields=['chek_fayl', 'chek_tur', 'izoh', 'xodim', 'tarif'])
    return t


BERILMAGAN = object()


@transaction.atomic
def tolov_qabul(salon_id, oylar, kim, tolov_id=None, summa=None, manba=ObunaTolovi.Manba.PANEL, tarif_id=None,
                kutilgan_obuna=BERILMAGAN):
    """To'lovni qabul qiladi: tarixga yoziladi va obuna `oylar` oyga uzayadi. `tolov_id` — kutayotgan so'rov.
    `tarif_id` — egasi bosgan tugmadagi so'ralgan tarif (0 — tarifsiz): so'rov keyin o'zgargan bo'lsa qabul qilinmaydi.
    `kutilgan_obuna` — tugma bosilgan paytda ko'ringan muddat (panel): qulf ostida boshqacha bo'lsa (ikkinchi bosish yoki
    eski sahifa) to'lov yozilmaydi — aks holda obuna ikki marta uzayardi (739; botdagi muddat kodi kabi)."""
    if not 1 <= oylar <= MAKS_OY:
        raise ObunaXatosi(f"Oy soni 1 dan {MAKS_OY} gacha bo'lishi kerak.")
    s = Salon.objects.select_for_update(of=('self',), no_key=True).select_related('tarif').filter(id=salon_id).first()
    if not s:
        raise ObunaXatosi('Salon topilmadi.')
    if kutilgan_obuna is not BERILMAGAN and s.obuna_tugaydi != kutilgan_obuna:
        raise ObunaXatosi("Obuna shu orada o'zgargan" + (f" (endi {s.obuna_tugaydi:%d.%m.%Y} gacha)" if s.obuna_tugaydi else '')
                          + " — to'lov yozilmadi. Sahifani yangilab, kerak bo'lsa qaytadan kiriting.")
    if tolov_id is None:
        # Rahbarning ochiq so'rovi bo'lsa — to'lov o'shanga yoziladi (cheki va kim bildirgani saqlanadi); aks holda
        # so'rov egada «tekshirilishi kerak» bo'lib qolib ketardi va keyin ikkinchi marta qabul qilinishi mumkin edi
        t = (ObunaTolovi.objects.select_for_update().filter(salon=s, holat=H.KUTILMOQDA).order_by('-id').first()
             or ObunaTolovi(salon=s, manba=manba))
    else:
        t = ObunaTolovi.objects.select_for_update().filter(id=tolov_id, salon=s).first()
        if not t:
            raise ObunaXatosi("To'lov so'rovi topilmadi.")
        if t.holat != H.KUTILMOQDA:
            raise ObunaXatosi(f"Bu so'rov bo'yicha qaror qabul qilingan: {t.get_holat_display().lower()}.")
    # Yangi tarif uchun to'lov: salon shu tarifga o'tadi, muddat bugundan yangidan (eski tarifning qolgan kunlari kuyadi)
    yangi = t.tarif if yangi_tarifmi(t, s) else None
    if yangi and tolov_id is None:
        # Qo'lda kiritilgan to'lov (salon kartasi, panel) rahbarning tarif so'roviga jimgina yozilmasin: tasdiq oynasida
        # eski tarif summasi va muddati ko'rsatilgan edi — natija boshqacha chiqardi
        raise ObunaXatosi(f"Rahbar «{yangi.nomi}» tarifiga o'tish uchun chek yuborgan. Avval shu so'rovni "
                          "«Tekshirish kerak» dan qabul qiling yoki rad eting.")
    if tarif_id is not None and (t.tarif_id or 0) != tarif_id:
        raise ObunaXatosi("So'rov o'zgargan: rahbar boshqa tarif uchun yangi chek yubordi. Oxirgi xabardagi tugmani bosing.")
    if yangi and not yangi.faol:
        raise ObunaXatosi(f"So'ralgan «{yangi.nomi}» tarifi yopilgan — so'rovni rad eting yoki tarifni qayta oching.")
    summa = standart_summa(s, oylar, yangi) if summa is None else summa
    if not 0 <= summa <= MAKS_SUMMA:
        raise ObunaXatosi("Summa noto'g'ri.")
    eski_tarif = s.tarif
    t.holat, t.oylar, t.summa = H.QABUL, oylar, summa
    t.yangi_obuna, kun = keyingi_muddat_va_kun(s, oylar, yangidan=bool(yangi))
    t.eski_obuna, t.eski_kun = s.obuna_tugaydi, s.obuna_kuni
    t.qaror_vaqt, t.qaror_kim = timezone.now(), kim[:64]
    if yangi:
        t.tarif_almashdi, t.eski_tarif = True, eski_tarif
    t.save()
    s.obuna_tugaydi, s.obuna_kuni = t.yangi_obuna, kun
    if yangi:
        s.tarif = yangi
    s.save(update_fields=['obuna_tugaydi', 'obuna_kuni', 'tarif'])
    s.obunani_yangila()
    from apps.notify.services import som
    # Rahbarga to'lov cheki: pul qabul qilingani, qaysi davr uchun va obuna qachongacha
    # qatorlar alohida f-satr — ruscha rahbarga navbatda qatorma-qator o'giriladi (notify/til.py)
    davr = f'{oylar} oy, {som(summa)}' if summa else f'{oylar} oy'
    if yangi:
        qatorlar = [f"🧾 To'lov cheki № {t.id}", f"✅ {s.nomi}: tarif — «{yangi.nomi}», obuna {t.yangi_obuna:%d.%m.%Y} gacha ({davr}).",
                    f"Qabul qilindi: {timezone.localtime(t.qaror_vaqt):%d.%m.%Y %H:%M}", "Yangi tarif muddati bugundan boshlandi."]
        qatorlar += brend_maslahati(eski_tarif, yangi)
        jurnal_tarif(s, eski_tarif, f"to'lov № {t.id}, {kim}")
    else:
        qatorlar = [f"🧾 To'lov cheki № {t.id}", f"✅ {s.nomi}: obuna {t.yangi_obuna:%d.%m.%Y} gacha uzaytirildi ({davr}).",
                    f"Qabul qilindi: {timezone.localtime(t.qaror_vaqt):%d.%m.%Y %H:%M}"]
        if t.eski_obuna:
            qatorlar.append(f"Oldingi muddat: {t.eski_obuna:%d.%m.%Y}")
    _rahbarlarga(s, '\n'.join(qatorlar), f'obuna-tolov:{t.id}:qabul')
    return t


@transaction.atomic
def tolov_rad(tolov_id, kim):
    t = ObunaTolovi.objects.select_for_update(of=('self',)).select_related('salon').filter(id=tolov_id).first()
    if not t:
        raise ObunaXatosi("To'lov so'rovi topilmadi.")
    if t.holat != H.KUTILMOQDA:
        raise ObunaXatosi(f"Bu so'rov bo'yicha qaror qabul qilingan: {t.get_holat_display().lower()}.")
    t.holat, t.qaror_vaqt, t.qaror_kim = H.RAD, timezone.now(), kim[:64]
    t.save(update_fields=['holat', 'qaror_vaqt', 'qaror_kim'])
    _rahbarlarga(t.salon, f"⚠️ {t.salon.nomi}: obuna to'lovi tasdiqlanmadi — pul kelgani ko'rinmadi. "
                 "Platforma egasi bilan bog'laning.", f'obuna-tolov:{t.id}:rad')
    return t


@transaction.atomic
def tolov_bekor(tolov_id, kim):
    """Xato qabul qilingan to'lovni bekor qiladi: muddat avvalgi sanaga qaytadi. Faqat salonning oxirgi to'lovi."""
    # Qulf tartibi qabul qilishdagi kabi: avval salon, keyin to'lov
    s = Salon.objects.select_for_update(no_key=True).filter(
        id__in=ObunaTolovi.objects.filter(id=tolov_id).values('salon')).first()
    t = ObunaTolovi.objects.select_for_update().filter(id=tolov_id).first()
    if not s or not t:
        raise ObunaXatosi("To'lov topilmadi.")
    if t.holat != H.QABUL:
        raise ObunaXatosi("Faqat qabul qilingan to'lov bekor qilinadi.")
    oxirgi = ObunaTolovi.objects.filter(salon=s, holat=H.QABUL).order_by('-qaror_vaqt', '-id').first()
    if oxirgi.id != t.id:
        raise ObunaXatosi("Faqat salonning oxirgi to'lovi bekor qilinadi.")
    if s.obuna_tugaydi != t.yangi_obuna:
        raise ObunaXatosi("Obuna sanasi shu to'lovdan keyin qo'lda o'zgartirilgan — sanani o'zingiz tuzating.")
    t.holat, t.bekor_vaqt, t.bekor_kim = H.BEKOR, timezone.now(), kim[:64]
    t.save(update_fields=['holat', 'bekor_vaqt', 'bekor_kim'])
    s.obuna_tugaydi, s.obuna_kuni = t.eski_obuna, t.eski_kun
    tarif_qaytdi = t.tarif_almashdi and s.tarif_id == t.tarif_id   # shu to'lov bilan o'tgan tarif — eskisiga qaytadi
    if tarif_qaytdi:
        yangi_tarif, s.tarif = s.tarif, t.eski_tarif
    s.save(update_fields=['obuna_tugaydi', 'obuna_kuni', 'tarif'])
    if tarif_qaytdi:
        jurnal_tarif(s, yangi_tarif, f"to'lov № {t.id} bekor qilindi")
    s.obunani_yangila()
    muddat = s.obuna_muddati()
    qatorlar = [f"⚠️ {s.nomi}: obuna to'lovi bekor qilindi (xato kiritilgan edi). Muddat: {muddat:%d.%m.%Y}."
                if muddat else f"⚠️ {s.nomi}: obuna to'lovi bekor qilindi (xato kiritilgan edi)."]
    if tarif_qaytdi:
        qatorlar.append(f"Tarif yana «{s.tarif.nomi}»." if s.tarif_id else "Tarif belgilanmagan holatga qaytdi.")
    _rahbarlarga(s, '\n'.join(qatorlar), f'obuna-tolov:{t.id}:bekor')
    return t


def summa_ozgartir(tolov_id, summa):
    """Qabul qilingan to'lov summasini tuzatadi (botdan qabul qilinganda summa tarifdan olinadi)."""
    t = ObunaTolovi.objects.filter(id=tolov_id).first()
    if not t:
        raise ObunaXatosi("To'lov topilmadi.")
    if t.holat != H.QABUL:
        raise ObunaXatosi("Faqat qabul qilingan to'lov summasi o'zgartiriladi.")
    if not 0 <= summa <= MAKS_SUMMA:
        raise ObunaXatosi("Summa noto'g'ri.")
    t.summa = summa
    t.save(update_fields=['summa'])
    return t


def tolov_json(t):
    return {'id': t.id, 'salon': t.salon_id, 'yaratilgan': t.yaratilgan, 'holat': t.holat, 'manba': t.manba,
            'oylar': t.oylar, 'summa': t.summa, 'eski_obuna': t.eski_obuna, 'yangi_obuna': t.yangi_obuna,
            'izoh': t.izoh, 'chek': bool(t.chek_fayl), 'tarif': t.tarif.nomi if t.tarif_id else '',
            'tarif_almashdi': t.tarif_almashdi, 'xodim': t.xodim.ism if t.xodim_id else '',
            'qaror_vaqt': t.qaror_vaqt, 'qaror_kim': t.qaror_kim, 'bekor_vaqt': t.bekor_vaqt, 'bekor_kim': t.bekor_kim}
