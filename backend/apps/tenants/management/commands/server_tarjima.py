"""Server xabarlari ruscha tarjimasi nazorati (apps/tenants/tarjima.py).

    manage.py server_tarjima                          — har manba fayl bo'yicha: nechta satr, nechtasi tarjima qilinmagan
    manage.py server_tarjima --qolip orders_rental    — faylning tarjima qilinmagan satrlari (raqam — fayldagi tartib)
    manage.py server_tarjima --yoz orders_rental F.txt — F.txt dagi «N<TAB>ruscha» qatorlarni ru/orders_rental.py ga yozadi
    manage.py server_tarjima --ilova                  — ru/ilova.py ni frontend lug'atidan qayta yasaydi (holat, tur, usul
                                                        nomlari — ilovadagi bilan bir xil bo'lsin)

Satrlar Akademiya buyrug'idagi qoida bilan yig'iladi; log, buyruq yordami va model ichki nomlari (verbose_name) olinmaydi.
"""
import ast
import re
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from apps.akademiya.management.commands import akademiya_tarjima as ak
from apps.tenants import tarjima

RU_PAPKA = Path(tarjima.__file__).parent / 'ru'
_LOG = {'debug', 'info', 'warning', 'error', 'exception', 'critical', 'print', 'write'}
_KOD = re.compile(r'\^.*\$\Z|[A-Z_]+\Z')  # DRF inglizcha xabar naqshlari, muhit nomlari
_ICHKI_KW = {'verbose_name', 'verbose_name_plural', 'help_text', 'help', 'related_name', 'db_table', 'help_texts'}


def _ichki(fayl):
    """Foydalanuvchiga ko'rinmaydigan satrlar: log, print, stdout, verbose_name va h.k."""
    tr = ast.parse(fayl.read_text(encoding='utf-8'))
    natija = set()
    for n in ast.walk(tr):
        tugun = []
        if isinstance(n, ast.Call):
            nom = n.func.attr if isinstance(n.func, ast.Attribute) else getattr(n.func, 'id', '')
            if nom in _LOG:
                tugun = [*n.args, *[k.value for k in n.keywords]]
            tugun += [k.value for k in n.keywords if k.arg in _ICHKI_KW]
        for t in tugun:
            for x in ast.walk(t):
                if isinstance(x, ast.Constant) and isinstance(x.value, str):
                    natija.add(x.value)
                elif isinstance(x, ast.JoinedStr):
                    k = ak.tarjima.andoza_kaliti(x)
                    if k:
                        natija.add(k)
    return natija


def satrlar(fayl):
    ichki = _ichki(fayl)
    return [s for s in ak.satrlar(fayl) if s not in ichki and not _KOD.match(s)]


def py_satr(s):
    return repr(s)


class Command(BaseCommand):
    help = "Server xabarlari ruscha tarjimasi: qamrov, qolip, yozish va ilova nomlari"

    def add_arguments(self, p):
        p.add_argument('--qolip')
        p.add_argument('--yoz', nargs=2)
        p.add_argument('--ilova', action='store_true')
        p.add_argument('--hammasi', action='store_true', help="qamrovda tugagan fayllarni ham ko'rsatish")

    def handle(self, *args, qolip=None, yoz=None, ilova=False, hammasi=False, **o):
        fayllar = {tarjima.fayl_kaliti(f): f for f in tarjima.manbalar()}
        if ilova:
            return self.ilova(fayllar)
        tarjima.lugat.cache_clear()
        ru = tarjima.lugat()
        if qolip:
            if qolip not in fayllar:
                raise CommandError(f'{qolip} — bunday manba yo\'q')
            for i, s in enumerate(satrlar(fayllar[qolip])):  # raqam — fayl ichidagi tartib (boshqa fayl siljitmaydi)
                if s not in ru:
                    self.stdout.write(f'{i}\t' + s.replace('\n', '\\n'))
            return
        if yoz:
            return self.yoz(fayllar[yoz[0]], yoz[0], Path(yoz[1]), ru)
        jami = qolgan = 0
        for nom, f in fayllar.items():
            s = satrlar(f)
            yoq = [x for x in s if x not in ru]
            jami += len(s)
            qolgan += len(yoq)
            if yoq or hammasi:
                self.stdout.write(f'{nom:34} {len(s) - len(yoq):4}/{len(s):<4} qolgan: {len(yoq)}')
        self.stdout.write(f'Jami: {jami - qolgan}/{jami} tarjima qilingan, qolgan {qolgan}')

    def yoz(self, fayl, nom, txt, ru):
        qolip = satrlar(fayl)
        yangi = {}
        for q in txt.read_text(encoding='utf-8').splitlines():
            if not q.strip() or q.startswith('#'):
                continue
            i, _, matn = q.partition('\t')
            if not i.strip().isdigit() or not matn.strip():
                raise CommandError(f'Qator noto\'g\'ri: {q[:60]}')
            if int(i) >= len(qolip):
                raise CommandError(f'{i} — qolipda bunday raqam yo\'q ({len(qolip)} ta)')
            uz = qolip[int(i)]
            matn = matn.replace('\\n', '\n')
            if set(ak.tarjima._JOY.findall(uz)) != set(ak.tarjima._JOY.findall(matn)):
                raise CommandError(f'{i}: joylar mos emas — {ak.tarjima._JOY.findall(uz)} / '
                                   f'{ak.tarjima._JOY.findall(matn)}')
            # chetdagi bo'shliq o'zbekchadagidek qoladi (« · zakaz #…», «Sabab: » — boshqa bo'lakka ulanadi)
            yangi[uz] = uz[:len(uz) - len(uz.lstrip())] + matn.strip() + uz[len(uz.rstrip()):]
        yol = RU_PAPKA / f'{nom}.py'
        eski = {}
        if yol.exists():
            ns = {}
            exec(yol.read_text(encoding='utf-8'), ns)  # noqa: S102 — o'z faylimiz
            eski = ns.get('RU', {})
        eski.update(yangi)
        hamma = satrlar(fayl)
        tartib = [s for s in hamma if s in eski] + [s for s in eski if s not in set(hamma)]
        qatorlar = [f'"""{fayl.relative_to(tarjima.ILOVALAR).as_posix()} — ruscha tarjima (apps/tenants/tarjima.py). '
                    'Kalit — o\'zbekcha satr."""', '', 'RU = {']
        qatorlar += [f'    {py_satr(k)}:\n        {py_satr(eski[k])},' for k in tartib]
        qatorlar.append('}')
        yol.write_text('\n'.join(qatorlar) + '\n', encoding='utf-8')
        qolgan = sum(1 for x in qolip if x not in eski and x not in ru)
        self.stdout.write(f'{yol.name}: {len(yangi)} ta yozildi, jami {len(eski)}; tarjimasiz qolgan {qolgan}')

    def ilova(self, fayllar):
        front = ak.front_lugat()
        kerak = {}
        for f in fayllar.values():
            for s in satrlar(f):
                if s in front and front[s] != s:
                    kerak[s] = front[s]
        qatorlar = ['"""Ilovadagi nomlar (holat, tur, usul) — frontend/src/lugat/ru.js dan AVTOMATIK yasaladi:',
                    '`manage.py server_tarjima --ilova`. Qo\'lda o\'zgartirmang — ilova lug\'atini o\'zgartiring."""', '',
                    'RU = {']
        qatorlar += [f'    {py_satr(k)}: {py_satr(v)},' for k, v in sorted(kerak.items())]
        qatorlar.append('}')
        (RU_PAPKA / 'ilova.py').write_text('\n'.join(qatorlar) + '\n', encoding='utf-8')
        self.stdout.write(f'ilova.py: {len(kerak)} ta nom')
