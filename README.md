# Heri Jaya Sun (HJS) — Katalog E-Commerce Redirect & Pusat Grosir/Reseller

Aplikasi web katalog e-commerce redirect sekaligus pusat informasi grosir & open reseller untuk **Heri Jaya Sun (Herijayasun Official Shop)**, dibangun menggunakan **Django 5.x**, **Tailwind CSS**, **Alpine.js**, dan **Chart.js**, siap di-deploy ke **VPS Linux (Ubuntu + PostgreSQL + Gunicorn + Nginx + Certbot SSL)**.

---

## Fitur Utama

1. **Storefront Publik (Mobile-First & Ramah Bio TikTok/IG)**
   - **Beranda (`/`)**: Hero Banner slider, strip keunggulan toko (Kirim Hari Sama < 15.00 WIB, Harga Grosir Termurah, Bisa COD di Marketplace, Open Reseller), Grid 6 Kategori, Produk Unggulan, Banner Grosir & Open Reseller, serta Showcase Konten TikTok & Instagram (`@herijayasun`).
   - **Katalog Lengkap (`/produk/`)**: Pencarian cepat, filter kategori, filter badge promo (*Best Seller, New Arrival, Promo Kilat, Paket Grosir, Jumbo Ready*), dan pengurutan (*Terbaru, Harga Termurah, Diskon Terbesar, Paling Populer*).
   - **Halaman Detail Produk (`/produk/<slug>/`)**: Galeri multi-foto interaktif + zoom lightbox, format harga Rupiah otomatis (`Rp42.999`) + harga coret & persentase diskon, detail bahan/size chart (LD/PB/PC/BB), tombol **Beli di Shopee / Tokopedia / TikTok Shop** (hanya tampil jika link diisi admin), serta tombol **Tanya / Order Grosir via WhatsApp** dengan pesan otomatis berisi nama & URL produk.
   - **Halaman Paket Grosir & Info Toko (`/grosir/`)**: Informasi reseller, rekomendasi produk paket grosir, FAQ interaktif, jam operasional, dan tautan 3 toko resmi.
2. **Sistem Tracking Klik & Marketing Pixel (`/go/`)**
   - Semua link keluar (marketplace, WhatsApp, medsos) melewati `/go/product/<id>/<platform>/`, `/go/store/<platform>/`, atau `/go/social/<id>/` yang memvalidasi keamanan URL, mencatat `ClickEvent`, lalu melakukan HTTP 302 redirect.
   - Otomatis memicu event **Google Analytics 4 (GA4)**, **Meta Pixel**, dan **TikTok Pixel** jika ID tracking diisi pada Pengaturan Toko.
3. **Custom Visual Admin Dashboard (`/dashboard/`)**
   - **Overview & Analisa (`/dashboard/`)**: Filter periode (7 Hari, 30 Hari, Semua Waktu), 4 KPI Cards, grafik tren klik harian (Chart.js), grafik distribusi platform (Doughnut Chart), dan tabel Top 10 Produk Paling Banyak Diklik.
   - **Manajemen Produk (`/dashboard/products/`)**: Pencarian, filter, toggle cepat Aktif/Unggulan, form tambah/edit ramah pengguna dengan live preview foto, galeri multi-foto, dan simulasi % diskon otomatis.
   - **Manajemen Kategori, Hero Banner, & Showcase Medsos**: CRUD visual simpel.
   - **Pengaturan Toko & Pixel (`/dashboard/settings/`)**: Ubah nomor WhatsApp, template pesan WA, jam operasional, logo, link toko resmi, serta ID GA4 / Meta Pixel / TikTok Pixel.
   - Cadangan **Django Admin** tetap tersedia di `/django-admin/`.

---

## Struktur Aplikasi

- `hjs_project/` — Konfigurasi utama Django (`settings.py`, `urls.py`, `wsgi.py`)
- `core/` — `SiteSetting` (singleton), `HeroBanner`, `SocialPost`, halaman depan, halaman grosir, templatetags Rupiah, serta management command `seed_hjs`
- `catalog/` — `Category`, `Product`, `ProductImage`, pencarian, filter katalog, detail produk
- `analytics/` — `ClickEvent`, endpoint redirect tracking (`/go/`), dan Custom Visual Admin Dashboard (`/dashboard/`)
- `deploy/` — Contoh konfigurasi systemd Gunicorn dan Nginx untuk VPS Ubuntu

---

## Cara Menjalankan di Lokal (Development)

### 1. Siapkan Virtual Environment & Install Dependensi Python
```bash
python -m venv .venv

# Windows (PowerShell):
.\.venv\Scripts\Activate.ps1
# Linux / macOS:
source .venv/bin/activate

pip install -r requirements.txt
```

### 2. Salin Environment Variable
```bash
# Windows (PowerShell):
Copy-Item .env.example .env
# Linux / macOS:
cp .env.example .env
```

### 3. Build Tailwind CSS (Opsional — CDN fallback aktif otomatis jika belum di-build)
```bash
npm install
npm run build:css
# Atau mode watch saat development:
npm run dev:css
```

### 4. Migrasi Database & Seed Data Awal HJS
```bash
python manage.py migrate
python manage.py seed_hjs
```
Perintah `seed_hjs` akan membuat:
- Pengaturan toko default Heri Jaya Sun lengkap dengan logo dan 5 tautan resmi
- 6 kategori default, 2 Hero Banner, 6 contoh produk sleepwear + galeri, 6 showcase medsos
- Data dummy klik analitik selama 29 hari terakhir agar grafik dashboard langsung hidup
- Akun superuser default:
  - **Username:** `admin`
  - **Password:** `hjsadmin123` *(segera ubah di production atau gunakan `python manage.py createsuperuser`)*

### 5. Jalankan Server Lokal
```bash
python manage.py runserver
```
Akses di browser:
- **Website Publik:** `http://127.0.0.1:8000/`
- **Custom Admin Dashboard:** `http://127.0.0.1:8000/dashboard/`
- **Django Admin (Cadangan):** `http://127.0.0.1:8000/django-admin/`

---

## Panduan Deploy ke VPS Linux (Ubuntu + PostgreSQL + Gunicorn + Nginx + Certbot SSL)

### 1. Install Paket Sistem di Ubuntu
```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y python3-pip python3-venv postgresql postgresql-contrib nginx certbot python3-certbot-nginx nodejs npm git
```

### 2. Buat Database PostgreSQL
```bash
sudo -u postgres psql
```
Di dalam prompt `psql`:
```sql
CREATE DATABASE hjs_db;
CREATE USER hjs_user WITH PASSWORD 'GANTI_PASSWORD_KUAT_ANDA';
ALTER ROLE hjs_user SET client_encoding TO 'utf8';
ALTER ROLE hjs_user SET default_transaction_isolation TO 'read committed';
ALTER ROLE hjs_user SET timezone TO 'Asia/Jakarta';
GRANT ALL PRIVILEGES ON DATABASE hjs_db TO hjs_user;
\q
```

### 3. Clone Project & Setup Aplikasi di `/var/www/hjs-web`
```bash
sudo mkdir -p /var/www/hjs-web
sudo chown -R $USER:www-data /var/www/hjs-web
cd /var/www/hjs-web
# Upload / git clone kode project ke folder ini

python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

# Build Tailwind CSS minified
npm install
npm run build:css
```

### 4. Konfigurasi `.env` Production
Salin `.env.example` menjadi `.env` lalu atur nilai production:
```env
SECRET_KEY=<generate-key-panjang-acak>
DEBUG=False
ALLOWED_HOSTS=herijayasun.com,www.herijayasun.com,IP_VPS_ANDA
CSRF_TRUSTED_ORIGINS=https://herijayasun.com,https://www.herijayasun.com
DATABASE_URL=postgres://hjs_user:GANTI_PASSWORD_KUAT_ANDA@127.0.0.1:5432/hjs_db
SECURE_SSL_REDIRECT=True
SESSION_COOKIE_SECURE=True
CSRF_COOKIE_SECURE=True
TIME_ZONE=Asia/Jakarta
```
Generate `SECRET_KEY` aman dengan:
```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

### 5. Migrasi, Seed, & Collectstatic
```bash
python manage.py migrate
python manage.py seed_hjs
python manage.py collectstatic --noinput
sudo chown -R www-data:www-data /var/www/hjs-web/media /var/www/hjs-web/staticfiles
```

### 6. Aktifkan Gunicorn Systemd Service
```bash
sudo cp /var/www/hjs-web/deploy/gunicorn.service /etc/systemd/system/hjs-gunicorn.service
sudo systemctl daemon-reload
sudo systemctl enable --now hjs-gunicorn
sudo systemctl status hjs-gunicorn
```

### 7. Konfigurasi Nginx & SSL Gratis (Certbot)
```bash
sudo cp /var/www/hjs-web/deploy/nginx-hjs.conf /etc/nginx/sites-available/hjs
# Edit domain server_name di /etc/nginx/sites-available/hjs sesuai domain Anda
sudo ln -s /etc/nginx/sites-available/hjs /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx

# Pasang SSL HTTPS otomatis dengan Certbot:
sudo certbot --nginx -d herijayasun.com -d www.herijayasun.com
```
