"""Analyse IA simplifiée : anomalies statistiques + contrôle de frontière.

- Anomalies : z-score des valeurs z (|z| > 3 = élevé, > 2 = moyen,
  > 1.5 = faible).
- Contrôle KINZ : comptage des points à l'intérieur d'un polygone
  (algorithme ray-casting, coordonnées lon/lat).
"""


def point_in_polygon(x, y, polygon):
    """Ray-casting : True si (x, y) est dans le polygone [(x, y), ...]."""
    inside = False
    n = len(polygon)
    if n < 3:
        return False
    j = n - 1
    for i in range(n):
        xi, yi = polygon[i][0], polygon[i][1]
        xj, yj = polygon[j][0], polygon[j][1]
        if (yi > y) != (yj > y):
            x_int = (xj - xi) * (y - yi) / (yj - yi) + xi
            if x < x_int:
                inside = not inside
        j = i
    return inside


def detect_anomalies(points):
    """Retourne {'high': n, 'medium': n, 'low': n} via le z-score des z."""
    if len(points) < 3:
        return {"high": 0, "medium": 0, "low": 0}
    zs = [p[2] for p in points]
    mean = sum(zs) / len(zs)
    var = sum((z - mean) ** 2 for z in zs) / len(zs)
    std = var ** 0.5
    if std == 0:
        return {"high": 0, "medium": 0, "low": 0}
    counts = {"high": 0, "medium": 0, "low": 0}
    for z in zs:
        score = abs(z - mean) / std
        if score > 3:
            counts["high"] += 1
        elif score > 2:
            counts["medium"] += 1
        elif score > 1.5:
            counts["low"] += 1
    return counts


def kinz_check(points, polygon):
    """Points à l'intérieur de la frontière KINZ (polygone lon/lat)."""
    inside = [p for p in points
              if point_in_polygon(p[0], p[1], polygon)]
    return {"inside": len(inside), "outside": len(points) - len(inside)}
