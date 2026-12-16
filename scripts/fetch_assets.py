#!/usr/bin/env python3
"""Fetch every same-origin asset referenced by the recovered pages from the Wayback Machine.

- Scans the 283 status=="ok" pages for /_assets/, favicons and other milestonechurch.com-hosted
  non-HTML files (src/href/srcset/content/data-*/inline style url()), then recursively every
  url()/@import inside fetched CSS.
- Downloads https://web.archive.org/web/<ts>id_/https://milestonechurch.com<path> (curl -L, follows
  Wayback's redirect to the nearest capture) into asset-cache/files/<path>.
- Polite: 2 workers, >=5 s between requests per worker, exponential backoff on 429/5xx/timeouts,
  max 4 attempts per asset. Resumable: state in asset-cache/state.json, cached files never re-fetched.
- Priority: global theme files (used by ~every page) -> layout css/js -> everything else.

Usage: nice -n 10 python3 scripts/fetch_assets.py [--workers 2] [--retry-failed] [--dry-run]
"""
import argparse
import glob
import gzip
import json
import os
import queue
import random
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bs4 import BeautifulSoup  # noqa: E402
import common as C  # noqa: E402

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
MAX_ATTEMPTS = 4
GAP = 5.0
TEXT_EXT = {"css", "js", "svg", "json", "xml", "txt"}

lock = threading.Lock()
penalty_until = [0.0]


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def load_cdx_ts():
    """path -> latest capture timestamp from assets.txt."""
    out = {}
    with open(os.path.join(C.SRC, "assets.txt"), encoding="utf-8") as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) >= 3:
                out[parts[0]] = parts[2]
    return out


def save_state(state):
    tmp = C.CACHE_STATE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=1, sort_keys=True)
    os.replace(tmp, C.CACHE_STATE)


def seed_from_previous(state):
    """Reuse assets already fetched by the earlier attempt (from-milestone-dev/cache/raw-bin)."""
    for fn in glob.glob(os.path.join(C.SRC, "from-milestone-dev", "cache", "raw-bin", "*__milestonechurch.com_*")):
        base = os.path.basename(fn)
        ts, rest = base.split("__", 1)
        for path, st in state.items():
            if st.get("status") == "ok":
                continue
            if rest == "milestonechurch.com" + "".join(c if (c.isalnum() or c in "._-") else "_" for c in path):
                store(path, normalize_body(path, open(fn, "rb").read()))
                st.update(status="ok", ts=ts, reason="reused from-milestone-dev raw-bin", attempts=st.get("attempts", 0))
                log("seeded", path, "from", base)


def normalize_body(path, body):
    if body[:2] == b"\x1f\x8b":
        try:
            body = gzip.decompress(body)
        except OSError:
            pass
    return body


def looks_valid(path, body):
    if not body:
        return False, "empty body"
    ext = path.rsplit(".", 1)[-1].lower()
    head = body[:300].lstrip().lower()
    if ext not in ("html", "htm", "svg", "xml") and (head.startswith(b"<!doctype html") or head.startswith(b"<html")):
        return False, "got HTML instead of asset"
    return True, ""


def store(path, body):
    dest = C.cache_file(path)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with open(dest + ".part", "wb") as f:
        f.write(body)
    os.replace(dest + ".part", dest)


def curl(url):
    fd, tmp = tempfile.mkstemp(prefix="wbasset-")
    os.close(fd)
    try:
        p = subprocess.run(
            ["curl", "-sS", "-L", "--max-time", "60", "--compressed", "-A", UA,
             "-o", tmp, "-w", "%{http_code}", url],
            capture_output=True, text=True)
        code = p.stdout.strip()[-3:] if p.stdout.strip() else "000"
        with open(tmp, "rb") as f:
            body = f.read()
        return int(code) if code.isdigit() else 0, body, p.stderr.strip()[:200]
    finally:
        os.remove(tmp)


# Runtime-loaded CMS fragments (GET by the theme's main.js) that Wayback captured. Saved at the path
# without the query; a static host then serves the same archived fragment to the original request.
# path -> (timestamp, original URL)
EXTRA_COMPONENTS = {
    "/_components/ajax/ajax-campuses.php":
        ("20250225062115", "https://milestonechurch.com/_components/ajax/ajax-campuses.php"),
    "/_components/ajax/ajax-staff-filter.php":
        ("20250221042901", "https://milestonechurch.com/_components/ajax/ajax-staff-filter.php?home=%2Fabout%2Four-staff&group=all"),
}


def discover(state, cdx_ts):
    """Find all asset refs across the ok pages; merge into state (keeps progress)."""
    pages = {}
    for rec in C.ok_records():
        soup = BeautifulSoup(C.read_html(rec), "lxml")
        for p in C.asset_paths_in_html(soup):
            pages.setdefault(p, set()).add(rec["path"])
    for p, pg in pages.items():
        st = state.setdefault(p, {"status": "pending", "attempts": 0})
        st["pages"] = sorted(pg)
        st["priority"] = C.asset_priority(p, len(pg))
        st["cdx_last"] = cdx_ts.get(p)
    for p, (ts, orig) in EXTRA_COMPONENTS.items():
        st = state.setdefault(p, {"status": "pending", "attempts": 0})
        st.update(priority=1, orig=[ts, orig], pages=st.get("pages", []), cdx_last=ts)
    # CSS children of already-cached CSS
    for p in list(state):
        add_css_children(state, p, cdx_ts)
    return state


JS_ASSET_RE = re.compile(r"""['"](/_assets/[A-Za-z0-9_./-]+\.(?:js|css|png|jpe?g|gif|svg|woff2?|ttf|eot))['"?]""")


def add_css_children(state, path, cdx_ts):
    """Children of a cached CSS (url()/@import) or JS file (literal '/_assets/...' paths that the
    theme scripts load at runtime, e.g. main.js -> helpers/billboard.js)."""
    if not path.endswith((".css", ".js")) or state[path].get("status") != "ok":
        return []
    try:
        txt = open(C.cache_file(path), encoding="utf-8", errors="replace").read()
    except OSError:
        return []
    new = []
    kids = C.css_refs(txt, path) if path.endswith(".css") else set(JS_ASSET_RE.findall(txt)) if path.startswith("/_assets/") else set()
    for child in kids:
        st = state.get(child)
        if st is None:
            st = state[child] = {"status": "pending", "attempts": 0, "pages": [],
                                 "priority": state[path].get("priority", 2), "cdx_last": cdx_ts.get(child)}
            new.append(child)
        refs = set(st.get("css_parents", [])) | {path}
        st["css_parents"] = sorted(refs)
        st["priority"] = min(st.get("priority", 2), state[path].get("priority", 2))
        if not st["pages"]:
            st["pages"] = state[path].get("pages", [])
    return new


def load_cdx_originals():
    """path -> [(ts, original_url)] newest first, from the per-year CDX pulls (non-HTML, status 200).
    Many assets were archived with their cache-busting query (e.g. icons.ttf?h5a1ha), which
    Wayback needs verbatim."""
    out = {}
    for fn in sorted(glob.glob(os.path.join(C.SRC, "cdx", "milestonechurch.com-*.json"))):
        try:
            rows = json.load(open(fn, encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for row in rows:
            if len(row) < 4 or row[0] == "original" or row[2] != "200" or row[3].startswith("text/html"):
                continue
            sp = C.same_origin_path(row[0])
            if sp:
                out.setdefault(sp[0], set()).add((row[1], row[0]))
    return {k: sorted(v, reverse=True) for k, v in out.items()}


CDX_ORIG = {}


def candidates(path, st):
    """Ordered (ts, original URL) forms to try; each 404 moves to the next one."""
    orig = CDX_ORIG.get(path, [])
    if st.get("orig"):
        orig = [tuple(st["orig"])] + list(orig)
    c = list(orig[:2])
    c.append((st.get("cdx_last") or "20260101000000", C.ORIGIN + path))
    c.append(("20260101000000", C.ORIGIN + path))
    c.extend(orig[2:3])
    seen, out = set(), []
    for x in c:
        if x not in seen:
            seen.add(x)
            out.append(x)
    return out


def fetch_one(path, st):
    cands = candidates(path, st)
    ts, orig = cands[min(st.get("misses", 0), len(cands) - 1)]
    url = f"https://web.archive.org/web/{ts}id_/{orig}"
    code, body, err = curl(url)
    return code, body, err, ts


def worker(wid, q, state, cdx_ts, stop):
    while not stop.is_set():
        try:
            _, path = q.get(timeout=2)
        except queue.Empty:
            return
        st = state[path]
        if st["status"] == "ok" or os.path.exists(C.cache_file(path)) and st["status"] == "ok":
            continue
        st["misses"] = 0
        while st["attempts"] < MAX_ATTEMPTS + 2 and st["misses"] < min(MAX_ATTEMPTS, len(candidates(path, st))):
            wait = penalty_until[0] - time.time()
            if wait > 0:
                time.sleep(wait)
            st["attempts"] += 1
            t0 = time.time()
            code, body, err, ts = fetch_one(path, st)
            body = normalize_body(path, body) if code == 200 else body
            ok, why = looks_valid(path, body) if code == 200 else (False, f"HTTP {code}" + (f" {err}" if err else ""))
            if ok:
                store(path, body)
                with lock:
                    st.update(status="ok", ts=ts, reason="", bytes=len(body))
                    new = add_css_children(state, path, cdx_ts)
                    for n in new:
                        q.put((state[n]["priority"], n))
                    save_state(state)
                log(f"[w{wid}] OK {path} ({len(body)} B){' +' + str(len(new)) + ' css refs' if new else ''}")
                break
            st["reason"] = why
            log(f"[w{wid}] FAIL {path} attempt {st['attempts']}: {why}")
            if code in (404, 403, 410) or (code == 200 and not ok):
                # no capture under this URL form: next attempt tries another original/timestamp
                st["misses"] = st.get("misses", 0) + 1
                time.sleep(GAP)
                continue
            # 429 / 5xx / timeouts / resets: exponential backoff, shared
            back = min(300, 10 * (2 ** st["attempts"])) + random.uniform(0, 5)
            if code == 429:
                penalty_until[0] = max(penalty_until[0], time.time() + back)
            time.sleep(back)
            elapsed = time.time() - t0
            if elapsed < GAP:
                time.sleep(GAP - elapsed)
        else:
            pass
        with lock:
            if st["status"] != "ok":
                st["status"] = "failed"
            save_state(state)
        time.sleep(GAP)


def refetch_corrupt_pages():
    """Some archived page files are gzip bodies saved after a lossy UTF-8 decode (unreadable).
    Re-download those captures (same timestamp/URL as sitemap.json) into asset-cache/html-refetch/."""
    out_dir = os.path.join(C.CACHE, "html-refetch")
    os.makedirs(out_dir, exist_ok=True)
    for rec in C.ok_records():
        raw = open(os.path.join(C.SRC, rec["html_file"]), "rb").read()
        if not (raw[:2] == b"\x1f\xef" or (b"\x00" in raw[:2000] and b"<html" not in raw[:5000].lower())):
            continue
        dest = os.path.join(out_dir, os.path.basename(rec["html_file"]))
        if os.path.exists(dest):
            log("page already re-fetched:", rec["path"])
            continue
        url = f"https://web.archive.org/web/{rec['capture_used']}id_/{rec['capture_url']}"
        for attempt in range(1, MAX_ATTEMPTS + 3):
            code, body, err = curl(url)
            body = normalize_body(rec["path"] + "x.html", body)
            if code == 200 and b"<html" in body[:5000].lower():
                with open(dest, "wb") as f:
                    f.write(body)
                log("OK page", rec["path"], len(body))
                break
            log(f"FAIL page {rec['path']} attempt {attempt}: HTTP {code} {err}")
            time.sleep(min(300, 10 * 2 ** attempt) if code != 404 else GAP)
        time.sleep(GAP)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pages", action="store_true", help="only re-fetch corrupt archived page HTML")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--retry-failed", action="store_true", help="reset failed assets and try again")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    if args.pages:
        refetch_corrupt_pages()
        return
    os.makedirs(C.CACHE_FILES, exist_ok=True)
    cdx_ts = load_cdx_ts()
    CDX_ORIG.update(load_cdx_originals())
    state = C.load_state()
    # trust the cache on disk
    for p, st in state.items():
        if st.get("status") == "ok" and not os.path.exists(C.cache_file(p)):
            st.update(status="pending", attempts=0)
    discover(state, cdx_ts)
    seed_from_previous(state)
    for p in list(state):
        add_css_children(state, p, cdx_ts)
    if args.retry_failed:
        for st in state.values():
            if st["status"] == "failed":
                st.update(status="pending", attempts=0)
    save_state(state)
    todo = sorted((st["priority"], p) for p, st in state.items() if st["status"] == "pending")
    log(f"{len(state)} assets known, {sum(1 for s in state.values() if s['status'] == 'ok')} cached, {len(todo)} to fetch")
    if args.dry_run:
        for t in todo:
            print(t)
        return
    q = queue.PriorityQueue()
    for t in todo:
        q.put(t)
    stop = threading.Event()
    threads = []
    for i in range(args.workers):
        t = threading.Thread(target=worker, args=(i, q, state, cdx_ts, stop), daemon=True)
        t.start()
        threads.append(t)
        time.sleep(GAP / 2)
    for t in threads:
        t.join()
    save_state(state)
    ok = sum(1 for s in state.values() if s["status"] == "ok")
    failed = [p for p, s in state.items() if s["status"] == "failed"]
    log(f"DONE: {ok} ok, {len(failed)} failed, {sum(1 for s in state.values() if s['status'] == 'pending')} pending")
    for p in failed:
        log("  failed:", p, state[p].get("reason"))


if __name__ == "__main__":
    main()
