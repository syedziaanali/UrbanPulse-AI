import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    proxy: {
      '/login': 'http://127.0.0.1:5000',
      '/signup': 'http://127.0.0.1:5000',
      '/logout': 'http://127.0.0.1:5000',
      '/dashboard': 'http://127.0.0.1:5000',
      '/city-map': 'http://127.0.0.1:5000',
      '/analytics': 'http://127.0.0.1:5000',
      '/prediction-center': 'http://127.0.0.1:5000',
      '/ai-assistant': 'http://127.0.0.1:5000',
      '/complaints': 'http://127.0.0.1:5000',
      '/reports': 'http://127.0.0.1:5000',
      '/settings': 'http://127.0.0.1:5000',
      '/api': 'http://127.0.0.1:5000',
      '/static': 'http://127.0.0.1:5000',
    },
  },
});
