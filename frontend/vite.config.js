import { fileURLToPath, URL } from 'node:url'
import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [vue()],
  resolve: { alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) } },
  // The backend only accepts browser requests from this address (see CORS_ALLOWED_ORIGINS).
  server: { host: 'localhost', port: 5173, strictPort: true },
})