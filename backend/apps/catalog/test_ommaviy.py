"""Bir nechta libosni bir safarda qo'shish: prefiks + raqamlar oralig'i (LB100–LB200), bitta kategoriyaga."""
from apps.bookings.tests import salon_yarat
from apps.notify.models import Xabar
from apps.tenants.models import Filial, Jurnal, Salon, SalonSozlamalari, sozlama

from .models import Kategoriya, Libos
from .services import KatalogXatosi, liboslarni_ommaviy_qoshish, oraliq_artikullari
from .tests import KatalogBase

URL = '/api/liboslar/ommaviy/'


class OmmaviyQoshishTests(KatalogBase):
    def yubor(self, xodim, **kw):
        body = {'prefiks': 'LB', 'dan': 100, 'gacha': 104, 'kategoriya': self.kat.id, **kw}
        return self.api(xodim).post(URL, body, format='json')

    def test_rahbar_narx_bilan_qoshsa_darhol_katalogda(self):
        r = self.yubor(self.rahbar, ijara_narxi=1_500_000, tannarx=4_000_000, zalog=500_000)
        self.assertEqual(r.status_code, 201, r.content)
        d = r.json()
        self.assertEqual((d['qoshildi'], d['birinchi'], d['oxirgi'], d['otkazildi'], d['holat']),
                         (5, 'LB100', 'LB104', [], 'bosh'))
        qs = Libos.objects.filter(salon=self.salon).order_by('artikul')
        self.assertEqual(list(qs.values_list('artikul', flat=True)), ['LB100', 'LB101', 'LB102', 'LB103', 'LB104'])
        l = qs.first()
        self.assertEqual((l.kategoriya_id, l.nomi, l.ijara_narxi, l.tannarx, l.zalog, l.qoshgan_id, l.holat),
                         (self.kat.id, self.kat.nomi, 1_500_000, 4_000_000, 500_000, self.rahbar.id, 'bosh'))
        # jurnalga bitta yozuv (har libos uchun emas)
        j = Jurnal.objects.filter(salon=self.salon, harakat='libos_qoshildi')
        self.assertEqual(j.count(), 1)
        self.assertEqual(j.get().obyekt, '5 ta libos (ommaviy)')
        self.assertIn('LB100–LB104', j.get().yangi)

    def test_narxsiz_qoshilsa_tasdiq_kutadi_va_nom_berilsa_shu(self):
        r = self.yubor(self.rahbar, ijara_narxi=1_500_000, nomi='Oq atlas')  # tannarx yo'q — katalogga chiqmaydi
        self.assertEqual(r.json()['holat'], 'tasdiq_kutilmoqda')
        self.assertEqual(set(Libos.objects.values_list('holat', 'nomi', 'ijara_narxi')),
                         {('tasdiq_kutilmoqda', 'Oq atlas', 1_500_000)})
        self.assertEqual(Xabar.objects.filter(tur='yangi_libos').count(), 0)  # rahbarning o'zi qo'shdi — xabar yo'q

    def test_bor_artikullar_otkaziladi_hammasi_bor_bolsa_409(self):
        self.yangi(self.api(self.rahbar), 'LB102')
        d = self.yubor(self.rahbar).json()
        self.assertEqual((d['qoshildi'], d['otkazildi']), (4, ['LB102']))
        self.assertEqual(Libos.objects.filter(artikul='LB102').count(), 1)
        r = self.yubor(self.rahbar)
        self.assertEqual(r.status_code, 409)
        self.assertIn('allaqachon bor', r.json()['detail'])
        # kichik harfda bor artikul ham o'tkazib yuboriladi
        Libos.objects.filter(artikul='LB103').update(artikul='lb103x')
        Libos.objects.filter(artikul='LB104').update(artikul='lb104')
        d = self.yubor(self.rahbar).json()
        self.assertEqual((d['qoshildi'], d['otkazildi']), (1, ['LB100', 'LB101', 'LB102', 'LB104']))
        self.assertFalse(Libos.objects.filter(artikul='LB104').exists())

    def test_bosh_nol_xonasi_saqlanadi_va_tartib_togri(self):
        self.assertEqual(oraliq_artikullari('LB', 8, 11, 3), ['LB008', 'LB009', 'LB010', 'LB011'])
        self.assertEqual(oraliq_artikullari('', 9, 10), ['9', '10'])
        d = self.yubor(self.rahbar, dan=98, gacha=101, xona=3).json()
        self.assertEqual((d['birinchi'], d['oxirgi']), ('LB098', 'LB101'))
        self.assertEqual(list(Libos.objects.order_by('artikul').values_list('artikul', flat=True)),
                         ['LB098', 'LB099', 'LB100', 'LB101'])  # bir xil xonali — satr tartibi ham to'g'ri

    def test_notogri_oraliq_va_chegara(self):
        r = self.yubor(self.rahbar, dan=200, gacha=100)
        self.assertEqual(r.status_code, 409)
        self.assertIn('kichik', r.json()['detail'])
        r = self.yubor(self.rahbar, dan=100, gacha=20_000)
        self.assertEqual(r.status_code, 409)
        self.assertIn("ko'pi bilan 500", r.json()['detail'])
        r = self.yubor(self.rahbar, prefiks='X' * 40, dan=10 ** 10, gacha=10 ** 10 + 1)   # 51 belgi
        self.assertEqual(r.status_code, 409)
        self.assertIn('juda uzun', r.json()['detail'])
        self.assertEqual(self.yubor(self.rahbar, dan=-1).status_code, 400)
        self.assertEqual(Libos.objects.count(), 0)
        # roppa-rosa 50 belgi — sig'adi (jurnal yozuvi ham buzilmaydi)
        r = self.yubor(self.rahbar, prefiks='X' * 40, dan=10 ** 9, gacha=10 ** 9 + 1, xona=10)
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(len(r.json()['oxirgi']), 50)

    def test_begona_va_aksessuar_kategoriyasi(self):
        _, _, boshqa_kat = salon_yarat('boshqa')
        self.assertEqual(self.yubor(self.rahbar, kategoriya=boshqa_kat.id).status_code, 400)
        aks = Kategoriya.objects.create(salon=self.salon, nomi='Tojlar', turi=Kategoriya.Turi.AKSESSUAR)
        r = self.yubor(self.rahbar, kategoriya=aks.id)
        self.assertEqual(r.status_code, 409)
        self.assertEqual(Libos.objects.count(), 0)

    def test_sotuvchi_tasdiqqa_yuboradi_rahbarga_bitta_xabar(self):
        r = self.yubor(self.malika, ijara_narxi=1_000_000, tannarx=9_999_999)  # tannarx e'tiborga olinmaydi
        self.assertEqual(r.json()['holat'], 'tasdiq_kutilmoqda')
        self.assertFalse(Libos.objects.exclude(tannarx=None).exists())
        xabarlar = Xabar.objects.filter(tur='yangi_libos')
        self.assertEqual(xabarlar.count(), 1)                                   # 5 ta libos — bitta xabar
        self.assertIn('5 ta libos', xabarlar.get().matn)
        self.assertIn('LB100–LB104', xabarlar.get().matn)
        sozlama(self.salon)
        SalonSozlamalari.objects.filter(salon=self.salon).update(sotuvchi_libos_qoshadi=False)
        r = self.yubor(self.malika, dan=200, gacha=201)
        self.assertEqual(r.status_code, 409)
        self.assertIn('faqat rahbar', r.json()['detail'])

    def test_faqat_korish_salonida_yopiq(self):
        Salon.objects.filter(id=self.salon.id).update(holat=Salon.Holat.FAQAT_KORISH)
        self.assertEqual(self.yubor(self.rahbar).status_code, 403)
        self.assertEqual(Libos.objects.count(), 0)

    def test_filial_va_boshqa_salonga_tegmaydi(self):
        f = Filial.objects.create(salon=self.salon, nomi='Chilonzor')
        natija = liboslarni_ommaviy_qoshish(salon=self.salon, xodim=self.rahbar, kategoriya=self.kat, prefiks=' LB ',
                                            dan=1, gacha=2, ijara_narxi=1, tannarx=1, filial=f)
        self.assertEqual(natija['birinchi'], 'LB1')                             # prefiks chetidagi bo'sh joy olinadi
        self.assertEqual(set(Libos.objects.values_list('filial_id', flat=True)), {f.id})
        with self.assertRaises(KatalogXatosi):
            liboslarni_ommaviy_qoshish(salon=self.salon, xodim=self.rahbar, kategoriya=self.kat, prefiks='LB', dan=1, gacha=2)


    def test_rahbar_filial_tanlaydi_sotuvchi_tanlay_olmaydi(self):
        """(341) Formada filial: rahbar tanlaydi (null — biriktirilmagan), sotuvchida doim shu qurilma filiali."""
        f = Filial.objects.create(salon=self.salon, nomi='Yunusobod')
        r = self.yubor(self.rahbar, dan=1, gacha=2, filial=f.id)
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(set(Libos.objects.filter(artikul__in=['LB1', 'LB2']).values_list('filial_id', flat=True)), {f.id})
        self.yubor(self.rahbar, dan=3, gacha=3, filial=None)
        self.assertIsNone(Libos.objects.get(artikul='LB3').filial_id)
        self.yubor(self.malika, dan=4, gacha=4, filial=f.id)                   # sotuvchi — e'tiborsiz
        self.assertIsNone(Libos.objects.get(artikul='LB4').filial_id)
        boshqa = Filial.objects.create(salon=salon_yarat('begona')[0], nomi='X')
        self.assertEqual(self.yubor(self.rahbar, dan=5, gacha=5, filial=boshqa.id).status_code, 404)
        self.assertFalse(Libos.objects.filter(artikul='LB5').exists())

    def test_bor_artikullar_oldindan_korinadi(self):
        self.yangi(self.api(self.rahbar), 'LB102')
        Libos.objects.filter(artikul='LB102').update(artikul='lb102')       # katta-kichik harf farq qilmaydi
        r = self.api(self.malika).get(URL + 'bor/', {'prefiks': 'LB', 'dan': 100, 'gacha': 104})
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json(), {'soni': 5, 'bor': ['LB102']})
        r = self.api(self.malika).get(URL + 'bor/', {'prefiks': 'LB', 'dan': 1, 'gacha': 5000})
        self.assertEqual(r.json(), {'soni': 0, 'bor': []})                   # chegaradan oshsa — so'ramaydi
        self.assertEqual(self.api(self.malika).get(URL + 'bor/', {'dan': 'x', 'gacha': 1}).status_code, 400)

class ToplamTests(KatalogBase):
    """(313) Egasi, 2026-12-11: to'plam (yetkazib beruvchi, har qator qiymati, jami tannarx), birdan tasdiqlash va rad etish."""

    def yubor(self, xodim, **kw):
        body = {'prefiks': 'LB', 'dan': 100, 'gacha': 104, 'kategoriya': self.kat.id, **kw}
        return self.api(xodim).post(URL, body, format='json')

    def test_jami_tannarx_teng_bolinadi_va_yetkazib_beruvchi_qarzi(self):
        from .models import LibosToplami, YetkazibBeruvchi
        from .yetkazib import holati
        yb = YetkazibBeruvchi.objects.create(salon=self.salon, nomi='Ali aka')
        r = self.yubor(self.rahbar, ijara_narxi=1_000_000, jami_tannarx=10_000_002, yetkazib_beruvchi=yb.id)
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(r.json()['holat'], 'bosh')
        tannarxlar = list(Libos.objects.order_by('artikul').values_list('tannarx', flat=True))
        self.assertEqual(tannarxlar, [2_000_001, 2_000_001, 2_000_000, 2_000_000, 2_000_000])
        self.assertEqual(holati(self.salon)[yb.id]['qarz'], 10_000_002)           # aynan kiritilgan summa
        t = LibosToplami.objects.get()
        self.assertEqual((t.soni, t.birinchi, t.oxirgi, t.yetkazib_beruvchi_id), (5, 'LB100', 'LB104', yb.id))
        self.assertEqual(set(Libos.objects.values_list('toplam_id', flat=True)), {t.id})
        # ikkalasi birga — xato
        r = self.yubor(self.rahbar, dan=200, gacha=201, tannarx=1, jami_tannarx=2)
        self.assertEqual(r.status_code, 409)

    def test_har_qator_qiymati_aralash_holat(self):
        r = self.yubor(self.rahbar, ijara_narxi=1_000_000, qatorlar={
            'LB100': {'olcham': '42', 'rang': 'oq', 'tannarx': 3_000_000},
            'LB101': {'ijara_narxi': 2_000_000, 'tannarx': 5_000_000}, 'LB999': {'olcham': 'x'}})
        d = r.json()
        self.assertEqual((d['holat'], d['katalogda'], d['kutmoqda']), ('aralash', 2, 3), d)
        a = Libos.objects.get(artikul='LB100')
        self.assertEqual((a.olcham, a.rang, a.ijara_narxi, a.tannarx, a.holat), ('42', 'oq', 1_000_000, 3_000_000, 'bosh'))
        b = Libos.objects.get(artikul='LB101')
        self.assertEqual((b.ijara_narxi, b.holat), (2_000_000, 'bosh'))
        self.assertEqual(Libos.objects.get(artikul='LB102').holat, 'tasdiq_kutilmoqda')

    def test_sotuvchi_tannarx_va_yetkazib_beruvchi_yubora_olmaydi(self):
        from .models import YetkazibBeruvchi
        yb = YetkazibBeruvchi.objects.create(salon=self.salon, nomi='Ali aka')
        r = self.yubor(self.malika, ijara_narxi=1, jami_tannarx=500, yetkazib_beruvchi=yb.id,
                       qatorlar={'LB100': {'tannarx': 7, 'olcham': 'S'}})
        self.assertEqual(r.status_code, 201, r.content)
        self.assertFalse(Libos.objects.exclude(tannarx=None).exists())
        self.assertFalse(Libos.objects.exclude(yetkazib_beruvchi=None).exists())
        self.assertEqual(Libos.objects.get(artikul='LB100').olcham, 'S')

    def test_birdan_tasdiqlash_jami_bilan_va_toplamlar_royxati(self):
        from .models import YetkazibBeruvchi
        from .yetkazib import holati
        self.yubor(self.malika, ijara_narxi=1_000_000)
        r = self.api(self.rahbar).get('/api/libos-toplamlari/')
        self.assertEqual([(x['kutmoqda'], x['birinchi'], x['qoshgan']) for x in r.json()], [(5, 'LB100', self.malika.ism)])
        # tasdiq kutayotgan to'plamlar — rahbar oynasi; sotuvchiga (boshqa filialnikini ham) API orqali ham berilmaydi
        self.assertEqual(self.api(self.malika).get('/api/libos-toplamlari/').status_code, 403)
        ids = list(Libos.objects.order_by('artikul').values_list('id', flat=True))
        yb = YetkazibBeruvchi.objects.create(salon=self.salon, nomi='Ali aka')
        qatorlar = [{'id': i, 'ijara_narxi': 1_500_000} for i in ids[:3]]
        r = self.api(self.malika).post('/api/liboslar/tasdiq-kop/', {'qatorlar': qatorlar, 'jami_tannarx': 9}, format='json')
        self.assertEqual(r.status_code, 403)                                    # sotuvchi tasdiqlamaydi
        r = self.api(self.rahbar).post('/api/liboslar/tasdiq-kop/', {'qatorlar': qatorlar}, format='json')
        self.assertEqual(r.status_code, 409)
        self.assertIn('Tannarx kiritilmagan', r.json()['detail'])
        r = self.api(self.rahbar).post('/api/liboslar/tasdiq-kop/',
                                       {'qatorlar': qatorlar, 'jami_tannarx': 9_000_000, 'yetkazib_beruvchi': yb.id}, format='json')
        self.assertEqual(r.json(), {'tasdiqlandi': 3})
        self.assertEqual(set(Libos.objects.filter(id__in=ids[:3]).values_list('holat', 'tannarx', 'ijara_narxi')),
                         {('bosh', 3_000_000, 1_500_000)})
        self.assertEqual(holati(self.salon)[yb.id]['qarz'], 9_000_000)
        # qayta yuborilsa — endi tasdiq kutmayapti, hech narsa o'zgarmaydi
        r = self.api(self.rahbar).post('/api/liboslar/tasdiq-kop/', {'qatorlar': qatorlar, 'jami_tannarx': 1}, format='json')
        self.assertEqual(r.status_code, 409)
        self.assertEqual(self.api(self.rahbar).get('/api/libos-toplamlari/').json()[0]['kutmoqda'], 2)

    def test_jami_tannarx_bor_artikul_bolsa_qoshilmaydi(self):
        """Jami tannarx qolganlariga bo'linib, har birining tannarxi oshib ketmasin: oraliqda bor artikul bo'lsa — rad."""
        self.yangi(self.api(self.rahbar), 'LB102')
        r = self.yubor(self.rahbar, ijara_narxi=1_000_000, jami_tannarx=5_000_000)
        self.assertEqual(r.status_code, 409)
        self.assertIn('LB102', r.json()['detail'])
        self.assertEqual(Libos.objects.filter(artikul__startswith='LB').count(), 1)
        # har libosning tannarxi bilan — bor artikul o'tkazib yuboriladi (avvalgidek)
        d = self.yubor(self.rahbar, ijara_narxi=1_000_000, tannarx=1_000_000).json()
        self.assertEqual((d['qoshildi'], d['otkazildi']), (4, ['LB102']))

    def test_ortiqcha_liboslar_ochiriladi_tarixi_borlari_yoq(self):
        """(345) «Belgilash → O'chirish»: izi yo'q libos butunlay o'chadi, artikul bo'shaydi; zakazi bori — hech biri o'chmaydi."""
        from datetime import timedelta

        from django.utils import timezone

        from apps.orders.services import zakaz_yaratish
        self.yubor(self.rahbar, ijara_narxi=1_000_000, tannarx=2_000_000)
        ls = list(Libos.objects.filter(salon=self.salon).order_by('artikul'))
        bugun = timezone.localdate()
        zakaz_yaratish(salon=self.salon, xodim=self.rahbar, telefon='+998901234599', olib_ketish=bugun + timedelta(days=30),
                       qaytarish=bugun + timedelta(days=31), libos_idlari=[ls[0].id])
        url = '/api/liboslar/ochir-kop/'
        self.assertEqual(self.api(self.malika).post(url, {'idlar': [ls[1].id]}, format='json').status_code, 403)
        r = self.api(self.rahbar).post(url, {'idlar': [l.id for l in ls]}, format='json')
        self.assertEqual(r.status_code, 409, r.content)
        self.assertIn('LB100', str(r.content.decode()))
        self.assertEqual(Libos.objects.filter(salon=self.salon).count(), 5)
        r = self.api(self.rahbar).post(url, {'idlar': [l.id for l in ls[1:]]}, format='json')
        self.assertEqual((r.status_code, r.json()), (200, {'ochirildi': 4}))
        self.assertEqual(list(Libos.objects.filter(salon=self.salon).values_list('artikul', flat=True)), ['LB100'])
        j = Jurnal.objects.filter(salon=self.salon, harakat='libos_ochirildi')
        self.assertEqual(j.count(), 1)
        self.assertIn('LB101–LB104', j.get().eski)
        # artikul bo'shadi — qaytadan qo'shiladi
        r = self.yubor(self.rahbar, dan=101, gacha=102, ijara_narxi=1_000_000)
        self.assertEqual((r.status_code, r.json()['qoshildi']), (201, 2))

    def test_tasdiqda_yetkazib_beruvchi_va_tolov_xaridga_yoziladi(self):
        """(344) Sotuvchi qo'shgan to'plam: rahbar tasdiqda yetkazib beruvchi va to'lovni kiritsa, «Xaridlar»da ham ko'rinsin."""
        from .models import LibosToplami, YetkazibBeruvchi
        from .xaridlar import xaridlar_holati
        self.yubor(self.malika, ijara_narxi=1_000_000)
        yb = YetkazibBeruvchi.objects.create(salon=self.salon, nomi='Ali aka')
        ids = list(Libos.objects.order_by('artikul').values_list('id', flat=True))
        r = self.api(self.rahbar).post('/api/liboslar/tasdiq-kop/', {
            'qatorlar': [{'id': i, 'ijara_narxi': 1_000_000} for i in ids], 'jami_tannarx': 5_000_000,
            'yetkazib_beruvchi': yb.id, 'tolandi': 2_000_000}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        t = LibosToplami.objects.get()
        self.assertEqual((t.yetkazib_beruvchi_id, t.tolandi, t.jami_summa), (yb.id, 2_000_000, 5_000_000))
        x = xaridlar_holati(self.salon)[0]
        self.assertEqual((x['yetkazib_beruvchi'], x['xarid'], x['tolandi']), ('Ali aka', 5_000_000, 2_000_000))

    def test_toplamlar_royxatida_rad_etilgani_sanalmaydi(self):
        self.yubor(self.malika, ijara_narxi=1_000_000)
        ids = list(Libos.objects.order_by('artikul').values_list('id', flat=True))
        r = self.api(self.rahbar).post('/api/liboslar/rad-kop/', {'idlar': ids[:2]}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        x = self.api(self.rahbar).get('/api/libos-toplamlari/').json()[0]
        self.assertEqual((x['soni'], x['kutmoqda']), (3, 3))

    def test_birdan_tasdiqlash_har_qator_tannarxi_va_narxsiz_xato(self):
        self.yubor(self.malika)
        ids = list(Libos.objects.order_by('artikul').values_list('id', flat=True))
        r = self.api(self.rahbar).post('/api/liboslar/tasdiq-kop/', {'qatorlar': [
            {'id': ids[0], 'ijara_narxi': 0, 'tannarx': 1}]}, format='json')
        self.assertEqual(r.status_code, 409)
        self.assertIn('Ijara narxi kiritilmagan', r.json()['detail'])
        r = self.api(self.rahbar).post('/api/liboslar/tasdiq-kop/', {'qatorlar': [
            {'id': ids[0], 'ijara_narxi': 10, 'tannarx': 100}, {'id': ids[1], 'ijara_narxi': 20, 'tannarx': 200}]}, format='json')
        self.assertEqual(r.json()['tasdiqlandi'], 2)
        self.assertEqual(Libos.objects.get(id=ids[1]).tannarx, 200)
        self.assertEqual(Jurnal.objects.filter(salon=self.salon, harakat='libos_tasdiqlandi').count(), 1)  # bitta yozuv

    def test_birdan_rad_etish_qarzdan_chiqaradi(self):
        from .models import YetkazibBeruvchi
        from .yetkazib import holati
        yb = YetkazibBeruvchi.objects.create(salon=self.salon, nomi='Ali aka')
        # rahbar tannarx bilan, lekin ijara narxisiz qo'shdi — tasdiq kutadi, qarzga kirgan
        self.yubor(self.rahbar, jami_tannarx=5_000_000, yetkazib_beruvchi=yb.id)
        self.assertEqual(holati(self.salon)[yb.id]['qarz'], 5_000_000)
        ids = list(Libos.objects.values_list('id', flat=True))
        r = self.api(self.rahbar).post('/api/liboslar/rad-kop/', {'idlar': ids, 'sabab': 'oraliq xato'}, format='json')
        self.assertEqual(r.json(), {'rad_etildi': 5})
        self.assertEqual(set(Libos.objects.values_list('holat', flat=True)), {'arxiv'})
        self.assertEqual(holati(self.salon).get(yb.id, {}).get('qarz', 0), 0)
        self.assertEqual(Jurnal.objects.filter(salon=self.salon, harakat='libos_rad_etildi').count(), 1)
        self.assertEqual(self.api(self.rahbar).get('/api/libos-toplamlari/').json(), [])

    def _eski_salon(self):
        # salon ochilgandan keyingi 30 kun — boshlang'ich katalog, xaridga kirmaydi
        from datetime import timedelta
        from django.utils import timezone
        Salon.objects.filter(id=self.salon.id).update(yaratilgan=timezone.now() - timedelta(days=200))
        self.salon.refresh_from_db()

    def _oy_xaridi(self):
        from django.utils import timezone
        from apps.finance.reports import libos_xaridi_oy
        b = timezone.localdate()
        r = libos_xaridi_oy(self.salon, b.year, b.month)
        return r['libos_xaridi'], r['libos_xaridi_soni']

    def test_rad_etilgan_libos_xarid_hisobidan_chiqadi(self):
        """(337) Rad etilgan libos — xato yozuv: tannarxi «liboslarga ketgan pul»da va xarid summasida qolmasin."""
        from .models import YetkazibBeruvchi
        from .xaridlar import xaridlar_holati
        self._eski_salon()
        yb = YetkazibBeruvchi.objects.create(salon=self.salon, nomi='Ali aka')
        for qoshimcha in ({}, {'yetkazib_beruvchi': yb.id}):
            with self.subTest(qoshimcha):
                Libos.objects.all().delete()
                self.yubor(self.rahbar, jami_tannarx=5_000_000, **qoshimcha)
                self.assertEqual(self._oy_xaridi()[0], 0 if qoshimcha else 5_000_000)
                ids = list(Libos.objects.order_by('artikul').values_list('id', flat=True))
                r = self.api(self.rahbar).post('/api/liboslar/rad-kop/', {'idlar': ids[:2]}, format='json')
                self.assertEqual(r.status_code, 200, r.content)
                self.assertEqual(self._oy_xaridi(), (0 if qoshimcha else 3_000_000, 3))
                x = xaridlar_holati(self.salon)[0]
                self.assertEqual((x['soni'], x['xarid']), (3, 3_000_000))
                # qolgan summani qayta bo'lish ham rad etilganlar pulini qaytarib qo'shmaydi
                r = self.api(self.rahbar).post(f"/api/xaridlar/{x['id']}/")
                self.assertEqual(r.status_code, 200, r.content)
                self.assertEqual(self._oy_xaridi()[0], 0 if qoshimcha else 3_000_000)

    def test_yakka_rad_etish_ham_xariddan_chiqaradi(self):
        self._eski_salon()
        self.yubor(self.rahbar, tannarx=1_000_000)  # har libosniki alohida — xarid summasi yozilmagan
        l = Libos.objects.order_by('artikul').first()
        r = self.api(self.rahbar).post(f'/api/liboslar/{l.id}/rad/', {'sabab': 'takror'}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(self._oy_xaridi(), (4_000_000, 4))
        self.assertIn('1000000', Jurnal.objects.get(salon=self.salon, harakat='libos_rad_etildi').eski)


class LiboslargaAmalTests(KatalogBase):
    """(314) Egasi, 2026-12-11: belgilangan liboslarga bitta amal — hammasi yoki hech biri, jurnalga bitta yozuv."""
    URL = '/api/liboslar/amal/'

    def setUp(self):
        super().setUp()
        liboslarni_ommaviy_qoshish(salon=self.salon, xodim=self.rahbar, kategoriya=self.kat, prefiks='A', dan=1, gacha=3,
                                   ijara_narxi=1_000_000, tannarx=1)
        self.ids = list(Libos.objects.order_by('artikul').values_list('id', flat=True))

    def amal(self, amal, qiymat, idlar=None, xodim=None, **kw):
        return self.api(xodim or self.rahbar).post(self.URL, {'idlar': idlar or self.ids, 'amal': amal, 'qiymat': qiymat, **kw},
                                                   format='json')

    def test_idlar_soni_cheklangan(self):
        """(543) ommaviy amallarda bir safardagi idlar OMMAVIY_MAKS dan oshmaydi (ommaviy qo'shishdagidek)."""
        from apps.catalog.services import OMMAVIY_MAKS
        kop = list(range(10**6, 10**6 + OMMAVIY_MAKS + 1))
        r = self.api(self.rahbar)
        self.assertEqual(self.amal('ijara_narxi', 1_100_000, idlar=kop).status_code, 400)
        for url in ('/api/liboslar/rad-kop/', '/api/liboslar/ochir-kop/', '/api/xaridlar/'):
            self.assertEqual(r.post(url, {'idlar': kop}, format='json').status_code, 400, url)

    def test_narx_va_foiz(self):
        Libos.objects.filter(id=self.ids[0]).update(ijara_narxi=1_234_000)
        self.assertEqual(self.amal('ijara_foiz', 10).json(), {'belgilangan': 3, 'ozgardi': 3, 'tolandi': 0})
        self.assertEqual(list(Libos.objects.order_by('artikul').values_list('ijara_narxi', flat=True)),
                         [1_357_000, 1_100_000, 1_100_000])                    # 1 000 so'mga yaxlitlanadi
        self.assertEqual(self.amal('ijara_narxi', 1_100_000).json()['ozgardi'], 1)
        self.assertEqual(self.amal('ijara_foiz', 900).status_code, 409)
        self.assertEqual(Jurnal.objects.filter(salon=self.salon, harakat='liboslar_ijara_foiz').count(), 1)

    def test_kategoriya_filial_yetkazib_beruvchi(self):
        from .models import YetkazibBeruvchi
        from .yetkazib import holati
        yangi = Kategoriya.objects.create(salon=self.salon, nomi='Kechki')
        self.amal('kategoriya', yangi.id)
        self.assertEqual(set(Libos.objects.values_list('kategoriya_id', flat=True)), {yangi.id})
        f = Filial.objects.create(salon=self.salon, nomi='Chilonzor')
        self.amal('filial', f.id)
        self.assertEqual(set(Libos.objects.values_list('filial_id', flat=True)), {f.id})
        self.amal('filial', None)
        self.assertEqual(set(Libos.objects.values_list('filial_id', flat=True)), {None})
        yb = YetkazibBeruvchi.objects.create(salon=self.salon, nomi='Ali aka')
        self.amal('yetkazib_beruvchi', yb.id)
        self.assertEqual(holati(self.salon)[yb.id]['liboslar_soni'], 3)
        _, _, begona = salon_yarat('boshqa')
        self.assertEqual(self.amal('kategoriya', begona.id).status_code, 400)

    def test_holat_hammasi_yoki_hech_biri(self):
        from datetime import timedelta
        from django.utils import timezone
        from apps.bookings.models import Bron
        from apps.bookings.services import bron_oraliq
        r = self.amal('holat', 'arxiv', idlar=self.ids[:2])
        self.assertEqual(r.json()['ozgardi'], 2)
        self.amal('holat', 'bosh', idlar=self.ids[:2])
        # bittasida kelgusi bron — hech biri arxivga o'tmaydi, xato qaysi libosda ekanini aytadi
        bugun = timezone.localdate()
        l3 = Libos.objects.get(id=self.ids[2])
        Bron.objects.create(salon=self.salon, libos=l3, oraliq=bron_oraliq(l3, bugun + timedelta(days=5), bugun + timedelta(days=7)))
        r = self.amal('holat', 'arxiv')
        self.assertEqual(r.status_code, 409)
        self.assertIn('A3', r.json()['detail'])
        self.assertEqual(set(Libos.objects.values_list('holat', flat=True)), {'bosh'})
        self.assertEqual(self.amal('holat', 'tozalashda').status_code, 400)  # qo'lda o'tkazilmaydigan holat

    def test_sotuvchi_va_tasdiq_kutayotgan(self):
        self.assertEqual(self.amal('ijara_narxi', 5, xodim=self.malika).status_code, 403)
        liboslarni_ommaviy_qoshish(salon=self.salon, xodim=self.malika, kategoriya=self.kat, prefiks='K', dan=1, gacha=1)
        k = Libos.objects.get(artikul='K1')
        r = self.amal('ijara_narxi', 5, idlar=self.ids + [k.id])
        self.assertEqual(r.status_code, 409)
        self.assertIn('Tasdiq kutayotgan', r.json()['detail'])
        self.assertFalse(Libos.objects.filter(ijara_narxi=5).exists())

    def test_yetkazib_beruvchi_tolovi_naqd_qarz_qisman(self):
        """(315) Egasi: «qarzsiz naqdga olinishi ham mumkin» — to'liq, qarzga yoki qisman."""
        from .models import YetkazibBeruvchi
        from .yetkazib import holati
        yb = YetkazibBeruvchi.objects.create(salon=self.salon, nomi='Vali aka')
        Libos.objects.filter(id__in=self.ids).update(tannarx=2_000_000)
        self.assertEqual(self.amal('yetkazib_beruvchi', yb.id, tolandi=6_000_000).json()['tolandi'], 6_000_000)
        self.assertEqual(holati(self.salon)[yb.id]['qarz'], 0)                    # naqd — qarz yo'q
        yb3 = YetkazibBeruvchi.objects.create(salon=self.salon, nomi='Sobir')
        self.amal('yetkazib_beruvchi', yb3.id, tolandi=1_000_000)                 # qisman — qolgani qarz
        self.assertEqual(holati(self.salon)[yb3.id]['qarz'], 5_000_000)
        self.amal('yetkazib_beruvchi', yb.id, idlar=self.ids[:1], tolandi=0)       # qarzga
        self.assertEqual(holati(self.salon)[yb.id]['qarz'], 2_000_000 - 6_000_000)  # yangi to'lov yozilmadi
        # ommaviy qo'shishda: to'liq to'langan — qarz qo'shilmaydi; ortig'i yozilmaydi
        yb2 = YetkazibBeruvchi.objects.create(salon=self.salon, nomi='Ali')
        r = self.api(self.rahbar).post('/api/liboslar/ommaviy/', {'prefiks': 'N', 'dan': 1, 'gacha': 2, 'kategoriya': self.kat.id,
                                                                  'ijara_narxi': 1, 'jami_tannarx': 3_000_000,
                                                                  'yetkazib_beruvchi': yb2.id, 'tolandi': 9_000_000}, format='json')
        self.assertEqual(r.json()['tolandi'], 3_000_000)
        self.assertEqual(holati(self.salon)[yb2.id]['qarz'], 0)



class XaridTests(KatalogBase):
    """(316) Egasi, 2026-12-11: liboslar bitta narxga olinadi — summa ijara narxiga qarab bo'linadi; «xarid o'zini oqladimi»."""

    def setUp(self):
        super().setUp()
        liboslarni_ommaviy_qoshish(salon=self.salon, xodim=self.rahbar, kategoriya=self.kat, prefiks='X', dan=1, gacha=3,
                                   ijara_narxi=1_000_000, tannarx=1)
        Libos.objects.filter(artikul='X1').update(ijara_narxi=2_000_000)
        self.ids = list(Libos.objects.order_by('artikul').values_list('id', flat=True))

    def test_narxga_bolish(self):
        from .services import narxga_bolish
        self.assertEqual(narxga_bolish(30_000_000, [3_000_000, 1_500_000, 1_500_000]), [15_000_000, 7_500_000, 7_500_000])
        r = narxga_bolish(1_000_001, [3, 3, 1])
        self.assertEqual(sum(r), 1_000_001)
        self.assertEqual(narxga_bolish(10, [0, 5]), [5, 5])                      # narxsiz bor — teng

    def test_tannarx_tuzatilsa_xarid_summasi_ham(self):
        """(338) Xarid summasi = liboslar tannarxi yig'indisi (qarz va oylik xarid ham shundan); qayta bo'lish tuzatishni bekor qilmaydi."""
        from .xaridlar import ulushni_qayta_bolish, xarid_qilish, xaridlar_holati
        tp = xarid_qilish(salon=self.salon, rahbar=self.rahbar, idlar=self.ids, nomi='A', jami_summa=900_000, bolish='teng')
        r = self.api(self.rahbar).patch(f'/api/liboslar/{self.ids[0]}/', {'tannarx': 500_000}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        x = xaridlar_holati(self.salon)[0]
        self.assertEqual((x['xarid'], x['jami_summa']), (1_100_000, 1_100_000))
        ulushni_qayta_bolish(salon=self.salon, rahbar=self.rahbar, toplam=tp)
        self.assertEqual(sum(Libos.objects.filter(toplam=tp).values_list('tannarx', flat=True)), 1_100_000)

    def test_belgilanganlardan_xarid_va_hisobot(self):
        from .models import YetkazibBeruvchi
        from .yetkazib import holati
        yb = YetkazibBeruvchi.objects.create(salon=self.salon, nomi='Nodira salon')
        r = self.api(self.rahbar).post('/api/xaridlar/', {'idlar': self.ids, 'nomi': 'Nodira salonining liboslari',
                                                          'jami_summa': 8_000_000, 'yetkazib_beruvchi': yb.id,
                                                          'tolandi': 5_000_000}, format='json')
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(list(Libos.objects.order_by('artikul').values_list('tannarx', flat=True)),
                         [4_000_000, 2_000_000, 2_000_000])                       # 2:1:1
        self.assertEqual(holati(self.salon)[yb.id]['qarz'], 3_000_000)
        # yopiq: shu liboslar boshqa xaridga olinmaydi
        r2 = self.api(self.rahbar).post('/api/xaridlar/', {'idlar': self.ids[:1], 'nomi': 'Boshqa', 'jami_summa': 1},
                                        format='json')
        self.assertEqual(r2.status_code, 409)
        self.assertIn('eski xarid', r2.json()['detail'])
        # sotilgan libos puli qaytgan pulga qo'shiladi
        self.api(self.rahbar).patch(f'/api/liboslar/{self.ids[2]}/', {'holat': 'sotildi', 'sotilgan_narx': 2_500_000},
                                    format='json')
        x = self.api(self.rahbar).get('/api/xaridlar/').json()
        self.assertEqual(len(x), 1)
        self.assertEqual((x[0]['xarid'], x[0]['sotuv'], x[0]['qaytdi'], x[0]['foiz']), (8_000_000, 2_500_000, 2_500_000, 31.2))
        d = self.api(self.rahbar).get(f"/api/xaridlar/{x[0]['id']}/").json()
        self.assertEqual(len(d['liboslar']), 3)
        self.assertEqual(self.api(self.malika).get('/api/xaridlar/').status_code, 403)

    def test_qayta_bolish_va_nom(self):
        from .xaridlar import xarid_qilish
        tp = xarid_qilish(salon=self.salon, rahbar=self.rahbar, idlar=self.ids, nomi='A', jami_summa=900, bolish='teng')
        self.assertEqual(set(Libos.objects.values_list('tannarx', flat=True)), {300})
        self.assertEqual(self.api(self.rahbar).post(f'/api/xaridlar/{tp.id}/', {}, format='json').json()['soni'], 3)
        self.assertEqual(list(Libos.objects.order_by('artikul').values_list('tannarx', flat=True)), [450, 225, 225])
        self.api(self.rahbar).patch(f'/api/xaridlar/{tp.id}/', {'nomi': 'Yangi nom', 'izoh': 'izoh'}, format='json')
        tp.refresh_from_db()
        self.assertEqual((tp.nomi, tp.izoh), ('Yangi nom', 'izoh'))

    def test_ommaviy_qoshishda_xarid_nomi(self):
        r = self.api(self.rahbar).post('/api/liboslar/ommaviy/', {
            'prefiks': 'Y', 'dan': 1, 'gacha': 2, 'kategoriya': self.kat.id, 'ijara_narxi': 1_000_000, 'jami_tannarx': 3_000_000,
            'toplam_nomi': 'Bahor xaridi', 'izoh': 'Toshkentdan', 'qatorlar': {'Y1': {'ijara_narxi': 2_000_000}}}, format='json')
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(list(Libos.objects.filter(artikul__startswith='Y').order_by('artikul').values_list('tannarx', flat=True)),
                         [2_000_000, 1_000_000])
        from apps.finance.statistika import xaridlar
        h = xaridlar(self.salon)
        self.assertIn('Bahor xaridi', [q[0] for q in h['qatorlar']])

    def test_boshqa_yetkazib_beruvchining_libosi_xaridga_kirmaydi(self):
        """Hisob xatosi: xarid boshqa yetkazib beruvchidan olingan libos tannarxini almashtirsa, o'sha qarz jimgina
        o'zgarardi; jami tannarx bilan qo'shilgan to'plamdan olinsa — eski to'plam summasi libossiz qolardi."""
        from .models import YetkazibBeruvchi
        from .yetkazib import holati
        x = YetkazibBeruvchi.objects.create(salon=self.salon, nomi='X')
        Libos.objects.filter(id=self.ids[0]).update(yetkazib_beruvchi=x, tannarx=1_500_000)
        oldin = holati(self.salon)[x.id]['qarz']
        r = self.api(self.rahbar).post('/api/xaridlar/', {'idlar': self.ids, 'nomi': 'Q', 'jami_summa': 3_000_000},
                                       format='json')
        self.assertEqual(r.status_code, 409)
        self.assertIn('boshqa yetkazib beruvchidan', r.json()['detail'])
        self.assertEqual(holati(self.salon)[x.id]['qarz'], oldin)
        # o'sha yetkazib beruvchi bilan — mumkin
        r = self.api(self.rahbar).post('/api/xaridlar/', {'idlar': self.ids, 'nomi': 'Q', 'jami_summa': 3_000_000,
                                                          'yetkazib_beruvchi': x.id}, format='json')
        self.assertEqual(r.status_code, 201, r.content)
        # jami tannarx bilan qo'shilgan (nomsiz) to'plam liboslari ham boshqa xaridga olinmaydi
        self.api(self.rahbar).post('/api/liboslar/ommaviy/', {'prefiks': 'Z', 'dan': 1, 'gacha': 2, 'kategoriya': self.kat.id,
                                                             'ijara_narxi': 1_000_000, 'jami_tannarx': 2_000_000}, format='json')
        z = list(Libos.objects.filter(artikul__startswith='Z').values_list('id', flat=True))
        r = self.api(self.rahbar).post('/api/xaridlar/', {'idlar': z, 'nomi': 'Z', 'jami_summa': 5}, format='json')
        self.assertEqual(r.status_code, 409)

    def test_xarid_pul_hisobida_xarid_sanasida(self):
        """P&L «liboslarga ketgan pul»: yetkazib beruvchisiz xarid — libos qo'shilgan kuni emas, xarid sanasida."""
        from datetime import timedelta

        from django.utils import timezone

        from apps.finance.reports import libos_xaridi
        from .xaridlar import xarid_qilish
        bugun = timezone.localdate()
        self.salon.yaratilgan = timezone.now() - timedelta(days=400)
        self.salon.save(update_fields=['yaratilgan'])
        Libos.objects.update(yaratilgan=timezone.now() - timedelta(days=200), tannarx=None)  # avval qo'shilgan
        xarid_qilish(salon=self.salon, rahbar=self.rahbar, idlar=self.ids, nomi='Eski liboslar', jami_summa=9_000_000)
        self.assertEqual(libos_xaridi(self.salon, bugun.replace(day=1), bugun)['libos_xaridi'], 9_000_000)
        eski = bugun - timedelta(days=200)
        self.assertEqual(libos_xaridi(self.salon, eski - timedelta(days=5), eski + timedelta(days=5))['libos_xaridi'], 0)

    def test_xarid_yopilgan_oyga_yozilmaydi(self):
        """(332) Xarid sanasi yopilgan oyga qo'yilsa (yoki undan olinsa), o'sha oyning «liboslarga ketgan pul»i o'zgarardi."""
        from datetime import timedelta

        from django.utils import timezone

        from apps.finance.models import YopilganOy
        from .services import KatalogXatosi
        from .xaridlar import xarid_qilish, xaridni_ozgartirish
        bugun = timezone.localdate()
        eski = bugun.replace(day=1) - timedelta(days=3)
        kw = dict(salon=self.salon, rahbar=self.rahbar, nomi='X', jami_summa=9_000_000)
        with self.assertRaisesMessage(KatalogXatosi, 'kelajakda'):
            xarid_qilish(**kw, idlar=self.ids, sana=bugun + timedelta(days=1))
        oy = YopilganOy.objects.create(salon=self.salon, yil=eski.year, oy=eski.month, yopgan=self.rahbar)
        with self.assertRaisesMessage(KatalogXatosi, 'yopilgan'):
            xarid_qilish(**kw, idlar=self.ids, sana=eski)
        tp = xarid_qilish(**kw, idlar=self.ids)
        with self.assertRaisesMessage(KatalogXatosi, 'yopilgan'):
            xaridni_ozgartirish(salon=self.salon, rahbar=self.rahbar, toplam=tp, sana=eski)
        oy.delete()
        tp.refresh_from_db()
        xaridni_ozgartirish(salon=self.salon, rahbar=self.rahbar, toplam=tp, sana=eski)
        YopilganOy.objects.create(salon=self.salon, yil=eski.year, oy=eski.month, yopgan=self.rahbar)
        with self.assertRaisesMessage(KatalogXatosi, 'yopilgan'):
            xaridni_ozgartirish(salon=self.salon, rahbar=self.rahbar, toplam=tp, sana=bugun)
        xaridni_ozgartirish(salon=self.salon, rahbar=self.rahbar, toplam=tp, nomi='Yangi nom', sana=eski)  # sana o'zgarmadi

    def test_xarid_tafsiloti_butun_vaqt(self):
        """«Xaridlar» hisobot qatori butun vaqt bo'yicha — tafsilot ham (davr berilsa ham)."""
        from datetime import date

        from apps.finance.statistika import tafsilot
        from .xaridlar import xarid_qilish
        tp = xarid_qilish(salon=self.salon, rahbar=self.rahbar, idlar=self.ids, nomi='A', jami_summa=900)
        t = tafsilot(self.salon, 'xarid', str(tp.id), date(2001, 1, 1), date(2001, 1, 31))
        self.assertEqual(t['qatorlar'], [])  # zakaz yo'q — lekin xato bermaydi va davr cheklamaydi
