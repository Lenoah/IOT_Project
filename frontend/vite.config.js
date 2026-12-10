// Configuration de Vite (serveur de développement + compilation du frontend)
import { defineConfig } from 'vite';
import { svelte } from '@sveltejs/vite-plugin-svelte';
import tailwindcss from '@tailwindcss/vite';

export default defineConfig({
  plugins: [svelte(), tailwindcss()],
  server: {
    port: 5173,
    // En développement, les appels /api sont relayés vers le backend FastAPI :
    // même origine pour le navigateur → pas besoin d'ouvrir le CORS.
    proxy: { '/api': { target: 'http://127.0.0.1:8000', changeOrigin: true } },
  },
  build: { outDir: 'dist', chunkSizeWarningLimit: 900 },
});
