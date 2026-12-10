"""Analyse cible (HEDEF) : localise les meilleures anomalies.

Classement par z-score, élimination des cibles trop proches
(séparation minimale en fraction de l'étendue), export KML
avec un placemark par cible pour Google Earth.
"""
from xml.sax.saxutils import escape


def find_targets(points, max_targets=5, min_sep_frac=0.02, min_score=2.0):
    """Retourne les cibles [(lon, lat, score, valeur), ...] triées de la
    plus forte à la plus faible. Une cible est un point dont la valeur
    s'écarte fortement de la moyenne (z-score > min_score) et qui n'a
    pas déjà une cible plus forte à moins de min_sep_frac de l'étendue."""
    if len(points) < 3:
        return []
    zs = [float(p[2]) for p in points]
    mean = sum(zs) / len(zs)
    var = sum((z - mean) ** 2 for z in zs) / len(zs)
    std = var ** 0.5
    if std == 0:
        return []
    scored = sorted(
        ((float(p[0]), float(p[1]), abs(z - mean) / std, z)
         for p, z in zip(points, zs)),
        key=lambda t: t[2], reverse=True)
    xs = [t[0] for t in scored]
    ys = [t[1] for t in scored]
    span = max(max(xs) - min(xs), max(ys) - min(ys), 1e-9)
    min_sep = span * min_sep_frac
    targets = []
    for lon, lat, score, val in scored:
        if score <= min_score:
            break
        if all((lon - t[0]) ** 2 + (lat - t[1]) ** 2 >= min_sep ** 2
               for t in targets):
            targets.append((lon, lat, score, val))
        if len(targets) >= max_targets:
            break
    return targets


def targets_kml(targets, name="Cibles"):
    """KML avec un placemark rouge par cible (Google Earth)."""
    placemarks = []
    for i, (lon, lat, score, val) in enumerate(targets, start=1):
        placemarks.append(
            '  <Placemark>\n'
            f'    <name>Cible {i} (score {score:.1f})</name>\n'
            '    <Style><IconStyle><color>ff0000ff</color>'
            '<Icon><href>http://maps.google.com/mapfiles/kml/'
            'pushpin/red-pushpin.png</href></Icon></IconStyle></Style>\n'
            '    <Point><coordinates>\n'
            f'      {lon:.8f},{lat:.8f},0\n'
            '    </coordinates></Point>\n'
            f'    <description>Valeur {val:.2f} — score '
            f'{score:.2f}</description>\n'
            '  </Placemark>\n')
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<kml xmlns="http://www.opengis.net/kml/2.2">\n'
        '<Document>\n'
        f'  <name>{escape(name)}</name>\n'
        + "".join(placemarks)
        + '</Document>\n</kml>\n')


def save_targets_kml(targets, path, name="Cibles"):
    with open(path, "w", encoding="utf-8") as f:
        f.write(targets_kml(targets, name))
    return path
