"""Salonchi xizmatlari: katalog (xizmat turlari) va zakazdagi xizmat qatorlari (346)."""
from rest_framework import serializers
from rest_framework.exceptions import NotFound
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.tenants.permissions import IsStaff, SalonYozishRuxsati

from .models import XizmatTuri
from .views import USULLAR, zakaz_json
from .views_ozgartirish import _bajar, _zakaz
from .xizmatlar import xizmat_turi_saqlash, zakazdagi_xizmatni_ozgartirish, zakazdan_xizmatni_olish, zakazga_xizmat_qoshish


def tur_json(t, rahbar=True):
    # FT-3.5: tannarx (salonchiga hisoblangan haq) faqat rahbarga — libos tannarxi kabi
    return {'id': t.id, 'nomi': t.nomi, 'narx': t.narx, **({'tannarx': t.tannarx} if rahbar else {}), 'faol': t.faol}


class XizmatTurlariView(APIView):
    """GET — hamma xodim (zakazda tanlash uchun); POST — yangi tur (faqat rahbar)."""

    def get_permissions(self):
        return [SalonYozishRuxsati()] if self.request.method == 'POST' else [IsStaff()]

    def get(self, request):
        qs = XizmatTuri.objects.filter(salon=request.salon)
        if request.query_params.get('hammasi') != '1':
            qs = qs.filter(faol=True)
        from apps.tenants.models import Xodim
        return Response([tur_json(t, request.user.rol == Xodim.Rol.RAHBAR) for t in qs])

    def post(self, request):
        class S(serializers.Serializer):
            nomi = serializers.CharField(max_length=100)
            narx = serializers.IntegerField(min_value=0, max_value=100_000_000)
            tannarx = serializers.IntegerField(min_value=0, max_value=100_000_000, required=False, default=0)

        s = S(data=request.data)
        s.is_valid(raise_exception=True)
        t, err = _bajar(xizmat_turi_saqlash, salon=request.salon, xodim=request.user, **s.validated_data)
        return err or Response(tur_json(t), status=201)


class XizmatTuriView(APIView):
    permission_classes = [SalonYozishRuxsati]

    def patch(self, request, pk):
        class S(serializers.Serializer):
            nomi = serializers.CharField(max_length=100, required=False)
            narx = serializers.IntegerField(min_value=0, max_value=100_000_000, required=False)
            tannarx = serializers.IntegerField(min_value=0, max_value=100_000_000, required=False)
            faol = serializers.BooleanField(required=False)

        s = S(data=request.data, partial=True)
        s.is_valid(raise_exception=True)
        if not XizmatTuri.objects.filter(salon=request.salon, id=pk).exists():
            raise NotFound('Xizmat turi topilmadi.')
        t, err = _bajar(xizmat_turi_saqlash, salon=request.salon, xodim=request.user, id=pk, **s.validated_data)
        return err or Response(tur_json(t))


class ZakazXizmatlarView(APIView):
    """POST /api/zakazlar/<id>/xizmatlar/ {tur, salonchi?, narx?, izoh?} — zakazga xizmat qo'shish."""
    permission_classes = [SalonYozishRuxsati]

    def post(self, request, pk):
        class S(serializers.Serializer):
            tur = serializers.IntegerField()
            salonchi = serializers.IntegerField(required=False, allow_null=True)
            narx = serializers.IntegerField(min_value=0, max_value=100_000_000, required=False, allow_null=True)
            izoh = serializers.CharField(max_length=200, required=False, allow_blank=True, default='')

        s = S(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        zakaz, err = _bajar(zakazga_xizmat_qoshish, salon=request.salon, xodim=request.user, zakaz=_zakaz(request, pk),
                            turi_id=d['tur'], salonchi_id=d.get('salonchi'), narx=d.get('narx'), izoh=d['izoh'])
        return err or Response(zakaz_json(zakaz))


class ZakazXizmatView(APIView):
    permission_classes = [SalonYozishRuxsati]

    def patch(self, request, pk, qator_id):
        class S(serializers.Serializer):
            narx = serializers.IntegerField(min_value=0, max_value=100_000_000, required=False)
            salonchi = serializers.IntegerField(required=False, allow_null=True)
            izoh = serializers.CharField(max_length=200, required=False, allow_blank=True)
            usul = serializers.CharField(required=False, allow_blank=True)

        s = S(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        if d.get('usul') and d['usul'] not in USULLAR:
            return Response({'usul': ["Noto'g'ri usul."]}, status=400)
        zakaz, err = _bajar(zakazdagi_xizmatni_ozgartirish, salon=request.salon, xodim=request.user, zakaz=_zakaz(request, pk),
                            qator_id=qator_id, narx=d.get('narx'), izoh=d.get('izoh'), usul=d.get('usul') or None,
                            **({'salonchi_id': d['salonchi']} if 'salonchi' in d else {}))
        return err or Response(zakaz_json(zakaz))

    def delete(self, request, pk, qator_id):
        usul = request.query_params.get('usul') or request.data.get('usul')
        if usul and usul not in USULLAR:
            return Response({'usul': ["Noto'g'ri usul."]}, status=400)
        zakaz, err = _bajar(zakazdan_xizmatni_olish, salon=request.salon, xodim=request.user, zakaz=_zakaz(request, pk),
                            qator_id=qator_id, usul=usul)
        return err or Response(zakaz_json(zakaz))
