"""Agent asboblari qobig'i (apps/notify/agent_asboblar.py) — salonlar orasidagi devor (docs/BOT_AGENT_TZ.md 8-bo'lim).

`DevorTests.test_har_asbob_boshqa_salonni_korsatmaydi` ro'yxatdagi HAR asbob ustidan aylanadi: yangi asbob qo'shilgan
kuniyoq qamraladi. Asbob qo'shganda `NAMUNA` ga uning sinov parametrlarini yozing — aks holda test yiqiladi.
"""
import decimal
import json
from datetime import date, timedelta
from unittest import mock

from django.utils import timezone

from apps.bookings.tests import libos_yarat, salon_yarat
from apps.orders.models import Mijoz, Zakaz
from apps.orders.services import zakaz_yaratish
from apps.tenants.models import Filial, Salon, Xodim, platforma_sozlama

from . import agent, agent_asboblar as aa
from .models import AgentAsbobJurnali, AgentTaklif, Murojaat
from .test_bot_menyu import EGA_CHAT, RAHBAR_CHAT, SOTUVCHI_CHAT, Base

R, S, K = Xodim.Rol.RAHBAR, Xodim.Rol.SOTUVCHI, Xodim.Rol.KASSIR
BEGONA_CHAT = 777
# Boshqa salon ma'lumotidagi belgilar: hech bir asbob natijasida uchramasligi kerak
BEGONA_BELGILAR = ('BEGONA', 'ZZ9', '+998777000111', '0111')
# Ro'yxatdagi har asbob uchun sinov parametrlari (3-bosqichda to'ldiriladi): nom → parametrlar ro'yxati
NAMUNA = {}


def yoq():
    PlatformaSozlamaYoq = platforma_sozlama().__class__
    PlatformaSozlamaYoq.objects.filter(id=1).update(agent_asboblar=True)


class Asos(Base):
    def setUp(self):
        super().setUp()
        s = platforma_sozlama()
        s.telegram_chat_id = EGA_CHAT
        s.save()
        # boshqa salon: o'z xodimi, mijozi, libosi va zakazi — hammasida «begona» belgi
        self.salon2, self.begona, kat2 = salon_yarat('begona')
        Xodim.objects.filter(id=self.begona.id).update(telegram_id=BEGONA_CHAT, ism='BEGONA xodim')
        self.begona.refresh_from_db()
        self.libos2 = libos_yarat(self.salon2, kat2, 'ZZ9', ijara_narxi=1_000_000)
        with self.captureOnCommitCallbacks(execute=False):
            self.zakaz2 = zakaz_yaratish(salon=self.salon2, xodim=self.begona, telefon='+998777000111', fio='BEGONA mijoz',
                                         olib_ketish=self.dan, qaytarish=self.dan + timedelta(days=1),
                                         libos_idlari=[self.libos2.id])

    def asboblar(self, **yangi):
        """Sinov uchun vaqtinchalik asboblar: {nom: (rollar, funksiya, parametrlar)}."""
        p = mock.patch.dict(aa.ASBOBLAR, {n: aa.Asbob(n, 'sinov', r, f, par) for n, (r, f, par) in yangi.items()}, clear=True)
        p.start()
        self.addCleanup(p.stop)


def zakaz_holati(doira, raqam):
    """Namunaviy to'g'ri asbob: faqat `doira.qs` orqali o'qiydi."""
    z = doira.filial_boyicha(doira.qs(Zakaz)).filter(raqam=raqam).select_related('mijoz').first()
    return {'topildi': bool(z), 'mijoz': z.mijoz.fio if z else '', 'telefon': aa.telefon_oxiri(z.mijoz.telefon) if z else ''}


class KimTests(Asos):
    """`chat_xodimi`: asbob faqat Telegrami aynan shu chatga ulangan, yagona, faol xodimga beriladi."""
    def test_ulangan_yagona_xodim(self):
        self.assertEqual(aa.chat_xodimi(SOTUVCHI_CHAT), self.malika)
        self.assertEqual(aa.chat_xodimi(RAHBAR_CHAT), self.rahbar)
        self.assertEqual(aa.chat_xodimi(BEGONA_CHAT).salon_id, self.salon2.id)

    def test_asbob_berilmaydiganlar(self):
        for chat in (555, None, 0, EGA_CHAT):  # ulanmagan, bo'sh, platforma egasi
            self.assertIsNone(aa.chat_xodimi(chat), chat)
        # platforma egasi o'zi biror salonda xodim bo'lsa ham — uning chatiga asbob yo'q
        Xodim.objects.create(salon=self.salon, ism='Ega', rol=R, telegram_id=EGA_CHAT)
        self.assertIsNone(aa.chat_xodimi(EGA_CHAT))
        # bir akkaunt ikki salonda: salonni AI tanlamaydi — asbob yo'q (tanlash tugmasi 3-bosqichda)
        Xodim.objects.create(salon=self.salon2, ism='Ikkinchi', rol=S, telegram_id=SOTUVCHI_CHAT)
        self.assertIsNone(aa.chat_xodimi(SOTUVCHI_CHAT))

    def test_nofaol_bloklangan_va_oquv_salon(self):
        Xodim.objects.filter(id=self.malika.id).update(faol=False)
        self.assertIsNone(aa.chat_xodimi(SOTUVCHI_CHAT))
        Salon.objects.filter(id=self.salon.id).update(holat=Salon.Holat.BLOKLANGAN)
        self.assertIsNone(aa.chat_xodimi(RAHBAR_CHAT))
        Salon.objects.filter(id=self.salon2.id).update(oquv=True)
        self.assertIsNone(aa.chat_xodimi(BEGONA_CHAT))

    def test_murojaatdagi_salon_asbob_bermaydi(self):
        # ilova havolasidan kelgan odam: Murojaat.xodim/salon to'ldirilgan, lekin Telegrami hech kimga ulanmagan —
        # havolani boshqaga uzatish mumkin, shuning uchun asbob berilmaydi
        Murojaat.objects.create(chat_id=4242, foydalanuvchi_xabar_id=1, ega_chat_id=EGA_CHAT, ega_xabar_id=1,
                                xodim=self.rahbar, salon=self.salon)
        self.assertIsNone(aa.chat_xodimi(4242))
        yoq()
        self.asboblar(zakaz=((R, S, K), zakaz_holati, {'raqam': ('son', 1, 9_999_999)}))
        self.assertIsNone(aa.sessiya(4242))


class DevorTests(Asos):
    def setUp(self):
        super().setUp()
        self.z = self.zakaz()  # o'z salonimizdagi zakaz (Dilnoza)

    def test_boshlangich_holat_olik(self):
        # 2-bosqich: kalit sukut bo'yicha o'chiq; kalit o'chiq yoki asbob yo'q bo'lsa — sessiya ham yo'q
        self.assertFalse(platforma_sozlama().agent_asboblar)
        self.assertIsNone(aa.sessiya(SOTUVCHI_CHAT))
        self.asboblar(zakaz=((R, S, K), zakaz_holati, {'raqam': ('son', 1, 9_999_999)}))
        self.assertIsNone(aa.sessiya(SOTUVCHI_CHAT))
        with self.assertRaises(aa.AsbobRad) as e:
            aa.bajar(self.malika, 'zakaz', {'raqam': self.z.raqam})
        self.assertEqual(e.exception.sabab, 'ochirilgan')
        j = AgentAsbobJurnali.objects.get()
        self.assertEqual((j.salon_id, j.xodim_id, j.asbob, j.holat, j.sabab), (self.salon.id, self.malika.id, 'zakaz', 'rad', 'ochirilgan'))
        yoq()
        self.assertIsNotNone(aa.sessiya(SOTUVCHI_CHAT))
        with mock.patch.dict(aa.ASBOBLAR, {}, clear=True):
            self.assertIsNone(aa.sessiya(SOTUVCHI_CHAT))

    def test_faqat_oz_saloni(self):
        yoq()
        self.asboblar(zakaz=((R, S, K), zakaz_holati, {'raqam': ('son', 1, 9_999_999)}))
        n = aa.bajar(self.malika, 'zakaz', {'raqam': self.z.raqam})
        self.assertEqual((n['topildi'], n['mijoz'], n['telefon']), (True, 'Dilnoza', '…4567'))  # telefon — oxirgi 4 raqam
        self.assertNotIn('+998901234567', json.dumps(n))
        # ikkala salonda ham 1-raqamli zakaz bor: har kim faqat o'zinikini oladi
        self.assertEqual(self.z.raqam, self.zakaz2.raqam)
        self.assertEqual(aa.bajar(self.begona, 'zakaz', {'raqam': self.zakaz2.raqam})['mijoz'], 'BEGONA mijoz')
        # salonni parametr bilan ko'rsatib bo'lmaydi
        for p in ({'raqam': 1, 'salon': self.salon2.id}, {'raqam': 1, 'salon_id': self.salon2.id}, {'salon': 'begona'}):
            with self.assertRaises(aa.AsbobRad) as e:
                aa.bajar(self.malika, 'zakaz', p)
            self.assertEqual(e.exception.sabab, 'parametr', p)
        with self.assertRaises(ValueError):  # asbobni salon parametri bilan e'lon qilib ham bo'lmaydi
            aa.Asbob('x', '', (R,), zakaz_holati, {'salon': ('son', 1, 9)})
        # jurnal: parametr va natija yozilmaydi
        self.assertEqual(set(f.name for f in AgentAsbobJurnali._meta.fields),
                         {'id', 'salon', 'xodim', 'asbob', 'holat', 'sabab', 'qatorlar', 'vaqt'})
        self.assertEqual(AgentAsbobJurnali.objects.filter(holat='ok', salon=self.salon).count(), 1)

    def test_har_asbob_boshqa_salonni_korsatmaydi(self):
        """Ro'yxatdagi har asbob: boshqa salonning belgisi natijada uchramaydi. Yangi asbob — `NAMUNA` ga qo'shiladi."""
        yoq()
        self.assertEqual(set(aa.ASBOBLAR) - set(NAMUNA), set(), "Yangi asbob uchun NAMUNA ga sinov parametrlarini qo'shing")

        def sizdimi(natija):
            matn = json.dumps(natija, ensure_ascii=False)
            return [b for b in BEGONA_BELGILAR if b in matn]
        kassir = Xodim.objects.create(salon=self.salon, ism='Kassir', rol=K, telegram_id=4444)
        for nom, parametrlar in NAMUNA.items():
            self.assertTrue(parametrlar, nom)
            for x in (self.rahbar, self.malika, kassir):
                if x.rol not in aa.ASBOBLAR[nom].rollar:
                    continue
                bajarildi = 0
                for p in parametrlar:
                    try:
                        self.assertEqual(sizdimi(aa.bajar(x, nom, p)), [], (nom, x.rol, p))
                        bajarildi += 1
                    except aa.AsbobRad:
                        pass
                # har asbob har ruxsat etilgan rolda kamida bir marta HAQIQATAN bajarilishi shart: doim rad etiladigan
                # asbob (masalan, «faqat o'qish» rejimida yozadigan funksiyani chaqirgani uchun) testdan jim o'tib ketmasin
                self.assertTrue(bajarildi, f'{nom}: {x.rol} uchun birorta namuna bajarilmadi')
        # tekshiruvning o'zi ishlashi: salon shartini «unutgan» asbob ushlanadi
        self.asboblar(teshik=((R, S), lambda doira: [m.fio for m in Mijoz.objects.all()], {}))
        self.assertEqual(sizdimi(aa.bajar(self.malika, 'teshik')), ['BEGONA'])

    def test_rol_va_filial(self):
        yoq()
        self.asboblar(kassa=((R,), lambda doira: {'naqd': 1}, {}),
                      zakaz=((R, S, K), zakaz_holati, {'raqam': ('son', 1, 9_999_999)}))
        self.assertEqual(aa.bajar(self.rahbar, 'kassa'), {'naqd': 1})
        with self.assertRaises(aa.AsbobRad) as e:
            aa.bajar(self.malika, 'kassa')
        self.assertEqual(e.exception.sabab, 'rol')
        self.assertEqual([a.nom for a in aa.royxat(self.malika)], ['zakaz'])
        self.assertEqual(sorted(a.nom for a in aa.royxat(self.rahbar)), ['kassa', 'zakaz'])
        # filialga biriktirilgan sotuvchi boshqa filial zakazini ko'rmaydi; rahbar ko'radi
        f1 = Filial.objects.create(salon=self.salon, nomi='Markaz')
        f2 = Filial.objects.create(salon=self.salon, nomi='Chilonzor')
        Xodim.objects.filter(id=self.malika.id).update(filial=f1)
        self.malika.refresh_from_db()
        Zakaz.objects.filter(id=self.z.id).update(filial=f2)
        self.assertFalse(aa.bajar(self.malika, 'zakaz', {'raqam': self.z.raqam})['topildi'])
        self.assertTrue(aa.bajar(self.rahbar, 'zakaz', {'raqam': self.z.raqam})['topildi'])
        # filiali belgilanmagan (eski) zakaz: bir nechta filialda faqat rahbarga (ilovadagidek, 2026-12-22), bittasida — hammaga
        Zakaz.objects.filter(id=self.z.id).update(filial=None)
        self.assertFalse(aa.bajar(self.malika, 'zakaz', {'raqam': self.z.raqam})['topildi'])
        self.assertTrue(aa.bajar(self.rahbar, 'zakaz', {'raqam': self.z.raqam})['topildi'])
        Filial.objects.filter(id=f2.id).update(faol=False)
        self.assertTrue(aa.bajar(self.malika, 'zakaz', {'raqam': self.z.raqam})['topildi'])
        # filialga biriktirilmagan sotuvchi bir nechta filialli salonda hech qaysi filial zakazini ko'rmaydi
        Filial.objects.filter(id=f2.id).update(faol=True)
        Xodim.objects.filter(id=self.malika.id).update(filial=None)
        Zakaz.objects.filter(id=self.z.id).update(filial=f1)
        self.assertFalse(aa.bajar(self.malika, 'zakaz', {'raqam': self.z.raqam})['topildi'])

    def test_faqat_oqiydi(self):
        yoq()

        def yozadigan(doira):
            doira.qs(Mijoz).update(fio='BUZILDI')
            return {'ok': True}
        self.asboblar(yoz=((R, S), yozadigan, {}))
        try:
            aa.bajar(self.malika, 'yoz')  # Postgres: yozishga urinishning o'zi xato; boshqa bazada — bekor qilinadi
        except aa.AsbobRad as e:
            self.assertEqual(e.sabab, 'xato')
        self.assertFalse(Mijoz.objects.filter(fio='BUZILDI').exists())  # hech narsa saqlanmadi
        # qobiqdan keyin oddiy yozuv ishlayveradi («faqat o'qish» rejimi tashqariga chiqmaydi)
        Mijoz.objects.filter(salon=self.salon).update(fio='Dilnoza K.')
        self.assertTrue(Mijoz.objects.filter(fio='Dilnoza K.').exists())
        self.assertTrue(AgentAsbobJurnali.objects.filter(asbob='yoz').exists())

    def test_parametrlar(self):
        yoq()
        self.asboblar(a=((S,), lambda doira, **p: p, {'q': ('matn', 10), 'n': ('son', 1, 5), 'd': ('sana',)}))
        self.assertEqual(aa.bajar(self.malika, 'a', {'q': ' A12 ', 'n': 3, 'd': '2026-11-29'}),
                         {'q': 'A12', 'n': 3, 'd': '2026-11-29'})
        for p in (None, {}, [], 'x', {'q': 'A', 'n': 3}, {'q': 'x' * 11, 'n': 1, 'd': '2026-11-29'},
                  {'q': 'A', 'n': 6, 'd': '2026-11-29'}, {'q': 'A', 'n': '3', 'd': '2026-11-29'},
                  {'q': 'A', 'n': True, 'd': '2026-11-29'}, {'q': 5, 'n': 1, 'd': '2026-11-29'},
                  {'q': 'A', 'n': 1, 'd': '29.11.2026'}, {'q': 'A', 'n': 1, 'd': '2026-11-29', 'ortiqcha': 1}):
            with self.assertRaises(aa.AsbobRad, msg=p) as e:
                aa.bajar(self.malika, 'a', p)
            self.assertEqual(e.exception.sabab, 'parametr', p)
        with self.assertRaises(aa.AsbobRad) as e:
            aa.bajar(self.malika, 'Dilnoza +998901234567')  # model «asbob nomi» o'rniga nima yozsa ham
        self.assertEqual(e.exception.sabab, 'nomalum asbob')
        self.assertEqual(AgentAsbobJurnali.objects.filter(sabab='nomalum asbob').get().asbob, '?')  # jurnalga matni tushmaydi

    def test_natija_tozalanadi(self):
        yoq()
        self.asboblar(
            katta=((S,), lambda doira: {'qatorlar': [{'n': i} for i in range(25)], 'izoh': 'x ' * 400,
                                        'summa': decimal.Decimal('1500000'), 'sana': date(2026, 11, 29)}, {}),
            sir=((S,), lambda doira: {'ism': 'A', 'telegram_id': 5}, {}),
            sir2=((S,), lambda doira: [{'ichki': {'garov_hujjat_raqami': 'AB123'}}], {}),
            obyekt=((S,), lambda doira: {'xodim': doira.xodim()}, {}))
        n = aa.bajar(self.malika, 'katta')
        self.assertEqual((len(n['qatorlar']), len(n['izoh']), n['summa'], n['sana']), (aa.QATOR_MAKS, aa.MATN_MAKS, 1_500_000, '2026-11-29'))
        self.assertEqual(AgentAsbobJurnali.objects.get(asbob='katta').qatorlar, aa.QATOR_MAKS)
        for nom, sabab in (('sir', 'taqiqli maydon'), ('sir2', 'taqiqli maydon'), ('obyekt', 'natija')):
            with self.assertRaises(aa.AsbobRad) as e:
                aa.bajar(self.malika, nom)
            self.assertEqual(e.exception.sabab, sabab, nom)
        self.assertEqual(aa.telefon_oxiri('+998 90 123-45-67'), '…4567')
        self.assertEqual(aa.telefon_oxiri(''), '')

    def test_sessiya_chegarasi_va_xodim_holati(self):
        yoq()
        self.asboblar(a=((S,), lambda doira: {'ok': 1}, {}))
        s = aa.sessiya(SOTUVCHI_CHAT)
        for _ in range(aa.CHAQIRUV_MAKS):
            s.bajar('a')
        self.assertEqual(s.chaqirilgan, ['a'] * aa.CHAQIRUV_MAKS)
        with self.assertRaises(aa.AsbobRad) as e:
            s.bajar('a')
        self.assertEqual(e.exception.sabab, 'chegara')
        # sessiya ochilgandan keyin xodim nofaol qilindi yoki salon bloklandi — keyingi chaqiruv bajarilmaydi
        s2 = aa.sessiya(SOTUVCHI_CHAT)
        Xodim.objects.filter(id=self.malika.id).update(faol=False)
        with self.assertRaises(aa.AsbobRad) as e:
            s2.bajar('a')
        self.assertEqual(e.exception.sabab, 'xodim')
        Xodim.objects.filter(id=self.malika.id).update(faol=True)
        Salon.objects.filter(id=self.salon.id).update(holat=Salon.Holat.BLOKLANGAN)
        with self.assertRaises(aa.AsbobRad):
            aa.bajar(self.malika, 'a')

    def test_asbob_xatosi_va_doira(self):
        yoq()
        self.asboblar(xato=((S,), lambda doira: 1 / 0, {}),
                      salonsiz=((S,), lambda doira: doira.qs(Salon).count(), {}))
        for nom in ('xato', 'salonsiz'):
            with self.assertLogs('apps.notify.agent_asboblar', level='WARNING') as jurnal, self.assertRaises(aa.AsbobRad) as e:
                aa.bajar(self.malika, nom)
            self.assertEqual(e.exception.sabab, 'xato')
            self.assertNotIn('Dilnoza', ' '.join(jurnal.output))
        self.assertEqual(AgentAsbobJurnali.objects.filter(holat='xato').count(), 2)
        d = aa.Doira(self.malika)
        self.assertEqual((d.salon_id, d.rahbar, d.filial_id), (self.salon.id, False, None))
        self.assertTrue(aa.Doira(self.rahbar).rahbar)
        self.assertEqual(set(d.qs(Zakaz).values_list('salon_id', flat=True)), {self.salon.id})

    def test_jurnal_30_kundan_keyin_ochadi(self):
        AgentAsbobJurnali.objects.create(salon=self.salon, xodim=self.malika, asbob='a')
        eski = AgentAsbobJurnali.objects.create(salon=self.salon, xodim=self.malika, asbob='b')
        AgentAsbobJurnali.objects.filter(id=eski.id).update(vaqt=timezone.now() - timedelta(days=agent.SAQLASH_KUN + 1))
        agent.tozala()
        self.assertEqual(list(AgentAsbobJurnali.objects.values_list('asbob', flat=True)), ['a'])


class XotiraTests(Asos):
    def test_oldingi_suhbat_faqat_shu_salon_boyicha(self):
        # bir Telegram avval boshqa salon nomidan yozgan (qayta ulangan yoki ikki salonda): o'sha suhbat hozirgisiga qo'shilmaydi
        def taklif(salon, savol, javob):
            m = Murojaat.objects.create(chat_id=SOTUVCHI_CHAT, foydalanuvchi_xabar_id=1, ega_chat_id=EGA_CHAT, ega_xabar_id=1,
                                        xodim=None, salon=salon)
            return AgentTaklif.objects.create(murojaat=m, savol=savol, javob=javob, holat=AgentTaklif.Holat.YUBORILDI)
        taklif(self.salon2, 'begona salon savoli', 'BEGONA salon javobi')
        taklif(self.salon, 'oz salon savoli', 'oz salon javobi')
        taklif(None, 'salonsiz savol', 'salonsiz javob')
        hozirgi = taklif(self.salon, 'yangi savol', '')
        kontekst = agent.suhbat_konteksti(hozirgi)
        self.assertIn('oz salon javobi', kontekst)
        self.assertNotIn('BEGONA', kontekst)
        self.assertNotIn('begona salon savoli', kontekst)
        self.assertNotIn('salonsiz', kontekst)
