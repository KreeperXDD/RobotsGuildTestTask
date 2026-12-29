import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

const serverProxy = {
  '/api': {
    target: process.env.BACKEND_URL || 'http://127.0.0.1:8000',
    changeOrigin: true,
  },
};

export default defineConfig({
  plugins: [react()],
  server: { port: 5173, proxy: serverProxy },
  preview: { proxy: serverProxy },
});
