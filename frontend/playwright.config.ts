import { defineConfig } from '@playwright/test'

const live = process.env.MESA_TEST_BASE_URL
const port = process.env.MESA_TEST_PORT ?? '8094'
const baseURL = live ?? `http://127.0.0.1:${port}`

export default defineConfig({
  testDir: './tests',
  workers: 1,
  reporter: 'line',
  use: { baseURL, browserName: 'chromium', channel: process.env.MESA_BROWSER_CHANNEL },
  webServer: live ? undefined : {
    command: 'uv run --project .. --locked python ../backend/serve.py',
    url: `${baseURL}/api/health`,
    env: { MESA_DSN: process.env.MESA_TEST_DSN ?? '', MESA_PORT: port },
  },
})
