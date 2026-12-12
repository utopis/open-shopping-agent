import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/api': 'http://localhost:8112',
      '/.well-known': 'http://localhost:8112',
      '/widget.js': 'http://localhost:8112',
    },
  },
});
