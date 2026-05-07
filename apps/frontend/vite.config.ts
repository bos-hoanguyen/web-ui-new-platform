import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// API_PROXY_TARGET is a Node.js env-var (not VITE_*), so it is only read by
// the Vite dev server (not baked into the browser bundle).
// Local dev:  omit the var → defaults to http://localhost:8000
// Docker:     set API_PROXY_TARGET=http://backend:8000 in the frontend service
const apiProxyTarget = process.env.API_PROXY_TARGET ?? 'http://localhost:8000'

export default defineConfig({
  plugins: [vue()],
  server: {
    proxy: {
      '/api': {
        target: apiProxyTarget,
        changeOrigin: true,
      },
    },
  },
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: './src/test/setup.ts',
  },
})