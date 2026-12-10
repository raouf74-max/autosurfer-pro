"""Écran d'accueil façon « Lisans Kontrolü » (informationnel, sans DRM)."""
import tkinter as tk
from datetime import datetime

from ..config import load


def _days_left(end_str):
    try:
        end = datetime.strptime(end_str, "%d.%m.%Y")
        return max((end - datetime.now()).days, 0)
    except ValueError:
        return 0


def run_splash():
    cfg = load()
    lic = cfg.get("license", {})
    start = lic.get("start", "-")
    end = lic.get("end", "-")
    days = _days_left(end)

    root = tk.Tk()
    root.title("Vérification de la licence")
    root.geometry("420x260")
    root.attributes("-topmost", True)
    root.resizable(False, False)

    frame = tk.Frame(root, padx=20, pady=16)
    frame.pack(expand=True, fill="both")

    tk.Label(frame, text="VÉRIFICATION DE LA LICENCE",
             font=("Segoe UI", 14, "bold")).pack(pady=(0, 8))
    tk.Label(frame, text="LICENCE VALIDE", fg="#0a7d28",
             font=("Segoe UI", 11, "bold")).pack()
    tk.Label(frame, text=f"Période de licence : {start} - {end}").pack(pady=(8, 0))
    tk.Label(frame, text=f"Jours restants : {days} jours").pack()
    tk.Label(frame, text="Copie de démonstration sans contrôle de licence",
             fg="#777").pack(pady=(8, 0))
    tk.Label(frame, text="Le programme démarre dans 7 secondes...").pack(pady=(12, 4))

    tk.Button(frame, text="DÉMARRER MAINTENANT", width=20,
              command=root.destroy).pack()

    root.after(7000, root.destroy)
    root.mainloop()
