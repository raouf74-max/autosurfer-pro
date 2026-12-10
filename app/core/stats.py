"""Calculs de synthèse (« Stat ») sur une grille ou un jeu de points."""
import statistics


def stat_value(points, nokta=64, aci=90, gecis=12):
    """Score de synthèse déterministe affiché dans l'interface :
    combine l'étendue des valeurs, le nombre de points et les paramètres."""
    if not points:
        return 0
    zs = [p[2] for p in points]
    etendue = max(zs) - min(zs)
    base = (etendue * nokta) / max(gecis, 1) + aci / 10.0 + len(points) / 100.0
    return int(round(base)) % 1000


def describe_grid(rows):
    flat = [v for row in rows for v in row]
    return {
        "n": len(flat),
        "min": min(flat),
        "max": max(flat),
        "mean": statistics.fmean(flat),
        "median": statistics.median(flat),
    }
