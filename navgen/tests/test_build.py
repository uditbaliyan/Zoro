"""Build smoke tests. Run: python navgen/tests/test_build.py   (needs: pip install segno)"""
import base64, json, subprocess, sys, tempfile, unittest
from pathlib import Path

NAV = Path(__file__).resolve().parents[1]
PNG = base64.b64encode(bytes.fromhex("89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d49444154789c6360000002000001e221bc330000000049454e44ae426082")).decode()

def build(data, **extra):
    tmp = Path(tempfile.mkdtemp())
    (tmp / "data").mkdir()
    (tmp / "data" / "b.json").write_text(json.dumps(data))
    out = tmp / "out"
    r = subprocess.run([sys.executable, str(NAV / "build.py"), "--data", str(tmp / "data" / "b.json"), "--out", str(out)],
                       capture_output=True, text=True)
    return r, out

def sample():
    return json.loads((NAV / "data" / "building.json").read_text())

class BuildTests(unittest.TestCase):
    def test_sample_builds_with_one_qr_per_place(self):
        r, out = build(sample())
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(len(list((out / "qr").glob("*.svg"))), len(sample()["places"]))
        for f in ("index.html", "manifest.json", "sw.js", "icon-192.png", "icon-512.png", "icon.svg"):
            self.assertTrue((out / f).exists(), f)

    def test_bad_place_id_is_rejected(self):
        d = sample(); d["places"][0]["id"] = "has space"
        r, _ = build(d)
        self.assertEqual(r.returncode, 1); self.assertIn("QR link", r.stdout)

    def test_missing_floor_image_is_rejected(self):
        d = sample(); d["floors"][0]["image"] = "floors/nope.svg"
        r, _ = build(d)
        self.assertEqual(r.returncode, 1); self.assertIn("not found", r.stdout)

    def test_embedded_image_becomes_a_file(self):
        d = sample(); d["floors"][0]["image"] = "data:image/png;base64," + PNG
        r, out = build(d)
        self.assertEqual(r.returncode, 0, r.stdout)
        built = (out / "building.json").read_text()
        self.assertNotIn("data:image", built)
        self.assertTrue(any((out / "floors").glob("*.png")))

    def test_campus_duplicate_ids_are_rejected(self):
        b = sample(); c = json.loads(json.dumps(b)); b["id"], c["id"] = "b1", "b2"
        r, _ = build({"name": "Campus", "buildings": [b, c]})
        self.assertEqual(r.returncode, 1); self.assertIn("used in both", r.stdout)

    def test_campus_builds_when_ids_are_unique(self):
        b = sample(); c = json.loads(json.dumps(b)); b["id"], c["id"] = "b1", "b2"
        for p in c["places"]: p["id"] = "X" + p["id"]
        c["people"] = [dict(x, place="X" + x["place"]) for x in c.get("people", [])]
        r, out = build({"name": "Campus", "buildings": [b, c]})
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual(len(json.loads((out / "building.json").read_text())["buildings"]), 2)

    def test_refuses_dangerous_output_folder(self):
        r = subprocess.run([sys.executable, str(NAV / "build.py"), "--out", str(NAV)], capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)

if __name__ == "__main__":
    unittest.main(verbosity=2)
