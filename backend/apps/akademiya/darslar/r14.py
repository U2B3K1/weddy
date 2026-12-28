"""R14 — Yordam va obuna (rahbar). Yordam: menyudagi «Qo'llab-quvvatlash» — Telegram botda platforma egasiga yozish
(XodimMenyu.jsx, notify.views.YordamView); parol va PIN hech kimga berilmaydi. Platforma egasi salon ichidagi ma'lumotni
ko'rmaydi (texnik yordam ruxsati 2026-12-10 da olib tashlangan). O'quv salonida «Qo'llab-quvvatlash» yashirin, shuning uchun
ekran ko'rinishi (sahna) bilan o'rgatiladi. Obuna: muddat — bot chatidagi «Libosa» tugmasi → «To'lov» (notify/ilova_malumot.tolov_malumot), tugashiga yaqin — ilovada banner
(App.jsx) va botda 3 kun oldindan, tugagan kunning ertasidan «faqat ko'rish» (egasi, 2026-12-24; obuna_holati, obuna_xabar_matni)."""
from .asos import Dars, faqat_rahbar, savollarni_tekshir

SAVOLLAR = [
    {'matn': "Hisobotda tushunarsiz raqam chiqdi. Libosa yordamchisi: «Saloningiz ma'lumotini ko'rishim kerak», dedi. Nima qilasiz?",
     'variantlar': [
         ('parol', "Salon paroli va PIN kodimni yuboraman", False,
          "Hech qachon: parol va PIN hech kimga berilmaydi — yordamchiga ham. Kerakli joyni o'zingiz yozib yoki rasmga olib yuborasiz."),
         ('qollab', "Menyudagi «Qo'llab-quvvatlash» orqali yozaman: nima chiqqanini tushuntiraman, kerak bo'lsa ekran rasmini yuboraman", True,
          "To'g'ri: xabar Telegram botda platforma egasiga boradi, javob ham shu yerga keladi. Parol va PIN esa hech kimga berilmaydi."),
         ('ozi', "Hech narsa — u baribir hammasini ko'ra oladi", False,
          "Ko'ra olmaydi: platforma egasi salon ichidagi ma'lumotni ochmaydi. Nimani ko'rish kerakligini o'zingiz yuborasiz."),
     ]},
    {'matn': "Obuna qachon tugashini qayerdan bilasiz?",
     'variantlar': [
         ('bilmayman', "Bilib bo'lmaydi — tugaganda ilova yopilib qoladi", False,
          "Kutilmaganda yopilmaydi: tugashiga yaqin ilovada ogohlantirish chiqadi va botga xabar keladi."),
         ('tolov', "Bot chatidagi «Libosa» tugmasi → «To'lov» dan: muddat va necha kun qolgani; yaqinlashganda ilova va bot o'zi eslatadi", True,
          "To'g'ri: «To'lov» da muddat, tarif va to'lov ma'lumoti bor; to'lagach «Chek yuborish» ni shu yerdan bosasiz."),
         ('sozlama', "Sozlama → «Rekvizitlar» dan", False,
          "Rekvizitlar — salonning nomi va manzili. Obuna muddati — bot chatidagi «Libosa» tugmasi → «To'lov» da."),
     ]},
    {'matn': "Obuna muddati o'tib ketdi va to'lov qilinmadi. Salon bilan nima bo'ladi?",
     'variantlar': [
         ('ochadi', "Hamma ma'lumot o'chib ketadi", False,
          "Hech narsa o'chmaydi: zakazlar, mijozlar, liboslar joyida turadi. To'lovdan keyin salon to'liq ochiladi."),
         ('korish', "Muddat tugagan kunning ertasidan «faqat ko'rish»: yangi zakaz ochilmaydi, boshlanganlarini yakunlash mumkin", True,
          "To'g'ri: «faqat ko'rish» da to'lov, berish, qaytarish va smena ishlaydi — mijozlar oldida noqulay ahvolga tushmaysiz. "
          "Yangi zakaz, katalog va sozlamalar esa to'lovgacha yopiq."),
         ('darhol', "O'sha kuniyoq ilova butunlay yopiladi", False,
          "Butunlay yopilmaydi: «faqat ko'rish» da boshlangan zakazlarni yakunlash mumkin. Ogohlantirish esa muddatdan 3 kun oldin keladi."),
     ]},
]


def urug(m):
    return {}


def topshiriq(h):
    return "Ekrandagi menyu va bot xabariga qarab, uchta savolga javob bering: biri yordam so'rash, ikkitasi obuna haqida."


def sahna(h):
    return [{'tur': 'ekran', 'sarlavha': "Libosa · menyu (yuqori o'ngdagi ismingiz)",
             'matn': "Nodira · Rahbar\nTil: O'zbekcha / Русский",
             'tugmalar': ['Akademiya', "Qo'llab-quvvatlash", 'Chiqish']},
            {'tur': 'bot', 'sarlavha': "Libosa bot · «Libosa» tugmasi → To'lov",
             'matn': "Tarif: Standart\nObuna tugaydi: 28-dekabr (18 kun qoldi)",
             'tugmalar': ['Chek yuborish']}]


def tekshir(m, javob):
    return savollarni_tekshir(SAVOLLAR, javob)


def qadamlar(h):
    return ["Yordam kerak bo'lsa — yuqori o'ngdagi ismingizni bosing va menyudan «Qo'llab-quvvatlash» ni tanlang: Telegram bot ochiladi.",
            "Muammoni so'z bilan yozing, kerak bo'lsa ekran rasmini yuboring. Parol va PIN hech kimga berilmaydi.",
            "Obuna muddati — Telegramda, bot chatidagi «Libosa» tugmasi → «To'lov» da."]


def bilim(h):
    return [
        "Yordam kerak bo'lsa — menyudagi «Qo'llab-quvvatlash»: Telegram botda platforma egasiga yozasiz, javob ham shu yerga keladi.",
        "Yordamchiga parol yoki PIN berilmaydi. Platforma egasi salon ichidagi ma'lumotni ko'rmaydi — kerakli joyni o'zingiz "
        "yozib yoki rasmga olib yuborasiz.",
        "Obuna muddati va necha kun qolgani — bot chatidagi «Libosa» tugmasi → «To'lov» da (eslatma xabarining o'zida ham tugma bor). Muddat yaqinlashganda ilova va bot o'zi eslatadi.",
        "Muddat o'tib, to'lov qilinmasa: tugagan kunning ertasidan salon «faqat ko'rish» ga o'tadi — yangi zakaz ochilmaydi, boshlanganlarini yakunlash mumkin. Ogohlantirish muddatdan 3 kun oldin keladi; to'lov qilingan kundan yangi muddat boshlanadi. Hech narsa o'chmaydi.",
    ]


DARS = Dars(
    kod='R14', nomi='Yordam va obuna', yonalish='rahbar', personaj='nodira',
    sahifa="Menyu → Qo'llab-quvvatlash · Telegram bot",
    vaziyat="Ikki holat kam bo'ladi, lekin bo'lganda nima qilishni bilish kerak: tizimda tushunarsiz narsa chiqdi va yordam kerak; "
            "obuna muddati tugayapti. Ikkalasida ham salon ma'lumoti sizning nazoratingizda qoladi.",
    natija="Yordamni xavfsiz so'raysiz va obuna muddatini kuzatib, salonni uzilishsiz ishlatasiz.",
    xulosa="Yordam kerak bo'lsa — menyudagi «Qo'llab-quvvatlash»: muammoni yozasiz, parol va PIN hech kimga berilmaydi. "
           "Obuna — bot chatidagi «Libosa» tugmasi → «To'lov» da: muddat, to'lov ma'lumoti va chek yuborish. Muddat o'tsa salon "
           "«faqat ko'rish» ga o'tadi, lekin hech narsa o'chmaydi. Shu bilan rahbar yo'li tugadi: salonni sozlash, nazorat qilish va "
           "natijani o'qish — hammasi qo'lingizda.",
    tekshirilgan='2026-12-10 · texnik yordam ruxsati olib tashlangach qayta yozildi; obuna qoidalari kod bilan solishtirilgan',
    bilim=bilim, urug=urug, topshiriq=topshiriq, tekshir=tekshir, sahna=sahna, savollar=lambda h: SAVOLLAR, mos=faqat_rahbar,
    ishora="Yordamchiga parol berilmaydi — muammoni «Qo'llab-quvvatlash» orqali yozasiz.",
    qadamlar=qadamlar, xp=50,
)
