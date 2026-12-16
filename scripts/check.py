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
import build as B  # noqa: E402
import head_diff as HD  # noqa: E402
import extra_pages as EP  # noqa: E402

failures, notes = [], []
XMAS = "https://christmas.milestonechurch.com/"
ANALYTICS_IDS = ["G-TV3RHDH95L", "GTM-TSR4422", "GTM-WWSL285", "GTM-P5CHB9P5", "UA-96093644-1",
                 "176595329586839", "AW-1000227686", "UA-1718923-52"]
ANALYTICS_ID_RE = re.compile(r"\b(?:G-[A-Z0-9]{6,}|GTM-[A-Z0-9]{4,}|UA-\d{4,}-\d+|AW-\d{6,})\b|176595329586839")
ANALYTICS_MARK = re.compile(r"G-[A-Z0-9]{6,}|GTM-|UA-\d|AW-\d|176595329586839|googletagmanager|google-analytics|"
                            r"analytics\.google|connect\.facebook\.net|facebook\.com/tr|doubleclick", re.I)
BLOCK_TOK = re.compile(r"<!--.*?-->|<script\b[^>]*>.*?</script\s*>|<noscript\b[^>]*>.*?</noscript\s*>", re.S | re.I)


def analytics_blocks(h):
    """[(index among script/noscript/comment blocks, verbatim text)] of blocks that carry tracking,
    ignoring the two blocks build.py adds (old-CMS shim, site-search helper)."""
    toks = [m.group(0) for m in BLOCK_TOK.finditer(h)]
    toks = [t for t in toks if "__msCmsBlocked" not in t and "msSiteSearch" not in t]
    return [(i, t) for i, t in enumerate(toks) if ANALYTICS_MARK.search(t)]


SHIM_TEST_JS = r"""
const base = 'https://milestonechurch.com';
globalThis.location = new URL(base + '/visit-milestone/');
globalThis.window = globalThis;
const sent = [], fetched = [];
class FakeXHR extends EventTarget {
  get readyState() { return this._rs || 0; } get status() { return this._st || 0; }
  open(m, u) { this._u = u; this._rs = 1; }
  send() { sent.push(String(this._u)); }
}
globalThis.XMLHttpRequest = FakeXHR;
globalThis.fetch = function (u) { fetched.push(String(u && u.url || u)); return Promise.resolve('real'); };
eval(SHIM);
const BLOCK = ['/monkcms.php', '/monkcms.php?monkPopupNotification', '/monkcms.php?monkPwaConfiguration',
  base + '/monkcms.php?x=1', '/_components/ajax/ajax-campuses.php', '/_components/ajax/events_4/a.php?x=1',
  '//milestonechurch.com/_components/ajax/x.php'];
const PASS = ['https://www.googletagmanager.com/gtm.js?id=GTM-TSR4422', 'https://www.googletagmanager.com/gtag/js?id=G-TV3RHDH95L',
  'https://www.googletagmanager.com/ns.html?id=GTM-WWSL285', 'https://www.google-analytics.com/analytics.js',
  'https://www.google-analytics.com/g/collect?v=2&tid=G-TV3RHDH95L', 'https://region1.google-analytics.com/g/collect',
  'https://analytics.google.com/g/collect?tid=G-TV3RHDH95L', 'https://connect.facebook.net/en_US/fbevents.js',
  'https://www.facebook.com/tr?id=176595329586839&ev=PageView', 'https://stats.g.doubleclick.net/j/collect',
  'https://googleads.g.doubleclick.net/pagead/viewthroughconversion/1000227686/', 'https://my.ekklesia360.com/Clients/monkcms-dev.js',
  'https://www.googletagmanager.com/monkcms.php', 'https://connect.facebook.net/_components/ajax/x',
  'https://doubleclick.net/_components/ajax/x', 'https://www.milestonechurch.com/monkcms.php', 'http://milestonechurch.com/monkcms.php',
  '/monkcms.php.bak', '/monkcms.phpx', '/x/monkcms.php', '/_components/ajax', '/_components/ajaxx/a.php',
  '/x/_components/ajax/a.php', '/?u=/monkcms.php', '/#/monkcms.php', '/_assets/js/main.js', '/', 'http://[bad', ''];
const out = {wrongBlock: [], wrongPass: [], xhr: null, fetchBlocked: null, fetchPassed: null};
for (const u of BLOCK) if (!window.__msCmsBlocked(u)) out.wrongPass.push(u);
for (const u of PASS) if (window.__msCmsBlocked(u)) out.wrongBlock.push(u);
const x = new XMLHttpRequest(); const ev = [];
['readystatechange', 'error', 'loadend'].forEach(t => x.addEventListener(t, () => ev.push(t + ':' + x.readyState + ':' + x.status)));
x.open('GET', '/monkcms.php?monkPopupNotification'); x.send();
const y = new XMLHttpRequest(); y.open('GET', 'https://www.google-analytics.com/analytics.js'); y.send();
Promise.all([fetch('/_components/ajax/ajax-campuses.php'), fetch('https://connect.facebook.net/en_US/fbevents.js'),
             fetch(new Request(base + '/monkcms.php?monkPwaConfiguration'))])
  .then(([a, b, c]) => setTimeout(() => {
    out.xhr = ev; out.sent = sent; out.fetched = fetched;
    out.fetchBlocked = [a.status, c.status]; out.fetchPassed = b;
    console.log(JSON.stringify(out));
  }, 20));
"""


def shim_node_test():
    """Run build.CMS_SHIM_JS under node: exact URL matching, clean XHR/fetch completion."""
    import shutil
    import subprocess
    node = shutil.which("node") or shutil.which("nodejs")
    if not node:
        fail("node not found: cannot run the old-CMS shim test")
        return None
    js = "const SHIM = " + json.dumps(B.CMS_SHIM_JS) + ";\n" + SHIM_TEST_JS
    r = subprocess.run([node, "-"], input=js, capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        fail(f"shim node test crashed: {r.stderr[-400:]}")
        return None
    out = json.loads(r.stdout.strip().splitlines()[-1])
    if out["wrongBlock"]:
        fail(f"shim would block non-CMS URLs: {out['wrongBlock']}")
    if out["wrongPass"]:
        fail(f"shim would let old-CMS URLs through: {out['wrongPass']}")
    if out["xhr"] != ["readystatechange:4:0", "error:4:0", "loadend:4:0"]:
        fail(f"blocked XHR did not complete cleanly: {out['xhr']}")
    if out["sent"] != ["https://www.google-analytics.com/analytics.js"]:
        fail(f"XHR pass-through wrong (sent: {out['sent']})")
    if out["fetchBlocked"] != [204, 204] or out["fetchPassed"] != "real" or \
            out["fetched"] != ["https://connect.facebook.net/en_US/fbevents.js"]:
        fail(f"fetch shim wrong: blocked {out['fetchBlocked']}, passed {out['fetchPassed']}, fetched {out['fetched']}")
    return out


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


def archived_expect(rec):
    """Title / description / robots of an extra page, read from its archived file (archive-extra/)."""
    h = B.read_page(rec) or ""
    m = re.search(r"<title[^>]*>(.*?)</title>", h, re.I | re.S)
    return {"title": m.group(1) if m else None, "meta_description": meta_content(h, "description"),
            "robots": meta_content(h, "robots")}


def main():
    extras = EP.records()
    recs = C.ok_records() + extras  # same as head_diff.records()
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
    # /christmas is a redirect to the subdomain now: no rebuilt page, no assets
    for gone in ("christmas", "_christmas"):
        if os.path.exists(os.path.join(C.SITE, gone)):
            fail(f"site/{gone}/ exists; /christmas/ must be a redirect to {XMAS}, not a page")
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
            if rec.get("extra"):  # extra page: expectations come from its archived file, not sitemap.json
                rec = dict(rec, **archived_expect(rec))
                if rec["title"] is None:
                    fail(f"{p}: extra page's archived file has no <title>")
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

    # 6b. extra pages (scripts/extra_pages.py): archived file inside the repo, built, no redirect on the path
    #     (6. already fails on any redirect source shadowing a built page), not listed as a broken link
    inv_paths = {r["path"] for r in C.load_sitemap() if r["status"] in ("ok", "none")}
    for r in extras:
        p = r["path"]
        if not os.path.abspath(r["html_file"]).startswith(os.path.join(C.REPO, "archive-extra") + os.sep):
            fail(f"extra page {p}: archived file {r['html_file']} is not under archive-extra/ in the repo")
        if not os.path.exists(r["html_file"]):
            fail(f"extra page {p}: archived file {r['repo_html_file']} missing")
        if p not in built:
            fail(f"extra page {p} not built")
        if p in inv_paths:
            fail(f"extra page {p} is also an ok/none record in sitemap.json")
        for a, _, _ in redirects:
            if a.rstrip("/") + "/" == p:
                fail(f"extra page {p} shadowed by redirect source {a}")
        if re.search(r"^\| %s \|" % re.escape(p), broken_md, re.M):
            fail(f"BROKEN-LINKS.md lists extra page {p} as a broken target")
    if sorted(info.get("extra_pages") or []) != sorted(r["path"] for r in extras):
        fail(f".last-build.json extra_pages {info.get('extra_pages')} != scripts/extra_pages.py")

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
    lastmods = {}
    for u in tree.getroot().findall("s:url", ns):
        lm = u.find("s:lastmod", ns)
        lastmods[u.find("s:loc", ns).text] = lm.text if lm is not None else None
        if lm is None or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", lm.text or ""):
            fail(f"bad lastmod for {u.find('s:loc', ns).text}")
    for r in extras:
        loc = C.ORIGIN + r["path"]
        if r["path"] in noindex:
            continue
        if loc not in lastmods:
            fail(f"extra page {r['path']} missing from sitemap.xml")
        elif lastmods[loc] != r["capture_date"]:
            fail(f"extra page {r['path']}: sitemap lastmod {lastmods[loc]} != capture date {r['capture_date']}")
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
    shim_after_charset = shim_at_head = 0
    for p, h in all_html.items():
        if re.search(r"""<div class=["']widget-campuses-load""", h):
            fail(f"{p}: AJAX campus loader (widget-campuses-load) still present")
        if h.count(B.CMS_SHIM_JS) == 1:
            n_shim += 1
            # placement: right after <meta charset> (when it opens <head>), else right after <head>
            mh = re.search(r"<head\b[^>]*>", h, re.I)
            rest = h[mh.end():] if mh else ""
            mc = re.match(r"\s*<meta\s+charset\s*=[^>]*>", rest, re.I)
            after = rest[mc.end():] if mc else rest
            if not after.startswith("\n<script>\n/* Static site: old-CMS endpoints"):
                fail(f"{p}: old-CMS shim is not right after <meta charset>/<head>")
            elif mc:
                shim_after_charset += 1
            else:
                shim_at_head += 1
        else:
            fail(f"{p}: old-CMS request shim missing or not the current version")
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

    shim_out = shim_node_test()

    # 10. analytics ON: built without --strip-analytics; every tracking ID of each archived page present the
    #     same number of times, and every tracking block (script/noscript/commented-out tag) verbatim at the
    #     same position among the page's script/noscript/comment blocks
    if info.get("strip_analytics") is not False:
        fail(f"site/ was built with --strip-analytics={info.get('strip_analytics')!r}; "
             "the committed build must keep analytics")
    id_pages, n_blocks = {}, 0
    for r in recs:
        p = r["path"]
        if p not in built:
            continue
        orig = B.read_page(r)
        if orig is None:
            continue
        bh = open(page_file(p), encoding="utf-8", newline="").read()
        ids = set(ANALYTICS_ID_RE.findall(orig)) | set(ANALYTICS_IDS)
        for i in ids:
            k, got = orig.count(i), bh.count(i)
            if got != k:
                fail(f"{p}: analytics ID {i} appears {got}x in the build, {k}x in the archived page")
            if k:
                id_pages[i] = id_pages.get(i, 0) + 1
        ob, nb = analytics_blocks(orig), analytics_blocks(bh)
        n_blocks += len(ob)
        if ob != nb:
            first_bad = next(((x, y) for x, y in zip(ob, nb) if x != y), "count differs")
            fail(f"{p}: tracking blocks differ from the archived page ({len(ob)} vs {len(nb)}; "
                 f"first: {str(first_bad)[:200]})")

    # 11. /christmas -> christmas.milestonechurch.com (301), not in the sitemap, homepage banner links there
    for src in ("/christmas", "/christmas/"):
        if [src, XMAS, "301"] not in redirects:
            fail(f"redirect {src} -> {XMAS} 301 missing from _redirects")
        if {"source": src, "destination": XMAS, "statusCode": 301} not in vercel["redirects"]:
            fail(f"redirect {src} -> {XMAS} 301 missing from vercel.json")
    if any(loc.rstrip("/") == C.ORIGIN + "/christmas" for loc in locs):
        fail("sitemap.xml lists /christmas/")
    mb = re.search(r'<div id="christmas-banner"[^>]*>(.*?)</div>', built.get("/", ""), re.S)
    if not mb:
        fail("homepage Christmas banner missing")
    else:
        hrefs = re.findall(r'href="([^"]*)"', mb.group(1))
        if not hrefs or any(x != XMAS for x in hrefs):
            fail(f"homepage Christmas banner links {hrefs}, expected only {XMAS}")

    # 12. SEO head fidelity (scripts/head_diff.py): title/meta/link/JSON-LD/H1 identical to the archive
    hd = HD.run()
    hd_bad = {p: d for p, d in hd.items() if d}
    for p, d in sorted(hd_bad.items()):
        fail(f"{p}: head differs from the archived page: {d[0][0]}: {d[0][1][:160]}")
    if len(hd) != len(built):
        fail(f"head_diff compared {len(hd)} pages, {len(built)} built")

    print("== check.py summary ==")
    shim_ok = shim_out is not None and not any("shim" in f for f in failures)
    print(f"old-CMS request shim on {n_shim} pages ({shim_after_charset} right after <meta charset>, "
          f"{shim_at_head} first in <head>); node shim test: "
          + ("ok (URL matching, XHR error completion, fetch 204)" if shim_ok else "FAILED"))
    print(f"campus list static on {', '.join(info.get('campus_list_pages') or [])}")
    print(f"extra pages (scripts/extra_pages.py): " + ", ".join(
        f"{r['path']} ({r['capture_date']}, {r['sources'][0]}, "
        f"{'noindex' if r['path'] in noindex else 'in sitemap'})" for r in extras))
    print(f"pages built: {len(built)} recovered of {len(recs)} expected; 404.html present; "
          f"/christmas/ -> {XMAS} (301)")
    print("analytics IDs, pages carrying each (count equal to the archived page on every page): "
          + ", ".join(f"{i} {n}" for i, n in sorted(id_pages.items(), key=lambda x: -x[1])))
    print(f"tracking blocks verbatim and in place: {n_blocks} on {len(built)} pages")
    print(f"head_diff: {len(hd)} pages compared, {len(hd) - len(hd_bad)} identical, {len(hd_bad)} with differences")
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
