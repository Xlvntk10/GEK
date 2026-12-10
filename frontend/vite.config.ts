import { defineConfig } from 'vitest/config'
import react from '@vitejs/plugin-react'

// Сайт АРМ секретаря ГЭК. В режиме разработки запросы /api проксируются на FastAPI (по умолчанию порт 8000,
// другой адрес можно задать переменной GEK_API_URL).
const api = process.env.GEK_API_URL || 'http://127.0.0.1:8000'
export default defineConfig({
  plugins: [react()],
  server: { port: 5173, strictPort: true, proxy: { '/api': api } },
  preview: { port: 4173, strictPort: true, proxy: { '/api': api } },
  test: { environment: 'jsdom', setupFiles: './src/test-setup.ts', globals: true, maxWorkers: 2, testTimeout: 15000 },
})
