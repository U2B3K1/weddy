// Saqlashdan oldingi izoh (334): rahbar qaysi hisob o'zgarishini ko'rib qaror qiladi. Sinov saloni yangi — hamma libosi
// «boshlang'ich zaxira»; ochiq va yopilgan oy holatlari server javobini almashtirib tekshiriladi (qoidasi — backend testida).
import { expect, test } from '@playwright/test'
import { asosiyMenyuga, bolimga, kirish, xatolarniKuzat } from './yordam.js'

const rasm = (page, nom) => page.screenshot({ path: `test-results/tasir/${nom}.png`, animations: 'disabled' })

test("tannarx, narx, holat va tuzatish: qaysi hisob o'zgarishi aytiladi", async ({ page }) => {
  const xatolar = xatolarniKuzat(page)
  let oy = null
  await page.route('**/api/liboslar/xarid-oylari/', async (r) => {
    if (!oy) return r.continue()
    const ids = JSON.parse(r.request().postData()).idlar
    return r.fulfill({ json: Object.fromEntries(ids.map((i) => [i, oy])), headers: { 'access-control-allow-origin': '*' } })
  })
  await kirish(page, 'Rahbar', '1111')
  await bolimga(page, 'Liboslar')
  await page.getByRole('tab', { name: "Ro'yxat" }).click()
  const karta = page.locator('.libos-karta', { hasText: 'E2E-1' })
  const och = async () => { await karta.click(); await expect(page.locator('.libos-tafsilot').getByRole('textbox', { name: /^Tannarx/ })).toBeVisible() }
  const izoh = page.locator('.libos-tafsilot .tasir')
  await och()
  const tannarx = page.locator('.libos-tafsilot').getByRole('textbox', { name: /^Tannarx/ })
  await expect(izoh).toHaveCount(0)  // hech narsa o'zgarmagan — izoh yo'q
  const eski = await tannarx.inputValue()

  await tannarx.fill('7777000')
  await expect(izoh).toContainText('Sof foyda va kassadagi pul')
  await expect(izoh).toContainText('salon ochilgan paytdagi zaxiraga')
  await tannarx.fill(eski)
  await expect(izoh).toHaveCount(0)

  for (const [holat, matn] of [
    [{ oy: '2026-09', yopilgan: false, xaridda: false }, /Sentabr 2026: «Shu oy libos va aksessuar xaridi» .*ga ko'payadi/],
    [{ oy: '2026-09', yopilgan: true, farq_oyi: '2026-10', xaridda: false }, /Oktabr 2026: «Shu oy libos va aksessuar xaridi» .*ga ko'payadi[\s\S]*Sentabr 2026 hisoboti — yopilgan/]]) {
    oy = holat
    await page.waitForTimeout(800)  // api/takror.js: 0,7 s ichidagi bir xil so'rovga oldingi javob qaytadi
    await page.locator('.libos-tafsilot').getByRole('button', { name: 'Yopish', exact: true }).first().click()
    await och()
    await tannarx.fill('7777000')
    await expect(izoh).toContainText(matn)
  }
  await izoh.scrollIntoViewIfNeeded()
  await rasm(page, '1-tannarx-yopilgan-oy')
  await page.setViewportSize({ width: 390, height: 844 })
  await izoh.scrollIntoViewIfNeeded()
  await page.waitForTimeout(1500)
  await rasm(page, '2-telefon')
  await page.setViewportSize({ width: 1280, height: 860 })

  await page.locator('.libos-tafsilot').getByLabel('Holati').selectOption('sotildi')
  await expect(page.locator('.libos-tafsilot fieldset .tasir')).toContainText("sotuv puli ularga o'zi qo'shilmaydi")

  // yopilgan oy (335): yopish/ochish tugmasi yo'q, xato «Tuzatish» bilan yoziladi va qaysi oyga ta'sir qilishi aytiladi
  let yuborildi = null
  await page.route('**/api/hisobotlar/pnl/?*', async (r) => {
    const j = await (await r.fetch()).json()
    return r.fulfill({ json: { ...j, yopilgan: true, yopiladi: null, keyingi_tuzatishlar: yuborildi ? [{ id: 1, sana: '2026-10-30', kiritgan: 'Nodira', ...yuborildi }] : [] }, headers: { 'access-control-allow-origin': '*' } })
  })
  await page.route('**/api/hisobotlar/tuzatish/', (r) => {
    if (r.request().method() !== 'POST') return r.continue()
    yuborildi = JSON.parse(r.request().postData())
    return r.fulfill({ status: 201, json: { id: 1, ...yuborildi }, headers: { 'access-control-allow-origin': '*' } })
  })
  await asosiyMenyuga(page)
  await bolimga(page, 'Hisobotlar')
  await page.getByRole('tab', { name: 'Oylik foyda', exact: true }).click()
  await expect(page.locator('.oy-holati')).toContainText("raqamlari o'zgarmaydi")
  await expect(page.getByRole('button', { name: /Oyni (yopish|qayta ochish)/ })).toHaveCount(0)
  await page.getByRole('button', { name: 'Tuzatish', exact: true }).click()
  const oyna = page.getByRole('alertdialog')
  const yoz = oyna.getByRole('button', { name: 'Tuzatishni yozish' })
  await expect(yoz).toBeDisabled()
  await oyna.getByLabel(/Summa/).fill('250000')
  await expect(yoz).toBeDisabled()  // sababsiz yozilmaydi
  await oyna.getByLabel('Sababi').fill('Avans ikki marta yozilgan')
  await expect(oyna).toContainText(/sof foyda 250\s000\sso'mga kamayadi/)
  await rasm(page, '3-tuzatish')
  await yoz.click()
  await expect(oyna).toHaveCount(0)
  expect(yuborildi).toMatchObject({ summa: -250000, sabab: 'Avans ikki marta yozilgan' })
  await expect(page.locator('.oy-holati summary')).toContainText(/−250\s000/)
  await page.locator('.oy-holati summary').click()
  await rasm(page, '3-yopilgan-oy')
  expect(xatolar).toEqual([])
})

test("belgilangan liboslarga amal: yetkazib beruvchi va xarid — yopilgan oy farqi ochiq oyga", async ({ page }) => {
  const xatolar = xatolarniKuzat(page)
  await page.route('**/api/liboslar/xarid-oylari/', (r) => r.fulfill({
    json: Object.fromEntries(JSON.parse(r.request().postData()).idlar.map((i) => [i, { oy: '2026-09', yopilgan: true, farq_oyi: '2026-10', xaridda: false }])),
    headers: { 'access-control-allow-origin': '*' } }))
  await page.route('**/api/liboslar/', async (r) => {
    const j = await (await r.fetch()).json()
    return r.fulfill({ json: j.map((l) => ({ ...l, tannarx: 3_000_000, yetkazib_beruvchi: null })), headers: { 'access-control-allow-origin': '*' } })
  })
  await kirish(page, 'Rahbar', '1111')
  await bolimga(page, 'Liboslar')
  await page.getByRole('tab', { name: "Ro'yxat" }).click()
  await page.locator('.libos-belgi-tugma').first().click()
  await page.locator('.libos-karta', { hasText: 'E2E-1' }).click()
  await page.locator('.libos-belgi-panel .pos-tugma').click()
  const oyna = page.getByRole('dialog')
  await oyna.getByRole('radio', { name: 'Xarid qilib yozish' }).click()
  await expect(oyna.locator('.tasir')).toHaveCount(0)
  await oyna.getByLabel(/Jami summa/).fill('5000000')
  await expect(oyna.locator('.tasir')).toContainText('Sentabr 2026 hisoboti — yopilgan')
  await expect(oyna.locator('.tasir')).toContainText(/5\s000\s000\sso'mga ko'payadi/)
  await oyna.locator('.tasir').scrollIntoViewIfNeeded()
  await rasm(page, '4-xarid')
  expect(xatolar).toEqual([])
})
