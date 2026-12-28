from decimal import Decimal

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
from apps.tenants.models import Filial, Xodim
from apps.tenants.views_filial import filial_sharti, joriy_filial

from .changes import OzgartirishXatosi
from .models import Mijoz, Zakaz, telefon_normal, telefon_sharti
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
        tel = {telefon_normal(telefon), telefon} - {''}
        # mijoz — filialniki: zakaz yoziladigan filial yozuvi (rahbar «Barcha filiallar»da — istalgani)
        from apps.tenants.views_filial import qattiq_filial
        from .mijoz_filiali import mijoz_filiali_id, qora_royxatdami
        f = joriy_filial(request)
        mfid = mijoz_filiali_id(request.salon, f)
        qs = Mijoz.objects.filter(telefon_sharti(telefon), salon=request.salon)  # eski yozuvning har qanday yozilishi ham
        if mfid is not None:
            qs = qs.filter(filial_id=mfid)
        elif request.user.rol != Xodim.Rol.RAHBAR and qattiq_filial(request):
            qs = qs.none()  # filialga biriktirilmagan sotuvchi: bir nechta filialda filialsiz (eski) yozuv — faqat rahbarniki
        elif request.user.rol != Xodim.Rol.RAHBAR or not Filial.objects.filter(salon=request.salon).exists():
            qs = qs.filter(filial__isnull=True)
        # zakaz yaratish kabi: normallashtirilgan yozuv bo'lsa — o'sha, aks holda eski yozuv
        mijoz = qs.filter(telefon=telefon_normal(telefon)).first() or qs.order_by('id').first()
        qora = next((q for t in tel if (q := qora_royxatdami(request.salon, t))), None)  # butun salon bo'yicha
        if not mijoz:
            if qora is not None:  # boshqa filialda qora ro'yxatga qo'shilgan — zakaz baribir ochilmaydi, oldindan aytiladi
                return Response({'topildi': False, 'qora_royxat': True, 'qora_royxat_sabab': qora.qora_royxat_sabab})
            return Response({'topildi': False})
        tarix = (mijoz.zakazlar.filter(filial_sharti(request)).prefetch_related('pozitsiyalar__libos')
                 .exclude(holat=Zakaz.Holat.BEKOR)[:10])
        return Response({
            'topildi': True,
            'id': mijoz.id, 'fio': mijoz.fio, 'telefon': mijoz.telefon, 'toy_sanasi': mijoz.toy_sanasi,
            'olchamlar': {o: getattr(mijoz, o) for o in ('kokrak', 'bel', 'son', 'boy', 'oyoq_olchami')},
            'kiyim_olchami': mijoz.kiyim_olchami,
            'qora_royxat': qora is not None,
            'qora_royxat_sabab': mijoz.qora_royxat_sabab if mijoz.qora_royxat else (qora.qora_royxat_sabab if qora else ''),
            'tarix': [{'raqam': z.raqam, 'olib_ketish': z.olib_ketish,
                       'liboslar': [p.libos.nomi for p in z.pozitsiyalar.all()]} for z in tarix],
        })


class XizmatQatorS(serializers.Serializer):
    # DictField ichidagi qiymatlar tekshirilmasdi: «tur»: «abc» ORM da ValueError → 500 edi. turlar tekshiriladi
    tur = serializers.IntegerField()
    salonchi = serializers.IntegerField(required=False, allow_null=True)
    # chegara — servisda (`_summa`): u «Xizmat narxi: 0 dan 100 000 000 gacha» deb aniq xabar beradi (409)
    narx = serializers.IntegerField(required=False, allow_null=True)
    izoh = serializers.CharField(required=False, allow_blank=True, default='')  # servis 200 belgiga qisqartiradi


class ZakazYaratishSerializer(serializers.Serializer):
    telefon = serializers.CharField(max_length=20)
    fio = serializers.CharField(required=False, allow_blank=True, default='', max_length=200)  # (734) bazadagi chegara
    dan = serializers.DateField()
    gacha = serializers.DateField()
    # Chegara — haqiqiy zakazdan ancha keng: cheksiz ro'yxat serverni og'ir yuklardi va Telegram xabarini 4096 dan oshirardi
    liboslar = serializers.ListField(child=serializers.IntegerField(), allow_empty=False, max_length=50)
    # takrorlangan id = shuncha dona: [5, 5, 7] — 2 ta fata va 1 ta toj
    aksessuarlar = serializers.ListField(child=serializers.IntegerField(), required=False, default=list, max_length=100)
    salonchi = serializers.IntegerField(required=False, allow_null=True)
    manba = serializers.ChoiceField(choices=Mijoz.Manba.choices, required=False,
                                    error_messages={'invalid_choice': "«{input}» — noma'lum manba. Ro'yxatdan tanlang."})
    toy_sanasi = serializers.DateField(required=False, allow_null=True)
    hujjat_tili = serializers.ChoiceField(choices=['uz', 'ru'], required=False, default='uz')
    garov_summa = serializers.IntegerField(min_value=0, max_value=1_000_000_000, required=False, allow_null=True)  # ixtiyoriy
    # Salonchi xizmatlari (346): [{tur, salonchi?, narx?}] — zakaz bilan birga, bitta amalda
    xizmatlar = serializers.ListField(child=XizmatQatorS(), required=False, default=list, max_length=10)
    uzun_ijara_tasdiq = serializers.BooleanField(required=False, default=False)  # 30 kundan uzun ijara (2026-12-24)


UZUN_IJARA_KUN = 30  # egasi (2026-12-24): bundan uzun ijara — sana xato terilgan bo'lishi mumkin, sotuvchidan tasdiq


def uzun_ijara_rad(dan, gacha, tasdiq):
    """Ijara 30 kundan uzun va sotuvchi hali tasdiqlamagan bo'lsa — 409 (`uzun_ijara`: kun soni), aks holda None."""
    kun = (gacha - dan).days + 1  # ilovadagi «Muddat» kabi ikki chetini qo'shib: 01.02–03.03 = 31 kun (511)
    if kun <= UZUN_IJARA_KUN or tasdiq:
        return None
    return Response({'detail': f"Ijara {kun} kun — {UZUN_IJARA_KUN} kundan uzun. Sanalar to'g'riligini tekshirib, tasdiqlang.",
                     'uzun_ijara': kun}, status=409)


class ZakazlarView(APIView):
    permission_classes = [SalonYozishRuxsati]

    def post(self, request):
        ser = ZakazYaratishSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        if d['gacha'] < d['dan']:
            return Response({'detail': "Qaytarish sanasi olib ketishdan oldin bo'lishi mumkin emas."}, status=400)
        if (rad := uzun_ijara_rad(d['dan'], d['gacha'], d['uzun_ijara_tasdiq'])):
            return rad
        salonchi = None
        if d.get('salonchi'):
            from .models import Salonchi
            salonchi = Salonchi.objects.filter(salon=request.salon, id=d['salonchi'], faol=True).first()
            if not salonchi:
                return Response({'salonchi': ['Topilmadi.']}, status=400)
        # sotuvchi boshqa filial libosini zakazga qo'sha olmaydi (filiallar aralashmasin; rahbar — istalganini)
        if (shart := filial_sharti(request)) and Libos.objects.filter(salon=request.salon, id__in=d['liboslar']).exclude(shart).exists():
            return Response({'detail': "Bu libos boshqa filialda. Uni faqat rahbar shu filialga ko'chira oladi."}, status=409)
        # Zakaz libos turgan filialga yoziladi: rahbar boshqa filial libosini tanlasa ham zakaz o'sha filialniki bo'ladi —
        # aks holda zakaz bir filialda, libos boshqasida qolib, ikkala filial sotuvchisi ham uni to'liq ko'rmasdi
        filiallar = set(Libos.objects.filter(salon=request.salon, id__in=d['liboslar'], filial__isnull=False)
                        .values_list('filial_id', flat=True))
        if len(filiallar) > 1:
            return Response({'detail': "Liboslar turli filiallarda: har filial uchun alohida zakaz yozing yoki "
                                       "libosni bitta filialga ko'chiring."}, status=409)
        filial = Filial.objects.filter(id=filiallar.pop()).first() if filiallar else joriy_filial(request)
        from apps.tenants.views_filial import qattiq_filial
        if qattiq_filial(request) and filial is None:  # bir nechta filialli salonda filialsiz zakaz sotuvchiga ko'rinmasdi
            return Response({'detail': "Libos hech qaysi filialga biriktirilmagan — zakaz qaysi filialda ekani noma'lum. "
                                       "Avval libosni filialga biriktiring (Sozlama → Filiallar)."}, status=409)
        try:
            with transaction.atomic():  # zakaz va xizmatlar birga: xizmat xato bersa zakaz ham ochilmaydi
                zakaz = zakaz_yaratish(salon=request.salon, xodim=request.user, telefon=d['telefon'],
                                       salonchi=salonchi, manba=d.get('manba'), filial=filial,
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
                if qattiq_filial(request):  # filialsiz libos zakaz bilan birga uning filialiga o'tadi (keyin hech kimdan
                    # yashirinmaydi) — zakaz bilan bitta tranzaksiyada: alohida yozilsa zakaz bor-u, libos filialsiz qolishi mumkin edi
                    Libos.objects.filter(salon=request.salon, id__in=d['liboslar'], filial__isnull=True).update(filial=filial)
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
    # (734) bazadagi chegaralar: uzun qiymat maydon xatosi bilan rad etilsin
    tavsif = serializers.CharField(required=False, allow_blank=True, default='', max_length=300)
    hujjat_turi = serializers.CharField(required=False, allow_blank=True, default='', max_length=50)
    hujjat_raqami = serializers.CharField(required=False, allow_blank=True, default='', max_length=50)
    ogirlik_gr = serializers.DecimalField(max_digits=7, decimal_places=2, required=False, min_value=Decimal('0.01'))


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
    tortilgan_gr = serializers.DecimalField(max_digits=7, decimal_places=2, required=False, min_value=Decimal('0'))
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
        libos = Libos.objects.filter(filial_sharti(request), salon=request.salon, id=pk).first()  # o'z filiali
        if not libos:
            raise NotFound('Libos topilmadi.')
        _, err = _bajar(tozalash_tugadi, salon=request.salon, libos=libos)
        return err or Response({'holat': 'bosh'})
