#!/usr/bin/env python3
"""Build the static navigation site.
   python build.py --base https://you.github.io/campus/
Reads data/building.json (+ data/floors/*), validates it, writes dist/."""
import argparse, json, shutil, sys, hashlib, html
from pathlib import Path
from collections import deque

ROOT = Path(__file__).parent

def validate(b):
    errs = []
    floors = {f["id"] for f in b["floors"]}
    ids = [n["id"] for n in b["nodes"]]
    if len(ids) != len(set(ids)): errs.append("duplicate node ids")
    idset = set(ids)
    for n in b["nodes"]:
        if n["floor"] not in floors: errs.append(f"node {n['id']}: unknown floor {n['floor']}")
    adj = {i: set() for i in idset}
    for e in b["edges"]:
        if e[0] not in idset or e[1] not in idset:
            errs.append(f"edge {e[:2]}: unknown node"); continue
        adj[e[0]].add(e[1]); adj[e[1]].add(e[0])
    seen, pids = set(), set()
    for p in b["places"]:
        if p["id"] in pids: errs.append(f"duplicate place id {p['id']}")
        pids.add(p["id"])
        if p["node"] not in idset: errs.append(f"place {p['id']}: unknown node {p['node']}")
    for pe in b.get("people", []):
        if pe["place"] not in pids: errs.append(f"person {pe['name']}: unknown place {pe['place']}")
    if idset:
        q, seen = deque([ids[0]]), {ids[0]}
        while q:
            for v in adj[q.popleft()]:
                if v not in seen: seen.add(v); q.append(v)
        if seen != idset: errs.append(f"disconnected nodes: {sorted(idset - seen)}")
    return errs

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://localhost:8000/", help="public URL the QR codes point to")
    ap.add_argument("--data", default=str(ROOT / "data/building.json"))
    a = ap.parse_args()
    b = json.loads(Path(a.data).read_text(encoding="utf-8"))
    errs = validate(b)
    if errs:
        print("Fix these first:\n - " + "\n - ".join(errs)); sys.exit(1)

    dist = ROOT / "dist"
    shutil.rmtree(dist, ignore_errors=True)
    shutil.copytree(ROOT / "viewer", dist)
    floors = Path(a.data).parent / "floors"
    if floors.exists(): shutil.copytree(floors, dist / "floors")
    (dist / "building.json").write_text(json.dumps(b, separators=(",", ":")), encoding="utf-8")
    (dist / ".nojekyll").write_text("")

    # QR codes + printable sheet
    try:
        import segno
    except ImportError:
        segno = None; print("pip install segno  (QR codes skipped)")
    if segno:
        (dist / "qr").mkdir()
        cells = []
        for p in b["places"]:
            url = a.base.rstrip("/") + "/#/p/" + p["id"]
            segno.make(url, error="m").save(dist / "qr" / f"{p['id']}.svg", scale=10, border=2)
            cells.append(f'<figure><img src="qr/{p["id"]}.svg" alt=""><figcaption><b>{html.escape(p["name"])}</b>'
                         f'<br>{p["id"]}</figcaption></figure>')
        (dist / "qr-sheet.html").write_text(
            "<!doctype html><meta charset=utf-8><title>QR sheet</title><style>"
            "body{font:14px system-ui;margin:12mm}main{display:grid;grid-template-columns:repeat(3,1fr);gap:8mm}"
            "figure{margin:0;text-align:center;break-inside:avoid;border:1px dashed #999;padding:4mm}"
            "img{width:50mm}</style><main>" + "".join(cells) + "</main>", encoding="utf-8")

    # offline cache list (service worker)
    files = sorted(str(f.relative_to(dist)) for f in dist.rglob("*")
                   if f.is_file() and not f.name.startswith(("qr-sheet", "sw.js")) and "qr/" not in str(f))
    ver = hashlib.md5(b"".join((dist / f).read_bytes() for f in files)).hexdigest()[:8]
    (dist / "sw.js").write_text(
        f"const V='nav-{ver}',F={json.dumps(['./'] + files)};\n"
        "self.addEventListener('install',e=>e.waitUntil(caches.open(V).then(c=>c.addAll(F)).then(()=>self.skipWaiting())));\n"
        "self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==V).map(x=>caches.delete(x)))).then(()=>clients.claim())));\n"
        "self.addEventListener('fetch',e=>e.respondWith(caches.match(e.request,{ignoreSearch:true}).then(r=>r||fetch(e.request))));\n")
    print(f"Built {len(b['places'])} places -> dist/   (preview: cd dist && python -m http.server 8000)")

main()
