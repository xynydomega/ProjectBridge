import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [
    react(),
    {
      name: 'rename-vite-html-shell',
      async closeBundle() {
        const { rename } = await import('node:fs/promises')
        const source = new URL('./dist/index.html', import.meta.url)
        const target = new URL('./dist/app-shell.html', import.meta.url)
        await rename(source, target)
      },
    },
  ],
  server: {
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
    },
  },
})
