from django.conf import settings
from django.core import signing
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed

from .models import IshonchliQurilma, PlatformaAdmini, Salon, Xodim

DEVICE_SALT = 'weddy.device'
STAFF_SALT = 'weddy.staff'
PLATFORM_SALT = 'weddy.platform'


BOSHQA_FILIAL = "Siz boshqa filial xodimisiz: bu qurilmada ishlay olmaysiz."


def boshqa_filial_qurilmasimi(xodim, qurilma_filial_id):
    """Sotuvchi/kassir boshqa filial qurilmasidami (egasi, 2026-12-21: «har kim faqat o'z filialida ishlaydi»).
    Rahbar, filialsiz xodim va filialsiz qurilma — cheklanmaydi. `qurilma_filial_id` — faol filial yoki None."""
    oz = xodim.ish_filiali
    return bool(oz and qurilma_filial_id and qurilma_filial_id != oz)


def make_device_token(salon, qurilma):
    return signing.dumps({'s': salon.id, 'd': qurilma.id}, salt=DEVICE_SALT)


def _belgi(tuz, xesh):
    from django.utils.crypto import salted_hmac
    return salted_hmac(tuz, xesh or '').hexdigest()[:12]


def pin_belgisi(xodim):
    """PIN versiyasi belgisi: rahbar PIN ni tiklasa, eski PIN bilan ochilgan sessiyalar yopiladi. Xeshning o'zi tokenga
    tushmaydi (token imzolangan, lekin shifrlanmagan) — undan olingan HMAC qisqartmasi."""
    return _belgi('weddy.pin_belgisi', xodim.pin)


def make_staff_token(xodim, qurilma=None):
    """Xodim tokeni. Qurilma ko'rsatilsa, u ishonchli ro'yxatdan chiqarilganda sessiya ham yopiladi."""
    data = {'s': xodim.salon_id, 'x': xodim.id, 'p': pin_belgisi(xodim)}
    if qurilma is not None:
        data['d'] = qurilma.id
    return signing.dumps(data, salt=STAFF_SALT)


def qurilma_holati(token):
    """('ok' | 'kutilmoqda', salon, qurilma) yoki None (token yaroqsiz, qurilma o'chirilgan, salon bloklangan)."""
    try:
        data = signing.loads(token, salt=DEVICE_SALT)
        qurilma = IshonchliQurilma.objects.get(id=data['d'], salon_id=data['s'], faol=True)
        salon = Salon.objects.get(id=data['s'])
    except (signing.BadSignature, IshonchliQurilma.DoesNotExist, Salon.DoesNotExist, KeyError):
        return None
    if salon.holat == Salon.Holat.BLOKLANGAN:
        return None
    return ('ok' if qurilma.tasdiqlangan else 'kutilmoqda'), salon, qurilma


def read_device_token(token):
    """Ishonchli qurilma tokenini tekshiradi va (salon, qurilma) qaytaradi, aks holda None."""
    h = qurilma_holati(token)
    return (h[1], h[2]) if h and h[0] == 'ok' else None


class StaffTokenAuthentication(BaseAuthentication):
    """`Authorization: Bearer <xodim tokeni>`. request.user = Xodim, request.salon = Salon."""

    def authenticate_header(self, request):
        return 'Bearer'

    def authenticate(self, request):
        header = request.headers.get('Authorization', '')
        if not header.startswith('Bearer '):
            return None
        try:
            data = signing.loads(header[7:], salt=STAFF_SALT,
                                 max_age=settings.STAFF_TOKEN_MAX_AGE)
            xodim = Xodim.objects.select_related('salon', 'filial').get(
                id=data['x'], salon_id=data['s'], faol=True)
        except (signing.BadSignature, Xodim.DoesNotExist, KeyError):
            raise AuthenticationFailed('Sessiya tugagan, qayta kiring.')
        if xodim.salon.holat == Salon.Holat.BLOKLANGAN:
            raise AuthenticationFailed('Salon bloklangan.')
        # PIN tiklangan bo'lsa — eski sessiya yopiladi ('p' siz eski tokenlar muddati tugaguncha ishlayveradi)
        if 'p' in data and data['p'] != pin_belgisi(xodim):
            raise AuthenticationFailed('Sessiya tugagan, qayta kiring.')
        # Akademiya hostida faqat o'quv saloni, asosiy hostda faqat haqiqiy salon: o'quvchi manzilni adashtirib
        # haqiqiy ma'lumotni o'zgartira olmaydi, o'quv tokeni esa haqiqiy ilovada ishlamaydi.
        from apps.akademiya.host import akademiya_hostmi
        if xodim.salon.oquv != akademiya_hostmi(request):
            raise AuthenticationFailed('Sessiya tugagan, qayta kiring.')
        if 'd' in data:
            q = (IshonchliQurilma.objects.filter(id=data['d'], salon_id=data['s'], faol=True, tasdiqlangan=True)
                 .values_list('filial_id', 'filial__faol').first())
            if q is None:
                raise AuthenticationFailed("Qurilma ishonchli ro'yxatdan chiqarilgan.")
            # rahbar xodimni boshqa filialga o'tkazgan bo'lsa ham eski sessiya yopiladi
            if boshqa_filial_qurilmasimi(xodim, q[0] if q[1] else None):
                raise AuthenticationFailed(BOSHQA_FILIAL)
        xodim.salon.obunani_yangila()  # muddat o'tgan bo'lsa «faqat ko'rish»ga o'tadi (FT-22.8)
        request.salon = xodim.salon
        request.qurilma_id = data.get('d')  # filialni aniqlash uchun (views_filial.joriy_filial)
        return xodim, None


def make_platform_token(admin):
    # 'b' — parol belgisi: `platforma_admin` buyrug'i bilan parol almashsa, eski sessiyalar yopiladi
    return signing.dumps({'p': admin.id, 'b': _belgi('weddy.platforma_parol', admin.parol)}, salt=PLATFORM_SALT)


class PlatformTokenAuthentication(BaseAuthentication):
    """Platforma egasi tokeni. Xodim tokeni bilan aralashmaydi (boshqa tuz), ya'ni xodim bu API ga kira olmaydi."""

    def authenticate_header(self, request):
        return 'Bearer'

    def authenticate(self, request):
        header = request.headers.get('Authorization', '')
        if not header.startswith('Bearer '):
            return None
        try:
            data = signing.loads(header[7:], salt=PLATFORM_SALT, max_age=60 * 60 * 8)
            admin = PlatformaAdmini.objects.get(id=data['p'], faol=True)
        except (signing.BadSignature, PlatformaAdmini.DoesNotExist, KeyError):
            raise AuthenticationFailed('Sessiya tugagan, qayta kiring.')
        if 'b' in data and data['b'] != _belgi('weddy.platforma_parol', admin.parol):  # 'b' siz eskilari 8 soatda tugaydi
            raise AuthenticationFailed('Sessiya tugagan, qayta kiring.')
        return admin, None
