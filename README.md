# milestone-web-legacy

A static rebuild of the old **milestonechurch.com** (Milestone Church, Ekklesia 360 / Monk CMS),
served from the archived HTML as-is. It is a stop-gap so the full old site is back online
while the temporary Christmas one-pager stays reachable at `/christmas/`.

- **Source:** public Wayback Machine captures only (raw `id_` HTML, 283 recovered pages, newest
  capture per path, mostly 2025–2026). Inventory and raw HTML live one directory up
  (`../sitemap.json`, `../archive/html/`); see `../README.md` there. No content was written by hand
  except the small notices listed below.
- **Output:** `site/` is the deployable static site and is committed, so the repo deploys as-is.

## Layout

| path | what |
|---|---|
| `site/index.html`, `site/<path>/index.html` | the 283 recovered pages (paths as in `sitemap.json`, trailing slash) |
| `site/christmas/` + `site/_christmas/` | Christmas 2026 page built from the temporary one-page site, with its images/fonts |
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
| `scripts/` | the pipeline (below); `scripts/legacy_redirects.py` is the list of known legacy redirects |

## Rebuild

Python 3 with `beautifulsoup4` + `lxml`; `curl` for fetching. Run from the repo root:

```sh
# 1. (only if the asset cache is empty or incomplete) fetch theme assets from Wayback.
#    Polite + resumable: 2 workers, >=5 s gaps, backoff, max ~4 tries per asset.
#    Cache: ../asset-cache/files/ (state in ../asset-cache/state.json). Takes a while.
nice -n 10 python3 scripts/fetch_assets.py            # add --retry-failed to retry given-up assets
nice -n 10 python3 scripts/fetch_assets.py --pages    # re-fetch the 2 archived pages whose saved HTML is corrupt
python3 scripts/fetch_christmas.py                    # images/fonts of the temp Christmas site

# 2. regenerate site/ and the reports (one command)
python3 scripts/build.py --strip-analytics           # preview build (what is committed)
python3 scripts/build.py                             # production build (analytics kept)

# 3. offline checks (non-zero exit on failure)
python3 scripts/check.py

# 4. (optional) headless render check, fully offline (off-host requests are aborted and counted)
python3 scripts/render_check.py / /visit-milestone/ /about/our-staff/ /messages/ /christmas/
```

`build.py` deletes and regenerates `site/` entirely from the sources and the caches, so the
caches in `../asset-cache/` must be present (re-run the fetch scripts if not; they skip anything
already cached). Override source/cache locations with `MILESTONE_SRC` / `MILESTONE_ASSET_CACHE`.

### Analytics flag

The archived pages contain Google Tag Manager (GTM-WWSL285, GTM-TSR4422), Google Analytics
(UA-96093644-1, G-TV3RHDH95L, AW-1000227686) and the Facebook pixel. By default `build.py` keeps
them untouched. `--strip-analytics` removes those loader scripts and their `<noscript>` beacons
so preview traffic does not pollute the church's analytics.

**The committed `site/` is a preview build (`--strip-analytics`). Before going live on
milestonechurch.com, rebuild without the flag (`python3 scripts/build.py`), run `check.py`, and
commit.** `check.py` prints which mode the last build used.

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
5. Homepage only: a small banner above the old header linking to `/christmas/` and
   `https://christmas.milestonechurch.com/`.

6. Old-CMS runtime calls (details and per-page list in `DYNAMIC.md`): a small inline script + style is
   inserted as the first thing in every archived page's `<head>`. It drops XHR/fetch requests to
   `/monkcms.php` (the `?monkPopupNotification` / `?monkPwaConfiguration` calls come from the external
   `my.ekklesia360.com/Clients/monkcms-dev.js`, which we cannot patch) and `/_components/ajax/*` (from
   `main.js` and `layouts/*.js`): they are never sent and never complete, so there are no 404s or console
   errors. The loaders of the widgets those calls fed (`#feat-events-rotator`, `#managedmissions-filter`, …)
   are hidden.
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

### /christmas/

Built from the temporary one-page site (`../from-milestone-dev/inv/temp-home.html`, live at
milestonechurch.com in Dec 2026): same text, links, inline styles and scripts. Its images,
fonts and favicon were downloaded from `https://milestone-onepage.vercel.app/` into
`site/_christmas/`. Changes: title "Christmas at Milestone Church", canonical
`https://milestonechurch.com/christmas/`, `og:image` points at the local copy
(`https://milestonechurch.com/_christmas/img/share-christmas.jpg`), `/give` → `/give/`, and the
call to the temp site's `/api/latest` endpoint (which does not exist here) is disabled, so the
message already on the page is shown. Links to `https://www.christmas.milestonechurch.com/` are kept.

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

`check.py` enforces: an external (absolute URL) redirect target is allowed only for an entry in
that list; every internal target must be a built page; no redirect source may shadow a built
page; every listed legacy redirect must be present; none is listed in `MISSING.md`; and
`BROKEN-LINKS.md` lists no redirect source (links to a redirected path are not broken).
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
