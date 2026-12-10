"""Onglet « SURFER PRO DUAL » : fichier .dat, 3 formats, exports PNG/SRF."""
import os
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from ..core.grd import read_gs_ascii
from ..core.pipeline import make_grid

FORMAT_DEFS = [
    ("F1", "FORMAT 1 - DE BASE"),
    ("F2", "FORMAT 2 - AVANCÉ"),
    ("F3", "FORMAT 3 - ULTRA"),
]

FIELDS = [
    ("nokta", "Points", 64),
    ("aci", "Angle", 90),
    ("gecis", "Passage", 12),
    ("esik", "Seuil", 500),
    ("medyan", "Médiane", 0),
    ("ust_ceyrek", "Quartile sup.", 0),
    ("stat", "Stat", 49),
]


class DualTab:
    def __init__(self, notebook, app):
        self.app = app
        self.frame = ttk.Frame(notebook, padding=10)
        self._vars = {}
        self._format_vars = {fid: {} for fid, _ in FORMAT_DEFS}
        self._build()

    def _build(self):
        top = ttk.LabelFrame(self.frame, text="SÉLECTION DU FICHIER COMMUN", padding=8)
        top.pack(fill="x")
        self.dat_var = tk.StringVar()
        ttk.Entry(top, textvariable=self.dat_var).pack(
            side="left", expand=True, fill="x")
        ttk.Button(top, text="Choisir un fichier", command=self.pick_dat).pack(
            side="left", padx=4)

        opts = ttk.LabelFrame(
            self.frame, text="1. RÉGLAGES SURFER / OPTIONS DE COUCHES",
            padding=8)
        opts.pack(fill="x", pady=6)
        self.cift_mod = tk.BooleanVar(value=True)
        self.aksil = tk.BooleanVar(value=True)
        self.d3 = tk.BooleanVar(value=False)
        self.kontur = tk.BooleanVar(value=False)
        ttk.Checkbutton(opts, text="MODE DOUBLE SURFER (MOD 1 + MOD 2)",
                        variable=self.cift_mod).pack(side="left", padx=8)
        ttk.Checkbutton(opts, text="Supprimer les axes", variable=self.aksil).pack(
            side="left", padx=8)
        ttk.Checkbutton(opts, text="3D", variable=self.d3).pack(
            side="left", padx=8)
        ttk.Checkbutton(opts, text="KONTUR", variable=self.kontur).pack(
            side="left", padx=8)

        fmts = ttk.Frame(self.frame)
        fmts.pack(fill="both", expand=True)
        for col, (fid, title) in enumerate(FORMAT_DEFS):
            box = ttk.LabelFrame(fmts, text=title, padding=6)
            box.grid(row=0, column=col, sticky="nsew", padx=4)
            fmts.columnconfigure(col, weight=1)
            for key, label, default in FIELDS:
                row = ttk.Frame(box)
                row.pack(fill="x", pady=1)
                ttk.Label(row, text=label, width=11).pack(side="left")
                var = tk.StringVar(value=str(default))
                self._format_vars[fid][key] = var
                ttk.Entry(row, textvariable=var, width=8).pack(side="left")
            eleme = tk.BooleanVar(value=False)
            self._format_vars[fid]["eleme"] = eleme
            ttk.Checkbutton(box, text="Filtrage : ACTIF", variable=eleme).pack(
                anchor="w", pady=(4, 0))

        controls = ttk.LabelFrame(self.frame, text="🔍 COMMANDES PRINCIPALES",
                                  padding=8)
        controls.pack(fill="x", pady=6)
        ttk.Button(controls, text="LANCER TOUS LES FORMATS",
                   command=self.run_all).pack(side="left", padx=4)
        ttk.Button(controls, text="RÉSULTATS", command=self.show_results).pack(
            side="left", padx=4)
        ttk.Button(controls, text="PNG", command=self.export_png).pack(
            side="left", padx=4)
        ttk.Button(controls, text="SRF", command=self.export_srf).pack(
            side="left", padx=4)
        ttk.Button(controls, text="RESET", command=self.reset).pack(
            side="left", padx=4)

        logbox = ttk.LabelFrame(self.frame, text="JOURNAL", padding=4)
        logbox.pack(fill="both", expand=True, pady=4)
        self.log_text = tk.Text(logbox, height=8, state="disabled")
        self.log_text.pack(fill="both", expand=True)

        self.results = {}
        self._busy = False

    def pick_dat(self):
        path = filedialog.askopenfilename(
            title="Choisir le fichier de données",
            filetypes=[("Données", "*.dat *.txt *.csv"), ("Tous", "*.*")])
        if path:
            self.dat_var.set(path)

    def log(self, msg):
        self.log_text.configure(state="normal")
        self.log_text.insert("end", msg + "\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def reset(self):
        self.dat_var.set("")
        self.results = {}
        self.log("RESET effectué")

    def _collect_format(self, fid):
        vals = {}
        for key, _label, _default in FIELDS:
            raw = self._format_vars[fid][key].get()
            try:
                vals[key] = int(float(raw))
            except ValueError:
                vals[key] = 0
        vals["eleme"] = self._format_vars[fid]["eleme"].get()
        return vals

    def collect(self, section):
        section["cift_mod"] = self.cift_mod.get()
        section["aksil"] = self.aksil.get()
        section["d3"] = self.d3.get()
        section["kontur"] = self.kontur.get()
        section["dat"] = self.dat_var.get()
        for fid, _ in FORMAT_DEFS:
            section["formats"][fid] = self._collect_format(fid)

    def apply_config(self, section):
        self.cift_mod.set(section.get("cift_mod", True))
        self.aksil.set(section.get("aksil", True))
        self.d3.set(section.get("d3", False))
        self.kontur.set(section.get("kontur", False))
        self.dat_var.set(section.get("dat", ""))
        for fid, _ in FORMAT_DEFS:
            stored = section.get("formats", {}).get(fid, {})
            for key, value in stored.items():
                if key == "eleme":
                    self._format_vars[fid]["eleme"].set(value)
                elif key in self._format_vars[fid]:
                    self._format_vars[fid][key].set(str(value))

    def _read_points(self):
        path = self.dat_var.get().strip()
        if not path or not os.path.isfile(path):
            raise ValueError("Sélectionnez d'abord un fichier .dat valide")
        points = []
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                parts = line.replace(",", " ").split()
                if len(parts) >= 3:
                    try:
                        points.append((float(parts[0]), float(parts[1]),
                                       float(parts[2])))
                    except ValueError:
                        continue
        if not points:
            raise ValueError("Aucun point lisible dans " + path)
        return points

    def run_all(self):
        if self._busy:
            return
        try:
            points = self._read_points()
        except ValueError as exc:
            messagebox.showerror("Erreur", str(exc))
            return
        self._points = points
        self._busy = True
        threading.Thread(target=self._run_all_bg, args=(points,),
                         daemon=True).start()

    def _run_all_bg(self, points):
        try:
            from ..core.surfer_auto import SurferAuto
            surfer = self.app.get_surfer()
            out_dir = os.path.dirname(self.dat_var.get().strip()) or os.getcwd()
            base = os.path.splitext(os.path.basename(
                self.dat_var.get().strip()))[0]
            modes = ["MOD1", "MOD2"] if self.cift_mod.get() else ["MOD1"]
            for mode in modes:
                for fid, _title in FORMAT_DEFS:
                    vals = self._collect_format(fid)
                    grd = os.path.join(out_dir,
                                       f"{base}_DEFAULT_{mode}_{fid}.grd")
                    stat, rows = make_grid(
                        points, grd, yontem=1,
                        nokta=vals["nokta"], esik=vals["esik"],
                        medyan_k=vals["medyan"],
                        ust_ceyrek_k=vals["ust_ceyrek"],
                        eleme=vals["eleme"], surfer=surfer,
                        log=self.log)
                    self.results[f"{mode}_{fid}"] = {
                        "grd": grd, "stat": vals["stat"]}
            self.log("TOUS LES FORMATS : terminé ✔")
            meta = read_gs_ascii(grd)
            self.log(f"Dernière grille : {meta['nx']}x{meta['ny']} nœuds")
        except Exception as exc:
            self.log(f"Erreur : {exc}")
        finally:
            self._busy = False

    def _require_result(self):
        if not self.results:
            messagebox.showwarning(
                "Erreur", "Lancez d'abord « LANCER TOUS LES FORMATS »")
            return False
        return True

    def export_png(self):
        if not self._require_result():
            return
        self._export_map(export_png=True)

    def export_srf(self):
        if not self._require_result():
            return
        self._export_map(export_png=False)

    def _export_map(self, export_png):
        surfer = self.app.get_surfer()
        if not surfer.available:
            self.log("Surfer indisponible : exports PNG/SRF impossibles "
                     "seulement les grilles .grd ont été créées.")
            messagebox.showwarning(
                "Surfer", "Surfer n'est pas disponible sur cette machine.")
            return
        try:
            kinds = ["couleur"]
            if self.d3.get():
                kinds.append("3d")
            if self.kontur.get():
                kinds.append("contour")
            kinds.append("relief")
            for name, info in self.results.items():
                out_dir = os.path.dirname(info["grd"])
                prefix = os.path.join(out_dir, name)
                if export_png:
                    pngs = surfer.export_maps(
                        info["grd"], png_prefix=prefix, kinds=tuple(kinds),
                        remove_axes=self.aksil.get(), log=self.log)
                    self.log(f"{name} : {len(pngs)} image(s) exportée(s)")
                    png = pngs.get("couleur") or next(iter(pngs.values()),
                                                      None)
                    if png:
                        try:
                            from ..core.kmz import export_kmz
                            kmz = export_kmz(png, f"{prefix}.kmz", name,
                                             getattr(self, "_points", None))
                            if kmz:
                                self.log(f"Google Earth KMZ : {kmz}")
                        except Exception as exc:
                            self.log(f"KMZ : {exc}")
                else:
                    surfer.export_maps(
                        info["grd"], png_prefix=prefix,
                        kinds=("couleur",),
                        srf_path=f"{prefix}.srf",
                        remove_axes=self.aksil.get(), log=self.log)
                    self.log(f"SRF : {prefix}.srf")
        except Exception as exc:
            self.log(f"Erreur export : {exc}")
            messagebox.showerror("Erreur", str(exc))

    def show_results(self):
        if not self._require_result():
            return
        lines = [f"{name}  →  Stat {info['stat']}\n      {info['grd']}"
                 for name, info in sorted(self.results.items())]
        messagebox.showinfo("RÉSULTATS", "\n".join(lines) or "Aucun résultat")
