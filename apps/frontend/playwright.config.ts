import { defineConfig } from '@playwright/test'

export default defineConfig({
  testDir: './tests',
  testMatch: '**/*.e2e.ts',
  timeout: 45_000,
  use: {
    baseURL: process.env.PLAYWRIGHT_BASE_URL ?? 'http://127.0.0.1:14173',
    trace: 'retain-on-failure',
  },
  webServer: [
    {
      command: 'cd ../backend && ../../.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 18001',
      url: 'http://127.0.0.1:18001/api/health',
      reuseExistingServer: false,
      timeout: 120_000,
    },
    {
      command: 'API_PROXY_TARGET=http://127.0.0.1:18001 npm run build && API_PROXY_TARGET=http://127.0.0.1:18001 npm run dev -- --host 127.0.0.1 --port 14173',
      url: 'http://127.0.0.1:14173',
      reuseExistingServer: false,
      timeout: 120_000,
    },
  ],
})
