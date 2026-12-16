#!/usr/bin/env python3
"""Build the static site/ from the archived milestonechurch.com HTML.

One command regenerates everything in site/ plus the report files:
    python3 scripts/build.py [--strip-analytics]

--strip-analytics  (off by default) remove Google Tag Manager, gtag/Google Analytics and the Facebook
                   pixel (scripts and their <noscript> beacons). Only for throwaway previews; the
                   committed site/ is built WITHOUT it (every page keeps its original tracking tags).

Inputs (read-only, under the parent directory, override with MILESTONE_SRC):
    sitemap.json, archive/html/*.html,
    asset-cache/files/ (filled by scripts/fetch_assets.py)
Known legacy redirects (verified destinations): scripts/legacy_redirects.py
Extra pages (not in sitemap.json's "ok" set, raw HTML in archive-extra/): scripts/extra_pages.py
Outputs (in the repo): site/, vercel.json, MISSING.md, FORMS.md, DYNAMIC.md, BROKEN-LINKS.md, ASSETS-MISSING.md
"""
import argparse
import html as htmlmod
import json
import os
import re
import shutil
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import legacy_redirects as LR  # noqa: E402
import extra_pages as EP  # noqa: E402

CONTACT_NOTE = ('<p class="form-unavailable">This form is temporarily unavailable. Please email '
                '<a href="mailto:info@milestonechurch.com">info@milestonechurch.com</a>.</p>')
F1_LOGIN_URL = "https://mcdfwtx.infellowship.com/UserLogin"
CHRISTMAS_SUB = "https://christmas.milestonechurch.com/"

# ---------------------------------------------------------------- Wayback artifacts
WB_PREFIX_RE = re.compile(r"(?:https?:)?//web\.archive\.org/web/\d+[a-z_]*/", re.I)
WB_TOOLBAR_RE = re.compile(r"<!--\s*BEGIN WAYBACK TOOLBAR INSERT\s*-->.*?<!--\s*END WAYBACK TOOLBAR INSERT\s*-->", re.S | re.I)
WB_COMMENT_RE = re.compile(r"<!--\s*(?:FILE ARCHIVED ON|playback timings).*?-->", re.S | re.I)
WB_SCRIPT_RE = re.compile(
    r"<script\b[^>]*>(?:(?!</script>).)*?(?:wombat|__wm\.|archive\.org/_static|web-static\.archive\.org)(?:(?!</script>).)*?</script>|"
    r"<script\b[^>]*src=[\"'][^\"']*(?:archive\.org|wombat)[^\"']*[\"'][^>]*>\s*</script>|"
    r"<link\b[^>]*href=[\"'][^\"']*(?:web-static\.archive\.org|archive\.org/_static)[^\"']*[\"'][^>]*>",
    re.S | re.I)


def strip_wayback(h):
    h = WB_TOOLBAR_RE.sub("", h)
    h = WB_COMMENT_RE.sub("", h)
    h = WB_SCRIPT_RE.sub("", h)
    h = WB_PREFIX_RE.sub("", h)
    return h


# ---------------------------------------------------------------- analytics
SCRIPT_RE = re.compile(r"<script\b([^>]*)>(.*?)</script>", re.S | re.I)
NOSCRIPT_RE = re.compile(r"<noscript\b[^>]*>(.*?)</noscript>", re.S | re.I)
ANALYTICS_SRC = re.compile(r"googletagmanager\.com|google-analytics\.com|connect\.facebook\.net|"
                           r"facebook\.com/tr|static\.hotjar\.com|clarity\.ms", re.I)
ANALYTICS_INLINE = re.compile(r"GoogleAnalyticsObject|googletagmanager\.com/gtm\.js|gtag\(\s*['\"]config['\"]|"
                              r"gtag\(\s*['\"]js['\"]|fbq\(\s*['\"]init['\"]|connect\.facebook\.net|_gaq\.push", re.I)


def strip_analytics(h, removed):
    def s(m):
        attrs, body = m.group(1), m.group(2)
        if "ld+json" in attrs.lower():
            return m.group(0)
        if ANALYTICS_SRC.search(attrs) or ANALYTICS_INLINE.search(body):
            removed.append(len(m.group(0)))
            return ""
        return m.group(0)

    def n(m):
        if ANALYTICS_SRC.search(m.group(1)):
            removed.append(len(m.group(0)))
            return ""
        return m.group(0)
    h = SCRIPT_RE.sub(s, h)
    h = NOSCRIPT_RE.sub(n, h)
    return h


# ---------------------------------------------------------------- URL rewriting
ATTR_RE = re.compile(r"""(\s(?:href|src|action|srcset|poster|data-[\w-]+|style)\s*=\s*)("[^"]*"|'[^']*'|[^\s>"']+)""", re.I)
ABS_SELF_RE = re.compile(r"(?:https?:)?//(?:www\.)?milestonechurch\.com(?![\w.-])", re.I)
PROTO_REL_RE = re.compile(r"(^|[\s,(\"'])//(?=[A-Za-z0-9])")
STYLE_BLOCK_RE = re.compile(r"(<style\b[^>]*>)(.*?)(</style>)", re.S | re.I)


def fix_url_text(v):
    def abs_self(m):
        rest = v[m.end():m.end() + 1]
        return "" if rest in ("/",) else "/"
    v = ABS_SELF_RE.sub(abs_self, v)
    v = PROTO_REL_RE.sub(lambda m: m.group(1) + "https://", v)
    return v


def rewrite_urls(h):
    def attr(m):
        val = m.group(2)
        q = val[0] if val[0] in "\"'" else ""
        inner = val[1:-1] if q else val
        new = fix_url_text(inner)
        return m.group(1) + q + new + q
    h = ATTR_RE.sub(attr, h)
    h = STYLE_BLOCK_RE.sub(lambda m: m.group(1) + re.sub(
        r"url\(\s*(['\"]?)([^'\")]+)\1\s*\)",
        lambda u: "url(" + u.group(1) + fix_url_text(u.group(2)) + u.group(1) + ")", m.group(2)) + m.group(3), h)
    return h


# ---------------------------------------------------------------- forms
FORM_RE = re.compile(r"<form\b([^>]*)>(.*?)</form\s*>", re.S | re.I)
ATTRV = lambda name: re.compile(r"""\b%s\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))""" % name, re.I)  # noqa: E731
ACTION_RE, ID_RE, METHOD_RE, CLASS_RE = ATTRV("action"), ATTRV("id"), ATTRV("method"), ATTRV("class")
EXTERNAL_FORM_HOSTS = re.compile(r"pushpay|infellowship|docs\.google\.com|forms\.gle|list-manage\.com|mailchimp|"
                                 r"paypal|givelify|subsplash|planningcenter|churchcenter", re.I)
CMS_FORM_HOSTS = re.compile(r"monkcms\.com|ekklesia360\.com|monkplatform\.com", re.I)

SEARCH_JS = """<script>
/* Static site: site search goes to Google, restricted to milestonechurch.com. */
function msSiteSearch(f){var i=f&&f.querySelector('input[name=q]');var t=i?i.value.replace(/^\\s+|\\s+$/g,''):'';
if(i&&t===(i.getAttribute('rel')||'')){t='';}
if(t){window.location.href='https://www.google.com/search?q='+encodeURIComponent('site:milestonechurch.com '+t).replace(/%20/g,'+');}
return false;}
document.addEventListener('click',function(e){var a=e.target&&e.target.closest&&e.target.closest('#search_go');if(!a)return;
var f=document.getElementById('searchForm');var i=f&&f.querySelector('input[name=q]');if(i&&i.value.replace(/\\s+/g,'')){e.preventDefault();e.stopImmediatePropagation();msSiteSearch(f);}},true);
</script>
"""


def first(rx, s):
    m = rx.search(s)
    if not m:
        return None
    return next(g for g in m.groups() if g is not None)


def process_forms(h, path, log):
    used_search = [False]

    def f(m):
        attrs, inner = m.group(1), m.group(2)
        action = first(ACTION_RE, attrs)
        fid = first(ID_RE, attrs)
        method = (first(METHOD_RE, attrs) or "get").lower()
        label = fid or (action or "(no action)")
        act = (action or "").strip()
        sp = C.same_origin_path(act) if act else None
        # 1. site search (header search box, and the 2016-era /search/ box)
        if act and sp and sp[0] in ("/search-results/", "/search/", "/search-results", "/search"):
            new_attrs = ACTION_RE.sub('action="https://www.google.com/search"', attrs, count=1)
            new_attrs = METHOD_RE.sub('method="get"', new_attrs, count=1)
            new_attrs = new_attrs.rstrip() + ' onsubmit="return msSiteSearch(this)"'
            new_inner = re.sub(r"""name=(["'])keywords\1""", 'name="q"', inner)
            new_inner = re.sub(r"""<input type="hidden" name="show_results" value="[^"]*"\s*/?>""",
                               '<input type="hidden" name="as_sitesearch" value="milestonechurch.com" />', new_inner)
            if "as_sitesearch" not in new_inner:
                new_inner += '<input type="hidden" name="as_sitesearch" value="milestonechurch.com" />'
            used_search[0] = True
            log.append((path, label, act, "site search -> Google (site:milestonechurch.com)"))
            return "<form" + new_attrs + ">" + new_inner + "</form>"
        # 2. Fellowship One login (posted to the CMS's F1 proxy): link to Fellowship One's own login
        if fid == "f1-login-form" or "/_lib/vendor/f1/" in act:
            log.append((path, label, act, f"replaced with link to {F1_LOGIN_URL}"))
            return (f'<p class="f1-login-link"><a class="submit" href="{F1_LOGIN_URL}" target="_blank" '
                    f'rel="noopener">Log In</a></p>')
        # 3. forms that already post to an outside service stay
        if act and not sp and re.match(r"^https?://", act, re.I) and not CMS_FORM_HOSTS.search(act):
            log.append((path, label, act, "kept (posts to outside service)"))
            return m.group(0)
        # 4. JS-only filter widgets without an action (no submission to the CMS) stay
        if not act and fid in ("stories-filter", "module-search"):
            log.append((path, label, "(none)", "kept (client-side filter widget; its CMS-driven results may not load)"))
            return m.group(0)
        # 5. anything posting to the old CMS (Monk/Ekklesia) or relative: replace with note
        log.append((path, label, act or "(none)", "replaced with 'temporarily unavailable' note"))
        return CONTACT_NOTE
    h = FORM_RE.sub(f, h)
    if used_search[0]:
        i = h.lower().rfind("</body>")
        h = h[:i] + SEARCH_JS + h[i:] if i >= 0 else h + SEARCH_JS
    return h


# ---------------------------------------------------------------- old-CMS runtime calls
# The archived pages' JS (main.js, the layouts/*.js, and the external my.ekklesia360.com monkcms-dev.js)
# calls old-CMS endpoints that do not exist on a static host: /monkcms.php?monkPopupNotification,
# ?monkPwaConfiguration, and /_components/ajax/*.php. monkcms-dev.js is not ours to patch, so a tiny
# inline shim (right after <meta charset>, else first in <head>) intercepts XHR/fetch requests to those
# paths and completes them immediately without sending them:
#   - match: only same-origin URLs whose pathname is exactly /monkcms.php or starts with /_components/ajax/
#     (resolved with new URL(u, location.href); any other origin -- googletagmanager.com, google-analytics.com,
#     analytics.google.com, connect.facebook.net, facebook.com, doubleclick.net, CDNs -- is never matched,
#     and anything that does not parse as a URL is passed through untouched);
#   - XHR: open() runs normally, send() sends nothing and, on the next tick, the request completes as a
#     network error (readyState 4, status 0, events readystatechange, error, loadend), so jQuery's
#     error/complete/ajaxComplete/ajaxStop handlers run;
#   - fetch: resolves an empty 204 No Content Response.
# check.py runs this exact script under node against a list of URLs and the XHR/fetch completion paths.
CMS_SHIM_JS = """(function(){
function msBlocked(u){var p;try{p=new URL(String(u),location.href);}catch(e){return false;}
if(p.origin!==location.origin)return false;
return p.pathname==='/monkcms.php'||p.pathname.indexOf('/_components/ajax/')===0;}
window.__msCmsBlocked=msBlocked;
var X=window.XMLHttpRequest&&XMLHttpRequest.prototype;
if(X){var o=X.open,s=X.send;
X.open=function(m,u){this.__msDead=msBlocked(u);return o.apply(this,arguments);};
X.send=function(){if(!this.__msDead){return s.apply(this,arguments);}var x=this;
setTimeout(function(){var d=function(k,v){try{Object.defineProperty(x,k,{value:v,configurable:true});}catch(e){}};
d('readyState',4);d('status',0);d('statusText','');d('responseText','');d('response','');
['readystatechange','error','loadend'].forEach(function(t){try{x.dispatchEvent(new Event(t));}catch(e){}});},0);};}
if(window.fetch){var f=window.fetch;window.fetch=function(i){
var u=(typeof Request!=='undefined'&&i instanceof Request)?i.url:i;
if(msBlocked(u)){return Promise.resolve(new Response(null,{status:204,statusText:'No Content'}));}
return f.apply(this,arguments);};}
})();"""
CMS_SHIM = ("<script>\n/* Static site: old-CMS endpoints (/monkcms.php, /_components/ajax/*) do not exist here. Same-origin "
            "requests to exactly those paths complete at once without being sent (XHR: network error, status 0; "
            "fetch: empty 204). Nothing else is touched. See README \"Old-CMS runtime calls\". */\n"
            + CMS_SHIM_JS + "\n</script>\n" + """<style>/* loaders of AJAX widgets whose /_components/ajax/ source is gone (see DYNAMIC.md) */
#feat-events-rotator.loading,#managedmissions-filter.loading,#managedprofiles.loading,
.widget-campuses-load.loading,#campuses-load.loading,#e4-featured-events-results.loading{display:none!important}</style>
""")

# loader containers filled by /_components/ajax/ calls: (html marker, script, endpoint, what the static build does)
DYNAMIC_WIDGETS = [
    ("widget-campuses-load", "main.js campusLoad()", "/_components/ajax/ajax-campuses.php",
     "replaced by static campus list copied from the four campus pages (see below)"),
    ("feat-events-rotator", "main.js", "/_components/ajax/ajax-feat-events-rotator.php",
     "request completed empty by the shim; the empty rotator (and its spinner) is hidden"),
    ("managedmissions-filter", "main.js monklets()", "/_components/ajax/ajax-missiontrips.php (+ ajax-missionprofiles.php)",
     "request completed empty by the shim; the empty filter (and its spinner) is hidden"),
    ("data-locationslink", "main.js", "/_components/ajax/ajax-locationslink.php",
     "request completed empty by the shim; links keep their archived href"),
    ("play-video-lightbox", "main.js", "/_components/ajax/ajax-video-lightbox.php", "request completed empty by the shim (click does nothing)"),
    ("slick-video", "layouts/mcms_campuses.js", "/_components/ajax/ajax-rotator-media.php", "request completed empty by the shim (click does nothing)"),
    ("e4-featured-events", "layouts/mcms_campuses.js", "/_components/ajax/events_4/ajax-e4-layout-featured.php",
     "request completed empty by the shim; results loader hidden"),
    ("mcms_sermons", "layouts/mcms_sermons(-new).js", "/_components/ajax/ajax-sermon-media.php",
     "request completed empty by the shim (sermon media player swap on click does nothing; archived embeds stay)"),
    ("mcms_staff", "layouts/mcms_staff.js", "/_components/ajax/ajax-staff-filter.php, ajax-staff-search.php",
     "request completed empty by the shim (staff filter/search does nothing; the archived staff list stays)"),
    ("mcms_missions", "layouts/mcms_missions.js", "/_components/ajax/ajax-missions-local.php, ajax-missions-global.php",
     "request completed empty by the shim (missions filter does nothing; archived list stays)"),
    ("monkcms-dev.js", "https://my.ekklesia360.com/Clients/monkcms-dev.js (external)",
     "/monkcms.php?monkPopupNotification, /monkcms.php?monkPwaConfiguration", "request completed empty by the shim"),
]


def insert_head_start(h, snippet):
    """Right after <meta charset> when it is the first thing in <head> (275 pages), else right after
    <head> (6 old pages without one), so no original head tag moves relative to another."""
    m = re.search(r"<head\b[^>]*>", h, re.I)
    if not m:
        return snippet + h
    mc = re.match(r"\s*<meta\s+charset\s*=[^>]*>", h[m.end():], re.I)
    at = m.end() + mc.end() if mc else m.end()
    return h[:at] + "\n" + snippet.rstrip("\n") + h[at:]


CAMPUS_PAGES = ["/campuses/keller/", "/campuses/mckinney/", "/campuses/haslet/", "/campuses/argyle/"]  # nav.json order
CAMPUS_WIDGET_RE = re.compile(r"<div class='billboard-campus-widget[^']*'>(.*?)</div><!-- end \.billboard-campus-widget -->", re.S)
CAMPUS_LOAD_RE = re.compile(r"""<div class=["']widget-campuses-load["'][^>]*>\s*</div>""", re.I)


def campus_list_html(pages):
    """Static replacement for the AJAX campus list: each campus page's own archived billboard widget
    (name, service times, address, phone, Plan Your Visit / Directions), with the name linking to the page."""
    items = []
    for p, h in pages:
        m = CAMPUS_WIDGET_RE.search(h)
        if not m:
            raise SystemExit(f"campus list: billboard-campus-widget not found on {p}")
        inner = re.sub(r"<div class='campus-title'><h1>(.*?)</h1></div>",
                       lambda t: f"<div class='campus-title'><h3><a href=\"{p}\">{t.group(1)}</a></h3></div>",
                       m.group(1), count=1)
        if inner == m.group(1):
            raise SystemExit(f"campus list: campus title not found on {p}")
        items.append("<div class='static-campus' style='flex:1 1 240px;min-width:240px;'>" + inner + "</div>")
    # the theme's .billboard-campus-widget rules are built for the billboard; a plain wrapper keeps the
    # copied markup readable on a white page
    return ('<div class="static-campuses" style="display:flex;flex-wrap:wrap;gap:2rem;margin:1rem 0 2rem;">\n'
            + "\n".join(items) + "\n</div>")


# ---------------------------------------------------------------- mixed content
# http:// embedded resources on hosts known to serve https -> https (plain <a href> links untouched)
HTTPS_HOSTS = re.compile(r"^(?:player\.vimeo\.com|(?:www\.)?vimeo\.com|s7\.addthis\.com|(?:www\.)?youtube\.com|"
                         r"(?:www\.)?youtube-nocookie\.com|cdn\.monkplatform\.com|[\w.-]+\.rackcdn\.com|"
                         r"maps\.google\.com|(?:www\.)?google\.com|maps\.googleapis\.com|fonts\.googleapis\.com|"
                         r"use\.typekit\.net|cdn\.jsdelivr\.net|ajax\.googleapis\.com)$", re.I)
EMBED_TAG_RE = re.compile(r"<(script|img|iframe|source|embed|video|audio|link)\b[^>]*>", re.I | re.S)
EMBED_ATTR_RE = re.compile(r"""(\s(?:src|srcset|data-src|data-srcset|poster|href|data)\s*=\s*)("[^"]*"|'[^']*'|[^\s>"']+)""", re.I)


def upgrade_mixed(h, log):
    def tag(m):
        t, name = m.group(0), m.group(1).lower()
        if name == "link" and not re.search(r"""rel\s*=\s*["']?[^"'>]*stylesheet""", t, re.I):
            return t

        def attr(a):
            def u(x):
                host = x.group(1)
                if HTTPS_HOSTS.match(host):
                    log[host] += 1
                    return "https://" + host
                return x.group(0)
            return a.group(1) + re.sub(r"http://([\w.-]+)", u, a.group(2))
        return EMBED_ATTR_RE.sub(attr, t)
    h = EMBED_TAG_RE.sub(tag, h)

    # CSS url(...) in style attributes / <style> blocks, and lazysizes data-bg
    def css(x):
        if not HTTPS_HOSTS.match(x.group(2)):
            return x.group(0)
        log[x.group(2)] += 1
        return x.group(1) + "https://" + x.group(2)
    return re.sub(r"(url\(\s*['\"]?|data-bg=[\"'])http://([\w.-]+)", css, h)


# ---------------------------------------------------------------- copied theme JS
GETSCRIPT_RE = re.compile(r"""(\$\.getScript\(\s*)(['"])(/[^'"]+)\2""")


def patch_theme_js(fb):
    """$.getScript() of theme helpers that are not in site/ (billboard.js, form.js, countdown.js,
    lighgallery.min.js) -> their Wayback raw URL (ts = last capture in assets.txt); a missing helper would
    otherwise get the HTML 404 page and throw "Unexpected token '<'". Returns [(file, path, url)]."""
    out = []
    for root, _, files in os.walk(os.path.join(C.SITE, "_assets", "js")):
        for fn in files:
            if not fn.endswith(".js"):
                continue
            fp = os.path.join(root, fn)
            txt = open(fp, encoding="utf-8", errors="surrogateescape").read()

            def rep(m):
                path = m.group(3)
                if not fb.missing(path):
                    return m.group(0)
                if path not in fb.asset_ts:
                    raise SystemExit(f"{fp}: getScript {path} missing locally and not in assets.txt")
                u = fb.url_for(path, "", None)
                out.append(("/" + os.path.relpath(fp, C.SITE), path, u))
                return m.group(1) + m.group(2) + u + m.group(2)
            new = GETSCRIPT_RE.sub(rep, txt)
            if new != txt:
                with open(fp, "w", encoding="utf-8", errors="surrogateescape", newline="") as f:
                    f.write(new)
    return out


# ---------------------------------------------------------------- head helpers
def canonical_url(path):
    return C.ORIGIN + path


def add_canonical(h, path):
    if re.search(r"""<link[^>]+rel\s*=\s*["']?canonical""", h, re.I):
        return h
    tag = f'<link rel="canonical" href="{canonical_url(path)}" />'
    m = re.search(r"</title>", h, re.I)
    if m:
        return h[:m.end()] + "\n" + tag + h[m.end():]
    m = re.search(r"</head>", h, re.I)
    return h[:m.start()] + tag + "\n" + h[m.start():]


def is_noindex(h):
    for m in re.finditer(r"<meta\b[^>]*>", h, re.I):
        t = m.group(0)
        if re.search(r"""name\s*=\s*["']robots["']""", t, re.I) and "noindex" in t.lower():
            return True
    return False


CHRISTMAS_BANNER = (
    '<div id="christmas-banner" style="position:relative;z-index:100000;background:#0a1118;color:#f2f5f7;'
    "text-align:center;padding:9px 12px;font:14px/1.4 'proxima-nova','Helvetica Neue',Helvetica,Arial,sans-serif;"
    'letter-spacing:.02em;">'
    f'<a href="{CHRISTMAS_SUB}" style="color:#ffffff;font-weight:600;text-decoration:underline;">'
    "Christmas at Milestone &mdash; service times &amp; info</a>"
    "</div>\n")


def insert_after_body(h, snippet):
    m = re.search(r"<body\b[^>]*>", h, re.I)
    return h[:m.end()] + "\n" + snippet + h[m.end():]


def decode(raw):
    if raw[:2] == b"\x1f\x8b":  # two captures were stored gzip-encoded
        import gzip
        raw = gzip.decompress(raw)
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("cp1252", errors="replace")


REFETCH_DIR = os.path.join(C.CACHE, "html-refetch")


def refetch_file(rec):
    return os.path.join(REFETCH_DIR, os.path.basename(rec["html_file"]))


def is_corrupt(raw):
    """A few archived files are gzip bodies that were saved after a lossy UTF-8 decode."""
    return raw[:2] == b"\x1f\xef" or (b"\x00" in raw[:2000] and b"<html" not in raw[:5000].lower())


def read_page(rec):
    """Raw archived HTML; corrupt files are replaced by scripts/fetch_assets.py --pages re-fetches."""
    with open(os.path.join(C.SRC, rec["html_file"]), "rb") as f:
        raw = f.read()
    if is_corrupt(raw):
        alt = refetch_file(rec)
        if not os.path.exists(alt):
            return None
        with open(alt, "rb") as f:
            raw = f.read()
    return decode(raw)


def out_file(path):
    return os.path.join(C.SITE, "index.html") if path == "/" else os.path.join(C.SITE, path.strip("/"), "index.html")


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


# ---------------------------------------------------------------- redirects for missing pages
def redirect_target(path, live):
    segs = [s for s in path.strip("/").split("/") if s]
    for i in range(len(segs) - 1, 0, -1):
        cand = "/" + "/".join(segs[:i]) + "/"
        if cand in live:
            return cand, f"nearest recovered ancestor ({cand})"
    first_seg = segs[0] if segs else ""
    rules = [
        (first_seg in ("sermon", "sermons"), "/messages/", "/sermon/* -> /messages/"),
        (first_seg in ("event", "events"), "/events/", "/event(s)/* -> /events/"),
        (first_seg.startswith("staff"), "/about/our-staff/", "staff -> /about/our-staff/"),
    ]
    for cond, tgt, why in rules:
        if cond and tgt in live:
            return tgt, why
    return "/", "no recovered ancestor or section -> /"


# ---------------------------------------------------------------- 404
def build_404(home_html, live):
    h = home_html
    h = re.sub(r"<title>.*?</title>", "<title>Page not found | Milestone Church</title>", h, count=1, flags=re.S)
    h = re.sub(r"""<link rel="canonical"[^>]*>\n?""", "", h)
    h = re.sub(r"""<meta (?:name|property)="(?:description|keywords|og:[\w:]+|twitter:[\w:]+)"[^>]*>\s*""", "", h)
    h = re.sub(r"(<title>)", '<meta name="robots" content="noindex" />\n\\1', h, count=1)
    h = h.replace(CHRISTMAS_BANNER, "")
    h = re.sub(r'<body class="[^"]*"[^>]*>', '<body class="page-not-found">', h, count=1)
    start = h.find('<div id="billboard-wrap">')
    end = h.find('<footer id="footer">')
    links = [("/", "Home"), ("/messages/", "Messages"), ("/events/", "Events"), ("/visit-milestone/", "Plan Your Visit")]
    lis = "".join(f'<li><a href="{p}">{t}</a></li>' for p, t in links if p == "/" or p in live)
    main = ('<div id="content">\n<div class="container">\n<div id="text">\n<h1>Page not found</h1>\n'
            "<p>Sorry, we couldn&rsquo;t find that page.</p>\n"
            f"<ul>{lis}</ul>\n</div>\n</div>\n</div>\n")
    if start < 0 or end < 0:
        raise SystemExit("404: homepage shell markers not found")
    h = h[:start] + main + h[end:]
    write(os.path.join(C.SITE, "404.html"), h)


# ---------------------------------------------------------------- assets
def copy_assets():
    state = C.load_state()
    present = set()
    if os.path.isdir(C.CACHE_FILES):
        for root, _, files in os.walk(C.CACHE_FILES):
            for fn in files:
                if fn.endswith((".part", ".tmp")):
                    continue
                src = os.path.join(root, fn)
                rel = "/" + os.path.relpath(src, C.CACHE_FILES).replace(os.sep, "/")
                if state.get(rel, {}).get("status") not in (None, "ok"):
                    continue
                dst = os.path.join(C.SITE, rel.lstrip("/"))
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(src, dst)
                present.add(rel)
    return state, present


def asset_refs_in_built(site_html):
    """path -> set(pages) for same-origin asset refs in built HTML."""
    from bs4 import BeautifulSoup
    out = defaultdict(set)
    for page, h in site_html.items():
        soup = BeautifulSoup(h, "lxml")
        for p in C.asset_paths_in_html(soup):
            out[p].add(page)
    return out


def wayback_refs_in_built(site_html):
    """path -> set(pages) for Wayback fallback asset URLs in built HTML."""
    out = defaultdict(set)
    rx = re.compile(r"https://web\.archive\.org/web/\d+id_/https://milestonechurch\.com(/[^\"'\s?#),]*)")
    for page, h in site_html.items():
        for m in rx.finditer(h):
            out[m.group(1)].add(page)
    return out


def write_assets_missing(state, present, refs, fallback, built):
    rows = []
    for p, pgs in wayback_refs_in_built(built).items():
        refs.setdefault(p, set()).update(pgs)
    allpaths = set(refs) | {p for p, s in state.items() if s.get("status") != "ok"} | set(fallback)
    for p in sorted(allpaths):
        if p in present:
            continue
        st = state.get(p)
        pages = sorted(refs.get(p, set())) or (st or {}).get("pages", [])
        if st is None:
            reason = "not fetched yet (run scripts/fetch_assets.py)"
        elif st.get("status") == "pending":
            reason = f"pending (fetch not finished; {st.get('attempts', 0)} attempts so far)"
        else:
            reason = f"failed after {st.get('attempts', 0)} attempts: {st.get('reason', '')}"
        via = ""
        if st and st.get("css_parents"):
            via = " (referenced from " + ", ".join(st["css_parents"]) + ")"
        served = (f"currently served from the Wayback fallback URL {fallback[p]}" if p in fallback
                  else "not referenced by any built page or site/ CSS")
        rows.append((p, reason + via, served, pages))
    n_fb = sum(1 for r in rows if r[0] in fallback)
    lines = ["# Missing assets", "",
             "Same-origin assets referenced by the built pages (or by fetched CSS) that are not in site/.",
             "Every reference to them is rewritten by build.py to the Wayback raw URL",
             "`https://web.archive.org/web/<ts>id_/https://milestonechurch.com<path>` (ts = the asset's last capture",
             "from assets.txt, else the referencing page's capture, else the CSS file's). Once the file is fetched",
             "into the asset cache (`scripts/fetch_assets.py --retry-failed`), re-run `scripts/build.py` and the",
             "reference switches back to the local root-relative path.", "",
             f"{len(rows)} missing; {n_fb} served from the Wayback fallback.", "",
             "| asset | reason | served from | pages |", "|---|---|---|---|"]
    for p, reason, served, pages in rows:
        shown = " ".join(pages[:5]) + (f" (+{len(pages) - 5} more)" if len(pages) > 5 else "")
        lines.append(f"| {p} | {reason} | {served} | {shown} |")
    with open(os.path.join(C.REPO, "ASSETS-MISSING.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return [r[0] for r in rows]


# ---------------------------------------------------------------- Wayback fallback for missing assets
ASSETS_TXT = os.path.join(C.SRC, "assets.txt")
FALLBACK_ATTR_RE = re.compile(
    r"""(\s(?:href|src|srcset|poster|data-[\w-]+|style)\s*=\s*)("[^"]*"|'[^']*')""", re.I)  # never <meta content>
CSS_URL_SUB_RE = re.compile(r"""url\(\s*(['"]?)([^'")]+?)\1\s*\)""", re.I)
CSS_IMPORT_SUB_RE = re.compile(r"""(@import\s+)(['"])([^'"]+)\2""", re.I)


def load_asset_ts():
    """path -> last capture timestamp (assets.txt: path, first, last, mime)."""
    out = {}
    try:
        for line in open(ASSETS_TXT, encoding="utf-8"):
            parts = line.rstrip("\n").split("\t")
            if len(parts) >= 3 and parts[0].startswith("/") and re.fullmatch(r"\d{14}", parts[2]):
                out[parts[0]] = parts[2]
    except OSError:
        pass
    return out


class Fallback:
    """Rewrites same-origin asset refs whose file is not in site/ to the Wayback raw (id_) URL."""

    def __init__(self, present, asset_ts):
        self.present = present
        self.asset_ts = asset_ts
        self.used = {}  # path -> fallback URL (first one generated)

    def missing(self, path):
        from urllib.parse import unquote
        if not C.is_asset_path(path):
            return False
        return path not in self.present and unquote(path) not in self.present

    def url_for(self, path, rest, ts_default):
        ts = self.asset_ts.get(path) or ts_default or "2026"
        u = f"https://web.archive.org/web/{ts}id_/{C.ORIGIN}{path}{rest}"
        self.used.setdefault(path, u)
        return u

    def one(self, u, ts_default, base=None):
        """Return the replacement for a single URL (or u unchanged)."""
        raw = u.strip()
        if not raw or raw.startswith(("data:", "#")):
            return u
        if base is not None and not re.match(r"^(?:[a-z][\w+.-]*:)?//", raw, re.I) and not raw.startswith("/"):
            from urllib.parse import urljoin
            full = urljoin(C.ORIGIN + base, raw)
        else:
            full = raw
        sp = C.same_origin_path(full)
        if not sp or not self.missing(sp[0]):
            return u
        s = full
        m0 = C.SAME_ORIGIN_RE.match(s)
        if m0:
            s = s[m0.end():]
        m = re.search(r"[?#]", s)
        return self.url_for(sp[0], s[m.start():] if m else "", ts_default)

    def css(self, text, ts_default, base=None):
        text = CSS_URL_SUB_RE.sub(lambda m: "url(" + m.group(1) + self.one(m.group(2), ts_default, base)
                                  + m.group(1) + ")", text)
        return CSS_IMPORT_SUB_RE.sub(lambda m: m.group(1) + m.group(2) + self.one(m.group(3), ts_default, base)
                                     + m.group(2), text)

    def html(self, h, ts_default):
        def attr(m):
            name = m.group(1).strip().split("=")[0].strip().lower()
            val = m.group(2)
            q, inner = val[0], val[1:-1]
            if name == "style":
                new = self.css(inner, ts_default)
            elif name in ("srcset", "data-srcset"):
                new = ", ".join(" ".join([self.one(p.strip().split()[0], ts_default)] + p.strip().split()[1:])
                                if p.strip() else p for p in inner.split(","))
                if new.replace(" ", "") == inner.replace(" ", ""):
                    new = inner
            else:
                new = self.one(inner, ts_default)
            return m.group(1) + q + new + q
        h = FALLBACK_ATTR_RE.sub(attr, h)
        return STYLE_BLOCK_RE.sub(lambda m: m.group(1) + self.css(m.group(2), ts_default) + m.group(3), h)


def fallback_css_files(fb, state):
    """Rewrite url()/@import in the self-hosted CSS copied into site/."""
    n = 0
    for root, _, files in os.walk(C.SITE):
        for fn in files:
            if not fn.endswith(".css"):
                continue
            fp = os.path.join(root, fn)
            rel = "/" + os.path.relpath(fp, C.SITE).replace(os.sep, "/")
            st = state.get(rel, {})
            ts = fb.asset_ts.get(rel) or st.get("ts") or st.get("cdx_last") or "2026"
            raw = open(fp, "rb").read()
            txt = raw.decode("utf-8", errors="surrogateescape")
            new = fb.css(txt, ts, base=rel)
            if new != txt:
                with open(fp, "wb") as f:
                    f.write(new.encode("utf-8", errors="surrogateescape"))
                n += 1
    return n


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--strip-analytics", action="store_true",
                    help="remove GTM / Google Analytics / Facebook pixel (throwaway previews only; "
                         "default off, the committed site/ keeps analytics)")
    args = ap.parse_args()

    inv_ok = C.ok_records()
    none = C.none_records()
    extras = EP.records()
    clash = EP.paths() & ({r["path"] for r in inv_ok} | {r["path"] for r in none})
    assert not clash, f"extra pages already in sitemap.json as ok/none: {clash}"
    # extra pages (scripts/extra_pages.py) are processed exactly like recovered pages
    recs = inv_ok + extras
    live = {r["path"] for r in recs}

    if os.path.isdir(C.SITE):
        shutil.rmtree(C.SITE)
    os.makedirs(C.SITE)

    # assets first, so pages know which files are local and which need the Wayback fallback
    state, present = copy_assets()
    fb = Fallback(present, load_asset_ts())
    n_css_fb = fallback_css_files(fb, state)
    js_patched = patch_theme_js(fb)

    # static campus list (replaces the AJAX-loaded one), from the archived campus pages themselves
    by_path_rec = {r["path"]: r for r in recs}
    campus_src = []
    for cp in CAMPUS_PAGES:
        ch = read_page(by_path_rec[cp]) if cp in by_path_rec else None
        if ch is None:
            raise SystemExit(f"campus list: {cp} not recovered")
        campus_src.append((cp, rewrite_urls(strip_wayback(ch))))
    campus_html = campus_list_html(campus_src)
    campus_pages_replaced = []
    mixed_log = Counter()
    dynamic_pages = defaultdict(set)

    form_log, analytics_removed = [], []
    built, noindex, lastmod = {}, set(), {}
    unusable = []
    home_html = None
    for rec in sorted(recs, key=lambda r: r["path"]):
        p = rec["path"]
        h = read_page(rec)
        if h is None and rec.get("extra"):
            raise SystemExit(f"extra page {p}: archived HTML {rec['html_file']} is unreadable/corrupt")
        if h is None:
            print(f"WARNING: {p}: archived HTML is corrupt (gzip body saved after a lossy UTF-8 decode) and "
                  f"not re-fetched; page skipped and redirected like a missing page")
            unusable.append(rec)
            continue
        h = strip_wayback(h)
        if args.strip_analytics:
            h = strip_analytics(h, analytics_removed)
        h = rewrite_urls(h)
        h = process_forms(h, p, form_log)
        for marker, *_ in DYNAMIC_WIDGETS:
            if marker in h:
                dynamic_pages[marker].add(p)
        h, n_cl = CAMPUS_LOAD_RE.subn(lambda _m: campus_html, h)
        if n_cl:
            campus_pages_replaced.append(p)
        h = upgrade_mixed(h, mixed_log)
        h = insert_head_start(h, CMS_SHIM)
        h = add_canonical(h, p)
        h = fb.html(h, rec.get("capture_used"))
        if p == "/":
            home_html = h
            h = insert_after_body(h, CHRISTMAS_BANNER)
        if is_noindex(h):
            noindex.add(p)
        write(out_file(p), h)
        built[p] = h
        lastmod[p] = f"{rec['capture_used'][:4]}-{rec['capture_used'][4:6]}-{rec['capture_used'][6:8]}"

    live = set(built)  # only pages actually written count as live (redirect targets, sitemap)

    live_all = live  # /christmas is a known legacy redirect to christmas.milestonechurch.com now

    # 404 from the homepage shell
    build_404(home_html, live)

    # redirects for missing pages
    redirects = []
    unusable_paths = {r["path"] for r in unusable}
    for rec in sorted(none + unusable, key=lambda r: r["path"]):
        src = rec["path"]
        if src in live_all or (src in {r["path"] for r in recs} and src not in unusable_paths):
            continue
        tgt, why = redirect_target(src, live)
        assert tgt in live, (src, tgt)
        srcs = list(rec.get("sources") or [])
        if src in unusable_paths:
            srcs.append(f"capture {rec.get('capture_used')} unusable (corrupt gzip, no other copy)")
        redirects.append((src, tgt, why, srcs))
    lines = []
    for src, tgt, _, _ in redirects:
        bare = src.rstrip("/")
        if bare and bare != src:
            lines.append(f"{bare} {tgt} 301")
        lines.append(f"{src} {tgt} 301")
    # known legacy redirects (scripts/legacy_redirects.py; verified destinations, not missing pages)
    missing_srcs = {l.split()[0] for l in lines}
    legacy_lines = []
    for src, tgt in LR.lines():
        norm = src if src.endswith("/") else src + "/"
        assert norm not in live_all and src not in missing_srcs, f"legacy redirect {src} shadows a page/redirect"
        assert LR.is_external(tgt) or tgt in live, f"legacy redirect {src} -> {tgt}: target not built"
        legacy_lines.append(f"{src} {tgt} 301")
    lines = lines + legacy_lines
    assert len(lines) < 2000
    with open(os.path.join(C.SITE, "_redirects"), "w") as f:
        f.write("# Missing pages from the old milestonechurch.com -> nearest live page (see MISSING.md)\n")
        f.write("\n".join(lines[:len(lines) - len(legacy_lines)]) + "\n")
        f.write("# Known legacy redirects with verified destinations (scripts/legacy_redirects.py, README.md)\n")
        f.write("\n".join(legacy_lines) + "\n")
    vercel = {"outputDirectory": "site", "trailingSlash": True,
              "redirects": [{"source": l.split()[0], "destination": l.split()[1], "statusCode": 301} for l in lines]}
    with open(os.path.join(C.REPO, "vercel.json"), "w") as f:
        json.dump(vercel, f, indent=2)
        f.write("\n")
    md = ["# Missing pages", "",
          "Paths from the inventory (sitemap.json status \"none\") with no Wayback capture, plus status \"ok\"",
          "paths whose only saved capture is unusable (gzip body stored after a lossy UTF-8 decode; the",
          "cdx-cache copy is identical, so it cannot be recovered offline). Each gets a 301",
          "(with and without the trailing slash) in site/_redirects and vercel.json.", "",
          f"{len(redirects)} paths.", "", "| path | sources | redirects to | rule used |", "|---|---|---|---|"]
    md += [f"| {s} | {', '.join(src)} | {t} | {w} |" for s, t, w, src in redirects]
    with open(os.path.join(C.REPO, "MISSING.md"), "w") as f:
        f.write("\n".join(md) + "\n")

    # sitemap.xml / robots.txt
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    indexable = sorted(live - noindex)
    for p in indexable:
        sm.append(f"  <url><loc>{htmlmod.escape(C.ORIGIN + p)}</loc><lastmod>{lastmod[p]}</lastmod></url>")
    sm.append("</urlset>")
    with open(os.path.join(C.SITE, "sitemap.xml"), "w") as f:
        f.write("\n".join(sm) + "\n")
    with open(os.path.join(C.SITE, "robots.txt"), "w") as f:
        f.write("User-agent: *\nAllow: /\n\nSitemap: https://milestonechurch.com/sitemap.xml\n")

    # forms report
    by_action = Counter((lab, act, what) for _, lab, act, what in form_log)
    fm = ["# Forms", "",
          "Every <form> on the recovered pages and what the static build did with it.",
          "The old CMS (Ekklesia 360 / Monk) handled submissions server-side, which cannot work on a static host.", "",
          "## Summary", "", "| form (id or action) | original action | what was done | pages |", "|---|---|---|---|"]
    for (lab, act, what), n in sorted(by_action.items(), key=lambda x: -x[1]):
        fm.append(f"| {lab} | {act} | {what} | {n} |")
    fm += ["", "Notes:",
           "- Header search (`#searchForm`, and the 2016-era `/search/` box): submits to "
           "`https://www.google.com/search?q=site%3Amilestonechurch.com+<terms>` via a tiny inline script; "
           "without JS it still goes to Google with `as_sitesearch=milestonechurch.com`. The text input's name "
           "changed from `keywords` to `q`.",
           f"- Fellowship One login (hidden modal; its footer link was already commented out on the old site): the form "
           f"is replaced by a \"Log In\" link to {F1_LOGIN_URL} (the Forgot password / Sign Up links next to it already "
           "point at mcdfwtx.infellowship.com).",
           "- Monk CMS forms (`cms-production-backend.monkcms.com/.../Submit.php`): replaced by "
           "\"This form is temporarily unavailable. Please email info@milestonechurch.com.\" Surrounding copy kept.",
           "", "## Per page", "", "| page | form | original action | what was done |", "|---|---|---|---|"]
    for page, lab, act, what in sorted(form_log):
        if lab in ("searchForm", "f1-login-form"):
            continue
        fm.append(f"| {page} | {lab} | {act} | {what} |")
    sitewide = sorted({p for p, lab, _, _ in form_log if lab == "searchForm"})
    fm += ["", f"Site-wide header search (`searchForm`) and Fellowship One login (`f1-login-form`) appear on "
           f"{len(sitewide)} pages: " + ", ".join(sitewide)]
    with open(os.path.join(C.REPO, "FORMS.md"), "w") as f:
        f.write("\n".join(fm) + "\n")

    # dynamic (old-CMS runtime) calls report
    dm = ["# Dynamic content (old-CMS runtime calls)", "",
          "Parts of the old site were filled at runtime from the CMS (`/_components/ajax/*.php`, `/monkcms.php?...`).",
          "None of that exists on a static host. build.py inserts a small inline shim in every archived page's",
          "`<head>` (right after `<meta charset>`, or first in `<head>` on the 6 pages without one). It matches only",
          "same-origin URLs whose path is exactly `/monkcms.php` or starts with `/_components/ajax/` (never another",
          "origin such as googletagmanager.com, google-analytics.com or connect.facebook.net). Matching XHRs are",
          "not sent and complete at once as a network error (status 0; jQuery's error/complete/ajaxStop handlers",
          "run); matching fetch() calls resolve an empty 204 response. A style rule hides the loaders of the",
          "widgets those calls fed. Details per widget:", "",
          "| marker in page | script | endpoint | what the static build does | pages |", "|---|---|---|---|---|"]
    for marker, script, endpoint, what in DYNAMIC_WIDGETS:
        pgs = sorted(dynamic_pages.get(marker, ()))
        shown = " ".join(pgs[:6]) + (f" (+{len(pgs) - 6} more)" if len(pgs) > 6 else "") if pgs else "(none)"
        dm.append(f"| `{marker}` | {script} | `{endpoint}` | {what} | {len(pgs)}: {shown} |")
    dm += ["", "## Static campus list", "",
           "`<div class=\"widget-campuses-load\">` (filled by `ajax-campuses.php`, never captured by Wayback) is",
           "replaced by the campus widget contents copied verbatim from each archived campus page's billboard (name,",
           "service times, address, phone, Plan Your Visit / Directions buttons), in nav order "
           + ", ".join(CAMPUS_PAGES) + "; only the campus name's `<h1>` becomes an `<h3>` linking to the campus page.",
           "", "Pages: " + ", ".join(campus_pages_replaced), "",
           "## Theme helper scripts", "",
           "`$.getScript()` targets missing from site/ now load from their Wayback raw URL (ts = last capture in",
           "assets.txt) instead of getting the HTML 404 page:", ""]
    dm += [f"- `{f}`: `{p}` -> {u}" for f, p, u in js_patched] or ["- (none)"]
    with open(os.path.join(C.REPO, "DYNAMIC.md"), "w") as f:
        f.write("\n".join(dm) + "\n")

    # assets (copied at the start; refs to missing ones already point at the Wayback fallback)
    built["/404.html"] = open(os.path.join(C.SITE, "404.html"), encoding="utf-8").read()
    refs = asset_refs_in_built(built)
    missing_assets = write_assets_missing(state, present, refs, fb.used, built)

    # broken internal links
    redirect_srcs = {s for s, _, _, _ in redirects} | {s.rstrip("/") for s, _, _, _ in redirects}
    redirect_srcs |= {s for s, _ in LR.lines()} | {s.rstrip("/") for s, _ in LR.lines()}
    counts = defaultdict(set)
    href_re = re.compile(r"""<a\b[^>]*?\shref\s*=\s*(?:"([^"]*)"|'([^']*)')""", re.I | re.S)
    for page, h in built.items():
        if page == "/404.html":
            continue
        for m in href_re.finditer(h):
            v = htmlmod.unescape(m.group(1) if m.group(1) is not None else m.group(2)).strip()
            sp = C.same_origin_path(v)
            if not sp:
                continue
            path = sp[0]
            if C.is_asset_path(path):
                if path not in present:
                    counts[path].add(page)
                continue
            norm = path if path.endswith("/") or "." in path.rsplit("/", 1)[-1] else path + "/"
            if norm in live_all or norm in redirect_srcs or path in redirect_srcs:
                continue
            counts[norm].add(page)
    bl = ["# Broken internal links", "",
          "Internal links in the built pages whose target is neither a recovered page, a redirect",
          "(missing-page or known legacy redirect), nor an asset present in site/. They will 404 (the 404 page links home). Sorted by number of linking pages.", "",
          f"{len(counts)} distinct paths.", "", "| path | pages linking | example pages |", "|---|---|---|"]
    for p, pg in sorted(counts.items(), key=lambda x: (-len(x[1]), x[0])):
        bl.append(f"| {p} | {len(pg)} | {' '.join(sorted(pg)[:3])} |")
    with open(os.path.join(C.REPO, "BROKEN-LINKS.md"), "w") as f:
        f.write("\n".join(bl) + "\n")

    # build info (lets check.py know how this was built)
    with open(os.path.join(C.REPO, "scripts", ".last-build.json"), "w") as f:
        json.dump({"strip_analytics": args.strip_analytics, "pages": len(built) - 1,
                   "redirect_paths": len(redirects), "redirect_lines": len(lines),
                   "legacy_redirect_lines": len(legacy_lines),
                   "sitemap_entries": len(indexable), "noindex": sorted(noindex),
                   "unusable_redirected": sorted(r["path"] for r in unusable),
                   "assets_local": len(present), "assets_wayback_fallback": len(fb.used),
                   "css_files_with_fallback": n_css_fb,
                   "campus_list_pages": campus_pages_replaced,
                   "getscript_fallback": [p for _, p, _ in js_patched],
                   "extra_pages": sorted(r["path"] for r in extras if r["path"] in built),
                   "wayback_fallback_assets": sorted(fb.used)}, f, indent=1)

    print(f"pages built: {len(built) - 1} of {len(recs)} records ({len(inv_ok)} sitemap.json ok + {len(extras)} extra) "
          f"(+ 404.html); noindex: {len(noindex)}")
    print(f"redirects: {len(redirects)} missing paths + {len(LR.LEGACY_REDIRECTS)} known legacy paths "
          f"-> {len(lines)} _redirects lines")
    print(f"sitemap entries: {len(indexable)}")
    print(f"forms handled: {len(form_log)} ({Counter(w.split(' ')[0] for *_, w in form_log)})")
    print(f"analytics blocks removed: {len(analytics_removed)}" + ("" if args.strip_analytics else " (flag off)"))
    print(f"assets present: {len(present)}, missing: {len(missing_assets)} "
          f"({len(fb.used)} referenced -> Wayback fallback; {n_css_fb} CSS files rewritten)")
    print(f"unusable captures redirected: {', '.join(r['path'] for r in unusable) or 'none'}")
    print(f"broken internal link targets: {len(counts)}")
    print(f"static campus list on: {', '.join(campus_pages_replaced)}; getScript -> Wayback: "
          f"{', '.join(p for _, p, _ in js_patched) or 'none'}")
    print(f"http -> https (embedded resources): {dict(mixed_log)}")


if __name__ == "__main__":
    main()
