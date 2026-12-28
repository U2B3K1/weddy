"""(737) Soatlik cron (`eslatmalarni_yuborish`): bitta qadamdagi xato qolgan qadamlarni to'xtatmaydi."""
from io import StringIO
from unittest import mock

from django.core.management import call_command
from django.test import TestCase

BUYRUQ = 'apps.notify.management.commands.eslatmalarni_yuborish'


class CronQadamlariTests(TestCase):
    def test_bir_qadam_yiqilsa_qolganlari_ishlaydi(self):
        """Avval qadamlar ketma-ket va himoyasiz chaqirilardi: obuna eslatmasi (yoki oy yopish) xato bersa, shu soatda
        kun/oy yopilmas, sotuvchilarga eslatma va navbatdagi xabarlar yuborilmasdi — xato takrorlansa, har soatda."""
        with mock.patch('apps.notify.bot_menyu.obuna_ogohlantirishi', side_effect=RuntimeError('obuna')), \
                mock.patch('apps.finance.avtomatik.oylarni_yop', side_effect=RuntimeError('oy')) as oy, \
                mock.patch('apps.cash.avtomatik.smenalarni_yop', return_value=0) as smena, \
                mock.patch(f'{BUYRUQ}.eslatmalarni_yoz', return_value=0) as eslatma, \
                mock.patch(f'{BUYRUQ}.kutayotganlarni_yubor', return_value=0) as navbat, \
                self.assertLogs(BUYRUQ, level='ERROR') as log:
            out = StringIO()
            call_command('eslatmalarni_yuborish', stdout=out)
        smena.assert_called_once()
        oy.assert_called_once()
        eslatma.assert_called_once()
        navbat.assert_called_once()
        self.assertIn('Yozilgan eslatmalar', out.getvalue())
        self.assertEqual(sum('obuna_ogohlantirishi' in s or 'oylarni_yop' in s for s in log.output), 2, log.output)

    def test_bot_daqiqalik_ishlari_ham_alohida(self):
        """Egizagi — bot jarayoni: topshiriq/o'tkazma eslatmasi xato bersa ham kun yopiladi va primerka eslatmasi ketadi."""
        from .management.commands.telegram_bot import daqiqalik_ishlar
        with mock.patch('apps.cash.nazorat.tezkor_eslatmalar', side_effect=RuntimeError('tezkor')), \
                mock.patch('apps.cash.avtomatik.smenalarni_yop', return_value=0) as smena, \
                mock.patch(f'{BUYRUQ}.primerka_eslatmalari', return_value=0) as primerka, \
                self.assertLogs(BUYRUQ, level='ERROR'):
            daqiqalik_ishlar()
        smena.assert_called_once()
        primerka.assert_called_once()
