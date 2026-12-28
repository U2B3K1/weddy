import re
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from rest_framework import serializers
from rest_framework.exceptions import AuthenticationFailed, NotFound, PermissionDenied
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from . import cheklov
from .auth import BOSHQA_FILIAL, boshqa_filial_qurilmasimi, make_device_token, make_staff_token, qurilma_holati
from .models import Ariza, Filial, IshonchliQurilma, Salon, Xodim, jurnalga_yoz, sozlama
from .brend import brend_json
from .permissions import salon_yoza_oladimi


class OchiqView(APIView):
    """Tokensiz kiriladigan endpointlar; xato bo'lsa 403 emas, 401 qaytaradi."""
    authentication_classes = []
    permission_classes = [AllowAny]

    def get_authenticate_header(self, request):
        return 'Bearer'


ARIZA_TELEFONGA_KUNIGA = 3     # bitta raqamdan sutkasiga
ARIZA_JAMI_KUNIGA = 200        # hamma raqamdan sutkasiga — forma to'ldirib tashlanishiga qarshi


class ArizaView(OchiqView):
    """Bosh sahifadagi «A'zo bo'lish» va «Bog'lanish» formalari. Hisob yaratmaydi — so'rov platforma egasiga tushadi."""

    def post(self, request):
        class S(serializers.Serializer):
            tur = serializers.ChoiceField(choices=Ariza.Tur.choices, default=Ariza.Tur.AZO)
            ism = serializers.CharField(max_length=200)
            telefon = serializers.RegexField(r'^\+?[0-9 ()\-]{7,20}$', error_messages={'invalid': "Telefon raqami noto'g'ri."})
            salon_nomi = serializers.CharField(max_length=200, required=False, allow_blank=True, default='')
            xabar = serializers.CharField(max_length=1000, required=False, allow_blank=True, default='')
            sayt = serializers.CharField(required=False, allow_blank=True, default='')  # odamga ko'rinmaydigan tuzoq maydon

            def validate_telefon(self, v):
                # (735) qolip faqat belgilarni tekshiradi: «(((((((((» o'tib, bo'sh telefon bilan saqlanardi
                if len(re.sub(r'\D', '', v)) < 7:
                    raise serializers.ValidationError("Telefon raqami noto'g'ri.")
                return v

        ser = S(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        if d.pop('sayt'):  # bot to'ldirgan: muvaffaqiyat ko'rsatiladi, lekin saqlanmaydi
            return Response({'qabul': True}, status=201)
        from apps.orders.models import telefon_normal
        d['telefon'] = telefon_normal(d['telefon'])  # «90 123 45 67» va «+998901234567» — bitta raqam: kunlik cheklov aylanib o'tilmasin
        kecha = timezone.now() - timedelta(days=1)
        yangi = Ariza.objects.filter(yaratilgan__gte=kecha)
        if yangi.filter(telefon=d['telefon']).count() >= ARIZA_TELEFONGA_KUNIGA or yangi.count() >= ARIZA_JAMI_KUNIGA:
            return Response({'detail': "So'rovingiz qabul qilingan — tez orada bog'lanamiz."}, status=429)
        a = Ariza.objects.create(**d)
        # Platforma egasi botga ulagan bo'lsa — yangi so'rov haqida Telegram xabari (FT-4.14).
        from apps.notify.services import platforma_arizasi
        transaction.on_commit(lambda: platforma_arizasi(a))
        return Response({'qabul': True}, status=201)


class SalonLoginSerializer(serializers.Serializer):
    login = serializers.CharField()
    parol = serializers.CharField()
    qurilma_nomi = serializers.CharField(default='Planshet')
    qurilma_modeli = serializers.CharField(required=False, allow_blank=True, default='')

    def validate_login(self, v):
        # loginlar faqat kichik harfda (`^[a-z0-9_-]+$`); planshet klaviaturasi birinchi harfni o'zi katta qiladi —
        # «Ezaz» to'g'ri parol bilan ham «noto'g'ri» chiqardi (bosh va oxirdagi bo'sh joyni CharField o'zi olib tashlaydi)
        return v.lower()


class SalonLoginView(OchiqView):
    """1-qadam: salon logini va paroli qurilmada bir marta kiritiladi (FT-1.1, FT-22.2)."""
    def post(self, request):
        ser = SalonLoginSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        # Parolni tanlab topishga qarshi: salon emas, xato terayotgan IP to'xtatiladi (cheklov.py)
        if cheklov.bloklanganmi(request, 'salon', d['login']):
            raise PermissionDenied("Parol ko'p marta xato kiritildi: kirish 15 daqiqaga to'xtatildi.")
        # Salon logini yoki filial logini (egasi, 2026-12-21): filial logini bilan kirgan qurilma shu filialga qotiriladi
        salon, filial = Salon.objects.filter(login=d['login']).first(), None
        if salon is None:
            filial = Filial.objects.select_related('salon').filter(login=d['login'], faol=True).first()
            salon = filial.salon if filial and filial.check_parol(d['parol']) else None
        elif not salon.check_parol(d['parol']):
            salon = None
        if not salon or salon.holat == Salon.Holat.BLOKLANGAN:
            cheklov.xato_yoz(request, 'salon', d['login'])
            raise AuthenticationFailed("Login yoki parol noto'g'ri.")
        cheklov.tozala(request, 'salon', d['login'])
        # Birinchi qurilma darhol ishonchli; keyingilari rahbar ruxsatini kutadi (FT-22.2).
        # Demo/sinov salonida (qurilma_avto_tasdiq) har bir qurilma darhol ishonchli bo'ladi.
        birinchi = salon.qurilma_avto_tasdiq or not IshonchliQurilma.objects.filter(
            salon=salon, faol=True, tasdiqlangan=True).exists()
        qurilma = IshonchliQurilma.objects.create(salon=salon, nomi=d['qurilma_nomi'][:100],
                                                  modeli=d['qurilma_modeli'][:200], tasdiqlangan=birinchi,
                                                  filial=filial, filial_logini=filial is not None)
        if not birinchi:  # rahbarlarga «Ruxsat / Rad» tugmali xabar (xato kirishni buzmaydi)
            from apps.notify.services import qurilma_kutmoqda_xabari
            transaction.on_commit(lambda: qurilma_kutmoqda_xabari(qurilma))
        return Response({'qurilma_token': make_device_token(salon, qurilma), 'kutilmoqda': not birinchi,
                         'salon': {'nomi': salon.nomi, 'rang': salon.rang}, 'filial': filial.nomi if filial else None})


def _device(request):
    h = qurilma_holati(request.headers.get('X-Device-Token', ''))
    if not h:
        raise AuthenticationFailed('Qurilma ishonchli emas, salon logini bilan qayta kiring.')
    if h[0] == 'kutilmoqda':
        # 401 emas: klient qurilma tokenini saqlab, ruxsatni kutadi
        raise PermissionDenied({'detail': 'Qurilma rahbar ruxsatini kutmoqda.', 'kod': 'qurilma_kutilmoqda'})
    return h[1], h[2]


QURILMA_PIN_XATO_SUTKADA = 5  # kutayotgan qurilmalardan rahbar PIN ini taxmin qilishga salon bo'yicha sutkalik chegara


class QurilmaTasdiqView(OchiqView):
    """Ruxsat kutayotgan qurilmaning o'zidan tasdiqlash yo'llari (FT-22.2).

    GET — Telegram havolasi (rahbar bosib, botda «Ha, bu men» desa qurilma ochiladi), uning muddati va
    PIN bilan tasdiqlay oladigan rahbarlar.
    POST {xodim_id, pin} — Telegramdan foydalana olmaydigan rahbar shu qurilmada o'z PIN i bilan tasdiqlaydi:
    aks holda yagona rahbar yangi qurilmada qotib qolardi. Bu yo'l ishonchsiz qurilmaga PIN taxmin qilish
    imkonini beradi, shu sabab salon bo'yicha sutkada 5 ta xato bilan cheklangan (4 xonali PIN ~5 yilda).
    """

    def _kutayotgan(self, request):
        h = qurilma_holati(request.headers.get('X-Device-Token', ''))
        if not h:
            raise AuthenticationFailed('Qurilma ishonchli emas, salon logini bilan qayta kiring.')
        return h

    @staticmethod
    def _pin_rahbarlar(salon):
        """Telegram ulamagan rahbarlar; bot umuman sozlanmagan bo'lsa — barcha rahbarlar (havola ishlamaydi)."""
        from apps.notify import telegram
        qs = Xodim.objects.filter(salon=salon, rol=Xodim.Rol.RAHBAR, faol=True)
        return qs if not telegram.sozlangan() else qs.filter(telegram_id__isnull=True)

    def get(self, request):
        holat, salon, qurilma = self._kutayotgan(request)
        if holat == 'ok':
            return Response({'tasdiqlangan': True})
        from apps.notify.services import qurilma_tasdiq_havolasi
        havola, tugaydi = qurilma_tasdiq_havolasi(qurilma)
        return Response({'tasdiqlangan': False, 'tg_havola': havola, 'tg_tugaydi': tugaydi,
                         'rahbarlar': [{'id': x.id, 'ism': x.ism, 'rasm': rasm_url(x, request)}
                                       for x in self._pin_rahbarlar(salon).order_by('ism')]})

    def post(self, request):
        holat, salon, qurilma = self._kutayotgan(request)
        if holat == 'ok':
            return Response({'tasdiqlangan': True})
        from apps.notify.services import QURILMA_FAQAT_KORISH, qurilma_tasdiqla
        if not salon_yoza_oladimi(salon):
            raise PermissionDenied(QURILMA_FAQAT_KORISH)
        xid = str(request.data.get('xodim_id', ''))
        xodim = self._pin_rahbarlar(salon).filter(id=int(xid)).first() if xid.isdecimal() else None
        if not xodim:
            raise NotFound('Rahbar topilmadi.')
        # Salon qatori qulflanadi: parallel so'rovlar tekshiruv va xato yozuvi orasidan o'tib, sutkalik
        # chegaradan ortiq PIN sinab ko'ra olmasin.
        with transaction.atomic():
            Salon.objects.select_for_update(no_key=True).filter(id=salon.id).first()
            if cheklov.sutkalik_oshdimi('qurilma_pin', str(salon.id), QURILMA_PIN_XATO_SUTKADA):
                raise PermissionDenied("Bugun PIN ko'p marta xato kiritildi. Rahbar Telegramni ulab ruxsat bersin "
                                       "yoki platforma egasiga murojaat qiling.")
            try:
                pin_tekshir(xodim, str(request.data.get('pin', '')))
            except AuthenticationFailed:
                cheklov.xato_yoz(request, 'qurilma_pin', str(salon.id))
                jurnalga_yoz(salon, xodim, 'qurilma_pin_xato', f'qurilma {qurilma.nomi}')  # audit uchun
                xato = True
            else:
                xato = False
        if xato:  # 401 emas: klient 401 ni «qurilma chiqarilgan» deb tushunadi
            return Response({'detail': "PIN noto'g'ri."}, status=400)
        qurilma_tasdiqla(qurilma, xodim, 'qurilmada PIN')
        return Response({'tasdiqlangan': True})


def rasm_url(x, request):
    """Xodimning profil rasmi (bo'lmasa None — kartochkada ismning bosh harfi chiqadi)."""
    return request.build_absolute_uri(x.rasm.url) if x.rasm else None


class XodimlarRoyxatiView(OchiqView):
    """2-qadam: ro'yxatdan ismni tanlash. Faqat ishonchli qurilmadan."""
    def get(self, request):
        salon, qurilma = _device(request)
        xodimlar = Xodim.objects.filter(salon=salon, faol=True).select_related('filial').order_by('ism')

        # qurilma filiali nofaol qilingan bo'lsa — filialsiz qurilma kabi (joriy_filial bilan bir xil ta'rif).
        # Boshqa filial sotuvchi/kassiri ro'yxatda chiqmaydi va kira olmaydi (egasi, 2026-12-21: «har kim faqat o'z
        # filialida ishlaydi»); `asosiy` — eski ilova versiyalari uchun (hammasi birinchi ro'yxatda).
        qf = qurilma.filial_id if qurilma.filial_id and qurilma.filial.faol else None
        return Response([{'id': x.id, 'ism': x.ism, 'rol': x.rol, 'rasm': rasm_url(x, request), 'asosiy': True}
                         for x in xodimlar if not boshqa_filial_qurilmasimi(x, qf)])


def pin_tekshir(xodim, pin):
    """PIN ni tekshiradi; 5 marta xato bo'lsa 15 daqiqaga bloklaydi (FT-1.7). Xatoda istisno ko'taradi."""
    # Xodim qatori qulflanadi: parallel so'rovlar hisoblagichni bir xil qiymatdan o'qib, 5 tadan ortiq PIN sinab
    # ko'ra olmasin (tekshiruv va hisoblagich bitta tranzaksiyada).
    with transaction.atomic():
        xodim = Xodim.objects.select_for_update().select_related('salon').get(id=xodim.id)
        if xodim.bloklangan:
            raise PermissionDenied("PIN ko'p marta xato kiritildi: kirish 15 daqiqaga to'xtatildi.")
        togri = xodim.check_pin(pin)
        if not togri:
            xodim.xato_urinish += 1
            if xodim.xato_urinish >= settings.PIN_MAX_ATTEMPTS:
                xodim.bloklangan_gacha = timezone.now() + timedelta(minutes=settings.PIN_LOCK_MINUTES)
                xodim.xato_urinish = 0
                from apps.notify.services import rahbarlarga  # FT-1.7: rahbarga xabar boradi
                rahbarlarga(xodim.salon, 'pin_bloklandi',
                            f"{xodim.ism} PIN kodi 5 marta xato kiritildi va 15 daqiqaga bloklandi.",
                            [[{'text': '🔓 Blokdan chiqarish', 'callback_data': f'pb:{xodim.id}'}]])
            xodim.save(update_fields=['xato_urinish', 'bloklangan_gacha'])
        elif xodim.xato_urinish:
            xodim.xato_urinish = 0
            xodim.save(update_fields=['xato_urinish'])
    if not togri:  # tranzaksiyadan tashqarida: istisno hisoblagich yozuvini bekor qilmasin
        raise AuthenticationFailed("PIN noto'g'ri.")


class PinLoginView(OchiqView):
    """Xodim shaxsiy PIN bilan kiradi; 5 marta xato bo'lsa 15 daqiqa bloklanadi (FT-1.7)."""
    def post(self, request):
        salon, qurilma = _device(request)
        pin = str(request.data.get('pin', ''))
        try:
            xodim = Xodim.objects.get(salon=salon, id=request.data.get('xodim_id'), faol=True)
        except (Xodim.DoesNotExist, ValueError, TypeError):
            raise NotFound('Xodim topilmadi.')
        qf = qurilma.filial_id if qurilma.filial_id and qurilma.filial.faol else None
        if boshqa_filial_qurilmasimi(xodim, qf):  # PIN tekshirilmaydi: boshqa filial qurilmasidan taxmin qilib bo'lmasin
            raise PermissionDenied(BOSHQA_FILIAL)
        pin_tekshir(xodim, pin)
        from apps.notify import services as notify
        # FT-1.1, FT-22.3: rahbar kirishi Telegram kod bilan tasdiqlanadi. Qurilmani hozirgina Telegramdan
        # o'zi tasdiqlagan bo'lsa — shaxsi Telegram orqali allaqachon tasdiqlangan, ikkinchi kod so'ralmaydi.
        kod_kerak = notify.kirish_kodi_kerak(xodim)
        if (kod_kerak and not notify.rahbar_faol_qurilma(xodim, qurilma)  # qurilmada 3 kundan kam faolsiz
                and not notify.tg_tasdiq_kodsiz_kirish(xodim, qurilma)
                and not notify.kirish_tasdiqlandimi(xodim, qurilma)):  # Telegramda «Ruxsat berish» bosilgan
            kod = str(request.data.get('telegram_kod', '')).strip()
            if not kod:
                # ilova tugma bosilishini kutayotgan bo'lsa (har 2–3 soniyada so'raydi) — yangi xabar yuborilmaydi
                if request.data.get('telegram_kutish'):
                    return Response({'telegram_kod_kerak': True, 'kutilmoqda': True}, status=202)
                if not notify.kirish_kodi_yubor(xodim, qurilma):
                    return Response({'detail': "Telegram kodni yuborib bo'lmadi. Birozdan keyin urinib ko'ring."},
                                    status=503)
                return Response({'telegram_kod_kerak': True}, status=202)
            if not notify.kirish_kodini_tekshir(xodim, kod):
                raise AuthenticationFailed("Telegram kod noto'g'ri yoki muddati o'tgan.")
        if kod_kerak:
            notify.rahbar_faolligini_yangila(xodim, qurilma)
        Salon.objects.filter(id=salon.id).update(oxirgi_kirish=timezone.now())  # platforma egasi uchun faollik
        yangi = {'oxirgi_kirish': timezone.now()}
        modeli = str(request.data.get('qurilma_modeli') or '')[:200]
        if modeli:  # faqat to'liq kirgandan keyin; eski qurilmalar ham modelini shu yo'l bilan oladi
            yangi['modeli'] = modeli
        IshonchliQurilma.objects.filter(id=qurilma.id).update(**yangi)
        return Response({'token': make_staff_token(xodim, qurilma),
                         'xodim': {'id': xodim.id, 'ism': xodim.ism, 'rol': xodim.rol, 'til': xodim.til}})


def _obuna_qolgan_kun(salon):
    muddat = salon.obuna_muddati()
    qolgan = (muddat - timezone.localdate()).days if muddat else None
    return qolgan if qolgan is not None and 0 <= qolgan <= 3 else None


class MeView(APIView):
    faqat_korishda_ruxsat = True  # til tanlash obuna tugaganda ham ishlaydi (PATCH faqat `til`)

    def get(self, request):
        holat, _ = request.salon.obuna_holati()
        return Response({'id': request.user.id, 'ism': request.user.ism, 'rasm': rasm_url(request.user, request),
                         'rol': request.user.rol, 'til': request.user.til, 'salon': request.salon.nomi,
                         'kassa_rejimi': sozlama(request.salon).kassa_rejimi,
                         'salon_holati': holat,
                         # muddat yaqin (3 kun va kam): rahbarga oldindan banner; muddat o'tgach — «faqat ko'rish» (2026-12-24)
                         'obuna_qolgan_kun': _obuna_qolgan_kun(request.salon),
                         # o'z brendi (premium): ilova ichidagi logolar va dastur nomi (apps/tenants/brend.py)
                         'brend': brend_json(request.salon, request)})

    def patch(self, request):
        """Xodim o'z ilova tilini tanlaydi (docs/TIL_TZ.md): 'uz', 'ru' yoki '' (qurilma tanlovi)."""
        til = request.data.get('til')
        if til not in ('', *Xodim.Til.values):
            return Response({'detail': "Til noto'g'ri."}, status=400)
        Xodim.objects.filter(id=request.user.id).update(til=til)
        return Response({'til': til})



class ProfilRasmView(APIView):
    """POST (multipart `rasm`) — o'z profil rasmini yuklash/almashtirish; DELETE — olib tashlash. Har bir xodim o'zinikini."""
    from rest_framework.parsers import FormParser, MultiPartParser
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        from apps.catalog.services import KatalogXatosi
        from .avatar import avatar_yuklash
        fayl = request.FILES.get('rasm')
        if not fayl:
            return Response({'detail': 'Rasm tanlanmagan.'}, status=400)
        try:
            x = avatar_yuklash(xodim=request.user, fayl=fayl)
        except KatalogXatosi as e:
            return Response({'detail': str(e)}, status=400)
        return Response({'rasm': rasm_url(x, request)})

    def delete(self, request):
        from .avatar import avatar_ochirish
        avatar_ochirish(xodim=request.user)
        return Response({'rasm': None})


class PinTekshirView(APIView):
    """Kirgan xodim PIN ini qayta tasdiqlaydi — «Mijozga ko'rsatish» rejimidan chiqish uchun (FT-23.1)."""

    def post(self, request):
        try:
            pin_tekshir(request.user, str(request.data.get('pin', '')))
        except AuthenticationFailed as e:
            # 401 emas: aks holda klient sessiyani tugagan deb hisoblaydi
            return Response({'detail': str(e.detail)}, status=400)
        return Response({'ok': True})
