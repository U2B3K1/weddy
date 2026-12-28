"""Dars nishonlari ilovaning hozirgi ekranlariga mosmi (693).

Dars qadami ekrandagi elementni CSS selektor va matn bilan topadi. Ilova ekrani qayta chizilsa (2026-12-08 Kassa → Xarajat
yangi maketi), eski tugma nomi («xarajatni yozish») yoki eski xabar klassi (`.pos-xabar`) qoladi — yoritgich nishonni
topolmaydi va dars o'rtada to'xtaydi. Bu test dars fayllaridagi o'zgarmas nishonlarni frontend manbasi bilan solishtiradi.
Frontend papkasi yo'q joyda (masalan, faqat backend o'rnatilgan serverda) o'tkazib yuboriladi.
"""
import ast
import re
from pathlib import Path

from django.test import SimpleTestCase

DARSLAR = Path(__file__).resolve().parent / 'darslar'
FRONTEND = Path(__file__).resolve().parents[3] / 'frontend' / 'src'


def _frontend():
    """Ilova manbasi (Akademiyaning o'z fayllari va lug'atsiz) va undagi className klasslari."""
    matn, klasslar = [], set()
    for f in FRONTEND.rglob('*'):
        if f.suffix not in ('.jsx', '.js') or 'akademiya' in f.parts or 'lugat' in f.parts:
            continue
        s = f.read_text(encoding='utf-8').replace("\\'", "'")
        matn.append(s)
        for m in re.finditer(r"className=\{?\s*[`'\"]([^`'\"]*)", s):
            klasslar.update(re.findall(r'[A-Za-z][\w-]*', m.group(1)))
        # shartli klasslar: className={x ? 'a' : 'b'}, `${...}` ichidagi qo'shimchalar
        for m in re.finditer(r"className=\{([^}]*)\}", s):
            klasslar.update(re.findall(r"['`]\s*([A-Za-z][\w-]*)", m.group(1)))
    return '\n'.join(matn), klasslar


def _nishonlar():
    """Dars fayllaridagi `{'css': ...}` lug'atlari: (fayl, qator, css, {matn/boshi/ichida: qiymat})."""
    for f in sorted(DARSLAR.glob('*.py')):
        for n in ast.walk(ast.parse(f.read_text(encoding='utf-8'))):
            if not isinstance(n, ast.Dict):
                continue
            d = {k.value: v for k, v in zip(n.keys, n.values) if isinstance(k, ast.Constant)}
            if not isinstance(d.get('css'), ast.Constant):
                continue
            matnlar = {k: d[k].value for k in ('matn', 'boshi', 'ichida')
                       if isinstance(d.get(k), ast.Constant) and isinstance(d[k].value, str)}
            yield f.name, n.lineno, d['css'].value, matnlar


class NishonlarTests(SimpleTestCase):
    def setUp(self):
        if not FRONTEND.is_dir():
            self.skipTest('frontend manbasi yo\'q')
        self.manba, self.klasslar = _frontend()

    def test_nishon_klasslari_ilovada_bor(self):
        yoq = [f'{f}:{q} {css} → .{k}' for f, q, css, _ in _nishonlar()
               for k in re.findall(r'\.([A-Za-z][\w-]*)', css) if k not in self.klasslar]
        self.assertEqual(yoq, [], 'Dars nishonidagi klass ilovada yo\'q — ekran o\'zgargan, darsni moslang')

    def test_yordamchi_nishonlari_ilovada_bor(self):
        """nav(), tab(), tugma(), sozlama_qatori(), amal_bolimi() nomni o'zgaruvchi qilib oladi — yuqoridagi lug'at
        tekshiruvi ularni ko'rmaydi; telefon xaritalaridagi (TEL_*) nomlar ham shu yerda."""
        from apps.akademiya.darslar import asos
        yordamchilar = {'nav', 'tab', 'tugma', 'sozlama_qatori', 'amal_bolimi'}
        nomlar = []
        for f in sorted(DARSLAR.glob('*.py')):
            for n in ast.walk(ast.parse(f.read_text(encoding='utf-8'))):
                if (isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in yordamchilar and n.args
                        and isinstance(n.args[0], ast.Constant) and isinstance(n.args[0].value, str)):
                    nomlar.append((f'{f.name}:{n.lineno} {n.func.id}', n.args[0].value))
        nomlar += [(f'asos.{x}', v) for x in ('TEL_PANEL', 'TEL_KASSA', 'TEL_KASSA_AMAL') for v in getattr(asos, x).values()]
        self.assertGreater(len(nomlar), 50)
        yoq = [f'{joy} {v!r}' for joy, v in nomlar if f"'{v}'" not in self.manba and f'"{v}"' not in self.manba]
        self.assertEqual(yoq, [], 'Dars yordamchisi nomlagan tugma yoki bo\'lim ilovada yo\'q')

    def test_nishon_matnlari_ilovada_bor(self):
        yoq = [f'{f}:{q} {css} {k}={v!r}' for f, q, css, m in _nishonlar()
               for k, v in m.items() if v not in self.manba]
        self.assertEqual(yoq, [], 'Dars nishonidagi matn ilovada yo\'q — tugma nomi o\'zgargan, darsni moslang')
