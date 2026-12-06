"""Akademiya ruscha tarjimasi nazorati (apps/akademiya/tarjima.py).

    manage.py akademiya_tarjima                 — har manba fayl bo'yicha: nechta satr, nechtasi tarjima qilinmagan
    manage.py akademiya_tarjima --qolip s1      — s1.py ning tarjima qilinmagan satrlari raqamlangan ro'yxat bo'lib
                                                  (yonida ilova lug'atidagi «…» nomlar — tarjimada aynan shular turadi)
    manage.py akademiya_tarjima --yoz s1 F.txt  — F.txt dagi «N<TAB>ruscha» qatorlarni qolip tartibida ru/s1.py ga yozadi
    manage.py akademiya_tarjima --ilova         — ru/ilova.py ni frontend lug'atidan qayta yasaydi (tugma va bo'lim nomlari)

Tekshiruv (--qolipsiz chaqiruvda ham): tarjimadagi «…» nomlar ilovadagi bilan bir xilmi — o'zbekchasida «Kassa» bo'lsa,
ruschasida ilova lug'atidagi «Касса» turishi kerak (o'quvchi ekranda aynan shu so'zni qidiradi).
"""
import ast
import json
import re
import subprocess
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from apps.akademiya import tarjima

RU_PAPKA = tarjima.PAPKA / 'ru'
FRONT_RU = tarjima.PAPKA.parents[2] / 'frontend' / 'src' / 'lugat' / 'ru.js'
_QOSHTIRNOQ = re.compile(r'«([^«»{}]+)»')
ICHKI = {'eslatma', 'tekshirilgan', 'namoyish', 'kod', 'yonalish', 'personaj'}  # Dars pasportining o'quvchiga ko'rinmaydigan qismi
_TEG = r'(?:main|nav|ul|ol|li|tbody|tr|td|th|table|button|input|select|textarea|label|summary|details|section|form|div|span|a|p|h[1-6])'
_CSS = re.compile(r'[.#\[]\w|^\w+\[|:has\(|^(?:' + _TEG + r'[ ,>]*)+$')  # CSS tanlovchi — o'quvchiga ko'rinmaydi
_GAP = re.compile(r"«| — |(?:[A-Za-z']{2,} ){3}[A-Za-z']{2,}")  # «Eskiz.uz», «#123» bor gap — CSS emas


def fayl_nomi(fayl):
    return 'boblar' if fayl.name == '__init__.py' else fayl.stem


def satrlar(fayl):
    """Fayldagi o'quvchiga ko'rinadigan satrlar (tartib bilan, takrorsiz): oddiy satrlar va f-satr andozalari.
    Hujjat satrlari, lug'at kalitlari, CSS va kod qiymatlari («togri», «bos») olinmaydi."""
    tr = ast.parse(fayl.read_text(encoding='utf-8'))
    tashla = set()
    for n in ast.walk(tr):
        if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef)) and n.body and isinstance(n.body[0], ast.Expr) \
                and isinstance(n.body[0].value, ast.Constant):
            tashla.add(id(n.body[0].value))
        if isinstance(n, ast.Dict):
            tashla.update(id(k) for k in n.keys if k is not None)
            for k, v in zip(n.keys, n.values):
                if isinstance(k, ast.Constant) and k.value in tarjima.TEGILMAYDI:
                    tashla.update(id(x) for x in ast.walk(v))  # nishon/tayyor: ilova yozuvi, frontend o'giradi
        if isinstance(n, ast.JoinedStr):
            tashla.update(id(v) for v in n.values)
        if isinstance(n, ast.Subscript):
            tashla.add(id(n.slice))
        if isinstance(n, ast.Compare):
            tashla.update(id(c) for c in [n.left, *n.comparators])
        if isinstance(n, ast.keyword) and n.arg in ICHKI:
            tashla.add(id(n.value))
    natija = []
    for n in ast.walk(tr):
        if isinstance(n, ast.JoinedStr) and id(n) not in tashla:
            k = tarjima.andoza_kaliti(n)
            if k and re.search(r'[A-Za-z]{2}', tarjima._JOY.sub('', k)):
                natija.append((n.lineno, k))
        elif isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in tashla:
            s = n.value
            if not re.search(r'[A-Za-z]{2}', s) or (_CSS.search(s) and not _GAP.search(s)):
                continue
            if ' ' not in s and not s[:1].isupper():
                continue  # kod qiymati: «togri», «bos», «sotuvchi»
            natija.append((n.lineno, s))
    korilgan, tartib = set(), []
    for _, s in sorted(natija, key=lambda x: x[0]):
        if s not in korilgan:
            korilgan.add(s)
            tartib.append(s)
    return tartib


def front_lugat():
    if not FRONT_RU.exists():
        raise CommandError(f'{FRONT_RU} topilmadi')
    kod = ("import(process.argv[1]).then((m) => process.stdout.write(JSON.stringify(m.default)))")
    r = subprocess.run(['node', '-e', kod, FRONT_RU.as_uri()], capture_output=True, text=True, encoding='utf-8')
    if r.returncode:
        raise CommandError(r.stderr)
    return {k: v for k, v in json.loads(r.stdout).items() if isinstance(v, str)}


def py_satr(s):
    return repr(s)


class Command(BaseCommand):
    help = "Akademiya ruscha tarjimasi: qamrov, qolip, yozish va ilova nomlari"

    def add_arguments(self, p):
        p.add_argument('--qolip')
        p.add_argument('--yoz', nargs=2)
        p.add_argument('--ilova', action='store_true')

    def handle(self, *args, qolip=None, yoz=None, ilova=False, **o):
        fayllar = {fayl_nomi(f): f for f in tarjima.manbalar()}
        if ilova:
            return self.ilova(fayllar)
        tarjima.lugat.cache_clear()
        ru = tarjima.lugat()
        if qolip:
            return self.qolip(fayllar[qolip], ru)
        if yoz:
            return self.yoz(fayllar[yoz[0]], yoz[0], Path(yoz[1]), ru)
        jami = qolgan = 0
        for nom, f in fayllar.items():
            s = satrlar(f)
            yoq = [x for x in s if x not in ru]
            jami += len(s)
            qolgan += len(yoq)
            if yoq:
                self.stdout.write(f'{nom:10} {len(s) - len(yoq):4}/{len(s):<4} qolgan: {len(yoq)}')
        self.stdout.write(f'Jami: {jami - qolgan}/{jami} tarjima qilingan, qolgan {qolgan}')
        self.nomlar_tekshir(ru)

    def nomlar_tekshir(self, ru):
        try:
            front = front_lugat()
        except (CommandError, OSError):
            self.stdout.write('(node topilmadi — «…» nomlar tekshirilmadi)')
            return
        xato = 0
        for uz, r in ru.items():
            for nom in _QOSHTIRNOQ.findall(uz):
                if nom in front and f'«{front[nom]}»' not in r and front[nom] != nom:
                    xato += 1
                    self.stdout.write(f'  «{nom}» → «{front[nom]}» kerak: {r[:90]}')
        self.stdout.write(f'«…» nomlar: {"hammasi mos" if not xato else f"{xato} ta mos emas"}')

    def qolip(self, fayl, ru):
        try:
            front = front_lugat()
        except (CommandError, OSError):
            front = {}
        for i, s in enumerate(x for x in satrlar(fayl) if x not in ru):
            ishora = '; '.join(f'«{n}»={front[n]}' for n in dict.fromkeys(_QOSHTIRNOQ.findall(s)) if n in front)
            self.stdout.write(f'{i}\t{s}' + (f'\n\t[{ishora}]' if ishora else ''))

    def yoz(self, fayl, nom, txt, ru):
        qolip = [x for x in satrlar(fayl) if x not in ru]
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
            matn = matn.replace('\\n', '\n')  # ko'p qatorli satr faylda «\n» bilan yoziladi
            if set(tarjima._JOY.findall(uz)) != set(tarjima._JOY.findall(matn)):
                raise CommandError(f'{i}: joylar mos emas — {tarjima._JOY.findall(uz)} / {tarjima._JOY.findall(matn)}')
            yangi[uz] = matn.strip()
        yol = RU_PAPKA / f'{nom}.py'
        eski = {}
        if yol.exists():
            ns = {}
            exec(yol.read_text(encoding='utf-8'), ns)  # noqa: S102 — o'z faylimiz
            eski = ns.get('RU', {})
        eski.update(yangi)
        tartib = [s for s in satrlar(fayl) if s in eski] + [s for s in eski if s not in set(satrlar(fayl))]
        qatorlar = [f'"""{fayl.name} — ruscha tarjima (apps/akademiya/tarjima.py). Kalit — o\'zbekcha satr."""', '', 'RU = {']
        qatorlar += [f'    {py_satr(k)}:\n        {py_satr(eski[k])},' for k in tartib]
        qatorlar.append('}')
        yol.write_text('\n'.join(qatorlar) + '\n', encoding='utf-8')
        self.stdout.write(f'{yol.name}: {len(yangi)} ta yozildi, jami {len(eski)}; qolipda qolgan {len(qolip) - len(yangi)}')

    def ilova(self, fayllar):
        front = front_lugat()
        kerak = {}
        for f in fayllar.values():
            for s in satrlar(f):
                for nom in [s, *_QOSHTIRNOQ.findall(s)]:
                    if nom in front and front[nom] != nom:
                        kerak[nom] = front[nom]
        qatorlar = ['"""Ilova ichidagi nomlar (tugma, bo\'lim, maydon) — frontend/src/lugat/ru.js dan AVTOMATIK yasaladi:',
                    '`manage.py akademiya_tarjima --ilova`. Qo\'lda o\'zgartirmang — ilova lug\'atini o\'zgartiring."""', '',
                    'RU = {']
        qatorlar += [f'    {py_satr(k)}: {py_satr(v)},' for k, v in sorted(kerak.items())]
        qatorlar.append('}')
        (RU_PAPKA / 'ilova.py').write_text('\n'.join(qatorlar) + '\n', encoding='utf-8')
        self.stdout.write(f'ilova.py: {len(kerak)} ta nom')
