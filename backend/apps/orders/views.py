from django.db import IntegrityError, transaction
from django.db.models import Min
from rest_framework import serializers
from rest_framework.exceptions import NotFound
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.bookings.models import Bron
from apps.bookings.services import BandlikXatosi
from apps.cash.models import Tolov
from apps.cash.services import KassaXatosi, tolangan_summa, xato_tanasi
from apps.catalog.models import Libos
from apps.tenants.permissions import SalonYozishRuxsati
from apps.tenants.views_filial import filial_sharti, joriy_filial

from .changes import OzgartirishXatosi
from .models import Mijoz, Zakaz, telefon_normal
from .rental import BerishXatosi, ErtaBerishXatosi, libos_berish, libos_qaytarish, qarzni_tolash, tozalash_tugadi
from .services import zakaz_yaratish


def zakaz_json(z):
    return {
        'id': z.id, 'raqam': z.raqam, 'holat': z.holat, 'mijoz': z.mijoz.telefon,
        'olib_ketish': z.olib_ketish, 'qaytarish': z.qaytarish,
        'asosiy_narx': z.asosiy_narx, 'ustama': z.ustama, 'ustama_foiz': z.ustama_foiz,
        'chegirma': z.chegirma, 'jami': z.jami, 'salonchi_xizmati': z.salonchi_xizmati,
        'promokod': z.promokod.kod if z.promokod_id else None, 'promokod_chegirma': z.promokod_chegirma, 'hujjat_tili': z.hujjat_tili,
        'liboslar': [p.libos_id for p in z.pozitsiyalar.all()],
        'aksessuarlar': [a.dona.yorliq for a in z.aksessuarlar.all()],
        # C-07/C-17: narxni o'zgartiradigan amaldan keyin — yangi jami, qoldiq va shu amalda mijozga qaytarilgan pul
        'yangi_jami': z.jami, 'tolangan': (tolangan := tolangan_summa(z)), 'qoldiq': max(z.jami - tolangan, 0),
        'qaytariladi': getattr(z, 'qaytarildi_summa', 0),
    }


class MijozQidirishView(APIView):
    """FT-2.9: telefon bo'yicha mijoz, tarixi va qora ro'yxat belgisi. Faqat o'z salon mijozi.

    A-39: topilmasa 200 `{"topildi": false}` (yangi mijoz — oddiy holat, xato emas; konsolda 404 chiqmasin);
    topilsa mijoz obyekti + `"topildi": true`.
    """

    def get(self, request):
        telefon = request.query_params.get('telefon', '').strip()
        # Eski yozuvlar normallashtirilmagan bo'lishi mumkin — ikkala ko'rinishda ham qidiriladi
        mijoz = (Mijoz.objects.filter(salon=request.salon, telefon__in={telefon_normal(telefon), telefon} - {''})
                 .order_by('id').first())
        if not mijoz:
            return Response({'topildi': False})
        tarix = (mijoz.zakazlar.filter(filial_sharti(request)).prefetch_related('pozitsiyalar__libos')
                 .exclude(holat=Zakaz.Holat.BEKOR)[:10])
        return Response({
            'topildi': True,
            'id': mijoz.id, 'fio': mijoz.fio, 'telefon': mijoz.telefon, 'toy_sanasi': mijoz.toy_sanasi,
            'olchamlar': {o: getattr(mijoz, o) for o in ('kokrak', 'bel', 'son', 'boy', 'oyoq_olchami')},
            'kiyim_olchami': mijoz.kiyim_olchami,
            'qora_royxat': mijoz.qora_royxat, 'qora_royxat_sabab': mijoz.qora_royxat_sabab,
            'tarix': [{'raqam': z.raqam, 'olib_ketish': z.olib_ketish,
                       'liboslar': [p.libos.nomi for p in z.pozitsiyalar.all()]} for z in tarix],
        })


class ZakazYaratishSerializer(serializers.Serializer):
    telefon = serializers.CharField(max_length=20)
    fio = serializers.CharField(required=False, allow_blank=True, default='')
    dan = serializers.DateField()
    gacha = serializers.DateField()
    liboslar = serializers.ListField(child=serializers.IntegerField(), allow_empty=False)
    # takrorlangan id = shuncha dona: [5, 5, 7] — 2 ta fata va 1 ta toj
    aksessuarlar = serializers.ListField(child=serializers.IntegerField(), required=False, default=list)
    salonchi = serializers.IntegerField(required=False, allow_null=True)
    manba = serializers.ChoiceField(choices=Mijoz.Manba.choices, required=False,
                                    error_messages={'invalid_choice': "«{input}» — noma'lum manba. Ro'yxatdan tanlang."})
    toy_sanasi = serializers.DateField(required=False, allow_null=True)
    hujjat_tili = serializers.ChoiceField(choices=['uz', 'ru'], required=False, default='uz')
    garov_summa = serializers.IntegerField(min_value=0, max_value=1_000_000_000, required=False, allow_null=True)  # ixtiyoriy
    # Salonchi xizmatlari (346): [{tur, salonchi?, narx?}] — zakaz bilan birga, bitta amalda
    xizmatlar = serializers.ListField(child=serializers.DictField(), required=False, default=list, max_length=10)


class ZakazlarView(APIView):
    permission_classes = [SalonYozishRuxsati]

    def post(self, request):
        ser = ZakazYaratishSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        if d['gacha'] < d['dan']:
            return Response({'detail': "Qaytarish sanasi olib ketishdan oldin bo'lishi mumkin emas."}, status=400)
        salonchi = None
        if d.get('salonchi'):
            from .models import Salonchi
            salonchi = Salonchi.objects.filter(salon=request.salon, id=d['salonchi'], faol=True).first()
            if not salonchi:
                return Response({'salonchi': ['Topilmadi.']}, status=400)
        # sotuvchi boshqa filial libosini zakazga qo'sha olmaydi (filiallar aralashmasin; rahbar — istalganini)
        if (shart := filial_sharti(request)) and Libos.objects.filter(salon=request.salon, id__in=d['liboslar']).exclude(shart).exists():
            return Response({'detail': "Bu libos boshqa filialda. Uni faqat rahbar shu filialga ko'chira oladi."}, status=409)
        try:
            with transaction.atomic():  # zakaz va xizmatlar birga: xizmat xato bersa zakaz ham ochilmaydi
                zakaz = zakaz_yaratish(salon=request.salon, xodim=request.user, telefon=d['telefon'],
                                       salonchi=salonchi, manba=d.get('manba'), filial=joriy_filial(request),
                                       fio=d['fio'], olib_ketish=d['dan'], qaytarish=d['gacha'],
                                       libos_idlari=d['liboslar'], aksessuar_idlari=d['aksessuarlar'],
                                       toy_sanasi=d.get('toy_sanasi'), hujjat_tili=d['hujjat_tili'],
                                       garov_summa=d.get('garov_summa') or 0)
                from .xizmatlar import zakazga_xizmat_qoshish
                for x in d['xizmatlar']:
                    zakaz = zakazga_xizmat_qoshish(
                        salon=request.salon, xodim=request.user, zakaz=zakaz, turi_id=x.get('tur'),
                        salonchi_id=x.get('salonchi') or (salonchi.id if salonchi else None), narx=x.get('narx'),
                        izoh=x.get('izoh', ''))
        except OzgartirishXatosi as e:
            return Response({'detail': str(e)}, status=409)
        except BandlikXatosi as e:
            return Response({'detail': str(e)}, status=409)
        except IntegrityError:
            return Response({'detail': 'Zakaz raqami to\'qnashdi, qayta urinib ko\'ring.'}, status=409)
        # Avans kiritilmasa bron qachon bo'shashi — sotuvchi mijozga aniq vaqtni aytadi (salon sozlamasiga qarab)
        muddati = Bron.objects.filter(zakaz=zakaz).aggregate(m=Min('muddati'))['m']
        return Response({**zakaz_json(zakaz), 'bron_muddati': muddati}, status=201)


def _zakaz(request, pk):
    zakaz = Zakaz.objects.filter(salon=request.salon, id=pk).filter(filial_sharti(request)).first()
    if not zakaz:
        raise NotFound('Zakaz topilmadi.')
    return zakaz


def _bajar(fn, **kw):
    try:
        return fn(**kw), None
    except (BerishXatosi, KassaXatosi) as e:
        return None, Response(xato_tanasi(e), status=409)


# Qaytarim, jarima va qarz to'lovi qanday olinadi/beriladi (C-20) — Kassadagi usullar bilan bir xil
USULLAR = (Tolov.Usul.NAQD, Tolov.Usul.KARTA, Tolov.Usul.OTKAZMA)


class ZalogSerializer(serializers.Serializer):
    turi = serializers.ChoiceField(choices=['pul', 'hujjat', 'tillo'])
    summa = serializers.IntegerField(min_value=0, required=False, default=0)
    tavsif = serializers.CharField(required=False, allow_blank=True, default='')
    hujjat_turi = serializers.CharField(required=False, allow_blank=True, default='')
    hujjat_raqami = serializers.CharField(required=False, allow_blank=True, default='')
    ogirlik_gr = serializers.DecimalField(max_digits=7, decimal_places=2, required=False)


class BerishSerializer(serializers.Serializer):
    zaloglar = ZalogSerializer(many=True)
    erta = serializers.BooleanField(required=False, default=False)  # olib ketish sanasidan oldin berishni tasdiqlash


class BerishView(APIView):
    """Libosni berish: qoldiq to'liq to'langan, garov olingan bo'lishi shart (ekran 9)."""
    faqat_korishda_ruxsat = True  # C-12: obuna tugaganda ham boshlangan zakaz yakunlanadi
    permission_classes = [SalonYozishRuxsati]

    def post(self, request, pk):
        ser = BerishSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            zakaz = libos_berish(salon=request.salon, xodim=request.user, zakaz=_zakaz(request, pk),
                                 zaloglar=ser.validated_data['zaloglar'], erta=ser.validated_data['erta'])
        except ErtaBerishXatosi as e:
            return Response({'detail': str(e), 'kod': 'erta_berish'}, status=409)
        except (BerishXatosi, KassaXatosi) as e:
            return Response(xato_tanasi(e), status=409)
        return Response(zakaz_json(zakaz))


class QaytarishSerializer(serializers.Serializer):
    tekshiruv = serializers.ChoiceField(choices=['butun', 'dog', 'yirtiq', 'aksessuar_yoq'], default='butun')
    jarima = serializers.IntegerField(min_value=0, default=0)
    jarima_tolandi = serializers.IntegerField(min_value=0, default=0)
    tortilgan_gr = serializers.DecimalField(max_digits=7, decimal_places=2, required=False)
    baho = serializers.IntegerField(required=False)
    izoh = serializers.CharField(required=False, allow_blank=True, default='', max_length=300)
    usul = serializers.ChoiceField(choices=USULLAR, default=Tolov.Usul.NAQD)  # C-20: hozir to'langan jarima usuli
    yoqolgan_donalar = serializers.ListField(child=serializers.IntegerField(), required=False, default=list)  # C-10


class QaytarishView(APIView):
    faqat_korishda_ruxsat = True  # C-12: obuna tugaganda ham boshlangan zakaz yakunlanadi
    permission_classes = [SalonYozishRuxsati]

    def post(self, request, pk):
        ser = QaytarishSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        zakaz, err = _bajar(libos_qaytarish, salon=request.salon, xodim=request.user,
                            zakaz=_zakaz(request, pk), **ser.validated_data)
        if err:
            return err
        akt = zakaz.qaytarish_akti
        # A-16: kassir mijozga qo'lda beradigan pul — pul garov minus undan ushlab qolingan jarima
        pul_zalog = sum(g.summa for g in zakaz.zaloglar.filter(turi='pul', qaytarilgan__isnull=False))
        return Response({**zakaz_json(zakaz), 'jarima': akt.jarima, 'ushlab_qolingan': akt.ushlab_qolingan,
                         'qarz': akt.qarz, 'kechikish_kunlari': akt.kechikish_kunlari,
                         'pul_zalog': pul_zalog, 'mijozga_qaytariladi': max(0, pul_zalog - akt.ushlab_qolingan)})


class QarzTolashView(APIView):
    faqat_korishda_ruxsat = True  # C-12: obuna tugaganda ham boshlangan zakaz yakunlanadi
    permission_classes = [SalonYozishRuxsati]

    def post(self, request, pk):
        summa = serializers.IntegerField(min_value=1).run_validation(request.data.get('summa'))
        usul = serializers.ChoiceField(choices=USULLAR).run_validation(request.data.get('usul') or Tolov.Usul.NAQD)  # C-20
        zakaz, err = _bajar(qarzni_tolash, salon=request.salon, xodim=request.user,
                            zakaz=_zakaz(request, pk), summa=summa, usul=usul)
        return err or Response(zakaz_json(zakaz))


class TozalandiView(APIView):
    faqat_korishda_ruxsat = True  # C-12: obuna tugaganda ham boshlangan zakaz yakunlanadi
    permission_classes = [SalonYozishRuxsati]

    def post(self, request, pk):
        libos = Libos.objects.filter(salon=request.salon, id=pk).first()
        if not libos:
            raise NotFound('Libos topilmadi.')
        _, err = _bajar(tozalash_tugadi, salon=request.salon, libos=libos)
        return err or Response({'holat': 'bosh'})
