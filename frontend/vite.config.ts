import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { sybzVitePlugins } from '@sybz-components/utils/vite'
export default defineConfig({
  plugins: [
    vue(),
    sybzVitePlugins({
      consoleSource: true,
    }),
  ],
  server: { strictPort: true, proxy: { '/api': 'http://127.0.0.1:8000' } },
})
