from django.contrib.postgres.constraints import ExclusionConstraint
from django.contrib.postgres.fields import DateRangeField, RangeOperators
from django.db import models
from django.utils import timezone

from apps.catalog.models import Libos
from apps.tenants.models import SalonModel

# Libos/dona salonga qaytgan zakaz holatlari (orders.Zakaz.Holat qiymatlari; import aylanasiz). Bunday zakazning broni bandlik
# uchun (bufer — tozalash kunlari) saqlanadi, lekin libosni arxivga/sotilganga o'tkazishni yoki donani ta'mirga berishni to'smaydi.
YAKUNLANGAN_ZAKAZ = ('qaytarildi', 'yopildi', 'bekor')


def _tugamagan():
    return models.Q(oraliq__endswith__gt=timezone.localdate()) | models.Q(zakaz__holat='berildi')


class Bron(SalonModel):
    """Libosning sana oralig'ida bandligi.

    `oraliq` = olib ketish sanasi ... qaytarish sanasi + bufer kunlar (ikkala chegara ham kiradi).
    Ikki marta bronning yakuniy himoyasi — bazadagi ExclusionConstraint (7-bo'lim, FT-2.7).
    """

    class Turi(models.TextChoices):
        VAQTINCHALIK = 'vaqtinchalik', 'Vaqtinchalik'
        MUSTAHKAM = 'mustahkam', 'Mustahkam'

    libos = models.ForeignKey(Libos, on_delete=models.PROTECT, related_name='bronlar')
    oraliq = DateRangeField()
    turi = models.CharField(max_length=14, choices=Turi.choices, default=Turi.VAQTINCHALIK)
    muddati = models.DateTimeField(null=True, blank=True)  # vaqtinchalik bron tugash vaqti (FT-2.5)
    zakaz = models.ForeignKey('orders.Zakaz', null=True, blank=True, on_delete=models.CASCADE,
                              related_name='bronlar')
    yaratgan = models.ForeignKey('tenants.Xodim', null=True, on_delete=models.SET_NULL, related_name='+')
    yaratilgan = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            ExclusionConstraint(
                name='ikki_marta_bron_yoq',
                expressions=[('libos', RangeOperators.EQUAL), ('oraliq', RangeOperators.OVERLAPS)],
            ),
        ]

    @classmethod
    def faol(cls):
        """Muddati o'tmagan bronlar (tugagan vaqtinchalik bronlar hisobga olinmaydi)."""
        return cls.objects.exclude(turi=cls.Turi.VAQTINCHALIK, muddati__lt=timezone.now())

    @classmethod
    def kelgusi(cls):
        """Hali tugamagan faol bronlar (libos sotilish/arxivga o'tishini to'sadi). Erta qaytarilgan/yopilgan zakazning
        qolgan kunlari kelgusi emas — libos allaqachon salonda. Kechikkan («Berildi») zakaznikisi esa muddati tugasa ham
        faol: libos hali mijozda (331)."""
        return cls.faol().filter(_tugamagan()).exclude(zakaz__holat__in=YAKUNLANGAN_ZAKAZ)


class LibosQulfi(SalonModel):
    """Zakazga qo'shilayotgan libos 15 daqiqaga boshqa sotuvchidan yashiriladi (FT-2.7)."""
    libos = models.ForeignKey(Libos, on_delete=models.CASCADE, related_name='qulflar')
    oraliq = DateRangeField()
    xodim = models.ForeignKey('tenants.Xodim', on_delete=models.CASCADE, related_name='+')
    tugaydi = models.DateTimeField()


class AksessuarBron(SalonModel):
    """Aksessuar donasining sana oralig'ida bandligi; libos broni kabi bazadagi cheklov bilan himoyalangan."""
    dona = models.ForeignKey('catalog.AksessuarDona', on_delete=models.CASCADE, related_name='bronlar')
    oraliq = DateRangeField()
    turi = models.CharField(max_length=14, choices=Bron.Turi.choices, default=Bron.Turi.VAQTINCHALIK)
    muddati = models.DateTimeField(null=True, blank=True)
    zakaz = models.ForeignKey('orders.Zakaz', null=True, blank=True, on_delete=models.CASCADE,
                              related_name='aksessuar_bronlari')
    yaratilgan = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            ExclusionConstraint(
                name='aksessuar_ikki_marta_bron_yoq',
                expressions=[('dona', RangeOperators.EQUAL), ('oraliq', RangeOperators.OVERLAPS)],
            ),
        ]

    @classmethod
    def faol(cls):
        return cls.objects.exclude(turi=Bron.Turi.VAQTINCHALIK, muddati__lt=timezone.now())

    @classmethod
    def kelgusi(cls):
        """Hali tugamagan faol bronlar. Qaytarilgan zakazning bronlari o'chirilmaydi — ular donani abadiy
        «bronlari bor» qilib to'smasligi uchun o'tib ketganlari va yakunlangan zakaznikilari hisobga olinmaydi (kechikkan zakazniki — olinadi: dona hali mijozda)."""
        return cls.faol().filter(_tugamagan()).exclude(zakaz__holat__in=YAKUNLANGAN_ZAKAZ)
