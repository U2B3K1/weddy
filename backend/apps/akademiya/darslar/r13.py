"""R13 — Bot rahbar uchun. Telegram bot o'quv salonida ishlamaydi (tashqariga xabar chiqmasin), shuning uchun vaziyatlar
orqali. Matnlar kod bilan solishtirilgan: botda pastki menyu yo'q (2026-11-29) — kun raqamlari, sozlamalar va to'lov bot
chatidagi «Libosa» tugmasida (frontend/src/tg/TgIlova.jsx, notify/ilova_malumot.py); kunlik hisobot va qaror so'rovlari o'z vaqtida o'zi keladi, javobsiz
qolgani ilovada — qo'ng'iroqcha → «Qaroringiz kerak»; bot zakaz va liboslarni qidirmaydi; xarajat xabari — finance.services.xarajat_xabar_matni va xarajat_tugmalari."""
from .asos import Dars, faqat_rahbar, savollarni_tekshir

SAVOLLAR = [
    {'matn': "Shahardan tashqaridasiz. Bugun salonga qancha pul kirganini va smena ochiq-yopiqligini bilmoqchisiz. Nima qilasiz?",
     'variantlar': [
         ('qongiroq', "Sotuvchiga qo'ng'iroq qilib so'rayman", False,
          "Sotuvchini ishdan chalg'itish shart emas — va u aytgan raqam tizimdagi bilan bir xil bo'lmasligi mumkin. "
          "Bot chatidagi «Libosa» tugmasida «Bugun» bor."),
         ('bugun', "Bot chatidagi «Libosa» tugmasini bosaman — «Bugun»", True,
          "To'g'ri: bugungi tushum (naqd va naqdsiz alohida), yangi bronlar, berilgan va qaytgan liboslar, smena holati — bir "
          "ekranda. Kassadagi naqdning o'zi — ilovada, Kassa sahifasida. Kun yakuni hisoboti esa kechqurun o'zi keladi."),
         ('kechqurun', "Kechqurungi hisobotni kutaman", False,
          "Kutish shart emas: «Bugun» shu daqiqadagi holatni ko'rsatadi."),
     ]},
    {'matn': "Botga yuqoridagi xabar keldi: sotuvchi kassadan xarajat yozgan. Chekining rasmini ko'rdingiz — hammasi to'g'ri. Nima qilasiz?",
     'variantlar': [
         ('ilova', "Salonga borib, ilovadan tasdiqlayman", False,
          "Borish shart emas: xabarning ostidagi «Tasdiqlash» tugmasi ilovadagi bilan bir xil ishlaydi."),
         ('tugma', "Xabar ostidagi «Tasdiqlash» ni bosaman", True,
          "To'g'ri: qaror shu zahoti yoziladi. Ilovada ham, botda ham — qaysi birida birinchi bossangiz, o'sha hisoblanadi."),
         ('yozaman', "Botga «ok, tasdiqlayman» deb yozaman", False,
          "Bot matnli javobni qaror deb tushunmaydi. Qaror faqat xabar ostidagi tugma bilan beriladi."),
     ]},
    {'matn': "Kun davomida bir nechta so'rov keldi. Qaysi biriga javob berganingizni eslay olmayapsiz. Nima qilasiz?",
     'variantlar': [
         ('varaq', "Chatni yuqoriga varaqlab, har birini qidiraman", False,
          "Varaqlash shart emas: javobsiz qolganlari ilovada bir joyda turadi — qo'ng'iroqcha (🔔) → «Qaroringiz kerak»."),
         ('qaror', "Ilovada qo'ng'iroqchani (🔔) ochaman — «Qaroringiz kerak»", True,
          "To'g'ri: javobsiz qolgan chegirma va xarajat so'rovlari shu yerda turadi, tasdiq kutayotgan o'tkazmalar — Kassa sahifasida. "
          "Botda esa har so'rov kelgan paytda o'z tugmasi bilan chiqadi."),
         ('tashlab', "Hech narsa — javobsiz qolgani o'zi tasdiqlanadi", False,
          "O'zi tasdiqlanmaydi: chegirma so'rovi javobsiz qolsa, zakaz kutib turadi va oxiri bron bekor bo'ladi."),
     ]},
    {'matn': "Tanishingiz qo'ng'iroq qildi: «A12 libosingiz 25-noyabrga bo'shmi?» Planshet yoningizda yo'q. Nima qilasiz?",
     'variantlar': [
         ('keyin', "«Ertaga aytaman», deyman", False,
          "Mijozni kuttirish shart emas: ilova telefonda ham ochiladi — Zakazlar → «Bandlik kalendari» da bir daqiqada ko'rasiz."),
         ('libos', "Telefonda ilovani ochib, Zakazlar → «Bandlik kalendari» ga qarayman", True,
          "To'g'ri: kalendarda har libos bir qator, har kun bir ustun. Bot buni aytmaydi — u zakaz va liboslarni qidirmaydi; savol yozsangiz, nimani qayerdan ko'rishni tushuntiradi."),
         ('taxmin', "«Bo'sh bo'lsa kerak», deyman", False,
          "Taxmin bilan va'da bermang — libos band chiqsa, noqulay bo'ladi. Ilovadagi «Bandlik kalendari» ga qarang — aniq ko'rasiz."),
     ]},
]


def urug(m):
    return {}


def topshiriq(h):
    return "Siz salonda emassiz, qo'lingizda faqat telefon. To'rtta vaziyat — har birida botdan qanday foydalanishingizni tanlang."


def sahna(h):
    return [{'tur': 'bot', 'sarlavha': 'Libosa bot · «Libosa» tugmasi → Bugun',
             'matn': "Bugungi tushum · 14:20 holatiga\n1 250 000 so'm\nNaqd 450 000 · O'tkazma 800 000\n"
                     "Yangi zakaz 2 · Berildi 1 · Qaytdi 1\nSmena ochiq",
             'tugmalar': ['Yangilash']},
            {'tur': 'bot', 'sarlavha': 'Libosa bot · yangi xabar',
             'matn': "🧾 Madina xarajat kiritdi: Tozalash (ximchistka) — 40 000 so'm (kassadan) · «Zarbof ximchistkaga berildi».",
             'tugmalar': ['Tasdiqlash', 'Rad etish']}]


def tekshir(m, javob):
    return savollarni_tekshir(SAVOLLAR, javob)


def bilim(h):
    return [
        "Botda menyu yo'q — u xabarchi: kun yakuni hisoboti va so'rovlar o'zi keladi. Kun raqamlari — bot chatidagi «Libosa» "
        "tugmasi → «Bugun»: bugungi tushum (naqd va naqdsiz), yangi bronlar, berilgan va qaytgan liboslar, smena holati. Shu "
        "tugmada «Sozlamalar» (qaysi xabarlar kelsin), «To'lov» (obuna) va «Yordam» ham bor.",
        "Qaror talab qiladigan xabar (xarajat, chegirma, o'tkazma) tugmasi bilan keladi: javob — xabar ostidagi tugmani bosish. "
        "Buning uchun salonga borish shart emas.",
        "Javobsiz qolgan so'rovlar ilovada: qo'ng'iroqcha (🔔) → «Qaroringiz kerak»; tasdiq kutayotgan o'tkazmalar — Kassa sahifasida.",
        "Libos bo'shmi yoki zakazni topish — ilovada: Zakazlar → «Bandlik kalendari» va tepadagi qidiruv. Bot zakaz va "
        "liboslarni qidirmaydi; unga savol yozsangiz, nimani qayerdan ko'rishni tushuntiradi.",
    ]


DARS = Dars(
    kod='R13', nomi='Bot rahbar uchun', yonalish='rahbar', personaj='nodira',
    sahifa='Telegram bot',
    vaziyat="Rahbar har doim ham salonda o'tirmaydi. Lekin salon to'xtamaydi: sotuvchi chegirma so'raydi, kassadan xarajat qiladi, "
            "mijoz o'tkazma yuboradi. Bularning hammasi telefoningizga keladi — va javobni ham o'sha yerdan berasiz.",
    natija="Salonda bo'lmagan paytda ham kun raqamlarini ko'rasiz va qarorlarni Telegram botdan berasiz.",
    xulosa="Bot — telefoningizdagi salon xabarchisi: kunlik hisobot va qaror so'rovlari o'z vaqtida o'zi keladi. Bot chatidagi "
           "«Libosa» tugmasida — «Bugun» (shu daqiqadagi tushum), «Sozlamalar» va «To'lov» (obuna). Zakaz va liboslarni bot "
           "qidirmaydi — ular ilovada. Qaror talab qiladigan xabarlar (chegirma, xarajat, o'tkazma, yangi qurilma) tugmasi bilan "
           "keladi va ularni o'chirib bo'lmaydi; qolganini «Sozlamalar» da o'zingizga moslaysiz. Bot ishlashi uchun Telegramni "
           "ilovada bir marta ulash kerak.",
    tekshirilgan="2026-11-29 · kod bilan solishtirilgan (o'quv salonida bot ishlamaydi)",
    bilim=bilim, urug=urug, topshiriq=topshiriq, tekshir=tekshir, sahna=sahna, savollar=lambda h: SAVOLLAR, mos=faqat_rahbar,
    ishora="Har vaziyatda o'ylang: javob xabarning o'zidami, «Libosa» tugmasidami yoki ilovadami?",
    xp=50,
)
