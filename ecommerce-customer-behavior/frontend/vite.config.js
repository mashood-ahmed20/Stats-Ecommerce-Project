import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// The built files are served by FastAPI, so the app always runs on one port.
// In dev mode (npm run dev) the API calls are proxied to the backend on 8000.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
    },
  },
  build: {
    outDir: 'dist',
    emptyOutDir: true,
    // Split the heavy chart library into its own file so the first page loads
    // faster and the browser can cache it separately.
    rollupOptions: {
      output: {
        manualChunks: {
          react: ['react', 'react-dom', 'react-router-dom'],
          charts: ['recharts'],
          motion: ['framer-motion'],
        },
      },
    },
  },
})
