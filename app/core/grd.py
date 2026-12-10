"""Lecture/écriture des grilles au format Surfer ASCII (GS ASCII, « DSAA »)."""
import math


def read_gs_ascii(path):
    with open(path, "r", encoding="utf-8") as f:
        tokens = f.read().split()
    if tokens[0] != "DSAA":
        raise ValueError("Format de grille non supporté : %s" % tokens[0])
    nx, ny = int(tokens[1]), int(tokens[2])
    xlo, xhi = float(tokens[3]), float(tokens[4])
    ylo, yhi = float(tokens[5]), float(tokens[6])
    zlo, zhi = float(tokens[7]), float(tokens[8])
    values = [float(t) for t in tokens[9:9 + nx * ny]]
    if len(values) != nx * ny:
        raise ValueError("Grille incomplète")
    rows = [values[i * nx:(i + 1) * nx] for i in range(ny)]
    return {"nx": nx, "ny": ny, "xlo": xlo, "xhi": xhi,
            "ylo": ylo, "yhi": yhi, "zlo": zlo, "zhi": zhi, "rows": rows}


def write_gs_ascii(path, nx, ny, xlo, xhi, ylo, yhi, rows):
    """rows[0] = ligne y la plus haute (yhi), comme le format Surfer."""
    flat = [v for row in rows for v in row]
    zlo = min(flat)
    zhi = max(flat)
    lines = ["DSAA", f"{nx} {ny}", f"{xlo} {xhi}",
             f"{ylo} {yhi}", f"{zlo} {zhi}"]
    body = []
    for row in rows:
        body.append(" ".join(f"{v:.6f}" for v in row))
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines + body) + "\n")
    return path
