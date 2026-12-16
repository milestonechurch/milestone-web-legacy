# Dynamic content (old-CMS runtime calls)

Parts of the old site were filled at runtime from the CMS (`/_components/ajax/*.php`, `/monkcms.php?...`).
None of that exists on a static host. build.py inserts a small inline shim in every archived page's
`<head>` (right after `<meta charset>`, or first in `<head>` on the 6 pages without one). It matches only
same-origin URLs whose path is exactly `/monkcms.php` or starts with `/_components/ajax/` (never another
origin such as googletagmanager.com, google-analytics.com or connect.facebook.net). Matching XHRs are
not sent and complete at once as a network error (status 0; jQuery's error/complete/ajaxStop handlers
run); matching fetch() calls resolve an empty 204 response. A style rule hides the loaders of the
widgets those calls fed. Details per widget:

| marker in page | script | endpoint | what the static build does | pages |
|---|---|---|---|---|
| `widget-campuses-load` | main.js campusLoad() | `/_components/ajax/ajax-campuses.php` | replaced by static campus list copied from the four campus pages (see below) | 3: /campuses/ /visit-milestone/ /visit/ |
| `feat-events-rotator` | main.js | `/_components/ajax/ajax-feat-events-rotator.php` | request completed empty by the shim; the empty rotator (and its spinner) is hidden | 4: /campuses/argyle/ /campuses/haslet/ /campuses/keller/ /campuses/mckinney/ |
| `managedmissions-filter` | main.js monklets() | `/_components/ajax/ajax-missiontrips.php (+ ajax-missionprofiles.php)` | request completed empty by the shim; the empty filter (and its spinner) is hidden | 1: /ministries/missions/support-team-member/ |
| `data-locationslink` | main.js | `/_components/ajax/ajax-locationslink.php` | request completed empty by the shim; links keep their archived href | 6: /argyle-campus-events/ /haslet-campus-events/ /keller-campus-events/ /keller-campus-events/list/ /mckinney-campus-events/ /mckinney-campus/mckinney-events/ |
| `play-video-lightbox` | main.js | `/_components/ajax/ajax-video-lightbox.php` | request completed empty by the shim (click does nothing) | 0: (none) |
| `slick-video` | layouts/mcms_campuses.js | `/_components/ajax/ajax-rotator-media.php` | request completed empty by the shim (click does nothing) | 0: (none) |
| `e4-featured-events` | layouts/mcms_campuses.js | `/_components/ajax/events_4/ajax-e4-layout-featured.php` | request completed empty by the shim; results loader hidden | 0: (none) |
| `mcms_sermons` | layouts/mcms_sermons(-new).js | `/_components/ajax/ajax-sermon-media.php` | request completed empty by the shim (sermon media player swap on click does nothing; archived embeds stay) | 188: /messages/ /sermon/3-areas-that-help-dad-win/ /sermon/3-challenges-we-all-face-in-discovering-our-true-identity/ /sermon/3-reasons-we-miss-gods-kingdom/ /sermon/3-threats-to-our-families-that-keep-us-from-gods-promises/ /sermon/3-ways-to-better-understand-the-bible/ (+182 more) |
| `mcms_staff` | layouts/mcms_staff.js | `/_components/ajax/ajax-staff-filter.php, ajax-staff-search.php` | request completed empty by the shim (staff filter/search does nothing; the archived staff list stays) | 5: /about/our-staff/ /about/our-staff/member/1391083/ /about/our-staff/member/1391162/ /about/our-staff/member/1391166/ /about/our-staff/member/1391167/ |
| `mcms_missions` | layouts/mcms_missions.js | `/_components/ajax/ajax-missions-local.php, ajax-missions-global.php` | request completed empty by the shim (missions filter does nothing; archived list stays) | 2: /ministries/missions/ /ministries/missions/serve-day-2019/ |
| `monkcms-dev.js` | https://my.ekklesia360.com/Clients/monkcms-dev.js (external) | `/monkcms.php?monkPopupNotification, /monkcms.php?monkPwaConfiguration` | request completed empty by the shim | 276: / /about/meet-pastor-jeff/ /about/our-staff/ /about/our-staff/member/1391083/ /about/our-staff/member/1391162/ /about/our-staff/member/1391166/ (+270 more) |

## Static campus list

`<div class="widget-campuses-load">` (filled by `ajax-campuses.php`, never captured by Wayback) is
replaced by the campus widget contents copied verbatim from each archived campus page's billboard (name,
service times, address, phone, Plan Your Visit / Directions buttons), in nav order /campuses/keller/, /campuses/mckinney/, /campuses/haslet/, /campuses/argyle/; only the campus name's `<h1>` becomes an `<h3>` linking to the campus page.

Pages: /campuses/, /visit-milestone/, /visit/

## Theme helper scripts

`$.getScript()` targets missing from site/ now load from their Wayback raw URL (ts = last capture in
assets.txt) instead of getting the HTML 404 page:

- `/_assets/js/monk/main.js`: `/_assets/js/monk/helpers/billboard.js` -> https://web.archive.org/web/20260618105406id_/https://milestonechurch.com/_assets/js/monk/helpers/billboard.js
- `/_assets/js/monk/main.js`: `/_assets/js/monk/helpers/form.js` -> https://web.archive.org/web/20260826122647id_/https://milestonechurch.com/_assets/js/monk/helpers/form.js
- `/_assets/js/monk/main.js`: `/_assets/js/monk/helpers/countdown.js` -> https://web.archive.org/web/20260612072915id_/https://milestonechurch.com/_assets/js/monk/helpers/countdown.js
- `/_assets/js/monk/main.js`: `/_assets/js/lib/lighgallery.min.js` -> https://web.archive.org/web/20250917225625id_/https://milestonechurch.com/_assets/js/lib/lighgallery.min.js
