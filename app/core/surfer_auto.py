"""Pilotage de Golden Software Surfer via son API COM (Windows + pywin32).

La signature réelle de `GridData` varie selon les versions de Surfer :
elle est donc lue dans la bibliothèque de types COM de l'application
(introspection), puis les arguments sont construits dans l'ordre exact.
Des ordres de repli sont essayés sinon ; en dernier recours, le pipeline
bascule sur le maillage Python intégré.

Sans Surfer ni pywin32, la classe reste importable : `available` vaut False.
"""
GRID_ALGOS = {1: 1, 2: 2}
# 1 = Kriging (Méthode 1), 2 = Inverse Distance (Méthode 2)

_VT_INT = (3, 18, 22, 23)  # I4, UI4, I2?, UI2

_DISCONNECTED = {-2147220995, -2147417848, -2147418105, -2147418113}


def _is_disconnected(exc):
    code = getattr(exc, "hresult", None)
    if code is None and exc.args and isinstance(exc.args[0], int):
        code = exc.args[0]
    return code in _DISCONNECTED


def build_grid_args(signature, dat_path, grd_path, algo):
    """Construit les arguments positionnels de GridData à partir de la
    signature découverte [(nom, type_vt, requis), ...]. Retourne None si
    les paramètres obligatoires ne peuvent pas être remplis."""
    values = {}
    for idx, (name, vt, _required) in enumerate(signature):
        n = str(name).lower()
        if "fault" in n or "break" in n or "perimeter" in n or "blank" in n:
            continue
        if "algorithm" in n:
            values[idx] = algo
        elif "show" in n or "report" in n:
            continue
        elif vt in _VT_INT:
            continue
        elif ("data" in n or "in" == n or "inpath" == n
              or n in ("path", "infile", "infilename", "inputfile")
              or ("in" in n and "file" in n)):
            values[idx] = str(dat_path)
        elif ("out" in n and "file" in n) or n in ("outpath", "gridfile",
                                                   "gridname", "outgridname"):
            values[idx] = str(grd_path)
    if not any(v == str(dat_path) for v in values.values()):
        return None
    if not any(v == str(grd_path) for v in values.values()):
        return None
    required = max(i for i, (_n, _v, req) in enumerate(signature) if req)
    args = [values.get(i) for i in range(required + 1)]
    if any(a is None for a in args):
        return None
    return args


class SurferAuto:
    def __init__(self, visible=True):
        self._app = None
        self._visible = visible
        self._checked = False
        self._available = False
        self._sig = None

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
            self._sig = None

    def _grid_signature(self):
        """[(nom, type_vt, requis)] de GridData lue dans la typelib COM."""
        if self._sig is not None:
            return self._sig
        self._sig = []
        try:
            ti = self._app._oleobj_.GetTypeInfo()
            ta = ti.GetTypeAttr()
            for i in range(ta.cFuncs):
                fd = ti.GetFuncDesc(i)
                names = ti.GetNames(fd.memid, fd.cParams + 1)
                if names and str(names[0]).lower() == "griddata":
                    elemdescs = fd[10] if len(fd) > 10 else []
                    types = []
                    for ed in elemdescs:
                        try:
                            types.append(ed[1][0])
                        except (IndexError, TypeError):
                            types.append(None)
                    required = fd[4] - fd[5]
                    sig = []
                    for j, name in enumerate(names[1:]):
                        vt = types[j] if j < len(types) else None
                        sig.append((name, vt, j < required))
                    self._sig = sig
                    break
        except Exception:
            self._sig = []
        return self._sig

    def _reconnect(self):
        self._app = None
        self._checked = False
        self._sig = None
        return self.available

    def _retry_reconnect(self, fn):
        try:
            return fn()
        except Exception as exc:
            if _is_disconnected(exc) and self._reconnect():
                return fn()
            raise

    def grid_data(self, dat_path, grd_path, yontem=1):
        if not self.available:
            raise RuntimeError("Surfer indisponible")
        algo = GRID_ALGOS.get(int(yontem), 1)
        dat, grd = str(dat_path), str(grd_path)
        errors = []

        sig = self._grid_signature()
        if sig:
            args = build_grid_args(sig, dat, grd, algo)
            if args is not None:
                try:
                    self._retry_reconnect(lambda: self._app.GridData(*args))
                    return grd_path
                except Exception as exc:
                    errors.append(f"signature COM {sig[:3]}... : {exc}")

        positional = ((dat, grd, algo), (dat, algo, grd), (dat, grd))
        for candidate in positional:
            try:
                self._retry_reconnect(
                    lambda c=candidate: self._app.GridData(*c))
                return grd_path
            except Exception as exc:
                errors.append(f"positionnel {len(candidate)} : {exc}")

        for kwargs in ({"DataFileName": dat, "OutGridFileName": grd,
                        "Algorithm": algo},
                       {"Path": dat, "OutPath": grd, "Algorithm": algo}):
            try:
                self._retry_reconnect(lambda k=kwargs: self._app.GridData(**k))
                return grd_path
            except Exception as exc:
                errors.append(f"nommés {sorted(kwargs)} : {exc}")
        raise RuntimeError(
            f"GridData a échoué — signature détectée: {sig[:4]} — "
            + " | ".join(map(str, errors)))

    def new_plot(self):
        if not self.available:
            raise RuntimeError("Surfer indisponible")
        return self._retry_reconnect(lambda: self._app.Documents.Add(1))

    KIND_METHODS = {"relief": "AddReliefMap",
                    "couleur": "AddColorReliefMap",
                    "contour": "AddContourMap",
                    "3d": "AddSurface"}

    def export_maps(self, grd_path, png_prefix, kinds=("couleur",),
                    srf_path=None, remove_axes=True, log=None):
        """Crée un document par type de carte et exporte un PNG pour
        chacun : relief (gris), couleur (relief coloré), contour, 3d.
        Reconnecte Surfer automatiquement si nécessaire ; un type qui
        échoue n'empêche pas les autres. Retourne {type: png}."""
        log = log or (lambda msg: None)
        results = {}
        for kind in kinds:
            method = self.KIND_METHODS.get(kind)
            if not method:
                continue

            def _do(m=method, k=kind):
                doc = self._app.Documents.Add(1)
                getattr(doc.Shapes, m)(str(grd_path))
                if remove_axes and k != "3d":
                    self.remove_axes(doc)
                png = f"{png_prefix}_{k}.png"
                doc.Export(png, Options="Defaults=1, Width=1920")
                return png

            try:
                results[kind] = self._retry_reconnect(_do)
                log(f"Carte {kind} : {results[kind]}")
            except Exception as exc:
                log(f"Carte {kind} : échec ({exc})")
                if kind == "couleur":
                    try:
                        results[kind] = self._retry_reconnect(
                            lambda: self._export_single(
                                "relief", grd_path, png_prefix,
                                remove_axes))
                        log(f"Carte couleur indisponible → relief gris : "
                            f"{results[kind]}")
                    except Exception:
                        pass
        if srf_path:
            self._save_srf(grd_path, srf_path, log)
        return results

    def _export_single(self, kind, grd_path, png_prefix, remove_axes=True):
        doc = self._app.Documents.Add(1)
        getattr(doc.Shapes, self.KIND_METHODS[kind])(str(grd_path))
        if remove_axes and kind != "3d":
            self.remove_axes(doc)
        png = f"{png_prefix}_{kind}.png"
        doc.Export(png, Options="Defaults=1, Width=1920")
        return png

    def _save_srf(self, grd_path, srf_path, log=None):
        log = log or (lambda msg: None)

        def _do(color=True):
            doc = self._app.Documents.Add(1)
            try:
                if color:
                    doc.Shapes.AddColorReliefMap(str(grd_path))
            except Exception:
                doc.Shapes.AddReliefMap(str(grd_path))
            doc.SaveAs(str(srf_path))

        try:
            self._retry_reconnect(lambda: _do(color=True))
            log(f"SRF : {srf_path}")
        except Exception as exc:
            log(f"SRF : échec ({exc})")

    def export_map(self, grd_path, png_path=None, srf_path=None,
                   contour=False, remove_axes=True):
        """Compatibilité : export unique (relief gris) + SRF éventuel."""
        def _do():
            doc = self._app.Documents.Add(1)
            doc.Shapes.AddReliefMap(str(grd_path))
            if contour:
                doc.Shapes.AddContourMap(str(grd_path))
            if remove_axes:
                self.remove_axes(doc)
            if png_path:
                doc.Export(str(png_path),
                           Options="Defaults=1, Width=1920")
            if srf_path:
                doc.SaveAs(str(srf_path))
            return True
        try:
            return _do()
        except Exception as exc:
            if _is_disconnected(exc) and self._reconnect():
                return _do()
            raise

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
