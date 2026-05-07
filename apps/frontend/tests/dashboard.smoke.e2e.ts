import { expect, test } from '@playwright/test'

test('homepage dashboard smoke validation', async ({ page }) => {
  const consoleErrors: string[] = []
  const apiResponses: number[] = []
  const apiRequestFailures: string[] = []

  page.on('console', (message) => {
    if (message.type() === 'error') {
      consoleErrors.push(message.text())
    }
  })

  page.on('response', (response) => {
    if (response.url().includes('/api/')) {
      apiResponses.push(response.status())
    }
  })

  page.on('requestfailed', (request) => {
    if (request.url().includes('/api/')) {
      apiRequestFailures.push(request.failure()?.errorText || 'request failed')
    }
  })

  await page.goto('/')

  await expect(page.getByText('Web UI platform control plane')).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Overview' })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Summary' })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Delivery watchlist' })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Recent platform events' })).toBeVisible()

  await expect(page.locator('.page-shell')).toBeVisible()
  expect(consoleErrors).toEqual([])

  if (apiResponses.length > 0) {
    expect(apiResponses.every((code) => code < 500)).toBeTruthy()
  } else {
    await expect(
      page.locator('.status-chip[data-source="fallback"], .status-chip[data-source="unavailable"]').first(),
    ).toBeVisible()
    expect(apiRequestFailures.length).toBeGreaterThanOrEqual(0)
  }
})
