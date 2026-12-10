"""Fenêtre principale : en-tête + carnet à 4 onglets."""
import tkinter as tk
from tkinter import messagebox, ttk

from ..config import load, save
from .tab_autoclicker import AutoClickerTab
from .tab_jeolidar import JeoLidarTab
from .tab_dual import DualTab
from .tab_elevation import ElevationTab
from .tab_files import FilesTab

HELP_TEXT = """OTOMATİK SURFER PRO — Aide

1. Onglet « SURFER PRO DUAL » : sélectionnez un fichier .dat (x, y, z),
   choisissez les 3 formats (TEMEL / GELIŞMIŞ / ULT) puis lancez.
   Avec Surfer installé, les cartes relief/contour sont créées et
   exportées en PNG / SRF. Sans Surfer, les grilles .grd ASCII sont
   produites par le moteur Python intégré.

2. Onglet « ELEVATION GALILO » : chargez un KML (ou saisissez une
   coordonnée), réglez la surface (m²) et le pas de grille (m), puis
   « CRÉER ». Les sorties vont dans ~/Desktop/<dossier de sortie>.

3. Onglet « AUTOCLICKER » : clics automatiques à intervalle réglable
   (nécessite pyautogui sur Windows).

4. Onglet « EK DOSYALAR » : contenu du dossier de sortie.

Aucune donnée n'est envoyée sur Internet."""


class MainWindow(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("OTOMATİK SURFER PRO")
        self.geometry("980x720")
        self.minsize(860, 620)

        self.cfg = load()
        self.surfer = None

        header = tk.Frame(self, bg="#1e3a5f", pady=8)
        header.pack(fill="x")
        tk.Label(header, text="★ OTOMATİK SURFER PRO ★",
                 bg="#1e3a5f", fg="white",
                 font=("Segoe UI", 13, "bold")).pack()
        sub = (f"{self.cfg.get('user', 'Utilisateur')}  |  "
               f"Licence : {self.cfg['license']['start']} - "
               f"{self.cfg['license']['end']}")
        tk.Label(header, text=sub, bg="#1e3a5f", fg="#cfe0f3").pack()
        tk.Button(header, text="AIDE", command=self.show_help).pack(pady=4)

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(expand=True, fill="both", padx=8, pady=8)

        self.tab_dual = DualTab(self.notebook, self)
        self.tab_elev = ElevationTab(self.notebook, self)
        self.tab_click = AutoClickerTab(self.notebook, self)
        self.tab_jeo = JeoLidarTab(self.notebook, self)
        self.tab_files = FilesTab(self.notebook, self)

        self.notebook.add(self.tab_dual.frame, text="SURFER PRO DUAL")
        self.notebook.add(self.tab_elev.frame, text="ELEVATION GALILO")
        self.notebook.add(self.tab_click.frame, text="AUTOCLICKER")
        self.notebook.add(self.tab_jeo.frame, text="JeoLidar (Fergani Pro V3)")
        self.notebook.add(self.tab_files.frame, text="FICHIERS DE SORTIE")

        self.tab_dual.apply_config(self.cfg["dual"])
        self.tab_elev.apply_config(self.cfg["elevation"])
        self.tab_click.apply_config(self.cfg["autoclicker"])
        self.tab_jeo.apply_config(self.cfg.get("jeolidar", {}))

        self.protocol("WM_DELETE_WINDOW", self.on_close)

    def get_surfer(self):
        if self.surfer is None:
            from ..core.surfer_auto import SurferAuto
            self.surfer = SurferAuto(visible=True)
        return self.surfer

    def persist(self):
        self.tab_dual.collect(self.cfg["dual"])
        self.tab_elev.collect(self.cfg["elevation"])
        self.tab_click.collect(self.cfg["autoclicker"])
        self.tab_jeo.collect(self.cfg.setdefault("jeolidar", {}))
        save(self.cfg)

    def show_help(self):
        messagebox.showinfo("AIDE", HELP_TEXT)

    def on_close(self):
        try:
            self.persist()
            if self.surfer is not None:
                self.surfer.quit()
        finally:
            self.destroy()


def main():
    MainWindow().mainloop()
