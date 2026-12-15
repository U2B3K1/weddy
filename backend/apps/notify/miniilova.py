"""Telegram ichidagi kichik ilova (Mini App): «Bugun», «Sozlamalar», «To'lov» — botdagi xabarlarning chiroyli ko'rinishi.

Kirish Telegramning o'zi orqali: ilova ochilganda Telegram `initData` beradi (foydalanuvchi id si + bot tokeni bilan
imzo). Server imzoni tekshiradi va akkauntni botdagi kabi aniqlaydi (`bot_menyu.xodimlar`). Bu yerda faqat bot shu
akkauntga baribir ko'rsatadigan narsalar bor: xodim tokeni berilmaydi, zakaz, kassa va to'lov kiritish yo'q (kassadan
pul olish ham — hisobi chatga yuboriladi, tasdiq o'sha yerda) — ular asosiy ilovada ishonchli qurilma va PIN bilan himoyalangan.
"""
import hashlib
import hmac
import json
import time
from urllib.parse import parse_qsl

from django.utils import timezone
from rest_framework.exceptions import AuthenticationFailed, NotFound, PermissionDenied
from rest_framework.response import Response

from apps.tenants.models import Filial, Xodim, platforma_sozlama
from apps.tenants.views import OchiqView

from . import agent, bot_menyu, telegram, til
from .models import BilimMaqola
from .services import som

INITDATA_MUDDATI = 24 * 3600  # soniya: ilova ochilgandan keyin imzo shuncha vaqt yaroqli
R = Xodim.Rol.RAHBAR


def initdata_tekshir(init_data, token, hozir=None):
    """Telegram imzosini tekshiradi (core.telegram.org/bots/webapps — «Validating data») → foydalanuvchi id si yoki None."""
    if not init_data or not token or len(init_data) > 4096:
        return None
    try:
        juftlar = dict(parse_qsl(init_data, keep_blank_values=True, strict_parsing=True))
    except ValueError:
        return None
    imzo = juftlar.pop('hash', '')
    tekst = '\n'.join(f'{k}={v}' for k, v in sorted(juftlar.items()))
    kalit = hmac.new(b'WebAppData', token.encode(), hashlib.sha256).digest()
    if not hmac.compare_digest(hmac.new(kalit, tekst.encode(), hashlib.sha256).hexdigest().encode(), imzo.encode()):
        return None
    hozir = hozir or time.time()
    try:
        vaqt = int(juftlar.get('auth_date', ''))
        uid = int(json.loads(juftlar.get('user', '')).get('id'))
    except (ValueError, TypeError, AttributeError):
        return None
    if not (hozir - INITDATA_MUDDATI <= vaqt <= hozir + 60):
        return None
    return uid


def foydalanuvchi(request):
    """`Authorization: tma <initData>` → Telegram foydalanuvchi id si. Akademiya manzilida ishlamaydi."""
    from apps.akademiya.host import akademiya_hostmi
    if akademiya_hostmi(request):
        raise NotFound()
    sarlavha = request.headers.get('Authorization', '')
    uid = initdata_tekshir(sarlavha[4:], telegram.token_ol()) if sarlavha.startswith('tma ') else None
    if uid is None:
        raise AuthenticationFailed("Ilovani Telegram ichidan qayta oching.")
    return uid


def _xodim(uid, xodim_id):
    x = next((x for x in bot_menyu.xodimlar(uid) if str(x.id) == str(xodim_id)), None)
    if x is None:
        raise PermissionDenied("Bu amal sizga ruxsat etilmagan.")
    return x


def _tolov(x):
    from .ilova_malumot import tolov_malumot
    malumot = platforma_sozlama().tolov_malumoti.strip()
    kutilmoqda, oxirgi = bot_menyu.tolov_holati(x.salon)
    d = tolov_malumot(x, malumot, oxirgi, kutilmoqda)
    d['bor'] = bool(malumot)  # to'lov ma'lumoti kiritilmagan bo'lsa ilova «egasi bilan bog'laning» deydi
    return d


def _tilda(d, t):
    """Ilova ma'lumotidagi server matnlari `t` tilida (docs/TIL_TZ.md, 5-bosqich). Faqat nomlangan maydonlar o'giriladi:
    kalitlar bir harfli va bir xil harf turli ekranda boshqa narsa (kod qiymatlari, salon nomi, ega kiritgan to'lov
    matni) — ularga tegilmaydi."""
    if t != 'ru' or not d:
        return d
    d = dict(d)
    if 'g' in d:  # sozlama: xabar guruhlari va muhim toifalar nomlari
        d['g'] = [[k, til.matn(nom, t), *qolgan] for k, nom, *qolgan in d['g']]
        d['m'] = [[k, til.matn(nom, t), *qolgan] for k, nom, *qolgan in d['m']]
    if 'u' in d:  # bugun: naqdsiz to'lov usullari nomlari
        d['u'] = [[til.matn(nom, t), summa] for nom, summa in d['u']]
    if 'o' in d and 'k' in d:  # to'lov: obuna holati, tarif va oxirgi to'lov qatorlari, tarif tanlovi ogohlantirishlari
        d.update({k: til.matn(d[k], t) for k in ('o', 'n', 'l', 'ku')})
        d['tf'] = [{**v, 'og': til.matn(v['og'], t)} for v in d.get('tf', [])]
    return d


def xodim_holati(x, t='uz'):
    """Bitta salon uchun ilova ko'radigan hamma narsa (ilova_malumot.py), `t` tilida."""
    from .ilova_malumot import bugun_malumot, sozlama_malumot
    rahbar = x.rol == R
    return {'id': x.id, 'ism': x.ism, 'rol': x.rol, 'salon': x.salon.nomi, 'salon_id': x.salon_id,
            'bugun': _tilda(bugun_malumot(x.salon, x.id), t) if rahbar else None,
            'kun': None if rahbar else til.matn(bot_menyu.bugun_matni(x), t),  # sotuvchi/kassir: bugungi ishlar matni
            'sozlama': _tilda(sozlama_malumot(x), t),
            'tolov': _tilda(_tolov(x), t) if rahbar else None}


def _javob(data, t):
    """Javobdagi xabar (`javob`, `detail`) — foydalanuvchi tilida; renderer qayta o'girmaydi (`til_tayyor`)."""
    holat = data.pop('_status', 200)
    r = Response({k: til.matn(v, t) if k in ('javob', 'detail') else v for k, v in data.items()}, status=holat)
    r.til_tayyor = True
    return r


class TgHolatView(OchiqView):
    """GET — shu Telegram akkauntiga ulangan salonlar va har birining holati."""
    def get(self, request):
        uid = foydalanuvchi(request)
        ega = bot_menyu.egami(uid)
        t = til.chat_tili(uid)  # ilova tili — botdagi bilan bir xil (xodim profilidagi til; ega — o'zbekcha)
        return _javob({'til': t, 'xodimlar': [xodim_holati(x, t) for x in bot_menyu.xodimlar(uid)],
                       'ega': ega, 'platforma': platforma_holati() if ega else None}, t)


class TgSozlamaView(OchiqView):
    """POST {xodim, bolim, qiymat} — botdagi sozlama tugmasi bilan bir xil tekshiriladi va saqlanadi."""
    def post(self, request):
        uid = foydalanuvchi(request)
        x = _xodim(uid, request.data.get('xodim'))
        bolim, qiymat = str(request.data.get('bolim', '')), str(request.data.get('qiymat', ''))
        if not bolim or not qiymat or ':' in bolim + qiymat:
            raise PermissionDenied("Bu amal sizga ruxsat etilmagan.")
        javob, sahifa, _ = bot_menyu.sozlama_tugma(uid, f's:{x.id}:{bolim}:{qiymat}')
        if sahifa is None:
            raise PermissionDenied(javob)
        x.refresh_from_db()
        from .ilova_malumot import sozlama_malumot
        t = til.chat_tili(uid)
        return _javob({'javob': javob, 'sozlama': _tilda(sozlama_malumot(x), t)}, t)


class TgTolovView(OchiqView):
    """POST {xodim, amal: 'chek'} — bot chatda chek rasmini so'raydi (rasm yoki PDF chatda yuboriladi, egaga boradi)."""
    def post(self, request):
        uid = foydalanuvchi(request)
        x = _xodim(uid, request.data.get('xodim'))
        if x.rol != R:
            raise PermissionDenied("Bu amal faqat salon rahbariga ruxsat etilgan.")
        if request.data.get('amal') != 'chek':  # «To'ladim (cheksiz)» olib tashlangan — to'lov faqat chek bilan
            raise PermissionDenied("Noma'lum amal.")
        tarif = request.data.get('tarif')  # yangi tarif uchun chek (botdagi «Tarifni o'zgartirish» bilan bir xil)
        if tarif is not None and not str(tarif).isdecimal():
            raise PermissionDenied("Noma'lum amal.")
        ((matn, belgi),) = bot_menyu.chek_tugma(uid, f'tc:{x.id}:c:{tarif}' if tarif is not None else f'tc:{x.id}')
        if not belgi:  # tarif topilmadi va h.k. — chatga yuborilmaydi
            return _javob({'detail': matn, '_status': 400}, til.chat_tili(uid))
        t = til.chat_tili(uid)
        if not _chatga(uid, matn, belgi):
            return _javob({'detail': "Bot xabar yubora olmadi. Birozdan keyin qayta urinib ko'ring.", '_status': 503}, t)
        return _javob({'javob': "Chatga qayting: bot chek rasmini so'radi."}, t)


class TgPulView(OchiqView):
    """POST {xodim} — «💰 Pulni olish»: kassadagi yig'ilgan pul hisobi tugmalari bilan chatga yuboriladi, rahbar chatda tasdiqlaydi."""
    def post(self, request):
        from .bot_pul import korsat
        uid = foydalanuvchi(request)
        x = _xodim(uid, request.data.get('xodim'))
        if x.rol != R:
            raise PermissionDenied("Bu amal faqat salon rahbariga ruxsat etilgan.")
        t = til.chat_tili(uid)
        for matn, tugmalar in korsat(x):
            if not _chatga(uid, matn, {'inline_keyboard': tugmalar} if tugmalar else None):
                return _javob({'detail': "Bot xabar yubora olmadi. Birozdan keyin qayta urinib ko'ring.", '_status': 503}, t)
        return _javob({'javob': "Chatga qayting: kassadagi pul hisobi yuborildi."}, t)


class TgYordamView(OchiqView):
    """POST {xodim?} — qo'llab-quvvatlash: botdagi «/yordam» bilan bir xil rejim yoqiladi, savol chatda yoziladi
    (matn, skrinshot, ovozli xabar) va platforma egasiga boradi; javob ham shu chatga keladi."""
    def post(self, request):
        from . import yordam
        uid = foydalanuvchi(request)
        if bot_menyu.egami(uid):
            raise PermissionDenied("Siz platforma egasisiz: murojaatlar sizga keladi.")
        xid = request.data.get('xodim')
        x = _xodim(uid, xid) if xid else None
        ((matn, _),) = yordam.boshlash(uid, x)
        t = til.chat_tili(uid)
        if matn not in (yordam.SAVOL_MATNI, yordam.SAVOL_MATNI_BOT):  # ega manzili yo'q va h.k.
            return _javob({'detail': matn, '_status': 503}, t)
        if not _chatga(uid, matn):
            yordam.tugat(uid)
            return _javob({'detail': "Bot xabar yubora olmadi. Birozdan keyin qayta urinib ko'ring.", '_status': 503}, t)
        return _javob({'javob': "Chatga qayting va savolingizni yozing."}, t)


def _chatga(uid, matn, belgi=None):
    """Ilovadan turib chatga xabar (chek so'rovi, qo'llab-quvvatlash kirishi) — botdagidek odamning tilida."""
    try:
        with til.suhbatda(uid):
            telegram.api('sendMessage', chat_id=uid, text=matn, **({'reply_markup': belgi} if belgi else {}))
        return True
    except telegram.TelegramXatosi:
        return False


# ---------- platforma egasi ----------

def _sana(d):
    return f'{timezone.localtime(d):%d.%m.%Y %H:%M}' if d else ''


def salon_holati(s, bugun):
    """Salon kartasi: holat, obuna, tarif, rahbarlar, oxirgi to'lov va to'lov kiritish takliflari (1/3/6/12 oy)."""
    from apps.tenants import obuna
    from apps.tenants.models import ObunaTolovi
    muddat = s.obuna_muddati()
    oxirgi = ObunaTolovi.objects.filter(salon=s, holat=ObunaTolovi.Holat.QABUL).order_by('-qaror_vaqt').first()
    return {
        'id': s.id, 'nomi': s.nomi, 'holat': s.holat, 'holat_nomi': s.get_holat_display(),
        'obuna': bot_menyu.obuna_holati_matni(s, bugun), 'qolgan': (muddat - bugun).days if muddat else None,
        'tarif': s.tarif.nomi if s.tarif_id else '', 'narx': s.tarif.oylik_narx if s.tarif_id else 0,
        'tarif_id': s.tarif_id, 'premium': bool(s.tarif_id and s.tarif.brending),
        'rahbarlar': [{'ism': x.ism, 'tg': bool(x.telegram_id)}
                      for x in Xodim.objects.filter(salon=s, rol=R, faol=True).order_by('id')[:3]],
        'telefon': s.rahbar_telefon, 'xodimlar': Xodim.objects.filter(salon=s, faol=True).count(),
        'filiallar': Filial.objects.filter(salon=s, faol=True).count(),
        'oxirgi': (f"{timezone.localtime(oxirgi.qaror_vaqt):%d.%m.%Y} — {oxirgi.oylar} oy"
                   + (f', {som(oxirgi.summa)}' if oxirgi.summa else '')) if oxirgi else '',
        'kutilmoqda': ObunaTolovi.objects.filter(salon=s, holat=ObunaTolovi.Holat.KUTILMOQDA).exists(),
        'kod': bot_menyu._muddat_kodi(s),  # tasdiq paytida obuna o'zgargan bo'lsa — ikki marta uzaymaydi
        'takliflar': [{'oy': oy, 'summa': obuna.standart_summa(s, oy), 'yangi': f'{obuna.keyingi_muddat(s, oy):%d.%m.%Y}'}
                      for oy in bot_menyu.TOLOV_OYLARI],
    }


def _holat():
    """Statistika paneli: fon vazifalari, zaxira nusxa, xabar navbati, bot tugmalari (30 kun)."""
    h = bot_menyu.holat_malumoti()
    return {'vazifalar': [{'nom': v['nom'], 'vaqt': _soat(v['vaqt']), 'toxtagan': v['toxtagan']} for v in h['vazifalar']],
            'zaxira': _sana(h['zaxira']), 'zaxira_eski': h['zaxira_eski'], 'navbat': h['navbat'], 'xato': h['xato'],
            'tugmalar': h['tugmalar'], 'muammo': h['muammo'], 'vaqt': _soat(h['hozir'])}


def _soat(d):
    """Bugun bo'lsa «14:32», aks holda «26.11 14:32»."""
    if not d:
        return ''
    d = timezone.localtime(d)
    return f'{d:%H:%M}' if d.date() == timezone.localdate() else f'{d:%d.%m %H:%M}'


def platforma_holati():
    """Ega ko'radigan hamma narsa: botdagi «🏢 Platforma» xabari va uning tugmalari ortidagi ma'lumot."""
    from datetime import timedelta

    from django.db.models import Count, Q, Sum

    from apps.tenants.models import Ariza, ObunaTolovi, PlatformaElon, Tarif

    from . import yurak
    from .yordam import javobsizlar
    bugun = timezone.localdate()
    salonlar = list(bot_menyu._platforma_salonlari().select_related('tarif')[:bot_menyu.SALON_ROYXAT_MAKS])
    oy = ObunaTolovi.objects.filter(holat=ObunaTolovi.Holat.QABUL, qaror_vaqt__year=bugun.year,
                                    qaror_vaqt__month=bugun.month)
    kutayotgan = (ObunaTolovi.objects.filter(holat=ObunaTolovi.Holat.KUTILMOQDA)
                  .select_related('salon', 'xodim').order_by('id')[:10])
    arizalar = list(Ariza.objects.filter(korilgan=False).order_by('id')[:bot_menyu.ARIZA_MAKS])
    return {
        'toxtagan': [sarlavha for _, sarlavha, _, _ in yurak.toxtaganlar()],
        'holat': _holat(),
        'salonlar': [salon_holati(s, bugun) for s in salonlar],
        'salonlar_soni': bot_menyu._platforma_salonlari().count(),  # ro'yxat SALON_ROYXAT_MAKS bilan kesilgan
        'yaqin': len(bot_menyu.obuna_qatorlari(bugun, bugun, bugun + timedelta(days=7))),
        'tugagan': len(bot_menyu.obuna_qatorlari(bugun, None, bugun - timedelta(days=1))),
        'oy_soni': oy.count(), 'oy_summa': oy.aggregate(s=Sum('summa'))['s'] or 0,
        'kutayotgan_soni': ObunaTolovi.objects.filter(holat=ObunaTolovi.Holat.KUTILMOQDA).count(),  # ro'yxat 10 ta bilan kesilgan
        'kutayotgan': [{'salon_id': t.salon_id, 'salon': t.salon.nomi, 'vaqt': _sana(t.yaratilgan),
                        'chek': bool(t.chek_fayl), 'xodim': t.xodim.ism if t.xodim_id else ''} for t in kutayotgan],
        'arizalar': [{'id': a.id, 'vaqt': _sana(a.yaratilgan), 'tur': a.get_tur_display(), 'ism': a.ism,
                      'telefon': a.telefon, 'salon': a.salon_nomi, 'xabar': a.xabar[:300]} for a in arizalar],
        'arizalar_soni': Ariza.objects.filter(korilgan=False).count(),
        'javobsiz': javobsizlar(),
        'tolov_malumoti': platforma_sozlama().tolov_malumoti,
        'tariflar': [{'id': t.id, 'nomi': t.nomi, 'narx': t.oylik_narx, 'premium': t.brending,
                      'xodim_limit': t.xodim_limit, 'filial_limit': t.filial_limit, 'salonlar': t.n}
                     for t in Tarif.objects.filter(faol=True).annotate(n=Count('salonlar', filter=Q(salonlar__oquv=False, salonlar__chiqish_sanasi__isnull=True))).order_by('oylik_narx', 'nomi')],
        'elonlar': [{'id': e.id, 'matn': e.matn, 'matn_ru': e.matn_ru, 'kimga': e.kimga,
                     'salon': e.salon.nomi if e.salon_id else '', 'telegram_soni': e.telegram_soni, 'vaqt': _sana(e.yaratilgan),
                     'rasm': e.rasm.url if e.rasm else ''}
                    for e in PlatformaElon.objects.select_related('salon')[:10]],
        'bilim': [{'id': m.id, 'savol': m.savol, 'javob': m.javob, 'faol': m.faol, 'manba': m.manba}
                  for m in BilimMaqola.objects.order_by('faol', 'savol')],
        'agent': {'yoqilgan': platforma_sozlama().agent_yoqilgan, 'kalit': agent.sozlangan(),
                  'avto': platforma_sozlama().agent_avto, 'hafta': agent.hafta_statistikasi()},
        'javobsiz_savollar': agent.javobsiz_savollar(),
    }


class TgEgaView(OchiqView):
    """POST {amal, ...} — faqat platforma egasi: obuna to'lovi kiritish, so'rovlarni ko'rildi qilish, to'lov ma'lumoti."""
    def post(self, request):
        uid = foydalanuvchi(request)
        if not bot_menyu.egami(uid):
            raise PermissionDenied("Bu amal faqat platforma egasiga ruxsat etilgan.")
        d, amal = request.data, request.data.get('amal')
        if amal == 'tolov':  # botdagi «✅ Ha, N oy kiritish» bilan bir xil: muddat kodi mos kelmasa — «tasdiq eskirgan»
            try:
                salon, oylar, kod = int(d.get('salon')), int(d.get('oylar')), int(d.get('kod'))
            except (TypeError, ValueError):
                raise PermissionDenied("Noma'lum amal.")
            ((javob, _),) = bot_menyu._tolov_kirit(salon, oylar, kod)
        elif amal == 'tarif':  # botdagi «📦 Tarifni almashtirish» bilan bir xil; rahbarga xabar boradi
            from apps.tenants import obuna
            try:
                salon, tarif = int(d.get('salon')), int(d.get('tarif'))
            except (TypeError, ValueError):
                raise PermissionDenied("Noma'lum amal.")
            try:
                s = obuna.tarif_almashtir(salon, tarif, kim='Mini App')
                javob = f"{s.nomi}: tarif endi «{s.tarif.nomi}». Rahbarga xabar boradi."
            except obuna.ObunaXatosi as e:
                javob = str(e)
        elif amal in ('tarif_yarat', 'tarif_saqla'):  # veb paneldagi «Tariflar» bilan bir xil (obuna.tarif_yarat/tahrir)
            from apps.tenants import obuna
            from apps.tenants.views_platforma import TarifTahrirS, TarifYaratS
            maydonlar = {k: d[k] for k in ('nomi', 'oylik_narx', 'xodim_limit', 'filial_limit', 'brending') if k in d}
            ser = (TarifYaratS if amal == 'tarif_yarat' else TarifTahrirS)(data=maydonlar)
            if not ser.is_valid():
                javob = "Maydonlarni tekshiring: nomi, oylik narx (0 dan), xodim limiti (1–50), filial limiti (1–10)."
            else:
                try:
                    if amal == 'tarif_yarat':
                        t = obuna.tarif_yarat(ser.validated_data)
                        javob = f"«{t.nomi}» tarifi qo'shildi."
                    else:
                        if not str(d.get('id', '')).isdecimal():
                            raise PermissionDenied("Noma'lum amal.")
                        t = obuna.tarif_tahrir(int(d['id']), ser.validated_data)
                        javob = f"«{t.nomi}» tarifi saqlandi."
                except obuna.ObunaXatosi as e:
                    javob = str(e)
        elif amal == 'elon_yubor':  # veb paneldagi «E'lonlar» bilan bir xil (apps/tenants/elon.py)
            from apps.tenants import elon
            from apps.tenants.views_platforma import ElonS
            ser = ElonS(data={k: d[k] for k in ('matn', 'matn_ru', 'kimga', 'salon_id', 'telegram', 'rasm') if k in d})
            if not ser.is_valid():
                javob = "Matnni tekshiring: bo'sh bo'lmasin va 1500 belgidan oshmasin."
            else:
                try:
                    e, soni = elon.elon_yubor(ser.validated_data, kim='Mini App')
                    javob = (f"E'lon yuborildi: {soni} xodimning qo'ng'iroqchasida ko'rinadi, "
                             f"{e.telegram_soni} tasiga Telegram orqali boradi.")
                except elon.ElonXatosi as x:
                    javob = str(x)
        elif amal == 'elon_ochir':
            from apps.tenants import elon
            if not str(d.get('id', '')).isdecimal():
                raise PermissionDenied("Noma'lum amal.")
            try:
                elon.elon_ochir(int(d['id']))
                javob = "E'lon olib tashlandi."
            except elon.ElonXatosi as x:
                javob = str(x)
        elif amal == 'ariza_ok':
            from apps.tenants.models import Ariza
            gacha = str(d.get('gacha', ''))
            if not gacha.isdecimal():
                raise PermissionDenied("Noma'lum amal.")
            n = Ariza.objects.filter(korilgan=False, id__lte=int(gacha)).update(korilgan=True)
            javob = f"{n} ta so'rov ko'rildi deb belgilandi."
        elif amal == 'tolov_malumoti':
            matn = str(d.get('matn') or '').strip()
            if matn:
                ((javob, _),) = bot_menyu.tolov_malumotini_saqla(matn)
                javob = 'Saqlandi' if javob.startswith('✅') else javob  # xato bo'lsa (juda uzun) — sababi
            else:
                s = platforma_sozlama()
                s.tolov_malumoti = ''
                s.save(update_fields=['tolov_malumoti'])
                javob = "To'lov ma'lumoti o'chirildi."
        elif amal == 'bilim_saqla':  # bilim bazasi: yangi yoki tahrir; `faol` — agent ishlatadimi
            savol, matn = str(d.get('savol') or '').strip(), str(d.get('javob') or '').strip()
            if not savol or not matn or len(savol) > 300 or len(matn) > 2000:
                raise PermissionDenied("Savol (300 belgigacha) va javob (2000 belgigacha) to'ldirilishi kerak.")
            mid = d.get('id')
            m = BilimMaqola.objects.filter(id=mid).first() if str(mid or '').isdecimal() else None
            if mid and not m:
                raise NotFound()
            m = m or BilimMaqola(manba=BilimMaqola.Manba.QOLDA)
            m.savol, m.javob, m.faol = savol, matn, bool(d.get('faol'))
            m.save()
            if str(d.get('taklif') or '').isdecimal():  # «javob bera olmagan savol» dan yozilgan maqola — savol ro'yxatdan chiqadi
                agent.savolni_yop(int(d['taklif']))
            javob = 'Saqlandi'
        elif amal == 'savol_yop':  # «bot javob bera olmagan savollar»: bu savol uchun maqola kerak emas
            n = agent.savolni_yop(int(d['id'])) if str(d.get('id') or '').isdecimal() else 0
            javob = "Ro'yxatdan olib tashlandi" if n else 'Topilmadi'
        elif amal == 'bilim_qoralamalar':  # tekshirilmagan qoralamalarni birdan yoqish (tasdiq rejimida har javobni ega ko'radi)
            n = BilimMaqola.objects.filter(faol=False, manba=BilimMaqola.Manba.QORALAMA).update(faol=True)
            javob = f'{n} ta qoralama yoqildi'
        elif amal == 'bilim_ochir':
            n = BilimMaqola.objects.filter(id=d.get('id') if str(d.get('id') or '').isdecimal() else 0).delete()[0]
            javob = "O'chirildi" if n else 'Topilmadi'
        else:
            raise PermissionDenied("Noma'lum amal.")
        return Response({'javob': javob, 'platforma': platforma_holati()})


def ilova_manzili():
    """Mini App manzili (https shart): asosiy sayt + `/tg`. Lokalda https yo'q — '' (menyu tugmasi qo'yilmaydi)."""
    from django.conf import settings
    sayt = next((o for o in settings.CORS_ALLOWED_ORIGINS if o.startswith('https://') and 'academy.' not in o), '')
    return f'{sayt}/tg' if sayt else ''


def menyu_tugmasi():
    """Chatdagi «Menu» tugmasi o'rniga «Libosa» — Telegram ichidagi ilovani ochadi (barcha chatlar uchun)."""
    manzil = ilova_manzili()
    if not manzil:
        return None
    return {'type': 'web_app', 'text': 'Libosa', 'web_app': {'url': manzil}}
