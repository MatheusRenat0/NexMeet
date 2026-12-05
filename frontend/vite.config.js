import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  plugins: [vue(), tailwindcss()],
  test: {
    environment: 'jsdom',
    globals: true,
    // A primeira importação das telas é lenta com todos os arquivos em paralelo.
    testTimeout: 15000,
    hookTimeout: 20000,
    include: ['src/**/*.test.js'],
  },
})