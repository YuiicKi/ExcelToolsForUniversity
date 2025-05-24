import { fileURLToPath, URL } from 'node:url'

import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import vueJsx from '@vitejs/plugin-vue-jsx'
import vueDevTools from 'vite-plugin-vue-devtools'

// https://vite.dev/config/
export default defineConfig({
  plugins: [
    vue(),
    vueJsx(),
    vueDevTools(),
  ],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url))
    },
  },
  server: { 
    proxy: { 
      // 将 /api 开头的请求代理到 Django 后端
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
        // 可选：如果你的 Django API 不需要 /api 前缀，可以重写路径
        // rewrite: (path) => path.replace(/^\/api/, ''), 
      },
    },
  },
})
