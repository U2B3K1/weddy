"""R4C — Filiallar (rahbar). Sozlama → «Filiallar» (Sozlamalar.jsx `filiallar`, tenants/views_filial.py): filial qo'shiladi.
Har filialning kassasi doim alohida (2026-12-22, avvalgi «Har filialda alohida kassa» tanlovi olib tashlandi). Zakaz sotuvchi
biriktirilgan filialga yoziladi (Sozlama → «Xodimlar» → «Filial»; biriktirilmagan bo'lsa — qurilma filiali, `joriy_filial`);
rahbar filiallarni yuqori paneldagi tanlov bilan alohida kuzatadi (FilialTanlov.jsx). Haqiqiy salonda filialni platforma
egasi qo'shadi (`FiliallarView.post` — faqat o'quv salonida rahbarga ochiq), sotuvchi boshqa filial qurilmasida ishlay olmaydi
(`auth.boshqa_filial_qurilmasimi`) — dars shuni aytadi."""
from apps.tenants.models import Filial

from .asos import SAQLANDI, Dars, faqat_rahbar, mezon, nav, savollarni_tekshir, sozlama_qatori

NOMI, MANZIL = 'Chilonzor', 'Chilonzor 9-kvartal'
FORMA = '#soz-filiallar .soz-tahrir'

SAVOLLAR = [
    {'matn': "Chilonzordagi planshetda sotuvchi zakaz oldi. Zakaz qaysi filialga yoziladi?",
     'variantlar': [
         ('sotuvchi', "Sotuvchi har safar o'zi tanlaydi", False,
          "Tanlamaydi: zakaz sotuvchi biriktirilgan filialga o'zi yoziladi — adashib boshqa filialga yozib qo'yish xavfi yo'q."),
         ('xodim', "Sotuvchi qaysi filialga biriktirilgan bo'lsa — o'shanga", True,
          "To'g'ri: har sotuvchini Sozlama → «Xodimlar» → «Filial» bilan bir marta o'z filialiga biriktirasiz. Boshqa filial planshetida u ishlay olmaydi."),
         ('asosiy', "Har doim asosiy salonga", False, "Yo'q: zakaz sotuvchi biriktirilgan filialga yoziladi."),
     ]},
    {'matn': "Siz Chilonzor filialining bugungi tushumi va zakazlarini alohida ko'rmoqchisiz. Qanday qilasiz?",
     'variantlar': [
         ('filtr', "Yuqori paneldagi filial tanlovidan «Chilonzor» ni tanlayman", True,
          "To'g'ri: ro'yxatlar, kassa, Dashboard va hisobotlar shu filial bo'yicha ko'rinadi; «Barcha filiallar» — hammasi birga."),
         ('akkaunt', "Chilonzor uchun alohida rahbar akkaunti ochaman", False,
          "Kerak emas: bitta akkauntdan har filialni tanlab ko'rasiz."),
         ('excel', "Hisobotni Excelga olib, qo'lda ajrataman", False,
          "Shart emas: tizim o'zi ajratadi — yuqori panelda filialni tanlang."),
     ]},
]


def urug(m):
    return {}


def topshiriq(h):
    return (f"Chilonzorda ikkinchi do'kon ochdingiz. Uni filial qilib qo'shing: nomi — {NOMI}, manzili — {MANZIL}. "
            "Keyin ikki savolga javob bering.")


def tekshir(m, javob=None):
    f = Filial.objects.filter(salon=m.salon, faol=True).first()
    return [
        mezon(f, f"Filial qo'shildi: {f.nomi if f else ''}.", "Filial hali qo'shilmagan."),
    ] + savollarni_tekshir(SAVOLLAR, javob)


def qadamlar(h):
    return ["Menyuda «Sozlama» ni oching va «Filiallar» bo'limiga kiring.",
            f"«Filial qo'shish» ni bosing, nomi — {NOMI}, manzili — {MANZIL}. «Qo'shish» ni bosing."]


def yol(h):
    return [nav('Sozlama'), sozlama_qatori('Filiallar'),
            {'matn': "«Filial qo'shish» ni bosing.", 'amal': 'bos', 'nishon': {'css': '#soz-filiallar button', 'matn': "Filial qo'shish"},
             'tayyor': {'css': f'{FORMA} input'}},
            {'matn': f"Filial nomini yozing: {NOMI}.", 'amal': 'yoz', 'nishon': {'css': f'{FORMA} input', 'placeholder': 'Chilonzor'},
             'kutilgan': 'uzunlik:4'},
            {'matn': f"Manzilini yozing: {MANZIL}. U shartnoma va hisobotlarda chiqadi.", 'amal': 'yoz',
             'nishon': {'css': f'{FORMA} label:nth-of-type(2) input'}, 'kutilgan': 'uzunlik:5'},
            {'matn': "«Qo'shish» ni bosing.", 'amal': 'bos', 'nishon': {'css': f'{FORMA} button', 'matn': "Qo'shish"},
             'tayyor': {**SAQLANDI, 'ichida': "Filial qo'shildi"}}]


def bilim(h):
    return [
        "Zakaz qaysi filialga yozilishini sotuvchi tanlamaydi: u qaysi filialga biriktirilgan bo'lsa — o'shanga; boshqa "
        "filial planshetida u ishlay olmaydi. Biriktirish bir marta qilinadi: Sozlama → «Xodimlar» → «Filial».",
        "Filiallar mustaqil: har birining o'z kassasi, liboslari, zakazlari va mijozlari bor. Narx, kategoriya va sozlamalar — "
        "umumiy. Rahbar hammasini bitta akkauntdan, yuqori paneldagi filial tanlovi bilan kuzatadi.",
        "Haqiqiy salonda yangi filialni platforma egasi qo'shadi va uning login-parolini beradi — shu login bilan kirgan "
        "planshet filialga qotiriladi. Akademiyada mashq uchun filialni o'zingiz qo'shasiz.",
    ]


DARS = Dars(
    kod='R4C', nomi='Filiallar', yonalish='rahbar', personaj='nodira',
    sahifa='Sozlama → Filiallar',
    vaziyat="Salon kengaydi — ikkinchi do'kon ochildi. Endi har zakaz, har libos va har so'm qaysi do'konniki ekanini bilish kerak. "
            "Buning uchun filial bir marta qo'shiladi, qolganini tizim o'zi ajratadi.",
    natija="Filial qo'shasiz, zakaz qaysi filialga yozilishini va filialni qanday alohida kuzatishni bilasiz.",
    xulosa="Filial qo'shildi va har filialning o'z kassasi bor: smena har birida alohida ochiladi va yopiladi. Endi ikki ish qoladi: "
           "har sotuvchi va kassirni Sozlama → «Xodimlar» → «Filial» bilan o'z filialiga biriktirish va liboslarni filiallarga "
           "taqsimlash (libos kartasidagi «Filial»). Yuqori paneldagi filial tanlovi bilan har filialni alohida ko'rasiz. "
           "Haqiqiy salonda yangi filialni platforma egasi qo'shadi va login-parolini beradi; filiallar soni tarifga bog'liq.",
    tekshirilgan='2026-12-23 · ishchi nusxa',
    bilim=bilim, urug=urug, topshiriq=topshiriq, tekshir=tekshir, savollar=lambda h: SAVOLLAR, mos=faqat_rahbar,
    ishora="Filiallar «Salon va xodimlar» guruhida. Filial qo'shilgach, yuqori panelda filial tanlovi paydo bo'ladi.",
    qadamlar=qadamlar, yol=yol, xp=60,
)
