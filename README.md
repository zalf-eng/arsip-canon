# Arsip Canon

Kamus penggemar berbahasa Indonesia untuk karya fiksi, dimulai dari *Lord of the Mysteries*.
Terbit di https://zalf-eng.github.io/arsip-canon/

## Struktur

- `_vault/<Nama Kamus>/` — catatan sumber dalam format Obsidian (`[[tautan]]`, callout `> [!info]-`). **Sunting di sini.**
- `scripts/konversi.py` — mengubah isi `_vault/` menjadi halaman Jekyll di `lotm/` (dibuat ulang setiap build; jangan disunting langsung).
- `scripts/pages-workflow.yml` — workflow GitHub Actions yang menjalankan konversi, membangun Jekyll, lalu menerbitkan situs.
- `index.md`, `tentang.md`, `assets/main.scss`, `_config.yml` — halaman dan tampilan situs.

## Mengaktifkan situs (sekali saja)

1. Di GitHub, buka `scripts/pages-workflow.yml`, klik ikon pensil (Edit), lalu ganti nama file di kolom path menjadi `.github/workflows/pages.yml` dan klik **Commit changes**.
2. Buka **Settings → Pages**, pilih **Source: GitHub Actions**.
3. Buka tab **Actions** dan jalankan workflow "Bangun dan terbitkan situs" (atau tunggu push berikutnya).

## Menambah atau memperbarui catatan

1. Tambahkan atau ubah file `.md` di `_vault/Kamus LOTM/` (boleh disalin dari vault Obsidian).
2. Push ke `main`. Workflow akan mengubah catatan menjadi halaman dan menerbitkan ulang situs.

Untuk mencoba di komputer sendiri: `python3 scripts/konversi.py`, lalu `bundle exec jekyll serve` (perlu Ruby dan gem `github-pages`).

## Menambah karya baru

Tambahkan folder baru di `_vault/` dan satu entri di daftar `KARYA` dalam `scripts/konversi.py`, lalu tautkan dari `index.md`.

## Lisensi

Teks situs: CC BY-SA 4.0 (lihat `LICENSE-KONTEN.md`). Karya asli tetap milik pemegang haknya.
