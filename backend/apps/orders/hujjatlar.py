"""Chop etiladigan hujjatlar: shartnoma (FT-10.2, FT-10.3, FT-16.1), kvitansiya va garov dalolatnomasi (FT-7.4).

Server hujjat ma'lumotini va avtomatik bandlarni beradi; brauzer uni chop etadi yoki PDF ga saqlaydi.

Til (docs/TIL_TZ.md, 4-bosqich): hujjat zakazda tanlangan tilda (`Zakaz.hujjat_tili`). Matn o'zbekcha yoziladi;
bo'laklardan yig'iladigan gaplar (garov, bekor qilish bandi) `tr` bilan bo'lak-bo'lak o'giriladi, qolgani
`HujjatView` da butunligicha (apps/tenants/tarjima.py). `YOZUVLAR` — sahifadagi qat'iy yozuvlar (ustun nomlari va h.k.):
ular ham hujjat tilida bo'lishi uchun serverdan keladi.
"""
from django.utils import timezone

from apps.cash.models import Tolov
from apps.cash.services import tolangan_summa
from apps.tenants.models import sozlama

from .models import Zakaz, Zalog


class HujjatXatosi(Exception):
    pass


def _som(n):
    return f'{n:,}'.replace(',', ' ') + " so'm"


def _ozi(s):
    return s


# Hujjat sahifasidagi qat'iy yozuvlar (Hujjat.jsx) — kalit o'zbekcha, qiymati hujjat tilida; {…} — joy
YOZUVLAR = (
    'Salon:', 'Filial:', 'Mijoz:', 'STIR:', 'Tel.:', 'Olib ketish:', 'Qaytarish:', 'Buyum', 'Ijara narxi', 'Sana', "To'lov",
    'Usul', 'Summa', 'Qabul qildi', 'kelmadi — hisobga olinmagan', 'Mavsumiy ustama', 'Salonchi xizmati', 'Narx', 'Chegirma', 'Jami', "To'langan",
    'Qaytarildi', 'Ushlab qolindi', 'Qoldiq', 'Yorliq', 'Turi', 'Tavsif', 'Olingan', 'Qaytarilgan',
    'Qaytarish: {sana}. Holat tekshiruvi: {tekshiruv}.', ' Kechikish: {kun} kun.',
    ' Jarima: {jarima} (garovdan ushlandi: {ushlandi}, qarz: {qarz}).', ' Tillo buyum qayta tortildi: {gr} g — {mos}.',
    'mos keldi', 'mos kelmadi', 'Zakazni rasmiylashtirdi: {ism}', "so'm",
)


def _asos(zakaz):
    salon, m = zakaz.salon, zakaz.mijoz
    f = zakaz.filial  # filial — mustaqil joy (egasi, 2026-12-22): yuridik manzil salonniki qoladi, filial alohida qatorda
    return {
        'zakaz_raqami': zakaz.raqam,
        'sana': timezone.localdate(),
        'salon': {'nomi': salon.nomi, 'yuridik_nom': salon.yuridik_nom or salon.nomi, 'stir': salon.stir,
                  'manzil': salon.manzil, 'telefon': salon.telefon},
        'filial': {'nomi': f.nomi, 'manzil': f.manzil} if f else None,
        'mijoz': {'fio': m.fio, 'telefon': m.telefon},
        'sotuvchi': zakaz.sotuvchi.ism if zakaz.sotuvchi else '',
        'olib_ketish': zakaz.olib_ketish, 'qaytarish': zakaz.qaytarish,
        'yozuv': {k: k for k in YOZUVLAR},
    }


def _pozitsiyalar(zakaz):
    qatorlar = [{'nomi': f'{p.libos.artikul} {p.libos.nomi}', 'narx': p.narx}
                for p in zakaz.pozitsiyalar.select_related('libos')]
    qatorlar += [{'nomi': f'{a.dona.aksessuar.nomi} ({a.dona.yorliq})', 'narx': a.narx}
                 for a in zakaz.aksessuarlar.select_related('dona__aksessuar')]
    if zakaz.xizmatlar:  # FT-2.8: moslash xizmati alohida qator — qatorlar yig'indisi asosiy narxga teng
        qatorlar.append({'nomi': 'Moslash xizmati', 'narx': zakaz.xizmatlar})
    return qatorlar


def _salonchi_qatorlari(zakaz):
    """Salonchi xizmatlari — libos qatorlaridan alohida (jamiga ustama/chegirmasiz qo'shiladi)."""
    return [{'nomi': f"{x.nomi}{' — ' + x.salonchi.ism if x.salonchi_id else ''}", 'narx': x.narx}
            for x in zakaz.salonchi_xizmatlari.select_related('salonchi')]


PUL_ZALOG_DUM = ("Garov ijara haqi emas va libos shartnomada ko'rsatilgan holatda qaytarilganda to'liq qaytariladi; "
                 "jarima yoki zarar bo'lsa, summasi garovdan ushlab qolinadi.")
ZALOG_MATNI = {
    'pul': "Mijoz garov sifatida pul qoldiradi. " + PUL_ZALOG_DUM,
    'hujjat': "Mijoz garov sifatida hujjat qoldiradi. Hujjat salonda seyfda saqlanadi va libos qaytarilganda "
              "qaytariladi; jarima yoki zarar bo'lsa, u to'lanmaguncha hujjat qaytarilmaydi.",
    'tillo': "Mijoz garov sifatida tillo buyum qoldiradi. Buyum tavsifi va og'irligi dalolatnomada yoziladi, "
             "qaytarishda qayta tortiladi; jarima yoki zarar bo'lsa, u to'lanmaguncha buyum qaytarilmaydi.",
}


def _zalog_turi(t, tr):
    return tr(Zalog.Turi(t).label).lower()


def _pul_zalog_matni(summa, tr):
    """«Mijoz garov sifatida pul qoldiradi (1 000 000 so'm). Garov ijara haqi emas…» — summa ma'lum bo'lsa qavsda."""
    bosh = (f"Mijoz garov sifatida pul qoldiradi ({_som(summa)})." if summa
            else "Mijoz garov sifatida pul qoldiradi.")
    return tr(bosh) + ' ' + tr(PUL_ZALOG_DUM)


def shartnoma(zakaz, tr=_ozi):
    """Shartnoma admin panel sozlamalariga qarab shakllanadi (FT-10.3, FT-16.1).

    Chegirma tasdiqlanmaguncha shartnoma chop etilmaydi (FT-11.3). `tr` — bo'lak tarjimasi (modul hujjatiga qarang).
    """
    if zakaz.holat == Zakaz.Holat.CHEGIRMA_KUTILMOQDA:
        raise HujjatXatosi("Chegirma tasdiqlanmaguncha shartnoma va kvitansiya chop etilmaydi.")
    if zakaz.holat == Zakaz.Holat.BEKOR:
        raise HujjatXatosi('Bekor qilingan zakazga shartnoma chop etilmaydi.')
    soz = sozlama(zakaz.salon)
    tolangan = tolangan_summa(zakaz)
    bandlar = [
        {'sarlavha': 'Ijara predmeti va muddati',
         'matn': f"Salon quyida ko'rsatilgan libos va aksessuarlarni {zakaz.olib_ketish:%d.%m.%Y} dan "
                 f"{zakaz.qaytarish:%d.%m.%Y} gacha vaqtincha foydalanishga (ijaraga) beradi. Buyumlar sotilmaydi "
                 "va mijozning mulkiga o'tmaydi."},
        {'sarlavha': "To'lov",
         'matn': f"Ijara haqi jami {_som(zakaz.jami)}. Shundan {_som(tolangan)} to'langan, qoldiq "
                 f"{_som(zakaz.jami - tolangan)}. Qoldiq libos berilgunga qadar to'liq to'lanadi; qoldiq "
                 "to'lanmaguncha libos berilmaydi."},
    ]

    # Garov bandi tanlangan garov turiga mos keladi; hali olinmagan bo'lsa yoqilgan turlar sanaladi
    olingan = list(dict.fromkeys(zakaz.zaloglar.values_list('turi', flat=True)))
    turlar = olingan or soz.zalog_turlari()
    # C-29: pul garov summasi — olingan bo'lsa haqiqiysi, hali olinmagan bo'lsa zakazda kelishilgani (343; eski zakazda — liboslarniki)
    pul_zalog = (sum(z.summa for z in zakaz.zaloglar.filter(turi=Zalog.Turi.PUL)) if 'pul' in olingan
                 else zakaz.kelishilgan_garov)
    if olingan:
        zalog_matni = ' '.join(_pul_zalog_matni(pul_zalog, tr) if t == 'pul' else tr(ZALOG_MATNI[t]) for t in turlar)
    else:
        # pul garovi summasi ma'lum bo'lsa nomi yonida: «pul — 1 000 000 so'm, hujjat»
        nomlar = ', '.join(f'{_zalog_turi(t, tr)} — {tr(_som(pul_zalog))}' if t == 'pul' and pul_zalog
                           else _zalog_turi(t, tr) for t in turlar)
        # jarima oqibati faqat yoqilgan garov turlari bo'yicha yoziladi (FT-16.1)
        oqibat = []
        if 'pul' in turlar:
            oqibat.append(tr('summasi pul garovidan ushlab qolinadi'))
        buyumlar = tr(' yoki ').join(_zalog_turi(t, tr) for t in turlar if t != 'pul')
        if buyumlar:
            oqibat.append(tr(f"{buyumlar} jarima to'lanmaguncha qaytarilmaydi"))
        zalog_matni = tr(f"Libos berilayotganda mijoz garov qoldiradi ({nomlar}). Garov ijara haqi emas va libos "
                         "shartnomadagi holatda qaytarilganda to'liq qaytariladi; jarima yoki zarar bo'lsa, "
                         ) + ', '.join(oqibat) + '.'
    bandlar.append({'sarlavha': 'Garov', 'matn': zalog_matni})

    bandlar.append({
        'sarlavha': 'Qaytarish va zarar uchun javobgarlik',
        'matn': f"Mijoz buyumlarni {zakaz.qaytarish:%d.%m.%Y} kuni toza va butun holda qaytaradi. Qaytarishda buyum holati "
                "tekshiriladi (dog', yirtiq, yo'qolgan aksessuar). Mijoz aybi bilan yetkazilgan zarar uchun salon belgilagan "
                "summani to'laydi."})

    if soz.kechikish_jarimasi:  # o'chirilgan bo'lsa jarima bandi chiqmaydi (S09)
        bandlar.append({
            'sarlavha': 'Kechikish jarimasi',
            'matn': f"Buyumlar belgilangan kundan kech qaytarilsa, har bir kechikkan kun uchun "
                    f"{_som(soz.kechikish_kunlik_summa)} jarima to'lanadi."})

    qismlar = []
    from .changes import bekor_qoidasi
    qoida, asos, avans_foizi = bekor_qoidasi(zakaz)  # QA-17: zakazga qotirilgan qoida (eski zakazda — joriy sozlama)
    for i, (kun, foiz) in enumerate(qoida):
        if kun > 0:
            yuqori = tr(f' ({qoida[i - 1][0] - 1} kungacha)') if i > 0 else ''
            qismlar.append(tr(f"{kun} kun va undan ko'p{yuqori} qolganda — {foiz}%"))
        else:
            oldingi = qoida[i - 1][0] if i > 0 else 0
            qismlar.append(tr(f"{oldingi} kundan kam qolganda — {foiz}%") if oldingi else tr(f"istalgan vaqtda — {foiz}%"))
    bandlar.append({'sarlavha': 'Bekor qilish va avansni qaytarish',
                    'matn': bekor_qilish_matni(zakaz, asos, avans_foizi, qismlar, tr)})

    # Salonning o'z bandlari (admin paneldan); avtomatik bandlar sozlamalarga bog'liq bo'lgani uchun tahrirlanmaydi
    for b in soz.shartnoma_bandlari or []:
        bandlar.append({'sarlavha': b['sarlavha'], 'matn': b['matn']})

    bandlar.append({
        'sarlavha': "Shaxsiy ma'lumotlar",
        'matn': "Mijoz ushbu shartnomani bajarish maqsadida o'zining shaxsiy ma'lumotlari (F.I.O., telefon, garov "
                "ma'lumotlari) salon tomonidan qayta ishlanishiga va O'zbekiston hududida saqlanishiga rozilik beradi."})

    return {
        **_asos(zakaz), 'tur': 'shartnoma', 'sarlavha': f'Ijara shartnomasi № {zakaz.raqam}',
        'pozitsiyalar': _pozitsiyalar(zakaz), 'salonchi_xizmatlari': _salonchi_qatorlari(zakaz),
        'narx': {'asosiy': zakaz.asosiy_narx, 'ustama': zakaz.ustama, 'chegirma': zakaz.chegirma,
                 'salonchi_xizmati': zakaz.salonchi_xizmati, 'jami': zakaz.jami, 'tolangan': tolangan, 'qoldiq': zakaz.jami - tolangan},
        'bandlar': [{'raqam': i, **b} for i, b in enumerate(bandlar, 1)],
        'imzolar': ['Salon', 'Mijoz'],
    }


def bekor_qilish_matni(zakaz, asos, avans_foizi, qismlar, tr=_ozi):
    """Shartnomaning bekor qilish bandi zakazga qotirilgan qoidani aniq aytadi (C-21, QA-17), raqamli misol bilan.
    `qismlar` allaqachon hujjat tilida; qolgan bo'laklar `tr` bilan o'giriladi."""
    boshi = tr("Zakaz libos berilgunga qadar bekor qilinishi mumkin. ")
    oxiri = tr(". Libos berilgandan keyin zakaz bekor qilinmaydi, faqat muddatidan oldin qaytariladi.")
    if asos == 'tolangan':
        return (boshi + tr("To'langan summaning qaytariladigan qismi olib ketish sanasigacha qolgan kunga bog'liq: ")
                + '; '.join(qismlar) + oxiri)
    if avans_foizi:
        avans = zakaz.jami * avans_foizi // 100
        return (boshi + tr(f"Avans — zakaz summasining {avans_foizi}% i (bu zakazda {_som(zakaz.jami)} dan {_som(avans)}). "
                           "Avansning qaytariladigan qismi olib ketish sanasigacha qolgan kunga bog'liq: ") + '; '.join(qismlar)
                + tr(". Avansdan ortiq oldindan to'langan summa to'liq qaytariladi") + oxiri)
    return (boshi + tr("Avansning qaytariladigan qismi olib ketish sanasigacha qolgan kunga bog'liq: ") + '; '.join(qismlar)
            + tr(". Avans — bron qilishda avans sifatida to'langan summa; avansdan tashqari oldindan to'langan summa "
                 "to'liq qaytariladi") + oxiri)


def kvitansiya(zakaz, tr=_ozi):
    """To'lovlar kvitansiyasi (C-09): mijozga qaytarilgan pul manfiy va «Qaytarildi» nomi bilan; rahbar «kelmadi»
    degan o'tkazma `kelmadi: true` (hisobga olinmagan — chizib ko'rsatiladi); bekor qilingan zakazda pastki blok
    «To'langan · Qaytarildi · Ushlab qolindi» (qoldiq yo'q — mijoz hech narsa qarzdor emas)."""
    if zakaz.holat == Zakaz.Holat.CHEGIRMA_KUTILMOQDA:
        raise HujjatXatosi("Chegirma tasdiqlanmaguncha shartnoma va kvitansiya chop etilmaydi.")
    tolovlar = zakaz.tolovlar.filter(tur__in=[Tolov.Tur.AVANS, Tolov.Tur.QOLDIQ, Tolov.Tur.JARIMA,
                                              Tolov.Tur.VOZVRAT]).select_related('xodim').order_by('vaqt')
    if not tolovlar:
        raise HujjatXatosi("Zakazda hali to'lov yo'q.")
    qatorlar = []
    for t in tolovlar:
        chiqim = t.tur == Tolov.Tur.VOZVRAT
        qatorlar.append({'tur': 'Qaytarildi' if chiqim else t.get_tur_display(), 'summa': -t.summa if chiqim else t.summa,
                         'usul': t.get_usul_display(), 'sana': timezone.localtime(t.vaqt).date(), 'xodim': t.xodim.ism,
                         'chiqim': chiqim, 'kelmadi': t.tasdiq == Tolov.Tasdiq.KELMADI})
    if zakaz.holat == Zakaz.Holat.BEKOR:
        kirim = sum(t.summa for t in tolovlar if t.tur in (Tolov.Tur.AVANS, Tolov.Tur.QOLDIQ)
                    and t.tasdiq != Tolov.Tasdiq.KELMADI)
        qaytdi = sum(t.summa for t in tolovlar if t.tur == Tolov.Tur.VOZVRAT)
        narx = {'bekor': True, 'jami': zakaz.jami, 'tolangan': kirim, 'qaytarildi': qaytdi, 'ushlab_qolindi': kirim - qaytdi}
    else:
        tolangan = tolangan_summa(zakaz)
        narx = {'jami': zakaz.jami, 'tolangan': tolangan, 'qoldiq': zakaz.jami - tolangan}
    return {
        **_asos(zakaz), 'tur': 'kvitansiya', 'sarlavha': f"To'lov kvitansiyasi (zakaz № {zakaz.raqam})",
        'pozitsiyalar': _pozitsiyalar(zakaz), 'tolovlar': qatorlar, 'narx': narx,
        'imzolar': ['Sotuvchi', 'Mijoz'],
    }


def dalolatnoma(zakaz, tr=_ozi):
    """Garov qabul qilish va qaytarish dalolatnomasi; sotuvchi va mijoz imzolaydi (FT-7.4, FT-7.5)."""
    zaloglar = list(zakaz.zaloglar.order_by('id'))  # qayta chop etilganda ushlanma o'sha garovda tursin
    if not zaloglar:
        raise HujjatXatosi('Zakazda garov yo\'q.')
    akt = getattr(zakaz, 'qaytarish_akti', None)
    qatorlar = []
    ushlash = akt.ushlab_qolingan if akt else 0  # jarima pul garovlaridan tartib bilan ushlangan (rental.libos_qaytarish)
    for z in zaloglar:
        ushlandi = 0
        holat = z.get_holat_display()
        if z.turi == Zalog.Turi.PUL:
            tavsif = _som(z.summa)
            if z.qaytarilgan and ushlash:
                ushlandi = min(ushlash, z.summa)
                ushlash -= ushlandi
                holat = ('Jarimaga ushlab qolindi' if ushlandi == z.summa
                         else f"{_som(z.summa - ushlandi)} qaytarildi, {_som(ushlandi)} jarimaga ushlab qolindi")
        elif z.turi == Zalog.Turi.HUJJAT:
            tavsif = f'{z.hujjat_turi} № {z.hujjat_raqami}'
        else:
            tavsif = f"{z.tavsif}, {z.ogirlik_gr} g, taxminiy qiymati {_som(z.summa)}"
        qatorlar.append({'yorliq': z.yorliq, 'turi': z.get_turi_display(), 'tavsif': tavsif,
                         'holat': holat, 'ushlab_qolindi': ushlandi,
                         'olingan': timezone.localtime(z.olingan).date(),
                         # to'liq ushlangan pul garov mijozga qaytarilmagan — «qaytarilgan» sanasi yo'q
                         'qaytarilgan': (timezone.localtime(z.qaytarilgan).date()
                                         if z.qaytarilgan and not (ushlandi and ushlandi == z.summa) else None)})
    qaytarish = None
    if akt:
        qaytarish = {'sana': akt.sana, 'tekshiruv': akt.get_tekshiruv_display(), 'jarima': akt.jarima,
                     'ushlab_qolingan': akt.ushlab_qolingan, 'qarz': akt.qarz,
                     'kechikish_kunlari': akt.kechikish_kunlari, 'tortilgan_gr': akt.tortilgan_gr,
                     'ogirlik_mos': akt.ogirlik_mos}
    return {
        **_asos(zakaz), 'tur': 'dalolatnoma',
        'sarlavha': f"Garov qabul qilish{' va qaytarish' if akt else ''} dalolatnomasi (zakaz № {zakaz.raqam})",
        'zaloglar': qatorlar, 'qaytarish_akti': qaytarish,  # 'qaytarish' — asosiy qismdagi sana
        'imzolar': ['Sotuvchi', 'Mijoz'],
    }


TURLAR = {'shartnoma': shartnoma, 'kvitansiya': kvitansiya, 'dalolatnoma': dalolatnoma}
