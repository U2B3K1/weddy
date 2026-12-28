import logging
import time

from datetime import timedelta

from django.core.management.base import BaseCommand, CommandError
from django.db import close_old_connections
from django.utils import timezone

from apps.notify import bot_menyu, bot_pul, telegram, til, yordam
from apps.notify.services import (korsat_tugma_ishla, kutayotganlarni_yubor, qurilma_start_ishla, start_ishla,
                                  start_ishla_platforma, tugma_ishla)

log = logging.getLogger(__name__)
# Telegramdagi buyruqlar ro'yxati (setMyCommands; «/» yozilganda chiqadi). Pastki menyu yo'q — «menyu» buyrug'i ham.
BUYRUQLAR = [{'command': 'pul', 'description': "Kassadagi yig'ilgan pulni olish (rahbar)"},
             {'command': 'yordam', 'description': "Qo'llab-quvvatlash: savol yoki muammo yozish"}]
# Telegram ilovasi ruscha odamlarga (language_code=ru) — ruscha tavsif
BUYRUQLAR_RU = [{'command': 'pul', 'description': 'Забрать деньги из кассы (руководитель)'},
                {'command': 'yordam', 'description': 'Поддержка: написать вопрос или проблему'}]
NAVBAT_MUDDATI = 8  # soniya: navbatdagi xabarlarni yuborish bir aylanishda shundan oshmaydi (tugmalar kutib qolmasin)
SEKIN = 3  # soniya: bundan uzoq ishlagan yangilanish jurnalga yoziladi
# getUpdates kutish muddati (long poll). 25 s edi: javobi yo'qolgan so'rov (serverdan Telegramga ulanish ba'zan
# osilib qoladi — jurnalda «Telegram xatosi: TimeoutError») botni 30 s «kar» qilardi, shu payt bosilgan tugma
# javobsiz qolardi. 10 s da eng yomon holat — 15 s; so'rovlar soni daqiqasiga 6 ta (Telegram uchun arzimas).
UZUN_SOROV = 10
OCHIRISH_MUDDATI = timedelta(hours=47)  # Telegram bot xabarini 48 soatgacha o'chira oladi


def _raqam(natija):
    return natija.get('message_id') if isinstance(natija, dict) else None


def _javob_yubor(chat_id, javob, tugmalar, tk):
    """`tugmalar` ro'yxat bo'lsa — inline tugmalar; lug'at bo'lsa — tayyor reply_markup (masalan, force_reply).

    Keyin o'chirsa bo'ladigan yuborilgan xabarlar raqamlarini qaytaradi. Javob kutayotgan so'rov (yoki eski menyuni olib
    tashlash belgisi) bilan ketgan xabar ro'yxatga kirmaydi: uni o'chirish so'rovni ham yo'qotishi mumkin."""
    if isinstance(tugmalar, dict):
        telegram.xabar_yubor(chat_id, javob, klaviatura=tugmalar, **tk)
        return []
    try:
        return [_raqam(telegram.xabar_yubor(chat_id, javob, tugmalar, **tk))]
    except telegram.TelegramXatosi:
        # «nusxa olish» tugmasini eski Telegram serveri/ilovasi tanimasa — xabar usiz baribir yetib borsin
        oddiy = [q for q in ([t for t in qator if 'copy_text' not in t] for qator in (tugmalar or [])) if q]
        if oddiy == (tugmalar or []):
            raise
        return [_raqam(telegram.xabar_yubor(chat_id, javob, oddiy or None, **tk))]


def _ekranni_almashtir(chat_id, yangilar, tk, foydalanuvchi_xabari=None):
    """Tugma bilan chaqirilgan yangi javob chiqdi: oldingi shunday javoblar va foydalanuvchining tugma xabari
    o'chiriladi, yangilari eslab qolinadi. Avtomatik xabarlar (eslatma, hisobot, so'rovlar) bu ro'yxatda yo'q — qoladi."""
    from apps.notify.models import MenyuXabari
    bot = (tk.get('token') or '').split(':')[0]
    eski = MenyuXabari.objects.filter(chat_id=chat_id, bot=bot, xizmat=False)
    chegara = timezone.now() - OCHIRISH_MUDDATI
    raqamlar = [r for r, vaqt in eski.values_list('xabar_id', 'yaratilgan') if vaqt > chegara]
    eski.delete()
    MenyuXabari.objects.bulk_create([MenyuXabari(chat_id=chat_id, bot=bot, xabar_id=r) for r in yangilar if r])
    if foydalanuvchi_xabari:
        raqamlar.append(foydalanuvchi_xabari)
    if raqamlar:
        _tinchgina('deleteMessages', chat_id=chat_id, message_ids=raqamlar[:100],
                   **({'_token': tk['token']} if tk.get('token') else {}))


def _xizmat_javobi(chat_id, javob, tk, foydalanuvchi_xabari=None):
    """Xizmat javobi (/start javobi, «yozish rejimi tugadi» kabi): oldingi xizmat javobi va (berilsa) foydalanuvchining
    buyruq xabari o'chiriladi — chatda bunday xabardan bittasi turadi (egasi: «chat to'lib ketayotgani yoqmayapti»).
    Eskisi faqat yangisi yuborilgach o'chadi. Tugmasiz xabar — telefonda qolgan eski pastki menyuni ham olib tashlaydi."""
    from apps.notify.models import MenyuXabari
    yangi = _raqam(telegram.xabar_yubor(chat_id, javob, **tk))
    bot = (tk.get('token') or '').split(':')[0]
    eski = MenyuXabari.objects.filter(chat_id=chat_id, bot=bot, xizmat=True)
    chegara = timezone.now() - OCHIRISH_MUDDATI
    raqamlar = [r for r, vaqt in eski.values_list('xabar_id', 'yaratilgan') if vaqt > chegara] if yangi else []
    if yangi:  # yangisi yetib bormagan bo'lsa eskisiga tegilmaydi
        eski.delete()
        MenyuXabari.objects.create(chat_id=chat_id, bot=bot, xabar_id=yangi, xizmat=True)
    if foydalanuvchi_xabari:
        raqamlar.append(foydalanuvchi_xabari)
    if raqamlar:
        _tinchgina('deleteMessages', chat_id=chat_id, message_ids=raqamlar[:100],
                   **({'_token': tk['token']} if tk.get('token') else {}))


def _xodim_matni(chat_id, matn):
    """Salon xodimi (eski) menyu tugmasi ham, buyruq ham bo'lmagan matn yozdi. Platforma egasi bunga kirmaydi (uning matnlari —
    sozlash javoblari), begona akkaunt ham (u /yordam ni bosadi)."""
    return bool(matn and not matn.startswith('/') and not bot_menyu.menyu_tugmasimi(matn) and not bot_menyu.egami(chat_id)
                and bot_menyu.xodimlar(chat_id))


def _erkin_savol(chat_id, matn, m=None):
    """Xodimning erkin matni — savol: yordamchi yoqilgan va o'zi javob bera oladigan bo'lsa. Ovozli xabari ham
    (`m` berilsa): yozilgan savol qabul qilinib, aytilgani «avval /yordam ni bosing» bilan qaytarilmasin."""
    from apps.notify import agent
    if _xodim_matni(chat_id, matn):
        return agent.avto_faol()
    ovoz = not matn and m is not None and (agent.xabar_fayli(m) or ('',))[0] == 'ovoz'
    return bool(ovoz and not bot_menyu.egami(chat_id) and bot_menyu.xodimlar(chat_id)
                and agent.media_mumkin() and agent.avto_faol())


def _suhbat_chati(u):
    """Yangilanishni yuborgan odamning shaxsiy chati (guruh — None): javoblar uning tilida ketadi."""
    if 'callback_query' in u:
        return (u['callback_query'].get('from') or {}).get('id')
    chat = (u.get('message') or {}).get('chat') or {}
    return chat.get('id') if chat.get('type') == 'private' else None


def yangilanishni_ishla(u, token=None):
    """Bitta Telegram yangilanishi: `/start <kod>`, buyruq, erkin matn (savol — yordamchiga) yoki xabar ostidagi tugma.

    Oxirgi javob matnini qaytaradi (test uchun; o'zbekchada — javob tili `til.suhbatda` da, yuborishda o'giriladi).
    """
    with til.suhbatda(_suhbat_chati(u)):
        return _ishla(u, token)


def _ishla(u, token=None):
    tk = {'token': token} if token else {}
    if 'message' in u:
        m = u['message']
        matn = (m.get('text') or '').strip()
        chat_id = m['chat']['id']
        if m['chat'].get('type') != 'private':
            # guruhlarda ishlamaydi (xabarlarda mijoz ma'lumoti bor) — faqat eganing qo'llab-quvvatlash guruhi
            return yordam.guruh_ishla(m, token) if m['chat'].get('type') == 'supergroup' else None
        javobga = (m.get('reply_to_message') or {}).get('text') or ''
        # Qo'llab-quvvatlash — boshqa ishlovlardan oldin: ega javobi chek, qidiruv yoki to'lov ma'lumotiga tushmasin,
        # rejimdagi foydalanuvchi xabari esa zakaz qidiruviga emas, egaga ketsin
        if m.get('reply_to_message') and bot_menyu.egami(chat_id) and yordam.ega_javobi(chat_id, m, token):
            return 'yordam:javob'
        # Libos/aksessuar tasdig'i so'roviga javob (tannarx) — qo'llab-quvvatlash rejimi va erkin savoldan oldin:
        # «1500000» kabi son savol bo'lib yordamchiga ketib qolmasin
        if matn and not matn.startswith('/') and bot_menyu.tasdiq_sorovimi(javobga):
            javob = None
            for javob, tugmalar in bot_menyu.tasdiq_javobi(chat_id, matn, javobga):
                _javob_yubor(chat_id, javob, tugmalar, tk)
            return javob
        if matn and not matn.startswith('/') and bot_pul.sorovimi(javobga):  # «Boshqa summa» javobi — son savolga ketmasin
            javob = None
            for javob, tugmalar in bot_pul.summa_javobi(chat_id, matn, javobga):
                _javob_yubor(chat_id, javob, tugmalar, tk)
            return javob
        buyruq = matn.split()[0].split('@')[0].lower() if matn.startswith('/') else ''
        if buyruq == '/pul':
            javob = None
            for javob, tugmalar in bot_pul.buyruq(chat_id):
                _javob_yubor(chat_id, javob, tugmalar, tk)
            return javob
        kod = matn[6:].strip() if buyruq == '/start' else ''
        if buyruq == '/yordam' or kod == 'yordam' or kod.startswith('y_'):
            javob, yangilar = None, []
            for javob, tugmalar in yordam.boshlash(chat_id, yordam.havola_xodimi(kod) if kod.startswith('y_') else None):
                yangilar += _javob_yubor(chat_id, javob, tugmalar, tk)
            # kirish matni — «ekran»: oldingi menyu va /yordam buyrug'i o'chadi, keyingi tugmada o'zi ham o'chadi
            # (savol-javoblar ro'yxatga kirmaydi — ular chatda qoladi)
            _ekranni_almashtir(chat_id, yangilar, tk, m.get('message_id'))
            return javob
        if buyruq == '/bekor':
            javob = ("💬 Qo'llab-quvvatlash yozish rejimi tugadi." if yordam.tugat(chat_id)
                     else "Bekor qilinadigan narsa yo'q.")
            _xizmat_javobi(chat_id, javob, tk, m.get('message_id'))
            return javob
        if (r := yordam.rejim(chat_id)):
            muddati_otgan = r.tugaydi <= timezone.now()
            # Menyu tugmasi, buyruq yoki chek so'roviga javob — rejimdan chiqadi va odatdagidek ishlanadi.
            # Raqam yoki telefonning o'zi ham oddiy xabar (egasi, 2026-11-29: «yuboraversin juda qimmatli malumot bo'lmaydi»)
            if buyruq or bot_menyu.menyu_tugmasimi(matn) or bot_menyu.chek_sorovimi(javobga):
                yordam.tugat(chat_id)
                if not muddati_otgan:
                    _xizmat_javobi(chat_id, "💬 Qo'llab-quvvatlash yozish rejimi tugadi.", tk)
            elif muddati_otgan and _erkin_savol(chat_id, matn, m):  # salon xodimi: har yozgani yoki aytgani — savol
                javob = None
                yordam.boshlash(chat_id)
                for javob, tugmalar in yordam.murojaat_qabul(chat_id, m, token):
                    _javob_yubor(chat_id, javob, tugmalar, tk)
                return javob or 'yordam:yuborildi'
            elif muddati_otgan:  # jimlikdan keyin yozilgan matn yoki fayl — egaga ketmaydi
                yordam.tugat(chat_id)
                javob = ("💬 Qo'llab-quvvatlash yozish rejimi 30 daqiqa jimlikdan keyin tugadi — bu xabar yuborilmadi. "
                         "Yana yozish uchun: /yordam.")
                _xizmat_javobi(chat_id, javob, tk)  # odamning xabari o'chirilmaydi: uni qayta yuborishi mumkin
                return javob
            else:
                javob = None
                for javob, tugmalar in yordam.murojaat_qabul(chat_id, m, token):
                    _javob_yubor(chat_id, javob, tugmalar, tk)
                return javob or 'yordam:yuborildi'
        if m.get('photo') or m.get('document'):  # rasm/fayl: faqat rahbarning to'lov cheki
            javob = None
            for javob, tugmalar in bot_menyu.chek_ishla(chat_id, m, javobga):
                _javob_yubor(chat_id, javob, tugmalar, tk)
            return javob
        if not matn and _erkin_savol(chat_id, matn, m):  # ulangan xodimning ovozli xabari — yozilgan savol kabi
            javob = None
            yordam.boshlash(chat_id)  # rejim jimgina yoqiladi — kirish matni yuborilmaydi
            for javob, tugmalar in yordam.murojaat_qabul(chat_id, m, token):
                _javob_yubor(chat_id, javob, tugmalar, tk)
            return javob or 'yordam:yuborildi'
        if not matn and yordam.xabar_turi(m) not in (None, 'matn'):  # ovozli xabar, stiker… — faqat qo'llab-quvvatlashda
            from apps.notify import agent as _ag
            if yordam.xabar_turi(m) in ('voice', 'audio') and _ag.avto_faol() and not _ag.ovoz_yoqilgan():
                javob = _ag.tilda(_ag.OVOZ_OCHIQ, _ag.chat_tili(chat_id))  # ovoz o'chirilgan: /yordam ga yuborish befoyda
            else:
                javob = "Ovozli xabar va boshqa fayllarni qo'llab-quvvatlashga yuborish uchun avval /yordam ni bosing."
            _xizmat_javobi(chat_id, javob, tk)
            return javob
        if kod.startswith('q_'):  # yangi qurilmani tasdiqlash havolasi
            javob, tugmalar = qurilma_start_ishla(chat_id, kod[2:])
            telegram.xabar_yubor(chat_id, javob, tugmalar, **tk)
            return javob
        if kod:  # ulash kodi: platforma egasi yoki xodim
            javob = start_ishla_platforma(chat_id, kod)
            if javob is None:
                javob = start_ishla(chat_id, kod)
            # chat shu kod bilan hozirgina ulandi — til suhbat boshida hali noma'lum edi
            telegram.xabar_yubor(chat_id, til.matn(javob, til.chat_tili(chat_id)), **tk)
            return javob
        if _erkin_savol(chat_id, matn):
            # Erkin matn — savol: yordamchi javob beradi (zakaz qidiruvi yo'q — bot salon bazasini o'qimaydi)
            javob = None
            yordam.boshlash(chat_id)  # rejim jimgina yoqiladi — kirish matni yuborilmaydi
            for javob, tugmalar in yordam.murojaat_qabul(chat_id, m, token):
                _javob_yubor(chat_id, javob, tugmalar, tk)
            return javob or 'yordam:yuborildi'
        if matn in ('/start', '/menu', '/menyu'):
            javob = (bot_menyu.start_matni(chat_id) if bot_menyu.egami(chat_id) or bot_menyu.xodimlar(chat_id)
                     else "Libosa boti. Ulash uchun ilovada «Telegramni ulash» tugmasini bosing.\n"
                          "Savol yoki muammo bo'lsa — /yordam (qo'llab-quvvatlash).")
            _xizmat_javobi(chat_id, javob, tk, m.get('message_id'))
            return javob
        javob = None
        # Eski menyu tugmasi: bosilgan tugma xabari va oldingi menyu javoblari o'chadi, menyuning o'zi ham
        # (`matn_ishla` javobi olib tashlash belgisi bilan keladi). Tugmasiz javob ham eski menyuni olib tashlaydi.
        menyu = bot_menyu.menyu_tugmasimi(matn)
        yangilar = []
        for javob, tugmalar in bot_menyu.matn_ishla(chat_id, matn, javobga):
            yangilar += _javob_yubor(chat_id, javob, tugmalar, tk)
        if menyu:
            _ekranni_almashtir(chat_id, yangilar, tk, m.get('message_id'))
        return javob
    if 'callback_query' in u:
        c = u['callback_query']
        kw = {'_token': token} if token else {}
        data = c.get('data') or ''
        if data.startswith(('m:', 'e:', 'tc:', 'yd:')):  # menyu, ega tugmasi, chek, qo'llab-quvvatlash — yangi xabar
            _tinchgina('answerCallbackQuery', callback_query_id=c['id'], **kw)
            javob = None
            tur = data.split(':')[0]
            ishlovchi = {'m': bot_menyu.tugma_ishla, 'e': bot_menyu.ega_tugma, 'tc': bot_menyu.chek_tugma,
                         'yd': lambda chat, _data: yordam.boshlash(chat)}[tur]
            yangilar = []
            for javob, tugmalar in ishlovchi(c['from']['id'], data):
                yangilar += _javob_yubor(c['from']['id'], javob, tugmalar, tk)
            # Bosilgan menyu (tugmalari bilan) chatda qolib ketmaydi. Qo'llab-quvvatlash kirish matni ham «ekran»:
            # keyingi tugmada o'chadi; savol-javoblar ro'yxatga kirmaydi — ular chatda qoladi
            _ekranni_almashtir(c['from']['id'], yangilar, tk)
            return javob
        if data.startswith('lt:'):  # libos/aksessuar «✅ Tasdiqlash»: tannarx so'rovi yangi xabar, asl xabar joyida qoladi
            _tinchgina('answerCallbackQuery', callback_query_id=c['id'], **kw)
            javob = None
            for javob, tugmalar in bot_menyu.tasdiq_tugma(c['from']['id'], data):
                _javob_yubor(c['from']['id'], javob, tugmalar, tk)
            return javob
        if data.startswith('po:'):  # «💰 Pulni olish»: hisob — yangi xabar; natija — shu xabarning o'zida, u chatda qoladi
            javob, yangilar, matn, tugmalar = bot_pul.tugma(c['from']['id'], data)
            _tinchgina('answerCallbackQuery', callback_query_id=c['id'], text=javob[:190], **kw)
            for yangi, belgi in yangilar:
                _javob_yubor(c['from']['id'], yangi, belgi, tk)
            if matn and c.get('message'):
                _tinchgina('editMessageText', chat_id=c['message']['chat']['id'], message_id=c['message']['message_id'],
                           text=matn, **({'reply_markup': {'inline_keyboard': tugmalar}} if tugmalar else {}), **kw)
            return matn or javob or (yangilar[-1][0] if yangilar else '')
        if data.startswith('ag:'):  # agent taklifi: yuborish / kerak emas / bazaga qo'shish (faqat ega)
            from apps.notify import agent
            javob = agent.tugma(c, token)
            _tinchgina('answerCallbackQuery', callback_query_id=c['id'], text=javob[:190], **kw)
            return javob
        if data.startswith(('s:', 'k:', 'b:')):  # sozlamalar, yashirin xabar, «Bugun» yangilash: o'sha xabar yangilanadi
            if data.startswith('s:'):
                javob, matn, tugmalar = bot_menyu.sozlama_tugma(c['from']['id'], data)
            elif data.startswith('b:'):
                javob, matn, tugmalar = bot_menyu.bugun_tugma(c['from']['id'], data)
            else:
                javob, matn, tugmalar = korsat_tugma_ishla(c['from']['id'], data[2:] if data[2:].isdecimal() else 0)
            _tinchgina('answerCallbackQuery', callback_query_id=c['id'], text=javob[:190], **kw)
            if matn and c.get('message'):
                _tinchgina('editMessageText', chat_id=c['message']['chat']['id'], message_id=c['message']['message_id'],
                           text=matn, **({'reply_markup': {'inline_keyboard': tugmalar}} if tugmalar else {}), **kw)
            return javob or matn
        javob = tugma_ishla(c['from']['id'], data)
        _tinchgina('answerCallbackQuery', callback_query_id=c['id'], text=javob[:190], **kw)
        if data.startswith('ot:') and data.endswith(':c'):  # chek rasmi alohida keldi — tugmalar joyida qoladi
            return javob
        if c.get('message'):  # tugmalarni olib tashlab, natijani yozib qo'yadi (ikki marta bosilmasligi uchun)
            xabar = c['message']
            manzil = {'chat_id': xabar['chat']['id'], 'message_id': xabar['message_id']}
            if 'text' in xabar or 'caption' not in xabar:
                _tinchgina('editMessageText', text=f"{xabar.get('text', '')}\n\n— {javob}", **manzil, **kw)
            else:  # rasm yoki fayl (to'lov cheki): matni — izohda
                _tinchgina('editMessageCaption', caption=f"{xabar['caption']}\n\n— {javob}"[:1024], **manzil, **kw)
        return javob
    return None


def _tinchgina(metod, **params):
    """Tugma javobi va xabarni tahrirlash. Xato amalni to'xtatmasin: bot band bo'lib qolganda tugma 15 soniyadan
    eskiradi («query is too old»), bir xil tanlov qayta bosilsa — «message is not modified». Ilgari shu xato
    butun javobni tashlab yuborardi va foydalanuvchi uchun bot «qotib» qolardi."""
    try:
        return telegram.api(metod, **params)
    except telegram.TelegramXatosi as e:
        log.warning('%s bajarilmadi: %s', metod, e)
        return None


def _tur(u):
    """Jurnal uchun yangilanish turi (matn yoki shaxsiy ma'lumotsiz): «xabar», «tugma:m» va h.k."""
    if 'callback_query' in u:
        return 'tugma:' + ((u['callback_query'].get('data') or '').split(':')[0] or '?')
    return 'xabar' if 'message' in u else next(iter(u.keys() - {'update_id'}), '?')


def daqiqalik_ishlar():
    """Bot jarayonida daqiqada bir: nazorat eslatmalari, kunni yopish, primerka eslatmasi. (737) Har qadam alohida —
    avval bittasi xato bersa (masalan, topshiriq eslatmasi), kun yopilmas va primerka eslatmasi (u faqat shu yerda)
    umuman ketmasdi; xato har daqiqada takrorlansa — hech qachon. Bot to'xtamaydi."""
    from apps.cash.avtomatik import smenalarni_yop
    from apps.cash.nazorat import tezkor_eslatmalar
    from apps.notify import yurak
    from apps.notify.management.commands.eslatmalarni_yuborish import _qadam, primerka_eslatmalari
    _qadam(yurak.ur, 'bot')
    _qadam(yurak.nazorat, 'bot')  # cron to'xtab qolgan bo'lsa — egaga
    _qadam(tezkor_eslatmalar)
    _qadam(smenalarni_yop)  # yopish soati kelgan salonlarda ochiq qolgan smena
    _qadam(primerka_eslatmalari)


class Command(BaseCommand):
    help = "Telegram botni ishga tushiradi (long polling): xodimni ulash va chegirma tugmalari."

    def handle(self, *args, **opts):
        """Platforma botini tinglaydi (bitta bot, bitta jarayon — ikkinchisi ishga tushsa Telegram 409 beradi).

        Token har aylanishda qayta o'qiladi: platforma egasi panelda tokenni almashtirsa, buyruqni
        qayta ishga tushirish shart emas.
        """
        if not telegram.barcha_tokenlar():
            self.stdout.write("Hozircha bot sozlanmagan (platforma paneli yoki .env). Kutilmoqda…")
        self.stdout.write("Telegram bot ishga tushdi. To'xtatish: Ctrl+C")
        offset = 0
        tekshirilgan = 0.0  # nazorat eslatmalari daqiqada ko'pi bilan bir marta
        buyruqlar_qoyildi = None  # Telegram menyusidagi buyruqlar shu token uchun qo'yilgan
        while True:
            try:
                # Uzoq yashaydigan jarayon: baza ulanishi uzilgan bo'lsa (Postgres qayta yoqilgan va h.k.) — yangisi
                # ochiladi. Aks holda har so'rov xato berib, bot qayta ishga tushirilguncha «qotib» turardi.
                close_old_connections()
                token = (telegram.barcha_tokenlar() or [None])[0]
                if not token:
                    time.sleep(15)
                    continue
                if buyruqlar_qoyildi != token:  # bir marta (token almashsa — qayta); xato botni to'xtatmaydi
                    buyruqlar_qoyildi = token
                    if not _tinchgina('setMyCommands', _token=token, commands=BUYRUQLAR):
                        self.stderr.write('Telegram menyusiga buyruqlarni qo\'yib bo\'lmadi')
                    _tinchgina('setMyCommands', _token=token, commands=BUYRUQLAR_RU, language_code='ru')
                    from apps.notify.miniilova import menyu_tugmasi  # «Menu» o'rnida — Telegram ichidagi ilova
                    tugma = menyu_tugmasi()
                    if tugma and not _tinchgina('setChatMenuButton', _token=token, menu_button=tugma):
                        self.stderr.write('Telegram ilovasi tugmasini qo\'yib bo\'lmadi')
                oraliq = time.monotonic()  # eslatma va navbat ishi: shu payt tugmalar kutib turadi
                if time.monotonic() - tekshirilgan >= 60:
                    tekshirilgan = time.monotonic()
                    daqiqalik_ishlar()
                try:
                    kutayotganlarni_yubor(muddat=NAVBAT_MUDDATI)
                except Exception as e:  # noqa: BLE001 — navbatdagi xato tinglashni to'xtatmasin
                    self.stderr.write(f'Navbatni yuborishda xato: {type(e).__name__}: {str(e)[:150]}')
                try:  # qo'llab-quvvatlash agenti: navbatdagi savollar (AI) alohida oqimda — tugmalar kutib qolmaydi
                    from apps.notify import agent
                    agent.navbatni_fonda_ishla()
                except Exception as e:  # noqa: BLE001 — agent xatosi botni to'xtatmasin
                    self.stderr.write(f'Agent navbatida xato: {type(e).__name__}')
                if (sarf := time.monotonic() - oraliq) >= SEKIN:
                    self.stderr.write(f'Sekin aylanish (eslatma/navbat): {sarf:.1f} s')
                try:
                    yangilanishlar = telegram.api('getUpdates', _token=token, offset=offset, timeout=UZUN_SOROV,
                                                  allowed_updates=['message', 'callback_query'])
                except telegram.TelegramXatosi as e:
                    self.stderr.write(f'Telegram xatosi: {e}')
                    time.sleep(1)
                    continue
                for u in yangilanishlar:
                    offset = u['update_id'] + 1
                    boshlandi = time.monotonic()
                    try:
                        yangilanishni_ishla(u, token)
                    except Exception as e:  # noqa: BLE001 — bitta yomon yangilanish botni to'xtatmasin
                        self.stderr.write(f'Yangilanishda xato ({_tur(u)}): {type(e).__name__}: {str(e)[:150]}')
                    sarf = time.monotonic() - boshlandi
                    if sarf >= SEKIN:
                        self.stderr.write(f'Sekin javob ({_tur(u)}): {sarf:.1f} s')
            except KeyboardInterrupt:
                break
            except Exception as e:  # noqa: BLE001 — baza yoki tarmoq uzilishi: biroz kutib, qaytadan
                self.stderr.write(f'Aylanishda xato: {type(e).__name__}: {str(e)[:150]}')
                time.sleep(3)
