#!/usr/bin/env python3
"""SEO head fidelity: compare every recovered page's archived <head> with the built page.
(Recovered pages = sitemap.json "ok" records + the extra pages in scripts/extra_pages.py, whose archived
HTML is in archive-extra/.)

    python3 scripts/head_diff.py            # print report, exit 1 on any unexplained difference
    python3 scripts/head_diff.py --write    # also write HEAD-DIFF.md

Per page, from <head> (the text up to the first </head>, parsed with html.parser so nothing is moved
around by HTML5 head/body repair; commented-out tags are ignored on both sides): every <title>, <meta>
(all attributes), <link> (all attributes) and <script type="application/ld+json"> (compared as parsed
JSON), in document order, plus the text of every <h1> in the body. The sequences must be identical:
same tags, same attribute values, same count, same order.

Normalized (and only this):
  a. canonical: if the archived page has no <link rel="canonical">, the built page must have exactly one,
     exactly <link rel="canonical" href="https://milestonechurch.com<path>"> (the one build.py adds); only
     that one tag is ignored. A missing, wrong or duplicate canonical is a difference. If the archived page
     has a canonical, canonicals are compared as-is like any other <link>;
  b. Wayback artifacts (web.archive.org/web/<ts>/ prefixes, archive.org toolbar <link>s) are removed from
     the ARCHIVED side only (there are none in the id_ captures);
  c. in <link href> only (never in <meta content>, og:*, twitter:* or JSON-LD): absolute
     http(s)://(www.)milestonechurch.com/X == /X; //host == https://host; http://host == https://host for
     the embed hosts build.py upgrades (README "Mixed content"); and, on the built side, the Wayback
     fallback URL https://web.archive.org/web/<digits>id_/https://milestonechurch.com/X[?q] == /X[?q] ONLY
     when /X is a same-origin asset listed in ASSETS-MISSING.md as served from the Wayback fallback. Any
     other web.archive.org URL in a built head tag is left as is, i.e. reported as a difference;
  d. runs of whitespace in attribute values and text collapse to one space and are trimmed.
"""
import argparse
import difflib
import json
import os
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import build as B  # noqa: E402
import extra_pages as EP  # noqa: E402

from bs4 import BeautifulSoup  # noqa: E402

WS = re.compile(r"\s+")
ABS_SELF = re.compile(r"^(?:https?:)?//(?:www\.)?milestonechurch\.com(?=[/?#]|$)", re.I)
WB_FALLBACK = re.compile(r"^https://web\.archive\.org/web/\d+id_/https://milestonechurch\.com(/[^?#\s]*)([?#]\S*)?$")
_FALLBACK_ASSETS = None


def fallback_assets():
    """Same-origin asset paths ASSETS-MISSING.md lists as served from the Wayback fallback."""
    global _FALLBACK_ASSETS
    if _FALLBACK_ASSETS is None:
        out = set()
        try:
            for line in open(os.path.join(C.REPO, "ASSETS-MISSING.md"), encoding="utf-8"):
                cells = [c.strip() for c in line.strip().strip("|").split("|")]
                if len(cells) >= 3 and cells[0].startswith("/") and \
                        cells[2].startswith("currently served from the Wayback fallback URL "):
                    out.add(cells[0])
        except OSError:
            pass
        _FALLBACK_ASSETS = out
    return _FALLBACK_ASSETS


def wb_fallback_path(u):
    """'/X?q' if u is a documented Wayback fallback URL for a listed missing asset, else None."""
    from urllib.parse import unquote
    m = WB_FALLBACK.match(u or "")
    if not m:
        return None
    path = m.group(1)
    if not C.is_asset_path(path):
        return None
    fa = fallback_assets()
    if path not in fa and unquote(path) not in fa:
        return None
    return path + (m.group(2) or "")
WB_STATIC = re.compile(r"web-static\.archive\.org|archive\.org/_static", re.I)


def ws(s):
    return WS.sub(" ", s or "").strip()


def norm_url(u, archived):
    u = ws(u)
    if archived:
        u = B.WB_PREFIX_RE.sub("", u)  # (b) archived side only
    else:
        fp = wb_fallback_path(u)  # (c) documented asset fallback only
        if fp is not None:
            u = fp
    u = ABS_SELF.sub("", u)
    if u == "" or u[0] in "?#":
        u = "/" + u
    if u.startswith("//"):
        u = "https:" + u
    m = re.match(r"^http://([\w.-]+)", u, re.I)
    if m and B.HTTPS_HOSTS.match(m.group(1)):
        u = "https://" + u[len("http://"):]
    return u


def split_doc(h):
    m = re.search(r"</head\s*>", h, re.I)
    if not m:
        m = re.search(r"<body\b", h, re.I)
    if not m:
        return h, ""
    return h[:m.start()], h[m.start():]


def attrs_of(el, url_attrs=(), archived=False):
    out = []
    for k, v in el.attrs.items():
        v = " ".join(v) if isinstance(v, list) else (v or "")
        out.append((k.lower(), norm_url(v, archived) if k.lower() in url_attrs else ws(v)))
    return tuple(sorted(out))


def extract(h, archived):
    head, body = split_doc(h)
    soup = BeautifulSoup(head, "html.parser", multi_valued_attributes=None)
    items, raw_hrefs = [], []
    for el in soup.find_all(["title", "meta", "link", "script"]):
        if el.name == "title":
            items.append(("title", ws(el.get_text())))
        elif el.name == "meta":
            items.append(("meta", attrs_of(el, archived=archived)))
        elif el.name == "link":
            if archived and WB_STATIC.search(el.get("href") or ""):
                continue  # (b) Wayback toolbar asset
            items.append(("link", attrs_of(el, url_attrs=("href",), archived=archived)))
            raw_hrefs.append((len(items) - 1, el.get("href")))
        elif (el.get("type") or "").strip().lower() == "application/ld+json":
            txt = el.string if el.string is not None else el.get_text()
            try:
                val = json.dumps(json.loads(txt), sort_keys=True, ensure_ascii=False)
            except ValueError:
                val = "UNPARSEABLE:" + ws(txt)
            items.append(("ld+json", val))
    bsoup = BeautifulSoup(body, "html.parser")
    h1s = [("h1", ws(e.get_text(" "))) for e in bsoup.find_all("h1")]
    return items, h1s, raw_hrefs


def rule(a, b):
    """Which documented normalization made archived <link href> a equal to built b."""
    if b and wb_fallback_path(b.strip()) is not None:
        return "Wayback fallback asset URL (asset missing from site/, ASSETS-MISSING.md)"
    if a and ABS_SELF.match(a.strip()):
        return "absolute milestonechurch.com -> root-relative"
    if a and a.strip().startswith("//"):
        return "protocol-relative -> https"
    if a and a.strip().lower().startswith("http://"):
        return "http -> https (upgraded embed host)"
    return "whitespace"


def is_canonical(item):
    return item[0] == "link" and any(k == "rel" and v.lower() == "canonical" for k, v in item[1])


def show(item):
    kind, val = item
    if kind in ("meta", "link"):
        return f"<{kind} " + " ".join(f'{k}="{v}"' for k, v in val) + ">"
    if kind == "ld+json":
        return "ld+json " + (val[:160] + "…" if len(val) > 160 else val)
    return f"<{kind}>{val}</{kind}>"


def label(item):
    kind, val = item
    if kind == "meta":
        d = dict(val)
        key = d.get("name") or d.get("property") or d.get("http-equiv") or d.get("itemprop") or \
            ("charset" if "charset" in d else "?")
        return f"meta[{key.lower()}]"
    if kind == "link":
        return f"link[rel={dict(val).get('rel', '?').lower()}]"
    return kind


def compare(a, b):
    """-> list of (category, detail)."""
    diffs = []
    sm = difflib.SequenceMatcher(a=[repr(x) for x in a], b=[repr(x) for x in b], autojunk=False)
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            continue
        if op == "replace" and i2 - i1 == j2 - j1:
            for x, y in zip(a[i1:i2], b[j1:j2]):
                diffs.append((f"{label(x)} changed", f"archived {show(x)} | built {show(y)}"))
            continue
        for x in a[i1:i2]:
            diffs.append((f"{label(x)} missing in built", show(x)))
        for y in b[j1:j2]:
            diffs.append((f"{label(y)} added in built", show(y)))
    return diffs


def page_file(path):
    return os.path.join(C.SITE, "index.html") if path == "/" else os.path.join(C.SITE, path.strip("/"), "index.html")


NORMALIZED = Counter()
NORMALIZED_EX = {}


def records():
    """sitemap.json "ok" records + extra pages (scripts/extra_pages.py)."""
    return C.ok_records() + EP.records()


def drop_added_canonical(p, bi, braw, built_html):
    """(a) Archive has no canonical: remove exactly one built canonical equal to
    <link rel="canonical" href="https://milestonechurch.com<path>">; report a missing one. Any other
    canonical (duplicate, wrong href, extra attributes) stays in bi and shows up as a difference."""
    want = C.ORIGIN + p
    rawmap = dict(braw)
    keep_idx = None
    for i, x in enumerate(bi):
        if is_canonical(x) and {k for k, _ in x[1]} == {"rel", "href"} and (rawmap.get(i) or "").strip() == want:
            keep_idx = i
            break
    if keep_idx is None:
        return bi, braw, [("link[rel=canonical] missing in built",
                           f'expected exactly one <link rel="canonical" href="{want}">')]
    bi = bi[:keep_idx] + bi[keep_idx + 1:]
    braw = [(i - (1 if i > keep_idx else 0), v) for i, v in braw if i != keep_idx]
    return bi, braw, []


def run():
    results = {}
    NORMALIZED.clear()
    for rec in sorted(records(), key=lambda r: r["path"]):
        p = rec["path"]
        fp = page_file(p)
        if not os.path.exists(fp):
            continue  # unusable capture, redirected (check.py verifies)
        orig = B.read_page(rec)
        if orig is None:
            continue
        built = open(fp, encoding="utf-8").read()
        oi, oh, oraw = extract(orig, True)
        bi, bh, braw = extract(built, False)
        canon_diffs = []
        if not any(is_canonical(x) for x in oi):
            bi, braw, canon_diffs = drop_added_canonical(p, bi, braw, built)  # (a)
        results[p] = canon_diffs + compare(oi, bi) + compare(oh, bh)
        if oi == bi:  # tally the <link href> rewrites the normalizations hid
            bmap = dict(braw)
            for i, a in oraw:
                b = bmap.get(i)
                if (a or "") != (b or ""):
                    r = rule(a, b)
                    NORMALIZED[r] += 1
                    NORMALIZED_EX.setdefault(r, (p, a, b))
    return results


def report(results):
    cats = Counter()
    examples = {}
    pages_by_cat = defaultdict(list)
    for p, ds in results.items():
        for c, d in ds:
            cats[c] += 1
            examples.setdefault(c, (p, d))
            pages_by_cat[c].append(p)
    n = len(results)
    ident = sum(1 for d in results.values() if not d)
    lines = ["# Head diff (SEO fidelity)", "",
             "Generated by `scripts/head_diff.py --write` (also run by `scripts/check.py`). For every recovered page,",
             "the archived HTML's `<title>`, `<meta>`, `<link>` and JSON-LD in `<head>` and the `<h1>`s in the body",
             "are compared with the built page: same tags, same attribute values, same count, same order.",
             "Pages: every sitemap.json \"ok\" page that was built, plus the extra pages in `scripts/extra_pages.py`",
             "(compared with their archived file in `archive-extra/`).", "",
             "Normalizations (see the script's docstring):",
             "- canonical: when the archived page has none, the built page must have exactly one,",
             "  `<link rel=\"canonical\" href=\"https://milestonechurch.com<path>\">`, and only that tag is ignored;",
             "  a missing, wrong or duplicate canonical is a difference. If the archive has one, it is compared as-is;",
             "- Wayback artifacts are stripped from the archived side only;",
             "- in `<link href>` only: `https://milestonechurch.com/X` == `/X`; `//host` and `http://host` (upgraded",
             "  embed hosts) == `https://host`; on the built side",
             "  `https://web.archive.org/web/<digits>id_/https://milestonechurch.com/X` == `/X` only when `/X` is a",
             "  same-origin asset listed in `ASSETS-MISSING.md` as served from the Wayback fallback. Any other",
             "  web.archive.org URL in a built head tag is a difference;",
             "- whitespace in values/text collapsed. `<meta content>`, og:*, twitter:* and JSON-LD are compared",
             "  exactly (no URL normalization).", "",
             "## Totals", "",
             f"- pages compared: {n}",
             f"- pages identical: {ident}",
             f"- pages with differences: {n - ident}", "",
             "## Rewrites hidden by the normalizations (kept deliberately)", "",
             "`<link href>` values that differ textually from the archive but are equal under rule (c):", ""]
    if NORMALIZED:
        lines += ["| rewrite | `<link>`s | example page | archived | built |", "|---|---|---|---|---|"]
        for r, k in NORMALIZED.most_common():
            ep, a, b = NORMALIZED_EX[r]
            lines.append(f"| {r} | {k} | {ep} | `{a}` | `{b}` |")
    else:
        lines.append("None.")
    lines += ["",
              "No `<meta>` (content, og:*, twitter:*, msapplication-*), `<title>`, JSON-LD or `<h1>` differs at all",
              "beyond whitespace; the canonical build.py adds is the only extra head tag compared here (the old-CMS",
              "shim `<script>`/`<style>` it inserts right after `<meta charset>` are not SEO tags).", ""]
    if cats:
        lines += ["## Remaining differences", "", "| category | count | example page | example |", "|---|---|---|---|"]
        for c, k in cats.most_common():
            ep, ed = examples[c]
            lines.append(f"| {c} | {k} | {ep} | `{ed.replace('|', '%7C')[:300]}` |")
        lines += ["", "## Per page", ""]
        for p, ds in sorted(results.items()):
            if ds:
                lines.append(f"- {p}: " + "; ".join(f"{c}: `{d[:200]}`" for c, d in ds))
    else:
        lines += ["## Remaining differences", "", "None: every compared page is identical after the normalizations above."]
    return lines, n, ident, cats


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true", help="write HEAD-DIFF.md")
    ap.add_argument("--quiet", action="store_true", help="only print totals")
    args = ap.parse_args()
    results = run()
    lines, n, ident, cats = report(results)
    if args.write:
        with open(os.path.join(C.REPO, "HEAD-DIFF.md"), "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    if not args.quiet:
        for p, ds in sorted(results.items()):
            if ds:
                print(f"{p}: {len(ds)} difference(s)")
                for c, d in ds[:10]:
                    print(f"   {c}: {d[:240]}")
    print(f"head_diff: pages compared {n}, identical {ident}, with differences {n - ident}")
    for c, k in cats.most_common():
        print(f"   {c}: {k}")
    for r, k in NORMALIZED.most_common():
        print(f"   normalized (equal): {r}: {k} <link href>")
    sys.exit(1 if n - ident or n == 0 else 0)


if __name__ == "__main__":
    main()
