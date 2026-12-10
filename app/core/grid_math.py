"""Maillage et filtrage des données x, y, z (solution sans Surfer)."""
import math
import statistics


def bounds(points):
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    return min(xs), max(xs), min(ys), max(ys)


def filter_points(points, esik=0.0, medyan_k=0, ust_ceyrek_k=0):
    """Eleme : supprime les points sous l'`esik` et les valeurs aberrantes
    (écart à la médiane / aux quartiers pondéré par l'IQR)."""
    if not points:
        return points
    zs = [p[2] for p in points]
    med = statistics.median(zs)
    q1, q3 = statistics.quantiles(zs, n=4, method="inclusive")[0], \
        statistics.quantiles(zs, n=4, method="inclusive")[2]
    iqr = max(q3 - q1, 1e-12)
    out = []
    for x, y, z in points:
        if esik > 0 and z < esik:
            continue
        if medyan_k > 0 and abs(z - med) > medyan_k * iqr:
            continue
        if ust_ceyrek_k > 0 and z > q3 + ust_ceyrek_k * iqr:
            continue
        out.append((x, y, z))
    return out


def idw_grid(points, nx=64, ny=64, spacing=None, power=2):
    """Grille par inverse de la distance (IDW). Si `spacing` est fourni,
    il fixe le pas ; sinon la grille couvre l'emprise des points."""
    xlo, xhi, ylo, yhi = bounds(points)
    if spacing and spacing > 0:
        nx = max(2, int(round((xhi - xlo) / spacing)) + 1)
        ny = max(2, int(round((yhi - ylo) / spacing)) + 1)
        nx, ny = min(nx, 512), min(ny, 512)
    if xhi == xlo:
        xhi = xlo + 1.0
    if yhi == ylo:
        yhi = ylo + 1.0
    rows = []
    for j in range(ny):
        y = yhi - j * (yhi - ylo) / (ny - 1)
        row = []
        for i in range(nx):
            x = xlo + i * (xhi - xlo) / (nx - 1)
            row.append(_idw_at(points, x, y, power))
        rows.append(row)
    return rows, (nx, ny, xlo, xhi, ylo, yhi)


def _idw_at(points, x, y, power):
    num = 0.0
    den = 0.0
    for px, py, pz in points:
        d2 = (px - x) ** 2 + (py - y) ** 2
        if d2 < 1e-24:
            return pz
        w = 1.0 / math.pow(d2, power / 2.0)
        num += w * pz
        den += w
    return num / den


def patch_around_point(lon, lat, alan_m2, spacing_m):
    """Construit un carré de points autour d'une coordonnée, surface totale
    `alan_m2`, pas `spacing_m` (degrés approximatifs à partir du mètre)."""
    side = math.sqrt(max(alan_m2, 1.0))
    half_deg = (side / 2.0) / 111320.0
    step_deg = spacing_m / 111320.0
    if step_deg <= 0:
        step_deg = half_deg / 16.0
    pts = []
    n = max(2, int(round(side / max(spacing_m, 1e-6))) + 1)
    n = min(n, 201)
    for i in range(n):
        for j in range(n):
            x = lon - half_deg + i * (2 * half_deg) / (n - 1)
            y = lat - half_deg + j * (2 * half_deg) / (n - 1)
            pts.append((x, y, 0.0))
    return pts


def smooth_rows(rows, passes=1):
    """Lissage par moyenne mobile 3x3, appliqué `passes` fois (bords
    répliqués). passes=0 ne fait rien."""
    if passes <= 0:
        return rows
    out = rows
    for _ in range(passes):
        n_rows = len(out)
        n_cols = len(out[0]) if n_rows else 0
        if n_rows < 3 or n_cols < 3:
            return out
        new = []
        for i in range(n_rows):
            row = []
            for j in range(n_cols):
                total = 0.0
                count = 0
                for di in (-1, 0, 1):
                    for dj in (-1, 0, 1):
                        ii = min(max(i + di, 0), n_rows - 1)
                        jj = min(max(j + dj, 0), n_cols - 1)
                        total += out[ii][jj]
                        count += 1
                row.append(total / count)
            new.append(row)
        out = new
    return out
