from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.tenants.models import Jurnal, Xodim, jurnalga_yoz, sozlama
from apps.tenants.kiritish import id_yoki_yoq
from apps.tenants.permissions import IsRahbar, IsStaff, SalonYozishRuxsati, yozish_taqiqi

from apps.cash.services import KassaXatosi, xato_tanasi
from apps.finance.services import XarajatXatosi
from apps.tenants.views_filial import filial_sharti, royxat_sharti

from .models import AksessuarDona, Kategoriya, Libos, LibosToplami, Rasm, Sanoq, TamirYozuvi, YetkazibBeruvchi
from .manekin import joylashuvni_saqlash, manekin_json, qatlam_yaratish
from .rasm import rasm_yuklash, rasmni_ochirish
from .sanoq import belgilash, ochiq_sanoq, qator_json, sanoq_bekor, sanoq_boshlash, sanoq_json, sanoq_yakunlash
from .tamir import tamirga_berish, tamirni_tugatish
from .yetkazib import YetkazibXatosi, libos_xaridi_yoz
from .services import (KatalogXatosi, OMMAVIY_MAKS, oraliq_artikullari, QOLDA_HOLATLAR, keyingi_artikul, tozalashni_yakunla, libos_qoshish,
                       liboslarga_amal, liboslarni_kop_ochirish, liboslarni_kop_rad_etish, liboslarni_kop_tasdiqlash, liboslarni_ommaviy_qoshish,
                       libosni_ozgartirish, libosni_rad_etish, libosni_tasdiqlash)


def rasm_json(r, request):
    # ochira_oladi — «×» faqat ruxsat bo'lsa ko'rsatiladi (rahbar yoki rasmni yuklagan xodim, RasmOchirishView bilan bir xil)
    return {'id': r.id, 'katta': request.build_absolute_uri(r.katta.url),
            'kichik': request.build_absolute_uri(r.kichik.url), 'standart': r.standart,
            'fonsiz': request.build_absolute_uri(r.fonsiz.url) if r.fonsiz else None,
            'ochira_oladi': _rahbar(request) or r.yuklagan_id == request.user.id}


def mijozdagi_liboslar(salon, liboslar=None):
    """Hozir mijozda turgan liboslar: {libos_id: qaytish sanasi} — berilgan («berildi») zakazdagi pozitsiyalar
    (sanoqdagi `_joylar` bilan bir xil ta'rif). Libos holati berishda o'zgarmaydi («bo'sh» qoladi), shuning uchun
    katalog «mijozda»ni shu yerdan biladi."""
    from apps.orders.models import Zakaz, ZakazPozitsiya
    qs = ZakazPozitsiya.objects.filter(salon=salon, zakaz__holat=Zakaz.Holat.BERILDI)
    if liboslar is not None:
        qs = qs.filter(libos__in=liboslar)
    return dict(qs.order_by('zakaz__qaytarish').values_list('libos_id', 'zakaz__qaytarish'))


def ijara_korsatkichlari(salon):
    """Kanvas libos kartasi: shu oydagi ijaralar (shu oyda to'liq to'langan, bekor qilinmagan zakazlar — hisobotlar bilan bir
    xil) va eng yaqin kelgusi bron sanasi: ({libos_id: son}, {libos_id: sana})."""
    from django.db.models import Count, Min
    from django.utils import timezone

    from apps.orders.models import Zakaz, ZakazPozitsiya
    H = Zakaz.Holat
    bugun = timezone.localdate()
    qs = ZakazPozitsiya.objects.filter(salon=salon)
    # «Bu oy» — Hisobotlardagi «Ijaralar» bilan bir ta'rif: shu oyda to'liq to'langan, bekor qilinmagan zakazlar. Avval olib
    # ketish sanasi bo'yicha sanalib, hali bo'lmagan 22-dekabr broni «bu oy 1 marta», hisobotda esa 0 chiqardi (2026-12-12)
    from apps.finance.reports import tushum_zakazlari
    bu_oy = dict(qs.filter(zakaz__in=tushum_zakazlari(salon, bugun.replace(day=1), bugun, {}))
                 .values_list('libos_id').annotate(n=Count('zakaz', distinct=True)))
    keyingi = dict(qs.filter(zakaz__holat__in=[H.VAQTINCHALIK, H.CHEGIRMA_KUTILMOQDA, H.BRON], zakaz__olib_ketish__gte=bugun)
                   .values_list('libos_id').annotate(s=Min('zakaz__olib_ketish')))
    return bu_oy, keyingi


def libos_json(l, rahbar, request=None, rasmlar=False, mijozda=None):
    """Tannarx faqat rahbarga ko'rinadi (FT-3.5, 3-bo'lim). `mijozda` — `mijozdagi_liboslar()` natijasi (berilmasa
    shu libos uchun so'raladi): mijozda bo'lsa `mijozda: true` va `qaytish` — kelishilgan qaytarish sanasi."""
    if mijozda is None:
        mijozda = mijozdagi_liboslar(l.salon_id, [l.id])
    d = {'id': l.id, 'artikul': l.artikul, 'nomi': l.nomi, 'kategoriya': l.kategoriya.nomi,
         'kategoriya_id': l.kategoriya_id, 'olcham': l.olcham, 'rang': l.rang, 'holat': l.holat,
         'ijara_narxi': l.ijara_narxi, 'zalog': l.zalog, 'filial': l.filial_id, 'toplam': l.toplam_id,
         'qoshgan': l.qoshgan.ism if l.qoshgan else None,
         'mijozda': l.id in mijozda, 'qaytish': mijozda.get(l.id)}
    if request is not None:
        r = list(l.rasmlar.all())  # prefetch qilingan bo'lsa qo'shimcha so'rov yo'q
        d['rasm'] = request.build_absolute_uri(r[0].kichik.url) if r else None
        d['rasmlar_soni'] = len(r)
        if rasmlar:
            d['rasmlar'] = [rasm_json(x, request) for x in r]
            d['manekin'] = manekin_json(l, request)
        if rahbar:
            d['standart_emas'] = sum(1 for x in r if not x.standart)
    if rahbar:
        d.update(tannarx=l.tannarx, bufer_kun=l.bufer_kun, yetkazib_beruvchi=l.yetkazib_beruvchi_id, sotilgan_narx=l.sotilgan_narx)
    return d


def _rahbar(request):
    return request.user.rol == Xodim.Rol.RAHBAR


def kochirish_ogohlantirishi(request, liboslar=(), donalar=(), filial=None):
    """Libos/donani boshqa filialga ko'chirish taqiqi (egasi, 2026-12-22: «filiallar mustaqil, bir-biri bilan oldi-berdi
    qilib chalkashmasin»): boshqa filialning kelgusi zakazi bor bo'lsa — 409 va soni, tasdiq bilan ham ko'chirilmaydi
    (avval 2026-12-21 da faqat ogohlantirardi). Ko'chirilsa o'sha filial sotuvchisi zakazdagi libosni ko'rmay qolardi.
    Taqiq kerak bo'lmasa None. `filial` — qayerga: shu filial zakazlari va filialsiz zakazlar (ular libosdan keyin o'sha
    filialga o'tadi — `avtomatik_biriktir`) sanalmaydi: ular uchun hech narsa yo'qolmaydi."""
    if not (liboslar or donalar):
        return None
    from apps.bookings.models import AksessuarBron, Bron
    boshqa = Q(zakaz__filial__isnull=False) & ~Q(zakaz__filial_id=filial.id if filial else None)
    zakazlar = set(Bron.kelgusi().filter(boshqa, libos_id__in=list(liboslar), zakaz__isnull=False)
                   .values_list('zakaz_id', flat=True))
    zakazlar |= set(AksessuarBron.kelgusi().filter(boshqa, dona_id__in=list(donalar), zakaz__isnull=False)
                    .values_list('zakaz_id', flat=True))
    if not zakazlar:
        return None
    n = len(zakazlar)
    if len(liboslar) + len(donalar) > 1:
        matn = (f"Belgilangan liboslarda boshqa filialning {n} ta kelgusi zakazi bor — ular o'sha filialda qoladi. "
                "Zakazlar yopilgandan keyin ko'chiring yoki ularni belgidan olib tashlang.")
    elif liboslar:
        matn = (f"Bu libosda boshqa filialning {n} ta kelgusi zakazi bor — libos o'sha filialda qoladi. "
                "Zakazlar yopilgandan keyin ko'chiring.")
    else:
        matn = (f"Bu donada boshqa filialning {n} ta kelgusi zakazi bor — dona o'sha filialda qoladi. "
                "Zakazlar yopilgandan keyin ko'chiring.")
    return Response({'detail': matn,
                     'kod': 'kelgusi_zakaz', 'soni': len(zakazlar)}, status=409)


def _libos(request, pk):
    libos = (Libos.objects.select_related('kategoriya', 'qoshgan').prefetch_related('rasmlar')
             .filter(filial_sharti(request), salon=request.salon, id=pk).first())
    if not libos:
        raise NotFound('Libos topilmadi.')
    return libos


def _bajar(fn, **kw):
    try:
        return fn(**kw), None
    except (KatalogXatosi, KassaXatosi, XarajatXatosi, YetkazibXatosi) as e:
        return None, Response(xato_tanasi(e), status=409)


class LibosYaratSerializer(serializers.Serializer):
    artikul = serializers.CharField(max_length=50, required=False, allow_blank=True, default='')  # avto sozlamada bo'sh bo'lishi mumkin
    nomi = serializers.CharField(max_length=200)
    kategoriya = serializers.IntegerField()
    olcham = serializers.CharField(required=False, allow_blank=True, default='', max_length=20)  # (734) bazadagi chegara
    rang = serializers.CharField(required=False, allow_blank=True, default='', max_length=50)
    ijara_narxi = serializers.IntegerField(min_value=0, default=0)
    zalog = serializers.IntegerField(min_value=0, default=0)
    tannarx = serializers.IntegerField(min_value=0, required=False)
    # faqat rahbar: qayerdan olingan va hozir qancha to'langan (berilmasa — tannarx to'liq to'langan; qolgani qarz)
    yetkazib_beruvchi = serializers.IntegerField(required=False, allow_null=True)
    tolandi = serializers.IntegerField(min_value=0, required=False, allow_null=True)


class KeyingiArtikulView(APIView):
    """GET — libos qo'shish formasi uchun: prefiks va keyingi avto artikul (avto o'chirilgan bo'lsa null)."""
    permission_classes = [IsStaff]

    def get(self, request):
        soz = sozlama(request.salon)
        return Response({'prefiks': soz.artikul_prefiks,
                         'artikul': keyingi_artikul(request.salon, soz) if soz.artikul_avto else None})


# Katalog ro'yxati bitta so'rovda keladi. Chegara faqat himoya uchun (avval 300 edi: 300 dan ortiq libosli salonda
# qolganlari ro'yxatda jimgina ko'rinmay qolardi).
LIBOS_ROYXAT_MAKS = 3000


class LiboslarView(APIView):
    permission_classes = [IsStaff]

    def get(self, request):
        tozalashni_yakunla(request.salon)  # bufer kuni o'tgan «tozalashda» liboslar bo'sh bo'ladi
        # sotuvchi — o'z filiali; rahbar — yuqori paneldagi filtr (yoki ?filial=)
        qs = (Libos.objects.filter(royxat_sharti(request), salon=request.salon).select_related('kategoriya', 'qoshgan')
              .prefetch_related('rasmlar'))
        p = request.query_params
        if p.get('holat'):
            qs = qs.filter(holat=p['holat'])
        elif not _rahbar(request) or p.get('faol') == '1':
            qs = qs.exclude(holat__in=[Libos.Holat.SOTILDI, Libos.Holat.HISOBDAN_CHIQARILDI, Libos.Holat.ARXIV])
        if p.get('kategoriya', '').isdecimal():
            qs = qs.filter(kategoriya_id=int(p['kategoriya']))
        if p.get('q'):
            qs = qs.filter(artikul__icontains=p['q']) | qs.filter(nomi__icontains=p['q'])
        rahbar = _rahbar(request)
        mijozda = mijozdagi_liboslar(request.salon)  # bitta so'rov butun ro'yxat uchun
        bu_oy, keyingi = ijara_korsatkichlari(request.salon)
        liboslar = list(qs.order_by('artikul')[:LIBOS_ROYXAT_MAKS])
        # necha marta kiyilgan — faqat rahbarga (egasi, 2026-12-28)
        from .pasport import kiyilgan_soni
        kiyilgan = kiyilgan_soni(request.salon, [l.id for l in liboslar]) if rahbar else None
        return Response([{**libos_json(l, rahbar, request, mijozda=mijozda), 'bu_oy': bu_oy.get(l.id, 0),
                          'keyingi_bron': keyingi.get(l.id), **({'kiyilgan': kiyilgan.get(l.id, 0)} if rahbar else {})}
                         for l in liboslar])

    def post(self, request):
        if (rad := yozish_taqiqi(request, self)):  # o'zbekcha sabab bilan (C-12)
            return rad
        ser = LibosYaratSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        kat = Kategoriya.objects.filter(salon=request.salon, id=d.pop('kategoriya')).first()
        if not kat:
            return Response({'kategoriya': ['Topilmadi.']}, status=400)
        if _rahbar(request):  # tannarxsiz yoki narxsiz libos katalogga chiqmaydi (foyda va qoplash noto'g'ri hisoblanardi)
            yoq = {}
            if not d.get('ijara_narxi'):
                yoq['ijara_narxi'] = ['Ijara narxini kiriting.']
            if d.get('tannarx') is None:
                yoq['tannarx'] = ["Tannarxni kiriting — libos qanchaga olingan. Busiz foyda noto'g'ri hisoblanadi."]
            if yoq:
                return Response(yoq, status=400)
        yb_id, tolandi = d.pop('yetkazib_beruvchi', None), d.pop('tolandi', None)
        yb = None
        if yb_id and _rahbar(request):  # sotuvchi tannarx kabi yetkazib beruvchini ham kiritmaydi
            yb = YetkazibBeruvchi.objects.filter(salon=request.salon, id=yb_id).first()
            if not yb:
                return Response({'yetkazib_beruvchi': ['Topilmadi.']}, status=400)
            if tolandi is not None and tolandi > (d.get('tannarx') or 0):
                return Response({'tolandi': ["Tannarxdan ko'p bo'lishi mumkin emas."]}, status=400)
        from apps.tenants.views_filial import yozish_filiali
        filial = yozish_filiali(request)  # bir nechta filialda «Barcha filiallar» tanlangan bo'lsa — 409
        with transaction.atomic():
            libos, err = _bajar(libos_qoshish, salon=request.salon, xodim=request.user, kategoriya=kat, **d)
            # Filial libos bilan bitta tranzaksiyada (aksessuar kabi): alohida saqlansa, oradagi lahzada yoki keyingi
            # saqlash yiqilsa 2+ filialli salonda libos filialsiz qolib, «Filialga biriktirilmaganlar»ga tushardi
            if filial and libos is not None:
                libos.filial = filial
                libos.save(update_fields=['filial'])
            if yb and libos is not None:
                libos_xaridi_yoz(salon=request.salon, rahbar=request.user, libos=libos, yb=yb, tolandi=tolandi)
        return err or Response(libos_json(libos, _rahbar(request), request), status=201)


class LiboslarOmmaviySerializer(serializers.Serializer):
    prefiks = serializers.CharField(max_length=40, required=False, allow_blank=True, default='')  # masalan: LB
    dan = serializers.IntegerField(min_value=0)
    gacha = serializers.IntegerField(min_value=0)
    xona = serializers.IntegerField(min_value=0, max_value=10, default=0)  # «001» dan boshlansa — 3 (LB001, LB002…)
    kategoriya = serializers.IntegerField()
    nomi = serializers.CharField(max_length=200, required=False, allow_blank=True, default='')  # bo'sh — kategoriya nomi
    ijara_narxi = serializers.IntegerField(min_value=0, default=0)
    zalog = serializers.IntegerField(min_value=0, default=0)
    tannarx = serializers.IntegerField(min_value=0, required=False)
    jami_tannarx = serializers.IntegerField(min_value=0, required=False)   # butun to'plamniki — teng bo'linadi
    yetkazib_beruvchi = serializers.IntegerField(required=False, allow_null=True)
    tolandi = serializers.IntegerField(min_value=0, required=False, allow_null=True)  # hozir to'langani; bo'sh — hammasi qarz
    toplam_nomi = serializers.CharField(max_length=120, required=False, allow_blank=True, default='')  # xarid nomi
    izoh = serializers.CharField(max_length=500, required=False, allow_blank=True, default='')
    bolish = serializers.ChoiceField(choices=['narx', 'teng'], default='narx')  # jami tannarx: ijara narxiga qarab yoki teng
    # qaysi filialga (faqat rahbar tanlaydi): berilmasa — shu qurilma filiali; null — filialsiz
    filial = serializers.IntegerField(required=False, allow_null=True)
    # {artikul: {olcham, rang, ijara_narxi, tannarx}} — shu libosga alohida qiymat (bo'sh — umumiy)
    qatorlar = serializers.DictField(child=serializers.DictField(), required=False, default=dict)

    def validate_qatorlar(self, v):
        toza = {}
        for a, q in v.items():
            r = {}
            for k in ('olcham', 'rang'):
                if q.get(k) not in (None, ''):
                    r[k] = str(q[k]).strip()
            # (734) bazadagi chegara: uzun qiymat butun to'plamni umumiy «juda uzun» xatosi bilan rad ettirardi
            if len(r.get('olcham', '')) > 20:
                raise ValidationError(f"{a}: o'lcham 20 belgidan oshmasin.")
            if len(r.get('rang', '')) > 50:
                raise ValidationError(f"{a}: rang 50 belgidan oshmasin.")
            for k in ('ijara_narxi', 'tannarx'):
                if q.get(k) not in (None, ''):
                    try:
                        n = int(q[k])
                    except (TypeError, ValueError):  # maydon nomi alohida satrda — ruschaga o'girilsin (tarjima.py)
                        raise ValidationError(f"{a}: ijara narxi son bo'lsin." if k == 'ijara_narxi'
                                              else f"{a}: tannarx son bo'lsin.")
                    if n < 0:
                        raise ValidationError(f"{a}: ijara narxi manfiy bo'lmasin." if k == 'ijara_narxi'
                                              else f"{a}: tannarx manfiy bo'lmasin.")
                    r[k] = n
            if r:
                toza[str(a)] = r
        return toza


def _yb(request, yid):
    if yid is None:
        return None
    yb = YetkazibBeruvchi.objects.filter(salon=request.salon, id=yid).first()
    if not yb:
        raise ValidationError({'yetkazib_beruvchi': ['Topilmadi.']})
    return yb


class LiboslarOmmaviyView(APIView):
    """POST — bir nechta libos bir safarda: prefiks + raqamlar oralig'i (LB100–LB200), bitta kategoriyaga.
    Javob — qisqa xulosa: nechta qo'shildi, birinchi va oxirgi artikul, allaqachon bor bo'lgani uchun o'tkazilganlar."""
    permission_classes = [SalonYozishRuxsati]

    def post(self, request):
        ser = LiboslarOmmaviySerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        kat = Kategoriya.objects.filter(salon=request.salon, id=d.pop('kategoriya')).first()
        if not kat:
            return Response({'kategoriya': ['Topilmadi.']}, status=400)
        from apps.tenants.views_filial import FilialTanlanmagan, qattiq_filial, sorovdagi_filial, yozish_filiali
        d['yetkazib_beruvchi'] = _yb(request, d.get('yetkazib_beruvchi')) if _rahbar(request) else None
        tanlangan = 'filial' in d
        d.pop('filial', None)
        # sotuvchi filialni almashtira olmaydi (yuqori paneldagi tanlov ham faqat rahbarda) — doim shu qurilmaniki
        filial = sorovdagi_filial(request) if tanlangan and _rahbar(request) else yozish_filiali(request)
        if filial is None and qattiq_filial(request):  # bir nechta filialda filialsiz libos hech kimniki emas
            raise FilialTanlanmagan("Liboslar qaysi filialga qo'shilsin? Filialni tanlang.")
        natija, err = _bajar(liboslarni_ommaviy_qoshish, salon=request.salon, xodim=request.user, kategoriya=kat,
                             filial=filial, **d)
        return err or Response({**natija, 'maks': OMMAVIY_MAKS}, status=201)


class LiboslarOmmaviyBorView(APIView):
    """GET ?prefiks=&dan=&gacha=&xona= — oraliqdagi qaysi artikullar salonda allaqachon bor (saqlashdan oldin
    formada ko'rsatish uchun). Javob: {soni, bor: [...]} (oraliq ko'pi bilan OMMAVIY_MAKS)."""
    permission_classes = [SalonYozishRuxsati]

    def get(self, request):
        class S(serializers.Serializer):
            prefiks = serializers.CharField(max_length=40, required=False, allow_blank=True, default='')
            dan = serializers.IntegerField(min_value=0)
            gacha = serializers.IntegerField(min_value=0)
            xona = serializers.IntegerField(min_value=0, max_value=10, default=0)

        ser = S(data=request.query_params)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        if d['gacha'] < d['dan'] or d['gacha'] - d['dan'] + 1 > OMMAVIY_MAKS:
            return Response({'soni': 0, 'bor': []})
        artikullar = oraliq_artikullari(d['prefiks'].strip(), d['dan'], d['gacha'], d['xona'])
        mavjud = {a.lower() for a in Libos.objects.filter(salon=request.salon).values_list('artikul', flat=True)}
        bor = [a for a in artikullar if a.lower() in mavjud]
        return Response({'soni': len(artikullar), 'bor': bor})


class LiboslarAmalView(APIView):
    """POST {idlar: [...], amal, qiymat} — belgilangan liboslarga bitta amal (rahbar): ijara narxi, narxni foizga,
    garov, kategoriya, holat, filial, yetkazib beruvchi. Hammasi yoki hech biri."""
    permission_classes = [IsRahbar, SalonYozishRuxsati]

    def post(self, request):
        class S(serializers.Serializer):
            idlar = serializers.ListField(child=serializers.IntegerField(), allow_empty=False, max_length=OMMAVIY_MAKS)  # (543)
            amal = serializers.ChoiceField(choices=['ijara_narxi', 'ijara_foiz', 'zalog', 'kategoriya', 'holat', 'filial',
                                                    'yetkazib_beruvchi'])
            qiymat = serializers.JSONField(allow_null=True)
            tolandi = serializers.IntegerField(min_value=0, required=False, allow_null=True)  # faqat yetkazib beruvchida

        ser = S(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        amal, q = d['amal'], d['qiymat']
        if amal in ('ijara_narxi', 'zalog', 'ijara_foiz'):
            try:
                q = int(q)
            except (TypeError, ValueError):
                raise ValidationError({'qiymat': ['Son kiriting.']})
            if amal != 'ijara_foiz' and q < 0:
                raise ValidationError({'qiymat': ["Manfiy bo'lmasin."]})
        elif amal == 'kategoriya':
            q = Kategoriya.objects.filter(salon=request.salon, id=id_yoki_yoq(q), turi=Kategoriya.Turi.LIBOS).first()
            if not q:
                raise ValidationError({'qiymat': ['Kategoriya topilmadi.']})
        elif amal == 'holat':
            if q not in [h.value for h in QOLDA_HOLATLAR]:
                raise ValidationError({'qiymat': ["Bu holatga o'tkazib bo'lmaydi."]})
        elif amal == 'filial':
            from apps.tenants.models import Filial
            if q not in (None, ''):
                # faqat faol filial — bitta libos tahriri va aksessuar donasi bilan bir xil (`sorovdagi_filial`)
                q = Filial.objects.filter(salon=request.salon, id=id_yoki_yoq(q), faol=True).first()
                if not q:
                    raise ValidationError({'qiymat': ['Filial topilmadi.']})
            else:
                q = None
        elif amal == 'yetkazib_beruvchi':
            q = _yb(request, id_yoki_yoq(q)) if q not in (None, '') else None
        with transaction.atomic():
            if amal == 'filial':
                # (755) liboslar qulflanib, keyin kelgusi zakaz tekshiriladi (bitta libos tahriri kabi): qulfsiz tekshiruvda shu
                # payt saqlanayotgan boshqa filial zakazi ko'rinmasdi; tartib — `liboslarga_amal` qulfi bilan bir xil
                ozgaradi = [i for i, f in Libos.objects.select_for_update().filter(salon=request.salon, id__in=d['idlar'])
                            .order_by('artikul').values_list('id', 'filial_id') if f != (q.id if q else None)]
                if (ogoh := kochirish_ogohlantirishi(request, liboslar=ozgaradi, filial=q)):
                    return ogoh
            natija, err = _bajar(liboslarga_amal, salon=request.salon, rahbar=request.user, idlar=d['idlar'], amal=amal,
                                 qiymat=q, tolandi=d.get('tolandi'))
            if not err and amal == 'filial':  # filialsiz faol zakazlar libosdan keyin o'sha filialga o'tadi
                from apps.tenants.filial_biriktirish import avtomatik_biriktir
                avtomatik_biriktir(request.salon.id)
        return err or Response(natija)


class XaridlarView(APIView):
    """GET — xaridlar va har birining holati (summa, qaytgan pul, foiz). POST {idlar, nomi, jami_summa, sana?, izoh?,
    yetkazib_beruvchi?, tolandi?} — katalogdagi belgilangan liboslarni bitta xarid qilib yozish (rahbar)."""
    permission_classes = [IsRahbar]

    def get(self, request):
        from .xaridlar import xaridlar_holati
        return Response(xaridlar_holati(request.salon))

    def post(self, request):
        if (rad := yozish_taqiqi(request, self)):
            return rad
        from .xaridlar import xarid_qilish

        class S(serializers.Serializer):
            idlar = serializers.ListField(child=serializers.IntegerField(), allow_empty=False, max_length=OMMAVIY_MAKS)  # (543)
            nomi = serializers.CharField(max_length=120)
            jami_summa = serializers.IntegerField(min_value=0)
            sana = serializers.DateField(required=False, allow_null=True)
            izoh = serializers.CharField(max_length=500, required=False, allow_blank=True, default='')
            yetkazib_beruvchi = serializers.IntegerField(required=False, allow_null=True)
            tolandi = serializers.IntegerField(min_value=0, required=False, allow_null=True)
            bolish = serializers.ChoiceField(choices=['narx', 'teng'], default='narx')

        ser = S(data=request.data)
        ser.is_valid(raise_exception=True)
        d = dict(ser.validated_data)
        d['yetkazib_beruvchi'] = _yb(request, d.get('yetkazib_beruvchi'))
        tp, err = _bajar(xarid_qilish, salon=request.salon, rahbar=request.user, **d)
        return err or Response({'id': tp.id, 'nomi': tp.nomi, 'soni': tp.soni, 'tolandi': tp.tolandi}, status=201)


class XaridOylariView(APIView):
    """POST {idlar} — liboslar puli qaysi oyga yozilgani va u oy yopilganmi (o'zgartirishdan oldingi izoh uchun, 334)."""
    permission_classes = [IsRahbar]

    def post(self, request):
        from apps.finance.reports import liboslar_xarid_oyi

        class S(serializers.Serializer):
            idlar = serializers.ListField(child=serializers.IntegerField(), allow_empty=False, max_length=OMMAVIY_MAKS)

        ser = S(data=request.data)
        ser.is_valid(raise_exception=True)
        qs = Libos.objects.filter(salon=request.salon, id__in=ser.validated_data['idlar']).select_related('toplam')
        return Response(liboslar_xarid_oyi(request.salon, qs))


class XaridView(APIView):
    """GET — bitta xarid liboslari bilan; PATCH {nomi?, izoh?, sana?}; POST — summani hozirgi narxlarga qarab qayta bo'lish."""
    permission_classes = [IsRahbar]

    def _tp(self, request, pk):
        return get_object_or_404(LibosToplami, salon=request.salon, pk=pk)

    def get(self, request, pk):
        from .xaridlar import xaridlar_holati
        r = xaridlar_holati(request.salon, self._tp(request, pk).id)
        return Response(r[0] if r else {'detail': 'Xaridda libos yo\'q.'}, status=200 if r else 404)

    def patch(self, request, pk):
        if (rad := yozish_taqiqi(request, self)):
            return rad
        from .xaridlar import xaridni_ozgartirish

        class S(serializers.Serializer):
            nomi = serializers.CharField(max_length=120, required=False, allow_blank=True)
            izoh = serializers.CharField(max_length=500, required=False, allow_blank=True)
            sana = serializers.DateField(required=False)

        ser = S(data=request.data)
        ser.is_valid(raise_exception=True)
        tp, err = _bajar(xaridni_ozgartirish, salon=request.salon, rahbar=request.user, toplam=self._tp(request, pk),
                         **ser.validated_data)
        return err or Response({'id': tp.id, 'nomi': tp.korinadigan_nom()})

    def post(self, request, pk):
        if (rad := yozish_taqiqi(request, self)):
            return rad
        from .xaridlar import ulushni_qayta_bolish
        n, err = _bajar(ulushni_qayta_bolish, salon=request.salon, rahbar=request.user, toplam=self._tp(request, pk))
        return err or Response({'soni': n})


class LibosToplamlariView(APIView):
    """GET — tasdiq kutayotgan liboslari bor to'plamlar: kim, qachon, oraliq, nechta kutmoqda, yetkazib beruvchi.
    Faqat rahbar (tasdiq oynasi): sotuvchiga butun salonning — boshqa filiallarning ham — to'plamlari ko'rinmasin."""
    permission_classes = [IsRahbar]

    def get(self, request):
        from django.db.models import Count, Q
        qs = (LibosToplami.objects.filter(salon=request.salon)
              .annotate(kutmoqda=Count('liboslar', filter=Q(liboslar__holat=Libos.Holat.TASDIQ_KUTILMOQDA)),
                        bori=Count('liboslar'))  # rad etilgani to'plamdan chiqadi — `soni` (qo'shilgandagi) eskiradi
              .filter(kutmoqda__gt=0).select_related('qoshgan', 'kategoriya', 'yetkazib_beruvchi'))
        rahbar = _rahbar(request)
        return Response([{'id': t.id, 'qoshgan': t.qoshgan.ism if t.qoshgan else None, 'yaratilgan': t.yaratilgan,
                          'birinchi': t.birinchi, 'oxirgi': t.oxirgi, 'soni': t.bori, 'kutmoqda': t.kutmoqda,
                          'kategoriya': t.kategoriya.nomi if t.kategoriya else None,
                          **({'yetkazib_beruvchi': t.yetkazib_beruvchi_id} if rahbar else {})} for t in qs])


class LiboslarKopTasdiqView(APIView):
    """POST {qatorlar: [{id, ijara_narxi, tannarx?}], jami_tannarx?, yetkazib_beruvchi?} — belgilanganlarni birdan tasdiqlash."""
    permission_classes = [IsRahbar, SalonYozishRuxsati]

    def post(self, request):
        class Q(serializers.Serializer):
            id = serializers.IntegerField()
            ijara_narxi = serializers.IntegerField(min_value=0)
            tannarx = serializers.IntegerField(min_value=0, required=False, allow_null=True)

        class S(serializers.Serializer):
            qatorlar = Q(many=True)
            jami_tannarx = serializers.IntegerField(min_value=0, required=False, allow_null=True)
            yetkazib_beruvchi = serializers.IntegerField(required=False, allow_null=True)
            tolandi = serializers.IntegerField(min_value=0, required=False, allow_null=True)
            bolish = serializers.ChoiceField(choices=['narx', 'teng'], default='narx')

        ser = S(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        n, err = _bajar(liboslarni_kop_tasdiqlash, salon=request.salon, rahbar=request.user, qatorlar=d['qatorlar'],
                        jami_tannarx=d.get('jami_tannarx'), yetkazib_beruvchi=_yb(request, d.get('yetkazib_beruvchi')),
                        tolandi=d.get('tolandi'), bolish=d['bolish'])
        return err or Response({'tasdiqlandi': n})


class LiboslarKopRadView(APIView):
    """POST {idlar: [...], sabab?} — belgilangan tasdiq kutayotgan liboslarni birdan rad etish (arxivga)."""
    permission_classes = [IsRahbar, SalonYozishRuxsati]

    def post(self, request):
        class S(serializers.Serializer):
            idlar = serializers.ListField(child=serializers.IntegerField(), allow_empty=False, max_length=OMMAVIY_MAKS)  # (543)
            sabab = serializers.CharField(max_length=300, required=False, allow_blank=True, default='')

        ser = S(data=request.data)
        ser.is_valid(raise_exception=True)
        n, err = _bajar(liboslarni_kop_rad_etish, salon=request.salon, rahbar=request.user, **ser.validated_data)
        return err or Response({'rad_etildi': n})


class LiboslarKopOchirView(APIView):
    """POST {idlar: [...]} — izi yo'q (ortiqcha, xato qo'shilgan) liboslarni butunlay o'chirish; artikul bo'shaydi."""
    permission_classes = [IsRahbar, SalonYozishRuxsati]

    def post(self, request):
        class S(serializers.Serializer):
            idlar = serializers.ListField(child=serializers.IntegerField(), allow_empty=False, max_length=OMMAVIY_MAKS)  # (543)

        ser = S(data=request.data)
        ser.is_valid(raise_exception=True)
        n, err = _bajar(liboslarni_kop_ochirish, salon=request.salon, rahbar=request.user, **ser.validated_data)
        return err or Response({'ochirildi': n})


class LibosTafsilotView(APIView):
    permission_classes = [IsStaff]

    def get(self, request, pk):
        return Response(libos_json(_libos(request, pk), _rahbar(request), request, rasmlar=True))

    def patch(self, request, pk):
        if (rad := yozish_taqiqi(request, self)):  # «faqat ko'rish»da katalog yopiq (QA-15)
            return rad
        if not _rahbar(request):
            return Response({'detail': "Narx va tannarxni faqat rahbar o'zgartiradi."}, status=403)

        class S(serializers.Serializer):
            ijara_narxi = serializers.IntegerField(min_value=0, required=False)
            tannarx = serializers.IntegerField(min_value=0, required=False)
            zalog = serializers.IntegerField(min_value=0, required=False)
            bufer_kun = serializers.IntegerField(min_value=0, max_value=30, required=False)
            holat = serializers.ChoiceField(choices=[h.value for h in QOLDA_HOLATLAR], required=False)
            # B-05: libos ma'lumoti (xato kiritilgan o'lcham filtrni buzadi — arxivlab qayta qo'shish shart emas)
            artikul = serializers.CharField(max_length=50, required=False)
            nomi = serializers.CharField(max_length=200, required=False)
            kategoriya = serializers.IntegerField(required=False)
            olcham = serializers.CharField(max_length=20, required=False, allow_blank=True)
            rang = serializers.CharField(max_length=50, required=False, allow_blank=True)
            sotilgan_narx = serializers.IntegerField(min_value=0, required=False)  # «Sotildi» — qanchaga (xarid hisobotiga)

        ser = S(data=request.data)
        ser.is_valid(raise_exception=True)
        if 'kategoriya' in ser.validated_data:
            kat = Kategoriya.objects.filter(salon=request.salon, id=ser.validated_data['kategoriya'],
                                            turi=Kategoriya.Turi.LIBOS).first()
            if not kat:
                return Response({'kategoriya': ['Kategoriya topilmadi.']}, status=400)
            ser.validated_data['kategoriya'] = kat
        yb_ozgaradi, yb = 'yetkazib_beruvchi' in request.data, None
        if yb_ozgaradi and request.data['yetkazib_beruvchi']:
            yb_id = id_yoki_yoq(request.data['yetkazib_beruvchi'])
            yb = YetkazibBeruvchi.objects.filter(salon=request.salon, id=yb_id).first() if yb_id else None
            if not yb:
                return Response({'yetkazib_beruvchi': ['Topilmadi.']}, status=400)
        filial_ozgaradi, filial = 'filial' in request.data, None
        if filial_ozgaradi:  # libosni filialga ko'chirish (null — biriktirilmagan)
            from apps.tenants.views_filial import sorovdagi_filial
            filial = sorovdagi_filial(request)
        # Filial va qolgan maydonlar bitta tranzaksiyada: holat rad etilsa filial ham o'zgarmay qoladi
        with transaction.atomic():
            joriy = None
            if filial_ozgaradi:
                # (755) avval qulf, keyin kelgusi zakaz tekshiruvi: qulfsiz tekshirilsa, shu payt saqlanayotgan boshqa filial
                # zakazi ko'rinmay, libos ko'chib ketardi — zakaz bir filialda, libos boshqasida qolardi
                list(Libos.objects.select_for_update().filter(salon=request.salon, id=pk).values_list('id'))
                joriy = _libos(request, pk)
                if joriy.filial_id != (filial.id if filial else None) and (
                        ogoh := kochirish_ogohlantirishi(request, liboslar=[joriy.id], filial=filial)):
                    return ogoh
            libos, err = _bajar(libosni_ozgartirish, salon=request.salon, rahbar=request.user,
                                libos=joriy or _libos(request, pk), **ser.validated_data)
            if not err and filial_ozgaradi and libos.filial_id != (filial.id if filial else None):
                # (621) ichki raqam emas, nomi — xodim filialidagi kabi
                jurnalga_yoz(request.salon, request.user, 'libos_filiali', libos.artikul, libos.filial.nomi if libos.filial else '',
                             filial.nomi if filial else '')
                libos.filial = filial
                libos.save(update_fields=['filial'])
                from apps.tenants.filial_biriktirish import avtomatik_biriktir
                avtomatik_biriktir(request.salon.id)  # filialsiz faol zakazlari (va ularning boshqa liboslari) o'sha filialga
            if not err and yb_ozgaradi and libos.yetkazib_beruvchi_id != (yb.id if yb else None):
                # keyin biriktirilsa to'lov yozilmaydi — tannarx qarzga qo'shiladi, to'lov yetkazib beruvchi sahifasida
                jurnalga_yoz(request.salon, request.user, 'libos_yetkazib_beruvchisi', libos.artikul,
                             libos.yetkazib_beruvchi.nomi if libos.yetkazib_beruvchi else '', yb.nomi if yb else '')
                libos.yetkazib_beruvchi = yb
                libos.save(update_fields=['yetkazib_beruvchi'])
        return err or Response(libos_json(libos, True, request))


class LibosRadView(APIView):
    """POST {sabab?} — rahbar tasdiq kutayotgan libosni rad etadi (arxivga, jurnalga; C-25)."""
    permission_classes = [IsRahbar, SalonYozishRuxsati]

    def post(self, request, pk):
        sabab = str(request.data.get('sabab') or '')[:300]
        libos, err = _bajar(libosni_rad_etish, salon=request.salon, rahbar=request.user, libos=_libos(request, pk), sabab=sabab)
        return err or Response(libos_json(libos, True, request))


class LibosPasportView(APIView):
    """GET — libos pasporti: hozir kimda va qachon qaytadi, kelgusi bronlar; rahbarga — samaradorlik (faqat o'qish)."""
    permission_classes = [IsStaff]

    def get(self, request, pk):
        from .pasport import libos_pasporti
        from apps.tenants.views_filial import korish_filiali, qattiq_filial
        return Response(libos_pasporti(request.salon, _libos(request, pk), rahbar=_rahbar(request),
                                       filial_id=korish_filiali(request), qattiq=qattiq_filial(request)))


class LibosTarixView(APIView):
    """GET — ko'ylak tarixi (egasi, 2026-12-28): kimlar kiygan, ta'mirlar, libos jurnali. Faqat rahbarga, faqat o'qish."""
    permission_classes = [IsRahbar]

    def get(self, request, pk):
        from .pasport import libos_tarixi
        return Response(libos_tarixi(request.salon, _libos(request, pk)))  # pasport kabi: filial sharti bilan


class LibosTasdiqView(APIView):
    permission_classes = [IsRahbar, SalonYozishRuxsati]

    def post(self, request, pk):
        class S(serializers.Serializer):
            ijara_narxi = serializers.IntegerField(min_value=0)
            tannarx = serializers.IntegerField(min_value=0)
            zalog = serializers.IntegerField(min_value=0, required=False)

        ser = S(data=request.data)
        ser.is_valid(raise_exception=True)
        libos, err = _bajar(libosni_tasdiqlash, salon=request.salon, rahbar=request.user,
                            libos=_libos(request, pk), **ser.validated_data)
        return err or Response(libos_json(libos, True, request))


class KategoriyalarView(APIView):
    def get_permissions(self):
        # yaratish — rahbar va salon yozishga ochiq bo'lsa («faqat ko'rish»da katalog yopiq, QA-15)
        return [IsRahbar(), SalonYozishRuxsati()] if self.request.method == 'POST' else [IsStaff()]

    def get(self, request):
        qs = Kategoriya.objects.filter(salon=request.salon)
        return Response([{'id': k.id, 'nomi': k.nomi, 'turi': k.turi, 'bufer_kun': k.bufer_kun} for k in qs])

    def post(self, request):
        class S(serializers.Serializer):
            nomi = serializers.CharField(max_length=100)
            turi = serializers.ChoiceField(choices=['libos', 'aksessuar'], default='libos')
            bufer_kun = serializers.IntegerField(min_value=0, max_value=30, required=False)

        ser = S(data=request.data)
        ser.is_valid(raise_exception=True)
        if Kategoriya.objects.filter(salon=request.salon, nomi=ser.validated_data['nomi'],
                                     turi=ser.validated_data['turi']).exists():
            return Response({'detail': 'Bunday kategoriya bor.'}, status=409)
        k = Kategoriya.objects.create(salon=request.salon, tartib=Kategoriya.objects.filter(
            salon=request.salon).count(), **ser.validated_data)
        return Response({'id': k.id, 'nomi': k.nomi}, status=201)


class KategoriyaView(APIView):
    """PATCH — nom va bufer kunini o'zgartirish; DELETE — faqat bo'sh kategoriyani o'chirish."""
    permission_classes = [IsRahbar, SalonYozishRuxsati]

    def _kategoriya(self, request, pk):
        k = Kategoriya.objects.filter(salon=request.salon, id=pk).first()
        if not k:
            raise NotFound('Kategoriya topilmadi.')
        return k

    @transaction.atomic  # nom bir vaqtda band bo'lsa (noyoblik — 409) jurnalda «o'zgardi» qolmasin
    def patch(self, request, pk):
        class S(serializers.Serializer):
            nomi = serializers.CharField(max_length=100, required=False)
            bufer_kun = serializers.IntegerField(min_value=0, max_value=30, required=False, allow_null=True)

        ser = S(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        k = self._kategoriya(request, pk)
        if 'nomi' in d and d['nomi'] != k.nomi:
            if Kategoriya.objects.filter(salon=request.salon, nomi=d['nomi'], turi=k.turi).exclude(id=k.id).exists():
                return Response({'detail': 'Bunday kategoriya bor.'}, status=409)
            jurnalga_yoz(request.salon, request.user, 'kategoriya_ozgardi', f'kategoriya {k.nomi}', k.nomi, d['nomi'])
            k.nomi = d['nomi']
        if 'bufer_kun' in d:
            k.bufer_kun = d['bufer_kun']
        k.save()
        return Response({'id': k.id, 'nomi': k.nomi, 'turi': k.turi, 'bufer_kun': k.bufer_kun})

    def delete(self, request, pk):
        from .models import Aksessuar
        k = self._kategoriya(request, pk)
        soni = Libos.objects.filter(kategoriya=k).count() + Aksessuar.objects.filter(kategoriya=k).count()
        if soni:
            return Response({'detail': f"Kategoriyada {soni} ta mahsulot bor (arxivdagilar ham hisobda) — o'chirib bo'lmaydi."},
                            status=409)
        # faqat shu kategoriyaga cheklangan promokod kategoriya o'chsa cheklovsiz qolib, hamma liboslarga amal qilardi
        from django.db.models import Count, Q
        from apps.orders.models import Promokod
        # arxivdagi kod ham «Yoqish» bilan qaytadi (536): faqat shu kategoriyaga cheklangan bo'lsa u ham to'sadi;
        # boshqa kategoriyalari ham bo'lsa — cheklov faqat torayadi (annotatsiya filtrdan oldin: hamma kategoriyalari sanaladi)
        kodlar = list(Promokod.objects.filter(salon=request.salon).annotate(kat_soni=Count('kategoriyalar', distinct=True))
                      .filter(kategoriyalar=k).filter(~Q(holat=Promokod.Holat.ARXIV) | Q(kat_soni=1))
                      .values_list('kod', flat=True)[:5])
        if kodlar:
            kodlar = ', '.join(kodlar)
            return Response({'detail': f"Kategoriya promokod chegarasida: {kodlar} — o'chirilsa, kod (arxivdan qayta "
                                       f"yoqilganda ham) hamma liboslarga amal qilardi. Kategoriyani o'chirmay qoldiring "
                                       f"yoki uni bo'sh qoldirib boshqa nom bering."}, status=409)
        with transaction.atomic():  # o'chmasa (shu payt mahsulot qo'shilgan — PROTECT) jurnalda «o'chirildi» qolmasin
            nomi = k.nomi
            k.delete()
            jurnalga_yoz(request.salon, request.user, 'kategoriya_ochirildi', f'kategoriya {nomi}')
        return Response(status=204)


class JurnalView(APIView):
    """Faqat rahbar jurnalni ko'radi (Ilova B)."""
    permission_classes = [IsRahbar]

    def get(self, request):
        qs = Jurnal.objects.filter(salon=request.salon).select_related('xodim')[:200]
        return Response([{'harakat': j.harakat, 'obyekt': j.obyekt, 'eski': j.eski, 'yangi': j.yangi,
                          'xodim': j.xodim.ism if j.xodim else None, 'vaqt': j.vaqt} for j in qs])


def _ochiq_sanoq(request):
    """Shu xodimning ochiq sanog'i: sotuvchi/kassir — faqat o'z filialiniki (egasi, 2026-12-21); rahbar — `sanoq` (id)
    berilsa o'sha, aks holda istalgan ochiq sanoq."""
    if not _rahbar(request):
        from apps.tenants.views_filial import korish_filiali, qattiq_filial
        kf = korish_filiali(request)
        # (712) bitta filialli salonda butun salon sanog'i shu joyniki — filial sotuvchisi ham unga qo'shiladi (filial va
        # butun salon sanog'i bir vaqtda ochiq bo'lmaydi). Bir nechta filialda u boshqa filiallar libosini ham ochib qo'yardi
        return ochiq_sanoq(request.salon, kf) or (ochiq_sanoq(request.salon, None) if kf and not qattiq_filial(request) else None)
    sid = str(request.data.get('sanoq') or request.query_params.get('sanoq') or '')
    if sid.isdecimal():
        return Sanoq.objects.filter(salon=request.salon, id=int(sid), yakunlangan__isnull=True).select_related(
            'filial', 'boshlagan').first()
    return ochiq_sanoq(request.salon)


class SanoqView(APIView):
    """GET — ochiq sanoq (qatorlari bilan) va oxirgi yakunlanganlar; POST {filial?} — yangi sanoq boshlash;
    DELETE — ochiq sanoqni bekor qilish (tasodifan boshlangan bo'lsa: hech kimga xabar yuborilmaydi, tarixda qolmaydi)."""

    def get_permissions(self):
        return [IsStaff()] if self.request.method == 'GET' else [SalonYozishRuxsati()]

    def get(self, request):
        ochiq = _ochiq_sanoq(request)
        # tarix: xodimga — o'z filiali; rahbarga — yuqori paneldagi filtri (Dashboard'dagi «oxirgi sanoq» bilan bir xil)
        tarix = (Sanoq.objects.filter(royxat_sharti(request, umumiy=True), salon=request.salon, yakunlangan__isnull=False)
                 .select_related('filial', 'boshlagan', 'yakunlagan')[:20])
        # rahbarga: barcha ochiq sanoqlar (har filialda bittadan bo'lishi mumkin) — sahifada bir-biriga o'tadi
        ochiqlar = ([{'id': s.id, 'filial': s.filial.nomi if s.filial_id else None}
                     for s in Sanoq.objects.filter(salon=request.salon, yakunlangan__isnull=True).select_related('filial')
                     .order_by('id')] if _rahbar(request) else [])
        return Response({'ochiq': sanoq_json(ochiq, qatorlar=True, request=request) if ochiq else None,
                         'ochiqlar': ochiqlar, 'tarix': [sanoq_json(s) for s in tarix]})

    def post(self, request):
        from apps.tenants.views_filial import joriy_filial, sorovdagi_filial
        # sotuvchi/kassir faqat o'z filialini sanaydi; filialni rahbar tanlaydi (bo'sh — butun salon)
        if _rahbar(request):
            filial = sorovdagi_filial(request) if request.data.get('filial') else None
        else:
            filial = joriy_filial(request)
            from apps.tenants.views_filial import qattiq_filial
            if filial is None and qattiq_filial(request):  # «butun salon» sanog'i — hamma filial liboslari unga ochilardi
                return Response({'detail': "Siz hech qaysi filialga biriktirilmagansiz — sanoqni rahbar boshlaydi."}, status=409)
        s, err = _bajar(sanoq_boshlash, salon=request.salon, xodim=request.user, filial=filial)
        return err or Response(sanoq_json(s, qatorlar=True, request=request), status=201)

    def delete(self, request):
        sanoq = _ochiq_sanoq(request)
        if not sanoq:
            raise NotFound("Ochiq sanoq yo'q.")
        _, err = _bajar(sanoq_bekor, salon=request.salon, xodim=request.user, sanoq=sanoq)
        return err or Response(status=204)


class SanoqBelgilashSerializer(serializers.Serializer):
    artikul = serializers.CharField(max_length=50, required=False, allow_blank=True, default='')
    libos = serializers.IntegerField(required=False)
    dona = serializers.IntegerField(required=False)  # aksessuar donasi (yorliqli)
    topildi = serializers.BooleanField(default=True)


class SanoqBelgilashView(APIView):
    """POST {artikul} (libos artikuli yoki dona yorlig'i — skaner yoki qo'lda) yoki {libos|dona, topildi} (ro'yxatdan)."""
    permission_classes = [SalonYozishRuxsati]

    def post(self, request):
        ser = SanoqBelgilashSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        if not d['artikul'].strip() and 'libos' not in d and 'dona' not in d:
            raise ValidationError({'artikul': ['Artikul yoki yorliqni kiriting.']})
        sanoq = _ochiq_sanoq(request)
        if not sanoq:
            raise NotFound("Ochiq sanoq yo'q.")
        libos = dona = None
        if 'libos' in d:
            libos = Libos.objects.filter(salon=request.salon, id=d['libos']).first()
            if not libos:
                raise NotFound('Libos topilmadi.')
        elif 'dona' in d:
            dona = AksessuarDona.objects.filter(salon=request.salon, id=d['dona']).first()
            if not dona:
                raise NotFound('Aksessuar donasi topilmadi.')
        q, err = _bajar(belgilash, salon=request.salon, xodim=request.user, sanoq=sanoq, topildi=d['topildi'],
                        libos=libos, dona=dona, artikul=d['artikul'])
        return err or Response(qator_json(q, request))


class SanoqYakunlashView(APIView):
    permission_classes = [SalonYozishRuxsati]

    def post(self, request):
        sanoq = _ochiq_sanoq(request)
        if not sanoq:
            raise NotFound("Ochiq sanoq yo'q.")
        izoh = str(request.data.get('izoh') or '')[:300]
        s, err = _bajar(sanoq_yakunlash, salon=request.salon, xodim=request.user, sanoq=sanoq, izoh=izoh)
        return err or Response(sanoq_json(s, qatorlar=True, request=request))


class RasmlarView(APIView):
    """POST /api/liboslar/<id>/rasmlar/ (multipart, maydon: «rasm»). Har bir xodim yuklay oladi (FT-3.5)."""
    parser_classes = [MultiPartParser, FormParser]
    permission_classes = [SalonYozishRuxsati]

    def post(self, request, pk):
        libos = _libos(request, pk)
        fayl = request.FILES.get('rasm')
        if not fayl:
            raise ValidationError({'rasm': ['Rasm faylini yuboring.']})
        r, err = _bajar(rasm_yuklash, salon=request.salon, xodim=request.user, libos=libos, fayl=fayl)
        return err or Response(rasm_json(r, request), status=201)


class RasmFonsizView(APIView):
    """POST /api/rasmlar/<id>/fonsiz/ — manekin uchun fonsiz qatlam tayyorlaydi va libosning manekin rasmi qiladi."""
    permission_classes = [SalonYozishRuxsati]

    def post(self, request, pk):
        # libos filiali ham: boshqa filial libosining rasmiga tegilmasin (avval amal bajarilib, keyin «topilmadi» chiqardi)
        rasm = Rasm.objects.filter(salon=request.salon, id=pk, libos__in=Libos.objects.filter(filial_sharti(request))).first()
        if not rasm:
            raise NotFound('Rasm topilmadi.')
        r, err = _bajar(qatlam_yaratish, salon=request.salon, rasm=rasm)
        return err or Response({**rasm_json(r, request), 'manekin': manekin_json(_libos(request, r.libos_id), request)}, status=201)


class ManekinSerializer(serializers.Serializer):
    x = serializers.FloatField()
    y = serializers.FloatField()
    kattalik = serializers.FloatField()


class ManekinView(APIView):
    """GET — qatlam va saqlangan joylashuv; PATCH — sotuvchi to'g'rilagan holatni saqlash (FT-5.3)."""
    permission_classes = [SalonYozishRuxsati]

    def get(self, request, pk):
        return Response({'manekin': manekin_json(_libos(request, pk), request)})

    def patch(self, request, pk):
        ser = ManekinSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        l, err = _bajar(joylashuvni_saqlash, salon=request.salon, libos=_libos(request, pk), **ser.validated_data)
        return err or Response({'manekin': manekin_json(l, request)})


class RasmOchirishView(APIView):
    """Rasmni rahbar yoki uni yuklagan xodim o'chiradi."""
    permission_classes = [SalonYozishRuxsati]

    def delete(self, request, pk):
        # libos filiali ham: boshqa filial libosining rasmiga tegilmasin (avval amal bajarilib, keyin «topilmadi» chiqardi)
        rasm = Rasm.objects.filter(salon=request.salon, id=pk, libos__in=Libos.objects.filter(filial_sharti(request))).first()
        if not rasm:
            raise NotFound('Rasm topilmadi.')
        if not _rahbar(request) and rasm.yuklagan_id != request.user.id:
            return Response({'detail': "Rasmni faqat rahbar yoki yuklagan xodim o'chiradi."}, status=403)
        rasmni_ochirish(rasm)
        return Response(status=204)


def tamir_json(t):
    return {'id': t.id, 'ish_turi': t.ish_turi, 'kim': t.kim, 'boshlangan': t.boshlangan,
            'tugagan': t.tugagan, 'narx': t.narx, 'kunlar': t.kunlar(), 'ochiq': t.tugagan is None,
            'kiritgan': t.kiritgan.ism if t.kiritgan else None}


class TamirlarView(APIView):
    """Libos kartasidagi ta'mir jurnali (FT-3.10): ro'yxat va ta'mirga berish."""
    permission_classes = [IsStaff]

    def get(self, request, pk):
        libos = _libos(request, pk)
        return Response([tamir_json(t) for t in libos.tamirlar.select_related('kiritgan')])

    def post(self, request, pk):
        if (rad := yozish_taqiqi(request, self)):  # o'zbekcha sabab bilan (C-12)
            return rad

        class S(serializers.Serializer):
            ish_turi = serializers.CharField(max_length=300)
            kim = serializers.CharField(max_length=200, required=False, allow_blank=True, default='')
            sana = serializers.DateField(required=False)

        ser = S(data=request.data)
        ser.is_valid(raise_exception=True)
        t, err = _bajar(tamirga_berish, salon=request.salon, xodim=request.user,
                        libos=_libos(request, pk), **ser.validated_data)
        return err or Response(tamir_json(t), status=201)


class TamirTugatishView(APIView):
    permission_classes = [SalonYozishRuxsati]

    def post(self, request, pk):
        yozuv = TamirYozuvi.objects.filter(filial_sharti(request, 'libos__filial'), salon=request.salon, id=pk).first()
        if not yozuv:
            raise NotFound("Ta'mir yozuvi topilmadi.")

        class S(serializers.Serializer):
            narx = serializers.IntegerField(min_value=0, default=0)
            sana = serializers.DateField(required=False)
            kassadan = serializers.BooleanField(required=False)
            usul = serializers.ChoiceField(choices=['naqd', 'karta', 'click', 'payme'], default='naqd')

        ser = S(data=request.data)
        ser.is_valid(raise_exception=True)
        t, err = _bajar(tamirni_tugatish, salon=request.salon, xodim=request.user, yozuv=yozuv,
                        **ser.validated_data)
        return err or Response(tamir_json(t))
