import io
import os
import shutil
import tempfile
from datetime import date

from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from PIL import Image
from rest_framework.test import APIClient

from apps.bookings.services import bosh_liboslar
from apps.bookings.tests import libos_yarat, salon_yarat
from apps.tenants.auth import make_staff_token
from apps.tenants.models import Xodim

from .models import Rasm
from .rasm import KATTA, KICHIK, _oq_fonda

MEDIA = tempfile.mkdtemp(prefix='weddy-test-media-')


def rasm_fayl(olcham=(3000, 4500), format='JPEG', rejim='RGB', rang=None, nom='telefon.jpg', sifat=95):
    """Test uchun rasm: tasodifiy shovqin — siqilishi qiyin bo'lishi uchun (telefon rasmi kabi)."""
    img = Image.effect_noise(olcham, 80).convert(rejim) if rang is None else Image.new(rejim, olcham, rang)
    buf = io.BytesIO()
    img.save(buf, format, **({'quality': sifat} if format == 'JPEG' else {}))
    return SimpleUploadedFile(nom, buf.getvalue(), content_type='image/' + format.lower())


@override_settings(MEDIA_ROOT=MEDIA)
class RasmBase(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA, ignore_errors=True)

    def setUp(self):
        self.salon, self.malika, self.kat = salon_yarat()
        self.rahbar = Xodim.objects.create(salon=self.salon, ism='Rahbar', rol=Xodim.Rol.RAHBAR)
        self.libos = libos_yarat(self.salon, self.kat, 'A', ijara_narxi=2_000_000)

    def api(self, xodim):
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION='Bearer ' + make_staff_token(xodim))
        return c

    def yukla(self, xodim, fayl, libos=None):
        return self.api(xodim).post(f'/api/liboslar/{(libos or self.libos).id}/rasmlar/', {'rasm': fayl},
                                    format='multipart')


class RasmStandartTests(RasmBase):
    def test_s17_4mb_telefon_rasmi_standartlashadi(self):
        fayl = rasm_fayl((3000, 4500), sifat=40)  # ~3–5 MB, haqiqiy telefon rasmiga yaqin
        self.assertGreater(fayl.size, 1_000_000)  # haqiqatan katta rasm
        r = self.yukla(self.malika, fayl)
        self.assertEqual(r.status_code, 201, r.content)
        rasm = Rasm.objects.get()
        with Image.open(rasm.katta.path) as katta, Image.open(rasm.kichik.path) as kichik:
            self.assertEqual((katta.format, katta.size), ('WEBP', (800, 1200)))
            self.assertEqual((kichik.format, kichik.size), ('WEBP', (300, 450)))
        self.assertLessEqual(rasm.katta.size, 300 * 1024)
        self.assertLessEqual(rasm.kichik.size, 50 * 1024)
        self.assertTrue(rasm.standart)

    def test_asl_nusxa_alohida_saqlanadi(self):
        fayl = rasm_fayl((1600, 2400))
        asl_bayt = fayl.read(); fayl.seek(0)
        self.yukla(self.malika, fayl)
        rasm = Rasm.objects.get()
        with open(rasm.asl.path, 'rb') as f:
            self.assertEqual(f.read(), asl_bayt)  # o'zgarmagan
        self.assertEqual(len({rasm.asl.name, rasm.katta.name, rasm.kichik.name}), 3)

    def test_yotiq_rasm_markazlanadi_va_standart_emas(self):
        """30 × 20 yotiq rasm: libos kichik chiqadi (7.3) — qabul qilinadi, lekin «standart emas». Bo'sh chetlar
        2026-12-03 dan oq emas — rasm chetidagi rangda (bir xil qizil rasmda — qizil)."""
        r = self.yukla(self.malika, rasm_fayl((1500, 1000), rang=(200, 30, 30)))
        self.assertEqual(r.status_code, 201)
        rasm = Rasm.objects.get()
        self.assertFalse(rasm.standart)
        with Image.open(rasm.katta.path) as im:
            im = im.convert('RGB')
            self.assertEqual(im.size, (800, 1200))
            for y in (5, 600, 1195):                                  # tepa chet, o'rta (rasm), past chet — hammasi qizil
                q, y_, k = im.getpixel((400, y))
                self.assertGreater(q, 150)
                self.assertLess(max(y_, k), 80)

    def test_kichik_piksel_standart_emas(self):
        self.yukla(self.malika, rasm_fayl((200, 300), rang=(10, 10, 10)))
        self.assertFalse(Rasm.objects.get().standart)

    def test_shaffof_png_oq_fonga_otadi(self):
        fayl = rasm_fayl((800, 1200), format='PNG', rejim='RGBA', rang=(0, 0, 0, 0), nom='x.png')
        self.assertEqual(self.yukla(self.malika, fayl).status_code, 201)
        with Image.open(Rasm.objects.get().katta.path) as im:
            self.assertGreater(min(im.convert('RGB').getpixel((10, 10))), 245)

    def test_exif_burilish_hisobga_olinadi(self):
        img = Image.new('RGB', (1200, 800), (30, 30, 200))   # yotiq piksel, lekin EXIF «90° burilgan»
        exif = Image.Exif(); exif[0x0112] = 6
        buf = io.BytesIO(); img.save(buf, 'JPEG', exif=exif)
        r = self.yukla(self.malika, SimpleUploadedFile('t.jpg', buf.getvalue(), content_type='image/jpeg'))
        self.assertEqual(r.status_code, 201)
        self.assertTrue(Rasm.objects.get().standart)  # burilgach 800×1200 tik


class RasmXavfsizlikTests(RasmBase):
    def test_rasm_emas_fayl_rad(self):
        f = SimpleUploadedFile('virus.jpg', b'MZ\x90\x00 bu rasm emas', content_type='image/jpeg')
        r = self.yukla(self.malika, f)
        self.assertEqual(r.status_code, 409)
        self.assertFalse(Rasm.objects.exists())

    def test_ruxsat_etilmagan_format_rad(self):
        r = self.yukla(self.malika, rasm_fayl((100, 150), format='GIF', nom='a.gif'))
        self.assertEqual(r.status_code, 409)
        # GIF dekoderi umuman ishga tushmaydi (Image.open formats=…), xabar baribir formatni aytadi
        self.assertIn('JPEG, PNG yoki WebP', r.data['detail'])
        for fmt in ('BMP', 'TIFF'):
            self.assertIn('JPEG, PNG yoki WebP', self.yukla(self.malika, rasm_fayl((100, 150), format=fmt, nom='a.x')).data['detail'])
        self.assertIn('rasm emas', self.yukla(self.malika, SimpleUploadedFile('a.jpg', b'oddiy matn')).data['detail'])

    @override_settings(RASM_MAKS_BAYT=1000)
    def test_katta_fayl_rad(self):
        self.assertEqual(self.yukla(self.malika, rasm_fayl((500, 750))).status_code, 409)

    def test_fayl_yuborilmasa_400(self):
        r = self.api(self.malika).post(f'/api/liboslar/{self.libos.id}/rasmlar/', {}, format='multipart')
        self.assertEqual(r.status_code, 400)

    @override_settings(LIBOS_MAKS_RASM=2)
    def test_rasm_soni_chegarasi(self):
        for _ in range(2):
            self.assertEqual(self.yukla(self.malika, rasm_fayl((400, 600))).status_code, 201)
        self.assertEqual(self.yukla(self.malika, rasm_fayl((400, 600))).status_code, 409)

    def test_boshqa_salon_libosiga_yuklab_bolmaydi(self):
        _, xodim_b, _ = salon_yarat('b')
        self.assertEqual(self.yukla(xodim_b, rasm_fayl((400, 600))).status_code, 404)

    def test_fayl_nomi_taxmin_qilib_bolmaydi_va_salon_papkasida(self):
        self.yukla(self.malika, rasm_fayl((400, 600), nom='pasport.jpg'))
        rasm = Rasm.objects.get()
        for f in (rasm.asl, rasm.katta, rasm.kichik):
            self.assertTrue(f.name.startswith(f'rasmlar/{self.salon.id}/'))
            self.assertNotIn('pasport', f.name)

    def test_faqat_korish_salonda_yuklab_bolmaydi(self):
        from apps.tenants.models import Salon
        Salon.objects.filter(id=self.salon.id).update(holat='faqat_korish')
        self.assertEqual(self.yukla(self.malika, rasm_fayl((400, 600))).status_code, 403)


class RasmKorinishTests(RasmBase):
    def test_libos_royxati_va_kartasida_rasm_havolalari(self):
        self.yukla(self.malika, rasm_fayl((800, 1200)))
        self.yukla(self.malika, rasm_fayl((1000, 1500), rang=(10, 120, 10)))
        c = self.api(self.malika)
        royxat = c.get('/api/liboslar/').json()[0]
        self.assertEqual(royxat['rasmlar_soni'], 2)
        self.assertTrue(royxat['rasm'].startswith('http://testserver/media/rasmlar/'))
        self.assertNotIn('standart_emas', royxat)  # bu belgi faqat rahbar ro'yxatida
        karta = c.get(f'/api/liboslar/{self.libos.id}/').json()
        self.assertEqual(len(karta['rasmlar']), 2)
        self.assertIn('katta', karta['rasmlar'][0])

    def test_rahbarga_standart_emas_soni(self):
        self.yukla(self.malika, rasm_fayl((800, 1200)))
        self.yukla(self.malika, rasm_fayl((1500, 1000), rang=(9, 9, 9)))
        d = self.api(self.rahbar).get('/api/liboslar/').json()[0]
        self.assertEqual(d['standart_emas'], 1)

    def test_bosh_liboslar_galereyasida_kichik_rasm(self):
        self.yukla(self.malika, rasm_fayl((800, 1200)))
        r = self.api(self.malika).get('/api/bronlar/bosh/?dan=2026-12-01&gacha=2026-12-02').json()
        self.assertIn('/media/rasmlar/', r[0]['rasm'])

    def test_rasmsiz_libos(self):
        r = self.api(self.malika).get('/api/liboslar/').json()[0]
        self.assertEqual((r['rasm'], r['rasmlar_soni']), (None, 0))

    def test_qidiruv_va_royxat_sorovlar_soni_rasm_soniga_bogliq_emas(self):
        for i in range(5):
            l = libos_yarat(self.salon, self.kat, f'X{i}')
            self.yukla(self.malika, rasm_fayl((400, 600)), libos=l)
        from django.db import connection
        from django.test.utils import CaptureQueriesContext
        c = self.api(self.malika)
        with CaptureQueriesContext(connection) as q:
            c.get('/api/liboslar/')
        self.assertLess(len(q), 10)  # prefetch: libos boshiga alohida so'rov yo'q


class RasmOchirishTests(RasmBase):
    def test_ochirish_fayllarni_diskdan_ham_olib_tashlaydi(self):
        self.yukla(self.malika, rasm_fayl((400, 600)))
        rasm = Rasm.objects.get()
        yollar = [rasm.asl.path, rasm.katta.path, rasm.kichik.path]
        self.assertTrue(all(os.path.exists(p) for p in yollar))
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(self.api(self.malika).delete(f'/api/rasmlar/{rasm.id}/').status_code, 204)
        self.assertFalse(any(os.path.exists(p) for p in yollar))
        self.assertFalse(Rasm.objects.exists())

    def test_bekor_qilingan_ochirishda_fayllar_qoladi(self):
        from django.db import transaction
        from .rasm import rasmni_ochirish
        self.yukla(self.malika, rasm_fayl((400, 600)))
        rasm = Rasm.objects.get()
        yollar = [rasm.asl.path, rasm.katta.path, rasm.kichik.path]
        with self.captureOnCommitCallbacks(execute=True):
            try:
                with transaction.atomic():
                    rasmni_ochirish(rasm)
                    raise RuntimeError('keyingi qadam yiqildi')
            except RuntimeError:
                pass
        self.assertTrue(Rasm.objects.exists())
        self.assertTrue(all(os.path.exists(p) for p in yollar))  # yozuv qaytdi — fayllar ham joyida

    def test_boshqa_sotuvchi_ochira_olmaydi_rahbar_ochiradi(self):
        dilnoza = Xodim.objects.create(salon=self.salon, ism='Dilnoza')
        self.yukla(self.malika, rasm_fayl((400, 600)))
        rid = Rasm.objects.get().id
        self.assertEqual(self.api(dilnoza).delete(f'/api/rasmlar/{rid}/').status_code, 403)
        # B-28: «×» faqat ruxsat bo'lsa — rasm JSON ida ochira_oladi
        def ruxsat(x):
            return self.api(x).get(f'/api/liboslar/{self.libos.id}/').json()['rasmlar'][0]['ochira_oladi']
        self.assertEqual((ruxsat(dilnoza), ruxsat(self.malika), ruxsat(self.rahbar)), (False, True, True))
        self.assertEqual(self.api(self.rahbar).delete(f'/api/rasmlar/{rid}/').status_code, 204)

    def test_boshqa_salon_rasmi_topilmaydi(self):
        self.yukla(self.malika, rasm_fayl((400, 600)))
        _, xodim_b, _ = salon_yarat('b')
        self.assertEqual(self.api(xodim_b).delete(f'/api/rasmlar/{Rasm.objects.get().id}/').status_code, 404)


class AksessuarRasmTests(RasmBase):
    """Aksessuar kartochkasi rasmi: libos rasmi kabi ishlov, bitta rasm, yangi zakazda ko'rinadi."""

    def setUp(self):
        super().setUp()
        from .models import Kategoriya
        from .services import aksessuar_qoshish
        akat = Kategoriya.objects.create(salon=self.salon, nomi='Fata', turi='aksessuar')
        self.fata = aksessuar_qoshish(salon=self.salon, xodim=self.rahbar, nomi='Fata', kod='ft', kategoriya=akat,
                                      ijara_narxi=300_000, tannarx=900_000, soni=2)
        self.u = f'/api/aksessuarlar/{self.fata.id}/rasm/'

    def test_yuklash_almashtirish_va_yangi_zakazda(self):
        c = self.api(self.malika)  # sotuvchi ham yuklaydi (libos rasmi kabi)
        r = c.post(self.u, {'rasm': rasm_fayl((1200, 1200), nom='toj.png', format='PNG')}, format='multipart')
        self.assertEqual(r.status_code, 201, r.content)
        self.fata.refresh_from_db()
        with Image.open(self.fata.rasm.path) as katta, Image.open(self.fata.rasm_kichik.path) as kichik:
            self.assertEqual((katta.format, katta.size, kichik.size), ('WEBP', (800, 1200), (300, 450)))
        eski = self.fata.rasm.path
        with self.captureOnCommitCallbacks(execute=True):  # eski fayl faqat tranzaksiya tugagach o'chadi
            c.post(self.u, {'rasm': rasm_fayl((900, 1350))}, format='multipart')
        self.fata.refresh_from_db()
        self.assertFalse(os.path.exists(eski))  # almashtirilgan rasm diskda qolmaydi
        self.assertTrue(c.get(f'/api/aksessuarlar/{self.fata.id}/').data['rasm'].endswith('.webp'))
        bosh = c.get('/api/bronlar/bosh-aksessuarlar/', {'dan': '2027-05-01', 'gacha': '2027-05-02'}).data
        self.assertEqual(bosh[0]['rasm'], c.get('/api/aksessuarlar/').data[0]['rasm'])

    def test_notogri_fayl_va_ochirish_faqat_rahbar(self):
        notogri = SimpleUploadedFile('a.jpg', b'rasm emas', content_type='image/jpeg')
        self.assertEqual(self.api(self.malika).post(self.u, {'rasm': notogri}, format='multipart').status_code, 409)
        self.api(self.malika).post(self.u, {'rasm': rasm_fayl((600, 900))}, format='multipart')
        self.fata.refresh_from_db()
        fayl = self.fata.rasm_kichik.path
        self.assertEqual(self.api(self.malika).delete(self.u).status_code, 403)
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(self.api(self.rahbar).delete(self.u).status_code, 204)
        self.fata.refresh_from_db()
        self.assertFalse(self.fata.rasm)
        self.assertFalse(os.path.exists(fayl))
        self.assertIsNone(self.api(self.rahbar).get(f'/api/aksessuarlar/{self.fata.id}/').data['rasm'])


def _jpeg(img, nom='r.jpg'):
    buf = io.BytesIO()
    img.save(buf, 'JPEG', quality=95)
    return SimpleUploadedFile(nom, buf.getvalue(), content_type='image/jpeg')


class RasmKadrlashTests(RasmBase):
    """2:3 ga sig'magan rasmning bo'sh chetlari rasmning o'sha tomondagi foni rangida (egasi, 2026-12-03: Dashboard
    plitkasida to'q fonli rasm tepasida oq tasma ko'rinardi). Oq fonli rasmda — avvalgidek oq."""

    def piksel(self, fayl, nuqta):
        with Image.open(fayl.path) as im:
            return im.convert('RGB').getpixel(nuqta)

    def test_tepa_va_past_chetlari_oz_rangida(self):
        img = Image.new('RGB', (1500, 1000), (120, 20, 20))
        img.paste((20, 20, 30), (0, 0, 1500, 120))       # to'q osmon
        img.paste((235, 230, 220), (0, 880, 1500, 1000))  # och pol
        self.assertEqual(self.yukla(self.malika, _jpeg(img)).status_code, 201)
        rasm = Rasm.objects.get()
        for fayl, (w, h) in ((rasm.katta, KATTA), (rasm.kichik, KICHIK)):
            self.assertLess(max(self.piksel(fayl, (w // 2, 3))), 60)           # tepada to'q — oq tasma yo'q
            self.assertGreater(min(self.piksel(fayl, (w // 2, h - 3))), 200)   # pastda och

    def test_oq_fonli_rasm_chetlari_oq_qoladi(self):
        img = Image.new('RGB', (1500, 1000), 'white')
        img.paste((10, 10, 10), (500, 300, 1000, 700))
        self.assertEqual(self.yukla(self.malika, _jpeg(img)).status_code, 201)
        self.assertGreater(min(self.piksel(Rasm.objects.get().katta, (400, 5))), 245)

    def test_tor_tik_rasm_yonlari_chet_rangida(self):
        self.assertEqual(self.yukla(self.malika, _jpeg(Image.new('RGB', (600, 1800), (30, 90, 30)))).status_code, 201)
        r, g, b = self.piksel(Rasm.objects.get().katta, (5, 600))   # 400 × 1200 rasm, chap-o'ngda 200 px bo'sh joy
        self.assertGreater(g, 60)
        self.assertLess(max(r, b), 60)

    def test_chetga_tekkan_etak_ostida_fon_rangi(self):
        """Pastki chetning ko'p qismiga oq etak tegib tursa ham bo'sh joy rasmning foni (qora) — chetning o'rtacha
        rangi (oq yoki kulrang) tasma bo'lib qolmaydi."""
        img = Image.new('RGB', (1500, 1000), (12, 12, 12))
        img.paste((235, 232, 228), (300, 700, 1200, 1000))   # etak pastki chetning 60 % ini egallaydi
        self.assertEqual(self.yukla(self.malika, _jpeg(img)).status_code, 201)
        rasm = Rasm.objects.get()
        for fayl, (w, h) in ((rasm.katta, KATTA), (rasm.kichik, KICHIK)):
            self.assertLess(max(self.piksel(fayl, (w // 2, h - 3))), 60)   # etak ostida ham to'q
            self.assertLess(max(self.piksel(fayl, (w // 2, 3))), 60)

    def test_yaxlitlashdan_qolgan_1px_chet_ham_fon_rangida(self):
        """1000×1501 → 799×1200: markazlashda x = 0 bo'lsa ham o'ngdagi 1 px ustun oq chiziq bo'lib qolmaydi."""
        self.assertEqual(self.yukla(self.malika, _jpeg(Image.new('RGB', (1000, 1501), (20, 20, 60)))).status_code, 201)
        self.assertLess(max(self.piksel(Rasm.objects.get().katta, (KATTA[0] - 1, KATTA[1] // 2))), 90)


class RasmQaytaIshlashTests(RasmBase):
    """`rasmlarni_qayta_ishla`: eski (oq chetli) nusxalar asl nusxadan qayta yasaladi."""

    def eski_usulda(self, rasm):
        """Buyruqdan oldingi holat: bo'sh chetlar oq (avvalgi kadrlash)."""
        with rasm.asl.open('rb') as f:
            img = Image.open(f)
            img.load()
        oq = _oq_fonda(img)
        for maydon, o in (('katta', KATTA), ('kichik', KICHIK)):
            t = oq.copy()
            t.thumbnail(o)
            k = Image.new('RGB', o, 'white')
            k.paste(t, ((o[0] - t.width) // 2, (o[1] - t.height) // 2))
            buf = io.BytesIO()
            k.save(buf, 'WEBP')
            getattr(rasm, maydon).save(f'{maydon}.webp', ContentFile(buf.getvalue()), save=False)
        rasm.save()
        return rasm

    def nomlar(self, rasm):
        rasm.refresh_from_db()
        return rasm.asl.name, rasm.katta.name, rasm.kichik.name

    def test_bosh_chetli_rasm_qayta_yasaladi_eski_fayllar_ochiriladi(self):
        self.yukla(self.malika, rasm_fayl((1500, 1000), rang=(200, 30, 30)))
        rasm = self.eski_usulda(Rasm.objects.get())
        with Image.open(rasm.katta.path) as im:
            self.assertGreater(min(im.convert('RGB').getpixel((400, 5))), 245)   # oldin: tepada oq tasma
        asl, katta, kichik = self.nomlar(rasm)
        eski_yollar = [rasm.katta.path, rasm.kichik.path]
        out = io.StringIO()
        call_command('rasmlarni_qayta_ishla', stdout=out)
        self.assertIn('qayta yasaladi: 1', out.getvalue())
        yangi = self.nomlar(rasm)
        self.assertEqual(yangi[0], asl)                                  # asl nusxa o'zgarmaydi
        self.assertNotIn(katta, yangi)
        self.assertNotIn(kichik, yangi)
        self.assertFalse(any(os.path.exists(y) for y in eski_yollar))    # eski fayllar diskdan o'chdi
        with Image.open(rasm.katta.path) as im:
            q, y_, k = im.convert('RGB').getpixel((400, 5))
            self.assertGreater(q, 150)                                   # endi tepada rasm cheti rangi (qizil)
            self.assertLess(max(y_, k), 80)

    def test_2_3_rasm_va_sinov_rejimi_tegilmaydi(self):
        self.yukla(self.malika, rasm_fayl((800, 1200)))   # aynan 2:3 va kanvasdan kichik emas — bo'sh cheti yo'q
        self.yukla(self.malika, rasm_fayl((1500, 1000), rang=(200, 30, 30)))
        oldin = [self.nomlar(r) for r in Rasm.objects.order_by('id')]
        out = io.StringIO()
        call_command('rasmlarni_qayta_ishla', '--sinov', stdout=out)
        self.assertIn("Ko'rildi: 2, qayta yasalardi (--sinov): 1", out.getvalue())   # faqat yotig'i
        call_command('rasmlarni_qayta_ishla', stdout=io.StringIO())
        keyin = [self.nomlar(r) for r in Rasm.objects.order_by('id')]
        self.assertEqual(keyin[0], oldin[0])                             # 2:3 rasmga tegilmadi
        self.assertNotEqual(keyin[1][1], oldin[1][1])



class RasmKameraKesishTests(RasmBase):
    """Kamera rasmi (3:4 yoki 9:16 tik) ortiqcha tomoni kesilib aniq 2:3 bo'ladi va «standart» hisoblanadi
    (egasi, 2026-12-08: «Kamerada olingan rasm standartga tushishi kerak»). Kesish libos turgan joyga qarab."""

    def katta(self):
        rasm = Rasm.objects.get()
        return rasm, Image.open(rasm.katta.path).convert('RGB')

    def test_3_4_kamera_rasmi_standart_va_bosh_chetsiz(self):
        img = Image.new('RGB', (3000, 4000), (20, 20, 20))
        img.paste((240, 240, 240), (1100, 500, 1900, 3800))     # libos o'rtada
        self.assertEqual(self.yukla(self.malika, _jpeg(img)).status_code, 201)
        rasm, k = self.katta()
        self.assertTrue(rasm.standart)
        self.assertEqual(k.size, KATTA)
        self.assertGreater(min(k.getpixel((KATTA[0] // 2, KATTA[1] // 2))), 200)

    def test_9_16_kamera_rasmi_standart(self):
        self.assertEqual(self.yukla(self.malika, rasm_fayl((1125, 2000))).status_code, 201)
        self.assertTrue(Rasm.objects.get().standart)

    def test_chetdagi_libos_kesilib_qolmaydi(self):
        """Libos o'ng chetga yaqin tursa, kesish chap tomondan — libos to'liq qoladi."""
        img = Image.new('RGB', (3000, 4000), (20, 20, 20))
        img.paste((240, 30, 30), (2600, 500, 2990, 3800))       # o'ng chetga deyarli tegib turgan libos
        self.assertEqual(self.yukla(self.malika, _jpeg(img)).status_code, 201)
        _, k = self.katta()
        q, y_, b = k.getpixel((KATTA[0] - 10, KATTA[1] // 2))
        self.assertGreater(q, 150)                               # o'ng chetda hamon libos (qizil)
        self.assertLess(max(y_, b), 90)

    def test_yotiq_rasm_kesilmaydi_standart_emas(self):
        self.assertEqual(self.yukla(self.malika, rasm_fayl((2000, 1500))).status_code, 201)
        self.assertFalse(Rasm.objects.get().standart)

    def test_buyruq_eski_kamera_rasmini_kesib_standart_qiladi(self):
        self.yukla(self.malika, rasm_fayl((1500, 2000)))
        rasm = Rasm.objects.get()
        Rasm.objects.filter(id=rasm.id).update(standart=False)   # eski usulda yuklangan: «2:3 emas»
        out = io.StringIO()
        call_command('rasmlarni_qayta_ishla', stdout=out)
        self.assertIn('qayta yasaladi: 1', out.getvalue())
        rasm.refresh_from_db()
        self.assertTrue(rasm.standart)

class RasmKengaytmaTests(RasmBase):
    """Asl nusxa kengaytmasi fayl nomidan emas, tekshirilgan formatdan olinadi (/media/ dan HTML bo'lib ochilmasin)."""

    def test_html_deb_nomlangan_rasm_jpg_bolib_saqlanadi(self):
        r = self.yukla(self.malika, rasm_fayl((600, 900), nom='rasm.html'))
        self.assertEqual(r.status_code, 201, r.content)
        self.assertTrue(Rasm.objects.get().asl.name.endswith('.jpg'))

    def test_png_kengaytmasi_formatdan(self):
        r = self.yukla(self.malika, rasm_fayl((600, 900), format='PNG', nom='nomsiz'))
        self.assertEqual(r.status_code, 201, r.content)
        self.assertTrue(Rasm.objects.get().asl.name.endswith('.png'))
