#!/usr/bin/env python3
"""Generate FB_URLS, EXTRA_LINKS and extra INLINE_LINKS for build.py
from the link audit. Prints proposed dicts + unresolved items for review.
"""
import importlib.util, json, re, sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from audit_links import norm_url  # noqa: E402  (also runs the audit printout)

SITE = "/home/hatch/workspace/katalog-site"
spec = importlib.util.spec_from_file_location("kb", SITE + "/build.py")
kb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kb)

recs = json.load(open("/tmp/link_audit.json"))
missing = [r for r in recs if not r["in_site"]]

GENERIC = {"зоомагазин", "зоомагазини", "фирма", "онлайн", "магазин",
           "магазини", "фирма".replace("а", "а")}

def wset(s):
    return {w for w in kb._norm_word(s or "").split() if w not in GENERIC}

def name_match(a, b):
    """True if the word sets (minus generic words) overlap substantially."""
    wa, wb = wset(a), wset(b)
    if not wa or not wb:
        return False
    return bool(wa & wb) and (wa <= wb or wb <= wa or len(wa & wb) >= 2)

# entries: (sec, name, fb, desc, sub_name)
ITEMS = []
for sec_id, _t, _i, entries in kb.SECTIONS:
    sec = kb.SEC_NUM[sec_id]
    for e in entries:
        ITEMS.append((sec, e["name"], e.get("fb"), e.get("desc"), None))
        for s in e.get("subs", []):
            ITEMS.append((sec, e["name"], None, s.get("desc"), s["name"]))

def find_desc(phrase):
    """Entries whose desc contains phrase (find_phrase_span)."""
    hits = []
    for sec, name, fb, desc, sub in ITEMS:
        if desc and kb.find_phrase_span(desc, phrase):
            hits.append((sec, name, sub))
    return hits

# ---- collect FB records ----
from urllib.parse import urlparse
fb_recs = [r for r in missing if urlparse(r["uri"]).netloc == "www.facebook.com"]
print("=== FB records:", len(fb_recs))
FB_URLS = {}   # entry name -> list of (label, url)
INLINE_ADD = {}  # (sec, entry, sub) -> [(phrase, url)]
UNRESOLVED = []
for r in fb_recs:
    uri, text = r["uri"], r["covered_text"]
    if not text.strip():
        continue  # image link; resolved once the same URL is a row link
    if uri == "https://www.facebook.com/jordan4ovt":
        print("INTRO LINK:", uri, "text:", repr(text))
        continue
    # 1) does it match an entry fb name or entry name?
    matched = None
    for sec, name, fb, desc, sub in ITEMS:
        if sub:
            continue
        if fb and name_match(text, fb):
            matched = name
            break
        if name_match(text, name):
            matched = name
            break
    if matched:
        label = None
        for sec, name, fb, desc, sub in ITEMS:
            if name == matched and not sub:
                label = fb or name
                break
        FB_URLS.setdefault(matched, [])
        # label: use the fb field for the main page; covered text otherwise
        lab = label if name_match(text, label or "") else text
        if (lab, uri) not in FB_URLS[matched]:
            FB_URLS[matched].append((lab, uri))
        continue
    # 2) phrase in some description?
    hits = find_desc(text)
    if len(hits) == 1:
        INLINE_ADD.setdefault(hits[0], []).append((text, uri))
        continue
    UNRESOLVED.append(("fb", r))

print()
print("=== FB_URLS ===")
for k in sorted(FB_URLS):
    print(repr(k), "->", FB_URLS[k])
print()
print("=== INLINE_ADD (fb) ===")
for k in sorted(INLINE_ADD, key=str):
    print(k, "->", INLINE_ADD[k])
print()
print("=== UNRESOLVED fb ===")
for kind, r in UNRESOLVED:
    print(r["page"], repr(r["covered_text"][:60]), r["uri"][:90], "| audit entry:", r["entry"])

# ---- extra row links: papagal / instagram / tiktok / youtube / business.google / specific sites ----
WANT_DOMAINS = {"papagal.bg", "www.instagram.com", "www.tiktok.com",
                "www.youtube.com", "business.google.com"}
EXTRA = {}  # (entry_name, sub_name_or_None) -> [(label, url)]
UNRES2 = []
for r in missing:
    uri = r["uri"]
    dom = urlparse(uri).netloc
    is_extra = dom in WANT_DOMAINS or uri in (
        "https://aquarium-boutique.com/bg",
        "https://zoohrani.com/index.php?route=common/home",
        "https://kuksaqua.com/produkt-kategoriya/vrazka-s-nas/",
        "https://aquarium.bg/proizvodctvo-na-akvariumi-html",
    ) or (dom == "l.facebook.com")
    if not is_extra:
        continue
    text = r["covered_text"]
    # label
    if dom == "papagal.bg":
        label = "Търговски регистър"
    elif dom == "www.instagram.com":
        label = "Instagram"
    elif dom == "l.facebook.com":
        label = "Instagram"
        uri = "https://www.instagram.com/zoohrani_com/"
    elif dom == "www.tiktok.com":
        label = "TikTok"
    elif dom == "www.youtube.com":
        label = "YouTube"
    elif dom == "business.google.com":
        label = "Google"
    elif uri == "https://aquarium-boutique.com/bg":
        label = "Уебсайт"
    elif uri == "https://zoohrani.com/index.php?route=common/home":
        label = "Уебсайт"
    elif uri == "https://kuksaqua.com/produkt-kategoriya/vrazka-s-nas/":
        label = "Уебсайт — Връзка с нас"
    elif uri == "https://aquarium.bg/proizvodctvo-na-akvariumi-html":
        label = "Уебсайт — производство на аквариуми"
    else:
        label = "Връзка"
    # assignment: match covered text to entry/sub names
    target = None
    if text.strip():
        for sec, name, fb, desc, sub in ITEMS:
            if sub and name_match(text, sub):
                target = (name, sub)
                break
            if not sub and name_match(text, name):
                target = (name, None)
                break
    if target is None:
        # manual overrides from verified PDF context
        if "Коко-Ан" in text:
            target = ("Зоомагазин ЛЮСИ / Lusizoo", None)
        elif "АКВА ЗОНА" in text.upper() and "БАЗА" in text.upper():
            target = ("Зоомагазини на „Аква Зона“", "База на фирма „Аква Зона“")
        elif "АКВАЗОНА" in text.upper().replace(" ", ""):
            target = ("Фирма Аквазона", None)
    if target is None:
        UNRES2.append((label, r))
        continue
    EXTRA.setdefault(target, [])
    if (label, uri) not in EXTRA[target]:
        EXTRA[target].append((label, uri))

print()
print("=== EXTRA_LINKS ===")
for k in sorted(EXTRA, key=str):
    print(k, "->", EXTRA[k])
print()
print("=== UNRESOLVED extra ===")
for label, r in UNRES2:
    print(label, "| p.", r["page"], repr(r["covered_text"][:60]), r["uri"][:100], "| audit entry:", r["entry"], "| sub:", r["sub"])

# ---- tel/mailto/drive sanity counts ----
from collections import Counter
other = [r for r in missing if urlparse(r["uri"]).netloc in ("", "drive.google.com")]
print()
print("tel/mailto/drive records (accounted, not rows):", len(other),
      Counter(("drive" if urlparse(r["uri"]).netloc == "drive.google.com"
               else r["uri"].split(":")[0]) for r in other))
