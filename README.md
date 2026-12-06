# Arsip Canon

Kamus penggemar berbahasa Indonesia untuk karya fiksi, dimulai dari *Lord of the Mysteries*.
Terbit di https://zalf-eng.github.io/arsip-canon/

## Struktur

- `_vault/<Nama Kamus>/` — catatan sumber dalam format Obsidian (`[[tautan]]`, callout `> [!info]-`). **Sunting di sini.**
- `scripts/konversi.py` — mengubah isi `_vault/` menjadi halaman Jekyll di `lotm/`. Folder `lotm/` adalah hasil skrip: jangan disunting langsung, cukup jalankan ulang skripnya.
- `scripts/pages-workflow.yml` — contoh workflow GitHub Actions (opsional, lihat di bawah).
- `index.md`, `tentang.md`, `assets/main.scss`, `_config.yml` — halaman dan tampilan situs.

## Menambah atau memperbarui catatan

1. Tambahkan atau ubah file `.md` di `_vault/Kamus LOTM/` (boleh disalin dari vault Obsidian).
2. Jalankan `python3 scripts/konversi.py` untuk membuat ulang `lotm/`.
3. Commit `_vault/` dan `lotm/` sekaligus, lalu push ke `main`. GitHub Pages membangun situsnya sendiri.

Untuk melihat di komputer sendiri: `bundle exec jekyll serve` (perlu Ruby dan gem `github-pages`).

## Menambah karya baru

Tambahkan folder baru di `_vault/` dan satu entri di daftar `KARYA` dalam `scripts/konversi.py`, lalu tautkan dari `index.md`.

## Pengaturan sekali saja

Di **Settings → Pages**, pilih **Source: Deploy from a branch**, branch **main**, folder **/ (root)**.

### Opsional: konversi otomatis

Agar langkah 2 di atas tidak perlu dijalankan manual, pindahkan `scripts/pages-workflow.yml` ke `.github/workflows/pages.yml`, lalu ubah **Source** di Settings → Pages menjadi **GitHub Actions**. Setelah itu folder `lotm/` boleh dihapus dari repo.

## Lisensi

Teks situs: CC BY-SA 4.0 (lihat `LICENSE-KONTEN.md`). Karya asli tetap milik pemegang haknya.
