// Ikki qurilma (329): sozlama sahifasi ertalabdan beri ochiq turibdi, shu orada boshqa qurilmada boshqa sozlama o'zgartirildi.
// Eski sahifadan saqlash faqat o'zi o'zgartirgan maydonni yozadi; xodim amalidan keyin saqlanmagan o'zgarish yo'qolmaydi.
import { expect, test } from '@playwright/test'
import { kirish, QURILMA_HOLATI, sozlamaga, xatolarniKuzat } from './yordam.js'

const maydon = (page, nom) => page.getByLabel(nom, { exact: true })
const oshir = async (page, nom) => {
  const yangi = String(Number(await maydon(page, nom).inputValue()) + 1)
  await maydon(page, nom).fill(yangi)
  return yangi
}
const saqla = async (page) => {
  await page.locator('.sozlama-saqlash').getByRole('button', { name: 'Saqlash', exact: true }).click()
  await expect(page.locator('.sozlama-saqlash')).toHaveCount(0)
}

test('eski ochiq sozlama sahifasi boshqa qurilmadagi o\'zgarishni bosib ketmaydi', async ({ page, browser }) => {
  const xatolar = xatolarniKuzat(page)
  const boshqa = await (await browser.newContext({ storageState: QURILMA_HOLATI })).newPage()
  for (const p of [page, boshqa]) {
    await kirish(p, 'Rahbar', '1111')
    await sozlamaga(p, 'Zakaz qoidalari', 'Bron va garov')
  }
  const soat = await oshir(boshqa, 'Avanssiz bron, soat')
  await saqla(boshqa)

  // eski sahifa: boshqa maydon o'zgartirilgan, lekin hali saqlanmagan — xodim tahriri uni o'chirib yubormaydi
  const daqiqa = await oshir(page, 'Libosni qulflash, daqiqa')
  await sozlamaga(page, 'Salon va xodimlar', 'Xodimlar')
  const xodim = page.locator('.soz-xodim').first()
  await xodim.getByRole('button', { name: 'Xodim menyusi' }).click()
  const eski = await xodim.getByLabel('Telefon').inputValue()
  for (const tel of ['+998 90 000 00 01', eski]) {
    await xodim.getByLabel('Telefon').fill(tel)
    await xodim.getByRole('button', { name: 'Ism / telefonni saqlash' }).click()
    const qator = xodim.locator('.soz-matn small')
    await (tel ? expect(qator).toContainText(tel) : expect(qator).not.toContainText('+998'))
  }
  await sozlamaga(page, 'Zakaz qoidalari', 'Bron va garov')
  await expect(maydon(page, 'Libosni qulflash, daqiqa')).toHaveValue(daqiqa)
  await saqla(page)

  await boshqa.reload()
  await sozlamaga(boshqa, 'Zakaz qoidalari', 'Bron va garov')
  await expect(maydon(boshqa, 'Avanssiz bron, soat')).toHaveValue(soat)
  await expect(maydon(boshqa, 'Libosni qulflash, daqiqa')).toHaveValue(daqiqa)
  await boshqa.context().close()
  expect(xatolar).toEqual([])
})
