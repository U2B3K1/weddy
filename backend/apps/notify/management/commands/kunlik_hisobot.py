from django.core.management.base import BaseCommand
from django.db.models import Sum
from django.utils import timezone

from apps.cash.models import Smena, Tolov
from apps.finance.reports import reja_holati
from apps.notify.services import kutayotganlarni_yubor, rahbarlarga, som
from apps.orders.models import QaytarishAkti, Zakaz, ZakazTarixi
from apps.tenants.models import Salon, sozlama


def filial_tushumi(tushum_q, salon):
    """Ko'p filialli salonda tushum filiallar bo'yicha: [(filial nomi, summa)], kattasi birinchi. Bitta filial — bo'sh."""
    from apps.tenants.models import Filial
    if Filial.objects.filter(salon=salon, faol=True).count() < 2:
        return []
    q = tushum_q.order_by().values('zakaz__filial__nomi').annotate(s=Sum('summa'))
    return sorted(((r['zakaz__filial__nomi'] or 'Filial belgilanmagan', r['s']) for r in q if r['s']), key=lambda p: -p[1])


def filial_qatorlari(filiallar):
    return ''.join(f'  • {nom} — {som(s)}\n' for nom, s in filiallar)


def kunlik_raqamlar(salon, bugun):
    """Kun raqamlari lug'at ko'rinishida — matnli hisobot va ilovadagi «Bugun» ekrani bir manbadan oladi."""
    tushum_q = Tolov.objects.filter(Tolov.HAQIQIY, salon=salon, vaqt__date=bugun,
                                    tur__in=[Tolov.Tur.AVANS, Tolov.Tur.QOLDIQ, Tolov.Tur.JARIMA])
    usullar = {r['usul']: r['s'] for r in tushum_q.values('usul').annotate(s=Sum('summa'))}
    nomlar = dict(Tolov.Usul.choices)
    return {
        'tushum': sum(usullar.values()), 'naqd': usullar.get(Tolov.Usul.NAQD) or 0,
        'filiallar': filial_tushumi(tushum_q, salon),
        'naqdsiz': [(str(nomlar.get(u, u)), s) for u, s in usullar.items() if u != Tolov.Usul.NAQD and s],
        'yangi': Zakaz.objects.filter(salon=salon, yaratilgan__date=bugun).exclude(holat=Zakaz.Holat.BEKOR).count(),
        # haqiqatda bugun berilganlar (tarixdagi «berildi»): reja sanasidan oldin yoki kech berilgan zakaz ham o'z kunida
        'berilgan': ZakazTarixi.objects.filter(salon=salon, harakat='berildi', vaqt__date=bugun)
                                .values('zakaz').distinct().count(),
        # bugun mijozlarga qaytarilgan pul (bekor qilingan zakaz avansi, narx kamaygandagi farq) — «tushum» ichida emas
        'qaytarilgan_pul': Tolov.objects.filter(salon=salon, vaqt__date=bugun, tur=Tolov.Tur.VOZVRAT
                                                ).aggregate(s=Sum('summa'))['s'] or 0,
        'qaytgan': QaytarishAkti.objects.filter(salon=salon, sana=bugun).count(),
        # zakaz o'zgarishi rahbarga ovozsiz keladi — bekor qilinganlar soni hisobotda ko'rinsin
        'bekor': ZakazTarixi.objects.filter(salon=salon, vaqt__date=bugun,
                                            harakat__in=['bekor_qilindi', 'avtomatik_bekor']).count(),
        'farq': Smena.objects.filter(salon=salon, yopilgan__date=bugun).aggregate(s=Sum('farq'))['s'],
        'ochiq': Smena.objects.filter(salon=salon, yopilgan__isnull=True).exists(),
    }


OY_NOMLARI = ('yanvar', 'fevral', 'mart', 'aprel', 'may', 'iyun', 'iyul', 'avgust', 'sentabr', 'oktabr', 'noyabr', 'dekabr')


def reja_qatori(salon, bugun):
    """Oylik reja qo'yilgan bo'lsa: «Dekabr rejasi: 62% (18 600 000 / 30 000 000 so'm), 11 kun qoldi». Aks holda — bo'sh."""
    r = reja_holati(salon, bugun)
    if not r:
        return ''
    qoldi = f", {r['qolgan_kun']} kun qoldi" if r['qolgan_kun'] else ', oyning oxirgi kuni'
    return (f"{OY_NOMLARI[r['oy'] - 1].capitalize()} rejasi: {r['foiz']}% "
            f"({som(r['kirdi'])[:-5]} / {som(r['reja'])}){qoldi}\n")


def kunlik_matn(salon, bugun, sarlavha='Kunlik hisobot'):
    """Kun raqamlari: tushum (naqdsiz qismi alohida — bank bilan solishtirish uchun), bronlar, liboslar, kassa farqi."""
    r = kunlik_raqamlar(salon, bugun)
    tushum, yangi, berilgan, qaytgan, farq, ochiq = (r[k] for k in ('tushum', 'yangi', 'berilgan', 'qaytgan', 'farq', 'ochiq'))
    naqdsiz = ', '.join(f'{nom} {som(s)}' for nom, s in r['naqdsiz'])
    # Kassa qatori: farq faqat bugun yopilgan smenada bo'ladi. Smena umuman ochilmagan kunda «yopilmagan» deyilmaydi
    # (egasi, 2026-12-05: kassa ishlamagan 03.12 va 04.12 da ham «smena yopilmagan» deb kelgan)
    if farq is not None:
        kassa = f"Kassa farqi: {som(farq)}" + (chr(10) + 'Diqqat: smena hali ochiq.' if ochiq else '')
    elif ochiq:
        kassa = 'Kassa farqi: smena hali yopilmagan'
    else:
        kassa = 'Kassa: bugun smena ochilmagan'
    # har qator alohida f-satr — rahbar ruscha tanlagan bo'lsa navbatda qatorma-qator o'giriladi (notify/til.py)
    qatorlar = [f"{sarlavha} · {bugun:%d.%m.%Y}", f"Tushum: {som(tushum)}"]
    if r['qaytarilgan_pul']:
        qatorlar.append(f"Mijozlarga qaytarilgan pul: {som(r['qaytarilgan_pul'])}")
    qatorlar.append(filial_qatorlari(r['filiallar']) + reja_qatori(salon, bugun)
                    + (f"Shundan naqdsiz: {naqdsiz}\n" if naqdsiz else '') + f"Yangi bronlar: {yangi}")
    qatorlar += [f"Berilgan liboslar: {berilgan}", f"Qaytarilgan: {qaytgan}"]
    if r['bekor']:
        qatorlar.append(f"Bekor qilingan zakazlar: {r['bekor']}")
    return '\n'.join(qatorlar + [kassa])


def kunlik_hisobotlarni_yoz(bugun=None, hozir=None):
    """FT-15.5: rahbarga kunlik hisobot — tushum, yangi bronlar, berilgan va qaytarilgan liboslar, kassa farqi."""
    bugun = bugun or timezone.localdate()
    hozir = hozir or timezone.localtime().time()
    soni = 0
    for salon in Salon.objects.filter(oquv=False).exclude(holat=Salon.Holat.BLOKLANGAN):
        soz = sozlama(salon)
        # 4.16: yoq-o'ch + vaqt. Cron tez-tez ishlasa ham kuniga bir marta yoziladi (kalit bo'yicha)
        if not soz.kunlik_hisobot or hozir < soz.kunlik_hisobot_vaqti:
            continue
        matn = kunlik_matn(salon, bugun)
        # xabar tugmasiz (egasi, 2026-11-29: «ilovada ochish kerak emas») — hisobotning o'zi yetarli
        soni += sum(1 for x in rahbarlarga(salon, 'kunlik_hisobot', matn, kalit=f'kunlik:{bugun}') if x)
    return soni


class Command(BaseCommand):
    help = ("Rahbarlarga kunlik hisobotni Telegram orqali yuboradi. Cron: har 15 daqiqada — "
            "har salonga o'zi belgilagan vaqtdan keyin, kuniga bir marta.")

    def handle(self, *args, **opts):
        from apps.notify import yurak
        yurak.ur('kunlik')
        self.stdout.write(f'Yozilgan hisobotlar: {kunlik_hisobotlarni_yoz()}; yuborilgan: {kutayotganlarni_yubor()}')
