// Tez bosish: (1) pul tugmasi ikki marta bosilsa bitta yozuv bo'ladi; (2) oy tez almashtirilsa kechikkan eski javob
// yangi oy raqamlarining ustiga yozilmaydi (2026-12-13 (327)).
import { expect, test } from '@playwright/test'
import { bolimga, kirish, xatolarniKuzat } from './yordam.js'

const apiSorov = (page, usul, yol, tana) => page.evaluate(async ([usul, yol, tana]) => {
  const r = await fetch(`http://127.0.0.1:8001/api${yol}`, {
    method: usul, body: tana ? JSON.stringify(tana) : undefined,
    headers: { 'Content-Type': 'application/json', 'X-Device-Token': localStorage.getItem('weddy.qurilma_token'),
               Authorization: `Bearer ${sessionStorage.getItem('weddy.token')}` },
  })
  return r.json()
}, [usul, yol, tana])
const kut = (ms) => new Promise((r) => { setTimeout(r, ms) })

test("yetkazib beruvchiga to'lov: ikki marta bosilsa ham bitta yoziladi", async ({ page }) => {
  const xatolar = xatolarniKuzat(page)
  await kirish(page, 'Rahbar', '1111')
  const yb = await apiSorov(page, 'POST', '/yetkazib-beruvchilar/', { nomi: `Tez bosish ${Date.now()}` })
  expect(yb.id, JSON.stringify(yb)).toBeTruthy()
  await bolimga(page, 'Liboslar')
  await page.getByRole('tab', { name: 'Yetkazib beruvchilar' }).click()
  await page.getByRole('button', { name: new RegExp(yb.nomi) }).first().click()
  await page.getByLabel("To'lov summasi").fill('70000')
  await page.getByRole('button', { name: "To'lov yozish" }).dblclick()
  await expect(page.getByText("To'lov yozildi.").first()).toBeVisible()
  await page.waitForLoadState('networkidle')
  const d = await apiSorov(page, 'GET', `/yetkazib-beruvchilar/${yb.id}/`)
  expect(d.tolovlar.map((x) => x.summa)).toEqual([70_000])
  // Ataylab ikkinchi marta yozish mumkin (bir xil summa bo'lsa ham)
  await kut(800)
  await page.getByLabel("To'lov summasi").fill('70000')
  await page.getByRole('button', { name: "To'lov yozish" }).click()
  await expect.poll(async () => (await apiSorov(page, 'GET', `/yetkazib-beruvchilar/${yb.id}/`)).tolovlar.length).toBe(2)
  expect(xatolar).toEqual([])
})

test('oylik foyda: kechikkan eski oy javobi yangi oyning ustiga yozilmaydi', async ({ page }) => {
  const xatolar = xatolarniKuzat(page)
  await kirish(page, 'Rahbar', '1111')
  await bolimga(page, 'Hisobotlar')
  await page.getByRole('tab', { name: 'Oylik foyda', exact: true }).click()
  const kpi = page.getByRole('region', { name: "Oylik foyda ko'rsatkichlari" })
  await expect(kpi).toBeVisible()
  await page.waitForLoadState('networkidle')
  const asl = await kpi.innerText()
  const joriy = new Date().toLocaleDateString('sv-SE').slice(0, 7)
  let eskiKeldi = false
  await page.route(/\/hisobotlar\/(pnl|foyda-zarar)[^/]*\//, async (route) => {
    const oy = new URL(route.request().url()).searchParams.get('oy')
    if (!oy || oy === joriy) return route.continue()
    const r = await route.fetch()
    const j = await r.json()
    await kut(1500)
    await route.fulfill({ response: r, json: { ...j, kirim: 777_000_000 } })
    eskiKeldi = true
  })
  const chiplar = page.getByRole('group', { name: 'Oy', exact: true }).getByRole('button')
  await chiplar.nth(1).click()
  await chiplar.nth(0).click()
  await expect.poll(() => eskiKeldi, { timeout: 15_000 }).toBe(true)
  await kut(400)
  expect(await kpi.innerText()).toBe(asl)
  expect(xatolar).toEqual([])
})
