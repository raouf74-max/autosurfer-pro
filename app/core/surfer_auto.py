"""Pilotage de Golden Software Surfer via son API COM (Windows + pywin32).

Sans Surfer ni pywin32, la classe reste importable : `available` vaut False
et l'application bascule sur le maillage Python pur (grilles .grd ASCII).
"""
GRID_ALGOS = {1: 1, 2: 2}
# 1 = Kriging (Méthode 1), 2 = Inverse Distance (Méthode 2)


class SurferAuto:
    def __init__(self, visible=True):
        self._app = None
        self._visible = visible
        self._checked = False
        self._available = False

    @property
    def available(self):
        if not self._checked:
            self._checked = True
            try:
                import win32com.client  # noqa: F401
                app = win32com.client.Dispatch("Surfer.Application")
                app.Visible = self._visible
                self._app = app
                self._available = True
            except Exception:
                self._app = None
                self._available = False
        return self._available

    def quit(self):
        if self._app is not None:
            try:
                self._app.Quit()
            except Exception:
                pass
            self._app = None
            self._available = False
            self._checked = False

    def grid_data(self, dat_path, grd_path, yontem=1):
        if not self.available:
            raise RuntimeError("Surfer indisponible")
        algo = GRID_ALGOS.get(int(yontem), 1)
        self._app.GridData(
            DataFileName=str(dat_path),
            GridFileName=str(grd_path),
            Algorithm=algo,
            DupMethod=1,
            ShowReport=False,
        )
        return grd_path

    def new_plot(self):
        if not self.available:
            raise RuntimeError("Surfer indisponible")
        return self._app.Documents.Add(1)

    def add_relief(self, doc, grd_path):
        return doc.Shapes.AddReliefMap(str(grd_path))

    def add_contour(self, doc, grd_path):
        return doc.Shapes.AddContourMap(str(grd_path))

    def remove_axes(self, doc):
        try:
            for shape in doc.Shapes:
                try:
                    for name in ("Bottom", "Left", "Right", "Top"):
                        shape.Axes(name).Show = False
                except Exception:
                    continue
        except Exception:
            pass

    def export_png(self, doc, png_path, width=1920):
        doc.Export(str(png_path),
                   Options=f"Defaults=1, Width={int(width)}")
        return png_path

    def save_srf(self, doc, srf_path):
        doc.SaveAs(str(srf_path))
        return srf_path
