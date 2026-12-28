from rest_framework import serializers
from rest_framework.exceptions import NotFound
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.bookings.services import BandlikXatosi
from apps.cash.services import KassaXatosi
from apps.catalog.models import Aksessuar, Libos
from apps.tenants.permissions import IsStaff, SalonYozishRuxsati
from apps.tenants.views_filial import filial_sharti

from .changes import (OzgartirishXatosi, bekor_hisobi, libosni_almashtirish, sanani_kochirish, zakazdan_aksessuarni_olish,
                      zakazga_aksessuar_qoshish, zakazni_bekor_qilish)
from .models import Zakaz
from .tarix_matni import tarix_matni
from .views import USULLAR, uzun_ijara_rad, zakaz_json


def _zakaz(request, pk):
    zakaz = Zakaz.objects.filter(salon=request.salon, id=pk).filter(filial_sharti(request)).first()
    if not zakaz:
        raise NotFound('Zakaz topilmadi.')
    return zakaz


def _bajar(fn, **kw):
    try:
        return fn(**kw), None
    except (OzgartirishXatosi, BandlikXatosi, KassaXatosi) as e:
        return None, Response({'detail': str(e)}, status=409)


class KochirishSerializer(serializers.Serializer):
    dan = serializers.DateField()
    gacha = serializers.DateField()
    sabab = serializers.CharField(required=False, allow_blank=True, default='', max_length=300)  # (734) tarix sababi — 300
    uzun_ijara_tasdiq = serializers.BooleanField(required=False, default=False)  # 30 kundan uzun ijara (2026-12-24)


class SanaKochirishView(APIView):
    permission_classes = [SalonYozishRuxsati]

    def post(self, request, pk):
        ser = KochirishSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        if (rad := uzun_ijara_rad(d['dan'], d['gacha'], d['uzun_ijara_tasdiq'])):
            return rad
        zakaz, err = _bajar(sanani_kochirish, salon=request.salon, xodim=request.user,
                            zakaz=_zakaz(request, pk), olib_ketish=d['dan'], qaytarish=d['gacha'],
                            sabab=d['sabab'])
        return err or Response(zakaz_json(zakaz))


class AlmashtirishSerializer(serializers.Serializer):
    eski = serializers.IntegerField()
    yangi = serializers.IntegerField()
    sabab = serializers.CharField(required=False, allow_blank=True, default='', max_length=300)  # (734) tarix sababi — 300
    usul = serializers.ChoiceField(choices=USULLAR, required=False)  # C-07: arzonroq libos — farq qanday qaytariladi


class LibosAlmashtirishView(APIView):
    permission_classes = [SalonYozishRuxsati]

    def post(self, request, pk):
        ser = AlmashtirishSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        eski = Libos.objects.filter(salon=request.salon, id=d['eski']).first()
        yangi = Libos.objects.filter(filial_sharti(request), salon=request.salon, id=d['yangi']).first()
        if not eski or not yangi:
            raise NotFound('Libos topilmadi.')
        z = _zakaz(request, pk)
        if z.filial_id and yangi.filial_id not in (None, z.filial_id):  # rahbar ham: zakaz va libos bitta filialda
            return Response({'detail': "Bu libos boshqa filialda. Avval uni zakaz filialiga ko'chiring."}, status=409)
        from django.db import transaction
        from apps.tenants.views_filial import qattiq_filial
        # ko'chirish va almashtirish birga: almashtirish rad etilsa (libos band va h.k.) libos filialsiz qoladi
        with transaction.atomic():
            if z.filial_id and yangi.filial_id is None and qattiq_filial(request):  # filialsiz libos zakaz filialiga o'tadi
                yangi.filial_id = z.filial_id
                yangi.save(update_fields=['filial'])
            zakaz, err = _bajar(libosni_almashtirish, salon=request.salon, xodim=request.user,
                                zakaz=z, eski_libos=eski, yangi_libos=yangi,
                                sabab=d['sabab'], usul=d.get('usul'))
            if err:
                transaction.set_rollback(True)
        return err or Response(zakaz_json(zakaz))


class BekorSerializer(serializers.Serializer):
    sabab = serializers.CharField(allow_blank=False, max_length=300)
    qaytariladigan_foiz = serializers.IntegerField(required=False, min_value=0, max_value=100)
    usul = serializers.ChoiceField(choices=USULLAR, required=False)  # C-20: qaytarim naqd, terminal yoki o'tkazma bilan


class BekorQilishView(APIView):
    permission_classes = [SalonYozishRuxsati]

    def get(self, request, pk):
        """Oldindan hisob (C-04/C-21): tasdiq oynasida «mijozga X qaytariladi · Y ushlab qolinadi».
        `?qaytariladigan_foiz=` — rahbar qoidadan tashqari foizni sinab ko'radi."""
        foiz = request.query_params.get('qaytariladigan_foiz')
        try:
            return Response(bekor_hisobi(_zakaz(request, pk), request.user, int(foiz) if foiz not in (None, '') else None))
        except ValueError:
            return Response({'detail': "Foiz butun son bo'lishi kerak."}, status=400)
        except OzgartirishXatosi as e:
            return Response({'detail': str(e)}, status=409)

    def post(self, request, pk):
        ser = BekorSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        zakaz, err = _bajar(zakazni_bekor_qilish, salon=request.salon, xodim=request.user,
                            zakaz=_zakaz(request, pk), sabab=d['sabab'],
                            qaytariladigan_foiz_override=d.get('qaytariladigan_foiz'),
                            **({'usul': d['usul']} if d.get('usul') else {}))
        if err:
            return err
        return Response({**zakaz_json(zakaz), 'qaytarilgan_avans': zakaz.qaytarilgan_avans,
                         'ushlab_qolingan_avans': zakaz.ushlab_qolingan_avans})


class ZakazTarixiView(APIView):
    permission_classes = [IsStaff]

    def get(self, request, pk):
        from apps.notify import til as bot_tili
        from apps.tenants.tarjima import _erkin as erkin, javob_tili
        zakaz = _zakaz(request, pk)
        tili = javob_tili(request)

        def sabab(t):
            # (733) tizim yozgan sabab («qabul qilgan: Malika», «Avans kiritilmadi: …») o'giriladi, xodim yozgani — yo'q
            # (erkin joy qoidasi, Telegram xabaridagi «Sabab: …» qatori bilan bir xil). Chegirma so'rovida — «Tanlov nomi: izoh»
            if t.harakat == 'chegirma_soraldi':
                nom, ajr, izoh = t.sabab.partition(': ')
                return erkin(nom) + ajr + izoh
            return erkin(t.sabab)

        def qator(t):
            nomi, matn = tarix_matni(t.harakat, t.eski, t.yangi)
            # (730) matn — bo'laklardan («A; B», «eski → yangi»): rahbarning Telegram xabaridagi kabi bot tarjimachisi
            # bilan o'giriladi; umumiy server tarjimasi bo'laklamaydi va «200 000 so'm → …» o'zbekcha qolardi
            return {'harakat': t.harakat, 'eski': t.eski, 'yangi': t.yangi, 'sabab': sabab(t) if tili != 'uz' else t.sabab,
                    'xodim': t.xodim.ism if t.xodim else None, 'vaqt': t.vaqt,
                    # A-18: ekran uchun odam tilidagi nom va matn (xom eski/yangi — orqaga moslik uchun qoladi)
                    'nomi': nomi, 'matn': bot_tili.matn(matn, tili) if tili != 'uz' else matn}
        javob = Response([qator(t) for t in zakaz.tarix.select_related('xodim')])
        javob.til_tayyor = tili != 'uz'  # nomi — frontend o'giradi (serverNomi)
        return javob


class ZakazAksessuarView(APIView):
    """POST /api/zakazlar/<id>/aksessuar/ {aksessuar, soni} — saqlangan zakazga aksessuar qo'shish."""
    permission_classes = [SalonYozishRuxsati]

    def post(self, request, pk):
        class S(serializers.Serializer):
            aksessuar = serializers.IntegerField()
            soni = serializers.IntegerField(min_value=1, max_value=20, default=1)

        ser = S(data=request.data)
        ser.is_valid(raise_exception=True)
        a = (Aksessuar.objects.select_related('kategoriya')
             .filter(salon=request.salon, id=ser.validated_data['aksessuar']).first())
        if not a:
            raise NotFound('Aksessuar topilmadi.')
        zakaz, err = _bajar(zakazga_aksessuar_qoshish, salon=request.salon, xodim=request.user,
                            zakaz=_zakaz(request, pk), aksessuar=a, soni=ser.validated_data['soni'])
        return err or Response(zakaz_json(zakaz))


class ZakazAksessuarOchirishView(APIView):
    permission_classes = [SalonYozishRuxsati]

    def delete(self, request, pk, qator_id):
        usul = request.query_params.get('usul') or request.data.get('usul')  # C-07: ortiqcha to'lov qaytarimi usuli
        if usul and usul not in USULLAR:
            return Response({'usul': ["Noto'g'ri usul."]}, status=400)
        zakaz, err = _bajar(zakazdan_aksessuarni_olish, salon=request.salon, xodim=request.user,
                            zakaz=_zakaz(request, pk), qator_id=qator_id, usul=usul)
        return err or Response(zakaz_json(zakaz))
