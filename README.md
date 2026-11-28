# Zoro

QR-code indoor navigation for a building or campus. Draw the map once, print one QR code per room, and visitors scan a code to search, find a room or get a route. It builds to a static site that works offline.

**Live demo:** https://uditbaliyan.github.io/Zoro/ (after you enable Pages, see below)

## Quick start

```bash
make test                                   # run the build tests
make serve                                  # build and preview at http://localhost:8000
open navgen/editor.html                     # draw your own map, export building.json
```

Replace `navgen/data/building.json` with your export, then push to `main`.

## Publish on GitHub Pages

1. Repo **Settings → Pages → Source: GitHub Actions** (one time).
2. Push to `main`. The workflow runs the tests, builds, and deploys.
3. Open `https://<you>.github.io/Zoro/`, then print `qr-sheet.html` from the build output.

Pull requests run the tests but do not deploy. For a custom domain, set a repository variable `BASE_URL` (QR codes encode this address, so decide it before printing).

## Layout

| Path | What it is |
| --- | --- |
| `navgen/editor.html` | Map editor. Export `building.json`. |
| `navgen/data/building.json` | The map data. |
| `navgen/build.py` | Validates and builds the site and QR codes into `navgen/dist/`. |
| `navgen/viewer/` | The visitor app (installable, offline). |
| `navgen/tests/` | Build tests. |

Full workflow: [`navgen/README.md`](navgen/README.md). Licensed under MIT.
