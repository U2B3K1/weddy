"""Nazorat eslatmalari: unutilgan tasdiqlar va libos sanog'i.

Tezkor qismi (topshiriq, o'tkazma) — Telegram bot jarayonida daqiqada bir (`tezkor_eslatmalar`): ikkita kichik so'rov,
faqat tasdiq kutayotgan yozuvlar (qisman indeks). Qaytarilmagan liboslar — soatlik cron (`eslatmalarni_yuborish`).
Libos sanog'i eslatilmaydi: rahbar o'zi istalgan vaqtda o'tkazadi (foydalanuvchi qarori, 2026-11-01).
Har eslatma bir marta yoziladi (`kalit`), shuning uchun qayta-qayta ishga tushsa ham takrorlanmaydi.
"""
from datetime import time, timedelta

from django.utils import timezone

from apps.notify.services import rahbarlarga, som, xabar_yoz
from apps.tenants.models import Salon, Xodim

from .models import KassaTopshirish, Tolov

TOPSHIRIQ_KUTISH = timedelta(minutes=2)    # qabul qiluvchiga qayta eslatma
TOPSHIRIQ_RAHBARGA = timedelta(minutes=15)  # shundan keyin ham tasdiqlanmasa — rahbarga
# Qaytmagan libos tekshiruvi soatlik cron'da (har soat boshida, oxirgisi 23:00). Rahbar 23:30 kabi vaqt tanlasa shart hech
# qachon bajarilmay, eslatma umuman ketmasdi ((366) egizagi) — shunday vaqt oxirgi ishga tushishga tushadi
OXIRGI_ISHGA_TUSHISH = time(23, 0)
OTKAZMA_KUTISH = timedelta(minutes=2)  # mijoz hali salonda bo'lganida bilish kerak: pul kelmasa undan so'raladi


def _yozilgan(kalitlar):
    """Shu kalitli eslatmalar allaqachon yozilganmi — har daqiqada qayta INSERT urinib ko'rmaslik uchun."""
    from apps.notify.models import Xabar
    return set(Xabar.objects.filter(kalit__in=kalitlar).values_list('kalit', flat=True)) if kalitlar else set()


def _topshiriqlar(hozir):
    soni = 0
    royxat = list(KassaTopshirish.objects.filter(holat=KassaTopshirish.Holat.KUTILMOQDA, yaratilgan__lte=hozir - TOPSHIRIQ_KUTISH)
                  .filter(salon__oquv=False).exclude(salon__holat=Salon.Holat.BLOKLANGAN).select_related('kimdan', 'kimga', 'salon'))
    bor = _yozilgan([f'kt_eslatma:{t.id}' for t in royxat] + [f'kt_rahbar:{t.id}' for t in royxat])
    for t in royxat:
        if f'kt_eslatma:{t.id}' in bor and (t.rahbarga or f'kt_rahbar:{t.id}' in bor):
            continue
        tugmalar = [[{'text': f'✅ {som(t.summa)} qabul qildim', 'callback_data': f'kt:{t.id}:q'},
                     {'text': '✏️ Boshqa summa', 'callback_data': f'kt:{t.id}:b'}]]
        soni += bool(xabar_yoz(t.kimga, 'kassa_topshirish', f"⏰ Eslatma: {t.kimdan.ism} sizga {som(t.summa)} topshirgan — "
                               f"hali tasdiqlamadingiz. Sanab, tasdiqlang.", tugmalar, kalit=f'kt_eslatma:{t.id}'))
        # rahbarning o'zi qabul qiluvchi bo'lsa, yuqoridagi eslatma yetadi
        if not t.rahbarga and t.yaratilgan <= hozir - TOPSHIRIQ_RAHBARGA:
            soni += len([x for x in rahbarlarga(t.salon, 'kassa_topshirish_kutilmoqda',
                                                f"{t.kimdan.ism} {som(t.summa)}ni {t.kimga.ism}ga topshirgan, lekin "
                                                f"{t.kimga.ism} 15 daqiqadan beri tasdiqlamayapti.", kalit=f'kt_rahbar:{t.id}',
                                                # qabul qiluvchi rahbarning o'zi bo'lsa — u haqida o'ziga emas (742)
                                                ozidan_tashqari=t.kimga) if x])
    return soni


def _otkazmalar(hozir):
    soni = 0
    royxat = list(Tolov.objects.filter(tasdiq=Tolov.Tasdiq.KUTILMOQDA, vaqt__lte=hozir - OTKAZMA_KUTISH)
                  .filter(salon__oquv=False).exclude(salon__holat=Salon.Holat.BLOKLANGAN).select_related('salon', 'xodim', 'zakaz'))
    bor = _yozilgan([f'ot_eslatma:{t.id}' for t in royxat])
    for t in royxat:
        if f'ot_eslatma:{t.id}' in bor:
            continue
        from .services import otkazma_tugmalari
        tugmalar = otkazma_tugmalari(t)
        z = f' (zakaz #{t.zakaz.raqam})' if t.zakaz_id else ''
        soni += len([x for x in rahbarlarga(t.salon, 'otkazma_tasdiq',
                                            f"⏰ Eslatma: {t.get_usul_display()} {som(t.summa)}{z}, qabul qildi {t.xodim.ism} — "
                                            f"hisobingizga keldimi? Hali tasdiqlanmagan.", tugmalar, kalit=f'ot_eslatma:{t.id}') if x])
    return soni


def _qaytmagan_liboslar(hozir):
    """Qaytarish kuni kelgan (yoki o'tgan), lekin «Qaytarildi» deb qabul qilinmagan libos: kechqurun libosni bergan
    sotuvchiga va rahbarga. Libos qaytgan bo'lsa — tizimda qabul qilinmagan; qaytmagan bo'lsa — mijoz bilan bog'lanish kerak.
    Vaqt — salon sozlamasidagi `qaytarish_tekshiruv_vaqti` (standart 18:00)."""
    from apps.orders.models import Zakaz
    from apps.tenants.models import sozlama

    mahalliy = timezone.localtime(hozir)
    bugun = mahalliy.date()
    vaqtlar = {}  # salon -> (tekshiruv vaqti keldimi, tekshiriladigan kun)
    qattiqlar = {}  # salon -> bir nechta filialmi
    soni = 0
    for z in (Zakaz.objects.filter(holat=Zakaz.Holat.BERILDI, qaytarish__lte=bugun)
              .filter(salon__oquv=False).exclude(salon__holat=Salon.Holat.BLOKLANGAN).select_related('salon', 'mijoz', 'sotuvchi')
              .prefetch_related('pozitsiyalar__libos')):
        if z.salon_id not in vaqtlar:
            vaqt = min(sozlama(z.salon).qaytarish_tekshiruv_vaqti, OXIRGI_ISHGA_TUSHISH)
            # (717) tushgacha tanlangan vaqt (01:00 — salon yopilgandan keyin) o'tgan kunni tekshiradi, kun yopish soati kabi:
            # avval shu kuni qaytishi kerak, hali vaqti bor libos ham «qaytarilishi kerak edi» deb chiqardi
            vaqtlar[z.salon_id] = (mahalliy.time() >= vaqt, bugun - timedelta(days=1) if vaqt < time(12, 0) else bugun)
        keldi, tekshir = vaqtlar[z.salon_id]
        if not keldi or z.qaytarish > tekshir:
            continue
        kun = (tekshir - z.qaytarish).days
        liboslar = ', '.join(f'{p.libos.artikul} {p.libos.nomi}' for p in z.pozitsiyalar.all())
        # ichma-ich f-satr andozaga tushmaydi — holat alohida (ruscha xodimga navbatda o'giriladi, notify/til.py)
        holat = (f'{kun} kun kechikmoqda' if kun else
                 'bugun qaytarilishi kerak edi' if tekshir == bugun else 'kecha qaytarilishi kerak edi')
        # « — » — libos nomi va holat orasida aniq chegara (ikkalasi qiymat: bo'shliq bilan andoza ularni ajrata olmaydi)
        matn = (f"⏰ Zakaz #{z.raqam} · {z.mijoz.fio or 'mijoz'} ({z.mijoz.telefon}): {liboslar} — "
                f"{holat}, lekin «Qaytarildi» deb qabul qilinmagan.\n"
                f"Libos qaytgan bo'lsa — tizimda qabul qiling; qaytmagan bo'lsa — mijoz bilan bog'laning.")
        kalit = f'qaytmadi:{z.id}:{bugun}'
        if z.sotuvchi and z.sotuvchi.faol and z.sotuvchi.rol != Xodim.Rol.RAHBAR:
            # filiallar mustaqil: boshqa filialga o'tgan sotuvchiga eski filial mijozi yozilmaydi (eslatma va primerka kabi)
            from apps.notify.management.commands.eslatmalarni_yuborish import _boshqa_filial
            from apps.tenants.filial_biriktirish import bir_nechta_filial
            if z.salon_id not in qattiqlar:
                qattiqlar[z.salon_id] = bir_nechta_filial(z.salon)
            if not _boshqa_filial(z.sotuvchi, z.filial_id, qattiqlar[z.salon_id]):
                soni += bool(xabar_yoz(z.sotuvchi, 'libos_qaytmadi', matn, kalit=kalit))
        soni += len([x for x in rahbarlarga(z.salon, 'libos_qaytmadi', matn, kalit=kalit) if x])
    return soni


def tezkor_eslatmalar(hozir=None):
    """Topshiriq va o'tkazma eslatmalari (bot jarayonida daqiqada bir). Yozilgan eslatmalar soni."""
    hozir = hozir or timezone.now()
    return _topshiriqlar(hozir) + _otkazmalar(hozir)


def nazorat_eslatmalari(hozir=None):
    """Hammasi (soatlik cron; bot ishlamay qolsa ham tezkorlari shu yerda yoziladi). Yozilgan eslatmalar soni."""
    hozir = hozir or timezone.now()
    return tezkor_eslatmalar(hozir) + _qaytmagan_liboslar(hozir)


def dashbord_nazorati(salon, bugun=None, kun=7, filial=None):
    """Rahbar dashbordi uchun egasining uch savoli, oxirgi `kun` kun bo'yicha: kassada kamomad bormi (kim, qancha),
    nima diqqat talab qiladi (tasdiqlanmagan topshiriq va o'tkazma, kelmagan o'tkazma, terminal farqi), liboslar joyidami.
    `filial` (id) berilsa — faqat shu filial kassasi, to'lovlari va sanog'i (rahbar yuqori paneldagi filtri, 2026-12-22:
    avval Chilonzor tanlansa ham butun salon kamomadi va sanog'i chiqardi). Qo'ng'iroqcha butun salon bo'yicha so'raydi."""
    from apps.finance.reports import tolov_filiali
    sf = {'filial_id': filial} if filial else {}
    from apps.catalog.models import Sanoq

    from .avtomatik import keyingi_sanoqlar
    from .models import Smena
    bugun = bugun or timezone.localdate()
    dan = bugun - timedelta(days=kun - 1)
    kamomad = {}  # xodim id -> [ism, jami] (faqat manfiy farqlar)
    terminal = 0
    # Qo'ng'iroqchadagi «Kassa farqi» ham shu ro'yxatdan (egasi, 2026-12-05): oxirgi `kun` kunda yopilgan, farqi bor smenalar,
    # yangisi birinchi. Avval faqat oxirgi yopilgan smena muddatsiz ko'rsatilardi — ertasi kuni farqsiz yopilgan smena kamomadni
    # yashirardi, smena yopilmasa esa ogohlantirish cheksiz turardi.
    farqlar = []
    # yopilgan kuni bo'yicha: ko'p kun ochiq qolgan smena (8-noyabrda ochilib 1-dekabrda yopilgan) farqi ham chiqsin
    for s in Smena.objects.filter(salon=salon, yopilgan__date__range=(dan, bugun), **sf).order_by('-yopilgan'):
        if s.farq:
            farqlar.append({'sana': s.sana, 'yopilgan': timezone.localdate(s.yopilgan), 'farq': s.farq})
        terminal += s.terminal_farq or 0
    # O'zi yopilgan smena (335) pulini keyingi ochuvchi sanaydi — o'sha farq ham shu ro'yxatda
    avto = list(Smena.objects.filter(salon=salon, avtomatik=True, yopilgan__date__range=(dan, bugun), **sf))
    sanoqlar = keyingi_sanoqlar(salon, avto)
    avto_kam = 0  # o'zi yopilgan smenalarning ertalab chiqqan kamomadi: aniq bir xodimniki emas
    for sid, k in sanoqlar.items():
        if k['farq']:
            avto_kam += min(k['farq'], 0)
            s = next(x for x in avto if x.id == sid)
            farqlar.append({'sana': s.sana, 'yopilgan': timezone.localdate(s.yopilgan), 'farq': k['farq']})
    farqlar.sort(key=lambda x: x['yopilgan'], reverse=True)
    from .services import topshirish_farqlari
    for i in topshirish_farqlari(salon, dan, bugun):
        if filial and i.smena.filial_id != filial:
            continue
        if i.xodim_farqi and i.xodim_farqi < 0:
            kamomad.setdefault(i.xodim_id, [i.xodim.ism, 0])[1] += i.xodim_farqi
    from apps.finance.services import rad_xarajatlar
    rad = rad_xarajatlar(salon, dan, bugun, filial)  # rahbar rad etgan kassa xarajati — kiritgan xodim kamomadi
    for x in Xodim.objects.filter(id__in=rad):
        kamomad.setdefault(x.id, [x.ism, 0])[1] -= rad[x.id][1]
    kelmadi = Tolov.objects.filter(tolov_filiali(filial), salon=salon, tasdiq=Tolov.Tasdiq.KELMADI, tasdiq_vaqti__date__range=(dan, bugun))
    oxirgi = Sanoq.objects.filter(salon=salon, yakunlangan__isnull=False, **sf).order_by('-yakunlangan').first()
    return {
        'kun': kun,
        'kamomad': sum(v for _, v in kamomad.values()) + avto_kam, 'avto_kamomad': avto_kam,
        'sanalmagan': len(avto) - len(sanoqlar),  # o'zi yopilgan, puli hali sanalmagan smenalar: «farq yo'q» deyilmaydi (335)
        'kamomad_xodimlar': [{'ism': ism, 'summa': v} for ism, v in sorted(kamomad.values(), key=lambda x: x[1])],
        'terminal_farq': terminal,
        'kassa_farqlari': farqlar,  # sana — smena ochilgan kun (Smenalar tarixidagidek), yopilgan — farq chiqqan kun
        'topshiriqlar': KassaTopshirish.objects.filter(salon=salon, holat=KassaTopshirish.Holat.KUTILMOQDA, **({'smena__filial_id': filial} if filial else {})).count(),
        'otkazmalar': Tolov.objects.filter(tolov_filiali(filial), salon=salon, tasdiq=Tolov.Tasdiq.KUTILMOQDA).count(),
        'kelmadi_soni': kelmadi.count(), 'kelmadi_summa': sum(t.summa for t in kelmadi),
        'sanoq': {'kun_oldin': (bugun - timezone.localdate(oxirgi.yakunlangan)).days, 'yoq': oxirgi.yoq,
                  'ortiqcha': oxirgi.ortiqcha, 'kutilgan': oxirgi.kutilgan} if oxirgi else None,
    }
