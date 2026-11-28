#!/usr/bin/env python3
"""Build the static navigation site.
   python build.py --base https://you.github.io/campus/
Reads data/building.json (+ data/floors/*), validates it, writes dist/."""
import argparse, json, shutil, sys, hashlib, html, re, base64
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
    nfloor = {n["id"]: n["floor"] for n in b["nodes"]}
    for p in b["places"]:
        if p["id"] in pids: errs.append(f"duplicate place id {p['id']}")
        pids.add(p["id"])
        if not re.fullmatch(r"[A-Za-z0-9_-]+", str(p["id"])):
            errs.append(f"place id {p['id']!r}: use only letters, digits, - and _ (it goes into the QR link)")
        node = p.get("node")
        if node not in idset: errs.append(f"place {p['id']}: unknown node {node!r}")
        elif p.get("floor") is not None and p["floor"] != nfloor[node]:
            errs.append(f"place {p['id']}: on floor {p['floor']} but its node {node} is on floor {nfloor[node]}")
    for pe in b.get("people", []):
        if pe["place"] not in pids: errs.append(f"person {pe['name']}: unknown place {pe['place']}")
    if idset:
        q, seen = deque([ids[0]]), {ids[0]}
        while q:
            for v in adj[q.popleft()]:
                if v not in seen: seen.add(v); q.append(v)
        if seen != idset: errs.append(f"disconnected nodes: {sorted(idset - seen)}")
    return errs

def campus_errors(bs):
    seen, errs = {}, []
    for b in bs:
        for p in b["places"]:
            if p["id"] in seen: errs.append(f"place id {p['id']} is used in both '{seen[p['id']]}' and '{b.get('name')}'")
            seen[p["id"]] = b.get("name")
    return errs

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://localhost:8000/", help="public URL the QR codes point to")
    ap.add_argument("--data", default=str(ROOT / "data/building.json"))
    ap.add_argument("--out", default=str(ROOT / "dist"), help="output folder (it is deleted and recreated)")
    a = ap.parse_args()
    d = json.loads(Path(a.data).read_text(encoding="utf-8"))
    bs = d["buildings"] if "buildings" in d else [d]      # one building or a whole campus
    errs = []
    for b in bs:
        errs += [(f"[{b.get('name')}] " if len(bs) > 1 else "") + e for e in validate(b)]
    if len(bs) > 1:
        errs += campus_errors(bs)
        bids = {b.get("id") for b in bs}
        errs += [f"site: unknown building id {k!r}" for k in (d.get("site") or {}).get("pos", {}) if k not in bids]
        for b in bs:
            if not any(n.get("kind") == "entrance" for n in b["nodes"]):
                print(f"Warning: building '{b.get('name')}' has no entrance node, so routes between buildings will start from its first node")
    datadir = Path(a.data).parent
    for im, what in [(f.get("image"), f"floor {f.get('name')}") for b in bs for f in b["floors"]] + [((d.get("site") or {}).get("image"), "site map")]:
        if im and not im.startswith(("data:", "http")) and not (datadir / im).exists():
            errs.append(f"{what}: image file {im!r} not found next to the data file")
    places = [dict(p, building=b.get("name")) for b in bs for p in b["places"]]
    if errs:
        print("Fix these first:\n - " + "\n - ".join(errs)); sys.exit(1)

    dist = Path(a.out)
    if dist.resolve() in (ROOT.resolve(), datadir.resolve(), Path.cwd().resolve()):
        print(f"Refusing to use {dist} as the output folder, because it is deleted first."); sys.exit(1)
    shutil.rmtree(dist, ignore_errors=True)
    shutil.copytree(ROOT / "viewer", dist)
    floors = Path(a.data).parent / "floors"
    if floors.exists(): shutil.copytree(floors, dist / "floors")
    (dist / "floors").mkdir(exist_ok=True)
    def extract(obj, name):                      # images loaded in the editor are embedded; make them real files
        m = re.match(r"data:image/([\w.+-]+);base64,(.*)$", obj.get("image") or "", re.S)
        if m:
            ext = {"svg+xml": "svg", "jpeg": "jpg"}.get(m.group(1), m.group(1))
            (dist / "floors" / f"{name}.{ext}").write_bytes(base64.b64decode(m.group(2)))
            obj["image"] = f"floors/{name}.{ext}"
    for i, b in enumerate(bs):
        for p in b["places"]: p.pop("manual", None)   # editor-only flag
        for f in b["floors"]: extract(f, f"{b.get('id') or 'b' + str(i)}-floor{f['id']}")
    if d.get("site"): extract(d["site"], "site")
    (dist / "building.json").write_text(json.dumps(d, separators=(",", ":")), encoding="utf-8")
    (dist / ".nojekyll").write_text("")

    # QR codes + printable sheet
    try:
        import segno
    except ImportError:
        segno = None; print("pip install segno  (QR codes skipped)")
    if segno:
        (dist / "qr").mkdir()
        cells = []
        for p in places:
            url = a.base.rstrip("/") + "/#/p/" + p["id"]
            segno.make(url, error="m").save(dist / "qr" / f"{p['id']}.svg", scale=10, border=2)
            cells.append(f'<figure><img src="qr/{p["id"]}.svg" alt=""><figcaption><b>{html.escape(p["name"])}</b>'
                         f'<br>{html.escape(p["building"] or "") if len(bs) > 1 else ""}{"<br>" if len(bs) > 1 else ""}{p["id"]}</figcaption></figure>')
        (dist / "qr-sheet.html").write_text(
            "<!doctype html><meta charset=utf-8><title>QR sheet</title><style>"
            "body{font:14px system-ui;margin:12mm}main{display:grid;grid-template-columns:repeat(3,1fr);gap:8mm}"
            "figure{margin:0;text-align:center;break-inside:avoid;border:1px dashed #999;padding:4mm}"
            "img{width:50mm}</style><main>" + "".join(cells) + "</main>", encoding="utf-8")

    # offline cache list (service worker)
    files = sorted(f.relative_to(dist).as_posix() for f in dist.rglob("*")
                   if f.is_file() and not f.name.startswith(("qr-sheet", "sw.js"))
                   and f.relative_to(dist).parts[0] != "qr")
    ver = hashlib.md5(b"".join((dist / f).read_bytes() for f in files)).hexdigest()[:8]
    (dist / "sw.js").write_text(
        f"const V='nav-{ver}',F={json.dumps(['./'] + files)};\n"
        "self.addEventListener('install',e=>e.waitUntil(caches.open(V).then(c=>c.addAll(F)).then(()=>self.skipWaiting())));\n"
        "self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==V).map(x=>caches.delete(x)))).then(()=>clients.claim())));\n"
        "self.addEventListener('fetch',e=>{if(e.request.method!=='GET')return;e.respondWith(caches.match(e.request,{ignoreSearch:true}).then(r=>r||fetch(e.request).catch(()=>e.request.mode==='navigate'?caches.match('./'):Response.error())))});\n")
    print(f"Built {len(places)} places -> dist/   (preview: cd dist && python -m http.server 8000)")

if __name__ == "__main__":
    main()
