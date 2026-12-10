"""Récupération des élévations réelles via l'API Open-Meteo (sans clé).

Lot de 100 points maximum par requête ; en cas d'échec (hors ligne),
les z restent inchangés (0) et le maillage fonctionne quand même.
"""
import json
import urllib.request

API = "https://api.open-meteo.com/v1/elevation"
BATCH = 100
TIMEOUT = 10


def build_url(lats, lons):
    return (f"{API}?latitude={','.join(str(l) for l in lats)}"
            f"&longitude={','.join(str(l) for l in lons)}")


def fetch_elevations(points, log=None):
    """points [(lon, lat, z)] -> [(lon, lat, élévation)] ; échec -> z=0."""
    log = log or (lambda msg: None)
    out = []
    total = (len(points) + BATCH - 1) // BATCH
    for i in range(0, len(points), BATCH):
        chunk = points[i:i + BATCH]
        lats = [p[1] for p in chunk]
        lons = [p[0] for p in chunk]
        try:
            url = build_url(lats, lons)
            with urllib.request.urlopen(url, timeout=TIMEOUT) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            elevations = data["elevation"]
            if len(elevations) != len(chunk):
                raise ValueError("réponse incomplète")
            for p, ele in zip(chunk, elevations):
                out.append((p[0], p[1], float(ele)))
        except Exception as exc:
            log(f"Élévations : lot {i // BATCH + 1}/{total} échoué ({exc})")
            out.extend((p[0], p[1], 0.0) for p in chunk)
            continue
        log(f"Élévations : lot {i // BATCH + 1}/{total} récupéré "
            f"({len(chunk)} points)")
    return out
