# Zoro

QR-code indoor navigation for a building or campus. You draw the map once, print one QR code per room, and visitors scan a code to search, find a room or get a route. It builds to a static site that works offline.

Everything lives in [`navgen/`](navgen/):

| Path | What it is |
|---|---|
| `navgen/editor.html` | Map editor. Draw rooms and corridors, add info, test search and routes, export `building.json`. |
| `navgen/data/building.json` | The map data (floors, nodes, edges, places, people). |
| `navgen/build.py` | Validates the data and builds the site and QR codes into `navgen/dist/`. |
| `navgen/viewer/` | The visitor-facing app that gets deployed (installable, works offline). |
| `navgen/tests/` | Build tests. `.github/workflows/pages.yml` runs them and deploys to GitHub Pages. |

See [`navgen/README.md`](navgen/README.md) for the full workflow.
