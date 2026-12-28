"""Platforma egasi paneli (4.19): salonlarni ulash, bloklash, tarif va obuna.

Egasi faqat umumiy faollikni ko'radi — zakazlar soni, faol xodimlar, oxirgi kirish, obuna holati (FT-22.5).
Bu API salon mijozlari, zakazlari, kassasi yoki foydasini hech qayerda qaytarmaydi.
"""
from datetime import timedelta

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import Count, Q
from django.http import JsonResponse
from django.utils import timezone
from rest_framework import serializers
from rest_framework.exceptions import AuthenticationFailed, NotFound, PermissionDenied
from rest_framework.permissions import BasePermission
from rest_framework.response import Response
from rest_framework.views import APIView

from . import arxiv, cheklov, elon, obuna
from .auth import PlatformTokenAuthentication, make_platform_token
from .models import (Ariza, Filial, IshonchliQurilma, ObunaTolovi, PlatformaAdmini, PlatformaElon,
                     Salon, Tarif, Xodim, jurnalga_yoz, login_bandmi,
                     platforma_sozlama, sozlama)

SINOV_KUN = 14  # FT-22.8

# Yangi salon tayyor shablon bilan yaratiladi (FT-22.7)
SHABLON_KATEGORIYALAR = [('Milliy', 'libos'), ("Oq ko'ylak", 'libos'), ('Pachka', 'libos'),
                         ('Fata', 'aksessuar'), ('Toj', 'aksessuar'), ("Qo'lqop", 'aksessuar'),
                         ('Tufli', 'aksessuar'), ('Sumka', 'aksessuar')]


class IsPlatformAdmin(BasePermission):
    def has_permission(self, request, view):
        return isinstance(request.user, PlatformaAdmini)


class PlatformaView(APIView):
    authentication_classes = [PlatformTokenAuthentication]
    permission_classes = [IsPlatformAdmin]


class PlatformaLoginView(APIView):
    authentication_classes = []
    permission_classes = []

    def get_authenticate_header(self, request):
        return 'Bearer'

    def post(self, request):
        # login boshi/oxiridagi bo'sh joy kesiladi (telefon klaviaturasi qo'yadi); katta-kichik harf saqlanadi —
        # platforma admini logini buyruq bilan istalgan ko'rinishda yaratiladi (`platforma_admin`)
        login, parol = str(request.data.get('login', '')).strip(), str(request.data.get('parol', ''))
        # parolni tanlab topishga qarshi — IP bo'yicha (cheklov.py), egasining o'zi bloklanib qolmaydi
        if cheklov.bloklanganmi(request, 'platforma', login):
            raise PermissionDenied("Parol ko'p marta xato kiritildi: kirish 15 daqiqaga to'xtatildi.")
        admin = PlatformaAdmini.objects.filter(login=login, faol=True).first()
        if not admin or not admin.check_parol(parol):
            cheklov.xato_yoz(request, 'platforma', login)
            raise AuthenticationFailed("Login yoki parol noto'g'ri.")
        cheklov.tozala(request, 'platforma', login)
        return Response({'token': make_platform_token(admin), 'ism': admin.ism or admin.login})


def salon_json(s):
    holat, _ = s.obuna_holati()
    return {
        'id': s.id, 'nomi': s.nomi, 'login': s.login, 'manzil': s.manzil, 'rahbar_telefon': s.rahbar_telefon,
        'holat': holat, 'tarif': s.tarif.nomi if s.tarif else None, 'tarif_id': s.tarif_id,
        'sinov_tugaydi': s.sinov_tugaydi, 'obuna_tugaydi': s.obuna_tugaydi,
        # faqat umumiy faollik (FT-22.5)
        'zakazlar_soni': getattr(s, 'zakazlar_soni', 0), 'faol_xodimlar': getattr(s, 'faol_xodimlar', 0),
        'oxirgi_kirish': s.oxirgi_kirish, 'yaratilgan': s.yaratilgan,
        'chiqish_sanasi': s.chiqish_sanasi, 'chiqish_izohi': s.chiqish_izohi, 'ochiriladi': arxiv.ochiriladigan_sana(s),
        'tolov_kutmoqda': ObunaTolovi.objects.filter(salon=s, holat=ObunaTolovi.Holat.KUTILMOQDA).exists(),
    }


def _salonlar():
    from apps.orders.models import Zakaz
    zakazlar = dict(Zakaz.objects.values_list('salon_id').annotate(n=Count('id')))
    xodimlar = dict(Xodim.objects.filter(faol=True).values_list('salon_id').annotate(n=Count('id')))
    natija = []
    for s in Salon.objects.filter(oquv=False).select_related('tarif').order_by('nomi'):
        s.zakazlar_soni, s.faol_xodimlar = zakazlar.get(s.id, 0), xodimlar.get(s.id, 0)
        natija.append(s)
    return natija


class SalonYaratSerializer(serializers.Serializer):
    nomi = serializers.CharField(max_length=200)
    manzil = serializers.CharField(max_length=300, required=False, allow_blank=True, default='')
    rahbar_telefon = serializers.CharField(max_length=20, required=False, allow_blank=True, default='')
    login = serializers.RegexField(r'^[a-z0-9_-]{3,64}$',
                                   error_messages={'invalid': "Login: 3–64 ta kichik lotin harfi, raqam, - yoki _."})
    parol = serializers.CharField(min_length=8, max_length=128)
    rahbar_ismi = serializers.CharField(max_length=200)
    rahbar_pin = serializers.RegexField(r'^\d{4,6}$', error_messages={'invalid': "PIN 4–6 ta raqam bo'lishi kerak."})
    tarif = serializers.IntegerField(required=False)


class PlatformaSalonlarView(PlatformaView):
    def get(self, request):
        return Response([salon_json(s) for s in _salonlar()])

    @transaction.atomic
    def post(self, request):
        """Yangi salon: login va boshlang'ich parol, rahbar, shablon kategoriyalar, 14 kunlik sinov (FT-22.1, FT-22.7)."""
        from apps.catalog.models import Kategoriya

        ser = SalonYaratSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        tarif = None
        if 'tarif' in d:
            tarif = Tarif.objects.filter(id=d['tarif'], faol=True).first()
            if not tarif:
                return Response({'tarif': ['Topilmadi.']}, status=400)
        salon = Salon(nomi=d['nomi'], login=d['login'], manzil=d['manzil'], rahbar_telefon=d['rahbar_telefon'],
                      tarif=tarif, holat=Salon.Holat.SINOV,
                      sinov_tugaydi=timezone.localdate() + timedelta(days=SINOV_KUN))
        salon.set_parol(d['parol'])
        if login_bandmi(d['login']):  # filial loginlari bilan bitta to'plam (kirish ekrani bitta)
            return Response({'detail': 'Bu login band.'}, status=409)
        try:
            with transaction.atomic():
                salon.save()
        except IntegrityError:
            return Response({'detail': 'Bu login band.'}, status=409)
        rahbar = Xodim(salon=salon, ism=d['rahbar_ismi'].strip(), telefon=d['rahbar_telefon'], rol=Xodim.Rol.RAHBAR)
        rahbar.set_pin(d['rahbar_pin'])
        rahbar.save()
        Kategoriya.objects.bulk_create([Kategoriya(salon=salon, nomi=n, turi=t, tartib=i)
                                        for i, (n, t) in enumerate(SHABLON_KATEGORIYALAR)])
        sozlama(salon)  # standart sozlamalar
        return Response(salon_json(salon), status=201)


class PlatformaSalonView(PlatformaView):
    def _salon(self, pk):
        s = Salon.objects.select_related('tarif').filter(id=pk).first()
        if not s:
            raise NotFound('Salon topilmadi.')
        return s

    @transaction.atomic
    def patch(self, request, pk):
        """Bloklash/ochish, tarif, parolni tiklash, sinov/obuna sanasini o'zgartirish."""
        class S(serializers.Serializer):
            bloklangan = serializers.BooleanField(required=False)
            tarif = serializers.IntegerField(required=False, allow_null=True)
            parol = serializers.CharField(min_length=8, max_length=128, required=False)
            sinov_tugaydi = serializers.DateField(required=False, allow_null=True)
            obuna_tugaydi = serializers.DateField(required=False, allow_null=True)
            qurilmalarni_tozala = serializers.BooleanField(required=False)

        ser = S(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        # Salon qulflanib qayta o'qiladi: shu payt qabul qilingan to'lov yoki rahbar o'zgarishi ustidan yozilmasin (329)
        if not Salon.objects.select_for_update(no_key=True).filter(id=pk).first():
            raise NotFound('Salon topilmadi.')
        s = self._salon(pk)
        if d.get('bloklangan') is False and s.chiqish_sanasi:  # rad etish — hech narsa o'zgarmasdan oldin (qurilmalar ham)
            return Response({'detail': "Salon platformadan chiqqan: avval chiqishni bekor qiling."}, status=409)
        eski_tarif = s.tarif
        if 'tarif' in d:
            tarif = Tarif.objects.filter(id=d['tarif'], faol=True).first() if d['tarif'] else None
            if d['tarif'] and not tarif:
                return Response({'tarif': ['Topilmadi.']}, status=400)
            s.tarif = tarif
        if 'parol' in d:
            s.set_parol(d['parol'])
        if 'sinov_tugaydi' in d:
            s.sinov_tugaydi = d['sinov_tugaydi']
        if 'obuna_tugaydi' in d:
            if d['obuna_tugaydi'] != s.obuna_tugaydi:
                s.obuna_kuni = None  # egasi qo'ygan sana yangi asl kun: keyingi to'lov shu sana kunidan (30.04 → 30.05)
            s.obuna_tugaydi = d['obuna_tugaydi']
        if d.get('qurilmalarni_tozala'):
            # Rahbar yagona ishonchli qurilmani yo'qotsa: keyingi kirgan qurilma yana birinchi (ishonchli) bo'ladi
            IshonchliQurilma.objects.filter(salon=s, faol=True).update(faol=False)
        if d.get('bloklangan') is True:
            s.holat = Salon.Holat.BLOKLANGAN
        elif d.get('bloklangan') is False and s.holat == Salon.Holat.BLOKLANGAN:
            s.holat = Salon.Holat.FAOL  # quyida sanalarga ko'ra aniqlashtiriladi
        s.save()
        s.obunani_yangila()
        if s.tarif_id != (eski_tarif.id if eski_tarif else None):  # jurnal va rahbarga xabar — botdagidek
            obuna.tarif_ozgardi(s, eski_tarif, request.user.login)
        return Response(salon_json(s))


def _login_maydoni(**kw):
    return serializers.RegexField(r'^[a-z0-9_-]{3,64}$',
                                  error_messages={'invalid': "Login: 3–64 ta kichik lotin harfi, raqam, - yoki _."}, **kw)


def platforma_filial_json(f):
    """Parol (xeshi ham) qaytarilmaydi — faqat bor-yo'qligi."""
    return {'id': f.id, 'nomi': f.nomi, 'manzil': f.manzil, 'faol': f.faol, 'login': f.login, 'parol_bor': bool(f.parol),
            'qurilmalar': f.qurilmalar.filter(faol=True).count()}


class PlatformaFiliallarView(PlatformaView):
    """Salon filiallari (egasi, 2026-12-21: «filialni platforma egasi salonga bog'lab, alohida login parolini beradi»).
    GET — ro'yxat; POST {nomi, manzil?, login, parol} — yangi filial (tarifdagi filial limiti bilan)."""

    def _salon(self, pk):
        s = Salon.objects.select_related('tarif').filter(id=pk).first()
        if not s:
            raise NotFound('Salon topilmadi.')
        return s

    def get(self, request, pk):
        return Response([platforma_filial_json(f) for f in Filial.objects.filter(salon=self._salon(pk))])

    @transaction.atomic
    def post(self, request, pk):
        from .views_filial import _limit_xatosi

        class S(serializers.Serializer):
            nomi = serializers.CharField(max_length=100)
            manzil = serializers.CharField(max_length=300, required=False, allow_blank=True, default='')
            login = _login_maydoni()
            parol = serializers.CharField(min_length=8, max_length=128)

        ser = S(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        if not Salon.objects.select_for_update(no_key=True).filter(id=pk).first():  # limit navbat bilan (329)
            raise NotFound('Salon topilmadi.')
        salon = self._salon(pk)
        if (xato := _limit_xatosi(salon)):
            return xato
        if Filial.objects.filter(salon=salon, nomi__iexact=d['nomi'].strip()).exists():
            return Response({'detail': 'Bunday nomli filial bor.'}, status=409)
        if login_bandmi(d['login']):
            return Response({'detail': 'Bu login band.'}, status=409)
        from .filial_biriktirish import avtomatik_biriktir, yagona_filialga_biriktir
        with transaction.atomic():
            yagona_filialga_biriktir(salon.id)  # ikkinchi filialdan oldin: filialsiz yozuvlar birinchisiniki (katalog yo'qolmasin)
            f = Filial(salon=salon, nomi=d['nomi'].strip(), manzil=d['manzil'], login=d['login'])
            f.set_parol(d['parol'])
            f.save()
            avtomatik_biriktir(f.salon_id)  # filiallar soni o'zgardi: shubhasiz filialsiz yozuvlar o'zi biriktiriladi
        jurnalga_yoz(salon, None, 'filial_qoshildi', f.nomi, '', f'platforma: {request.user.login}')
        return Response(platforma_filial_json(f), status=201)


class PlatformaFilialView(PlatformaView):
    """PATCH {nomi?, manzil?, login?, parol?} — filial ma'lumoti, logini va paroli (eski filialga login berish ham)."""

    @transaction.atomic
    def patch(self, request, pk):
        class S(serializers.Serializer):
            nomi = serializers.CharField(max_length=100, required=False)
            manzil = serializers.CharField(max_length=300, required=False, allow_blank=True)
            login = _login_maydoni(required=False)
            parol = serializers.CharField(min_length=8, max_length=128, required=False)

        ser = S(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        f = Filial.objects.select_for_update().select_related('salon').filter(id=pk).first()
        if not f:
            raise NotFound('Filial topilmadi.')
        if 'nomi' in d and Filial.objects.filter(salon=f.salon, nomi__iexact=d['nomi'].strip()).exclude(id=f.id).exists():
            return Response({'detail': 'Bunday nomli filial bor.'}, status=409)
        if 'login' in d and d['login'] != f.login and login_bandmi(d['login'], filial_id=f.id):
            return Response({'detail': 'Bu login band.'}, status=409)
        if 'login' in d and not f.parol and 'parol' not in d:
            return Response({'parol': ['Login berilganda parol ham kiritilsin.']}, status=400)
        for nom in ('nomi', 'manzil', 'login'):
            if nom in d:
                setattr(f, nom, d[nom].strip())
        if 'parol' in d:
            if not f.login:
                return Response({'login': ['Avval filialga login bering.']}, status=400)
            f.set_parol(d['parol'])
            jurnalga_yoz(f.salon, None, 'filial_paroli', f.nomi, '', f'platforma: {request.user.login}')
        f.save()
        return Response(platforma_filial_json(f))


class PlatformaChiqishView(PlatformaView):
    """FT-22.10: salon platformadan chiqdi (rahbarning yozma so'rovi bilan) yoki chiqish bekor qilindi."""

    def post(self, request, pk):
        s = Salon.objects.filter(id=pk).first()
        if not s:
            raise NotFound('Salon topilmadi.')
        try:
            s = arxiv.salon_chiqdi(s, str(request.data.get('izoh', ''))[:300])
        except arxiv.ArxivXatosi as e:
            return Response({'detail': str(e)}, status=409)
        return Response(salon_json(s))

    def delete(self, request, pk):
        s = Salon.objects.filter(id=pk).first()
        if not s:
            raise NotFound('Salon topilmadi.')
        try:
            s = arxiv.chiqishni_bekor_qilish(s)
        except arxiv.ArxivXatosi as e:
            return Response({'detail': str(e)}, status=409)
        return Response(salon_json(s))


class PlatformaArxivView(PlatformaView):
    """Chiqqan salon ma'lumotlari JSON arxiv sifatida (rahbarga topshirish uchun)."""

    def get(self, request, pk):
        s = Salon.objects.filter(id=pk).first()
        if not s:
            raise NotFound('Salon topilmadi.')
        try:
            malumot = arxiv.salon_arxivi(s)
        except arxiv.ArxivXatosi as e:
            return Response({'detail': str(e)}, status=409)
        javob = JsonResponse(malumot, json_dumps_params={'ensure_ascii': False, 'indent': 1})
        javob['Content-Disposition'] = f'attachment; filename="libosa-{s.login}-arxiv.json"'
        return javob


class PlatformaTolovView(PlatformaView):
    """Obuna to'lovini qo'lda belgilash (FT-22.9: 1-bosqichda avtomatik qabul yo'q)."""

    def post(self, request, pk):
        oylar = serializers.IntegerField(min_value=1, max_value=obuna.MAKS_OY).run_validation(request.data.get('oylar'))
        summa = request.data.get('summa')
        if summa is not None:
            summa = serializers.IntegerField(min_value=0, max_value=obuna.MAKS_SUMMA).run_validation(summa)
        kutilgan = obuna.BERILMAGAN
        if 'joriy' in request.data:  # (739) tugma bosilgan paytda ko'ringan muddat: ikkinchi bosish ikkinchi to'lov yozmasin
            kutilgan = serializers.DateField(allow_null=True).run_validation(request.data.get('joriy'))
        if not Salon.objects.filter(id=pk).exists():
            raise NotFound('Salon topilmadi.')
        try:
            obuna.tolov_qabul(pk, oylar, kim=request.user.login, summa=summa,  # tarixga yoziladi, muddat uzayadi
                              kutilgan_obuna=kutilgan)
        except obuna.ObunaXatosi as e:
            return Response({'detail': str(e)}, status=409)
        return Response(salon_json(Salon.objects.select_related('tarif').get(id=pk)))


class PlatformaSalonTolovlarView(PlatformaView):
    """Salonning obuna to'lovlari tarixi (kutayotgan so'rovlar ham), yangisi yuqorida."""

    def get(self, request, pk):
        if not Salon.objects.filter(id=pk).exists():
            raise NotFound('Salon topilmadi.')
        qs = ObunaTolovi.objects.filter(salon_id=pk).select_related('xodim').order_by('-id')[:50]
        return Response([obuna.tolov_json(t) for t in qs])


class PlatformaObunaTolovView(PlatformaView):
    """Bitta to'lov ustida amal: `qabul` (oylar), `rad`, `bekor`, `summa` (summa)."""

    def post(self, request, pk):
        class S(serializers.Serializer):
            amal = serializers.ChoiceField(choices=['qabul', 'rad', 'bekor', 'summa'])
            oylar = serializers.IntegerField(min_value=1, max_value=obuna.MAKS_OY, required=False)
            summa = serializers.IntegerField(min_value=0, max_value=obuna.MAKS_SUMMA, required=False)
        s = S(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        t = ObunaTolovi.objects.filter(id=pk).first()
        if not t:
            raise NotFound("To'lov topilmadi.")
        kim = request.user.login
        try:
            if d['amal'] == 'qabul':
                if 'oylar' not in d:
                    return Response({'detail': 'Oy sonini kiriting.'}, status=400)
                t = obuna.tolov_qabul(t.salon_id, d['oylar'], kim, tolov_id=t.id, summa=d.get('summa'))
            elif d['amal'] == 'rad':
                t = obuna.tolov_rad(t.id, kim)
            elif d['amal'] == 'bekor':
                t = obuna.tolov_bekor(t.id, kim)
            else:
                if 'summa' not in d:
                    return Response({'detail': 'Summani kiriting.'}, status=400)
                t = obuna.summa_ozgartir(t.id, d['summa'])
        except obuna.ObunaXatosi as e:
            return Response({'detail': str(e)}, status=409)
        return Response(obuna.tolov_json(ObunaTolovi.objects.select_related('xodim').get(id=t.id)))


class TarifYaratS(serializers.Serializer):
    nomi = serializers.CharField(max_length=100)
    oylik_narx = serializers.IntegerField(min_value=0)
    xodim_limit = serializers.IntegerField(min_value=1, max_value=50)
    filial_limit = serializers.IntegerField(min_value=1, max_value=10, default=1)
    brending = serializers.BooleanField(default=False)


class TarifTahrirS(serializers.Serializer):
    nomi = serializers.CharField(max_length=100, required=False)
    oylik_narx = serializers.IntegerField(min_value=0, required=False)
    xodim_limit = serializers.IntegerField(min_value=1, max_value=50, required=False)
    filial_limit = serializers.IntegerField(min_value=1, max_value=10, required=False)
    brending = serializers.BooleanField(required=False)
    faol = serializers.BooleanField(required=False)


def tarif_json(t):
    return {'id': t.id, 'nomi': t.nomi, 'oylik_narx': t.oylik_narx, 'xodim_limit': t.xodim_limit,
            'filial_limit': t.filial_limit, 'brending': t.brending, 'faol': t.faol}


class PlatformaTariflarView(PlatformaView):
    def get(self, request):
        return Response([{'id': t.id, 'nomi': t.nomi, 'oylik_narx': t.oylik_narx, 'xodim_limit': t.xodim_limit,
                          'filial_limit': t.filial_limit, 'brending': t.brending}
                         for t in Tarif.objects.filter(faol=True).annotate(n=Count('salonlar', filter=Q(salonlar__oquv=False, salonlar__chiqish_sanasi__isnull=True))).order_by('oylik_narx')])

    def post(self, request):
        ser = TarifYaratS(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            t = obuna.tarif_yarat(ser.validated_data)
        except obuna.ObunaXatosi as e:
            return Response({'detail': str(e)}, status=409)
        return Response({'id': t.id, 'nomi': t.nomi}, status=201)


class PlatformaTarifView(PlatformaView):
    """Tarifni o'zgartirish yoki yopish (obuna.tarif_tahrir)."""

    def patch(self, request, pk):
        ser = TarifTahrirS(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            t = obuna.tarif_tahrir(pk, ser.validated_data)
        except obuna.ObunaXatosi as e:
            return Response({'detail': str(e)}, status=404 if str(e) == 'Tarif topilmadi.' else 409)
        return Response(tarif_json(t))


def ariza_json(a):
    return {'id': a.id, 'tur': a.tur, 'ism': a.ism, 'telefon': a.telefon, 'salon_nomi': a.salon_nomi,
            'xabar': a.xabar, 'yaratilgan': a.yaratilgan, 'korilgan': a.korilgan}


class PlatformaArizalarView(PlatformaView):
    """Bosh sahifadan kelgan so'rovlar: avval ko'rilmaganlari."""

    def get(self, request):
        return Response([ariza_json(a) for a in Ariza.objects.all()])


class PlatformaArizaView(PlatformaView):
    def patch(self, request, pk):
        a = Ariza.objects.filter(id=pk).first()
        if not a:
            raise NotFound('So\'rov topilmadi.')
        if isinstance(request.data.get('korilgan'), bool):
            a.korilgan = request.data['korilgan']
            a.save(update_fields=['korilgan'])
        return Response(ariza_json(a))

    def delete(self, request, pk):
        Ariza.objects.filter(id=pk).delete()
        return Response(status=204)


def platforma_sozlama_json():
    """Platforma sozlamalari holati. Token **hech qachon** qaytarilmaydi — faqat qayerdan olinayotgani."""
    from apps.notify import telegram

    s = platforma_sozlama()
    return {
        'telegram_kiritilgan': bool(s.telegram_token),
        'telegram_bot_nomi': s.telegram_bot_nomi or settings.TELEGRAM_BOT_NAME,
        # 'panel' — egasi kiritgan token, 'env' — .env dagi zaxira, 'yoq' — bot umuman yoqilmagan
        'telegram_manba': 'panel' if s.telegram_token else ('env' if settings.TELEGRAM_BOT_TOKEN else 'yoq'),
        'telegram_ulangan': telegram.sozlangan(),
        'telegram_ega_ulangan': bool(s.telegram_chat_id),  # egasi botga ulanganmi (a'zo bo'lish so'rovlari shu chatga boradi)
    }


class PlatformaSozlamaSerializer(serializers.Serializer):
    telegram_token = serializers.RegexField(
        r'^(\d{5,20}:[A-Za-z0-9_-]{20,60})?$', required=False, allow_blank=True,
        error_messages={'invalid': "Bot tokeni «123456:ABC...» ko'rinishida bo'ladi (BotFather beradi)."})
    telegram_bot_nomi = serializers.RegexField(r'^@?[A-Za-z0-9_]{0,32}$', required=False, allow_blank=True)

    def validate_telegram_bot_nomi(self, v):
        return v.lstrip('@')


class PlatformaSozlamaView(PlatformaView):
    """Platforma darajasidagi sozlamalar (4.19) — hozircha Telegram boti.

    Butun platformaga **bitta** Libosa boti xizmat qiladi (FT-4.14): 100 salon o'z botini yuritsa, 100 ta
    jarayon navbat bilan bitta akkaunt limitidan foydalanardi. Tokenni shu yerdan faqat platforma egasi
    kiritadi; u bazada ochiq saqlanadi (serverning o'zi ishlatadi), lekin API orqali qaytarilmaydi.

    Saqlashdan oldin token Telegram'da tekshiriladi (`getMe`) — xato token bilan butun platforma botsiz
    qolib ketmasligi uchun. Bot nomi o'sha javobdan olinadi: egasi havola uchun @nom kiritib o'tirmaydi.
    """

    def get(self, request):
        return Response(platforma_sozlama_json())

    def patch(self, request):
        from apps.notify import telegram

        ser = PlatformaSozlamaSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        s = platforma_sozlama()
        if 'telegram_token' in d:
            token = (d['telegram_token'] or '').strip()
            if token and token != s.telegram_token:
                try:  # getMe: token haqiqiy va bot tirik ekanini tasdiqlaydi
                    nomi = telegram.tekshir(token).get('username', '')
                except telegram.TelegramXatosi as e:
                    return Response({'telegram_token': f'Token tekshirilmadi: {e}'}, status=400)
                s.telegram_token = token
                s.telegram_bot_nomi = nomi[:32]  # nomni botdan olamiz
            elif not token:
                s.telegram_token, s.telegram_bot_nomi = '', ''
        if 'telegram_bot_nomi' in d and d['telegram_bot_nomi']:  # qo'lda tuzatish uchun
            s.telegram_bot_nomi = d['telegram_bot_nomi'][:32]
        # faqat shu ikkisi: token tekshirilguncha saqlangan to'lov ma'lumoti yoki egasining ulanishi o'chib ketmasin (332)
        s.save(update_fields=['telegram_token', 'telegram_bot_nomi'])
        return Response(platforma_sozlama_json())


class PlatformaTelegramUlashView(PlatformaView):
    """Platforma egasini botga ulash: bir martalik kod (`/start <kod>`, 5 daqiqa) yoki ulanishni uzish (FT-4.14)."""

    def post(self, request):
        from apps.notify import telegram
        from apps.notify.services import platforma_ulash_kodi

        if not telegram.sozlangan():
            return Response({'detail': "Avval bot tokenini kiriting."}, status=400)
        kod = platforma_ulash_kodi()
        bot = telegram.bot_nomi()
        return Response({'kod': kod, 'havola': f'https://t.me/{bot}' if bot else None})

    def delete(self, request):
        s = platforma_sozlama()
        s.telegram_chat_id = None
        s.telegram_ulash_kod = ''
        s.telegram_ulash_tugaydi = None
        s.save(update_fields=['telegram_chat_id', 'telegram_ulash_kod', 'telegram_ulash_tugaydi'])
        return Response(platforma_sozlama_json())


class ElonS(serializers.Serializer):
    matn = serializers.CharField(max_length=1500)
    matn_ru = serializers.CharField(max_length=1500, required=False, allow_blank=True, default='')
    kimga = serializers.ChoiceField(choices=PlatformaElon.Kimga.choices, default=PlatformaElon.Kimga.RAHBAR)
    salon_id = serializers.IntegerField(required=False, allow_null=True, default=None)
    telegram = serializers.BooleanField(default=True)
    # ixtiyoriy rasm: brauzerda kichraytirilgan `data:image/...;base64,...` (Mini App ham JSON yuboradi)
    rasm = serializers.CharField(required=False, allow_blank=True, default='', max_length=3_000_000, trim_whitespace=False)


class PlatformaElonlarView(PlatformaView):
    """E'lonlar: ro'yxat (oxirgi 30 ta) va yangi e'lon yuborish (apps/tenants/elon.py)."""

    def get(self, request):
        return Response([elon.elon_json(e) for e in PlatformaElon.objects.select_related('salon')[:30]])

    def post(self, request):
        ser = ElonS(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            e, soni = elon.elon_yubor(ser.validated_data, kim=request.user.login)
        except elon.ElonXatosi as x:
            return Response({'detail': str(x)}, status=409)
        return Response({**elon.elon_json(e), 'oluvchilar': soni}, status=201)


class PlatformaElonView(PlatformaView):
    def delete(self, request, pk):
        try:
            elon.elon_ochir(pk)
        except elon.ElonXatosi as x:
            raise NotFound(str(x)) from x
        return Response(status=204)
