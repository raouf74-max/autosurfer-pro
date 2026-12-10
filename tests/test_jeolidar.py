import math
import os
import sys
import unittest
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.core.grid_server import GridServer
from app.core.utm import (band_letter, band_to_northern, latlon_to_utm,
                          latlon_to_utm_full, utm_to_latlon, zone_number)


class TestUtm(unittest.TestCase):
    def test_zone(self):
        self.assertEqual(zone_number(0.0, 0.0), 31)
        self.assertEqual(zone_number(37.6, 37.9), 37)
        self.assertEqual(zone_number(65.0, 10.0), 32)

    def test_roundtrip(self):
        for lat, lon in [(37.983345, 37.626627), (41.0, 29.0),
                         (-33.86, 151.2), (0.5, -0.5), (-10.0, 30.0),
                         (60.0, 4.9)]:
            e, n, zone, band = latlon_to_utm_full(lat, lon)
            lat2, lon2 = utm_to_latlon(e, n, zone,
                                       northern=band_to_northern(band))
            self.assertAlmostEqual(lat, lat2, delta=1e-6, msg=(lat, lon))
            self.assertAlmostEqual(lon, lon2, delta=1e-6, msg=(lat, lon))

    def test_band(self):
        self.assertEqual(band_letter(37.98), "S")
        self.assertEqual(band_letter(-33.86), "H")
        self.assertEqual(band_letter(65.0), "W")

    def test_known_value(self):
        # Point de référence classique : zone 60S (Chatham Islands, NZ)
        e, n, zone = latlon_to_utm(-43.65, 171.36)
        self.assertEqual(zone, 59)
        self.assertTrue(500000 < e < 900000)
        self.assertTrue(4000000 < n < 6000000)

    def test_southern_offset(self):
        _, n, _ = latlon_to_utm(-10.0, 30.0)
        self.assertGreater(n, 8000000)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            latlon_to_utm(90.0, 0.0)
        with self.assertRaises(ValueError):
            utm_to_latlon(500000, 5000000, 61)


class TestGridServer(unittest.TestCase):
    def test_start_stop(self):
        server = GridServer(log=lambda m: None)
        url = server.start([(0.0, 0.0, 1.0)], [(1, 0), (1, 1), (0, 1), (0, 0)],
                           open_browser=False)
        try:
            self.assertTrue(server.running)
            self.assertIn("127.0.0.1", url)
            with urllib.request.urlopen(url, timeout=5) as resp:
                body = resp.read().decode("utf-8")
            self.assertIn("JeoLidar", body)
            self.assertIn("127.0.0.1", url)
        finally:
            server.stop()
        self.assertFalse(server.running)


if __name__ == "__main__":
    unittest.main()


class TestAnalysis(unittest.TestCase):
    def setUp(self):
        from app.core.analysis import detect_anomalies, kinz_check, point_in_polygon
        self.pip = point_in_polygon
        self.detect = detect_anomalies
        self.kinz = kinz_check

    def test_point_in_polygon(self):
        square = [(0, 0), (0, 10), (10, 10), (10, 0)]
        self.assertTrue(self.pip(5, 5, square))
        self.assertFalse(self.pip(15, 5, square))
        self.assertFalse(self.pip(5, 5, [(0, 0), (1, 0)]))

    def test_anomalies(self):
        pts = [(i, i, float(i)) for i in range(50)]
        pts.append((99, 99, 100000.0))
        counts = self.detect(pts)
        self.assertGreaterEqual(counts["high"] + counts["medium"], 1)

    def test_anomalies_empty(self):
        self.assertEqual(self.detect([]),
                         {"high": 0, "medium": 0, "low": 0})
        self.assertEqual(self.detect([(0, 0, 1.0), (1, 1, 2.0)]),
                         {"high": 0, "medium": 0, "low": 0})

    def test_kinz(self):
        square = [(0.0, 0.0), (0.0, 1.0), (1.0, 1.0), (1.0, 0.0)]
        pts = [(0.5, 0.5, 0.0), (2.0, 2.0, 0.0)]
        res = self.kinz(pts, square)
        self.assertEqual(res, {"inside": 1, "outside": 1})


class TestElevationUrl(unittest.TestCase):
    def test_build_url(self):
        from app.core.elevation import build_url
        url = build_url([37.98, 37.99], [37.62, 37.63])
        self.assertIn("latitude=37.98,37.99", url)
        self.assertIn("longitude=37.62,37.63", url)
        self.assertIn("open-meteo.com/v1/elevation", url)


class TestPipelineFallback(unittest.TestCase):
    def test_surfer_failure_falls_back(self):
        class BadSurfer:
            available = True
            def grid_data(self, *a, **k):
                raise ValueError("COM boom")
        import tempfile, os
        from app.core.pipeline import make_grid
        with tempfile.TemporaryDirectory() as d:
            grd = os.path.join(d, "out.grd")
            logs = []
            stat, rows = make_grid(
                [(float(i), float(i), float(i * 3)) for i in range(30)],
                grd, surfer=BadSurfer(), log=logs.append)
            self.assertTrue(os.path.isfile(grd))
            self.assertTrue(any("moteur Python" in m for m in logs))
            self.assertEqual(len(rows), 64)


class TestGridArgs(unittest.TestCase):
    def test_from_signature(self):
        from app.core.surfer_auto import build_grid_args
        sig = [("Path", 8, True), ("Algorithm", 3, True),
               ("OutPath", 8, True), ("ShowReport", 11, False),
               ("FaultFileName", 8, False)]
        args = build_grid_args(sig, "C:/d.dat", "C:/g.grd", 1)
        self.assertEqual(args, ["C:/d.dat", 1, "C:/g.grd"])

    def test_data_first(self):
        from app.core.surfer_auto import build_grid_args
        sig = [("DataFileName", 8, True), ("OutGridFileName", 8, True),
               ("Algorithm", 3, True)]
        args = build_grid_args(sig, "d.dat", "g.grd", 2)
        self.assertEqual(args, ["d.dat", "g.grd", 2])

    def test_incomplete_returns_none(self):
        from app.core.surfer_auto import build_grid_args
        sig = [("ShowReport", 11, True)]
        self.assertIsNone(build_grid_args(sig, "d.dat", "g.grd", 1))

    def test_skips_int_params(self):
        from app.core.surfer_auto import build_grid_args
        sig = [("DataFileName", 8, True), ("OutGridFileName", 8, True),
               ("Algorithm", 3, True), ("NumCols", 3, False)]
        args = build_grid_args(sig, "d.dat", "g.grd", 1)
        self.assertEqual(args, ["d.dat", "g.grd", 1])

    def test_non_contiguous_required_returns_none(self):
        from app.core.surfer_auto import build_grid_args
        sig = [("DataFileName", 8, True), ("NumCols", 3, False),
               ("OutGridFileName", 8, True)]
        self.assertIsNone(build_grid_args(sig, "d.dat", "g.grd", 1))


class TestReconnect(unittest.TestCase):
    def _make(self):
        from app.core.surfer_auto import SurferAuto
        s = SurferAuto()
        s._checked = True
        s._available = True
        return s

    def test_is_disconnected(self):
        from app.core.surfer_auto import _is_disconnected
        self.assertTrue(_is_disconnected(
            Exception(-2147220995, "objet pas connecté")))
        self.assertFalse(_is_disconnected(Exception(5, "autre")))

    def test_export_map_reconnects(self):
        class Doc:
            def __init__(self, fail_first):
                self.fail_first = fail_first
                self.exported = False
            @property
            def Shapes(self):
                if self.fail_first:
                    self.fail_first = False
                    raise Exception(-2147220995, "déconnecté")
                return self
            def AddReliefMap(self, path):
                return None
            def Export(self, path, Options=""):
                self.exported = True

        class Documents:
            def __init__(self):
                self.calls = 0
            def Add(self, kind):
                self.calls += 1
                return Doc(fail_first=self.calls == 1)

        class FakeApp:
            def __init__(self):
                self.Documents = Documents()

        s = self._make()
        fake = FakeApp()
        s._app = fake
        original_available = s.available
        # available est déjà True (_checked=True) : la reconnexion doit
        # relancer un Dispatch -> on neutralise pour le test
        reconnects = []
        def fake_reconnect():
            reconnects.append(1)
            s._app = fake
            return True
        s._reconnect = fake_reconnect
        s.export_map("g.grd", png_path="out.png")
        self.assertEqual(len(reconnects), 1)
        self.assertTrue(fake.Documents.calls >= 2)

    def test_export_map_raises_when_not_disconnected(self):
        class Doc:
            @property
            def Shapes(self):
                raise ValueError("autre erreur")
            def AddReliefMap(self, path):
                return None
        class Documents:
            def Add(self, kind):
                return Doc()
        docs = Documents()
        class FakeApp:
            pass
        s = self._make()
        s._app = FakeApp()
        s._app.Documents = docs
        with self.assertRaises(ValueError):
            s.export_map("g.grd")

class TestExportMaps(unittest.TestCase):
    """export_maps : 4 types de cartes, repli couleur->relief, SRF."""

    def _make(self, couleur_fail=False, no_srf_methods=False):
        from app.core.surfer_auto import SurferAuto
        s = SurferAuto()
        s._checked = True
        s._available = True

        class Doc:
            def __init__(self):
                self.calls = []
            @property
            def Shapes(self):
                return self
            def _add(self, name, path):
                if couleur_fail and name == "AddColorReliefMap":
                    raise AttributeError(name)
                self.calls.append(name)
            def AddReliefMap(self, path):
                self._add("AddReliefMap", path)
            def AddColorReliefMap(self, path):
                self._add("AddColorReliefMap", path)
            def AddContourMap(self, path):
                self._add("AddContourMap", path)
            def AddSurface(self, path):
                self._add("AddSurface", path)
            def Export(self, path, Options=""):
                open(path, "wb").close()
            def SaveAs(self, path):
                open(path, "wb").close()

        class Documents:
            def __init__(self):
                self.docs = []
            def Add(self, kind):
                d = Doc()
                self.docs.append(d)
                return d

        class FakeApp:
            def __init__(self):
                self.Documents = Documents()

        s._app = FakeApp()
        return s, s._app

    def test_exports_all_kinds(self):
        import os, tempfile
        s, fake = self._make()
        with tempfile.TemporaryDirectory() as tmp:
            res = s.export_maps(
                os.path.join(tmp, "g.grd"),
                png_prefix=os.path.join(tmp, "Test"),
                kinds=("couleur", "contour", "relief", "3d"))
            self.assertEqual(set(res), {"couleur", "contour", "relief", "3d"})
            for kind in res:
                self.assertTrue(os.path.exists(res[kind]))
                self.assertIn(kind, res[kind])

    def test_couleur_falls_back_to_relief(self):
        import os, tempfile
        s, fake = self._make(couleur_fail=True)
        with tempfile.TemporaryDirectory() as tmp:
            res = s.export_maps(
                os.path.join(tmp, "g.grd"),
                png_prefix=os.path.join(tmp, "Test"),
                kinds=("couleur",))
            self.assertEqual(list(res), ["couleur"])
            self.assertIn("_relief.png", res["couleur"])

    def test_srf_saved(self):
        import os, tempfile
        s, fake = self._make()
        with tempfile.TemporaryDirectory() as tmp:
            srf = os.path.join(tmp, "g.srf")
            s.export_maps(os.path.join(tmp, "g.grd"),
                          png_prefix=os.path.join(tmp, "T"),
                          kinds=("couleur",), srf_path=srf)
            self.assertTrue(os.path.exists(srf))
