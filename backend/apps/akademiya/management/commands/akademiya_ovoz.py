"""Akademiya bob voqealarini ovozga aylantiradi (Narakeet matndan-nutqqa API) va `frontend/public/akademiya/bob-<kalit>.mp3`
ga yozadi. Matn `BOBLAR` dan olinadi — ekrandagi voqea bilan so'zma-so'z bir xil.

Kalit: `NARAKEET_API_KEY` muhit o'zgaruvchisi (Windows'da foydalanuvchi muhitidan ham o'qiladi). Kalit faqat pullik
(Top-Up yoki hisoblagichli) Narakeet hisobida beriladi; u kodga, faylga va jurnalga yozilmaydi.
API: qisqa matn (1 KB gacha) — bitta so'rov, javob tanasi tayyor MP3 (`accept: application/octet-stream`).
Hujjat: https://www.narakeet.com/docs/automating/text-to-speech-api/

    python manage.py akademiya_ovoz --sinov              # hech narsa yubormaydi: matnlar va hajmini ko'rsatadi
    python manage.py akademiya_ovoz                      # ovozi yo'q boblar uchun yaratadi
    python manage.py akademiya_ovoz --bob kassa --qayta  # bitta bobni qayta yozadi
    python manage.py akademiya_ovoz --film --qayta       # kirish filmi ovozi (matn Kino.jsx dagi subtitrlardan)

Ega tanlagan ovoz (2026-11-14): Narakeet «Shavkat» — bob voqealari ham, kirish filmi ham shu ovozda.
Ruscha (`--til ru`, 2026-12-06, ega tasdiqladi): Narakeet «Sergey»; fayllar `bob-<kalit>-ru.mp3`, `kino-N-ru.mp3`.
Matn — ekrandagi ruscha matn: bob voqeasi `tarjima.satr` dan, film — `frontend/src/lugat/ru.js` dagi subtitrdan.
Ekranda lotincha qolgan ismlar (Madina, Nodira-opa) ovozga kirillcha yuboriladi — rus ovozi to'g'ri o'qisin.

    python manage.py akademiya_ovoz --til ru --sinov     # ruscha matnlar (hech narsa yubormaydi)
    python manage.py akademiya_ovoz --til ru --film      # ruscha film ovozi
ffmpeg o'rnatilgan bo'lsa, fayl 64 kbit/s mono ga ixchamlanadi (sahifa yengil bo'lishi uchun).
"""
import json
import os
import re
import shutil
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.akademiya.darslar import BOBLAR
from apps.akademiya import tarjima

# ekranda lotincha qoladigan so'zlar — rus ovozi uchun kirillcha (faqat ovozga yuboriladigan matnda)
OVOZ_SOZ = {'Nodira-opa': 'Нодира-опа', 'Nodira opa': 'Нодира-опа', 'Libosa Academy': 'Либоса Академи', 'Libosa': 'Либоса'}
_LOT = str.maketrans({'a': 'а', 'b': 'б', 'd': 'д', 'e': 'е', 'f': 'ф', 'g': 'г', 'h': 'х', 'i': 'и', 'j': 'дж', 'k': 'к',
                      'l': 'л', 'm': 'м', 'n': 'н', 'o': 'о', 'p': 'п', 'q': 'к', 'r': 'р', 's': 'с', 't': 'т', 'u': 'у',
                      'v': 'в', 'x': 'х', 'y': 'й', 'z': 'з'})


def _kirillcha(soz):
    """Lotincha ism → kirillcha (o'zbekcha o'qilishi): Madina → Мадина, Shohi → Шохи."""
    s = soz.lower()
    for a, b in (("o'", 'о'), ("g'", 'г'), ('sh', 'ш'), ('ch', 'ч'), ('ya', 'я'), ('yu', 'ю'), ('yo', 'ё'), ("'", '')):
        s = s.replace(a, b)
    s = s.translate(_LOT)
    return s[:1].upper() + s[1:] if soz[:1].isupper() else s


def ovozga(matn):
    """Ruscha ekran matni → rus ovoziga yuboriladigan matn: lotincha ismlar kirillchada (SMS, PIN kabi qisqartma qoladi)."""
    for a, b in OVOZ_SOZ.items():
        matn = matn.replace(a, b)
    return re.sub(r"[A-Za-z][a-z']+", lambda m: _kirillcha(m.group(0)), matn)


def ru_js():
    """frontend/src/lugat/ru.js dagi oddiy «'uz': 'ru'» qatorlari (film subtitrlari shu yerda)."""
    manba = (Path(settings.BASE_DIR).parent / 'frontend' / 'src' / 'lugat' / 'ru.js').read_text(encoding='utf-8')
    jami = {}
    for m in re.finditer(r"""^\s*(['"])((?:\.|(?!\1).)*)\1:\s*(['"])((?:\.|(?!\3).)*)\3,\s*$""", manba, re.M):
        jami[m.group(2).replace("\'", "'")] = m.group(4).replace("\'", "'")
    return jami

MANZIL = 'https://api.narakeet.com/text-to-speech/mp3'
MAKS_BAYT = 1024  # qisqa matn API chegarasi


def kalit():
    k = os.environ.get('NARAKEET_API_KEY')
    if not k and os.name == 'nt':  # Windows: «setx» bilan qo'yilgan o'zgaruvchi yangi terminal ochilmaguncha ko'rinmaydi
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, 'Environment') as h:
                k = winreg.QueryValueEx(h, 'NARAKEET_API_KEY')[0]
        except OSError:
            k = None
    if not k:
        raise CommandError("NARAKEET_API_KEY topilmadi. Narakeet hisobida API kalit yarating va uni muhit o'zgaruvchisiga qo'ying.")
    return k


def ovoz_yarat(matn, ovoz, tezlik, api_kalit):
    """Matnni MP3 ga aylantiradi: (baytlar, davomiyligi soniyada). Xato bo'lsa — CommandError (kalit matnga tushmaydi)."""
    tana = matn.encode('utf-8')
    if len(tana) > MAKS_BAYT:
        raise CommandError(f"Matn {len(tana)} bayt — qisqa matn API chegarasi {MAKS_BAYT} bayt.")
    sorov = urllib.request.Request(
        f'{MANZIL}?{urllib.parse.urlencode({"voice": ovoz, "voice-speed": tezlik})}', data=tana, method='POST',
        headers={'Content-Type': 'text/plain', 'x-api-key': api_kalit, 'accept': 'application/octet-stream'})
    try:
        with urllib.request.urlopen(sorov, timeout=60) as j:
            return j.read(), j.headers.get('x-duration-seconds')
    except urllib.error.HTTPError as e:
        tana = e.read().decode('utf-8', 'replace')
        try:
            xabar = json.loads(tana).get('message') or tana
        except ValueError:
            xabar = tana
        raise CommandError(f'Narakeet {e.code}: {xabar[:300]}') from None
    except urllib.error.URLError as e:
        raise CommandError(f"Narakeet bilan aloqa bo'lmadi: {e.reason}") from None


class Command(BaseCommand):
    help = "Akademiya bob voqealari uchun ovoz yaratadi (Narakeet)."

    def add_arguments(self, p):
        p.add_argument('--til', choices=['uz', 'ru'], default='uz', help="Ovoz tili: ru — ruscha matn, fayl nomi «-ru» bilan")
        p.add_argument('--ovoz', help="Narakeet ovozi (standart: uz — shavkat, ru — sergey)")
        p.add_argument('--film', action='store_true', help="Bob voqealari o'rniga kirish filmi matnlari (kino-N.mp3)")
        p.add_argument('--tezlik', default='1', help="O'qish tezligi, masalan 0.95 yoki 1.1")
        p.add_argument('--bob', action='append', help="Faqat shu bob(lar) kaliti; ko'rsatilmasa — hammasi")
        p.add_argument('--qayta', action='store_true', help="Fayli bor bobni ham qayta yozadi")
        p.add_argument('--sinov', action='store_true', help="Hech narsa yubormaydi: qaysi matn yuborilishini ko'rsatadi")
        p.add_argument('--papka', default=str(Path(settings.BASE_DIR).parent / 'frontend' / 'public' / 'akademiya'))

    def handle(self, *a, **o):
        papka = Path(o['papka'])
        kalitlar = {b[0] for b in BOBLAR}
        if o['bob'] and set(o['bob']) - kalitlar:
            raise CommandError(f"Noma'lum bob: {', '.join(sorted(set(o['bob']) - kalitlar))}. Bor: {', '.join(b[0] for b in BOBLAR)}")
        if o['film']:
            # film matnlari bitta joyda — subtitr sifatida Kino.jsx da; ovoz o'sha matndan yoziladi
            manba = (Path(settings.BASE_DIR).parent / 'frontend' / 'src' / 'akademiya' / 'Kino.jsx').read_text(encoding='utf-8')
            matnlar = re.findall(r'matn: (?:t\()?"([^"]+)"', manba)  # sahna matnlari qo'shtirnoqda (t("…") ichida)
            if not matnlar:
                raise CommandError("Kino.jsx dan film matnlari topilmadi.")
            hammasi = [(f'kino-{n}', m) for n, m in enumerate(matnlar, 1)]
        else:
            hammasi = [(f'bob-{kalit_}', voqea) for kalit_, _n, _s, _i, voqea, _k in BOBLAR if not o['bob'] or kalit_ in o['bob']]
        ru = o['til'] == 'ru'
        o['ovoz'] = o['ovoz'] or ('sergey' if ru else 'shavkat')
        if ru:
            lugat = ru_js() if o['film'] else None
            yangi = []
            for nom, m in hammasi:
                tr = lugat.get(m) if o['film'] else tarjima.satr(m)
                if not tr or tr == m:
                    raise CommandError(f"{nom}: ruscha matn topilmadi — avval tarjima qiling: {m[:60]}")
                yangi.append((f'{nom}-ru', ovozga(tr)))
            hammasi = yangi
        ishlar = [(nom, m) for nom, m in hammasi if o['qayta'] or not (papka / f'{nom}.mp3').exists()]
        if not ishlar:
            self.stdout.write("Hammasining ovozi bor. Qayta yozish uchun --qayta.")
            return
        if o['sinov']:
            for k, voqea in ishlar:
                self.stdout.write(f'{k}.mp3 ← {len(voqea.encode("utf-8"))} bayt: {voqea}')
            self.stdout.write(f"Jami {len(ishlar)} ta so'rov, ovoz «{o['ovoz']}». Hech narsa yuborilmadi (--sinov).")
            return
        api_kalit = kalit()
        papka.mkdir(parents=True, exist_ok=True)
        for k, voqea in ishlar:
            baytlar, soniya = ovoz_yarat(voqea, o['ovoz'], o['tezlik'], api_kalit)
            fayl = papka / f'{k}.mp3'
            fayl.write_bytes(baytlar)
            if shutil.which('ffmpeg'):  # ixchamlash: 64 kbit/s mono
                vaqtincha = fayl.with_suffix('.tmp.mp3')
                subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(fayl), '-ac', '1', '-b:a', '64k', str(vaqtincha)], check=True)
                vaqtincha.replace(fayl)
            self.stdout.write(f'{k}.mp3 — {soniya or "?"} s, {fayl.stat().st_size // 1024} KB')
        self.stdout.write("Tayyor. Yangi boblar kalitini frontend/src/akademiya/DarsPaneli.jsx dagi OVOZ_BOR ga qo'shing.")
