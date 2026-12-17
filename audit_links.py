#!/usr/bin/env python3
"""Audit: every URI link annotation in /tmp/katalog.pdf vs URLs already in the site.

Outputs /tmp/link_audit.json: one record per PDF link with page, uri, covered
text (words under the link rect), assigned entry/sub, and whether the (normalized)
URL already appears in the built index.html.
"""
import fitz, importlib.util, json, re, sys
from urllib.parse import urlparse, parse_qsl, urlencode, urlunparse

SITE = "/home/hatch/workspace/katalog-site"

spec = importlib.util.spec_from_file_location("kb", SITE + "/build.py")
kb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kb)

# ---- entries and subs, with section numbers ----
ENTRIES = []  # (sec_no, entry_name, sub_name_or_None)
for sec_id, _title, _intro, entries in kb.SECTIONS:
    sec_no = kb.SEC_NUM[sec_id]
    for e in entries:
        ENTRIES.append((sec_no, e["name"], None))
        for sub in e.get("subs", []):
            ENTRIES.append((sec_no, e["name"], sub["name"]))

def norm_words(s):
    s = kb._norm_word(s or "")
    return s.split()

# ---- URLs already in the built site ----
import html as _html
html = kb.build()
SITE_HREFS = set(_html.unescape(h) for h in re.findall(r'href="([^"]+)"', html))

DROP_PARAMS = {"utm_source", "utm_medium", "utm_campaign", "utm_term",
               "utm_content", "fbclid", "gclid", "si", "igshid", "hl",
               "locale", "mibextid", "rdid", "sk", "_r", "_t", "igsh",
               "sourceid", "ie", "oe", "sxsrf", "sca_esv", "ei", "oq",
               "gs_lcrp", "source", "ved", "uact", "sclient", "iflsig",
               "exp", "sei", "sa", "udm", "tbm"}
KEEP_PARAMS = {"q", "udm", "place", "ll", "navigate", "id"}

def norm_url(u):
    u = (u or "").strip()
    try:
        p = urlparse(u)
    except Exception:
        return u
    from urllib.parse import unquote
    if p.netloc == "www.google.com" and p.path.startswith("/search"):
        q = [(k, v) for k, v in parse_qsl(p.query, keep_blank_values=True)
             if k in ("q", "udm")]
        q.sort()
        return "google-search:" + urlencode(q)
    q = [(k, v) for k, v in parse_qsl(p.query, keep_blank_values=True)
         if k in KEEP_PARAMS]
    q.sort()
    netloc = p.netloc.lower()
    if netloc.startswith("www."):
        netloc = netloc[4:]
    path = unquote(p.path).rstrip("/") or "/"
    return netloc + path + ("?" + urlencode(q) if q else "")

SITE_NORM = {norm_url(h) for h in SITE_HREFS}

# ---- PDF: link annotations + words per page ----
doc = fitz.open("/tmp/katalog.pdf")
records = []
for pno, page in enumerate(doc):
    words = page.get_text("words")  # x0,y0,x1,y1,word,block,line,word_no
    links = [l for l in page.get_links() if l.get("kind") == 2]
    for l in links:
        r = l["from"]
        covered = []
        for w in words:
            cx, cy = (w[0] + w[2]) / 2, (w[1] + w[3]) / 2
            if r.x0 - 1 <= cx <= r.x1 + 1 and r.y0 - 1 <= cy <= r.y1 + 1:
                covered.append((w[1], w[0], w[4]))
        covered.sort()
        text = " ".join(c[2] for c in covered)
        records.append({
            "page": pno + 1,
            "uri": l.get("uri", ""),
            "rect": [round(r.x0, 1), round(r.y0, 1), round(r.x1, 1), round(r.y1, 1)],
            "covered_text": text,
            "in_site": norm_url(l.get("uri", "")) in SITE_NORM,
        })

# ---- anchors: entry/sub headings in the PDF text ----
# For each page, find word sequences matching an entry/sub name (normalized).
anchors = []  # (page, y, x, sec_no, entry_name, sub_name)
for pno, page in enumerate(doc):
    words = page.get_text("words")
    seq = [kb._norm_word(w[4]) for w in words]
    for sec_no, ename, sname in ENTRIES:
        want = norm_words(sname if sname else ename)
        if not want:
            continue
        for i in range(len(seq) - len(want) + 1):
            if seq[i:i + len(want)] == want:
                w = words[i]
                anchors.append((pno + 1, w[1], w[0], sec_no, ename, sname))
anchors.sort()

def assign(rec):
    # last anchor on same page at/above the link, else last anchor of earlier pages
    best = None
    for a in anchors:
        if a[0] > rec["page"]:
            break
        if a[0] == rec["page"] and a[1] > rec["rect"][1] + 2:
            continue
        best = a
    if best is None:
        return None, None, None
    return best[3], best[4], best[5]

for rec in records:
    sec_no, ename, sname = assign(rec)
    rec["sec"] = sec_no
    rec["entry"] = ename
    rec["sub"] = sname

with open("/tmp/link_audit.json", "w", encoding="utf-8") as f:
    json.dump(records, f, ensure_ascii=False, indent=1)

missing = [r for r in records if not r["in_site"]]
print("total links:", len(records))
print("already in site:", len(records) - len(missing))
print("missing:", len(missing))
from collections import Counter
print("missing by domain:")
for dom, c in Counter(urlparse(r["uri"]).netloc for r in missing).most_common():
    print(" ", dom, c)
print("missing by page:")
for pg, c in sorted(Counter(r["page"] for r in missing).items()):
    print("  page", pg, c)
