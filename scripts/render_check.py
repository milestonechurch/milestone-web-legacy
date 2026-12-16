#!/usr/bin/env python3
"""Local render check: serve site/ with http.server and load key pages in headless Chromium
(Playwright). Reports same-origin 404s and whether the theme stylesheet applied, and saves
screenshots (outside the repo by default).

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

DEFAULT_PATHS = ["/", "/about/our-staff/", "/visit-milestone/", "/messages/", "/christmas/", "/nonexistent-page/"]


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
                local_bad, errors, wb_blocked = [], [], []
                # never hit web.archive.org from the check: Wayback fallback asset URLs are aborted and counted
                page.route("**://web.archive.org/**",
                           lambda route: (wb_blocked.append(route.request.url), route.abort()))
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
                shot = os.path.join(args.out, (path.strip("/").replace("/", "_") or "home") + ".png")
                page.screenshot(path=shot, full_page=False)
                status = resp.status if resp else None
                # http.server has no 404.html fallback; expected for the nonexistent path
                bad = [b for b in local_bad if not (path == "/nonexistent-page/" and b.endswith(path))]
                print(f"{path}: HTTP {status} title={info['title']!r} theme-css={info['ownCss']} "
                      f"nav-li-list-style={info['navListStyle']} body-font={info['bodyFont']!r}")
                for b in bad:
                    print(f"   local {b}")
                if wb_blocked:
                    print(f"   wayback fallback requests blocked (not fetched): {len(wb_blocked)}")
                for e in errors[:5]:
                    print(f"   js error: {e}")
                if bad:
                    problems += 1
                page.close()
            browser.close()
    finally:
        srv.terminate()
    print(f"screenshots in {args.out}; pages with local 4xx: {problems}")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
