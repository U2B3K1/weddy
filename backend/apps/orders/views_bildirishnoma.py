"""Xodim qo'ng'iroqchasi (R2): sotuvchiga ham bildirishnomalar — rahbar qarorini kutmasdan ko'radi.

`GET /api/bildirishnomalar/` — joriy xodim uchun:
- chegirma so'rovi natijasi (u so'ragan, rahbar oxirgi 24 soatda tasdiqlagan yoki rad etgan);
- unga topshirilgan va hali qabul qilinmagan pul (cash — faqat o'qiladi);
- bugun mijozga qo'ng'iroq qilish kerak bo'lgan eslatmalar soni («Bog'landim» bosilmaganlari);
- C-24: u qabul qilgan o'tkazmani rahbar «kelmadi» deb belgilagan (pulni mijozdan qayta olish kerak) va kassadan to'lagan
  xarajati rad etilgan (kamomad) — oxirgi 7 kun. Avval bular faqat Telegramga borardi.
Hech narsa yozmaydi; «ko'rildi» belgisi qurilmada saqlanadi (frontend).
"""
from datetime import timedelta

from django.db.models import F, Q, Sum
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.tenants.permissions import IsStaff

from .models import ChegirmaSorovi, Zakaz

NATIJA_SOAT = 24  # chegirma qarori shuncha vaqt ko'rinadi
OGOH_KUN = 7      # «kelmadi» va rad etilgan xarajat shuncha kun ko'rinadi (qurilmada ochilguncha)


def _som(n):
    return f'{int(n or 0):,}'.replace(',', ' ') + " so'm"


def _chegirma_matni(c):
    # (671) har holat — to'liq f-satr: «{nima}» kabi so'z yoki «: 200 000 so'm» kabi bo'lak alohida qiymat bo'lsa, tarjima andozasi
    # uni o'girmaydi (ruscha xodim «chegirma: одобрено: 200 000 so'm» ko'rardi)
    kim = f'#{c.zakaz.raqam} {c.zakaz.mijoz.fio or c.zakaz.mijoz.telefon}'
    promo = bool(c.promokod_ishlatilishi_id)
    if c.holat == ChegirmaSorovi.Holat.TASDIQLANDI:
        if c.tasdiqlangan_summa:
            s = _som(c.tasdiqlangan_summa)
            return f'{kim} — promokod tasdiqlandi: {s}' if promo else f'{kim} — chegirma tasdiqlandi: {s}'
        return f'{kim} — promokod tasdiqlandi' if promo else f'{kim} — chegirma tasdiqlandi'
    if c.rahbar_izohi:
        izoh = c.rahbar_izohi
        return f'{kim} — promokod rad etildi: «{izoh}»' if promo else f'{kim} — chegirma rad etildi: «{izoh}»'
    return f'{kim} — promokod rad etildi' if promo else f'{kim} — chegirma rad etildi'


def _kelmadi_matni(t):
    """(671) Zakaz va summa alohida joyda: yonma-yon ikki qiymat («{kim}{summa}») andozada bo'linmaydi — «so'm» o'girilmasdi."""
    s = _som(t.summa)
    if t.zakaz_id:
        mijoz = t.zakaz.mijoz.fio or t.zakaz.mijoz.telefon
        return f"#{t.zakaz.raqam} {mijoz} — {s} o'tkazma kelmadi: pulni mijozdan qayta oling"
    return f"{s} o'tkazma kelmadi: pulni mijozdan qayta oling"


def bildirishnomalar(salon, xodim, hozir=None, filial=False):
    """`filial` — xodim ko'radigan filial id si (ilovada `korish_filiali`: qurilma filiali ham hisobga olinadi); berilmasa —
    xodim yozuvidan (`xodim_filiali`). Biriktirilmagan sotuvchi bir nechta filialli salonda hech qaysi filial ishini ko'rmaydi."""
    from apps.cash.models import KassaTopshirish

    from .views_royxat import eslatmalar

    hozir = hozir or timezone.now()
    xabarlar = []
    for c in (ChegirmaSorovi.objects.filter(salon=salon, sotuvchi=xodim, rahbar__isnull=False, qaror_vaqti__gte=hozir - timedelta(hours=NATIJA_SOAT),
                                            holat__in=[ChegirmaSorovi.Holat.TASDIQLANDI, ChegirmaSorovi.Holat.RAD])
              .select_related('zakaz__mijoz').order_by('-qaror_vaqti')[:10]):
        xabarlar.append({'kalit': f'chegirma-{c.id}', 'tur': 'chegirma_tasdiq' if c.holat == ChegirmaSorovi.Holat.TASDIQLANDI
                         else 'chegirma_rad', 'matn': _chegirma_matni(c), 'soni': 1, 'zakaz_id': c.zakaz_id,
                         'vaqt': c.qaror_vaqti})
    from apps.cash.models import Tolov
    from apps.finance.models import Xarajat
    for t in (Tolov.objects.filter(salon=salon, xodim=xodim, tasdiq=Tolov.Tasdiq.KELMADI,
                                   tasdiq_vaqti__gte=hozir - timedelta(days=OGOH_KUN))
              .select_related('zakaz__mijoz').order_by('-tasdiq_vaqti')[:10]):
        xabarlar.append({'kalit': f'kelmadi-{t.id}', 'tur': 'otkazma_kelmadi', 'soni': 1, 'zakaz_id': t.zakaz_id,
                         'summa': t.summa, 'vaqt': t.tasdiq_vaqti, 'matn': _kelmadi_matni(t)})
    # muddat qaror vaqtidan: rahbar eski xarajatni kech rad etsa ham sotuvchi ko'radi (332); eski yozuvlarda — xarajat sanasidan
    yaqinda = (Q(qaror_vaqti__gte=hozir - timedelta(days=OGOH_KUN))
               | Q(qaror_vaqti__isnull=True, sana__gte=timezone.localdate() - timedelta(days=OGOH_KUN)))
    for x in (Xarajat.objects.filter(yaqinda, salon=salon, kiritgan=xodim, holat=Xarajat.Holat.RAD, tolov__isnull=False)
              .order_by(F('qaror_vaqti').desc(nulls_last=True), '-sana', '-id')[:10]):
        xabarlar.append({'kalit': f'xarajat-rad-{x.id}', 'tur': 'xarajat_rad', 'soni': 1, 'summa': x.summa, 'vaqt': x.qaror_vaqti,
                         'matn': f"Kassadan to'langan xarajatingiz ({x.sana:%d.%m}, {_som(x.summa)}) rad etildi — kamomad hisoblanadi"})
    kutayotgan = KassaTopshirish.objects.filter(salon=salon, kimga=xodim, holat=KassaTopshirish.Holat.KUTILMOQDA)
    t = kutayotgan.aggregate(s=Sum('summa'))
    soni = kutayotgan.count()
    if soni:
        kimdan = sorted({x.kimdan.ism for x in kutayotgan.select_related('kimdan')})
        xabarlar.append({'kalit': 'topshiriq', 'tur': 'topshiriq', 'soni': soni, 'summa': t['s'] or 0,
                         'matn': f"Sizga {_som(t['s'])} topshirildi ({', '.join(kimdan)}) — sanab, qabul qiling"})
    # «Bugungi ishlar» — bosh sahifadagi kartalar bilan bir xil ta'rif; faqat ish bor bo'lsa chiqadi (vaziyatga qarab).
    # Kundalik operatsion ishlar (olib ketish, qaytarish, qo'ng'iroq) — xodimlarga; rahbarga — kechikkan va qarzdorlar
    from .views_royxat import BUGUN_FILTRLARI, _kechikkan
    bugun = timezone.localdate()
    zakazlar = Zakaz.objects.filter(salon=salon)
    rahbar = xodim.rol == xodim.Rol.RAHBAR
    if filial is False:
        from apps.tenants.filial_biriktirish import xodim_filiali
        filial = xodim_filiali(xodim)
    if (f := filial):  # sotuvchi faqat o'z filiali (bitta filialli salonda filialsizlari ham) zakazlarini sanaydi — bosh sahifadek
        from apps.tenants.filial_biriktirish import oz_filial_sharti
        zakazlar = zakazlar.filter(oz_filial_sharti(salon, f))
    # matn — to'liq f-satr (son ichida): ruschada son gap oxirida turadi (apps/tenants/tarjima.py andozasi)
    for tur, son, matn in (
        ('olib', 0 if rahbar else BUGUN_FILTRLARI['bugun_olib'](zakazlar).count(),
         lambda n: f"{n} ta mijoz bugun libos olib ketadi — qoldiq va garovni oling"),
        ('qaytar', 0 if rahbar else BUGUN_FILTRLARI['bugun_qaytar'](zakazlar).count(),
         lambda n: f"{n} ta zakazning libosi bugun qaytariladi"),
        ('kechikkan', _kechikkan(zakazlar).count(), lambda n: f"{n} ta kechikkan qaytarish — mijozga qo'ng'iroq qiling"),
    ):
        if son:
            xabarlar.append({'kalit': f'{tur}-{bugun}', 'tur': tur, 'soni': son, 'matn': matn(son)})
    qongiroq = 0
    if not rahbar:
        royxat = [e for e in eslatmalar(salon, bugun) if not e['boglangan']]
        if f:
            korinadi = set(zakazlar.filter(id__in=[e['zakaz_id'] for e in royxat]).values_list('id', flat=True))
            royxat = [e for e in royxat if e['zakaz_id'] in korinadi]
        qongiroq = len(royxat)
    if qongiroq:
        xabarlar.append({'kalit': f'qongiroq-{bugun}', 'tur': 'qongiroq', 'soni': qongiroq,
                         'matn': f"Bugun {qongiroq} ta mijozga qo'ng'iroq qilish kerak"})
    if rahbar:  # qarzdorlar ro'yxati faqat rahbarga ko'rinadi
        from .views_royxat import qarz_jami
        qarzdor = qarz_jami(salon)['soni']  # Dashboard, Mijozlar va Qarzdorlar ro'yxati bilan bir ta'rif
        if qarzdor:
            xabarlar.append({'kalit': f'qarzdor-{bugun}', 'tur': 'qarzdor', 'soni': qarzdor,
                             'matn': f"{qarzdor} ta mijozning qarzi bor: to'lanmagan qoldiq, jarima yoki zarar"})
        from apps.finance.avtomatik import ilova_eslatmasi
        if oy := ilova_eslatmasi(salon):  # oy o'zi yopilishidan oldin (335); Telegram ulanmagan bo'lsa ham ko'rinadi
            xabarlar.append({**oy, 'tur': 'oy_yopiladi', 'soni': 1})
    # Platforma egasining e'lonlari (yangiliklar) — ro'yxat boshida (apps/tenants/elon.py)
    from apps.tenants.elon import xodim_elonlari
    return xodim_elonlari(xodim, hozir) + xabarlar


class BildirishnomalarView(APIView):
    """GET /api/bildirishnomalar/ → {"xabarlar": [{kalit, tur, matn, soni, zakaz_id?, summa?, vaqt?}], "soni": N}"""
    permission_classes = [IsStaff]

    def get(self, request):
        from apps.tenants.views_filial import korish_filiali
        xabarlar = bildirishnomalar(request.salon, request.user, filial=korish_filiali(request))
        return Response({'xabarlar': xabarlar, 'soni': sum(x['soni'] for x in xabarlar)})
