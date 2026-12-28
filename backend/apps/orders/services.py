from collections import Counter

from django.db import transaction
from django.db.models import Max
from django.utils import timezone

from apps.bookings.services import BandlikXatosi, aksessuar_bron_qilish, bron_qilish, qulfni_olish
from apps.catalog.models import Aksessuar, Libos

from apps.tenants.models import Salon, sozlama

from .models import Mijoz, Zakaz, ZakazAksessuar, ZakazPozitsiya, telefon_normal, telefon_sharti
from .pricing import mavsumiy_foiz, narx_hisobla


@transaction.atomic
def zakaz_yaratish(*, salon, xodim, telefon, olib_ketish, qaytarish, libos_idlari,
                   ustama_foiz=None, fio='', aksessuar_idlari=(), salonchi=None, manba=None, filial=None,
                   toy_sanasi=None, hujjat_tili='uz', garov_summa=0):
    """Zakazni saqlaydi: barcha liboslar band qilinadi yoki hech biri (FT-2.7, FT-3.4, FT-10.1).

    Zakaz avans kiritilmaguncha «vaqtinchalik bron» holatida bo'ladi (FT-2.5).
    `toy_sanasi` — ijara oralig'i ichida; mijoz kartasiga yoziladi (sana ko'chirilsa u ham ko'chadi).
    """
    from apps.catalog.services import tozalashni_yakunla
    tozalashni_yakunla(salon)  # bufer kuni o'tgan «tozalashda» liboslar bron qilinadigan bo'ladi
    if not libos_idlari:
        raise BandlikXatosi("Zakazga kamida bitta libos qo'shing.")
    if qaytarish < olib_ketish:  # bron yaratilishidan oldin: aks holda mijoz va raqam bekorga yaratilardi
        raise BandlikXatosi("Qaytarish sanasi olib ketishdan oldin bo'lishi mumkin emas.")
    if olib_ketish < timezone.localdate():  # sanani ko'chirishdagi qoida bilan bir xil
        raise BandlikXatosi("O'tgan sanaga zakaz ochib bo'lmaydi.")
    if toy_sanasi is not None and not olib_ketish <= toy_sanasi <= qaytarish:
        raise BandlikXatosi("To'y sanasi olib ketish va qaytarish kunlari oralig'ida bo'lishi kerak.")
    kiritilgan, telefon = telefon.strip(), telefon_normal(telefon)
    if not telefon:
        raise BandlikXatosi('Mijoz telefonini kiriting.')
    # Mijoz — filialniki (2026-12-22): shu filial yozuvi qidiriladi; boshqa filialdagi o'sha odam — alohida yozuv
    from .mijoz_filiali import mijoz_filiali_id, qora_royxatdami
    mfid = mijoz_filiali_id(salon, filial)
    shu_filial = Mijoz.objects.filter(salon=salon, filial_id=mfid) if mfid else Mijoz.objects.filter(salon=salon, filial__isnull=True)
    # Migratsiyada to'qnashgani uchun normallashtirilmay qolgan eski yozuv ham topilsin (qora ro'yxat chetlanmasin)
    eski = shu_filial.filter(telefon_sharti(kiritilgan)).exclude(telefon=telefon).order_by('id').first()  # har qanday yozilishi
    if eski and not shu_filial.filter(telefon=telefon).exists():
        telefon = eski.telefon
    # qora ro'yxat — rahbar qarori, butun salon bo'yicha: boshqa filialda qo'shilgan bo'lsa ham zakaz ochilmaydi
    if (qora := qora_royxatdami(salon, {telefon, kiritilgan})) is not None:
        raise BandlikXatosi(f"Mijoz qora ro'yxatda: {qora.qora_royxat_sabab or 'sabab ko\'rsatilmagan'}")
    # Takrorlangan aksessuar id — soni (masalan, 2 ta fata); har bir dona alohida band qilinadi (FT-4.2)
    aks_soni = Counter(aksessuar_idlari)
    aksessuarlar = {a.id: a for a in Aksessuar.objects.select_related('kategoriya')
                    .filter(salon=salon, id__in=aks_soni)}
    if len(aksessuarlar) != len(aks_soni):
        raise BandlikXatosi('Aksessuar topilmadi.')
    liboslar = list(Libos.objects.select_related('kategoriya')
                    .filter(salon=salon, id__in=libos_idlari))
    if len(liboslar) != len(set(libos_idlari)):
        raise BandlikXatosi('Libos topilmadi.')

    if salonchi is not None and salonchi.salon_id != salon.id:
        raise BandlikXatosi('Salonchi topilmadi.')
    # Yangi mijoz manbasi: salonchi tanlangan bo'lsa «salonchi», aks holda ko'rsatilgani (FT-8.2)
    yangi_manba = Mijoz.Manba.SALONCHI if salonchi is not None else (manba or Mijoz.Manba.BOSHQA)
    mijoz, _ = Mijoz.objects.get_or_create(salon=salon, filial_id=mfid, telefon=telefon,
                                           defaults={'fio': fio, 'manba': yangi_manba})
    if mijoz.qora_royxat:
        raise BandlikXatosi(f"Mijoz qora ro'yxatda: {mijoz.qora_royxat_sabab or 'sabab ko\'rsatilmagan'}")
    yangilandi = []
    if fio.strip() and not mijoz.fio:  # avval ismsiz yozilgan mijoz
        mijoz.fio = fio.strip()
        yangilandi.append('fio')
    if toy_sanasi is not None and mijoz.toy_sanasi != toy_sanasi:
        mijoz.toy_sanasi = toy_sanasi
        yangilandi.append('toy_sanasi')
    if yangilandi:
        mijoz.save(update_fields=yangilandi)

    # Salon ichida ketma-ket raqam. Salon qatori qulflanadi — bir vaqtda saqlagan ikki sotuvchidan biri
    # «raqam to'qnashdi» xatosini olmasin; (salon, raqam) noyob cheklovi yakuniy himoya.
    # `no_key` (328): salon qatoriga bog'langan yozuvlar (jurnal, to'lov, mijoz) bu qulfni kutmaydi — aks holda yangi zakaz va
    # boshqa qurilmadagi amal bir-birini kutib (deadlock), bittasi xato bilan yiqilardi
    Salon.objects.select_for_update(no_key=True).filter(id=salon.id).first()
    oxirgi = Zakaz.objects.filter(salon=salon).aggregate(m=Max('raqam'))['m'] or 0
    asosiy = (sum(l.ijara_narxi for l in liboslar)
              + sum(aksessuarlar[i].ijara_narxi * n for i, n in aks_soni.items()))
    if ustama_foiz is None:  # FT-15.2: mavsumiy ustama olib ketish kuniga qarab avtomatik
        ustama_foiz = mavsumiy_foiz(salon, olib_ketish)
    hisob = narx_hisobla(asosiy, ustama_foiz)
    soz = sozlama(salon)
    zakaz = Zakaz.objects.create(
        salon=salon, raqam=oxirgi + 1, mijoz=mijoz, sotuvchi=xodim, salonchi=salonchi, filial=filial,
        olib_ketish=olib_ketish, qaytarish=qaytarish, ustama_foiz=ustama_foiz,
        asosiy_narx=hisob['asosiy_narx'], ustama=hisob['ustama'],
        chegirma=hisob['chegirma'], jami=hisob['jami'],
        # QA-17 (b): bekor qilish qoidasi shu paytdagi sozlamadan qotiriladi (shartnoma shu qoida bilan chop etiladi)
        qaytarish_qoidasi=soz.qaytarish_qoidasi, qaytarish_asosi=soz.qaytarish_asosi, avans_foizi=soz.avans_foizi,
        hujjat_tili=hujjat_tili if hujjat_tili in ('uz', 'ru') else 'uz', garov_summa=max(0, int(garov_summa or 0)))
    # bir xil tartibda qulflanadi: ikki zakazda bir necha umumiy libos bo'lsa, bir-birini kutib qolmasin
    qulflangan = list(Libos.objects.select_for_update(no_key=True).filter(id__in=libos_idlari).order_by('id')
                      .values_list('filial_id', flat=True))
    # (755) filial qulfdan keyin qayta o'qiladi: zakaz filiali qulfsiz o'qilgan libosdan olingan — shu payt rahbar libosni
    # boshqa filialga ko'chirgan bo'lsa, zakaz eski filialda, libos yangisida qolib, zakaz filiali sotuvchisi libosni ko'rmasdi
    if filial is not None and any(f is not None and f != filial.id for f in qulflangan):
        raise BandlikXatosi("Libos shu payt boshqa filialga ko'chirildi. Sahifani yangilang.")
    for l in liboslar:
        ZakazPozitsiya.objects.create(salon=salon, zakaz=zakaz, libos=l, narx=l.ijara_narxi)  # garov — zakazning o'zida
        bron_qilish(salon=salon, libos=l, olib_ketish=olib_ketish, qaytarish=qaytarish,
                    xodim=xodim, zakaz=zakaz)
        qulfni_olish(l, xodim)
    for i, n in aks_soni.items():
        a = aksessuarlar[i]
        for dona in aksessuar_bron_qilish(salon=salon, aksessuar=a, soni=n, olib_ketish=olib_ketish,
                                          qaytarish=qaytarish, zakaz=zakaz):
            ZakazAksessuar.objects.create(salon=salon, zakaz=zakaz, dona=dona, narx=a.ijara_narxi)
    from apps.notify.services import yangi_zakaz_xabari
    transaction.on_commit(lambda: yangi_zakaz_xabari(zakaz))  # Telegramga: zakaz ma'lumoti chatda arxiv bo'lib qoladi
    return zakaz
