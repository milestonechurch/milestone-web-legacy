# milestone-web-legacy

A static rebuild of the old **milestonechurch.com** (Milestone Church, Ekklesia 360 / Monk CMS),
served from the archived HTML as-is. It is a stop-gap so the full old site is back online;
Christmas lives on its own site, `https://christmas.milestonechurch.com/` (`/christmas` redirects there).

- **Source:** public Wayback Machine captures only (raw `id_` HTML, 283 recovered pages, newest
  capture per path, mostly 2025–2026). Inventory and raw HTML live one directory up
  (`../sitemap.json`, `../archive/html/`); see `../README.md` there. Plus 1 extra page found in Google's
  index but not in the inventory, whose raw capture is kept in this repo (`archive-extra/`, see
  [Extra pages](#extra-pages)). No content was written by hand
  except the small notices listed below.
- **Output:** `site/` is the deployable static site and is committed, so the repo deploys as-is.

## Layout

| path | what |
|---|---|
| `site/index.html`, `site/<path>/index.html` | the recovered pages (paths as in `sitemap.json`, trailing slash): 281 of the 283 inventory pages (2 corrupt captures are redirected) + 1 extra page = 282 |
| `archive-extra/` | raw archived HTML of the extra pages (`scripts/extra_pages.py`), so the build needs nothing outside `sitemap.json` + the caches |
| `site/_assets/`, `site/am-site/`, `site/am-core/` | theme CSS/JS/fonts/images fetched from Wayback |
| `site/404.html` | "Page not found" in the old site's header/footer (noindex) |
| `site/_redirects` | 301s for the inventory paths with no usable capture, plus the known legacy redirects (Cloudflare Pages format) |
| `site/sitemap.xml`, `site/robots.txt` | indexable pages only (no redirects, no noindex pages) |
| `vercel.json` | the same redirects for a possible later Vercel host (not used for Cloudflare) |
| `MISSING.md` | missing path → redirect target and rule |
| `FORMS.md` | every form and what was done with it |
| `DYNAMIC.md` | old-CMS AJAX / `monkcms.php` calls and what the static build does with each |
| `BROKEN-LINKS.md` | internal links that will 404 (target never recovered) |
| `ASSETS-MISSING.md` | same-origin assets that could not be fetched from Wayback |
| `HEAD-DIFF.md` | SEO head fidelity report: title/meta/link/JSON-LD/H1 of every page vs. the archived page (`scripts/head_diff.py`) |
| `scripts/` | the pipeline (below); `scripts/legacy_redirects.py` is the list of known legacy redirects; `scripts/extra_pages.py` the list of extra pages |

## Rebuild

Python 3 with `beautifulsoup4` + `lxml`; `curl` for fetching. Run from the repo root:

```sh
# 1. (only if the asset cache is empty or incomplete) fetch theme assets from Wayback.
#    Polite + resumable: 2 workers, >=5 s gaps, backoff, max ~4 tries per asset.
#    Cache: ../asset-cache/files/ (state in ../asset-cache/state.json). Takes a while.
nice -n 10 python3 scripts/fetch_assets.py            # add --retry-failed to retry given-up assets
nice -n 10 python3 scripts/fetch_assets.py --pages    # re-fetch the 2 archived pages whose saved HTML is corrupt

# 2. regenerate site/ and the reports (one command); this is the go-live build that is committed
python3 scripts/build.py

# 3. offline checks (non-zero exit on failure); includes the head diff and a node test of the shim
python3 scripts/check.py
python3 scripts/head_diff.py --write                 # regenerate HEAD-DIFF.md (check.py runs the same comparison)

# 4. (optional) headless render check, fully offline (off-host requests are aborted and counted)
python3 scripts/render_check.py / /visit-milestone/ /about/our-staff/ /messages/
```

`build.py` deletes and regenerates `site/` entirely from the sources and the caches, so the
caches in `../asset-cache/` must be present (re-run the fetch scripts if not; they skip anything
already cached). Override source/cache locations with `MILESTONE_SRC` / `MILESTONE_ASSET_CACHE`.

### Analytics flag

The archived pages carry Google Tag Manager (GTM-TSR4422, GTM-WWSL285, GTM-P5CHB9P5), Google
Analytics 4 (G-TV3RHDH95L), Universal Analytics (UA-96093644-1; UA-1718923-52 on 6 old pages),
Google Ads (AW-1000227686 on 5 pages) and the Meta/Facebook pixel (176595329586839). **The committed
`site/` is the go-live build: `build.py` runs without `--strip-analytics` by default and leaves every
tracking tag exactly as it is in each page's archived HTML** (same scripts, same IDs, same position and
order, including the `<noscript>` iframes/img and tags the old site had commented out).

`check.py` fails if the build was made with `--strip-analytics`, if any analytics ID found in an
archived page appears a different number of times in the built page, or if any tracking block
(`<script>`, `<noscript>` or comment containing a tracking ID/host) is not byte-identical and at the
same index among the page's script/noscript/comment blocks.

`--strip-analytics` (default off) still exists for a throwaway preview that should not send traffic to
the church's analytics; never commit a build made with it.

## What build.py changes in each page

Starting from the raw archived HTML:

1. Removes any Wayback artifacts (`web.archive.org/web/<ts>/` URL prefixes, toolbar/wombat
   scripts, `FILE ARCHIVED ON` comments). The raw files were fetched with `id_`, so there were none.
2. Rewrites `http(s)://(www.)milestonechurch.com/...` in `href`/`src`/`srcset`/`action`/`data-*`/
   `style` and `<style>` blocks to root-relative `/...` (query and fragment kept). Subdomains
   (`resources.`, `life.`, `my.`, `live.`, `christmas.`, …) and other sites are left alone.
   Protocol-relative `//host` becomes `https://host`. `og:url`, `twitter:url` and JSON-LD keep
   their absolute URLs.
3. Title, meta description/keywords, og/twitter tags, H1 and body markup are unchanged. Adds a
   self-referencing `<link rel="canonical" href="https://milestonechurch.com<path>">`.
   The 7 `noindex,nofollow` pages keep their robots tag and are left out of the sitemap.
4. Forms (details in `FORMS.md`): the header search box submits to
   `https://www.google.com/search?q=site%3Amilestonechurch.com+<terms>`; the hidden Fellowship One
   login modal becomes a link to Fellowship One's login; the 12 Monk CMS forms become
   "This form is temporarily unavailable. Please email info@milestonechurch.com."
5. Homepage only: a small banner above the old header, one link: "Christmas at Milestone — service
   times & info" → `https://christmas.milestonechurch.com/`.
6. Old-CMS runtime calls (details and per-page list in `DYNAMIC.md`): a small inline `<script>` + `<style>`
   is inserted **right after `<meta charset="utf-8">`** (the first tag in `<head>` on 276 of the 282 pages;
   on the 6 old pages without a `<meta charset>` it goes right after `<head>`). Every original head tag
   keeps its order; the shim just precedes everything after the charset, so it is in place before
   `monkcms-dev.js`, `main.js` and the analytics tags load.
   - It matches **only same-origin** URLs (resolved against the page URL) whose pathname is exactly
     `/monkcms.php` or starts with `/_components/ajax/`. Any other origin (googletagmanager.com,
     google-analytics.com, analytics.google.com, connect.facebook.net, facebook.com, doubleclick.net, CDNs,
     even `www.milestonechurch.com`) and any other path is passed through untouched; something that does
     not parse as a URL is passed through too. The callers are the external
     `my.ekklesia360.com/Clients/monkcms-dev.js` (`?monkPopupNotification`, `?monkPwaConfiguration`; not ours
     to patch) and `main.js` / `layouts/*.js` (`/_components/ajax/*`).
   - Matching requests are never sent but **complete at once**: an XHR ends as a network error
     (`readyState` 4, `status` 0; `readystatechange`, `error`, `loadend` fire), so jQuery's
     error/complete/`ajaxComplete`/`ajaxStop` handlers run; `fetch()` resolves an empty `204 No Content`
     response. No 404s, nothing left pending.
   - `check.py` runs the exact shim under node against ~35 URLs (all old-CMS forms; GTM, GA, GA4 collect,
     Facebook, DoubleClick, look-alike paths on other origins and other paths) and checks the XHR/fetch
     completion; `render_check.py` repeats it in Chromium with jQuery (`complete` + `ajaxStop`).
   - The style rule hides the loaders of the widgets those calls fed (`#feat-events-rotator`,
     `#managedmissions-filter`, …).
7. Campus list: the empty `<div class="widget-campuses-load">` on `/visit-milestone/`, `/visit/` and
   `/campuses/` (filled by `ajax-campuses.php`, never archived) is replaced by the campus widget contents
   copied verbatim from the four archived campus pages' billboards (name linking to the campus page,
   service times, address, phone, Plan Your Visit / Directions), in nav order.
8. Mixed content: `http://` URLs of embedded resources (`script`/`img`/`iframe`/`source`/`embed`/`video`/
   `audio` src/srcset/poster, stylesheet `<link href>`, CSS `url()`, `data-bg`) are upgraded to `https://`
   for hosts known to serve https (Vimeo, YouTube, AddThis, cdn.monkplatform.com, *.rackcdn.com, Google
   Maps, Typekit, jsDelivr, …). Plain `<a href>` links are not touched. `http://img1.milestonechurch.com`
   (a long-gone 2010 share-button image on 6 old pages) is left as-is: unknown whether it serves https.

Copied theme JS: `build.py` patches `$.getScript()` targets in `site/_assets/js/**.js` that are not in
`site/` (`monk/helpers/billboard.js`, `form.js`, `countdown.js`, `lib/lighgallery.min.js`) to their Wayback
raw URL (`https://web.archive.org/web/<last capture from assets.txt>id_/https://milestonechurch.com<path>`),
so they no longer get the HTML 404 page ("Unexpected token '<'"). Once fetched into the asset cache they
are served locally again. Nothing else in the theme JS is changed.

Iframes (YouTube, Vimeo, maps, Subsplash, …) and external CDN assets (`cdn.monkplatform.com`,
`*.rackcdn.com`, Typekit, jsDelivr) stay as their original absolute URLs.

Known limits of a static copy: parts of a few pages were loaded by the CMS at runtime via AJAX
(e.g. the staff directory filter, some sermon/event lists) and will be empty or partial.

### SEO head fidelity (HEAD-DIFF.md)

`scripts/head_diff.py` compares, for every built page, the archived `<head>`'s `<title>`, `<meta>` (all
attributes), `<link>` (all attributes) and `<script type="application/ld+json">` (as parsed JSON), in
order, plus every body `<h1>`, with the built page (inventory pages and extra pages alike). It normalizes only:
- canonical: when the archived page has none, the built page must have **exactly one** canonical,
  `<link rel="canonical" href="https://milestonechurch.com<path>">`, and only that one is ignored; a missing,
  wrong or duplicate canonical is a difference (when the archive has a canonical it is compared as-is);
- Wayback artifacts, on the archived side only;
- in `<link href>` only: absolute milestonechurch.com == root-relative; `//host` / `http://` upgraded embed
  hosts == `https://`; and the Wayback fallback
  `https://web.archive.org/web/<digits>id_/https://milestonechurch.com/<path>` == `/<path>` **only** when
  `<path>` is a same-origin asset listed in `ASSETS-MISSING.md` as served from the Wayback fallback. Any other
  web.archive.org URL in a built head tag (another host, a non-listed asset, a page) is a difference;
- whitespace.

`<meta content>`
(og:*, twitter:*, description, keywords, robots, msapplication-*) and JSON-LD URLs are never rewritten
by build.py and are compared exactly. Verified by planting, in a throwaway copy of site/, a duplicate
canonical, a wrong canonical, an external stylesheet rewritten to a Wayback URL and a present asset
rewritten to a Wayback URL: each is reported (the previous version hid all four). Current result: 282 of
282 pages identical; the only rewrites the
normalizations hide are 19 `<link href>`s on old 2016–2017 pages (6 `am-site` favicons, 13 stylesheets)
pointing at the Wayback fallback because the asset is missing from site/ (kept deliberately, see
`ASSETS-MISSING.md`). `check.py` runs the same comparison and fails on any difference.

### Extra pages

Pages found later (e.g. in Google's index) that are not `ok` records in `../sitemap.json`. They are listed in
`scripts/extra_pages.py` (path, HTML file, capture date, source, note) with their raw archived HTML copied
into `archive-extra/`. `build.py` processes each exactly like a recovered page: same Wayback cleaning, URL
rewriting, forms handling, old-CMS shim, asset fallback, analytics kept as archived, self-referencing
canonical, and a `sitemap.xml` entry with lastmod = capture date (unless the page is noindex).
`build.py` aborts if an extra page is unreadable or is already an ok/none record in `sitemap.json`, and
asserts no legacy redirect uses its path; missing-page redirects only come from `none` records.
`check.py` compares the built title, meta description and robots with the archived file, runs the
analytics and head-diff comparisons on it, and fails if its file is not under `archive-extra/`, if a
redirect source shadows it, if its sitemap lastmod is not the capture date, or if `BROKEN-LINKS.md` lists it.

| path | archived HTML | capture | source | notes |
|---|---|---|---|---|
| `/keller-campus-events/list/` | `archive-extra/keller-campus-events__list.html` | 2026-08-13 (Wayback, `id_`) | google index | inventory status "not fetched"; indexable (in `sitemap.xml`, lastmod 2026-08-13); its two Monk CMS forms (`event_categories` filter, `module-search`) get the "temporarily unavailable" note like on `/keller-campus-events/`; header search / F1 login as on every page |

### /christmas

There is no Christmas page in this site any more: `/christmas` and `/christmas/` are 301s to
`https://christmas.milestonechurch.com/` (known legacy redirect list below), and the homepage banner
links there directly.

### Redirects

Each of the 123 inventory paths with no capture gets a 301 (with and without the trailing
slash) to its nearest recovered ancestor; if none, `/sermon/*` → `/messages/`,
`/event(s)/*` → `/events/`, `/staff*` → `/about/our-staff/`, else `/`. Targets are always built
pages. No redirects for the ~1,369 legacy paths or for old redirects with unknown destinations.

### REDIRECTS (known legacy redirects)

Separate from the missing-page redirects above (and not in `MISSING.md`, since these were never
pages): short redirect paths of the old CMS, linked site-wide, whose destinations were not in
the archive but have been verified by the operator. The list lives in
`scripts/legacy_redirects.py`; `build.py` writes each as a 301, with and without the trailing
slash, at the end of `site/_redirects` (under its own comment) and in `vercel.json`.

| path | redirects to (301) | verified |
|---|---|---|
| `/live`, `/live/` | `https://live.milestonechurch.com/` | live site confirmed up by the operator |
| `/mckinney`, `/mckinney/` | `/campuses/mckinney/` | recovered page |
| `/christmas`, `/christmas/` | `https://christmas.milestonechurch.com/` | operator request, 2026-12-15 (Christmas lives on its own subdomain) |

`check.py` enforces: an external (absolute URL) redirect target is allowed only for an entry in
that list; every internal target must be a built page; no redirect source may shadow a built
page; every listed legacy redirect must be present; none is listed in `MISSING.md`; and
`BROKEN-LINKS.md` lists no redirect source (links to a redirected path are not broken); and there is
no `site/christmas/` or `site/_christmas/`, `/christmas` is not in `sitemap.xml`, and the homepage banner
links only to `https://christmas.milestonechurch.com/`.
To add one, append it to `LEGACY_REDIRECTS` with a note on who verified it, add a row here,
rebuild, and run `check.py`.

## Deploy (documentation only — nothing here has been deployed)

Cloudflare Pages, preview:

```sh
wrangler pages deploy site --project-name milestone-web-legacy-preview --branch preview
```

Cloudflare Pages serves `/foo/` from `site/foo/index.html`, applies `site/_redirects`, and serves
`site/404.html` for unknown paths.

`vercel.json` (repo root) is the Vercel equivalent: `outputDirectory: site`, `trailingSlash: true`
and the same redirects with `statusCode: 301`. It is not used by Cloudflare.
