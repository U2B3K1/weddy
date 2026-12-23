from django.db import models

from apps.tenants.models import SalonModel


class Kategoriya(SalonModel):
    class Turi(models.TextChoices):
        LIBOS = 'libos', 'Libos'
        AKSESSUAR = 'aksessuar', 'Aksessuar'

    nomi = models.CharField(max_length=100)
    turi = models.CharField(max_length=12, choices=Turi.choices, default=Turi.LIBOS)
    tartib = models.PositiveSmallIntegerField(default=0)
    bufer_kun = models.PositiveSmallIntegerField(null=True, blank=True)  # FT-2.4

    class Meta:
        ordering = ['tartib', 'nomi']
        constraints = [
            models.UniqueConstraint(fields=['salon', 'nomi', 'turi'], name='kategoriya_salonda_noyob'),
        ]

    def __str__(self):
        return self.nomi


class YetkazibBeruvchi(SalonModel):
    """Libos qayerdan olingani. Qarz = undan olingan liboslar tannarxi − unga to'langan pul (`yetkazib.holati`)."""
    nomi = models.CharField(max_length=120)
    telefon = models.CharField(max_length=30, blank=True)
    izoh = models.CharField(max_length=300, blank=True)
    yaratilgan = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['nomi']
        constraints = [
            models.UniqueConstraint(fields=['salon', 'nomi'], name='yetkazib_beruvchi_salonda_noyob'),
        ]

    def __str__(self):
        return self.nomi


class YetkazibBeruvchiTolov(SalonModel):
    """Yetkazib beruvchiga to'langan pul (kassadan emas — rahbar o'zi to'laydi). Foydaga kirmaydi: libos — investitsiya."""
    yetkazib_beruvchi = models.ForeignKey(YetkazibBeruvchi, on_delete=models.CASCADE, related_name='tolovlar')
    sana = models.DateField()
    summa = models.PositiveIntegerField()
    izoh = models.CharField(max_length=300, blank=True)
    kiritgan = models.ForeignKey('tenants.Xodim', null=True, on_delete=models.SET_NULL, related_name='+')
    yaratilgan = models.DateTimeField(auto_now_add=True)
    # Xato to'lov o'chirilmaydi, bekor qilinadi (335): yozuv kim, qachon va nega bekor qilgani bilan qoladi, hisobga kirmaydi
    bekor_vaqti = models.DateTimeField(null=True, blank=True)
    bekor_qilgan = models.ForeignKey('tenants.Xodim', null=True, blank=True, on_delete=models.SET_NULL, related_name='+')
    bekor_sababi = models.CharField(max_length=300, blank=True)

    class Meta:
        ordering = ['-sana', '-id']


class Libos(SalonModel):
    class Holat(models.TextChoices):
        TASDIQ_KUTILMOQDA = 'tasdiq_kutilmoqda', 'Tasdiq kutilmoqda'
        BOSH = 'bosh', "Bo'sh"
        TOZALASHDA = 'tozalashda', 'Tozalashda'
        TAMIRDA = 'tamirda', "Ta'mirda"
        SOTILDI = 'sotildi', 'Sotildi'
        HISOBDAN_CHIQARILDI = 'hisobdan_chiqarildi', 'Hisobdan chiqarildi'
        ARXIV = 'arxiv', 'Arxiv'

    artikul = models.CharField(max_length=50)
    nomi = models.CharField(max_length=200)
    kategoriya = models.ForeignKey(Kategoriya, on_delete=models.PROTECT)
    olcham = models.CharField(max_length=20, blank=True)
    rang = models.CharField(max_length=50, blank=True)
    holat = models.CharField(max_length=24, choices=Holat.choices, default=Holat.BOSH)
    ijara_narxi = models.PositiveIntegerField(default=0)
    zalog = models.PositiveIntegerField(default=0)
    # Tannarx faqat rahbarga ko'rinadi (3-bo'lim, FT-3.5)
    tannarx = models.PositiveIntegerField(null=True, blank=True)
    bufer_kun = models.PositiveSmallIntegerField(null=True, blank=True)
    qoshgan = models.ForeignKey('tenants.Xodim', null=True, on_delete=models.SET_NULL, related_name='+')
    yaratilgan = models.DateTimeField(auto_now_add=True)
    filial = models.ForeignKey('tenants.Filial', null=True, blank=True, on_delete=models.SET_NULL, related_name='+')  # libos turgan joy
    yetkazib_beruvchi = models.ForeignKey(YetkazibBeruvchi, null=True, blank=True, on_delete=models.SET_NULL,
                                          related_name='liboslar')  # qayerdan olingan (faqat rahbarga ko'rinadi)
    # Raqamli manekin (4.5): fonsiz qatlam olingan rasm va sotuvchi to'g'rilagan joylashuv (FT-5.3).
    # x, y — kanvas eniga/bo'yiga nisbatan siljish (−1…1), kattalik — masshtab (1 = standart).
    manekin_rasm = models.ForeignKey('Rasm', null=True, blank=True, on_delete=models.SET_NULL, related_name='+')
    # Standart: libos qatlami kanvasni to'ldiradi, shuning uchun 80% ga kichraytirib yelkadan boshlanadigan qilib qo'yiladi
    manekin_x = models.FloatField(default=0)
    manekin_y = models.FloatField(default=0.08)
    manekin_kattalik = models.FloatField(default=0.8)
    # ko'plab qo'shilganda — qaysi to'plamdan (tasdiq ro'yxatida to'plam bo'yicha guruhlanadi, birdan tasdiqlanadi)
    toplam = models.ForeignKey('LibosToplami', null=True, blank=True, on_delete=models.SET_NULL, related_name='liboslar')
    sotilgan_narx = models.PositiveIntegerField(null=True, blank=True)  # «Sotildi» holatida — qanchaga (xarid hisobotiga)

    class Meta:
        ordering = ['artikul']
        constraints = [
            models.UniqueConstraint(fields=['salon', 'artikul'], name='artikul_salonda_noyob'),
        ]

    def samarali_bufer_kun(self, default=1):
        """Libos > kategoriya > standart (FT-2.4)."""
        if self.bufer_kun is not None:
            return self.bufer_kun
        if self.kategoriya.bufer_kun is not None:
            return self.kategoriya.bufer_kun
        return default

    def __str__(self):
        return f'{self.artikul} {self.nomi}'


class LibosToplami(SalonModel):
    """Bir safarda ko'plab qo'shilgan liboslar (egasi, 2026-12-11): kim, qachon, qaysi oraliq, qaysi yetkazib beruvchidan.
    Tasdiq ro'yxatida to'plam bitta qator bo'ladi — butun to'plam (yoki belgilangan qatorlar) birdan tasdiqlanadi yoki
    rad etiladi."""
    qoshgan = models.ForeignKey('tenants.Xodim', null=True, on_delete=models.SET_NULL, related_name='+')
    yaratilgan = models.DateTimeField(auto_now_add=True)
    kategoriya = models.ForeignKey(Kategoriya, null=True, on_delete=models.SET_NULL, related_name='+')
    yetkazib_beruvchi = models.ForeignKey(YetkazibBeruvchi, null=True, blank=True, on_delete=models.SET_NULL, related_name='+')
    birinchi = models.CharField(max_length=50, blank=True)
    oxirgi = models.CharField(max_length=50, blank=True)
    soni = models.PositiveIntegerField(default=0)
    # Xarid (egasi, 2026-12-11): «bir salondagi barcha liboslarni belgilangan narxga sotib olish» — qaysi libos qanchaligi
    # noma'lum, jami summa liboslarga ijara narxiga qarab bo'linadi; keyin «xarid o'zini oqladimi» hisoboti.
    # Xarid yopiq: keyin keltirilgan liboslar yangi xarid yoki bittalab qo'shiladi (eski xaridga tegilmaydi).
    nomi = models.CharField(max_length=120, blank=True)
    izoh = models.CharField(max_length=500, blank=True)
    sana = models.DateField(null=True, blank=True)
    jami_summa = models.PositiveBigIntegerField(null=True, blank=True)  # butun xarid uchun to'langan/kelishilgan summa
    tolandi = models.PositiveBigIntegerField(default=0)                 # xarid paytida yetkazib beruvchiga berilgani

    class Meta:
        ordering = ['-yaratilgan']

    def korinadigan_nom(self):
        return self.nomi or (f'{self.birinchi}–{self.oxirgi}' if self.birinchi and self.oxirgi != self.birinchi else self.birinchi) or f'#{self.id}'


def rasm_yoli(instance, filename):
    """Taxmin qilib bo'lmaydigan nom: boshqa salon fayl manzilini topa olmaydi (FT-22.4)."""
    import uuid
    return f'rasmlar/{instance.salon_id}/{uuid.uuid4().hex}.{filename.rsplit(".", 1)[-1]}'


class Rasm(SalonModel):
    """Libos rasmi: asl nusxa alohida saqlanadi, galereya va karta uchun avtomatik o'lchamlar (7.3)."""
    libos = models.ForeignKey(Libos, on_delete=models.CASCADE, related_name='rasmlar')
    asl = models.FileField(upload_to=rasm_yoli)
    katta = models.FileField(upload_to=rasm_yoli)    # 800 × 1200, 300 KB gacha
    kichik = models.FileField(upload_to=rasm_yoli)   # 300 × 450, 50 KB gacha
    fonsiz = models.FileField(upload_to=rasm_yoli, blank=True)  # manekin qatlami: 800 × 1200, shaffof fon, 400 KB gacha
    standart = models.BooleanField(default=True)     # False — «standart emas» belgisi rahbar ro'yxatida
    tartib = models.PositiveSmallIntegerField(default=0)
    yuklagan = models.ForeignKey('tenants.Xodim', null=True, on_delete=models.SET_NULL, related_name='+')
    yaratilgan = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['tartib', 'id']


class Aksessuar(SalonModel):
    """Aksessuar turi (masalan, «Fata Klassik»): faqat ijaraga beriladi, sotilmaydi (F3, FT-4.2).

    Har bir jismoniy dona `AksessuarDona` sifatida alohida raqamli yorliq bilan hisobga olinadi.
    """

    class Holat(models.TextChoices):
        TASDIQ_KUTILMOQDA = 'tasdiq_kutilmoqda', 'Tasdiq kutilmoqda'
        FAOL = 'faol', 'Faol'
        ARXIV = 'arxiv', 'Arxiv'

    nomi = models.CharField(max_length=200)
    kod = models.CharField(max_length=10)  # yorliq prefiksi: FT -> FT-01, FT-02
    kategoriya = models.ForeignKey(Kategoriya, on_delete=models.PROTECT)
    ijara_narxi = models.PositiveIntegerField(default=0)
    # bir dona xarid narxi (yangi partiya uchun standart); faqat rahbarga ko'rinadi. Qarz partiya narxidan hisoblanadi
    tannarx = models.PositiveIntegerField(null=True, blank=True)
    holat = models.CharField(max_length=20, choices=Holat.choices, default=Holat.FAOL)
    qoshgan = models.ForeignKey('tenants.Xodim', null=True, on_delete=models.SET_NULL, related_name='+')
    # Manekin qatlami (FT-5.2): fonsiz rasm va libos ustidagi standart joylashuvi
    manekin_rasm = models.FileField(upload_to=rasm_yoli, blank=True)
    manekin_x = models.FloatField(default=0)
    manekin_y = models.FloatField(default=0)
    manekin_kattalik = models.FloatField(default=1)
    # Katalog va yangi zakazdagi kartochka rasmi — libos rasmi kabi (oq fon, 2:3, WebP); bitta rasm yetadi
    rasm = models.FileField(upload_to=rasm_yoli, blank=True)         # 800 × 1200
    rasm_kichik = models.FileField(upload_to=rasm_yoli, blank=True)  # 300 × 450

    class Meta:
        ordering = ['nomi']
        constraints = [
            models.UniqueConstraint(fields=['salon', 'kod'], name='aksessuar_kodi_salonda_noyob'),
        ]

    def __str__(self):
        return self.nomi


class AksessuarDona(SalonModel):
    class Holat(models.TextChoices):
        BOSH = 'bosh', "Bo'sh"
        TAMIRDA = 'tamirda', "Ta'mirda"
        YOQOLGAN = 'yoqolgan', "Yo'qolgan"
        ARXIV = 'arxiv', 'Arxiv'

    aksessuar = models.ForeignKey(Aksessuar, on_delete=models.CASCADE, related_name='donalar')
    filial = models.ForeignKey('tenants.Filial', null=True, blank=True, on_delete=models.SET_NULL, related_name='+')  # dona turgan joy
    yorliq = models.CharField(max_length=20)
    holat = models.CharField(max_length=10, choices=Holat.choices, default=Holat.BOSH)

    class Meta:
        ordering = ['yorliq']
        constraints = [
            models.UniqueConstraint(fields=['salon', 'yorliq'], name='dona_yorligi_salonda_noyob'),
        ]

    def __str__(self):
        return self.yorliq


class AksessuarPartiya(SalonModel):
    """Bir martada qo'shilgan donalar: kimdan, nechta va bir donasi necha pulga olingani.

    Yetkazib beruvchi qarzi shundan hisoblanadi (soni × narx). Keyingi partiya boshqa narxda yoki boshqa yetkazib
    beruvchidan olinishi mumkin; aksessuar tannarxi o'zgartirilsa ham olingan partiyalar o'zgarmaydi.
    """
    aksessuar = models.ForeignKey(Aksessuar, on_delete=models.CASCADE, related_name='partiyalar')
    yetkazib_beruvchi = models.ForeignKey(YetkazibBeruvchi, null=True, blank=True, on_delete=models.SET_NULL,
                                          related_name='aksessuar_partiyalari')
    soni = models.PositiveIntegerField()
    narx = models.PositiveIntegerField(null=True, blank=True)  # bir dona; sotuvchi qo'shsa rahbar tasdig'igacha bo'sh
    sana = models.DateField()
    kiritgan = models.ForeignKey('tenants.Xodim', null=True, on_delete=models.SET_NULL, related_name='+')

    class Meta:
        ordering = ['sana', 'id']


class TamirYozuvi(SalonModel):
    """Ta'mir va moslash jurnali (FT-3.10): nima qilindi, kim qildi, narxi, libos necha kun ta'mirda turdi."""
    libos = models.ForeignKey(Libos, on_delete=models.CASCADE, related_name='tamirlar')
    ish_turi = models.CharField(max_length=300)
    kim = models.CharField(max_length=200, blank=True)  # usta yoki ustaxona
    boshlangan = models.DateField()
    tugagan = models.DateField(null=True, blank=True)
    narx = models.PositiveIntegerField(default=0)
    xarajat = models.OneToOneField('finance.Xarajat', null=True, blank=True, on_delete=models.SET_NULL,
                                   related_name='tamir')
    kiritgan = models.ForeignKey('tenants.Xodim', null=True, on_delete=models.SET_NULL, related_name='+')
    tugatgan = models.ForeignKey('tenants.Xodim', null=True, blank=True, on_delete=models.SET_NULL,
                                 related_name='+')

    class Meta:
        ordering = ['-boshlangan', '-id']
        constraints = [
            # bitta libosda bir vaqtda faqat bitta ochiq ta'mir
            models.UniqueConstraint(fields=['libos'], condition=models.Q(tugagan__isnull=True),
                                    name='libosda_bitta_ochiq_tamir'),
        ]

    def kunlar(self, bugun=None):
        """Libos ta'mirda turgan kunlar (ochiq bo'lsa bugungacha); shu kuni qaytsa ham kamida 1 kun."""
        from django.utils import timezone
        oxiri = self.tugagan or bugun or timezone.localdate()
        return max(1, (oxiri - self.boshlangan).days)


class DonaTamiri(SalonModel):
    """Aksessuar donasining ta'mir jurnali: nima qilindi, kim qildi, narxi, necha kun ta'mirda turdi."""
    dona = models.ForeignKey(AksessuarDona, on_delete=models.CASCADE, related_name='tamirlar')
    ish_turi = models.CharField(max_length=300)
    kim = models.CharField(max_length=200, blank=True)
    boshlangan = models.DateField()
    tugagan = models.DateField(null=True, blank=True)
    narx = models.PositiveIntegerField(default=0)
    xarajat = models.OneToOneField('finance.Xarajat', null=True, blank=True, on_delete=models.SET_NULL, related_name='dona_tamiri')
    kiritgan = models.ForeignKey('tenants.Xodim', null=True, on_delete=models.SET_NULL, related_name='+')
    tugatgan = models.ForeignKey('tenants.Xodim', null=True, blank=True, on_delete=models.SET_NULL, related_name='+')

    class Meta:
        ordering = ['-boshlangan', '-id']
        constraints = [
            models.UniqueConstraint(fields=['dona'], condition=models.Q(tugagan__isnull=True), name='donada_bitta_ochiq_tamir'),
        ]


class Sanoq(SalonModel):
    """Libos sanog'i: javondagi liboslar sanaladi va tizimdagi holat bilan solishtiriladi.
    «Salonda bo'lishi kerak edi, lekin yo'q» — zakazsiz berilgan yoki yo'qolgan libos."""
    filial = models.ForeignKey('tenants.Filial', null=True, blank=True, on_delete=models.PROTECT, related_name='+')
    boshlagan = models.ForeignKey('tenants.Xodim', on_delete=models.PROTECT, related_name='+')
    boshlangan = models.DateTimeField(auto_now_add=True)
    yakunlagan = models.ForeignKey('tenants.Xodim', null=True, blank=True, on_delete=models.PROTECT, related_name='+')
    yakunlangan = models.DateTimeField(null=True, blank=True)
    izoh = models.CharField(max_length=300, blank=True)
    # Yakunda yoziladi: salonda bo'lishi kerak edi / topildi / yo'q; mijozda bo'lishi kerak edi, lekin javonda
    kutilgan = models.PositiveIntegerField(default=0)
    topilgan = models.PositiveIntegerField(default=0)
    yoq = models.PositiveIntegerField(default=0)
    ortiqcha = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['-id']
        constraints = [
            # butun salon sanog'i bitta, har filialda bittadan (birgalikdagi taqiq — `sanoq_boshlash`)
            models.UniqueConstraint(fields=['salon'], condition=models.Q(yakunlangan__isnull=True, filial__isnull=True),
                                    name='salonda_bitta_ochiq_sanoq'),
            models.UniqueConstraint(fields=['salon', 'filial'], condition=models.Q(yakunlangan__isnull=True, filial__isnull=False),
                                    name='filialda_bitta_ochiq_sanoq'),
        ]


class SanoqQatori(SalonModel):
    class Joy(models.TextChoices):
        SALONDA = 'salonda', 'Salonda'
        MIJOZDA = 'mijozda', 'Mijozda'
        TAMIRDA = 'tamirda', "Ta'mirda"
        TOZALASHDA = 'tozalashda', 'Tozalashda'

    sanoq = models.ForeignKey(Sanoq, on_delete=models.CASCADE, related_name='qatorlar')
    # Qator yoki libos, yoki aksessuar donasi (yorliqli: FT-01) — bittasi to'ldiriladi
    libos = models.ForeignKey(Libos, null=True, blank=True, on_delete=models.CASCADE, related_name='+')
    dona = models.ForeignKey(AksessuarDona, null=True, blank=True, on_delete=models.CASCADE, related_name='+')
    joy = models.CharField(max_length=12, choices=Joy.choices)  # tizim bo'yicha qayerda bo'lishi kerak
    topildi = models.BooleanField(default=False)
    xodim = models.ForeignKey('tenants.Xodim', null=True, blank=True, on_delete=models.SET_NULL, related_name='+')
    vaqt = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['id']
        constraints = [
            models.UniqueConstraint(fields=['sanoq', 'libos'], condition=models.Q(libos__isnull=False),
                                    name='sanoqda_libos_bir_marta'),
            models.UniqueConstraint(fields=['sanoq', 'dona'], condition=models.Q(dona__isnull=False),
                                    name='sanoqda_dona_bir_marta'),
            models.CheckConstraint(condition=models.Q(libos__isnull=False, dona__isnull=True)
                                   | models.Q(libos__isnull=True, dona__isnull=False), name='sanoq_qatori_libos_yoki_dona'),
        ]

    @property
    def belgi(self):
        """Javondagi yorliq: libos artikuli yoki aksessuar donasi yorlig'i."""
        return self.libos.artikul if self.libos_id else self.dona.yorliq

    @property
    def nomi(self):
        return self.libos.nomi if self.libos_id else self.dona.aksessuar.nomi
