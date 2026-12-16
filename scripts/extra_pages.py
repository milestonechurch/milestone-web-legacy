"""Extra pages: recovered pages that are not in the inventory's "ok" set (../sitemap.json).

Each one was found later (e.g. in Google's index), its archived raw HTML (Wayback `id_` capture,
original markup, no Wayback artifacts) is copied into this repo under archive-extra/, so the build does
not depend on files outside sitemap.json + the asset cache.

build.py processes every entry exactly like a recovered page: same cleaning, URL rewriting, forms
handling, old-CMS shim, asset fallback, analytics kept as archived, self-referencing canonical
https://milestonechurch.com<path>, and a sitemap.xml entry with lastmod = capture date (unless the page
is noindex). check.py and head_diff.py compare the built page with the archived file (title,
description, robots, head tags, H1s, tracking blocks). No redirect (missing-page or known legacy)
may use the same path; build.py and check.py fail if one does.

Fields: (path, html file relative to the repo root, capture date YYYY-MM-DD, source, note)

To add one: copy the raw archived HTML into archive-extra/, append an entry, rebuild
(python3 scripts/build.py), run python3 scripts/check.py and python3 scripts/head_diff.py --write,
and add a row to the "Extra pages" section of README.md.
"""
import os

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

EXTRA_PAGES = [
    ("/keller-campus-events/list/", "archive-extra/keller-campus-events__list.html", "2026-08-13", "google index",
     "Keller campus events list view; in Google's index, inventory status 'not fetched'. Wayback capture of "
     "2026-08-13 fetched with id_ (raw original markup)."),
]


def records():
    """Records shaped like sitemap.json "ok" entries (html_file is an absolute path inside the repo)."""
    out = []
    for path, html_file, date, source, note in EXTRA_PAGES:
        assert path.startswith("/") and path.endswith("/"), path
        out.append({"path": path, "status": "ok", "extra": True, "sources": [source],
                    "html_file": os.path.join(REPO, html_file), "repo_html_file": html_file,
                    "capture_date": date, "capture_used": date.replace("-", ""), "note": note})
    return out


def paths():
    return {p for p, *_ in EXTRA_PAGES}
