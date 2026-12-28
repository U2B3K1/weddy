import datetime
import logging

from django.core.management.base import BaseCommand
from django.db.models import Sum
from django.utils import timezone

from apps.cash.models import Smena, Tolov
from apps.finance.reports import kirim_boyicha, reja_holati, yangi_zakazlar
from apps.notify.bot_pul import ochish_tugmasi
from apps.notify.services import kutayotganlarni_yubor, rahbarlarga, som
from apps.orders.models import ZakazPozitsiya, ZakazTarixi
from apps.orders.rental import berilgan_liboslar
from apps.tenants.models import Salon, sozlama


def filial_tushumi(salon, dan, gacha):
    """Ko'p filialli salonda tushum filiallar bo'yicha: [(filial nomi, summa)], kattasi birinchi. Bitta filial — bo'sh."""
    from apps.tenants.models import Filial
    if Filial.objects.filter(salon=salon, faol=True).count() < 2:
        return []
    q = kirim_boyicha(salon, dan, gacha, 'zakaz__filial__nomi')
    return sorted(((nom or 'Filial belgilanmagan', s) for nom, s in q.items()), key=lambda p: -p[1])


def filial_qatorlari(filiallar):
    return ''.join(f'  • {nom} — {som(s)}\n' for nom, s in filiallar)


def _kun_farqi(salon, bugun):
    """Bugungi kassa farqi — «Kunlik kassa» hisobotidagidek: bugun yopilgan smenalar farqi va bugun pulini topshirib
    chiqqanlar farqi birga (avval faqat yopgan xodimniki olinib, chiqib ketgan xodim kamomadi hisobotda yo'qolardi).
    Bugun smena yopilmagan va chiqqanlarda farq bo'lmasa — None."""
    from apps.cash.services import topshirish_farqlari
    smenalar = list(Smena.objects.filter(salon=salon, yopilgan__date=bugun).values_list('farq', flat=True).filter(avtomatik=False))  # o'zi yopilganida pul sanalmagan (335)
    chiqqanlar = sum(i.farq for i in topshirish_farqlari(salon, bugun, bugun) if i.farq)
    if not smenalar and not chiqqanlar:
        return None
    return sum(f or 0 for f in smenalar) + chiqqanlar


def kunlik_raqamlar(salon, bugun):
    """Kun raqamlari lug'at ko'rinishida — matnli hisobot va ilovadagi «Bugun» ekrani bir manbadan oladi."""
    usullar = kirim_boyicha(salon, bugun, bugun, 'usul')
    nomlar = dict(Tolov.Usul.choices)
    return {
        'tushum': sum(usullar.values()), 'naqd': usullar.get(Tolov.Usul.NAQD) or 0,
        'filiallar': filial_tushumi(salon, bugun, bugun),
        'naqdsiz': [(str(nomlar.get(u, u)), s) for u, s in usullar.items() if u != Tolov.Usul.NAQD and s],
        # birinchi to'lovi bugun olingan zakazlar — Dashboard, hisobotlar va haftalik xabar bilan bir ta'rif (avval bugun
        # yaratilgani sanalardi: avanssiz bron ham kirar, yetti kun yig'indisi haftalikdagidan boshqa chiqardi)
        'yangi': yangi_zakazlar(salon, bugun, bugun).count(),
        # liboslar soni (zakazlar emas): ikki libosli zakaz — 2 ta
        'berilgan': berilgan_liboslar(salon, bugun, bugun).count(),
        # bugun mijozlarga qaytarilgan pul (bekor qilingan zakaz avansi, narx kamaygandagi farq) — «tushum» ichida emas
        'qaytarilgan_pul': Tolov.objects.filter(salon=salon, vaqt__date=bugun, tur=Tolov.Tur.VOZVRAT
                                                ).aggregate(s=Sum('summa'))['s'] or 0,
        'qaytgan': ZakazPozitsiya.objects.filter(salon=salon, zakaz__qaytarish_akti__sana=bugun).count(),
        # zakaz o'zgarishi rahbarga ovozsiz keladi — bekor qilinganlar soni hisobotda ko'rinsin
        'bekor': ZakazTarixi.objects.filter(salon=salon, vaqt__date=bugun,
                                            harakat__in=['bekor_qilindi', 'avtomatik_bekor']).count(),
        'farq': _kun_farqi(salon, bugun),
        'sanalmagan': Smena.objects.filter(salon=salon, yopilgan__date=bugun, avtomatik=True).exists(),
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
    elif r['sanalmagan']:
        kassa = "Kassa farqi: smena o'zi yopilgan, pul sanalmagan"
    else:
        # (717) tunda yuboriladigan hisobot o'tgan kun haqida — «bugun» demaydi
        kassa = 'Kassa: bugun smena ochilmagan' if bugun == timezone.localdate() else 'Kassa: shu kuni smena ochilmagan'
    # har qator alohida f-satr — rahbar ruscha tanlagan bo'lsa navbatda qatorma-qator o'giriladi (notify/til.py)
    qatorlar = [f"{sarlavha} · {bugun:%d.%m.%Y}", f"Tushum: {som(tushum)}"]
    if r['qaytarilgan_pul']:
        # ikkinchi qator — Dashboard'dagi «Kirgan pul» (u yerda qaytarilgani ayirilgan)
        qatorlar += [f"Mijozlarga qaytarilgan pul: {som(r['qaytarilgan_pul'])}",
                     f"Qaytarilgani ayirilganda: {som(tushum - r['qaytarilgan_pul'])}"]
    qatorlar.append(filial_qatorlari(r['filiallar']) + reja_qatori(salon, bugun)
                    + (f"Shundan naqdsiz: {naqdsiz}\n" if naqdsiz else '') + f"Yangi zakazlar: {yangi}")
    qatorlar += [f"Berilgan liboslar: {berilgan}", f"Qaytarilgan: {qaytgan}"]
    if r['bekor']:
        qatorlar.append(f"Bekor qilingan zakazlar: {r['bekor']}")
    return '\n'.join(qatorlar + [kassa])


# Cron har 15 daqiqada (deploy/crontab.txt), kunning oxirgi ishga tushishi 23:45 da. Rahbar undan kechroq vaqt tanlasa
# (masalan 23:50) shart hech qachon bajarilmay, hisobot umuman kelmasdi — shunday vaqt oxirgi ishga tushishga tushadi
OXIRGI_ISHGA_TUSHISH = datetime.time(23, 45)


def kunlik_hisobotlarni_yoz(bugun=None, hozir=None):
    """FT-15.5: rahbarga kunlik hisobot — tushum, yangi bronlar, berilgan va qaytarilgan liboslar, kassa farqi."""
    bugun = bugun or timezone.localdate()
    hozir = hozir or timezone.localtime().time()
    soni = 0
    for salon in Salon.objects.filter(oquv=False).exclude(holat=Salon.Holat.BLOKLANGAN):
        soz = sozlama(salon)
        # 4.16: yoq-o'ch + vaqt. Cron tez-tez ishlasa ham kuniga bir marta yoziladi (kalit bo'yicha)
        vaqt = min(soz.kunlik_hisobot_vaqti, OXIRGI_ISHGA_TUSHISH)
        if not soz.kunlik_hisobot or hozir < vaqt:
            continue
        # (717) tushgacha tanlangan vaqt (00:30 — salon yopilgandan keyin, 09:00 — ertalab) o'tgan kun haqida, kun yopish
        # soati kabi (finance/avtomatik.yopilish_vaqti): avval yangi boshlangan bo'sh kun keladi, o'tgan kuniki hech qachon
        kun = bugun - datetime.timedelta(days=1) if vaqt < datetime.time(12, 0) else bugun
        try:
            matn = kunlik_matn(salon, kun)
            # «ilovada ochish» tugmasi yo'q (egasi, 2026-11-29); «💰 Pulni olish» — kassadagi yig'ilgan pul (egasi, 2026-12-14)
            soni += sum(1 for x in rahbarlarga(salon, 'kunlik_hisobot', matn, ochish_tugmasi(salon.id), kalit=f'kunlik:{kun}') if x)
        except Exception:  # noqa: BLE001 — bir salondagi xato qolgan salonlar hisobotini to'xtatmasin
            logging.getLogger(__name__).exception('Kunlik hisobotda xato: %s', salon.id)
    return soni


class Command(BaseCommand):
    help = ("Rahbarlarga kunlik hisobotni Telegram orqali yuboradi. Cron: har 15 daqiqada — "
            "har salonga o'zi belgilagan vaqtdan keyin, kuniga bir marta.")

    def handle(self, *args, **opts):
        from apps.notify import yurak
        yurak.ur('kunlik')
        self.stdout.write(f'Yozilgan hisobotlar: {kunlik_hisobotlarni_yoz()}; yuborilgan: {kutayotganlarni_yubor()}')
