import math
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.core.grd import read_gs_ascii, write_gs_ascii
from app.core.grid_math import filter_points, idw_grid, patch_around_point
from app.core.kml_parser import parse_coordinates_text, parse_kml, points_to_dat
from app.core.pipeline import make_grid
from app.core.stats import stat_value


def sample_points(n=25):
    return [(float(i), float(i * 2), float(i * i)) for i in range(n)]


KML = """<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2"><Document><Placemark>
<Point><coordinates>37.626627,37.983345,120.5</coordinates></Point>
</Placemark></Document></kml>"""


class TestKml(unittest.TestCase):
    def test_parse_coordinates_text(self):
        pts = parse_coordinates_text("37.6,37.9,10 37.7,37.8")
        self.assertEqual(len(pts), 2)
        self.assertEqual(pts[0], (37.6, 37.9, 10.0))
        self.assertEqual(pts[1][2], 0.0)

    def test_parse_kml(self):
        with tempfile.NamedTemporaryFile("w", suffix=".kml", delete=False,
                                         encoding="utf-8") as f:
            f.write(KML)
            path = f.name
        pts = parse_kml(path)
        self.assertEqual(len(pts), 1)
        self.assertAlmostEqual(pts[0][0], 37.626627)
        os.unlink(path)

    def test_points_to_dat(self):
        with tempfile.TemporaryDirectory() as d:
            path = points_to_dat(sample_points(3), os.path.join(d, "a.dat"))
            with open(path) as f:
                lines = f.read().strip().splitlines()
            self.assertEqual(len(lines), 3)


class TestGrd(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "g.grd")
            rows = [[1.0, 2.0], [3.0, 4.0]]
            write_gs_ascii(path, 2, 2, 0.0, 1.0, 0.0, 1.0, rows)
            meta = read_gs_ascii(path)
            self.assertEqual(meta["nx"], 2)
            self.assertEqual(meta["ny"], 2)
            self.assertEqual(meta["zhi"], 4.0)
            self.assertEqual(meta["rows"], rows)


class TestGridMath(unittest.TestCase):
    def test_filter_esik(self):
        pts = [(0, 0, 10), (1, 1, 5), (2, 2, 1)]
        kept = filter_points(pts, esik=3)
        self.assertEqual(len(kept), 2)

    def test_idw_grid(self):
        pts = sample_points(20)
        rows, (nx, ny, xlo, xhi, ylo, yhi) = idw_grid(pts, nx=8, ny=8)
        self.assertEqual((nx, ny), (8, 8))
        self.assertEqual(len(rows), 8)
        self.assertTrue(all(math.isfinite(v) for row in rows for v in row))

    def test_patch_around_point(self):
        pts = patch_around_point(37.98, 37.62, 3000, 1.5)
        self.assertTrue(len(pts) > 4)
        lat_extent = max(p[1] for p in pts) - min(p[1] for p in pts)
        self.assertAlmostEqual(lat_extent, math.sqrt(3000) / 111320, places=5)


class TestPipeline(unittest.TestCase):
    def test_make_grid_fallback(self):
        with tempfile.TemporaryDirectory() as d:
            grd = os.path.join(d, "out.grd")
            stat, rows = make_grid(sample_points(15), grd, nokta=16,
                                   spacing=None, surfer=None)
            self.assertTrue(os.path.isfile(grd))
            self.assertTrue(stat >= 0)
            self.assertEqual(len(rows), 16)

    def test_stat_value(self):
        self.assertEqual(stat_value([]), 0)
        self.assertTrue(stat_value(sample_points(10)) > 0)


if __name__ == "__main__":
    unittest.main()


class TestSmooth(unittest.TestCase):
    def test_smooth_identity_zero_passes(self):
        from app.core.grid_math import smooth_rows
        rows = [[1.0, 2.0, 3.0], [4.0, 5.0, 6.0], [7.0, 8.0, 9.0]]
        self.assertEqual(smooth_rows(rows, 0), rows)

    def test_smooth_center(self):
        from app.core.grid_math import smooth_rows
        rows = [[0.0] * 3, [0.0, 9.0, 0.0], [0.0] * 3]
        out = smooth_rows(rows, 1)
        self.assertAlmostEqual(out[1][1], 1.0)
        self.assertAlmostEqual(sum(v for row in out for v in row), 9.0)

    def test_small_grid_unchanged(self):
        from app.core.grid_math import smooth_rows
        rows = [[1.0, 2.0], [3.0, 4.0]]
        self.assertEqual(smooth_rows(rows, 2), rows)

    def test_make_grid_with_filters(self):
        import os, tempfile
        from app.core.pipeline import make_grid
        with tempfile.TemporaryDirectory() as d:
            grd = os.path.join(d, "f.grd")
            pts = [(float(i), float(i), 100.0 + i) for i in range(40)]
            pts.append((99.0, 99.0, 99999.0))
            stat, rows = make_grid(pts, grd, esik=50, medyan_k=3,
                                   ust_ceyrek_k=3, eleme=True, smooth=1,
                                   surfer=None)
            self.assertTrue(os.path.isfile(grd))
            self.assertEqual(len(rows), 64)


class TestKmz(unittest.TestCase):
    """Export Google Earth KMZ (overlay de la carte sur le terrain)."""

    PTS = [(3.10, 36.70, 100.0), (3.20, 36.75, 200.0),
           (3.15, 36.72, 150.0)]

    def test_write_kmz(self):
        import os
        import tempfile
        import zipfile
        from app.core.kmz import write_kmz
        with tempfile.TemporaryDirectory() as tmp:
            png = os.path.join(tmp, "c.png")
            open(png, "wb").write(b"PNGDATA")
            kmz = os.path.join(tmp, "Test.kmz")
            write_kmz(png, kmz, "Test",
                      (3.10, 36.70, 3.20, 36.75))
            with zipfile.ZipFile(kmz) as z:
                names = z.namelist()
                self.assertIn("doc.kml", names)
                self.assertIn("carte.png", names)
                kml = z.read("doc.kml").decode("utf-8")
                self.assertIn("<north>36.75000000</north>", kml)
                self.assertIn("<south>36.70000000</south>", kml)
                self.assertIn("<east>3.20000000</east>", kml)
                self.assertIn("<west>3.10000000</west>", kml)
                self.assertEqual(z.read("carte.png"), b"PNGDATA")

    def test_export_kmz_wgs84(self):
        import os
        import tempfile
        import zipfile
        from app.core.kmz import export_kmz
        with tempfile.TemporaryDirectory() as tmp:
            png = os.path.join(tmp, "c.png")
            open(png, "wb").close()
            kmz = export_kmz(png, os.path.join(tmp, "t.kmz"),
                             "T", self.PTS)
            self.assertIsNotNone(kmz)
            with zipfile.ZipFile(kmz) as z:
                self.assertIn("doc.kml", z.namelist())

    def test_export_kmz_rejects_utm(self):
        from app.core.kmz import export_kmz
        utm_pts = [(500000.0, 4000000.0, 10.0),
                   (500100.0, 4000100.0, 20.0)]
        self.assertIsNone(export_kmz("x.png", "x.kmz", "X", utm_pts))

    def test_points_bounds(self):
        from app.core.kmz import points_bounds
        self.assertEqual(points_bounds(self.PTS),
                         (3.10, 36.70, 3.20, 36.75))


class TestTargets(unittest.TestCase):
    """Analyse cible (HEDEF) : classement, séparation, KML."""

    def test_find_targets_ranks_and_separates(self):
        from app.core.targets import find_targets
        base = [(0.00 + i * 0.010, 36.70 + j * 0.010, 100.0)
                for i in range(10) for j in range(10)]
        pts = base + [(0.045, 36.745, 900.0),
                      (0.046, 36.746, 850.0),
                      (0.002, 36.702, 100.0)]
        targets = find_targets(pts, max_targets=5)
        self.assertTrue(1 <= len(targets) <= 5)
        scores = [t[2] for t in targets]
        self.assertEqual(scores, sorted(scores, reverse=True))
        self.assertEqual(targets[0][0], 0.045)
        self.assertGreater(targets[0][2], 2.0)
        for a in targets:
            for b in targets:
                if a is not b:
                    self.assertGreater(abs(a[0] - b[0]) ** 2
                                       + abs(a[1] - b[1]) ** 2, 0)
                    break

    def test_find_targets_empty_or_flat(self):
        from app.core.targets import find_targets
        self.assertEqual(find_targets([]), [])
        flat = [(1.0, 2.0, 5.0), (1.1, 2.1, 5.0), (1.2, 2.2, 5.0)]
        self.assertEqual(find_targets(flat), [])

    def test_targets_kml(self):
        from app.core.targets import targets_kml
        kml = targets_kml([(3.15, 36.72, 4.5, 900.0)], name="Test")
        self.assertIn("<name>Test</name>", kml)
        self.assertIn("Cible 1", kml)
        self.assertIn("3.15000000,36.72000000", kml)
