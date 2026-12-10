"""Onglet « ELEVATION GALILO » : KML / coordonnées -> grille + carte."""
import os
import threading
import tkinter as tk
import webbrowser
from tkinter import filedialog, messagebox, ttk

from ..core.elevation import fetch_elevations
from ..core.grid_math import patch_around_point
from ..core.kml_parser import parse_kml, points_to_dat
from ..core.kmz import export_kmz, is_wgs84
from ..core.pipeline import make_grid
from ..core.targets import find_targets, save_targets_kml


class ElevationTab:
    def __init__(self, notebook, app):
        self.app = app
        self.frame = ttk.Frame(notebook, padding=10)
        self._build()
        self._busy = False

    def _build(self):
        kml_box = ttk.LabelFrame(self.frame, text="KML", padding=8)
        kml_box.pack(fill="x")
        self.kml_var = tk.StringVar()
        ttk.Entry(kml_box, textvariable=self.kml_var).pack(
            side="left", expand=True, fill="x")
        ttk.Button(kml_box, text="Choisir un KML", command=self.pick_kml).pack(
            side="left", padx=4)
        ttk.Button(kml_box, text="Pas de KML",
                   command=lambda: self.kml_var.set("")).pack(side="left")

        params = ttk.LabelFrame(self.frame, text="PARAMÈTRES", padding=8)
        params.pack(fill="x", pady=6)
        self.alan_var = tk.StringVar(value="3000")
        self.aralik_var = tk.StringVar(value="1.5")
        self.yontem_var = tk.StringVar(value="Méthode 1")
        for label, var, width in (("Surface (m²) :", self.alan_var, 8),
                                  ("Pas de grille (m) :", self.aralik_var, 6)):
            row = ttk.Frame(params)
            row.pack(side="left", padx=8)
            ttk.Label(row, text=label).pack(side="left")
            ttk.Entry(row, textvariable=var, width=width).pack(side="left")
        ttk.Label(params, text="Méthode de grille").pack(side="left", padx=8)
        ttk.Combobox(params, textvariable=self.yontem_var, width=10,
                     values=["Méthode 1", "Méthode 2"],
                     state="readonly").pack(side="left")
        ttk.Button(params, text="Réinitialiser la grille",
                   command=lambda: self.log("Grille réinitialisée")).pack(
            side="left", padx=8)
        self.elevero_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(params, text="Élévations réelles (Internet)",
                        variable=self.elevero_var).pack(side="left", padx=8)

        filt = ttk.LabelFrame(
            self.frame,
            text="FILTRES (ELEME) — EŞİK / MEDYAN / ÜST ÇEYREK / LISSAGE",
            padding=8)
        filt.pack(fill="x", pady=6)
        self.eleme_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(filt, text="Filtrage ACTIF", variable=self.eleme_var
                        ).pack(side="left", padx=4)
        self.esik_var = tk.StringVar(value="0")
        self.medyan_var = tk.StringVar(value="0")
        self.ceyrek_var = tk.StringVar(value="0")
        for label, var, width in (("Seuil :", self.esik_var, 7),
                                  ("Médiane :", self.medyan_var, 4),
                                  ("Quartile sup. :", self.ceyrek_var, 4)):
            row = ttk.Frame(filt)
            row.pack(side="left", padx=6)
            ttk.Label(row, text=label).pack(side="left")
            ttk.Entry(row, textvariable=var, width=width).pack(side="left")
        self.lissage_var = tk.StringVar(value="0")
        row_l = ttk.Frame(filt)
        row_l.pack(side="left", padx=10)
        ttk.Label(row_l, text="Lissage :").pack(side="left")
        ttk.Combobox(row_l, textvariable=self.lissage_var, width=8,
                     values=["0", "1", "2", "3"], state="readonly").pack(
            side="left")

        actions = ttk.LabelFrame(self.frame, text="OPÉRATIONS SUR LA CARTE",
                                 padding=8)
        actions.pack(fill="x", pady=6)
        ttk.Button(actions, text="OUVRIR LA CARTE WEB",
                   command=self.open_web_map).pack(side="left", padx=4)
        ttk.Button(actions, text="CRÉER", command=self.create).pack(
            side="left", padx=4)
        ttk.Button(actions, text="ANALYSE CIBLE (HEDEF)",
                   command=self.run_targets).pack(side="left", padx=4)
        ttk.Button(actions, text="OUVRIR LE DOSSIER", command=self.open_folder).pack(
            side="left", padx=4)

        coords = ttk.LabelFrame(self.frame, text="COORDONNÉES", padding=8)
        coords.pack(fill="x", pady=6)
        self.coord_var = tk.StringVar()
        ttk.Label(coords, text="Latitude, Longitude :").pack(side="left")
        self.coord_entry = ttk.Entry(coords, textvariable=self.coord_var,
                                     width=26)
        self.coord_entry.pack(side="left", padx=6)
        self.gizle_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(coords, text="Masquer les coordonnées (***)",
                        variable=self.gizle_var,
                        command=self.refresh_coord_display).pack(
            side="left", padx=8)
        self.degistir_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(coords, text="Inverser Latitude/Longitude",
                        variable=self.degistir_var).pack(side="left", padx=8)
        ttk.Button(coords, text="Récupérer du KML →",
                   command=self.fill_from_kml).pack(side="left", padx=8)

        out = ttk.LabelFrame(self.frame, text="DOSSIER DE SORTIE", padding=8)
        out.pack(fill="x", pady=6)
        self.folder_var = tk.StringVar(value="AKINCI_Elevation")
        ttk.Label(out, text="Nom du dossier :").pack(side="left")
        ttk.Entry(out, textvariable=self.folder_var, width=24).pack(
            side="left", padx=6)
        ttk.Label(out, text="Créé sur le Bureau").pack(side="left")

        logbox = ttk.LabelFrame(self.frame, text="JOURNAL", padding=4)
        logbox.pack(fill="both", expand=True, pady=4)
        self.log_text = tk.Text(logbox, height=9, state="disabled")
        self.log_text.pack(fill="both", expand=True)
        btns = ttk.Frame(self.frame)
        btns.pack(fill="x")
        ttk.Button(btns, text="EFFACER LE JOURNAL", command=self.clear_log).pack(
            side="right")

    def pick_kml(self):
        path = filedialog.askopenfilename(
            title="Choisir un fichier KML", filetypes=[("KML/KMZ", "*.kml *.kmz"),
                                        ("Tous", "*.*")])
        if path:
            self.kml_var.set(path)
            self.fill_from_kml()

    def fill_from_kml(self):
        path = self.kml_var.get().strip()
        if path and os.path.isfile(path):
            try:
                pts = parse_kml(path)
                if pts:
                    lon, lat = pts[0][0], pts[0][1]
                    self._set_coords(lat, lon)
                    self.log(f"KML : {len(pts)} points chargés")
            except Exception as exc:
                self.log(f"KML illisible : {exc}")

    def _set_coords(self, a, b):
        if self.degistir_var.get():
            self.coord_var.set(f"{a:.6f}, {b:.6f}")
        else:
            self.coord_var.set(f"{b:.6f}, {a:.6f}")
        self.refresh_coord_display()

    def _parse_coords(self):
        raw = self.coord_var.get().strip()
        if not raw:
            return None
        parts = raw.replace(",", " ").split()
        if len(parts) < 2:
            raise ValueError("Coordonnées attendues : lat, lon")
        lat, lon = float(parts[0]), float(parts[1])
        if self.degistir_var.get():
            return lat, lon
        return lon, lat

    def refresh_coord_display(self):
        if self.gizle_var.get():
            self.coord_entry.configure(show="*")
        else:
            self.coord_entry.configure(show="")

    def open_web_map(self):
        try:
            latlon = self._parse_coords()
        except ValueError as exc:
            messagebox.showerror("Erreur", str(exc))
            return
        if not latlon:
            messagebox.showwarning("Erreur", "Saisissez d'abord des coordonnées")
            return
        webbrowser.open(
            f"https://www.google.com/maps/@?api=1&map_action=map"
            f"&center={latlon[0]},{latlon[1]}&zoom=17")
        self.log("Carte web ouverte")

    def output_dir(self):
        desktop = os.path.join(os.path.expanduser("~"), "Desktop")
        if not os.path.isdir(desktop):
            desktop = os.path.expanduser("~")
        path = os.path.join(desktop, self.folder_var.get() or "AKINCI_Elevation")
        os.makedirs(path, exist_ok=True)
        return path

    def open_folder(self):
        path = self.output_dir()
        if os.name == "nt":
            os.startfile(path)  # noqa: S606
        elif os.uname().sysname == "Darwin":
            os.system(f'open "{path}" &')  # noqa: S605
        else:
            os.system(f'xdg-open "{path}" &')  # noqa: S605

    def run_targets(self):
        try:
            if os.path.isfile(self.kml_var.get().strip()):
                pts = parse_kml(self.kml_var.get().strip())
            else:
                pts = self._parse_coords() and                     patch_around_point(self._parse_coords()[1],
                                       self._parse_coords()[0], 10000, 5)
        except (ValueError, TypeError):
            pts = []
        if not pts:
            messagebox.showerror(
                "Erreur", "Chargez un KML ou saisissez une coordonnée")
            return
        if not is_wgs84(pts):
            messagebox.showerror(
                "Erreur",
                "Cibles : coordonnées WGS84 requises (degrés, pas UTM)")
            return
        targets = find_targets(pts)
        if not targets:
            self.log("Analyse cible : aucune anomalie assez forte")
            messagebox.showinfo("Analyse cible",
                                "Aucune cible détectée (score > 2)")
            return
        out_dir = self.output_dir()
        kml = save_targets_kml(
            targets, os.path.join(out_dir, "Cibles.kml"),
            name="Elevation — Cibles")
        for i, (lon, lat, score, val) in enumerate(targets, start=1):
            self.log(f"CIBLE {i} : {lat:.6f}, {lon:.6f} "
                     f"(score {score:.2f}, valeur {val:.2f})")
        self.log(f"KML des cibles : {kml}")
        messagebox.showinfo("Analyse cible",
                            f"{len(targets)} cible(s) — voir le journal")

    def create(self):
        if self._busy:
            return
        try:
            alan = float(self.alan_var.get())
            aralik = float(self.aralik_var.get())
        except ValueError:
            messagebox.showerror("Erreur", "Surface / pas : valeurs numériques requises")
            return
        kml = self.kml_var.get().strip()
        try:
            coords = self._parse_coords()
        except ValueError as exc:
            messagebox.showerror("Erreur", str(exc))
            return
        if kml and os.path.isfile(kml):
            loader = lambda: parse_kml(kml)  # noqa: E731
            source = os.path.splitext(os.path.basename(kml))[0]
        elif coords:
            lat, lon = coords
            loader = lambda: patch_around_point(lon, lat, alan, aralik)  # noqa: E731
            source = "Koordinat"
        else:
            messagebox.showerror(
                "Erreur", "Chargez un KML ou saisissez une coordonnée")
            return
        self._busy = True
        threading.Thread(target=self._create_bg,
                         args=(loader, source, alan, aralik),
                         daemon=True).start()

    def _create_bg(self, loader, source, alan, aralik):
        try:
            from ..core.surfer_auto import SurferAuto
            self.log("TRAVAIL : en cours...")
            points = loader()
            if not points:
                raise ValueError("Aucun point trouvé")
            self.log(f"{len(points)} points ({source})")
            if self.elevero_var.get():
                points = fetch_elevations(points, log=self.log)
            out_dir = self.output_dir()
            base = os.path.join(out_dir, "AkinciGrid")
            dat = base + ".dat"
            points_to_dat(points, dat)
            yontem = {"Méthode 1": 1, "Méthode 2": 2}.get(self.yontem_var.get(), 1)
            surfer = self.app.get_surfer()
            grd = base + ".grd"
            make_grid(points, grd, yontem=yontem, nokta=64,
                      spacing=aralik if surfer is None or not surfer.available
                      else None,
                      surfer=surfer, log=self.log,
                      esik=self._num(self.esik_var),
                      medyan_k=self._num(self.medyan_var),
                      ust_ceyrek_k=self._num(self.ceyrek_var),
                      eleme=self.eleme_var.get(),
                      smooth=int(self._num(self.lissage_var)))
            if surfer.available:
                pngs = surfer.export_maps(
                    grd, png_prefix=os.path.join(out_dir, source),
                    kinds=("couleur", "contour", "relief", "3d"),
                    srf_path=os.path.join(out_dir, f"{source}.srf"),
                    log=self.log)
                self.log(f"Analyse terminée : {len(pngs)} image(s) "
                         "exportée(s) (couleur, contour, relief, 3D)")
                png = pngs.get("couleur") or next(iter(pngs.values()), None)
                if png:
                    try:
                        kmz = export_kmz(png,
                                         os.path.join(out_dir, f"{source}.kmz"),
                                         source, points)
                        if kmz:
                            self.log(f"Google Earth KMZ : {kmz}")
                    except Exception as exc:
                        self.log(f"KMZ : {exc}")
            self.log("TRAVAIL : PRÊT ✔")
            self.log(f"Çıktı : {out_dir}")
        except Exception as exc:
            self.log(f"Erreur : {exc}")
            messagebox.showerror("Erreur", str(exc))
        finally:
            self._busy = False

    @staticmethod
    def _num(var):
        try:
            return float(var.get())
        except ValueError:
            return 0.0

    def log(self, msg):
        self.log_text.configure(state="normal")
        self.log_text.insert("end", msg + "\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def clear_log(self):
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.configure(state="disabled")

    def collect(self, section):
        section["kml"] = self.kml_var.get()
        section["alan"] = self.alan_var.get()
        section["aralik"] = self.aralik_var.get()
        section["yontem"] = self.yontem_var.get()
        section["gizle"] = self.gizle_var.get()
        section["degistir"] = self.degistir_var.get()
        section["klasor"] = self.folder_var.get()
        section["koordinat"] = self.coord_var.get()
        section["elevero"] = self.elevero_var.get()
        section["eleme"] = self.eleme_var.get()
        section["esik"] = self.esik_var.get()
        section["medyan"] = self.medyan_var.get()
        section["ceyrek"] = self.ceyrek_var.get()
        section["lissage"] = self.lissage_var.get()

    def apply_config(self, section):
        self.kml_var.set(section.get("kml", ""))
        self.alan_var.set(str(section.get("alan", "3000")))
        self.aralik_var.set(str(section.get("aralik", "1.5")))
        self.yontem_var.set(section.get("yontem", "Méthode 1"))
        self.gizle_var.set(section.get("gizle", True))
        self.degistir_var.set(section.get("degistir", True))
        self.folder_var.set(section.get("klasor", "AKINCI_Elevation"))
        self.coord_var.set(section.get("koordinat", ""))
        self.elevero_var.set(section.get("elevero", True))
        self.eleme_var.set(section.get("eleme", False))
        self.esik_var.set(str(section.get("esik", "0")))
        self.medyan_var.set(str(section.get("medyan", "0")))
        self.ceyrek_var.set(str(section.get("ceyrek", "0")))
        self.lissage_var.set(str(section.get("lissage", "0")))
        self.refresh_coord_display()
