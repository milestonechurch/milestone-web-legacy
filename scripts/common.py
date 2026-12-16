"""Shared paths and helpers for the milestonechurch.com static rebuild."""
import json
import os
import re
from urllib.parse import urlsplit

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.environ.get("MILESTONE_SRC", os.path.dirname(REPO))  # /workspace/milestone-website
CACHE = os.environ.get("MILESTONE_ASSET_CACHE", os.path.join(SRC, "asset-cache"))
CACHE_FILES = os.path.join(CACHE, "files")
CACHE_STATE = os.path.join(CACHE, "state.json")
SITE = os.path.join(REPO, "site")
ORIGIN = "https://milestonechurch.com"

# Same-origin host (apex or www, any scheme, or protocol-relative)
SAME_ORIGIN_RE = re.compile(r"^(?:https?:)?//(?:www\.)?milestonechurch\.com(?=[/?#]|$)", re.I)

ASSET_EXT = {
    "css", "js", "png", "jpg", "jpeg", "gif", "svg", "ico", "woff", "woff2", "ttf", "eot", "otf",
    "pdf", "mp4", "mp3", "webp", "json", "xml", "txt", "zip", "doc", "docx", "swf", "flv",
}


def load_sitemap():
    with open(os.path.join(SRC, "sitemap.json"), encoding="utf-8") as f:
        return json.load(f)


def ok_records():
    return [r for r in load_sitemap() if r["status"] == "ok"]


def none_records():
    return [r for r in load_sitemap() if r["status"] == "none"]


def read_html(rec):
    with open(os.path.join(SRC, rec["html_file"]), "rb") as f:
        raw = f.read()
    return raw.decode("utf-8", errors="replace")


def same_origin_path(url):
    """If url points at milestonechurch.com (root-relative or absolute apex/www),
    return (path, query, fragment); else None."""
    if url is None:
        return None
    u = url.strip()
    if not u:
        return None
    m = SAME_ORIGIN_RE.match(u)
    if m:
        u = u[m.end():] or "/"
    elif not u.startswith("/") or u.startswith("//"):
        return None
    s = urlsplit(u)
    return s.path or "/", s.query, s.fragment


def is_asset_path(path):
    last = path.rsplit("/", 1)[-1]
    if "." not in last:
        return False
    return last.rsplit(".", 1)[-1].lower() in ASSET_EXT


CSS_URL_RE = re.compile(r"""url\(\s*(['"]?)([^'")]+?)\1\s*\)""", re.I)
CSS_IMPORT_RE = re.compile(r"""@import\s+(?:url\()?\s*['"]?([^'")\s;]+)""", re.I)

ASSET_ATTRS = ("src", "href", "data-src", "data-bg", "data-background", "poster", "content",
               "data-original", "data-image")
SRCSET_ATTRS = ("srcset", "data-srcset")


def html_asset_refs(soup):
    """Yield raw URL strings of candidate asset references in a parsed page."""
    for tag in soup.find_all(True):
        for a in ASSET_ATTRS:
            v = tag.get(a)
            if isinstance(v, str):
                yield v
        for a in SRCSET_ATTRS:
            v = tag.get(a)
            if isinstance(v, str):
                for part in v.split(","):
                    part = part.strip().split()
                    if part:
                        yield part[0]
        st = tag.get("style")
        if isinstance(st, str):
            for m in CSS_URL_RE.finditer(st):
                yield m.group(2)
    for st in soup.find_all("style"):
        txt = st.string or st.get_text() or ""
        for m in CSS_URL_RE.finditer(txt):
            yield m.group(2)
        for m in CSS_IMPORT_RE.finditer(txt):
            yield m.group(1)


def asset_paths_in_html(soup):
    out = set()
    for u in html_asset_refs(soup):
        sp = same_origin_path(u)
        if sp and is_asset_path(sp[0]):
            out.add(sp[0])
    return out


def css_refs(css_text, css_path):
    """Return same-origin asset paths referenced by a CSS file (url() and @import)."""
    from urllib.parse import urljoin
    out = set()
    cands = [m.group(2) for m in CSS_URL_RE.finditer(css_text)] + \
            [m.group(1) for m in CSS_IMPORT_RE.finditer(css_text)]
    for c in cands:
        c = c.strip()
        if c.startswith("data:") or c.startswith("#"):
            continue
        if re.match(r"^(https?:)?//", c, re.I) and not SAME_ORIGIN_RE.match(c):
            continue
        full = urljoin(ORIGIN + css_path, c)
        sp = same_origin_path(full)
        if sp and is_asset_path(sp[0]):
            out.add(sp[0])
    return out


def asset_priority(path, page_count):
    """0 = global theme (all pages), 1 = layout css/js, 2 = everything else."""
    if path.startswith("/_assets/") and page_count >= 200:
        return 0
    if "/layouts/" in path:
        return 1
    return 2


def load_state():
    try:
        with open(CACHE_STATE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def cache_file(path):
    return os.path.join(CACHE_FILES, path.lstrip("/"))
