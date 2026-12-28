"""Zakazni o'zgartirish va bekor qilish (4.17)."""
from django.db import transaction
from django.db.models import Min, Sum
from django.utils import timezone

from apps.bookings.models import AksessuarBron, Bron
from apps.bookings.services import BandlikXatosi, aksessuar_bron_qilish, bron_qilish
from apps.cash.models import Tolov
from apps.cash.services import tolangan_summa, tolov_qabul
from apps.catalog.models import Libos
from apps.tenants.models import Xodim, sozlama

from .models import ChegirmaSorovi, Primerka, TushumFarqi, Zakaz, ZakazAksessuar, ZakazPozitsiya, ZakazTarixi
from .pricing import mavsumiy_foiz, narx_hisobla

# FT-17.4: standart qoida — (olib ketishgacha qolgan kun, avansdan qaytariladigan %), kattasidan kichigiga
STANDART_QOIDA = ((30, 100), (7, 50), (0, 0))

OZGARTIRILADI = (Zakaz.Holat.VAQTINCHALIK, Zakaz.Holat.CHEGIRMA_KUTILMOQDA, Zakaz.Holat.BRON)


class OzgartirishXatosi(Exception):
    pass


def qaytariladigan_foiz(qolgan_kun, qoida=STANDART_QOIDA):
    for chegara, foiz in qoida:
        if qolgan_kun >= chegara:
            return foiz
    return 0


RAHBARGA_XABAR = {'sana_kochirildi': "sanasi ko'chirildi", 'libos_almashtirildi': 'libosi almashtirildi',
                  'bekor_qilindi': 'bekor qilindi', 'avtomatik_bekor': "avtomatik bekor bo'ldi"}


def _log(zakaz, xodim, harakat, eski='', yangi='', sabab=''):
    # (734) maydonlar 300 belgi: tizim qo'shgan qism (chegirma so'rovida «Doimiy mijoz: » + 300 belgilik izoh, ko'p garovli berish)
    # yozuvni «juda uzun» xatosi bilan butun amalni rad ettirmasin — tarix kesiladi, Telegram xabari to'liq ketadi
    ZakazTarixi.objects.create(salon=zakaz.salon, zakaz=zakaz, xodim=xodim, harakat=harakat,
                               eski=str(eski)[:300], yangi=str(yangi)[:300], sabab=str(sabab)[:300])
    if harakat in RAHBARGA_XABAR:  # FT-17.5: har bir o'zgartirish va bekor qilish haqida rahbarga xabar
        from apps.notify.services import zakaz_ozgarishi_xabari
        from .tarix_matni import tarix_matni
        # (719) ilovadagi zakaz tarixidagi matn: «2 000 000 so'm», «24.11.2026» — avval xom «{eski} → {yangi}» ketardi
        # («R3-QIMMAT (jami 2000000) → … qaytarildi 1000000»)
        # har qator — alohida to'liq f-satr: ruscha rahbarga qatorma-qator o'giriladi (avval sarlavha o'zbekcha qolardi)
        sarlavha = (f"Zakaz #{zakaz.raqam} {RAHBARGA_XABAR[harakat]} ({xodim.ism})." if xodim
                    else f"Zakaz #{zakaz.raqam} {RAHBARGA_XABAR[harakat]}.")
        try:
            ozgarish = tarix_matni(harakat, eski, yangi)[1]
        except Exception:  # noqa: BLE001 — xabar matni zakaz amalini (tranzaksiya ichida) hech qachon buzmasin
            ozgarish = f'{eski} → {yangi}'
        zakaz_ozgarishi_xabari(zakaz, '\n'.join([sarlavha, ozgarish] + ([f'Sabab: {sabab}'] if sabab else [])))


def _ochiq_zakaz(salon, zakaz):
    zakaz = Zakaz.objects.select_for_update().get(id=zakaz.id, salon=salon)
    if zakaz.holat not in OZGARTIRILADI:
        raise OzgartirishXatosi(
            "«Berildi» holatidan keyin zakazni o'zgartirib yoki bekor qilib bo'lmaydi "
            "(faqat muddatidan oldin qaytarish mumkin).")
    return zakaz


def _qayta_hisobla(zakaz, xato=None):
    """Narxni qayta hisoblaydi va to'lov holatini moslaydi — ikkalasi doim birga, biri unutilib qolmasin."""
    _narxni_hisobla(zakaz)
    tolov_holatini_mosla(zakaz, xato)


def _narxni_hisobla(zakaz):
    asosiy = (sum(p.narx for p in zakaz.pozitsiyalar.all())
              + sum(a.narx for a in zakaz.aksessuarlar.all()) + zakaz.xizmatlar)
    h = narx_hisobla(asosiy, zakaz.ustama_foiz, chegirma=zakaz.chegirma)
    # salonchi xizmati ustama, chegirma va promokodga tushmaydi: jamiga oxirida qo'shiladi (346)
    zakaz.salonchi_xizmati = sum(x.narx for x in zakaz.salonchi_xizmatlari.all())
    zakaz.asosiy_narx, zakaz.ustama, zakaz.chegirma, zakaz.jami = (
        h['asosiy_narx'], h['ustama'], h['chegirma'], h['jami'] + zakaz.salonchi_xizmati)
    zakaz.promokod_chegirma = min(zakaz.promokod_chegirma, zakaz.chegirma)


def tolov_holatini_mosla(zakaz, xato=None):
    """Narx o'zgargach to'lov holati (6.1). `_qayta_hisobla` oxirida chaqiriladi.

    To'langan summa jamidan oshsa — amal to'xtatiladi (ortiqcha pul jimgina qolib ketmasin). Qoldiq paydo bo'lsa
    `tolangan_sana` tozalanadi (qoldiq to'langach daromad qayta tan olinadi); narx tushib to'langan summaga
    tenglashsa — zakaz bugun to'liq to'langan hisoblanadi (aks holda daromadga hech qachon kirmasdi).
    Daromad yopilgan oyda tan olingan bo'lsa, o'sha oy o'zgarmaydi — narx farqi yangi oyga yoziladi (`TushumFarqi`).
    """
    from apps.finance.services import oy_yopilgan

    tolangan = tolangan_summa(zakaz)
    if tolangan > zakaz.jami:
        # C-07: narx kamaygan zakaz o'zgartirishlarida farq oldin qaytariladi (`_ortiqchani_qaytar`), shu yerga yetmaydi
        raise (xato or OzgartirishXatosi)(f"To'langan summa ({tolangan:,}) zakaz jamidan ({zakaz.jami:,}) oshib ketadi."
                                          .replace(',', ' '))
    s = zakaz.tolangan_sana
    if s and (zakaz.tushum_farqlari.exists() or oy_yopilgan(zakaz.salon_id, s.year, s.month)):
        _tushum_farqi(zakaz, tolangan)
    elif s and tolangan < zakaz.jami:
        zakaz.tolangan_sana = None
    elif not s and tolangan and tolangan == zakaz.jami:
        zakaz.tolangan_sana = timezone.localdate()


def _tushum_farqi(zakaz, tolangan):
    """Hali to'lanmagan farq = yangi jami − shu paytgacha tan olingan summa (eski jami − to'lanmagan farq)."""
    kutilgan = zakaz.tushum_farqlari.filter(sana=None).first()
    eski_jami = Zakaz.objects.values_list('jami', flat=True).get(id=zakaz.id)
    farq = zakaz.jami - (eski_jami - (kutilgan.summa if kutilgan else 0))
    if farq <= 0:
        if kutilgan:  # narx tan olingan summagacha qaytdi — kutilayotgan farq yo'q
            kutilgan.delete()
        if farq < 0:  # narx tan olingan summadan ham pasaydi: yopilgan oy o'zgarmaydi, kamayish bugungi kunga yoziladi (327)
            TushumFarqi.objects.create(salon=zakaz.salon, zakaz=zakaz, summa=farq, sana=timezone.localdate())
        return
    sana = timezone.localdate() if tolangan == zakaz.jami else None
    if kutilgan:
        kutilgan.summa, kutilgan.sana = farq, sana
        kutilgan.save(update_fields=['summa', 'sana'])
    else:
        TushumFarqi.objects.create(salon=zakaz.salon, zakaz=zakaz, summa=farq, sana=sana)


def _otkazma_kutilmasin(zakaz, amal):
    """Rahbar hali «keldi» demagan o'tkazma to'langan hisoblanadi. Shu holatda mijozga pul qaytarilsa va o'tkazma keyin
    «kelmadi» bo'lsa — salon kelmagan pulni naqd berib yuborgan bo'ladi. Avval rahbar qarori."""
    if zakaz.tolovlar.filter(tasdiq=Tolov.Tasdiq.KUTILMOQDA).exists():
        raise OzgartirishXatosi(f"Bu zakazda rahbar tasdig'ini kutayotgan o'tkazma bor: {amal} — avval rahbar «Keldi» yoki "
                                "«Kelmadi» deb belgilasin.")


def _ortiqchani_qaytar(zakaz, xodim, usul):
    """C-07: to'liq (yoki ko'p) to'langan zakazda narx kamaysa — farq mijozga qaytariladi (VOZVRAT, tanlangan usulda).

    Avval bekor qilishni tavsiya qilardik — bu mijozga zarar edi (avansning bir qismi ushlanardi). Qaytarish xodim
    smenasidan chiqadi (ochiq smena va ishtirok shart). Qaytarilgan summa javobda `qaytariladi` bo'lib ko'rinadi.
    """
    ortiqcha = tolangan_summa(zakaz) - zakaz.jami
    if ortiqcha > 0:
        _otkazma_kutilmasin(zakaz, "farqni qaytarib bo'lmaydi")
        tolov_qabul(salon=zakaz.salon, xodim=xodim, tur=Tolov.Tur.VOZVRAT, summa=ortiqcha, usul=usul or Tolov.Usul.NAQD,
                    zakaz=zakaz, izoh=f"Zakaz #{zakaz.raqam}: narx kamaydi — farq qaytarildi")
    zakaz.qaytarildi_summa = max(ortiqcha, 0)
    return zakaz.qaytarildi_summa


def _vaqtinchalik_muddat(zakaz):
    """Avanssiz bronning eng yaqin muddati (bo'lmasa None) — qayta bronlashda uzaytirilmaydi (FT-2.5)."""
    return min(filter(None, (
        Bron.objects.filter(zakaz=zakaz, turi=Bron.Turi.VAQTINCHALIK).aggregate(m=Min('muddati'))['m'],
        AksessuarBron.objects.filter(zakaz=zakaz, turi=Bron.Turi.VAQTINCHALIK).aggregate(m=Min('muddati'))['m'],
    )), default=None)


def _bronlash(zakaz, xodim, olib_ketish, qaytarish, muddati=None, aks_vaqti=None):
    """`aks_vaqti` — {dona_id: eski bronning yaratilgan vaqti}: qayta band qilingan aksessuar «qachon qo'shilgan» ni
    saqlaydi (`_chegirmani_mosla` chegirmadan oldin/keyin qo'shilganini shu vaqtdan biladi)."""
    avans_bor = zakaz.holat == Zakaz.Holat.BRON
    for p in zakaz.pozitsiyalar.select_related('libos__kategoriya'):
        bron_qilish(salon=zakaz.salon, libos=p.libos, olib_ketish=olib_ketish, qaytarish=qaytarish,
                    xodim=xodim, avans_bor=avans_bor, zakaz=zakaz, qayta=True, muddati=muddati)
    # Aksessuarlar: har bir turdan shuncha dona yangi sanalarga qayta band qilinadi (boshqa dona chiqishi mumkin).
    # Narx zakazdagi narx bo'yicha qoladi — katalog narxi keyin o'zgargan bo'lsa ham, sana ko'chirish narxni o'zgartirmaydi.
    qatorlar = list(zakaz.aksessuarlar.select_related('dona__aksessuar__kategoriya'))
    zakaz.aksessuarlar.all().delete()
    narxlar, donalar, vaqtlar = {}, {}, {}
    for q in qatorlar:
        narxlar.setdefault(q.dona.aksessuar, []).append(q.narx)
        donalar.setdefault(q.dona.aksessuar, []).append(q.dona)
        vaqtlar.setdefault(q.dona.aksessuar, []).append((aks_vaqti or {}).get(q.dona_id))
    for a, n in narxlar.items():
        for dona, narx, vaqt in zip(aksessuar_bron_qilish(salon=zakaz.salon, aksessuar=a, soni=len(n), olib_ketish=olib_ketish,
                                                          qaytarish=qaytarish, avans_bor=avans_bor, zakaz=zakaz,
                                                          qayta=True, avvalgi=donalar[a], muddati=muddati), n, vaqtlar[a]):
            ZakazAksessuar.objects.create(salon=zakaz.salon, zakaz=zakaz, dona=dona, narx=narx)
            if vaqt:  # yangi bron «hozir qo'shilgan» bo'lib qolmasin — chegirma bilan birga kelgan buyum shunday qoladi
                AksessuarBron.objects.filter(zakaz=zakaz, dona=dona).update(yaratilgan=vaqt)


def _promokodni_yangila(zakaz):
    """Sana ko'chgach promokod sanaga bog'liq shartlarini qayta tekshiradi va chegirmani qayta hisoblaydi.

    Limit/muddat qayta tekshirilmaydi — kod qo'llangan paytda yaroqli edi. Shart buzilsa ko'chirish to'xtaydi:
    chegirmani jimgina olib tashlash mijozdan kutilmagan qo'shimcha pul so'rash bo'lardi.
    """
    from .promo import PromokodXatosi, _chegirma_hisobla, sana_shartlari
    try:
        sana_shartlari(zakaz.promokod, zakaz)
        yangi = _chegirma_hisobla(zakaz.promokod, zakaz)
    except PromokodXatosi as e:
        raise OzgartirishXatosi(f"«{zakaz.promokod.kod}» promokodi yangi sanaga amal qilmaydi: {e}.") from e
    qolda = zakaz.chegirma - zakaz.promokod_chegirma
    yangi = min(yangi, zakaz.asosiy_narx + zakaz.ustama - qolda)
    zakaz.chegirma, zakaz.promokod_chegirma = qolda + yangi, yangi
    zakaz.promokod_ishlatilishlari.filter(bekor=False).update(summa=yangi)


def _promokodni_ol(zakaz, xodim, sabab):
    """Sharti buzilgan promokodni (qo'llangan yoki rahbar tasdig'ini kutayotgan) zakazdan oladi: kod qayta bo'shaydi."""
    kutayotgan = _kutayotgan_promokod(zakaz)
    kod = zakaz.promokod.kod if zakaz.promokod_id else kutayotgan.promokod_ishlatilishi.promokod.kod
    zakaz.promokod_ishlatilishlari.filter(bekor=False).update(bekor=True)
    if kutayotgan:
        kutayotgan.holat, kutayotgan.rahbar_izohi, kutayotgan.qaror_vaqti = ChegirmaSorovi.Holat.RAD, sabab, timezone.now()
        kutayotgan.save(update_fields=['holat', 'rahbar_izohi', 'qaror_vaqti'])
        if zakaz.holat == Zakaz.Holat.CHEGIRMA_KUTILMOQDA:
            zakaz.holat = Zakaz.Holat.VAQTINCHALIK
    zakaz.chegirma = max(0, zakaz.chegirma - zakaz.promokod_chegirma)
    zakaz.promokod, zakaz.promokod_chegirma = None, 0
    _log(zakaz, xodim, 'promokod', kod, 'olib tashlandi', sabab)


def _kutayotgan_promokod(zakaz):
    return (zakaz.chegirma_sorovlari.select_for_update(of=('self',)).select_related('promokod_ishlatilishi__promokod')
            .filter(holat=ChegirmaSorovi.Holat.KUTILMOQDA, promokod_ishlatilishi__isnull=False).first())


def _kutayotgan_promokodni_yangila(zakaz):
    """Rahbar tasdig'ini kutayotgan promokod so'rovi so'mda yozilgan — zakaz summasi o'zgarsa u ham qayta hisoblanadi."""
    from .promo import _chegirma_hisobla, sana_shartlari
    sorov = _kutayotgan_promokod(zakaz)
    if sorov:
        ish = sorov.promokod_ishlatilishi
        sana_shartlari(ish.promokod, zakaz)
        sorov.summa = ish.summa = _chegirma_hisobla(ish.promokod, zakaz)
        sorov.save(update_fields=['summa'])
        ish.save(update_fields=['summa'])


def _chegirmani_mosla(zakaz, xodim, olingan=None):
    """Aksessuar qo'shilgan yoki olingan zakazda chegirmani yangi summaga moslaydi (331). Avval u so'mda qotib qolardi:
    2 mln libos + 1 mln aksessuarga 50% (1,5 mln) berilib, aksessuar olinsa, chegirma 75% ga aylanardi.

    Promokod — o'z qoidasi bilan qaytadan (sharti, masalan minimal summa, buzilsa olinadi). Qo'lda berilgan FOIZLI chegirma
    chegirma berilgan buyum olinsa shu nisbatda kamayadi; so'mda kelishilgani o'zgarmaydi. Chegirmadan keyin qo'shilgan
    buyumga chegirma tegmaydi — u qo'shilsa ham, olinsa ham chegirma o'sha-o'sha.
    `olingan` — olib tashlangan qator: (narxi, zakazga qo'shilgan vaqti)."""
    from .promo import PromokodXatosi
    _narxni_hisobla(zakaz)
    qolda = zakaz.chegirma - zakaz.promokod_chegirma
    if olingan and qolda > 0:
        sorov = (zakaz.chegirma_sorovlari.filter(holat__in=[ChegirmaSorovi.Holat.TAYYOR, ChegirmaSorovi.Holat.TASDIQLANDI],
                                                 promokod_ishlatilishi=None).order_by('-id').first())
        narxi, qoshilgan = olingan
        if sorov and sorov.foiz is not None and narxi and (qoshilgan is None or qoshilgan <= sorov.qaror_vaqti):
            keyin = set(AksessuarBron.objects.filter(zakaz=zakaz, yaratilgan__gt=sorov.qaror_vaqti).values_list('dona', flat=True))
            asos = (sum(p.narx for p in zakaz.pozitsiyalar.all())
                    + sum(a.narx for a in zakaz.aksessuarlar.all() if a.dona_id not in keyin))
            yangi = (qolda * asos * 2 + asos + narxi) // ((asos + narxi) * 2)  # yaxlitlash bilan
            zakaz.chegirma -= qolda - yangi
            sorov.tasdiqlangan_summa = yangi
            sorov.save(update_fields=['tasdiqlangan_summa'])
    try:
        if zakaz.promokod_id:
            _promokodni_yangila(zakaz)
        _kutayotgan_promokodni_yangila(zakaz)
    except (PromokodXatosi, OzgartirishXatosi) as e:
        _promokodni_ol(zakaz, xodim, str(getattr(e, '__cause__', None) or e))
    _narxni_hisobla(zakaz)


def _toy_sanasini_kochir(mijoz, eski_dan, eski_gacha, dan, gacha):
    """Mijozning to'y sanasi shu ijara ichida bo'lsa, u ham shuncha kunga (oldinga yoki orqaga) suriladi
    va yangi oraliqdan chiqib ketmaydi. Boshqa to'y sanasiga (masalan, oldingi zakazniki) tegilmaydi."""
    toy = mijoz.toy_sanasi
    if toy is None or not eski_dan <= toy <= eski_gacha:
        return
    yangi = min(max(toy + (dan - eski_dan), dan), gacha)
    if yangi != toy:
        mijoz.toy_sanasi = yangi
        mijoz.save(update_fields=['toy_sanasi'])


@transaction.atomic
def sanani_kochirish(*, salon, xodim, zakaz, olib_ketish, qaytarish, sabab=''):
    """Yangi sanalarga libos bo'sh bo'lsa zakaz ko'chadi, to'lovlar saqlanadi (FT-17.1).

    Band bo'lsa BandlikXatosi ko'tariladi va hamma narsa (eski bronlar ham) joyida qoladi.
    """
    zakaz = _ochiq_zakaz(salon, zakaz)
    if qaytarish < olib_ketish:
        raise OzgartirishXatosi("Qaytarish sanasi olib ketishdan oldin bo'lishi mumkin emas.")
    if olib_ketish < timezone.localdate():
        raise OzgartirishXatosi("O'tgan sanaga ko'chirib bo'lmaydi.")
    if (olib_ketish, qaytarish) == (zakaz.olib_ketish, zakaz.qaytarish):
        raise OzgartirishXatosi("Sanalar o'zgarmadi.")  # aks holda bo'sh yozuv va rahbarga ortiqcha xabar
    # Primerka olib ketishdan kech bo'lolmaydi (primerka.py dagi qoida) — ko'chirish ham uni buzmasin
    for p in zakaz.primerkalar.filter(holat=Primerka.Holat.REJALASHTIRILGAN):
        if timezone.localtime(p.vaqt).date() > olib_ketish:
            raise OzgartirishXatosi(f"Primerka {timezone.localtime(p.vaqt):%d.%m.%Y} ga belgilangan — yangi olib ketish "
                                    "kunidan kech. Avval primerkani ko'chiring yoki bekor qiling.")
    eski = f'{zakaz.olib_ketish} – {zakaz.qaytarish}'
    # Avanssiz bron muddati ko'chirishda uzaymaydi: aks holda har kuni ko'chirib libosni avanssiz ushlab turish mumkin (FT-2.5)
    eski_muddat = _vaqtinchalik_muddat(zakaz)
    if eski_muddat and eski_muddat <= timezone.now():
        # Muddati o'tgan bron yangi sanaga ham o'tgan muddat bilan yozilardi — zakaz «ko'chdi» deb ko'rinib,
        # keyin avtomatik bekor bo'lardi. Avans bronni mustahkamlaydi (cash.services), shundan keyin ko'chiriladi.
        raise OzgartirishXatosi("Avanssiz bron muddati tugagan. Ko'chirishdan oldin avans qabul qiling "
                                "(bron mustahkamlanadi) yoki zakazni qaytadan rasmiylashtiring.")
    Bron.objects.filter(zakaz=zakaz).delete()  # o'z bronlari yangi sanalarni to'smasligi uchun
    aks_vaqti = dict(AksessuarBron.objects.filter(zakaz=zakaz).values_list('dona_id', 'yaratilgan'))
    AksessuarBron.objects.filter(zakaz=zakaz).delete()
    _bronlash(zakaz, xodim, olib_ketish, qaytarish, eski_muddat, aks_vaqti)
    _toy_sanasini_kochir(zakaz.mijoz, zakaz.olib_ketish, zakaz.qaytarish, olib_ketish, qaytarish)
    zakaz.olib_ketish, zakaz.qaytarish = olib_ketish, qaytarish
    eski_narx = (zakaz.ustama_foiz, zakaz.chegirma, zakaz.promokod_chegirma)
    if sozlama(salon).mavsumiy_narx:  # FT-17.1: mavsumiy ustama yangi sanaga qarab qayta hisoblanadi
        zakaz.ustama_foiz = mavsumiy_foiz(salon, olib_ketish)
    _narxni_hisobla(zakaz)
    if zakaz.promokod_id:  # foizli chegirma yangi ustamadan, hafta kuni/min summa sharti yangi sanaga qarab
        _promokodni_yangila(zakaz)
        _narxni_hisobla(zakaz)
    from .promo import PromokodXatosi
    try:
        _kutayotgan_promokodni_yangila(zakaz)
    except PromokodXatosi as e:
        raise OzgartirishXatosi(f"Rahbar tasdig'ini kutayotgan promokod yangi sanaga amal qilmaydi: {e}.")
    yangi = f'{olib_ketish} – {qaytarish}'
    if tolangan_summa(zakaz) > zakaz.jami:
        # Arzonroq sanaga ko'chirilib, narx to'langan summadan tushib ketdi — eski narx saqlanadi, pul qaytarilmaydi
        # (salon qarori). Aks holda ko'chirish rad etilar va yagona yo'l avansni ushlab qoladigan bekor qilish bo'lardi.
        zakaz.ustama_foiz, zakaz.chegirma, zakaz.promokod_chegirma = eski_narx
        if zakaz.promokod_id:
            zakaz.promokod_ishlatilishlari.filter(bekor=False).update(summa=zakaz.promokod_chegirma)
        yangi += " (narx saqlandi: to'langan summa yangi narxdan katta)"
    _qayta_hisobla(zakaz)  # to'lov holati yakuniy narx bo'yicha bir marta tekshiriladi
    zakaz.save()
    _log(zakaz, xodim, 'sana_kochirildi', eski, yangi, sabab)
    return zakaz


ALMASHTIRILDI_IZOH = 'Libos almashtirildi'


def almashgan_bron(zakaz):
    """Avansi olingan, libosi almashtirilgan zakaz. Almashtirishda chegirmalar olib tashlanadi (egasi, 2026-12-06),
    shuning uchun bunday zakazga chegirma va promokodni to'lovdan keyin ham qayta kiritish mumkin. Qolgan zakazlarda
    qoida eski: chegirma faqat avans olinguncha."""
    return zakaz.holat == Zakaz.Holat.BRON and zakaz.tarix.filter(harakat='libos_almashtirildi').exists()


def _chegirmalarni_olib_tashla(zakaz, xodim):
    """Libos almashganda zakazdagi chegirma, promokod va kutilayotgan chegirma so'rovi olib tashlanadi — ular eski libos
    narxiga berilgan edi (egasi, 2026-12-06: «libos almashganida chegirmalar yo'qoladi, kerak bo'lsa qayta kiritadi»).
    Avval chegirma so'mda qotib qolardi: 3 mln libosga 20% (600 ming) berilgan zakaz 1 mln libosga o'tsa, chegirma
    600 ming (60%) bo'lib qolardi. Promokod qayta bo'shaydi; nima olib tashlangani tarixga yoziladi."""
    Holat = ChegirmaSorovi.Holat
    qismlar = []
    for s in zakaz.chegirma_sorovlari.select_for_update().filter(holat=Holat.KUTILMOQDA):
        s.holat, s.rahbar_izohi, s.qaror_vaqti = Holat.RAD, ALMASHTIRILDI_IZOH, timezone.now()
        s.save(update_fields=['holat', 'rahbar_izohi', 'qaror_vaqti'])
        qismlar.append(f"so'rov {s.foiz:g}%" if s.foiz is not None else f"so'rov {s.summa}")
    if zakaz.holat == Zakaz.Holat.CHEGIRMA_KUTILMOQDA:  # so'rov faqat avans olinmagan zakazda kutadi
        zakaz.holat = Zakaz.Holat.VAQTINCHALIK
    qolda = zakaz.chegirma - zakaz.promokod_chegirma
    if qolda > 0:
        qismlar.append(f'chegirma −{qolda}')
    if zakaz.promokod_id:
        qismlar.append(f'promokod {zakaz.promokod.kod} −{zakaz.promokod_chegirma}')
    zakaz.promokod_ishlatilishlari.filter(bekor=False).update(bekor=True)  # kod qayta bo'shaydi
    # qo'llangan chegirma (tayyor yoki rahbar tasdiqlagan) hisobotlarda berilgan deb sanalmasin (chegirmani_olib_tashlash
    # bilan bir xil). Avval faqat tayyori yopilardi — rahbar bergani Chegirmalar hisobotida berilgan bo'lib qolardi
    zakaz.chegirma_sorovlari.filter(holat__in=[Holat.TAYYOR, Holat.TASDIQLANDI]).update(holat=Holat.RAD, rahbar_izohi=ALMASHTIRILDI_IZOH)
    zakaz.chegirma, zakaz.promokod, zakaz.promokod_chegirma = 0, None, 0
    if qismlar:
        _log(zakaz, xodim, 'chegirma_olib_tashlandi', '; '.join(qismlar), "libos almashtirildi — kerak bo'lsa qayta kiritiladi")


@transaction.atomic
def libosni_almashtirish(*, salon, xodim, zakaz, eski_libos, yangi_libos, sabab='', usul=None):
    """Narx farqi jamiga qo'shiladi yoki qoldiq to'lovdan ayiriladi (FT-17.2). To'langan summa yangi jamidan oshsa —
    farq mijozga `usul` bilan qaytariladi (C-07). Zakazdagi chegirmalar olib tashlanadi (`_chegirmalarni_olib_tashla`)."""
    zakaz = _ochiq_zakaz(salon, zakaz)
    poz = zakaz.pozitsiyalar.select_related('libos').filter(libos_id=eski_libos.id).first()
    if not poz:
        raise OzgartirishXatosi('Bu libos zakazda yo\'q.')
    yangi = Libos.objects.select_related('kategoriya').filter(salon=salon, id=yangi_libos.id).first()
    if not yangi:
        raise OzgartirishXatosi('Yangi libos topilmadi.')
    if zakaz.pozitsiyalar.filter(libos=yangi).exists():
        raise OzgartirishXatosi('Bu libos zakazda allaqachon bor.')

    eski_jami = zakaz.jami
    _chegirmalarni_olib_tashla(zakaz, xodim)  # narx va qaytariladigan farq chegirmasiz narxdan hisoblanadi
    muddati = _vaqtinchalik_muddat(zakaz)  # almashtirish avanssiz bronni uzaytirmasin (FT-2.5)
    Bron.objects.filter(zakaz=zakaz, libos=poz.libos).delete()
    avans_bor = zakaz.holat == Zakaz.Holat.BRON
    bron_qilish(salon=salon, libos=yangi, olib_ketish=zakaz.olib_ketish, qaytarish=zakaz.qaytarish,
                xodim=xodim, avans_bor=avans_bor, zakaz=zakaz, muddati=muddati)
    poz.libos, poz.narx = yangi, yangi.ijara_narxi
    if zakaz.garov_summa is None:  # eski zakaz: garov liboslardan hisoblanardi
        poz.zalog = yangi.zalog
    poz.save()
    _narxni_hisobla(zakaz)
    qaytdi = _ortiqchani_qaytar(zakaz, xodim, usul)
    _qayta_hisobla(zakaz)  # qimmatroq libos: qoldiq paydo bo'lsa daromad sanasi tozalanadi
    zakaz.save()
    _log(zakaz, xodim, 'libos_almashtirildi', f'{eski_libos.artikul} (jami {eski_jami})',
         f'{yangi.artikul} (jami {zakaz.jami})' + (f', mijozga qaytarildi {qaytdi}' if qaytdi else ''), sabab)
    return zakaz


def bekor_qoidasi(zakaz):
    """(qoida, asos, avans_foizi) — zakazga qotirilgani (QA-17 b); qotirilmagan (eski) zakazda salonning joriy sozlamasi."""
    if zakaz.qaytarish_qoidasi is not None:
        return zakaz.qaytarish_qoidasi, zakaz.qaytarish_asosi or 'avans', zakaz.avans_foizi
    soz = sozlama(zakaz.salon)
    return soz.qaytarish_qoidasi, soz.qaytarish_asosi, soz.avans_foizi


def avans_qismi(zakaz, tolangan=None, asos=None):
    """Bekor qilish qoidasi qo'llanadigan summa (C-21). Qolgani (oldindan to'langan) to'liq qaytariladi."""
    _, zakaz_asosi, avans_foizi = bekor_qoidasi(zakaz)
    tolangan = tolangan_summa(zakaz) if tolangan is None else tolangan
    if (asos or zakaz_asosi) == 'tolangan':
        return tolangan
    if avans_foizi:
        return min(tolangan, zakaz.jami * avans_foizi // 100)
    olingan = zakaz.tolovlar.filter(Tolov.HAQIQIY, tur=Tolov.Tur.AVANS).aggregate(s=Sum('summa'))['s'] or 0
    return min(tolangan, olingan)


def bekor_hisobi(zakaz, xodim=None, foiz_override=None, qoida=None, asos=None):
    """Bekor qilinsa mijozga qancha qaytadi — bekor qilishning o'zi ham, oldindan ko'rsatish (GET) ham shuni ishlatadi.

    Qoida salon sozlamasiga ko'ra: faqat avansga (FT-17.3 — avansdan ortiq oldindan to'langan summa to'liq qaytariladi)
    yoki hamma to'langan summaga. Avans nima — salon sozlamasi (C-21, `avans_foizi`). Qoidadan tashqari foiz — faqat rahbar.
    """
    zakaz_qoidasi, zakaz_asosi, _ = bekor_qoidasi(zakaz)  # QA-17: zakazga qotirilgan (FT-17.4)
    qoida = zakaz_qoidasi if qoida is None else qoida
    asos = zakaz_asosi if asos is None else asos
    qolgan = (zakaz.olib_ketish - timezone.localdate()).days
    foiz = qaytariladigan_foiz(qolgan, qoida)
    if foiz_override is not None:
        if xodim is None or xodim.rol != Xodim.Rol.RAHBAR:
            raise OzgartirishXatosi("Qoidadan tashqari qaytarishni faqat rahbar belgilaydi.")
        if not 0 <= foiz_override <= 100:
            raise OzgartirishXatosi("Foiz 0 dan 100 gacha bo'lishi kerak.")
        foiz = foiz_override
    tolangan = tolangan_summa(zakaz)
    avans = avans_qismi(zakaz, tolangan, asos)
    qaytariladi = avans * foiz // 100 + (tolangan - avans)
    return {'tolangan': tolangan, 'avans': avans, 'oldindan': tolangan - avans, 'qolgan_kun': qolgan, 'foiz': foiz,
            'qaytariladi': qaytariladi, 'ushlab_qolinadi': tolangan - qaytariladi}


@transaction.atomic
def zakazni_bekor_qilish(*, salon, xodim, zakaz, sabab, qaytariladigan_foiz_override=None,
                         qoida=None, asos=None, usul=Tolov.Usul.NAQD):
    """Avansning qaytariladigan qismi olib ketishgacha qolgan kunga qarab hisoblanadi (FT-17.3).

    Qaytarilmagan qism «boshqa daromad»ga yoziladi. Libos shu sanalar uchun darhol bo'shaydi.
    Qoidadan tashqari foizni faqat rahbar belgilaydi (Ilova B).
    """
    if not sabab.strip():
        raise OzgartirishXatosi('Bekor qilish sababi majburiy.')
    zakaz = _ochiq_zakaz(salon, zakaz)
    h = bekor_hisobi(zakaz, xodim, qaytariladigan_foiz_override, qoida, asos)
    tolangan, avans, foiz, qaytariladi = h['tolangan'], h['avans'], h['foiz'], h['qaytariladi']
    if qaytariladi:
        _otkazma_kutilmasin(zakaz, "pulni qaytarib bo'lmaydi")
        tolov_qabul(salon=salon, xodim=xodim, tur=Tolov.Tur.VOZVRAT, summa=qaytariladi,
                    usul=usul, zakaz=zakaz, izoh=f'Zakaz #{zakaz.raqam} bekor qilindi')

    Bron.objects.filter(zakaz=zakaz).delete()  # libos darhol bo'shaydi
    AksessuarBron.objects.filter(zakaz=zakaz).delete()
    zakaz.promokod_ishlatilishlari.filter(bekor=False).update(bekor=True)  # FT-21.9: kod qayta bo'shaydi
    zakaz.chegirma_sorovlari.filter(holat=ChegirmaSorovi.Holat.KUTILMOQDA).update(
        holat=ChegirmaSorovi.Holat.RAD, rahbar_izohi='Zakaz bekor qilindi')
    eski_holat = zakaz.holat
    zakaz.holat, zakaz.bekor_sabab, zakaz.bekor_vaqti = Zakaz.Holat.BEKOR, sabab, timezone.now()
    zakaz.qaytarilgan_avans, zakaz.ushlab_qolingan_avans = qaytariladi, tolangan - qaytariladi
    zakaz.save()
    _log(zakaz, xodim, 'bekor_qilindi', eski_holat,
         f"to'langan {tolangan} (qoida qo'llangan {avans}): qaytarildi {qaytariladi} ({foiz}%), "
         f'ushlab qolindi {tolangan - qaytariladi}', sabab)
    return zakaz


@transaction.atomic
def zakazga_aksessuar_qoshish(*, salon, xodim, zakaz, aksessuar, soni=1):
    """Saqlangan zakazga aksessuar qo'shadi: donalar band qilinadi, narx jamiga qo'shiladi (FT-4.3)."""
    zakaz = _ochiq_zakaz(salon, zakaz)
    eski_jami = zakaz.jami
    for dona in aksessuar_bron_qilish(salon=salon, aksessuar=aksessuar, soni=soni, olib_ketish=zakaz.olib_ketish,
                                      qaytarish=zakaz.qaytarish, avans_bor=zakaz.holat == Zakaz.Holat.BRON,
                                      zakaz=zakaz):
        ZakazAksessuar.objects.create(salon=salon, zakaz=zakaz, dona=dona, narx=aksessuar.ijara_narxi)
    _chegirmani_mosla(zakaz, xodim)
    _qayta_hisobla(zakaz)
    zakaz.save()
    _log(zakaz, xodim, 'aksessuar_qoshildi', f'jami {eski_jami}', f'{aksessuar.nomi} × {soni} (jami {zakaz.jami})')
    return zakaz


@transaction.atomic
def zakazdan_aksessuarni_olish(*, salon, xodim, zakaz, qator_id, sabab='', usul=None):
    """Aksessuarni zakazdan olib tashlaydi: dona bo'shaydi, narx kamayadi; ortiqcha to'langan bo'lsa farq qaytariladi (C-07)."""
    zakaz = _ochiq_zakaz(salon, zakaz)
    qator = zakaz.aksessuarlar.select_related('dona__aksessuar').filter(id=qator_id).first()
    if not qator:
        raise OzgartirishXatosi("Bu aksessuar zakazda yo'q.")
    eski_jami = zakaz.jami
    bron = AksessuarBron.objects.filter(zakaz=zakaz, dona=qator.dona)
    olingan = (qator.narx, bron.values_list('yaratilgan', flat=True).first())
    bron.delete()
    nomi = f'{qator.dona.aksessuar.nomi} ({qator.dona.yorliq})'
    qator.delete()
    # «Bepul aksessuar» promokodi shu aksessuar uchun bo'lsa va zakazda u qolmasa — chegirma ham olib tashlanadi
    p = zakaz.promokod
    if (p and p.chegirma_turi == p.ChegirmaTuri.AKSESSUAR and p.aksessuar_id == qator.dona.aksessuar_id
            and not zakaz.aksessuarlar.filter(dona__aksessuar_id=p.aksessuar_id).exists()):
        zakaz.promokod_ishlatilishlari.filter(bekor=False).update(bekor=True)
        zakaz.chegirma = max(0, zakaz.chegirma - zakaz.promokod_chegirma)
        zakaz.promokod, zakaz.promokod_chegirma = None, 0
    _chegirmani_mosla(zakaz, xodim, olingan)
    qaytdi = _ortiqchani_qaytar(zakaz, xodim, usul)
    _qayta_hisobla(zakaz)
    zakaz.save()
    _log(zakaz, xodim, 'aksessuar_olib_tashlandi', f'{nomi} (jami {eski_jami})',
         f'jami {zakaz.jami}' + (f', mijozga qaytarildi {qaytdi}' if qaytdi else ''), sabab)
    return zakaz


BRON_TUGADI_SABAB = 'Avans kiritilmadi: vaqtinchalik bron muddati tugadi'


@transaction.atomic
def muddati_otganlarni_bekor_qil(salon=None, zakaz_idlar=None):
    """Avanssiz bron muddati (standart 24 soat) o'tgan zakazlarni avtomatik bekor qiladi (FT-2.5, S04).

    Libos bo'shaydi, zakaz «Bekor qilingan» holatiga o'tadi, tarixga yoziladi. Bekor qilingan zakazlar sonini qaytaradi.
    `zakaz_idlar` berilsa — faqat shu zakazlar (bron_qilish muddati o'tgan bronni boshqa zakazga berishdan oldin chaqiradi).
    """
    if zakaz_idlar is None:
        muddati_otgan = Bron.objects.filter(turi=Bron.Turi.VAQTINCHALIK, muddati__lt=timezone.now(), zakaz__isnull=False)
        if salon is not None:
            muddati_otgan = muddati_otgan.filter(salon=salon)
        zakaz_idlar = set(muddati_otgan.values_list('zakaz_id', flat=True))
    soni = 0
    for zakaz in (Zakaz.objects.select_for_update()
                  .filter(id__in=zakaz_idlar, holat__in=[Zakaz.Holat.VAQTINCHALIK, Zakaz.Holat.CHEGIRMA_KUTILMOQDA])):
        if tolangan_summa(zakaz) > 0:
            continue  # pul olingan zakaz hech qachon o'zi bekor bo'lmaydi
        Bron.objects.filter(zakaz=zakaz).delete()
        AksessuarBron.objects.filter(zakaz=zakaz).delete()
        zakaz.promokod_ishlatilishlari.filter(bekor=False).update(bekor=True)
        zakaz.chegirma_sorovlari.filter(holat=ChegirmaSorovi.Holat.KUTILMOQDA).update(
            holat=ChegirmaSorovi.Holat.RAD, rahbar_izohi='Bron muddati tugadi')
        eski = zakaz.holat
        zakaz.holat, zakaz.bekor_sabab, zakaz.bekor_vaqti = Zakaz.Holat.BEKOR, BRON_TUGADI_SABAB, timezone.now()
        zakaz.save(update_fields=['holat', 'bekor_sabab', 'bekor_vaqti'])
        _log(zakaz, None, 'avtomatik_bekor', eski, Zakaz.Holat.BEKOR, BRON_TUGADI_SABAB)
        soni += 1
    return soni
