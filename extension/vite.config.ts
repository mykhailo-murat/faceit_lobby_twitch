import { resolve } from 'node:path'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  base: './',
  plugins: [react()],
  build: {
    rolldownOptions: {
      input: {
        viewer: resolve(import.meta.dirname, 'viewer.html'),
        mobile: resolve(import.meta.dirname, 'mobile.html'),
        config: resolve(import.meta.dirname, 'config.html'),
      },
    },
  },
})
