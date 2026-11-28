# navgen: QR indoor navigation, static site

## 1. Draw the map
Open `editor.html` in a browser (double-click it, no server needed).

- Start on the blank grid, or click **Load demo** to see a finished example. Use **Load floor plan image** in the inspector to trace a real plan.
- **R** draws a room (arrow keys nudge the selection, Ctrl+D copies a room, Ctrl+Z undoes), and the inspector takes its name, ID, type, aliases and people. **N** places corridor nodes and **E** connects them. Rooms attach to the nearest node by themselves.
- Mark stairs and lifts on the node, then link them to the matching node on the other floor.
- The search box and **Test a route** panel show how visitors will see your data. The **Checks** panel lists problems before you export.
- **Import** loads an existing `building.json`. **Export** saves a new one. Replace `data/building.json` with the exported file.

The editor autosaves in your browser, but export often. Clearing site data removes the autosave.

## Several buildings (a campus)
The editor's top bar has a building picker and **+ Building**. Each building has its own floors, corridors and rooms. **Export** writes a single building as before, or `{ "name": "Campus", "buildings": [ … ] }` when there is more than one. `build.py` and the viewer accept both formats, so existing files keep working.

- Room IDs must be unique across the whole campus, because QR codes only carry the ID. The editor's Checks panel and `build.py` both flag a clash.
- Routes stay inside a building. Between buildings, directions go to the exit (the node marked **Entrance**), then continue from the other building's entrance, shown as leg 1 and leg 2. Mark one node per building as an entrance so the legs start and end in the right place.

**Campus site (the walk outside).** With two or more buildings the editor shows a **Campus site** tab. Drag each building to where it stands and resize it, and optionally load a site map image and set its pixels-per-metre. The viewer then adds an **Outside** leg between the two building legs, drawn on the site map with the distance and walking time measured from the gap between the buildings. Without a site layout, the viewer skips the outside leg and shows just the two building legs.
The Checks panel (and `build.py`, as a warning) flags any building in a campus that has no Entrance node.

## 2. Build and publish
1. `pip install segno`
2. `python build.py --base https://YOU.github.io/REPO/`  (writes `dist/`)
3. Preview: `cd dist && python -m http.server 8000`
4. Print `dist/qr-sheet.html`, stick the codes on doors, and upload `dist/` to GitHub Pages, Netlify or Cloudflare Pages.

`build.py` refuses to build if the data has problems (duplicate IDs, rooms with no node, disconnected corridors, a room on a different floor from its node).

## Deploy automatically (GitHub Pages)
`.github/workflows/pages.yml` at the repo root runs the tests, builds the site and publishes it on every push to `main`. One-time setup: **Settings → Pages → Source: GitHub Actions**. The QR codes point at `https://<owner>.github.io/<repo>/` by default. For a custom domain, add a repository variable `BASE_URL`.

## Tests
`pip install -r requirements.txt` then `python tests/test_build.py` checks that the sample builds, bad place IDs, missing images and duplicate campus IDs are rejected, and that images embedded by the editor become real files.

## Notes
- The viewer is an installable app (icons and manifest included). It remembers the visitor's last start location, can share a route link, and rooms on the map work with the keyboard (Tab, then Enter).
- Place IDs may only use letters, digits, `-` and `_`, because they go into the QR link. The build rejects anything else.
- Floor plans go in `data/floors/` and are referenced as `"image": "floors/f1.svg"`. Images loaded in the editor are embedded in the exported JSON, and `build.py` turns them into real files in `dist/floors/` automatically.
- QR codes encode only the place ID (`/#/p/ADM`), so renaming rooms or moving faculty never needs a reprint.
- The service worker caches everything after the first visit, so it keeps working on a weak network.
- `editor.html` is not copied into `dist/`, so it is never published.

## What visitors get
Scanning a door QR opens the viewer with that room as the starting point. They can search by room, alias or person (typos are tolerated), filter by type, tap any room or pin on the map, and get a distance, a time and turn-by-turn directions that end at the door. The map supports pinch zoom and pan, and "Avoid stairs" reroutes via lifts. The route draws itself on the map, and on browsers that support it (Chrome on Android) a **Scan QR** button reads door codes in-app. Links like `#/p/ADM/to/CAN` open straight to a route.
