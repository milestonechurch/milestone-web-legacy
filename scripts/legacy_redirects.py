"""Known legacy redirects of the old milestonechurch.com.

The old CMS had a few short redirect paths (linked site-wide from the header/footer) whose
destinations are not in the archive. These are the ones whose destination has been verified
by a person; they are kept separate from the automatic missing-page redirects (MISSING.md).

Each entry is (path, destination, note). build.py writes a 301 for the path with and without
the trailing slash to site/_redirects and vercel.json. check.py allows an external (absolute
URL) destination only for entries listed here; internal destinations must be built pages, and
no source may shadow a built page.

To add one: append an entry below with a note saying who verified the destination and how,
rebuild (python3 scripts/build.py ...), run python3 scripts/check.py, and add it to the
REDIRECTS section of README.md.
"""

LEGACY_REDIRECTS = [
    ("/live/", "https://live.milestonechurch.com/",
     "old 'Watch Live' path; live.milestonechurch.com verified live by the operator (2026-12)"),
    ("/mckinney/", "/campuses/mckinney/",
     "old McKinney campus short path; recovered page /campuses/mckinney/, verified by the operator (2026-12)"),
    ("/christmas/", "https://christmas.milestonechurch.com/",
     "Christmas 2026 lives on its own subdomain; the rebuilt /christmas/ page was dropped at the operator's "
     "request (2026-12-15)"),
]


def is_external(target):
    return target.startswith(("https://", "http://"))


def lines():
    """(source, destination) pairs as written to _redirects / vercel.json, bare path first."""
    out = []
    for src, tgt, _ in LEGACY_REDIRECTS:
        bare = src.rstrip("/")
        if bare and bare != src:
            out.append((bare, tgt))
        out.append((src, tgt))
    return out
