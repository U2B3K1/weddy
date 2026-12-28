import datetime
import uuid

from django.contrib.auth.hashers import check_password, make_password
from django.db import models
from django.utils import timezone


class Tarif(models.Model):
    """Obuna tarifi: xodimlar va filiallar soni bo'yicha limit (FT-22.8)."""
    nomi = models.CharField(max_length=100, unique=True)
    oylik_narx = models.PositiveIntegerField(default=0)
    xodim_limit = models.PositiveSmallIntegerField(default=10)
    filial_limit = models.PositiveSmallIntegerField(default=1)
    # O'z brendi (premium): salon o'z logosini qo'yadi va o'rnatiladigan dastur (PWA) ikonkasini tanlaydi — apps/tenants/brend.py.
    # Belgisiz tarifdagi salonlar dasturni Libosa logosi va ikonkasi bilan ishlatadi.
    brending = models.BooleanField(default=False)
    faol = models.BooleanField(default=True)

    def __str__(self):
        return self.nomi


class PlatformaAdmini(models.Model):
    """Platforma egasi: salonlarni ulaydi va obunani boshqaradi; salon ichidagi ma'lumotni ko'rmaydi (FT-22.5)."""
    login = models.CharField(max_length=64, unique=True)
    parol = models.CharField(max_length=128)
    ism = models.CharField(max_length=200, blank=True)
    faol = models.BooleanField(default=True)

    is_authenticated = True

    def set_parol(self, raw):
        self.parol = make_password(raw)

    def check_parol(self, raw):
        return check_password(raw, self.parol)


class Ariza(models.Model):
    """Bosh sahifadan qoldirilgan so'rov: salonni ulash («a'zo bo'lish») yoki oddiy xabar. Platforma egasi ko'radi."""
    class Tur(models.TextChoices):
        AZO = 'azo', "A'zo bo'lish"
        ALOQA = 'aloqa', "Bog'lanish"

    tur = models.CharField(max_length=8, choices=Tur.choices, default=Tur.AZO)
    ism = models.CharField(max_length=200)
    telefon = models.CharField(max_length=20)
    salon_nomi = models.CharField(max_length=200, blank=True)
    xabar = models.CharField(max_length=1000, blank=True)
    yaratilgan = models.DateTimeField(auto_now_add=True)
    korilgan = models.BooleanField(default=False)

    class Meta:
        ordering = ['korilgan', '-yaratilgan']


class PlatformaSozlama(models.Model):
    """Platforma darajasidagi umumiy sozlamalar (bitta qator).

    Telegram: butun platformaga **bitta** Libosa boti xizmat qiladi (FT-4.14) — har bir salon o'z botini
    yuritishi kerak emas (100 salon = 100 bot navbat bilan tinglanadi, BotFather ham akkauntga ~20 bot beradi).
    Tokenni platforma egasi panel orqali kiritadi; bo'sh bo'lsa `settings.TELEGRAM_BOT_TOKEN` (.env) ishlatiladi.

    Integratsiya kabi token bazada ochiq saqlanadi (serverning o'zi ishlatadi), lekin API orqali qaytarilmaydi
    va jurnalga yozilmaydi. Salon FK yo'q — shu sababli salon arxivi va o'chirishga tushmaydi (arxiv.py).
    """
    telegram_token = models.CharField(max_length=100, blank=True)
    telegram_bot_nomi = models.CharField(max_length=32, blank=True)
    # Platforma egasining botga ulangan Telegram akkaunti: a'zo bo'lish so'rovlari shu chatga boradi.
    telegram_chat_id = models.BigIntegerField(null=True, blank=True)
    # Egasini botga ulash uchun bir martalik kod (`/start <kod>`); muddati o'tgach yaroqsiz.
    telegram_ulash_kod = models.CharField(max_length=16, blank=True)
    telegram_ulash_tugaydi = models.DateTimeField(null=True, blank=True)
    oxirgi_zaxira = models.DateTimeField(null=True, blank=True)   # zaxira.sh egaga oxirgi marta nusxa yuborgan vaqt
    obuna_xabar_sana = models.DateField(null=True, blank=True)    # «obuna muddati yaqin» xabari kuniga bir marta
    # Obuna to'lovi qanday qilinadi (karta, telefon, izoh) — ega botda kiritadi, rahbarlar botdagi «To'lov»
    # bo'limida ko'radi. Erkin matn: to'lov usuli salonlarga qarab o'zgarmaydi, tuzilma shart emas.
    tolov_malumoti = models.TextField(blank=True)
    # Qo'llab-quvvatlash guruhi (mavzuli yopiq guruh, faqat ega va bot): har murojaatchiga alohida mavzu.
    # Bo'sh — murojaatlar avvalgidek eganing shaxsiy chatiga keladi. Ega guruhda `/murojaat_guruhi` yozib ulaydi.
    yordam_guruh_id = models.BigIntegerField(null=True, blank=True)
    # Qo'llab-quvvatlash agenti (DeepSeek yoki OpenAI): yoqilgan bo'lsa murojaatga bilim bazasidan javob taklif qiladi — tasdiq rejimi:
    # javob faqat ega «✅ Yuborish» ni bosgandan keyin ketadi. Ega `/agent` bilan yoqadi (`/agent_sinov` o'tgach).
    agent_yoqilgan = models.BooleanField(default=False)
    # Avtomatik rejim (egasi, 2026-11-27): bot javobni o'zi yuboradi, egaga nusxasi chiqadi; javob topilmasa foydalanuvchiga
    # «mutaxassisga yo'naltirdim» deydi. O'chiq — tasdiq rejimi (taklif «✅ Yuborish» bilan egaga).
    agent_avto = models.BooleanField(default=True)
    # Agent salon ma'lumotini o'qiy oladimi (docs/BOT_AGENT_TZ.md 8.7 — alohida o'chirgich; sukut bo'yicha o'chiq).
    # O'chiq bo'lsa hech bir asbob ishlamaydi (`notify/agent_asboblar.py`), bot bilim bazasidan javob berishda davom etadi.
    agent_asboblar = models.BooleanField(default=False)


def platforma_sozlama():
    """Platforma sozlamalari (bitta qator); hali yaratilmagan bo'lsa bo'sh holda yaratiladi."""
    return PlatformaSozlama.objects.get_or_create(id=1)[0]


class Salon(models.Model):
    class Holat(models.TextChoices):
        SINOV = 'sinov', 'Sinov'
        FAOL = 'faol', 'Faol'
        FAQAT_KORISH = 'faqat_korish', "Faqat ko'rish"
        BLOKLANGAN = 'bloklangan', 'Bloklangan'

    nomi = models.CharField(max_length=200)
    login = models.CharField(max_length=64, unique=True)
    parol = models.CharField(max_length=128)
    manzil = models.CharField(max_length=300, blank=True)
    rang = models.CharField(max_length=9, default='#8b5e83')
    # Shartnoma rekvizitlari (FT-22.6)
    yuridik_nom = models.CharField(max_length=200, blank=True)
    stir = models.CharField(max_length=20, blank=True)
    telefon = models.CharField(max_length=20, blank=True)
    holat = models.CharField(max_length=16, choices=Holat.choices, default=Holat.SINOV)
    yaratilgan = models.DateTimeField(auto_now_add=True)
    # Obuna (FT-22.8). Ikkala sana ham bo'sh bo'lsa muddat cheklanmagan (masalan, demo salon).
    tarif = models.ForeignKey(Tarif, null=True, blank=True, on_delete=models.SET_NULL, related_name='salonlar')
    sinov_tugaydi = models.DateField(null=True, blank=True)
    obuna_tugaydi = models.DateField(null=True, blank=True)
    # obuna muddatining asl kuni (egasi, 2026-12-24): 31.01 → 28.02 → 31.03 — qisqa oyda kesilgan sana keyingi oyga «siljimasin»
    obuna_kuni = models.PositiveSmallIntegerField(null=True, blank=True)
    rahbar_telefon = models.CharField(max_length=20, blank=True)
    oxirgi_kirish = models.DateTimeField(null=True, blank=True)
    boshlash_yopilgan = models.BooleanField(default=False)  # boshlash ro'yxati yashirilgan (FT-22.7)
    # Demo/ishtirokchi salonlar uchun: yoqilgan bo'lsa yangi qurilmalar rahbar ruxsatisiz darhol ishonchli bo'ladi
    # (FT-22.2 ni chetlab o'tadi — faqat demo_ezaz kabi sinov salonlarida yoqiladi).
    qurilma_avto_tasdiq = models.BooleanField(default=False)
    # Akademiyaning o'quv saloni (apps/akademiya): har o'quvchiga bittadan, faqat akademiya hostidan ochiladi.
    # Tashqi xabar yubormaydi, platforma ro'yxati va kunlik buyruqlarga kirmaydi; salon logini bilan kirib bo'lmaydi.
    oquv = models.BooleanField(default=False, db_index=True)
    # Platformadan chiqish (FT-22.10): shu kundan 90 kun o'tgach ma'lumotlar o'chiriladi
    chiqish_sanasi = models.DateField(null=True, blank=True)
    chiqish_izohi = models.CharField(max_length=300, blank=True)
    # O'z brendi (tarif.brending, apps/tenants/brend.py). ilova_kalit — dastur manifestining ochiq manzili
    # (/api/pwa/manifest/<kalit>/): raqamli id o'rniga, salonlar ro'yxatini tartib bilan terib bo'lmasin.
    ilova_kalit = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    logo = models.FileField(upload_to='brend/logo/', blank=True)   # PNG, shaffoflik saqlanadi, 512 px gacha
    ilova_nomi = models.CharField(max_length=24, blank=True)        # telefon ekranida ikonka ostidagi nom; bo'sh — salon nomi
    IKONKA_FONLARI = ('toq', 'tilla', 'oq', 'libosa')               # 'libosa' — logo bo'lsa ham standart Libosa ikonkasi
    ikonka_fon = models.CharField(max_length=8, default='toq')
    brend_versiya = models.PositiveIntegerField(default=0)          # ikonkalar qayta yasalganda oshadi (fayl nomida)
    # Premium: rasmi yo'q libos va aksessuarning standart rasmi (bo'sh — Libosa belgisi yoki salon logosi) va kirish
    # ekrani («Kim kirmoqda?», PIN) foni (bo'sh — saroy zali). WebP, brend.py da kichraytiriladi
    standart_rasm = models.FileField(upload_to='brend/standart/', blank=True)
    kirish_fon = models.FileField(upload_to='brend/fon/', blank=True)
    # Premium (egasi, 2026-12-11): brend rangi (tilla o'rniga asosiy rang, #RRGGBB; qolgan tuslar frontendda hisoblanadi —
    # brendRang.js) va sarlavha shrifti (brend.SHRIFTLAR kaliti). Bo'sh — Libosa standarti (tilla, Manrope)
    brend_rang = models.CharField(max_length=7, blank=True)
    brend_shrift = models.CharField(max_length=24, blank=True)

    def set_parol(self, raw):
        self.parol = make_password(raw)

    def check_parol(self, raw):
        return check_password(raw, self.parol)

    def obuna_muddati(self):
        """To'langan (yoki sinov) davrning oxirgi kuni; cheklanmagan bo'lsa None."""
        sanalar = [d for d in (self.sinov_tugaydi, self.obuna_tugaydi) if d]
        return max(sanalar) if sanalar else None

    def obuna_holati(self, bugun=None):
        """Sanalarga ko'ra holat (FT-22.8): sinov -> faol -> faqat ko'rish.

        Egasi (2026-12-24): muddat tugagach qo'shimcha (ogohlantirish) davr yo'q — tugash kuni oxirgi ish kuni,
        ertasidan «faqat ko'rish». Ogohlantirish muddatdan oldin beriladi (3 kun; bot_menyu.OBUNA_ESLATMA_KUNLARI).
        Bloklangan salonga tegilmaydi. Qaytadi: (holat, None) — ikkinchi qiymat eski chaqiruvlar uchun.
        """
        if self.holat == self.Holat.BLOKLANGAN:
            return self.holat, None
        muddat = self.obuna_muddati()
        if muddat is None:
            return self.holat, None
        bugun = bugun or timezone.localdate()
        if bugun <= muddat:
            sinovda = self.obuna_tugaydi is None  # hali birorta to'lov qilinmagan
            return (self.Holat.SINOV if sinovda else self.Holat.FAOL), None
        return self.Holat.FAQAT_KORISH, None

    def obunani_yangila(self):
        """Holatni sanalarga moslaydi; o'zgargan bo'lsa saqlaydi. (holat, qolgan_kun) qaytaradi."""
        holat, qolgan = self.obuna_holati()
        if holat != self.holat:
            self.holat = holat
            self.save(update_fields=['holat'])
        return holat, qolgan

    def __str__(self):
        return self.nomi


class SalonModel(models.Model):
    """Barcha salon ma'lumotlari uchun asos: salon identifikatori majburiy (FT-22.4)."""
    salon = models.ForeignKey(Salon, on_delete=models.PROTECT, related_name='+')

    class Meta:
        abstract = True


def avatar_yoli(instance, filename):
    return f'avatarlar/{instance.salon_id}/{uuid.uuid4().hex}.webp'


class Xodim(SalonModel):
    class Rol(models.TextChoices):
        RAHBAR = 'rahbar', 'Rahbar'
        SOTUVCHI = 'sotuvchi', 'Sotuvchi'
        KASSIR = 'kassir', 'Kassir'

    ism = models.CharField(max_length=200)
    telefon = models.CharField(max_length=20, blank=True)
    rol = models.CharField(max_length=16, choices=Rol.choices, default=Rol.SOTUVCHI)
    pin = models.CharField(max_length=128)
    faol = models.BooleanField(default=True)
    xato_urinish = models.PositiveSmallIntegerField(default=0)
    bloklangan_gacha = models.DateTimeField(null=True, blank=True)
    telegram_id = models.BigIntegerField(null=True, blank=True)  # botga ulangan akkaunt (4.14)
    # Xodim botda o'zi o'chirib qo'ygan xabar guruhlari (apps/notify/services.py XABAR_GURUHLARI kalitlari)
    bot_ochirilgan = models.JSONField(default=list, blank=True)
    # Botdagi «Sozlamalar»: jamlanma soati, eslatma soati, tinch vaqt, maxfiylik (apps/notify/services.py bot_soz)
    bot_sozlama = models.JSONField(default=dict, blank=True)
    rasm = models.FileField(upload_to=avatar_yoli, blank=True)  # profil rasmi: 256×256 WebP (kirish ekrani va shapka)
    # Xodim ishlaydigan filial (rahbar belgilaydi). Kirish ekranida avval qurilma filiali xodimlari chiqadi; bo'sh — barcha
    # filiallarda. Zakaz, kassa va xarajat baribir QURILMA filialiga yoziladi — savdo qayerda bo'lsa, o'sha yerda hisoblanadi.
    filial = models.ForeignKey('Filial', null=True, blank=True, on_delete=models.SET_NULL, related_name='xodimlar')
    # Ilova tili — har bir xodim o'zi tanlaydi (docs/TIL_TZ.md). Bo'sh — qurilmada tanlangan til (kirish ekranidagi
    # tanlagich yoki ruscha bosh sahifa); o'zbekcha — asosiy til va zaxira.
    class Til(models.TextChoices):
        UZ = 'uz', "O'zbekcha"
        RU = 'ru', 'Русский'
    til = models.CharField(max_length=2, choices=Til.choices, blank=True, default='')

    is_authenticated = True  # DRF uchun

    def set_pin(self, raw):
        self.pin = make_password(raw)

    def check_pin(self, raw):
        return check_password(raw, self.pin)

    @property
    def bloklangan(self):
        return bool(self.bloklangan_gacha and self.bloklangan_gacha > timezone.now())

    @property
    def ish_filiali(self):
        """Xodim cheklangan filial id si: filialga biriktirilgan va filial faol bo'lsa (rahbar — None, hammasi). Filial
        o'chirilsa xodim «barcha filiallarda» bo'ladi — kirish ekrani va `joriy_filial` bilan bir xil ta'rif."""
        if self.rol == self.Rol.RAHBAR or not self.filial_id or not self.filial.faol:
            return None
        return self.filial_id

    def __str__(self):
        return self.ism


class Filial(SalonModel):
    """Salon filiali (F1). Soni tarifdagi `filial_limit` bilan cheklanadi (FT-22.8)."""
    nomi = models.CharField(max_length=100)
    manzil = models.CharField(max_length=300, blank=True)
    faol = models.BooleanField(default=True)
    # Filialning o'z logini (egasi, 2026-12-21: «har filial login paroli alohida, platforma egasi beradi»). Shu login
    # bilan kirgan qurilma shu filialga qotiriladi. Salon loginlari bilan bitta nomlar to'plami — `login_bandmi`.
    login = models.CharField(max_length=64, unique=True, null=True, blank=True)
    parol = models.CharField(max_length=128, blank=True)

    class Meta:
        ordering = ['nomi']

    def __str__(self):
        return self.nomi

    def set_parol(self, raw):
        self.parol = make_password(raw)

    def check_parol(self, raw):
        return bool(self.parol) and check_password(raw, self.parol)


def login_bandmi(login, salon_id=None, filial_id=None):
    """Login salon yoki filial loginlari orasida bandmi (kirish ekrani bitta: ikkalasi bir maydondan qidiriladi)."""
    return (Salon.objects.filter(login=login).exclude(id=salon_id).exists()
            or Filial.objects.filter(login=login).exclude(id=filial_id).exists())


class IshonchliQurilma(SalonModel):
    """Salon logini kiritilgan qurilma. Salonning birinchi qurilmasi darhol ishonchli; keyingilari rahbar
    ruxsat bermaguncha kutadi (FT-22.2)."""
    nomi = models.CharField(max_length=100)
    qoshilgan = models.DateTimeField(auto_now_add=True)
    faol = models.BooleanField(default=True)
    tasdiqlangan = models.BooleanField(default=True)
    tasdiqlagan = models.ForeignKey('Xodim', null=True, blank=True, on_delete=models.SET_NULL, related_name='+')
    oxirgi_kirish = models.DateTimeField(null=True, blank=True)
    # Brauzer aytgan model: «Samsung SM-T505 · Android 13 · Chrome 130» — rahbar qurilmalarni ajratishi uchun
    modeli = models.CharField(max_length=200, blank=True)
    # Telegram orqali tasdiqlash: deep link tokenining sha256 xeshi (tokenning o'zi saqlanmaydi) va muddati
    tg_token = models.CharField(max_length=64, blank=True, db_index=True)
    tg_token_tugaydi = models.DateTimeField(null=True, blank=True)
    # Rahbar shu qurilmani Telegramdan tasdiqlagan payt: shu kirishda PIN dan keyin ikkinchi kod so'ralmaydi
    tg_tasdiqlangan = models.DateTimeField(null=True, blank=True)
    # Rahbar shu qurilmada Telegram bilan oxirgi marta tasdiqlangan/faol bo'lgan payt: faol bo'lmagan 3 kundan
    # keyingina Telegram qayta so'raladi (har kirishda surilib turadi)
    rahbar_faol = models.DateTimeField(null=True, blank=True)
    rahbar_faol_xodim = models.ForeignKey('Xodim', null=True, blank=True, on_delete=models.SET_NULL, related_name='+')
    # Qurilma (planshet) qaysi filialda turadi: yangi zakaz va libos shu filialga yoziladi
    filial = models.ForeignKey(Filial, null=True, blank=True, on_delete=models.SET_NULL, related_name='qurilmalar')
    # Filial logini bilan kirgan qurilma: filiali qotirilgan, rahbar uni boshqa filialga o'tkaza olmaydi
    filial_logini = models.BooleanField(default=False)


class YordamRuxsati(SalonModel):
    """Salon rahbari platforma egasiga bergan muddatli ko'rish ruxsati (FT-22.5).

    Funksiya 2026-12-10 da egasi qarori bilan olib tashlandi (ekran ham, API ham yo'q). Jadval eski yozuvlar uchun qoldi."""
    bergan = models.ForeignKey('Xodim', null=True, on_delete=models.SET_NULL, related_name='+')
    boshlangan = models.DateTimeField(auto_now_add=True)
    tugaydi = models.DateTimeField()
    bekor_qilingan = models.BooleanField(default=False)

    @classmethod
    def amaldagi(cls, salon):
        return cls.objects.filter(salon=salon, bekor_qilingan=False, tugaydi__gt=timezone.now()).first()


class Jurnal(SalonModel):
    """Muhim harakatlar jurnali: kim, qachon, nima o'zgardi (3-bo'lim, FT-3.7, FT-3.8)."""
    xodim = models.ForeignKey(Xodim, null=True, on_delete=models.SET_NULL, related_name='+')
    harakat = models.CharField(max_length=40)
    obyekt = models.CharField(max_length=100)
    eski = models.CharField(max_length=300, blank=True)
    yangi = models.CharField(max_length=300, blank=True)
    vaqt = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-vaqt', '-id']


def jurnalga_yoz(salon, xodim, harakat, obyekt, eski='', yangi=''):
    # (624) bo'sh qiymat «None» so'zi bo'lib yozilmasin — jurnal uni «—» ko'rsatadi
    eski, yangi = ('' if v is None else v for v in (eski, yangi))
    return Jurnal.objects.create(salon=salon, xodim=xodim, harakat=harakat, obyekt=str(obyekt)[:100],
                                 eski=str(eski)[:300], yangi=str(yangi)[:300])  # uzun qiymat (masalan, shartnoma bandlari) kesiladi


def standart_qaytarish_qoidasi():
    # (olib ketishgacha qolgan kun, avansdan qaytariladigan %), kattasidan kichigiga (FT-17.4)
    return [[30, 100], [7, 50], [0, 0]]


class SalonSozlamalari(models.Model):
    """Admin panel sozlamalari (4.16). 1-bosqichda oltita sozlama ochiq; qolganlari standart qiymatda qotirilgan."""
    salon = models.OneToOneField(Salon, on_delete=models.CASCADE, related_name='sozlamalar')
    bufer_kun = models.PositiveSmallIntegerField(default=1)                 # tozalash uchun (FT-2.4)
    vaqtinchalik_bron_soat = models.PositiveSmallIntegerField(default=24)   # FT-2.5
    zalog_pul = models.BooleanField(default=True)                           # FT-7.1
    zalog_hujjat = models.BooleanField(default=True)
    zalog_tillo = models.BooleanField(default=True)
    kechikish_jarimasi = models.BooleanField(default=False)                 # FT-9.3
    kechikish_kunlik_summa = models.PositiveIntegerField(default=0)
    qaytarish_qoidasi = models.JSONField(default=standart_qaytarish_qoidasi)  # FT-17.4
    # Qoida nimaga qo'llanadi: faqat avansga (oldindan to'langan qoldiq to'liq qaytadi) yoki hamma to'langan summaga
    qaytarish_asosi = models.CharField(max_length=10, choices=[('avans', 'Avans'), ('tolangan', "To'langan summa")],
                                       default='avans')
    # C-21: avans nima — bo'sh: avans sifatida olingan to'lov to'liq avans; son (1–100): zakaz jamining shu foizigacha
    # bo'lgan qism avans, ortig'i «oldindan to'lov» — bekor qilishda to'liq qaytariladi (qaytarish_asosi='avans' bo'lsa)
    avans_foizi = models.PositiveSmallIntegerField(null=True, blank=True)  # 1–100 (API tekshiradi)
    libos_tasdigi = models.BooleanField(default=True)                       # FT-3.6; 2026-11-10 dan ta'sir qilmaydi — sotuvchi qo'shgani doim tasdiqqa (tannarxsiz libos katalogga chiqmaydi)
    # Promokodlar (4.18); 3-bosqich sozlamalari
    promokod_tasdiqsiz = models.BooleanField(default=True)        # o'chirilsa promokod ham rahbar tasdig'iga boradi (FT-21.7)
    promokod_chegirma_birga = models.BooleanField(default=False)  # promokod ustiga qo'shimcha chegirma (FT-11.6)
    salonchi_kodlari = models.BooleanField(default=True)          # FT-21.8
    mavsumiy_narx = models.BooleanField(default=False)            # FT-15.2: qoidalar orders.MavsumiyNarx da
    sotuvchi_bonusi = models.BooleanField(default=False)          # FT-15.1
    bonus_foiz = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    primerka = models.BooleanField(default=False)                 # FT-2.8; sozlamada ko'rsatilmaydi (kerak emas)
    mijoz_bahosi = models.BooleanField(default=False)             # FT-9.5; sozlamada ko'rsatilmaydi (kerak emas)
    # 4.16 ning qolgan sozlamalari
    qulf_daqiqa = models.PositiveSmallIntegerField(default=15)    # libosni qulflash vaqti (FT-2.7)
    sotuvchi_libos_qoshadi = models.BooleanField(default=True)    # libos qo'shish huquqi: ikkalasi / faqat rahbar
    qoplamagan_royxat = models.BooleanField(default=True)         # FT-15.3
    qoplamagan_kun = models.PositiveSmallIntegerField(default=60)
    # Oylik tushum rejasi (so'm): Dashboard va kunlik hisobotda «rejaning necha foizi bajarildi». 0 — reja qo'yilmagan
    oylik_reja = models.PositiveBigIntegerField(default=0)
    kunlik_hisobot = models.BooleanField(default=True)            # FT-15.5
    kunlik_hisobot_vaqti = models.TimeField(default=datetime.time(21, 0))
    promokodlar_bolimi = models.BooleanField(default=True)        # 4.18
    manekin = models.BooleanField(default=False)                  # 4.5 raqamli manekin (ixtiyoriy; standart — o'chirilgan: oddiy rasm yetadi)
    # Shartnoma shabloni (4.16): avtomatik bandlardan keyin chiqadigan salonning o'z bandlari [{sarlavha, matn}]
    shartnoma_bandlari = models.JSONField(default=list, blank=True)
    # ESKIRGAN (2026-12-22): kassa har filialda doim alohida, maydon o'qilmaydi — migratsiyasiz qoldirilgan (FT-12.7)
    filial_kassasi = models.BooleanField(default=False)
    # Kim pul qabul qiladi: «sotuvchi» — har sotuvchi o'z naqd hisobiga javob beradi (smena oxirida topshiradi);
    # «kassir» — sotuvchi faqat zakaz oladi, pulni kassir (yoki rahbar) qabul qiladi, xuddi restoranda stol yopilgandek
    kassa_rejimi = models.CharField(max_length=10, choices=[('sotuvchi', "Sotuvchi o'zi kassir"), ('kassir', 'Alohida kassir')],
                                    default='sotuvchi')
    sms_eslatma = models.BooleanField(default=False)  # mijozga SMS: ertaga olib ketish / qaytarish
    # Har to'lovdan keyin mijozga SMS kvitansiya: xodim kamroq yozsa yoki boshqa usul bilan yozsa mijoz darhol biladi
    sms_kvitansiya = models.BooleanField(default=False)
    # Naqdsiz pul nazorati (kerak bo'lmasa o'chiriladi): o'tkazmani rahbar «keldi» deb tasdiqlaydi; terminal to'lovi
    # bo'lgan smena terminal sverkasi summasisiz yopilmaydi
    # 2026-11-11: standart o'chiq — kassa POS kabi rahbarni kutmasdan ishlaydi; nazorat xohlagan salon o'zi yoqadi
    otkazma_tasdigi = models.BooleanField(default=False)
    # Qaytarish kuni «Qaytarildi» deb qabul qilinmagan libos haqida shu vaqtdan keyin eslatma (salon yopilishidan oldin)
    qaytarish_tekshiruv_vaqti = models.TimeField(default=datetime.time(18, 0))
    terminal_sverkasi = models.BooleanField(default=True)
    # Kun yopiladigan soat (335): shu paytda ochiq qolgan smenani tizim o'zi yopadi; oy ham shu soatda yopiladi (finance/avtomatik.py)
    kun_yopish_vaqti = models.TimeField(default=datetime.time(0, 0))
    # Oylar o'zi yopila boshlagani haqida rahbarga birinchi aytilgan kun: eski ochiq oylar shundan 5 kun keyin yopiladi
    oy_yopish_boshlandi = models.DateField(null=True, blank=True)
    # Libos artikuli: prefiks + raqam (L-0001). Avto yoqilsa, bo'sh qoldirilgan artikulga keyingi raqam beriladi
    artikul_prefiks = models.CharField(max_length=10, blank=True, default='')
    artikul_avto = models.BooleanField(default=False)
    artikul_boshlanish = models.PositiveIntegerField(default=1)
    artikul_xona = models.PositiveSmallIntegerField(default=4)  # raqam necha xonali: 4 → 0001

    def zalog_turlari(self):
        return [t for t, yoq in (('pul', self.zalog_pul), ('hujjat', self.zalog_hujjat),
                                 ('tillo', self.zalog_tillo)) if yoq]


def sozlama(salon):
    """Salon sozlamalari; hali yaratilmagan bo'lsa standart qiymatlar bilan yaratiladi."""
    s, _ = SalonSozlamalari.objects.get_or_create(salon_id=salon.id if hasattr(salon, 'id') else salon)
    return s


class Integratsiya(models.Model):
    """Salonning tashqi xizmatlari (admin panel → «Integratsiyalar»). Hammasi ixtiyoriy: bo'sh bo'lsa tizim ularsiz ishlaydi.

    Eskiz paroli bazada ochiq saqlanadi (serverning o'zi ishlatishi kerak), lekin API orqali qaytarilmaydi,
    jurnalga va salon arxiviga yozilmaydi.

    Telegram endi bu yerda emas: butun platformaga bitta bot xizmat qiladi — `PlatformaSozlama`.
    """
    salon = models.OneToOneField(Salon, on_delete=models.CASCADE, related_name='integratsiya')
    # SMS (Eskiz.uz): salonning o'z hisobi; bo'sh bo'lsa platforma hisobi (.env)
    eskiz_email = models.CharField(max_length=200, blank=True)
    eskiz_parol = models.CharField(max_length=200, blank=True)
    eskiz_from = models.CharField(max_length=20, blank=True)
    sms_shablon_olib_ketish = models.CharField(max_length=300, blank=True)  # bo'sh — standart shablon
    sms_shablon_qaytarish = models.CharField(max_length=300, blank=True)
    # To'lov havolalari (Click, Payme): faqat ochiq identifikatorlar
    click_service_id = models.CharField(max_length=12, blank=True)
    click_merchant_id = models.CharField(max_length=12, blank=True)
    payme_merchant_id = models.CharField(max_length=32, blank=True)
    # Manekin: fonni ajratish sezgirligi (FT-5.6). 2026-12-04 dan Sozlamada ko'rsatilmaydi (egasi: «kerak emas») —
    # saqlangan qiymat (standart 38) ishlayveradi
    manekin_fon_farqi = models.PositiveSmallIntegerField(default=38)
    instagram = models.CharField(max_length=200, blank=True)  # salon Instagram'i — 2026-12-04 dan ilovada ko'rsatilmaydi
    # Fiskal chek eslatmasi — 2026-12-04 dan ilovada chiqmaydi va sozlanmaydi (egasi: «kerak emas»); maydonlar eski
    # ma'lumot uchun qoldi
    fiskal_eslatma = models.BooleanField(default=False)
    fiskal_izoh = models.CharField(max_length=300, blank=True)


def integratsiya(salon):
    """Salon integratsiya sozlamalari (birinchi murojaatda bo'sh holda yaratiladi)."""
    salon_id = getattr(salon, 'id', salon)
    return Integratsiya.objects.get_or_create(salon_id=salon_id)[0]


class KirishUrinishi(models.Model):
    """Salon/platforma loginidagi xato urinish. Bloklash akkaunt emas, IP bo'yicha (`apps.tenants.cheklov`):
    loginni bilgan begona odam xato parol terib salonni kirolmaydigan qilib qo'ya olmasin."""
    tur = models.CharField(max_length=20)  # 'salon' | 'platforma' | 'admin' | 'qurilma_pin'
    login = models.CharField(max_length=150)
    ip = models.GenericIPAddressField()
    vaqt = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        indexes = [models.Index(fields=['ip', 'vaqt']), models.Index(fields=['ip', 'tur', 'login', 'vaqt']),
                   models.Index(fields=['tur', 'login', 'vaqt'])]


class ObunaTolovi(models.Model):
    """Salonning platformaga obuna to'lovi: so'rov → egasining qarori (apps/tenants/obuna.py).

    Qator o'chirilmaydi. Chek fayli serverda saqlanmaydi — faqat Telegramdagi `file_id` (bot qayta yubora oladi).
    """
    class Holat(models.TextChoices):
        KUTILMOQDA = 'kutilmoqda', 'Kutilmoqda'
        QABUL = 'qabul', 'Qabul qilingan'
        RAD = 'rad', 'Rad etilgan'
        BEKOR = 'bekor', 'Bekor qilingan'

    class Manba(models.TextChoices):
        PANEL = 'panel', 'Panel'
        BOT = 'bot', 'Bot'

    salon = models.ForeignKey(Salon, on_delete=models.CASCADE, related_name='obuna_tolovlari')
    yaratilgan = models.DateTimeField(auto_now_add=True)
    holat = models.CharField(max_length=12, choices=Holat.choices, default=Holat.KUTILMOQDA)
    manba = models.CharField(max_length=8, choices=Manba.choices, default=Manba.PANEL)
    xodim = models.ForeignKey('Xodim', null=True, blank=True, on_delete=models.SET_NULL, related_name='+')  # bildirgan rahbar
    chek_fayl = models.CharField(max_length=200, blank=True)
    chek_tur = models.CharField(max_length=10, blank=True)  # photo | document
    izoh = models.CharField(max_length=300, blank=True)
    oylar = models.PositiveSmallIntegerField(default=0)
    summa = models.PositiveBigIntegerField(default=0)
    # Qabul qilingandagi `Salon.obuna_tugaydi`: oldingi (bekor qilinsa shunga qaytadi) va yangi qiymat
    eski_obuna = models.DateField(null=True, blank=True)
    eski_kun = models.PositiveSmallIntegerField(null=True, blank=True)  # bekor qilinsa salonning asl kuni qaytadi
    yangi_obuna = models.DateField(null=True, blank=True)
    qaror_vaqt = models.DateTimeField(null=True, blank=True)
    qaror_kim = models.CharField(max_length=64, blank=True)
    bekor_vaqt = models.DateTimeField(null=True, blank=True)
    bekor_kim = models.CharField(max_length=64, blank=True)
    # Rahbar yangi tarif uchun to'lagan bo'lsa — so'ralgan tarif. Qabul qilinganda salon shu tarifga o'tadi va muddat
    # bugundan yangidan boshlanadi (eski tarifning qolgan kunlari kuyadi). Bekor qilinsa — `eski_tarif` ga qaytadi.
    tarif = models.ForeignKey(Tarif, null=True, blank=True, on_delete=models.SET_NULL, related_name='+')
    tarif_almashdi = models.BooleanField(default=False)
    eski_tarif = models.ForeignKey(Tarif, null=True, blank=True, on_delete=models.SET_NULL, related_name='+')

    class Meta:
        indexes = [models.Index(fields=['salon', 'holat'])]


class PlatformaElon(models.Model):
    """Platforma egasining salonlarga e'loni (yangilik): xodimlar qo'ng'iroqchasida ko'rinadi va (tanlansa) Telegram botga
    ketadi (apps/tenants/elon.py). `salon` bo'sh — barcha ishlayotgan salonlarga."""

    class Kimga(models.TextChoices):
        RAHBAR = 'rahbar', 'Rahbarlarga'
        HAMMA = 'hamma', 'Hamma xodimlarga'

    matn = models.TextField()
    matn_ru = models.TextField(blank=True)  # ruscha tanlagan xodimlarga; bo'sh — o'zbekchasi
    kimga = models.CharField(max_length=8, choices=Kimga.choices, default=Kimga.RAHBAR)
    salon = models.ForeignKey(Salon, null=True, blank=True, on_delete=models.CASCADE, related_name='+')
    telegram = models.BooleanField(default=True)
    telegram_soni = models.PositiveIntegerField(default=0)  # navbatga qo'yilgan Telegram xabarlari (bot ulangan xodimlar)
    rasm = models.ImageField(upload_to='elon/', blank=True)  # ixtiyoriy: Telegramda matn rasm ostida keladi (egasi, 2026-12-11)
    yaratilgan = models.DateTimeField(auto_now_add=True)
    kim = models.CharField(max_length=64, blank=True)

    class Meta:
        ordering = ['-id']
