import { expect, test } from '@playwright/test'

test('el informe filtra ventas y permite comprobar el detalle y descargar el ranking', async ({ page }) => {
  await page.goto('/')
  const metrics = page.getByRole('region', { name: 'Indicadores de ventas' })
  const reconcile = page.locator('#conciliacion')
  await expect(metrics.getByText('Ventas finalizadas')).toBeVisible()
  const previousOrders = await metrics.locator('article').nth(1).locator('strong').innerText()

  await page.getByLabel('Canal').selectOption('delivery')
  await page.getByRole('button', { name: 'Aplicar filtros' }).click()
  await expect(page.locator('.sales-card')).toContainText('A domicilio')
  await expect(metrics.locator('article').nth(1).locator('strong')).not.toHaveText(previousOrders)
  await page.getByRole('button', { name: 'Ingresos', exact: true }).click()
  await expect(page.getByRole('button', { name: 'Ingresos', exact: true })).toHaveAttribute('aria-pressed', 'true')

  const download = page.waitForEvent('download')
  await page.getByRole('link', { name: 'Exportar CSV' }).click()
  expect((await download).suggestedFilename()).toBe('ranking-2026-11-24-2026-11-30.csv')

  await page.getByLabel('Canal').selectOption('all')
  await page.getByRole('button', { name: 'Aplicar filtros' }).click()
  await expect(page.locator('.sales-card')).toContainText('Todos los canales')
  await reconcile.getByLabel('Solo diferencias').check()
  await expect(reconcile.getByRole('rowheader', { name: '#1543' })).toBeVisible()
  await expect(reconcile.getByText('Cuadra', { exact: true })).toHaveCount(0)
  await reconcile.getByRole('button', { name: 'Ver detalle del pedido 1543' }).click()
  const dialog = page.getByRole('dialog', { name: 'Pedido #1543' })
  await expect(dialog).toBeVisible()
  await expect(dialog.getByRole('rowheader').first()).toBeVisible()
  await expect(dialog.getByText(/4[.,]?500/)).toBeVisible()
  await page.keyboard.press('Escape')
  await expect(dialog).not.toBeVisible()
})

test('el panel funciona a 375 px sin ampliar la página', async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 })
  await page.goto('/')
  await expect(page.getByRole('heading', { name: 'Resumen de ventas' })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Platos más vendidos' })).toBeVisible()
  await page.getByRole('link', { name: 'Conciliación', exact: true }).click()
  await expect(page.getByRole('heading', { name: 'Conciliación de pedidos' })).toBeInViewport()
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(375)
})
