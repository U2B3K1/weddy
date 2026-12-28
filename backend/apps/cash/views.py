from rest_framework import serializers
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.orders.models import Zakaz
from apps.tenants.models import Xodim, sozlama
from apps.tenants.permissions import IsRahbar, IsStaff, SalonYozishRuxsati
from apps.tenants.views_filial import filial_sharti

from . import services, tekshiruv
from .models import KassaTopshirish, Tolov
from .services import KassaXatosi, xato_tanasi


def xato(e):
    return Response(xato_tanasi(e), status=409)


def _xodim(request, pk, nom):
    """So'rovdagi xodim (pul topshiriladigan kishi): shu salonning faol xodimi bo'lishi shart."""
    if pk is None:
        return None
    x = Xodim.objects.filter(salon=request.salon, id=pk, faol=True).first()
    if not x:
        raise ValidationError({nom: ['Xodim topilmadi.']})
    return x


def _filial(request):
    """Shu qurilma kassasi (egasi, 2026-12-22: «kassa doim alohida» — har filialning o'z kassasi va smenasi). Faol filial
    yo'q salon — umumiy kassa (None). Filialli salonda — xodim/qurilma filiali; bitta faol filialda tanlanmagan bo'lsa ham
    o'sha. Bir nechta filialda filial tanlanmagan (rahbar «Barcha filiallar»da) — None: faqat eski umumiy kassa (smenasi
    ochiq qolgan bo'lsa yopiladi), yangi smena ochilmaydi (`_yozish_kassasi`)."""
    if not hasattr(request, '_kassa_filiali'):
        from apps.tenants.views_filial import joriy_filial
        request._kassa_filiali = joriy_filial(request) or services.yagona_faol_filial(request.salon)
    return request._kassa_filiali


def _yozish_kassasi(request):
    """Smena ochiladigan/qo'shiladigan kassa: filialli salonda filial tanlanmagan bo'lsa — 409."""
    f = _filial(request)
    if f is None and services.filialli_kassa(request.salon):
        raise KassaXatosi("Qaysi filial kassasi? Yuqori panelda filialni tanlang — «Barcha filiallar»da smena ochilmaydi.",
                          kod='filial_tanlanmagan')
    return f


class SmenaHolatiView(APIView):
    """Joriy smena, hisobot va kimlar ishlayotgani."""
    permission_classes = [IsStaff]

    def get(self, request):
        filial = _filial(request)
        smena = services.xodim_smenasi(request.salon, request.user) or services.ochiq_smena(request.salon, filial)
        men = request.user
        # hamkasblar ochiq smena kassasi bo'yicha: rahbar «Barcha filiallar»da boshqa filial smenasini ko'rib turganda ham
        # ro'yxatda faqat o'sha filial xodimlari (avval cheklov yuqori paneldagi tanlovga qarar, «Barcha»da ishlamasdi)
        kassa_filiali = smena.filial_id if smena else (filial.id if filial else None)
        umumiy = {
            'kassa_rejimi': sozlama(request.salon).kassa_rejimi,
            'pul_oladi': services.pul_oladimi(request.salon, men),
            # menga topshirilgan, hali qabul qilinmagan pul (rahbarga — yopilgan smenadan ham)
            'kutayotgan': [services.topshiriq_json(t) for t in KassaTopshirish.objects.filter(
                salon=request.salon, kimga=men, holat=KassaTopshirish.Holat.KUTILMOQDA).select_related('kimdan', 'kimga')],
            'rahbarlar': [{'id': x.id, 'ism': x.ism} for x in Xodim.objects.filter(
                salon=request.salon, rol=Xodim.Rol.RAHBAR, faol=True).exclude(id=men.id).order_by('ism')],
            # rahbar kassada o'zi ishlasa — naqdni o'zi oladi (inkassatsiya, smena yopish), tasdiq kerak emas
            'ozim': {'id': men.id, 'ism': men.ism} if men.rol == Xodim.Rol.RAHBAR else None,
            # inkassatsiya: pul berish mumkin bo'lgan hamkasblar (smenada bo'lmasa — berilganda qo'shiladi)
            'hamkasblar': [{'id': x.id, 'ism': x.ism} for x in Xodim.objects.filter(salon=request.salon, faol=True)
                           .exclude(rol=Xodim.Rol.RAHBAR).exclude(id=men.id).select_related('filial').order_by('ism')
                           if services.pul_oladimi(request.salon, x)
                           # filial kassasida — faqat shu filial xodimi (boshqasiga topshirish rad etiladi)
                           and not (kassa_filiali and x.ish_filiali and x.ish_filiali != kassa_filiali)],
            # rahbarga: hisobiga kelganini tasdiqlashi kerak bo'lgan o'tkazma, Click, Payme to'lovlari
            'otkazmalar': [otkazma_json(t) for t in Tolov.objects.filter(
                salon=request.salon, tasdiq=Tolov.Tasdiq.KUTILMOQDA).select_related('xodim', 'zakaz__mijoz').order_by('vaqt')]
            if men.rol == Xodim.Rol.RAHBAR else [],
        }
        if not smena:
            oldingi = services.oxirgi_yopilgan(request.salon, filial)
            return Response({'ochiq': False, 'filial': filial.nomi if filial else None,
                             # filialli salonda filial tanlanmagan — sahifa «filialni tanlang» deydi, ochish tugmasi yo'q
                             'filial_kerak': filial is None and services.filialli_kassa(request.salon),
                             'seyfda': oldingi.seyfda if oldingi else None,
                             # oldingi smena o'zi yopilgan, pul sanalmagan (335) — ochish oynasi shuni aytadi
                             'oldingi_avtomatik': bool(oldingi and oldingi.avtomatik), **umumiy})
        faol = list(smena.ishtirokchilar.filter(chiqqan=None).select_related('xodim'))
        men_ishtirokchi = any(i.xodim_id == men.id for i in faol)
        return Response({
            'ochiq': True, 'id': smena.id, 'filial': smena.filial.nomi if smena.filial_id else None,
            # filiallari bor salonda filialsiz (eski) smena — «Umumiy kassa» (rahbar uni yopadi, server xabari shu nomni aytadi)
            'umumiy_kassa': not smena.filial_id and services.filialli_kassa(request.salon),
            'ishtirokchilar': [i.xodim.ism for i in faol],
            'xodimlar': [{'id': i.xodim_id, 'ism': i.xodim.ism} for i in faol if i.xodim_id != men.id],  # pul topshirish uchun
            'men_ishtirokchi': men_ishtirokchi,
            'mening_hisobim': services.xodim_qoldigi(smena, men) if men_ishtirokchi else None,
            'yuborilgan': [services.topshiriq_json(t) for t in smena.topshiriqlar.filter(
                kimdan=men, holat=KassaTopshirish.Holat.KUTILMOQDA).select_related('kimdan', 'kimga')],
            'hisobot': services.kassa_hisobot(smena),
            'usullar': services.smena_usullari(smena),  # tushum to'lov usullari bo'yicha (panelda Terminal, O'tkazma)
            # sverka o'chirilgan bo'lsa 0 — yopish oynasida terminal maydoni chiqmaydi
            'terminal_tizimda': services.terminal_tizimda(smena) if sozlama(request.salon).terminal_sverkasi else 0,
            'zalog_tekshirilmagan': (tekshiruv.tekshirilmaganlar_soni(smena) if not filial_sharti(request) else
                                     sum(1 for z in _korinadigan_zaloglar(request, tekshiruv.zalog_royxati(smena)) if z['joyida'] is None)),
            # kassadagi naqdning mijozlarga tegishli qismi (pul garovlar): inkassatsiya va yopishda eslatiladi — hammasi olib
            # ketilsa, libos qaytgan kuni garovni qaytarishga naqd yetmay, hisob minusga tushadi
            'pul_garov': tekshiruv.pul_zaloglar(smena),
            # kanvas: «smena 09:02 dan», «Pul harakatlari», «Bugungi topshirish» (mening so'rovlarim, holati bilan)
            'ochilgan': smena.ochilgan, 'ochgan': smena.ochgan.ism,
            'harakatlar': services.smena_harakatlari(smena),
            'topshiriqlarim': [services.topshiriq_json(t) for t in smena.topshiriqlar.filter(
                kimdan=men, smena_yopishda=False).select_related('kimdan', 'kimga').order_by('-yaratilgan')[:5]],
            **umumiy,
        })


class SmenaOchishSerializer(serializers.Serializer):
    boshlangich_qoldiq = serializers.IntegerField(min_value=0)
    izoh = serializers.CharField(max_length=300, required=False, allow_blank=True, default='')  # C-11: seyf farqi sababi


class SmenaOchishView(APIView):
    faqat_korishda_ruxsat = True  # C-12: obuna tugaganda ham boshlangan ish yakunlanadi
    permission_classes = [SalonYozishRuxsati]

    def post(self, request):
        ser = SmenaOchishSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            filial = _yozish_kassasi(request)
            if filial is not None and (sabab := services.eski_umumiy_kassa(request.salon)):
                # tranzaksiyadan tashqarida: rad etilgan ochish rahbarga xabarni ham bekor qilmasin (kuniga bir marta)
                from django.utils import timezone
                from apps.notify.services import rahbarlarga
                rahbarlarga(request.salon, 'kassa_farqi',
                            f"🏦 {request.user.ism} «{filial.nomi}» kassasida smena ocha olmadi: eski umumiy kassa bo'shatilmagan. "
                            "Kassa → Pul olish → «Umumiy kassa» (smenasi ochiq bo'lsa — avval yoping).",
                            kalit=f'umumiy_kassa:{timezone.localdate()}', ozidan_tashqari=request.user)
                raise KassaXatosi(sabab, kod='umumiy_kassa')
            s = services.smena_ochish(salon=request.salon, xodim=request.user, filial=filial, **ser.validated_data)
        except KassaXatosi as e:
            return xato(e)
        return Response({'id': s.id}, status=201)


class SmenaQoshilishView(APIView):
    faqat_korishda_ruxsat = True  # C-12: obuna tugaganda ham boshlangan ish yakunlanadi
    permission_classes = [SalonYozishRuxsati]

    def post(self, request):
        try:
            s = services.smenaga_qoshilish(salon=request.salon, xodim=request.user, filial=_yozish_kassasi(request))
        except KassaXatosi as e:
            return xato(e)
        return Response({'id': s.id})


class SanashSerializer(serializers.Serializer):
    summa = serializers.IntegerField(min_value=0)
    izoh = serializers.CharField(required=False, allow_blank=True, default='', max_length=300)
    kimga = serializers.IntegerField(required=False)   # chiqish: kimga topshiriladi
    rahbar = serializers.IntegerField(required=False)  # yopish (seyf o'rniga) va inkassatsiya: qaysi rahbarga
    terminal = serializers.IntegerField(min_value=0, required=False)  # yopish: terminal sverkasidagi summa


class SmenaChiqishView(APIView):
    """POST {summa, kimga?} — qo'ldagi naqdni smenada qolayotgan xodimga yoki rahbarga topshirib chiqish."""
    faqat_korishda_ruxsat = True  # C-12: obuna tugaganda ham boshlangan ish yakunlanadi
    permission_classes = [SalonYozishRuxsati]

    def post(self, request):
        ser = SanashSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        kimga = _xodim(request, ser.validated_data.get('kimga'), 'kimga')
        try:
            ish = services.smena_chiqish(salon=request.salon, xodim=request.user, kimga=kimga,
                                         sanalgan_summa=ser.validated_data['summa'], filial=_filial(request))
        except KassaXatosi as e:
            return xato(e)
        return Response({'farq': ish.farq, 'kimga': ish.topshirish.kimga.ism,
                         'ozi': ish.topshirish.kimdan_id == ish.topshirish.kimga_id})  # rahbar pulini o'zi olib chiqdi


class SmenaYopishView(APIView):
    faqat_korishda_ruxsat = True  # C-12: obuna tugaganda ham boshlangan ish yakunlanadi
    permission_classes = [SalonYozishRuxsati]

    def post(self, request):
        ser = SanashSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            s = services.smena_yopish(salon=request.salon, xodim=request.user,
                                      fakt_qoldiq=ser.validated_data['summa'], izoh=ser.validated_data['izoh'],
                                      filial=_filial(request), rahbar=_xodim(request, ser.validated_data.get('rahbar'), 'rahbar'),
                                      terminal=ser.validated_data.get('terminal'))
        except KassaXatosi as e:
            return xato(e)
        return Response({'farq': s.farq})


def otkazma_json(t):
    return {'id': t.id, 'summa': t.summa, 'usul': t.usul, 'usul_nomi': t.get_usul_display(), 'tur_nomi': t.get_tur_display(),
            'xodim': t.xodim.ism, 'vaqt': t.vaqt, 'zakaz': t.zakaz.raqam if t.zakaz_id else None,
            'mijoz': (t.zakaz.mijoz.fio or t.zakaz.mijoz.telefon) if t.zakaz_id else None, 'chek': bool(t.chek)}


class OtkazmaTasdiqView(APIView):
    """POST {keldi: true|false} — rahbar o'tkazma (Click, Payme) hisobiga kelganini tasdiqlaydi."""
    faqat_korishda_ruxsat = True  # C-12: obuna tugaganda ham boshlangan ish yakunlanadi

    def get_permissions(self):
        from apps.tenants.permissions import IsRahbar
        return [IsRahbar(), SalonYozishRuxsati()]

    def post(self, request, pk):
        t = Tolov.objects.filter(salon=request.salon, id=pk).first()
        if not t:
            return Response({'detail': "To'lov topilmadi."}, status=404)
        keldi = serializers.BooleanField().run_validation(request.data.get('keldi'))
        try:
            t = services.otkazma_tasdiqlash(salon=request.salon, rahbar=request.user, tolov=t, keldi=keldi)
        except KassaXatosi as e:
            return xato(e)
        return Response({'id': t.id, 'tasdiq': t.tasdiq})


class TolovTuzatishView(APIView):
    """POST {usul?, summa?, sabab} — rahbar xato yozilgan avans/qoldiqni tuzatadi (smena ochiq paytda)."""
    faqat_korishda_ruxsat = True  # C-12: obuna tugaganda ham boshlangan ish yakunlanadi

    def get_permissions(self):
        from apps.tenants.permissions import IsRahbar
        return [IsRahbar(), SalonYozishRuxsati()]

    def post(self, request, pk):
        t = Tolov.objects.filter(salon=request.salon, id=pk).first()
        if not t:
            return Response({'detail': "To'lov topilmadi."}, status=404)
        d = request.data
        usul = serializers.CharField(required=False).run_validation(d['usul']) if d.get('usul') else None
        summa = serializers.IntegerField(min_value=1).run_validation(d['summa']) if d.get('summa') not in (None, '') else None
        sabab = serializers.CharField(max_length=200, allow_blank=True).run_validation(d.get('sabab', ''))
        try:
            t = services.tolov_tuzatish(salon=request.salon, rahbar=request.user, tolov=t, usul=usul, summa=summa, sabab=sabab)
        except KassaXatosi as e:
            return xato(e)
        return Response({'id': t.id, 'usul': t.usul, 'summa': t.summa, 'tasdiq': t.tasdiq})


class InkassatsiyaView(APIView):
    """POST {summa, rahbar | kimga, izoh?} — naqdning bir qismini topshirish: rahbarga (kassadan chiqadi) yoki
    smenadagi hamkasbga (`kimga`, pul kassada qoladi). Qabul qiluvchi Telegramda yoki ilovada tasdiqlaydi.
    Rahbar o'zi olsa (`rahbar` — o'zining id si) — tasdiq kerak emas."""
    faqat_korishda_ruxsat = True  # C-12: obuna tugaganda ham boshlangan ish yakunlanadi
    permission_classes = [SalonYozishRuxsati]

    def post(self, request):
        ser = SanashSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        if 'rahbar' not in d and 'kimga' not in d:
            raise ValidationError({'rahbar': ['Kimga topshirilishini tanlang.']})
        try:
            if 'rahbar' in d:
                t = services.inkassatsiya(salon=request.salon, xodim=request.user, rahbar=_xodim(request, d['rahbar'], 'rahbar'),
                                          summa=d['summa'], izoh=d['izoh'])
            else:
                t = services.hamkasbga_berish(salon=request.salon, xodim=request.user, kimga=_xodim(request, d['kimga'], 'kimga'),
                                              summa=d['summa'], izoh=d['izoh'])
        except KassaXatosi as e:
            return xato(e)
        return Response(services.topshiriq_json(t), status=201)


class PulOlishSerializer(serializers.Serializer):
    filial = serializers.IntegerField(required=False, allow_null=True, default=None)
    summa = serializers.IntegerField(min_value=1)
    eski = serializers.IntegerField(min_value=0)       # ekranda ko'ringan hisob: o'zgargan bo'lsa pul yozilmaydi
    oxirgi_id = serializers.IntegerField(min_value=0)


class PulOlishView(APIView):
    """GET — har kassada yig'ilgan pul, hisoboti va oldingi olishlar; POST {filial, summa, eski, oxirgi_id} — rahbar pulni oldi."""
    faqat_korishda_ruxsat = True  # C-12: pul topshirish kabi
    permission_classes = [IsRahbar, SalonYozishRuxsati]

    def get(self, request):
        from . import pul_olish
        from .models import PulOlish
        kassalar = [h for f in pul_olish.kassalar(request.salon) if (h := pul_olish.holat(request.salon, f))]
        tarix = PulOlish.objects.filter(salon=request.salon).select_related('rahbar', 'filial')[:50]
        from .services import filialli_kassa
        filialli = filialli_kassa(request.salon)
        return Response({'kassalar': [pul_olish.holat_json(h) for h in kassalar],
                         'tarix': [pul_olish.olish_json(o, filialli) for o in tarix]})

    def post(self, request):
        from . import pul_olish
        ser = PulOlishSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        filial = None
        if d['filial'] is not None:
            from apps.tenants.models import Filial
            filial = Filial.objects.filter(salon=request.salon, id=d['filial']).first()
            if not filial:
                raise ValidationError({'filial': ['Filial topilmadi.']})
        try:
            o = pul_olish.pul_ol(salon=request.salon, rahbar=request.user, filial=filial, summa=d['summa'], eski=d['eski'],
                                 oxirgi_id=d['oxirgi_id'])
        except KassaXatosi as e:
            return xato(e)
        from .services import filialli_kassa
        return Response(pul_olish.olish_json(o, filialli_kassa(request.salon)), status=201)


class PulQoshishView(APIView):
    """POST {summa, izoh} — kassaga naqd qo'shish (izoh majburiy, tasdiq kerak emas)."""
    faqat_korishda_ruxsat = True
    permission_classes = [SalonYozishRuxsati]

    def post(self, request):
        ser = SanashSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        try:
            t = services.pul_qoshish(salon=request.salon, xodim=request.user, summa=d['summa'], izoh=d['izoh'])
        except KassaXatosi as e:
            return xato(e)
        return Response({'id': t.id, 'summa': t.summa}, status=201)


class TopshiriqQabulView(APIView):
    """POST {summa?} — menga topshirilgan pulni sanab qabul qilish (summasiz — topshiruvchi aytgan summa)."""
    faqat_korishda_ruxsat = True  # C-12: obuna tugaganda ham boshlangan ish yakunlanadi
    permission_classes = [SalonYozishRuxsati]

    def post(self, request, pk):
        t = KassaTopshirish.objects.filter(salon=request.salon, id=pk).first()
        if not t:
            return Response({'detail': 'Topshiriq topilmadi.'}, status=404)
        summa = request.data.get('summa')
        if summa is not None:
            summa = serializers.IntegerField(min_value=0).run_validation(summa)
        try:
            t = services.topshiriqni_qabul(salon=request.salon, xodim=request.user, topshirish=t, summa=summa)
        except KassaXatosi as e:
            return xato(e)
        return Response(services.topshiriq_json(t))


class TolovSerializer(serializers.Serializer):
    # To'g'ridan-to'g'ri kiritiladigan turlar. Qolgan chiqimlar o'z jarayoni orqali: xarajat — rahbar tasdig'i
    # bilan (finance), vozvrat — zakazni bekor qilishda, zalog/jarima — berish va qaytarishda. Aks holda
    # sotuvchi kassadan xarajat yoki «vozvrat» deb pulni hisobsiz olib chiqa olardi.
    # Inkassatsiya — faqat /inkassatsiya/ orqali (kimga topshirilgani va rahbar tasdig'i bilan)
    tur = serializers.ChoiceField(choices=[Tolov.Tur.AVANS, Tolov.Tur.QOLDIQ])
    summa = serializers.IntegerField(min_value=0)  # 0 — faqat to'liq bepul zakaz bronini tasdiqlash (tolov_qabul tekshiradi)
    usul = serializers.ChoiceField(choices=Tolov.Usul.choices, default=Tolov.Usul.NAQD)
    zakaz = serializers.IntegerField(required=False)
    izoh = serializers.CharField(required=False, allow_blank=True, default='', max_length=300)
    chek = serializers.FileField(required=False)  # o'tkazma cheki — o'tkazmada majburiy


class TolovView(APIView):
    faqat_korishda_ruxsat = True  # C-12: obuna tugaganda ham boshlangan ish yakunlanadi
    permission_classes = [SalonYozishRuxsati]

    def post(self, request):
        ser = TolovSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        zakaz = None
        if 'zakaz' in d:
            zakaz = Zakaz.objects.filter(salon=request.salon, id=d['zakaz']).filter(filial_sharti(request)).first()
            if not zakaz:
                return Response({'zakaz': 'Topilmadi.'}, status=400)
        from .chek import CHEK_KERAK, ChekXatosi, tayyorla
        chek = None
        if d['usul'] in Tolov.OTKAZMA_USULLARI and d['summa'] > 0:  # egasi: o'tkazmada chek majburiy
            if not d.get('chek'):
                return Response({'chek': CHEK_KERAK, 'detail': CHEK_KERAK, 'kod': 'chek_yoq'}, status=400)
            try:
                chek = tayyorla(d['chek'])
            except ChekXatosi as e:
                return Response({'chek': str(e), 'detail': str(e)}, status=400)
        try:
            t = services.tolov_qabul(salon=request.salon, xodim=request.user, tur=d['tur'],
                                     summa=d['summa'], usul=d['usul'], zakaz=zakaz, izoh=d['izoh'], chek=chek)
        except KassaXatosi as e:
            return xato(e)
        # Kassa to'liq to'lovdan keyin «Libosni berish →» ni taklif qiladi: zakazda rahbar tasdig'ini kutayotgan o'tkazma
        # bo'lsa libos berilmaydi (orders.rental) — tugma chiqmasin
        kutadi = bool(zakaz) and zakaz.tolovlar.filter(tasdiq=Tolov.Tasdiq.KUTILMOQDA).exists()
        return Response({'id': t.id, 'tasdiq_kutilmoqda': kutadi}, status=201)


class TolovChekView(APIView):
    """GET — o'tkazma cheki rasmi: faqat rahbar yoki to'lovni yozgan xodim (fayl ochiq papkada emas)."""
    faqat_korishda_ruxsat = True

    def get(self, request, pk):
        from django.http import FileResponse
        t = Tolov.objects.filter(salon=request.salon, id=pk).first()
        if not t or not t.chek:
            return Response({'detail': 'Chek topilmadi.'}, status=404)
        if request.user.rol != Xodim.Rol.RAHBAR and t.xodim_id != request.user.id:
            return Response({'detail': "Chekni faqat rahbar yoki to'lovni yozgan xodim ko'radi."}, status=403)
        javob = FileResponse(t.chek.open('rb'), content_type='image/jpeg')
        javob['Cache-Control'] = 'private, no-store'
        return javob


def _korinadigan_zaloglar(request, royxat):
    """Umumiy kassada ham sotuvchiga faqat o'z filiali zakazlarining garovlari (rahbarga — hammasi)."""
    if not filial_sharti(request):
        return royxat
    from apps.orders.models import Zakaz
    idlar = set(Zakaz.objects.filter(filial_sharti(request), id__in=[z['zakaz_id'] for z in royxat]).values_list('id', flat=True))
    return [z for z in royxat if z['zakaz_id'] in idlar]


class ZaloglarView(APIView):
    """Kunlik garov tekshiruvi (FT-12.5): GET — saqlanayotgan hujjat/tillo garovlar; POST — «joyida» / «yo'q»."""
    faqat_korishda_ruxsat = True  # C-12: obuna tugaganda ham boshlangan ish yakunlanadi
    permission_classes = [IsStaff]

    def _smena(self, request):
        return services.xodim_smenasi(request.salon, request.user) or services.ochiq_smena(request.salon, _filial(request))

    def get(self, request):
        smena = self._smena(request)
        if not smena:
            return Response({'ochiq': False, 'zaloglar': []})
        return Response({'ochiq': True, 'zaloglar': _korinadigan_zaloglar(request, tekshiruv.zalog_royxati(smena)),
                         'pul': tekshiruv.pul_zaloglar(smena)})

    def post(self, request):
        if not SalonYozishRuxsati().has_permission(request, self):
            return Response({'detail': "Salon «faqat ko'rish» rejimida."}, status=403)
        from apps.orders.models import Zalog

        class S(serializers.Serializer):
            zalog = serializers.IntegerField()
            joyida = serializers.BooleanField()
            izoh = serializers.CharField(max_length=300, required=False, allow_blank=True, default='')

        ser = S(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        smena = self._smena(request)
        zalog = (Zalog.objects.filter(filial_sharti(request, 'zakaz__filial'), salon=request.salon, id=d['zalog'])
                 .select_related('zakaz').first())
        if not smena or not zalog:
            return Response({'detail': 'Ochiq smena yoki garov topilmadi.'}, status=404)
        try:
            tekshiruv.zalogni_belgilash(salon=request.salon, xodim=request.user, smena=smena, zalog=zalog,
                                        joyida=d['joyida'], izoh=d['izoh'])
        except KassaXatosi as e:
            return xato(e)
        return Response({'zaloglar': _korinadigan_zaloglar(request, tekshiruv.zalog_royxati(smena))})


class SmenalarView(APIView):
    """Rahbar oxirgi smenalarni ko'radi."""

    def get_permissions(self):
        from apps.tenants.permissions import IsRahbar
        return [IsRahbar()]

    def get(self, request):
        """?farqli=1 — faqat kassa, terminal yoki seyf (ochishdagi) farqi bor smenalar (egasi kamomadni ko'radi)."""
        from django.db.models import Q

        from .models import Smena, SmenaIshtirokchi
        qs = Smena.objects.filter(salon=request.salon)
        from apps.tenants.views_filial import royxat_filiali
        if (f := royxat_filiali(request)) is not None:  # yuqori paneldagi filtr: shu filial kassasi smenalari
            qs = qs.filter(filial_id=f)
        if request.query_params.get('farqli') == '1':
            qs = qs.filter(Q(farq__lt=0) | Q(farq__gt=0) | Q(terminal_farq__lt=0) | Q(terminal_farq__gt=0)
                           | Q(seyf_farq__lt=0) | Q(seyf_farq__gt=0)
                           | Q(id__in=SmenaIshtirokchi.objects.filter(salon=request.salon).exclude(farq=0)
                               .filter(farq__isnull=False).values('smena')))
        qs = qs.select_related('ochgan', 'filial').prefetch_related('ishtirokchilar__xodim', 'pul_olishlar').order_by('-id')[:400]  # bir yildan ortig'i (avval 40 ta: eski kamomad ko'rinmasdi)
        from .avtomatik import keyingi_sanoqlar
        keyin = keyingi_sanoqlar(request.salon, qs)
        return Response([tekshiruv.smena_json(s, keyin.get(s.id)) for s in qs])
