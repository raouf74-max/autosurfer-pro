"""Onglet « JeoLidar — Fergani Pro V3 » : données terrain, UTM/WGS84,
grille fine, carte locale 127.0.0.1."""
import os
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from ..core.grid_math import bounds as pts_bounds
from ..core.analysis import detect_anomalies, kinz_check
from ..core.kmz import is_wgs84
from ..core.targets import find_targets, save_targets_kml
from ..core.grid_server import LAYERS, GridServer
from ..core.kml_parser import parse_kml
from ..core.pipeline import make_grid
from ..core.utm import (band_to_northern, latlon_to_utm_full,
                        utm_to_latlon)


class JeoLidarTab:
    def __init__(self, notebook, app):
        self.app = app
        self.frame = ttk.Frame(notebook, padding=10)
        self.server = GridServer(log=self.log)
        self._data = {1: [], 2: []}
        self._grid_points = []
        self._busy = False
        self.kinz_polygon = None
        self.kinz_name = ""
        self._build()

    def _build(self):
        head = ttk.Frame(self.frame)
        head.pack(fill="x")
        ttk.Label(head, text="FERGANI PRO V3",
                  font=("Segoe UI", 13, "bold")).pack()

        files = ttk.LabelFrame(self.frame, text="DONNÉES (DOSYA SEÇ)",
                               padding=8)
        files.pack(fill="x", pady=4)
        self.source_var = tk.StringVar(value="DONNÉES 2")
        ttk.Label(files, text="Source :").pack(side="left")
        ttk.Combobox(files, textvariable=self.source_var, width=10,
                     values=["DONNÉES 1", "DONNÉES 2"],
                     state="readonly").pack(side="left", padx=4)
        ttk.Button(files, text="Choisir un fichier",
                   command=self.pick_file).pack(side="left", padx=4)
        self.count_lbl = ttk.Label(files, text="0 points chargés")
        self.count_lbl.pack(side="left", padx=8)

        params = ttk.LabelFrame(self.frame, text="PARAMÈTRES", padding=8)
        params.pack(fill="x", pady=4)
        self.alan_var = tk.StringVar(value="3000")
        self.grid_var = tk.StringVar(value="0.5")
        ttk.Label(params, text="Surface (m²) :").pack(side="left")
        ttk.Entry(params, textvariable=self.alan_var, width=8).pack(
            side="left", padx=4)
        ttk.Label(params, text="Grille (m) :").pack(side="left", padx=(10, 0))
        ttk.Entry(params, textvariable=self.grid_var, width=6).pack(
            side="left", padx=4)
        ttk.Button(params, text="CRÉER LA GRILLE",
                   command=self.create_grid).pack(side="left", padx=10)
        ttk.Button(params, text="NETTOYER",
                   command=self.clear_grid).pack(side="left")

        map_box = ttk.LabelFrame(self.frame, text="CARTE", padding=8)
        map_box.pack(fill="x", pady=4)
        self.zoom_var = tk.StringVar(value="15")
        self.mod_var = tk.StringVar(value="8")
        ttk.Label(map_box, text="Zoom :").pack(side="left")
        ttk.Entry(map_box, textvariable=self.zoom_var, width=4).pack(
            side="left", padx=4)
        ttk.Label(map_box, text="Mod :").pack(side="left", padx=(10, 0))
        ttk.Combobox(map_box, textvariable=self.mod_var, width=4,
                     values=[str(i) for i in range(1, 9)],
                     state="readonly").pack(side="left", padx=4)
        ttk.Button(map_box, text="GRILLE EN LIGNE (127.0.0.1)",
                   command=self.show_online).pack(side="left", padx=10)
        ttk.Label(map_box, text="Couche :").pack(side="left", padx=(10, 0))
        self.layer_var = tk.StringVar(value="Plan (OSM)")
        ttk.Combobox(map_box, textvariable=self.layer_var, width=17,
                     values=list(LAYERS.keys()), state="readonly").pack(
            side="left", padx=4)
        ttk.Button(map_box, text="Arrêter le serveur",
                   command=self.server.stop).pack(side="left")

        coords = ttk.LabelFrame(
            self.frame, text="COORDONNÉES / CONVERSION UTM → WGS84", padding=8)
        coords.pack(fill="x", pady=4)
        self.format_var = tk.StringVar(value="WGS84")
        ttk.Label(coords, text="Format :").pack(side="left")
        ttk.Combobox(coords, textvariable=self.format_var, width=8,
                     values=["WGS84", "UTM"], state="readonly").pack(
            side="left", padx=4)
        self.coord_in = tk.StringVar()
        ttk.Label(coords, text="Valeurs (lat,lon  ou  E,N,zone) :").pack(
            side="left", padx=(10, 0))
        ttk.Entry(coords, textvariable=self.coord_in, width=26).pack(
            side="left", padx=4)
        ttk.Button(coords, text="Convertir", command=self.convert).pack(
            side="left", padx=4)
        self.coord_out = ttk.Label(coords, text="—")
        self.coord_out.pack(side="left", padx=8)


        coordlist = ttk.LabelFrame(
            self.frame,
            text="LISTE DE COORDONNÉES (EKLE / DÜZENLE / SİL / TEMİZLE)",
            padding=8)
        coordlist.pack(fill="both", pady=4)
        self.coord_tree = ttk.Treeview(
            coordlist, columns=("x", "y", "z"), show="headings", height=5)
        self.coord_tree.heading("x", text="X / Longitude")
        self.coord_tree.heading("y", text="Y / Latitude")
        self.coord_tree.heading("z", text="Z")
        self.coord_tree.pack(side="left", fill="both", expand=True)
        cbtns = ttk.Frame(coordlist)
        cbtns.pack(side="left", fill="y", padx=6)
        ttk.Button(cbtns, text="Ajouter", width=13,
                   command=self.coord_add).pack(pady=2)
        ttk.Button(cbtns, text="Modifier", width=13,
                   command=self.coord_edit).pack(pady=2)
        ttk.Button(cbtns, text="Supprimer", width=13,
                   command=self.coord_delete).pack(pady=2)
        ttk.Button(cbtns, text="Vider", width=13,
                   command=self.coord_clear).pack(pady=2)
        ttk.Button(cbtns, text="→ Source active", width=13,
                   command=self.coord_to_data).pack(pady=(10, 2))
        ttk.Button(cbtns, text="Exporter .dat", width=13,
                   command=self.coord_export).pack(pady=2)

        ai = ttk.LabelFrame(
            self.frame, text="ANALYSE IA — ANOMALIES + CONTRÔLE KINZ",
            padding=8)
        ai.pack(fill="x", pady=4)
        ttk.Button(ai, text="TEST DE CONFORMITÉ (UYUM TEST)",
                   command=self.run_compliance).pack(side="left", padx=2)
        ttk.Button(ai, text="ANALYSE IA (Aİ ANALİZİ)",
                   command=self.run_ai).pack(side="left", padx=2)
        ttk.Button(ai, text="ANALYSE CIBLE (HEDEF)",
                   command=self.run_targets).pack(side="left", padx=2)
        self.ai_result = ttk.Label(ai, text="—")
        self.ai_result.pack(side="left", padx=12)

        kinz = ttk.LabelFrame(
            self.frame, text="KINZ / KYS — LISTE DES FICHIERS (YÜKLE / SİL)",
            padding=8)
        kinz.pack(fill="x", pady=4)
        ttk.Button(kinz, text="Charger un KML de frontière",
                   command=self.kinz_load).pack(side="left", padx=2)
        ttk.Button(kinz, text="Supprimer",
                   command=self.kinz_remove).pack(side="left", padx=2)
        self.kinz_lbl = ttk.Label(kinz, text="Aucune frontière chargée")
        self.kinz_lbl.pack(side="left", padx=10)

        reset_box = ttk.Frame(self.frame)
        reset_box.pack(fill="x")
        ttk.Button(reset_box, text="RÉINITIALISER (SIFIRLA)",
                   command=self.reset).pack(side="left")

        logbox = ttk.LabelFrame(self.frame, text="JOURNAL", padding=4)
        logbox.pack(fill="both", expand=True, pady=4)
        self.log_text = tk.Text(logbox, height=8, state="disabled")
        self.log_text.pack(fill="both", expand=True)

    def pick_file(self):
        path = filedialog.askopenfilename(
            title="Choisir un fichier de données",
            filetypes=[("Données", "*.dat *.csv *.xyz *.txt *.kml"),
                       ("Tous", "*.*")])
        if not path:
            return
        slot = 1 if self.source_var.get() == "DONNÉES 1" else 2
        try:
            if path.lower().endswith(".kml"):
                pts = parse_kml(path)
            else:
                pts = []
                with open(path, "r", encoding="utf-8") as f:
                    for line in f:
                        parts = line.replace(",", " ").split()
                        if len(parts) >= 2:
                            try:
                                x = float(parts[0])
                                y = float(parts[1])
                                z = float(parts[2]) if len(parts) >= 3 else 0.0
                            except ValueError:
                                continue
                            pts.append((x, y, z))
            self._data[slot] = pts
            self.count_lbl.configure(
                text=f"{len(pts)} points chargés (DONNÉES {slot})")
            self.log(f"{len(pts)} points chargés depuis {os.path.basename(path)}"
                     f" → DONNÉES {slot}")
        except OSError as exc:
            messagebox.showerror("Erreur", str(exc))

    def _active_points(self):
        slot = 1 if self.source_var.get() == "DONNÉES 1" else 2
        return self._data[slot]

    def create_grid(self):
        if self._busy:
            return
        pts = self._active_points()
        if not pts:
            messagebox.showerror(
                "Erreur", "Chargez d'abord un fichier de données")
            return
        try:
            aralik = float(self.grid_var.get())
        except ValueError:
            messagebox.showerror(
                "Erreur", "Grille : valeur numérique requise")
            return
        self._busy = True
        threading.Thread(target=self._create_bg, args=(pts, aralik),
                         daemon=True).start()

    def _create_bg(self, pts, aralik):
        try:
            self.log("JeoLidar : création de la grille...")
            out_dir = self._output_dir()
            surfer = self.app.get_surfer()
            grd = os.path.join(out_dir, "JeoLidarGrid.grd")
            make_grid(pts, grd, yontem=1, nokta=64,
                      spacing=aralik if surfer is None or not surfer.available
                      else None,
                      surfer=surfer, log=self.log)
            self._grid_points = pts
            self.log("JeoLidar : PRÊT ✔")
        except Exception as exc:
            self.log(f"Erreur : {exc}")
            messagebox.showerror("Erreur", str(exc))
        finally:
            self._busy = False

    def _output_dir(self):
        desktop = os.path.join(os.path.expanduser("~"), "Desktop")
        if not os.path.isdir(desktop):
            desktop = os.path.expanduser("~")
        path = os.path.join(desktop, "AKINCI_JeoLidar")
        os.makedirs(path, exist_ok=True)
        return path

    def show_online(self):
        pts = self._grid_points or self._active_points()
        if not pts:
            messagebox.showerror(
                "Erreur", "Créez d'abord la grille (ou chargez des données)")
            return
        xlo, xhi, ylo, yhi = pts_bounds(pts)
        b = [(yhi, xlo), (yhi, xhi), (ylo, xhi), (ylo, xlo)]
        try:
            self.server.start(
                pts, b, banner=f"JeoLidar — Mod {self.mod_var.get()}",
                layer=self.layer_var.get(), kinz=self.kinz_polygon)
        except OSError as exc:
            messagebox.showerror("Erreur", f"Serveur local : {exc}")

    def convert(self):
        raw = self.coord_in.get().strip().replace(",", " ").split()
        try:
            if self.format_var.get() == "UTM":
                e, n, zone = float(raw[0]), float(raw[1]), int(raw[2])
                northern = band_to_northern(raw[3]) if len(raw) > 3 else True
                lat, lon = utm_to_latlon(e, n, zone, northern=northern)
                self.coord_out.configure(
                    text=f"WGS84 : {lat:.6f}, {lon:.6f}")
            else:
                lat, lon = float(raw[0]), float(raw[1])
                e, n, zone, band = latlon_to_utm_full(lat, lon)
                self.coord_out.configure(
                    text=f"UTM : E {e:.1f}, N {n:.1f}, zone {zone}{band}")
        except (IndexError, ValueError) as exc:
            messagebox.showerror(
                "Erreur", f"Valeurs invalides : {exc}")

    def clear_grid(self):
        self._grid_points = []
        self.log("Grille nettoyée")

    def reset(self):
        self._data = {1: [], 2: []}
        self._grid_points = []
        self.count_lbl.configure(text="0 points chargés")
        self.log("Réinitialisé (SIFIRLA)")


    def coord_add(self):
        self._coord_dialog(None)

    def coord_edit(self):
        sel = self.coord_tree.selection()
        if not sel:
            messagebox.showerror("Erreur", "Sélectionnez une ligne")
            return
        idx = self.coord_tree.index(sel[0])
        vals = self.coord_tree.item(sel[0], "values")
        self._coord_dialog([float(v) for v in vals], index=idx)

    def _coord_dialog(self, initial, index=None):
        win = tk.Toplevel(self.frame)
        win.title("Coordonnées")
        vars_ = [tk.StringVar(value=str(v)) for v in initial] \
            if initial else [tk.StringVar() for _ in range(3)]
        labels = ("X / Longitude", "Y / Latitude", "Z")
        for i, (lbl, var) in enumerate(zip(labels, vars_)):
            ttk.Label(win, text=lbl).grid(row=i, column=0, padx=6, pady=3)
            ttk.Entry(win, textvariable=var, width=16).grid(
                row=i, column=1, padx=6)
        def ok():
            try:
                vals = [float(v.get().replace(",", ".")) for v in vars_]
            except ValueError:
                messagebox.showerror("Erreur", "Valeurs numériques requises",
                                     parent=win)
                return
            if index is None:
                self.coord_tree.insert("", "end", values=vals)
            else:
                self.coord_tree.item(
                    self.coord_tree.get_children()[index], values=vals)
            win.destroy()
        ttk.Button(win, text="OK", command=ok).grid(
            row=3, column=0, columnspan=2, pady=8)

    def coord_delete(self):
        for item in self.coord_tree.selection():
            self.coord_tree.delete(item)

    def coord_clear(self):
        self.coord_tree.delete(*self.coord_tree.get_children())

    def _coord_points(self):
        return [tuple(float(v) for v in self.coord_tree.item(i, "values"))
                for i in self.coord_tree.get_children()]

    def coord_to_data(self):
        pts = self._coord_points()
        if not pts:
            messagebox.showerror("Erreur", "La liste est vide")
            return
        slot = 1 if self.source_var.get() == "DONNÉES 1" else 2
        self._data[slot] = pts
        self.count_lbl.configure(
            text=f"{len(pts)} points chargés (DONNÉES {slot})")
        self.log(f"{len(pts)} points de la liste → DONNÉES {slot}")

    def coord_export(self):
        pts = self._coord_points()
        if not pts:
            messagebox.showerror("Erreur", "La liste est vide")
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".dat", filetypes=[("Données", "*.dat")])
        if not path:
            return
        with open(path, "w", encoding="utf-8") as f:
            for x, y, z in pts:
                f.write(f"{x}\t{y}\t{z}\n")
        self.log(f"Liste exportée : {path}")

    def kinz_load(self):
        path = filedialog.askopenfilename(
            title="Frontière KINZ / KYS",
            filetypes=[("KML/KMZ", "*.kml *.kmz"), ("Tous", "*.*")])
        if not path:
            return
        pts = parse_kml(path)
        if len(pts) < 3:
            messagebox.showerror("Erreur",
                                 "Moins de 3 points : polygone impossible")
            return
        self.kinz_polygon = [(p[0], p[1]) for p in pts]
        self.kinz_name = os.path.basename(path)
        self.kinz_lbl.configure(
            text=f"{self.kinz_name} ({len(pts)} sommets)")

    def kinz_remove(self):
        self.kinz_polygon = None
        self.kinz_name = ""
        self.kinz_lbl.configure(text="Aucune frontière chargée")

    def run_ai(self):
        pts = self._active_points() or self._grid_points
        if not pts:
            messagebox.showerror("Erreur", "Aucune donnée à analyser")
            return
        counts = detect_anomalies(pts)
        self.ai_result.configure(
            text=f"Élevé {counts['high']}  |  Moyen {counts['medium']}  |  "
                 f"Faible {counts['low']}")
        self.log(f"Analyse IA : {counts}")

    def run_targets(self):
        pts = self._active_points() or self._grid_points
        if not pts:
            messagebox.showerror("Erreur", "Aucune donnée à analyser")
            return
        if not is_wgs84(pts):
            messagebox.showerror(
                "Erreur",
                "Cibles : coordonnées WGS84 requises (degrés, pas UTM)")
            return
        targets = find_targets(pts)
        if not targets:
            self.ai_result.configure(text="Aucune cible (score > 2)")
            self.log("Analyse cible : aucune anomalie assez forte")
            return
        out_dir = self._output_dir()
        kml = save_targets_kml(
            targets, os.path.join(out_dir, "JeoLidar_Cibles.kml"),
            name="JeoLidar — Cibles")
        self.ai_result.configure(text=f"Cibles : {len(targets)}")
        for i, (lon, lat, score, val) in enumerate(targets, start=1):
            self.log(f"CIBLE {i} : {lat:.6f}, {lon:.6f} "
                     f"(score {score:.2f}, valeur {val:.2f})")
        self.log(f"KML des cibles : {kml}")

    def run_compliance(self):
        pts = self._active_points() or self._grid_points
        if not pts:
            messagebox.showerror("Erreur", "Aucune donnée à contrôler")
            return
        if not self.kinz_polygon:
            messagebox.showerror(
                "Erreur", "Chargez d'abord une frontière KINZ (KML)")
            return
        res = kinz_check(pts, self.kinz_polygon)
        self.ai_result.configure(
            text=f"Dans KINZ : {res['inside']}  |  Hors KINZ : "
                 f"{res['outside']}")
        self.log(f"Test de conformité KINZ : {res}")

    def log(self, msg):
        self.log_text.configure(state="normal")
        self.log_text.insert("end", msg + "\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def collect(self, section):
        section["source"] = self.source_var.get()
        section["alan"] = self.alan_var.get()
        section["grid"] = self.grid_var.get()
        section["zoom"] = self.zoom_var.get()
        section["mod"] = self.mod_var.get()
        section["format"] = self.format_var.get()
        section["layer"] = self.layer_var.get()

    def apply_config(self, section):
        self.source_var.set(section.get("source", "DONNÉES 2"))
        self.alan_var.set(str(section.get("alan", "3000")))
        self.grid_var.set(str(section.get("grid", "0.5")))
        self.zoom_var.set(str(section.get("zoom", "15")))
        self.mod_var.set(str(section.get("mod", "8")))
        self.format_var.set(section.get("format", "WGS84"))
        self.layer_var.set(section.get("layer", "Plan (OSM)"))
