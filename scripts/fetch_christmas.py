#!/usr/bin/env python3
"""Download the images/fonts referenced by the temporary Christmas one-page site
(from-milestone-dev/inv/temp-home.html) from its public host https://milestone-onepage.vercel.app/
into asset-cache/christmas/<path>. Public GETs only, one at a time, cached (never re-downloaded).

Usage: python3 scripts/fetch_christmas.py
"""
import os
import re
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

HOST = "https://milestone-onepage.vercel.app"
TEMP = os.path.join(C.SRC, "from-milestone-dev", "inv", "temp-home.html")
OUT = os.path.join(C.CACHE, "christmas")
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"


def referenced_paths(html):
    paths = set(re.findall(r"""["'(]((?:/img|/fonts)/[A-Za-z0-9._-]+\.[a-z0-9]+)""", html))
    paths.add("/favicon.ico")
    # built in JS: '/img/xmas-ccc-'+photo+'.webp' with photo '6' for the active mode 'b'
    m = re.search(r"var q=new URLSearchParams\(location.search\), m='(\w)'", html)
    photo = re.search(r"var photo=\{([^}]*)\}", html)
    if m and photo:
        pm = dict(re.findall(r"(\w):'(\d+)'", photo.group(1)))
        if m.group(1) in pm:
            paths.add(f"/img/xmas-ccc-{pm[m.group(1)]}.webp")
    for og in re.findall(r'content="https://milestone-onepage\.vercel\.app(/[^"]+)"', html):
        paths.add(og)
    return sorted(paths)


def main():
    html = open(TEMP, encoding="utf-8").read()
    paths = referenced_paths(html)
    failed = []
    for p in paths:
        dest = os.path.join(OUT, p.lstrip("/"))
        if os.path.exists(dest) and os.path.getsize(dest) > 0:
            continue
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        ok = False
        for attempt in range(4):
            r = subprocess.run(["curl", "-sS", "-L", "--max-time", "60", "-A", UA, "-o", dest + ".part",
                                "-w", "%{http_code}", HOST + p], capture_output=True, text=True)
            code = r.stdout.strip()
            if code == "200" and os.path.getsize(dest + ".part") > 0:
                os.replace(dest + ".part", dest)
                ok = True
                print("OK", p, os.path.getsize(dest))
                break
            print("FAIL", p, code, r.stderr.strip()[:120])
            if code == "404":
                break
            time.sleep(2 ** attempt * 3)
        if not ok:
            failed.append(p)
            if os.path.exists(dest + ".part"):
                os.remove(dest + ".part")
        time.sleep(1)
    print(f"{len(paths) - len(failed)}/{len(paths)} christmas assets cached; failed: {failed}")


if __name__ == "__main__":
    main()
