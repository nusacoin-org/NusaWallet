#!/usr/bin/env python3
"""Build ringan untuk Nusa Wallet PWA (tanpa dependensi, hanya Python 3).

Yang dikerjakan:
  1. Membuat features-index.json dari file features/*.html (meta tag nusa:*),
     setara dengan Features.kt di versi Android.
  2. Mengisi daftar pustaka CDN di sw.js (agar bisa dibuka offline).
  3. Menaikkan PWA_VERSION dan PWA_DATE di index.html (yang tampil di Pengaturan
     > "Versi aplikasi") secara otomatis bila ada file yang berubah.
  4. Memberi VERSION di sw.js berdasarkan hash isi file, sehingga setiap perubahan
     memicu pembaruan service worker ("Versi baru tersedia").

Jalankan dari akar repo:
  python tools/build.py              naik patch (1.0.0 -> 1.0.1) bila ada perubahan
  python tools/build.py --minor      naik minor (1.0.1 -> 1.1.0)
  python tools/build.py --major      naik major (1.1.0 -> 2.0.0)
  python tools/build.py --set 1.4.0  paksa nomor versi tertentu
  python tools/build.py --no-bump    jangan ubah versi/tanggal (hanya sw.js & indeks fitur)
  python tools/build.py --force      naik patch walau tidak ada perubahan

Tanpa perubahan file sejak build terakhir, versi dan tanggal TIDAK berubah
(aman dijalankan berulang). Status build terakhir disimpan di tools/build-state.json.
"""
import argparse, datetime, hashlib, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CORE_FILES = {"shop.html", "login.html", "nusa-card.html"}   # dipakai tab Toko & Dompet, bukan kartu fitur
HEAD_BYTES = 16 * 1024
SKIP_DIRS = {".git", ".github", "tools", "_site", "node_modules"}
SKIP_FILES = {"sw.js", "README.md", ".nojekyll"}

META = re.compile(r"<meta\s[^>]*>", re.I)
NAME = re.compile(r"""name\s*=\s*["']nusa:([a-z-]+)["']""", re.I)
CONTENT = re.compile(r'''content\s*=\s*"([^"]*)"|content\s*=\s*'([^']*)\'''', re.I)
TITLE = re.compile(r"<title[^>]*>(.*?)</title>", re.I | re.S)


def read_feature(path: Path):
    head = path.read_bytes()[:HEAD_BYTES].decode("utf-8", "ignore")
    meta = {}
    for tag in META.findall(head):
        n = NAME.search(tag)
        c = CONTENT.search(tag)
        if n and c:
            meta[n.group(1).lower()] = (c.group(1) or c.group(2) or "").strip()
    m = TITLE.search(head)
    fallback = (m.group(1).strip() if m else "") or re.sub(r"[-_]", " ", path.stem)
    title = meta.get("title", fallback)
    try:
        order = int(meta.get("order", ""))
    except ValueError:
        order = 1000
    return {
        "file": path.name,
        "title": title,
        "titleEn": meta.get("title-en", title),
        "desc": meta.get("desc", ""),
        "descEn": meta.get("desc-en", meta.get("desc", "")),
        "icon": meta.get("icon", "fa-solid fa-puzzle-piece"),
        "_order": order,
    }


def build_features():
    items = []
    for f in sorted((ROOT / "features").glob("*.html")):
        if f.name.startswith("_") or f.name.lower() in CORE_FILES:
            continue
        items.append(read_feature(f))
    items.sort(key=lambda i: (i["_order"], i["title"].lower()))
    for i in items:
        del i["_order"]
    (ROOT / "features-index.json").write_text(
        json.dumps(items, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"features-index.json: {len(items)} fitur")


CDN_RE = re.compile(r"""(?:src|href)\s*=\s*["'](https://(?:cdnjs\.cloudflare\.com|cdn\.tailwindcss\.com|cdn\.jsdelivr\.net|code\.jquery\.com|fonts\.googleapis\.com)(?:/[^"']*)?)["']""", re.I)


def collect_cdn():
    urls = []
    for f in ROOT.rglob("*.html"):
        if SKIP_DIRS & set(f.relative_to(ROOT).parts):
            continue
        for u in CDN_RE.findall(f.read_text(encoding="utf-8", errors="ignore")):
            u = u.replace("&amp;", "&")
            if u not in urls:
                urls.append(u)
    return urls


RELEASE_RE = re.compile(
    r"(const PWA_VERSION = ')([^']*)(';\s*const PWA_DATE = ')([^']*)(';)")
STATE_FILE = ROOT / "tools" / "build-state.json"


def content_hash(neutral=False):
    """Hash isi repo. neutral=True: baris PWA_VERSION/PWA_DATE diabaikan, supaya
    menaikkan versi tidak dianggap sebagai 'perubahan' (menghindari lingkaran)."""
    h = hashlib.sha1()
    for f in sorted(ROOT.rglob("*")):
        rel = f.relative_to(ROOT)
        if not f.is_file() or SKIP_DIRS & set(rel.parts) or f.name in SKIP_FILES:
            continue
        data = f.read_bytes()
        if neutral and str(rel) == "index.html":
            text = data.decode("utf-8", "ignore")
            text = RELEASE_RE.sub(lambda m: m.group(1) + "-" + m.group(3) + "-" + m.group(5), text)
            data = text.encode("utf-8")
        h.update(str(rel).encode())
        h.update(data)
    return h.hexdigest()[:10]


def bump(version, kind):
    m = re.match(r"^(\d+)\.(\d+)\.(\d+)(.*)$", version)
    if not m:
        sys.exit(f"PWA_VERSION '{version}' tidak berformat X.Y.Z[-sufiks]; pakai --set X.Y.Z")
    major, minor, patch, suffix = int(m.group(1)), int(m.group(2)), int(m.group(3)), m.group(4)
    if kind == "major":
        major, minor, patch = major + 1, 0, 0
    elif kind == "minor":
        minor, patch = minor + 1, 0
    else:
        patch += 1
    return f"{major}.{minor}.{patch}{suffix}"


def stamp_release(args):
    idx = ROOT / "index.html"
    s = idx.read_text(encoding="utf-8")
    m = RELEASE_RE.search(s)
    if not m:
        print("index.html: PWA_VERSION/PWA_DATE tidak ditemukan, dilewati")
        return
    old_version, old_date = m.group(2), m.group(4)
    state = {}
    if STATE_FILE.exists():
        try:
            state = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        except ValueError:
            state = {}
    neutral = content_hash(neutral=True)
    changed = neutral != state.get("hash")

    if args.no_bump:
        print(f"Versi tetap v{old_version} ({old_date}) [--no-bump]")
        return
    if args.set:
        version = args.set
    elif args.major or args.minor or args.force or changed:
        version = bump(old_version, "major" if args.major else "minor" if args.minor else "patch")
    else:
        print(f"Tidak ada perubahan sejak build terakhir, versi tetap v{old_version} ({old_date})")
        return

    date = datetime.date.today().isoformat()
    s = RELEASE_RE.sub(lambda mm: mm.group(1) + version + mm.group(3) + date + mm.group(5), s, count=1)
    idx.write_text(s, encoding="utf-8")
    STATE_FILE.write_text(json.dumps({"hash": neutral, "version": version, "date": date}, indent=2) + "\n",
                          encoding="utf-8")
    print(f"index.html: PWA_VERSION {old_version} -> {version}, PWA_DATE {old_date} -> {date}")


def stamp_sw():
    sw = ROOT / "sw.js"
    s = sw.read_text(encoding="utf-8")
    cdn = collect_cdn()
    block = "// @generated:cdn (diisi tools/build.py dari tag <script>/<link> di HTML)\nconst CDN_ASSETS = " + \
        json.dumps(cdn, indent=2) + ";\n// @end"
    s = re.sub(r"// @generated:cdn.*?// @end", lambda m: block, s, flags=re.S)
    version = content_hash()
    s = re.sub(r"const VERSION = '[^']*';", f"const VERSION = '{version}';", s, count=1)
    sw.write_text(s, encoding="utf-8")
    print(f"sw.js: VERSION={version}, {len(cdn)} pustaka CDN")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Build Nusa Wallet PWA")
    ap.add_argument("--major", action="store_true", help="naikkan versi major")
    ap.add_argument("--minor", action="store_true", help="naikkan versi minor")
    ap.add_argument("--set", metavar="X.Y.Z", help="set nomor versi tertentu")
    ap.add_argument("--force", action="store_true", help="naik patch walau tidak ada perubahan")
    ap.add_argument("--no-bump", action="store_true", help="jangan ubah versi/tanggal")
    args = ap.parse_args()
    build_features()
    stamp_release(args)   # harus sebelum stamp_sw: hash sw.js memakai index.html final
    stamp_sw()
    sys.exit(0)
