"""Onglet « EK DOSYALAR » : liste des fichiers du dossier de sortie."""
import os
import tkinter as tk
from tkinter import ttk


class FilesTab:
    def __init__(self, notebook, app):
        self.app = app
        self.frame = ttk.Frame(notebook, padding=10)
        self._build()

    def _build(self):
        box = ttk.LabelFrame(self.frame, text="FICHIERS DE SORTIE (dossier de sortie)",
                             padding=8)
        box.pack(fill="both", expand=True)
        btns = ttk.Frame(box)
        btns.pack(fill="x")
        ttk.Button(btns, text="Actualiser",
                   command=self.refresh).pack(side="left", padx=2)
        ttk.Button(btns, text="Ouvrir le dossier",
                   command=lambda: self.app.tab_elev.open_folder()).pack(
            side="left", padx=2)
        self.tree = ttk.Treeview(box, columns=("name", "mtime", "size"),
                                 show="headings", height=18)
        self.tree.heading("name", text="Nom")
        self.tree.heading("mtime", text="Modifié le")
        self.tree.heading("size", text="Taille")
        self.tree.column("name", width=380)
        self.tree.column("mtime", width=160)
        self.tree.column("size", width=100, anchor="e")
        self.tree.pack(fill="both", expand=True, pady=6)

    def refresh(self):
        self.tree.delete(*self.tree.get_children())
        try:
            out_dir = self.app.tab_elev.output_dir()
        except Exception:
            return
        for name in sorted(os.listdir(out_dir)):
            path = os.path.join(out_dir, name)
            if os.path.isfile(path):
                st = os.stat(path)
                from datetime import datetime
                when = datetime.fromtimestamp(st.st_mtime).strftime(
                    "%d.%m.%Y %H:%M")
                size = f"{st.st_size:,} o".replace(",", " ")
                self.tree.insert("", "end", values=(name, when, size))
