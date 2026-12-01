FOLDER FITUR NUSA WALLET (PWA)
==============================
Semua halaman HTML fitur ada di sini. Cara pakai:

1. Fitur/menu baru   -> taruh file .html di folder ini lalu push ke GitHub. Otomatis muncul di tab
                        DApps, bagian "Fitur Aplikasi" (daftar dibuat oleh tools/build.py, yang
                        dijalankan otomatis oleh workflow GitHub Pages).
2. Update fitur      -> timpa file yang namanya sama.
3. Hapus fitur       -> hapus filenya.
4. Judul, ikon, deskripsi, urutan kartu -> atur lewat tag <meta name="nusa:..."> di dalam file HTML
                        (contoh lengkap: _TEMPLATE.html). Tanpa tag, judul diambil dari <title>.

File khusus (jangan diganti namanya):
  Nusa-Card.html -> dibuka oleh tab "Dompet" (Nusa Card Wallet)
  shop.html      -> dibuka oleh tab "Toko" di menu bawah
  login.html     -> portal Seller/Admin; dibuka lewat link "login.html" di dalam shop.html

Aturan:
- File berawalan "_" (mis. _TEMPLATE.html) diabaikan.
- Pakai link relatif antar file (href="login.html"), bukan alamat penuh dan bukan "/login.html"
  (GitHub Pages memakai sub-folder nama repo).
- Tidak perlu build APK. Setelah push, pengguna melihat tombol "Versi baru tersedia" di aplikasi.
