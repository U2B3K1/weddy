// (756) Rahbar o'z ismini profil menyusidan o'zgartiradi (egasi, 2026-12-28): shapkada darhol, sahifa yangilansa ham saqlanadi,
// kirish ekranidagi xodimlar ro'yxatida ham yangi ism. Oxirida ism asliga qaytariladi (boshqa testlar «Rahbar» bilan kiradi).
import { expect, test } from '@playwright/test'
import { kirish, xatolarniKuzat } from './yordam.js'

const YANGI = 'Rahbar Opa'

async function ismniOzgartir(page, ism) {
  await page.locator('.ustki-xodim').click()
  const menyu = page.getByRole('menu')
  await menyu.getByRole('button', { name: "Ismni o'zgartirish" }).click()
  const maydon = menyu.getByRole('textbox', { name: 'Yangi ism' })
  await maydon.fill(ism)
  await maydon.press('Enter')
  await expect(menyu.getByRole('textbox', { name: 'Yangi ism' })).toHaveCount(0)   // saqlandi — forma yopildi
  await expect(menyu.locator('.xm-kim > b')).toHaveText(ism)
  await page.keyboard.press('Escape')
}

test("rahbar o'z ismini profil menyusidan o'zgartiradi", async ({ page }) => {
  test.setTimeout(120_000)
  const xatolar = xatolarniKuzat(page)
  await kirish(page, 'Rahbar', '1111')
  try {
    await ismniOzgartir(page, YANGI)
    await expect(page.locator('.ustki-xodim')).toContainText(YANGI)
    await test.step('sahifa yangilansa ham yangi ism', async () => {
      await page.reload()
      await expect(page.locator('.ustki-xodim')).toContainText(YANGI)
    })
    await test.step("kirish ekranidagi ro'yxatda ham yangi ism", async () => {
      await page.locator('.ustki-xodim').click()
      await page.getByRole('menu').getByRole('menuitem', { name: 'Ilovadan chiqish' }).click()
      // shapkadagi «Rahbar Opa» chiqish paytida bir lahza qoladi — karta faqat «Kim kirmoqda?» ro'yxatidan olinadi
      const karta = page.locator('.xodim-kartalar').getByRole('button', { name: YANGI })
      await expect(karta).toBeVisible()
      await karta.click()
      for (const d of '1111') await page.locator('.pin-klaviatura').getByRole('button', { name: d, exact: true }).click()
      await page.getByRole('button', { name: 'Kirish' }).click()
      await expect(page.getByRole('navigation', { name: "Bo'limlar" })).toBeVisible()
    })
    await test.step("bir xil ismli faol xodim bo'lsa — xato, forma ochiq qoladi", async () => {
      await page.locator('.ustki-xodim').click()
      const menyu = page.getByRole('menu')
      await menyu.getByRole('button', { name: "Ismni o'zgartirish" }).click()
      await menyu.getByRole('textbox', { name: 'Yangi ism' }).fill('Sotuvchi')
      await menyu.getByRole('textbox', { name: 'Yangi ism' }).press('Enter')
      await expect(menyu.getByRole('alert')).toContainText('Bu ismli faol xodim bor')
      await menyu.getByRole('button', { name: 'Bekor qilish' }).click()
      await expect(menyu.locator('.xm-kim > b')).toHaveText(YANGI)
      await page.keyboard.press('Escape')
    })
  } finally {
    await ismniOzgartir(page, 'Rahbar')
  }
  await expect(page.locator('.ustki-xodim')).toContainText('Rahbar')
  expect(xatolar.filter((x) => !/409/.test(x))).toEqual([])
})
