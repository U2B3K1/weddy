"""Kunning o'zi yopilishi (egasi, 2026-12-14: «boshqa tizimlarda kun, oy avtomatik yopiladi», soatini rahbar belgilaydi, standart
00:00). Yopilmay qolgan smenani tizim yopish soatida yopadi: hisobdagi qoldiq yoziladi, lekin pul sanalmagan bo'ladi — «farq yo'q»
deb ko'rsatilmaydi. Ertalab smenani ochgan xodim seyfni sanaganda farq chiqadi (`smena_ochish`) va rahbarga aytiladi.

Bot jarayoni daqiqada bir, soatlik cron ham chaqiradi. Vaqt «hozir 00:00 mi?» deb emas, smena ochilgandan keyingi birinchi yopish
soati o'tganmi deb tekshiriladi: server bir muddat ishlamagan bo'lsa ham kechikib yopiladi.
"""
import datetime
import logging

from django.db import transaction
from django.db.models import Max
from django.utils import timezone

from apps.tenants.models import Salon, jurnalga_yoz, sozlama

from .models import KassaTopshirish, Smena, SmenaIshtirokchi

log = logging.getLogger(__name__)


def yopish_vaqti(ochilgan, soat):
    """Smena ochilgandan keyingi birinchi yopish soati (mahalliy vaqt)."""
    mahalliy = timezone.localtime(ochilgan)
    t = timezone.make_aware(datetime.datetime.combine(mahalliy.date(), soat))
    return t if t > mahalliy else timezone.make_aware(datetime.datetime.combine(mahalliy.date() + datetime.timedelta(days=1), soat))


@transaction.atomic
def smenani_avtomatik_yop(smena, chegara):
    """Bitta smenani yopadi. Yopilgan bo'lsa (xodim shu payt o'zi yopgan) — None."""
    from .services import kassa_hisobot, terminal_tizimda
    from .tekshiruv import yopishda_zalog_hisobi
    smena = Smena.objects.select_for_update(of=('self',)).select_related('salon', 'filial').get(id=smena.id)
    if smena.yopilgan:
        return None
    salon = smena.salon
    # Hamkasbga berilib, tasdiqlanmagan pul: yopilgan smenada endi tasdiqlab bo'lmaydi. Pul kassadan chiqmagan, u seyfdagi umumiy
    # summada — aytilgan summa bilan yakunlanadi. Rahbarga berilgani esa kutaveradi: u keyin ham qabul qiladi
    kutgan = smena.topshiriqlar.filter(rahbarga=False, holat=KassaTopshirish.Holat.KUTILMOQDA)
    kutgan_soni = 0
    for t in kutgan:
        t.holat, t.qabul_summa, t.qabul_vaqti = KassaTopshirish.Holat.QABUL, t.summa, timezone.now()
        t.izoh = (f'{t.izoh} · ' if t.izoh else '')[:260] + "smena o'zi yopilganda yakunlandi"
        t.save(update_fields=['holat', 'qabul_summa', 'qabul_vaqti', 'izoh'])
        kutgan_soni += 1
    faol = SmenaIshtirokchi.objects.filter(smena=smena, chiqqan=None)
    ismlar = list(faol.order_by('id').values_list('xodim__ism', flat=True))
    # Yopilgan vaqt — ish kuni ichida (00:00 emas, 23:59:59), shunda smena o'z kunida qoladi; undan keyin yozilgan pul bo'lsa — o'shandan keyin
    oxirgi = [smena.ochilgan, chegara - datetime.timedelta(seconds=1), smena.tolovlar.aggregate(m=Max('vaqt'))['m'],
              smena.ishtirokchilar.aggregate(m=Max('qoshilgan'))['m'], smena.ishtirokchilar.aggregate(m=Max('chiqqan'))['m']]
    smena.yopilgan = max(v for v in oxirgi if v)
    smena.avtomatik = True
    smena.hisobdagi_qoldiq = kassa_hisobot(smena)['hisobdagi_qoldiq']
    # Seyfda manfiy pul bo'lmaydi (336: rahbar pulni olgach garov qaytarilgan) — aks holda ertasi yolg'on «ortiqcha pul» chiqardi
    smena.seyfda = max(0, smena.hisobdagi_qoldiq)
    smena.fakt_qoldiq = smena.farq = None
    zalog = yopishda_zalog_hisobi(smena)
    smena.save()
    faol.update(chiqqan=smena.yopilgan)
    jurnalga_yoz(salon, None, 'smena_avtomatik_yopildi', f'smena {smena.sana}', '', f'hisobda {smena.hisobdagi_qoldiq}')

    from apps.notify.services import rahbarlarga, som
    joy = f' · {smena.filial.nomi}' if smena.filial_id else ''
    qatorlar = [f"🔒 Smena {smena.sana:%d.%m.%Y}{joy} o'zi yopildi: xodim yopmagan, pul sanalmagan."]
    if ismlar:
        qatorlar.append(f"Kassada qolgan: {', '.join(ismlar)}.")
    qatorlar += [f"Hisobda {som(smena.hisobdagi_qoldiq)} bo'lishi kerak.",
                 "Keyingi smenani ochgan xodim seyfni sanaydi — farq bo'lsa, xabar beramiz."]
    if sozlama(salon).terminal_sverkasi and (terminal := terminal_tizimda(smena)):
        qatorlar.append(f"Terminal hisoboti kiritilmagan (tizimda {som(terminal)}).")
    if kutgan_soni:
        qatorlar.append(f"{kutgan_soni} ta pul topshirish tasdiqlanmagan edi.")
    if zalog:
        qatorlar.append(f"{smena.zalog_tekshirilmagan} ta hujjat/tillo garov tekshirilmadi.")
    rahbarlarga(salon, 'smena_avtomatik', '\n'.join(qatorlar), kalit=f'smena_avto:{smena.id}')
    return smena


def smenalarni_yop(hozir=None):
    """Yopish soati o'tgan ochiq smenalarni yopadi. Yopilganlar soni. O'quv va bloklangan salonlar chetda."""
    hozir = hozir or timezone.now()
    soni = 0
    for s in (Smena.objects.filter(yopilgan__isnull=True, salon__oquv=False).exclude(salon__holat=Salon.Holat.BLOKLANGAN)
              .select_related('salon').order_by('id')):
        try:
            chegara = yopish_vaqti(s.ochilgan, sozlama(s.salon).kun_yopish_vaqti)
            if hozir >= chegara:
                soni += bool(smenani_avtomatik_yop(s, chegara))
        except Exception:  # noqa: BLE001 — bir salondagi xato boshqalarini to'xtatmasin
            log.exception('Smenani avtomatik yopishda xato: %s', s.id)
    return soni


def keyingi_sanoqlar(salon, smenalar):
    """O'zi yopilgan smenalar uchun keyingi ochishdagi sanoq: {smena_id: {'sanaldi', 'farq', 'kim'}}. Hali ochilmagan bo'lsa — yo'q."""
    avto = [s for s in smenalar if s.avtomatik]
    if not avto:
        return {}
    keyingilar = list(Smena.objects.filter(salon=salon, ochilgan__gt=min(s.yopilgan for s in avto)).order_by('ochilgan')
                      .values_list('filial_id', 'ochilgan', 'boshlangich_qoldiq', 'seyf_farq', 'ochgan__ism'))
    natija = {}
    for s in avto:
        k = next((x for x in keyingilar if x[0] == s.filial_id and x[1] > s.yopilgan), None)
        if k:
            natija[s.id] = {'sanaldi': k[2], 'farq': k[3], 'kim': k[4]}
    return natija
