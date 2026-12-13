# ReStora — Web App Asisten Penjualan Berbasis AI untuk Prediksi Stok, Menentukan Waktu Restock, serta Menyesuaikan Harga Jual

**Proyek Implementasi Perangkat Lunak (IPPL) — Informatika ITK**

- **Pengembang:** Cindy Aulia Renita (`11241023`)
- **Dokumen Kebutuhan (SRS):** `docs/SRS_11241023.pdf`
- **Dokumen Pengujian:** `docs/DOKUMEN_TESTING_RESTORA_11241023.docx`
- **Panduan Belajar & Q&A Kode:** `docs/PANDUAN_BELAJAR_KODE_RESTORA.md`
- **Teknologi:** Vue 3 (Vite + Vue Router + Tailwind CSS), Python Flask REST API, MySQL / SQLite, dan Midtrans Sandbox

---

## Struktur Direktori Proyek

```text
RESTORA PROJECT/
├── api/                              # Modul REST API Python Flask (dipisah per fitur SRS)
│   ├── auth.py                       # RF-01 & RF-12: Login, Register, Cek Sesi, Logout
│   ├── dashboard.py                  # RF-02: Ringkasan Dashboard
│   ├── barang.py                     # RF-03: CRUD Data Barang
│   ├── stok.py                       # RF-04: Pantau Stok & Restock Cepat
│   ├── transaksi.py                  # RF-05: Kasir POS & Potong Stok Otomatis
│   ├── riwayat.py                    # RF-06: Riwayat & Detail Struk Transaksi
│   ├── ai_prediksi.py                # RF-07: Prediksi Kebutuhan Stok AI
│   ├── ai_harga.py                   # RF-08 & RF-09: Rekomendasi & Penyesuaian Harga AI
│   ├── laporan.py                    # RF-10 & RF-11: Laporan Penjualan & Ekspor CSV
│   ├── payment.py                    # Langganan ReStora Pro & Midtrans Sandbox + Webhook
│   └── helpers.py                    # Helper format tanggal & otorisasi peran (RBAC)
├── ai-service/                       # Engine Kecerdasan Buatan & Parameter Margin Retail
│   ├── ai_pricing_service.py         # Rumus prediksi stok, waktu restock, & harga jual AI
│   └── prompts.json                  # Parameter margin & konfigurasi layanan AI
├── config/                           # Konfigurasi & Koneksi Dual-Database (MySQL + SQLite)
│   ├── config.py                     # Membaca environment variables (.env)
│   ├── database.py                   # Adapter MySQL (XAMPP) + fallback otomatis SQLite
│   └── setup_db.py                   # Script inisialisasi 6 tabel & data awal
├── database/                         # Skema Database & Kamus Data
│   ├── restora.sql                   # Skema SQL 6 tabel MySQL + seed data
│   └── schema_dictionary.md          # Kamus data & relasi ERD 6 tabel
├── docs/                             # Dokumentasi Lengkap Proyek
│   ├── diagrams/                     # 4 Diagram Control Flow Graph (CFG) White Box
│   ├── SRS_11241023.pdf              # Dokumen Software Requirements Specification
│   ├── arsitektur_sistem.md          # Arsitektur Three-Tier ReStora
│   ├── DOKUMEN_TESTING_RESTORA_11241023.docx
│   ├── DOKUMEN_TESTING_RESTORA_11241023.md
│   ├── PANDUAN_DEPLOY_DAN_SANDBOX.md # Panduan deploy Render/Netlify & Midtrans Sandbox
│   └── PANDUAN_BELAJAR_KODE_RESTORA.md # Peta kode & persiapan Q&A presentasi
├── frontend/                         # Aplikasi Vue 3 + Vite + Vue Router + Tailwind CSS
│   ├── public/                       # Aset publik & aturan _redirects SPA Netlify
│   ├── src/
│   │   ├── assets/                   # Logo & stylesheet Tailwind
│   │   ├── components/               # Sidebar, Navbar, ModalBarang, ModalStruk,
│   │   │                             # ModalLangganan, PaywallPro, ToastNotif
│   │   ├── router/index.js           # Vue Router + Navigation Guard Login & Peran
│   │   ├── services/
│   │   │   ├── api.js                # Klien REST API ke Flask (/api/*)
│   │   │   └── localFallback.js      # Cadangan offline localStorage (saat tanpa server)
│   │   ├── stores/restora.js         # State global: sesi user, 3x trial Pro, toast
│   │   ├── views/                    # 10 halaman .vue sesuai SRS
│   │   ├── App.vue
│   │   └── main.js
│   ├── build-index.mjs               # Generator index.html standalone
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
├── tests/                            # Automated Testing (39 test cases)
│   ├── test_blackbox.py              # 15 skenario integrasi API (RF-01 s/d RF-12 + Sandbox)
│   └── test_whitebox.py              # 24 unit test basis path CFG & Cyclomatic Complexity
├── app.py                            # Entry point Backend Python Flask + serve Vue SPA
├── index.html                        # Versi standalone (bisa klik 2x tanpa terminal)
├── JALANKAN_RESTORA.bat              # Peluncur cepat Windows ke localhost:5173
├── package.json                      # Script npm (dev, build, backend, test)
├── requirements.txt                  # Dependensi Python (Flask, MySQL, Gunicorn)
├── render.yaml / Procfile            # Konfigurasi deploy Full-Stack (Render / Railway)
├── netlify.toml / vercel.json        # Konfigurasi deploy Frontend (Netlify / Vercel)
├── .env.example                      # Contoh variabel lingkungan (DB & Midtrans Sandbox)
└── README.md
```

---

## Cara Menjalankan Aplikasi

### 1. Mode Praktis (Frontend Saja — Cepat untuk Demo)
- Klik dua kali **`JALANKAN_RESTORA.bat`** (membuka `http://localhost:5173/`), atau
- Jalankan di terminal VS Code:
  ```bash
  npm run dev
  ```
  *(Di Windows PowerShell gunakan `npm.cmd run dev`)*.

### 2. Mode Full-Stack (Backend Python Flask + Database MySQL XAMPP / SQLite)
1. *(Opsional)* Nyalakan **MySQL** di XAMPP Control Panel. Jika MySQL tidak menyala, `config/database.py` otomatis memakai **SQLite** agar server tetap berjalan tanpa error.
2. Inisialisasi 6 tabel database (cukup sekali):
   ```bash
   python config/setup_db.py
   ```
3. Jalankan backend Flask:
   ```bash
   python app.py
   ```
   Backend aktif di **`http://127.0.0.1:5000`** (otomatis terhubung dengan frontend `http://localhost:5173/`).

### 3. Menjalankan Pengujian Otomatis (Black Box & White Box)
```bash
npm test
```
Atau langsung via Python:
```bash
python -B -m unittest discover -s tests -v
```

---

## Akun Demo Login

| Peran | Username | Email | Kata Sandi |
|---|---|---|---|
| **Pemilik Usaha** | `cindy` | `cindy@restora.com` | `123456` |
| **Karyawan (Kasir)** | `kasir` | `kasir@restora.com` | `123456` |
