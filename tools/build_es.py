#!/usr/bin/env python3
"""Build es/index.html (Spanish) from index.html (English).

Edit index.html in English, add any new or changed text to i18n/es.json,
then run:  python3 tools/build_es.py

The script fails if visible English text has no Spanish translation, so the
two pages can't silently drift apart.
"""
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://www.gtekit.com"

src = (ROOT / "index.html").read_text(encoding="utf-8")
es = json.loads((ROOT / "i18n" / "es.json").read_text(encoding="utf-8"))
TEXT, PH = es["text"], es["placeholders"]

# Text that is the same in both languages (names, emails, symbols).
SAME = {"GTek IT", "GTek NQ", "ops@gtekit.com", "©", "EN", "ES", "➝", "✉", "↗", "Scripts"}

missing = set()


def norm(s):
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def translate_text(m):
    raw = m.group(2)
    key = norm(raw)
    if not key:
        return m.group(0)
    if key in TEXT:
        lead = raw[: len(raw) - len(raw.lstrip())]
        trail = raw[len(raw.rstrip()):]
        return m.group(1) + lead + html.escape(TEXT[key], quote=False) + trail + m.group(3)
    if key not in SAME and re.search(r"[A-Za-z]{2}", key):
        missing.add(key)
    return m.group(0)


def translate_markup(chunk):
    chunk = re.sub(r"(>)([^<>]+)(<)", translate_text, chunk)

    def ph(m):
        val = html.unescape(m.group(1))
        if val not in PH:
            missing.add("placeholder: " + val)
            return m.group(0)
        return 'placeholder="' + html.escape(PH[val]) + '"'

    return re.sub(r'placeholder="([^"]*)"', ph, chunk)


# Translate everything except <script> and <style> blocks.
parts = re.split(r"(<script\b.*?</script>|<style\b.*?</style>|<head>.*?</head>)", src, flags=re.S)
out = "".join(p if re.match(r"<(script|style|head)\b", p) else translate_markup(p) for p in parts)


def sub1(pattern, repl, text):
    new, n = re.subn(pattern, repl, text, count=1, flags=re.S)
    if n != 1:
        sys.exit("build_es: could not find " + pattern)
    return new


# Page-level settings for the Spanish copy.
out = sub1(r'<html lang="en">', '<html lang="es">', out)
out = sub1(r"<title>.*?</title>", "<title>" + html.escape(es["title"], quote=False) + "</title>", out)
out = sub1(r'(name="description"\s+content=")[^"]*(")', r"\g<1>" + html.escape(es["description"]) + r"\g<2>", out)
out = sub1(r'<link rel="canonical" href="[^"]*" />', '<link rel="canonical" href="' + SITE + '/es/" />', out)
out = sub1(r'<meta property="og:url" content="[^"]*" />', '<meta property="og:url" content="' + SITE + '/es/" />', out)
out = sub1(r'<meta property="og:title" content="[^"]*" />', '<meta property="og:title" content="' + html.escape(es["title"]) + '" />', out)
out = sub1(r'<meta property="og:description" content="[^"]*" />', '<meta property="og:description" content="' + html.escape(es["og_description"]) + '" />', out)
out = sub1(r'<meta property="og:image" content="[^"]*" />', '<meta property="og:image" content="' + SITE + '/og-image-es-v4.jpg" />', out)
out = sub1(r'<meta property="og:image:alt" content="[^"]*" />', '<meta property="og:image:alt" content="' + html.escape(es["og_image_alt"]) + '" />', out)
out = sub1(r'<meta property="og:locale" content="en_US" />\s*<meta property="og:locale:alternate" content="es_US" />',
           '<meta property="og:locale" content="es_US" />\n  <meta property="og:locale:alternate" content="en_US" />', out)
out = sub1(r'aria-label="Network of cloud[^"]*"', 'aria-label="' + html.escape(es["map_label"]) + '"', out)
out = sub1(r'aria-label="Office and remote endpoint[^"]*"', 'aria-label="' + html.escape(es["bento_net_label"]) + '"', out)
out = sub1(r'<a href="/" hreflang="en" lang="en" aria-current="page">EN</a>\s*<a href="/es/" hreflang="es" lang="es">ES</a>',
           '<a href="/" hreflang="en" lang="en">EN</a>\n          <a href="/es/" hreflang="es" lang="es" aria-current="page">ES</a>', out)

if missing:
    print("build_es: these strings have no Spanish translation in i18n/es.json:")
    for m in sorted(missing):
        print("  -", m)
    sys.exit(1)

(ROOT / "es").mkdir(exist_ok=True)
(ROOT / "es" / "index.html").write_text(out, encoding="utf-8")
print("build_es: wrote es/index.html")
