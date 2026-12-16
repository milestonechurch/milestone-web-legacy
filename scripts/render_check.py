#!/usr/bin/env python3
"""Local render check: serve site/ with http.server and load key pages in headless Chromium
(Playwright). Reports same-origin 404s, failed requests, console errors and whether the theme
stylesheet applied, and saves screenshots (outside the repo by default). Fully offline: every request
that is not to the local server (CDNs, embeds, Wayback fallback URLs) is aborted and only counted.

    python3 scripts/render_check.py [--out ../screenshots-local] [paths...]
"""
import argparse
import os
import socket
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

DEFAULT_PATHS = ["/", "/visit-milestone/", "/about/our-staff/", "/messages/", "/nonexistent-page/"]


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(C.SRC, "screenshots-local"))
    ap.add_argument("paths", nargs="*", default=DEFAULT_PATHS)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    port = free_port()
    srv = subprocess.Popen([sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1",
                            "--directory", C.SITE], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)
    base = f"http://127.0.0.1:{port}"
    problems = 0
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            try:
                browser = pw.chromium.launch()
            except Exception:  # noqa: BLE001  browser build mismatch: fall back to any installed Chromium/Chrome
                import glob
                cands = sorted(glob.glob(os.path.expanduser("~/.cache/ms-playwright/chromium_headless_shell-*/*/chrome-headless-shell"))) + \
                    sorted(glob.glob(os.path.expanduser("~/.cache/ms-playwright/chromium-*/*/chrome"))) + ["/usr/bin/google-chrome"]
                exe = next(c for c in cands if os.path.exists(c))
                browser = pw.chromium.launch(executable_path=exe)
            for path in args.paths:
                page = browser.new_page(viewport={"width": 1366, "height": 900})
                local_bad, errors, wb_blocked, ext_blocked, console_err, failed = [], [], [], [], [], []

                # offline: never leave 127.0.0.1. Wayback fallback URLs and other hosts are aborted and counted
                def route(r, _req=None, wb=wb_blocked, ext=ext_blocked):
                    u = r.request.url
                    if u.startswith(base) or u.startswith("data:"):
                        return r.continue_()
                    (wb if "web.archive.org" in u else ext).append(u)
                    return r.abort()
                page.route("**/*", route)
                cms_reqs = []
                page.on("request", lambda r: cms_reqs.append(r.url[len(base):]) if r.url.startswith(base) and
                        ("/monkcms.php" in r.url or "/_components/ajax/" in r.url) else None)
                page.on("console", lambda m: console_err.append(m.text[:160]) if m.type == "error" else None)
                page.on("requestfailed", lambda r: failed.append(r.url[len(base):]) if r.url.startswith(base) else None)
                page.on("response", lambda r: local_bad.append(f"{r.status} {r.url[len(base):]}")
                        if r.url.startswith(base) and r.status >= 400 else None)
                page.on("pageerror", lambda e: errors.append(str(e)[:160]))
                try:
                    resp = page.goto(base + path, wait_until="load", timeout=60000)
                except Exception as e:  # noqa: BLE001
                    print(f"{path}: LOAD FAILED {e}")
                    problems += 1
                    continue
                page.wait_for_timeout(2500)
                info = page.evaluate("""() => {
                    const sheets = [...document.styleSheets].map(s => s.href || 'inline');
                    const own = sheets.filter(h => h.includes('/_assets/css/styles.css'));
                    const nav = document.querySelector('#nav, nav#main ul, nav ul');
                    const ns = nav ? getComputedStyle(nav) : null;
                    const li = nav ? nav.querySelector('li') : null;
                    const ls = li ? getComputedStyle(li) : null;
                    return {title: document.title, ownCss: own.length,
                            navListStyle: ls ? ls.listStyleType : null, navDisplay: ns ? ns.display : null,
                            bodyFont: getComputedStyle(document.body).fontFamily.slice(0, 60),
                            h1: (document.querySelector('h1') || {}).innerText || null};
                }""")
                # shim self-test: what monkcms-dev.js / main.js would request must never reach the server, must
                # complete (XHR error, fetch 204, jQuery complete + ajaxStop), and tracker URLs must not match
                shim = page.evaluate("""() => new Promise(done => {
                    const r = {xhr: [], fetch: null, jq: [], stop: 0, matchedTrackers: []};
                    if (!window.__msCmsBlocked) { done({missing: true}); return; }
                    ['https://www.googletagmanager.com/gtm.js?id=GTM-TSR4422', 'https://www.google-analytics.com/analytics.js',
                     'https://analytics.google.com/g/collect', 'https://connect.facebook.net/en_US/fbevents.js',
                     'https://www.facebook.com/tr?id=176595329586839', 'https://stats.g.doubleclick.net/j/collect']
                        .forEach(u => { if (window.__msCmsBlocked(u)) r.matchedTrackers.push(u); });
                    const x = new XMLHttpRequest(); x.open('GET', '/monkcms.php?monkPopupNotification');
                    x.onreadystatechange = () => r.xhr.push('rs' + x.readyState); x.onerror = () => r.xhr.push('error');
                    x.onloadend = () => r.xhr.push('loadend:' + x.status); x.send();
                    fetch('/monkcms.php?monkPwaConfiguration').then(res => { r.fetch = res.status; }, e => { r.fetch = 'rejected'; });
                    if (window.jQuery) {
                        jQuery(document).one('ajaxStop', () => { r.stop++; });
                        jQuery.ajax({url: '/_components/ajax/ajax-campuses.php', complete: (j, st) => r.jq.push(st)});
                    }
                    setTimeout(() => done(r), 400);
                })""")
                shim_ok = (not shim.get("missing") and shim["xhr"][-2:] == ["error", "loadend:0"] and shim["fetch"] == 204
                           and not shim["matchedTrackers"] and (shim["jq"] == ["error"] and shim["stop"] == 1
                                                                  or path == "/nonexistent-page/"))
                page.wait_for_timeout(200)
                spinners = page.evaluate("""() => [...document.querySelectorAll('.loading')].filter(e => {
                    const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; }).map(e => e.id || e.className)""")
                shot = os.path.join(args.out, (path.strip("/").replace("/", "_") or "home") + ".png")
                page.screenshot(path=shot, full_page=False)
                status = resp.status if resp else None
                # http.server has no 404.html fallback; expected for the nonexistent path
                bad = [b for b in local_bad if not (path == "/nonexistent-page/" and b.endswith(path))]
                print(f"{path}: HTTP {status} title={info['title']!r} theme-css={info['ownCss']} "
                      f"nav-li-list-style={info['navListStyle']} body-font={info['bodyFont']!r}")
                for b in bad:
                    print(f"   local {b}")
                print(f"   old-CMS requests that reached the server: {len(cms_reqs)}; visible .loading elements: {spinners}")
                print(f"   shim self-test {'ok' if shim_ok else 'FAILED'}: {shim}")
                for b in failed:
                    print(f"   local request failed: {b}")
                if wb_blocked:
                    print(f"   wayback fallback requests blocked (not fetched): {len(wb_blocked)}")
                if ext_blocked:
                    hosts = sorted({u.split('/')[2] for u in ext_blocked if '//' in u})
                    print(f"   external requests blocked (offline check): {len(ext_blocked)} ({', '.join(hosts)})")
                for e in errors[:8]:
                    print(f"   js error: {e}")
                for e in [c for c in console_err if 'net::ERR_FAILED' not in c][:8]:
                    print(f"   console error: {e}")
                if bad or failed or cms_reqs or spinners or not shim_ok:
                    problems += 1
                page.close()
            browser.close()
    finally:
        srv.terminate()
    print(f"screenshots in {args.out}; pages with local 4xx: {problems}")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
