# navgen: QR indoor navigation, static site

1. Edit `data/building.json` (floors, nodes, edges, places, people). Put floor plans in `data/floors/` and set `"image": "floors/f1.svg"`.
2. `pip install segno`
3. `python build.py --base https://YOU.github.io/REPO/`  -> `dist/`
4. Preview: `cd dist && python -m http.server 8000`
5. Print `dist/qr-sheet.html`, stick codes on doors, upload `dist/` to GitHub Pages / Netlify / Cloudflare Pages.

QR codes encode only the place ID (`/#/p/ADM`), so renaming rooms or moving faculty never needs a reprint.
The service worker caches everything after the first visit, so it keeps working on a weak college network.
