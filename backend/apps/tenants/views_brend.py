"""O'z brendi (premium): kirish ekrani, ilova va sozlamadagi «Dastur ko'rinishi» bo'limi; dastur manifesti (apps/tenants/brend.py)."""
import json

from django.http import HttpResponse
from rest_framework import serializers
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.catalog.services import KatalogXatosi

from . import brend
from .models import Salon, jurnalga_yoz
from .permissions import IsRahbar, IsStaff, SalonYozishRuxsati
from .views import OchiqView, _device

PREMIUM_KERAK = {'detail': "O'z logosi va ikonkasi — Premium tarifda.", 'kod': 'premium_kerak'}


class QurilmaBrendView(OchiqView):
    """Kirish ekrani («Kim kirmoqda?»): salon logosi va o'rnatiladigan dastur manifesti. Faqat ishonchli qurilmadan."""
    def get(self, request):
        salon, _ = _device(request)
        return Response(brend.brend_json(salon, request))


def _manifest_javob(salon):
    javob = HttpResponse(json.dumps(brend.manifest(salon), ensure_ascii=False), content_type='application/manifest+json')
    javob['Cache-Control'] = 'no-cache'
    return javob


class ManifestView(OchiqView):
    """Ochiq: brauzer manifestni tokensiz so'raydi. Kalit noma'lum bo'lsa — Libosa standarti (dastur baribir o'rnatiladi)."""
    def get(self, request, kalit=None):
        salon = Salon.objects.select_related('tarif').filter(ilova_kalit=kalit).first() if kalit else None
        return _manifest_javob(salon)


class DasturKorinishiView(APIView):
    """GET — har bir xodim (ilova logosi va nomi uchun); PATCH — rahbar, faqat premium tarifda."""
    def get_permissions(self):
        return [IsStaff()] if self.request.method == 'GET' else [IsRahbar(), SalonYozishRuxsati()]

    def get(self, request):
        return Response(brend.sozlama_json(request.salon, request))

    def patch(self, request):
        salon = request.salon
        if not brend.brend_faol(salon):
            return Response(PREMIUM_KERAK, status=403)

        class S(serializers.Serializer):
            ilova_nomi = serializers.CharField(max_length=24, required=False, allow_blank=True, trim_whitespace=True)
            ikonka_fon = serializers.ChoiceField(choices=Salon.IKONKA_FONLARI, required=False)
            brend_rang = serializers.RegexField(brend.RANG_RX, required=False, allow_blank=True,
                                                error_messages={'invalid': "Rang #RRGGBB ko'rinishida bo'lsin."})
            brend_shrift = serializers.ChoiceField(choices=[''] + list(brend.SHRIFTLAR), required=False)

        ser = S(data=request.data)
        ser.is_valid(raise_exception=True)
        ikonka = uslub = False
        for nom, qiymat in ser.validated_data.items():
            if nom == 'brend_rang':
                qiymat = qiymat.upper()
            if getattr(salon, nom) != qiymat:
                jurnalga_yoz(salon, request.user, 'salon_rekvizit_ozgardi', nom, getattr(salon, nom), qiymat)
                setattr(salon, nom, qiymat)
                if nom in ('brend_rang', 'brend_shrift'):
                    uslub = True
                else:
                    ikonka = True
        # rang va shrift ikonkaga tegmaydi — o'rnatilgan dasturga «yangilanish bor» taklifi chiqmasin
        if ikonka:
            brend.ikonkalarni_yasa(salon)
        if uslub:
            salon.save(update_fields=['brend_rang', 'brend_shrift'])
        return Response(brend.sozlama_json(salon, request))


class LogoView(APIView):
    """POST (multipart `rasm`) — salon logosini yuklash/almashtirish; DELETE — olib tashlash. Rahbar, premium tarifda."""
    parser_classes = [MultiPartParser, FormParser]
    permission_classes = [IsRahbar, SalonYozishRuxsati]

    def post(self, request):
        salon = request.salon
        if not brend.brend_faol(salon):
            return Response(PREMIUM_KERAK, status=403)
        fayl = request.FILES.get('rasm')
        if not fayl:
            return Response({'detail': 'Rasm tanlanmagan.'}, status=400)
        try:
            brend.logo_yuklash(salon=salon, fayl=fayl)
        except KatalogXatosi as e:
            return Response({'detail': str(e)}, status=400)
        jurnalga_yoz(salon, request.user, 'salon_rekvizit_ozgardi', 'logo', '', 'yangi')
        return Response(brend.sozlama_json(salon, request))

    def delete(self, request):
        salon = request.salon
        if salon.logo:
            brend.logo_ochirish(salon=salon)
            jurnalga_yoz(salon, request.user, 'salon_rekvizit_ozgardi', 'logo', 'bor', '')
        return Response(brend.sozlama_json(salon, request))


class BrendRasmView(APIView):
    """Premium: `standart-rasm` (rasmi yo'q libos va aksessuar) yoki `fon` (kirish ekrani). POST (multipart `rasm`) —
    yuklash/almashtirish; DELETE — olib tashlash (Libosa standartiga qaytadi). Rahbar."""
    parser_classes = [MultiPartParser, FormParser]
    permission_classes = [IsRahbar, SalonYozishRuxsati]

    def post(self, request, turi):
        salon = request.salon
        if not brend.brend_faol(salon):
            return Response(PREMIUM_KERAK, status=403)
        fayl = request.FILES.get('rasm')
        if not fayl:
            return Response({'detail': 'Rasm tanlanmagan.'}, status=400)
        try:
            brend.rasm_yuklash(salon=salon, turi=turi, fayl=fayl)
        except KatalogXatosi as e:
            return Response({'detail': str(e)}, status=400)
        jurnalga_yoz(salon, request.user, 'salon_rekvizit_ozgardi', brend.RASMLAR[turi][0], '', 'yangi')
        return Response(brend.sozlama_json(salon, request))

    def delete(self, request, turi):
        salon = request.salon
        maydon = brend.RASMLAR[turi][0]
        if getattr(salon, maydon):
            brend.rasm_ochirish(salon=salon, turi=turi)
            jurnalga_yoz(salon, request.user, 'salon_rekvizit_ozgardi', maydon, 'bor', '')
        return Response(brend.sozlama_json(salon, request))
