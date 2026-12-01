#!/usr/bin/env python3
"""Build ringan untuk Nusa Wallet PWA (tanpa dependensi, hanya Python 3).

Yang dikerjakan:
  1. Membuat features-index.json dari file features/*.html (meta tag nusa:*),
     setara dengan Features.kt di versi Android.
  2. Mengisi daftar pustaka CDN di sw.js (agar bisa dibuka offline).
  3. Memberi VERSION di sw.js berdasarkan hash isi file, sehingga setiap perubahan
     memicu pembaruan service worker ("Versi baru tersedia").

Jalankan dari akar repo:  python tools/build.py
"""
import hashlib, json, re, sys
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


def content_hash():
    h = hashlib.sha1()
    for f in sorted(ROOT.rglob("*")):
        rel = f.relative_to(ROOT)
        if not f.is_file() or SKIP_DIRS & set(rel.parts) or f.name in SKIP_FILES:
            continue
        h.update(str(rel).encode())
        h.update(f.read_bytes())
    return h.hexdigest()[:10]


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
    build_features()
    stamp_sw()
    sys.exit(0)
