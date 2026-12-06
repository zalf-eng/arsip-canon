#!/usr/bin/env python3
"""Ubah catatan Obsidian di _vault/ menjadi halaman Jekyll.

Pemakaian: python3 scripts/konversi.py
- Sumber : _vault/Kamus LOTM/**.md (format Obsidian: [[tautan]], callout > [!tipe])
- Hasil  : lotm/**.md (dibuat ulang setiap kali; jangan disunting langsung)

Karya lain kelak cukup ditambahkan ke daftar KARYA di bawah.
"""
import re
import shutil
import sys
import unicodedata
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def baca_baseurl():
    m = re.search(r'^baseurl:\s*"?([^"\n]*)"?', (ROOT / "_config.yml").read_text(encoding="utf-8"), re.M)
    return (m.group(1).strip() if m else "").rstrip("/")


BASEURL = baca_baseurl()

KARYA = [
    {
        "sumber": ROOT / "_vault" / "Kamus LOTM",
        "tujuan": ROOT / "lotm",
        "url": "/lotm",
        "judul": "Kamus Lord of the Mysteries",
        "batas": "Bab 338",
    },
]

# Catatan yang tidak ikut diterbitkan (panduan internal).
LEWATI = {"0 - Panduan Kamus"}
# Baris yang mengandung teks ini dibuang (rujukan ke catatan pribadi / situs bajakan).
BUANG_BARIS = ["Aturan Kanon Kosmologi", "novelfull.com"]

# Nama bagian (folder tingkat atas) dan subbagian.
BAGIAN = {
    "Bab 1 - Tokoh": ("tokoh", "Tokoh"),
    "Bab 2 - Dunia": ("dunia", "Dunia"),
    "Bab 3 - Sejarah Lima Zaman": ("sejarah", "Sejarah Lima Zaman"),
    "Bab 4 - Jalur Beyonder": ("jalur", "Jalur Beyonder"),
    "Bab 5 - Persilangan Jalur": ("persilangan", "Persilangan Jalur"),
}
SUBBAGIAN_DUNIA = {"Dewa": "dewa", "Organisasi": "organisasi", "Tempat": "tempat"}

AWALAN = re.compile(r"^\d+\s*-\s*")
EMOJI = re.compile(
    "[\\U0001F000-\\U0001FAFF\\u2600-\\u27BF\\uFE0F\\u200D\\u2B00-\\u2BFF\\u2190-\\u21FF]"
)


def bersih(nama: str) -> str:
    """Nama tampilan: tanpa awalan angka dan emoji."""
    return EMOJI.sub("", AWALAN.sub("", nama)).strip()


def slug(teks: str) -> str:
    teks = unicodedata.normalize("NFKD", bersih(teks)).encode("ascii", "ignore").decode()
    teks = re.sub(r"[^a-zA-Z0-9]+", "-", teks.lower()).strip("-")
    return teks or "catatan"


def jangkar(judul: str) -> str:
    """Tiru id otomatis kramdown untuk judul ##."""
    t = EMOJI.sub("", judul).strip().lower()
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode()
    t = re.sub(r"[^a-z0-9 \-]", "", t)
    t = re.sub(r"\s+", "-", t.strip())
    return t


def pisah_frontmatter(teks: str):
    if teks.startswith("---\n"):
        akhir = teks.find("\n---\n", 4)
        if akhir != -1:
            fm = teks[4:akhir]
            badan = teks[akhir + 5 :]
            m = re.search(r"^tags:\s*\[(.*)\]\s*$", fm, re.M)
            tags = [t.strip() for t in m.group(1).split(",") if t.strip()] if m else []
            return tags, badan
    return [], teks


def lokasi(rel: Path, karya):
    """Tentukan URL dan path keluaran untuk satu catatan."""
    bagian = rel.parts[0] if len(rel.parts) > 1 else None
    stem = rel.stem
    if bagian is None:
        if stem == "0 - Beranda":
            return "", "index.md", None
        return slug(stem), f"{slug(stem)}.md", None
    sbag, _ = BAGIAN.get(bagian, (slug(bagian), bersih(bagian)))
    jalur = [sbag]
    if bagian == "Bab 2 - Dunia" and len(rel.parts) > 2:
        jalur.append(SUBBAGIAN_DUNIA.get(rel.parts[1], slug(rel.parts[1])))
    url = "/".join(jalur + [slug(stem)])
    return url, url + ".md", bagian


def kumpulkan(karya):
    catatan = []
    for f in sorted(karya["sumber"].rglob("*.md")):
        rel = f.relative_to(karya["sumber"])
        if rel.stem in LEWATI:
            continue
        url, keluar, bagian = lokasi(rel, karya)
        catatan.append({"file": f, "rel": rel, "stem": rel.stem, "url": url,
                        "keluar": keluar, "bagian": bagian, "judul": bersih(rel.stem)})
    # Cek bentrok URL
    ganda = [u for u, n in Counter(c["url"] for c in catatan).items() if n > 1]
    if ganda:
        sys.exit(f"URL ganda: {ganda}")
    peta = {}
    for c in catatan:
        peta[c["stem"]] = c
        peta.setdefault(bersih(c["stem"]), c)
    return catatan, peta


def href(karya, c, heading=None):
    u = karya["url"] + "/" + (c["url"] + "/" if c["url"] else "")
    h = f"#{jangkar(heading)}" if heading else ""
    return BASEURL + u + h


TAUTAN = re.compile(r"\[\[([^\]|#]+)(?:#([^\]|]+))?(?:\|([^\]]+))?\]\]")


def ubah_tautan(baris, karya, peta, belum):
    def ganti(m):
        target, heading, teks = m.group(1).strip(), m.group(2), m.group(3)
        tampil = (teks or bersih(target)).strip()
        c = peta.get(target) or peta.get(bersih(target))
        if c is None:
            belum[bersih(target)] += 1
            return f'<span class="belum-ada" title="Catatan belum dibuat">{tampil}</span>'
        return f"[{tampil}]({href(karya, c, heading)})"
    return TAUTAN.sub(ganti, baris)


CALLOUT = re.compile(r"^>\s*\[!(\w+)\](-?)\s*(.*)$")


def ubah_callout(baris_list):
    """Ubah blok callout Obsidian menjadi <details>/<div> yang dipahami kramdown."""
    hasil, i = [], 0
    while i < len(baris_list):
        b = baris_list[i]
        m = CALLOUT.match(b)
        if m:
            tipe, lipat, judul = m.group(1).lower(), m.group(2) == "-", m.group(3).strip()
            isi, i = [], i + 1
            while i < len(baris_list) and baris_list[i].startswith(">"):
                if CALLOUT.match(baris_list[i]):
                    break  # callout baru menempel tanpa baris kosong
                isi.append(re.sub(r"^>\s?", "", baris_list[i]))
                i += 1
            if lipat:
                hasil += ["", f'<details class="callout {tipe}" markdown="1">',
                          f"<summary>{judul}</summary>", ""]
            else:
                hasil += ["", f'<div class="callout {tipe}" markdown="1">', ""]
                if judul:
                    hasil += [f'<p class="callout-judul">{judul}</p>', ""]
            # Obsidian menampilkan setiap baris callout terpisah; di kramdown perlu
            # jeda baris paksa (dua spasi) agar kotak data tidak menyatu jadi satu paragraf.
            for j in range(len(isi) - 1):
                kini, lanjut = isi[j], isi[j + 1]
                if kini.strip() and lanjut.strip() and not re.match(r"\s*([-*]|\d+\.)\s", kini):
                    isi[j] = kini.rstrip() + "  "
            hasil += isi
            hasil += ["", "</details>" if lipat else "</div>", ""]
            continue
        if b.startswith("> ⚠️") or b.startswith(">⚠️"):
            teks = re.sub(r"^>\s?", "", b)
            hasil += ["", f'<div class="peringatan-spoiler" markdown="1">', "", teks, "", "</div>", ""]
            i += 1
            continue
        hasil.append(b)
        i += 1
    return hasil


def proses_badan(badan, karya, peta, belum):
    baris = [b for b in badan.split("\n") if not any(s in b for s in BUANG_BARIS)]
    baris = [b.replace("(belum dicatat di klotm)", "(belum dicatat di kamus ini)")
               .replace("tercatat di klotm", "tercatat di kamus ini")
               .replace("klotm", "kamus ini") for b in baris]
    baris = ubah_callout(baris)
    baris = [ubah_tautan(b, karya, peta, belum) for b in baris]
    teks = "\n".join(baris)
    teks = re.sub(r"\n{3,}", "\n\n", teks).strip() + "\n"
    return teks


def tandai_spoiler(badan, karya):
    """Beri peringatan otomatis bila catatan menyebut bab setelah batas spoiler
    tetapi belum punya tanda ⚠️ dari penulisnya."""
    batas = int(re.search(r"\d+", karya["batas"]).group())
    lewat = [int(n) for n in re.findall(r"\bBab (\d+)", badan) if int(n) > batas]
    if (lewat or "Circle of Inevitability" in badan) and "⚠️" not in badan:
        return (f"> ⚠️ Catatan ini menyebut bagian cerita setelah batas spoiler "
                f"({karya['batas']}).\n\n") + badan
    return badan


def beranda(badan, karya):
    pengantar = (
        f"Kamus penggemar *Lord of the Mysteries*, ditulis ulang dalam bahasa Indonesia.\n\n"
        f'<div class="batas-spoiler" markdown="1">\n\n'
        f"**Batas spoiler: {karya['batas']}.** Isi kamus hanya mencakup cerita sampai bab ini. "
        f"Beberapa catatan dewa dan sejarah memuat bocoran dari wiki penggemar; catatan itu "
        f"selalu diberi tanda ⚠️ di bagian atasnya.\n\n</div>\n"
    )
    badan = re.sub(r"^# .*\n", "", badan, count=1, flags=re.M)
    badan = re.sub(r"^Wiki pribadi.*\n", pengantar, badan, count=1, flags=re.M)
    tambahan = (
        "\n## Bagian lain\n"
        f"- [Sejarah Lima Zaman]({BASEURL}{karya['url']}/sejarah/)\n"
        f"- [Jalur Beyonder]({BASEURL}{karya['url']}/jalur/)\n"
        f"- [Persilangan Jalur]({BASEURL}{karya['url']}/persilangan/)\n"
        f"- [Indeks A–Z]({BASEURL}{karya['url']}/indeks/)\n"
        f"- [Sumber]({BASEURL}{karya['url']}/sumber/)\n"
    )
    return badan + tambahan


def tulis(path: Path, judul, permalink, tags, badan, extra=""):
    path.parent.mkdir(parents=True, exist_ok=True)
    fm = ["---", "layout: page", f'title: "{judul}"', f"permalink: {permalink}"]
    if tags:
        fm.append("tags: [" + ", ".join(tags) + "]")
    if extra:
        fm.append(extra)
    fm.append("---")
    path.write_text("\n".join(fm) + "\n\n" + badan, encoding="utf-8")


def jalankan(karya):
    tujuan = karya["tujuan"]
    if tujuan.exists():
        shutil.rmtree(tujuan)
    catatan, peta = kumpulkan(karya)
    belum = Counter()
    for c in catatan:
        tags, badan = pisah_frontmatter(c["file"].read_text(encoding="utf-8"))
        permalink = karya["url"] + "/" + (c["url"] + "/" if c["url"] else "")
        if c["stem"] == "0 - Beranda":
            badan = beranda(badan, karya)
            judul = karya["judul"]
        else:
            judul = c["judul"]
        badan = tandai_spoiler(badan, karya)
        badan = proses_badan(badan, karya, peta, belum)
        badan += f'\n<p class="kembali"><a href="{BASEURL}{karya["url"]}/">← Beranda kamus</a></p>\n'
        tulis(tujuan / c["keluar"], judul, permalink, tags, badan)

    # Halaman daftar per bagian
    for nama_folder, (sbag, judul_bag) in BAGIAN.items():
        isi = [c for c in catatan if c["bagian"] == nama_folder]
        kelompok = {}
        for c in isi:
            sub = c["rel"].parts[1] if len(c["rel"].parts) > 2 else ""
            kelompok.setdefault(bersih(sub), []).append(c)
        baris = []
        for sub in sorted(kelompok, key=lambda s: (s != "", s)):
            if sub:
                baris.append(f"\n## {sub}\n")
            for c in kelompok[sub]:
                baris.append(f"- [{c['judul']}]({href(karya, c)})")
        tulis(tujuan / sbag / "index.md", judul_bag, f"{karya['url']}/{sbag}/", [],
              "\n".join(baris).strip() + "\n")

    # Indeks A–Z
    urut = sorted((c for c in catatan if c["stem"] != "0 - Beranda"), key=lambda c: c["judul"].lower())
    baris, huruf = [], None
    for c in urut:
        h = c["judul"][0].upper()
        if h != huruf:
            huruf = h
            baris.append(f"\n## {h}\n")
        baris.append(f"- [{c['judul']}]({href(karya, c)})")
    tulis(tujuan / "indeks.md", "Indeks A–Z", f"{karya['url']}/indeks/", [], "\n".join(baris).strip() + "\n")

    print(f"{karya['judul']}: {len(catatan)} catatan diubah")
    if belum:
        print("Tautan ke catatan yang belum ada (terbanyak):")
        for nama, n in belum.most_common(10):
            print(f"  {n:3d}  {nama}")
    return len(catatan), belum


if __name__ == "__main__":
    for k in KARYA:
        jalankan(k)
