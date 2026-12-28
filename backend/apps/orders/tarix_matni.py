"""Zakaz o'zgarishlar tarixini odam tilidagi matnga aylantirish (A-18).

Bazada yozuvlar o'zgarmaydi (eski/yangi — xom qiymatlar, rahbarga Telegram xabari ham shulardan); ekranga chiqadigan
matn shu yerda yig'iladi: summalar «2 500 000 so'm», sanalar «24.11.2026», holat va eslatma kodlari — nomi bilan.
"""
import re

from .models import Zakaz

NOMLAR = {
    'sana_kochirildi': "Sana ko'chirildi", 'libos_almashtirildi': 'Libos almashtirildi',
    'aksessuar_qoshildi': "Aksessuar qo'shildi", 'aksessuar_olib_tashlandi': 'Aksessuar olib tashlandi',
    'xizmat_qoshildi': "Salonchi xizmati qo'shildi", 'xizmat_ozgardi': "Xizmat narxi o'zgardi", 'xizmat_salonchi': "Xizmat salonchisi o'zgardi",
    'xizmat_olib_tashlandi': 'Salonchi xizmati olib tashlandi',
    'moslash_narxi': 'Moslash narxi', 'bekor_qilindi': 'Bekor qilindi', 'avtomatik_bekor': "O'zi bekor bo'ldi",
    'boglandi': "Mijoz bilan bog'lanildi", 'tolov_tuzatildi': "To'lov tuzatildi",
    # C-05 (R3): pul va qaror harakatlari ham tarixda
    'chegirma_soraldi': "Chegirma so'raldi", 'chegirma_qarori': 'Chegirma', 'promokod': 'Promokod',
    'berildi': 'Libos berildi', 'qaytarildi': 'Libos qaytarildi', 'qarz_tolandi': "Qarz to'landi",
    'otkazma_kelmadi': "O'tkazma kelmadi", 'salonchi': 'Salonchi', 'chegirma_olib_tashlandi': 'Chegirma olib tashlandi',
    'dona_almashtirildi': 'Aksessuar donasi almashtirildi',
}
ESLATMA_TURLARI = {
    'olib_ketish_ertaga': 'ertaga olib ketish', 'qaytarish_bugun': 'bugun qaytarish', 'kechikdi': 'kechikkan qaytarish',
    'primerka_bugun': 'bugungi primerka', 'primerka_ertaga': 'ertangi primerka', 'bron_tugayapti': 'bron tugayapti',
}


def _som(n):
    return f'{int(n):,}'.replace(',', ' ') + " so'm"


def _sanalar(s):
    """2026-11-24 → 24.11.2026"""
    return re.sub(r'\b(\d{4})-(\d{2})-(\d{2})\b', r'\3.\2.\1', s)


def _summalar(s):
    """Uzun xom sonlar → «2 500 000 so'm». QA-14: so'z ichidagi raqam (pasport «AA1234567», artikul), telefon («+998…»),
    sana qismi va kasr pul emas — o'zgarmaydi."""
    return re.sub(r'(?<![\w.+\-])(\d{4,})(?![\w.\-])', lambda m: _som(m.group(1)), _sanalar(s))


# (730) Har bo'lak — alohida to'liq f-satr (ruscha andozasi bor): ruscha xodimga qator «; » va « → » bo'yicha bo'lib
# o'giriladi (notify/til.py `_qator`). Faqat qiymatlardan iborat qolip («{qism}; {narx}») andoza bo'la olmaydi
def _xom(s):
    """Andozada «o'girilmasin» belgisi: libos, aksessuar, xizmat, promokod nomi — salonning o'z ma'lumoti."""
    return s


def _qaytdi(qaytdi):
    return f'mijozga qaytarildi {_som(qaytdi)}'


def _garov_bolagi(q):
    if q.startswith('pul ') and q[4:].isdecimal():
        return f'pul {_som(q[4:])}'
    if q.startswith('hujjat '):
        return f'hujjat {_xom(q[7:])}'  # hujjat turi va raqami — xom (QA-14)
    if q.startswith('tillo '):
        return f'tillo {_xom(q[6:])}'  # tavsif va og'irlik — xom
    return _summalar(q)


def _zalog_matni(s):
    """Berish tarixi «garov: pul 1000000; hujjat pasport 1234567; tillo uzuk 5.00 g» — summa faqat pul garovida;
    hujjat raqami (faqat raqamlardan iborat bo'lsa ham) va tillo og'irligi xom qoladi (QA-14)."""
    boshi, _, qismlar = s.partition('garov: ')
    if not _:
        return _summalar(s)
    bolaklar = [_garov_bolagi(q) for q in qismlar.split('; ') if q]
    if not bolaklar:
        return boshi.strip()
    return boshi + '; '.join([f'garov: {bolaklar[0]}'] + bolaklar[1:])


def _chegirma_bolagi(q):
    """chegirma_olib_tashlandi / chegirma_qarori qismlari (orders/changes.py, discounts.py, promo.py yozadi)."""
    if m := re.fullmatch(r"so'rov (\S+)", q):
        return f"so'rov {_miqdor(m.group(1))}"
    if m := re.fullmatch(r"so'ralgan (\S+) \((.+)\)", q):
        return f"so'ralgan {_miqdor(m.group(1))} ({_xom(m.group(2))})"
    if m := re.fullmatch(r"so'ralgan (\S+)", q):
        return f"so'ralgan {_miqdor(m.group(1))}"
    if m := re.fullmatch(r'chegirma −(\d+)', q):
        return f'chegirma −{_som(m.group(1))}'
    if m := re.fullmatch(r'promokod (\S+) −(\d+)', q):
        return f'promokod {_xom(m.group(1))} −{_som(m.group(2))}'
    if m := re.fullmatch(r'tayyor chegirma «(.*)»: −(\d+)', q):
        return f'tayyor chegirma «{_xom(m.group(1))}»: −{_som(m.group(2))}'
    if m := re.fullmatch(r'tasdiqlandi: −(\d+), jami (\d+)', q):
        return f'tasdiqlandi: −{_som(m.group(1))}, jami {_som(m.group(2))}'
    if m := re.fullmatch(r'jami (\d+)', q):
        return f'jami {_som(m.group(1))}'
    return _summalar(q)


def _miqdor(s):
    return s if s.endswith('%') or not s.isdecimal() else _som(s)


def _holat(kod):
    try:
        return Zakaz.Holat(kod).label
    except ValueError:
        return kod


def _jami(s):
    """«L021 (jami 2500000)» → («L021», 2500000); jami bo'lmasa (s, None)."""
    m = re.match(r'^(.*?)\s*\(?jami (\d+)\)?$', s.strip())
    return (m.group(1).strip(), int(m.group(2))) if m else (s, None)


def tarix_matni(harakat, eski, yangi):
    """(nomi, matn) — «Sana ko'chirildi», «24.11.2026 – 25.11.2026 → 26.11.2026 – 27.11.2026»."""
    nomi = NOMLAR.get(harakat, harakat.replace('_', ' ').capitalize())
    eski, yangi = str(eski or ''), str(yangi or '')
    # 2026-11-10 gacha yozilgan tarixda «zalog» so'zi ishlatilgan — ekranda hamma joyda «garov»
    eski, yangi = eski.replace('zalog', 'garov'), yangi.replace('zalog', 'garov')
    if harakat == 'bekor_qilindi':
        m = re.search(r'qaytarildi (\d+) \((\d+)%\), ushlab qolindi (\d+)', yangi)
        if m:
            qaytdi, foiz, ushlab = int(m.group(1)), m.group(2), int(m.group(3))
            if not qaytdi and not ushlab:
                return nomi, f"{_holat(eski)} edi; to'lov olinmagan"
            return nomi, f"{_holat(eski)} edi; mijozga qaytarildi {_som(qaytdi)} ({foiz}%), ushlab qolindi {_som(ushlab)}"
        return nomi, f'{_holat(eski)} edi'
    if harakat == 'avtomatik_bekor':
        return nomi, "Avans muddatida olinmadi — bron o'zi bekor bo'ldi"
    if harakat == 'boglandi':
        tur = ESLATMA_TURLARI.get(eski)
        # (664) eslatma turi boshida: tarjima andozasi «… eslatmasi: » gacha bo'lgan qismni tur deb oladi — izohdagi
        # qavs yoki tire («Soat 10 (ertalab)», «… (Telegram)») bo'laklarni adashtirmaydi, ruscha xodimga ruscha chiqadi
        izoh = yangi  # (723) xodim izohi yoki tayyor «Mijoz bilan bog'lanildi» — erkin joy: so'zma-so'z o'girilmaydi
        return nomi, f'{tur} eslatmasi: {izoh}' if tur else izoh
    if harakat == 'chegirma_soraldi':
        miqdor = yangi if yangi.endswith('%') else _summalar(yangi)
        _, jami = _jami(eski)
        return nomi, f"{miqdor} so'raldi" + (f' (jami {_som(jami)})' if jami is not None else '')
    if harakat == 'chegirma_qarori' and (not eski or eski.startswith('jami')):  # tayyor chegirma — so'rovsiz
        return nomi, _summalar(yangi)
    if harakat == 'berildi':
        if m := re.fullmatch(r'olib ketish (\S+) edi — erta berildi', eski):
            eski = f'olib ketish {m.group(1)} edi — erta berildi'
        return nomi, '; '.join(x for x in (_zalog_matni(yangi), _summalar(eski)) if x)
    if harakat in ('chegirma_olib_tashlandi', 'chegirma_qarori') and eski and yangi:
        soralgan = '; '.join(_chegirma_bolagi(q) for q in eski.split('; '))
        if m := re.fullmatch(r'tasdiqlandi: −(\d+), jami (\d+)', yangi):  # to'liq qolip: promokod qolipi bo'lakni yutmasin
            return nomi, f'{soralgan} → tasdiqlandi: −{_som(m.group(1))}, jami {_som(m.group(2))}'
        return nomi, f'{soralgan} → {_chegirma_bolagi(yangi)}'
    if harakat == 'qarz_tolandi':
        return nomi, _summalar(yangi) + (f' ({_summalar(eski)} edi)' if eski else '')
    if harakat == 'promokod' and eski:  # kod olib tashlandi
        if m := re.fullmatch(r'olib tashlandi, jami (\d+)', yangi):
            return nomi, f'{_xom(eski)} olib tashlandi, jami {_som(m.group(1))}'
        return nomi, f'{eski} {_summalar(yangi)}'
    if harakat == 'promokod' and (m := re.fullmatch(r'(\S+): −(\d+), jami (\d+)', yangi)):
        return nomi, f'{_xom(m.group(1))}: −{_som(m.group(2))}, jami {_som(m.group(3))}'
    if harakat == 'promokod' and (m := re.fullmatch(r"(\S+): −(\d+), rahbar tasdig'iga yuborildi", yangi)):
        return nomi, f"{_xom(m.group(1))}: −{_som(m.group(2))}, rahbar tasdig'iga yuborildi"
    if harakat == 'salonchi':
        if eski and not yangi:
            return nomi, f'{eski} olib tashlandi'
        return nomi, f'{eski} → {yangi}' if eski else yangi
    if harakat == 'otkazma_kelmadi':
        # eski: «{tur} {usul} {summa}» (cash/services.py) — tur va usul nomlari ko'p so'zli bo'lishi mumkin
        from apps.cash.models import Tolov
        m, q = re.fullmatch(r'(.+) (\d+)', eski), re.fullmatch(r'qoldiq (-?\d+)', yangi)
        usul = m and next((u for u in Tolov.Usul.labels if m.group(1).endswith(' ' + u)), None)
        if usul and q:
            tur = m.group(1)[:-len(usul) - 1]
            return nomi, '; '.join([f'{tur} ({usul}) {_som(m.group(2))} hisobdan chiqdi', f'qoldiq {_som(q.group(1))}'])
        return nomi, '; '.join([f'{_summalar(eski)} hisobdan chiqdi', _summalar(yangi)])
    if harakat == 'dona_almashtirildi':  # eski: «Fata F-3», yangi: «F-5», sabab — alohida maydonda
        return nomi, f'{eski} → {yangi}'
    if harakat == 'moslash_narxi':
        narx, _, qaytdi = yangi.partition(', mijozga qaytarildi ')  # (713) narx kamayib farq qaytarilgan bo'lsa
        try:
            return nomi, '; '.join([f'{_som(eski or 0)} → {_som(narx or 0)}'] + ([_qaytdi(qaytdi)] if qaytdi else []))
        except ValueError:
            pass
    if harakat in ('xizmat_qoshildi', 'xizmat_ozgardi', 'xizmat_olib_tashlandi'):
        # orders/xizmatlar.py: «{nomi}: {narx} (jami {jami})», «jami {jami}», «{narx} (jami {jami})» (+ «, mijozga qaytarildi N»)
        yangi, _, qaytdi = yangi.partition(', mijozga qaytarildi ')
        xizmat = re.fullmatch(r'(.+): (\d+) \(jami (\d+)\)', yangi if harakat == 'xizmat_qoshildi' else eski)
        jami = re.fullmatch(r'jami (\d+)', eski if harakat == 'xizmat_qoshildi' else yangi)
        yangi_narx = re.fullmatch(r'(\d+) \(jami (\d+)\)', yangi)
        if xizmat and (jami or (harakat == 'xizmat_ozgardi' and yangi_narx)) and (not qaytdi or qaytdi.isdecimal()):
            ism, narx, j = xizmat.groups()  # xizmat nomi — salonniki: o'girilmaydi
            if harakat == 'xizmat_ozgardi':
                y_narx, y_j = yangi_narx.groups()
                if qaytdi:
                    return nomi, (f'{_xom(ism)}: {_som(narx)} → {_som(y_narx)}; jami {_som(j)} → {_som(y_j)}; '
                                  f'mijozga qaytarildi {_som(qaytdi)}')
                return nomi, f'{_xom(ism)}: {_som(narx)} → {_som(y_narx)}; jami {_som(j)} → {_som(y_j)}'
            e_j, y_j = (jami.group(1), j) if harakat == 'xizmat_qoshildi' else (j, jami.group(1))
            if qaytdi:
                return nomi, f'{_xom(ism)} ({_som(narx)}); jami {_som(e_j)} → {_som(y_j)}; mijozga qaytarildi {_som(qaytdi)}'
            return nomi, f'{_xom(ism)} ({_som(narx)}); jami {_som(e_j)} → {_som(y_j)}'
        if qaytdi:
            yangi = f'{yangi}, mijozga qaytarildi {qaytdi}'
    if harakat in ('libos_almashtirildi', 'aksessuar_qoshildi', 'aksessuar_olib_tashlandi'):
        # (720) narx kamayib farq mijozga qaytarilgan bo'lsa yangi qiymat oxirida «, mijozga qaytarildi N» — u `_jami` ni
        # buzardi va yozuv umumiy, chala tarjimali ko'rinishga tushardi
        yangi, _, qaytdi = yangi.partition(', mijozga qaytarildi ')
        (e_nom, e_jami), (y_nom, y_jami) = _jami(eski), _jami(yangi)
        if e_jami is not None and y_jami is not None:
            if harakat == 'libos_almashtirildi':
                qism = f'{e_nom} → {y_nom}'
            else:
                qism = y_nom or e_nom  # qo'shilganda nomi yangida, olib tashlanganda eskida
            # nomi (artikul, aksessuar) — salonniki: o'girilmaydi
            if qaytdi.isdecimal() and e_jami != y_jami:
                return nomi, f'{_xom(qism)}; jami {_som(e_jami)} → {_som(y_jami)}; mijozga qaytarildi {_som(qaytdi)}'
            if not qaytdi:
                return nomi, (f'{_xom(qism)}; jami {_som(e_jami)} → {_som(y_jami)}' if e_jami != y_jami
                              else f"{_xom(qism)}; jami o'zgarmadi ({_som(y_jami)})")
        if qaytdi:
            yangi = f'{yangi}, mijozga qaytarildi {qaytdi}'  # tanilmagan ko'rinish — umumiy yo'lga o'zgarmay
    if eski and yangi:
        return nomi, f'{_summalar(eski)} → {_summalar(yangi)}'
    return nomi, _summalar(yangi or eski)
