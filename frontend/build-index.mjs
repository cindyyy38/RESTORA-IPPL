// build-index.mjs — Menggabungkan aplikasi Vue 3 (src/) ke satu file ../index.html
// agar bisa dibuka langsung lewat klik 2x (file:///) maupun GitHub Pages.
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { build } from 'vite'
import vue from '@vitejs/plugin-vue'

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const rootDir = path.resolve(__dirname, '..')
const tempOutDir = path.join(__dirname, '.tmp_standalone')

await build({
  root: __dirname,
  configFile: false,
  plugins: [vue()],
  define: {
    'process.env.NODE_ENV': JSON.stringify('production'),
    __VUE_OPTIONS_API__: true,
    __VUE_PROD_DEVTOOLS__: false,
    __VUE_PROD_HYDRATION_MISMATCH_DETAILS__: false
  },
  css: {
    postcss: __dirname
  },
  build: {
    outDir: tempOutDir,
    emptyOutDir: true,
    cssCodeSplit: false,
    assetsInlineLimit: 100000,
    lib: {
      entry: path.join(__dirname, 'src', 'main.js'),
      name: 'ReStoraApp',
      formats: ['iife'],
      fileName: () => 'restora.iife.js'
    }
  }
})

const files = fs.readdirSync(tempOutDir)
const jsFile = files.find((f) => f.endsWith('.js'))
const cssFile = files.find((f) => f.endsWith('.css'))

const jsCode = fs.readFileSync(path.join(tempOutDir, jsFile), 'utf-8').replace(/<\/script/gi, '<\\/script')
const cssCode = cssFile ? fs.readFileSync(path.join(tempOutDir, cssFile), 'utf-8') : ''

const html = `<!DOCTYPE html>
<html lang="id">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <link
      rel="icon"
      type="image/svg+xml"
      href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><rect width='100' height='100' rx='24' fill='%232563eb'/><text x='50' y='68' font-size='54' text-anchor='middle' fill='white' font-family='Arial,sans-serif' font-weight='bold'>R</text></svg>"
    />
    <title>ReStora — Asisten Penjualan Berbasis AI untuk Prediksi Stok, Menentukan Waktu Restock, serta Menyesuaikan Harga Jual</title>
    <link rel="preconnect" href="https://fonts.googleapis.com" />
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
    <link
      href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap"
      rel="stylesheet"
    />
    <link
      href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:opsz,wght,FILL,GRAD@20..48,300..700,0..1,-50..200"
      rel="stylesheet"
    />
    <style>${cssCode}</style>
  </head>
  <body class="bg-[#f7f9fb] text-slate-900 antialiased">
    <div id="app"></div>
    <script>${jsCode}</script>
  </body>
</html>
`

fs.writeFileSync(path.join(rootDir, 'index.html'), html, 'utf-8')
fs.rmSync(tempOutDir, { recursive: true, force: true })
console.log('[OK] Berhasil membuat index.html siap buka langsung:', path.join(rootDir, 'index.html'))
