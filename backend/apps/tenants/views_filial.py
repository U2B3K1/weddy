"""Filiallar (F1, FT-22.8): salon ichida bir nechta filial; soni tarif limiti bilan cheklanadi.

2026-12-21 (egasi): filialni platforma egasi qo'shadi va o'z login-parolini beradi; shu login bilan kirgan qurilma
filialga qotiriladi. Sotuvchi/kassir faqat o'zi biriktirilgan filialda ishlaydi (`joriy_filial`, `auth`).

Birinchi versiya: filial — libos qayerda turgani, zakaz qayerda rasmiylashtirilgani va qurilma qaysi filialda ekanini
bildiradi. Kassa: har filialda doim o'z smenasi (`cash`; 2026-12-22 dan tanlov yo'q — «filial_kassasi» maydoni ishlatilmaydi).
"""
from django.db import transaction
from django.db.models import Q
from rest_framework import serializers
from rest_framework.exceptions import APIException, NotFound
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Filial, IshonchliQurilma, Salon, Xodim, jurnalga_yoz
from .permissions import IsRahbar, IsStaff, SalonYozishRuxsati


def qurilma_filiali(request):
    """So'rov kelgan qurilmaning filiali (qurilma filialga biriktirilmagan yoki filial nofaol bo'lsa None)."""
    qid = getattr(request, 'qurilma_id', None)
    if not qid:
        return None
    q = IshonchliQurilma.objects.select_related('filial').filter(id=qid, salon=request.salon).first()
    request._filial_logini = bool(q and q.filial_logini and q.filial_id and q.filial.faol)
    return q.filial if q and q.filial_id and q.filial.faol else None


def filial_loginimi(request):
    """Qurilma filial logini bilan kirganmi — unda filiali qotirilgan, rahbar ham faqat shu filialni ko'radi."""
    if not hasattr(request, '_filial_logini'):
        qurilma_filiali(request)
    return getattr(request, '_filial_logini', False)


FILIAL_PLATFORMADA = "Yangi filialni platforma egasi qo'shadi va uning login-parolini beradi — unga murojaat qiling."
FILIAL_QOTIRILGAN = "Bu qurilma filial logini bilan kirgan — filiali o'zgarmaydi."


def rahbar_tanlovi(request):
    """Rahbarning yuqori paneldagi filial tanlovi — `X-Filial` sarlavhasi (frontend shu tabda saqlaydi; planshetning o'z
    filiali o'zgarmaydi, aks holda rahbar hisobot ko'rib, o'sha planshetdagi sotuvchilarni chiqarib yuborardi). Filial —
    obyekt, 'barcha' — None, sarlavha yo'q yoki noto'g'ri — False (qurilma filiali). Filial logini qurilmasida — False."""
    v = request.META.get('HTTP_X_FILIAL')
    if not v or filial_loginimi(request):
        return False
    if v == 'barcha':
        return None
    f = Filial.objects.filter(salon=request.salon, id=int(v), faol=True).first() if v.isdecimal() else None
    return f or False


def joriy_filial(request):
    """Yangi zakaz, libos, xarajat va kassa smenasi yoziladigan filial (egasi, 2026-12-21: «har kim faqat o'z filialida
    ishlaydi, ma'lumotlar aralashmaydi»). Sotuvchi/kassir — o'zi biriktirilgan filial (qurilma qayerda bo'lishidan
    qat'i nazar); biriktirilmagan bo'lsa — qurilma filiali. Rahbar — yuqori paneldagi tanlovi (`rahbar_tanlovi`),
    tanlamagan bo'lsa — qurilma filiali."""
    if not hasattr(request, '_joriy_filial'):  # bitta so'rovda bir necha marta chaqiriladi
        xodim = request.user
        if getattr(xodim, 'rol', None) == Xodim.Rol.RAHBAR:
            t = rahbar_tanlovi(request)
            request._joriy_filial = qurilma_filiali(request) if t is False else t
        else:
            request._joriy_filial = (xodim.filial if getattr(xodim, 'ish_filiali', None) else None) or qurilma_filiali(request)
    return request._joriy_filial


from .filial_biriktirish import HECH_QAYSI  # noqa: E402 — filialsiz sotuvchi bir nechta filialli salonda hech narsa ko'rmaydi


def korish_filiali(request):
    """Xodim ko'radigan filial id si. Rahbar — None (hamma filial); sotuvchi/kassir — `joriy_filial` (o'z filiali,
    biriktirilmagan bo'lsa qurilma filiali); ikkalasi ham yo'q — None (filial yo'q yoki bitta filialli salon).
    Bir nechta filialli salonda filialsiz eski xodim filialsiz qurilmada (rahbar «Barcha filiallar»ni tanlagan) —
    `HECH_QAYSI`: hamma filial ma'lumoti unga ochilib qolmasin."""
    if getattr(request.user, 'rol', None) == Xodim.Rol.RAHBAR:
        return None
    f = joriy_filial(request)
    if f:
        return f.id
    return HECH_QAYSI if qattiq_filial(request) else None


def qattiq_filial(request):
    """Salonda bir nechta faol filial bormi — bor bo'lsa filialsiz libos/dona/zakazni faqat rahbar ko'radi
    (egasi, 2026-12-22; apps/tenants/filial_biriktirish.py). Bitta so'rovda bir marta hisoblanadi."""
    if not hasattr(request, '_qattiq_filial'):
        from .filial_biriktirish import bir_nechta_filial
        request._qattiq_filial = bir_nechta_filial(request.salon)
    return request._qattiq_filial


def filial_sharti(request, yol='filial', umumiy=False):
    """Q: xodim ko'radigan yozuvlar — o'z filiali; bitta filialli salonda filialga biriktirilmaganlar ham. Rahbarga —
    hammasi. `umumiy=True` — filialsiz yozuv «butun salon» degani (sanoq): u har doim ko'rinadi."""
    f = korish_filiali(request)
    if f is None:
        return Q()
    if not umumiy and qattiq_filial(request):
        return Q(**{f'{yol}_id': f})
    return Q(**{f'{yol}_id': f}) | Q(**{f'{yol}__isnull': True})


FILIAL_TANLANG = ("Qaysi filialga yoziladi? Yuqori panelda filialni tanlang — «Barcha filiallar» faqat ko'rish uchun.")


class FilialTanlanmagan(APIException):
    """409 {'detail', 'kod': 'filial_tanlanmagan'} — frontend sababni ko'rsatadi."""
    status_code = 409

    def __init__(self, detail=FILIAL_TANLANG):
        super().__init__({'detail': detail, 'kod': 'filial_tanlanmagan'})


def yozish_filiali(request):
    """Yangi libos, dona yoki smena yoziladigan filial (`joriy_filial`). Bir nechta filialli salonda filialsiz yozuv
    hech kimniki emas — filial tanlanmagan bo'lsa (rahbar «Barcha filiallar»da) 409."""
    f = joriy_filial(request)
    if f is None and qattiq_filial(request):
        raise FilialTanlanmagan()
    return f


def royxat_filiali(request):
    """Ro'yxat, kalendar, kassa, Dashboard va hisobotlar qaysi filial bo'yicha (egasi, 2026-12-22: «filiallar mustaqil;
    rahbar bitta akkauntdan filtr bilan filiallarini tanlab kuzatadi»). Sotuvchi/kassir — o'z filiali. Rahbar —
    yuqori paneldagi tanlov (shu qurilma filiali); `?filial=` berilsa — o'sha (bo'sh — barcha filiallar). None — hammasi.
    Rahbar tafsilot, tasdiq va havolalarda hamma filialga kiradi (`filial_sharti`) — filtr faqat ko'rinish uchun."""
    if getattr(request.user, 'rol', None) != Xodim.Rol.RAHBAR:
        return korish_filiali(request)
    if filial_loginimi(request):  # filial logini bilan kirgan qurilma — faqat o'sha filial (`?filial=` ham o'zgartirmaydi)
        return qurilma_filiali(request).id
    p = request.query_params.get('filial')
    if p is not None:
        return int(p) if p.isdecimal() else None
    f = joriy_filial(request)  # yuqori paneldagi tanlov (yoki qurilma filiali)
    return f.id if f else None


def royxat_sharti(request, yol='filial', umumiy=False):
    """`filial_sharti` kabi, lekin rahbarga ham uning filtri (`royxat_filiali`) bo'yicha."""
    f = royxat_filiali(request)
    if f is None:
        return Q()
    if not umumiy and qattiq_filial(request):
        return Q(**{f'{yol}_id': f})
    return Q(**{f'{yol}_id': f}) | Q(**{f'{yol}__isnull': True})


def sorovdagi_filial(request):
    """So'rovdagi `filial` (ko'chirish/biriktirish uchun): faol Filial yoki None (bo'sh — biriktirilmagan).
    Topilmasa yoki raqam bo'lmasa — 404."""
    fid = request.data.get('filial')
    if not fid:  # None, '', 0, false — biriktirilmagan
        return None
    filial = Filial.objects.filter(salon=request.salon, id=fid, faol=True).first() if str(fid).isdecimal() else None
    if not filial:
        raise NotFound('Filial topilmadi.')
    return filial


def filial_json(f):
    """Login ko'rsatiladi (rahbar planshetga kiritadi), parol (xeshi ham) — yo'q."""
    return {'id': f.id, 'nomi': f.nomi, 'manzil': f.manzil, 'faol': f.faol, 'login': f.login}


class FilialSerializer(serializers.Serializer):
    nomi = serializers.CharField(max_length=100)
    manzil = serializers.CharField(max_length=300, required=False, allow_blank=True)
    faol = serializers.BooleanField(required=False)


def _limit_xatosi(salon, qoshiladi=1):
    """Tarifdagi filiallar limiti (FT-22.8). Tarifsiz salon (demo) cheklanmaydi."""
    if salon.tarif_id is None:
        return None
    faol = Filial.objects.filter(salon=salon, faol=True).count()
    if faol + qoshiladi > salon.tarif.filial_limit:
        return Response({'detail': f"Tarif bo'yicha {salon.tarif.filial_limit} tadan ortiq filial ochib bo'lmaydi."}, status=409)
    return None


class FiliallarView(APIView):
    """GET — har bir xodim (filtr va tanlov uchun); POST — rahbar."""

    def get_permissions(self):
        return [IsStaff()] if self.request.method == 'GET' else [IsRahbar(), SalonYozishRuxsati()]

    def get(self, request):
        qs = Filial.objects.filter(salon=request.salon)
        if request.user.rol != 'rahbar' or request.query_params.get('hammasi') != '1':
            qs = qs.filter(faol=True)
        joriy = joriy_filial(request)
        return Response({'filiallar': [filial_json(f) for f in qs], 'joriy': joriy.id if joriy else None,
                         'qotirilgan': filial_loginimi(request),  # filial logini — tanlov ko'rsatilmaydi
                         'qoshish_mumkin': request.salon.oquv})

    @transaction.atomic
    def post(self, request):
        # Filialni platforma egasi qo'shadi va unga login-parol beradi (egasi, 2026-12-21). O'quv salonida (Academy R4C
        # darsi) rahbar hali o'zi qo'shadi — dars yangi tartibga qayta yozilguncha.
        if not request.salon.oquv:
            return Response({'detail': FILIAL_PLATFORMADA}, status=403)
        ser = FilialSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        Salon.objects.select_for_update(no_key=True).filter(id=request.salon.id).first()  # limit navbat bilan (329)
        xato = _limit_xatosi(request.salon)
        if xato:
            return xato
        d = ser.validated_data
        if Filial.objects.filter(salon=request.salon, nomi__iexact=d['nomi'].strip()).exists():
            return Response({'detail': 'Bunday nomli filial bor.'}, status=409)
        from .filial_biriktirish import avtomatik_biriktir, yagona_filialga_biriktir
        with transaction.atomic():
            yagona_filialga_biriktir(request.salon.id)  # ikkinchi filialdan oldin: filialsiz yozuvlar birinchisiniki
            f = Filial.objects.create(salon=request.salon, nomi=d['nomi'].strip(), manzil=d.get('manzil', ''))
            avtomatik_biriktir(f.salon_id)  # filiallar soni o'zgardi: shubhasiz filialsiz yozuvlar o'zi biriktiriladi
        jurnalga_yoz(request.salon, request.user, 'filial_qoshildi', f.nomi)
        return Response(filial_json(f), status=201)


class JoriyFilialView(APIView):
    """PATCH {filial: id | null} — shu qurilma qaysi filialda ishlashi (yuqori paneldagi filial tanlovi).
    Sozlama → Qurilmalar'dagi biriktirish bilan bir xil amal, faqat so'rov kelgan qurilmaning o'ziga; rahbar."""
    permission_classes = [IsRahbar, SalonYozishRuxsati]

    def patch(self, request):
        qid = getattr(request, 'qurilma_id', None)
        q = IshonchliQurilma.objects.filter(id=qid, salon=request.salon, faol=True).first() if qid else None
        if not q:
            return Response({'detail': "Bu qurilma ro'yxatda yo'q — filialni Sozlama → Qurilmalar orqali biriktiring."}, status=409)
        if q.filial_logini:
            return Response({'detail': FILIAL_QOTIRILGAN}, status=409)
        q.filial = sorovdagi_filial(request)
        q.save(update_fields=['filial'])
        jurnalga_yoz(request.salon, request.user, 'qurilma_filiali', q.nomi, '', q.filial.nomi if q.filial else 'filialsiz')
        return Response({'joriy': q.filial_id})


class FilialView(APIView):
    permission_classes = [IsRahbar, SalonYozishRuxsati]

    @transaction.atomic
    def patch(self, request, pk):
        Salon.objects.select_for_update(no_key=True).filter(id=request.salon.id).first()  # limit navbat bilan (337)
        # (750) qator qulfi: kassa bo'shligini tekshirish va o'chirish orasida shu filialda smena ochilmasin (`smena_ochish`)
        f = Filial.objects.select_for_update().filter(salon=request.salon, id=pk).first()
        if not f:
            raise NotFound('Filial topilmadi.')
        ser = FilialSerializer(data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        if d.get('faol') is True and not f.faol:
            xato = _limit_xatosi(request.salon)
            if xato:
                return xato
        if d.get('faol') is False and f.faol:
            # Filial kassasi bo'sh bo'lmasa o'chirilmaydi: aks holda qurilma filialsiz bo'lib, umumiy kassada ikkinchi
            # smena ochilardi va filial puli ochiq smenada qolib ketardi (filiallar puli aralashardi)
            from apps.cash.pul_olish import kassa_holati
            holat = kassa_holati(request.salon, f.id)
            if holat == 'ochiq':
                return Response({'detail': f"«{f.nomi}» kassasida smena ochiq. Avval smenani yoping, keyin filialni o'chiring."}, status=409)
            if holat == 'pul':
                return Response({'detail': f"«{f.nomi}» kassasida pul qolgan. Avval pulni oling (Kassa → Pul olish), keyin filialni o'chiring."}, status=409)
            # Xodimlari qolsa — ular filialsiz bo'lib, boshqa filiallar ma'lumotini ko'rib qolardi (filiallar aralashmasin).
            # Boshqa faol filial yo'q bo'lsa — salon bitta joyda ishlaydi, xodimlar hamma narsani ko'radi (cheklov kerak emas).
            if (Filial.objects.filter(salon=request.salon, faol=True).exclude(id=f.id).exists()
                    and (soni := Xodim.objects.filter(salon=request.salon, filial=f, faol=True)
                         .exclude(rol=Xodim.Rol.RAHBAR).count())):
                return Response({'detail': f"«{f.nomi}» filialida {soni} ta xodim bor. Avval ularni boshqa filialga o'tkazing "
                                           "(Sozlama → Xodimlar), keyin filialni o'chiring."}, status=409)
        if 'nomi' in d and Filial.objects.filter(salon=request.salon, nomi__iexact=d['nomi'].strip()).exclude(id=f.id).exists():
            return Response({'detail': 'Bunday nomli filial bor.'}, status=409)
        from .filial_biriktirish import avtomatik_biriktir, yagona_filialga_biriktir
        with transaction.atomic():
            if d.get('faol') is True and not f.faol:
                yagona_filialga_biriktir(f.salon_id)  # qayta yoqilishidan oldin: eski yagona filial yozuvlari unda qoladi
            for nom, qiymat in d.items():
                setattr(f, nom, qiymat.strip() if nom == 'nomi' else qiymat)
            f.save()
            avtomatik_biriktir(f.salon_id)  # filiallar soni o'zgardi: shubhasiz filialsiz yozuvlar o'zi biriktiriladi
        jurnalga_yoz(request.salon, request.user, 'filial_ozgardi', f.nomi, '', 'faol' if f.faol else 'nofaol')
        return Response(filial_json(f))


class BiriktirilmaganView(APIView):
    """Rahbarning bir martalik «Filialga biriktirish» oynasi (egasi, 2026-12-22). Bir nechta filialli salonda filialsiz
    (yoki o'chirilgan filialdagi) libos, aksessuar donasi va faol zakazni sotuvchilar ko'rmaydi — rahbar ularni taqsimlaydi.

    GET — ro'yxatlar; POST {turi: libos|dona|zakaz, idlar: [...], filial} — biriktirish. Har biriktirishdan keyin
    shubhasizlari o'zi ergashadi (`avtomatik_biriktir`): masalan, libosi filialga o'tgan filialsiz zakaz ham o'sha filialga.
    Obuna tugagan salonda ham ishlaydi: biriktirilmagan zakazni sotuvchi ko'rmasa, boshlangan zakazni yakunlab bo'lmaydi."""
    permission_classes = [IsRahbar, SalonYozishRuxsati]
    faqat_korishda_ruxsat = True

    def get(self, request):
        from apps.catalog.models import AksessuarDona, Libos
        from apps.orders.models import Zakaz

        from .filial_biriktirish import faol_filiallar_soni, taqsimlanadiganlar
        s = request.salon
        liboslar, donalar, zakazlar = taqsimlanadiganlar(s)
        liboslar = liboslar.select_related('kategoriya').order_by('kategoriya__tartib', 'artikul')
        donalar = donalar.select_related('aksessuar').order_by('aksessuar__nomi', 'yorliq')
        zakazlar = zakazlar.select_related('mijoz').order_by('olib_ketish', 'raqam')
        bir_nechta = faol_filiallar_soni(s) > 1
        # filiali yo'q (yoki o'chirilgan) xodim hamma filial ma'lumotini ko'radi — bu faqat bir nechta filialda muammo;
        # bitta filialda u baribir o'sha joyniki
        xodimlar = (Xodim.objects.filter(salon=s, faol=True).exclude(rol=Xodim.Rol.RAHBAR)
                    .filter(Q(filial__isnull=True) | Q(filial__faol=False)).order_by('ism')
                    if bir_nechta else Xodim.objects.none())
        return Response({
            # o'chirilgan filialda qolgan yozuvlar bitta filialda ham taqsimlanadi
            'kerak': bir_nechta or liboslar.exists() or donalar.exists() or zakazlar.exists() or xodimlar.exists(),
            'filiallar': [{'id': f.id, 'nomi': f.nomi} for f in Filial.objects.filter(salon=s, faol=True).order_by('id')],
            'liboslar': [{'id': l.id, 'artikul': l.artikul, 'nomi': l.nomi, 'kategoriya': l.kategoriya.nomi} for l in liboslar],
            'donalar': [{'id': d.id, 'yorliq': d.yorliq, 'aksessuar': d.aksessuar.nomi} for d in donalar],
            'zakazlar': [{'id': z.id, 'raqam': z.raqam, 'mijoz': z.mijoz.fio or z.mijoz.telefon,
                          'olib_ketish': z.olib_ketish, 'holat_nomi': z.get_holat_display()} for z in zakazlar],
            'xodimlar': [{'id': x.id, 'ism': x.ism} for x in xodimlar],
        })

    def post(self, request):
        from apps.catalog.models import AksessuarDona, Libos
        from apps.orders.models import Zakaz

        from .filial_biriktirish import FAOL_ZAKAZ, avtomatik_biriktir, taqsim_sharti
        turi = request.data.get('turi')
        model = {'libos': Libos, 'dona': AksessuarDona, 'zakaz': Zakaz}.get(turi) if isinstance(turi, str) else None
        idlar = request.data.get('idlar')
        if not model or not isinstance(idlar, list) or not idlar or not all(isinstance(i, int) for i in idlar):
            return Response({'detail': "Nimani biriktirish kerakligi ko'rsatilmagan."}, status=400)
        filial = sorovdagi_filial(request)
        if not filial:
            return Response({'filial': ['Filialni tanlang.']}, status=400)
        qs = model.objects.filter(taqsim_sharti(request.salon), salon=request.salon, id__in=idlar)  # faqat hali biriktirilmaganlar
        if model is Zakaz:
            qs = qs.filter(holat__in=FAOL_ZAKAZ)
        else:  # boshqa filialda kelgusi zakazi bo'lsa — katalogdagi ko'chirish kabi rad etiladi (2026-12-22)
            from apps.catalog.views import kochirish_ogohlantirishi
            ids = list(qs.values_list('id', flat=True))
            if (ogoh := kochirish_ogohlantirishi(request, filial=filial,
                                                 **{'liboslar' if model is Libos else 'donalar': ids})):
                return ogoh
        with transaction.atomic():
            soni = qs.update(filial=filial)
            nom = {'libos': 'libos', 'dona': 'aksessuar donasi', 'zakaz': 'zakaz'}[turi]
            jurnalga_yoz(request.salon, request.user, 'filialga_biriktirildi', f'{soni} ta {nom}', '', filial.nomi)
            avto = avtomatik_biriktir(request.salon.id)
        return Response({'biriktirildi': soni, 'ozi': avto, **self.get(request).data})
