#!/usr/bin/env python3
"""Offline checks for the built site/. Exits non-zero on any failure.

    python3 scripts/check.py
"""
import html as htmlmod
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import legacy_redirects as LR  # noqa: E402

failures, notes = [], []


def fail(msg):
    failures.append(msg)


def page_file(path):
    return os.path.join(C.SITE, "index.html") if path == "/" else os.path.join(C.SITE, path.strip("/"), "index.html")


def norm_text(s):
    return re.sub(r"\s+", " ", htmlmod.unescape(s or "")).strip()


def meta_content(h, name):
    for m in re.finditer(r"<meta\b[^>]*>", h, re.I):
        t = m.group(0)
        if re.search(r"""name\s*=\s*["']%s["']""" % re.escape(name), t, re.I):
            c = re.search(r"""content\s*=\s*(?:"([^"]*)"|'([^']*)')""", t, re.I)
            if c:
                return c.group(1) if c.group(1) is not None else c.group(2)
            return ""
    return None


WB_ANY_RE = re.compile(rb"web\.archive\.org", re.I)
WB_FALLBACK_RE = re.compile(rb"https://web\.archive\.org/web/\d{4,14}id_/https://milestonechurch\.com(/[^\"'\s?#),]*)")


def wayback_fallback_ok(data, fp):
    """All web.archive.org occurrences in data must be asset-fallback URLs for assets missing in site/.
    Returns (set of fallback paths, list of problems)."""
    from urllib.parse import unquote
    probs, paths = [], set()
    spans = []
    for m in WB_FALLBACK_RE.finditer(data):
        p = m.group(1).decode("utf-8", "replace")
        spans.append(m.start() + len(b"https://"))
        paths.add(p)
        if not C.is_asset_path(p):
            probs.append(f"Wayback fallback URL for a non-asset path {p}")
        elif os.path.exists(os.path.join(C.SITE, p.lstrip("/"))) or \
                os.path.exists(os.path.join(C.SITE, unquote(p).lstrip("/"))):
            probs.append(f"Wayback fallback URL for {p}, but the asset is present locally")
    for m in WB_ANY_RE.finditer(data):
        if m.start() not in spans:
            ctx = data[max(0, m.start() - 40):m.end() + 60].decode("utf-8", "replace")
            probs.append(f"web.archive.org outside an asset-fallback URL: ...{ctx}...")
    return paths, probs


def main():
    recs = C.ok_records()
    built = {}
    info = {}
    try:
        info = json.load(open(os.path.join(C.REPO, "scripts", ".last-build.json")))
    except (OSError, ValueError):
        pass
    unusable = set(info.get("unusable_redirected") or [])
    # 1. every ok page exists (except captures build.py found unusable; those must redirect, see 6.)
    for r in recs:
        f = page_file(r["path"])
        if not os.path.exists(f):
            if r["path"] in unusable:
                notes.append(f"{r['path']}: archived capture unusable; redirected instead of built")
                continue
            fail(f"missing page file for {r['path']}")
            continue
        built[r["path"]] = open(f, encoding="utf-8").read()
    xmas = os.path.join(C.SITE, "christmas", "index.html")
    if not os.path.exists(xmas):
        fail("missing /christmas/")
    else:
        built["/christmas/"] = open(xmas, encoding="utf-8").read()
    if not os.path.exists(os.path.join(C.SITE, "404.html")):
        fail("missing 404.html")

    # 2. title / description, 3. canonical, robots
    noindex = set()
    by_path = {r["path"]: r for r in recs}
    for p, h in built.items():
        m = re.search(r"<title[^>]*>(.*?)</title>", h, re.I | re.S)
        title = norm_text(m.group(1)) if m else None
        if p in by_path:
            rec = by_path[p]
            if rec.get("title") is None:
                notes.append(f"{p}: sitemap.json has no title (built page title: {title!r})")
            elif title != norm_text(rec["title"]):
                fail(f"{p}: title {title!r} != sitemap {rec['title']!r}")
            desc = meta_content(h, "description")
            exp = rec.get("meta_description")
            if exp is None:
                if desc:
                    notes.append(f"{p}: sitemap.json has no meta description (built page has one)")
            elif norm_text(desc) != norm_text(exp):
                fail(f"{p}: meta description differs from sitemap.json")
            was_noindex = bool(rec.get("robots") and "noindex" in rec["robots"].lower())
            rob = meta_content(h, "robots")
            is_ni = bool(rob and "noindex" in rob.lower())
            if was_noindex != is_ni:
                fail(f"{p}: robots noindex changed (was {rec.get('robots')!r}, now {rob!r})")
            if is_ni:
                noindex.add(p)
        cans = re.findall(r"""<link\b[^>]*rel\s*=\s*["']?canonical["']?[^>]*>""", h, re.I)
        if len(cans) != 1:
            fail(f"{p}: {len(cans)} canonical tags")
        else:
            href = re.search(r"""href\s*=\s*["']([^"']*)""", cans[0])
            if not href or href.group(1) != C.ORIGIN + p:
                fail(f"{p}: canonical {href.group(1) if href else None!r} != {C.ORIGIN + p}")

    # 4. web.archive.org only in asset-fallback URLs for assets missing locally,
    # 5. no absolute self links in href/src
    abs_re = re.compile(r"""\s(?:href|src)\s*=\s*["']?(?:https?:)?//(?:www\.)?milestonechurch\.com(?![\w.-])""", re.I)
    wb_hits = []
    fallback_paths = set()
    for root, _, files in os.walk(C.SITE):
        for fn in files:
            fp = os.path.join(root, fn)
            try:
                data = open(fp, "rb").read()
            except OSError:
                continue
            if b"web.archive.org" in data.lower():
                paths, probs = wayback_fallback_ok(data, fp)
                fallback_paths |= paths
                wb_hits += [f"{os.path.relpath(fp, C.SITE)}: {p}" for p in probs[:3]]
            if fn.endswith(".html"):
                txt = data.decode("utf-8", "replace")
                for m in abs_re.finditer(txt):
                    tag_start = txt.rfind("<", 0, m.start())
                    tag = txt[tag_start:txt.find(">", m.end()) + 1]
                    if re.search(r"rel\s*=\s*[\"']?canonical", tag, re.I) or "og:url" in tag:
                        continue
                    fail(f"absolute milestonechurch.com href/src in {os.path.relpath(fp, C.SITE)}: {tag[:120]}")
    for w in wb_hits:
        fail(f"web.archive.org problem in site/{w}")

    # 6. redirects: internal targets are built pages; external targets only for the known legacy
    #    redirects in scripts/legacy_redirects.py; no source shadows a built page; every known legacy
    #    redirect is present with its listed destination
    live = set(built)
    known = dict(LR.lines())
    redirects = []
    with open(os.path.join(C.SITE, "_redirects")) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split()
            if len(parts) != 3 or parts[2] != "301":
                fail(f"bad _redirects line: {line}")
                continue
            redirects.append(parts)
            src, tgt = parts[0], parts[1]
            if LR.is_external(tgt) or "://" in tgt or tgt.startswith("//"):
                if known.get(src) != tgt:
                    fail(f"redirect {src} -> {tgt}: external target not in scripts/legacy_redirects.py")
            elif tgt not in live:
                fail(f"redirect {src} -> {tgt}: target is not a built page")
            if src in live or (src != "/" and src + "/" in live):
                fail(f"redirect source {src} shadows a built page")
    srcs_seen = [a for a, _, _ in redirects]
    for dup in sorted({a for a in srcs_seen if srcs_seen.count(a) > 1}):
        fail(f"redirect source {dup} listed more than once")
    have = {(a, b) for a, b, _ in redirects}
    for src, tgt in known.items():
        if (src, tgt) not in have:
            fail(f"known legacy redirect {src} -> {tgt} missing from _redirects")
    if len(redirects) >= 2000:
        fail(f"{len(redirects)} redirects >= Cloudflare limit 2000")
    vercel = json.load(open(os.path.join(C.REPO, "vercel.json")))
    vr = {(r["source"], r["destination"], r["statusCode"]) for r in vercel["redirects"]}
    if vr != {(a, b, 301) for a, b, _ in redirects}:
        fail("vercel.json redirects differ from site/_redirects")
    missing_paths = {r["path"] for r in C.none_records()} | {p for p in unusable if p not in live}
    covered = {a for a, _, _ in redirects}
    missing_md = open(os.path.join(C.REPO, "MISSING.md"), encoding="utf-8").read()
    for p in unusable:
        if p not in live and f"| {p} |" not in missing_md:
            fail(f"unusable page {p} not listed in MISSING.md")
    for p in missing_paths:
        if p not in covered:
            fail(f"missing path {p} has no redirect")
    for src, _, _ in LR.LEGACY_REDIRECTS:
        if f"| {src} |" in missing_md:
            fail(f"known legacy redirect {src} listed in MISSING.md (it was not a missing page)")
    broken_md = open(os.path.join(C.REPO, "BROKEN-LINKS.md"), encoding="utf-8").read()
    for src in covered:
        norm = src if src.endswith("/") else src + "/"
        if f"| {norm} |" in broken_md:
            fail(f"BROKEN-LINKS.md lists {norm}, which is a redirect source")

    # 7. sitemap == indexable built pages
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    tree = ET.parse(os.path.join(C.SITE, "sitemap.xml"))
    locs = [u.find("s:loc", ns).text for u in tree.getroot().findall("s:url", ns)]
    expected = {C.ORIGIN + p for p in live - noindex}
    if set(locs) != expected or len(locs) != len(set(locs)):
        extra = set(locs) - expected
        miss = expected - set(locs)
        fail(f"sitemap mismatch: extra {sorted(extra)[:5]} missing {sorted(miss)[:5]}")
    for p in noindex:
        if C.ORIGIN + p in locs:
            fail(f"noindex page {p} in sitemap")
    for u in tree.getroot().findall("s:url", ns):
        lm = u.find("s:lastmod", ns)
        if lm is None or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", lm.text or ""):
            fail(f"bad lastmod for {u.find('s:loc', ns).text}")
    robots = open(os.path.join(C.SITE, "robots.txt")).read()
    if robots != "User-agent: *\nAllow: /\n\nSitemap: https://milestonechurch.com/sitemap.xml\n":
        fail("robots.txt content differs from spec")

    # 8. every /_assets/ (and other same-origin asset) ref exists or is listed in ASSETS-MISSING.md
    listed = set()
    am = os.path.join(C.REPO, "ASSETS-MISSING.md")
    if os.path.exists(am):
        for line in open(am, encoding="utf-8"):
            m = re.match(r"\|\s*(/\S+)\s*\|", line)
            if m:
                listed.add(m.group(1))
    from bs4 import BeautifulSoup
    present = missing = 0
    refs = set()
    all_html = dict(built)
    all_html["/404.html"] = open(os.path.join(C.SITE, "404.html"), encoding="utf-8").read()
    for p, h in all_html.items():
        refs |= C.asset_paths_in_html(BeautifulSoup(h, "lxml"))
    # recursive: CSS in site/
    for root, _, files in os.walk(C.SITE):
        for fn in files:
            if fn.endswith(".css"):
                fp = os.path.join(root, fn)
                rel = "/" + os.path.relpath(fp, C.SITE).replace(os.sep, "/")
                refs |= C.css_refs(open(fp, encoding="utf-8", errors="replace").read(), rel)
    for a in sorted(refs):
        if os.path.exists(os.path.join(C.SITE, a.lstrip("/"))):
            present += 1
        else:
            missing += 1
            if a not in listed:
                fail(f"asset {a} neither in site/, a Wayback fallback URL, nor in ASSETS-MISSING.md")

    # 9. old-CMS runtime calls: no AJAX campus loader left, shim on every archived page, theme JS
    #    getScript targets local or Wayback fallback, no http:// embeds on https-capable hosts
    n_shim = 0
    https_hosts = re.compile(r"player\.vimeo\.com|(?:www\.)?vimeo\.com|s7\.addthis\.com|(?:www\.)?youtube\.com|"
                             r"cdn\.monkplatform\.com|[\w.-]+\.rackcdn\.com|maps\.google\.com", re.I)
    embed_http = re.compile(r"<(?:script|img|iframe|source|embed|video|audio)\b[^>]*?\s(?:src|srcset|data-src|poster)\s*=\s*"
                            r"[\"']?http://([\w.-]+)", re.I | re.S)
    for p, h in all_html.items():
        if p == "/christmas/":
            continue
        if re.search(r"""<div class=["']widget-campuses-load""", h):
            fail(f"{p}: AJAX campus loader (widget-campuses-load) still present")
        if "/monkcms.php'" in h and "__msDead" in h:
            n_shim += 1
        else:
            fail(f"{p}: old-CMS request shim missing")
        for m in embed_http.finditer(h):
            if https_hosts.fullmatch(m.group(1)):
                fail(f"{p}: http:// embedded resource on https host {m.group(1)}")
    for root, _, files in os.walk(os.path.join(C.SITE, "_assets", "js")):
        for fn in files:
            if fn.endswith(".js"):
                txt = open(os.path.join(root, fn), encoding="utf-8", errors="replace").read()
                for m in re.finditer(r"""\$\.getScript\(\s*['"](/[^'"]+)['"]""", txt):
                    if not os.path.exists(os.path.join(C.SITE, m.group(1).lstrip("/"))):
                        fail(f"{fn}: $.getScript({m.group(1)}) not in site/ and not rewritten to Wayback")

    print("== check.py summary ==")
    print(f"old-CMS request shim on {n_shim} pages; campus list static on {', '.join(info.get('campus_list_pages') or [])}")
    print(f"pages built: {len(built) - 1} recovered (+ /christmas/) of {len(recs)} expected; 404.html present")
    print(f"noindex pages: {len(noindex)} ({', '.join(sorted(noindex))})")
    print(f"redirect lines: {len(redirects)} covering {len(missing_paths)} missing paths + "
          f"{len(LR.LEGACY_REDIRECTS)} known legacy paths ({len(known)} lines: "
          + ", ".join(f"{a} -> {b}" for a, b in known.items()) + ")")
    print(f"sitemap entries: {len(locs)}")
    print(f"assets referenced by local path: {len(refs)}; present: {present}; missing: {missing} "
          f"(listed in ASSETS-MISSING.md: {len(listed)})")
    print(f"assets served from Wayback fallback URLs: {len(fallback_paths)}")
    if unusable:
        print(f"unusable captures redirected: {', '.join(sorted(unusable))}")
    print(f"built with --strip-analytics: {info.get('strip_analytics')}")
    for n in notes:
        print("note:", n)
    if failures:
        print(f"\nFAILED: {len(failures)} problem(s)")
        for f in failures[:80]:
            print("  -", f)
        if len(failures) > 80:
            print(f"  ... and {len(failures) - 80} more")
        sys.exit(1)
    print("\nALL CHECKS PASSED")


if __name__ == "__main__":
    main()
