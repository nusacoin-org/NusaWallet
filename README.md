# Nusa Wallet (PWA)

Versi web yang bisa dipasang (Progressive Web App) dari aplikasi Android NusaWallet:
direktori DApps, Toko, Berita, dan **Nusa Wallet** di tab Dompet (buat/impor kunci, saldo, kirim/terima NUX, Jelajah tools).

## 1. Hosting di GitHub Pages

1. Buat repo baru di GitHub, lalu unggah **seluruh isi folder ini** (index.html, sw.js, manifest.webmanifest,
   folder `features/`, `wallet/`, `icons/`, `tools/`, `.github/`, dll.) ke cabang `main`.
2. Buka **Settings -> Pages -> Build and deployment -> Source: GitHub Actions**.
3. Setiap push ke `main`, workflow **Deploy PWA ke GitHub Pages** berjalan otomatis (cek tab *Actions*).
4. Alamat aplikasi: `https://<username>.github.io/<nama-repo>/`

> Alternatif tanpa workflow: pilih Source **Deploy from a branch** (`main` / `/ (root)`), lalu jalankan
> `python tools/build.py` di komputer sebelum push agar daftar fitur dan versi service worker terbarui.

## 2. Pasang sebagai aplikasi

- **Android (Chrome):** buka alamat di atas -> tombol/banner **Pasang**, atau menu ⋮ -> *Instal aplikasi*.
- **iPhone (Safari):** tombol Bagikan -> *Tambah ke Layar Utama*.
- **Desktop (Chrome/Edge):** ikon pasang di kolom alamat.

Setelah dibuka sekali dengan internet, halaman aplikasi tersimpan dan bisa dibuka offline. Saldo, kirim NUX,
berita, dan toko tetap membutuhkan internet.

## 3. Menambah / memperbarui fitur

Taruh file `.html` di folder `features/` (lihat `features/_TEMPLATE.html` dan `features/README.txt`),
lalu push. Tidak perlu build APK. Pengguna akan melihat tombol **Muat ulang** ("Versi baru tersedia").

Ubah nomor versi yang tampil di Pengaturan lewat `PWA_VERSION` dan `PWA_DATE` di dekat akhir `index.html`.

## 4. Beda dengan versi Android

| Fitur | Android | PWA |
|---|---|---|
| DApps, Nusa Card, Toko, Berita, fitur di `features/` | ya | ya |
| Nusa Wallet: buat/impor kunci, saldo, kirim | ya | ya (kunci terenkripsi di penyimpanan browser perangkat ini) |
| Koneksi wallet ke tools DApp | otomatis | lewat Dompet -> Jelajah; tool memuat `nux-bridge.js` |
| QuTrade & Blockspot | jendela terpisah | tab/jendela baru |
| Pembaruan APK otomatis | ya | diganti pembaruan PWA |
| Cegah screenshot layar kunci | ya | tidak bisa di web |

**Keamanan:** private key dienkripsi dengan password (PBKDF2 + AES-GCM) dan disimpan di `localStorage`
browser. Menghapus data situs/aplikasi akan menghapus wallet, jadi **cadangkan WIF / seed phrase**.
Wallet hanya bekerja lewat HTTPS (GitHub Pages sudah HTTPS).

## 5. Tab Dompet (Nusa Wallet v4) dan koneksi ke tools

Tab **Dompet** memuat `wallet/index.html` (wallet v4: saldo, kirim, terima + QR, notifikasi, tema/bahasa, dan tab
**Jelajah** untuk membuka tools di dalam aplikasi). Kartu DApp "Nusa Card Tool" tetap membuka
`features/Nusa-Card.html` di layar penuh.

Agar tombol *Hubungkan wallet* di sebuah tool berfungsi, halaman tool itu harus memuat satu baris ini di `<head>`,
sebelum skrip lain (alamat harus satu domain dengan tempat PWA ini di-host):

    <script src="https://<username>.github.io/<nama-repo>/wallet/nux-bridge.js"></script>

Lalu buka tool dari tab **Dompet -> Jelajah** (bukan dari kartu DApps yang membuka tab baru).
Halaman tool di domain yang sama dengan PWA mendapat jembatan otomatis. Situs yang melarang dibuka di iframe
tetap harus dibuka lewat tombol "Tab baru" (tanpa koneksi wallet).
