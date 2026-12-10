"""Pipeline de traitement : points -> grille .grd -> cartes/exports.

Utilise Surfer via COM quand il est disponible, sinon bascule sur le
maillage IDW Python pur et l'écriture de grilles GS ASCII.
"""
import os

from .grd import read_gs_ascii, write_gs_ascii
from .grid_math import filter_points, idw_grid, smooth_rows
from .stats import stat_value

SURFER_ALGO = {"Méthode 1": 1, "Méthode 2": 2}


def make_grid(points, out_grd, yontem=1, nokta=64, esik=0.0, medyan_k=0,
              ust_ceyrek_k=0, eleme=False, spacing=None, surfer=None,
              log=None, smooth=0):
    """Génère la grille .grd pour un format donné. Retourne (stat, meta)."""
    log = log or (lambda msg: None)
    if eleme or esik > 0 or medyan_k > 0 or ust_ceyrek_k > 0:
        points = filter_points(points, esik=esik, medyan_k=medyan_k,
                               ust_ceyrek_k=ust_ceyrek_k)
        log(f"Eleme : {len(points)} points conservés")
    if not points:
        raise ValueError("Aucun point après filtrage")

    if surfer is not None and surfer.available:
        try:
            dat_tmp = os.path.splitext(out_grd)[0] + "_src.dat"
            with open(dat_tmp, "w", encoding="utf-8") as f:
                for x, y, z in points:
                    f.write(f"{x}\t{y}\t{z}\n")
            surfer.grid_data(dat_tmp, out_grd, yontem=yontem)
            meta = read_gs_ascii(out_grd)
            rows = smooth_rows(meta["rows"], smooth) if smooth else meta["rows"]
            if smooth:
                write_gs_ascii(out_grd, meta["nx"], meta["ny"], meta["xlo"],
                               meta["xhi"], meta["ylo"], meta["yhi"], rows)
                log(f"Lissage de grille appliqué ({smooth} passe(s))")
        except Exception as exc:
            log(f"Surfer : GridData a échoué ({exc}) → moteur Python intégré")
            rows, geo = idw_grid(points, nx=nokta, ny=nokta, spacing=spacing)
            write_gs_ascii(out_grd, *geo, rows)
    else:
        rows, (nx, ny, xlo, xhi, ylo, yhi) = idw_grid(
            points, nx=nokta, ny=nokta, spacing=spacing)
        rows = smooth_rows(rows, smooth)
        if smooth:
            log(f"Lissage de grille appliqué ({smooth} passe(s))")
        write_gs_ascii(out_grd, nx, ny, xlo, xhi, ylo, yhi, rows)

    stat = stat_value(points, nokta=nokta)
    log(f"Grille créée : {out_grd} (Stat {stat})")
    return stat, rows
