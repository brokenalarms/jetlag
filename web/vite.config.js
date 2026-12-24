import { defineConfig } from 'vite'
import { prerender } from './prerender.js'

// content.js imports design/product.json, shared with the macOS app.
const fsAllow = ['..']

export default defineConfig({
  plugins: [prerender({ fsAllow })],
  server: { fs: { allow: fsAllow } },
  build: {
    outDir: 'dist',
    assetsDir: 'assets',
    // The home page and the checkout, which Netlify serves at /buy.
    rollupOptions: { input: { index: 'index.html', buy: 'buy.html' } },
  },
})
