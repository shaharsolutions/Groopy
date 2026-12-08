import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

const vercelOrigin = 'https://groopy-seven.vercel.app/';
const hetznerOrigin = 'https://groopy.shaharsolutions.com/';

// https://vite.dev/config/
export default defineConfig(({ mode }) => ({
  plugins: [
    react(),
    ...(mode === 'hetzner' ? [{
      name: 'groopy-hetzner-metadata',
      transformIndexHtml(html) {
        return {
          html: html.replaceAll(vercelOrigin, hetznerOrigin),
          tags: [{ tag: 'link', attrs: { rel: 'canonical', href: hetznerOrigin }, injectTo: 'head' }],
        };
      },
    }] : []),
  ],
  // Use relative paths to support both Vercel (root) and GitHub Pages (subfolder)
  base: './',
  build: {
    // Increase warning limit since we're splitting chunks
    chunkSizeWarningLimit: 600,
    rollupOptions: {
      output: {
        // Vite 8 / rolldown requires manualChunks as a function
        manualChunks(id) {
          if (id.includes('node_modules/framer-motion')) return 'vendor-motion';
          if (id.includes('node_modules/lucide-react')) return 'vendor-icons';
          if (id.includes('node_modules/@supabase')) return 'vendor-supabase';
          if (id.includes('node_modules/xlsx')) return 'vendor-xlsx';
          if (id.includes('node_modules/react-router')) return 'vendor-router';
        }
      }
    }
  }
}))
