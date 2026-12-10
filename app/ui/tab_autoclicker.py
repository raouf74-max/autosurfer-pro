"""Onglet « AUTOCLICKER »."""
import tkinter as tk
from tkinter import ttk

from ..core.autoclicker import AutoClicker


class AutoClickerTab:
    def __init__(self, notebook, app):
        self.app = app
        self.frame = ttk.Frame(notebook, padding=10)
        self.clicker = AutoClicker(log=self.log)
        self._build()

    def _build(self):
        box = ttk.LabelFrame(self.frame, text="AUTOCLICKER", padding=10)
        box.pack(fill="x")
        self.interval_var = tk.StringVar(value="1.0")
        self.count_var = tk.StringVar(value="0")
        self.button_var = tk.StringVar(value="left")
        row1 = ttk.Frame(box)
        row1.pack(fill="x", pady=2)
        ttk.Label(row1, text="Intervalle (s):").pack(side="left")
        ttk.Entry(row1, textvariable=self.interval_var, width=8).pack(
            side="left", padx=6)
        ttk.Label(row1, text="Nombre de clics (0 = infini):").pack(
            side="left", padx=(16, 0))
        ttk.Entry(row1, textvariable=self.count_var, width=8).pack(
            side="left", padx=6)
        ttk.Label(row1, text="Bouton:").pack(side="left", padx=(16, 0))
        ttk.Combobox(row1, textvariable=self.button_var, width=8,
                     values=["left", "right", "middle"],
                     state="readonly").pack(side="left")
        row2 = ttk.Frame(box)
        row2.pack(fill="x", pady=8)
        ttk.Button(row2, text="BAŞLAT (Démarrer)",
                   command=self.start).pack(side="left", padx=4)
        ttk.Button(row2, text="DURDUR (Stop)", command=self.stop).pack(
            side="left", padx=4)

        logbox = ttk.LabelFrame(self.frame, text="LOG", padding=4)
        logbox.pack(fill="both", expand=True)
        self.log_text = tk.Text(logbox, height=10, state="disabled")
        self.log_text.pack(fill="both", expand=True)

    def start(self):
        try:
            interval = float(self.interval_var.get())
            count = int(self.count_var.get())
        except ValueError:
            self.log("Intervalle / nombre invalides")
            return
        self.clicker.start(interval=interval, count=count,
                           button=self.button_var.get())

    def stop(self):
        self.clicker.stop()

    def log(self, msg):
        self.log_text.configure(state="normal")
        self.log_text.insert("end", msg + "\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def collect(self, section):
        section["interval"] = self.interval_var.get()
        section["count"] = self.count_var.get()
        section["button"] = self.button_var.get()

    def apply_config(self, section):
        self.interval_var.set(str(section.get("interval", "1.0")))
        self.count_var.set(str(section.get("count", "0")))
        self.button_var.set(section.get("button", "left"))
